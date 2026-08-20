# Sangam CRM — Query Generation & Execution Rules (CANONICAL)
**v3.28 · 20 Aug 2026 · IST**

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

## STAGE 0.5 — Who is asking  **[CODE, with [MODEL] framing]**
A question can arrive two ways, and they share everything after this stage.

- **Typed into the chat box** — unchanged. The B-C-A ladder, one question at a time.
- **Chosen from a suggested report** — the tool asks the role and department first, then proposes 6–10 reports generated for that role (`app/reports.py`). The handoff's 28 reports are training material for the suggester, never a served catalog. A proposal whose modules fail `grounding.resolve_modules()` is dropped rather than shown.

Rules that hold on the report path:
- **Every parameter is collected on ONE card**, then the conversation goes straight to the summary. `_police()` converts any further `clarify` into a summary — the card promised not to ask again. **[CODE]**
- **GRAIN is what separates the three roles, and it is checked in code.** Every suggestion declares one of `period · product · deal_type · source · region · partner · rep · deal · lead`, and a grain outside the role's `grain_allowed` is dropped. Director: money by business dimension, plus `rep` when the question is genuinely about people — **a Director who asks by rep gets the names** (founder ruling, 20 Aug 2026). Manager: people and their work. Executive: their own to-do list, filtered to their id. **[CODE]**
- **VOICE belongs to the role.** The Director speaks as the business, the Manager as the team and each rep, and only the Executive says "my". **[MODEL]**
- **Suggestions expire and move with the calendar.** Cached 30 minutes per (role, department, person); `periods.standing()` tells the suggester how many days are left in the month, quarter and financial year, and which phase that puts the business in. **[CODE]**
- **The role screen comes FIRST.** Role, department, and — for an Executive — which sales person. The chat screen opens behind it with the reports already on it and the ask box pinned at the bottom. **[CODE]**
- **Options are real, and written the way the CRM writes them:** periods from `periods.named()` (the model picks WHICH windows, the labels always carry real dates); dropdown values from `bca.enum_choices()`, shown as **"Proposal / Price Quote (Proposal_Price Quote) · 1,204"** — the label the user knows, the value the query needs, the records behind it. A known count of zero is printed as zero; an unknown count is left bare. **[CODE]**
- **Anything that would change the numbers is asked, never assumed.** A report about pipeline, funnel or forecast must ask which stages count; about renewals, which contract statuses; about leads, which lead statuses; anything dated, the period. `reports._add_essentials()` puts back a question the model skipped, and gives it **no default** — a pre-ticked list is the same assumption wearing a tick box. **[CODE]**
- **A multi-pick parameter shows the field's whole value list.** The model's shortlist survives as the pre-ticked DEFAULT, not as the list. A value it failed to name is a filter nobody agreed to — it once dropped `New` and took 28,205 deals off the card. Defaults never fall back to "everything ticked", and a parameter with fewer than two real options is dropped. **[CODE]**
- **Names and descriptions are business language.** At most five everyday words in a name, no analytics vocabulary, plus one or two lines saying what the report answers. **[MODEL]**
- **The confirmation is short.** One sentence, at most three "you will get" points under eight words, filters as short business phrases carrying no table or column names. `_trim_summary()` enforces the caps. **[CODE]**
- **Role framing rides at the end of the messages on every turn, including generate** — `Planner._role_facts()`, same mechanism and same reason as `_name_facts`. A Director gets company and product grain, never deal rows; an Executive gets only their own book. **[MODEL, with the id filter as [CODE]]**
- **"Me" is asked for, never assumed.** One CRM login is shared, so an Executive picks their name; `/api/people` returns names only and the id is resolved server-side. **[CODE]**
- **No targets exist in this CRM.** The suggester is told never to propose a report whose main number is attainment against one. **[MODEL]**

---

## STAGE 0.7 — What do you want to see?  **[CODE, with [MODEL] judgement]**
A BROAD ask ("sales report", "pipeline health") is not answered — it is read
back as four or five CONCRETE reports the person might have meant, each listing
the tables it will produce (`app/views.py`). A PRECISE ask goes straight to the
ladder below, unchanged: offering five readings of a precise question is noise.

- **A report is a bundle of metrics.** Each carries 3–6, each becoming its own
  query and its own titled table. **[CODE]**
- **The role screen serves FOUR reports that cover the whole job** between
  them — closed, still to close, where it comes from, what is at risk — each
  cut by month, product, deal type, person, source and stage. One generator
  serves both this and a typed ask, and both return FINISHED reports: there is
  no second menu underneath. **[CODE]**
- **Build means build.** A report chosen off a card has no confirmation step —
  the card already showed every table and every filter. Only the typed-question
  ladder confirms, because there nothing was shown in advance. **[CODE]**
- **Every parameter arrives answered**, so the report builds on one click.
  A fallback is flagged "assumed — please check", never taken silently. A
  free-text line carries any requirement the chips did not cover. **[CODE]**
- **One query per (base table, GROUP BY key)**, up to 6. The old "one per base
  table" rule is what collapsed every answer into a single wide table. **[CODE]**
- **The chosen tables are named to the planner twice** — in the seeded turns
  and again on the confirmed generate turn, or the confirm instruction
  overrides them. **[CODE]**
- **Ask for everything that would change a number**: period, stages (twice
  where "closed" and "live pipeline" are both needed), deal kinds, products,
  lead statuses, contract statuses, thresholds. Decide nothing silently.
- **The sales process is handed over as data** — `app/process.py`, built from
  live enum counts, and given to the PLANNER and the SUGGESTER as well as the
  view proposer. The schema lists the values; only this says what they mean.
  **[CODE]**
- **One query is the default.** More is earned by an explicit table list, by
  metrics on different record types, or by a question asking for the same
  thing cut several ways — never by habit. **[CODE]**
- **A Sales Executive is a role, not a person.** No name is asked for; the
  reports keep deal and lead grain and drop the "my". **[CODE]**
- **Role separation:** grain gates the Executive (own book only); Director and
  Manager are separated by signals — a Manager report must name reps or list
  specific deals; a Director report must not be a bare list. **[CODE]**
- **"All of them" is a concept, never a value.** `reports.is_every()`. **[CODE]**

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

### What makes an option worth offering — RULED (19 Aug 2026)
- **Real values, from the schema block.** A dropdown question offers the field's actual values, written as the CRM shows them, and the app appends the measured record count — "Closed Won (34,585)". **[CODE: `_ground_options()`.]**
- **No filler.** "Other", "Any", "All", "No preference", "Doesn't matter", "Not sure" are stripped; the free-text box already covers "none of these". A named scope that merely starts with "All" is a real choice and survives. **[CODE]**
- **Three to five options.** Two is usually a fork not thought through; more than five is a list, not a question. **[MODEL]**
- **`why` says what the answer changes**, never that something is missing. **[MODEL]**
- The budget stays at 1–4 questions. Founder direction: better questions, not more of them.

### Period options — RULED (19 Aug 2026)
- **Never offer "All time" or a bare "This year to date".** Neither is a period a sales team reviews; both are what gets offered instead of thinking about the question. **[CODE: `_business_periods()` in `app/bca.py`.]**
- **The windows are computed per request** from today's date — this/last month, this/last quarter, this/last **financial year (1 Apr – 31 Mar)**, rolling 30/90 days — and handed to the model already dated (`app/periods.py`). Hard-coded periods age; computed ones do not.
- **Which three or four to offer is judged from the question.** Pipeline/forecast → the current close window. Performance review → the month or quarter just ended. Annual figure → the financial year. **[MODEL]**
- **A question with no meaningful window is not asked about one** — go to the summary and say so. **[MODEL]**
- **The backstop is narrow:** it fires only on period questions, strips only banned options, and replaces rather than empties. A genuine scope choice that starts with "All" is left alone. **[CODE]**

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
- **A field the CRM labels as retired is flagged, not withheld.** An admin who renames a field "Products(not used)" or "Event Management(Do Not Use This Field)" is saying it should not be picked; the backend name (`products_c`) gives no such hint, and the model picked it. The schema block marks it `<< RETIRED … >>` right after the name. Matched on the front-end label only — `how_old_days` is live. **[CODE: `grounding._retired()`.]**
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

### [Stage 4] — The `*_audit` tables ARE reachable, and answer "what changed"   [CODE]
The sheet marks question #7 ("leads recycled and then later converted") as *"No — needs audit log"*. It does not need a backend change: `custom-query` accepts `<module>_audit` as a base table. Verified live 18 Aug 2026 — `leads_audit` 3,007,470 rows, `opportunities_audit` 3,473,677.

**The columns are NOT SuiteCRM's.** `before_value_string` / `after_value_string` / `date_created` / `created_by` / `data_type` all 500 with *Unknown column*. The real shape is exactly five columns plus the key:

| column | holds |
|---|---|
| `id` | the audit row's own uuid — **not** the record's |
| `parent_id` | the record that changed (`leads_audit.parent_id` → `leads.id`) |
| `field_name` | which field changed, e.g. `status`, `sales_stage`, `expected_closedate_count_c` |
| `old_value` | value before |
| `new_value` | value after |
| `updated_at` | when |
| `updated_by` | which **user id** made the change — resolve to a name, never show the id |

Consequences to write queries by:
- **No `deleted_at` auto-filter and no `_cstm` auto-join** on an audit base table — the leaked SQL shows a bare `from \`leads_audit\``. Join to the module itself when you need the record still to exist.
- **A self-join expresses "X then later Y"**, which is the whole reason to reach for this table:
  `COUNT(DISTINCT a.parent_id) as n FROM leads_audit AS a JOIN leads_audit AS b ON b.parent_id = a.parent_id`
  with `a.field_name='status' AND a.new_value='Recycled' AND b.field_name='status' AND b.new_value='Converted' AND b.updated_at > a.updated_at` → **636 leads**. `meta.total_records` said 707 there; it counts join rows, so read the aggregate, not the meta (same rule as grouped calls).
- **`old_value` is NULL on a record's first write**, so `old_value = 'X'` silently drops creations. Filter on `new_value` unless the question is specifically about what a field moved *away* from.
- **Which modules are audited is measured, not derived** — 60 of the 84 module tables have an audit companion; `emails`, `notes` and 22 others do not, and asking for a `<table>_audit` that does not exist is a 500, not an empty result. `audit_probe.py` measures the list and writes it into `schema_index.json`; `build()` carries it across a rebuild, since the metadata export can never supply it. **[CODE: `SchemaIndex.is_audit()` / `audit_table_for()`.]**
- **The planner is told the history exists.** `grounding.describe()` appends a "Change history" block naming the audit table for each routed module. Without it the module description reads as one current status per lead, and the model correctly-but-wrongly concluded the sequence was underivable and asked the user for a proxy. **[CODE]**
- **The verifier checks audit columns against the seven, not against the module.** A module field name in the column position (`leads_audit.status`) is an ERROR pointing at `field_name = 'status'`, and `get_field()` returns None for an audit table so the module's field never resolves there. **[CODE: `sql_verify._check_field`.]**
- **An ungrouped aggregate now reports "1 result", not `meta.total_records`.** The self-join returns 636 with `total_records` 707 — join rows, not leads — and printing 707 beside 636 states a number that answers nothing. `QueryPlan.aggregate` (an aggregate with no GROUP BY) is passed to the result so the count is honest. It is a flag, not a guess from the row count: the last page of a long list is also one row under a large total. **[CODE]**
Learned: 18 Aug 2026 — live probe, then end-to-end: "How many leads were recycled and then later converted?" → **636**, 0 repairs. The same route now answers "expected close date pushed the most times" from `opportunities_audit`.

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
- **A rejected login returns HTTP 200 with the real status in the body** — `{"status":401,"error_message":"Invalid Credentials"}`. Never trust the HTTP code alone on `/api/v2/login`: read the body's own `status` and treat it as the effective one, or a wrong password presents as "the CRM returned no bearer token" and hides the cause. The login payload is `{"user_name", "password"}` as JSON, plaintext — `username`/`email`/a `rest_data` wrapper all 422 with *"The user name field is required"*, so a 401 here is always the credentials. **[CODE: `crm_client.login()`]**
- **`500` leaks raw SQL — log server-side, never show the user.** Show a sanitized "query could not run." **[CODE]**
- **Every failure writes a record to `logs/errors.jsonl`.** The sanitised message is what the browser gets; the log keeps the question, the generated SQL, the exact `rest_data` sent, the upstream response verbatim, and the traceback — so the cause is diagnosable after the fact instead of scrolling past in a console. The user is given a short ref (`logged as 121251`) to quote. Credentials are redacted at any nesting depth; the file self-trims. Read it with `python3 app/errlog.py [n]`. **[CODE: `app/errlog.py`, wired into the CRM, generation, planner, unhandled, LLM-transport and login paths.]**
- **User IDs → names resolved after rows return** — a cached lookup on the way out, not a join. **[CODE]**
- **A user column holds an id, and the id is internal. Names go in, names come out; the id never surfaces.** `assigned_user_id`, `created_by`, `modified_user_id` and every `*_user_id` are foreign keys into the `users` table. Two directions, both handled, neither exposed:
  - **Name → id, on the way in.** When the question names a person, the planner is given that person's real id from the cached `users` map before it writes SQL, and filters `assigned_user_id = '<id>'`. It must **never** compare a user column to a name, a username or an **email address** — those columns hold the id and nothing else, and an email is rejected outright by the API's unauthorized-characters guard (422). It must never ask the user for an id: either the name resolved, or it says the name matched nobody. Several matches → ask which person, **listing names, never ids**. *(Founder ruling, 14 Aug 2026.)* **[CODE: `resolve.UserNames.find()`, injected per turn in `bca.Planner._name_facts()`]**
  - **Id → name, on the way out.** A `*_user_id` column is REPLACED by the person's name (`assigned_user_id` → `assigned_user_name`), not shown beside it. A 36-character UUID means nothing to the reader and crowds out the numbers. A column the alias hid from that rule is caught by a second pass that tests the **values** against the user map, so an id cannot reach the browser through a rename. The id stays in the raw server-side result if anything needs to trace a row back. *(Founder ruling, 13 Aug 2026 — earlier build kept both columns; extended 14 Aug 2026 with the value-level backstop.)* **[CODE: `resolve.annotate()` + `resolve.strip_user_ids()`]**
- **Results sharing a group key come back as ONE table.** A question answered by several queries — "user wise", "source wise" — is merged into one row per key, carrying every query's columns, so the user reads one table instead of lining two up by eye. The merge is a post-query outer join in `app/combine.py`, **never SQL**: joining leads to opportunities in the database multiplies the lead rows and drops opportunities with no lead, which is why the query fanned out at all. Same principle as user-name resolution — assemble after the rows are home, where it cannot distort a count. A key present in one query and missing from another is left **blank, not zero**: for a count the two usually agree, for a percentage they do not, and a fabricated 0% reads as bad performance rather than no deals. Merging is refused — not guessed — when the keys differ, any query failed, or there is only one result. The key is read through the select's **`AS` aliases** (`GROUP BY accounts.name` + `accounts.name AS account_name` -> the rows carry `account_name`), it **merges on the id but shows the name** (two accounts can share a name, so the id must be the key; a UUID column beside the numbers is noise), and a query that **filled its row limit** marks the merge partial — a blank cell there may mean "outside that query's top N" rather than "no record", and the UI says so above the table. **[CODE: `combine.combine()`; per-query tables still shown beneath as the workings.]**
- **Results are paged: `PAGE_SIZE` rows (default 15) at a time, Previous / Next, until the rows run out.** Each page is `POST /api/page` re-firing the **same confirmed plan** at a new `offset` — never a regenerated query, so page 2 cannot answer a subtly different question than page 1. `has_more` comes from *did this page come back full*, not from `meta.total_records` (which is the largest group's count on a grouped query and would page forever). A result that fits in one page renders exactly as before, with no controls. **[CODE: `/api/page`, `_run_plans(offset=…)`, `pager()` in index.html]**
- **Result rows never go back to the model.** No customer data re-enters the prompt.
- **Return to the user:** the generated SQL (read-only), the result rows, and the record count. Nothing hidden.

---

### [Stage 6] — Indian English, and Indian amounts   [CODE]
The reader is a sales head in India, often in another department and not fluent in English. The register is plain Indian English in full sentences — "Yes, go ahead", "Kindly choose one", "Sorry, the tool could not be reached. Kindly check that it is running, and try again." The vocabulary is not simplified; the jargon is removed.
Amounts follow suit: at or above a lakh they are scaled and named — **₹57.34 lakh**, **₹2.47 crore** — and below that the full grouped figure stays. Numeric columns are right-aligned in a tabular face so the figures compare down the column, decided from the VALUES rather than the column name, because amounts arrive already formatted.
Learned: 19 Aug 2026 — founder ruling.

### [Stage 6] — The rows are formatted for a reader, not a parser   [CODE]
Headers carry the front-end label (below); the **values** get the same treatment. `app/labels.py`:
- **Dropdown keys become the CRM's labels** — `hierarchy = '00'` is what the query filters on; the table shows "00 - Decision Maker". The labels come from `api_export.json`'s `dom_labels`, now carried in the schema index.
- **Amounts group Indian-style** — `39030000` → **₹3,90,30,000**. The ₹ appears only on money-named fields, never on counts or quantities, and is suppressed when the query selects a `currency` column. Grouping starts at 10,000, so a year stays a year.
- **Timestamps become dates** — `2026-08-13 18:45:36` → "13 Aug 2026, 18:45"; a midnight time is dropped. NULL and "" both render as **—**.
- **Presentation only.** Applied on the way to the browser, after the id→name swap. The plan, payload, SQL pane and query log keep raw values, and the formatting is deterministic so the post-query merge still matches keys.
Learned: 19 Aug 2026 — founder ruling.

### [Stage 6] — Headers are the CRM's words, the SQL is the database's   [CODE]
Every field in the export has both a `back_field_name` and a `front_field_name`. The query is written in the backend name because that is what MySQL answers to; the **table header shows the front-end label**, because that is the only name the person reading it has ever seen. `product_sub_category` is headed "Product Category"; the backend name stays in the header tooltip and, verbatim, in the SQL pane.
Resolution order (`app/labels.py`): an alias over one plain column takes that field's label; an alias over an aggregate keeps the model's wording, tidied; a bare column takes its field's label, searching the base table then each joined table; the audit tables use a hand-written set, having no export entry. Nothing is invented — an unresolvable name is humanized, not guessed.
Applied **after** the user-id → name swap, so `assigned_user_name` still resolves to "Assigned To".
Learned: 19 Aug 2026 — founder ruling. Presentation only: no query, filter or GROUP BY is affected.

### [Stage 6] — One conversation, several answers   [CODE]
A clarification card stays on screen after its answer is rendered, so a second option can be clicked at any time. That click is a **changed parameter on a confirmed question**, and it produces a whole new verified, executed answer — not a re-print of the plan. `_advance()` routes a `generate` reply into the same `_generate_and_run()` the Confirm button uses; returning it raw was the "query with no data" bug.
Each answer owns its plans under a `result_id`, and `/api/page` pages the answer whose pager was clicked. Without that key the newest answer's plans would serve every pager on the page — page 2 of answer 1 showing answer 2's rows.
Learned: 18 Aug 2026 — reproduced, fixed, and re-verified end to end.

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