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
import activity                                                   # noqa: E402
import errlog                                                     # noqa: E402
import labels as collabels                                  # noqa: E402
import querylog                                                   # noqa: E402
import reports as reportlib
import views as viewlib                                       # noqa: E402
import roles                                                      # noqa: E402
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
# The reports offered to each (role, department, person), so a selection can be
# resolved back to the report it was made from rather than trusting the browser
# to send the whole thing back.
PROFILES: dict = {}
VIEWSETS: dict = {}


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

    moved = activity.archive_loose()
    if moved:
        log.info("archived loose log files: %s", ", ".join(moved))

    fields = sum(len(m.fields) for m in _index.modules.values())
    activity.record("start", "Sanjay started",
                    model=settings.active_model, provider=settings.llm_provider,
                    crm=settings.crm_base_url,
                    schema=f"{len(_index.modules)} modules, {fields} fields",
                    archived=moved or None,
                    log_folder=activity.day_dir())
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
    # Who is asking. A broad question is answered differently for each role,
    # so the fork to the menu needs it; a precise question does not.
    role: str = ""
    department: str = "sales"
    person: str = ""


class ReplyRequest(BaseModel):
    session_id: str
    answer: str


class ConfirmRequest(BaseModel):
    session_id: str


class ProfileRequest(BaseModel):
    role: str = ""
    department: str = "sales"
    # Which sales person is asking. One CRM login is shared by everyone on the
    # browser, so "me" cannot be inferred — it has to be told to us, and the
    # Executive reports are wrong for everyone else without it.
    person: str = ""
    refresh: bool = False


class ReportRequest(BaseModel):
    report_id: str
    answers: dict = {}
    role: str = ""
    department: str = "sales"
    person: str = ""


class ViewsRequest(BaseModel):
    ask: str = ""
    role: str = ""
    department: str = "sales"
    person: str = ""
    refresh: bool = False


class ViewRequest(BaseModel):
    view_id: str
    ask: str = ""
    answers: dict = {}
    # Anything the person added in their own words on the parameter card. The
    # chips cover the choices we thought of; this covers the ones we did not.
    extra: str = ""
    role: str = ""
    department: str = "sales"
    person: str = ""


class PageRequest(BaseModel):
    session_id: str
    offset: int = 0
    # Which answer's pager was clicked. Absent = the most recent, which is
    # what a page request from before this field existed meant.
    result_id: str = ""
    # Which query block within that answer. -1 = all of them, which is what a
    # request from before this field existed meant.
    block: int = -1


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


def _profile_key(role: str, department: str, person: str) -> str:
    return f"{role}|{department}|{person.strip().lower()}"


@app.get("/api/people")
async def people() -> dict:
    """Sales people, by name, for the "which one are you" picker.

    Names only. A user id must never reach the browser (v3.12) — the id is
    resolved server-side from whichever name comes back.
    """
    try:
        names = await _users.map()
    except Exception:                                  # noqa: BLE001
        return {"people": []}
    return {"people": sorted({n for n in names.values() if n})}


@app.post("/api/profile")
async def profile(req: ProfileRequest) -> JSONResponse:
    """Who is asking — and the four reports that cover their whole job.

    These used to be topic cards that opened a second menu. A person opening
    the tool wants the reports, not a route to them, so what comes back here is
    the finished article: every table it will show, every parameter already
    answered, ready to build.
    """
    role = roles.role_key(req.role)
    department = roles.department_key(req.department)
    person = req.person.strip()

    if not roles.DEPARTMENTS[department]["live"]:
        return _error(f"{roles.DEPARTMENTS[department]['label']} reports are "
                      f"not ready yet. Kindly pick Sales for now.", 400)

    try:
        found = await viewlib.propose("", role, department, _index, _llm,
                                      person=person, refresh=req.refresh,
                                      whole_job=True)
    except LLMError as exc:
        ref = errlog.record("profile", str(exc), exc=exc,
                            role=role, department=department)
        return _error(f"{exc} (logged as {ref})", 400, ref)

    if not found:
        return _error("No reports could be prepared for this role just now.",
                      400)

    VIEWSETS[_views_key("", role, department, person)] = found
    activity.record("profile", f"{roles.ROLES[role]['label']}, "
                               f"{roles.DEPARTMENTS[department]['label']}",
                    person=person or None, reports=len(found))
    activity.record("suggested", f"{len(found)} reports prepared",
                    role=roles.ROLES[role]["label"],
                    titles=[f"{v['name']} ({len(v['metrics'])} tables)"
                            for v in found])
    return JSONResponse({
        "action": "views", "ask": "", "views": found,
        "role": role, "role_label": roles.ROLES[role]["label"],
        "department": department, "person": person,
    })


@app.post("/api/report")
async def report(req: ReportRequest) -> JSONResponse:
    """A chosen report, with every parameter already answered on one card."""
    role = roles.role_key(req.role)
    department = roles.department_key(req.department)
    person = req.person.strip()

    suggested = PROFILES.get(_profile_key(role, department, person))
    if not suggested:
        return _error("Those report suggestions have expired. Kindly pick "
                      "your role again.", 404)
    chosen = reportlib.find(suggested, req.report_id)
    if not chosen:
        return _error("That report is no longer on the list. Kindly pick "
                      "your role again.", 404)

    # A suggested card is a TOPIC, not a finished report. Clicking it asks the
    # same thing typing its question would have asked, so the person gets the
    # same four or five concrete readings and picks the one they meant. Without
    # this the card would be the one path that still hands back a single table.
    if not req.answers:
        return await propose_views(ViewsRequest(
            ask=chosen.get("question") or chosen.get("name", ""),
            role=role, department=department, person=person))

    session_id = uuid.uuid4().hex
    convo = reportlib.seed(chosen, req.answers or {}, role, person)
    SESSIONS[session_id] = convo

    activity.record("report", reportlib.describe(chosen, req.answers or {}),
                    session=session_id, role=roles.ROLES[role]["label"],
                    person=person or None, asks=chosen.get("question"))
    return await _advance(session_id, convo)


def _views_key(ask: str, role: str, department: str, person: str) -> str:
    return f"{ask.strip().lower()}|{role}|{department}|{person.strip().lower()}"


@app.post("/api/views")
async def propose_views(req: ViewsRequest) -> JSONResponse:
    """What might they have meant? — four or five concrete reports."""
    ask = req.ask.strip()
    if not ask:
        return _error("Tell me what you would like to see.", 400)
    role = roles.role_key(req.role)
    department = roles.department_key(req.department)
    person = req.person.strip()

    try:
        found = await viewlib.propose(ask, role, department, _index, _llm,
                                      person=person, refresh=req.refresh)
    except LLMError as exc:
        ref = errlog.record("views", str(exc), exc=exc, ask=ask, role=role)
        return _error(f"{exc} (logged as {ref})", 400, ref)

    if not found:
        return _error("I could not work out what you might have meant by "
                      "that. Kindly ask it in a different way.", 400)

    VIEWSETS[_views_key(ask, role, department, person)] = found
    activity.record("views", f"{len(found)} readings offered for {ask!r}",
                    role=roles.ROLES[role]["label"], person=person or None,
                    titles=[f"{v['name']} ({len(v['metrics'])} tables)"
                            for v in found])
    return JSONResponse({"action": "views", "ask": ask, "views": found,
                         "role": role, "role_label": roles.ROLES[role]["label"],
                         "department": department, "person": person})


@app.post("/api/view")
async def run_view(req: ViewRequest) -> JSONResponse:
    """One chosen reading, with every parameter already answered."""
    role = roles.role_key(req.role)
    department = roles.department_key(req.department)
    person = req.person.strip()

    found = VIEWSETS.get(_views_key(req.ask, role, department, person))
    chosen = viewlib.find(found, req.view_id)
    if not chosen:
        return _error("That choice has expired. Kindly ask again.", 404)

    session_id = uuid.uuid4().hex
    convo = viewlib.seed(chosen, req.answers or {}, role, person,
                         extra=req.extra.strip())
    # No summary, and no confirm. The build card already showed every table
    # this report produces and every filter it will apply, and the person
    # pressed Build against exactly that — asking them to approve a restatement
    # of what they just read is asking the same question twice. So the
    # conversation starts CONFIRMED and goes straight to generate, verify, run.
    convo.confirmed = True
    SESSIONS[session_id] = convo

    activity.record("view", viewlib.describe(chosen, req.answers or {}),
                    session=session_id, role=roles.ROLES[role]["label"],
                    person=person or None)
    return await _generate_and_run(session_id, convo)


# A question broad enough that answering it means guessing which report was
# meant. "Sales report" is three different reports; "how many leads did Aditya
# convert last month" is one. Only the first kind gets the menu — offering five
# readings of a precise question is noise, and the B-C-A ladder already handles
# a question that is merely missing a parameter.
BROAD_WORDS = ("report", "dashboard", "overview", "summary", "performance",
               "analysis", "review", "health", "status", "insights",
               "how are we", "how is my", "how am i", "show me everything")

# A question that names a metric and its shape is a question, not a topic.
# "How many leads did Aditya convert last month" wants one number; offering it
# five reports would be noise.
PRECISE_WORDS = ("how many", "how much", "how long", "count", "total of",
                 "list ", "which ", "who ", "when ", "what is the",
                 "average", "top ", "compare", "vs ", "versus")
BROAD_MAX_WORDS = 6


def _is_broad(question: str) -> bool:
    """Is this a topic to be read back as reports, or a question to answer?

    A topic is short and names a subject — "sales report", "renewals",
    "pipeline". A question names what it wants counted. The test is deliberately
    conservative in one direction: anything long, or anything phrased as a
    question, goes to the B-C-A ladder unchanged.
    """
    text = " ".join(question.lower().split())
    if any(w in text for w in PRECISE_WORDS):
        return False
    if len(text.split()) > BROAD_MAX_WORDS:
        return False          # long enough to have said what it wants
    if any(w in text for w in BROAD_WORDS):
        return True
    # A bare subject with no verb at all — "renewals", "lead sources", "my
    # pipeline" — is a topic. Someone typing it has not asked a question yet.
    return len(text.split()) <= 3


@app.post("/api/ask")
async def ask(req: AskRequest) -> JSONResponse:
    question = req.question.strip()
    if not question:
        return _error("Type a question first.", 400)

    if _is_broad(question) and req.role:
        activity.record("question", question, session="", broad=True)
        return await propose_views(ViewsRequest(
            ask=question, role=req.role, department=req.department,
            person=req.person))

    session_id = req.session_id or uuid.uuid4().hex
    convo = Conversation(question=question)
    convo.add("user", question)
    SESSIONS[session_id] = convo

    activity.record("question", question, session=session_id)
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
    activity.record("answer", answer,
                    session=req.session_id,
                    to=(convo.asked[-1] if convo.asked else ""))
    return await _advance(req.session_id, convo)


@app.post("/api/confirm")
async def confirm(req: ConfirmRequest) -> JSONResponse:
    """Step 4: the user has approved the summary — generate, verify, run."""
    convo = SESSIONS.get(req.session_id)
    if not convo:
        return _error("That session expired. Ask the question again.", 404)

    convo.confirmed = True
    convo.add("user", "Confirmed. Generate the query.")
    return await _generate_and_run(req.session_id, convo)


async def _generate_and_run(session_id: str, convo: Conversation) -> JSONResponse:
    """Generate, verify, fire, assemble — the whole tail of a confirmed ask.

    Shared with `_advance`, because a confirmed conversation can reach this
    point a second time: see the note there.
    """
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
        return JSONResponse({"session_id": session_id, **reply})

    # A question whose metrics live on different record types fans out to
    # several queries; one is just the common case. Each gets its own block so
    # the UI can label and table them separately.
    plans = reply["plans"]
    # Keyed, not just latest: a second answer in the same conversation must not
    # repoint the pager under the first one.
    result_id = uuid.uuid4().hex[:12]
    convo.plans = plans          # kept so /api/page can re-fire them by offset
    convo.plan_sets[result_id] = plans
    payload = {
        "session_id": session_id,
        "result_id": result_id,
        "action": "result",
        "api_endpoint": "POST /api/v2/custom-query",
        "explanation": reply.get("explanation", ""),
        "warnings": reply.get("warnings", []),
        "repairs": reply.get("repairs", 0),
        "results": [{
            "label": p.label,
            "sql": p.display_sql(),
            "api_payload": p.api_payload(settings.page_size),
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
    await _run_plans(plans, payload["results"], convo)

    failed = [b for b in payload["results"] if b.get("error")]
    if failed and len(failed) == len(payload["results"]):
        payload["error"] = failed[0]["error"]
        payload["error_ref"] = failed[0].get("error_ref", "")

    # Queries that fanned out only because a join would distort the counts are
    # still one answer. Stitch them back together on the key they share — after
    # the rows are home, where an outer join is free and cannot skew a count.
    combined = combine.combine(payload["results"], plans)
    if combined:
        # The merged table's columns come from the blocks it merged, so its
        # headers are theirs too.
        combined["labels"] = collabels.merge(payload["results"])
        payload["combined"] = combined

    # Successes are logged too, not only failures. A query that runs and is
    # *wrong* — an invented pivot returning zero rows, a duration string
    # filtered as a date — leaves no trace otherwise, and that is the failure
    # mode worth reviewing after the fact.
    ref = querylog.record_answer(convo, payload, model=settings.active_model)
    activity.record(
        "answered", payload.get("explanation") or convo.question,
        session=session_id, model=settings.active_model,
        asked=convo.question,
        queries=[f"{b.get('label') or 'result'}: "
                 f"{b.get('count', 0)} {b.get('count_label', 'records')}"
                 f" · {b.get('elapsed_ms', 0)} ms"
                 + (f" · FAILED: {b['error']}" if b.get("error") else "")
                 for b in payload["results"]],
        sql="\n\n".join(b["sql"] for b in payload["results"]),
        repairs=payload.get("repairs") or None,
        detail_ref=ref)
    return JSONResponse(payload)


@app.post("/api/page")
async def page(req: PageRequest) -> JSONResponse:
    """One more page of the SAME answer — no regeneration, no model call.

    The rows the user is reading came from a query they confirmed. A page is
    that query again at a new offset, so the second page cannot quietly answer
    a differently-worded version of the question.
    """
    convo = SESSIONS.get(req.session_id)
    if not convo or not convo.plans:
        return _error("That session expired. Ask the question again.", 404)
    if req.offset < 0:
        return _error("Bad page.", 400)

    plans = convo.plan_sets.get(req.result_id) or convo.plans

    # Page ONE block, not all of them. A question that fanned out to four
    # queries has four independent pagers, and firing all four per click cost
    # four CRM round-trips — three of them at an offset nothing was asking for,
    # whose rows the browser then threw away. Each call is a second or more,
    # so this was most of the wait on a fan-out answer.
    wanted = range(len(plans)) if req.block < 0 else [req.block]
    if any(i >= len(plans) for i in wanted):
        return _error("That result is no longer on screen. Ask again.", 404)

    blocks, fired = [], []
    for i, p in enumerate(plans):
        block = {"label": p.label, "sql": p.display_sql(), "index": i,
                 "api_payload": p.api_payload(settings.page_size, req.offset)}
        blocks.append(block)
        if i in wanted:
            fired.append((p, block))

    await _run_plans([p for p, _ in fired], [b for _, b in fired], convo,
                     offset=req.offset)

    activity.record("page", f"rows from {req.offset + 1}",
                    session=req.session_id,
                    of=(fired[0][1].get("label") or "the result") if fired else "",
                    returned=[f"{b.get('returned', 0)} rows" for _p, b in fired])
    payload = {"session_id": req.session_id, "action": "page",
               "result_id": req.result_id, "offset": req.offset,
               "block": req.block, "results": blocks}
    ran = [b for _, b in fired]
    failed = [b for b in ran if b.get("error")]
    if failed and len(failed) == len(ran):
        payload["error"] = failed[0]["error"]
        payload["error_ref"] = failed[0].get("error_ref", "")
    # The merged table is page-1 material — it has no pager of its own, and
    # rebuilding it from one re-fetched block would misstate what merged.
    if req.block < 0:
        combined = combine.combine(blocks, plans)
        if combined:
            combined["labels"] = collabels.merge(blocks)
            payload["combined"] = combined
    return JSONResponse(payload)

async def _run_plans(plans, blocks, convo, offset: int = 0) -> None:
    """Fire each plan and fill its block in place.

    `offset` is what makes paging work: the same verified query, one page
    further in. Everything else — the join carried in select_param(), the
    GROUP BY smuggled into query, the user-id resolution on the way out — is
    identical to page 1, because page 2 must be the next slice of the answer
    the user confirmed rather than a fresh interpretation of the question.
    """
    for plan, block in zip(plans, blocks):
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
                limit=settings.page_size,
                offset=offset,
                aggregate=plan.aggregate,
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
                offset=offset,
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

        # Values as a person reads them: dropdown keys as the CRM's own labels
        # ("00" -> "00 - Decision Maker"), amounts grouped Indian-style with a
        # rupee sign, timestamps as dates. The plan, the payload and the log
        # keep the raw values, so nothing downstream is reasoning about text.
        rows = collabels.format_rows(rows, columns, plan, _index)

        block.update({
            "columns": columns,
            # The header the user reads. The SQL pane still shows the backend
            # name, because that is the query that ran — but nobody outside
            # the database calls it `product_sub_category`.
            "labels": collabels.for_columns(columns, plan, _index),
            "rows": rows,
            "count": result.count,
            "count_label": result.count_label,
            "returned": len(result.rows),
            "limit": result.limit,
            "offset": offset,
            "page_size": settings.page_size,
            # A full page means there is probably another; a short one is the
            # end. The API gives no reliable total for a grouped query, so
            # "is there more" is answered by asking for it, not by arithmetic.
            "has_more": len(result.rows) >= settings.page_size,
            "elapsed_ms": result.elapsed_ms,
        })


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

    # `generate` is only reachable here on an ALREADY-CONFIRMED conversation —
    # _police() downgrades a premature one to a summary. It happens when the
    # user picks a SECOND option from a clarification card still on screen
    # above a finished answer: the model correctly reads the new answer as a
    # changed parameter and goes straight to generating. Returned raw, that
    # was an unverified, unexecuted plan the browser could only print as JSON
    # — the query with no rows under it. Run it, like any other confirmed ask.
    if str(reply.get("action") or "").lower() == "generate":
        return await _generate_and_run(session_id, convo)

    convo.add("assistant", _echo(reply))
    action = str(reply.get("action") or "")
    if action == "clarify":
        activity.record("asked", reply.get("question", ""),
                        session=session_id, rung=reply.get("rung"),
                        why=reply.get("why"), options=reply.get("options"))
    elif action == "summarize":
        activity.record("plan", reply.get("summary", ""),
                        session=session_id, produces=reply.get("produces"),
                        filters=reply.get("filters"),
                        unresolved=reply.get("unresolved"))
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
