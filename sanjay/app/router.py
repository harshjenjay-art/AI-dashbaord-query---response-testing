"""A typed question, sent to the report that already answers it.

Before this, typing "how many leads did Aditya convert last month" opened the
clarification ladder: which module, which status, which period, which rep —
four questions to reach a report the role screen was already offering. The
ladder is right when there is genuinely nothing to match against. It is wrong
when the answer is one of five cards sitting on the screen.

So a typed question is first matched against those five. A clear match becomes
that report, with whatever the person actually named — a rep, a product, a
month — applied on top as a filter. Nothing else is asked. Only a question that
matches nothing falls through to the ladder, which is kept exactly as it was.

The one clarifier this layer is allowed to ask is the period, and only when the
question has no time phrase in it and the report needs one. Everything else
takes the report's default and says so in the header.

Source: MD files/Sanjay_v3.29_Master_Prompt_for_Claude_Code_v1.2.md §4.
"""
from __future__ import annotations

import json
import logging

import periods
import report_definitions as rd

log = logging.getLogger("sanjay.router")

CLEAR = 0.75             # a match this confident is simply used
CLOSE = 0.40             # below this the question is not about these reports
SHOW_CARDS = 2           # when it is ambiguous, offer two — never three

ROUTER_SYSTEM = """\
Someone has typed a question. A short list of finished reports is available to
them. Decide which one already answers it, and pull out anything specific they
named so it can be applied as a filter.

You do not answer the question, and you do not write SQL.

# Rules
- Match on the SUBJECT of the question, not on shared words. "Leads Aditya
  converted" is about leads and one rep; a report about deals is not a match
  however many words it shares.
- `confidence` is honest. Above 0.75 means you would be comfortable if the
  person saw that report and nothing else. Below 0.40 means these reports are
  not about this question at all.
- A person's name in the question goes in `person`, spelled as they spelled it.
  Never ask which rep when a name is there.
- A time phrase in the question goes in `period`, mapped to one of the windows
  listed below, verbatim. "Last month" is last calendar month. Never ask about
  the period when a time phrase is there.
- Anything else specific — a product, a stage, a source, a lead status — goes
  in `filters`, using the BACKEND value from the process block. Never invent a
  value; if what they said is not in the list, leave it out and say so in
  `note`.
- `needs_period` is true only when the question has no time phrase AND the
  answer would change a lot depending on the window. A worklist of what is open
  right now does not need one.

# Reply — JSON only
{"match": "M_WIN_LOSS",
 "confidence": 0.86,
 "runner_up": "M_TEAM_PERF",
 "person": "",
 "period": "Last month (Jul 2026)",
 "needs_period": false,
 "filters": [{"field": "product_sub_category", "values": ["tallycloud"]}],
 "note": ""}"""


def cards_block(cards: list) -> str:
    lines = ["# The reports available to this person"]
    for card in cards:
        lines.append(f"- id: {card['id']}")
        lines.append(f"  name: {card['name']}")
        lines.append(f"  answers: {card['question']}")
        lines.append("  tables: " + " · ".join(m["label"]
                                               for m in card["metrics"]))
    lines += ["", "# The periods you may name",
              "Use one of these labels exactly:"]
    for label, _s, _e in periods.named():
        lines.append(f"  {label}")
    return "\n".join(lines)


async def route(question: str, cards: list, idx, llm,
                context_block: str = "") -> dict:
    """Where should this question go?

    Returns one of three shapes:
      {"action": "report", "card_id": ..., "period": ..., "person": ...,
       "filters": [...]}                        — build it, ask nothing
      {"action": "choose", "cards": [...]}      — two cards, let them pick
      {"action": "period", "card_id": ...,      — the one clarifier allowed
       "options": [...]}
      {"action": "custom"}                      — fall through to the ladder
    """
    if not cards:
        return {"action": "custom"}

    system = f"{ROUTER_SYSTEM}\n\n{cards_block(cards)}"
    if context_block:
        system = f"{system}\n\n{context_block}"
    try:
        reply = await llm.complete_json(
            system, [{"role": "user", "content": question}])
    except Exception as exc:                                  # noqa: BLE001
        log.warning("router could not classify %r: %s", question, exc)
        return {"action": "custom"}

    log.info("routed %r -> %s", question, json.dumps(reply)[:240])
    known = {c["id"] for c in cards}
    match = str(reply.get("match") or "")
    try:
        confidence = float(reply.get("confidence") or 0)
    except (TypeError, ValueError):
        confidence = 0.0

    if match not in known or confidence < CLOSE:
        return {"action": "custom", "note": str(reply.get("note") or "")}

    period = _real_period(reply.get("period"))
    if confidence < CLEAR:
        runner_up = str(reply.get("runner_up") or "")
        offered = [c for c in cards
                   if c["id"] in (match, runner_up)][:SHOW_CARDS]
        if len(offered) > 1:
            return {"action": "choose", "cards": offered,
                    "note": str(reply.get("note") or "")}

    if not period and reply.get("needs_period"):
        return {"action": "period", "card_id": match,
                "options": periods.defaults(),
                "note": str(reply.get("note") or "")}

    return {"action": "report", "card_id": match, "period": period,
            "person": str(reply.get("person") or "").strip(),
            "filters": _real_filters(reply.get("filters"), match, idx),
            "note": str(reply.get("note") or ""),
            "confidence": confidence}


def _real_period(label) -> str:
    """A period the tool actually knows, or "" — never the model's wording."""
    found = periods.window(label)
    if not found or periods.is_banned(found[0]):
        return ""
    return found[0]


def _real_filters(raw, card_id: str, idx) -> list:
    """Only filters whose field and values the CRM really has.

    A value the model invented would match nothing and the table would come
    back empty with no explanation, which reads exactly like "there is no
    business here". Dropping it is the honest failure.
    """
    report = rd.BY_ID.get(card_id)
    tables = ({m.base_table for m in report.metrics} if report
              else {"opportunities"})
    out = []
    for item in (raw or []):
        if not isinstance(item, dict):
            continue
        field_name = str(item.get("field") or "").strip()
        values = [str(v) for v in (item.get("values") or []) if str(v).strip()]
        if not field_name or not values:
            continue
        for table in sorted(tables):
            if not idx.get_field(table, field_name):
                continue
            keys = idx.enum_keys(table, field_name)
            if keys is not None:
                values = [v for v in values if v in keys]
            if values:
                out.append({"field": field_name, "values": values})
            break
    return out
