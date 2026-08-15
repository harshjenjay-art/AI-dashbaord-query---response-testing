# Sangam CRM — Query Generation & Execution Rules (CANONICAL)
**v3.12 · 14 Aug 2026 · IST**

> **This is the single source of truth for how a business question becomes a safe, correct query and a real answer.** It supersedes all earlier scattered notes. Every rule here is either **grounded in the verified schema**, **discovered by testing the live API**, or **locked by the founder in session**. When a new rule is learned, append it (see `HOW_TO_EXTEND.md`) and bump the version.
>
> **The one distinction that matters:** some rules are *told to the model* (a hope — can drift) and some are *enforced in code* (a guarantee — cannot drift). Each rule below is tagged **[MODEL]** or **[CODE]**. Anything safety-critical must be **[CODE]**.

---

## STAGE 0 — The mental model
A business question becomes an answer in six stages. Never skip one.

```
Question → [1] Clarify (B-C-A) → [2] Ground on schema → [3] Construct SQL
        → [4] Endpoint limits → [5] Execute → [6] Verify (schema as judge), fire, Return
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
- **Modules are re-routed as the conversation learns.** The router sees the opening question first, but an answer often names a record type the question never did — "total leads, converted leads" answering "sales person wise performance". Routing once left that module's schema out for the whole session, and the model then asked the *user* for table and field names. Re-route on the accumulated answers; rebuild the schema block when something new appears. **[CODE: `widen_modules()`, once per new record type, max 4 modules.]**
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
- **No `*` anywhere — including multiplication.** The API's wildcard guard is a plain `*`-character scan of `rest_data.select`, so `COUNT(x) * 100` is rejected with the *same* "cannot contain wildcard (\*)" 422 as `SELECT *`. **Multiply by dividing by the reciprocal:** a percentage is `ROUND(COUNT(a.id) / 0.01 / COUNT(b.id), 2)`. Every column listed explicitly; every computed column aliased with **`AS`**. **[CODE: `x * <literal>` auto-rewritten to `x / <1/literal>` when the reciprocal is exact; anything left — `qty * rate`, `* 0.18`, `* 3` — is an ERROR into the repair loop, because no exact star-free form exists.]**
- **One question may need SEVERAL queries.** When the metrics live on different record types, joining them distorts the counts — one lead can have many opportunities and most opportunities have no lead, so a join both multiplies the lead rows and drops opportunities. Reply with a `queries` array; every plan is verified before any is fired, each runs as its own call and renders as its own labelled table. **Never split one base table across queries** — metrics on the same table are extra columns (`SUM(CASE WHEN ...)`), not extra tables. Max 4. *This is arithmetic, not an endpoint limit: the endpoint joins fine.* **[CODE: `plans_from_reply()`; a failed query reports in its own block instead of cancelling the rest.]**
- **Aliases use `AS`** (`FROM leads AS l`). Bare alias (`FROM leads l`) parses but fails at runtime in Laravel 11. **[CODE]**
- **`deleted_at IS NULL`** is auto-applied to the **base table only** — write it **explicitly on every pivot/joined table**. **[CODE]**
- **Timestamps are UTC.** Convert "today / this month / last N days" to explicit UTC half-open ranges (`>= start AND < end`). **[MODEL, checked in review]**
- **Forbidden keywords** (blocked at the API by word-boundary match — never emit): `insert, update, delete, drop, truncate, alter, create, union, into, load_file, outfile, dumpfile, information_schema, sleep, pg_sleep, waitfor, delay, dbms_lock, sysdates, substring, benchmark, hex, grant, revoke`. **[CODE: strip/deny before firing.]**
  - → **Never use `UNION`** — multi-dimension "a/b/c" reports stay as **separate calls**, never merged.
  - → Avoid `substring`, `hex` — use `LEFT()`, `DATE_FORMAT()`, `COALESCE()`, `NULLIF()`, `CASE WHEN`.
- **Forbidden characters:** `--`, `/*`, `#`, `;`. No inline comments, no statement chaining. **[CODE]**

- **The `SELECT` keyword is forbidden in EVERY parameter** — `select`, `query` and `sort` alike (422 `forbidden keyword: 'select'`). Supply a bare column list; add `FROM ... JOIN ...` after it if you need a join. *(Corrected 13 Aug 2026 — v2.0 said it was allowed inside `select`. It is not.)* **[CODE]**

### [Stage 3] — `NOW()` timezone caveat   [MODEL]
`NOW()` and `INTERVAL` are supported by the API (verified 13 Aug 2026 — `leads.created_at >= NOW() - INTERVAL 30 DAY` returned 200 / 2,319 rows). `NOW()` returns **MySQL server-local time, not necessarily UTC**. For ported queries that already use `NOW()`, keep them — the CRM's own data was written in server-local time, so the comparison is self-consistent. For Sanjay-generated queries, prefer explicit UTC ranges when precision at day boundaries matters; `NOW()` is fine for "last N days/months" approximations where a few hours of drift do not change the business answer.
Learned: 13 Aug 2026 — F2 live test passed; caveat raised in review.

---

## STAGE 4 — The endpoint's physical limits  **[CODE — discovered by live testing]**
These were found by firing real queries at the CRM. Treat as hard constraints.

> **Everything in this stage was re-tested end-to-end on 13 Aug 2026 against `enjayworld.njcrm.in`.** Two rules were wrong and are corrected below; the evidence is in `RULE_LOG.md`. Do not restore the old wording without new tests.

### [Stage 4] — `SELECT` blocked everywhere, including the `select` field   [CODE]
API doc V4 is **wrong**: it claims `SELECT` is allowed in `select` and shows full `SELECT ... FROM ... JOIN` examples. Disproven twice — 422, `"The query contains the forbidden keyword: 'select'."` The true shape is:
`bare_column_list [FROM table [AS alias] [JOIN table [AS alias] ON ...]]`
**`FROM` and `JOIN` are NOT blocked — inline joins work.** Only the leading `SELECT` is refused.
Correct: `"leads.id, users.name FROM leads AS l JOIN users AS u ON u.id = l.assigned_user_id"`
Not: `"SELECT leads.id, users.name FROM leads AS l JOIN users AS u ON ..."`
Enforced: blocked-keyword check rejects `select` before firing.
Learned: 13 Aug 2026 — D3 re-test; control query with a bare column list returned 200 on the same `query`/`limit`.

### [Stage 4] — `meta.total_records` on a grouped query   [CODE]
On a **grouped** call `meta.total_records` returns the **count of the largest group**, not the total row count (the 42-group lead_source call reported 88,957 — the Web Site bucket). For accurate counts on grouped results, use the length of the returned `data[]` array, paginating if needed. Trustworthy only on ungrouped calls.
Learned: 13 Aug 2026 — observed across every grouped probe.

- **`select`** = a bare column list, optionally followed by `FROM ... [JOIN ...]`. **The `SELECT` keyword itself is forbidden** in `select`, `query` and `sort` — 422 `"The query contains the forbidden keyword: 'select'."` **[CODE]**
  - Omit `FROM` and the API infers the table from the column prefix (`leads.x` → `FROM leads`).
- **Multi-table JOINs work.** Verified: `leads.id, users.name FROM leads JOIN users ON users.id = leads.assigned_user_id` returns rows, and the same join with `COUNT(leads.id)` + `GROUP BY users.name` returns grouped rows. **The ON column must be a real main-table column** — joining on a **pivot-homed** field fails (`opportunities.account_id` → `Unknown column ... in 'on clause'`), because a pivot relationship is not a column. Check `home` in the schema index before writing an ON.
  > **The build still refuses joins, on purpose.** `_endpoint_errors()` keeps its `join-not-supported` block and `PLANNER_SYSTEM` still says one table only. That is now *known to be conservative rather than true* — but `sql_verify` can only validate fields against **one** module today, so lifting the block before teaching the verifier would trade a false "no" for a possible silent wrong answer, which Stage 2 exists to prevent. **Sequence: teach the verifier multi-table validation → then lift the block → then promote this rule to [CODE].** Until then it stays **[MODEL]** and unused.
- **Subqueries are impossible**, in `select` or `query` — they require the `SELECT` keyword, which is blocked. Doc V4's claim that select-list subqueries are allowed is **wrong**. **[CODE]**
- **`GROUP BY` CAN be appended to `query`, and this is the supported way to group.** ~~It cannot be smuggled~~ — that rule was based on a wrong premise. The soft-delete auto-filter is **PREPENDED**, not appended. The leaked SQL proves it:
  `select ... from leads where leads.deleted_at is null and 1=1 GROUP BY leads.lead_source`
  Your `query` text lands at the *end* of the WHERE clause, which is exactly where `GROUP BY` belongs. **[CODE]**
  - **Something must precede it.** A bare `GROUP BY ...` is a 500 syntax error — prefix `1=1` when there are no real conditions.
  - **Nothing may follow it.** A trailing `ORDER BY` fails (`Unknown column 'n' in 'order clause'` — the endpoint runs a `count(*) as aggregate` pagination query in which your alias does not exist) and a trailing `LIMIT` is a syntax error. Use the `sort` / `order_by` / `limit` **parameters**, which do work on aliases.
  - **Correctness proven:** 42 `lead_source` groups summing to **153,224** — exactly the ungrouped `COUNT(leads.id)`. Nothing is dropped or double-counted.
- **No `HAVING`** (errors). **No `ORDER BY` inside `query`** (500) — use the `sort` + `order_by` params, which operate on aliases.
- **`query`** = WHERE clause **without** the `WHERE` keyword, and **nothing after the conditions**. When there are no conditions but a filter is still needed structurally, it's prefixed with `1=1`.
- **`limit`** 1–1000 (default 100); above 1000 rejected. **`offset`** ≥ 0.
- **An aggregate without grouping silently collapses** to one row — HTTP 200, wrong number. **The most dangerous failure**, so it's a hard block, not a warning. **[CODE]**
- **`meta.total_records` is only trustworthy on ungrouped queries.** For fan-out per-bucket counts it's correct (each call is ungrouped). Never read it from an attempted-grouped call. **[CODE]**

---

## STAGE 5 — Execute  **[CODE]**

> **CORRECTED 13 Aug 2026 — fan-out is no longer the default.** v2.0 mandated client-side fan-out because it believed `GROUP BY` was impossible. It is not (Stage 4). **One native grouped call is the default**: it is one request instead of N, atomically consistent, and proven exact (42 groups → 153,224, matching the ungrouped total). Fan-out survives only as a fallback for the cases below.

- **Default: one call.** Put `GROUP BY <col>` at the end of `query`, prefixed by `1=1` if there are no conditions, and sort with the `sort` / `order_by` parameters. **[CODE]**
- **`meta.total_records` is the LARGEST GROUP on a grouped call, not the number of groups** — the 42-group call reported 88,957, which is the Web Site bucket. Use the row count. **[CODE]**
- **Fan-out remains correct for:** an open-ended dimension where you need buckets the SQL cannot express (custom date bands, derived categories), or a result set that would exceed `limit` 1000 groups.
- **For a pure count, don't pull rows:** `limit: 1`, read `meta.total_records` (ungrouped, so it is trustworthy).

### If you do fan out (fallback only)

- **Known-enum dimension** (`lead_source`, `opportunity_type`, `status`, `hierarchy`): one filtered `COUNT(base.id)` per enum value (values from `dom_wise_count`); read `meta.total_records`; assemble in code.
- **Time buckets** (month/day/quarter): one count per bucket with a UTC date range; the caller knows each bucket's label — don't `DATE_FORMAT` in select.
- **Open-ended dimension** (city, free-text product, user names): pull the raw column paginated and aggregate in code, or discover distinct values first, then fan out.
- **Grouped `SUM`/`AVG`:** fire the filtered aggregate per bucket/enum, or aggregate pulled rows in code — counts alone won't give sums.

**Rate limit 60/min** → throttle to ~1/second; batch; cache. Applies to every call, fanned out or not. **[CODE]**

---

## STAGE 6 — Verify, then fire, then return
### Verification (schema as judge, before firing)  **[CODE]**
The generated SQL is checked against the same schema index. Failure classes:
`unknown-table · unknown-field · field-actually-on-cstm · field-actually-on-pivot · pivot-ambiguous · enum-unknown · enum-case-mismatch · field-empty · blocked-keyword · blocked-char · star-not-allowed · undocumented-function` — plus endpoint checks: `aggregate-without-group-by · trailing-clause-in-query · HAVING · inner-ORDER-BY · limit>1000`.
Findings go back to the model as a **repair prompt**. If it still won't verify, **the request fails honestly rather than firing bad SQL at the live CRM.**

### Execution & afterwards  **[CODE]**
- `401` → re-login. `429` → back off. `400` → table not found, re-verify. `422` → validation/blocked/`*`/missing select, fix don't retry blindly.
- **`500` leaks raw SQL — log server-side, never show the user.** Show a sanitized "query could not run." **[CODE]**
- **Every failure writes a record to `logs/errors.jsonl`.** The sanitised message is what the browser gets; the log keeps the question, the generated SQL, the exact `rest_data` sent, the upstream response verbatim, and the traceback — so the cause is diagnosable after the fact instead of scrolling past in a console. The user is given a short ref (`logged as 121251`) to quote. Credentials are redacted at any nesting depth; the file self-trims. Read it with `python3 app/errlog.py [n]`. **[CODE: `app/errlog.py`, wired into the CRM, generation, planner, unhandled, LLM-transport and login paths.]**
- **User IDs → names resolved after rows return** — a cached lookup on the way out, not a join. **[CODE]**
- **A user column holds an id, and the id is internal. Names go in, names come out; the id never surfaces.** `assigned_user_id`, `created_by`, `modified_user_id` and every `*_user_id` are foreign keys into the `users` table. Two directions, both handled, neither exposed:
  - **Name → id, on the way in.** When the question names a person, the planner is given that person's real id from the cached `users` map before it writes SQL, and filters `assigned_user_id = '<id>'`. It must **never** compare a user column to a name, a username or an **email address** — those columns hold the id and nothing else, and an email is rejected outright by the API's unauthorized-characters guard (422). It must never ask the user for an id: either the name resolved, or it says the name matched nobody. Several matches → ask which person, **listing names, never ids**. *(Founder ruling, 14 Aug 2026.)* **[CODE: `resolve.UserNames.find()`, injected per turn in `bca.Planner._name_facts()`]**
  - **Id → name, on the way out.** A `*_user_id` column is REPLACED by the person's name (`assigned_user_id` → `assigned_user_name`), not shown beside it. A 36-character UUID means nothing to the reader and crowds out the numbers. A column the alias hid from that rule is caught by a second pass that tests the **values** against the user map, so an id cannot reach the browser through a rename. The id stays in the raw server-side result if anything needs to trace a row back. *(Founder ruling, 13 Aug 2026 — earlier build kept both columns; extended 14 Aug 2026 with the value-level backstop.)* **[CODE: `resolve.annotate()` + `resolve.strip_user_ids()`]**
- **Results sharing a group key come back as ONE table.** A question answered by several queries — "user wise", "source wise" — is merged into one row per key, carrying every query's columns, so the user reads one table instead of lining two up by eye. The merge is a post-query outer join in `app/combine.py`, **never SQL**: joining leads to opportunities in the database multiplies the lead rows and drops opportunities with no lead, which is why the query fanned out at all. Same principle as user-name resolution — assemble after the rows are home, where it cannot distort a count. A key present in one query and missing from another is left **blank, not zero**: for a count the two usually agree, for a percentage they do not, and a fabricated 0% reads as bad performance rather than no deals. Merging is refused — not guessed — when the keys differ, any query failed, or there is only one result. The key is read through the select's **`AS` aliases** (`GROUP BY accounts.name` + `accounts.name AS account_name` -> the rows carry `account_name`), it **merges on the id but shows the name** (two accounts can share a name, so the id must be the key; a UUID column beside the numbers is noise), and a query that **filled its row limit** marks the merge partial — a blank cell there may mean "outside that query's top N" rather than "no record", and the UI says so above the table. **[CODE: `combine.combine()`; per-query tables still shown beneath as the workings.]**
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
| v3.7 | 13 Aug 2026 | Two live failures fixed. **`GROUP BY` cannot use a select alias** — the endpoint's `count(*) as aggregate` pagination query drops the select list, so the alias is an unknown column there (500) even though the SQL is valid MySQL. `query_param()` now expands aliases to their expressions before firing; `sort` is unaffected, it does resolve aliases. **And the join was never being sent**: the confirm route passed `plan.select` while logging `select_param()`, so the API got bare columns, inferred the base table from the first column prefix and dropped the FROM/JOIN. A diagnostic must read the same field the wire does — this one pointed away from the bug for four rounds. |
| v3.8 | 13 Aug 2026 | The wildcard guard eats multiplication too. `COUNT(x) * 100` returns the same "select clause cannot contain wildcard (*)" 422 as `SELECT *` — the check is a plain character scan. Percentages are now written by dividing by the reciprocal (`/ 0.01`), rewritten mechanically in `sanitize()` when the reciprocal is exact and raised as an ERROR when it is not (`* 0.18`, `* 3`, `qty * rate`) rather than silently approximated. The verifier's `star-not-allowed` check previously matched only `SELECT *`/`COUNT(*)`, so arithmetic `*` reached the live API. |
| v3.9 | 13 Aug 2026 | Two failures from one session. **Module routing ran only on the opening question**, so an answer that first named leads never widened the schema block — the model then asked the user to hand-supply the leads table and field names. Routing now re-runs on the accumulated answers. **And a question that needs several queries now runs all of them**: `generate` may return a `queries` array, each verified before any fires and each rendered as its own labelled table. Previously the model planned two, `/api/confirm` ran the first, and half the answer vanished silently. |
| v3.10 | 13 Aug 2026 | A fan-out on one key now returns **one table**. Queries that share a group key are stitched into a single row-per-key result after they run (`app/combine.py`) — an outer join in Python, never in SQL, because the SQL join is exactly what would distort the counts. Blank cells mean "no matching record in that query", never zero. Refused rather than guessed when keys differ or a query failed. The planner is told to group a "user wise"/"source wise" fan-out on the same key so it merges, and to promise one table in the summary. |
| v3.11 | 13 Aug 2026 | Merge-key fixes found by "customer wise". The key is now resolved through the select's `AS` aliases — two queries both grouped on the account failed to merge because the key was sought as `name` while the rows carried `account_name`. The merge keys on the id but displays the name, and a query that filled its row limit now marks the merged table partial, because on a grouped query a filled page is the only signal that groups were cut off. |
| v3.6 | 13 Aug 2026 | **Parallel pivots are decided by measurement, never by a stored mapping.** A hardcoded "use account_opportunity" is a fact about today's schema and rots the moment a relationship is added in the CRM. `app/trial.py` runs the user's OWN question against each candidate, compares each answer to a no-join baseline, and recommends the pivot accounting for most of the real total. Live: `account_opportunity_1` 99.1% vs `account_opportunity` 98.4% — the measurement picks the opposite of the obvious guess. Also: the schema block now shows a 6-month count beside each field, so a question answerable by two similar fields prefers the one still in use. |
| v3.5 | 13 Aug 2026 | **Corrects a wrong claim in v3.4.** "Of parallel numbered pivots the UNNUMBERED one is live" is FALSE — it came from probing every candidate with the same FK name, so the numbered ones failed for the wrong reason. Probed properly with each pivot's own FKs: `account_opportunity` 50,915 links AND `account_opportunity_1` 50,140 — both real, and they answer the same question differently (top state Maharashtra vs Gujarat). `pivot_probe.py` now measures every ambiguous pivot and the schema block carries the counts, so the planner offers a rung-B fork with real numbers instead of an unanswerable "which pivot?". Never auto-pick a parallel pivot. |
| v3.4 | 13 Aug 2026 | Multi-join lifted. The API accepts any number of joins — three verified, including a pivot hop; the one-join cap was ours, written when only one join had been tested. Cross-module fields now go through the pivot in two hops (`opportunities -> account_opportunity -> accounts`), which is what "state wise sales" needs since `opportunities.state` has 0 records. Two [CODE] guards added: the ON-column pivot check now runs on EVERY join, and a pivot joined without `deleted_at IS NULL` is an error (it silently counts deleted links, inflating aggregates). Parallel numbered pivots: the UNNUMBERED one is the populated one — `account_opportunity` has 50,915 rows, `_1`/`_2`/`_3` do not even carry the same FK columns. |
| v3.3 | 13 Aug 2026 | Stage 6: every failure is written to `logs/errors.jsonl` with the raw upstream response, the payload sent and the traceback — the detail that is deliberately withheld from the browser is now recoverable. |
| v3.2 | 13 Aug 2026 | Stage 6: raw ids never reach the result table — a user-id column is replaced by the name, not shown alongside it (founder ruling). |
| v3.1 | 13 Aug 2026 | Rulings executed. `NOW()`/`INTERVAL` confirmed live and added to supported functions, with a server-local-time caveat (Stage 3). `SELECT`-blocked-everywhere pinned as its own Stage 4 rule after a controlled re-test — and the corollary recorded: `FROM`/`JOIN` are **not** blocked, so inline joins survive. `meta.total_records` grouped-call caveat promoted to its own rule. Verifier gaps closed: a field qualified to a table absent from FROM is now `unknown-table` (was silently passed); bare table aliases are now rejected (`AS` rule was tagged [CODE] while nothing enforced it); `event_members.event_management_id` reclassified as a direct FK, clearing a false positive on Sales query S2. Both legacy handoffs marked SUPERSEDED. |
| v3.0 | 13 Aug 2026 | **Stage 4 + 5 corrected by live test.** GROUP BY *can* be appended to `query` — the v2.0 premise was backwards: the soft-delete filter is PREPENDED (`where deleted_at is null and <your query>`), so a trailing GROUP BY lands where it belongs. Proven exact: 42 groups summing to 153,224, matching the ungrouped total. Stage 5's fan-out mandate therefore **reversed** — one native grouped call is the default, fan-out is a fallback. Pending decision #2 settled: multi-table JOINs work (ON column must be main-homed, not a pivot); subqueries are impossible (`SELECT` blocked in every parameter) — doc V4 was wrong. Also pinned: bare GROUP BY 500s (prefix `1=1`); trailing ORDER BY/LIMIT inside `query` fail (use the parameters). |
| v2.1 | 13 Aug 2026 | Stage 1 hardened. Founder ruled the 4-clarification cap: never auto-assume — at the cap, list every unanswered question (`unresolved`) and set `needs_input`, so confirmation happens with the gaps visible. Closed pending decision #1. Corrected the OPEN POINT's false claim that the build auto-generates (it downgrades to `summarize`; `/api/confirm` was always the only path that runs anything). Three further [CODE] backstops added: every summary states what it produces (including a downgraded premature `generate`, which previously emitted empty `produces`/`filters`); the rung is validated to C/B/A instead of silently defaulting to `C`; one-question-at-a-time promoted [MODEL] → [CODE] after audit found nothing had ever checked it. |
| v2.0 | 11 Aug 2026 | Canonical rewrite. Reconciled against verified API doc V4 + metadata JSON. Fixed: decision-maker = `hierarchy='00'`; UNION forbidden (a/b/c stays separate calls); GROUP-BY-smuggle failure documented; `total_records` grouped-query caveat; corrected the "one table/no subqueries" over-restriction to "verify per case"; tagged every rule [MODEL]/[CODE]; flagged the 4-clarification-cap conflict as a pending founder decision. |

*End of canonical rules v2.0. To add a rule, follow `HOW_TO_EXTEND.md` and bump the version.*