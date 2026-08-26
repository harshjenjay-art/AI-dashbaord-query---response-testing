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
import grounding                                                  # noqa: E402
import labels as collabels                                  # noqa: E402
import querylog                                                   # noqa: E402
# reports.py stays for the custom path's parameter grounding — the core
# report path no longer walks parameters at all (v3.29).
import views as viewlib                                       # noqa: E402
import roles                                                      # noqa: E402
import mod_loop                                                   # noqa: E402
import periods                                                    # noqa: E402
import report_definitions as rd                                   # noqa: E402
import resolve                                                    # noqa: E402
import router as routerlib                                        # noqa: E402
import trial                                                      # noqa: E402

log = logging.getLogger("sanjay")
logging.basicConfig(level=logging.INFO,
                    format="%(asctime)s  %(levelname)-5s  %(message)s")

app = FastAPI(title="Sanjay — CRM question to SQL")

STATIC = os.path.join(HERE, "static")
app.mount("/static", StaticFiles(directory=STATIC), name="static")

# Prototype-scale state: one process, in memory, lost on restart.
SESSIONS: dict = {}
# The cards last put on each role's screen, so a click can be resolved back to
# the report it was made from rather than trusting the browser to send the
# whole thing back.
CARDS: dict = {}
# session id -> the ReportState on screen. A modification changes THIS; it does
# not start a new report (v3.30).
REPORTS: dict = {}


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

    # The boot gate. A report naming a field the CRM does not have, or
    # filtering on a value it has never held, is a promise that cannot be kept
    # — and it should fail here, at start, rather than at four in the
    # afternoon in front of whoever clicked it.
    problems = rd.validate_all(_index)
    if problems:
        for problem in problems:
            log.error("report definition rejected: %s", problem)
        raise RuntimeError("Report definitions failed schema validation:\n"
                           + "\n".join(problems))
    log.info("report definitions: %d reports validated clean",
             len(rd.ALL_REPORTS))

    fields = sum(len(m.fields) for m in _index.modules.values())
    activity.record("start", "Sanjay started",
                    reports=f"{len(rd.ALL_REPORTS)} validated",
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
    # browser, so "me" cannot be inferred — it has to be told to us.
    person: str = ""
    refresh: bool = False


class CardRequest(BaseModel):
    """A click on one of the five cards. No parameters — that is the point."""

    card_id: str
    role: str = ""
    department: str = "sales"
    person: str = ""
    # Set only by the router, when the question named a window or a value.
    period: str = ""
    filters: list = []


class ModifyRequest(BaseModel):
    session_id: str
    text: str = ""
    # The answer to an [Add here] / [Switch] or period question, when one was
    # put up. Everything else arrives as plain text.
    choice: str = ""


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
    # Never cached. The whole interface is this one file, so a browser holding
    # an old copy shows an old tool — and the person reloading has no way to
    # tell that from a change that did not work. Costs nothing at one file
    # served locally, and removes a whole class of "I already fixed that".
    return FileResponse(
        os.path.join(STATIC, "index.html"),
        headers={"Cache-Control": "no-store, must-revalidate"})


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
    """Who is asking — and the five things worth their attention.

    Three of the five are this role's job, written down in
    `report_definitions` so the card and the report cannot drift apart. The
    other two are found by looking at the live CRM: patterns nobody would have
    thought to ask for. Each card is a finished report — clicking it builds,
    with no questions in between.
    """
    role = roles.role_key(req.role)
    department = roles.department_key(req.department)
    person = req.person.strip()

    if not roles.DEPARTMENTS[department]["live"]:
        return _error(f"{roles.DEPARTMENTS[department]['label']} reports are "
                      f"not ready yet. Kindly pick Sales for now.", 400)

    found = await viewlib.cards(role, _crm if settings.ready else None,
                                _index, refresh=req.refresh, person=person)
    if not found:
        return _error("No reports could be prepared for this role just now.",
                      400)

    CARDS[_profile_key(role, department, person)] = found
    activity.record("profile", f"{roles.ROLES[role]['label']}, "
                               f"{roles.DEPARTMENTS[department]['label']}",
                    person=person or None, cards=len(found))
    activity.record("suggested", f"{len(found)} picked from the pool",
                    role=roles.ROLES[role]["label"],
                    picked=[f"{c['name']} [{c['stage']}]" for c in found])
    return JSONResponse({
        "action": "cards", "cards": found,
        "role": role, "role_label": roles.ROLES[role]["label"],
        "department": department, "person": person,
    })


@app.post("/api/card")
async def open_card(req: CardRequest) -> JSONResponse:
    """A clicked card, straight to tables. No parameter card, no confirmation.

    Every choice that would change a number has already been made — in the
    report definition, visible in the header as what was assumed. If any of it
    is wrong the person says so in the chat box underneath and it changes in
    place (v3.30), which is a far cheaper way to be wrong than five questions
    before anything appears.
    """
    role = roles.role_key(req.role)
    department = roles.department_key(req.department)
    person = req.person.strip()

    state = viewlib.state_for(req.card_id, role, person=person,
                              idx=_index)
    if not state:
        return _error("That report is no longer on the list. Kindly pick "
                      "your role again.", 404)

    if req.period:
        found = periods.window(req.period)
        if found:
            state.period = found[0]
    for item in (req.filters or []):
        if isinstance(item, dict) and item.get("field") and item.get("values"):
            state.active_filters[str(item["field"])] = list(item["values"])
            state.modification_history.append(", ".join(
                str(v) for v in item["values"]))

    session_id = uuid.uuid4().hex
    REPORTS[session_id] = state
    activity.record("report", viewlib.describe(state), session=session_id,
                    role=roles.ROLES[role]["label"], person=person or None,
                    card=req.card_id)
    return await _build_report(session_id, state)


@app.post("/api/modify")
async def modify(req: ModifyRequest) -> JSONResponse:
    """Change the report that is already on screen — in place, not a new one."""
    state = REPORTS.get(req.session_id)
    if not state:
        return _error("That report is no longer open. Kindly pick it again.",
                      404)

    if req.choice and state.pending:
        outcome = mod_loop.resolve_pending(state, req.choice, _index)
    elif req.choice and periods.window(req.choice):
        outcome = mod_loop.apply(state, {"intent": "change_period",
                                         "period": req.choice}, _index)
    else:
        text = (req.text or req.choice).strip()
        if not text:
            return _error("Tell me what you would like changed.", 400)
        if text.lower() in ("keep going", "carry on"):
            return await _report_payload(req.session_id, state,
                                         say="Carrying on.")
        if text.lower().startswith("reset"):
            outcome = mod_loop.apply(state, {"intent": "reset"}, _index)
        else:
            try:
                # The catalog goes with it. Without the field list the model
                # proposed `opportunities.industry` — a real-sounding field
                # that lives on accounts and leads, never on deals — and the
                # validator had to refuse a table the person could reasonably
                # have expected.
                intent = await mod_loop.classify(
                    text, state, _index, _llm,
                    f"{roles.BUSINESS_CONTEXT}\n\n"
                    f"# What this CRM holds\n{grounding.catalog(_index)}")
            except LLMError as exc:
                ref = errlog.record("modify", str(exc), exc=exc, text=text)
                return _error(f"{exc} (logged as {ref})", 400, ref)
            outcome = mod_loop.apply(state, intent, _index)

    activity.record("modified", req.text or req.choice,
                    session=req.session_id, became=state.title(),
                    result=outcome.get("say") or outcome.get("ask", {}).get(
                        "question", ""))

    # "That is a different report" — hand it back to the router rather than
    # bending this one into something it is not.
    if outcome.get("route"):
        return JSONResponse({"session_id": req.session_id,
                             "action": "route",
                             "question": req.text or req.choice})

    if outcome.get("refire"):
        # A build settles whatever the last few questions were about, so the
        # ladder starts again from zero for the next thing they ask.
        state.clarifier_count = 0
        return await _build_report(req.session_id, state,
                                   say=outcome.get("say", ""),
                                   ask=outcome.get("ask"))
    # Never silence (§8.7.5): every modification comes back as a build, a
    # question, a set of shapes to pick from, or an honest "cannot". A handler
    # that returned nothing at all is a bug, and the person would be left
    # looking at an unchanged report wondering if their words landed.
    if not (outcome.get("say") or outcome.get("ask")):
        outcome = mod_loop.unclear(state)
    return await _report_payload(req.session_id, state,
                                 say=outcome.get("say", ""),
                                 ask=outcome.get("ask"))


# ---------------------------------------------------------------------------
# building a report: generate what is dirty, fire it, lay it out
# ---------------------------------------------------------------------------

async def _build_report(session_id: str, state, say: str = "",
                        ask: dict = None) -> JSONResponse:
    """Re-run only the tables that changed, then render the whole screen.

    A period or filter change touches every table; adding one table touches
    one. Regenerating all six either way cost a model call and six CRM
    round-trips to answer "hide the by-stage table".
    """
    wanted = list(state.dirty)
    if wanted:
        convo = SESSIONS.get(session_id) if state.asking else None
        if convo is None:
            convo = viewlib.seed(state, only=wanted, idx=_index)
            SESSIONS[session_id] = convo
        state.asking = False
        try:
            convo.confirmed = True
            reply = await _planner.generate_verified(convo)
        except LLMError as exc:
            ref = errlog.record("generate", str(exc), exc=exc,
                                question=state.question, report=state.title(),
                                tables=wanted,
                                last_attempt=getattr(exc, "last_sql", ""),
                                findings=getattr(exc, "findings", []))
            return _error(f"{exc} (logged as {ref})", 400, ref)

        if str(reply.get("action")).lower() != "generate":
            # Almost always a name the CRM holds several of — "Aditya" matches
            # seven people, and no default is honest there. The question is
            # legitimate, so it is asked; `report` marks it as belonging to a
            # report that is mid-build, so the answer comes back through
            # /api/reply into _build_report and the dashboard survives.
            state.dirty = wanted
            state.asking = True
            return JSONResponse({"session_id": session_id,
                                 "report": state.title(), **reply})

        plans = reply["plans"]
        matched = _match_plans(plans, wanted)
        blocks = [{"label": p.label, "sql": p.display_sql(),
                   "api_payload": p.api_payload(settings.page_size)}
                  for p in plans]
        if settings.ready:
            await _run_plans(plans, blocks, convo)

        for plan, block, label in zip(plans, blocks, matched):
            block["label"] = label
            block["repairs"] = reply.get("repairs", 0)
            state.plans[label] = plan
            state.blocks[label] = block
        state.dirty = []
        querylog.record_answer(convo, {"results": blocks,
                                       "explanation": state.title()},
                               model=settings.active_model)
        activity.record(
            "answered", state.title(), session=session_id,
            model=settings.active_model, asked=state.question,
            queries=[f"{b.get('label')}: {b.get('count', 0)} "
                     f"{b.get('count_label', 'records')} · "
                     f"{b.get('elapsed_ms', 0)} ms"
                     + (f" · FAILED: {b['error']}" if b.get("error") else "")
                     for b in blocks],
            sql="\n\n".join(b["sql"] for b in blocks),
            repairs=reply.get("repairs") or None)

    return await _report_payload(session_id, state, say=say, ask=ask)


def _match_plans(plans: list, wanted: list) -> list:
    """Each plan back to the table it was written for.

    The planner is told to carry each label verbatim and almost always does;
    when it does not, position is the honest fallback — the tables were listed
    in order and it produced them in order.
    """
    left = list(wanted)
    out = []
    for i, plan in enumerate(plans):
        label = str(plan.label or "")
        hit = next((w for w in left if w.lower() == label.lower()), None)
        if hit is None:
            hit = next((w for w in left
                        if w.lower() in label.lower()
                        or label.lower() in w.lower()), None)
        if hit is None:
            hit = left[0] if left else (label or f"Table {i + 1}")
        if hit in left:
            left.remove(hit)
        out.append(hit)
    return out


# A column holding text this long makes a table wide whatever its column count
# — account names and deal names are what actually force the horizontal scroll.
LONG_TEXT = 30
WIDE_COLUMNS = 6
PACK = 3                  # narrow tables per row at the widest viewport


def _layout_for(metric, block: dict) -> str:
    """Half-width or full — the definition decides, or the shape does."""
    if metric.layout_hint in ("wide", "narrow"):
        return metric.layout_hint
    columns = block.get("columns") or []
    rows = block.get("rows") or []
    if len(columns) > WIDE_COLUMNS:
        return "wide"
    # Any column carrying long text: a five-column table of account names
    # needs the full width just as much as a nine-column one does.
    for column in columns:
        if any(len(str(row.get(column) or "")) > LONG_TEXT for row in rows[:20]):
            return "wide"
    return "narrow"


def compose_rows(tables: list) -> list:
    """Pack the tables into rows — no half-empty ones, ever (v1.3 §8A.3).

    Walking in definition order and never breaking an aspect group: a wide
    table takes a row to itself, narrow tables pack up to three, and a narrow
    table left without a companion is promoted to full width rather than being
    left sitting beside white space.

    Returns rows, each carrying its own column count so the browser can lay it
    out with `repeat(N, 1fr)` — mathematically equal widths, not whatever the
    content happens to want.
    """
    rows, pending, group = [], [], None

    def flush() -> None:
        """Whatever narrow tables are waiting become a row."""
        if pending:
            rows.append({"group": group, "cols": len(pending),
                         "tables": list(pending)})
            pending.clear()

    for table in tables:
        # Groups never interleave: a new group starts a new row even if the
        # last one had room.
        if table["group"] != group:
            flush()
            group = table["group"]
        if table["layout"] == "wide":
            flush()
            rows.append({"group": group, "cols": 1, "tables": [table]})
            continue
        pending.append(table)
        if len(pending) == PACK:
            flush()
    flush()
    return rows


async def _report_payload(session_id: str, state, say: str = "",
                          ask: dict = None) -> JSONResponse:
    """The dashboard: header, a grid of tables, then the queries underneath.

    Tables are the answer; the queries are the receipt (v3.31). The grid keeps
    tables that belong together next to each other, and the SQL folds away
    into one place at the bottom instead of sitting between every table and
    the next.
    """
    # The pager re-fires the SAME verified query at a new offset, addressing it
    # by its position in the grid. So the plan list is rebuilt HERE, next to the
    # grid, every time — not only when something was regenerated. Dropping a
    # table re-fires nothing but does renumber every table after it, and a
    # stale plan list meant page two of one table arriving under another.
    laid, queries, plans = [], [], []
    for metric in state.current_metrics:
        block = state.blocks.get(metric.label)
        if not block:
            continue
        table = {
            "label": metric.label,
            "shows": metric.shows,
            "group": metric.aspect_group or metric.label,
            "layout": _layout_for(metric, block),
            "columns": block.get("columns") or [],
            "labels": block.get("labels") or [],
            "rows": block.get("rows") or [],
            "count": block.get("count", 0),
            "count_label": block.get("count_label", "records"),
            "returned": block.get("returned", 0),
            "offset": block.get("offset", 0),
            "has_more": block.get("has_more", False),
            "elapsed_ms": block.get("elapsed_ms", 0),
            "error": block.get("error", ""),
            "error_ref": block.get("error_ref", ""),
        }
        laid.append(table)
        plans.append(state.plans[metric.label])
        queries.append({
            "label": metric.label,
            "sql": block.get("sql", ""),
            "api_payload": block.get("api_payload"),
            "elapsed_ms": block.get("elapsed_ms", 0),
            "verified": not block.get("error"),
        })

    convo = SESSIONS.get(session_id)
    if convo is not None:
        convo.plans = plans

    grid = compose_rows(laid)
    payload = {
        "session_id": session_id,
        "action": "report",
        "report_id": state.source_report_id,
        "title": state.name,
        "modifications": list(state.modification_history),
        "full_title": state.title(),
        "period_label": periods.short(state.period),
        "period_full": state.period_full(),
        "defaults_summary": state.summary_line(),
        "question": state.question,
        "grid": grid,
        "queries": queries,
        "say": say,
        "api_endpoint": "POST /api/v2/custom-query",
    }
    # Every table empty is a fact, and usually a surprising one — a rep with
    # no deals at all, a filter that matches nothing. Said once at the top, it
    # is an answer; left as five silent empty tables it reads like a fault.
    ran = [t for t in laid if not t["error"]]
    if ran and not any(t["rows"] for t in ran):
        payload["empty"] = (
            "Every one of these tables ran properly and came back with no "
            "records. Nothing here matches "
            + (state.summary_line() or "these conditions")
            + f" for {periods.short(state.period)}.")

    if ask:
        payload["ask"] = ask
    if not settings.ready:
        payload["error"] = ("Queries generated and verified, but the CRM is "
                            "not configured — add credentials to .env to run "
                            "them.")
    return JSONResponse(payload)


@app.post("/api/ask")
async def ask(req: AskRequest) -> JSONResponse:
    """A typed question — matched to a report first, asked about only if it must.

    The five cards on this person's screen already answer most of what gets
    typed into the box under them. Sending every question down the B-C-A ladder
    meant four questions to reach a report that was already on the page. So the
    question is matched against those cards; only one that matches nothing
    falls through to the ladder, which is unchanged.

    Superseded here: the `_is_broad()` word-list that used to decide whether a
    question was a topic. The router judges the question against the actual
    reports, which is the thing the word list was standing in for.
    """
    question = req.question.strip()
    if not question:
        return _error("Type a question first.", 400)

    role = roles.role_key(req.role)
    department = roles.department_key(req.department)
    person = req.person.strip()
    known = CARDS.get(_profile_key(role, department, person)) or []

    if req.role and known:
        decision = await routerlib.route(question, known, _index, _llm,
                                         roles.BUSINESS_CONTEXT)
        activity.record("question", question, session="",
                        routed=decision.get("action"),
                        to=decision.get("card_id") or None)

        if decision["action"] == "report":
            return await open_card(CardRequest(
                card_id=decision["card_id"], role=role, department=department,
                person=decision.get("person") or person,
                period=decision.get("period", ""),
                filters=decision.get("filters") or []))

        if decision["action"] == "choose":
            return JSONResponse({
                "action": "cards", "cards": decision["cards"],
                "ask": question, "role": role, "person": person,
                "department": department,
                "role_label": roles.ROLES[role]["label"],
                "say": "Two of these fit what you asked. Which did you mean?"})

        if decision["action"] == "period":
            return JSONResponse({
                "action": "period", "card_id": decision["card_id"],
                "question": "Which period would you like this for?",
                "options": decision["options"], "ask": question,
                "role": role, "department": department, "person": person})

    # Nothing on the screen answers this. The ladder is still the right tool
    # for a question the reports were never written for.
    session_id = req.session_id or uuid.uuid4().hex
    convo = Conversation(question=question)
    convo.add("user", question)
    convo.role = role
    convo.person = person
    SESSIONS[session_id] = convo

    activity.record("question", question, session=session_id, routed="custom")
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

    # A report mid-build asked something it genuinely could not decide. The
    # answer belongs to that report, so it goes back where it came from —
    # otherwise the dashboard would be replaced by the plain linear answer the
    # chat box produces.
    state = REPORTS.get(req.session_id)
    if state:
        return await _build_report(req.session_id, state)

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
