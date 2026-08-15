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

import dataclasses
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
MAX_MODULES = 4                 # schema blocks in the prompt, not tables per query
MAX_QUERIES = 4                 # live API calls one confirmed question may fan out to


ROUTER_SYSTEM = """You route business questions about a CRM to the modules that can answer them.

You will be given a catalogue of modules. Reply with JSON only:
{"modules": ["Lead", "Opportunity"], "reasoning": "one short sentence"}

Pick the module that owns the metric — the number being measured. Sales,
revenue, deal value and won business live on Opportunity, including when the
question names a product, because Opportunity carries its own product and
amount fields.

The engine CAN join, so also name any module holding a field the question
needs but the metric's module does not. Geography is the common case: a
question about sales by state or city needs Account as well as Opportunity,
because Opportunity's own city/state columns are empty.

Keep it to what the question needs — every extra module costs schema detail
on every later turn. At most 4.

You may be run again mid-conversation on the user's answers rather than their
opening question, because an answer often names a record type the question
never did ("total leads, converted leads" answering "sales person wise
performance"). Route the text you are given on its own terms.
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
- No `*` anywhere — including MULTIPLICATION. The API scans the select for the
  `*` character, so `x * 100` is rejected as a wildcard (422). Divide by the
  reciprocal instead: a percentage is `ROUND(COUNT(a.id) / 0.01 / COUNT(b.id), 2)`,
  not `COUNT(a.id) * 100 / COUNT(b.id)`.
- Alias every computed column with AS.
- Never use: INSERT, UPDATE, DELETE, DROP, ALTER, CREATE, TRUNCATE, UNION,
  INTO, SUBSTRING, HEX. No semicolons, no SQL comments. SELECT only.
- The API auto-filters the base table's `deleted_at IS NULL` and auto-joins the
  base `_cstm` table, so you may omit both. Pivot tables still need
  `AND <pivot>.deleted_at IS NULL` written in explicitly.
- Timestamps are UTC.

# How queries are executed — this is NOT ordinary SQL
The CRM runs queries through a restricted endpoint. You do NOT write a SELECT
statement. You supply the parts below and the app assembles them:

  table      the base table, e.g. "leads"
  join       optional, e.g. "JOIN users AS u ON u.id = leads.assigned_user_id"
  select     a plain column list — NO `SELECT` keyword, NO `*`
             e.g. "leads.lead_source, COUNT(leads.id) AS total_leads"
  where      conditions WITHOUT the word WHERE. Omit if none.
  group_by   the column(s) to group by. Omit if not grouping.
  sort       the column or alias to sort by. Omit if not sorting.
  order_by   "ASC" or "DESC".

Hard limits of this endpoint — a query that breaks one of these fails:
- You may JOIN as many tables as the question needs. Put them in `join`,
  never in `select`:
    "join": "JOIN users ON users.id = leads.assigned_user_id"
  Rules for a join:
    * every ON column must be a REAL column. A field the schema calls a PIVOT
      relationship is NOT a column — MySQL rejects it in an ON clause.
    * qualify every column — an unqualified name that exists on two joined
      tables is rejected as ambiguous.
    * every joined table needs `AND <table>.deleted_at IS NULL` in its ON
      clause. Only the base table gets it automatically, and a pivot without
      it silently counts deleted links.

  CROSS-MODULE FIELDS GO THROUGH THE PIVOT, IN TWO HOPS. When the schema says
  a field lives on a pivot, join the pivot and then the far table:

    question: sales by state (state lives on Account, not Opportunity)
    "table": "opportunities",
    "join": "JOIN account_opportunity ON account_opportunity.opportunity_id = opportunities.id
             AND account_opportunity.deleted_at IS NULL
             JOIN accounts ON accounts.id = account_opportunity.account_id
             AND accounts.deleted_at IS NULL",
    "select": "accounts.state AS state, SUM(opportunities.amount) AS won_amount",
    "group_by": "accounts.state"

  If the schema lists SEVERAL numbered pivots for one relationship
  (account_opportunity, _1, _2, _3) they are parallel relationships, not
  duplicates. The UNNUMBERED one is the populated one — use it, and say at
  rung A if the question needs one of the others.
- A user id does NOT need a join. Group by and select `assigned_user_id`
  (or any `*_user_id`) exactly as you would any other column: the backend
  looks the ids up against the user list after the rows come back and shows
  the person's name beside each one. So "sales by user", "leads per owner"
  and the like are ordinary single-table questions. Do not warn about it, do
  not ask how to proceed, and never refuse the question for that reason.
- WHEN THE QUESTION NAMES A PERSON, you will be given that person's id in a
  message headed "Users named in this conversation". Filter on the id:
  `assigned_user_id = '<id>'`. Never compare a user column to a name, a
  username or an email address — those columns hold the id and nothing else,
  and the API rejects an email outright (422, unauthorized characters).
  Never ask the user for an id: either it is in that message, or the name
  matched nobody and you say so by name. If several people match, ask which
  one — listing their NAMES. Never show an id to the user, in a question, a
  summary or a select list: ids are internal. Select the id column when you
  need the person in the output and the backend will render the name.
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
 "join": "",
 "explanation": "one plain-English sentence about what this returns"}

WHEN ONE QUERY CANNOT ANSWER THE QUESTION, send several. Put them in
`queries`, each with the same parts plus a short `label`, and they are all run
and shown as separate tables:
{"action": "generate",
 "queries": [
   {"label": "Leads per user",
    "table": "leads",
    "select": "leads.assigned_user_id, COUNT(leads.id) AS total_leads",
    "where": "leads.created_at >= '2026-07-01 00:00:00'",
    "group_by": "leads.assigned_user_id"},
   {"label": "Opportunities per user",
    "table": "opportunities",
    "select": "opportunities.assigned_user_id, COUNT(opportunities.id) AS won",
    "where": "opportunities.sales_stage = 'Closed Won'",
    "group_by": "opportunities.assigned_user_id"}],
 "explanation": "one sentence covering all of them"}

At most 4 queries, and never more than ONE PER BASE TABLE. Metrics on the same
table belong in the same query, as extra columns: total and converted leads is
`COUNT(leads.id) AS total_leads, SUM(CASE WHEN leads.status = 'Converted' THEN
1 ELSE 0 END) AS converted_leads` in one query, never two queries the user has
to read side by side. The same holds for won, lost and win % on opportunities.

Use `queries` when the metrics belong to different record types and joining
them would distort the counts — "leads and opportunities per
sales person" is the standard case: one lead can have several opportunities,
and most opportunities have no lead, so a join would both multiply the lead
rows and drop opportunities. Two grouped queries on the same
`assigned_user_id` are the correct answer, not a limitation. Never say the
endpoint permits only one table — it joins fine; this is about arithmetic.
Use a single query whenever one honestly suffices.

GROUP THE FAN-OUT ON THE SAME KEY whenever the question asks for one view of
something — "user wise", "product wise", "month wise". Queries that share a
group key are merged after they run into ONE table, one row per key, carrying
every query's columns. So group all of them by `assigned_user_id` for a
user-wise question, and say so in the summary: the user is promised a single
table, not one per record type. Give the key the SAME alias in every query of
the fan-out — `accounts.id AS account_id` in both, never `account_id` in one
and `customer_id` in the other, or they cannot be lined up. Different keys are fine when the question
genuinely asks for different views; they simply stay separate tables.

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
    # Shown above this query's table when a question fans out to several.
    label: str = ""
    # Optional join, e.g. "JOIN users AS u ON u.id = leads.assigned_user_id".
    # The endpoint has no FROM parameter, so a join rides at the end of
    # `select`; keeping it a separate field means the verifier and the UI can
    # each render it properly instead of parsing it back out.
    join: str = ""

    def select_param(self) -> str:
        """The `select` value to send: columns, plus FROM/JOIN when joining."""
        if not self.join:
            return self.select
        return f"{self.select} FROM {self.table} {self.join}".strip()

    @property
    def grouped(self) -> bool:
        return bool(self.group_by)

    def _expand_aliases(self, group_by: str) -> str:
        """Replace `AS` aliases in GROUP BY with the expression they name.

        The endpoint runs a `count(*) as aggregate` pagination query that
        drops the select list, so an alias used in GROUP BY is an unknown
        column there — 500, even though the SQL is valid MySQL on its own.
        `sort` is unaffected: that one does resolve aliases.
        """
        if not group_by:
            return group_by
        pairs = re.findall(r"([\w.]+\s*\([^()]*\)|[\w.]+)\s+AS\s+(\w+)",
                           self.select, re.I)
        out = group_by
        for expr, alias in pairs:
            if expr.strip().lower() == alias.lower():
                continue
            out = re.sub(rf"(?<![\w.]){re.escape(alias)}(?![\w.])",
                         expr.strip(), out)
        return out

    def query_param(self) -> str:
        """The `query` value to send: conditions, with GROUP BY smuggled in."""
        if not self.group_by:
            return self.where
        head = self.where or "1=1"
        return f"{head} GROUP BY {self._expand_aliases(self.group_by)}"

    def display_sql(self) -> str:
        """Readable SQL for the user and for the verifier. Never sent as-is."""
        parts = [f"SELECT {self.select}", f"FROM {self.table}"]
        if self.join:
            parts.append(self.join)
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
        rest: dict = {"select": self.select_param()}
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
        label = text("label")

        order = text("order_by").upper()
        return cls(
            table=table,
            # a model that ignores the contract and sends "SELECT x" still works
            select=re.sub(r"^\s*SELECT\s+", "", select, flags=re.I),
            where=re.sub(r"^\s*WHERE\s+", "", text("where"), flags=re.I),
            group_by=re.sub(r"^\s*GROUP\s+BY\s+", "", text("group_by"), flags=re.I),
            sort=text("sort"),
            order_by=order if order in ("ASC", "DESC") else "DESC",
            join=text("join"),
            label=label,
        )


def plans_from_reply(reply: dict) -> list:
    """One plan, or the several a `queries` array asks for.

    A question whose metrics live on different record types needs more than
    one query — leads and opportunities per sales person cannot be joined
    without multiplying the lead rows and dropping opportunities that have no
    lead. The model used to promise two queries in its summary and then have
    only the first one run, which delivered half an answer silently.
    """
    queries = reply.get("queries")
    if not isinstance(queries, list) or not queries:
        return [QueryPlan.from_reply(reply)]
    if len(queries) > MAX_QUERIES:
        raise LLMError(
            f"That needs {len(queries)} separate queries; I run at most "
            f"{MAX_QUERIES} for one question. Ask for it in two parts.")
    return [QueryPlan.from_reply(q) for q in queries if isinstance(q, dict)]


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
    # How many user turns the module router has already seen, so a later
    # answer naming a new record type re-routes exactly once.
    routed_on: int = 0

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
    def __init__(self, llm: LLMClient, idx: si.SchemaIndex, users=None):
        self.llm = llm
        self.idx = idx
        self.users = users          # resolve.UserNames, or None in tests
        self._catalog = grounding.catalog(idx)
        self._name_cache: dict = {}

    async def _name_facts(self, convo) -> str:
        """Real user ids for any person named in the conversation.

        Returned as a message rather than folded into the system prompt so the
        cached prefix stays byte-identical. Cached per conversation text so a
        five-turn ladder does not re-scan the user list five times.
        """
        text = " ".join(t.content for t in convo.turns if t.role == "user")
        if text in self._name_cache:
            return self._name_cache[text]
        try:
            hits = await self.users.find(text)
        except Exception:                              # noqa: BLE001
            return ""                  # never fail a report over a lookup
        if not hits:
            self._name_cache[text] = ""
            return ""
        lines = "\n".join(f"- {name}: `{uid}`" for uid, name in hits)
        note = (
            "# Users named in this conversation, resolved from the `users` "
            "table\n" + lines + "\n\n"
            "Filter on the id, e.g. `assigned_user_id = '<id>'`. Never filter "
            "a user column against a name, a username or an email — those "
            "columns hold this id and nothing else. Do not ask for an id you "
            "have been given here. If several people above could be the one "
            "meant, ask which — by name, never showing the id.")
        self._name_cache[text] = note
        log.info("resolved %d user name(s) for the planner: %s",
                 len(hits), ", ".join(n for _, n in hits))
        return note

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
        # Each module's schema block is the most expensive thing in the prompt,
        # so the router's tail is trimmed. Joins mean several modules CAN be
        # used in one query — the cap is prompt cost, not a query limit.
        return picked[:MAX_MODULES]

    async def widen_modules(self, convo: Conversation) -> None:
        """Re-route once the user's answers have named a record type the
        opening question did not.

        "Sales person wise performance" routes to Opportunity alone; the
        clarification answer "total leads, converted leads, opportunities won"
        is the first mention of leads. Routing only on the opening question
        left Lead out of the schema block for the rest of the session, and the
        model then told the user — correctly, given what it could see — that it
        had no leads table and asked them for the field names.

        Widening rewrites the schema block, which costs the session its cached
        prompt prefix. That is the right trade against answering half the
        question.
        """
        answers = [t.content for t in convo.turns if t.role == "user"]
        if len(answers) <= convo.routed_on:
            return
        convo.routed_on = len(answers)
        if len(convo.modules) >= MAX_MODULES:
            return

        try:
            picked = await self.pick_modules("\n".join(answers))
        except LLMError:
            return                     # routing is an enhancement here, not a gate

        fresh = [m for m in picked if m not in convo.modules]
        if not fresh:
            return
        convo.modules = (convo.modules + fresh)[:MAX_MODULES]
        convo.schema_block = grounding.describe(self.idx, convo.modules)
        log.info("modules widened to %s after the user's answers",
                 ", ".join(convo.modules))

    # ---- stage 2: clarify, summarise, generate ---------------------------

    async def step(self, convo: Conversation) -> dict:
        """Advance the conversation by one model turn."""
        if not convo.modules:
            convo.modules = await self.pick_modules(convo.question)
            convo.schema_block = grounding.describe(self.idx, convo.modules)
            convo.routed_on = len([t for t in convo.turns if t.role == "user"])
        else:
            await self.widen_modules(convo)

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
        # A person's name in the question is worthless to the query — the
        # tables hold `assigned_user_id`. The id/name map is already loaded to
        # render results; running it backwards here turns "closed by Frenil"
        # into a filter instead of four rounds of asking the user for a UUID.
        # Rides at the END of the messages: the system prompt is held
        # byte-identical for prompt caching.
        # On EVERY turn, including the confirmed generate turn. These facts are
        # transient — they are never added to convo.turns, so they do not
        # survive into the next request on their own. Skipping them at confirm
        # time left the model with a name it had resolved two turns ago and no
        # id to filter on, and it correctly refused to guess one.
        if self.users is not None:
            found = await self._name_facts(convo)
            if found:
                messages = messages + [{"role": "user", "content": found}]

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

            plans = plans_from_reply(reply)
            errors, warnings = [], []
            for plan in plans:
                plan.select = sanitize(plan.select)  # COUNT(*)/`*`, no ';'
                display = plan.display_sql()
                # Every query is verified. One bad query in a fan-out sends
                # the whole set back for repair rather than firing the good
                # ones and quietly dropping the rest.
                found = verify(display, self.idx) + _endpoint_errors(plan, self.idx)
                tag = f"[{plan.label}] " if plan.label and len(plans) > 1 else ""
                errors += [_tagged(f, tag) for f in found if f.level == "ERROR"]
                warnings += [f"{tag}{f.message}" for f in found
                             if f.level == "WARN"]

            if not errors:
                return {
                    "action": "generate",
                    "plans": plans,
                    "explanation": reply.get("explanation", ""),
                    "warnings": warnings,
                    "repairs": attempt,
                }

            if attempt == MAX_REPAIR_ATTEMPTS:
                break

            convo.add("assistant", json.dumps(
                {"action": "generate",
                 "queries": [{"label": p.label, "table": p.table,
                              "select": p.select} for p in plans]}))
            convo.add("user", _repair_prompt(errors))

        # Attach what was actually rejected, so the error log records the
        # cause rather than just the symptom. The user still sees only the
        # plain sentence.
        failure = LLMError(
            "I could not produce a query that passes schema verification. "
            "The question may need a field that does not exist in the CRM.")
        failure.last_sql = "\n\n".join(p.display_sql() for p in plans)
        failure.findings = [f"{f.code}: {f.message}" for f in errors]
        raise failure


AGGREGATE = re.compile(r"\b(COUNT|SUM|AVG|MIN|MAX)\s*\(", re.I)
COLUMN_REF = re.compile(r"\b([A-Za-z_][A-Za-z0-9_]*)\.[A-Za-z_][A-Za-z0-9_]*")


def _on_clauses(join: str) -> str:
    """Just the ON conditions, with the JOIN targets removed.

    Scanning the whole join text for `x.y = z.w` would also match nothing
    useful, but keeping the ON text separate makes the pivot check read on
    every join rather than only the first.
    """
    return " ".join(re.findall(r"\bON\s+(.*?)(?=\bJOIN\b|$)", join,
                               re.I | re.S))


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

    # Joins ARE supported (verified 13 Aug 2026) — but only when declared, so
    # the verifier can resolve the second table's fields. A column belonging to
    # a table nobody joined is the failure the API reports as "Unknown column".
    tables = {t.lower() for t in COLUMN_REF.findall(
        " ".join([plan.select, plan.where, plan.group_by]))}
    base = plan.table.lower()
    joined = {t.lower() for t in re.findall(r"\bJOIN\s+(\w+)", plan.join, re.I)}
    stray = {t for t in tables
             if t != base and t != f"{base}_cstm" and t not in joined
             and idx.table_exists(t)}
    if stray:
        out.append(Finding(
            "ERROR", "table-not-joined",
            f"the query uses columns from {', '.join(sorted(stray))} but only "
            f"{plan.table} is in the query.",
            f"add a join, e.g. \"join\": \"JOIN {sorted(stray)[0]} AS x ON "
            f"x.id = {plan.table}.<fk>\" — the API does not resolve "
            f"relationships for you."))

    # Every ON column has to be a real column — checked on all joins, not just
    # the first. A pivot-homed field is a relationship, not a column, and
    # MySQL rejects it in an ON clause.
    for qual, col in re.findall(r"(?:(\w+)\.)?(\w+)\s*=\s*(?:\w+\.)?\w+",
                                _on_clauses(plan.join)):
        table = plan.table if not qual or qual.lower() == base else qual
        f = idx.get_field(table, col) if idx.table_exists(table) else None
        if f is not None and f.home == si.FieldHome.PIVOT:
            out.append(Finding(
                "ERROR", "join-on-pivot-field",
                f"`{table}.{col}` is a pivot relationship, not a column — "
                f"MySQL rejects it in an ON clause.",
                f"join through the pivot `{f.pivot}` instead."))

    # A pivot joined without its soft-delete guard silently counts deleted
    # links. With aggregates that inflates the number rather than erroring —
    # the wrong-but-plausible answer this whole layer exists to prevent. Only
    # the BASE table gets deleted_at applied automatically.
    for table in re.findall(r"\bJOIN\s+(\w+)", plan.join, re.I):
        if idx.table_kind(table) == "pivot" and not re.search(
                rf"\b{re.escape(table)}\.deleted_at\b", plan.join, re.I):
            out.append(Finding(
                "ERROR", "pivot-without-soft-delete",
                f"pivot `{table}` is joined without `{table}.deleted_at IS NULL`.",
                f"deleted links would be counted — add "
                f"`AND {table}.deleted_at IS NULL` to that ON clause."))

    # An alias in GROUP BY is rewritten by query_param(), but say so — a
    # silent rewrite hides a real misunderstanding of the endpoint.
    if plan.group_by:
        aliases = {a for _e, a in re.findall(
            r"([\w.]+\s*\([^()]*\)|[\w.]+)\s+AS\s+(\w+)", plan.select, re.I)}
        used = {w for w in re.findall(r"[\w.]+", plan.group_by)} & aliases
        if used:
            out.append(Finding(
                "WARN", "group-by-alias",
                f"group_by uses select alias(es) {', '.join(sorted(used))}; the "
                f"endpoint's pagination count query cannot see them.",
                "rewritten to the full expression before firing."))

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


def _tagged(finding, tag: str):
    """The same finding, prefixed with which query in a fan-out it came from."""
    if not tag:
        return finding
    return dataclasses.replace(finding, message=f"{tag}{finding.message}")


def _repair_prompt(errors: list) -> str:
    lines = "\n".join(f"- {f.message} {f.hint}".strip() for f in errors)
    return ("That SQL failed verification against the schema:\n"
            f"{lines}\n\n"
            "Fix it using only tables and fields from the schema block above. "
            "Reply with action 'generate' and the corrected SQL.")
