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

## Worked example (the GROUP BY rule — and why it was rewritten)

The v2.0 entry read: *"No GROUP BY, cannot be smuggled — the soft-delete auto-filter appends `AND base.deleted_at IS NULL` **after** the WHERE content, landing GROUP BY mid-clause. All grouping = fan-out."*

**It was wrong**, and it is worth knowing why: the rule was inferred from one failure (Q7 returned "SQL rejected by database") rather than from the SQL the server actually built. A later 500 leaked that SQL — `where leads.deleted_at is null and 1=1 GROUP BY ...` — showing the filter is **prepended**. The real cause of Q7 was a *trailing `ORDER BY`*, not the GROUP BY. One wrong inference cost a fan-out architecture: N calls where one would do.

The replacement, written from tested behaviour:
```
### [Stage 4] — GROUP BY goes at the end of `query`   [CODE]
The soft-delete filter is PREPENDED, so your query text ends the WHERE clause
— exactly where GROUP BY belongs. Something must precede it (bare GROUP BY
500s; use 1=1) and nothing may follow it (trailing ORDER BY/LIMIT fail).
Correct: "query": "1=1 GROUP BY leads.lead_source", sort via the `sort` param
Not: "query": "GROUP BY leads.lead_source ORDER BY n DESC"
Enforced: aggregate-without-group-by block; trailing-clause check.
Learned: 13 Aug 2026 — 42 groups summed to 153,224, matching the ungrouped
total exactly. Supersedes the v2.0 rule, which was inferred, not tested.
```

**The lesson about lessons: infer the rule from the SQL the server built, not from the fact that a query failed.** A failure tells you *that* something is wrong, never *what*.

---

## RULED — closed decisions (kept for the record)
- **Multi-table joins / subqueries** — settled by live test 13 Aug 2026, not by ruling. **JOINs work** (`FROM a JOIN b ON b.id = a.real_column`), provided the ON column is main-homed, not a pivot field. **Subqueries are impossible** — they need the `SELECT` keyword, which the API blocks in every parameter. Doc V4 was wrong about subqueries. Now Stage 4. See rules v3.0.
- **The 4-clarification cap** — ruled 13 Aug 2026. At the cap: summarize what is known **and name every unanswered question** (`unresolved` + `needs_input`); never auto-assume. Also corrected the premise — the build never auto-generated; it downgrades to `summarize`. Now Stage 1, tagged [CODE]. See rules v2.1.

## PENDING DECISIONS (unresolved — do not silently pick one)
These are open conflicts awaiting the founder's ruling. Until ruled, use the **safe default** noted.

*(None open. Both prior entries were settled on 13 Aug 2026 — see RULED above.)*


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