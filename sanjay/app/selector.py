"""Which five to show, out of everything this role could be shown.

A static suggestion screen goes blind. Someone who sees "Closed Business &
Growth" in the same slot three mornings running stops reading the words at all,
and the surface that was meant to tell them what is worth looking at becomes
furniture.

So the five are picked fresh each sitting, from the role's pool, on three
signals:

  * **What the data is saying.** "Contracts Ending in 90 Days" is worth showing
    when contracts are ending and worth nothing when none are. The probe that
    decides this is a real count against the live CRM, not a guess.
  * **Where we are in the quarter.** Closing reports matter in the last weeks;
    early-funnel reports matter after a quarter turns over.
  * **What they have already seen.** A report shown in the last few sittings
    goes to the back of the queue, so the screen keeps saying something new.

And one hard rule on the result: the five must look at five DIFFERENT parts of
the sales process (§2.3). Five reports all reading the deal pipeline is one
suggestion shown five ways.

Source: MD files/Sanjay_v3.29_Master_Prompt_for_Claude_Code_v1.3.md §2.
"""
from __future__ import annotations

import asyncio
import logging
import time

import periods
import report_definitions as rd

log = logging.getLogger("sanjay.selector")

SHOWN = 5
SCORE_TTL_SECONDS = 30 * 60      # probes are re-run behind the screen
PROBE_TIMEOUT = 8                # a slow CRM must not hold up the screen
ROTATION_MEMORY = 5              # sittings a report is remembered for
SESSION_GAP_HOURS = 4            # a gap this long starts a new sitting

# What a report is worth before anything is known about the data.
BASE_SCORE = 1.0

_SCORES: dict = {}               # role -> (fetched_at, {report_id: score})
_SEEN: dict = {}                 # role|person -> [(when, [report_id, ...])]
_REFRESHING: set = set()


# ---------------------------------------------------------------------------
# what the data is saying
# ---------------------------------------------------------------------------

# One cheap count per stage. A stage with nothing in it drags every report that
# looks at it down the ranking — there is no point offering "Renewals Due" to a
# tenant with no active contracts.
STAGE_PROBES = {
    "LEAD_INTAKE": ("leads", "leads.status IN ('New','Assigned')"),
    "LEAD_QUALIFICATION": (
        "leads", "leads.status IN ('Converted','Dead') AND leads.created_at >= "
                 "DATE_SUB(CURDATE(), INTERVAL 90 DAY)"),
    "DEAL_PIPELINE": (
        "opportunities", "opportunities.sales_stage NOT IN "
                         "('Closed Won','Closed Lost','Won_Discontinued')"),
    "DEAL_MOVEMENT": (
        "opportunities", "opportunities.sales_stage NOT IN "
                         "('Closed Won','Closed Lost','Won_Discontinued') AND "
                         "opportunities.updated_at < DATE_SUB(CURDATE(), INTERVAL 30 DAY)"),
    "DEAL_CLOSING": (
        "opportunities", "opportunities.sales_stage IN ('Closed Won','Closed Lost') "
                         "AND opportunities.closed_date >= DATE_SUB(CURDATE(), INTERVAL 90 DAY)"),
    "RENEWAL_HEALTH": (
        "contracts", "contracts.status = 'Active' AND contracts.end_date "
                     "BETWEEN CURDATE() AND DATE_ADD(CURDATE(), INTERVAL 90 DAY)"),
    "POST_WIN_CHURN": (
        "opportunities", "opportunities.sales_stage = 'Won_Discontinued'"),
    "PARTNER_CHANNEL": (
        "leads", "leads.lead_source = 'Partner' AND leads.created_at >= "
                 "DATE_SUB(CURDATE(), INTERVAL 180 DAY)"),
    "EVENT_ATTRIBUTION": (
        "leads", "leads.lead_source = 'Event' AND leads.created_at >= "
                 "DATE_SUB(CURDATE(), INTERVAL 180 DAY)"),
    "REP_EXECUTION": (
        "opportunities", "opportunities.sales_stage = 'Closed Won' AND "
                         "opportunities.closed_date >= DATE_SUB(CURDATE(), INTERVAL 90 DAY)"),
    "GEOGRAPHY_SEGMENT": ("accounts", "accounts.state IS NOT NULL"),
    "PRODUCT_MIX": (
        "opportunities", "opportunities.sales_stage = 'Closed Won' AND "
                         "opportunities.closed_date >= DATE_SUB(CURDATE(), INTERVAL 365 DAY)"),
}

# Above this many records a stage is plainly alive; the score curve flattens.
BUSY = 200


async def _count(crm, table: str, where: str) -> int:
    """One count against the live CRM. A failure reads as "nothing here"."""
    from bca import QueryPlan
    plan = QueryPlan(table=table, select=f"COUNT({table}.id) AS n",
                     where=where, label=f"{table} probe")
    try:
        result = await crm.custom_query(
            select=plan.select_param(), query=plan.query_param(),
            limit=1, aggregate=True, display_sql=plan.display_sql())
        rows = result.rows or []
        return int(float(rows[0].get("n") or 0)) if rows else 0
    except Exception as exc:                                  # noqa: BLE001
        log.info("stage probe %s failed, scoring it empty: %s", table, exc)
        return 0


async def stage_weights(crm) -> dict:
    """How alive each stage is right now, as 0..1 per stage."""
    stages = list(STAGE_PROBES)
    try:
        counts = await asyncio.wait_for(
            asyncio.gather(*(_count(crm, *STAGE_PROBES[s]) for s in stages),
                           return_exceptions=True),
            timeout=PROBE_TIMEOUT)
    except asyncio.TimeoutError:
        log.warning("stage probes timed out — ranking on calendar alone")
        return {}

    out = {}
    for stage, value in zip(stages, counts):
        n = 0 if isinstance(value, Exception) else int(value)
        # Flattened deliberately: the difference between 5 and 50 records
        # matters, the difference between 5,000 and 50,000 does not.
        out[stage] = 0.0 if n <= 0 else min(1.0, 0.35 + 0.65 * min(1.0, n / BUSY))
    log.info("stage weights: %s",
             ", ".join(f"{k}={v:.2f}" for k, v in sorted(out.items())))
    return out


# ---------------------------------------------------------------------------
# where we are in the quarter
# ---------------------------------------------------------------------------

# Which stages matter when. `standing()` says whether the quarter is closing,
# just turned over, or running in the middle.
CALENDAR = {
    "quarter end close": {
        "DEAL_CLOSING": .30, "DEAL_PIPELINE": .25, "DEAL_MOVEMENT": .20,
        "REP_EXECUTION": .15, "RENEWAL_HEALTH": .10,
    },
    "new quarter": {
        "LEAD_INTAKE": .30, "LEAD_QUALIFICATION": .25, "PARTNER_CHANNEL": .20,
        "EVENT_ATTRIBUTION": .15, "PRODUCT_MIX": .10, "GEOGRAPHY_SEGMENT": .10,
    },
    "mid-quarter": {
        "DEAL_PIPELINE": .20, "DEAL_MOVEMENT": .20, "RENEWAL_HEALTH": .15,
        "LEAD_INTAKE": .15, "REP_EXECUTION": .10,
    },
}


def calendar_boost() -> dict:
    """Extra weight for the stages this point in the quarter is about."""
    standing = periods.standing().lower()
    for phase, weights in CALENDAR.items():
        if phase in standing:
            return weights
    return CALENDAR["mid-quarter"]


# ---------------------------------------------------------------------------
# what they have already seen
# ---------------------------------------------------------------------------

def _key(role: str, person: str) -> str:
    return f"{role}|{person.strip().lower()}"


def remember(role: str, person: str, shown: list) -> None:
    """Record what went on screen, so the next sitting can move past it."""
    history = _SEEN.setdefault(_key(role, person), [])
    now = time.time()
    # A sitting, not a page load: reloading the screen twice in a minute must
    # not burn two rotations and skip the pool forward.
    if history and now - history[-1][0] < SESSION_GAP_HOURS * 3600:
        history[-1] = (now, list(shown))
    else:
        history.append((now, list(shown)))
    del history[:-ROTATION_MEMORY]


def _recent(role: str, person: str, sittings: int) -> set:
    history = _SEEN.get(_key(role, person)) or []
    seen = set()
    for _when, ids in history[-sittings:]:
        seen.update(ids)
    return seen


# How much being shown recently costs a report. Big enough to move an unseen
# report above a seen one of equal standing, small enough that a genuinely
# urgent report — contracts expiring, a rep's win rate collapsing — still wins
# its slot the second morning running.
STALENESS = 0.55


def _staleness(role: str, person: str) -> dict:
    """A penalty per report, heaviest for what was on screen last time.

    The master prompt drops anything seen in the last five sittings and relaxes
    if too few remain. With a pool of seven and five slots, "too few" is every
    time — the relaxation fires on every load and nothing ever rotates. A
    penalty does what the filter was meant to do and degrades honestly: the
    unseen come first, then the longest-unseen fill the rest of the screen.
    """
    history = _SEEN.get(_key(role, person)) or []
    penalty = {}
    for age, (_when, ids) in enumerate(reversed(history[-ROTATION_MEMORY:])):
        # age 0 is the sitting just gone, and costs the most.
        cost = STALENESS * (1.0 - age / ROTATION_MEMORY)
        for report_id in ids:
            penalty[report_id] = max(penalty.get(report_id, 0.0), cost)
    return penalty


# ---------------------------------------------------------------------------
# the ranking
# ---------------------------------------------------------------------------

async def scores(role: str, crm, refresh: bool = False) -> dict:
    """Every pool entry's score for this role, cached for half an hour.

    Cached because the probes cost a round-trip each and the answer barely
    moves between two loads five minutes apart. The rotation is what keeps the
    screen fresh within that window, not the scoring.
    """
    held = _SCORES.get(role)
    if not refresh and held and time.time() - held[0] < SCORE_TTL_SECONDS:
        return held[1]

    weights = await stage_weights(crm) if crm is not None else {}
    boost = calendar_boost()

    out = {}
    for report in rd.pool(role):
        data = weights.get(report.stage, 0.5 if not weights else 0.0)
        out[report.id] = BASE_SCORE + data + boost.get(report.stage, 0.0)
    _SCORES[role] = (time.time(), out)
    return out


def cached_scores(role: str) -> dict:
    held = _SCORES.get(role)
    return held[1] if held else {}


def pick(role: str, person: str, scored: dict) -> list:
    """The five to show: best first, no two from the same part of the process.

    The candidates are this role's own reports and nothing else, so a Director
    is never handed a Manager's screen.
    """
    candidates = list(rd.pool(role))
    if not candidates:
        return []

    stale = _staleness(role, person)
    ranked = sorted(candidates,
                    key=lambda c: -(_score_of(c, scored) - stale.get(_id(c), 0.0)))

    chosen, stages = [], set()
    for candidate in ranked:
        stage = _stage_of(candidate)
        if stage in stages:
            continue                      # §2.3 — one report per stage
        chosen.append(candidate)
        stages.add(stage)
        if len(chosen) == SHOWN:
            break

    # Only when the pool genuinely cannot field five different stages — a
    # tenant with data in one place only. Repeating a stage beats a short
    # screen, but it is a fallback, not the rule.
    if len(chosen) < SHOWN:
        for candidate in ranked:
            if candidate not in chosen:
                chosen.append(candidate)
                if len(chosen) == SHOWN:
                    break
        log.info("%s: only %d stages had data — relaxed the no-overlap rule",
                 role, len(stages))

    log.info("%s picked: %s", role,
             ", ".join(f"{_id(c)}({_score_of(c, scored):.2f})" for c in chosen))
    return chosen


def _id(candidate) -> str:
    return getattr(candidate, "id", "")


def _stage_of(candidate) -> str:
    return getattr(candidate, "stage", "") or _id(candidate)


def _score_of(candidate, scored: dict) -> float:
    return scored.get(_id(candidate), BASE_SCORE)
