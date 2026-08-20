"""What do you want to see? — the step between an ask and an answer.

"Sales report" is three different reports. To a Director it is money and
direction; to a Sales Manager it is people and their work; to a Sales Executive
it is their own work today. Answering it directly means guessing which one was
meant, and the guess is invisible in the answer.

So a broad ask does not go to the planner. It comes here, and the person is
offered four or five CONCRETE reports they might have meant, each listing the
tables it will produce. They choose, and only then does it become a question.

**A report is a bundle of metrics, not one number.** The reference catalog
(`MD files/…Handoff`, `Sales_Reports_by_Role_v2.1.xlsx`) describes every real
report as several figures at several grains — "total open pipeline value ·
pipeline by stage with count and value · deals past expected close · stale
deals". Those are four grains on one table. Forcing them into a single query is
what made every answer arrive as one wide table, so here each metric becomes
its own query and its own small table.
"""
from __future__ import annotations

import logging
import time

import bca
import grounding
from llm import LLMError
import periods
import process
import reports as reportlib
import roles

log = logging.getLogger("sanjay.views")

MIN_VIEWS = 4
MAX_VIEWS = 5
ROLE_VIEWS = 4    # the whole job, covered between them
MAX_METRICS = 6          # per report — beyond this nobody reads it
CACHE_TTL_SECONDS = 30 * 60

_CACHE: dict = {}

VIEW_SYSTEM = """\
You propose finished REPORTS for one person in one role, and nothing else. You
never answer the question yourself — you offer reports and let them choose.

The same words mean different things to different people. "Sales report" to a
Director is money and direction; to a Sales Manager it is people and their work;
to a Sales Executive it is the work in front of them today. Offer only what THIS
person, in THIS role, would have meant.

# A report is a DASHBOARD, not one number
Each report carries 3 to 6 metrics. Each becomes its own query and its own
table, so a report is several tables read together. Cut the same money the ways
a dashboard cuts it — by month, by product, by kind of deal, by person, by
source, by stage — and put those cuts in the SAME report rather than splitting
them into different ones.

A report is complete when someone could act on it without opening a second one.
"Closed business" alone is not a report; closed by month AND by product AND by
kind of deal AND what is still open behind it — that is a report.

Grain codes: period, product, deal_type, source, region, partner, rep, deal,
lead, stage, status, industry, reason. Use only those allowed for this role.

# PARAMETERS — the choices, already made
List every choice that would change this report's numbers, and **answer each one
yourself with a sensible default**. The person is shown your answers and changes
only what they disagree with, so the report can be built the moment they open
it. Never leave a parameter for them to fill in from nothing.

Which ones matter, from the sales process you have been given:
  - the period — always
  - which deal stages count. Where a report needs both, ask TWICE with
    different keys: "which stages count as closed business" and "which count as
    live pipeline" are different questions with different answers.
  - which kinds of deal (Renewal / New / Additional Users) — money splits three
    ways and the answer changes completely
  - which products, where the report is about products
  - which lead statuses, for anything about leads
  - which contract statuses, for anything about renewals or churn
  - which sources, regions, industries or lost reasons, where relevant
  - a plain threshold where the report needs one ("how many days with no
    movement counts as drifting?")

Keep it to the 3 to 5 that genuinely matter for THIS report. Do not ask about a
field the report never touches.

Write option values as the BACKEND value shown in the process block. The tool
replaces them with the CRM's own screen label and the record count.

# Rules
- Only what the listed modules and fields can answer. There are no targets,
  quotas or budgets anywhere in this CRM.
- Every report must be genuinely DIFFERENT from the others — a different
  question, not the same one over a different period.
- Names at most six everyday words, ordinary Indian business English, no
  analytics vocabulary.
- Give each metric a `name` that reads as a TABLE HEADING, because that is what
  it becomes: "Won value by product", "Deals past their close date".
- Obey this role's Voice, and its MUST HAVE and NEVER GIVE lines exactly.

# Reply — JSON only, no prose
{"views": [
  {"id": "V1",
   "name": "What we closed and what is still open",
   "answers": "one line — the question this report settles",
   "metrics": [
     {"name": "Won value by month", "grain": "period",
      "modules": ["Opportunity"],
      "shows": "won value and deal count for each month"}],
   "parameters": [
     {"key": "sales_stage_won", "label": "Which stages count as closed business?",
      "type": "many", "options": ["Closed Won"], "default": ["Closed Won"]}]}
]}"""


ROLE_ASK = (
    "Cover this person's whole job in four reports. Between them they must "
    "answer everything this role opens a dashboard for — what has been closed, "
    "what is still to close, where it is coming from, and what is at risk — "
    "each cut the ways that matter: by month, by product, by kind of deal, by "
    "person, by source, by stage. Four reports, no overlap between them, and "
    "nothing important left out."
)


async def propose(ask: str, role: str, department: str, idx, llm,
                  person: str = "", refresh: bool = False,
                  whole_job: bool = False) -> list:
    """The reports worth opening — either for the whole role, or for one ask.

    Two modes, one generator, because they are the same judgement. Opening the
    tool asks "what should I be looking at?" and gets four reports that cover
    the role between them; typing "sales report" asks "which of these did I
    mean?" and gets the closest few. Both come back as finished reports —
    tables, parameters and all — so a person is never made to walk down a
    second layer of menus to reach one.
    """
    role = roles.role_key(role)
    department = roles.department_key(department)
    key = ("*whole job*" if whole_job else ask.strip().lower(),
           role, department, person.strip().lower())

    held = _CACHE.get(key)
    if not refresh and held and time.time() - held[0] < CACHE_TTL_SECONDS:
        return held[1]

    system = (
        f"{VIEW_SYSTEM}\n\n"
        f"{roles.role_block(role, person)}\n\n"
        f"Department: {roles.DEPARTMENTS[department]['label']}\n\n"
        f"{roles.BUSINESS_CONTEXT}\n\n"
        f"{process.block(idx)}\n\n"
        f"{periods.block()}\n\n"
        f"{periods.standing()}\n\n"
        f"# What this CRM holds\n{grounding.catalog(idx)}"
    )

    if whole_job:
        want = ROLE_ASK
        sizes = (ROLE_VIEWS, ROLE_VIEWS)
    else:
        want = (f'The person asked for: "{ask}". Offer the {MIN_VIEWS} to '
                f'{MAX_VIEWS} reports closest to what they asked, best first. '
                f'Each must be a complete report — every table it will show '
                f'and every parameter it needs.')
        sizes = (MAX_VIEWS, MIN_VIEWS)

    # A long reply cut off mid-object parses as nothing at all. Ask for fewer
    # rather than failing the screen outright.
    reply, last = {}, None
    for size in sizes:
        note = ("" if whole_job else
                f" Keep it to {size} reports.")
        try:
            reply = await llm.complete_json(
                system, [{"role": "user", "content": want + note}])
            break
        except LLMError as exc:
            last = exc
            log.warning("view reply unusable at %d options: %s", size, exc)
    if not reply:
        raise last or LLMError("I could not work out what you might have meant.")

    out = _clean(reply.get("views"), idx, role)
    if whole_job:
        out = out[:ROLE_VIEWS]
    if out:
        _CACHE[key] = (time.time(), out)
    log.info("proposed %d views for %r / %s",
             len(out), "whole job" if whole_job else ask, role)
    return out


def _clean(raw, idx, role: str) -> list:
    """Keep the options we can actually stand behind."""
    if not isinstance(raw, list):
        return []
    allowed = roles.ROLES.get(role, {}).get("grain_allowed") or reportlib.GRAINS

    out, seen = [], set()
    for i, item in enumerate(raw[:MAX_VIEWS]):
        if not isinstance(item, dict):
            continue
        name = str(item.get("name") or "").strip()
        if not name or name.lower() in seen:
            continue

        metrics, modules = [], []
        for metric in (item.get("metrics") or [])[:MAX_METRICS]:
            if not isinstance(metric, dict):
                continue
            mods = grounding.resolve_modules(idx, metric.get("modules") or [])
            if not mods:
                log.info("view %r: dropped metric %r — no module resolved",
                         name, metric.get("name"))
                continue
            grain = str(metric.get("grain") or "").strip().lower()
            if grain in reportlib.GRAINS and grain not in allowed:
                log.info("view %r: dropped metric %r — %s grain is not %s's",
                         name, metric.get("name"), grain, role)
                continue
            metrics.append({
                "name": str(metric.get("name") or "").strip() or "Figures",
                "grain": grain if grain in reportlib.GRAINS else "",
                "shows": str(metric.get("shows") or "").strip(),
                "modules": mods,
            })
            for module in mods:
                if module not in modules:
                    modules.append(module)

        # A report is its tables. One surviving metric is not a report — it is
        # the single-table answer this whole step exists to replace.
        if len(metrics) < 2:
            log.info("view %r: dropped — only %d metric(s) survived",
                     name, len(metrics))
            continue

        seen.add(name.lower())
        out.append({
            "id": str(item.get("id") or f"V{i + 1}"),
            "name": name,
            "answers": str(item.get("answers") or "").strip(),
            "metrics": metrics,
            "modules": modules,
            "parameters": reportlib._clean_parameters(
                item.get("parameters"), modules, idx),
        })
    return out


def find(views: list, view_id: str) -> dict:
    for view in views or []:
        if view.get("id") == view_id:
            return view
    return {}


def metric_block(view: dict) -> str:
    """The tables this report must produce, handed to the planner.

    Named explicitly rather than left to the model's reading of the question,
    because the whole promise of the menu is that the person gets the tables
    they were shown.
    """
    lines = [f"# This report is {len(view['metrics'])} separate tables",
             "Produce ONE QUERY PER TABLE below, all in a single `queries` "
             "array, each carrying its `label` exactly as written here. Do not "
             "merge them into one wide query, and do not leave one out."]
    for i, metric in enumerate(view["metrics"], 1):
        grain = f", one row per {metric['grain']}" if metric["grain"] else ""
        lines.append(f"{i}. label: \"{metric['name']}\"{grain}"
                     + (f"\n   shows: {metric['shows']}" if metric["shows"] else ""))
    return "\n".join(lines)


def seed(view: dict, answers: dict, role: str, person: str = "",
         extra: str = "") -> bca.Conversation:
    """A conversation that already knows the report and every parameter."""
    question = view.get("answers") or view.get("name") or ""
    convo = bca.Conversation(question=question)
    convo.report = dict(view)
    convo.view = dict(view)
    convo.role = roles.role_key(role)
    convo.person = person
    convo.add("user", f"{view.get('name', 'Report')}: {question}")

    for parameter in view.get("parameters") or []:
        text = reportlib.answer_text(parameter, answers)
        if text.strip():
            convo.add("user", f"{parameter['label'].rstrip('?')}: {text}")

    convo.add("user", metric_block(view))
    if extra:
        # Their own words, last, so it colours everything above it. The chips
        # cover the choices we thought to offer; this is where the ones we did
        # not think of arrive, and it must not be quietly dropped.
        convo.add("user",
                  f"One more requirement, in the person's own words — honour "
                  f"it, and say in the summary how you have: {extra}")
    convo.add("user",
              "Every detail for this report has been settled above, and the "
              "person has already approved it. Do not ask anything, and do not "
              "summarise — go straight to action 'generate' and produce every "
              "table listed.")
    return convo


def describe(view: dict, answers: dict) -> str:
    """One line for the activity log."""
    picked = [f"{p['key']}={reportlib.answer_text(p, answers)}"
              for p in view.get("parameters") or []
              if reportlib.answer_text(p, answers)]
    return (f"{view.get('name', '?')} · {len(view.get('metrics') or [])} tables · "
            + (" · ".join(picked) or "no parameters"))
