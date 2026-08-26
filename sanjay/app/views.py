"""The five cards on a role screen, and the report behind whichever is clicked.

They are not the same five every time. Everything the role could be shown sits
in one pool — the standing reports from `report_definitions` that belong to
THIS role and no other — and `selector` picks five of them, ranked on what the
data is saying, where the quarter is standing, and what this person has already
been shown.

Only this role's reports are eligible. A Director is never offered a Manager's
rep-by-rep table and an Executive is never offered a company-wide one, so every
card on a screen is answering a question that role actually asks.

There is no parameter card between the click and the answer. Every choice that
would change a number is still made explicitly — it is just made in the report
definition, shown in the header as "what I assumed", and changed by typing
rather than by answering five questions before anything appears.

Source: MD files/Sanjay_v3.29_Master_Prompt_for_Claude_Code_v1.3.md §1, §2, §7.
"""
from __future__ import annotations

import logging

import bca
import grounding
import mod_loop
import periods
import report_definitions as rd
import roles
import selector

log = logging.getLogger("sanjay.views")


def _metric_card(metric) -> dict:
    return {"label": metric.label, "shows": metric.shows,
            "layout": metric.layout_hint, "group": metric.aspect_group}


async def cards(role: str, crm, idx, refresh: bool = False,
                person: str = "") -> list:
    """The five worth this role's attention right now — picked, not fixed.

    The pool is this role's own reports. The selector picks five that look at
    five different parts of the sales process, and remembers them so the next
    sitting says something else.
    """
    role = roles.role_key(role)

    scored = await selector.scores(role, crm, refresh=refresh)
    picked = selector.pick(role, person, scored)

    out = [_card(p) for p in picked]
    selector.remember(role, person, [c["id"] for c in out])
    log.info("%s screen: %d cards, stages %s", role, len(out),
             sorted({c["stage"] for c in out}))
    return out


def _card(report) -> dict:
    """One of this role's reports, as the browser needs it."""
    found = periods.window(report.default_period)
    return {
        "id": report.id,
        # Kept for logging and for the no-overlap rule; never shown.
        "stage": report.stage,
        "name": report.name,
        "question": report.question,
        "aspect": report.aspect,
        "period": periods.short(found[0] if found else report.default_period),
        "defaults": report.defaults_summary,
        "metrics": [_metric_card(m) for m in report.metrics],
    }


def state_for(card_id: str, role: str, person: str = "", idx=None):
    """The report state behind a clicked card."""
    role = roles.role_key(role)
    report = rd.BY_ID.get(card_id)
    if not report or report.role != role:
        # A card id that is not one of this role's reports is not a card this
        # role was ever shown.
        return None
    return mod_loop.from_report(report, person=person)


# ---------------------------------------------------------------------------
# the report, as an instruction
# ---------------------------------------------------------------------------

def _modules_of(state, idx, only: list = None) -> list:
    """The CRM modules a report's tables sit on, from its own definition."""
    out = []
    for metric in state.current_metrics:
        if only is not None and metric.label not in only:
            continue
        for table in [metric.base_table] + list(metric.joins):
            module = idx.module_for_table(table)
            if module and module.name not in out:
                out.append(module.name)
    return out


def metric_block(state, only: list = None) -> str:
    """The tables to produce, named exactly, with their filters spelled out.

    Named rather than described, because the whole promise of a suggestion card
    is that the person gets the tables it listed. The planner still writes the
    SQL and `sql_verify` still checks it — this says what, not how.
    """
    wanted = [m for m in state.current_metrics
              if only is None or m.label in only]
    lines = [f"# This report is {len(wanted)} separate table"
             f"{'s' if len(wanted) != 1 else ''}",
             "Produce ONE QUERY PER TABLE below, all in a single `queries` "
             "array, each carrying its `label` exactly as written here. Do not "
             "merge them into one wide query, and do not leave one out.",
             ""]
    for i, metric in enumerate(wanted, 1):
        lines.append(f"{i}. {metric.sentence()}")

    lines += ["",
              f"The report period is {periods.spell(state.period)}. Wherever a "
              f"table says a date is \"inside the report period\", use exactly "
              f"those dates — never a different window, and never no window "
              f"at all."]
    if state.person:
        # The name, not an id. The planner resolves it against the real user
        # list on its own turn — a card must never carry a UUID.
        lines += ["",
                  f"EVERY table above is limited to {state.person}'s own "
                  f"records — filter on the assigned user id you resolve for "
                  f"that name."]
    if state.active_filters:
        lines.append("")
        lines.append("EVERY table above is also limited to:")
        for field_name, values in state.active_filters.items():
            shown = (", ".join(f"'{v}'" for v in values)
                     if isinstance(values, list) else f"'{values}'")
            lines.append(f"  - {field_name} is one of {shown}")
    return "\n".join(lines)


def seed(state, role: str = "", person: str = "", only: list = None,
         idx=None) -> bca.Conversation:
    """A conversation that already knows everything, and asks nothing."""
    convo = bca.Conversation(question=state.question)
    if idx is not None:
        # The report definition already names every table. Asking the module
        # router to work them out from "What is going right, and what keeps
        # going wrong" was a model call that could add nothing and could fail
        # — and did, returning unusable JSON and killing the whole report.
        convo.modules = _modules_of(state, idx, only)
        convo.schema_block = grounding.describe(idx, convo.modules)
        convo.routed_on = 99
    convo.role = roles.role_key(role or state.role)
    convo.person = person or state.person
    # `view` is what tells the planner's backstop that this came off a card
    # and has no confirmation step waiting behind it.
    block = metric_block(state, only)
    convo.view = {"name": state.name, "block": block,
                  "metrics": [{"name": m.label} for m in state.current_metrics]}
    convo.report = dict(convo.view)

    convo.add("user", f"{state.name}: {state.question}")
    convo.add("user", block)
    convo.add("user",
              "Every detail for this report has been settled already, and the "
              "person has approved it. Do not ask anything, and do not "
              "summarise — go straight to action 'generate' and produce every "
              "table listed.")
    return convo


def describe(state, only: list = None) -> str:
    """One line for the activity log."""
    count = len(only if only is not None else state.current_metrics)
    return (f"{state.title()} · {count} table{'s' if count != 1 else ''}"
            + (f" · {state.summary_line()}" if state.summary_line() else ""))
