"""Suggesting reports, and turning a chosen one into a question.

The chat box assumes you already know what to ask. Someone opening Sanjay for
the first time does not — so the tool asks who they are, and proposes reports
worth running. The proposals are generated for the role and department, against
the verified schema, rather than read off a fixed list: a catalog written once
goes stale the moment the CRM gains a field, and a Director at renewal time
wants something different from a Director at quarter end.

The handoff's 28 reports are the training material for that judgement
(`roles.REFERENCE_REPORTS`), not the menu.

Once a report is chosen it becomes an ordinary question. Every parameter is
answered up front on one card, so the conversation opens with everything the
B-C-A ladder would otherwise have asked for, and goes straight to the summary.
From there it is the same pipeline as a typed question: summarize → confirm →
verify → run.
"""
from __future__ import annotations

import json
import logging
import re
import time

import bca
import grounding
from llm import LLMError
import periods
import process
import roles

log = logging.getLogger("sanjay.reports")

MIN_SUGGESTIONS = 4
MAX_SUGGESTIONS = 14        # asked for
SHOW_SUGGESTIONS = 8        # shown — the rest are the depth behind the list
MAX_PARAMETERS = 5

# Suggestions cost a model call, so a list is held briefly — but only briefly.
# Keyed on (role, department, person) and never expiring, the same ten reports
# came back for the life of the process, which is exactly what "the suggestions
# feel fixed" means. A short life means opening the tool after a break asks
# again, and the list moves with the calendar and with what is actually due.
CACHE_TTL_SECONDS = 30 * 60
_CACHE: dict = {}

SUGGEST_SYSTEM = """\
You propose reports for one person in one department of a CRM, and nothing else.

You are given who they are, what the CRM actually holds, the periods this
business reviews, and examples of reports this role has been served before.
Propose the reports THIS person would open, in the order they would open them.

# Rules
- Propose only what the listed modules and fields can actually answer. If the
  data for a report is not there, do not propose the report.
- Never propose a report whose main number is progress against a target, quota
  or budget. This CRM holds no target of any kind.
- Respect what this role must never be shown. A Director gets company-level and
  product-level figures, never a list of deals as the answer. An Executive gets
  only their own book, never a comparison against other reps.
- The examples show the SHAPE of a good report for this role. Follow the shape.
  Do not copy the list — propose what fits this business, including reports the
  examples do not mention, and leave out examples the schema cannot support.

# GRAIN — the single thing that separates the three roles
Every report states its `grain`: the one thing a row of the answer stands for.

  period     one row per month or quarter
  product    one row per product
  deal_type  one row per Renewal / New / Additional Users
  source     one row per lead source
  region     one row per state or region
  partner    one row per partner
  rep        one row per sales person
  deal       one row per deal
  lead       one row per lead

**Use only the grain codes listed for this role above.** This is what keeps the
three roles apart, and it is checked in code — a report at a grain this role
does not have is thrown away, not shown.

A Director's report is money cut by a business dimension. A Sales Manager's is
people and their work. A Sales Executive's is their own to-do list. The same
underlying data, three different reports:
  renewals due in 30 days → Director: value at risk by product (grain product)
                          → Manager: which rep owns each one (grain rep)
                          → Executive: my renewals to call (grain deal)
Never propose a report that would suit a different role better than this one.

# VOICE
Follow the Voice line given for this role, in the name and in the description.
A Sales Manager's report is never called "My Team's Deals" — a manager speaks
about "the team" and "each rep". Only a Sales Executive says "my".

# How to write it, so a sales person recognises it
- `name` is what a sales person would call it across a desk: at most five
  everyday words. "Deals Won This Quarter", "Renewals Coming Up", "Where Leads
  Are Getting Stuck". Never analytics vocabulary — no "Scorecard", "Matrix",
  "ROI", "Velocity", "Dependency", "Health Index", "Funnel Analytics".
- `description` is one or two short lines saying which question it answers and
  what the person will see. Plain Indian English, no table or column names.
- `question` is the same thing as one line in the words this person would say
  out loud. Not a description of the SQL.

# Ask for what you would otherwise assume
This is the most important rule. A parameter is any choice that would CHANGE
THE NUMBERS. If you would have to decide it yourself, it must be a parameter.
- Anything about open pipeline, funnel or forecast must ask WHICH STAGES count.
  Silently taking every stage is wrong — a funnel that includes won and lost
  deals is not a funnel.
- Anything about renewals or churn must ask which contract statuses count.
- Anything about leads must ask which lead statuses count as the group being
  asked about.
- Anything dated must ask the period.
- Where the business has several products or several deal types, ask which
  ones, unless the report is explicitly about all of them together.
- Ask for at most 5. Never propose a report needing no parameters unless it
  genuinely has none.
- A parameter's `label` is a business question a non-technical person can
  answer — "Which stages should I count as still open?" — never a field name.
- Options must be REAL values of a real field. Write the backend value; the
  tool puts the CRM's own screen label beside it and adds the record counts.

# Your reply — JSON only, no prose
{"reports": [
  {"id": "R1",
   "name": "Deals Likely To Close",
   "description": "How much of the open pipeline will realistically come in this quarter, and at which stage it is sitting.",
   "question": "How much of the open pipeline will realistically close this quarter?",
   "priority": "P0",
   "frequency": "Weekly",
   "grain": "product",
   "modules": ["Opportunity"],
   "parameters": [
     {"key": "period", "label": "Which period should I look at?", "type": "one",
      "options": ["This quarter (Jul-Sep 2026)", "This financial year (FY 2026-27)"],
      "default": "This quarter (Jul-Sep 2026)"},
     {"key": "sales_stage", "label": "Which stages should I count as still open?",
      "type": "many",
      "options": ["Qualification Done", "Demo", "Proposal_Price Quote"],
      "default": ["Qualification Done", "Demo", "Proposal_Price Quote"]}
   ]}
]}

Name a parameter's `key` after the FIELD it filters — `sales_stage`,
`lead_source`, `contract_status` — so the tool can find that field and put real
values under it.

`priority` is P0 (they would open it without being asked) or P1 (useful, not
daily). `frequency` is one of: Daily, Daily / Weekly, Weekly, Weekly / Monthly,
Monthly, Monthly / Quarterly, Quarterly, Post-event / Quarterly, On-demand."""


async def suggest(role: str, department: str, idx, llm,
                  person: str = "", refresh: bool = False) -> list:
    """Reports worth running for this role, grounded in the real schema."""
    role = roles.role_key(role)
    department = roles.department_key(department)
    key = (role, department, person.strip().lower())

    held = _CACHE.get(key)
    if not refresh and held and time.time() - held[0] < CACHE_TTL_SECONDS:
        return held[1]

    system = (
        f"{SUGGEST_SYSTEM}\n\n"
        f"{roles.role_block(role, person)}\n\n"
        f"Department: {roles.DEPARTMENTS[department]['label']}\n\n"
        f"{roles.BUSINESS_CONTEXT}\n\n"
        f"{process.block(idx)}\n\n"
        f"{periods.block()}\n\n"
        f"{periods.standing()}\n\n"
        f"{roles.reference_block(role)}\n\n"
        f"# What this CRM holds\n{grounding.catalog(idx)}"
    )
    # A long list is a long JSON reply, and a reply cut off mid-object parses
    # as nothing at all — one 400 where a shorter list would have been a real
    # answer. Ask again for fewer rather than failing the screen.
    reply, last = {}, None
    for wanted in (MAX_SUGGESTIONS, MIN_SUGGESTIONS + 2):
        ask = (f"Propose {MIN_SUGGESTIONS} to {wanted} reports for this "
               f"person, best first. Keep every option list short.")
        try:
            reply = await llm.complete_json(
                system, [{"role": "user", "content": ask}])
            break
        except LLMError as exc:
            last = exc
            log.warning("suggestion reply unusable at %d reports: %s",
                        wanted, exc)
    if not reply:
        raise last or LLMError("No reports could be suggested just now.")

    out = _clean(reply.get("reports"), idx, role)
    if out:
        _CACHE[key] = (time.time(), out)
    log.info("suggested %d reports for %s / %s", len(out), role, department)
    return out


# What one row of an answer stands for. `stage`, `status`, `industry` and
# `reason` were missing at first, so correct reports came back unlabelled —
# "open pipeline by stage" is stage-grain, and with no code for it the model
# either mislabelled it as `period` or left it blank.
GRAINS = ("period", "product", "deal_type", "source", "region", "partner",
          "rep", "deal", "lead", "stage", "status", "industry", "reason")


def _grain_ok(item: dict, role: str) -> str:
    """The grain this report runs at, if this role is allowed to see it.

    This is the line between the three roles, and it is the one thing that was
    only ever asked for in the prompt. Without a check in code the same report
    turned up on two roles' lists under the same name — "Where Leads Are
    Getting Stuck" was offered to a Director and to a Sales Manager, identically
    — because nothing stopped it. A Director's report is money cut by a business
    dimension; a Manager's is people and their work; an Executive's is their own
    to-do list.
    """
    grain = str(item.get("grain") or "").strip().lower().replace(" ", "_")
    allowed = roles.ROLES.get(role, {}).get("grain_allowed") or GRAINS
    if grain in allowed:
        return grain
    # An unrecognised grain is not evidence of a violation — the model simply
    # failed to label it. Only a grain that IS recognised and IS barred gets
    # the report thrown out.
    if grain in GRAINS:
        return ""
    return "unstated"


def _clean(raw, idx, role: str = "") -> list:
    """Keep the suggestions we can actually stand behind."""
    if not isinstance(raw, list):
        return []
    out, seen = [], set()
    for i, item in enumerate(raw):
        if not isinstance(item, dict):
            continue
        name = str(item.get("name") or "").strip()
        question = str(item.get("question") or "").strip()
        if not name or not question or name.lower() in seen:
            continue

        # A report we cannot ground is worse than one report fewer: it would
        # reach the planner as a question about tables that do not exist.
        modules = grounding.resolve_modules(idx, item.get("modules") or [])
        if not modules:
            log.info("dropped suggestion %r — no module resolved from %s",
                     name, item.get("modules"))
            continue

        grain = _grain_ok(item, role)
        if not grain:
            log.info("dropped suggestion %r — %s grain is not %s's to see",
                     name, item.get("grain"), role)
            continue

        seen.add(name.lower())
        priority = str(item.get("priority") or "P1").upper()
        parameters = _clean_parameters(item.get("parameters"), modules, idx)
        report = {
            "id": str(item.get("id") or f"R{i + 1}"),
            "name": name,
            "description": str(item.get("description") or "").strip() or question,
            "question": question,
            "priority": priority if priority in ("P0", "P1") else "P1",
            "frequency": str(item.get("frequency") or "On-demand").strip(),
            "grain": grain,
            "modules": modules,
            "parameters": parameters,
        }
        report["parameters"] = _add_essentials(report, idx)
        out.append(report)

    out.sort(key=lambda r: (r["priority"], roles.frequency_order(r["frequency"])))
    return out[:SHOW_SUGGESTIONS]


def _clean_parameters(raw, modules, idx) -> list:
    """Real options only, each carrying the count of records behind it."""
    if not isinstance(raw, list):
        return []
    period_labels = [label for label, _s, _e in periods.named()]

    out = []
    for i, item in enumerate(raw[:MAX_PARAMETERS]):
        if not isinstance(item, dict):
            continue
        label = str(item.get("label") or "").strip()
        options = [str(o).strip() for o in (item.get("options") or []) if str(o).strip()]
        key = str(item.get("key") or f"p{i + 1}").strip().lower()
        kind = "many" if str(item.get("type", "")).lower() == "many" else "one"

        hint = f"{key} {label}"
        if _is_period(key, label):
            # The labels come from the calendar, never from the model — they
            # carry real dates and must match what the planner was handed. But
            # WHICH windows suit this report is the model's judgement: a
            # forecast is asked about the quarter, an annual figure about the
            # financial year. Keep its choice, mapped onto the real labels, and
            # fall back to the full set only when nothing it named matched.
            picked = [m for m in (_match(o, period_labels) for o in options) if m]
            options = list(dict.fromkeys(picked)) or period_labels
        else:
            options = [o for o in options if not periods.is_banned(o)]
            options = _field_options(options, modules, idx, hint, kind)
        # One option is not a question. A card asking "which products?" with a
        # single product on it is a statement wearing a tick box, and the
        # person cannot answer it wrongly OR usefully.
        if len(options) < 2:
            if options:
                log.info("dropped the %r question — only one real option (%s)",
                         key, options[0])
            continue

        default = item.get("default")
        guessed = False
        if kind == "many":
            chosen = [c for c in (_match(d, options) for d in (default or [])) if c]
            if not chosen:
                # Every parameter arrives ANSWERED, so the report can be built
                # the moment it opens — a card that blocks on a blank choice
                # makes the person do the tool's work. But a fallback IS an
                # assumption, so it is flagged and shown as one: "I have taken
                # all of them — change it if that is wrong."
                chosen = ([options[0]] if options[0].startswith(EVERY)
                          else list(options))
                guessed = True
        else:
            chosen = _match(default, options)
            if not chosen:
                chosen, guessed = options[0], True

        out.append({"key": key, "label": label or "Which one?", "type": kind,
                    "options": options, "default": chosen, "guessed": guessed})
    return out


# A slice the report cannot honestly assume for the person. Each entry is:
# the words that mean the report is about it, the field hint that finds the
# real values, and the business question to put on the card.
#
# Founder ruling, 20 Aug 2026: a funnel report that quietly counted every
# sales stage — won and lost included — is not a funnel. Anything that would
# change the numbers is asked, not assumed.
ESSENTIALS = [
    {"key": "sales_stage", "hint": "opportunity sales stage",
     "label": "Which deal stages should I count?",
     "type": "many",
     "triggers": ("funnel", "pipeline", "stage", "forecast", "open deal",
                  "will close", "likely to close", "drifting", "stuck",
                  "stalled", "weak deal"),
     "modules": ("Opportunity", "Opportunities")},
    {"key": "lead_status", "hint": "lead status",
     "label": "Which lead statuses should I count?",
     "type": "many",
     "triggers": ("lead funnel", "lead follow", "lead queue", "lead status",
                  "leads getting stuck", "untouched lead", "cold lead",
                  "lead quality"),
     "modules": ("Lead", "Leads")},
    {"key": "contract_status", "hint": "contract status",
     "label": "Which contract statuses should I count?",
     "type": "many",
     "triggers": ("renewal", "renew", "churn", "contract", "expiring",
                  "at risk"),
     "modules": ("Contract", "Contracts")},
]


def _add_essentials(report: dict, idx) -> list:
    """Put back the questions the report was about to answer for the user.

    The prompt asks for these; this makes it true. A report that speaks about
    the funnel and offers no stage parameter would take every stage — won and
    lost deals inside a funnel — and the person would never know it had been
    decided for them.
    """
    parameters = list(report.get("parameters") or [])
    text = " ".join([report.get("name", ""), report.get("question", ""),
                     report.get("description", "")]).lower()
    modules = report.get("modules") or []

    for spec in ESSENTIALS:
        if len(parameters) >= MAX_PARAMETERS:
            break
        if not any(t in text for t in spec["triggers"]):
            continue
        if not any(m in modules for m in spec["modules"]):
            continue
        if any(_covers(p, spec) for p in parameters):
            continue
        options = _field_options([], modules, idx, spec["hint"])
        if len(options) < 2:
            continue
        parameters.append({
            "key": spec["key"], "label": spec["label"], "type": spec["type"],
            "options": options,
            # No default. The person must choose — a pre-ticked list is the
            # same assumption wearing a tick box.
            "default": [] if spec["type"] == "many" else "",
        })
        log.info("report %r: added the %s question it had assumed",
                 report.get("name"), spec["key"])

    if not any(_is_period(p.get("key", ""), p.get("label", ""))
               for p in parameters) and len(parameters) < MAX_PARAMETERS:
        labels = [label for label, _s, _e in periods.named()]
        parameters.insert(0, {
            "key": "period", "label": "Which period should I look at?",
            "type": "one", "options": labels, "default": labels[0]})

    return parameters[:MAX_PARAMETERS]


def _covers(parameter: dict, spec: dict) -> bool:
    """Has the model already asked this, under a name of its own?"""
    text = f"{parameter.get('key', '')} {parameter.get('label', '')}".lower()
    head = spec["key"].rsplit("_", 1)[-1]          # stage, status
    subject = spec["key"].split("_")[0]            # sales, lead, contract
    return head in text and (subject in text or subject == "sales")


def _is_period(key: str, label: str) -> bool:
    text = f"{key} {label}".lower()
    return any(w in text for w in ("period", "month", "quarter", "year",
                                   "timeframe", "date range", "window"))


MAX_OPTIONS = 12

# The "do not filter on this field" option. Held as a constant and recognised
# in code, because a literal "All products" reaching the WHERE clause would
# match no record and silently empty the report.
EVERY = "All of them"


def is_every(value) -> bool:
    """Did the person choose not to filter this field at all?"""
    for item in (value if isinstance(value, (list, tuple)) else [value]):
        if str(item or "").strip().lower().startswith(EVERY.lower()):
            return True
    return False


def _field_options(options: list, modules, idx, hint: str,
                   kind: str = "many") -> list:
    """The field's real values, written the way the user's CRM writes them.

    The person choosing has never seen `Proposal_Price Quote` — their screen
    says "Proposal / Price Quote". They pick the label; the query still needs
    the value, so both are shown, and the count tells them whether the choice
    is a real one or an empty box.

    **A value the model left out is a filter nobody agreed to.** It proposed
    "New Business" for `opportunity_type`; the real value is `New`, and 28,205
    deals — the largest group on the field — quietly vanished off the card,
    leaving "which kinds of business count as a first sale?" offering Renewal
    and Additional Users. So a multi-pick parameter always shows the field's
    real values; the model's judgement survives as the DEFAULT ticks, which is
    where a judgement belongs. A single-pick parameter keeps its shortlist —
    there the choice is one value, not a filter built out of several.

    When the field cannot be identified at all, the model's words are left
    alone with whatever counts can be proven — a wrong-looking option is
    better than no option.
    """
    choices = bca.enum_choices(modules, idx, hint)
    if not choices:
        counts = bca.enum_counts(modules, idx, field_hint=hint)
        seen, out = set(), []
        for o in options:                       # the model repeats itself
            if o.lower() in seen:
                continue
            seen.add(o.lower())
            out.append(_counted(o, counts.get(o.lower())))
        return out

    by_form = {}
    for choice in choices:
        for form in (choice["value"].lower(), choice["label"].lower()):
            by_form.setdefault(form, choice)
    named = [by_form[o.lower()] for o in options if o.lower() in by_form]

    if kind == "one" and named:
        picked = named
    else:
        # Everything real, biggest first, with anything it named kept even if
        # the value is rare enough to fall outside the top of the list. A
        # value NO record carries is not offered at all — ticking it can only
        # ever return nothing.
        live = [c for c in choices if c["count"]]
        top = live[:MAX_OPTIONS] or choices[:MAX_OPTIONS]
        picked = sorted({c["value"]: c for c in top + named
                         if c["count"] or c in named}.values(),
                        key=lambda c: -c["count"])

    seen, out = set(), []
    for choice in picked:
        if choice["value"] in seen:
            continue
        seen.add(choice["value"])
        out.append(_written(choice))

    # 103 products cannot be a row of chips. When the tail is long, say so
    # with ONE option that means "do not filter on this at all" — and it is a
    # real concept in code (`EVERY`), never a value that could reach the SQL
    # looking like a product called "All products".
    if kind == "many" and len(choices) > len(out):
        out.insert(0, f"{EVERY} ({len(choices)} in total)")
    return out


def _written(choice: dict) -> str:
    """"Proposal / Price Quote (Proposal_Price Quote) · 1,204"."""
    label, value = choice["label"], choice["value"]
    text = label if label.lower() == value.lower() else f"{label} ({value})"
    return _counted(text, choice.get("count"))


def _counted(option: str, n) -> str:
    """A known count is always shown, zero included — "Not Started · 0" tells
    the person the box is empty, where a bare option lets them pick it and get
    nothing back. An UNKNOWN count (None) stays bare rather than lying as 0."""
    return option if n is None else f"{option} · {n:,}"


def _parts(option: str) -> set:
    """Every way one option might be written: label, backend value, both."""
    bare = _bare(option)
    forms = {bare.lower()}
    inner = re.search(r"\(([^)]*)\)\s*$", bare)
    if inner:
        forms.add(inner.group(1).strip().lower())
        forms.add(bare[:inner.start()].strip().lower())
    return {f for f in forms if f}


def _match(value, options: list) -> str:
    """The option a default refers to, however loosely it was written.

    A default may arrive as the label, as the backend value, or as a prefix of
    either — the model wrote it before the tool rewrote the option to carry
    both — so every form of an option is compared, not just its final text.
    """
    text = _bare(str(value or "")).strip().lower()
    if not text:
        return ""
    for option in options:
        forms = _parts(option)
        if text in forms or any(f.startswith(text) or text.startswith(f)
                                for f in forms):
            return option
    return ""


def find(reports: list, report_id: str) -> dict:
    for report in reports or []:
        if report.get("id") == report_id:
            return report
    return {}


def answer_text(parameter: dict, answers: dict) -> str:
    """What the person chose, phrased for the planner.

    "All of them" is a decision NOT to filter, so it must reach the planner as
    that sentence and never as a value — `product IN ('All of them')` matches
    nothing and would empty the report without saying why.
    """
    chosen = answers.get(parameter["key"], parameter.get("default"))
    if is_every(chosen):
        return "every value — do not filter on this at all"
    text = (", ".join(str(c) for c in chosen)
            if isinstance(chosen, (list, tuple)) else str(chosen or ""))
    return _bare(text)


def seed(report: dict, answers: dict, role: str, person: str = "") -> bca.Conversation:
    """A conversation that already knows everything a clarification would ask.

    The report card collected every parameter in one go, so the ladder has
    nothing left to climb. The answers go in as user turns — the same shape a
    typed answer takes — which keeps one path through the planner instead of a
    second one that would drift from it.
    """
    question = report.get("question") or report.get("name") or ""
    convo = bca.Conversation(question=question)
    convo.report = dict(report)
    convo.role = roles.role_key(role)
    convo.person = person
    convo.add("user", f"{report.get('name', 'Report')}: {question}")

    for parameter in report.get("parameters") or []:
        text = answer_text(parameter, answers)
        if not text.strip():
            continue
        convo.add("user", f"{parameter['label'].rstrip('?')}: {text}")

    convo.add("user",
              "Every detail for this report has been given above. Do not ask "
              "anything further — summarise what you will produce.")
    return convo


def _bare(text: str) -> str:
    """Drop the record counts — they helped the user choose, and would
    otherwise reach the planner looking like part of the value.

    The backend value in brackets STAYS. "Proposal / Price Quote
    (Proposal_Price Quote)" tells the planner both what the user meant and
    what the query has to say, which is exactly what it needs.
    """
    text = re.sub(r"\s*·\s*\d[\d,]*\b", "", str(text or ""))
    return re.sub(r"\s*\(\d[\d,]*\)", "", text).strip()


def describe(report: dict, answers: dict) -> str:
    """One line for the activity log."""
    picked = []
    for parameter in report.get("parameters") or []:
        text = answer_text(parameter, answers)
        if text:
            picked.append(f"{parameter['key']}={text}")
    return f"{report.get('name', '?')} · " + (" · ".join(picked) or "no parameters")
