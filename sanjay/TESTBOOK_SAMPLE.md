# Sangam CRM — Query Testbook  ·  **SAMPLE FOR APPROVAL**

**v0.1-sample · 13 Aug 2026 · IST**

> This is a **format sample**, not the finished testbook. It contains **2 of 49
> questions worked end to end**, the **complete error log**, and the **coverage
> plan** for the rest. Everything shown below is real: the SQL, the API payload
> and the result rows were captured from live runs against
> `enjayworld.njcrm.in` today, not written by hand. Approve the format and I
> will run the remaining 47 the same way.

---

## 1 · What this document is

One entry per business question, showing the whole path from English to rows:

```
Question → clarifications asked → confirmed summary → generated SQL
        → the exact rest_data sent → the rows that came back → verdict
```

Plus a log of every failure the build has hit, why it happened, and what fixed
it — so a failure that has been solved once is never re-diagnosed from scratch.

### How to read an entry

| Field | Meaning |
|---|---|
| **Asked** | The clarifications the B-C-A ladder raised, and the answer given during the test. A different answer produces different SQL — the answer is part of the test case. |
| **Readable SQL** | What the user is shown. Never sent as-is: the endpoint takes no `SELECT` keyword. |
| **Sent to API** | The literal `rest_data` body of `POST /api/v2/custom-query`. This is what actually ran. |
| **Result** | Real rows, truncated to the first few for the page. Counts and timings are as returned. |
| **Verdict** | ✅ correct · ⚠️ ran but something needs attention · ❌ wrong or failed |

### Environment these results came from

| | |
|---|---|
| CRM | `https://enjayworld.njcrm.in` · `POST /api/v2/custom-query` |
| Schema index | 84 modules · 99 tables · 3,391 fields · 543 enum fields (7 Aug export) |
| Model | `opus` via `claude-code` |
| `RESULT_LIMIT` | **100** rows per query — relevant to several entries below |
| Rules version | Query Generation Rules **v3.11** |

---

## 2 · Worked entries — SAMPLE

### Q1 · Contracts about to expire

**Status:** ⚠️ ran, one defect found · **Modules routed:** `Contract` · **Queries:** 1 · **Repairs:** 0

**Asked** — rung C:
> *How far ahead should I look for expiring contracts?*
> `Next 30 days` · `Next 60 days` · **`Next 90 days`** ← answered · `Rest of this year (to 2026-12-31)`

**Confirmed summary:**
> Contracts with an end date falling in the next 90 days (2026-08-13 to 2026-11-11), listing contract name, type, product sub-category, status, contract value, current AMC, end date and owner, sorted by soonest expiry.
>
> Filters stated: `end_date between 2026-08-13 and 2026-11-11` · `status = 'Active' (live contracts only)` · deleted contracts excluded

**Readable SQL**

```sql
SELECT contracts.name AS contract_name, contracts.contract_type,
       contracts.product_sub_category, contracts.status,
       contracts.total_contract_value, contracts.current_amc,
       contracts.end_date, contracts.assigned_user_id
FROM contracts
WHERE contracts.end_date >= '2026-08-13 00:00:00'
  AND contracts.end_date <= '2026-11-11 23:59:59'
ORDER BY contracts.end_date ASC
```

**Sent to API**

```json
{"rest_data": {
  "select": "contracts.name AS contract_name, contracts.contract_type, contracts.product_sub_category, contracts.status, contracts.total_contract_value, contracts.current_amc, contracts.end_date, contracts.assigned_user_id",
  "query": "contracts.end_date >= '2026-08-13 00:00:00' AND contracts.end_date <= '2026-11-11 23:59:59'",
  "sort": "contracts.end_date", "order_by": "ASC", "limit": 100, "offset": 0}}
```

**Result** — 1,638 records · 100 returned · 481 ms

| contract_name | contract_type | product_sub_category | status | total_contract_value | current_amc | end_date | assigned_user_name |
|---|---|---|---|---|---|---|---|
| Sugam_01_Metal Dynamics FZCO | Subscription | tallycloud | InActive | 49947.38 | 0 | 2026-08-13 | Dhaval Patel |
| Dadco international pvt ltd | AMC | tallycloud | Active | 13650.00 | 1 | 2026-08-13 | Radhika Saraswat |
| Narang Auto | AMC | tallycloud | Active | 3250.00 | 1 | 2026-08-13 | Bhargav Halpati |
| DD Associates | Subscription | tallycloud | InActive | 19200.00 | 1 | 2026-08-13 | Bhargav Halpati |
| Sugam_03_Udaan | AMC | tallycloud | Active | 15690.00 | 1 | 2026-08-13 | Dhaval Patel |

**Verdict** ⚠️ — the query ran and the date window is correct, but:

1. **The summary promised a filter the SQL does not contain.** It stated
   `status = 'Active' (live contracts only)`; there is no `status` condition in
   the SQL, and `InActive` rows are in the output. The user confirmed one thing
   and got another. *This is a genuine defect — logged as **OPEN-1** in §4.*
2. `assigned_user_id` came back resolved to `assigned_user_name` — correct.
3. 1,638 records against a 100 limit: the user sees the true total but only the
   first 100 rows.

---

### Q14 · Product wise leads converted and opportunity closed

**Status:** ✅ correct · **Modules routed:** `Lead`, `Opportunity` · **Queries:** 2, merged · **Repairs:** 0

**Asked** — three rungs, in order:

| Rung | Question | Answered |
|---|---|---|
| C | Which period should I use for both the leads and the opportunities? | `This year to date` |
| C | For opportunities, what should count as "closed"? | `Closed Won only` |
| B | Which product field should "product wise" use — both tables carry two populated ones? | `product_sub_category` (147,332 leads / 50,818 opportunities filled) |

**Confirmed summary:**
> Product-wise (`product_sub_category`) view for 2026 year to date: leads created with total and converted counts, alongside opportunities created with total and Closed Won counts and Closed Won amount, merged into one table by product.

> **Why two queries:** one lead can produce several opportunities and most
> opportunities have no lead, so a SQL join would multiply the lead rows and
> drop opportunities. The queries stay separate and the rows are merged
> afterwards on `product`.

#### Query 1 — Leads by product · 33 groups · 465 ms

```sql
SELECT leads.product_sub_category AS product,
       COUNT(leads.id) AS total_leads,
       SUM(CASE WHEN leads.status = 'Converted' THEN 1 ELSE 0 END) AS converted_leads
FROM leads
WHERE leads.created_at >= '2026-01-01 00:00:00'
GROUP BY leads.product_sub_category
ORDER BY total_leads DESC
```

```json
{"rest_data": {
  "select": "leads.product_sub_category AS product, COUNT(leads.id) AS total_leads, SUM(CASE WHEN leads.status = 'Converted' THEN 1 ELSE 0 END) AS converted_leads",
  "query": "leads.created_at >= '2026-01-01 00:00:00' GROUP BY leads.product_sub_category",
  "sort": "total_leads", "order_by": "DESC", "limit": 100, "offset": 0}}
```

#### Query 2 — Opportunities by product · 25 groups · 1,532 ms

```sql
SELECT opportunities.product_sub_category AS product,
       COUNT(opportunities.id) AS total_opportunities,
       SUM(CASE WHEN opportunities.sales_stage = 'Closed Won' THEN 1 ELSE 0 END) AS closed_won_opportunities,
       SUM(CASE WHEN opportunities.sales_stage = 'Closed Won' THEN opportunities.amount ELSE 0 END) AS closed_won_amount
FROM opportunities
WHERE opportunities.created_at >= '2026-01-01 00:00:00'
GROUP BY opportunities.product_sub_category
ORDER BY total_opportunities DESC
```

```json
{"rest_data": {
  "select": "opportunities.product_sub_category AS product, COUNT(opportunities.id) AS total_opportunities, SUM(CASE WHEN opportunities.sales_stage = 'Closed Won' THEN 1 ELSE 0 END) AS closed_won_opportunities, SUM(CASE WHEN opportunities.sales_stage = 'Closed Won' THEN opportunities.amount ELSE 0 END) AS closed_won_amount",
  "query": "opportunities.created_at >= '2026-01-01 00:00:00' GROUP BY opportunities.product_sub_category",
  "sort": "total_opportunities", "order_by": "DESC", "limit": 100, "offset": 0}}
```

#### Merged result — one row per `product`, neither query capped

| product | total_leads | converted_leads | total_opportunities | closed_won_opportunities | closed_won_amount |
|---|---|---|---|---|---|
| Sanchay CRM | 3089 | 111 | 230 | 106 | 6,817,362.64 |
| Sangam CRM Medical | 2751 | 47 | 56 | 5 | 141,780.00 |
| tallycloud | 1123 | 966 | 6150 | 5051 | 35,045,987.69 |
| Sanchay ONE | 453 | 28 | 30 | 15 | 454,000.00 |
| sangam_crm | 402 | 82 | 547 | 376 | 35,305,852.47 |
| Partnership | 138 | 10 | 15 | 3 | 200,000.00 |

**Verdict** ✅ — both queries verified clean, merged on `product`, no cap hit on
either side so no blank cell is an artifact. Worth noting for the business
read, not a defect: `tallycloud` shows 6,150 opportunities against 1,123 leads,
i.e. most tallycloud opportunities are renewals that never had a lead — exactly
the asymmetry that makes the join wrong and the merge right.

---

## 3 · Error log — every failure so far, and what fixed it

**Runtime failures** (from `logs/errors.jsonl`, complete — read with `python3 app/errlog.py`):

| Ref | Time | Question | Symptom | Root cause | Fix | Status |
|---|---|---|---|---|---|---|
| `121155` | 12:11 | *(probe)* deliberately broken query | 500 · `Unknown column 'leads.no_such_column_here'` | Intentional — proving the error path logs the raw SQL error server-side while the browser gets a sanitised line | None needed | ✅ by design |
| `121251` | 12:12 | *"average rainfall in Mumbai last monsoon"* | Planner refused | Out-of-domain question; router matched no module | None needed — honest refusal naming the record types it does know | ✅ by design |
| `145905` `150253` `150620` | 14:59–15:06 | *"state wise sales"* | 500 · `Unknown column 'opportunities.sales_stage' in 'where clause'`, and the SQL shows `from accounts` | **The join was never sent.** `/api/confirm` passed `plan.select` (bare columns) while *logging* `select_param()` (which carries `FROM…JOIN`). The API inferred the base table from the first column prefix — `accounts` — and dropped the join. The log looked right, so the bug pointed away from itself for four rounds. | Confirm route now sends `select_param()`; log and wire read the same field | ✅ fixed (v3.7) |
| `151848` | 15:18 | *"New vs Renewal sales month wise in this year"* | 500 · `Unknown column 'won_month' in 'group statement'` | **`GROUP BY` cannot use a select alias.** The endpoint runs `select count(*) as aggregate …` for pagination; that query has no select list, so the alias does not exist in it. Valid MySQL, still 500. | `query_param()` expands aliases to their expressions before firing. `sort` is unaffected — it *does* resolve aliases | ✅ fixed (v3.7) |
| `153310` | 15:33 | *"Leads to Opportunity conversion ratio user wise"* | LLM transport error → planner failed | Claude Code monthly spend limit reached | Environmental, not a code fault. `LLM_PROVIDER=openrouter` is the fallback | ✅ understood |
| `164923` | 16:49 | *"Leads to Opportunity conversion ratio user wise"* | 422 · `The select clause cannot contain wildcard (*)` | **The API's wildcard guard is a plain `*`-character scan**, so the arithmetic `COUNT(...) * 100` was rejected exactly like `SELECT *`. The SQL, the join and the pivot were all correct. | `fix_multiplication()` rewrites `x * 100` → `x / 0.01`; verifier now catches arithmetic `*` before firing. Rewrites only when the reciprocal is exact — `* 0.18`, `* 3`, `qty * rate` are raised as errors rather than silently approximated | ✅ fixed (v3.8) |
| `171448` | 17:14 | *"Sales person wise performance"* | Planner: model did not return usable JSON | Transient malformed model reply | Retried successfully; no code change | ⚠️ monitor |

**Failures found by testing rather than by a user** (no log ref — caught in the same sessions):

| # | Symptom | Root cause | Fix | Status |
|---|---|---|---|---|
| A | *"Sales person wise performance"* → *"my verified schema covers only the Opportunity table … can you give me the leads table details?"* | **The module router ran once, on the opening question only.** The answer naming leads never re-routed, so Lead's schema block was missing for the rest of the session. The model's refusal was honest given what it could see. | `widen_modules()` re-routes on the accumulated answers and rebuilds the schema block | ✅ fixed (v3.9) |
| B | Model planned two queries; only one ran, silently | `/api/confirm` executed a single plan and ignored the rest | `queries` array: all plans verified before any fires, each runs and renders separately; one failure no longer cancels the others | ✅ fixed (v3.9) |
| C | Answer arrived as two tables to line up by eye | No post-query assembly existed | `app/combine.py` merges results sharing a group key into one row-per-key table | ✅ fixed (v3.10) |
| D | *"Customer wise …"* still returned two tables | **The merge key did not survive the select's aliases** — key sought as `name`, rows carried `account_name` | `key_columns()` resolves GROUP BY terms through `AS` aliases first | ✅ fixed (v3.11) |
| E | Merged customer table showed a UUID column, and blank cells that were really "outside the top 100" | Both queries filled `RESULT_LIMIT` exactly; on a grouped query `count` *is* the row count, so the usual truncation test can never fire | Merge on the id but display the name; a query that fills its limit marks the merge partial, with a warning above the table | ✅ fixed (v3.11) |

**Historical schema bugs** (pre-date the error log; now regression-tested in `sql_verify.py`):
`leads.contact_id` · `opportunities.account_id` · `followup_date_count_c` · `opportunity.state` · `quotations.total_amount` · `status = 'Started'` — all the same class: a field or enum value that does not exist, guessed from a plausible name. Each is now an `unknown-field` / `enum-unknown` ERROR before anything is fired.

---

## 4 · Open issues (found while producing this sample)

| # | Issue | Evidence | Severity |
|---|---|---|---|
| **OPEN-1** | **Summary states a filter the SQL does not apply.** | Q1 above: summary promised `status = 'Active'`, SQL has no status condition, `InActive` rows returned | **High** — the user confirms one thing and receives another. Nothing currently checks the summary's stated filters against the generated WHERE clause |
| **OPEN-2** | Ratio columns do not state their denominator | An earlier run computed win % as won ÷ *all* opportunities while the summary said only "win %" | Medium |
| **OPEN-3** | `RESULT_LIMIT=100` makes wide merges partial | Customer-wise merge: two 100-group queries → 169 rows, many blanks that are cap artifacts | Medium — raising to 1000 (the API ceiling) would resolve most cases |
| **OPEN-4** | `check_library.py` cannot run | Looks for `Sangam_CRM_SQL_Queries_v1.9.xlsx` in the project root; the file is in `Sheets/` | Low — one path fix |

---

## 5 · Coverage plan for the full testbook

Your 37 questions, plus 12 I propose adding to cover paths nothing in the list
currently exercises. **Capability tags** show what each one is really testing —
several questions look different but exercise the same machinery, and a few
look ordinary but are the only test of something important.

### Your list (37)

| # | Question | Exercises |
|---|---|---|
| 1 | Contracts about to expire | ✅ *worked above* — date window, single table |
| 2 | Opportunities where expected close date changed more than 20 times | audit/count field, `> N` threshold |
| 3 | Product wise sales contribution | grouped SUM, share-of-total (**needs `*`-free percentage**) |
| 4 | Total Sangam CRM customers industry wise | Account grouping, product filter |
| 5 | Last 6 months Sanchay CRM sales | rolling window + product filter |
| 6 | Contracts with more than 100 users and their next expiring date | numeric filter + MIN(date) |
| 7 | Partner wise total sales this year | partner attribution |
| 8 | Most deals given by partners name | ranking, ORDER BY + limit |
| 9 | Leads & Sales from Asirt event | **fan-out + merge**, `leads_cstm.event_name_c` |
| 10 | Account wise ongoing opportunity amount and quotation shared amount | **fan-out + merge** across Opportunity/Quotation |
| 11 | Lead converted but no opportunity created | **anti-join** — no subqueries allowed; needs a two-query difference |
| 12 | Accounts which have no contacts connected | **anti-join** via pivot |
| 13 | Opportunities created by Taufik Patel | **name → user id resolution in a filter** (the reverse of the display path) |
| 14 | Product wise quotation shared | Quotation module |
| 15 | Product wise leads converted and opportunity closed | ✅ *worked above* — fan-out + merge |
| 16 | Customer wise last opportunity given total days | MAX(date) + day arithmetic |
| 17 | Accounts which have no decision maker contact | anti-join + `hierarchy = '00'` |
| 18 | List Account names which have an owner contact, with contact owner name | pivot join + `designation LIKE '%Owner%'` |
| 19 | List ongoing opportunities with amount | open-stage enum set |
| 20 | Leads and their status from social media | lead_source enum |
| 21 | Sangam CRM converted leads list with customer name in last 3 months | pivot join, row listing |
| 22 | Opportunities closed by Frenil | name → user id, closed stages |
| 23 | Event wise leads and opportunity summaries | `_cstm` + two-hop pivot |
| 24 | Event wise Event attendees City Wise | `event_members` direct FK (**a known past failure**) |
| 25 | New Vs Renewal Sales Summary | `opportunity_type` enum |
| 26 | Last Month Sales Comparison — Product Wise | **period-over-period**, two windows |
| 27 | Last Month Sales Comparison — User Wise | period-over-period + user resolution |
| 28 | Last Month Sales Comparison — Sales Type Wise | period-over-period + enum |
| 29 | City Wise Leads for different product | two-dimension grouping |
| 30 | Untouched leads from last 10 days with followup date in current month | two date fields, one negative condition |
| 31 | Month on Month Leads Flow | `DATE_FORMAT` grouping (**alias-in-GROUP-BY trap**) |
| 32 | Which Lead Source is performing better | ratio + ranking |
| 33 | User Wise Leads Performance (with pending count) | conditional counts, pending enum set |
| 34 | Product Wise Sales Contribution | *duplicate of #3 — will merge* |
| 35 | Sales Projection (pipeline by expected close month) | future window + month grouping |
| 36 | Weak Opportunities (open opps, no decision maker in linked contacts) | anti-join through pivot + hierarchy |
| 37 | City Wise Leads YTD vs Last Year YTD | **year-over-year**, two windows |
| 38 | City Wise Opportunities YTD vs Last Year YTD | year-over-year |

### Proposed additions (12) — paths your list does not currently reach

| # | Question | Why it earns a place |
|---|---|---|
| 39 | Total leads *(no period given)* | Does the ladder ask for a period, or assume one? Tests rung C |
| 40 | Show me everything about my best customer | Deliberately vague — must reach rung B/A, must not guess |
| 41 | Average rainfall in Mumbai | Out-of-domain — must refuse cleanly *(already logged as `121251`)* |
| 42 | Sales by state | The `accounts` two-hop pivot — **the exact query that failed 3× as `145905`/`150253`/`150620`**; belongs in the regression set permanently |
| 43 | Leads with tax at 18% of amount | **Forces `* 0.18`** — no exact reciprocal exists, so it must fail honestly rather than approximate |
| 44 | Quotation value × quantity per account | **Column × column** — no star-free form at all; tests the honest-failure path |
| 45 | Opportunities in the 'Started' stage | A **non-existent enum value** — must be caught as `enum-unknown`, not return zero rows silently |
| 46 | Contracts by account city | A **field with zero records** — must be withheld and asked about, not queried |
| 47 | Top 5 customers by revenue this year | `HAVING`-free ranking + limit semantics |
| 48 | Leads per user for a user who has none | Tests that an empty group is absent, and that the merge leaves it **blank not zero** |
| 49 | Account wise opportunities *(deliberately > 100 accounts)* | Tests the **partial-merge warning** actually appears |

**Run order for the full document:** the ✅ regression cases (42, 45, 46, 43, 44,
41) first — they are cheap and they guard fixes already made — then the 37
business questions, then the merge/limit cases (48, 49) last since they need a
deliberately wide result.

---

## 6 · What I need from you before the full run

1. **Format** — is the per-question layout above what you want, or do you want
   the SQL/API/result laid out differently (e.g. side-by-side, or the API
   payload dropped for the simple ones)?
2. **The 12 additions** — take all, some, or none?
3. **Answers to clarifications.** Each question triggers 1–3 questions from the
   ladder, and the answer changes the SQL. I will use the most obvious business
   reading and **record the answer in the entry** (as in Q1/Q14 above) — say if
   you would rather supply answers for specific questions yourself.
4. **OPEN-3** — raise `RESULT_LIMIT` from 100 to 1000 before the run? Several
   questions (customer wise, account wise) return partial merges at 100.
5. **OPEN-1 is a real defect.** Fix it first, or record it and run the testbook
   against the current build?

> Cost note: 49 questions × 2–4 model calls plus 1–4 live CRM calls each. The
> CRM side is throttled to ~1 call/second, so the full run is roughly 20–30
> minutes of wall clock, unattended.
