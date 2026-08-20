"""How selling actually works here, read off the live schema.

A report is only as good as the process behind it. "Which stages count as
open?" cannot be answered by a model that has not been told the pipeline runs
Qualification Done → Demo → Proposal → Negotiation → Closed, that a quotation is
optional and never a stage, or that `Won_Discontinued` is a deal that was won
and later refunded rather than a deal that was lost.

None of that is hardcoded here. The VALUES come from the measured enum counts in
the schema index, so the block moves when the CRM does; only the sentences
explaining what a lifecycle MEANS are written down, because no count can say
that `Discontinued` means a contract ended mid-term.

Used by the view proposer, so every parameter it offers is drawn from the real
process rather than from a guess about it.
"""
from __future__ import annotations

import logging

import bca

log = logging.getLogger("sanjay.process")

MAX_VALUES = 12          # per field, before the tail is summarised

# (title, modules, field hint, what this lifecycle MEANS)
STEPS = (
    ("The lead lifecycle", ["Lead"], "lead status",
     "A lead arrives New, is Assigned to someone, goes In Process, and ends "
     "Converted, Dead or Recycled. Recycled means it came back around for "
     "another try — it is not dead, and it is not converted."),
    ("Where leads come from", ["Lead"], "lead source", ""),
    ("The deal pipeline", ["Opportunity"], "opportunity sales stage",
     "Qualification Done → Demo Done → Proposal/Price Quote → Negotiation "
     "Review → Closed Won or Closed Lost. On Hold sits outside the flow. "
     "Won Discontinued is a deal that WAS WON and later refunded, not a loss. "
     "A quotation is optional and is never a stage."),
    ("Kinds of deal", ["Opportunity"], "opportunity type",
     "Money splits three ways and the answer changes completely depending on "
     "which are counted."),
    ("Why deals are lost", ["Opportunity"], "opportunity lost reason", ""),
    ("Products sold", ["Opportunity"], "opportunity product category", ""),
    ("The contract lifecycle", ["Contract"], "contract status",
     "Active is live, InActive has run its term out, Discontinued ended "
     "MID-TERM — that one is churn — and waived_off was written off."),
    ("Customer industry", ["Account"], "account industry", ""),
)


def block(idx) -> str:
    """The prompt section: every step of the process, with its real values."""
    out = ["# How selling actually works here — real values, with record counts",
           "Use these when you decide what to ask. A choice that would change a",
           "number must be asked for, never assumed."]

    for title, modules, hint, meaning in STEPS:
        choices = bca.enum_choices(modules, idx, hint)
        if not choices:
            log.info("process block: no field resolved for %r", hint)
            continue
        fields = bca.best_enum_fields(modules, idx, hint)
        where = ", ".join(f"{m.table}.{f.back_name}" for m, f in fields)

        out.append(f"\n## {title}  ({where})")
        if meaning:
            out.append(meaning)
        for choice in choices[:MAX_VALUES]:
            tag = (f"  [backend value: {choice['value']}]"
                   if choice["label"] != choice["value"] else "")
            out.append(f"  - {choice['label']}{tag}: {choice['count']:,}")
        if len(choices) > MAX_VALUES:
            out.append(f"  - … and {len(choices) - MAX_VALUES} more values. "
                       f"When a field has this many, offer the few that matter "
                       f"and let the person choose all of them instead of "
                       f"listing every one.")
    return "\n".join(out)
