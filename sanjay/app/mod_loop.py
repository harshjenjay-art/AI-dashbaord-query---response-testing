"""A report is a conversation, not a series of reports.

Once a report is on screen, everything about it is changeable in place — the
period, the filters, what a table is cut by, and which tables are there at all.
The person is talking to ONE report. It does not get replaced each time they
change their mind about it; it evolves, and its title says so.

`ReportState` is that evolving thing. It holds the bundle it started from
(never mutated, so "reset" always has somewhere to go), the bundle as it stands
now, the filters and period laid on top, and the list of what has been changed
— which is also what the title is composed from.

Two guards matter here:

  * A modification cannot introduce a field the CRM does not have. Every added
    metric goes through `validate_report()` before a query is written for it,
    the same gate the nine core reports pass at startup.
  * Adding something that belongs to a different aspect of the job asks first.
    "Contract churn" on a deals worklist is a different report wearing this
    one's title, and quietly folding it in is how "Loss Analysis" ended up
    showing pipeline.

Source: MD files/Sanjay_v3.29_Master_Prompt_for_Claude_Code_v1.2.md §8.
"""
from __future__ import annotations

import json
import logging
import re
from dataclasses import dataclass, field as dc_field

import periods
import report_definitions as rd
from report_definitions import Report, ReportMetric

log = logging.getLogger("sanjay.mods")

MAX_METRICS = 8          # beyond this a dashboard stops being readable


# ---------------------------------------------------------------------------
# state
# ---------------------------------------------------------------------------

@dataclass
class ReportState:
    """One report, as it stands after everything asked of it so far."""

    source_report_id: str
    name: str
    aspect: str
    role: str
    question: str
    source_metrics: list                      # the original bundle — frozen
    current_metrics: list                     # what is on screen now
    period: str                               # a periods.named() key
    defaults_summary: str = ""
    active_filters: dict = dc_field(default_factory=dict)
    modification_history: list = dc_field(default_factory=list)
    soft_limit_prompted: bool = False
    person: str = ""
    # Verified plans and rendered blocks, kept per table label so a change to
    # one table does not cost a re-run of the other five.
    plans: dict = dc_field(default_factory=dict)
    blocks: dict = dc_field(default_factory=dict)
    dirty: list = dc_field(default_factory=list)
    # A pending [Add here] / [Switch to X] question, held until answered.
    pending: dict = dc_field(default_factory=dict)
    # True while the planner has a question outstanding on this report — a
    # name it cannot pin to one person, usually. The next build must RESUME
    # that conversation rather than seed a fresh one, or the answer is lost.
    asking: bool = False
    # How many times in a row we have come back with a question instead of a
    # report. Three is the ceiling (§8.7.4) — past that, asking a fourth is
    # not clarifying, it is stalling, and the person is offered concrete
    # shapes to pick from instead. Reset by any successful build.
    clarifier_count: int = 0

    # -- identity ---------------------------------------------------------

    def title(self) -> str:
        """Base name, then what has been done to it, then the period."""
        mods = (f" ({', '.join(self.modification_history)})"
                if self.modification_history else "")
        return f"{self.name}{mods} ({periods.short(self.period)})"

    def period_full(self) -> str:
        found = periods.window(self.period)
        if not found:
            return self.period
        _label, start, end = found
        return (f"{start:%d %b %Y} – {end:%d %b %Y}" if end
                else f"{start:%d %b %Y} – today")

    def summary_line(self) -> str:
        """What was assumed, and what has since been chosen instead.

        A default that a filter has overruled is dropped rather than shown
        beside it — a header reading "all products · product: Tally on Cloud"
        states two different things about the same report, and the reader has
        no way to know which one the query actually did.
        """
        filtered = {_stem(w) for name in self.active_filters
                    for w in _readable(name).split()}
        bits = [phrase.strip()
                for phrase in (self.defaults_summary or "").split("·")
                if phrase.strip() and not _overruled(phrase, filtered)]
        for field_name, value in self.active_filters.items():
            shown = ", ".join(value) if isinstance(value, list) else str(value)
            bits.append(f"{_readable(field_name)}: {shown}")
        return " · ".join(bits)

    def metric(self, label: str):
        for m in self.current_metrics:
            if m.label.lower() == str(label or "").lower():
                return m
        return None

    def original_metrics_remaining(self) -> int:
        here = {m.label.lower() for m in self.current_metrics}
        return sum(1 for m in self.source_metrics if m.label.lower() in here)

    # -- change -----------------------------------------------------------

    def mark_all_dirty(self) -> None:
        self.dirty = [m.label for m in self.current_metrics]

    def mark_dirty(self, label: str) -> None:
        if label not in self.dirty:
            self.dirty.append(label)

    def forget(self, label: str) -> None:
        self.plans.pop(label, None)
        self.blocks.pop(label, None)
        self.dirty = [d for d in self.dirty if d != label]

    def reset(self) -> None:
        self.current_metrics = [_copy(m) for m in self.source_metrics]
        self.active_filters = {}
        self.modification_history = []
        source = rd.BY_ID.get(self.source_report_id)
        if source:
            self.period = _dated(source.default_period)
        self.plans, self.blocks = {}, {}
        self.mark_all_dirty()


def _copy(metric: ReportMetric) -> ReportMetric:
    return ReportMetric(
        label=metric.label, query_type=metric.query_type,
        base_table=metric.base_table, fields_needed=list(metric.fields_needed),
        filters=dict(metric.filters), group_by=metric.group_by,
        joins=list(metric.joins), layout_hint=metric.layout_hint,
        aspect_group=metric.aspect_group, shows=metric.shows)


def _stem(word: str) -> str:
    """Crude singular, so "products" and "product" count as the same word."""
    w = str(word).lower()
    return w[:-1] if len(w) > 3 and w.endswith("s") else w


def _overruled(phrase: str, filtered: set) -> bool:
    """Is this default now contradicted by a filter the person applied?

    Only "all X" phrases can be overruled. "Closed Won only" is a statement
    about which stages count, and a product filter does not touch it.
    """
    words = phrase.strip().lower().split()
    if not words or words[0] != "all":
        return False
    return any(_stem(w) in filtered for w in words[1:])


def _readable(field_name: str) -> str:
    """A backend field name as a person would say it.

    Only a TRAILING `_c` is the custom-field marker. Stripping every `_c`
    turned `product_sub_category` into "product subategory".
    """
    name = str(field_name or "")
    if name.endswith("_c"):
        name = name[:-2]
    return name.replace("_", " ").strip()


# The filter variables a metric uses, said as a period a person would pick.
# The classifier sees both vocabularies in its prompt and reaches for either;
# both are unambiguous, so both are honoured rather than sending the person a
# question they have already answered.
_AS_PERIOD = {
    "@period": "This quarter",
    "@last_quarter": "Last quarter",
    "@this_month": "This month",
    "@last_12m": "This financial year",
}


def _as_period(value) -> str:
    """A period label from whatever the classifier called it, or ""."""
    text = str(value or "").strip()
    if not text:
        return ""
    found = periods.window(_AS_PERIOD.get(text.lower(), text))
    return found[0] if found and not periods.is_banned(found[0]) else ""


def _dated(label: str) -> str:
    """A period key resolved to its full dated label, where there is one."""
    found = periods.window(label)
    return found[0] if found else str(label or "")


def from_report(report: Report, person: str = "") -> ReportState:
    state = ReportState(
        source_report_id=report.id, name=report.name, aspect=report.aspect,
        role=report.role, question=report.question,
        source_metrics=[_copy(m) for m in report.metrics],
        current_metrics=[_copy(m) for m in report.metrics],
        period=_dated(report.default_period),
        defaults_summary=report.defaults_summary, person=person)
    state.mark_all_dirty()
    return state


def from_fact(fact, role: str, person: str = "") -> ReportState:
    """A found insight, opened as a report of its own."""
    state = ReportState(
        source_report_id=fact.id, name=fact.headline, aspect=fact.aspect,
        role=role, question=fact.detail or fact.headline,
        source_metrics=[_copy(m) for m in fact.metrics],
        current_metrics=[_copy(m) for m in fact.metrics],
        period=_dated(fact.period_label or "This quarter"),
        defaults_summary=fact.defaults_summary, person=person)
    state.mark_all_dirty()
    return state


# ---------------------------------------------------------------------------
# classification
# ---------------------------------------------------------------------------

MOD_SYSTEM = """\
A report is already on the person's screen. They have typed one line asking for
a change to it. Work out which change, and nothing else — you are not
answering their question and you are not writing SQL.

# The changes you can name
  change_period   a different window — "last quarter instead", "for March"
  add_filter      narrow it — "just Frenil's", "only Tally deals"
  remove_filter   widen it — "drop the product filter", "everyone again"
  change_grain    cut one table a different way — "by region instead"
  drop_metric     take a table off — "hide the by-stage table"
  add_metric      put a table on — "also show win rate by product"
  swap_metric     one out, one in — "swap by-month for by-rep"
  reset           back to how it started
  new_report      a different report altogether, not a change to this one
  unclear         you genuinely cannot tell

# Drilling in
"Drill into the losses and show me why" is an `add_metric`: the table they are
drilling FROM stays, and a narrower one goes beside it — the losses cut by
reason. Carry the drill's filter into the new table's `filters` (here
`sales_stage: ['Closed Lost']`), and name it for what it shows. A drill is
almost always the same part of the job, so it is added without asking.

Two cuts at once — "win rate by product AND by region" — is two `add_metric`
turns, not one table with both. Reply with the first and say in `say` that the
second is coming next if they want it.

# When you are not sure, ASK — never refuse, and never guess
A request you half-understand is a request you can finish once ONE thing is
settled. Reply `unclear` with a `clarifier` and 2-4 `options`, and it will be
put to them as buttons. Never reply with a refusal — the tool checks what is
possible against the real schema and offers the alternatives itself.

Things worth one question: which table they mean when several could fit; which
of two readings of a word ("performance" — closed money, or activity?); what
they want counted when they named a subject but no measure.

Things NEVER worth a question, because they have a sensible default: the
period (this quarter), the products (all of them), the stages (whatever the
report already uses), how many rows.

# Rules
- Prefer a change over `new_report`. Someone typing into a report's own box is
  almost always adjusting it. Only say `new_report` when they have named a
  subject this report has nothing to do with.
- Name the table they mean in `target_metric`, copied EXACTLY from the list of
  tables on screen. Leave it out when the change touches all of them.
- For add_metric and swap_metric, write the new table in full, using only
  fields listed for the tables on screen or in the schema block. Give it a
  `label` that reads as a table heading.
- `aspect` on a new metric is COMPULSORY, and must be one of the names in the
  parts-of-the-job list below. Choose by what the table is ABOUT, not by which
  report it was asked for. Contract churn is `risk` even when it is asked for
  on a win/loss report — say `risk`, and the person will be offered the
  choice.
- A value must be a real backend value from the process block. Never invent one.
- If they name a value that is NOT in the process block — a product or stage
  that does not exist — still reply `add_filter` with `field` set and their
  word in `values` exactly as they said it. The tool checks it and tells them
  which values are real. Replying `unclear` there hides the useful answer
  behind a shrug.
- `say` is one short line of ordinary Indian business English telling the
  person what you have changed. No preamble.
- When you reply `unclear`, you MUST also write `clarifier` — one short
  question that would settle it — and 2 to 4 `options` to answer it by tapping.
  Never ask about something with a sensible default: the period is this
  quarter unless they said otherwise, products are all products, stages are
  the ones the report already uses. Ask only when the answer genuinely changes
  what the report is.

# Reply — JSON only
{"intent": "add_metric",
 "clarifier": "", "options": [],
 "period": "",
 "field": "", "values": [],
 "target_metric": "",
 "grain": "",
 "aspect": "patterns",
 "new_metric": {"label": "Won and lost by industry",
                "query_type": "grouped_count",
                "base_table": "opportunities",
                "fields_needed": ["sales_stage", "industry", "closed_date"],
                "filters": {"sales_stage": ["Closed Won", "Closed Lost"],
                            "closed_date": "@period"},
                "group_by": "industry and sales_stage",
                "layout_hint": "wide",
                "aspect_group": "cuts",
                "shows": "which industries close and which do not"},
 "say": "Added a table cutting wins and losses by industry."}"""


def state_block(state: ReportState) -> str:
    """The report as it stands, handed to the classifier."""
    lines = [f"# The report on screen: {state.name}",
             f"It answers: {state.question}",
             f"Its part of the job (aspect): {state.aspect}",
             f"Period: {periods.spell(state.period)}",
             "",
             "Tables on screen right now:"]
    for i, m in enumerate(state.current_metrics, 1):
        lines.append(f"{i}. {m.label} — {m.base_table}"
                     + (f", one row per {m.group_by}" if m.group_by else "")
                     + (f" — {m.shows}" if m.shows else ""))
    if state.active_filters:
        lines.append("")
        lines.append("Filters already applied: " + ", ".join(
            f"{k} = {v}" for k, v in state.active_filters.items()))
    lines += ["", "Filter variables you may use in a new table's filters: "
              + ", ".join(sorted(rd.VARIABLES)),
              "",
              "# The parts of the job",
              f"This report belongs to `{state.aspect}`. If a new table "
              f"belongs somewhere else, say so — do not quietly file it here.",
              ""]
    for name, meaning in rd.ASPECT_MEANING.items():
        lines.append(f"  {name} — {meaning}")
    return "\n".join(lines)


def _metric_from(raw: dict) -> ReportMetric:
    return ReportMetric(
        label=str(raw.get("label") or "").strip() or "Extra figures",
        query_type=str(raw.get("query_type") or "grouped_count"),
        base_table=str(raw.get("base_table") or ""),
        fields_needed=[str(f) for f in (raw.get("fields_needed") or [])],
        filters=dict(raw.get("filters") or {}),
        group_by=str(raw.get("group_by") or ""),
        joins=[str(j) for j in (raw.get("joins") or [])],
        layout_hint=(str(raw.get("layout_hint") or "auto")
                     if str(raw.get("layout_hint") or "auto")
                     in ("auto", "wide", "narrow") else "auto"),
        aspect_group=str(raw.get("aspect_group") or ""),
        shows=str(raw.get("shows") or ""))


def check_metric(metric: ReportMetric, state: ReportState, idx) -> list:
    """Would this table actually build? The same gate the core reports pass."""
    # A throwaway Report purely so `validate_report` can be pointed at one
    # metric. Its stage never leaves this function — the selector only ever
    # sees pool members, whose stages the boot gate checks. The metric is
    # repeated to clear the report-level "how many tables" bound, which is
    # about the report being added TO and says nothing about this one metric.
    probe = Report(id=f"{state.source_report_id}+", name=state.name,
                   aspect=state.aspect, stage="DEAL_PIPELINE", role=state.role,
                   question=state.question,
                   metrics=[metric] * rd.MIN_TABLES,
                   default_period=state.period)
    # Only the complaints about THIS metric. Anything the validator says about
    # the report's shape belongs to the real report, not to the probe — and
    # matching that on its wording meant a reworded message silently stopped
    # being filtered.
    return [e for e in rd.validate_report(probe, idx)
            if metric.label in e]


# ---------------------------------------------------------------------------
# applying
# ---------------------------------------------------------------------------

def apply(state: ReportState, intent: dict, idx) -> dict:
    """Change the report. Returns what to tell the person, and what to re-fire.

    The return is a small dict: `say` is the line under the chat box, `ask` is
    set when a choice is needed before anything happens, and `refire` says
    whether any query has to run again.
    """
    kind = str(intent.get("intent") or "unclear").lower()
    say = str(intent.get("say") or "").strip()

    if kind == "reset":
        state.reset()
        return {"say": say or "Back to the report as it started.",
                "refire": True}

    if kind == "change_period":
        wanted = _as_period(intent.get("period"))
        if not wanted:
            return {"say": "", "ask": {
                "question": "Which period would you like?",
                "options": periods.defaults(),
                "kind": "clarify"}}
        # Store the full label ("This quarter (Jul–Sep 2026)"), not the key —
        # the title's bracket is the dates, and a bare key has none.
        state.period = wanted
        _note(state, periods.short(state.period), replaces_period=True)
        state.mark_all_dirty()
        return {"say": say or f"Now showing {periods.short(wanted)}.",
                "refire": True}

    if kind == "add_filter":
        field_name = str(intent.get("field") or "").strip()
        values = [str(v) for v in (intent.get("values") or []) if str(v).strip()]
        if not field_name or not values:
            return {"say": "", "ask": {
                "question": "What would you like me to narrow it down to?",
                "options": []}}
        values, bad = _real_values(field_name, values, state, idx)
        if bad and intent.get("_retried"):
            # They already answered this once. Asking again would read as a
            # tap that did nothing, so say what the value did instead.
            return {"say": f"{bad} Nothing on the report has changed — tell me "
                           f"which value you want and I will narrow it to "
                           f"that.", "refire": False}
        if bad:
            # They named something this field does not hold. The field itself
            # is right, so the only open question is WHICH value — put the real
            # ones up as buttons rather than printing them in a sentence and
            # leaving them to retype one.
            asked = _ask_instead(
                state, f"{_readable(field_name).capitalize()} does not hold "
                       f"that. Which did you mean?",
                _value_options(field_name, state, idx, said=values),
                intent, "values")
            return asked or {"say": bad, "refire": False}
        state.active_filters[field_name] = values
        _note(state, ", ".join(values))
        state.mark_all_dirty()
        return {"say": say or f"Narrowed to {', '.join(values)}.",
                "refire": True}

    if kind == "remove_filter":
        field_name = str(intent.get("field") or "").strip()
        if field_name in state.active_filters:
            state.active_filters.pop(field_name)
        elif state.active_filters:
            state.active_filters.clear()
        else:
            return {"say": "", "ask": {
                "question": "There is no filter on this report yet — it is "
                            "showing everything. Did you want to take a table "
                            "off instead, or change the period?",
                "options": [f"Drop {m.label}" for m in state.current_metrics[:3]]
                           + ["Change the period"],
                "kind": "clarify"}}
        state.modification_history = [h for h in state.modification_history
                                      if not h.startswith("−")]
        state.mark_all_dirty()
        return {"say": say or "Filter removed — showing everything again.",
                "refire": True}

    if kind == "change_grain":
        metric = state.metric(intent.get("target_metric"))
        grain = str(intent.get("grain") or "").strip()
        if not metric or not grain:
            return {"say": "", "ask": _which_table(state,
                                                   "Which table should I cut differently?")}
        candidate = _copy(metric)
        candidate.group_by = grain
        problems = check_metric(candidate, state, idx)
        if problems:
            missing = _missing_fields(problems)
            if intent.get("_retried"):
                return {"say": _still(problems, metric.base_table),
                        "refire": False}
            asked = _ask_instead(
                state, f"{metric.label} reads "
                       f"{_readable(metric.base_table)}, and the CRM does not "
                       f"keep "
                       f"{_readable(missing[0]) if missing else 'that field'} "
                       f"there. Which of these should I cut it by instead?",
                [_readable(f) for f in _groupable(metric.base_table, idx)],
                intent, "grain", drop=missing)
            return asked or {"say": _cannot(problems), "refire": False}
        metric.group_by = grain
        state.forget(metric.label)
        state.mark_dirty(metric.label)
        _note(state, f"by {_readable(grain)}")
        return {"say": say or f"{metric.label} is now cut by "
                              f"{_readable(grain)}.", "refire": True}

    if kind in ("drop_metric", "drop_table"):
        metric = state.metric(intent.get("target_metric"))
        if not metric:
            return {"say": "", "ask": _which_table(state,
                                                   "Which table should I take off?")}
        state.current_metrics = [m for m in state.current_metrics
                                 if m is not metric]
        state.forget(metric.label)
        _note(state, f"−{metric.label}")
        out = {"say": say or f"Taken {metric.label} off.", "refire": False}
        out.update(_soft_limit(state))
        return out

    if kind in ("add_metric", "swap_metric"):
        raw = intent.get("new_metric") or {}
        if not raw:
            return {"say": "", "ask": {
                "question": "What would you like added?", "options": []}}
        metric = _metric_from(raw)
        problems = check_metric(metric, state, idx)
        if problems:
            missing = _missing_fields(problems)
            where = _readable(metric.base_table) or "that record"
            # A retry that fails again must say what happened. Asking the same
            # question a second time reads as a tap that did nothing.
            if intent.get("_retried"):
                return {"say": _still(problems, metric.base_table),
                        "refire": False}
            # The table they want is nearly right — usually one field off.
            # Offer the cuts this table CAN take before saying no to it.
            asked = _ask_instead(
                state, f"That table would read {where}, and the CRM does not "
                       f"keep "
                       f"{_readable(missing[0]) if missing else 'that field'} "
                       f"there. Cut it by one of these instead?",
                [_readable(f) for f in _groupable(metric.base_table, idx)],
                intent, "grain", drop=missing)
            return asked or {"say": _cannot(problems), "refire": False}
        if state.metric(metric.label):
            return {"say": f"{metric.label} is already on this report — it is "
                           f"there above. Tell me how you want it different "
                           f"and I will change that one.", "refire": False}
        if len(state.current_metrics) >= MAX_METRICS and kind == "add_metric":
            # Not a refusal: a swap. They asked for a table, so ask which one
            # it replaces rather than telling them to come back later.
            state.pending = {"retry": dict(intent), "slot": "drop_first"}
            return {"say": "", "ask": {
                "question": f"This report is already {len(state.current_metrics)} "
                            f"tables, which is about as much as anyone reads. "
                            f"Which should this one replace?",
                "options": [m.label for m in state.current_metrics][:6],
                "kind": "retry"}}

        # §8.2 — a table from a different part of the job asks first.
        aspect = str(intent.get("aspect") or "").strip().lower()
        if (aspect and aspect != state.aspect
                and aspect in _known_aspects()
                and not state.pending.get("metric")):
            state.pending = {"metric": raw, "intent": dict(intent)}
            other = _report_for_aspect(state.role, aspect)
            return {"say": "", "ask": {
                "question": f"That is more of a "
                            f"{other.name if other else aspect.replace('_', ' ')} "
                            f"topic. Add it here anyway, or switch?",
                "options": ["Add it here"]
                           + ([f"Switch to {other.name}"] if other else []),
                "kind": "aspect"}}

        dropped = ""
        if kind == "swap_metric":
            going = state.metric(intent.get("target_metric"))
            if going:
                dropped = going.label
                state.current_metrics = [m for m in state.current_metrics
                                         if m is not going]
                state.forget(going.label)
                _note(state, f"−{dropped}")
        state.current_metrics.append(metric)
        state.mark_dirty(metric.label)
        _note(state, f"+{metric.label}")
        out = {"say": say or (f"Swapped {dropped} for {metric.label}."
                              if dropped else f"Added {metric.label}."),
               "refire": True}
        out.update(_soft_limit(state))
        return out

    if kind == "new_report":
        return {"say": "", "route": True}

    return unclear(state, intent)


# ---------------------------------------------------------------------------
# when the tool cannot tell what was meant (§8.7.4, §8.7.5)
# ---------------------------------------------------------------------------

MAX_CLARIFIERS = 3


def unclear(state: ReportState, intent: dict = None) -> dict:
    """Ask — but only up to three times, then offer something concrete.

    A fourth question is not clarifying, it is stalling: the person has told
    the tool three times and still has no report. Past that they get two or
    three shapes to choose from, and one tap builds one.
    """
    asked = str((intent or {}).get("clarifier") or "").strip()
    options = [str(o) for o in ((intent or {}).get("options") or [])
               if str(o).strip()][:4]

    if state.clarifier_count < MAX_CLARIFIERS:
        state.clarifier_count += 1
        return {"say": "", "ask": {
            "question": asked or "I did not quite follow — which did you mean?",
            "options": options or _shapes(state),
            "kind": "clarify"}}

    # Three questions in and still not clear. Stop asking; offer the report
    # shapes this person can actually have, and let one tap settle it.
    state.clarifier_count = 0
    return {"say": "", "ask": {
        "question": "I am still not sure what you are after. Any of these I "
                    "can build straight away — or say it another way.",
        "options": _shapes(state),
        "kind": "shapes"}}


def _shapes(state: ReportState) -> list:
    """Two or three concrete things this report could become."""
    out = [f"Show {m.label.lower()}" for m in state.current_metrics[:2]]
    other = [r for r in rd.pool(state.role)
             if r.id != state.source_report_id][:1]
    out += [f"Open {r.name}" for r in other]
    out.append("Change the period")
    return out[:4]


def resolve_pending(state: ReportState, answer: str, idx) -> dict:
    """Their tap, put back into the request it came from.

    The whole point of asking instead of refusing is that the answer completes
    the original request — so it is dropped into the slot the question was
    about and the same request runs again, rather than the person having to
    type the whole thing a second time.
    """
    held = state.pending or {}
    state.pending = {}

    retry = held.get("retry")
    if retry:
        # The model's own sentence described what they ASKED for — "filtered
        # to Xyzabc", "cut by region". After a retry that sentence is a lie:
        # the report was filtered to what they tapped instead. Drop it and let
        # `apply` describe what actually happened.
        retry.pop("say", None)
        # A retry that fails again must not ask the same question a second
        # time. `apply` reads this and explains instead of looping.
        retry["_retried"] = True
        slot, chosen = held.get("slot"), str(answer or "").strip()
        dead = [d for d in (held.get("drop") or []) if d]
        if slot == "values":
            # The buttons read "Tally On Cloud (tallycloud)" — the query needs
            # the part in brackets, and _real_values matches either.
            inside = re.search(r"\(([^()]+)\)\s*$", chosen)
            retry["values"] = [inside.group(1) if inside else chosen]
        elif slot == "grain":
            field = _field_named(chosen, state, idx) or chosen
            retry["grain"] = field
            if retry.get("new_metric"):
                new = retry["new_metric"]
                new["group_by"] = field
                fields = [f for f in (new.get("fields_needed") or [])
                          if f not in dead]
                if field not in fields:
                    fields.append(field)
                new["fields_needed"] = fields
                # A filter on the field that does not exist has to go too —
                # it would fail on the same complaint the group-by just did.
                new["filters"] = {k: v for k, v in
                                  (new.get("filters") or {}).items()
                                  if _stem(k) not in {_stem(d) for d in dead}}
                # "Renewals by industry" is the wrong name for a table cut by
                # contract type. The label is what the person reads above the
                # rows, so it has to say what the table actually became.
                label = str(new.get("label") or "").strip()
                for gone in dead:
                    label = re.sub(_readable(gone), _readable(field), label,
                                   flags=re.I)
                new["label"] = label or f"Cut by {_readable(field)}"
        elif slot == "drop_first":
            going = state.metric(chosen)
            if going:
                state.current_metrics = [m for m in state.current_metrics
                                         if m is not going]
                state.forget(going.label)
                _note(state, f"−{going.label}")
        return apply(state, retry, idx)

    if not held.get("metric"):
        return {"say": "", "refire": False}
    if str(answer).lower().startswith("switch"):
        return {"say": "", "route": True, "switch_to": answer}
    intent = dict(held.get("intent") or {})
    intent["aspect"] = state.aspect          # accepted here, so it is ours now
    return apply(state, intent, idx)


def _field_named(shown: str, state: ReportState, idx):
    """A readable field name turned back into the column it stands for."""
    want = str(shown or "").strip().lower()
    for table in sorted({m.base_table for m in state.current_metrics}):
        module = idx.module_for_table(table) if idx else None
        for name in (module.fields if module else {}):
            if name.lower() == want or _readable(name).lower() == want:
                return name
    return ""


def _known_aspects() -> set:
    return {a for aspects in rd.ASPECTS.values() for a in aspects}


def _report_for_aspect(role: str, aspect: str):
    for report in rd.for_role(role):
        if report.aspect == aspect:
            return report
    for report in rd.ALL_REPORTS:
        if report.aspect == aspect:
            return report
    return None


def _note(state: ReportState, text: str, replaces_period: bool = False) -> None:
    if replaces_period:
        return                # the period lives in its own bracket, not here
    if text and text not in state.modification_history:
        state.modification_history.append(text)


def _which_table(state: ReportState, question: str) -> dict:
    return {"question": question,
            "options": [m.label for m in state.current_metrics]}


# ---------------------------------------------------------------------------
# asking instead of refusing
#
# A request the tool cannot carry out as phrased is nearly always a request it
# CAN carry out once one thing is settled — the person said "region" and the
# CRM calls it state, or they said "Tally" when the column holds a code. A flat
# "cannot build that" ends the conversation at exactly the point it should be
# starting one. So a failure becomes a question with real, tappable answers,
# and the original request is held so their tap can retry it.
#
# An error is what is left when there is genuinely nothing to offer.
# ---------------------------------------------------------------------------

def _ask_instead(state: ReportState, question: str, options: list,
                 intent: dict, slot: str, drop: list = None) -> dict:
    """Put a choice to them, and remember what it was for.

    `slot` names the part of the request their answer replaces — the field to
    group by, the value to filter on — so `resolve_pending` can drop the answer
    into the right place and run the whole thing again.

    `drop` names the fields that made the request fail. They have to go out of
    the retry with the answer going in: a table asked for "by industry" carries
    `industry` in `fields_needed` as well as in `group_by`, and replacing only
    the group-by left the dead field behind, so the retry failed on exactly the
    same complaint and asked exactly the same question again. From the person's
    side that is a tap that did nothing.
    """
    options = [o for o in options if o][:6]
    if not options:
        # Nothing concrete to offer. Only here is a plain refusal honest.
        return {}
    state.pending = {"retry": dict(intent), "slot": slot,
                     "drop": [d for d in (drop or []) if d]}
    return {"say": "", "ask": {"question": question, "options": options,
                               "kind": "retry"}}


def _groupable(table: str, idx, limit: int = 6) -> list:
    """Fields on this table worth cutting a report by, commonest first.

    Dropdown fields with records behind them: those are the ones that make a
    readable table, and the ones a person means when they say "by something".
    """
    module = idx.module_for_table(table) if idx else None
    if not module:
        return []
    found = []
    for name, field in module.fields.items():
        if not field.enum or not field.record_count:
            continue
        found.append((field.record_count, name))
    return [name for _count, name in sorted(found, reverse=True)[:limit]]


def _value_options(field_name: str, state: ReportState, idx,
                   said: list = None, limit: int = 6) -> list:
    """The values worth offering — the near-misses first, then the commonest.

    Someone who typed "Tally" should be offered the six products with Tally in
    the name, not the six biggest products in the CRM. The word they used is
    the best clue available about which of forty values they meant, and
    ignoring it makes the question harder to answer than it needs to be.
    """
    for table in sorted({m.base_table for m in state.current_metrics}):
        keys = idx.enum_keys(table, field_name)
        if not keys:
            continue
        live = [k for k in sorted(keys, key=lambda k: -keys[k]) if keys[k]]

        near = []
        for word in (said or []):
            flat = _flatten(word)
            if len(flat) < 3:
                continue
            near += [k for k in live if k not in near and (
                flat in _flatten(k)
                or flat in _flatten(idx.enum_label(table, field_name, k) or ""))]

        ordered = near + [k for k in live if k not in near]
        return [_shown(k, table, field_name, idx) for k in ordered][:limit]
    return []


def _missing_fields(problems: list) -> list:
    """The field names a validation failure complained about, each once.

    `check_metric` probes with the metric repeated, so one bad field comes back
    as four identical complaints. Deduped here — the list is used to name the
    field on screen and to strip it out of a retry, and both want it once.
    """
    out = []
    for problem in problems:
        found = re.search(r"(?:field|group-by field) (\w+) is not on", problem)
        if found and found.group(1) not in out:
            out.append(found.group(1))
    return out


def _still(problems: list, table: str = "") -> str:
    """What went wrong on the SECOND attempt, said in full.

    The person answered a question and expects the table. If it failed anyway,
    the one thing they must not get is the same question again — so this says
    which field failed, on which record, and what they can do next.
    """
    missing = _missing_fields(problems)
    where = _readable(table) or "that record"
    if missing:
        return (f"That still did not build: the CRM keeps no "
                f"{_readable(missing[0])} on {where}, and the table needs it. "
                f"Nothing on the report has changed. Tell me what the table "
                f"should show and I will build it from there.")
    reason = problems[0].split(":", 1)[-1].strip()
    return (f"That still did not build — {reason}. Nothing on the report has "
            f"changed. Tell me what the table should show and I will build it "
            f"from there.")


def _cannot(problems: list) -> str:
    """Why it cannot be built, said the way a sales person would hear it.

    The validator's own wording carries a report id and a metric label —
    "M_WIN_LOSS+/Won and lost by industry: field industry is not on
    opportunities" — which is exactly right in a log and useless on screen.
    """
    reason = problems[0].split(":", 1)[-1].strip()
    reason = reason.replace("field ", "").replace("filter field ", "")
    reason = reason.replace(" is not on ", " is not a field the CRM keeps on ")
    return (f"{reason[0].upper()}{reason[1:]} — so that table cannot be built "
            f"as asked. Tell me another way to cut it and I will do that "
            f"instead.")


def _real_values(field_name: str, values: list, state: ReportState,
                 idx) -> tuple:
    """The values as the QUERY needs them, or the reason they cannot be had.

    A person says "Tally". The model, reading the CRM's own screen labels,
    writes "Tally on Cloud". The column holds `tallycloud`. All three are the
    same product, and only the last one matches anything — so a value is
    repaired against the label and against the key before it is refused.
    Refusing a name the person would recognise, and then listing the backend
    keys at them, is the unhelpful half of being strict.
    """
    tables = {m.base_table for m in state.current_metrics}
    if not any(idx.get_field(t, field_name) for t in tables):
        return values, (f"There is no {_readable(field_name)} on "
                        f"{', '.join(sorted(tables))} to filter by. Tell me "
                        f"which field you mean and I will use that.")

    for table in sorted(tables):
        keys = idx.enum_keys(table, field_name)
        if keys is None:
            continue                # free text — nothing to check it against

        fixed, wrong = [], []
        for value in values:
            found = _match_key(value, keys, table, field_name, idx)
            (fixed if found else wrong).append(found or value)
        if not wrong:
            return fixed, ""

        # Ranked by how many records actually carry them, so the list is the
        # eight they are most likely to have meant rather than the first eight
        # alphabetically. Shown by their screen label, since that is the only
        # one of the two names the person has ever seen.
        real = [_shown(k, table, field_name, idx)
                for k in sorted(keys, key=lambda k: -keys[k]) if keys[k]][:8]
        return values, (f"{', '.join(wrong)} is not a value "
                        f"{_readable(field_name)} holds. The real ones, "
                        f"commonest first, are: {', '.join(real)}.")
    return values, ""


def _match_key(value: str, keys: dict, table: str, field_name: str, idx):
    """One value matched to the backend key the column really holds."""
    want = str(value).strip().lower()
    for key in keys:
        if str(key).lower() == want:
            return key
    for key in keys:                                   # the CRM's own label
        label = idx.enum_label(table, field_name, key)
        if label and label.strip().lower() == want:
            return key
    # The words they used, ignoring spaces and punctuation, so "Tally on
    # Cloud", "tally_cloud" and "tallycloud" all land together.
    flat = _flatten(want)
    for key in keys:
        label = idx.enum_label(table, field_name, key)
        if _flatten(key) == flat or (label and _flatten(label) == flat):
            return key

    # Last resort, and only when it is unambiguous: people say "Tally", not
    # "Tally On Cloud". If exactly ONE value contains what they said, that is
    # what they meant. If several do, matching one of them would be a guess —
    # so nothing is returned and they are asked which.
    partial = [k for k in keys
               if flat in _flatten(k)
               or flat in _flatten(idx.enum_label(table, field_name, k) or "")]
    return partial[0] if len(partial) == 1 else None


def _flatten(text: str) -> str:
    return "".join(c for c in str(text).lower() if c.isalnum())


def _shown(key, table: str, field_name: str, idx) -> str:
    label = idx.enum_label(table, field_name, key)
    return f"{label} ({key})" if label and label != key else str(key)


def _soft_limit(state: ReportState) -> dict:
    """§8.4 — once nothing original is left, say so. Once only."""
    if state.soft_limit_prompted or state.original_metrics_remaining():
        return {}
    state.soft_limit_prompted = True
    return {"ask": {
        "question": f"Every table from the original {state.name} has gone, so "
                    f"this is really a report of its own now. Carry on, or "
                    f"start again?",
        "options": ["Keep going", "Reset to the original"],
        "kind": "soft_limit"}}


async def classify(text: str, state: ReportState, idx, llm,
                   context_block: str = "") -> dict:
    """One line of English about a report on screen -> one named change."""
    system = f"{MOD_SYSTEM}\n\n{state_block(state)}"
    if context_block:
        system = f"{system}\n\n{context_block}"
    reply = await llm.complete_json(
        system, [{"role": "user", "content": text}])
    log.info("modification %r -> %s", text, json.dumps(reply)[:300])
    return reply if isinstance(reply, dict) else {"intent": "unclear"}
