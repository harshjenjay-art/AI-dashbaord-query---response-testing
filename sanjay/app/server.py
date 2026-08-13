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
from config import settings                                      # noqa: E402
from crm_client import CRMError, SangamCRMClient                 # noqa: E402
from llm import LLMClient, LLMError                              # noqa: E402
import errlog                                                     # noqa: E402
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
    _planner = Planner(_llm, _index)
    _users = resolve.UserNames(_crm)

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

    plan = reply["plan"]
    payload = {
        "session_id": req.session_id,
        "action": "result",
        "sql": reply["sql"],
        # what actually goes over the wire — shown next to the readable SQL
        "api_endpoint": "POST /api/v2/custom-query",
        "api_payload": plan.api_payload(settings.result_limit),
        "explanation": reply.get("explanation", ""),
        "warnings": reply.get("warnings", []),
        "repairs": reply.get("repairs", 0),
    }

    if not settings.ready:
        payload["error"] = ("Query generated and verified, but the CRM is not "
                            "configured — add credentials to .env to run it.")
        return JSONResponse(payload)

    # A join through a pivot that has parallel siblings cannot be settled from
    # the schema — they all look equally valid and give different answers. So
    # run the user's own question against each and rank by how much of the
    # real total each accounts for. Nothing is hardcoded: if the CRM gains a
    # new numbered pivot tomorrow, it is measured like the rest.
    alts = _parallel_pivots(plan)
    if alts:
        ranked = await trial.rank_pivots(_crm, plan, alts)
        best = next((r for r in ranked if r.get("recommended")), None)
        if best and len([r for r in ranked if r.get("coverage", 0) > 0.01]) > 1:
            payload["pivot_trial"] = [
                {k: r[k] for k in ("pivot", "coverage", "rows", "recommended")
                 if k in r} for r in ranked]
            payload["pivot_note"] = (
                f"`{plan.table}` reaches this field through {len(alts)} parallel "
                f"relationships. Ran the question against each — "
                f"`{best['pivot']}` accounts for {best['coverage']:.0%} of the "
                f"total, the most of any, so it was used.")
            if best["pivot"] not in plan.join:
                plan.join = trial._swap(
                    plan.join, alts[0]["pivot"], best["pivot"],
                    {alts[0].get("related_fk"): best and next(
                        (c.get("related_fk") for c in alts
                         if c["pivot"] == best["pivot"]), None)})
                reply["sql"] = plan.display_sql()
                payload["sql"] = reply["sql"]
                payload["api_payload"] = plan.api_payload(settings.result_limit)

    try:
        result = await _crm.custom_query(
            select=plan.select,
            query=plan.query_param(),      # GROUP BY rides in here
            sort=plan.sort,
            order_by=plan.order_by if plan.sort else "",
            limit=settings.result_limit,
            grouped=plan.grouped,
            display_sql=reply["sql"],
        )
    except CRMError as exc:
        # exc.detail carries the raw SQL error. It must never reach the
        # browser, but it is exactly what is needed to diagnose the failure —
        # so it goes to the log file verbatim, and the user gets a reference.
        ref = errlog.record(
            "crm-query", exc.safe, exc=exc,
            question=convo.question, sql=reply["sql"],
            payload=payload["api_payload"], status=exc.status,
            detail=exc.detail, modules=convo.modules)
        log.error("custom-query failed (%s) [ref %s]: %s",
                  exc.status, ref, exc.detail)
        payload["error"] = f"{exc.safe} (logged as {ref})"
        payload["error_ref"] = ref
        return JSONResponse(payload)

    # The query read one table, so any user column is still a UUID. Resolve it
    # here, on the way to the browser — the SQL is untouched.
    rows, columns = result.rows, result.columns
    if resolve.user_columns(columns):
        rows, columns = resolve.annotate(rows, columns, await _users.map())

    payload.update({
        "columns": columns,
        "rows": rows,
        "count": result.count,
        "count_label": result.count_label,
        "returned": len(result.rows),
        "limit": result.limit,
        "elapsed_ms": result.elapsed_ms,
    })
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
