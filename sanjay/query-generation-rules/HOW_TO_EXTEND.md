# How to Extend the Query Generation Rules
**v1.0 · 11 Aug 2026 · IST**

> Every time a new rule is learned — a new API limit discovered, a new field convention confirmed, a new failure fixed — it goes **into the canonical file**, not into a person's memory or a one-off chat. This document is the procedure. Follow it exactly so the ruleset never drifts and never loses a hard-won lesson.

---

## The rule of rules
**A lesson learned once must never be paid for twice.** If a query failed and we fixed it, the fix becomes a permanent rule here. The next query of that shape must not hit the same error.

---

## When to add a rule
Add a rule whenever ANY of these happen:
1. **A query errors at the API** and the cause is a general pattern (not a one-off typo). → Add the constraint that prevents that error class.
2. **A field/table/pivot/enum convention is confirmed** against the metadata or live API. → Add it to Stage 2's verified conventions table.
3. **A new API limit is discovered by testing** (a new max, a new blocked thing, a new silent-wrong behavior). → Add to Stage 4.
4. **The founder locks a decision** (behavioral or scope). → Add it, tagged, and remove it from "Pending decisions" below if it was there.
5. **A rule that was [MODEL] proves unreliable** (the model drifted). → Promote it to [CODE] and note the promotion.

---

## How to add a rule (the procedure)
1. **Locate the right stage** (1 Clarify · 2 Ground · 3 Construct · 4 Endpoint limits · 5 Execute · 6 Verify/Return). One rule, one home — don't scatter it.
2. **Write it in one line**, imperative, with the *why* if the why isn't obvious. Include the concrete correct/incorrect form where it helps (like the conventions table).
3. **Tag it [MODEL] or [CODE].**
   - **[MODEL]** = the model is told to do it. Cheap, flexible, but *can drift*. Fine for judgment calls (which rung, phrasing, field choice).
   - **[CODE]** = enforced by the pipeline in code. A *guarantee*. Required for anything where a silent wrong answer is possible (blocked chars, aggregate-without-group-by, enum-key checks, `*` rejection).
   - **If a wrong answer could look like a right answer, it MUST be [CODE].**
4. **If [CODE], note where it's enforced** (verification class, a rewrite, a strip, an endpoint pre-check).
5. **Update the "Told vs Enforced" table** if the tag is [CODE].
6. **Bump the version** in `QUERY_GENERATION_RULES.md` and add a **changelog row**: version · date · what changed.
7. **If the rule closes a Pending decision**, delete it from the list below.

---

## Version bumping
- **Minor lesson** (one field convention, one new blocked thing): patch — v2.0 → v2.1.
- **Several rules or a structural change**: minor — v2.1 → v3.0.
- Always date-stamp (IST) and write the changelog row. Never edit silently.

---

## The template (copy this)
```
### [Stage N] — <short rule name>   [MODEL|CODE]
<one-line imperative rule>. <why, if not obvious.>
Correct: <example>   Not: <counter-example>
Enforced: <verification-class / rewrite / strip / endpoint-check>   (only if [CODE])
Learned: <date> — <the failure or confirmation that produced it>
```

---

## Worked example (how the GROUP BY rule was added)
```
### [Stage 4] — No GROUP BY, cannot be smuggled   [CODE]
The API has no GROUP BY param; smuggling it into `query` breaks because the
soft-delete auto-filter appends AND base.deleted_at IS NULL after the WHERE
content, landing GROUP BY mid-clause → invalid SQL. All grouping = fan-out.
Correct: run_grouped_query(...) fans out per bucket/enum.
Not: "query": "... GROUP BY lead_month"
Enforced: aggregate-without-group-by hard block in verification.
Learned: 11 Aug 2026 — Q7 month-on-month returned "SQL rejected by database".
```

---

## RULED — closed decisions (kept for the record)
- **The 4-clarification cap** — ruled 13 Aug 2026. At the cap: summarize what is known **and name every unanswered question** (`unresolved` + `needs_input`); never auto-assume. Also corrected the premise — the build never auto-generated; it downgrades to `summarize`. Now Stage 1, tagged [CODE]. See rules v2.1.

## PENDING DECISIONS (unresolved — do not silently pick one)
These are open conflicts awaiting the founder's ruling. Until ruled, use the **safe default** noted.

1. **Multi-table joins / subqueries.** The API doc says inline JOINs and select-list subqueries are allowed; Claude Code's build currently restricts to one base table + `_cstm`.
   - **Safe default until ruled:** treat multi-join/subquery as "allowed by API, verify per case with a live test" — don't hard-code a single-table-only limit, and don't assume complex joins work until tested.
   - **Founder/testing to decide:** confirm by firing a real 2-table join + a real select-subquery against UAT, then lock the true limit here.

---

## Where this lives
```
query-generation-rules/
├── QUERY_GENERATION_RULES.md   ← the canonical ruleset (the source of truth)
├── HOW_TO_EXTEND.md            ← this file (the procedure)
└── RULE_LOG.md                 ← running log of every rule added, newest first
```
Keep all three together. The canonical file is what the model and the pipeline read; this file is how it grows; the log is the audit trail.

*End of HOW_TO_EXTEND v1.0.*