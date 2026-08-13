"""The B-C-A clarification ladder and SQL generation (handoff §2.1 / §2.2).

The four steps, enforced in code rather than trusted to the prompt:

  1. work out the role and business process behind the question
  2. climb the ladder one question at a time — C (missing parameter) before
     B (genuine fork between valid readings) before A (free-text escape)
  3. summarise exactly what will be produced, and wait
  4. generate only after explicit confirmation

The model proposes; this module decides. A `generate` reply that arrives
before the user has confirmed is downgraded to a summary, so the model cannot
talk its way past step 4.
"""
from __future__ import annotations

import json
import logging
import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Optional

import grounding
import schema_index as si
from config import settings
from count_fix import sanitize
from llm import LLMClient, LLMError
from sql_verify import verify

log = logging.getLogger("sanjay.bca")

MAX_CLARIFICATIONS = 4          # hard stop; never interrogate the user
MAX_REPAIR_ATTEMPTS = 2         # attempts to fix SQL the verifier rejects


ROUTER_SYSTEM = """You route business questions about a CRM to the modules that can answer them.

You will be given a catalogue of modules. Reply with JSON only:
{"modules": ["Lead", "Opportunity"], "reasoning": "one short sentence"}

The query engine reads ONE table per query and cannot join. So the module you
pick has to hold both the number being measured and the field the question
slices or filters by. A module that only names the subject is not enough.

Pick the module that owns the metric. Sales, revenue, deal value and won
business live on Opportunity — including when the question names a product,
because Opportunity carries its own product and amount fields. Do not add a
module as a join partner; there is no join to serve it.

Name more than one module only when the question covers genuinely separate
populations and each could be answered on its own. Prefer one. At most 3.
Use the exact module names from the catalogue."""


PLANNER_SYSTEM = """You are a careful CRM analyst for Enjay IT Solutions, a renewal-led multi-product cloud reseller. You turn business questions from non-technical staff into verified SQL.

# The schema is the only truth
You will be given verified schema detail. Every table, field, and WHERE value
you use MUST appear there. Never invent a field. If something you need is not
in the schema, ask (rung A) — do not guess.

Hard schema rules:
- Cross-module foreign keys live on PIVOT tables, never as columns on the module
  table. The schema block tells you the pivot name and the join.
- Custom fields ending in `_c` live on the `<table>_cstm` companion table.
- WHERE values must be the BACKEND KEY shown in the schema, never a display
  label. Using a label returns zero rows silently.
- COUNT(id), never COUNT(*). When the query has a JOIN, qualify it to the
  driving table: COUNT(l.id).
- No `*` anywhere. Alias every computed column with AS.
- Never use: INSERT, UPDATE, DELETE, DROP, ALTER, CREATE, TRUNCATE, UNION,
  INTO, SUBSTRING, HEX. No semicolons, no SQL comments. SELECT only.
- The API auto-filters the base table's `deleted_at IS NULL` and auto-joins the
  base `_cstm` table, so you may omit both. Pivot tables still need
  `AND <pivot>.deleted_at IS NULL` written in explicitly.
- Timestamps are UTC.

# How queries are executed — this is NOT ordinary SQL
The CRM runs queries through a restricted endpoint. You do NOT write a SELECT
statement. You supply the parts below and the app assembles them:

  table      one table only, e.g. "leads"
  select     a plain column list — NO `SELECT` keyword, NO `*`
             e.g. "leads.lead_source, COUNT(leads.id) AS total_leads"
  where      conditions WITHOUT the word WHERE. Omit if none.
  group_by   the column(s) to group by. Omit if not grouping.
  sort       the column or alias to sort by. Omit if not sorting.
  order_by   "ASC" or "DESC".

Hard limits of this endpoint — a query that breaks one of these fails:
- ONE table per query, plus its `_cstm` companion, which is joined for you.
  You CANNOT join two modules. If a question needs data from two modules,
  say so at rung A instead of trying — a pivot join is not possible here.
- A user id is NOT one of those cases. Group by and select `assigned_user_id`
  (or any `*_user_id`) exactly as you would any other column: the backend
  looks the ids up against the user list after the rows come back and shows
  the person's name beside each one. So "sales by user", "leads per owner"
  and the like are ordinary single-table questions. Do not warn about it, do
  not ask how to proceed, and never refuse the question for that reason.
- No subqueries, no UNION, no HAVING, no ORDER BY inside `where`.
- Aggregates without `group_by` collapse everything into a single row. If you
  aggregate per category, you MUST set `group_by`.

# The B-C-A ladder
Ask ONE question at a time, and prefer the cheapest rung that applies:
  C (floor)  — a required parameter is missing or ambiguous: date range,
               metric (count vs amount), scope. Use this first.
  B (fork)   — two or more valid readings exist. The fork must be NEUTRAL.
               Good: "By product, by person, or by timing?"
               Bad:  "Which product is dragging revenue down?"
  A (net)    — nothing else fits: free text, then re-parse against the schema.
Never lead. Never stack questions. Never ask about something the schema or the
question already settles.

# Your reply — JSON only, one of these three shapes

Ask a question:
{"action": "clarify", "rung": "C",
 "question": "Which period should I use?",
 "options": ["This month", "Last 30 days", "This year to date", "All time"],
 "why": "no period was given and the metric is time-sensitive"}

Ready to generate — state exactly what will be produced and stop:
{"action": "summarize",
 "summary": "Leads grouped by source, this year to date, showing total, converted, dead, and conversion %.",
 "produces": ["one row per lead_source", "counts and a percentage", "sorted by conversion % descending"],
 "filters": ["created_at within 2026", "deleted leads excluded"]}

Only after the user has confirmed — parts, never a SELECT statement:
{"action": "generate",
 "table": "leads",
 "select": "leads.lead_source, COUNT(leads.id) AS total_leads",
 "where": "leads.created_at >= '2026-01-01 00:00:00'",
 "group_by": "leads.lead_source",
 "sort": "total_leads",
 "order_by": "DESC",
 "explanation": "one plain-English sentence about what this returns"}

Choose `summarize` when you have enough to proceed. Do not ask a question you
could answer from the schema."""


@dataclass
class QueryPlan:
    """The parts of a query, plus how they map onto the API's parameters.

    The endpoint has no `group_by` parameter. GROUP BY only takes effect when
    appended to the `query` (WHERE) text, and only when something precedes it
    — a bare `GROUP BY ...` is a syntax error. Hence the `1=1` filler.
    """

    table: str
    select: str
    where: str = ""
    group_by: str = ""
    sort: str = ""
    order_by: str = "DESC"

    @property
    def grouped(self) -> bool:
        return bool(self.group_by)

    def query_param(self) -> str:
        """The `query` value to send: conditions, with GROUP BY smuggled in."""
        if not self.group_by:
            return self.where
        head = self.where or "1=1"
        return f"{head} GROUP BY {self.group_by}"

    def display_sql(self) -> str:
        """Readable SQL for the user and for the verifier. Never sent as-is."""
        parts = [f"SELECT {self.select}", f"FROM {self.table}"]
        if self.where:
            parts.append(f"WHERE {self.where}")
        if self.group_by:
            parts.append(f"GROUP BY {self.group_by}")
        if self.sort:
            parts.append(f"ORDER BY {self.sort} {self.order_by or 'DESC'}")
        return "\n".join(parts)

    def api_payload(self, limit: int = 0, offset: int = 0) -> dict:
        """The exact body POSTed to /api/v2/custom-query.

        Mirrors what `SangamCRMClient.custom_query` assembles, so the UI can
        show the user the real request rather than a reconstruction of it.
        """
        rest: dict = {"select": self.select}
        query = self.query_param()
        if query:
            rest["query"] = query
        if self.sort:
            rest["sort"] = self.sort
            rest["order_by"] = self.order_by or "DESC"
        rest["limit"] = limit
        rest["offset"] = offset
        return {"rest_data": rest}

    @classmethod
    def from_reply(cls, reply: dict) -> "QueryPlan":
        def text(key: str) -> str:
            return str(reply.get(key) or "").strip().rstrip(";").strip()

        table = text("table")
        select = text("select")
        if not table or not select:
            raise LLMError("The model did not supply a table and column list.")

        order = text("order_by").upper()
        return cls(
            table=table,
            # a model that ignores the contract and sends "SELECT x" still works
            select=re.sub(r"^\s*SELECT\s+", "", select, flags=re.I),
            where=re.sub(r"^\s*WHERE\s+", "", text("where"), flags=re.I),
            group_by=re.sub(r"^\s*GROUP\s+BY\s+", "", text("group_by"), flags=re.I),
            sort=text("sort"),
            order_by=order if order in ("ASC", "DESC") else "DESC",
        )


@dataclass
class Turn:
    role: str          # "user" | "assistant"
    content: str


@dataclass
class Conversation:
    """One question's journey from plain English to rows."""

    question: str = ""
    modules: list = field(default_factory=list)
    turns: list = field(default_factory=list)
    clarifications: int = 0
    # Every question put to the user, in order. Kept so that when the ladder
    # runs out we can say WHICH things are still unsettled instead of asking
    # for a confirmation with nothing behind it.
    asked: list = field(default_factory=list)
    confirmed: bool = False
    summary: dict = field(default_factory=dict)
    schema_block: str = ""

    def add(self, role: str, content: str) -> None:
        self.turns.append(Turn(role, content))

    def as_messages(self) -> list:
        return [{"role": t.role, "content": t.content} for t in self.turns]


VALID_RUNGS = ("C", "B", "A")


def _rung(value) -> str:
    """The ladder rung, or '?' if the model did not give a usable one.

    The rung drives the chip the user reads above the question, so quietly
    calling an unlabelled question 'C' puts wrong words on screen. '?' is
    honest and shows up in the log as drift.
    """
    rung = str(value or "").strip().upper()
    if rung in VALID_RUNGS:
        return rung
    log.warning("clarify came back with rung %r — not one of %s",
                value, "/".join(VALID_RUNGS))
    return "?"


def _one_question(text: str) -> str:
    """Keep the first question. Stage 1 allows exactly one at a time.

    Stacking is a [MODEL] rule that nothing used to check, so a two-part
    question reached the user and they could only answer half of it.
    """
    if text.count("?") <= 1:
        return text
    first = text.split("?", 1)[0].strip() + "?"
    log.warning("clarify stacked %d questions; kept the first", text.count("?"))
    return first


def _describes(reply: dict) -> list:
    """Plain-English lines for what the generated query would produce."""
    out = []
    select = str(reply.get("select") or "").strip()
    group_by = str(reply.get("group_by") or "").strip()
    if group_by:
        out.append(f"one row per {group_by.split('.')[-1]}")
    if select:
        out.append(f"columns: {select}")
    if reply.get("sort"):
        order = str(reply.get("order_by") or "DESC").upper()
        out.append(f"sorted by {reply['sort']} {order}")
    return out


def _filters(reply: dict) -> list:
    """The conditions the query would apply, one per line."""
    where = str(reply.get("where") or "").strip()
    if not where:
        return ["no filter — all records"]
    return [part.strip() for part in re.split(r"\s+AND\s+", where, flags=re.I)
            if part.strip()]


class Planner:
    def __init__(self, llm: LLMClient, idx: si.SchemaIndex):
        self.llm = llm
        self.idx = idx
        self._catalog = grounding.catalog(idx)

    # ---- stage 1: which modules? ----------------------------------------

    async def pick_modules(self, question: str) -> list:
        reply = await self.llm.complete_json(
            ROUTER_SYSTEM,
            [{"role": "user", "content":
              f"Modules available:\n{self._catalog}\n\nQuestion: {question}"}],
            max_tokens=800,
            model=settings.llm_router_model,   # cheap model if one is set
        )
        picked = grounding.resolve_modules(self.idx, reply.get("modules") or [])
        if not picked:
            raise LLMError("I could not match that question to any CRM module. "
                           "Try naming the record type — leads, opportunities, "
                           "contracts, accounts.")
        # Only one table is ever queried, so extra modules are schema the
        # query can never use — pure prompt cost on every planner turn.
        return picked[:3]

    # ---- stage 2: clarify, summarise, generate ---------------------------

    async def step(self, convo: Conversation) -> dict:
        """Advance the conversation by one model turn."""
        if not convo.modules:
            convo.modules = await self.pick_modules(convo.question)
            convo.schema_block = grounding.describe(self.idx, convo.modules)

        system = (f"{PLANNER_SYSTEM}\n\n"
                  f"{_today_block()}\n\n"
                  f"# Verified schema — the only tables and fields that exist\n"
                  f"{convo.schema_block}")

        # The system prompt is held byte-identical for the whole session. It
        # carries the schema block, which is the most expensive thing we send,
        # and caching is a prefix match — editing it mid-conversation throws
        # away the cached copy on the later turns. So anything that varies by
        # turn rides at the END of the message list, after the cached prefix.
        messages = convo.as_messages()
        if convo.confirmed:
            messages = messages + [{"role": "user", "content":
                "The summary is confirmed. Reply with action 'generate' and "
                "nothing else."}]
        elif convo.clarifications >= MAX_CLARIFICATIONS:
            messages = messages + [{"role": "user", "content":
                "You have asked enough questions. Reply with action "
                "'summarize', stating any assumption you made."}]

        reply = await self.llm.complete_json(system, messages)
        return self._police(reply, convo)

    def _police(self, reply: dict, convo: Conversation) -> dict:
        """Enforce Stage 1 in code, not in hope.

        Everything here is a backstop for a rule the model is also told. Each
        one fires silently by design — but it must never hand the user an
        empty summary, because a confirmation with nothing behind it is an
        assumption wearing a confirm button.
        """
        action = str(reply.get("action") or "").lower()

        if action == "generate" and not convo.confirmed:
            # The model skipped the summary. Downgrade rather than obey — and
            # keep the parts it already worked out, so the user is confirming
            # something they can actually read.
            return {
                "action": "summarize",
                "summary": reply.get("explanation")
                           or "Run the query prepared for this question.",
                "produces": _describes(reply),
                "filters": _filters(reply),
                "note": "Confirm before this runs.",
            }

        if action == "clarify":
            question = str(reply.get("question") or "").strip()

            if convo.clarifications >= MAX_CLARIFICATIONS:
                # Out of questions, not out of honesty: say what is settled and
                # name what is not. Never assume the answer (founder ruling,
                # 13 Aug 2026 — see query-generation-rules/ Stage 1).
                unresolved = convo.asked[-1:] + ([question] if question else [])
                return {
                    "action": "summarize",
                    "summary": "I have asked as much as I should. Here is what "
                               "I can run with what you have told me.",
                    "produces": [], "filters": [],
                    "unresolved": [u for u in unresolved if u],
                    "needs_input": True,
                }

            convo.clarifications += 1
            reply["question"] = _one_question(question) or question
            reply["rung"] = _rung(reply.get("rung"))
            reply.setdefault("options", [])
            if reply["question"]:
                convo.asked.append(reply["question"])
            return reply

        if action == "summarize":
            convo.summary = reply
            return reply

        if action == "generate":
            return reply

        raise LLMError("The model replied with an unrecognised action.")

    # ---- verification + repair -------------------------------------------

    async def generate_verified(self, convo: Conversation) -> dict:
        """Generate SQL and hold it against the schema before it is fired.

        Findings are fed back to the model rather than shown to the user; only
        a clean query (or an honest failure) leaves this method.
        """
        for attempt in range(MAX_REPAIR_ATTEMPTS + 1):
            reply = await self.step(convo)
            if str(reply.get("action")).lower() != "generate":
                return reply           # model asked something instead

            plan = QueryPlan.from_reply(reply)
            plan.select = sanitize(plan.select)     # COUNT(*) -> COUNT(id), no ';'
            display = plan.display_sql()

            findings = verify(display, self.idx)
            errors = [f for f in findings if f.level == "ERROR"]
            errors += _endpoint_errors(plan, self.idx)
            warnings = [f for f in findings if f.level == "WARN"]

            if not errors:
                return {
                    "action": "generate",
                    "plan": plan,
                    "sql": display,
                    "explanation": reply.get("explanation", ""),
                    "warnings": [f.message for f in warnings],
                    "repairs": attempt,
                }

            if attempt == MAX_REPAIR_ATTEMPTS:
                break

            convo.add("assistant", json.dumps({"action": "generate",
                                               "table": plan.table,
                                               "select": plan.select}))
            convo.add("user", _repair_prompt(errors))

        raise LLMError(
            "I could not produce a query that passes schema verification. "
            "The question may need a field that does not exist in the CRM.")


AGGREGATE = re.compile(r"\b(COUNT|SUM|AVG|MIN|MAX)\s*\(", re.I)
COLUMN_REF = re.compile(r"\b([A-Za-z_][A-Za-z0-9_]*)\.[A-Za-z_][A-Za-z0-9_]*")


def _endpoint_errors(plan: QueryPlan, idx) -> list:
    """Checks specific to this endpoint, on top of the schema verifier."""
    from sql_verify import Finding

    out = []

    # The trap: an aggregate with no GROUP BY collapses the whole filtered set
    # into one row and pairs it with an arbitrary value for the other columns.
    # It returns HTTP 200 with plausible-looking, wrong numbers.
    if not plan.group_by and AGGREGATE.search(plan.select):
        plain = [c.strip() for c in _split_columns(plan.select)
                 if not AGGREGATE.search(c)]
        if plain:
            out.append(Finding(
                "ERROR", "aggregate-without-group-by",
                f"`{plan.select}` mixes an aggregate with plain column(s) "
                f"({', '.join(plain)}) but sets no group_by.",
                "the endpoint would return one row of wrong numbers without "
                "erroring — set group_by, or select only the aggregate."))

    # One table only: the endpoint cannot join.
    tables = {t.lower() for t in COLUMN_REF.findall(
        " ".join([plan.select, plan.where, plan.group_by]))}
    base = plan.table.lower()
    extra = {t for t in tables
             if t != base and t != f"{base}_cstm" and idx.table_exists(t)}
    if extra:
        out.append(Finding(
            "ERROR", "join-not-supported",
            f"the query references {', '.join(sorted(extra))} as well as "
            f"{plan.table}.",
            "this endpoint cannot join two modules — answer from one table, "
            "or tell the user the question needs a join it cannot do."))

    for bad, why in (("HAVING", "HAVING returns a gateway error"),
                     ("ORDER BY", "ORDER BY inside the conditions is a 500 — "
                                  "use the sort field"),
                     ("SELECT", "subqueries are blocked")):
        if re.search(rf"\b{bad}\b", plan.where, re.I):
            out.append(Finding("ERROR", "unsupported-clause",
                               f"`{bad}` appears in the conditions.", why))
    return out


def _split_columns(select: str) -> list:
    """Split a column list on commas that are not inside parentheses."""
    cols, depth, current = [], 0, []
    for ch in select:
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
        if ch == "," and depth == 0:
            cols.append("".join(current))
            current = []
        else:
            current.append(ch)
    cols.append("".join(current))
    return [c for c in cols if c.strip()]


def _today_block() -> str:
    """Without this the model guesses the year — CRM timestamps are UTC."""
    now = datetime.now(timezone.utc)
    year, month = now.year, now.month
    q_start = ((month - 1) // 3) * 3 + 1
    return (
        "# Today\n"
        f"Current UTC date: {now:%Y-%m-%d}. CRM timestamps are UTC — resolve every\n"
        "relative period against this date, never against your training cutoff.\n"
        f"  this month     = {year}-{month:02d}-01 to now\n"
        f"  this year (YTD) = {year}-01-01 to now\n"
        f"  this quarter   = {year}-{q_start:02d}-01 to now\n"
        f"  last 30 days   = created_at >= NOW() - INTERVAL 30 DAY"
    )


def _repair_prompt(errors: list) -> str:
    lines = "\n".join(f"- {f.message} {f.hint}".strip() for f in errors)
    return ("That SQL failed verification against the schema:\n"
            f"{lines}\n\n"
            "Fix it using only tables and fields from the schema block above. "
            "Reply with action 'generate' and the corrected SQL.")
