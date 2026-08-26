"""The two cards nobody asked for.

Three of the five suggestions on a role screen are the same three every time —
they are the role's job, and the job does not change between Tuesday and
Thursday. The other two are found by looking.

Each detector is a small, cheap query against the live CRM that asks one
specific question of the shape "is anything unusual here?" and returns either a
fact or nothing. A fact is worth surfacing when it is TRUE (computed, never
composed), ROLE-RELEVANT (business level for a Director, team level for a
Manager, the book in front of them for an Executive) and ACTIONABLE. "You
closed ₹5 crore last quarter" is a report metric, not a finding.

Nothing here is written by the model. The headline is assembled in code from
numbers the CRM returned, which is the only way the claim on the card can be
relied upon.

Source: MD files/Sanjay_v3.29_Master_Prompt_for_Claude_Code_v1.2.md §6.
"""
from __future__ import annotations

import asyncio
import logging
import time
from dataclasses import dataclass, field as dc_field

from bca import QueryPlan
import labels as collabels
from report_definitions import OPEN, ReportMetric

log = logging.getLogger("sanjay.unknowns")

WANTED = 2                 # cards per role
CACHE_TTL_SECONDS = 30 * 60
DETECTOR_TIMEOUT = 12      # seconds — the role screen must not wait on these
MIN_CLOSED_FOR_RATE = 10   # a rep with one won deal is not on a 100% win rate

_CACHE: dict = {}


@dataclass
class UnknownFact:
    """One finding, and the report that shows the data behind it."""

    id: str
    headline: str            # the card title — a claim, not a report name
    aspect: str
    # Which part of the sales process this looks at. Without it the selector
    # cannot tell that a rep-win-rate finding and the Team Performance report
    # are the same subject, and would happily show both in one sitting — which
    # is the overlap §2.3 exists to prevent.
    stage: str = ""
    detail: str = ""         # one line under the headline
    score: float = 0.0
    metrics: list = dc_field(default_factory=list)
    period_label: str = ""
    defaults_summary: str = ""


# ---------------------------------------------------------------------------
# firing
# ---------------------------------------------------------------------------

async def _rows(crm, plan: QueryPlan, limit: int = 40) -> list:
    """Fire one detector query. A failure is silence, never an exception."""
    try:
        result = await crm.custom_query(
            select=plan.select_param(), query=plan.query_param(),
            sort=plan.sort, order_by=plan.order_by if plan.sort else "",
            limit=limit, grouped=plan.grouped, aggregate=plan.aggregate,
            display_sql=plan.display_sql())
        return result.rows or []
    except Exception as exc:                                  # noqa: BLE001
        log.info("detector query failed, skipping: %s", exc)
        return []


def _num(row: dict, key: str) -> float:
    try:
        return float(row.get(key) or 0)
    except (TypeError, ValueError):
        return 0.0


def _money(value: float) -> str:
    return collabels.rupees(value) if hasattr(collabels, "rupees") else f"{value:,.0f}"


OPEN_SQL = ("sales_stage NOT IN ('Closed Won','Closed Lost','Won_Discontinued')")


# ---------------------------------------------------------------------------
# detectors — Director
# ---------------------------------------------------------------------------

async def detect_product_concentration(crm, idx) -> UnknownFact:
    """Is the year's closed revenue leaning on one product?"""
    rows = await _rows(crm, QueryPlan(
        table="opportunities",
        select="opportunities.product_sub_category AS product, "
               "SUM(opportunities.amount) AS won_value",
        where="opportunities.sales_stage = 'Closed Won' AND "
              "opportunities.closed_date >= DATE_SUB(CURDATE(), INTERVAL 12 MONTH)",
        group_by="opportunities.product_sub_category",
        sort="won_value", order_by="DESC",
        label="Won value by product, last 12 months"))
    if not rows:
        return None
    total = sum(_num(r, "won_value") for r in rows)
    if total <= 0:
        return None
    top = rows[0]
    share = _num(top, "won_value") / total
    if share < 0.5:
        return None
    name = top.get("product") or "one product"
    return UnknownFact(
        id="UU_PRODUCT_CONCENTRATION",
        stage="PRODUCT_MIX",
        headline=f"{round(share * 100)}% of the last year's closed revenue "
                 f"came from {name}",
        aspect="closed_business",
        detail=f"{len(rows)} products sold in the last twelve months, and one "
               f"of them carries most of the money. Worth knowing what happens "
               f"to the number if that product has a bad quarter.",
        score=share + 0.2,
        period_label="Last 12 months",
        defaults_summary="Closed Won only · last 12 months",
        metrics=[
            ReportMetric(
                label="Won value by product, last 12 months",
                query_type="grouped_sum", base_table="opportunities",
                fields_needed=["amount", "sales_stage", "closed_date",
                               "product_sub_category"],
                filters={"sales_stage": ["Closed Won"],
                         "closed_date": "@last_12m"},
                group_by="product_sub_category",
                layout_hint="narrow", aspect_group="the concentration",
                shows="every product's share of the year's closed money"),
            ReportMetric(
                label=f"{name} won value by month", query_type="grouped_sum",
                base_table="opportunities",
                fields_needed=["amount", "sales_stage", "closed_date",
                               "product_sub_category"],
                filters={"sales_stage": ["Closed Won"],
                         "closed_date": "@last_12m",
                         "product_sub_category": [name]},
                group_by="closed_date (by month)",
                layout_hint="narrow", aspect_group="the concentration",
                shows="whether the leading product is growing or flattening"),
            ReportMetric(
                label="Open pipeline by product", query_type="grouped_sum",
                base_table="opportunities",
                fields_needed=["amount", "sales_stage",
                               "product_sub_category"],
                filters=dict(OPEN), group_by="product_sub_category",
                layout_hint="narrow", aspect_group="what is behind it",
                shows="whether the other products have anything coming"),
        ])


async def detect_mid_term_churn_climbing(crm, idx) -> UnknownFact:
    """Are customers walking out before their contract is up, more than usual?"""
    rows = await _rows(crm, QueryPlan(
        table="contracts",
        select="DATE_FORMAT(contracts.updated_at, '%Y-%m') AS month, "
               "COUNT(contracts.id) AS ended",
        where="contracts.status = 'Discontinued' AND "
              "contracts.updated_at >= DATE_SUB(CURDATE(), INTERVAL 6 MONTH)",
        group_by="DATE_FORMAT(contracts.updated_at, '%Y-%m')",
        sort="month", order_by="ASC",
        label="Contracts ended mid-term, by month"))
    if len(rows) < 3:
        return None
    counts = [_num(r, "ended") for r in rows]
    latest, earlier = counts[-1], counts[:-1]
    baseline = sum(earlier) / len(earlier)
    if baseline <= 0 or latest < baseline + baseline / 2:
        return None
    lift = round((latest / baseline - 1) * 100)
    return UnknownFact(
        id="UU_CHURN_CLIMBING",
        stage="POST_WIN_CHURN",
        headline=f"Mid-term contract exits are running {lift}% above the "
                 f"six-month average",
        aspect="risk",
        detail=f"{int(latest)} contracts ended mid-term last month against a "
               f"usual {baseline:.1f}. These are customers who left before "
               f"their term was up, not renewals that lapsed.",
        score=min(2.0, latest / baseline),
        period_label="Last 6 months",
        defaults_summary="contracts with status Discontinued · last 6 months",
        metrics=[
            ReportMetric(
                label="Contracts ended mid-term, by month",
                query_type="grouped_count", base_table="contracts",
                fields_needed=["status", "updated_at"],
                filters={"status": ["Discontinued"], "updated_at": "@period"},
                group_by="updated_at (by month)",
                layout_hint="narrow", aspect_group="the trend",
                shows="the month-by-month shape of mid-term exits"),
            ReportMetric(
                label="Won then refunded, by month", query_type="grouped_sum",
                base_table="opportunities",
                fields_needed=["amount", "sales_stage", "closed_date"],
                filters={"sales_stage": ["Won_Discontinued"],
                         "closed_date": "@period"},
                group_by="closed_date (by month)",
                layout_hint="narrow", aspect_group="the trend",
                shows="deals reversed after being booked, alongside the exits"),
            ReportMetric(
                label="Contracts ending in the next 90 days",
                query_type="grouped_count", base_table="contracts",
                fields_needed=["status", "end_date", "no_of_user_c"],
                filters={"status": ["Active"], "end_date": "@next_90d"},
                group_by="end_date (by month)",
                layout_hint="narrow", aspect_group="what is exposed",
                shows="what is up for renewal while this is happening"),
        ])


async def detect_source_win_rate(crm, idx) -> UnknownFact:
    """Is a source sending real volume that never closes?"""
    rows = await _rows(crm, QueryPlan(
        table="opportunities",
        select="opportunities.lead_source AS source, "
               "opportunities.sales_stage AS stage, "
               "COUNT(opportunities.id) AS deals",
        where="opportunities.sales_stage IN ('Closed Won','Closed Lost') AND "
              "opportunities.closed_date >= DATE_SUB(CURDATE(), INTERVAL 12 MONTH)",
        group_by="opportunities.lead_source, opportunities.sales_stage",
        sort="deals", order_by="DESC",
        label="Won and lost by lead source"), limit=80)
    if not rows:
        return None
    tally: dict = {}
    for row in rows:
        source = row.get("source") or "(not set)"
        won, lost = tally.setdefault(source, [0, 0])
        if row.get("stage") == "Closed Won":
            tally[source] = [won + _num(row, "deals"), lost]
        else:
            tally[source] = [won, lost + _num(row, "deals")]

    worst, worst_rate, worst_total = "", 1.0, 0
    for source, (won, lost) in tally.items():
        total = won + lost
        if total < 40:                       # a volume floor, not an opinion
            continue
        rate = won / total
        if rate < worst_rate:
            worst, worst_rate, worst_total = source, rate, total
    if not worst or worst_rate > 0.5:
        return None
    return UnknownFact(
        id="UU_SOURCE_WIN_RATE",
        stage="LEAD_INTAKE",
        headline=f"Only {round(worst_rate * 100)}% of deals from {worst} "
                 f"close — against {int(worst_total)} attempts this year",
        aspect="closed_business",
        detail="Every other source closes better. Either the leads from here "
               "are the wrong fit, or they are being worked the wrong way.",
        score=1.4 - worst_rate,
        period_label="Last 12 months",
        defaults_summary="Closed Won and Closed Lost only · last 12 months",
        metrics=[
            ReportMetric(
                label="Won and lost by lead source",
                query_type="grouped_count", base_table="opportunities",
                fields_needed=["sales_stage", "lead_source", "closed_date"],
                filters={"sales_stage": ["Closed Won", "Closed Lost"],
                         "closed_date": "@last_12m"},
                group_by="lead_source and sales_stage",
                layout_hint="wide", aspect_group="the comparison",
                shows="every source's win and loss counts side by side"),
            ReportMetric(
                label=f"Why {worst} deals were lost",
                query_type="grouped_count", base_table="opportunities",
                fields_needed=["sales_stage", "lost_reason", "lead_source",
                               "closed_date"],
                filters={"sales_stage": ["Closed Lost"],
                         "lead_source": [worst], "closed_date": "@last_12m"},
                group_by="lost_reason",
                layout_hint="narrow", aspect_group="the reason",
                shows="what actually goes wrong with these deals"),
            ReportMetric(
                label=f"Open pipeline still coming from {worst}",
                query_type="grouped_sum", base_table="opportunities",
                fields_needed=["amount", "sales_stage", "lead_source"],
                filters={**OPEN, "lead_source": [worst]},
                group_by="sales_stage",
                layout_hint="narrow", aspect_group="the reason",
                shows="how much is still riding on this source"),
        ])


# ---------------------------------------------------------------------------
# detectors — Sales Manager
# ---------------------------------------------------------------------------

async def detect_rep_stale_pile(crm, idx) -> UnknownFact:
    """Is one rep sitting on far more untouched pipeline than the rest?"""
    rows = await _rows(crm, QueryPlan(
        table="opportunities",
        select="opportunities.assigned_user_id AS rep, "
               "COUNT(opportunities.id) AS deals, "
               "SUM(opportunities.amount) AS value",
        where=f"{OPEN_SQL} AND opportunities.updated_at < "
              f"DATE_SUB(CURDATE(), INTERVAL 30 DAY)",
        group_by="opportunities.assigned_user_id",
        sort="value", order_by="DESC",
        label="Untouched open deals by rep"))
    if len(rows) < 3:
        return None
    values = [_num(r, "value") for r in rows]
    total = sum(values)
    if total <= 0:
        return None
    share = values[0] / total
    if share < 0.3:
        return None
    return UnknownFact(
        id="UU_REP_STALE_PILE",
        stage="DEAL_MOVEMENT",
        headline=f"One rep is holding {round(share * 100)}% of all the "
                 f"pipeline nobody has touched in a month",
        aspect="live_pipeline",
        detail=f"{int(_num(rows[0], 'deals'))} open deals on that one desk "
               f"have had no update in 30 days, out of {len(rows)} reps "
               f"carrying stale deals.",
        score=0.8 + share,
        period_label="Open deals, no update in 30 days",
        defaults_summary="open deals only · no update in the last 30 days",
        metrics=[
            ReportMetric(
                label="Untouched open deals by rep", query_type="grouped_sum",
                base_table="opportunities",
                fields_needed=["amount", "sales_stage", "updated_at",
                               "assigned_user_id"],
                filters={**OPEN, "updated_at": "@stale_30d"},
                group_by="assigned_user_id",
                layout_hint="narrow", aspect_group="who is holding it",
                shows="stale open value and deal count against each rep"),
            ReportMetric(
                label="Which stage the stale deals are stuck at",
                query_type="grouped_sum", base_table="opportunities",
                fields_needed=["amount", "sales_stage", "updated_at"],
                filters={**OPEN, "updated_at": "@stale_30d"},
                group_by="sales_stage",
                layout_hint="narrow", aspect_group="who is holding it",
                shows="whether they are stuck early or near the line"),
            ReportMetric(
                label="The stale deals themselves", query_type="list",
                base_table="opportunities",
                fields_needed=["name", "amount", "sales_stage", "updated_at",
                               "assigned_user_id"],
                filters={**OPEN, "updated_at": "@stale_30d"},
                layout_hint="wide", aspect_group="what to chase",
                shows="the actual deals to raise in the next team meeting"),
        ])


async def detect_leads_rotting_by_source(crm, idx) -> UnknownFact:
    """Do leads from one source consistently sit unworked?"""
    rows = await _rows(crm, QueryPlan(
        table="leads",
        select="leads.lead_source AS source, COUNT(leads.id) AS waiting",
        where="leads.status IN ('New','Assigned') AND leads.updated_at < "
              "DATE_SUB(CURDATE(), INTERVAL 15 DAY)",
        group_by="leads.lead_source",
        sort="waiting", order_by="DESC",
        label="Leads waiting more than 15 days, by source"))
    if not rows:
        return None
    top = rows[0]
    waiting = _num(top, "waiting")
    if waiting < 5:
        return None
    source = top.get("source") or "(not set)"
    total = sum(_num(r, "waiting") for r in rows)
    return UnknownFact(
        id="UU_LEADS_ROTTING",
        stage="LEAD_INTAKE",
        headline=f"{int(waiting)} {source} leads have been sitting untouched "
                 f"for more than 15 days",
        aspect="live_pipeline",
        detail=f"That is {round(waiting / total * 100)}% of everything going "
               f"cold in the lead queue. Whoever owns this source is waiting "
               f"to hear back.",
        score=0.6 + min(1.0, waiting / 50),
        period_label="Leads still New or Assigned",
        defaults_summary="leads in New and Assigned · no update in 15 days",
        metrics=[
            ReportMetric(
                label="Leads waiting more than 15 days, by source",
                query_type="grouped_count", base_table="leads",
                fields_needed=["status", "lead_source", "updated_at"],
                filters={"status": ["New", "Assigned"],
                         "updated_at": "@untouched_15d"},
                group_by="lead_source",
                layout_hint="narrow", aspect_group="where they are stuck",
                shows="which sources are being left alone"),
            ReportMetric(
                label="Leads waiting more than 15 days, by rep",
                query_type="grouped_count", base_table="leads",
                fields_needed=["status", "assigned_user_id", "updated_at"],
                filters={"status": ["New", "Assigned"],
                         "updated_at": "@untouched_15d"},
                group_by="assigned_user_id",
                layout_hint="narrow", aspect_group="where they are stuck",
                shows="whose desk they are sitting on"),
            ReportMetric(
                label=f"The waiting {source} leads", query_type="list",
                base_table="leads",
                fields_needed=["last_name", "status", "lead_source",
                               "created_at", "assigned_user_id"],
                filters={"status": ["New", "Assigned"],
                         "lead_source": [source],
                         "updated_at": "@untouched_15d"},
                layout_hint="wide", aspect_group="what to hand out",
                shows="the leads to allocate this morning"),
        ])


async def detect_lost_reason_spike(crm, idx) -> UnknownFact:
    """Has one loss reason taken over the losses?"""
    rows = await _rows(crm, QueryPlan(
        table="opportunities",
        select="opportunities.lost_reason AS reason, "
               "COUNT(opportunities.id) AS lost",
        where="opportunities.sales_stage = 'Closed Lost' AND "
              "opportunities.closed_date >= DATE_SUB(CURDATE(), INTERVAL 3 MONTH)",
        group_by="opportunities.lost_reason",
        sort="lost", order_by="DESC",
        label="Why deals were lost, last 3 months"))
    if len(rows) < 3:
        return None
    total = sum(_num(r, "lost") for r in rows)
    if total < 20:
        return None
    top = rows[0]
    share = _num(top, "lost") / total
    if share < 0.35:
        return None
    reason = top.get("reason") or "(not set)"
    return UnknownFact(
        id="UU_LOST_REASON_SPIKE",
        stage="DEAL_CLOSING",
        headline=f"{round(share * 100)}% of the last quarter's losses were "
                 f"put down to \"{reason}\"",
        aspect="patterns",
        detail=f"{int(_num(top, 'lost'))} of {int(total)} lost deals carry the "
               f"same reason. One cause this dominant is either a real market "
               f"signal or a habit in how losses get recorded.",
        score=0.7 + share,
        period_label="Last 3 months",
        defaults_summary="Closed Lost only · last 3 months",
        metrics=[
            ReportMetric(
                label="Why deals were lost", query_type="grouped_count",
                base_table="opportunities",
                fields_needed=["sales_stage", "lost_reason", "closed_date"],
                filters={"sales_stage": ["Closed Lost"],
                         "closed_date": "@period"},
                group_by="lost_reason",
                layout_hint="narrow", aspect_group="the reason",
                shows="every loss reason ranked"),
            ReportMetric(
                label=f"\"{reason}\" losses by product",
                query_type="grouped_count", base_table="opportunities",
                fields_needed=["sales_stage", "lost_reason",
                               "product_sub_category", "closed_date"],
                filters={"sales_stage": ["Closed Lost"],
                         "lost_reason": [reason], "closed_date": "@period"},
                group_by="product_sub_category",
                layout_hint="narrow", aspect_group="the reason",
                shows="whether it is one product or all of them"),
            ReportMetric(
                label=f"\"{reason}\" losses by rep",
                query_type="grouped_count", base_table="opportunities",
                fields_needed=["sales_stage", "lost_reason",
                               "assigned_user_id", "closed_date"],
                filters={"sales_stage": ["Closed Lost"],
                         "lost_reason": [reason], "closed_date": "@period"},
                group_by="assigned_user_id",
                layout_hint="narrow", aspect_group="who is recording it",
                shows="whether one desk records it far more than the others"),
        ])


async def detect_rep_win_rate_outlier(crm, idx) -> UnknownFact:
    """Is one rep closing at a markedly different rate from the team?"""
    rows = await _rows(crm, QueryPlan(
        table="opportunities",
        select="opportunities.assigned_user_id AS rep, "
               "opportunities.sales_stage AS stage, "
               "COUNT(opportunities.id) AS deals",
        where="opportunities.sales_stage IN ('Closed Won','Closed Lost') AND "
              "opportunities.closed_date >= DATE_SUB(CURDATE(), INTERVAL 6 MONTH)",
        group_by="opportunities.assigned_user_id, opportunities.sales_stage",
        sort="deals", order_by="DESC",
        label="Won and lost by rep, last 6 months"), limit=120)
    if not rows:
        return None
    tally: dict = {}
    for row in rows:
        rep = row.get("rep") or ""
        won, lost = tally.setdefault(rep, [0, 0])
        if row.get("stage") == "Closed Won":
            tally[rep] = [won + _num(row, "deals"), lost]
        else:
            tally[rep] = [won, lost + _num(row, "deals")]

    rated = [(rep, w / (w + l), w + l) for rep, (w, l) in tally.items()
             if w + l >= MIN_CLOSED_FOR_RATE]
    if len(rated) < 3:
        return None
    team = sum(r for _rep, r, _t in rated) / len(rated)
    worst = min(rated, key=lambda x: x[1])
    if worst[1] > team - 0.15:
        return None
    gap = round((team - worst[1]) * 100)
    return UnknownFact(
        id="UU_REP_WIN_RATE",
        stage="REP_EXECUTION",
        headline=f"One rep is closing {gap} points below the rest of the team",
        aspect="team_performance",
        detail=f"Across {int(worst[2])} closed deals in six months they are at "
               f"{round(worst[1] * 100)}% against a team average of "
               f"{round(team * 100)}%. Enough deals for the gap to be real.",
        score=0.9 + (team - worst[1]),
        period_label="Last 6 months",
        defaults_summary="Closed Won and Closed Lost only · last 6 months",
        metrics=[
            ReportMetric(
                label="Won and lost by rep", query_type="grouped_count",
                base_table="opportunities",
                fields_needed=["sales_stage", "assigned_user_id",
                               "closed_date"],
                filters={"sales_stage": ["Closed Won", "Closed Lost"],
                         "closed_date": "@period"},
                group_by="assigned_user_id and sales_stage",
                layout_hint="wide", aspect_group="the gap",
                shows="the counts every rep's rate is worked out from"),
            ReportMetric(
                label="Why each rep's deals were lost",
                query_type="grouped_count", base_table="opportunities",
                fields_needed=["sales_stage", "lost_reason",
                               "assigned_user_id", "closed_date"],
                filters={"sales_stage": ["Closed Lost"],
                         "closed_date": "@period"},
                group_by="assigned_user_id and lost_reason",
                layout_hint="wide", aspect_group="the gap",
                shows="whether the losses have a shared cause"),
            ReportMetric(
                label="Won value by rep", query_type="grouped_sum",
                base_table="opportunities",
                fields_needed=["amount", "sales_stage", "assigned_user_id",
                               "closed_date"],
                filters={"sales_stage": ["Closed Won"],
                         "closed_date": "@period"},
                group_by="assigned_user_id",
                layout_hint="narrow", aspect_group="the money behind it",
                shows="whether a lower rate is costing real money"),
        ])


# ---------------------------------------------------------------------------
# detectors — Sales Executive
# ---------------------------------------------------------------------------

async def detect_overdue_deal_pile(crm, idx) -> UnknownFact:
    """How much of the open book has already sailed past its close date?"""
    rows = await _rows(crm, QueryPlan(
        table="opportunities",
        select="opportunities.sales_stage AS stage, "
               "COUNT(opportunities.id) AS deals, "
               "SUM(opportunities.amount) AS value",
        where=f"{OPEN_SQL} AND opportunities.expected_closed_date < CURDATE()",
        group_by="opportunities.sales_stage",
        sort="value", order_by="DESC",
        label="Overdue open deals by stage"))
    if not rows:
        return None
    deals = sum(_num(r, "deals") for r in rows)
    if deals < 5:
        return None
    late = [r for r in rows if r.get("stage") in
            ("Negotiation/Review", "Proposal_Price Quote")]
    late_deals = sum(_num(r, "deals") for r in late)
    return UnknownFact(
        id="UU_OVERDUE_PILE",
        stage="DEAL_PIPELINE",
        headline=f"{int(deals)} open deals are already past the date they "
                 f"were meant to close",
        aspect="deals",
        detail=(f"{int(late_deals)} of them are at proposal or negotiation — "
                f"far enough along that a date is worth resetting rather than "
                f"letting it slip further."
                if late_deals else
                "Each one needs either a new date or an honest close."),
        score=0.8 + min(1.0, deals / 100),
        period_label="Open deals, close date already past",
        defaults_summary="open deals only · expected close date before today",
        metrics=[
            ReportMetric(
                label="Overdue open deals by stage", query_type="grouped_sum",
                base_table="opportunities",
                fields_needed=["amount", "sales_stage",
                               "expected_closed_date"],
                filters={**OPEN, "expected_closed_date": "@overdue"},
                group_by="sales_stage",
                layout_hint="narrow", aspect_group="the shape of it",
                shows="where the overdue deals are stuck"),
            ReportMetric(
                label="The overdue deals", query_type="list",
                base_table="opportunities",
                fields_needed=["name", "amount", "sales_stage",
                               "expected_closed_date", "assigned_user_id"],
                filters={**OPEN, "expected_closed_date": "@overdue"},
                layout_hint="wide", aspect_group="what to do today",
                shows="the list to work through, biggest first"),
            ReportMetric(
                label="Deals closing this quarter that are still on time",
                query_type="list", base_table="opportunities",
                fields_needed=["name", "amount", "sales_stage",
                               "expected_closed_date"],
                filters={**OPEN, "expected_closed_date": "@period_close"},
                layout_hint="wide", aspect_group="what to do today",
                shows="what is still on track, so the day has an order"),
        ])


async def detect_renewals_next_30(crm, idx) -> UnknownFact:
    """How much is up for renewal inside the month?"""
    rows = await _rows(crm, QueryPlan(
        table="contracts",
        select="COUNT(contracts.id) AS contracts, "
               "SUM(contracts_cstm.no_of_user_c) AS users",
        where="contracts.status = 'Active' AND contracts.end_date "
              "BETWEEN CURDATE() AND DATE_ADD(CURDATE(), INTERVAL 30 DAY)",
        label="Contracts ending in the next 30 days"))
    if not rows:
        return None
    count = _num(rows[0], "contracts")
    if count < 3:
        return None
    users = _num(rows[0], "users")
    return UnknownFact(
        id="UU_RENEWALS_30",
        stage="RENEWAL_HEALTH",
        headline=f"{int(count)} contracts end within 30 days"
                 + (f", covering {int(users)} users" if users else ""),
        aspect="renewals",
        detail="A renewal conversation started in the last week before expiry "
               "is a different conversation from one started now.",
        score=0.7 + min(1.0, count / 40),
        period_label="Next 30 days",
        defaults_summary="active contracts ending within 30 days",
        metrics=[
            ReportMetric(
                label="Contracts ending in the next 90 days",
                query_type="list", base_table="contracts",
                fields_needed=["name", "status", "end_date", "no_of_user_c",
                               "assigned_user_id"],
                filters={"status": ["Active"], "end_date": "@next_90d"},
                layout_hint="wide", aspect_group="what is due",
                shows="each contract with its end date and user count"),
            ReportMetric(
                label="Renewals due, by month", query_type="grouped_count",
                base_table="contracts", fields_needed=["status", "end_date"],
                filters={"status": ["Active"], "end_date": "@next_90d"},
                group_by="end_date (by month)",
                layout_hint="narrow", aspect_group="what is due",
                shows="how the load falls across the next three months"),
            ReportMetric(
                label="Renewal deals already overdue", query_type="list",
                base_table="opportunities",
                fields_needed=["name", "amount", "sales_stage",
                               "opportunity_type", "expected_closed_date"],
                filters={**OPEN, "opportunity_type": ["Renewal"],
                         "expected_closed_date": "@overdue"},
                layout_hint="wide", aspect_group="what is already late",
                shows="renewals that should have been signed already"),
        ])


async def detect_partner_leads_waiting(crm, idx) -> UnknownFact:
    """Are partner-referred leads being left, with the partner watching?"""
    rows = await _rows(crm, QueryPlan(
        table="leads",
        select="COUNT(leads.id) AS waiting",
        where="leads.status IN ('New','Assigned') AND "
              "leads.lead_source = 'Partner' AND leads.updated_at < "
              "DATE_SUB(CURDATE(), INTERVAL 15 DAY)",
        label="Partner leads waiting more than 15 days"))
    if not rows:
        return None
    waiting = _num(rows[0], "waiting")
    if waiting < 3:
        return None
    return UnknownFact(
        id="UU_PARTNER_LEADS",
        stage="PARTNER_CHANNEL",
        headline=f"{int(waiting)} partner-referred leads have had no touch "
                 f"in over 15 days",
        aspect="leads",
        detail="A partner who refers a lead expects to hear what happened to "
               "it. These are the ones where nothing has gone back yet.",
        score=0.8 + min(1.0, waiting / 20),
        period_label="Leads still New or Assigned",
        defaults_summary="Partner leads in New and Assigned · no update in 15 days",
        metrics=[
            ReportMetric(
                label="Partner leads waiting", query_type="list",
                base_table="leads",
                fields_needed=["last_name", "status", "lead_source",
                               "partner_name_c", "created_at",
                               "assigned_user_id"],
                filters={"status": ["New", "Assigned"],
                         "lead_source": ["Partner"],
                         "updated_at": "@untouched_15d"},
                layout_hint="wide", aspect_group="who is waiting",
                shows="each waiting lead and the partner who sent it"),
            ReportMetric(
                label="Waiting leads by source", query_type="grouped_count",
                base_table="leads", fields_needed=["status", "lead_source"],
                filters={"status": ["New", "Assigned"]},
                group_by="lead_source",
                layout_hint="narrow", aspect_group="how it compares",
                shows="whether partner leads are worse off than the rest"),
            ReportMetric(
                label="What the waiting leads came in for",
                query_type="grouped_count", base_table="leads",
                fields_needed=["status", "product_sub_category"],
                filters={"status": ["New", "Assigned"],
                         "lead_source": ["Partner"]},
                group_by="product_sub_category",
                layout_hint="narrow", aspect_group="how it compares",
                shows="which product these referrals are asking about"),
        ])


async def detect_renewal_overdue_pile(crm, idx) -> UnknownFact:
    """How much renewal money is sitting past the date it should have signed?"""
    rows = await _rows(crm, QueryPlan(
        table="opportunities",
        select="COUNT(opportunities.id) AS deals, "
               "SUM(opportunities.amount) AS value",
        where=f"{OPEN_SQL} AND opportunities.opportunity_type = 'Renewal' AND "
              f"opportunities.expected_closed_date < CURDATE()",
        label="Overdue renewal deals"))
    if not rows:
        return None
    deals = _num(rows[0], "deals")
    if deals < 5:
        return None
    return UnknownFact(
        id="UU_RENEWAL_OVERDUE",
        stage="RENEWAL_HEALTH",
        headline=f"{int(deals)} renewal deals are past the date they were "
                 f"meant to be signed",
        aspect="risk",
        detail="A renewal that has drifted past its own close date is a "
               "customer who has not said yes and has not said no. Neither "
               "the forecast nor the churn number is counting it honestly.",
        score=0.9 + min(1.0, deals / 200),
        period_label="Open renewal deals, close date already past",
        defaults_summary="open renewal deals · expected close date before today",
        metrics=[
            ReportMetric(
                label="Overdue renewals by product", query_type="grouped_sum",
                base_table="opportunities",
                fields_needed=["amount", "sales_stage", "opportunity_type",
                               "expected_closed_date", "product_sub_category"],
                filters={**OPEN, "opportunity_type": ["Renewal"],
                         "expected_closed_date": "@overdue"},
                group_by="product_sub_category",
                layout_hint="narrow", aspect_group="where it sits",
                shows="which products the stuck renewals are on"),
            ReportMetric(
                label="Overdue renewals by stage", query_type="grouped_sum",
                base_table="opportunities",
                fields_needed=["amount", "sales_stage", "opportunity_type",
                               "expected_closed_date"],
                filters={**OPEN, "opportunity_type": ["Renewal"],
                         "expected_closed_date": "@overdue"},
                group_by="sales_stage",
                layout_hint="narrow", aspect_group="where it sits",
                shows="how far along they had got before stalling"),
            ReportMetric(
                label="Contracts ending in the next 90 days",
                query_type="grouped_count", base_table="contracts",
                fields_needed=["status", "end_date", "no_of_user_c"],
                filters={"status": ["Active"], "end_date": "@next_90d"},
                group_by="end_date (by month)",
                layout_hint="narrow", aspect_group="what is behind it",
                shows="the renewals coming up behind the stuck ones"),
        ])


async def detect_pipeline_stage_pileup(crm, idx) -> UnknownFact:
    """Is the open book stacked at one stage?"""
    rows = await _rows(crm, QueryPlan(
        table="opportunities",
        select="opportunities.sales_stage AS stage, "
               "COUNT(opportunities.id) AS deals, "
               "SUM(opportunities.amount) AS value",
        where=OPEN_SQL,
        group_by="opportunities.sales_stage",
        sort="value", order_by="DESC",
        label="Open pipeline by stage"))
    if len(rows) < 3:
        return None
    total = sum(_num(r, "value") for r in rows)
    if total <= 0:
        return None
    top = rows[0]
    share = _num(top, "value") / total
    if share < 0.5:
        return None
    stage = top.get("stage") or "one stage"
    return UnknownFact(
        id="UU_STAGE_PILEUP",
        stage="DEAL_PIPELINE",
        headline=f"{round(share * 100)}% of the open pipeline is sitting at "
                 f"{stage}",
        aspect="pipeline",
        detail="A book stacked at one stage moves as one block — it either "
               "all comes through or none of it does. Worth knowing which, "
               "before the quarter is counted on it.",
        score=0.6 + share,
        period_label="All open deals",
        defaults_summary="open deals only · every product",
        metrics=[
            ReportMetric(
                label="Open pipeline by stage", query_type="grouped_sum",
                base_table="opportunities",
                fields_needed=["amount", "sales_stage"], filters=dict(OPEN),
                group_by="sales_stage",
                layout_hint="narrow", aspect_group="where it sits",
                shows="count and value waiting at each stage"),
            ReportMetric(
                label=f"{stage} deals by expected close month",
                query_type="grouped_sum", base_table="opportunities",
                fields_needed=["amount", "sales_stage",
                               "expected_closed_date"],
                filters={"sales_stage": [stage]},
                group_by="expected_closed_date (by month)",
                layout_hint="narrow", aspect_group="where it sits",
                shows="when this block is expected to move"),
            ReportMetric(
                label=f"{stage} deals with no movement in 30 days",
                query_type="grouped_sum", base_table="opportunities",
                fields_needed=["amount", "sales_stage", "updated_at"],
                filters={"sales_stage": [stage], "updated_at": "@stale_30d"},
                group_by="product_sub_category",
                layout_hint="narrow", aspect_group="whether it is moving",
                shows="how much of the block has actually stopped"),
        ])


DETECTORS = {
    "director": [detect_product_concentration, detect_mid_term_churn_climbing,
                 detect_source_win_rate, detect_renewal_overdue_pile,
                 detect_pipeline_stage_pileup],
    "sales_manager": [detect_rep_stale_pile, detect_leads_rotting_by_source,
                      detect_lost_reason_spike, detect_rep_win_rate_outlier],
    "sales_executive": [detect_overdue_deal_pile, detect_renewals_next_30,
                        detect_partner_leads_waiting],
}


async def mine(role: str, crm, idx, refresh: bool = False) -> list:
    """The two findings worth a card for this role, best first.

    Detectors run together and are given a deadline. A role screen that waits
    on the CRM is worse than one with three cards instead of five, so anything
    slow or broken is simply left out.
    """
    held = _CACHE.get(role)
    if not refresh and held and time.time() - held[0] < CACHE_TTL_SECONDS:
        return held[1]

    found = DETECTORS.get(role) or []
    if not found:
        return []
    try:
        results = await asyncio.wait_for(
            asyncio.gather(*(d(crm, idx) for d in found),
                           return_exceptions=True),
            timeout=DETECTOR_TIMEOUT)
    except asyncio.TimeoutError:
        log.warning("unknown-unknown detectors timed out for %s", role)
        return held[1] if held else []

    facts = []
    for outcome in results:
        if isinstance(outcome, Exception):
            log.info("detector raised, skipping: %s", outcome)
        elif outcome:
            facts.append(outcome)

    facts.sort(key=lambda f: f.score, reverse=True)
    top = facts[:WANTED]
    _CACHE[role] = (time.time(), top)
    log.info("mined %d unknown-unknowns for %s (%d detectors ran)",
             len(top), role, len(found))
    return top


def find(role: str, fact_id: str):
    """One mined fact by id, from what was last put on the role's screen."""
    held = _CACHE.get(role)
    for fact in (held[1] if held else []):
        if fact.id == fact_id:
            return fact
    return None
