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
from typing import Optional

import grounding
import periods
import process
import roles
import schema_index as si
from config import settings
from count_fix import sanitize
from llm import LLMClient, LLMError
from sql_verify import verify

log = logging.getLogger("sanjay.bca")

MAX_CLARIFICATIONS = 4          # hard stop; never interrogate the user
MAX_REPAIR_ATTEMPTS = 2         # attempts to fix SQL the verifier rejects
MAX_MODULES = 4                 # schema blocks in the prompt, not tables per query
MAX_QUERIES = 6                 # live API calls one confirmed question may fan out to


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
- NEVER write a JOIN to the base table's own `_cstm`. It is already joined, and
  writing it again is an error the database refuses outright ("Not unique
  table/alias"). Select `<base>_cstm.<field>` directly with no join at all —
  `contracts_cstm.no_of_user_c` works as it stands.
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
      it silently counts deleted links. The `_audit` tables are the one
      exception — they have no deleted_at column at all.

  HISTORY LIVES IN THE `_audit` TABLES. A module row holds only its CURRENT
  values, so a question about a past state, a sequence of states, or how many
  times a field changed is answered from `<table>_audit`, which the schema
  block lists when it exists. NEVER tell the user the history is not stored
  while the schema block shows an audit table for that module — that answer is
  wrong, and it was the reason "how many leads were recycled and then later
  converted" used to be refused. Use `field_name` for WHICH field changed and
  `new_value` for what it became; self-join on `parent_id` with
  `b.updated_at > a.updated_at` for "X then later Y". Set `table` to the audit
  table when the question is about the change itself.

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

# How you speak
Everything the user reads — questions, options, `why`, the summary, the
explanation — is written in ordinary Indian business English. The reader runs a
sales team; they are not a technical person, and English may be their second or
third language.
- Short, direct sentences. Say it the way you would say it in a meeting.
- Business words, never database words. "Deals", "leads", "renewals", "closed
  business" — never "records", "rows", "table", "field", "column", "query",
  "aggregate", "join", or any backend name like `opportunities.sales_stage`.
- Do not be over-formal and do not pad. "Which period should I look at?" —
  not "Kindly be so good as to specify the temporal parameter."
- No jargon from analytics either: no "granularity", "dimension", "metric
  definition", "cohort", "attribution model".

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

# What makes an option worth offering
Every option must be a REAL business choice the user could act on, drawn from
the schema block in front of you — never a placeholder.
- Options for a dropdown field are its ACTUAL values, written as the CRM shows
  them. The schema block lists each value with how many records carry it; the
  app appends that count for you, so offer the values that have data and leave
  out the ones sitting at zero.
- Options for a period are the dated windows under "Today".
- Options for a metric name what will be counted: "Number of opportunities",
  "Total value", "Both, side by side" — not "count or amount?".
- NEVER offer "Other", "Any", "All", "No preference", "Doesn't matter" or
  "Not sure". They answer nothing, and the free-text box below already covers
  the case where none of the options fit. A named scope that happens to begin
  with "All" — "All currently open opportunities, regardless of close date" —
  is a real choice and is fine.
- Three to five options. Two is usually a fork you have not thought through;
  more than five is a list, not a question.
- `why` says what the answer CHANGES, not that something is missing. Good:
  "won value and open pipeline are different numbers and the ranking flips
  between them". Weak: "no metric was specified".

# Your reply — JSON only, one of these three shapes

Ask a question:
{"action": "clarify", "rung": "C",
 "question": "Which period should I use?",
 "options": ["This quarter (Jul–Sep 2026)", "Last quarter (Apr–Jun 2026)",
             "This financial year (FY 2026-27, from 01 Apr 2026)"],
 "why": "no period was given and the metric is time-sensitive"}
  (the periods are listed under "Today" below, already dated — pick the three
   or four this question is actually asked about, and never offer "All time"
   or a bare "year to date")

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

At most 6 queries, and **the default is ONE**. A plain question gets a plain
answer: one query, one table. Splitting a question that did not ask to be split
gives the reader several small tables to line up by eye instead of the single
one they asked for.

Send several ONLY when one of these is true:
  (a) you were handed an explicit list of tables to produce — then produce
      exactly those, one query each, with their labels; or
  (b) the metrics sit on DIFFERENT RECORD TYPES and joining them would distort
      the counts (see below); or
  (c) the question itself asks for the same thing cut several ways — "pipeline
      by stage AND by rep AND the deals past their close date" — because one
      row cannot be a stage and a rep and a deal at once.

Outside those three, one query per base table stands.

Metrics that share a table AND a group key belong in ONE query, as extra
columns: total and converted leads is `COUNT(leads.id) AS total_leads,
SUM(CASE WHEN leads.status = 'Converted' THEN 1 ELSE 0 END) AS converted_leads`
in one query, never two the user must read side by side. The same holds for
won, lost and win % on opportunities grouped by the same thing.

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


def _drop_cstm_join(join: str, table: str) -> str:
    """Remove a join to the base table's own `_cstm`, keeping any others.

    Only the base table's companion is auto-joined. A join to some OTHER
    module's `_cstm` is a real join and is left exactly as it is.
    """
    if not join or not table:
        return join
    companion = f"{table.lower()}_cstm"
    # Each clause runs from one JOIN keyword to the next. Found by scanning for
    # the whole opener — "LEFT JOIN" is one boundary, not two, and splitting on
    # a lookahead matched it twice and left the LEFT behind on its own.
    opens = list(re.finditer(
        r"\b(?:(?:LEFT|RIGHT|FULL|INNER|OUTER|CROSS)\s+)*JOIN\s+([\w.]+)",
        join, re.I))
    if not opens:
        return join

    kept, dropped = [], False
    for i, m in enumerate(opens):
        end = opens[i + 1].start() if i + 1 < len(opens) else len(join)
        clause = join[m.start():end].strip()
        if m.group(1).lower() == companion:
            dropped = True
            continue
        kept.append(clause)
    if dropped:
        log.info("dropped the redundant %s join — the API adds it itself",
                 companion)
    return " ".join(kept)


def _split_columns(select: str) -> list:
    """The select list, split on the commas that separate its columns.

    Only the top-level ones. A comma inside `IN (4,5,6)` separates values, and
    a comma inside `'Jul, Aug'` is just text — neither starts a new column, so
    both parentheses and quotes are tracked while scanning.
    """
    items, depth, quote, start = [], 0, "", 0
    for i, ch in enumerate(select or ""):
        if quote:
            if ch == quote:
                quote = ""
            continue
        if ch in "'\"":
            quote = ch
        elif ch == "(":
            depth += 1
        elif ch == ")":
            depth = max(0, depth - 1)
        elif ch == "," and depth == 0:
            items.append(select[start:i])
            start = i + 1
    items.append(select[start:])
    return [x.strip() for x in items if x.strip()]


# A plain column or a single function call can be pasted into a GROUP BY as it
# stands. Anything else — a CASE, an arithmetic expression — needs brackets so
# that what follows it in the GROUP BY is not absorbed into it.
_ATOMIC = re.compile(r"^[\w.]+$|^[\w.]+\s*\([^()]*\)$")


def _atomic(expr: str) -> bool:
    return bool(_ATOMIC.match(expr.strip()))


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

    def __post_init__(self) -> None:
        # The endpoint joins the base table's `_cstm` companion for us, always.
        # A plan that joins it as well ends up with two aliases of the same
        # name and MySQL refuses the query outright:
        #   1066 Not unique table/alias: 'contracts_cstm'
        # Custom fields are reachable without any join, so the honest fix is to
        # drop ours rather than rename it — there is nothing here the API has
        # not already done.
        self.join = _drop_cstm_join(self.join, self.table)

    def select_param(self) -> str:
        """The `select` value to send: columns, plus FROM/JOIN when joining."""
        if not self.join:
            return self.select
        return f"{self.select} FROM {self.table} {self.join}".strip()

    @property
    def grouped(self) -> bool:
        return bool(self.group_by)

    @property
    def aggregate(self) -> bool:
        """An aggregate with no GROUP BY — the whole result is one number."""
        return not self.group_by and bool(AGGREGATE.search(self.select))

    def _expand_aliases(self, group_by: str) -> str:
        """Replace `AS` aliases in GROUP BY with the expression they name.

        The endpoint runs a `count(*) as aggregate` pagination query that
        drops the select list, so an alias used in GROUP BY is an unknown
        column there — 500, even though the SQL is valid MySQL on its own.
        `sort` is unaffected: that one does resolve aliases.

        The expression is found by splitting the select list on its top-level
        commas, NOT by pattern-matching what an expression looks like. A
        `CASE WHEN … END AS quarter` ends in the bare word `END`, and a regex
        looking for "something, then AS, then a name" happily reads `END` as
        the something — which turned `GROUP BY quarter` into `GROUP BY END`
        and had MySQL reject the whole query. Year-on-year comparisons are
        written as CASE expressions, so that broke every one of them.
        """
        if not group_by:
            return group_by
        out = group_by
        for expr, alias in self._select_pairs():
            if expr.lower() == alias.lower():
                continue
            # Wrapped, because the expression is being pasted into a longer
            # GROUP BY and an unparenthesised CASE would swallow what follows.
            replacement = expr if _atomic(expr) else f"({expr})"
            out = re.sub(rf"(?<![\w.]){re.escape(alias)}(?![\w.])",
                         replacement.replace("\\", "\\\\"), out)
        return out

    def _select_pairs(self) -> list:
        """Every `expression AS alias` in the select list, as (expr, alias)."""
        pairs = []
        for item in _split_columns(self.select):
            m = re.search(r"\s+AS\s+([\w]+)\s*$", item, re.I)
            if not m:
                continue
            expr = item[:m.start()].strip()
            if expr:
                pairs.append((expr, m.group(1)))
        return pairs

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
    # The verified plans this question produced, kept so a later page can be
    # fetched by re-firing the SAME query with a new offset. Never regenerated
    # for a page: page 2 must be the next slice of the answer the user
    # confirmed, not a fresh interpretation of the question.
    plans: list = field(default_factory=list)
    # One conversation can produce SEVERAL answers: picking a different option
    # from a clarification card that is still on screen re-runs the question
    # with the new parameter. Each answer keeps its own plans under its own id,
    # so the pager under answer 1 cannot start serving rows from answer 2.
    plan_sets: dict = field(default_factory=dict)
    # Set when the question came from a report card rather than the chat box.
    # The card collected every parameter in one go, so the ladder is already
    # answered — `_police` turns any further clarify into the summary.
    report: dict = field(default_factory=dict)
    view: dict = field(default_factory=dict)
    role: str = ""
    person: str = ""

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
        # `convo.person` counts as named. On the report path the picker holds
        # the name and no turn ever repeats it, so scanning turns alone left
        # the model with a role framing that said "filter to Aditya Dubey" and
        # no id to filter on. It correctly refused rather than widening the
        # report to the whole team — but it should never have had to.
        text = " ".join([t.content for t in convo.turns if t.role == "user"]
                        + ([convo.person] if getattr(convo, "person", "") else []))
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

    def _role_facts(self, convo) -> str:
        """How this person reads a number, and what they must never be shown.

        A message rather than part of the system prompt, for the same reason
        `_name_facts` is: the cached prefix carries the schema block and must
        stay byte-identical for the whole session.

        Injected on EVERY turn, including the confirmed generate turn. Role
        framing that vanishes at confirm time would leave the model writing a
        Director's query with an Executive's grain — the same failure shape as
        the v3.12 name-facts bug.
        """
        if not convo.role:
            return ""
        block = roles.role_block(convo.role, convo.person)
        return f"{block}\n\n{roles.BUSINESS_CONTEXT}" if block else ""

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

        # The lifecycle values with their meanings — what `Won_Discontinued`
        # actually is, that a quotation is never a stage, that a Discontinued
        # contract ended mid-term. The schema block lists the values; only this
        # says what they MEAN, and a query written without it is guesswork
        # dressed as SQL. Held in the system prompt because it is constant for
        # the session, exactly like the schema.
        system = (f"{PLANNER_SYSTEM}\n\n"
                  f"{_today_block()}\n\n"
                  f"{process.block(self.idx)}\n\n"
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

        framing = self._role_facts(convo)
        if framing:
            messages = messages + [{"role": "user", "content": framing}]

        if convo.confirmed:
            extra = ""
            if convo.view:
                # The person was SHOWN these tables and agreed to them. A
                # generate turn that quietly produces one wide table instead
                # breaks the only promise the card made — so the list of
                # tables is repeated here, at the turn that writes the SQL,
                # not left twenty messages back up the conversation.
                extra = ("\n\n" + str(convo.view.get("block") or "")
                         + "\n\nEvery table above must appear as its own "
                           "query in `queries`, with its label.")
            messages = messages + [{"role": "user", "content":
                "The summary is confirmed. Reply with action 'generate' and "
                "nothing else." + extra}]
        elif convo.report:
            # A report card collected every parameter before the conversation
            # started, so there is nothing to climb the ladder for. Say so
            # here rather than letting the model clarify and rewriting its
            # answer afterwards — a summary assembled from a suppressed
            # question has no `produces` behind it, and the user would be
            # confirming an empty promise.
            messages = messages + [{"role": "user", "content":
                "Every detail for this report has already been answered above. "
                "Do not ask anything. Reply with action 'summarize'.\n"
                "Keep it SHORT — this is a confirmation, not a specification. "
                "`summary` is ONE sentence saying what the person will see. "
                "`produces` is at most 3 points, each under eight words, "
                "naming the columns in business words. `filters` is at most 4 "
                "points, each a short phrase in business words with no table "
                "or column names — \"Deals closed between 01 Jul and 30 Sep "
                "2026\", not \"opportunities.date_closed >= '2026-07-01'\"."}]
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

        if action == "clarify" and convo.report and not convo.confirmed:
            # The report card collected every parameter in one go, and said so.
            # Asking anything further breaks that promise, and there is nothing
            # left to ask — the answers are already in the turns above.
            log.info("report %r: clarify suppressed (%s)",
                     convo.report.get("name"), reply.get("question"))
            return {
                "action": "summarize",
                "summary": reply.get("explanation")
                           or convo.report.get("question")
                           or "Run this report.",
                "produces": _describes(reply),
                "filters": _filters(reply),
                "note": "Confirm to run this report.",
            }

        if action == "clarify" and convo.report:
            # Confirmed, and still asking. Nothing here can invent the answer,
            # and turning it into a summary is what made /api/confirm reply
            # with another summary forever. Hand it back as the question it is.
            log.warning("report %r clarified after confirm: %s",
                        convo.report.get("name"), reply.get("question"))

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
            reply["options"] = _business_periods(reply["question"],
                                                 reply["options"])
            reply["options"] = _ground_options(reply["options"], convo,
                                               self.idx)
            if reply["question"]:
                convo.asked.append(reply["question"])
            return reply

        if action == "summarize":
            if convo.view:
                # The person chose these tables off a menu and answered every
                # parameter. Restating what they will get is telling them what
                # they already read — so `produces` IS the table list, and all
                # that is left to confirm is the filters.
                reply["produces"] = [m["name"] for m in convo.view["metrics"]]
                _trim_summary(reply, produces=len(reply["produces"]))
            elif convo.report:
                _trim_summary(reply)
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
                # A report built off the card has no confirmation step: the
                # person read every table and every filter and pressed Build.
                # A summary here would put that same list back in front of them
                # with a Yes button under it, and a question would break the
                # promise the card made. Push back once and let it try again.
                if convo.view and attempt < MAX_REPAIR_ATTEMPTS:
                    log.warning("report %r replied %s after Build — pushing back",
                                convo.view.get("name"), reply.get("action"))
                    convo.add("user",
                              "No. Everything is already settled and approved. "
                              "Reply with action 'generate' and every table "
                              "listed above, and nothing else.")
                    continue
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


# Options that answer nothing. The free-text box under every clarification
# already covers "none of these", so an option that means the same thing only
# gives the user a way to skip the question without settling it.
FILLER_OPTIONS = {
    "other", "others", "any", "all", "none", "no preference", "doesn't matter",
    "does not matter", "not sure", "don't know", "do not know", "skip",
    "no filter", "everything", "either", "both are fine", "n/a", "na",
}


def _tokens(name: str) -> set:
    return {t for t in re.split(r"[^a-z0-9]+", str(name or "").lower()) if t}


def _about(field, hint: set) -> bool:
    """Is this field the one the caller's parameter is about?

    Matched on the HEAD NOUN — the last word of the field's name, which is
    what the field actually is: `sales_stage` is a stage, `lead_source` is a
    source, `opportunity_type` is a type.

    Any-word overlap was too loose: `lead_source` and "lead_status" share
    "lead", which would put a source count on a status question. Whole-name
    containment was too tight: a parameter labelled "Which stages count as
    closed business?" carries enough extra words that `sales_stage` no longer
    fitted inside it, and every count vanished. The head noun is the part that
    survives both.
    """
    for name in (field.back_name, field.front_name):
        tokens = [t for t in re.split(r"[^a-z0-9]+", str(name or "").lower()) if t]
        if tokens and tokens[-1] == "c":
            tokens = tokens[:-1]           # the custom-field marker, not a noun
        if tokens and tokens[-1] in hint:
            return True
    return False


def _score(module_name: str, field, hint: set, rank: int) -> tuple:
    """How well this field answers the parameter. Higher sorts first.

    Two fields can both end in "status" — `contracts.status` and `leads.status`
    — and only the words around them say which was meant. A parameter labelled
    "Which contract statuses?" names its module, so that field wins on the
    first term.

    The second term is what the field's name says BEYOND the thing being asked
    about. `contracts.service_status` carries "service", which the question
    never mentioned and the module does not supply; `contracts.status` carries
    nothing extra. The plainer field is the one the question means — without
    this the two tied, the value was judged ambiguous, and every status on the
    card lost its count.

    The third is module order: the report lists its base module first, and a
    value on the base table is the one being asked about.
    """
    known = hint | _tokens(module_name)
    named = len(hint & (_tokens(module_name) | _tokens(field.back_name)
                        | _tokens(field.front_name)))
    extra = 0
    if hint:
        own = _tokens(field.back_name) - {"c"}    # the custom-field marker
        extra = len(own - known)
    return (named, -extra, -rank)


MAX_PRODUCES = 3
MAX_FILTERS = 4


def _trim_summary(reply: dict, produces: int = None) -> None:
    """Keep a report's confirmation short enough to actually be read. **[CODE]**

    A person who picked a report off a list and answered three questions is
    confirming, not reading a specification. The prompt asks for brevity; a
    model that writes nine bullets anyway should not be able to bury the one
    line that matters. Trimmed in place, longest points dropped first — the
    long ones are the restatements of the SQL.
    """
    caps = (("produces", produces or MAX_PRODUCES), ("filters", MAX_FILTERS))
    for key, cap in caps:
        points = [str(p).strip() for p in (reply.get(key) or []) if str(p).strip()]
        if len(points) > cap:
            keep = sorted(sorted(points, key=len)[:cap], key=points.index)
            log.info("report summary: %s trimmed %d → %d",
                     key, len(points), cap)
            points = keep
        reply[key] = points


def best_enum_fields(modules, idx, field_hint: str = "") -> list:
    """The dropdown fields a parameter is most likely about. **[CODE]**

    Only the best-matching fields are returned. Without this, a value living on
    a clearly-named field and on an unrelated one that merely shares a head
    noun would be judged ambiguous and lose its number.
    """
    if not idx:
        return []
    hint = _tokens(field_hint)

    # (score, module, field) for every field this parameter could be about.
    candidates = []
    for rank, name in enumerate(modules or []):
        mod = idx.modules.get(name)
        if not mod:
            continue
        for field in mod.fields.values():
            if not field.enum:
                continue
            if hint and not _about(field, hint):
                continue
            candidates.append((_score(name, field, hint, rank), mod, field))
    if not candidates:
        return []

    best = max(c[0] for c in candidates)
    return [(mod, field) for score, mod, field in candidates if score == best]


def enum_choices(modules, idx, field_hint: str) -> list:
    """Real values of the field a parameter is about, as the CRM shows them.

    Returns `{"value", "label", "count"}` — the backend value that must reach
    the SQL, the label the user has actually seen on their CRM screen, and how
    many records carry it. A user picking "Proposal / Price Quote" should never
    have to recognise `Proposal_Price Quote`; the query still needs it.

    Only ONE field is read. Two fields tying on score means the parameter is
    genuinely ambiguous, and offering the union of two fields' values would
    build a filter that matches nothing.
    """
    fields = best_enum_fields(modules, idx, field_hint)
    if len(fields) != 1:
        return []
    mod, field = fields[0]

    out = []
    for key, n in field.enum.items():
        value = str(key).strip()
        if not value:
            continue
        label = str(idx.enum_label(mod.table, field.back_name, key) or value).strip()
        out.append({"value": value, "label": label or value,
                    "count": int(n or 0)})
    out.sort(key=lambda c: -c["count"])
    return out


def enum_counts(modules, idx, field_hint: str = "") -> dict:
    """Dropdown values on these modules, and how many records carry each.

    Keyed by the backend value AND by its display label, since a caller may
    hold either. Shared with the report parameter cards, so a stage offered in
    the chat ladder and the same stage offered on a report card carry the same
    number.

    **A count is only returned when it cannot be wrong.** The same word lives
    on unrelated fields — "New" is 53 leads by `leads.status`, 28,205 deals by
    `opportunities.opportunity_type`, and 33,197 rows of `tat_details.old_status`
    — so taking the largest put a deal count beside a lead status and called it
    evidence. Where the value is ambiguous across the fields in scope, no count
    is offered at all: a missing number is honest, a confident wrong one is not.

    `field_hint` narrows the scope to the field a parameter is actually about
    ("lead_status" → `leads.status`), which is what makes most of them
    unambiguous in the first place.
    """
    seen: dict = {}
    for mod, field in best_enum_fields(modules, idx, field_hint):
        for key, n in field.enum.items():
            label = idx.enum_label(mod.table, field.back_name, key) or key
            for form in {str(key).lower(), str(label).lower()}:
                seen.setdefault(form, set()).add(int(n or 0))
    return {form: next(iter(vals)) for form, vals in seen.items()
            if len(vals) == 1 and next(iter(vals)) > 0}


def _ground_options(options: list, convo, idx) -> list:
    """Drop filler, and put real record counts on the values that have them.

    An option list is only as good as what it tells the user. "Closed Won"
    beside "Closed Won (34,585)" is the difference between guessing and
    choosing — the counts are already in the schema index, measured, so
    offering them costs nothing and a zero-record value stops looking like a
    live choice.
    """
    if not options or not idx:
        return options

    kept = [o for o in options
            if str(o).strip().lower().rstrip("?.") not in FILLER_OPTIONS]
    if not kept:
        return options            # it offered nothing else; leave it be

    counts = enum_counts(convo.modules, idx)

    out = []
    for option in kept:
        text = str(option).strip()
        n = counts.get(text.lower())
        out.append(f"{text} ({n:,})" if n else text)
    return out


PERIOD_WORDS = ("period", "timeframe", "time frame", "date range", "window",
                "which month", "which quarter", "which year", "how far back",
                "when ", "since when")


def _business_periods(question: str, options: list) -> list:
    """Strip the filler options from a period question. **[CODE]**

    A founder ruling (19 Aug 2026): "All time" and a bare "year to date" are
    not periods a sales team reviews — they are what gets offered instead of
    thinking about the question. The prompt says so; this makes it true.

    Only period questions are touched, and only their banned options: an
    option list the model thought about is left exactly as it wrote it. If
    stripping empties the list, real dated windows take its place rather than
    a question with no options under it.
    """
    if not options:
        return options
    text = str(question or "").lower()
    if not any(w in text for w in PERIOD_WORDS):
        return options

    kept = [o for o in options if not periods.is_banned(o)]
    if len(kept) >= 2:
        return kept
    # Everything it offered was filler. Replace, do not merely delete — a
    # period question with one option left is worse than the original.
    fallback = periods.defaults()
    for o in kept:
        if o not in fallback:
            fallback.insert(0, o)
    return fallback[:4]


def _today_block() -> str:
    """Today's date and the windows this business reviews, freshly computed.

    Without this the model guesses the year — CRM timestamps are UTC. It also
    carries the period OPTIONS, so a clarification offers real dated windows
    (this quarter, last quarter, the financial year) instead of the "All time
    / year to date" filler a founder ruling removed on 19 Aug 2026.
    """
    return periods.block()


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
