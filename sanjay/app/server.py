"""FastAPI backend for the Sanjay prototype.

    question -> B-C-A clarification -> verified SQL -> custom-query -> rows

Run from the sanjay/ directory:
    uvicorn app.server:app --reload --port 8000
"""
from __future__ import annotations

import logging
import os
import re
import sys
import uuid

from fastapi import FastAPI
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
for path in (HERE, ROOT):                 # sibling modules + the schema layer
    if path not in sys.path:
        sys.path.insert(0, path)

import schema_index as si                                        # noqa: E402
from bca import Conversation, Planner                            # noqa: E402
import combine                                                    # noqa: E402
from config import settings                                      # noqa: E402
from crm_client import CRMError, SangamCRMClient                 # noqa: E402
from llm import LLMClient, LLMError                              # noqa: E402
import errlog                                                     # noqa: E402
import querylog                                                   # noqa: E402
import resolve                                                    # noqa: E402
import trial                                                      # noqa: E402

log = logging.getLogger("sanjay")
logging.basicConfig(level=logging.INFO,
                    format="%(asctime)s  %(levelname)-5s  %(message)s")

app = FastAPI(title="Sanjay — CRM question to SQL")

STATIC = os.path.join(HERE, "static")
app.mount("/static", StaticFiles(directory=STATIC), name="static")

# Prototype-scale state: one process, in memory, lost on restart.
SESSIONS: dict = {}

_index: si.SchemaIndex = None
_llm: LLMClient = None
_crm: SangamCRMClient = None
_planner: Planner = None
_users: resolve.UserNames = None


@app.on_event("startup")
async def startup() -> None:
    global _index, _llm, _crm, _planner, _users
    _index = si.load()
    _llm = LLMClient()
    _crm = SangamCRMClient()
    _users = resolve.UserNames(_crm)
    # The planner gets the user map so a person's name in the question becomes
    # a real `assigned_user_id` filter instead of a request for a UUID.
    _planner = Planner(_llm, _index, users=_users)

    fields = sum(len(m.fields) for m in _index.modules.values())
    log.info("schema index: %d modules, %d fields", len(_index.modules), fields)
    for gap in settings.missing():
        log.warning("not configured: %s", gap)


@app.on_event("shutdown")
async def shutdown() -> None:
    if _llm:
        await _llm.aclose()
    if _crm:
        await _crm.aclose()


# ---------------------------------------------------------------------------
# models
# ---------------------------------------------------------------------------

class AskRequest(BaseModel):
    question: str
    session_id: str = ""


class ReplyRequest(BaseModel):
    session_id: str
    answer: str


class ConfirmRequest(BaseModel):
    session_id: str


# ---------------------------------------------------------------------------
# routes
# ---------------------------------------------------------------------------

@app.get("/")
async def index() -> FileResponse:
    return FileResponse(os.path.join(STATIC, "index.html"))


@app.get("/api/status")
async def status() -> dict:
    return {
        "ready": settings.ready,
        "missing": settings.missing(),
        "modules": len(_index.modules) if _index else 0,
        "fields": sum(len(m.fields) for m in _index.modules.values()) if _index else 0,
        "model": settings.active_model,
        "provider": settings.llm_provider,
        "crm": settings.crm_base_url or "(not set)",
    }


@app.post("/api/ask")
async def ask(req: AskRequest) -> JSONResponse:
    question = req.question.strip()
    if not question:
        return _error("Type a question first.", 400)

    session_id = req.session_id or uuid.uuid4().hex
    convo = Conversation(question=question)
    convo.add("user", question)
    SESSIONS[session_id] = convo

    return await _advance(session_id, convo)


@app.post("/api/reply")
async def reply(req: ReplyRequest) -> JSONResponse:
    convo = SESSIONS.get(req.session_id)
    if not convo:
        return _error("That session expired. Ask the question again.", 404)
    answer = req.answer.strip()
    if not answer:
        return _error("Pick an option or type an answer.", 400)
    convo.add("user", answer)
    return await _advance(req.session_id, convo)


@app.post("/api/confirm")
async def confirm(req: ConfirmRequest) -> JSONResponse:
    """Step 4: the user has approved the summary — generate, verify, run."""
    convo = SESSIONS.get(req.session_id)
    if not convo:
        return _error("That session expired. Ask the question again.", 404)

    convo.confirmed = True
    convo.add("user", "Confirmed. Generate the query.")

    try:
        reply = await _planner.generate_verified(convo)
    except LLMError as exc:
        ref = errlog.record(
            "generate", str(exc), exc=exc,
            question=convo.question, modules=convo.modules,
            asked=convo.asked,
            last_attempt=getattr(exc, "last_sql", ""),
            findings=getattr(exc, "findings", []))
        return _error(f"{exc} (logged as {ref})", 400, ref)

    if str(reply.get("action")).lower() != "generate":
        return JSONResponse({"session_id": req.session_id, **reply})

    # A question whose metrics live on different record types fans out to
    # several queries; one is just the common case. Each gets its own block so
    # the UI can label and table them separately.
    plans = reply["plans"]
    payload = {
        "session_id": req.session_id,
        "action": "result",
        "api_endpoint": "POST /api/v2/custom-query",
        "explanation": reply.get("explanation", ""),
        "warnings": reply.get("warnings", []),
        "repairs": reply.get("repairs", 0),
        "results": [{
            "label": p.label,
            "sql": p.display_sql(),
            "api_payload": p.api_payload(settings.result_limit),
        } for p in plans],
    }

    if not settings.ready:
        payload["error"] = ("Query generated and verified, but the CRM is not "
                            "configured — add credentials to .env to run it.")
        return JSONResponse(payload)

    # NOTE: the pivot trial is deliberately NOT run here.
    # Running it inline fired four extra queries before the user's own, and
    # the real query then failed with the API resolving its pagination count
    # against `accounts` instead of `opportunities` — the identical payload
    # succeeds when fired on its own. Cause not yet established, so the
    # capability stays available as `python3 -c "from trial import ..."` and
    # via pivot_probe.py rather than on the request path, where it was
    # turning a working query into a failed one.
    for plan, block in zip(plans, payload["results"]):
        try:
            result = await _crm.custom_query(
                # select_param(), not select — it carries the FROM/JOIN.
                # Sending bare columns made the API infer the base table from
                # the first column prefix (`accounts`) and drop the join
                # entirely, so the query failed while the LOGGED payload
                # looked correct, because api_payload() was already using
                # select_param(). Log and wire must read the same field.
                select=plan.select_param(),
                query=plan.query_param(),      # GROUP BY rides in here
                sort=plan.sort,
                order_by=plan.order_by if plan.sort else "",
                limit=settings.result_limit,
                grouped=plan.grouped,
                display_sql=block["sql"],
            )
        except CRMError as exc:
            # exc.detail carries the raw SQL error. It must never reach the
            # browser, but it is exactly what is needed to diagnose the
            # failure — so it goes to the log file verbatim, and the user gets
            # a reference. One query failing does not cancel the others: a
            # half-answer the user can see beats a blank page, as long as the
            # failed half says so in its own block.
            ref = errlog.record(
                "crm-query", exc.safe, exc=exc,
                question=convo.question, sql=block["sql"],
                label=plan.label, payload=block["api_payload"],
                status=exc.status, detail=exc.detail, modules=convo.modules)
            log.error("custom-query failed (%s) [ref %s]: %s",
                      exc.status, ref, exc.detail)
            block["error"] = f"{exc.safe} (logged as {ref})"
            block["error_ref"] = ref
            continue

        # The query read one table, so any user column is still a UUID.
        # Resolve it here, on the way to the browser — the SQL is untouched.
        rows, columns = result.rows, result.columns
        if resolve.user_columns(columns):
            rows, columns = resolve.annotate(rows, columns, await _users.map())
        # A user id must never reach the browser. annotate() swaps the ones it
        # recognises; this catches a column the query aliased into something
        # user_columns() does not match, where the values are plainly ids.
        rows, columns = resolve.strip_user_ids(rows, columns,
                                               await _users.map())

        block.update({
            "columns": columns,
            "rows": rows,
            "count": result.count,
            "count_label": result.count_label,
            "returned": len(result.rows),
            "limit": result.limit,
            "elapsed_ms": result.elapsed_ms,
        })

    failed = [b for b in payload["results"] if b.get("error")]
    if failed and len(failed) == len(payload["results"]):
        payload["error"] = failed[0]["error"]
        payload["error_ref"] = failed[0].get("error_ref", "")

    # Queries that fanned out only because a join would distort the counts are
    # still one answer. Stitch them back together on the key they share — after
    # the rows are home, where an outer join is free and cannot skew a count.
    combined = combine.combine(payload["results"], plans)
    if combined:
        payload["combined"] = combined

    # Successes are logged too, not only failures. A query that runs and is
    # *wrong* — an invented pivot returning zero rows, a duration string
    # filtered as a date — leaves no trace otherwise, and that is the failure
    # mode worth reviewing after the fact.
    querylog.record_answer(convo, payload, model=settings.active_model)
    return JSONResponse(payload)


def _parallel_pivots(plan) -> list:
    """Candidates for any pivot this plan joins that has siblings."""
    if not plan.join or not _index:
        return []
    joined = {t.lower() for t in re.findall(r"\bJOIN\s+(\w+)", plan.join, re.I)}
    for mod in _index.modules.values():
        for f in mod.fields.values():
            if f.ambiguous_pivot and any(
                    c["pivot"].lower() in joined for c in f.pivot_candidates):
                return f.pivot_candidates
    return []


async def _advance(session_id: str, convo: Conversation) -> JSONResponse:
    try:
        reply = await _planner.step(convo)
    except LLMError as exc:
        ref = errlog.record("planner", str(exc), exc=exc,
                            question=convo.question, modules=convo.modules)
        return _error(f"{exc} (logged as {ref})", 400, ref)
    except Exception as exc:                       # noqa: BLE001
        ref = errlog.record("unhandled", "planner raised an unhandled error",
                            exc=exc, question=convo.question,
                            modules=convo.modules)
        log.exception("planner failed [ref %s]", ref)
        return _error("Something went wrong preparing that question. "
                      f"(logged as {ref})", 500, ref)

    convo.add("assistant", _echo(reply))
    return JSONResponse({"session_id": session_id,
                         "modules": convo.modules, **reply})


def _echo(reply: dict) -> str:
    """What the model said, replayed into its own history."""
    action = str(reply.get("action"))
    if action == "clarify":
        return f"[asked] {reply.get('question')}"
    if action == "summarize":
        return f"[summary] {reply.get('summary')}"
    return f"[{action}]"


def _error(message: str, status: int, ref: str = "") -> JSONResponse:
    body = {"action": "error", "error": message}
    if ref:
        body["error_ref"] = ref
    return JSONResponse(body, status_code=status)
