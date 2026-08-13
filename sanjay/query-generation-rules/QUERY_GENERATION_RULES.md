# Sangam CRM — Query Generation & Execution Rules (CANONICAL)
**v2.1 · 13 Aug 2026 · IST**

> **This is the single source of truth for how a business question becomes a safe, correct query and a real answer.** It supersedes all earlier scattered notes. Every rule here is either **grounded in the verified schema**, **discovered by testing the live API**, or **locked by the founder in session**. When a new rule is learned, append it (see `HOW_TO_EXTEND.md`) and bump the version.
>
> **The one distinction that matters:** some rules are *told to the model* (a hope — can drift) and some are *enforced in code* (a guarantee — cannot drift). Each rule below is tagged **[MODEL]** or **[CODE]**. Anything safety-critical must be **[CODE]**.

---

## STAGE 0 — The mental model
A business question becomes an answer in six stages. Never skip one.

```
Question → [1] Clarify (B-C-A) → [2] Ground on schema → [3] Construct SQL
        → [4] Verify (schema as judge) → [5] Execute (fan-out if grouped) → [6] Return
```

The verified schema is used **twice**: once as *input* (so the model has the facts) and again as *judge* (so the output is checked). Belief, then proof. That's why a wrong query fails loudly instead of returning a plausible wrong number.

---

## STAGE 1 — Clarify: the B-C-A ladder  **[MODEL, with [CODE] backstops]**
- **One question at a time.** Never stacked. **[MODEL]**
- **Cheapest rung first:**
  - **C (Floor)** — a missing/ambiguous required parameter (period, metric, scope). Direct, schema-driven.
  - **B (Smart Fork)** — a genuine choice between valid interpretations. Must be **neutral**: "By product, by person, or by timing?" — never "Which product is dragging revenue down?" (a leading fork smuggles a conclusion).
  - **A (Safety Net)** — free text, last resort; re-parse against schema.
  - Prefer C > B > A. **[MODEL]**
- **Never ask what the schema or the question already answers.** **[MODEL]**
- **Summarize before generating.** State exactly what will be produced; offer to add conditions. **[CODE backstop: premature generation is downgraded to a summary — the model cannot fire before the summary/confirm step.]**
- **Generate only after confirmation. Never assume a parameter silently.** **[CODE]**

### The 4-clarification cap — RULED (13 Aug 2026)
- **The cap is 4 questions. It has never auto-generated** — reaching it downgrades to `summarize`, and `/api/confirm` is still the only path that runs anything. The earlier note claiming otherwise was wrong. **[CODE]**
- **At the cap, name the gaps.** The summary must list every still-unanswered question under `unresolved` and set `needs_input`, so the user confirms *with the gaps in front of them*. Never state or imply an assumed answer. **[CODE]**
  Correct: `"unresolved": ["Which period?"], "needs_input": true`
  Not: `"summary": "Proceeding with the details gathered so far."` with empty `produces`/`filters`
  Enforced: `_police()` in `app/bca.py`; questions tracked on `Conversation.asked`.
- **Every summary states what it will produce** — including one downgraded from a premature `generate`, which derives `produces`/`filters` from the parts the model already sent rather than emitting `[]`. **[CODE]**
- **The rung must be `C`, `B`, or `A`.** Anything missing or invalid becomes `"?"` and is logged — never silently relabelled `C`, because the rung is rendered to the user as the chip above the question. **[CODE]**
- **One question at a time is now enforced, not just asked for.** A stacked clarify is cut to its first question and the drift is logged. *(Promoted [MODEL] → [CODE], 13 Aug 2026 — nothing had ever checked it.)* **[CODE]**

---

## STAGE 2 — Ground: what may be referenced at all  **[CODE]**
Everything here is checked against the verified schema index. Nothing outside it exists.

- Every **table, field, and WHERE value** must appear in the verified schema block. If something needed isn't there → ask at rung A. **Never guess a field name.**
- **Fields with zero records are withheld** from the index entirely, so they can't be reached for (e.g. `opportunities.city` is empty → not offered; use Account's city via pivot instead).
- **WHERE values must be the backend key, never the display label.** `hierarchy = '00'`, not `'Decision Maker'`. A label match returns zero rows *silently* — which looks like a real answer and is the worst kind of wrong.
- **Custom `_c` fields live on `<table>_cstm`**, joined `id_c = id` — not on the base table.
- **Cross-module foreign keys live on pivot tables** (`account_opportunity`, `contact_opportunity`, `opportunity_lead`, `account_account` self-ref), never as direct columns. Join through the pivot; `relation_config` is the authoritative pivot name.

### Verified field conventions (locked)
| Concept | Correct backend expression | Not |
|---|---|---|
| Decision maker | `contacts.hierarchy = '00'` | ~~`designation LIKE '%Decision Maker%'`~~ (free text, unreliable) |
| Owner contact | `designation LIKE '%Owner%'` | — |
| Closed by | `assigned_user_id` | ~~`created_by`~~ |
| Opp city | Account's `city` via `account_opportunity` | ~~`opportunities.city`~~ (0 records) |
| Event on opp | trace via `opportunity_lead` → `leads_cstm.event_name_c` | opps have no event field |
| Event attendees | `event_members` → `event_management` via **direct** `event_management_id` | not a pivot; city = `event_members_cstm.city_c` |

---

## STAGE 3 — Construct the SQL  **[CODE-enforced where marked]**
- **`COUNT(id)`, never `COUNT(*)`** — qualified to the driving table when joined (`COUNT(l.id)`). `COUNT(*)` also fails mechanically because `*` is blocked. **[CODE: auto-rewrite `COUNT(*)`→`COUNT(id)`, scope-aware.]**
- **No `*` anywhere.** Every column listed explicitly; every computed column aliased with **`AS`**. **[CODE]**
- **Aliases use `AS`** (`FROM leads AS l`). Bare alias (`FROM leads l`) parses but fails at runtime in Laravel 11. **[CODE]**
- **`deleted_at IS NULL`** is auto-applied to the **base table only** — write it **explicitly on every pivot/joined table**. **[CODE]**
- **Timestamps are UTC.** Convert "today / this month / last N days" to explicit UTC half-open ranges (`>= start AND < end`). **[MODEL, checked in review]**
- **Forbidden keywords** (blocked at the API by word-boundary match — never emit): `insert, update, delete, drop, truncate, alter, create, union, into, load_file, outfile, dumpfile, information_schema, sleep, pg_sleep, waitfor, delay, dbms_lock, sysdates, substring, benchmark, hex, grant, revoke`. **[CODE: strip/deny before firing.]**
  - → **Never use `UNION`** — multi-dimension "a/b/c" reports stay as **separate calls**, never merged.
  - → Avoid `substring`, `hex` — use `LEFT()`, `DATE_FORMAT()`, `COALESCE()`, `NULLIF()`, `CASE WHEN`.
- **Forbidden characters:** `--`, `/*`, `#`, `;`. No inline comments, no statement chaining. **[CODE]**
- **`SELECT` keyword allowed only in the `select` field** — blocked in `query` and `sort`. **[CODE]**

---

## STAGE 4 — The endpoint's physical limits  **[CODE — discovered by live testing]**
These were found by firing real queries at the CRM. Treat as hard constraints.

- **`select`** = bare column list *or* full `SELECT ... FROM ... [JOIN ...]`. Inline JOINs, aliases, aggregates, and select-list subqueries are documented as allowed. *(Claude Code's build currently restricts to one base table + `_cstm`; treat multi-join/subquery as "allowed by API, verify per case" — do not hard-code a false single-table limit without testing.)*
- **No `GROUP BY` parameter exists.** A bare `GROUP BY` errors (500). It **cannot** be smuggled into `query`: the soft-delete auto-filter appends `AND base.deleted_at IS NULL` **after** your WHERE content, so any trailing `GROUP BY`/`ORDER BY`/`LIMIT` lands mid-clause and produces invalid SQL. **All grouping = fan-out (Stage 5).** **[CODE: aggregate-without-group-by is a hard block.]**
- **No `HAVING`** (errors). **No `ORDER BY` inside `query`** (500) — use the `sort` + `order_by` params, which operate on aliases.
- **`query`** = WHERE clause **without** the `WHERE` keyword, and **nothing after the conditions**. When there are no conditions but a filter is still needed structurally, it's prefixed with `1=1`.
- **`limit`** 1–1000 (default 100); above 1000 rejected. **`offset`** ≥ 0.
- **An aggregate without grouping silently collapses** to one row — HTTP 200, wrong number. **The most dangerous failure**, so it's a hard block, not a warning. **[CODE]**
- **`meta.total_records` is only trustworthy on ungrouped queries.** For fan-out per-bucket counts it's correct (each call is ungrouped). Never read it from an attempted-grouped call. **[CODE]**

---

## STAGE 5 — Execute: grouping = fan-out  **[CODE]**
No GROUP BY, so grouping is emulated client-side. Route **everything** through one swappable function — `run_grouped_query(select, group_dimension, filters)` — so it becomes a single native GROUP BY call the day the backend adds support.

- **Known-enum dimension** (`lead_source`, `opportunity_type`, `status`, `hierarchy`): one filtered `COUNT(base.id)` per enum value (values from `dom_wise_count`); read `meta.total_records`; assemble in code.
- **Time buckets** (month/day/quarter): one count per bucket with a UTC date range; the caller knows each bucket's label — don't `DATE_FORMAT` in select.
- **Open-ended dimension** (city, free-text product, user names): pull the raw column paginated and aggregate in code, or discover distinct values first, then fan out.
- **Grouped `SUM`/`AVG`:** fire the filtered aggregate per bucket/enum, or aggregate pulled rows in code — counts alone won't give sums.
- **For a pure count, don't pull rows:** `limit: 1`, read `meta.total_records`.
- **Rate limit 60/min** → throttle to ~1/second; batch; cache. **[CODE]**

---

## STAGE 6 — Verify, then fire, then return
### Verification (schema as judge, before firing)  **[CODE]**
The generated SQL is checked against the same schema index. Failure classes:
`unknown-table · unknown-field · field-actually-on-cstm · field-actually-on-pivot · pivot-ambiguous · enum-unknown · enum-case-mismatch · field-empty · blocked-keyword · blocked-char · star-not-allowed · undocumented-function` — plus endpoint checks: `aggregate-without-group-by · trailing-clause-in-query · HAVING · inner-ORDER-BY · limit>1000`.
Findings go back to the model as a **repair prompt**. If it still won't verify, **the request fails honestly rather than firing bad SQL at the live CRM.**

### Execution & afterwards  **[CODE]**
- `401` → re-login. `429` → back off. `400` → table not found, re-verify. `422` → validation/blocked/`*`/missing select, fix don't retry blindly.
- **`500` leaks raw SQL — log server-side, never show the user.** Show a sanitized "query could not run."
- **User IDs → names resolved after rows return** — a cached lookup on the way out, not a join.
- **Result rows never go back to the model.** No customer data re-enters the prompt.
- **Return to the user:** the generated SQL (read-only), the result rows, and the record count. Nothing hidden.

---

## THE DISTINCTION THAT MATTERS — Told vs Enforced

| Told to the model (a *hope* — can drift) | Enforced in code (a *guarantee* — cannot drift) |
|---|---|
| Which B-C-A rung is *appropriate* | Step 4: premature generation downgraded to summarize |
| Keeping forks neutral | The cap names its gaps (`unresolved` + `needs_input`) |
| Not asking what the schema already answers | Every summary states what it will produce |
| Choosing the right field within the schema | The rung label is validated, never guessed as `C` |
| Using UTC | One question at a time *(promoted from [MODEL], 13 Aug 2026)* |
| Not leading the user | `COUNT(*)` → `COUNT(id)` rewrite, scope-aware |
| | Semicolon / blocked-keyword / blocked-char stripping |
| | Every field, table, enum value checked against the index |
| | Aggregate-without-GROUP-BY, HAVING, inner-ORDER-BY blocks |
| | `*` rejected; `limit > 1000` rejected |
| | Raw SQL errors never surfaced to the user |

Everything in the left column can drift (as seen with routing/field bugs). Everything in the right column cannot. **When a rule becomes safety-critical, move it left → right (make it [CODE]).**

---

## CHANGELOG
| Version | Date | What changed |
|---|---|---|
| v1.0 | (earlier) | Initial B-C-A + COUNT(id) + verification rules (Claude Code's first summary) |
| v2.1 | 13 Aug 2026 | Stage 1 hardened. Founder ruled the 4-clarification cap: never auto-assume — at the cap, list every unanswered question (`unresolved`) and set `needs_input`, so confirmation happens with the gaps visible. Closed pending decision #1. Corrected the OPEN POINT's false claim that the build auto-generates (it downgrades to `summarize`; `/api/confirm` was always the only path that runs anything). Three further [CODE] backstops added: every summary states what it produces (including a downgraded premature `generate`, which previously emitted empty `produces`/`filters`); the rung is validated to C/B/A instead of silently defaulting to `C`; one-question-at-a-time promoted [MODEL] → [CODE] after audit found nothing had ever checked it. |
| v2.0 | 11 Aug 2026 | Canonical rewrite. Reconciled against verified API doc V4 + metadata JSON. Fixed: decision-maker = `hierarchy='00'`; UNION forbidden (a/b/c stays separate calls); GROUP-BY-smuggle failure documented; `total_records` grouped-query caveat; corrected the "one table/no subqueries" over-restriction to "verify per case"; tagged every rule [MODEL]/[CODE]; flagged the 4-clarification-cap conflict as a pending founder decision. |

*End of canonical rules v2.0. To add a rule, follow `HOW_TO_EXTEND.md` and bump the version.*