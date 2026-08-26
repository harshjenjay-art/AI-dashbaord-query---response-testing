"""The pool of reports, written down in code rather than composed each time.

A suggestion is a promise. A card titled "Loss Analysis" that comes back with
pipeline and velocity tables has broken it, and that is what happens when the
metric bundle is left to the model to assemble at run time — the same card
produced a different report on Tuesday than it did on Monday.

So each report is a `Report` object with a CLOSED list of `ReportMetric`s. The
model does not add to that list and does not take from it. What the model still
does is write the SQL for each metric, through the same verified planner and
the same repair loop as before — the bundle says WHAT, the planner works out
HOW, and `sql_verify` checks the how against the real schema before anything
fires.

**How many tables is a property of the question, not a house style.** A report
carries the cuts its subject actually needs — several when the money has to be
read four ways to mean anything, fewer when one clear list answers it. Pinning
every report to five padded the narrow ones and cramped the broad ones.

`validate_report()` runs at server startup against the schema index. A metric
naming a field that does not exist, or filtering on an enum value the CRM has
never held, stops the server from booting. That is deliberate: a report that
cannot be built should fail loudly at start, not quietly at 4 pm in front of
whoever clicked it.

Source: MD files/Sanjay_v3.29_Master_Prompt_for_Claude_Code_v1.2.md §3, §5, §8A.
"""
from __future__ import annotations

from dataclasses import dataclass, field as dc_field

# ---------------------------------------------------------------------------
# filter variables — resolved against the report's period at build time, not
# baked into the definition, so "this quarter" means this quarter every time.
# ---------------------------------------------------------------------------

VARIABLES = {
    "@period":        "inside the report period",
    "@period_close":  "with an expected close date inside the report period",
    "@this_month":    "with an expected close date in the current calendar month",
    "@overdue":       "with an expected close date already past",
    "@stale_14d":     "not updated in the last 14 days",
    "@stale_30d":     "not updated in the last 30 days",
    "@moved_14d":     "updated within the last 14 days",
    "@untouched_15d": "not updated in the last 15 days",
    "@untouched_60d": "not touched in the last 60 days",
    "@next_90d":      "ending within the next 90 days",
    "@last_12m":      "inside the last twelve months",
    "@last_quarter":  "inside the quarter before the report period",
    "@me":            "belonging to the person asking",
}

# The three stages that mean the deal is finished, one way or another. Anything
# else on `sales_stage` is still live. Written once here because six metrics
# depend on the same reading of "open".
CLOSED_STAGES = ["Closed Won", "Closed Lost", "Won_Discontinued"]

# A filter key ending in this means NOT IN rather than IN.
NOT = "!"

# ---------------------------------------------------------------------------
# The sales process, as stages a report can belong to.
#
# The pool is organised by where in the SALES PROCESS a report looks, not by a
# role-generic "aspect". That is what lets the selector guarantee variety: five
# suggestions covering five different stages says five different things about
# the business, where five reports all reading the deal pipeline would not.
# ---------------------------------------------------------------------------

STAGES = {
    "LEAD_INTAKE": "New leads arriving — where they come from, how fast they "
                   "are picked up",
    "LEAD_QUALIFICATION": "Leads becoming deals, or dying — and why",
    "DEAL_PIPELINE": "Open deals — where they sit and what they are worth",
    "DEAL_MOVEMENT": "Deals moving, drifting or stalling",
    "DEAL_CLOSING": "Won and lost — rates, reasons, deal size",
    "RENEWAL_HEALTH": "Contracts coming up, and the renewal deals behind them",
    "POST_WIN_CHURN": "Business won and then handed back",
    "PARTNER_CHANNEL": "Partner-referred business and the commission on it",
    "EVENT_ATTRIBUTION": "Leads and revenue traced back to events",
    "REP_EXECUTION": "What each rep is actually doing",
    "GEOGRAPHY_SEGMENT": "Where the business is, and in which industries",
    "PRODUCT_MIX": "Which products carry the business",
}


@dataclass
class ReportMetric:
    """One table in a report — and one query behind it."""

    label: str                       # the table heading the person reads
    query_type: str                  # grouped_sum | grouped_count | count | ratio | list
    base_table: str
    fields_needed: list
    filters: dict = dc_field(default_factory=dict)
    group_by: str = ""
    joins: list = dc_field(default_factory=list)
    # §8A.3 — layout lives on the definition, not on the model's judgement.
    layout_hint: str = "auto"        # auto | wide | narrow
    aspect_group: str = ""
    shows: str = ""                  # one line for the suggestion card

    def sentence(self) -> str:
        """The metric as an instruction the planner can act on."""
        bits = [f'label: "{self.label}"',
                f"   table: {self.base_table}"]
        if self.joins:
            bits.append(f"   joined to: {', '.join(self.joins)}")
        bits.append(f"   shape: {self.query_type}"
                    + (f", one row per {self.group_by}" if self.group_by else ""))
        where = _filter_sentences(self.filters)
        if where:
            bits.append("   only: " + "; ".join(where))
        if self.shows:
            bits.append(f"   shows: {self.shows}")
        return "\n".join(bits)


def _filter_sentences(filters: dict) -> list:
    out = []
    for key, value in (filters or {}).items():
        negated = key.endswith(NOT)
        name = key[:-1] if negated else key
        if isinstance(value, str) and value.startswith("@"):
            out.append(f"{name} {VARIABLES.get(value, value)}")
        elif isinstance(value, list):
            joined = ", ".join(f"'{v}'" for v in value)
            out.append(f"{name} is {'not ' if negated else ''}one of {joined}")
        else:
            out.append(f"{name} {'is not' if negated else 'is'} '{value}'")
    return out


@dataclass
class Report:
    id: str
    name: str
    aspect: str
    # Where in the sales process this report looks. The selector shows no two
    # reports from the same stage in one sitting (v1.3 §2.3).
    stage: str
    role: str
    question: str                    # the one-line business question
    metrics: list
    default_period: str              # a key from periods.named()'s labels
    defaults_summary: str = ""       # what was assumed, for the header sub-line

    def metric(self, label: str):
        for m in self.metrics:
            if m.label.lower() == str(label).lower():
                return m
        return None


# ---------------------------------------------------------------------------
# Director — closed business · pipeline · risk
# ---------------------------------------------------------------------------

OPEN = {f"sales_stage{NOT}": CLOSED_STAGES}

D_CLOSED_BUSINESS = Report(
    id="D_CLOSED_BUSINESS",
    stage="DEAL_CLOSING",
    name="Closed Business & Growth",
    aspect="closed_business",
    role="director",
    question="What we closed, and which way it is going",
    default_period="This quarter",
    defaults_summary="Closed Won only · all products · all deal kinds",
    metrics=[
        ReportMetric(
            label="Won value by month", query_type="grouped_sum",
            base_table="opportunities",
            fields_needed=["amount", "sales_stage", "closed_date"],
            filters={"sales_stage": ["Closed Won"], "closed_date": "@period"},
            group_by="closed_date (by month)",
            layout_hint="narrow", aspect_group="what we closed",
            shows="won value and deal count for each month of the period"),
        ReportMetric(
            label="Won value by product", query_type="grouped_sum",
            base_table="opportunities",
            fields_needed=["amount", "sales_stage", "closed_date",
                           "product_sub_category"],
            filters={"sales_stage": ["Closed Won"], "closed_date": "@period"},
            group_by="product_sub_category",
            layout_hint="narrow", aspect_group="what we closed",
            shows="which products the money came from"),
        ReportMetric(
            label="Won value by kind of deal", query_type="grouped_sum",
            base_table="opportunities",
            fields_needed=["amount", "sales_stage", "closed_date",
                           "opportunity_type"],
            filters={"sales_stage": ["Closed Won"], "closed_date": "@period"},
            group_by="opportunity_type",
            layout_hint="narrow", aspect_group="how it splits",
            shows="new business against renewals and additional users"),
        ReportMetric(
            label="This period against the same period last year",
            query_type="grouped_sum", base_table="opportunities",
            fields_needed=["amount", "sales_stage", "closed_date"],
            filters={"sales_stage": ["Closed Won"]},
            group_by="closed_date (this period and the same window a year ago)",
            layout_hint="narrow", aspect_group="how it splits",
            shows="the two totals side by side, so the direction is visible"),
        ReportMetric(
            label="Won value by source", query_type="grouped_sum",
            base_table="opportunities",
            fields_needed=["amount", "sales_stage", "closed_date",
                           "lead_source"],
            filters={"sales_stage": ["Closed Won"], "closed_date": "@period"},
            group_by="lead_source",
            layout_hint="narrow", aspect_group="how it splits",
            shows="which channels the closed money came through"),
        ReportMetric(
            label="New accounts opened", query_type="count",
            base_table="accounts", fields_needed=["created_at"],
            filters={"created_at": "@period"},
            layout_hint="narrow", aspect_group="how it splits",
            shows="how many accounts the business gained in the period"),
    ])

D_PIPELINE = Report(
    id="D_PIPELINE",
    stage="DEAL_PIPELINE",
    name="Pipeline Health",
    aspect="pipeline",
    role="director",
    question="What is still open, and can it cover the quarter",
    default_period="This quarter",
    defaults_summary="open deals only · all products · all deal kinds",
    metrics=[
        ReportMetric(
            label="Open pipeline by stage", query_type="grouped_sum",
            base_table="opportunities",
            fields_needed=["amount", "sales_stage"], filters=dict(OPEN),
            group_by="sales_stage",
            layout_hint="narrow", aspect_group="where it sits",
            shows="count and value waiting at each stage"),
        ReportMetric(
            label="Open pipeline by expected close month",
            query_type="grouped_sum", base_table="opportunities",
            fields_needed=["amount", "sales_stage", "expected_closed_date"],
            filters=dict(OPEN), group_by="expected_closed_date (by month)",
            layout_hint="narrow", aspect_group="where it sits",
            shows="when the open money is expected to land"),
        ReportMetric(
            label="Open pipeline by kind of deal", query_type="grouped_sum",
            base_table="opportunities",
            fields_needed=["amount", "sales_stage", "opportunity_type"],
            filters=dict(OPEN), group_by="opportunity_type",
            layout_hint="narrow", aspect_group="where it sits",
            shows="how much of the open book is renewal and how much is new"),
        ReportMetric(
            label="Deals past their expected close date",
            query_type="grouped_sum", base_table="opportunities",
            fields_needed=["amount", "sales_stage", "expected_closed_date"],
            filters={**OPEN, "expected_closed_date": "@overdue"},
            group_by="sales_stage",
            layout_hint="narrow", aspect_group="what is slipping",
            shows="open deals whose close date has already gone by"),
        ReportMetric(
            label="Deals with no movement in 30 days",
            query_type="grouped_sum", base_table="opportunities",
            fields_needed=["amount", "sales_stage", "updated_at"],
            filters={**OPEN, "updated_at": "@stale_30d"},
            group_by="sales_stage",
            layout_hint="narrow", aspect_group="what is slipping",
            shows="open value sitting untouched for a month or more"),
    ])

D_RISK = Report(
    id="D_RISK",
    stage="RENEWAL_HEALTH",
    name="Risk & Renewals",
    aspect="risk",
    role="director",
    question="What is at risk in the book we already have",
    default_period="This quarter",
    defaults_summary="active contracts · renewal deals · all products",
    metrics=[
        ReportMetric(
            label="Contracts ending in the next 90 days",
            query_type="grouped_count", base_table="contracts",
            fields_needed=["status", "end_date", "no_of_user_c"],
            filters={"status": ["Active"], "end_date": "@next_90d"},
            group_by="end_date (by month)",
            layout_hint="narrow", aspect_group="what is coming up",
            shows="how many contracts and how many users come up for renewal"),
        ReportMetric(
            label="Contracts ended mid-term", query_type="grouped_count",
            base_table="contracts",
            fields_needed=["status", "updated_at"],
            filters={"status": ["Discontinued"], "updated_at": "@period"},
            group_by="updated_at (by month)",
            layout_hint="narrow", aspect_group="what is coming up",
            shows="customers who walked away before their contract was up"),
        ReportMetric(
            label="Won then refunded", query_type="grouped_sum",
            base_table="opportunities",
            fields_needed=["amount", "sales_stage", "closed_date"],
            filters={"sales_stage": ["Won_Discontinued"],
                     "closed_date": "@period"},
            group_by="product_sub_category",
            layout_hint="narrow", aspect_group="what went backwards",
            shows="deals booked as won and then reversed"),
        ReportMetric(
            label="Renewal deals already past their close date",
            query_type="grouped_sum", base_table="opportunities",
            fields_needed=["amount", "sales_stage", "opportunity_type",
                           "expected_closed_date"],
            filters={**OPEN, "opportunity_type": ["Renewal"],
                     "expected_closed_date": "@overdue"},
            group_by="product_sub_category",
            layout_hint="narrow", aspect_group="what went backwards",
            shows="renewals that should already have been signed"),
    ])

# ---------------------------------------------------------------------------
# Sales Manager — the team · what is live · the patterns
# ---------------------------------------------------------------------------

M_TEAM_PERF = Report(
    id="M_TEAM_PERF",
    stage="REP_EXECUTION",
    name="Team Performance",
    aspect="team_performance",
    role="sales_manager",
    question="What the team closed, rep by rep",
    default_period="This quarter",
    defaults_summary="Closed Won counted as closed · every rep · all products",
    metrics=[
        ReportMetric(
            label="Won value by rep", query_type="grouped_sum",
            base_table="opportunities",
            fields_needed=["amount", "sales_stage", "closed_date",
                           "assigned_user_id"],
            filters={"sales_stage": ["Closed Won"], "closed_date": "@period"},
            group_by="assigned_user_id",
            layout_hint="narrow", aspect_group="who closed what",
            shows="closed value and deal count against each rep's name"),
        ReportMetric(
            label="Won and lost by rep", query_type="grouped_count",
            base_table="opportunities",
            fields_needed=["sales_stage", "closed_date", "assigned_user_id"],
            filters={"sales_stage": ["Closed Won", "Closed Lost"],
                     "closed_date": "@period"},
            group_by="assigned_user_id and sales_stage",
            layout_hint="wide", aspect_group="who closed what",
            shows="the win and loss counts each rep's rate is worked out from"),
        ReportMetric(
            label="Average deal size by rep", query_type="grouped_sum",
            base_table="opportunities",
            fields_needed=["amount", "sales_stage", "closed_date",
                           "assigned_user_id"],
            filters={"sales_stage": ["Closed Won"], "closed_date": "@period"},
            group_by="assigned_user_id",
            layout_hint="narrow", aspect_group="how they are working",
            shows="value and count per rep, so the average size is readable"),
        ReportMetric(
            label="Won deals by rep and product", query_type="grouped_sum",
            base_table="opportunities",
            fields_needed=["amount", "sales_stage", "closed_date",
                           "assigned_user_id", "product_sub_category"],
            filters={"sales_stage": ["Closed Won"], "closed_date": "@period"},
            group_by="assigned_user_id and product_sub_category",
            layout_hint="wide", aspect_group="how they are working",
            shows="what each rep actually sells"),
        ReportMetric(
            label="Deals moved forward in the last 14 days",
            query_type="grouped_count", base_table="opportunities",
            fields_needed=["sales_stage", "updated_at", "assigned_user_id"],
            filters={**OPEN, "updated_at": "@moved_14d"},
            group_by="assigned_user_id",
            layout_hint="narrow", aspect_group="how they are working",
            shows="who is actively working their book this fortnight"),
    ])

M_LIVE_PIPELINE = Report(
    id="M_LIVE_PIPELINE",
    stage="DEAL_PIPELINE",
    name="Live Pipeline & Follow-ups",
    aspect="live_pipeline",
    role="sales_manager",
    question="What is in play right now, and who is sitting on it",
    default_period="This quarter",
    defaults_summary="open deals · leads in New and Assigned · every rep",
    metrics=[
        ReportMetric(
            label="Open pipeline by rep", query_type="grouped_sum",
            base_table="opportunities",
            fields_needed=["amount", "sales_stage", "assigned_user_id"],
            filters=dict(OPEN), group_by="assigned_user_id",
            layout_hint="narrow", aspect_group="what is open",
            shows="how much live value each rep is carrying"),
        ReportMetric(
            label="Deals expected to close this month, by rep",
            query_type="grouped_sum", base_table="opportunities",
            fields_needed=["amount", "sales_stage", "expected_closed_date",
                           "assigned_user_id"],
            filters={**OPEN, "expected_closed_date": "@this_month"},
            group_by="assigned_user_id",
            layout_hint="narrow", aspect_group="what is open",
            shows="the month's commitment, rep by rep"),
        ReportMetric(
            label="Unworked leads by rep", query_type="grouped_count",
            base_table="leads",
            fields_needed=["status", "assigned_user_id"],
            filters={"status": ["New", "Assigned"]},
            group_by="assigned_user_id",
            layout_hint="narrow", aspect_group="what is waiting",
            shows="leads handed out and not yet picked up"),
        ReportMetric(
            label="Leads sitting more than 15 days", query_type="grouped_count",
            base_table="leads",
            fields_needed=["status", "updated_at", "assigned_user_id"],
            filters={"status": ["New", "Assigned"],
                     "updated_at": "@untouched_15d"},
            group_by="assigned_user_id",
            layout_hint="narrow", aspect_group="what is waiting",
            shows="who has leads going cold on their desk"),
        ReportMetric(
            label="Deals with no movement in 14 days, by rep",
            query_type="grouped_sum", base_table="opportunities",
            fields_needed=["amount", "sales_stage", "updated_at",
                           "assigned_user_id"],
            filters={**OPEN, "updated_at": "@stale_14d"},
            group_by="assigned_user_id",
            layout_hint="narrow", aspect_group="what is drifting",
            shows="open value that has not been touched in a fortnight"),
    ])

M_WIN_LOSS = Report(
    id="M_WIN_LOSS",
    stage="DEAL_CLOSING",
    name="Win/Loss Analysis",
    aspect="patterns",
    role="sales_manager",
    question="What is going right, and what keeps going wrong",
    default_period="This quarter",
    defaults_summary="Closed Won and Closed Lost only · all products · all sources",
    metrics=[
        ReportMetric(
            label="Won against lost", query_type="grouped_count",
            base_table="opportunities",
            fields_needed=["sales_stage", "closed_date"],
            filters={"sales_stage": ["Closed Won", "Closed Lost"],
                     "closed_date": "@period"},
            group_by="sales_stage",
            layout_hint="narrow", aspect_group="overview",
            shows="the period's win and loss counts and values"),
        ReportMetric(
            label="Why deals were lost", query_type="grouped_count",
            base_table="opportunities",
            fields_needed=["sales_stage", "lost_reason", "closed_date"],
            filters={"sales_stage": ["Closed Lost"], "closed_date": "@period"},
            group_by="lost_reason",
            layout_hint="narrow", aspect_group="overview",
            shows="lost reasons ranked, biggest first"),
        ReportMetric(
            label="Won and lost by lead source", query_type="grouped_count",
            base_table="opportunities",
            fields_needed=["sales_stage", "lead_source", "closed_date"],
            filters={"sales_stage": ["Closed Won", "Closed Lost"],
                     "closed_date": "@period"},
            group_by="lead_source and sales_stage",
            layout_hint="wide", aspect_group="cuts",
            shows="which sources bring business that actually closes"),
        ReportMetric(
            label="Won and lost by product", query_type="grouped_count",
            base_table="opportunities",
            fields_needed=["sales_stage", "product_sub_category",
                           "closed_date"],
            filters={"sales_stage": ["Closed Won", "Closed Lost"],
                     "closed_date": "@period"},
            group_by="product_sub_category and sales_stage",
            layout_hint="wide", aspect_group="cuts",
            shows="which products are hard to close"),
        ReportMetric(
            label="Won then refunded", query_type="grouped_sum",
            base_table="opportunities",
            fields_needed=["amount", "sales_stage", "closed_date"],
            filters={"sales_stage": ["Won_Discontinued"],
                     "closed_date": "@period"},
            group_by="closed_date (by month)",
            layout_hint="narrow", aspect_group="cuts",
            shows="business won and then handed back"),
    ])

# ---------------------------------------------------------------------------
# Sales Executive — deals · leads · renewals
#
# No @me filter by default. "Sales Executive" is a role, not a person (20 Aug
# ruling); if the person names themselves the router adds the filter.
# ---------------------------------------------------------------------------

E_DEALS_TO_CLOSE = Report(
    id="E_DEALS_TO_CLOSE",
    stage="DEAL_PIPELINE",
    name="Deals To Close This Quarter",
    aspect="deals",
    role="sales_executive",
    question="Which deals need pushing, and in what order",
    default_period="This quarter",
    defaults_summary="open deals only · every stage still live · all products",
    metrics=[
        ReportMetric(
            label="Open deals closing this quarter", query_type="list",
            base_table="opportunities",
            fields_needed=["name", "amount", "sales_stage",
                           "expected_closed_date", "assigned_user_id"],
            filters={**OPEN, "expected_closed_date": "@period_close"},
            layout_hint="wide", aspect_group="the worklist",
            shows="each deal with its value, stage and expected close date"),
        ReportMetric(
            label="Deals past their close date", query_type="list",
            base_table="opportunities",
            fields_needed=["name", "amount", "sales_stage",
                           "expected_closed_date"],
            filters={**OPEN, "expected_closed_date": "@overdue"},
            layout_hint="wide", aspect_group="the worklist",
            shows="deals whose promised date has gone by"),
        ReportMetric(
            label="Deals at negotiation stage", query_type="list",
            base_table="opportunities",
            fields_needed=["name", "amount", "sales_stage",
                           "expected_closed_date"],
            filters={"sales_stage": ["Negotiation/Review"]},
            layout_hint="wide", aspect_group="closest to signing",
            shows="the deals nearest to signature"),
        ReportMetric(
            label="Deals not touched in 14 days", query_type="list",
            base_table="opportunities",
            fields_needed=["name", "amount", "sales_stage", "updated_at"],
            filters={**OPEN, "updated_at": "@stale_14d"},
            layout_hint="wide", aspect_group="going cold",
            shows="open deals that have gone quiet"),
        ReportMetric(
            label="Biggest open deals", query_type="list",
            base_table="opportunities",
            fields_needed=["name", "amount", "sales_stage",
                           "expected_closed_date"],
            filters=dict(OPEN),
            layout_hint="wide", aspect_group="going cold",
            shows="the highest-value deals still in play, largest first"),
    ])

E_LEADS_TO_WORK = Report(
    id="E_LEADS_TO_WORK",
    stage="LEAD_INTAKE",
    name="Leads Waiting To Be Worked",
    aspect="leads",
    role="sales_executive",
    question="Which leads are waiting, and which ones first",
    default_period="This quarter",
    defaults_summary="leads in New and Assigned only · every source",
    metrics=[
        ReportMetric(
            label="Leads waiting to be picked up", query_type="list",
            base_table="leads",
            fields_needed=["last_name", "status", "lead_source", "created_at",
                           "assigned_user_id"],
            filters={"status": ["New", "Assigned"]},
            layout_hint="wide", aspect_group="the worklist",
            shows="each waiting lead with its source and how old it is"),
        ReportMetric(
            label="Waiting leads by source", query_type="grouped_count",
            base_table="leads", fields_needed=["status", "lead_source"],
            filters={"status": ["New", "Assigned"]}, group_by="lead_source",
            layout_hint="narrow", aspect_group="where they came from",
            shows="where the waiting leads are coming from"),
        ReportMetric(
            label="Partner-referred leads waiting", query_type="list",
            base_table="leads",
            fields_needed=["last_name", "status", "lead_source",
                           "partner_name_c", "created_at"],
            filters={"status": ["New", "Assigned"], "lead_source": ["Partner"]},
            layout_hint="wide", aspect_group="where they came from",
            shows="leads a partner sent and is waiting to hear back on"),
        ReportMetric(
            label="How long leads have been waiting",
            query_type="grouped_count", base_table="leads",
            fields_needed=["status", "created_at"],
            filters={"status": ["New", "Assigned"]},
            group_by="created_at (by month)",
            layout_hint="narrow", aspect_group="how old they are",
            shows="the age of the waiting pile, oldest first"),
        ReportMetric(
            label="What waiting leads are asking about",
            query_type="grouped_count", base_table="leads",
            fields_needed=["status", "product_sub_category"],
            filters={"status": ["New", "Assigned"]},
            group_by="product_sub_category",
            layout_hint="narrow", aspect_group="how old they are",
            shows="which product the waiting leads came in for"),
    ])

E_RENEWALS = Report(
    id="E_RENEWALS",
    stage="RENEWAL_HEALTH",
    name="Renewals Due & At Risk",
    aspect="renewals",
    role="sales_executive",
    question="Which renewals are due, and which look shaky",
    default_period="This quarter",
    defaults_summary="active contracts ending within 90 days · open renewal deals",
    metrics=[
        ReportMetric(
            label="Contracts ending in the next 90 days", query_type="list",
            base_table="contracts",
            fields_needed=["name", "status", "end_date", "no_of_user_c",
                           "assigned_user_id"],
            filters={"status": ["Active"], "end_date": "@next_90d"},
            layout_hint="wide", aspect_group="due soon",
            shows="each contract with its end date and how many users it covers"),
        ReportMetric(
            label="Renewals due, by month", query_type="grouped_count",
            base_table="contracts", fields_needed=["status", "end_date"],
            filters={"status": ["Active"], "end_date": "@next_90d"},
            group_by="end_date (by month)",
            layout_hint="narrow", aspect_group="due soon",
            shows="how the renewal load falls across the next three months"),
        ReportMetric(
            label="Renewal deals already overdue", query_type="list",
            base_table="opportunities",
            fields_needed=["name", "amount", "sales_stage", "opportunity_type",
                           "expected_closed_date"],
            filters={**OPEN, "opportunity_type": ["Renewal"],
                     "expected_closed_date": "@overdue"},
            layout_hint="wide", aspect_group="at risk",
            shows="renewal deals whose date has already passed"),
        ReportMetric(
            label="Renewal deals gone quiet", query_type="list",
            base_table="opportunities",
            fields_needed=["name", "amount", "sales_stage", "opportunity_type",
                           "updated_at"],
            filters={**OPEN, "opportunity_type": ["Renewal"],
                     "updated_at": "@stale_30d"},
            layout_hint="wide", aspect_group="at risk",
            shows="renewals nobody has touched in a month"),
        ReportMetric(
            label="Contracts ended mid-term recently", query_type="list",
            base_table="contracts",
            fields_needed=["name", "status", "end_date", "updated_at"],
            filters={"status": ["Discontinued"], "updated_at": "@period"},
            layout_hint="wide", aspect_group="at risk",
            shows="who has already walked, as a warning of what to watch"),
    ])


# Kept for the modification loop's "that belongs to a different report" check.
ASPECTS = {
    "director": ["closed_business", "pipeline", "risk"],
    "sales_manager": ["team_performance", "live_pipeline", "patterns"],
    "sales_executive": ["deals", "leads", "renewals"],
}


# What each aspect covers, in one line. Used when a modification proposes a new
# table: the model has to say which part of the job the table belongs to, and it
# can only answer honestly if the parts are named for it.
ASPECT_MEANING = {
    "closed_business": "money already closed, and which way it is trending",
    "pipeline": "open deals — where they sit, when they are due, what is "
                "slipping",
    "risk": "the book already won: contracts ending, mid-term exits, "
            "won-then-refunded, overdue renewals",
    "team_performance": "each rep's closed output — value, counts, win rate, "
                        "deal size",
    "live_pipeline": "what is open and who is sitting on it — unworked leads, "
                     "stale deals, this month's commitments",
    "patterns": "why deals are won and lost — loss reasons, win rates by "
                "source and product",
    "deals": "the deals worklist — what to push today",
    "leads": "the leads worklist — what to pick up today",
    "renewals": "renewals due and renewals at risk",
}


def pool(role: str) -> list:
    """Everything this role could be shown. The selector picks five (§2)."""
    return [r for r in ALL_REPORTS if r.role == role]


def for_role(role: str) -> list:
    """The role's pool. Named for the callers that predate the pool."""
    return pool(role)


def aspect_of(report_id: str) -> str:
    report = BY_ID.get(report_id)
    return report.aspect if report else ""


# ---------------------------------------------------------------------------
# validation — the boot gate
# ---------------------------------------------------------------------------

def _field_exists(idx, table: str, name: str, joins: list) -> bool:
    """Is this a real column on the base table, its _cstm, or a named join?"""
    if idx.get_field(table, name):
        return True
    return any(idx.get_field(j, name) for j in (joins or []))


def _group_fields(group_by: str) -> list:
    """The field names inside a group-by phrase.

    Group-by is written as English — "closed_date (by month)", "lead_source and
    sales_stage" — because the planner writes the actual expression and MySQL
    date functions are its business, not the definition's. What the definition
    must still guarantee is that every field NAMED there is real, so pull the
    bare identifiers back out and check those.
    """
    words = str(group_by or "").replace("(", " ").replace(")", " ").split()
    skip = {"by", "and", "month", "quarter", "week", "day", "year", "the",
            "this", "period", "same", "window", "a", "ago", "one", "row",
            "per", "each"}
    return [w for w in words if w.lower() not in skip and w.isidentifier()]


def validate_report(report: Report, idx) -> list:
    """Every reason this report cannot be built. Empty means it ships."""
    errors = []
    for m in report.metrics:
        where = f"{report.id}/{m.label}"

        if not idx.table_exists(m.base_table):
            errors.append(f"{where}: table {m.base_table} is not in the schema")
            continue
        for j in m.joins:
            if not idx.table_exists(j):
                errors.append(f"{where}: joined table {j} is not in the schema")

        for name in m.fields_needed:
            if not _field_exists(idx, m.base_table, name, m.joins):
                errors.append(f"{where}: field {name} is not on "
                              f"{m.base_table}")

        for key, value in (m.filters or {}).items():
            name = key[:-1] if key.endswith(NOT) else key
            if not _field_exists(idx, m.base_table, name, m.joins):
                errors.append(f"{where}: filter field {name} is not on "
                              f"{m.base_table}")
                continue
            if isinstance(value, str):
                if value.startswith("@") and value not in VARIABLES:
                    errors.append(f"{where}: unknown variable {value}")
                continue
            keys = idx.enum_keys(m.base_table, name)
            if keys is None:
                continue           # not a dropdown — nothing to check against
            for v in value:
                if v not in keys:
                    errors.append(f"{where}: {v!r} is not a value "
                                  f"{m.base_table}.{name} has ever held")

        for name in _group_fields(m.group_by):
            if not _field_exists(idx, m.base_table, name, m.joins):
                errors.append(f"{where}: group-by field {name} is not on "
                              f"{m.base_table}")

        if m.layout_hint not in ("auto", "wide", "narrow"):
            errors.append(f"{where}: layout_hint {m.layout_hint!r} is not "
                          f"auto, wide or narrow")

    # A range, not a number. How many tables a report carries is a property of
    # the QUESTION — "what did we close" needs several cuts of the money to be
    # worth reading; "what are partners sending us" is answered by fewer. Every
    # report having exactly five meant some were padded to reach it and others
    # cramped to stay within it. The bounds here are only the two honest
    # limits: below two it is a single number wearing a report's title, and
    # above seven nobody reads to the bottom.
    if not MIN_TABLES <= len(report.metrics) <= MAX_TABLES:
        errors.append(f"{report.id}: {len(report.metrics)} tables — a report "
                      f"is {MIN_TABLES} to {MAX_TABLES}")
    return errors


SHOWN = 5          # suggestions on a role screen
MIN_TABLES = 2     # fewer is a number, not a report
MAX_TABLES = 7     # more and nobody reads to the bottom


def validate_all(idx) -> list:
    """Called at startup. Anything here stops the server from booting.

    Supersedes the v1.2 check that each role had exactly its three aspects —
    a pool is meant to be larger than what gets shown, so that check now fails
    by design. What matters instead is that the pool can actually SATISFY the
    selector: enough entries to fill a screen, and enough distinct stages that
    five picks can be five different subjects (§2.3).
    """
    errors = []
    for report in ALL_REPORTS:
        errors.extend(validate_report(report, idx))
        if report.stage not in STAGES:
            errors.append(f"{report.id}: stage {report.stage!r} is not one of "
                          f"the sales-process stages")

    seen = {}
    for report in ALL_REPORTS:
        if report.id in seen:
            errors.append(f"{report.id}: two reports share this id")
        seen[report.id] = report

    for role in {r.role for r in ALL_REPORTS}:
        entries = pool(role)
        stages = {r.stage for r in entries}
        if len(entries) < SHOWN:
            errors.append(f"{role}: pool of {len(entries)} cannot fill a "
                          f"screen of {SHOWN}")
        if len(stages) < SHOWN:
            errors.append(f"{role}: pool covers only {len(stages)} stages, so "
                          f"{SHOWN} non-overlapping picks are impossible")
    return errors

# ---------------------------------------------------------------------------
# The rest of the pool — the stages the first nine never look at.
#
# Five suggestions drawn from nine reports that all read the deal pipeline
# would say the same thing five ways. These cover where the business actually
# comes from: partners, products, sources, geography, and the way deals drift.
# ---------------------------------------------------------------------------

D_PARTNER = Report(
    id="D_PARTNER",
    stage="PARTNER_CHANNEL",
    name="Partner Channel Health",
    aspect="partner",
    role="director",
    question="What the partner channel is actually bringing in",
    default_period="This financial year",
    defaults_summary="partner-sourced leads and deals · all products",
    metrics=[
        ReportMetric(
            label="Partner-referred leads by status", query_type="grouped_count",
            base_table="leads", fields_needed=["status", "lead_source"],
            filters={"lead_source": ["Partner"]}, group_by="status",
            layout_hint="narrow", aspect_group="what comes in",
            shows="how many partner leads arrive and what becomes of them"),
        ReportMetric(
            label="Won value from partner-sourced deals",
            query_type="grouped_sum", base_table="opportunities",
            fields_needed=["amount", "sales_stage", "lead_source",
                           "closed_date"],
            filters={"sales_stage": ["Closed Won"], "lead_source": ["Partner"],
                     "closed_date": "@period"},
            group_by="closed_date (by month)",
            layout_hint="narrow", aspect_group="what comes in",
            shows="the money the channel actually closed, month by month"),
        ReportMetric(
            label="Won and lost on partner deals", query_type="grouped_count",
            base_table="opportunities",
            fields_needed=["sales_stage", "lead_source", "closed_date"],
            filters={"sales_stage": ["Closed Won", "Closed Lost"],
                     "lead_source": ["Partner"], "closed_date": "@period"},
            group_by="sales_stage",
            layout_hint="narrow", aspect_group="how well it converts",
            shows="whether partner business closes better or worse than the rest"),
        ReportMetric(
            label="Commission still pending", query_type="grouped_sum",
            base_table="opportunities",
            fields_needed=["commission_amount_c", "commission_status_c",
                           "sales_stage", "closed_date"],
            filters={"commission_status_c": ["Pending"],
                     "sales_stage": ["Closed Won"], "closed_date": "@period"},
            group_by="commission_status_c",
            layout_hint="narrow", aspect_group="how well it converts",
            shows="commission owed on won business but not yet paid out"),
    ])

D_PRODUCT_MIX = Report(
    id="D_PRODUCT_MIX",
    stage="PRODUCT_MIX",
    name="Product Mix & Dependency",
    aspect="product",
    role="director",
    question="How much of the business rests on one product",
    default_period="This financial year",
    defaults_summary="Closed Won only · every product",
    metrics=[
        ReportMetric(
            label="Won value by product", query_type="grouped_sum",
            base_table="opportunities",
            fields_needed=["amount", "sales_stage", "product_sub_category",
                           "closed_date"],
            filters={"sales_stage": ["Closed Won"], "closed_date": "@period"},
            group_by="product_sub_category",
            layout_hint="narrow", aspect_group="where the money is",
            shows="each product's share of the year's closed money"),
        ReportMetric(
            label="Won and lost by product", query_type="grouped_count",
            base_table="opportunities",
            fields_needed=["sales_stage", "product_sub_category",
                           "closed_date"],
            filters={"sales_stage": ["Closed Won", "Closed Lost"],
                     "closed_date": "@period"},
            group_by="product_sub_category and sales_stage",
            layout_hint="wide", aspect_group="where the money is",
            shows="which products are hard to close"),
        ReportMetric(
            label="Open pipeline by product", query_type="grouped_sum",
            base_table="opportunities",
            fields_needed=["amount", "sales_stage", "product_sub_category"],
            filters=dict(OPEN), group_by="product_sub_category",
            layout_hint="narrow", aspect_group="what is behind it",
            shows="whether the other products have anything coming"),
        ReportMetric(
            label="Active contracts by product", query_type="grouped_count",
            base_table="contracts",
            fields_needed=["status", "product_sub_category", "no_of_user_c"],
            filters={"status": ["Active"]}, group_by="product_sub_category",
            layout_hint="narrow", aspect_group="what is behind it",
            shows="the installed base each product carries"),
    ])

D_SOURCE_ROI = Report(
    id="D_SOURCE_ROI",
    stage="LEAD_INTAKE",
    name="Where Our Business Comes From",
    aspect="source",
    role="director",
    question="Which sources bring business worth having",
    default_period="This financial year",
    defaults_summary="every lead source · all products",
    metrics=[
        ReportMetric(
            label="Leads by source", query_type="grouped_count",
            base_table="leads", fields_needed=["lead_source", "created_at"],
            filters={"created_at": "@period"}, group_by="lead_source",
            layout_hint="narrow", aspect_group="what arrives",
            shows="the volume each source sends"),
        ReportMetric(
            label="What happened to those leads", query_type="grouped_count",
            base_table="leads",
            fields_needed=["lead_source", "status", "created_at"],
            filters={"created_at": "@period"},
            group_by="lead_source and status",
            layout_hint="wide", aspect_group="what arrives",
            shows="how many converted, and how many died, by source"),
        ReportMetric(
            label="Won value by source", query_type="grouped_sum",
            base_table="opportunities",
            fields_needed=["amount", "sales_stage", "lead_source",
                           "closed_date"],
            filters={"sales_stage": ["Closed Won"], "closed_date": "@period"},
            group_by="lead_source",
            layout_hint="narrow", aspect_group="what it is worth",
            shows="the money each source actually produced"),
        ReportMetric(
            label="Won and lost by source", query_type="grouped_count",
            base_table="opportunities",
            fields_needed=["sales_stage", "lead_source", "closed_date"],
            filters={"sales_stage": ["Closed Won", "Closed Lost"],
                     "closed_date": "@period"},
            group_by="lead_source and sales_stage",
            layout_hint="wide", aspect_group="what it is worth",
            shows="which sources bring business that actually closes"),
        ReportMetric(
            label="Why leads from each source died",
            query_type="grouped_count", base_table="leads",
            fields_needed=["lead_source", "status", "lost_reason",
                           "created_at"],
            filters={"status": ["Dead"], "created_at": "@period"},
            group_by="lost_reason",
            layout_hint="narrow", aspect_group="what it is worth",
            shows="the reasons behind the leads that went nowhere"),
    ])

D_GEOGRAPHY = Report(
    id="D_GEOGRAPHY",
    stage="GEOGRAPHY_SEGMENT",
    name="Where Our Customers Are",
    aspect="geography",
    role="director",
    question="Which states and industries the business sits in",
    default_period="This financial year",
    defaults_summary="every state and industry · accounts on the books",
    metrics=[
        ReportMetric(
            label="Accounts by state", query_type="grouped_count",
            base_table="accounts", fields_needed=["state"],
            group_by="state",
            layout_hint="narrow", aspect_group="where we are",
            shows="how the customer base spreads across the country"),
        ReportMetric(
            label="Accounts by industry", query_type="grouped_count",
            base_table="accounts", fields_needed=["industry"],
            group_by="industry",
            layout_hint="narrow", aspect_group="where we are",
            shows="the industries we actually sell into"),
        ReportMetric(
            label="New accounts this period by state",
            query_type="grouped_count", base_table="accounts",
            fields_needed=["state", "created_at"],
            filters={"created_at": "@period"}, group_by="state",
            layout_hint="narrow", aspect_group="where we are growing",
            shows="where the growth is coming from"),
        ReportMetric(
            label="New accounts by industry", query_type="grouped_count",
            base_table="accounts", fields_needed=["industry", "created_at"],
            filters={"created_at": "@period"}, group_by="industry",
            layout_hint="narrow", aspect_group="where we are growing",
            shows="which industries are opening up"),
    ])

M_LEAD_QUALITY = Report(
    id="M_LEAD_QUALITY",
    stage="LEAD_QUALIFICATION",
    name="Lead Quality by Rep",
    aspect="lead_quality",
    role="sales_manager",
    question="Who is converting the leads they are given, and who is killing them",
    default_period="This quarter",
    defaults_summary="leads created in the period · every rep · every source",
    metrics=[
        ReportMetric(
            label="What each rep did with their leads",
            query_type="grouped_count", base_table="leads",
            fields_needed=["status", "assigned_user_id", "created_at"],
            filters={"created_at": "@period"},
            group_by="assigned_user_id and status",
            layout_hint="wide", aspect_group="the outcome",
            shows="converted, dead and still open, rep by rep"),
        ReportMetric(
            label="Why leads were declared dead", query_type="grouped_count",
            base_table="leads",
            fields_needed=["status", "lost_reason", "created_at"],
            filters={"status": ["Dead"], "created_at": "@period"},
            group_by="lost_reason",
            layout_hint="narrow", aspect_group="the outcome",
            shows="the reasons given, biggest first"),
        ReportMetric(
            label="Dead leads by rep and reason", query_type="grouped_count",
            base_table="leads",
            fields_needed=["status", "lost_reason", "assigned_user_id",
                           "created_at"],
            filters={"status": ["Dead"], "created_at": "@period"},
            group_by="assigned_user_id and lost_reason",
            layout_hint="wide", aspect_group="who says what",
            shows="whether one desk records a reason far more than the others"),
        ReportMetric(
            label="Leads still waiting, by rep", query_type="grouped_count",
            base_table="leads", fields_needed=["status", "assigned_user_id"],
            filters={"status": ["New", "Assigned"]}, group_by="assigned_user_id",
            layout_hint="narrow", aspect_group="who says what",
            shows="what is sitting unworked on each desk right now"),
        ReportMetric(
            label="Converted leads by source", query_type="grouped_count",
            base_table="leads",
            fields_needed=["status", "lead_source", "created_at"],
            filters={"status": ["Converted"], "created_at": "@period"},
            group_by="lead_source",
            layout_hint="narrow", aspect_group="who says what",
            shows="which sources are producing the conversions"),
    ])

M_DRIFT = Report(
    id="M_DRIFT",
    stage="DEAL_MOVEMENT",
    name="Deals Drifting & Stalling",
    aspect="drift",
    role="sales_manager",
    question="Which deals have stopped moving, and on whose desk",
    default_period="This quarter",
    defaults_summary="open deals only · every rep · all products",
    metrics=[
        ReportMetric(
            label="Deals whose close date keeps moving",
            query_type="grouped_count", base_table="opportunities",
            fields_needed=["sales_stage", "expected_closedate_count_c",
                           "assigned_user_id"],
            filters=dict(OPEN), group_by="assigned_user_id",
            layout_hint="narrow", aspect_group="what is drifting",
            shows="rep by rep, how often close dates are being pushed"),
        ReportMetric(
            label="Deals with no movement in 30 days",
            query_type="grouped_sum", base_table="opportunities",
            fields_needed=["amount", "sales_stage", "updated_at",
                           "assigned_user_id"],
            filters={**OPEN, "updated_at": "@stale_30d"},
            group_by="assigned_user_id",
            layout_hint="narrow", aspect_group="what is drifting",
            shows="the value sitting untouched on each desk"),
        ReportMetric(
            label="Where the stalled deals are stuck",
            query_type="grouped_sum", base_table="opportunities",
            fields_needed=["amount", "sales_stage", "updated_at"],
            filters={**OPEN, "updated_at": "@stale_30d"},
            group_by="sales_stage",
            layout_hint="narrow", aspect_group="where it is stuck",
            shows="whether they stall early or near the line"),
        ReportMetric(
            label="Deals past their close date, by rep",
            query_type="grouped_sum", base_table="opportunities",
            fields_needed=["amount", "sales_stage", "expected_closed_date",
                           "assigned_user_id"],
            filters={**OPEN, "expected_closed_date": "@overdue"},
            group_by="assigned_user_id",
            layout_hint="narrow", aspect_group="where it is stuck",
            shows="promises already broken, rep by rep"),
        ReportMetric(
            label="The stalled deals themselves", query_type="list",
            base_table="opportunities",
            fields_needed=["name", "amount", "sales_stage", "updated_at",
                           "expected_closed_date", "assigned_user_id"],
            filters={**OPEN, "updated_at": "@stale_30d"},
            layout_hint="wide", aspect_group="what to raise",
            shows="the actual deals to put on the next team meeting"),
    ])

M_COVERAGE = Report(
    id="M_COVERAGE",
    stage="DEAL_PIPELINE",
    name="Can The Team Cover The Quarter",
    aspect="coverage",
    role="sales_manager",
    question="Is there enough open pipeline behind what each rep usually closes",
    default_period="This quarter",
    defaults_summary="open pipeline against the rep's own recent closing rate",
    # NOTE: the CRM holds no targets, quotas or budgets — verified, and stated
    # in roles.BUSINESS_CONTEXT. So "coverage" here is measured against each
    # rep's OWN trailing record rather than against a number nobody has set.
    # This replaces the master prompt's M10, which assumed a quota field.
    metrics=[
        ReportMetric(
            label="Open pipeline by rep", query_type="grouped_sum",
            base_table="opportunities",
            fields_needed=["amount", "sales_stage", "assigned_user_id"],
            filters=dict(OPEN), group_by="assigned_user_id",
            layout_hint="narrow", aspect_group="what is available",
            shows="live value carried by each rep"),
        ReportMetric(
            label="What each rep closed last quarter",
            query_type="grouped_sum", base_table="opportunities",
            fields_needed=["amount", "sales_stage", "closed_date",
                           "assigned_user_id"],
            filters={"sales_stage": ["Closed Won"],
                     "closed_date": "@last_quarter"},
            group_by="assigned_user_id",
            layout_hint="narrow", aspect_group="what is available",
            shows="the rep's own recent record, to read the pipeline against"),
        ReportMetric(
            label="Due to close this month, by rep", query_type="grouped_sum",
            base_table="opportunities",
            fields_needed=["amount", "sales_stage", "expected_closed_date",
                           "assigned_user_id"],
            filters={**OPEN, "expected_closed_date": "@this_month"},
            group_by="assigned_user_id",
            layout_hint="narrow", aspect_group="what is committed",
            shows="the month's commitment, rep by rep"),
        ReportMetric(
            label="Open pipeline by stage and rep", query_type="grouped_sum",
            base_table="opportunities",
            fields_needed=["amount", "sales_stage", "assigned_user_id"],
            filters=dict(OPEN), group_by="assigned_user_id and sales_stage",
            layout_hint="wide", aspect_group="what is committed",
            shows="how near the line each rep's pipeline actually is"),
        ReportMetric(
            label="Won and lost by rep, last quarter",
            query_type="grouped_count", base_table="opportunities",
            fields_needed=["sales_stage", "closed_date", "assigned_user_id"],
            filters={"sales_stage": ["Closed Won", "Closed Lost"],
                     "closed_date": "@last_quarter"},
            group_by="assigned_user_id and sales_stage",
            layout_hint="wide", aspect_group="what is committed",
            shows="the rate to expect this pipeline to convert at"),
    ])

E_TRACTION = Report(
    id="E_TRACTION",
    stage="DEAL_MOVEMENT",
    name="Deals Losing Traction",
    aspect="traction",
    role="sales_executive",
    question="Which deals are slipping away quietly",
    default_period="This quarter",
    defaults_summary="open deals only · every stage still live",
    metrics=[
        ReportMetric(
            label="Deals not touched in 30 days", query_type="list",
            base_table="opportunities",
            fields_needed=["name", "amount", "sales_stage", "updated_at",
                           "expected_closed_date"],
            filters={**OPEN, "updated_at": "@stale_30d"},
            layout_hint="wide", aspect_group="gone quiet",
            shows="the deals nobody has spoken to in a month"),
        ReportMetric(
            label="Deals past their close date", query_type="list",
            base_table="opportunities",
            fields_needed=["name", "amount", "sales_stage",
                           "expected_closed_date"],
            filters={**OPEN, "expected_closed_date": "@overdue"},
            layout_hint="wide", aspect_group="gone quiet",
            shows="deals whose promised date has already gone"),
        ReportMetric(
            label="Where the quiet deals are stuck",
            query_type="grouped_sum", base_table="opportunities",
            fields_needed=["amount", "sales_stage", "updated_at"],
            filters={**OPEN, "updated_at": "@stale_30d"},
            group_by="sales_stage",
            layout_hint="narrow", aspect_group="the shape of it",
            shows="which stage they stopped at"),
        ReportMetric(
            label="Quiet deals by product", query_type="grouped_sum",
            base_table="opportunities",
            fields_needed=["amount", "sales_stage", "updated_at",
                           "product_sub_category"],
            filters={**OPEN, "updated_at": "@stale_30d"},
            group_by="product_sub_category",
            layout_hint="narrow", aspect_group="the shape of it",
            shows="whether one product is harder to keep moving"),
    ])

E_WON = Report(
    id="E_WON",
    stage="DEAL_CLOSING",
    name="What Was Won This Quarter",
    aspect="won",
    role="sales_executive",
    question="What has actually been closed, and what it was made of",
    default_period="This quarter",
    defaults_summary="Closed Won only · all products",
    metrics=[
        ReportMetric(
            label="Deals won this quarter", query_type="list",
            base_table="opportunities",
            fields_needed=["name", "amount", "product_sub_category",
                           "opportunity_type", "closed_date",
                           "assigned_user_id"],
            filters={"sales_stage": ["Closed Won"], "closed_date": "@period"},
            layout_hint="wide", aspect_group="what closed",
            shows="every deal signed in the period"),
        ReportMetric(
            label="Won value by product", query_type="grouped_sum",
            base_table="opportunities",
            fields_needed=["amount", "sales_stage", "product_sub_category",
                           "closed_date"],
            filters={"sales_stage": ["Closed Won"], "closed_date": "@period"},
            group_by="product_sub_category",
            layout_hint="narrow", aspect_group="what it was made of",
            shows="which products the wins came from"),
        ReportMetric(
            label="New business against renewals", query_type="grouped_sum",
            base_table="opportunities",
            fields_needed=["amount", "sales_stage", "opportunity_type",
                           "closed_date"],
            filters={"sales_stage": ["Closed Won"], "closed_date": "@period"},
            group_by="opportunity_type",
            layout_hint="narrow", aspect_group="what it was made of",
            shows="how much was won fresh and how much was kept"),
        ReportMetric(
            label="Won and lost this quarter", query_type="grouped_count",
            base_table="opportunities",
            fields_needed=["sales_stage", "closed_date"],
            filters={"sales_stage": ["Closed Won", "Closed Lost"],
                     "closed_date": "@period"},
            group_by="sales_stage",
            layout_hint="narrow", aspect_group="what it was made of",
            shows="the period's strike rate"),
    ])

E_PARTNER_BOOK = Report(
    id="E_PARTNER_BOOK",
    stage="PARTNER_CHANNEL",
    name="Partner-Referred Book",
    aspect="partner",
    role="sales_executive",
    question="What partners have sent us, and what still needs answering",
    default_period="This quarter",
    defaults_summary="partner-sourced leads and deals",
    metrics=[
        ReportMetric(
            label="Partner leads waiting", query_type="list",
            base_table="leads",
            fields_needed=["last_name", "status", "lead_source",
                           "partner_name_c", "created_at", "assigned_user_id"],
            filters={"status": ["New", "Assigned"], "lead_source": ["Partner"]},
            layout_hint="wide", aspect_group="needs answering",
            shows="each waiting lead and the partner who sent it"),
        ReportMetric(
            label="Open partner deals", query_type="list",
            base_table="opportunities",
            fields_needed=["name", "amount", "sales_stage", "lead_source",
                           "expected_closed_date"],
            filters={**OPEN, "lead_source": ["Partner"]},
            layout_hint="wide", aspect_group="needs answering",
            shows="partner-sourced deals still in play"),
        ReportMetric(
            label="Partner leads by status", query_type="grouped_count",
            base_table="leads", fields_needed=["status", "lead_source"],
            filters={"lead_source": ["Partner"]}, group_by="status",
            layout_hint="narrow", aspect_group="how the channel is doing",
            shows="what becomes of the leads partners send"),
    ])


# ---------------------------------------------------------------------------
# The pool registry — declared last, because it names every report above it.
# ---------------------------------------------------------------------------

ALL_REPORTS = [
    # Director
    D_CLOSED_BUSINESS, D_PIPELINE, D_RISK,
    D_PARTNER, D_PRODUCT_MIX, D_SOURCE_ROI, D_GEOGRAPHY,
    # Sales Manager
    M_TEAM_PERF, M_LIVE_PIPELINE, M_WIN_LOSS,
    M_LEAD_QUALITY, M_DRIFT, M_COVERAGE,
    # Sales Executive
    E_DEALS_TO_CLOSE, E_LEADS_TO_WORK, E_RENEWALS,
    E_TRACTION, E_WON, E_PARTNER_BOOK,
]

BY_ID = {r.id: r for r in ALL_REPORTS}
