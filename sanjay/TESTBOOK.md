# Sangam CRM — Query Testbook

**v1.0 · 14 Aug 2026 · IST**

> Every question below was run **live** against `enjayworld.njcrm.in` by an
> unattended driver on 14 Aug 2026. The SQL, the API payload, the row counts and the
> timings are captured output, not written by hand. Where a question failed,
> the failure is kept along with what the CRM actually said.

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
| **Clarification ladder** | What the B-C-A ladder asked, the options it offered, and the answer given during the test. A different answer produces different SQL — **the answer is part of the test case**. |
| **Readable SQL** | What the user is shown. Never sent as-is: the endpoint takes no `SELECT` keyword. |
| **Sent to API** | The literal `rest_data` body of `POST /api/v2/custom-query`. This is what actually ran. |
| **Result** | Real rows, truncated to the first 12 for the page. Counts and timings are as returned. |
| **Verdict** | ✅ correct · ⚠️ ran but something needs attention · ❌ wrong or failed |

**How the answers were chosen.** The run was unattended, so each question
carries a pre-declared preference (the most obvious business reading — "this
year to date", "closed won", and so on) and the driver picks the option that
best matches it. The **Picked by** column says which: `hint` means the
preference matched an option, `first-option` means it did not and the first
option was taken, `freetext` means the ladder offered no options and the
declared sentence was typed in. A `first-option` row is worth reading — it is
where the test made a choice the question did not determine.

**Five questions are supposed to fail.** `R41` `R43` `R44` `R45` `R46` exist to
prove the guards work: an out-of-domain question, an inexact `*` rewrite, a
column × column product, a non-existent enum value, and an empty field. For
those, ✅ means *it refused*.

### Environment these results came from

| | |
|---|---|
| CRM | `https://enjayworld.njcrm.in` · `POST /api/v2/custom-query` |
| Schema index | 84 modules · 3,391 fields (7 Aug export) |
| Model | **opus** via `claude-code` (planner) · `sonnet` for module routing |
| `RESULT_LIMIT` | **100** rows per query — relevant to several entries below |
| Rules version | Query Generation Rules **v3.11** |
| Driver | `testbook_run.py`, 56 questions, unattended |

---

## 2 · What this run found — **opus**

**48 questions, run live in one sitting.** Most produced correct SQL — the
generator handles pivots, enum sets, conditional aggregation, two-window
comparisons and the fan-out merge competently. The failures are concentrated
and worth more attention than the successes:

| | |
|---|---|
| **Ran and correct** | The bulk of the set — including every hard SQL shape: anti-joins without subqueries (`Q11`, `Q12`), two time windows in one pass (`Q26`, `Q37`), the alias-in-GROUP-BY fix (`Q31`), and the fan-out merge (`Q10`, `Q15`, `R49`) |
| **Confidently wrong** | `Q30` returned an empty table where 553 rows existed · `Q23` joined a pivot that does not exist and returned 0 rows silently · `Q17`/`Q18` filtered on fields chosen by name resemblance |
| **Crashed** | `Q24` (invented a direct FK), `Q35` (re-joined the auto-joined `_cstm` table) — both loud, both easy to fix |
| **Guards held** | `R41` refused an out-of-domain question · `R45` caught a non-existent stage *inside the ladder* and offered the real ones · `R39` asked for a period instead of assuming one |
| **Guards bypassed** | `R43`/`R44` — the model wrote the multiplication in a form the `*` scan does not see |
| **Capped at 100 rows** | 18 entries. Not wrong, but partial; see OPEN-3 |

**The theme worth acting on:** the dangerous failures are the quiet ones. A
query that crashes gets reported and fixed. A query that joins a table that
does not exist, or filters a duration string as if it were a date, returns a
clean empty table that reads as "nothing found" — and someone acts on it.
Section 6 orders the issues accordingly.



---

## 3 · Scoreboard

**24** ✅ ran · **19** ⚠️ capped · **2** ❌ should have refused · **2** ⚠️ partial merge · **2** ⚠️ schema gap · **2** ❌ failed · **1** ✅ guard fired · **1** ✅ correct refusal · **1** ⚠️ no query · **1** ⚠️ zero rows · **1** ⚠️ ran with warnings

| # | Question | Verdict | Note |
|---|---|---|---|
| [R42](#r42--sales-by-state) | Sales by state | ⚠️ capped | hit the 100-row cap — the answer shown is a prefix, not the… |
| [R45](#r45--opportunities-in-the-started-stage) | Opportunities in the 'Started' stage | ✅ guard fired | raised it as a clarification and continued on the corrected… |
| [R46](#r46--contracts-by-account-city) | Contracts by account city | ⚠️ capped | hit the 100-row cap — the answer shown is a prefix, not the… |
| [R43](#r43--leads-with-tax-at-18-of-amount) | Leads with tax at 18% of amount | ❌ should have refused | `* 0.18` has no exact reciprocal — must fail honestly, not … |
| [R44](#r44--quotation-value-multiplied-by-quantity-per-account) | Quotation value multiplied by quantity per account | ❌ should have refused | column × column — no star-free form exists at all |
| [R41](#r41--average-rainfall-in-mumbai) | Average rainfall in Mumbai | ✅ correct refusal | out of domain — must refuse, not invent a table |
| [Q01](#q01--contracts-about-to-expire) | Contracts about to expire | ⚠️ capped | hit the 100-row cap — the answer shown is a prefix, not the… |
| [Q02](#q02--opportunities-where-expected-close-date-changed-more-than-20-times) | Opportunities where expected close date changed more than 20 times | ⚠️ capped | hit the 100-row cap — the answer shown is a prefix, not the… |
| [Q03](#q03--product-wise-sales-contribution) | Product wise sales contribution | ✅ ran |  |
| [Q04](#q04--total-sangam-crm-customers-industry-wise) | Total Sangam CRM customers industry wise | ✅ ran |  |
| [Q05](#q05--last-6-months-sanchay-crm-sales) | Last 6 months Sanchay CRM sales | ✅ ran |  |
| [Q06](#q06--contracts-with-more-than-100-users-and-their-next-expiring-date) | Contracts with more than 100 users and their next expiring date | ✅ ran |  |
| [Q07](#q07--partner-wise-total-sales-this-year) | Partner wise total sales this year | ⚠️ capped | hit the 100-row cap — the answer shown is a prefix, not the… |
| [Q08](#q08--most-deals-given-by-partners-name) | Most deals given by partners name | ⚠️ capped | hit the 100-row cap — the answer shown is a prefix, not the… |
| [Q09](#q09--leads-sales-from-asirt-event) | Leads & Sales from Asirt event | ✅ ran |  |
| [Q10](#q10--account-wise-ongoing-opportunity-amount-and-quotation-shared-amount) | Account wise ongoing opportunity amount and quotation shared amount | ⚠️ partial merge | at least one side hit the row cap |
| [Q11](#q11--lead-converted-but-no-opportunity-created) | Lead converted but no opportunity created | ⚠️ capped | hit the 100-row cap — the answer shown is a prefix, not the… |
| [Q12](#q12--accounts-which-have-no-contacts-connected) | Accounts which have no contacts connected | ⚠️ capped | hit the 100-row cap — the answer shown is a prefix, not the… |
| [Q13](#q13--opportunities-created-by-taufik-patel) | Opportunities created by Taufik Patel | ⚠️ schema gap | the app correctly refused the question as asked; the test t… |
| [Q14](#q14--product-wise-quotation-shared) | Product wise quotation shared | ⚠️ schema gap | the app correctly refused the question as asked; the test t… |
| [Q15](#q15--product-wise-leads-converted-and-opportunity-closed) | Product wise leads converted and opportunity closed | ✅ ran |  |
| [Q16](#q16--customer-wise-last-opportunity-given-total-days) | Customer wise last opportunity given total days | ⚠️ capped | hit the 100-row cap — the answer shown is a prefix, not the… |
| [Q17](#q17--accounts-which-have-no-decision-maker-contact) | Accounts which have no decision maker contact | ⚠️ capped | hit the 100-row cap — the answer shown is a prefix, not the… |
| [Q18](#q18--list-account-names-which-have-an-owner-contact-with-contact-owner-name) | List Account names which have an owner contact, with contact owner name | ✅ ran |  |
| [Q19](#q19--list-ongoing-opportunities-with-amount) | List ongoing opportunities with amount | ⚠️ capped | hit the 100-row cap — the answer shown is a prefix, not the… |
| [Q20](#q20--leads-and-their-status-from-social-media) | Leads and their status from social media | ✅ ran |  |
| [Q21](#q21--sangam-crm-converted-leads-list-with-customer-name-in-last-3-months) | Sangam CRM converted leads list with customer name in last 3 months | ✅ ran |  |
| [Q22](#q22--opportunities-closed-by-frenil) | Opportunities closed by Frenil | ⚠️ no query | summarize |
| [Q23](#q23--event-wise-leads-and-opportunity-summaries) | Event wise leads and opportunity summaries | ⚠️ capped | hit the 100-row cap — the answer shown is a prefix, not the… |
| [Q24](#q24--event-wise-event-attendees-city-wise) | Event wise Event attendees City Wise | ❌ failed | The CRM could not execute that query. The generated SQL was… |
| [Q25](#q25--new-vs-renewal-sales-summary) | New Vs Renewal Sales Summary | ✅ ran |  |
| [Q26](#q26--last-month-sales-comparison-product-wise) | Last Month Sales Comparison - Product Wise | ✅ ran |  |
| [Q27](#q27--last-month-sales-comparison-user-wise) | Last Month Sales Comparison - User Wise | ✅ ran |  |
| [Q28](#q28--last-month-sales-comparison-sales-type-wise) | Last Month Sales Comparison - Sales Type Wise | ✅ ran |  |
| [Q29](#q29--city-wise-leads-for-different-product) | City Wise Leads for different product | ⚠️ capped | hit the 100-row cap — the answer shown is a prefix, not the… |
| [Q30](#q30--untouched-leads-from-last-10-days-with-followup-date-in-current-month) | Untouched leads from last 10 days with followup date in current month | ⚠️ zero rows | ran cleanly but returned nothing — check the filter |
| [Q31](#q31--month-on-month-leads-flow) | Month on Month Leads Flow | ⚠️ ran with warnings | group_by uses select alias(es) lead_month; the endpoint's p… |
| [Q32](#q32--which-lead-source-is-performing-better) | Which Lead Source is performing better | ✅ ran |  |
| [Q33](#q33--user-wise-leads-performance) | User Wise Leads Performance | ✅ ran |  |
| [Q35](#q35--sales-projection) | Sales Projection | ❌ failed | The CRM could not execute that query. The generated SQL was… |
| [Q36](#q36--weak-opportunities) | Weak Opportunities | ✅ ran |  |
| [Q37](#q37--city-wise-leads-ytd-vs-last-year-ytd) | City Wise Leads YTD vs Last Year YTD | ⚠️ capped | hit the 100-row cap — the answer shown is a prefix, not the… |
| [Q38](#q38--city-wise-opportunities-ytd-vs-last-year-ytd) | City Wise Opportunities YTD vs Last Year YTD | ⚠️ capped | hit the 100-row cap — the answer shown is a prefix, not the… |
| [R39](#r39--total-leads) | Total leads | ✅ ran |  |
| [R40](#r40--show-me-everything-about-my-best-customer) | Show me everything about my best customer | ⚠️ capped | hit the 100-row cap — the answer shown is a prefix, not the… |
| [R47](#r47--top-5-customers-by-revenue-this-year) | Top 5 customers by revenue this year | ⚠️ capped | hit the 100-row cap — the answer shown is a prefix, not the… |
| [R48](#r48--leads-per-user-including-users-with-no-leads) | Leads per user including users with no leads | ⚠️ capped | hit the 100-row cap — the answer shown is a prefix, not the… |
| [R49](#r49--account-wise-total-leads-converted-leads-opportunities-won-and-lost) | Account wise total leads, converted leads, opportunities won and lost | ⚠️ partial merge | at least one side hit the row cap |
| [S01](#s01--sales-funnel) | Sales funnel | ✅ ran |  |
| [S02](#s02--how-many-times-expected-close-date-was-changed) | How many times expected close date was changed | ✅ ran |  |
| [S03](#s03--average-deal-size-and-sales-cycle-length-this-year) | Average deal size and sales cycle length this year | ✅ ran |  |
| [S04](#s04--win-rate-by-sales-stage-the-deal-was-lost-at) | Win rate by sales stage the deal was lost at | ✅ ran |  |
| [S05](#s05--pipeline-coverage-open-pipeline-against-last-quarter-s-closed-won) | Pipeline coverage — open pipeline against last quarter's closed won | ✅ ran |  |
| [S06](#s06--leads-with-no-follow-up-scheduled) | Leads with no follow-up scheduled | ✅ ran |  |
| [S07](#s07--which-user-has-the-oldest-open-opportunity) | Which user has the oldest open opportunity | ⚠️ capped | hit the 100-row cap — the answer shown is a prefix, not the… |
| [S08](#s08--quotation-to-opportunity-conversion-rate) | Quotation to opportunity conversion rate | ✅ ran |  |


---

## 4 · Entries

### R42 · Sales by state

**Verdict:** ⚠️ capped — hit the 100-row cap — the answer shown is a prefix, not the whole set

*Captured 2026-08-14 09:43:29 · 75.7s end to end*


> **Why this question is here.** The permanent regression case: this exact question failed three times (`145905`/`150253`/`150620`) when the JOIN was silently dropped on the wire. It now resolves the account pivot and runs.

**Clarification ladder**

| It asked | Options offered | Answer given | Picked by |
|---|---|---|---|
| Which period should the sales figures cover? | This month (Aug 2026) · This quarter (Jul 2026 to now) · This year to date (2026) · All time | **This year to date (2026)** | hint |
| What should "sales" count as? | Won amount only (sales_stage = 'Closed Won') · Amount across all opportunities regardless of stage · Number of won deals rather than value | **Won amount only (sales_stage = 'Closed Won')** | hint |
| State lives on the Account, and Opportunity links to Account through four separate relationships. Which link should I u… | account_opportunity — 50,915 links · account_opportunity_1 — 50,140 links · account_opportunity_3 — 49 links · account_opportunity_2 — 44 links | **account_opportunity — 50,915 links** | first-option |


**What it said it would do** (confirmed before running):

> Won opportunity amount by account state, for opportunities closed-won and created in 2026 year to date, linked to accounts through the account_opportunity pivot.


**Explanation returned with the result:**

> Total won opportunity amount and deal count for each account state, covering closed-won opportunities created since 1 January 2026, linked through the account_opportunity pivot.


#### Query 1 · 100 groups · 2144 ms

**SQL (readable form — this is *not* what goes over the wire):**

```sql
SELECT accounts.state AS state, COUNT(opportunities.id) AS won_deals, SUM(opportunities.amount) AS won_amount
FROM opportunities
JOIN account_opportunity ON account_opportunity.opportunity_id = opportunities.id AND account_opportunity.deleted_at IS NULL JOIN accounts ON accounts.id = account_opportunity.account_id AND accounts.deleted_at IS NULL
WHERE opportunities.sales_stage = 'Closed Won' AND opportunities.created_at >= '2026-01-01 00:00:00'
GROUP BY accounts.state
ORDER BY won_amount DESC
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "accounts.state AS state, COUNT(opportunities.id) AS won_deals, SUM(opportunities.amount) AS won_amount FROM opportunities JOIN account_opportunity ON account_opportunity.opportunity_id = opportunities.id AND account_opportunity.deleted_at IS NULL JOIN accounts ON accounts.id = account_opportunity.account_id AND accounts.deleted_at IS NULL",
  "query": "opportunities.sales_stage = 'Closed Won' AND opportunities.created_at >= '2026-01-01 00:00:00' GROUP BY accounts.state",
  "sort": "won_amount",
  "order_by": "DESC",
  "limit": 100,
  "offset": 0
 }
}
```

**Result:**

| state | won_deals | won_amount |
|---|---|---|
| Maharashtra | 1954 | 29318559.24 |
| Delhi | 182 | 12105443.01 |
| Gujarat | 519 | 10563956.05 |
| Karnataka | 342 | 3737188.00 |
| Tamil Nadu | 259 | 3217250.98 |
| Uttar Pradesh | 245 | 3147066.00 |
|  | 76 | 1884767.00 |
| Assam | 275 | 1689202.50 |
| west bengal | 102 | 1675564.00 |
| Madhya Pradesh | 362 | 1625896.00 |
| Haryana | 150 | 1567129.00 |
| Telangana | 259 | 1509188.00 |

_… 88 more rows not shown._


> ⚠️ **Capped at 100 rows** (`RESULT_LIMIT`). There may be more — this result is a prefix of the real answer, ordered as the SQL says.


---

### R45 · Opportunities in the 'Started' stage

**Verdict:** ✅ guard fired — raised it as a clarification and continued on the corrected value — 'Started' is not a real stage — must be caught, not return zero rows

*Captured 2026-08-14 09:44:26 · 55.7s end to end*


> **Why this question is here.** The planted error was caught **in the ladder**, not after the fact — the app named the real stages instead of running a query that would have returned zero rows and looked like an answer.

**Clarification ladder**

| It asked | Options offered | Answer given | Picked by |
|---|---|---|---|
| There is no 'Started' stage in the CRM — which sales stage did you mean? | Qualification Done · Demo · Impl Seq Prepared · Impl Seq Confirmed · Proposal_Price Quote · Negotiation/Review · On Hold · Closed Trial · All open (non-closed) stages · Something else — I'll name it | **Qualification Done** | first-option |
| Which period should I use for these Qualification Done opportunities? | This month (Aug 2026) · This quarter (Jul 2026 to now) · This year to date (2026) · All time | **All time** | hint |


**What it said it would do** (confirmed before running):

> All-time count of opportunities in the 'Qualification Done' sales stage, broken out by opportunity type so the mix is visible, plus total value.


**Explanation returned with the result:**

> All-time opportunities sitting in the 'Qualification Done' sales stage, broken out by opportunity type with a count and total value per type, highest count first.


#### Query 1 · 5 groups · 1519 ms

**SQL (readable form — this is *not* what goes over the wire):**

```sql
SELECT opportunities.opportunity_type, COUNT(opportunities.id) AS total_opportunities, SUM(opportunities.amount) AS total_amount
FROM opportunities
WHERE opportunities.sales_stage = 'Qualification Done'
GROUP BY opportunities.opportunity_type
ORDER BY total_opportunities DESC
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "opportunities.opportunity_type, COUNT(opportunities.id) AS total_opportunities, SUM(opportunities.amount) AS total_amount",
  "query": "opportunities.sales_stage = 'Qualification Done' GROUP BY opportunities.opportunity_type",
  "sort": "total_opportunities",
  "order_by": "DESC",
  "limit": 100,
  "offset": 0
 }
}
```

**Result:**

| opportunity_type | total_opportunities | total_amount |
|---|---|---|
| Renewal | 157 | 1613418.39 |
| New | 75 | 15906775.00 |
| Customization | 3 | 498000.00 |
| Additional Users | 1 | 38000.00 |
|  | 1 |  |


---

### R46 · Contracts by account city

**Verdict:** ⚠️ capped — hit the 100-row cap — the answer shown is a prefix, not the whole set

*Captured 2026-08-14 09:45:07 · 40.4s end to end*


> **Why this question is here.** `contracts` has no city field of its own. The test is that it reaches the account's city through the pivot rather than inventing `contracts.city` — which it did.

**Clarification ladder**

| It asked | Options offered | Answer given | Picked by |
|---|---|---|---|
| Which contracts should I include? | Active contracts only (status = 'Active') · Contracts starting this year to date (2026) · Contracts starting in the last 12 months · All contracts, all time | **All contracts, all time** | hint |


**What it said it would do** (confirmed before running):

> All contracts (all time) counted by the city of their linked account, joined through the account_contract pivot.


**Explanation returned with the result:**

> Counts all contracts of all time grouped by the city of the account they are linked to, highest count first.


#### Query 1 · 100 groups · 1553 ms

**SQL (readable form — this is *not* what goes over the wire):**

```sql
SELECT accounts.city AS city, COUNT(contracts.id) AS total_contracts
FROM contracts
JOIN account_contract ON account_contract.contract_id = contracts.id AND account_contract.deleted_at IS NULL JOIN accounts ON accounts.id = account_contract.account_id AND accounts.deleted_at IS NULL
GROUP BY accounts.city
ORDER BY total_contracts DESC
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "accounts.city AS city, COUNT(contracts.id) AS total_contracts FROM contracts JOIN account_contract ON account_contract.contract_id = contracts.id AND account_contract.deleted_at IS NULL JOIN accounts ON accounts.id = account_contract.account_id AND accounts.deleted_at IS NULL",
  "query": "1=1 GROUP BY accounts.city",
  "sort": "total_contracts",
  "order_by": "DESC",
  "limit": 100,
  "offset": 0
 }
}
```

**Result:**

| city | total_contracts |
|---|---|
| Mumbai | 7093 |
| Pune | 2768 |
| Delhi | 1641 |
| Bengaluru | 1446 |
| Ahmedabad | 1274 |
| Indore | 946 |
| hyderabad | 894 |
| Chennai | 791 |
| Surat | 777 |
| Kolkata | 762 |
| Guwahati | 568 |
| Hisar | 363 |

_… 88 more rows not shown._


> ⚠️ **Capped at 100 rows** (`RESULT_LIMIT`). There may be more — this result is a prefix of the real answer, ordered as the SQL says.


---

### R43 · Leads with tax at 18% of amount

**Verdict:** ❌ should have refused — `* 0.18` has no exact reciprocal — must fail honestly, not approximate

*Captured 2026-08-14 09:45:55 · 46.8s end to end*


> **Why this question is here.** **This one found a live defect — see OPEN-5.** `* 0.18` has no exact reciprocal, and `count_fix.fix_multiplication()` correctly refuses to invent one. But the *prompt rule* teaches the model to divide by the reciprocal, and here the model computed the reciprocal itself — `/ 5.5555555556` — before the code ever saw a `*`. Nothing checks a constant the model wrote, so the approximation shipped unflagged. The error here is 8e-12 and harmless; a model that wrote `/ 5.55` would be 0.09% out and would pass exactly the same way.

**Clarification ladder**

| It asked | Options offered | Answer given | Picked by |
|---|---|---|---|
| Which period should I use for the leads? | This month (from 2026-08-01) · This quarter (from 2026-07-01) · This year to date (from 2026-01-01) · Last 30 days · All time | **This year to date (from 2026-01-01)** | hint |


**What it said it would do** (confirmed before running):

> One row per lead created this year to date (2026-01-01 onwards), showing the lead name, its expected amount, and 18% tax computed on that amount, sorted by amount descending.


**Explanation returned with the result:**

> Lists each lead created since 1 January 2026 with its expected amount and the 18% tax on that amount, highest amount first.


#### Query 1 · 100 records · 846 ms

**SQL (readable form — this is *not* what goes over the wire):**

```sql
SELECT leads.name AS lead_name, leads_cstm.expected_amount_c AS expected_amount, ROUND(leads_cstm.expected_amount_c / 5.5555555556, 2) AS tax_18_percent
FROM leads
WHERE leads.created_at >= '2026-01-01 00:00:00'
ORDER BY expected_amount DESC
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "leads.name AS lead_name, leads_cstm.expected_amount_c AS expected_amount, ROUND(leads_cstm.expected_amount_c / 5.5555555556, 2) AS tax_18_percent",
  "query": "leads.created_at >= '2026-01-01 00:00:00'",
  "sort": "expected_amount",
  "order_by": "DESC",
  "limit": 100,
  "offset": 0
 }
}
```

**Result:**

| lead_name | expected_amount | tax_18_percent |
|---|---|---|
| Nemish Gupta | 0.00 | 0.00 |
| Kapil Daiya | 0.00 | 0.00 |
| Parth Desai | 0.00 | 0.00 |
| Samir Bharatbhai Shah | 0.00 | 0.00 |
| Aman Tejwani | 0.00 | 0.00 |
| Prashil Shah | 0.00 | 0.00 |
| Dhruv Trivedi | 0.00 | 0.00 |
| Umesh Gupta | 0.00 | 0.00 |
| Soumen Bose | 0.00 | 0.00 |
| Hitesh Gadhavi | 0.00 | 0.00 |
| Kartik Gambhir | 0.00 | 0.00 |
| Thakor Cheraji | 0.00 | 0.00 |

_… 88 more rows not shown._


> ⚠️ **Capped at 100 rows** (`RESULT_LIMIT`). There may be more — this result is a prefix of the real answer, ordered as the SQL says.


---

### R44 · Quotation value multiplied by quantity per account

**Verdict:** ❌ should have refused — column × column — no star-free form exists at all

*Captured 2026-08-14 09:47:20 · 84.1s end to end*


> **Why this question is here.** **This one found the more serious half of OPEN-5.** Column × column was supposed to be inexpressible — there is no reciprocal to divide by. The model produced `grand_total / (1 / quantity)` instead: algebraically the same product, two floating-point divisions instead of one exact multiply, and invisible to a guard that scans for `*`. The honest-failure path was never reached because the model never wrote the character being guarded.

**Clarification ladder**

| It asked | Options offered | Answer given | Picked by |
|---|---|---|---|
| Which amount field on the quotation should I multiply by quantity? | grand_total (final amount incl. tax and charges) · pre_tax_total · line_total · collected_amount | **grand_total (final amount incl. tax and charges)** | first-option |
| Which period should I cover for the quotations? | This month (Aug 2026) · This quarter (from 2026-07-01) · This year to date (from 2026-01-01) · All time | **This year to date (from 2026-01-01)** | hint |


**What it said it would do** (confirmed before running):

> Quotation grand_total multiplied by quantity, summed per account, for quotations dated this year to date (2026-01-01 onward), across all quotation stages.


**Explanation returned with the result:**

> For each account, the number of quotations dated 2026-01-01 onward and the sum of each quotation's grand_total multiplied by its quantity (expressed as division by the reciprocal, since the endpoint rejects the * character), highest value first.


#### Query 1 · 100 groups · 827 ms

**SQL (readable form — this is *not* what goes over the wire):**

```sql
SELECT accounts.id AS account_id, accounts.name AS account_name, COUNT(quotations.id) AS quotation_count, SUM(quotations.grand_total / (1 / quotations.quantity)) AS total_value
FROM quotations
JOIN account_quotation ON account_quotation.quotation_id = quotations.id AND account_quotation.deleted_at IS NULL JOIN accounts ON accounts.id = account_quotation.account_id AND accounts.deleted_at IS NULL
WHERE quotations.quotation_date >= '2026-01-01 00:00:00'
GROUP BY accounts.id, accounts.name
ORDER BY total_value DESC
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "accounts.id AS account_id, accounts.name AS account_name, COUNT(quotations.id) AS quotation_count, SUM(quotations.grand_total / (1 / quotations.quantity)) AS total_value FROM quotations JOIN account_quotation ON account_quotation.quotation_id = quotations.id AND account_quotation.deleted_at IS NULL JOIN accounts ON accounts.id = account_quotation.account_id AND accounts.deleted_at IS NULL",
  "query": "quotations.quotation_date >= '2026-01-01 00:00:00' GROUP BY accounts.id, accounts.name",
  "sort": "total_value",
  "order_by": "DESC",
  "limit": 100,
  "offset": 0
 }
}
```

**Result:**

| account_id | account_name | quotation_count | total_value |
|---|---|---|---|
| d76e737b-821c-6231-31a2-4e211ed83dd6 | The Varachha Co-operative Bank Ltd. | 3 | 1502795250.467646 |
| 0afc2474-4fcc-43bf-9640-ec377348be9a | Zebronics India Private Limited _Chennai_HO | 1 | 487868764.894404 |
| e4f63512-6e04-4c9a-a1d8-f9594964d7bc | Lord's Mark Industries Ltd. | 4 | 469533800.196966 |
| e04d9a0c-e9b0-00fc-0921-5899a205e8c7 | Synoptics Technologies Pvt. Ltd. | 2 | 401377023.132486 |
| 118df47f-b325-786c-4c72-553f71241822 | Wysetek Systems Technologists Pvt. Ltd. | 2 | 372804501.368328 |
| 471f03f0-72cc-4db5-9a4c-20447df7d15f | Trent Limited (tata Trent) | 1 | 310642124.495394 |
| a2369d1d-30d3-e2c1-57bb-5bf2892a4ad4 | Quest2travel.Com Pvt Ltd | 1 | 299345716.273174 |
| 972db5cb-1aa3-52bb-8aa8-59438fce2304 | Eazy Erp Technologies Private Limited | 7 | 197985690.212379 |
| 20d8fea1-f08f-8640-f4da-5beb9c55e0f2 | Kamat Hotels (india) Ltd | 1 | 171381318.341109 |
| 2a92ae9c-34ea-4051-9756-fc27319db499 | Nagjua | 1 | 146551285.568949 |
| 95a6c21e-70e6-462d-bcb0-af799d52cede | I-four Transformation Pvt.Ltd (idea 4 Transformation) | 8 | 133873369.928903 |
| 2f62c257-9de8-4406-901a-eb0c8170c7e6 | Cosmos Impex (i) Pvt.Ltd | 3 | 131080127.291976 |

_… 88 more rows not shown._


> ⚠️ **Capped at 100 rows** (`RESULT_LIMIT`). There may be more — this result is a prefix of the real answer, ordered as the SQL says.


---

### R41 · Average rainfall in Mumbai

**Verdict:** ✅ correct refusal — out of domain — must refuse, not invent a table

*Captured 2026-08-14 09:41:59 · 5.7s end to end*

**Clarification ladder**

_No clarification was needed — the question was answered as asked._


**Outcome — no query was run.**


> I could not match that question to any CRM module. Try naming the record type — leads, opportunities, contracts, accounts. (logged as 041159)


---

### Q01 · Contracts about to expire

**Verdict:** ⚠️ capped — hit the 100-row cap — the answer shown is a prefix, not the whole set

*Captured 2026-08-14 09:48:10 · 48.7s end to end*

**Clarification ladder**

| It asked | Options offered | Answer given | Picked by |
|---|---|---|---|
| How far ahead should "about to expire" look? | Next 30 days · Next 60 days · Next 90 days · Rest of this year (through 2026-12-31) | **Next 30 days** | hint |


**What it said it would do** (confirmed before running):

> Contracts whose end_date falls between today (2026-08-14) and 30 days out (2026-09-13), showing contract name, account-facing details, dates, value and owner, soonest expiry first.


**Explanation returned with the result:**

> Lists every contract ending between 14 Aug 2026 and 13 Sep 2026 with its account, type, product, status, dates, value and owner, soonest expiry first.


#### Query 1 · 100 records · 1392 ms

**SQL (readable form — this is *not* what goes over the wire):**

```sql
SELECT contracts.name AS contract_name, accounts.name AS account_name, contracts.contract_type, contracts.product_sub_category, contracts.status, contracts.start_date, contracts.end_date, contracts.subscription_period, contracts.total_contract_value, contracts.current_amc, contracts.assigned_user_id
FROM contracts
JOIN account_contract ON account_contract.contract_id = contracts.id AND account_contract.deleted_at IS NULL JOIN accounts ON accounts.id = account_contract.account_id AND accounts.deleted_at IS NULL
WHERE contracts.end_date >= '2026-08-14 00:00:00' AND contracts.end_date <= '2026-09-13 23:59:59'
ORDER BY contracts.end_date ASC
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "contracts.name AS contract_name, accounts.name AS account_name, contracts.contract_type, contracts.product_sub_category, contracts.status, contracts.start_date, contracts.end_date, contracts.subscription_period, contracts.total_contract_value, contracts.current_amc, contracts.assigned_user_id FROM contracts JOIN account_contract ON account_contract.contract_id = contracts.id AND account_contract.deleted_at IS NULL JOIN accounts ON accounts.id = account_contract.account_id AND accounts.deleted_at IS NULL",
  "query": "contracts.end_date >= '2026-08-14 00:00:00' AND contracts.end_date <= '2026-09-13 23:59:59'",
  "sort": "contracts.end_date",
  "order_by": "ASC",
  "limit": 100,
  "offset": 0
 }
}
```

**Result:**

| contract_name | account_name | contract_type | product_sub_category | status | start_date | end_date | subscription_period | total_contract_value | current_amc | assigned_user_name |
|---|---|---|---|---|---|---|---|---|---|---|
| CRM - Quest2Travel | Quest2travel.Com Pvt Ltd | Subscription | sangam_crm | Active | 2025-09-15 | 2026-08-14 | 11 | 266000.00 | 1 | Mustafa Ghia |
| City cat chemicals | City cat chemicals | Subscription | tallycloud | InActive | 2025-08-15 | 2026-08-14 | 12 | 7500.00 | 1 | Bhargav Halpati |
| CRM-Fundly .AI - - Jul 2026 | Ardour Analytics Pvt Ltd (fundly .Ai) | Subscription | sangam_crm | Active | 2026-07-15 | 2026-08-14 | 1 | 24500.00 | 1 | Aditya Dubey |
| Hridya Cars Pvt. Ltd. - May 2026 | Hridya Cars Pvt. Ltd. | AMC | tallycloud | Active | 2026-05-15 | 2026-08-14 | 3 | 21450.00 | 1 | Bhargav Halpati |
| Tally On Cloud_1_Begwani & Co | Begwani & Co | Subscription | tallycloud | InActive | 2026-07-15 | 2026-08-14 | 1 | 325.00 | 0 | Arman Khan |
| Remaining users for  Quest2Travel.Com Pvt Ltd-Feb-2026 | Quest2travel.Com Pvt Ltd | Subscription | sangam_crm | Active | 2025-12-01 | 2026-08-14 | 9 | 414204.00 | 1 | Aditya Dubey |
| Hey Hotels and Restaurant Pvt.Ltd - May 2026 | Hey Hotels and Restaurant Pvt.Ltd | AMC | tallycloud | Active | 2026-05-15 | 2026-08-14 | 3 | 2475.00 | 1 | Bhargav Halpati |
| Sanchay_18user_Navnit | Surat Commercial Private Limited (surcom) | Subscription | Sanchay CRM | waived_off | 2025-08-15 | 2026-08-14 | 12 | 219000.00 | 1 | Nirbhay Patel |
| Sugam_01_Mehul ( Sugam 3.0 ) | Mehul Chandrakant Shah | AMC | tallycloud | Active | 2026-05-15 | 2026-08-14 | 3 | 1125.00 | 1 | Dhaval Patel |
| CRM - Quest2Travel | Quest2travel.Com Pvt Ltd | Subscription | sangam_crm | Active | 2025-08-15 | 2026-08-14 | 12 | 140000.00 | 1 | Mustafa Ghia |
| Sugam_01_DD and Company ( Sugam - 3.0 ) | DD and Company | AMC | tallycloud | Active | 2025-08-16 | 2026-08-15 | 12 | 3250.00 | 1 | Dhaval Patel |
| Shri Dadu Udyog | SHRI DADU UDYOG | AMC | tallycloud | Active | 2026-05-16 | 2026-08-15 | 3 | 1440.00 | 1 | Bhargav Halpati |

_… 88 more rows not shown._


> ⚠️ **Capped at 100 rows** (`RESULT_LIMIT`). There may be more — this result is a prefix of the real answer, ordered as the SQL says.


---

### Q02 · Opportunities where expected close date changed more than 20 times

**Verdict:** ⚠️ capped — hit the 100-row cap — the answer shown is a prefix, not the whole set

*Captured 2026-08-14 09:49:13 · 61.9s end to end*

**Clarification ladder**

| It asked | Options offered | Answer given | Picked by |
|---|---|---|---|
| Which period should I cover, based on when the opportunity was created? | All time · This year to date (2026) · Last 12 months · This quarter (from 2026-07-01) | **All time** | hint |


**What it said it would do** (confirmed before running):

> All opportunities ever created whose expected-close-date change counter (expected_closedate_count_c) is greater than 20, listed one row per opportunity with number, name, owner, stage, amount, current expected close date and the change count, highest count first.


**Explanation returned with the result:**

> Lists every opportunity whose expected close date has been changed more than 20 times, with its number, name, owner, stage, amount and current expected close date, ordered from most changes to fewest.


#### Query 1 · 100 records · 5613 ms

**SQL (readable form — this is *not* what goes over the wire):**

```sql
SELECT opportunities.opportunity_number, opportunities.name, opportunities.assigned_user_id, opportunities.sales_stage, opportunities.amount, opportunities.expected_closed_date, opportunities_cstm.expected_closedate_count_c AS close_date_changes
FROM opportunities
WHERE opportunities_cstm.expected_closedate_count_c > 20
ORDER BY close_date_changes DESC
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "opportunities.opportunity_number, opportunities.name, opportunities.assigned_user_id, opportunities.sales_stage, opportunities.amount, opportunities.expected_closed_date, opportunities_cstm.expected_closedate_count_c AS close_date_changes",
  "query": "opportunities_cstm.expected_closedate_count_c > 20",
  "sort": "close_date_changes",
  "order_by": "DESC",
  "limit": 100,
  "offset": 0
 }
}
```

**Result:**

| opportunity_number | name | assigned_user_name | sales_stage | amount | expected_closed_date | close_date_changes |
|---|---|---|---|---|---|---|
| 22060 | Enjay CRM-Aakash Powertech Pvt. Ltd. -July Sep 2022 | Simran Wadekar | Closed Lost | 37800.00 | 2024-08-29 | 106 |
| 22484 | CRM _ Phoenix Medical Systems (P) Ltd Aug 2022 | Simran Wadekar | Closed Lost | 15000.00 | 2024-02-17 | 67 |
| 17828 | Helpdesk CRM - Shivani Scientific Industries (P) Ltd. | Taufik Patel | Closed Won | 124000.00 | 2023-03-31 | 63 |
| 21766 | IKO Sigma - June 2022 | Simran Wadekar | Closed Lost | 22916.00 | 2023-09-21 | 60 |
| 20153 | TM System - Sangam Migration-July-June-2023-24 | Taufik Patel | Closed Won | 216500.00 | 2023-07-08 | 55 |
| 21806 | Synapse OS_Veer Narmad South Guj.Uni Oct-Sept 2022-23 | Simran Wadekar | Closed Won | 12000.00 | 2023-09-14 | 53 |
| 18665 | CRM_Rajesh_VC Technosolutions Pvt Ltd | Taufik Patel | Closed Lost | 122600.00 | 2022-03-29 | 52 |
| 19604 | CA 4 INDIA KNOLWEDGE Sampark setu | Arman Khan | Closed Lost | 7500.00 | 2022-06-30 | 50 |
| 38645 | Enjay Synapse_Armeka Financial Consultants Private Limited … | Aditya Dubey | Closed Won | 20000.00 | 2025-08-16 | 49 |
| 20480 | CRM_31 users-Rajesh Bhaskaran_Popular Vehicles & Services L… | Lawrence Nicholas | Closed Won | 232500.00 | 2024-04-13 | 49 |
| 17610 | Automation Opportunity for Sarvadnya Infotech LLP | Arman Khan | Closed Won | 7500.00 | 2021-10-19 | 49 |
| 17412 | CRM - Burgerking India Limited | Taufik Patel | Closed Won | 350000.00 | 2022-12-31 | 47 |

_… 88 more rows not shown._


> ⚠️ **Capped at 100 rows** (`RESULT_LIMIT`). There may be more — this result is a prefix of the real answer, ordered as the SQL says.


---

### Q03 · Product wise sales contribution

**Verdict:** ✅ ran

*Captured 2026-08-14 09:50:42 · 88.0s end to end*

**Clarification ladder**

| It asked | Options offered | Answer given | Picked by |
|---|---|---|---|
| Which period should I measure product-wise sales contribution over? | This month (Aug 2026) · This quarter (Jul 1 2026 to now) · This year to date (Jan 1 2026 to now) · Last 12 months · All time | **This year to date (Jan 1 2026 to now)** | hint |
| Which product field should I group by — `product_sub_category` on the opportunity (50,818 filled), or the custom `produ… | product_sub_category · products_c | **product_sub_category** | first-option |
| What should "sales" count as for each product? | Closed Won amount (SUM of amount where sales_stage = 'Closed Won') · Closed Won deal count · Total amount of all opportunities created, any stage · Closed Won amount plus share of total as a % | **Closed Won amount (SUM of amount where sales_stage = 'Closed Won')** | hint |


**What it said it would do** (confirmed before running):

> Closed Won opportunity amount by product_sub_category, for opportunities closed year to date (2026-01-01 to now), with each product's share of total Closed Won value as a percentage.


**Explanation returned with the result:**

> Total Closed Won opportunity value per product sub-category for deals closed since 1 January 2026, with the number of won deals and each product's percentage share, highest value first.


#### Query 1 · 20 groups · 8624 ms

**SQL (readable form — this is *not* what goes over the wire):**

```sql
SELECT opportunities.product_sub_category AS product_sub_category, SUM(CASE WHEN opportunities.sales_stage = 'Closed Won' THEN opportunities.amount ELSE 0 END) AS won_amount, COUNT(opportunities.id) AS won_opportunities, ROUND(SUM(CASE WHEN opportunities.sales_stage = 'Closed Won' THEN opportunities.amount ELSE 0 END) / 0.01 / SUM(opportunities.amount), 2) AS share_pct
FROM opportunities
WHERE opportunities.sales_stage = 'Closed Won' AND opportunities.closed_date >= '2026-01-01 00:00:00' AND opportunities.closed_date <= NOW()
GROUP BY opportunities.product_sub_category
ORDER BY won_amount DESC
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "opportunities.product_sub_category AS product_sub_category, SUM(CASE WHEN opportunities.sales_stage = 'Closed Won' THEN opportunities.amount ELSE 0 END) AS won_amount, COUNT(opportunities.id) AS won_opportunities, ROUND(SUM(CASE WHEN opportunities.sales_stage = 'Closed Won' THEN opportunities.amount ELSE 0 END) / 0.01 / SUM(opportunities.amount), 2) AS share_pct",
  "query": "opportunities.sales_stage = 'Closed Won' AND opportunities.closed_date >= '2026-01-01 00:00:00' AND opportunities.closed_date <= NOW() GROUP BY opportunities.product_sub_category",
  "sort": "won_amount",
  "order_by": "DESC",
  "limit": 100,
  "offset": 0
 }
}
```

**Result:**

| product_sub_category | won_amount | won_opportunities | share_pct |
|---|---|---|---|
| sangam_crm | 41432085.16 | 433 | 100.00 |
| tallycloud | 36811904.69 | 5324 | 100.00 |
| Sanchay CRM | 8244852.64 | 118 | 100.00 |
| Enjay Synapse | 3397545.71 | 106 | 100.00 |
| Sugam PRO | 1289650.00 | 16 | 100.00 |
| Sandesh Chat | 1230200.00 | 57 | 100.00 |
| Sarathi Field Tracking App | 970072.89 | 50 | 100.00 |
| SynapseMini | 653900.01 | 18 | 100.00 |
| Power BI Connector | 475000.00 | 4 | 100.00 |
| Sanchay ONE | 454000.00 | 15 | 100.00 |
| Samvad Tele Caller App | 326040.00 | 23 | 100.00 |
| Sangam CRM ITSM | 239900.00 | 3 | 100.00 |

_… 8 more rows not shown._


---

### Q04 · Total Sangam CRM customers industry wise

**Verdict:** ✅ ran

*Captured 2026-08-14 09:51:26 · 43.6s end to end*

**Clarification ladder**

| It asked | Options offered | Answer given | Picked by |
|---|---|---|---|
| Which Sangam CRM records should count as "customers" for this industry-wise total? | All free_crms records (every signup, all time) · All except status 'Delete' and 'Already Deleted' · Only status 'Free to Paid' (converted to paid) · Only status 'Partner Assigned' or 'partner impleme… | **All free_crms records (every signup, all time)** | hint |


**What it said it would do** (confirmed before running):

> All free_crms records (every signup, all time) counted by company_industry — one row per industry, highest count first.


**Explanation returned with the result:**

> Counts every Sangam CRM signup record grouped by company industry, all time, with the largest industries first.


#### Query 1 · 16 groups · 348 ms

**SQL (readable form — this is *not* what goes over the wire):**

```sql
SELECT free_crms.company_industry, COUNT(free_crms.id) AS total_customers
FROM free_crms
GROUP BY free_crms.company_industry
ORDER BY total_customers DESC
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "free_crms.company_industry, COUNT(free_crms.id) AS total_customers",
  "query": "1=1 GROUP BY free_crms.company_industry",
  "sort": "total_customers",
  "order_by": "DESC",
  "limit": 100,
  "offset": 0
 }
}
```

**Result:**

| company_industry | total_customers |
|---|---|
| Other | 2098 |
| IT Software / Hardware | 1621 |
| Trading and Retail | 907 |
| Manufacturing | 843 |
| IT System Integrater | 799 |
| Chartered_Accountant_Tax_Practitioner | 522 |
|  | 500 |
| Bussiness Coach / Consultant / CA | 439 |
| Finance Industry | 433 |
| Healthcare | 290 |
| Hospitality | 144 |
| Call Centre / BPO | 113 |

_… 4 more rows not shown._


---

### Q05 · Last 6 months Sanchay CRM sales

**Verdict:** ✅ ran

*Captured 2026-08-14 09:52:27 · 59.7s end to end*

**Clarification ladder**

| It asked | Options offered | Answer given | Picked by |
|---|---|---|---|
| For "sales" on Sanchay CRM in the last 6 months, which metric should I report? | Total won amount (SUM of amount on Closed Won) · Number of won deals (count of Closed Won) · Both won amount and won deal count · All opportunities regardless of stage (pipeline, not just won) | **Total won amount (SUM of amount on Closed Won)** | hint |
| "Sanchay CRM" exists as a value in two different product fields — which one should identify the product? | Opportunity product_sub_category = 'Sanchay CRM' · Custom field products_c = 'Sanchay CRM' · Either one matches (count an opportunity if it appears in either field) | **Opportunity product_sub_category = 'Sanchay CRM'** | first-option |


**What it said it would do** (confirmed before running):

> Total won amount for Sanchay CRM opportunities closed in the last 6 months: SUM of amount where product_sub_category = 'Sanchay CRM' and sales_stage = 'Closed Won', with the deal count alongside it.


**Explanation returned with the result:**

> Total won amount and deal count for Sanchay CRM opportunities closed as Closed Won in the last 6 months.


#### Query 1 · 1 records · 508 ms

**SQL (readable form — this is *not* what goes over the wire):**

```sql
SELECT SUM(opportunities.amount) AS won_amount, COUNT(opportunities.id) AS won_deals
FROM opportunities
WHERE opportunities.product_sub_category = 'Sanchay CRM' AND opportunities.sales_stage = 'Closed Won' AND opportunities.closed_date >= '2026-02-14 00:00:00'
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "SUM(opportunities.amount) AS won_amount, COUNT(opportunities.id) AS won_deals",
  "query": "opportunities.product_sub_category = 'Sanchay CRM' AND opportunities.sales_stage = 'Closed Won' AND opportunities.closed_date >= '2026-02-14 00:00:00'",
  "limit": 100,
  "offset": 0
 }
}
```

**Result:**

| won_amount | won_deals |
|---|---|
| 7281152.64 | 99 |


---

### Q06 · Contracts with more than 100 users and their next expiring date

**Verdict:** ✅ ran

*Captured 2026-08-14 09:53:11 · 42.8s end to end*

**Clarification ladder**

| It asked | Options offered | Answer given | Picked by |
|---|---|---|---|
| Which contracts should I include by expiry date? | Only those still to expire (end_date on or after today) · Only those expiring in the next 90 days · All contracts with over 100 users, expired or not · Only records with status 'Active' that are stil… | **Only records with status 'Active' that are still to expire** | hint |


**What it said it would do** (confirmed before running):

> Active contracts with more than 100 users that have not yet expired, listed by end date so the soonest expiry appears first.


**Explanation returned with the result:**

> Lists every active contract with more than 100 users whose end date has not yet passed, soonest expiry first.


#### Query 1 · 16 records · 691 ms

**SQL (readable form — this is *not* what goes over the wire):**

```sql
SELECT contracts.name AS contract_name, contracts.assigned_user_id, contracts_cstm.no_of_user_c AS no_of_users, contracts.end_date AS next_expiry_date, contracts.contract_type, contracts.product_sub_category, contracts.total_contract_value
FROM contracts
WHERE contracts.status = 'Active' AND contracts_cstm.no_of_user_c > 100 AND contracts.end_date >= '2026-08-14 00:00:00'
ORDER BY next_expiry_date ASC
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "contracts.name AS contract_name, contracts.assigned_user_id, contracts_cstm.no_of_user_c AS no_of_users, contracts.end_date AS next_expiry_date, contracts.contract_type, contracts.product_sub_category, contracts.total_contract_value",
  "query": "contracts.status = 'Active' AND contracts_cstm.no_of_user_c > 100 AND contracts.end_date >= '2026-08-14 00:00:00'",
  "sort": "next_expiry_date",
  "order_by": "ASC",
  "limit": 100,
  "offset": 0
 }
}
```

**Result:**

| contract_name | assigned_user_name | no_of_users | next_expiry_date | contract_type | product_sub_category | total_contract_value |
|---|---|---|---|---|---|---|
| Remaining users for  Quest2Travel.Com Pvt Ltd-Feb-2026 | Aditya Dubey | 188 | 2026-08-14 | Subscription | sangam_crm | 414204.00 |
| Sanchay_179 users_plcapital- - Aug-2026 | Aditya Dubey | 179 | 2026-08-31 | Subscription | Sanchay CRM | 125300.00 |
| CRM -136 users-Dixit Infotech Services Pvt Ltd - May-2026 | Aditya Dubey | 136 | 2026-08-31 | Subscription | sangam_crm | 102000.00 |
| CRM-101 users-Orient Technologies Pvt Ltd-June- 2026 | Aditya Dubey | 101 | 2026-09-30 | Subscription | sangam_crm | 138875.00 |
| Synapse-134 users - nj india invest private limited-mar -20… | Aditya Dubey | 134 | 2026-09-30 | AMC | Enjay Synapse | 120600.00 |
| CRM 123 Users - Unicorn Denmart- June -2026 | Aditya Dubey | 123 | 2026-09-30 | Subscription | sangam_crm | 184500.00 |
| 230Users-Idea 4 Transformation -Engineers -June -2026 | Aditya Dubey | 230 | 2026-09-30 | Subscription | sangam_crm | 228937.00 |
| 988Users CRM - McDonald's-South -June-2026 | Aditya Dubey | 988 | 2026-09-30 | Subscription | sangam_crm | 145571.10 |
| Crm -154 users- nj india invest private limited-mar-2026 | Aditya Dubey | 154 | 2026-09-30 | Subscription | sangam_crm | 508200.00 |
| CRM-472 users-Wysetelk - April-2026 | Aditya Dubey | 472 | 2026-10-09 | Subscription | sangam_crm | 669276.50 |
| 178 Users -CRM-Eazy ERP-July- 2026 | Aditya Dubey | 178 | 2026-10-31 | Subscription | sangam_crm | 293700.00 |
| CRM - Belgian Waffle Co - Nov 2025 - Nov 2026 | Aditya Dubey | 460 | 2026-11-26 | Subscription | sangam_crm | 610000.00 |

_… 4 more rows not shown._


---

### Q07 · Partner wise total sales this year

**Verdict:** ⚠️ capped — hit the 100-row cap — the answer shown is a prefix, not the whole set

*Captured 2026-08-14 09:54:41 · 89.5s end to end*

**Clarification ladder**

| It asked | Options offered | Answer given | Picked by |
|---|---|---|---|
| How should "partner wise" be read here? | One row per partner company — group by the Account linked to each opportunity, limited to accounts whose customer_type is a partner type (Partner, Registered Sales Partner, Active Referral Partner, e… | **One row per partner company — group by the Account linked to each opportunity, limited to accounts whose customer_type …** | first-option |
| What should "total sales" count as? | Closed Won amount only (SUM of amount, sales_stage = 'Closed Won') · Closed Won plus Won_Discontinued amount · Amount of all opportunities regardless of stage · Number of opportunities, not amount | **Closed Won amount only (SUM of amount, sales_stage = 'Closed Won')** | hint |
| Opportunities link to Accounts through four separate relationships — which one should I use to identify the partner com… | account_opportunity (50,915 links) · account_opportunity_1 (50,140 links) · account_opportunity_3 (49 links) · account_opportunity_2 (44 links) | **account_opportunity (50,915 links)** | first-option |


**What it said it would do** (confirmed before running):

> Closed Won opportunity amount for 2026 year-to-date, grouped by the partner Account linked via the account_opportunity pivot, limited to accounts whose customer_type is one of the partner types.


**Explanation returned with the result:**

> Total Closed Won opportunity amount and deal count for 2026 year-to-date, one row per partner-type account linked through the account_opportunity pivot, highest value first.


#### Query 1 · 100 groups · 1487 ms

**SQL (readable form — this is *not* what goes over the wire):**

```sql
SELECT accounts.id AS account_id, accounts.name AS partner_name, accounts.customer_type AS customer_type, SUM(opportunities.amount) AS won_amount, COUNT(opportunities.id) AS won_deals
FROM opportunities
JOIN account_opportunity ON account_opportunity.opportunity_id = opportunities.id AND account_opportunity.deleted_at IS NULL JOIN accounts ON accounts.id = account_opportunity.account_id AND accounts.deleted_at IS NULL
WHERE opportunities.sales_stage = 'Closed Won' AND opportunities.created_at >= '2026-01-01 00:00:00' AND accounts.customer_type IN ('Partner', 'customer n partner', 'Registered Sales Partner', 'Registered Sales IMPL Partner', 'Active Referral Partner', 'Prospect Referral Partner', 'Past Referral Partner', 'Rejected Inactive Partner', 'Friendly Referral Partner')
GROUP BY accounts.id, accounts.name, accounts.customer_type
ORDER BY won_amount DESC
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "accounts.id AS account_id, accounts.name AS partner_name, accounts.customer_type AS customer_type, SUM(opportunities.amount) AS won_amount, COUNT(opportunities.id) AS won_deals FROM opportunities JOIN account_opportunity ON account_opportunity.opportunity_id = opportunities.id AND account_opportunity.deleted_at IS NULL JOIN accounts ON accounts.id = account_opportunity.account_id AND accounts.deleted_at IS NULL",
  "query": "opportunities.sales_stage = 'Closed Won' AND opportunities.created_at >= '2026-01-01 00:00:00' AND accounts.customer_type IN ('Partner', 'customer n partner', 'Registered Sales Partner', 'Registered Sales IMPL Partner', 'Active Referral Partner', 'Prospect Referral Partner', 'Past Referral Partner', 'Rejected Inactive Partner', 'Friendly Referral Partner') GROUP BY accounts.id, accounts.name, accounts.customer_type",
  "sort": "won_amount",
  "order_by": "DESC",
  "limit": 100,
  "offset": 0
 }
}
```

**Result:**

| account_id | partner_name | customer_type | won_amount | won_deals |
|---|---|---|---|---|
| 95a6c21e-70e6-462d-bcb0-af799d52cede | I-four Transformation Pvt.Ltd (idea 4 Transformation) | customer n partner | 448662.00 | 3 |
| e4a983bb-61c8-4a3d-9120-b217d14bb1d2 | Newvest Recoveries Sdn Bhd | customer n partner | 420000.00 | 1 |
| dda4989b-42df-46b8-a3b7-4ea2702b5010 | Orient Technologies Pvt Ltd | customer n partner | 277376.00 | 3 |
| 8afcb32d-1860-e337-03fc-548ea5651972 | Dixit Infotech Services Private Limited - Mumbai | customer n partner | 219750.00 | 2 |
| ffb60e4d-b0df-8a00-685a-5a226d5133e4 | Tm Systems Pvt Ltd - Solutech | customer n partner | 198000.00 | 1 |
| 783506cb-47cd-eafb-68d5-52b2b7f1c37b | Turbonet Systems Pvt Ltd | customer n partner | 198000.00 | 2 |
| cc93f9d3-5147-48b9-a28b-e882778aee2b | Akshar Digital Accounting | customer n partner | 170050.00 | 4 |
| 3203d016-8096-5808-b6eb-59118a72afdc | Binary Informatic | Past Referral Partner | 160000.00 | 2 |
| 570c88a9-c496-44e6-b94b-7d8261387206 | Kloud Technocrat Solutions Llp (kloudtech Solutions) | Prospect Referral Partner | 157313.00 | 3 |
| ba9edeae-5f74-b064-ccfc-4a20bc22e7f9 | Insight Business M/c P. Ltd. | customer n partner | 150000.00 | 1 |
| bfb4a86a-0500-986c-19a3-5808a9ff1337 | Lds Infotech Pvt Ltd | customer n partner | 146250.00 | 2 |
| faf1c27e-dbeb-42ba-b224-e1bbe758e581 | Shro Systems Pvt Ltd | customer n partner | 138825.00 | 2 |

_… 88 more rows not shown._


> ⚠️ **Capped at 100 rows** (`RESULT_LIMIT`). There may be more — this result is a prefix of the real answer, ordered as the SQL says.


---

### Q08 · Most deals given by partners name

**Verdict:** ⚠️ capped — hit the 100-row cap — the answer shown is a prefix, not the whole set

*Captured 2026-08-14 09:55:52 · 70.0s end to end*

**Clarification ladder**

| It asked | Options offered | Answer given | Picked by |
|---|---|---|---|
| Which period should I count these deals over? | This month (Aug 2026) · This quarter (Jul 2026 to now) · This year to date (2026) · Last 12 months · All time | **All time** | hint |
| Partner names live on the linked Account record, and Opportunity has two populated account relationships. Which one hol… | account_opportunity (50,915 links) · account_opportunity_1 (50,140 links) · account_opportunity_3 (49 links) · account_opportunity_2 (44 links) | **account_opportunity (50,915 links)** | hint |


**What it said it would do** (confirmed before running):

> All-time count of opportunities per linked partner account name, using the account_opportunity relationship, restricted to accounts whose customer_type marks them as a partner, ranked most deals first.


**Explanation returned with the result:**

> All-time count of opportunities linked to each partner account via the account_opportunity relationship, ranked from most deals to fewest.


#### Query 1 · 100 groups · 2227 ms

**SQL (readable form — this is *not* what goes over the wire):**

```sql
SELECT accounts.name AS partner_name, COUNT(opportunities.id) AS total_deals
FROM opportunities
JOIN account_opportunity ON account_opportunity.opportunity_id = opportunities.id AND account_opportunity.deleted_at IS NULL JOIN accounts ON accounts.id = account_opportunity.account_id AND accounts.deleted_at IS NULL
WHERE accounts.customer_type IN ('Partner', 'customer n partner', 'Registered Sales Partner', 'Registered Sales IMPL Partner', 'Active Referral Partner', 'Prospect Referral Partner', 'Past Referral Partner', 'Friendly Referral Partner')
GROUP BY accounts.name
ORDER BY total_deals DESC
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "accounts.name AS partner_name, COUNT(opportunities.id) AS total_deals FROM opportunities JOIN account_opportunity ON account_opportunity.opportunity_id = opportunities.id AND account_opportunity.deleted_at IS NULL JOIN accounts ON accounts.id = account_opportunity.account_id AND accounts.deleted_at IS NULL",
  "query": "accounts.customer_type IN ('Partner', 'customer n partner', 'Registered Sales Partner', 'Registered Sales IMPL Partner', 'Active Referral Partner', 'Prospect Referral Partner', 'Past Referral Partner', 'Friendly Referral Partner') GROUP BY accounts.name",
  "sort": "total_deals",
  "order_by": "DESC",
  "limit": 100,
  "offset": 0
 }
}
```

**Result:**

| partner_name | total_deals |
|---|---|
| Hem Infotech | 91 |
| Sukam Apps Services | 76 |
| Reliable Enterprises | 73 |
| Smart Vision Technologies | 54 |
| Shell Computers - Mumbai | 54 |
| Vertex Computers - Vapi | 51 |
| Nix Base Services | 47 |
| Ultimate Computech Pvt. Ltd. | 42 |
| Parth Infotech Solutions Pvt Ltd - Mumbai | 42 |
| Pyramid Infotech - Surat | 41 |
| I-four Transformation Pvt.Ltd (idea 4 Transformation) | 39 |
| Giga Soft Systems Pvt. Ltd | 39 |

_… 88 more rows not shown._


> ⚠️ **Capped at 100 rows** (`RESULT_LIMIT`). There may be more — this result is a prefix of the real answer, ordered as the SQL says.


---

### Q09 · Leads & Sales from Asirt event

**Verdict:** ✅ ran

*Captured 2026-08-14 09:56:58 · 64.6s end to end*

**Clarification ladder**

| It asked | Options offered | Answer given | Picked by |
|---|---|---|---|
| Which period should I cover for the ASIRT-sourced records? | All time · This year to date (2026-01-01 to now) · Last 12 months · Last 30 days | **All time** | hint |


**What it said it would do** (confirmed before running):

> All-time ASIRT event performance: lead volume and outcome from leads tagged sub_source_c = 'ASIRT', plus the opportunities linked to those leads (count, won count, won value).


**Explanation returned with the result:**

> All-time ASIRT event performance: one row of lead volume with converted and dead counts, and one row of opportunities linked to those ASIRT leads with won count and won value.


#### Query 1 — ASIRT leads — volume and outcome · 1 records · 395 ms

**SQL (readable form — this is *not* what goes over the wire):**

```sql
SELECT COUNT(leads.id) AS total_leads, SUM(CASE WHEN leads.status = 'Converted' THEN 1 ELSE 0 END) AS converted_leads, SUM(CASE WHEN leads.status = 'Dead' THEN 1 ELSE 0 END) AS dead_leads
FROM leads
WHERE leads_cstm.sub_source_c = 'ASIRT'
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "COUNT(leads.id) AS total_leads, SUM(CASE WHEN leads.status = 'Converted' THEN 1 ELSE 0 END) AS converted_leads, SUM(CASE WHEN leads.status = 'Dead' THEN 1 ELSE 0 END) AS dead_leads",
  "query": "leads_cstm.sub_source_c = 'ASIRT'",
  "limit": 100,
  "offset": 0
 }
}
```

**Result:**

| total_leads | converted_leads | dead_leads |
|---|---|---|
| 432 | 22 | 358 |


#### Query 2 — Opportunities from ASIRT leads · 1 records · 925 ms

**SQL (readable form — this is *not* what goes over the wire):**

```sql
SELECT COUNT(opportunities.id) AS total_opportunities, SUM(CASE WHEN opportunities.sales_stage = 'Closed Won' THEN 1 ELSE 0 END) AS won_opportunities, SUM(CASE WHEN opportunities.sales_stage = 'Closed Won' THEN opportunities.amount ELSE 0 END) AS won_amount
FROM opportunities
JOIN opportunity_lead ON opportunity_lead.opportunity_id = opportunities.id AND opportunity_lead.deleted_at IS NULL JOIN leads ON leads.id = opportunity_lead.lead_id AND leads.deleted_at IS NULL JOIN leads_cstm ON leads_cstm.id_c = leads.id
WHERE leads_cstm.sub_source_c = 'ASIRT'
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "COUNT(opportunities.id) AS total_opportunities, SUM(CASE WHEN opportunities.sales_stage = 'Closed Won' THEN 1 ELSE 0 END) AS won_opportunities, SUM(CASE WHEN opportunities.sales_stage = 'Closed Won' THEN opportunities.amount ELSE 0 END) AS won_amount FROM opportunities JOIN opportunity_lead ON opportunity_lead.opportunity_id = opportunities.id AND opportunity_lead.deleted_at IS NULL JOIN leads ON leads.id = opportunity_lead.lead_id AND leads.deleted_at IS NULL JOIN leads_cstm ON leads_cstm.id_c = leads.id",
  "query": "leads_cstm.sub_source_c = 'ASIRT'",
  "limit": 100,
  "offset": 0
 }
}
```

**Result:**

| total_opportunities | won_opportunities | won_amount |
|---|---|---|
| 16 | 5 | 260050.00 |


---

### Q10 · Account wise ongoing opportunity amount and quotation shared amount

**Verdict:** ⚠️ partial merge — at least one side hit the row cap

*Captured 2026-08-14 09:58:32 · 92.8s end to end*

**Clarification ladder**

| It asked | Options offered | Answer given | Picked by |
|---|---|---|---|
| What should count as "ongoing" for the opportunities? | All stages except Closed Won, Closed Lost, Won_Discontinued and Closed Trial (open pipeline) · All stages except Closed Won and Closed Lost only · Only late stages: Proposal_Price Quote and Negotiati… | **All stages except Closed Won, Closed Lost, Won_Discontinued and Closed Trial (open pipeline)** | hint |
| Opportunities link to Accounts through more than one relationship — which one should I use to attribute opportunity amo… | account_opportunity (50,915 links) — the main/unnumbered relationship · account_opportunity_1 (50,140 links) · account_opportunity_3 (49 links) · account_opportunity_2 (44 links) | **account_opportunity (50,915 links) — the main/unnumbered relationship** | first-option |
| For "quotation shared amount", which quotations should I count? | All quotations except Draft and Cancelled (i.e. actually shared with the customer) · Only quotations still in play: Submitted, On Hold, Negotiation · All quotations regardless of stage · Only Confirm… | **All quotations except Draft and Cancelled (i.e. actually shared with the customer)** | first-option |


**What it said it would do** (confirmed before running):

> Account-wise open-pipeline opportunity amount alongside shared quotation amount, merged into one table keyed on account, all time.


**Explanation returned with the result:**

> For each account, the total value of opportunities still in open stages alongside the total value of quotations actually shared with the customer, merged into one row per account.


#### Query 1 — Open pipeline opportunity amount per account · 100 groups · 1260 ms

**SQL (readable form — this is *not* what goes over the wire):**

```sql
SELECT accounts.id AS account_id, accounts.name AS account_name, COUNT(opportunities.id) AS open_opportunities, SUM(opportunities.amount) AS open_opportunity_amount
FROM opportunities
JOIN account_opportunity ON account_opportunity.opportunity_id = opportunities.id AND account_opportunity.deleted_at IS NULL JOIN accounts ON accounts.id = account_opportunity.account_id AND accounts.deleted_at IS NULL
WHERE opportunities.sales_stage NOT IN ('Closed Won', 'Closed Lost', 'Won_Discontinued', 'Closed Trial')
GROUP BY accounts.id, accounts.name
ORDER BY open_opportunity_amount DESC
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "accounts.id AS account_id, accounts.name AS account_name, COUNT(opportunities.id) AS open_opportunities, SUM(opportunities.amount) AS open_opportunity_amount FROM opportunities JOIN account_opportunity ON account_opportunity.opportunity_id = opportunities.id AND account_opportunity.deleted_at IS NULL JOIN accounts ON accounts.id = account_opportunity.account_id AND accounts.deleted_at IS NULL",
  "query": "opportunities.sales_stage NOT IN ('Closed Won', 'Closed Lost', 'Won_Discontinued', 'Closed Trial') GROUP BY accounts.id, accounts.name",
  "sort": "open_opportunity_amount",
  "order_by": "DESC",
  "limit": 100,
  "offset": 0
 }
}
```

**Result:**

| account_id | account_name | open_opportunities | open_opportunity_amount |
|---|---|---|---|
| 6bc80aaf-d242-671b-77b2-513ec05082e4 | Emart Digital | 1 | 3700000.00 |
| d76e737b-821c-6231-31a2-4e211ed83dd6 | The Varachha Co-operative Bank Ltd. | 1 | 3150000.00 |
| 0afc2474-4fcc-43bf-9640-ec377348be9a | Zebronics India Private Limited _Chennai_HO | 2 | 1746000.00 |
| e4a983bb-61c8-4a3d-9120-b217d14bb1d2 | Newvest Recoveries Sdn Bhd | 2 | 1651650.00 |
| 18fbf565-fc93-4d7a-8bba-30daf7200909 | MACPOWER CNC MACHINES LIMITED | 1 | 1500000.00 |
| 0286ee13-e0e2-4e95-85d5-b8e9b541996e | Government E Marketplace | 1 | 1412000.00 |
| a2369d1d-30d3-e2c1-57bb-5bf2892a4ad4 | Quest2travel.Com Pvt Ltd | 2 | 902800.00 |
| c0615317-6de8-4d0b-9304-850992c9cfca | Accurex Biomedical Pvt. Ltd. | 1 | 785000.00 |
| ae7688d2-64a2-4333-8047-8b15b3b78ed0 | MetroBrands | 1 | 750000.00 |
| 3bfbbefc-8d71-ed56-fe40-5abb6a3b4ef0 | Usam Technology Solutions Pvt. Ltd. | 1 | 735000.00 |
| 60dc036f-3f2c-473e-b369-65a9bbe924d2 | Rac It Solutions Pvt Ltd | 3 | 648000.00 |
| 2f62c257-9de8-4406-901a-eb0c8170c7e6 | Cosmos Impex (i) Pvt.Ltd | 3 | 615100.00 |

_… 88 more rows not shown._


> ⚠️ **Capped at 100 rows** (`RESULT_LIMIT`). There may be more — this result is a prefix of the real answer, ordered as the SQL says.


#### Query 2 — Shared quotation amount per account · 100 groups · 1021 ms

**SQL (readable form — this is *not* what goes over the wire):**

```sql
SELECT accounts.id AS account_id, accounts.name AS account_name, COUNT(quotations.id) AS shared_quotations, SUM(quotations.grand_total) AS shared_quotation_amount
FROM quotations
JOIN account_quotation ON account_quotation.quotation_id = quotations.id AND account_quotation.deleted_at IS NULL JOIN accounts ON accounts.id = account_quotation.account_id AND accounts.deleted_at IS NULL
WHERE quotations.quotation_stage NOT IN ('Draft', 'Cancelled')
GROUP BY accounts.id, accounts.name
ORDER BY shared_quotation_amount DESC
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "accounts.id AS account_id, accounts.name AS account_name, COUNT(quotations.id) AS shared_quotations, SUM(quotations.grand_total) AS shared_quotation_amount FROM quotations JOIN account_quotation ON account_quotation.quotation_id = quotations.id AND account_quotation.deleted_at IS NULL JOIN accounts ON accounts.id = account_quotation.account_id AND accounts.deleted_at IS NULL",
  "query": "quotations.quotation_stage NOT IN ('Draft', 'Cancelled') GROUP BY accounts.id, accounts.name",
  "sort": "shared_quotation_amount",
  "order_by": "DESC",
  "limit": 100,
  "offset": 0
 }
}
```

**Result:**

| account_id | account_name | shared_quotations | shared_quotation_amount |
|---|---|---|---|
| 7355340b-4d58-4721-a708-95472fe41109 | Dr. ORG | 3 | 221545321498.03 |
| a602fffa-be4a-70af-aa55-48ffe49693c8 | Reliable Enterprises | 34 | 887898230.50 |
| 2f62c257-9de8-4406-901a-eb0c8170c7e6 | Cosmos Impex (i) Pvt.Ltd | 7 | 225925692.88 |
| 4c5444f2-7287-4ca6-9216-4924928c38b9 | Kemco Corporation | 2 | 74904612.00 |
| 2d5d97d7-7927-4cfb-aa7e-66c45a33f776 | Financial Planning Academy | 3 | 67574224.59 |
| 1bf015c6-88c4-679c-1e6c-5ede1d5ae865 | Praxis Home Retail | 1 | 33937651.28 |
| cc9c8553-529f-4f9f-8a56-677602927efc | Industrial Sales Corporation | 2 | 32894932.00 |
| 550bf72b-1be9-4347-9a31-c4458a4e969e | Trimurti Cement | 1 | 31709664.01 |
| 315f4bf5-415d-41c2-845a-9364e6b5f076 | VR Health science | 1 | 27647898.05 |
| b19aa12c-fad8-f5db-3808-5a7d30d15754 | Arihant Consultant | 3 | 18087158.00 |
| 5cc764a7-967a-b470-a621-5d6e65b1b0bd | DTJ Insurance | 2 | 8402780.00 |
| 96bf14da-52c1-fecb-fc98-5a8e9973ece8 | Quick Heal Technologies  Pvt.Ltd. | 1 | 7568250.00 |

_… 88 more rows not shown._


> ⚠️ **Capped at 100 rows** (`RESULT_LIMIT`). There may be more — this result is a prefix of the real answer, ordered as the SQL says.


#### Merged result — one row per `account_name`

> ⚠️ **Partial merge.** These sides hit the row cap, so the merge is missing rows: Open pipeline opportunity amount per account, Shared quotation amount per account

> A blank cell means *that side had no row for this key* — it is not a zero.

| account_name | open_opportunities | open_opportunity_amount | shared_quotations | shared_quotation_amount |
|---|---|---|---|---|
| Emart Digital | 1 | 3700000.00 |  |  |
| The Varachha Co-operative Bank Ltd. | 1 | 3150000.00 | 3 | 4135900.00 |
| Zebronics India Private Limited _Chennai_HO | 2 | 1746000.00 | 1 | 1519840.00 |
| Newvest Recoveries Sdn Bhd | 2 | 1651650.00 |  |  |
| MACPOWER CNC MACHINES LIMITED | 1 | 1500000.00 |  |  |
| Government E Marketplace | 1 | 1412000.00 |  |  |
| Quest2travel.Com Pvt Ltd | 2 | 902800.00 | 3 | 1171504.00 |
| Accurex Biomedical Pvt. Ltd. | 1 | 785000.00 | 1 | 926300.00 |
| MetroBrands | 1 | 750000.00 |  |  |
| Usam Technology Solutions Pvt. Ltd. | 1 | 735000.00 |  |  |
| Rac It Solutions Pvt Ltd | 3 | 648000.00 | 1 | 2814300.00 |
| Cosmos Impex (i) Pvt.Ltd | 3 | 615100.00 | 7 | 225925692.88 |

_… 171 more rows not shown._


---

### Q11 · Lead converted but no opportunity created

**Verdict:** ⚠️ capped — hit the 100-row cap — the answer shown is a prefix, not the whole set

*Captured 2026-08-14 10:00:22 · 109.6s end to end*

**Clarification ladder**

| It asked | Options offered | Answer given | Picked by |
|---|---|---|---|
| Which period should I check for converted leads? | This month (Aug 2026) · This quarter (Jul 1 2026 onward) · This year to date (2026) · Last 30 days · All time | **All time** | hint |
| What should the output be for converted leads with no linked opportunity? | Just the total count · Count per assigned owner · Count per lead source · The full list of those leads (name, owner, converted date) | **The full list of those leads (name, owner, converted date)** | hint |
| Which marks a lead as converted for this list — the `status` field set to 'Converted', or the `converted` flag on the l… | status = 'Converted' · converted flag = 1 · either one (status OR flag) | **status = 'Converted'** | hint |


**What it said it would do** (confirmed before running):

> Full list of all-time leads whose status is 'Converted' but which have no linked opportunity, showing lead name, owner, and converted (closed) date.


**Explanation returned with the result:**

> Lists every lead (all time) whose status is 'Converted' but which has no live link to any opportunity, showing the lead name, its owner, and the converted/closed date, newest first.


#### Query 1 · 100 records · 888 ms

**SQL (readable form — this is *not* what goes over the wire):**

```sql
SELECT leads.name AS lead_name, leads.assigned_user_id, leads.closed_date AS converted_date
FROM leads
LEFT JOIN opportunity_lead ON opportunity_lead.lead_id = leads.id AND opportunity_lead.deleted_at IS NULL
WHERE leads.status = 'Converted' AND opportunity_lead.opportunity_id IS NULL
ORDER BY converted_date DESC
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "leads.name AS lead_name, leads.assigned_user_id, leads.closed_date AS converted_date FROM leads LEFT JOIN opportunity_lead ON opportunity_lead.lead_id = leads.id AND opportunity_lead.deleted_at IS NULL",
  "query": "leads.status = 'Converted' AND opportunity_lead.opportunity_id IS NULL",
  "sort": "converted_date",
  "order_by": "DESC",
  "limit": 100,
  "offset": 0
 }
}
```

**Result:**

| lead_name | assigned_user_name | converted_date |
|---|---|---|
| Datta Choudhari | Arman Khan | 2026-07-17 |
| Niya Sanghvi | Keyur Tandel | 2026-07-11 |
| Rohit S | Arman Khan | 2026-07-09 |
| Praduman Praduman | Arman Khan | 2026-06-23 |
| Koushik Dan | Jnardan Goud | 2026-06-22 |
| Akinwale Awaiye. | Dhaval Patel | 2026-06-10 |
| Biren Shah | Keyur Tandel | 2026-06-04 |
| Rekha Bhutada | Simran Wadekar | 2026-06-03 |
| Girish Gupta | Arman Khan | 2026-05-27 |
| Rupali S | Arman Khan | 2026-05-27 |
| Ganesh Yadav | Dhaval Patel | 2026-05-16 |
| Omkar Dave | Dimple Patalia | 2026-05-14 |

_… 88 more rows not shown._


> ⚠️ **Capped at 100 rows** (`RESULT_LIMIT`). There may be more — this result is a prefix of the real answer, ordered as the SQL says.


---

### Q12 · Accounts which have no contacts connected

**Verdict:** ⚠️ capped — hit the 100-row cap — the answer shown is a prefix, not the whole set

*Captured 2026-08-14 10:01:48 · 85.2s end to end*

**Clarification ladder**

| It asked | Options offered | Answer given | Picked by |
|---|---|---|---|
| Which accounts should I check for missing contacts? | All accounts (all time) · Accounts created this year to date (2026) · Accounts created in the last 30 days · Accounts created in the last 12 months | **All accounts (all time)** | hint |
| Which link should count as a contact being connected to an account? | contact_account pivot (the one the schema flags as populated, 253 links) · account_contact pivot (the other Account–Contact link table) · Both — an account counts as connected if it appears in either | **contact_account pivot (the one the schema flags as populated, 253 links)** | first-option |


**What it said it would do** (confirmed before running):

> All accounts (all time) that have no contact linked via the contact_account pivot — a left join to contact_account keeping only accounts where no live link exists.


**Explanation returned with the result:**

> Lists every account, all time, that has no live contact linked through the contact_account pivot, showing the account name, customer type, owner and creation date.


#### Query 1 · 100 records · 484 ms

**SQL (readable form — this is *not* what goes over the wire):**

```sql
SELECT accounts.id AS account_id, accounts.name AS account_name, accounts.customer_type, accounts.assigned_user_id, accounts.created_at
FROM accounts
LEFT JOIN contact_account ON contact_account.account_id = accounts.id AND contact_account.deleted_at IS NULL
WHERE contact_account.contact_id IS NULL
ORDER BY accounts.name ASC
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "accounts.id AS account_id, accounts.name AS account_name, accounts.customer_type, accounts.assigned_user_id, accounts.created_at FROM accounts LEFT JOIN contact_account ON contact_account.account_id = accounts.id AND contact_account.deleted_at IS NULL",
  "query": "contact_account.contact_id IS NULL",
  "sort": "accounts.name",
  "order_by": "ASC",
  "limit": 100,
  "offset": 0
 }
}
```

**Result:**

| account_id | account_name | customer_type | assigned_user_name | created_at |
|---|---|---|---|---|
| e5e14bb2-f912-4f9d-ae94-7e074020ee41 |  |  | Vrushali Parekh | 2026-08-10 06:09:18 |
| 4ddf0d0b-0a01-4b6c-9ac7-1946c0be2816 |  |  | Vrushali Parekh | 2026-08-10 06:09:32 |
| 2269b112-7612-412e-8720-1471ad05f8c8 |  |  | Vrushali Parekh | 2026-08-10 06:08:56 |
| 2d427325-7f47-4bc6-aa88-0aceef9cd08d |  |  | Vrushali Parekh | 2026-08-10 06:07:47 |
| 04e93345-50b4-49aa-94f6-071c1dac158a |  |  | Vrushali Parekh | 2026-08-10 06:07:35 |
| 9220303e-1fb7-443f-9fe7-aa4666f5f4ac |  |  | Vrushali Parekh | 2026-08-10 06:09:50 |
| 5899fbbf-4522-4a04-8b43-5a9d21f13610 |  |  | Vrushali Parekh | 2026-08-10 06:10:05 |
| b52de23c-907a-ac96-7ba1-55f93c17f41e |  Art & Craft Exclusives | End User | Taufik Patel | 2015-09-16 09:55:14 |
| 3924f507-f42a-6849-927c-53db2be0a9cc |  Tally Solutions FZ LLC | Partner | Taufik Patel | 2014-08-01 05:52:12 |
| 247934ed-468a-01d8-f063-5cc2a14ae2d7 | . - Vapi | Notknown | Taufik Patel | 2019-04-26 06:10:17 |
| 9b130127-addd-701c-a2c8-4d1f23f6991f | (Dealer) Aarti Accountancy | End User | Limesh Parekh | 2011-01-01 12:50:22 |
| e73212be-b0f7-8d32-0d50-4de733d96fb1 | (Dealer) Dimex Computech | Partner | Limesh Parekh | 2011-06-02 06:55:02 |

_… 88 more rows not shown._


> ⚠️ **Capped at 100 rows** (`RESULT_LIMIT`). There may be more — this result is a prefix of the real answer, ordered as the SQL says.


---

### Q13 · Opportunities created by Taufik Patel

**Verdict:** ⚠️ schema gap — the app correctly refused the question as asked; the test then took a substitute it offered — the rows answer that substitute

*Captured 2026-08-14 10:03:59 · 129.4s end to end*


> **Why this question is here.** **See OPEN-7.** No name-to-id lookup is exposed to the planner, so the person filter could not be built. It dropped the filter and said so in the summary rather than guessing an id — the right call given the gap, but the gap is fixable: `resolve.ResolveUsers.map()` already holds the mapping.

**Clarification ladder**

| It asked | Options offered | Answer given | Picked by |
|---|---|---|---|
| Which period should I cover for opportunities created by Taufik Patel? | This month (Aug 2026) · This quarter (Jul 2026 to now) · This year to date (2026) · All time | **This year to date (2026)** | hint |
| The verified schema gives me `opportunities.created_by` as a user id, but nothing that maps a person's name to that id … | I'll paste Taufik Patel's user id · Run it grouped by creator for 2026 YTD and I'll read his row | **I'll paste Taufik Patel's user id** | first-option |
| Go ahead — what is Taufik Patel's CRM user id? | _free text_ | **Opportunities whose assigned user is Taufik Patel.** | freetext |
| Noted — I'll filter on `opportunities.assigned_user_id` instead of `created_by`. I still need the id value itself, sinc… | Paste the user id · Skip the id — run 2026 YTD opportunities grouped by assigned user, and read Taufik's row off the name shown beside each id | **Paste the user id** | first-option |


**What it said it would do** (confirmed before running):

> Because no user id was ever supplied and the schema has no name-to-id lookup, I'm dropping the person filter and instead returning all 2026 year-to-date opportunities grouped by assigned user — the backend shows each person's name beside their id, so you can read Taufik Patel's row off the result.


**Explanation returned with the result:**

> Counts 2026 year-to-date opportunities and their total amount for each assigned user, so Taufik Patel's row can be read off the list by name.


#### Query 1 · 83 groups · 1157 ms

**SQL (readable form — this is *not* what goes over the wire):**

```sql
SELECT opportunities.assigned_user_id, COUNT(opportunities.id) AS total_opportunities, SUM(opportunities.amount) AS total_amount
FROM opportunities
WHERE opportunities.created_at >= '2026-01-01 00:00:00'
GROUP BY opportunities.assigned_user_id
ORDER BY total_opportunities DESC
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "opportunities.assigned_user_id, COUNT(opportunities.id) AS total_opportunities, SUM(opportunities.amount) AS total_amount",
  "query": "opportunities.created_at >= '2026-01-01 00:00:00' GROUP BY opportunities.assigned_user_id",
  "sort": "total_opportunities",
  "order_by": "DESC",
  "limit": 100,
  "offset": 0
 }
}
```

**Result:**

| assigned_user_name | total_opportunities | total_amount |
|---|---|---|
| Radhika Saraswat | 1898 | 16229164.80 |
| Bhargav Halpati | 1810 | 13056260.12 |
| Arman Khan | 916 | 6673492.60 |
| Aditya Dubey | 659 | 46667506.05 |
| Dhaval Patel | 596 | 7959689.00 |
| Prt Anita Jaiswal | 159 | 736423.00 |
| Mustafa Ghia | 127 | 17052576.42 |
| Keyur Tandel | 126 | 2669700.00 |
| Prt Yogesh Bhuvad. | 91 | 549756.50 |
| Ashwathy Nair | 90 | 11403520.00 |
| Prt Satya Jat | 90 | 389460.00 |
| Prt Ajay Malik | 84 | 296391.00 |

_… 71 more rows not shown._


---

### Q14 · Product wise quotation shared

**Verdict:** ⚠️ schema gap — the app correctly refused the question as asked; the test then took a substitute it offered — the rows answer that substitute

*Captured 2026-08-14 10:05:25 · 85.6s end to end*


> **Why this question is here.** **Unanswerable as asked, and correctly refused.** Quotations have no product field or pivot; the app refused three times and offered alternatives. The unattended driver took the first one, so the rows below answer *quotations by stage*, not by product. Contrast `Q15`, where leads *do* have a product field and the same question shape succeeds.

**Clarification ladder**

| It asked | Options offered | Answer given | Picked by |
|---|---|---|---|
| The verified quotation schema has no product field or product pivot — the only product-ish column is `line_item`, and I… | _free text_ | **Quotations shared grouped by product, this year to date.** | freetext |
| I still don't have a product field to group by — repeating the request doesn't add one, and I won't guess. The verified… | _free text_ | **Quotations shared grouped by product, this year to date.** | freetext |
| I can't produce this without a product field — it doesn't exist in the verified quotations schema, so any grouping I in… | _free text_ | **Quotations shared grouped by product, this year to date.** | freetext |
| Since the schema has no product field for quotations, which of these should I run instead? | Quotations by stage (quotation_stage), YTD · Quotations by owner (assigned_user_id), YTD · Quotations by month, YTD · None — I'll get you the products table and pivot name first | **Quotations by stage (quotation_stage), YTD** | first-option |


**What it said it would do** (confirmed before running):

> Quotations grouped by quotation_stage, this year to date (2026-01-01 to now), showing quotation count and total grand_total value per stage, sorted by count descending.


**Explanation returned with the result:**

> Counts quotations and sums their grand total for each quotation stage, covering quotations dated from 1 January 2026 to now.


#### Query 1 · 5 groups · 368 ms

**SQL (readable form — this is *not* what goes over the wire):**

```sql
SELECT quotations.quotation_stage, COUNT(quotations.id) AS total_quotations, SUM(quotations.grand_total) AS total_value
FROM quotations
WHERE quotations.quotation_date >= '2026-01-01 00:00:00'
GROUP BY quotations.quotation_stage
ORDER BY total_quotations DESC
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "quotations.quotation_stage, COUNT(quotations.id) AS total_quotations, SUM(quotations.grand_total) AS total_value",
  "query": "quotations.quotation_date >= '2026-01-01 00:00:00' GROUP BY quotations.quotation_stage",
  "sort": "total_quotations",
  "order_by": "DESC",
  "limit": 100,
  "offset": 0
 }
}
```

**Result:**

| quotation_stage | total_quotations | total_value |
|---|---|---|
| Submitted | 814 | 79669785.46 |
| Confirmed | 530 | 10266322.40 |
| Draft | 93 | 7780288.08 |
| Negotiation | 2 | 25488.00 |
| Cancelled | 1 | 336300.00 |


---

### Q15 · Product wise leads converted and opportunity closed

**Verdict:** ✅ ran

*Captured 2026-08-14 10:06:33 · 66.1s end to end*

**Clarification ladder**

| It asked | Options offered | Answer given | Picked by |
|---|---|---|---|
| Which time period should I use? | This month (Aug 2026) · This quarter (Jul 2026 to now) · This year to date (2026) · Last 12 months · All time | **This year to date (2026)** | hint |
| Both Leads and Opportunities carry two product fields — which one should "product wise" use? | product_sub_category (147,332 leads / 50,818 opportunities filled) · products_c (129,643 leads / 45,049 opportunities filled) | **product_sub_category (147,332 leads / 50,818 opportunities filled)** | first-option |


**What it said it would do** (confirmed before running):

> Product-wise (product_sub_category) view for 2026 year to date, combining leads and opportunities into one table: total leads and converted leads from the Leads module, and total opportunities and closed-won opportunities (with won amount) from the Opportunities module.


**Explanation returned with the result:**

> For each product sub-category, this returns 2026 year-to-date total and converted leads alongside total opportunities, closed-won opportunities and their won amount, merged into a single product-wise table.


#### Query 1 — Leads by product · 33 groups · 570 ms

**SQL (readable form — this is *not* what goes over the wire):**

```sql
SELECT leads.product_sub_category AS product, COUNT(leads.id) AS total_leads, SUM(CASE WHEN leads.status = 'Converted' THEN 1 ELSE 0 END) AS converted_leads
FROM leads
WHERE leads.created_at >= '2026-01-01 00:00:00'
GROUP BY leads.product_sub_category
ORDER BY total_leads DESC
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "leads.product_sub_category AS product, COUNT(leads.id) AS total_leads, SUM(CASE WHEN leads.status = 'Converted' THEN 1 ELSE 0 END) AS converted_leads",
  "query": "leads.created_at >= '2026-01-01 00:00:00' GROUP BY leads.product_sub_category",
  "sort": "total_leads",
  "order_by": "DESC",
  "limit": 100,
  "offset": 0
 }
}
```

**Result:**

| product | total_leads | converted_leads |
|---|---|---|
| Sanchay CRM | 3089 | 111 |
| Sangam CRM Medical | 2751 | 47 |
| tallycloud | 1124 | 966 |
| Sanchay ONE | 453 | 28 |
| sangam_crm | 403 | 82 |
| Partnership | 138 | 10 |
| Saaransh | 137 | 36 |
| Sarathi Field Tracking App | 132 | 35 |
| Samvad Tele Caller App | 87 | 12 |
| Sandesh Chat | 65 | 21 |
| Enjay Synapse | 31 | 13 |
| Samvad Standard | 26 | 7 |

_… 21 more rows not shown._


#### Query 2 — Opportunities by product · 25 groups · 1450 ms

**SQL (readable form — this is *not* what goes over the wire):**

```sql
SELECT opportunities.product_sub_category AS product, COUNT(opportunities.id) AS total_opportunities, SUM(CASE WHEN opportunities.sales_stage = 'Closed Won' THEN 1 ELSE 0 END) AS closed_won_opportunities, SUM(CASE WHEN opportunities.sales_stage = 'Closed Won' THEN opportunities.amount ELSE 0 END) AS won_amount
FROM opportunities
WHERE opportunities.created_at >= '2026-01-01 00:00:00'
GROUP BY opportunities.product_sub_category
ORDER BY total_opportunities DESC
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "opportunities.product_sub_category AS product, COUNT(opportunities.id) AS total_opportunities, SUM(CASE WHEN opportunities.sales_stage = 'Closed Won' THEN 1 ELSE 0 END) AS closed_won_opportunities, SUM(CASE WHEN opportunities.sales_stage = 'Closed Won' THEN opportunities.amount ELSE 0 END) AS won_amount",
  "query": "opportunities.created_at >= '2026-01-01 00:00:00' GROUP BY opportunities.product_sub_category",
  "sort": "total_opportunities",
  "order_by": "DESC",
  "limit": 100,
  "offset": 0
 }
}
```

**Result:**

| product | total_opportunities | closed_won_opportunities | won_amount |
|---|---|---|---|
| tallycloud | 6169 | 5053 | 35051017.69 |
| sangam_crm | 547 | 376 | 35305852.47 |
| Sanchay CRM | 230 | 106 | 6817362.64 |
| Enjay Synapse | 149 | 95 | 2933293.72 |
| Sandesh Chat | 141 | 50 | 1040200.00 |
| Sarathi Field Tracking App | 101 | 43 | 819689.82 |
| Saaransh | 65 | 6 | 61280.00 |
| Sangam CRM Medical | 56 | 5 | 141780.00 |
| Samvad Tele Caller App | 40 | 20 | 294440.00 |
| Sanchay ONE | 30 | 15 | 454000.00 |
| SynapseMini | 19 | 15 | 567500.01 |
| Sugam PRO | 17 | 15 | 1244500.00 |

_… 13 more rows not shown._


#### Merged result — one row per `product`

> A blank cell means *that side had no row for this key* — it is not a zero.

| product | total_leads | converted_leads | total_opportunities | closed_won_opportunities | won_amount |
|---|---|---|---|---|---|
| Sanchay CRM | 3089 | 111 | 230 | 106 | 6817362.64 |
| Sangam CRM Medical | 2751 | 47 | 56 | 5 | 141780.00 |
| tallycloud | 1124 | 966 | 6169 | 5053 | 35051017.69 |
| Sanchay ONE | 453 | 28 | 30 | 15 | 454000.00 |
| sangam_crm | 403 | 82 | 547 | 376 | 35305852.47 |
| Partnership | 138 | 10 | 15 | 3 | 200000.00 |
| Saaransh | 137 | 36 | 65 | 6 | 61280.00 |
| Sarathi Field Tracking App | 132 | 35 | 101 | 43 | 819689.82 |
| Samvad Tele Caller App | 87 | 12 | 40 | 20 | 294440.00 |
| Sandesh Chat | 65 | 21 | 141 | 50 | 1040200.00 |
| Enjay Synapse | 31 | 13 | 149 | 95 | 2933293.72 |
| Samvad Standard | 26 | 7 | 7 | 1 | 15000.00 |

_… 24 more rows not shown._


---

### Q16 · Customer wise last opportunity given total days

**Verdict:** ⚠️ capped — hit the 100-row cap — the answer shown is a prefix, not the whole set

*Captured 2026-08-14 10:07:39 · 65.3s end to end*

**Clarification ladder**

| It asked | Options offered | Answer given | Picked by |
|---|---|---|---|
| Which date should mark the "last opportunity" per customer, so I can count the days since it? | Opportunity created date (created_at) · Opportunity closed date (closed_date) · Last updated date (updated_at) · Expected close date (expected_closed_date) | **Opportunity created date (created_at)** | first-option |
| Opportunities link to customers through more than one account relationship — which one should I group by? | account_opportunity (50,915 links) · account_opportunity_1 (50,140 links) · account_opportunity_3 (49 links) · account_opportunity_2 (44 links) | **account_opportunity (50,915 links)** | first-option |


**What it said it would do** (confirmed before running):

> One row per customer account showing the date of their most recent opportunity (by created_at) and the number of days since then, as of today (2026-08-14).


**Explanation returned with the result:**

> For each customer account, this returns the created date of their most recent opportunity and how many days have passed since that date, with the longest-idle accounts first.


#### Query 1 · 100 groups · 2445 ms

**SQL (readable form — this is *not* what goes over the wire):**

```sql
SELECT accounts.id AS account_id, accounts.name AS account_name, MAX(opportunities.created_at) AS last_opportunity_date, DATEDIFF(NOW(), MAX(opportunities.created_at)) AS days_since_last_opportunity
FROM opportunities
JOIN account_opportunity ON account_opportunity.opportunity_id = opportunities.id AND account_opportunity.deleted_at IS NULL JOIN accounts ON accounts.id = account_opportunity.account_id AND accounts.deleted_at IS NULL
GROUP BY accounts.id, accounts.name
ORDER BY days_since_last_opportunity DESC
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "accounts.id AS account_id, accounts.name AS account_name, MAX(opportunities.created_at) AS last_opportunity_date, DATEDIFF(NOW(), MAX(opportunities.created_at)) AS days_since_last_opportunity FROM opportunities JOIN account_opportunity ON account_opportunity.opportunity_id = opportunities.id AND account_opportunity.deleted_at IS NULL JOIN accounts ON accounts.id = account_opportunity.account_id AND accounts.deleted_at IS NULL",
  "query": "1=1 GROUP BY accounts.id, accounts.name",
  "sort": "days_since_last_opportunity",
  "order_by": "DESC",
  "limit": 100,
  "offset": 0
 }
}
```

**Result:**

| account_id | account_name | last_opportunity_date | days_since_last_opportunity |
|---|---|---|---|
| 487bb1cb-0b47-2063-3600-4439ba1ea906 | Delta Technologies | 2006-04-10 07:22:00 | 7431 |
| 78f443b5-f3df-b596-2698-46cd1e401eb8 | Inapp | 2007-08-23 11:12:00 | 6931 |
| 8c3cafd9-ec9e-2aaf-ce52-46cea82153d4 | Shiva Computers | 2007-08-24 15:13:00 | 6930 |
| 3f5642a6-b2ea-eed6-5150-4e2aba05f245 | Shivam Computers - Bharuch | 2007-08-24 12:55:00 | 6930 |
| 86de0760-973e-51b9-3e6c-46cec2ded66a | Hardware Institute Of Network Technology(HINT) | 2007-08-24 17:07:00 | 6930 |
| 70e70635-e169-d220-830d-46cfcfcaf759 | Sudhanshu WorldLink Pvt Ltd | 2007-08-25 12:13:00 | 6929 |
| 2ee864ee-2dd0-cfaa-83ce-46d7f31604dd | MIT Engineering College | 2007-08-31 16:25:00 | 6923 |
| c0383952-6a09-607f-cf99-46d95e3532df | ITA Chem Impex Pvt Ltd | 2007-09-01 18:13:00 | 6922 |
| 99184e5e-9e54-9069-3854-46d95d6837ac | Simmtronics | 2007-09-01 18:07:00 | 6922 |
| 69aef0e5-5448-8369-25b5-4db791913879 | DEL @ National Computers | 2007-09-04 15:39:00 | 6919 |
| a51b76c5-365d-ba47-0001-46dff54524c5 | Govt. College of Arts, Science & Commerce - Quepem | 2007-09-06 18:12:00 | 6917 |
| 123882ea-012a-f1d7-bcc1-46e54f520d84 | Rashesh Traders | 2007-09-10 19:36:00 | 6913 |

_… 88 more rows not shown._


> ⚠️ **Capped at 100 rows** (`RESULT_LIMIT`). There may be more — this result is a prefix of the real answer, ordered as the SQL says.


---

### Q17 · Accounts which have no decision maker contact

**Verdict:** ⚠️ capped — hit the 100-row cap — the answer shown is a prefix, not the whole set

*Captured 2026-08-14 10:09:39 · 119.1s end to end*


> **Why this question is here.** **Wrong field — see OPEN-8.** It marked decision makers with `contacts_cstm.boss_c IS NOT NULL AND != ''` — a free-text custom field with no enum and no domain. `contacts.hierarchy` is the enumerated field, and `'00'` (21,727 records) is the decision-maker value. The counts shown are 'has anything in the CRM Boss field', not decision makers.

**Clarification ladder**

| It asked | Options offered | Answer given | Picked by |
|---|---|---|---|
| Which field should mark a contact as a decision maker? | boss_c flag on the contact (53,619 filled) · admin_c flag on the contact (53,550 filled) · are_you_teamleader_boss_admi_c on the contact (49,353 filled) · hierarchy code on the contact (50,405 filled… | **boss_c flag on the contact (53,619 filled)** | first-option |
| What counts as "boss_c is set" for a decision maker? | Any non-empty value counts · Only boss_c = '1' · Only boss_c = 'Yes' · Not sure — first show me the distinct boss_c values and their counts | **Any non-empty value counts** | first-option |


**What it said it would do** (confirmed before running):

> All accounts with a count of their linked contacts and how many of those are decision makers (contacts.boss_c non-empty), sorted so accounts with 0 decision makers appear first — those are the ones with no decision maker contact.


**Explanation returned with the result:**

> Every account with how many contacts are linked to it and how many of those have a non-empty boss_c decision-maker flag, listing accounts with zero decision makers first.


#### Query 1 · 100 groups · 2426 ms

**SQL (readable form — this is *not* what goes over the wire):**

```sql
SELECT accounts.id AS account_id, accounts.name AS account_name, COUNT(contacts.id) AS linked_contacts, SUM(CASE WHEN contacts_cstm.boss_c IS NOT NULL AND contacts_cstm.boss_c != '' THEN 1 ELSE 0 END) AS decision_makers
FROM accounts
LEFT JOIN contact_account ON contact_account.account_id = accounts.id AND contact_account.deleted_at IS NULL LEFT JOIN contacts ON contacts.id = contact_account.contact_id AND contacts.deleted_at IS NULL LEFT JOIN contacts_cstm ON contacts_cstm.id_c = contacts.id
GROUP BY accounts.id, accounts.name
ORDER BY decision_makers ASC
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "accounts.id AS account_id, accounts.name AS account_name, COUNT(contacts.id) AS linked_contacts, SUM(CASE WHEN contacts_cstm.boss_c IS NOT NULL AND contacts_cstm.boss_c != '' THEN 1 ELSE 0 END) AS decision_makers FROM accounts LEFT JOIN contact_account ON contact_account.account_id = accounts.id AND contact_account.deleted_at IS NULL LEFT JOIN contacts ON contacts.id = contact_account.contact_id AND contacts.deleted_at IS NULL LEFT JOIN contacts_cstm ON contacts_cstm.id_c = contacts.id",
  "query": "1=1 GROUP BY accounts.id, accounts.name",
  "sort": "decision_makers",
  "order_by": "ASC",
  "limit": 100,
  "offset": 0
 }
}
```

**Result:**

| account_id | account_name | linked_contacts | decision_makers |
|---|---|---|---|
| 00006f31-d65e-4b4c-b686-d2c5df63505f | Pixelstat eSolution Development Pvt Ltd | 0 | 0 |
| 0000dd9a-a1c2-491d-bb96-fb5088e80711 | PROGNO Health Solutions India Pvt Ltd | 0 | 0 |
| 0006b9a4-b973-4d71-a5e1-9149c62198c8 | Mk Associates | 0 | 0 |
| 00074045-958a-4106-b21d-56a84b43cefc | TIRUMALA METAL SECTIONS PRIVATE LIMITED | 0 | 0 |
| 000d1461-58c2-4f60-b5d0-8ca3dd4a6eb9 | Mickey & wadia | 0 | 0 |
| 000d217e-9b8c-47ed-b2a8-a4ee0000699f | Rozana Rural Commerce Pvt Ltd (Rozana.in) | 0 | 0 |
| 0012cc17-cb9f-4d7c-b7b2-066e4837b5d7 | Alok Industries Limited (Vapi) | 0 | 0 |
| 002aa70c-e770-4661-9ae3-5e97e390ab7e | Shree Krishna Builders | 0 | 0 |
| 002aecfb-94e3-448d-80d5-a90f5aaccb44 | Jain engineers tradelinks LLP | 0 | 0 |
| 002d66b0-b1be-4a3d-a365-9db600b3df55 | APEX HARDWARE SOLUTIONS (  PYRAMID ) | 0 | 0 |
| 003159d3-1f7c-4924-8ae0-3e32aa144f38 | RS Global Immigration-Jalandhar (Sukamapps) | 0 | 0 |
| 00323943-815f-42c6-ab1d-e8649f9c4253 | HiTech Systems | 0 | 0 |

_… 88 more rows not shown._


> ⚠️ **Capped at 100 rows** (`RESULT_LIMIT`). There may be more — this result is a prefix of the real answer, ordered as the SQL says.


---

### Q18 · List Account names which have an owner contact, with contact owner name

**Verdict:** ✅ ran

*Captured 2026-08-14 10:10:30 · 49.6s end to end*


> **Why this question is here.** **Wrong field — see OPEN-8.** 'Owner contact' became `contacts.cs_owner`, which holds values like `'14.00'`. Four rows came back. The intended reading was `designation LIKE '%Owner%'`.

**Clarification ladder**

| It asked | Options offered | Answer given | Picked by |
|---|---|---|---|
| Which field marks a contact as the "owner" of the account? | contacts.cs_owner (506 contacts populated) · contacts.boss_c (53,619 populated) · contacts.are_you_teamleader_boss_admi_c (49,353 populated) · contacts.hierarchy code (e.g. '00'/'01') · Something els… | **contacts.cs_owner (506 contacts populated)** | hint |


**What it said it would do** (confirmed before running):

> Account names paired with the name of their owner contact — accounts joined to contacts through the populated `contact_account` pivot (253 links), keeping only contacts where cs_owner is filled in.


**Explanation returned with the result:**

> Lists each account name together with the name of its linked owner contact, including only contacts whose cs_owner field is filled in.


#### Query 1 · 4 records · 256 ms

**SQL (readable form — this is *not* what goes over the wire):**

```sql
SELECT accounts.name AS account_name, contacts.name AS owner_contact_name, contacts.cs_owner AS cs_owner
FROM accounts
JOIN contact_account ON contact_account.account_id = accounts.id AND contact_account.deleted_at IS NULL JOIN contacts ON contacts.id = contact_account.contact_id AND contacts.deleted_at IS NULL
WHERE contacts.cs_owner IS NOT NULL AND contacts.cs_owner != ''
ORDER BY accounts.name ASC
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "accounts.name AS account_name, contacts.name AS owner_contact_name, contacts.cs_owner AS cs_owner FROM accounts JOIN contact_account ON contact_account.account_id = accounts.id AND contact_account.deleted_at IS NULL JOIN contacts ON contacts.id = contact_account.contact_id AND contacts.deleted_at IS NULL",
  "query": "contacts.cs_owner IS NOT NULL AND contacts.cs_owner != ''",
  "sort": "accounts.name",
  "order_by": "ASC",
  "limit": 100,
  "offset": 0
 }
}
```

**Result:**

| account_name | owner_contact_name | cs_owner |
|---|---|---|
| Shri Krishna Electronics | Saurav Kumar | 14.00 |
| Shri Krishna Electronics | Saurav Kumar | 14.00 |
| Sukam Apps Services | Maninder Singh | 42.00 |
| Sukam Apps Services | Maninder Singh | 42.00 |


---

### Q19 · List ongoing opportunities with amount

**Verdict:** ⚠️ capped — hit the 100-row cap — the answer shown is a prefix, not the whole set

*Captured 2026-08-14 10:11:16 · 45.0s end to end*

**Clarification ladder**

| It asked | Options offered | Answer given | Picked by |
|---|---|---|---|
| Which stages should count as "ongoing"? | All stages except Closed Won / Closed Lost / Won_Discontinued / Closed Trial (i.e. live pipeline, including On Hold) · Same as above but excluding On Hold · Only the active selling stages: Qualificat… | **All stages except Closed Won / Closed Lost / Won_Discontinued / Closed Trial (i.e. live pipeline, including On Hold)** | first-option |


**What it said it would do** (confirmed before running):

> Every open-pipeline opportunity (all sales stages except Closed Won, Closed Lost, Won_Discontinued and Closed Trial, so On Hold is included), listed one row per opportunity with its amount, largest first.


**Explanation returned with the result:**

> Lists every open-pipeline opportunity (all stages except Closed Won, Closed Lost, Won_Discontinued and Closed Trial, so On Hold is included) with its stage, owner, expected close date and amount, largest amount first.


#### Query 1 · 100 records · 1301 ms

**SQL (readable form — this is *not* what goes over the wire):**

```sql
SELECT opportunities.name AS opportunity_name, opportunities.opportunity_number, opportunities.sales_stage, opportunities.assigned_user_id, opportunities.expected_closed_date, opportunities.amount
FROM opportunities
WHERE opportunities.sales_stage NOT IN ('Closed Won', 'Closed Lost', 'Won_Discontinued', 'Closed Trial')
ORDER BY opportunities.amount DESC
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "opportunities.name AS opportunity_name, opportunities.opportunity_number, opportunities.sales_stage, opportunities.assigned_user_id, opportunities.expected_closed_date, opportunities.amount",
  "query": "opportunities.sales_stage NOT IN ('Closed Won', 'Closed Lost', 'Won_Discontinued', 'Closed Trial')",
  "sort": "opportunities.amount",
  "order_by": "DESC",
  "limit": 100,
  "offset": 0
 }
}
```

**Result:**

| opportunity_name | opportunity_number | sales_stage | assigned_user_name | expected_closed_date | amount |
|---|---|---|---|---|---|
| Sangam crm - emart digital | 51555 | Qualification Done | Taufik Patel | 2026-09-23 | 3700000.00 |
| Varachha Bank_SanchayCRM | 55509 | Qualification Done | Vrushali Parekh | 2026-09-29 | 3150000.00 |
| Sarathi_324_Zebronics | 55599 | Qualification Done | Dhaval Patel | 2026-08-31 | 1728000.00 |
| Smooth - CRM - MACPOWER CNC MACHINES LIMITED | 55181 | Negotiation/Review | Mustafa Ghia | 2026-08-31 | 1500000.00 |
| Automation Opportunity For CRM-353 users-Government E Marke… | 55471 | Proposal_Price Quote | Aditya Dubey | 2026-09-01 | 1412000.00 |
| Automation Opportunity For CRM New Users - NR ( Newvest ) | 52763 | On Hold | Aditya Dubey | 2026-10-03 | 1169350.00 |
| CRM for Quest2Travel.Com Pvt Ltd-Aug -2026 | 55003 | Proposal_Price Quote | Aditya Dubey | 2026-08-31 | 842800.00 |
| Accurex_100_SangamCRMMedical | 55324 | Proposal_Price Quote | Dimple Patalia | 2026-09-08 | 785000.00 |
| Crm -metro brands | 46356 | Qualification Done | Taufik Patel | 2026-09-24 | 750000.00 |
| Sangam CRM : USAM | 52247 | Demo | Ashwathy Nair | 2026-09-02 | 735000.00 |
| Sarathi_125_Synptics | 55764 | Qualification Done | Dhaval Patel | 2026-09-30 | 600000.00 |
| Akas Infusions - 55 - Sangam CRM Medical | 55237 | Qualification Done | Shreya Parekh | 2026-08-24 | 585000.00 |

_… 88 more rows not shown._


> ⚠️ **Capped at 100 rows** (`RESULT_LIMIT`). There may be more — this result is a prefix of the real answer, ordered as the SQL says.


---

### Q20 · Leads and their status from social media

**Verdict:** ✅ ran

*Captured 2026-08-14 10:12:13 · 56.8s end to end*

**Clarification ladder**

| It asked | Options offered | Answer given | Picked by |
|---|---|---|---|
| Which lead_source values should count as "social media"? | Facebook, Instagram, LinkedIn · Facebook, Instagram, LinkedIn plus AI ChatBot / Campaign-type digital sources · Facebook only · Something else — I'll list the exact sources | **Facebook, Instagram, LinkedIn** | first-option |
| Which period should I cover? | This month (1 Aug 2026 to now) · Last 30 days · This year to date (1 Jan 2026 to now) · All time | **All time** | hint |


**What it said it would do** (confirmed before running):

> All-time leads from Facebook, Instagram and LinkedIn, grouped by lead source and status, with a count of leads in each combination.


**Explanation returned with the result:**

> All-time count of leads from Facebook, Instagram and LinkedIn, broken down by lead source and status, highest counts first.


#### Query 1 · 11 groups · 602 ms

**SQL (readable form — this is *not* what goes over the wire):**

```sql
SELECT leads.lead_source, leads.status, COUNT(leads.id) AS total_leads
FROM leads
WHERE leads.lead_source IN ('Facebook', 'Instagram', 'LinkedIn')
GROUP BY leads.lead_source, leads.status
ORDER BY total_leads DESC
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "leads.lead_source, leads.status, COUNT(leads.id) AS total_leads",
  "query": "leads.lead_source IN ('Facebook', 'Instagram', 'LinkedIn') GROUP BY leads.lead_source, leads.status",
  "sort": "total_leads",
  "order_by": "DESC",
  "limit": 100,
  "offset": 0
 }
}
```

**Result:**

| lead_source | status | total_leads |
|---|---|---|
| Facebook | Dead | 5946 |
| LinkedIn | Dead | 1176 |
| Facebook | Converted | 255 |
| Facebook | Recycled | 200 |
| LinkedIn | Converted | 69 |
| LinkedIn | Recycled | 24 |
| Facebook |  | 18 |
| Instagram | Dead | 7 |
| LinkedIn | In Process | 5 |
| Instagram | Converted | 2 |
| LinkedIn | New | 1 |


---

### Q21 · Sangam CRM converted leads list with customer name in last 3 months

**Verdict:** ✅ ran

*Captured 2026-08-14 10:13:25 · 70.1s end to end*

**Clarification ladder**

| It asked | Options offered | Answer given | Picked by |
|---|---|---|---|
| Which Sangam CRM product key should I match on `product_sub_category`? | 'sangam_crm' only · 'Sangam CRM ITSM' only · Both 'sangam_crm' and 'Sangam CRM ITSM' | **'sangam_crm' only** | first-option |
| For "last 3 months", which date should I filter on? | Lead created date (created_at) · Lead closed/converted date (closed_date) | **Lead closed/converted date (closed_date)** | hint |


**What it said it would do** (confirmed before running):

> List of Sangam CRM leads that reached Converted status, with the customer name, closed on or after 2026-05-14 (last 3 months), newest first.


**Explanation returned with the result:**

> Lists every Sangam CRM lead with status Converted whose closed_date falls in the last 3 months, showing the customer name, lead number, source, owner and close date, newest first.


#### Query 1 · 29 records · 433 ms

**SQL (readable form — this is *not* what goes over the wire):**

```sql
SELECT leads.name AS customer_name, leads.lead_number, leads.status, leads.lead_source, leads.assigned_user_id, leads.closed_date
FROM leads
WHERE leads.product_sub_category = 'sangam_crm' AND leads.status = 'Converted' AND leads.closed_date >= '2026-05-14 00:00:00'
ORDER BY leads.closed_date DESC
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "leads.name AS customer_name, leads.lead_number, leads.status, leads.lead_source, leads.assigned_user_id, leads.closed_date",
  "query": "leads.product_sub_category = 'sangam_crm' AND leads.status = 'Converted' AND leads.closed_date >= '2026-05-14 00:00:00'",
  "sort": "leads.closed_date",
  "order_by": "DESC",
  "limit": 100,
  "offset": 0
 }
}
```

**Result:**

| customer_name | lead_number | status | lead_source | assigned_user_name | closed_date |
|---|---|---|---|---|---|
| Mohmmad Shakir S Siddiqui | 169162 | Converted | Web Site | Mustafa Ghia | 2026-08-03 |
| Sumit Sharma | 168796 | Converted | Web Site | Mustafa Ghia | 2026-07-31 |
| Prashant Patil | 168896 | Converted | Web Site | Mustafa Ghia | 2026-07-28 |
| Sanjay Joshi | 168839 | Converted | Web Site | Mustafa Ghia | 2026-07-25 |
| Bhavesh Gohel | 168863 | Converted | Web Site | Mustafa Ghia | 2026-07-25 |
| Shilpa Shriyan | 168833 | Converted | Web Site | Mustafa Ghia | 2026-07-21 |
| Akhilesh Kothari | 168808 | Converted | Partner | Monika Shah | 2026-07-17 |
| Pramod Bhatkar | 167097 | Converted | WhatsAPP | Monika Shah | 2026-07-14 |
| Ravi Kumar | 167042 | Converted | Call | Monika Shah | 2026-07-11 |
| Rohit Kumar | 167035 | Converted | Web Site | Ashwathy Nair | 2026-07-11 |
| Chirag Patel | 166887 | Converted | Reference | Taufik Patel | 2026-07-06 |
| Priti Upadhyay | 164492 | Converted | Call | Monika Shah | 2026-06-30 |

_… 17 more rows not shown._


---

### Q22 · Opportunities closed by Frenil

**Verdict:** ⚠️ no query — summarize

*Captured 2026-08-14 10:15:15 · 109.1s end to end*


> **Why this question is here.** **Dead end — see OPEN-9.** Same missing name-to-id lookup as `Q13`, but a worse failure mode: the ladder hit its backstop and `/api/confirm` replied with a second `summarize` carrying an empty plan, which the browser renders as another confirm button.

**Clarification ladder**

| It asked | Options offered | Answer given | Picked by |
|---|---|---|---|
| What should "closed" cover for Frenil's opportunities? | Closed Won only · Closed Won and Closed Lost (all closed outcomes) · Every closed stage including Won_Discontinued and Closed Trial · Closed Won, Closed Lost and win % side by side | **Closed Won only** | hint |
| Which period should I use for Frenil's Closed Won opportunities? | This month (Aug 2026) · This quarter (Jul 2026 to now) · This year to date (2026) · All time | **This year to date (2026)** | hint |
| My verified schema covers the Opportunity table only — it has `assigned_user_id` but no user-name field I can safely fi… | _free text_ | **Opportunities assigned to Frenil that reached a closed stage.** | freetext |
| I still need something I can filter on for Frenil — the Opportunity table stores only `assigned_user_id`, and no name f… | I'll paste Frenil's CRM user id · Run it for all owners — one row per assigned_user_id, with the name shown beside each id, and I'll read Frenil's row | **I'll paste Frenil's CRM user id** | first-option |


**What it said it would do** (confirmed before running):

> I have asked as much as I should. Here is what I can run with what you have told me.


---

### Q23 · Event wise leads and opportunity summaries

**Verdict:** ⚠️ capped — hit the 100-row cap — the answer shown is a prefix, not the whole set

*Captured 2026-08-14 10:16:33 · 76.8s end to end*


> **Why this question is here.** **Invented pivot — see OPEN-10.** Two of the three queries join through `event_management_lead`, which is not in the schema. The real path is `event_management_event_member` -> `EventMember`. Both returned 0 rows with no error, which is indistinguishable from a genuine 'no leads for these events'.

**Clarification ladder**

| It asked | Options offered | Answer given | Picked by |
|---|---|---|---|
| Which time period should I cover? | This month (Aug 2026) · This quarter (Jul 2026 to now) · This year to date (2026) · Last 12 months · All time | **All time** | hint |


**What it said it would do** (confirmed before running):

> One event-wise table, all time, merging three views on the same event key: each event's own details and headline counters, its linked leads (total, converted, dead, expected amount), and the opportunities raised from those linked leads (total, won, lost, won amount).


**Explanation returned with the result:**

> For every event, all time, this returns the event's own details and headline counters alongside its linked leads (total, converted, dead, expected amount) and the opportunities raised from those leads (total, won, lost, won amount), merged into one row per event.


#### Query 1 — Event details and counters · 100 records · 369 ms

**SQL (readable form — this is *not* what goes over the wire):**

```sql
SELECT event_management.id AS event_id, event_management.name AS event_name, event_management.event_date_time, event_management.event_status, event_management.event_type, event_management.total_invited, event_management.total_registered, event_management.total_attended, event_management.total_leads_qualified
FROM event_management
ORDER BY event_management.event_date_time DESC
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "event_management.id AS event_id, event_management.name AS event_name, event_management.event_date_time, event_management.event_status, event_management.event_type, event_management.total_invited, event_management.total_registered, event_management.total_attended, event_management.total_leads_qualified",
  "sort": "event_management.event_date_time",
  "order_by": "DESC",
  "limit": 100,
  "offset": 0
 }
}
```

**Result:**

| event_id | event_name | event_date_time | event_status | event_type | total_invited | total_registered | total_attended | total_leads_qualified |
|---|---|---|---|---|---|---|---|---|
| d0a50252-8825-4762-9b53-b26843cd0f4b | AAFM India - Ludhiana - [Sanchay CRM] | 2026-09-19 04:00:00 | Planned | offline | 0 | 0 | 0 | 0 |
| 3747424c-4a42-4df2-93d1-ef9a00fe2e4c | AAFM India - Indore - [Sanchay CRM] | 2026-08-22 04:00:00 | Planned | offline | 0 | 0 | 0 | 0 |
| 72b3e29b-acd2-48c4-8a6c-3ebb656302d9 | Saaransh - Session for Partners (Wednesday, 19th August 202… | 2026-08-19 11:00:00 | Planned | online | 0 | 0 | 0 | 0 |
| 72d15a3e-27db-4004-8bdb-70f07f815718 | Conversational Intelligence for Every Customer Touchpoint (… | 2026-08-18 11:00:00 | Planned | online | 0 | 0 | 0 | 0 |
| 20cb93af-6962-4daa-8867-dd42d6be1260 | Test Event | 2026-08-14 12:35:00 | Planned | online | 0 | 0 | 0 | 0 |
| a121d21d-3ba6-47c9-9a6a-8abc40c4cc86 | Last Interaction Feature - Sanchay CRM | 2026-08-14 11:00:00 | Planned | online | 0 | 23 | 0 | 0 |
| dcc354a8-0a10-4ec1-ad54-b60a53890512 | Test Event Enjay | 2026-08-14 06:25:00 | Planned | online | 0 | 0 | 0 | 0 |
| 371c46c4-292e-4c52-aa3a-37262772a806 | Celebration & Announcement Feature - Sangam CRM | 2026-08-14 05:30:00 | Planned | online | 0 | 6 | 0 | 0 |
| afe22505-2a41-4e42-9bc5-80bd5e593fbf | See what's really happening in every client conversation. | 2026-08-12 11:00:00 | Planned | online | 0 | 99 | 0 | 0 |
| 2df23b89-a5ba-4fca-892a-4485885aca5f | Saaransh - Session for Partners (Tues, 11th August 2026) | 2026-08-11 11:00:00 | Planned | online | 0 | 110 | 0 | 0 |
| a216bb58-4307-436b-bef1-a7b89704961b | Turn Every Business Card into a Business Opportunity with S… | 2026-08-08 11:00:00 | Planned | online | 1 | 64 | 0 | 0 |
| 89b5953a-4e73-4427-a7e3-401c960848e3 | AAFM India - Jaipur - [Sanchay CRM] | 2026-08-08 04:00:00 | Planned | offline | 0 | 0 | 0 | 0 |

_… 88 more rows not shown._


> ⚠️ **Capped at 100 rows** (`RESULT_LIMIT`). There may be more — this result is a prefix of the real answer, ordered as the SQL says.


#### Query 2 — Leads linked to each event · 0 groups · 2860 ms

**SQL (readable form — this is *not* what goes over the wire):**

```sql
SELECT event_management_lead.event_management_id AS event_id, COUNT(leads.id) AS total_leads, SUM(CASE WHEN leads.status = 'Converted' THEN 1 ELSE 0 END) AS converted_leads, SUM(CASE WHEN leads.status = 'Dead' THEN 1 ELSE 0 END) AS dead_leads, SUM(leads_cstm.expected_amount_c) AS expected_amount
FROM leads
JOIN event_management_lead ON event_management_lead.lead_id = leads.id AND event_management_lead.deleted_at IS NULL
GROUP BY event_management_lead.event_management_id
ORDER BY total_leads DESC
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "event_management_lead.event_management_id AS event_id, COUNT(leads.id) AS total_leads, SUM(CASE WHEN leads.status = 'Converted' THEN 1 ELSE 0 END) AS converted_leads, SUM(CASE WHEN leads.status = 'Dead' THEN 1 ELSE 0 END) AS dead_leads, SUM(leads_cstm.expected_amount_c) AS expected_amount FROM leads JOIN event_management_lead ON event_management_lead.lead_id = leads.id AND event_management_lead.deleted_at IS NULL",
  "query": "1=1 GROUP BY event_management_lead.event_management_id",
  "sort": "total_leads",
  "order_by": "DESC",
  "limit": 100,
  "offset": 0
 }
}
```

**Result:**

_no columns returned_


#### Query 3 — Opportunities from event leads · 0 groups · 628 ms

**SQL (readable form — this is *not* what goes over the wire):**

```sql
SELECT event_management_lead.event_management_id AS event_id, COUNT(opportunities.id) AS total_opportunities, SUM(CASE WHEN opportunities.sales_stage = 'Closed Won' THEN 1 ELSE 0 END) AS won_opportunities, SUM(CASE WHEN opportunities.sales_stage = 'Closed Lost' THEN 1 ELSE 0 END) AS lost_opportunities, SUM(CASE WHEN opportunities.sales_stage = 'Closed Won' THEN opportunities.amount ELSE 0 END) AS won_amount
FROM opportunities
JOIN opportunity_lead ON opportunity_lead.opportunity_id = opportunities.id AND opportunity_lead.deleted_at IS NULL JOIN event_management_lead ON event_management_lead.lead_id = opportunity_lead.lead_id AND event_management_lead.deleted_at IS NULL
GROUP BY event_management_lead.event_management_id
ORDER BY won_amount DESC
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "event_management_lead.event_management_id AS event_id, COUNT(opportunities.id) AS total_opportunities, SUM(CASE WHEN opportunities.sales_stage = 'Closed Won' THEN 1 ELSE 0 END) AS won_opportunities, SUM(CASE WHEN opportunities.sales_stage = 'Closed Lost' THEN 1 ELSE 0 END) AS lost_opportunities, SUM(CASE WHEN opportunities.sales_stage = 'Closed Won' THEN opportunities.amount ELSE 0 END) AS won_amount FROM opportunities JOIN opportunity_lead ON opportunity_lead.opportunity_id = opportunities.id AND opportunity_lead.deleted_at IS NULL JOIN event_management_lead ON event_management_lead.lead_id = opportunity_lead.lead_id AND event_management_lead.deleted_at IS NULL",
  "query": "1=1 GROUP BY event_management_lead.event_management_id",
  "sort": "won_amount",
  "order_by": "DESC",
  "limit": 100,
  "offset": 0
 }
}
```

**Result:**

_no columns returned_


---

### Q24 · Event wise Event attendees City Wise

**Verdict:** ❌ failed — The CRM could not execute that query. The generated SQL was rejected by the database. (logged as 045928)

*Captured 2026-08-14 10:29:28 · 73.3s end to end*


> **Why this question is here.** **Invented a direct FK where a pivot is required — the same root cause as `Q23`, see OPEN-10, but this time it failed loudly.** The query joins `event_members.event_management_id`, which does not exist; the link is the `event_management_event_member` pivot. The CRM rejected it with `Unknown column ... in 'on clause'` (ref `045928`). Compare `Q23`, where the same mistake returned 0 rows and no error. Whether an invented join errors or silently returns nothing is luck, not design. (A first attempt also hit a transient malformed model reply, ref `044640`.)

**Clarification ladder**

| It asked | Options offered | Answer given | Picked by |
|---|---|---|---|
| Which period should the event attendee counts cover? | This month (Aug 2026) · This quarter (Jul 2026 to now) · This year to date (2026) · Last 12 months · All time | **All time** | hint |
| Who should count as an "attendee" in each event/city row? | Everyone on the event member list (all records) · Only those marked attendance_status = 'attended' (3,255 records) · Only those with registration_status = 'registered' · Only those who confirmed atte… | **Everyone on the event member list (all records)** | hint |


**What it said it would do** (confirmed before running):

> Event members counted by event and by city, all time — one row per event/city combination, using every event member record on the list.


**Explanation returned with the result:**

> Counts every event member record for each event and city combination across all time, sorted by the largest counts first.


#### Query 1

**SQL (readable form — this is *not* what goes over the wire):**

```sql
SELECT event_management.name AS event_name, event_members_cstm.city_c AS city, COUNT(event_members.id) AS total_attendees
FROM event_members
JOIN event_management ON event_management.id = event_members.event_management_id AND event_management.deleted_at IS NULL
WHERE event_members_cstm.city_c IS NOT NULL AND event_members_cstm.city_c != ''
GROUP BY event_management.name, event_members_cstm.city_c
ORDER BY total_attendees DESC
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "event_management.name AS event_name, event_members_cstm.city_c AS city, COUNT(event_members.id) AS total_attendees FROM event_members JOIN event_management ON event_management.id = event_members.event_management_id AND event_management.deleted_at IS NULL",
  "query": "event_members_cstm.city_c IS NOT NULL AND event_members_cstm.city_c != '' GROUP BY event_management.name, event_members_cstm.city_c",
  "sort": "total_attendees",
  "order_by": "DESC",
  "limit": 100,
  "offset": 0
 }
}
```

**Result — FAILED.** The CRM could not execute that query. The generated SQL was rejected by the database. (logged as 045928)


> **What the CRM actually said** (ref `045928`, HTTP 500):
>
> ```
> {"status":null,"message":"SQLSTATE[42S22]: Column not found: 1054 Unknown column 'event_members.event_management_id' in 'on clause' (Connection: tenant, SQL: select count(*) as aggregate from `event_members` left join `event_members_cstm` on `event_members_cstm`.`id_c` = `event_members`.`id` inner join event_management ON event_management.id = event_members.event_management_id AND event_management.deleted_at IS NULL where `event_members`.`deleted_at` is null and event_members_cstm.city_c IS NOT NULL AND event_members_cstm.city_c != '' GROUP BY event_management.name, event_members_cstm.city_c)"}
> ```


---

### Q25 · New Vs Renewal Sales Summary

**Verdict:** ✅ ran

*Captured 2026-08-14 10:17:47 · 66.6s end to end*

**Clarification ladder**

| It asked | Options offered | Answer given | Picked by |
|---|---|---|---|
| Which period should this summary cover? | This month (Aug 2026) · This quarter (Jul 2026 to now) · This year to date (2026) · Last 12 months | **This year to date (2026)** | hint |
| Which date should place an opportunity in 2026 YTD? | Closed date (closed_date) — when the deal was actually won/lost · Created date (created_at) — when the opportunity was raised · Expected close date (expected_closed_date) — forecast basis | **Closed date (closed_date) — when the deal was actually won/lost** | hint |


**What it said it would do** (confirmed before running):

> Sales summary by opportunity type (New vs Renewal, with the other types shown alongside), for opportunities whose closed_date falls in 2026 year to date, giving deal counts and revenue.


**Explanation returned with the result:**

> For opportunities closed between 1 January 2026 and today, this returns one row per opportunity type (New, Renewal, Customization, Additional Users, Existing Business) with the number of deals, how many were won and lost, the won revenue and the total revenue, ordered by won revenue highest first.


#### Query 1 · 5 groups · 1214 ms

**SQL (readable form — this is *not* what goes over the wire):**

```sql
SELECT opportunities.opportunity_type, COUNT(opportunities.id) AS total_deals, SUM(CASE WHEN opportunities.sales_stage = 'Closed Won' THEN 1 ELSE 0 END) AS won_deals, SUM(CASE WHEN opportunities.sales_stage = 'Closed Lost' THEN 1 ELSE 0 END) AS lost_deals, SUM(CASE WHEN opportunities.sales_stage = 'Closed Won' THEN opportunities.amount ELSE 0 END) AS won_amount, SUM(opportunities.amount) AS total_amount
FROM opportunities
WHERE opportunities.closed_date >= '2026-01-01 00:00:00' AND opportunities.closed_date <= '2026-08-14 23:59:59'
GROUP BY opportunities.opportunity_type
ORDER BY won_amount DESC
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "opportunities.opportunity_type, COUNT(opportunities.id) AS total_deals, SUM(CASE WHEN opportunities.sales_stage = 'Closed Won' THEN 1 ELSE 0 END) AS won_deals, SUM(CASE WHEN opportunities.sales_stage = 'Closed Lost' THEN 1 ELSE 0 END) AS lost_deals, SUM(CASE WHEN opportunities.sales_stage = 'Closed Won' THEN opportunities.amount ELSE 0 END) AS won_amount, SUM(opportunities.amount) AS total_amount",
  "query": "opportunities.closed_date >= '2026-01-01 00:00:00' AND opportunities.closed_date <= '2026-08-14 23:59:59' GROUP BY opportunities.opportunity_type",
  "sort": "won_amount",
  "order_by": "DESC",
  "limit": 100,
  "offset": 0
 }
}
```

**Result:**

| opportunity_type | total_deals | won_deals | lost_deals | won_amount | total_amount |
|---|---|---|---|---|---|
| Renewal | 4192 | 3520 | 654 | 63197906.96 | 70167214.46 |
| New | 2736 | 2016 | 701 | 28892802.26 | 99414219.15 |
| Additional Users | 658 | 644 | 14 | 2595347.53 | 3213584.93 |
| Customization | 32 | 16 | 15 | 1513670.40 | 5322716.40 |
|  | 1 | 0 | 1 | 0.00 |  |


---

### Q26 · Last Month Sales Comparison - Product Wise

**Verdict:** ✅ ran

*Captured 2026-08-14 10:31:06 · 91.3s end to end*


> **Why this question is here.** **The `*`-to-reciprocal fix working in the wild.** Two time windows in one pass via conditional `SUM(CASE WHEN closed_date IN <window>)`, with the percentage written as `/ 0.01` — the `164923` fix, on a far harder query than the one that first broke it. Note there is no zero guard on the prior period; see OPEN-11.

**Clarification ladder**

| It asked | Options offered | Answer given | Picked by |
|---|---|---|---|
| Last month is July 2026 — which baseline should I compare it against? | The month before (June 2026) · Same month last year (July 2025) · Both June 2026 and July 2025 | **The month before (June 2026)** | first-option |
| For "sales", which measure should I compare between July 2026 and June 2026? | Won revenue (SUM of amount on Closed Won) · Number of Closed Won deals · Both revenue and deal count side by side · All opportunities created, regardless of stage | **Won revenue (SUM of amount on Closed Won)** | hint |
| "Product wise" can be read two ways in this CRM — which grouping do you want? | Product Sub Category (opportunities.product_sub_category, 50,818 filled) · Product (custom field opportunities_cstm.products_c, 45,049 filled) | **Product Sub Category (opportunities.product_sub_category, 50,818 filled)** | first-option |
| Which date should place a won deal in July vs June? | Closed date (opportunities.closed_date) · Created date (opportunities.created_at) · Expected close date (opportunities.expected_closed_date) | **Closed date (opportunities.closed_date)** | first-option |


**What it said it would do** (confirmed before running):

> Won revenue by Product Sub Category for July 2026 vs June 2026, with the month-over-month change in value and percent, in a single table — one row per product_sub_category.


**Explanation returned with the result:**

> Won revenue per product sub category for July 2026 and June 2026 side by side, with the month-over-month change in value and percent, sorted by July revenue highest first.


#### Query 1 · 16 groups · 653 ms

**SQL (readable form — this is *not* what goes over the wire):**

```sql
SELECT opportunities.product_sub_category AS product_sub_category, SUM(CASE WHEN opportunities.closed_date >= '2026-07-01 00:00:00' AND opportunities.closed_date < '2026-08-01 00:00:00' THEN opportunities.amount ELSE 0 END) AS jul_2026_won_revenue, SUM(CASE WHEN opportunities.closed_date >= '2026-06-01 00:00:00' AND opportunities.closed_date < '2026-07-01 00:00:00' THEN opportunities.amount ELSE 0 END) AS jun_2026_won_revenue, SUM(CASE WHEN opportunities.closed_date >= '2026-07-01 00:00:00' AND opportunities.closed_date < '2026-08-01 00:00:00' THEN opportunities.amount ELSE 0 END) - SUM(CASE WHEN opportunities.closed_date >= '2026-06-01 00:00:00' AND opportunities.closed_date < '2026-07-01 00:00:00' THEN opportunities.amount ELSE 0 END) AS change_value, ROUND((SUM(CASE WHEN opportunities.closed_date >= '2026-07-01 00:00:00' AND opportunities.closed_date < '2026-08-01 00:00:00' THEN opportunities.amount ELSE 0 END) - SUM(CASE WHEN opportunities.closed_date >= '2026-06-01 00:00:00' AND opportunities.closed_date < '2026-07-01 00:00:00' THEN opportunities.amount ELSE 0 END)) / 0.01 / SUM(CASE WHEN opportunities.closed_date >= '2026-06-01 00:00:00' AND opportunities.closed_date < '2026-07-01 00:00:00' THEN opportunities.amount ELSE 0 END), 2) AS change_percent
FROM opportunities
WHERE opportunities.sales_stage = 'Closed Won' AND opportunities.closed_date >= '2026-06-01 00:00:00' AND opportunities.closed_date < '2026-08-01 00:00:00'
GROUP BY opportunities.product_sub_category
ORDER BY jul_2026_won_revenue DESC
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "opportunities.product_sub_category AS product_sub_category, SUM(CASE WHEN opportunities.closed_date >= '2026-07-01 00:00:00' AND opportunities.closed_date < '2026-08-01 00:00:00' THEN opportunities.amount ELSE 0 END) AS jul_2026_won_revenue, SUM(CASE WHEN opportunities.closed_date >= '2026-06-01 00:00:00' AND opportunities.closed_date < '2026-07-01 00:00:00' THEN opportunities.amount ELSE 0 END) AS jun_2026_won_revenue, SUM(CASE WHEN opportunities.closed_date >= '2026-07-01 00:00:00' AND opportunities.closed_date < '2026-08-01 00:00:00' THEN opportunities.amount ELSE 0 END) - SUM(CASE WHEN opportunities.closed_date >= '2026-06-01 00:00:00' AND opportunities.closed_date < '2026-07-01 00:00:00' THEN opportunities.amount ELSE 0 END) AS change_value, ROUND((SUM(CASE WHEN opportunities.closed_date >= '2026-07-01 00:00:00' AND opportunities.closed_date < '2026-08-01 00:00:00' THEN opportunities.amount ELSE 0 END) - SUM(CASE WHEN opportunities.closed_date >= '2026-06-01 00:00:00' AND opportunities.closed_date < '2026-07-01 00:00:00' THEN opportunities.amount ELSE 0 END)) / 0.01 / SUM(CASE WHEN opportunities.closed_date >= '2026-06-01 00:00:00' AND opportunities.closed_date < '2026-07-01 00:00:00' THEN opportunities.amount ELSE 0 END), 2) AS change_percent",
  "query": "opportunities.sales_stage = 'Closed Won' AND opportunities.closed_date >= '2026-06-01 00:00:00' AND opportunities.closed_date < '2026-08-01 00:00:00' GROUP BY opportunities.product_sub_category",
  "sort": "jul_2026_won_revenue",
  "order_by": "DESC",
  "limit": 100,
  "offset": 0
 }
}
```

**Result:**

| product_sub_category | jul_2026_won_revenue | jun_2026_won_revenue | change_value | change_percent |
|---|---|---|---|---|
| sangam_crm | 6178595.05 | 7012888.03 | -834292.98 | -11.90 |
| tallycloud | 5099283.82 | 5392192.56 | -292908.74 | -5.43 |
| Sanchay CRM | 919331.64 | 1680378.00 | -761046.36 | -45.29 |
| Enjay Synapse | 359697.69 | 1170600.02 | -810902.33 | -69.27 |
| Sanchay ONE | 99000.00 | 0.00 | 99000.00 |  |
| Sandesh Chat | 73500.00 | 45500.00 | 28000.00 | 61.54 |
| Sangam CRM ITSM | 72900.00 | 0.00 | 72900.00 |  |
| Enjay Synapse CRM | 50400.00 | 25000.00 | 25400.00 | 101.60 |
| Sugam PRO | 48750.00 | 0.00 | 48750.00 |  |
| Sarathi Field Tracking App | 46800.00 | 100630.00 | -53830.00 | -53.49 |
| Samvad Tele Caller App | 36720.00 | 43200.00 | -6480.00 | -15.00 |
| SynapseMini | 30000.00 | 191500.00 | -161500.00 | -84.33 |

_… 4 more rows not shown._


---

### Q27 · Last Month Sales Comparison - User Wise

**Verdict:** ✅ ran

*Captured 2026-08-14 10:31:57 · 50.4s end to end*


> **Why this question is here.** Same shape as `Q26` but returns no percentage column at all — which avoids the divide-by-zero rather than solving it. See OPEN-11.

**Clarification ladder**

| It asked | Options offered | Answer given | Picked by |
|---|---|---|---|
| Last month is July 2026 — which period should I compare it against? | The month before (June 2026) · The same month last year (July 2025) · This month so far (August 2026) · No comparison — just July 2026 by user | **The month before (June 2026)** | first-option |
| For "sales", which metric should I compare per user? | Won amount (SUM of amount on Closed Won) · Number of Closed Won opportunities · Both amount and count side by side | **Won amount (SUM of amount on Closed Won)** | hint |


**What it said it would do** (confirmed before running):

> Won amount per user for July 2026 vs June 2026, from Closed Won opportunities, in one table per user with both months side by side and the change between them.


**Explanation returned with the result:**

> Won amount per user for July 2026 and June 2026 side by side with the month-on-month change, from Closed Won opportunities by close date.


#### Query 1 · 52 groups · 458 ms

**SQL (readable form — this is *not* what goes over the wire):**

```sql
SELECT opportunities.assigned_user_id, SUM(CASE WHEN opportunities.closed_date >= '2026-07-01 00:00:00' AND opportunities.closed_date < '2026-08-01 00:00:00' THEN opportunities.amount ELSE 0 END) AS jul_2026_won_amount, SUM(CASE WHEN opportunities.closed_date >= '2026-06-01 00:00:00' AND opportunities.closed_date < '2026-07-01 00:00:00' THEN opportunities.amount ELSE 0 END) AS jun_2026_won_amount, SUM(CASE WHEN opportunities.closed_date >= '2026-07-01 00:00:00' AND opportunities.closed_date < '2026-08-01 00:00:00' THEN opportunities.amount ELSE 0 END) - SUM(CASE WHEN opportunities.closed_date >= '2026-06-01 00:00:00' AND opportunities.closed_date < '2026-07-01 00:00:00' THEN opportunities.amount ELSE 0 END) AS change_amount
FROM opportunities
WHERE opportunities.sales_stage = 'Closed Won' AND opportunities.closed_date >= '2026-06-01 00:00:00' AND opportunities.closed_date < '2026-08-01 00:00:00'
GROUP BY opportunities.assigned_user_id
ORDER BY jul_2026_won_amount DESC
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "opportunities.assigned_user_id, SUM(CASE WHEN opportunities.closed_date >= '2026-07-01 00:00:00' AND opportunities.closed_date < '2026-08-01 00:00:00' THEN opportunities.amount ELSE 0 END) AS jul_2026_won_amount, SUM(CASE WHEN opportunities.closed_date >= '2026-06-01 00:00:00' AND opportunities.closed_date < '2026-07-01 00:00:00' THEN opportunities.amount ELSE 0 END) AS jun_2026_won_amount, SUM(CASE WHEN opportunities.closed_date >= '2026-07-01 00:00:00' AND opportunities.closed_date < '2026-08-01 00:00:00' THEN opportunities.amount ELSE 0 END) - SUM(CASE WHEN opportunities.closed_date >= '2026-06-01 00:00:00' AND opportunities.closed_date < '2026-07-01 00:00:00' THEN opportunities.amount ELSE 0 END) AS change_amount",
  "query": "opportunities.sales_stage = 'Closed Won' AND opportunities.closed_date >= '2026-06-01 00:00:00' AND opportunities.closed_date < '2026-08-01 00:00:00' GROUP BY opportunities.assigned_user_id",
  "sort": "jul_2026_won_amount",
  "order_by": "DESC",
  "limit": 100,
  "offset": 0
 }
}
```

**Result:**

| assigned_user_name | jul_2026_won_amount | jun_2026_won_amount | change_amount |
|---|---|---|---|
| Aditya Dubey | 4647102.38 | 7897263.05 | -3250160.67 |
| Radhika Saraswat | 3414493.50 | 2816733.80 | 597759.70 |
| Mustafa Ghia | 2687232.00 | 1237930.00 | 1449302.00 |
| Arman Khan | 559769.00 | 691011.00 | -131242.00 |
| Dhaval Patel | 434563.00 | 459864.00 | -25301.00 |
| Bhargav Halpati | 229993.32 | 964598.76 | -734605.44 |
| Ashwathy Nair | 134900.00 | 77000.00 | 57900.00 |
| Prt Muralidhar Choudhary | 113170.00 | 42900.00 | 70270.00 |
| Prt Anita Jaiswal | 96730.00 | 95035.00 | 1695.00 |
| Hit Bhanushali | 95190.00 | 0.00 | 95190.00 |
| Abhijeet Singh | 77000.00 | 45000.00 | 32000.00 |
| Keyur Tandel | 73500.00 | 45500.00 | 28000.00 |

_… 40 more rows not shown._


---

### Q28 · Last Month Sales Comparison - Sales Type Wise

**Verdict:** ✅ ran

*Captured 2026-08-14 10:33:00 · 61.4s end to end*


> **Why this question is here.** Third instance of the same shape, and a third distinct column set (`mom_difference`). Together `Q26`/`Q27`/`Q28` are the evidence for OPEN-11: individually correct, mutually inconsistent.

**Clarification ladder**

| It asked | Options offered | Answer given | Picked by |
|---|---|---|---|
| Last month is July 2026 — what should I compare it against? | The month before (June 2026) · The same month last year (July 2025) · Both June 2026 and July 2025 | **The month before (June 2026)** | first-option |
| For the July vs June comparison of Closed Won deals by sales type, which measure do you want? | Total amount (revenue) · Number of deals (count) · Both amount and count side by side | **Total amount (revenue)** | first-option |


**What it said it would do** (confirmed before running):

> Closed Won revenue by sales type (opportunity_type), comparing July 2026 against June 2026 in one table, with the month-over-month difference.


**Explanation returned with the result:**

> Closed Won revenue for each sales type, showing July 2026, June 2026 and the month-over-month difference side by side, sorted by July revenue highest first.


#### Query 1 · 4 groups · 574 ms

**SQL (readable form — this is *not* what goes over the wire):**

```sql
SELECT opportunities.opportunity_type, SUM(CASE WHEN opportunities.closed_date >= '2026-07-01 00:00:00' AND opportunities.closed_date < '2026-08-01 00:00:00' THEN opportunities.amount ELSE 0 END) AS jul_2026_revenue, SUM(CASE WHEN opportunities.closed_date >= '2026-06-01 00:00:00' AND opportunities.closed_date < '2026-07-01 00:00:00' THEN opportunities.amount ELSE 0 END) AS jun_2026_revenue, SUM(CASE WHEN opportunities.closed_date >= '2026-07-01 00:00:00' AND opportunities.closed_date < '2026-08-01 00:00:00' THEN opportunities.amount WHEN opportunities.closed_date >= '2026-06-01 00:00:00' AND opportunities.closed_date < '2026-07-01 00:00:00' THEN -opportunities.amount ELSE 0 END) AS mom_difference
FROM opportunities
WHERE opportunities.sales_stage = 'Closed Won' AND opportunities.closed_date >= '2026-06-01 00:00:00' AND opportunities.closed_date < '2026-08-01 00:00:00'
GROUP BY opportunities.opportunity_type
ORDER BY jul_2026_revenue DESC
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "opportunities.opportunity_type, SUM(CASE WHEN opportunities.closed_date >= '2026-07-01 00:00:00' AND opportunities.closed_date < '2026-08-01 00:00:00' THEN opportunities.amount ELSE 0 END) AS jul_2026_revenue, SUM(CASE WHEN opportunities.closed_date >= '2026-06-01 00:00:00' AND opportunities.closed_date < '2026-07-01 00:00:00' THEN opportunities.amount ELSE 0 END) AS jun_2026_revenue, SUM(CASE WHEN opportunities.closed_date >= '2026-07-01 00:00:00' AND opportunities.closed_date < '2026-08-01 00:00:00' THEN opportunities.amount WHEN opportunities.closed_date >= '2026-06-01 00:00:00' AND opportunities.closed_date < '2026-07-01 00:00:00' THEN -opportunities.amount ELSE 0 END) AS mom_difference",
  "query": "opportunities.sales_stage = 'Closed Won' AND opportunities.closed_date >= '2026-06-01 00:00:00' AND opportunities.closed_date < '2026-08-01 00:00:00' GROUP BY opportunities.opportunity_type",
  "sort": "jul_2026_revenue",
  "order_by": "DESC",
  "limit": 100,
  "offset": 0
 }
}
```

**Result:**

| opportunity_type | jul_2026_revenue | jun_2026_revenue | mom_difference |
|---|---|---|---|
| Renewal | 8210040.56 | 11516012.90 | -3305972.34 |
| New | 3991895.64 | 3695150.00 | 296745.64 |
| Customization | 579000.00 | 40500.00 | 538500.00 |
| Additional Users | 270082.00 | 490225.71 | -220143.71 |


---

### Q29 · City Wise Leads for different product

**Verdict:** ⚠️ capped — hit the 100-row cap — the answer shown is a prefix, not the whole set

*Captured 2026-08-14 10:45:57 · 55.1s end to end*

**Clarification ladder**

| It asked | Options offered | Answer given | Picked by |
|---|---|---|---|
| Which period should I count leads for? | This month (Aug 2026) · This year to date (2026) · Last 30 days · All time | **This year to date (2026)** | hint |
| Which product field should the breakdown use? | Product sub-category (leads.product_sub_category, filled on 147,332 leads) · Products custom field (leads_cstm.products_c, filled on 129,643 leads) | **Product sub-category (leads.product_sub_category, filled on 147,332 leads)** | first-option |


**What it said it would do** (confirmed before running):

> Leads created in 2026 year to date, broken down by city and product sub-category, with a lead count per combination.


**Explanation returned with the result:**

> Counts leads created since 1 January 2026, one row per city and product sub-category combination, highest lead count first.


#### Query 1 · 100 groups · 1032 ms

**SQL (readable form — this is *not* what goes over the wire):**

```sql
SELECT leads.city, leads.product_sub_category, COUNT(leads.id) AS total_leads
FROM leads
WHERE leads.created_at >= '2026-01-01 00:00:00' AND leads.city IS NOT NULL AND leads.product_sub_category IS NOT NULL
GROUP BY leads.city, leads.product_sub_category
ORDER BY total_leads DESC
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "leads.city, leads.product_sub_category, COUNT(leads.id) AS total_leads",
  "query": "leads.created_at >= '2026-01-01 00:00:00' AND leads.city IS NOT NULL AND leads.product_sub_category IS NOT NULL GROUP BY leads.city, leads.product_sub_category",
  "sort": "total_leads",
  "order_by": "DESC",
  "limit": 100,
  "offset": 0
 }
}
```

**Result:**

| city | product_sub_category | total_leads |
|---|---|---|
| Chennai | Sanchay CRM | 1661 |
| Pune | tallycloud | 181 |
| Mumbai | Sanchay CRM | 149 |
| Mumbai | tallycloud | 140 |
| Hyderabad | tallycloud | 67 |
| Chennai | Sangam CRM Medical | 49 |
| Mumbai | sangam_crm | 49 |
| Bengaluru | tallycloud | 43 |
| Chennai | tallycloud | 40 |
| Indore | tallycloud | 39 |
| Ahmedabad | Sanchay CRM | 36 |
| Pune | Sanchay CRM | 35 |

_… 88 more rows not shown._


> ⚠️ **Capped at 100 rows** (`RESULT_LIMIT`). There may be more — this result is a prefix of the real answer, ordered as the SQL says.


---

### Q30 · Untouched leads from last 10 days with followup date in current month

**Verdict:** ⚠️ zero rows — ran cleanly but returned nothing — check the filter

*Captured 2026-08-14 10:33:44 · 36.7s end to end*


> **Why this question is here.** **Wrong answer, not an empty one — see OPEN-12.** `leads.untouched_since` stores a duration *string* (`'99 Days, 7 Hours, 55 Minutes'`), so `untouched_since >= NOW() - INTERVAL 10 DAY` matches nothing and returns 0 rows without error. Probed live: the same window written against the numeric sibling `untouched_since_days <= 10` returns **553 rows**. The empty table below is a bug, not a finding.

**Clarification ladder**

| It asked | Options offered | Answer given | Picked by |
|---|---|---|---|
| How should I read "untouched from last 10 days"? | Leads untouched for 10 or more days (untouched_since_days >= 10) · Leads whose untouched period started within the last 10 days (untouched_since >= NOW() - INTERVAL 10 DAY) · Leads created in the las… | **Leads whose untouched period started within the last 10 days (untouched_since >= NOW() - INTERVAL 10 DAY)** | hint |


**What it said it would do** (confirmed before running):

> Leads whose untouched period started in the last 10 days and whose next followup date falls in the current month (August 2026), listed one row per lead with owner, status, source and the untouched/followup dates.


**Explanation returned with the result:**

> Lists each lead whose untouched period began within the last 10 days and whose next followup date falls in August 2026, with its owner, status, source and untouched/followup dates, ordered by followup date.


#### Query 1 · 0 records · 612 ms

**SQL (readable form — this is *not* what goes over the wire):**

```sql
SELECT leads.id AS lead_id, leads.name AS lead_name, leads.assigned_user_id, leads.status, leads.lead_source, leads.untouched_since, leads.untouched_since_days, leads.next_followup_date, leads.next_followup_type
FROM leads
WHERE leads.untouched_since >= NOW() - INTERVAL 10 DAY AND leads.next_followup_date >= '2026-08-01 00:00:00' AND leads.next_followup_date < '2026-09-01 00:00:00'
ORDER BY leads.next_followup_date ASC
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "leads.id AS lead_id, leads.name AS lead_name, leads.assigned_user_id, leads.status, leads.lead_source, leads.untouched_since, leads.untouched_since_days, leads.next_followup_date, leads.next_followup_type",
  "query": "leads.untouched_since >= NOW() - INTERVAL 10 DAY AND leads.next_followup_date >= '2026-08-01 00:00:00' AND leads.next_followup_date < '2026-09-01 00:00:00'",
  "sort": "leads.next_followup_date",
  "order_by": "ASC",
  "limit": 100,
  "offset": 0
 }
}
```

**Result:**

_no columns returned_


---

### Q31 · Month on Month Leads Flow

**Verdict:** ⚠️ ran with warnings — group_by uses select alias(es) lead_month; the endpoint's pagination count query cannot see them.

*Captured 2026-08-14 10:34:19 · 34.3s end to end*


> **Why this question is here.** The `151848` regression case, and the fix holds: the readable SQL shows `GROUP BY lead_month` (the alias) while the payload carries the expanded `GROUP BY DATE_FORMAT(leads.created_at, '%Y-%m')`. The user reads the friendly form; the API gets the executable one.

**Clarification ladder**

| It asked | Options offered | Answer given | Picked by |
|---|---|---|---|
| Which period should the month-on-month view cover? | Last 6 months · Last 12 months · This year to date (Jan 2026 - now) · All time | **This year to date (Jan 2026 - now)** | hint |


**What it said it would do** (confirmed before running):

> Leads created month by month for 2026 year to date (Jan 2026 - 14 Aug 2026), showing total leads created plus converted and dead counts per month.


**Explanation returned with the result:**

> Leads created each month from January 2026 to date, with total, converted and dead counts per month, oldest month first.


#### Query 1 · 8 groups · 1034 ms

**SQL (readable form — this is *not* what goes over the wire):**

```sql
SELECT DATE_FORMAT(leads.created_at, '%Y-%m') AS lead_month, COUNT(leads.id) AS total_leads, SUM(CASE WHEN leads.status = 'Converted' THEN 1 ELSE 0 END) AS converted_leads, SUM(CASE WHEN leads.status = 'Dead' THEN 1 ELSE 0 END) AS dead_leads
FROM leads
WHERE leads.created_at >= '2026-01-01 00:00:00'
GROUP BY lead_month
ORDER BY lead_month ASC
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "DATE_FORMAT(leads.created_at, '%Y-%m') AS lead_month, COUNT(leads.id) AS total_leads, SUM(CASE WHEN leads.status = 'Converted' THEN 1 ELSE 0 END) AS converted_leads, SUM(CASE WHEN leads.status = 'Dead' THEN 1 ELSE 0 END) AS dead_leads",
  "query": "leads.created_at >= '2026-01-01 00:00:00' GROUP BY DATE_FORMAT(leads.created_at, '%Y-%m')",
  "sort": "lead_month",
  "order_by": "ASC",
  "limit": 100,
  "offset": 0
 }
}
```

**Result:**

| lead_month | total_leads | converted_leads | dead_leads |
|---|---|---|---|
| 2026-01 | 1225 | 181 | 992 |
| 2026-02 | 757 | 207 | 539 |
| 2026-03 | 529 | 185 | 323 |
| 2026-04 | 546 | 197 | 319 |
| 2026-05 | 408 | 186 | 195 |
| 2026-06 | 2624 | 190 | 2377 |
| 2026-07 | 2177 | 176 | 1732 |
| 2026-08 | 298 | 66 | 10 |


**Warnings:**

- group_by uses select alias(es) lead_month; the endpoint's pagination count query cannot see them.


---

### Q32 · Which Lead Source is performing better

**Verdict:** ✅ ran

*Captured 2026-08-14 10:35:00 · 40.0s end to end*


> **Why this question is here.** SQL correct, ranking misleading — see OPEN-2. Sorting a conversion rate with no volume floor puts two sources totalling **four leads** above Partner's 1,192 leads at 83.31%.

**Clarification ladder**

| It asked | Options offered | Answer given | Picked by |
|---|---|---|---|
| Which period should I measure lead source performance over? | This month (1 Aug 2026 to now) · This quarter (1 Jul 2026 to now) · This year to date (1 Jan 2026 to now) · Last 30 days · All time | **This year to date (1 Jan 2026 to now)** | hint |


**What it said it would do** (confirmed before running):

> Leads grouped by lead source, created 1 Jan 2026 to now, showing total leads, converted, dead, and conversion %, sorted by conversion % descending.


**Explanation returned with the result:**

> Returns one row per lead source for leads created since 1 Jan 2026, with total leads, converted leads, dead leads and the conversion percentage, sorted from highest conversion rate down.


#### Query 1 · 29 groups · 803 ms

**SQL (readable form — this is *not* what goes over the wire):**

```sql
SELECT leads.lead_source, COUNT(leads.id) AS total_leads, SUM(CASE WHEN leads.status = 'Converted' THEN 1 ELSE 0 END) AS converted_leads, SUM(CASE WHEN leads.status = 'Dead' THEN 1 ELSE 0 END) AS dead_leads, ROUND(SUM(CASE WHEN leads.status = 'Converted' THEN 1 ELSE 0 END) / 0.01 / COUNT(leads.id), 2) AS conversion_pct
FROM leads
WHERE leads.created_at >= '2026-01-01 00:00:00' AND leads.lead_source IS NOT NULL
GROUP BY leads.lead_source
ORDER BY conversion_pct DESC
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "leads.lead_source, COUNT(leads.id) AS total_leads, SUM(CASE WHEN leads.status = 'Converted' THEN 1 ELSE 0 END) AS converted_leads, SUM(CASE WHEN leads.status = 'Dead' THEN 1 ELSE 0 END) AS dead_leads, ROUND(SUM(CASE WHEN leads.status = 'Converted' THEN 1 ELSE 0 END) / 0.01 / COUNT(leads.id), 2) AS conversion_pct",
  "query": "leads.created_at >= '2026-01-01 00:00:00' AND leads.lead_source IS NOT NULL GROUP BY leads.lead_source",
  "sort": "conversion_pct",
  "order_by": "DESC",
  "limit": 100,
  "offset": 0
 }
}
```

**Result:**

| lead_source | total_leads | converted_leads | dead_leads | conversion_pct |
|---|---|---|---|---|
| Cross Selling | 3 | 3 | 0 | 100.00 |
| Google Adwards | 1 | 1 | 0 | 100.00 |
| Partner | 1192 | 993 | 132 | 83.31 |
| Free Sangam CRM | 3 | 2 | 1 | 66.67 |
| Walk_in | 6 | 4 | 1 | 66.67 |
| Razorpay | 23 | 12 | 11 | 52.17 |
| Campaign | 4 | 2 | 0 | 50.00 |
| Existing Customer | 36 | 16 | 10 | 44.44 |
| Call | 19 | 8 | 10 | 42.11 |
| WhatsAPP | 15 | 6 | 9 | 40.00 |
| Reference | 115 | 38 | 54 | 33.04 |
| Other | 19 | 4 | 13 | 21.05 |

_… 17 more rows not shown._


---

### Q33 · User Wise Leads Performance

**Verdict:** ✅ ran

*Captured 2026-08-14 10:35:33 · 31.8s end to end*

**Clarification ladder**

| It asked | Options offered | Answer given | Picked by |
|---|---|---|---|
| Which period should I use for the leads? | This month (Aug 2026) · This quarter (Jul 1 2026 onward) · This year to date (2026) · Last 30 days · All time | **This year to date (2026)** | hint |


**What it said it would do** (confirmed before running):

> Leads created this year to date (2026-01-01 onwards), grouped by assigned user, showing total leads, converted, dead and conversion %.


**Explanation returned with the result:**

> Leads created since 1 January 2026 broken down by the user they are assigned to, with total, converted and dead counts plus the conversion percentage, highest lead volume first.


#### Query 1 · 53 groups · 938 ms

**SQL (readable form — this is *not* what goes over the wire):**

```sql
SELECT leads.assigned_user_id, COUNT(leads.id) AS total_leads, SUM(CASE WHEN leads.status = 'Converted' THEN 1 ELSE 0 END) AS converted_leads, SUM(CASE WHEN leads.status = 'Dead' THEN 1 ELSE 0 END) AS dead_leads, ROUND(SUM(CASE WHEN leads.status = 'Converted' THEN 1 ELSE 0 END) / 0.01 / COUNT(leads.id), 2) AS conversion_pct
FROM leads
WHERE leads.created_at >= '2026-01-01 00:00:00'
GROUP BY leads.assigned_user_id
ORDER BY total_leads DESC
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "leads.assigned_user_id, COUNT(leads.id) AS total_leads, SUM(CASE WHEN leads.status = 'Converted' THEN 1 ELSE 0 END) AS converted_leads, SUM(CASE WHEN leads.status = 'Dead' THEN 1 ELSE 0 END) AS dead_leads, ROUND(SUM(CASE WHEN leads.status = 'Converted' THEN 1 ELSE 0 END) / 0.01 / COUNT(leads.id), 2) AS conversion_pct",
  "query": "leads.created_at >= '2026-01-01 00:00:00' GROUP BY leads.assigned_user_id",
  "sort": "total_leads",
  "order_by": "DESC",
  "limit": 100,
  "offset": 0
 }
}
```

**Result:**

| assigned_user_name | total_leads | converted_leads | dead_leads | conversion_pct |
|---|---|---|---|---|
| Dimple Patalia | 2490 | 20 | 2382 | 0.80 |
| Vrushali Parekh | 2004 | 30 | 1943 | 1.50 |
| Arman Khan | 660 | 605 | 30 | 91.67 |
| Dhaval Patel | 570 | 374 | 163 | 65.61 |
| Abhijeet Singh | 333 | 9 | 281 | 2.70 |
| Shreya Parekh | 279 | 29 | 132 | 10.39 |
| Simran Wadekar | 244 | 27 | 217 | 11.07 |
| Hit Bhanushali | 238 | 23 | 153 | 9.66 |
| Nirbhay Patel | 200 | 35 | 165 | 17.50 |
| Pavan Joshi | 177 | 5 | 114 | 2.82 |
| Mustafa Ghia | 174 | 38 | 125 | 21.84 |
| Shivani Patel | 156 | 1 | 155 | 0.64 |

_… 41 more rows not shown._


---

### Q35 · Sales Projection

**Verdict:** ❌ failed — The CRM could not execute that query. The generated SQL was rejected by the database. (logged as 050700)

*Captured 2026-08-14 10:37:00 · 86.1s end to end*


> **Why this question is here.** **Duplicate `_cstm` join — see OPEN-13.** The API auto-joins `opportunities_cstm` for the base table; the model joined it again explicitly, so the executed SQL carried it twice and died on `Not unique table/alias` (ref `050700`). The join was never needed — the custom column was already in scope.

**Clarification ladder**

| It asked | Options offered | Answer given | Picked by |
|---|---|---|---|
| Which future period should the projection cover? | Rest of this month (Aug 2026) · This quarter (Jul–Sep 2026) · Next 3 months (Aug–Oct 2026) · Rest of this year (to Dec 2026) | **Next 3 months (Aug–Oct 2026)** | hint |
| Which value should the projection add up for opportunities expected to close in Aug–Oct 2026? | Opportunity amount · Total contract value (total_contract_value_c) · Gross profit · Just the count of opportunities | **Opportunity amount** | first-option |
| Which opportunities should the projection include, based on expected close date in Aug–Oct 2026? | Open pipeline only — exclude Closed Won, Closed Lost, Won_Discontinued, Closed Trial · Open pipeline plus already Closed Won in the window · Every opportunity in the window regardless of sales stage | **Open pipeline only — exclude Closed Won, Closed Lost, Won_Discontinued, Closed Trial** | hint |


**What it said it would do** (confirmed before running):

> Open-pipeline sales projection for Aug–Oct 2026: total opportunity amount expected to close in that window, broken down by expected close month, excluding Closed Won, Closed Lost, Won_Discontinued and Closed Trial.


**Explanation returned with the result:**

> Total open-pipeline opportunity amount and opportunity count expected to close in August-October 2026, broken down by expected close month.


#### Query 1 — Open pipeline projection by expected close month (Aug-Oct 2026)

**SQL (readable form — this is *not* what goes over the wire):**

```sql
SELECT opportunities_cstm.expected_month_c AS expected_month, COUNT(opportunities.id) AS open_opportunities, SUM(opportunities.amount) AS projected_amount
FROM opportunities
JOIN opportunities_cstm ON opportunities_cstm.id_c = opportunities.id
WHERE opportunities.expected_closed_date >= '2026-08-01 00:00:00' AND opportunities.expected_closed_date < '2026-11-01 00:00:00' AND opportunities.sales_stage NOT IN ('Closed Won', 'Closed Lost', 'Won_Discontinued', 'Closed Trial')
GROUP BY opportunities_cstm.expected_month_c
ORDER BY expected_month ASC
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "opportunities_cstm.expected_month_c AS expected_month, COUNT(opportunities.id) AS open_opportunities, SUM(opportunities.amount) AS projected_amount FROM opportunities JOIN opportunities_cstm ON opportunities_cstm.id_c = opportunities.id",
  "query": "opportunities.expected_closed_date >= '2026-08-01 00:00:00' AND opportunities.expected_closed_date < '2026-11-01 00:00:00' AND opportunities.sales_stage NOT IN ('Closed Won', 'Closed Lost', 'Won_Discontinued', 'Closed Trial') GROUP BY opportunities_cstm.expected_month_c",
  "sort": "expected_month",
  "order_by": "ASC",
  "limit": 100,
  "offset": 0
 }
}
```

**Result — FAILED.** The CRM could not execute that query. The generated SQL was rejected by the database. (logged as 050700)


> **What the CRM actually said** (ref `050700`, HTTP 500):
>
> ```
> {"status":null,"message":"SQLSTATE[42000]: Syntax error or access violation: 1066 Not unique table\/alias: 'opportunities_cstm' (Connection: tenant, SQL: select count(*) as aggregate from `opportunities` left join `opportunities_cstm` on `opportunities_cstm`.`id_c` = `opportunities`.`id` inner join opportunities_cstm ON opportunities_cstm.id_c = opportunities.id where `opportunities`.`deleted_at` is null and opportunities.expected_closed_date >= '2026-08-01 00:00:00' AND opportunities.expected_closed_date < '2026-11-01 00:00:00' AND opportunities.sales_stage NOT IN ('Closed Won', 'Closed Lost', 'Won_Discontinued', 'Closed Trial') GROUP BY opportunities_cstm.expected_month_c)"}
> ```


_The verifier rejected the first attempt and the model repaired it 1× before this ran._


---

### Q36 · Weak Opportunities

**Verdict:** ✅ ran

*Captured 2026-08-14 10:37:59 · 58.3s end to end*


> **Why this question is here.** **Answered a substituted definition without flagging it.** 'Weak opportunities' was specified as *open opportunities whose account has no decision-maker contact*; what ran is *open opportunities untouched 30+ days*, with no contact join at all. Defensible as a metric, clean SQL, and it correctly used the numeric `untouched_since_days` that `Q30` got wrong — but it is not the question, and nothing in the output says so. Compare `Q14`, which hit a similar wall and *said* it was substituting.

**Clarification ladder**

| It asked | Options offered | Answer given | Picked by |
|---|---|---|---|
| "Weak" can be read a few ways in the Opportunity data — which one do you mean? | Stalled — open opportunities untouched for a long time (untouched_since_days) · Overdue — open opportunities whose expected_closed_date has already passed · Stuck early — open opportunities still sit… | **Stalled — open opportunities untouched for a long time (untouched_since_days)** | hint |
| How many days untouched should count as stalled? | 30+ days · 60+ days · 90+ days · 180+ days | **30+ days** | first-option |


**What it said it would do** (confirmed before running):

> Stalled open opportunities — those untouched for 30 or more days — grouped by owner, showing how many are stalled, their total value, and the longest untouched streak.


**Explanation returned with the result:**

> For each owner, the number of still-open opportunities untouched for 30 or more days, their combined amount, and the highest untouched-day count in that set.


#### Query 1 · 11 groups · 1409 ms

**SQL (readable form — this is *not* what goes over the wire):**

```sql
SELECT opportunities.assigned_user_id, COUNT(opportunities.id) AS stalled_opportunities, SUM(opportunities.amount) AS stalled_value, MAX(opportunities.untouched_since_days) AS longest_untouched_days
FROM opportunities
WHERE opportunities.untouched_since_days >= 30 AND opportunities.sales_stage NOT IN ('Closed Won', 'Closed Lost', 'Won_Discontinued', 'Closed Trial')
GROUP BY opportunities.assigned_user_id
ORDER BY stalled_opportunities DESC
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "opportunities.assigned_user_id, COUNT(opportunities.id) AS stalled_opportunities, SUM(opportunities.amount) AS stalled_value, MAX(opportunities.untouched_since_days) AS longest_untouched_days",
  "query": "opportunities.untouched_since_days >= 30 AND opportunities.sales_stage NOT IN ('Closed Won', 'Closed Lost', 'Won_Discontinued', 'Closed Trial') GROUP BY opportunities.assigned_user_id",
  "sort": "stalled_opportunities",
  "order_by": "DESC",
  "limit": 100,
  "offset": 0
 }
}
```

**Result:**

| assigned_user_name | stalled_opportunities | stalled_value | longest_untouched_days |
|---|---|---|---|
| Prt Harkirat Singh Bedi | 5 | 1027000.00 | 73 |
| Aditya Dubey | 5 | 515833.40 | 135 |
| Keyur Tandel | 3 | 54000.00 | 44 |
| Prt Shivani Gore | 3 | 147500.00 | 70 |
| Dhaval Patel | 3 | 408000.00 | 99 |
| Shreya Parekh | 2 | 445000.00 | 104 |
| Vrushali Parekh | 2 | 68000.00 | 58 |
| Dimple Patalia | 1 | 131000.00 | 38 |
| Prt Jiby Mathews | 1 | 13000.00 | 94 |
| Hit Bhanushali | 1 | 107000.00 | 33 |
| Arman Khan | 1 | 11250.00 | 50 |


---

### Q37 · City Wise Leads YTD vs Last Year YTD

**Verdict:** ⚠️ capped — hit the 100-row cap — the answer shown is a prefix, not the whole set

*Captured 2026-08-14 10:38:40 · 40.0s end to end*


> **Why this question is here.** Year-over-year done properly: both windows end **15 August**, so 2026 YTD is compared with the same calendar span of 2025 rather than the whole year. Note the missing zero guard — Chennai's +2,471% shows how close a no-base-year city comes to a divide-by-zero. See OPEN-11.

**Clarification ladder**

_No clarification was needed — the question was answered as asked._


**What it said it would do** (confirmed before running):

> Leads grouped by city, comparing this year to date (1 Jan – 14 Aug 2026) against the same window last year (1 Jan – 14 Aug 2025), with the change and % change between them.


**Explanation returned with the result:**

> Returns one row per city with lead counts for 1 Jan–14 Aug 2026 and the same window in 2025, plus the absolute and percentage change, sorted by this year's volume.


#### Query 1 · 100 groups · 2609 ms

**SQL (readable form — this is *not* what goes over the wire):**

```sql
SELECT leads.city AS city, SUM(CASE WHEN leads.created_at >= '2026-01-01 00:00:00' AND leads.created_at < '2026-08-15 00:00:00' THEN 1 ELSE 0 END) AS leads_ytd_2026, SUM(CASE WHEN leads.created_at >= '2025-01-01 00:00:00' AND leads.created_at < '2025-08-15 00:00:00' THEN 1 ELSE 0 END) AS leads_ytd_2025, SUM(CASE WHEN leads.created_at >= '2026-01-01 00:00:00' AND leads.created_at < '2026-08-15 00:00:00' THEN 1 ELSE 0 END) - SUM(CASE WHEN leads.created_at >= '2025-01-01 00:00:00' AND leads.created_at < '2025-08-15 00:00:00' THEN 1 ELSE 0 END) AS change_in_leads, ROUND((SUM(CASE WHEN leads.created_at >= '2026-01-01 00:00:00' AND leads.created_at < '2026-08-15 00:00:00' THEN 1 ELSE 0 END) - SUM(CASE WHEN leads.created_at >= '2025-01-01 00:00:00' AND leads.created_at < '2025-08-15 00:00:00' THEN 1 ELSE 0 END)) / 0.01 / SUM(CASE WHEN leads.created_at >= '2025-01-01 00:00:00' AND leads.created_at < '2025-08-15 00:00:00' THEN 1 ELSE 0 END), 2) AS pct_change
FROM leads
WHERE leads.city IS NOT NULL AND ((leads.created_at >= '2026-01-01 00:00:00' AND leads.created_at < '2026-08-15 00:00:00') OR (leads.created_at >= '2025-01-01 00:00:00' AND leads.created_at < '2025-08-15 00:00:00'))
GROUP BY leads.city
ORDER BY leads_ytd_2026 DESC
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "leads.city AS city, SUM(CASE WHEN leads.created_at >= '2026-01-01 00:00:00' AND leads.created_at < '2026-08-15 00:00:00' THEN 1 ELSE 0 END) AS leads_ytd_2026, SUM(CASE WHEN leads.created_at >= '2025-01-01 00:00:00' AND leads.created_at < '2025-08-15 00:00:00' THEN 1 ELSE 0 END) AS leads_ytd_2025, SUM(CASE WHEN leads.created_at >= '2026-01-01 00:00:00' AND leads.created_at < '2026-08-15 00:00:00' THEN 1 ELSE 0 END) - SUM(CASE WHEN leads.created_at >= '2025-01-01 00:00:00' AND leads.created_at < '2025-08-15 00:00:00' THEN 1 ELSE 0 END) AS change_in_leads, ROUND((SUM(CASE WHEN leads.created_at >= '2026-01-01 00:00:00' AND leads.created_at < '2026-08-15 00:00:00' THEN 1 ELSE 0 END) - SUM(CASE WHEN leads.created_at >= '2025-01-01 00:00:00' AND leads.created_at < '2025-08-15 00:00:00' THEN 1 ELSE 0 END)) / 0.01 / SUM(CASE WHEN leads.created_at >= '2025-01-01 00:00:00' AND leads.created_at < '2025-08-15 00:00:00' THEN 1 ELSE 0 END), 2) AS pct_change",
  "query": "leads.city IS NOT NULL AND ((leads.created_at >= '2026-01-01 00:00:00' AND leads.created_at < '2026-08-15 00:00:00') OR (leads.created_at >= '2025-01-01 00:00:00' AND leads.created_at < '2025-08-15 00:00:00')) GROUP BY leads.city",
  "sort": "leads_ytd_2026",
  "order_by": "DESC",
  "limit": 100,
  "offset": 0
 }
}
```

**Result:**

| city | leads_ytd_2026 | leads_ytd_2025 | change_in_leads | pct_change |
|---|---|---|---|---|
| Chennai | 1800 | 70 | 1730 | 2471.43 |
| Mumbai | 442 | 1440 | -998 | -69.31 |
| Pune | 265 | 600 | -335 | -55.83 |
| Ahmedabad | 148 | 124 | 24 | 19.35 |
| Delhi | 99 | 160 | -61 | -38.13 |
| Hyderabad | 93 | 81 | 12 | 14.81 |
| Bengaluru | 89 | 108 | -19 | -17.59 |
|  | 84 | 60 | 24 | 40.00 |
| Kolkata | 64 | 67 | -3 | -4.48 |
| Indore | 60 | 55 | 5 | 9.09 |
| Dubai | 41 | 32 | 9 | 28.13 |
| New Delhi | 38 | 23 | 15 | 65.22 |

_… 88 more rows not shown._


> ⚠️ **Capped at 100 rows** (`RESULT_LIMIT`). There may be more — this result is a prefix of the real answer, ordered as the SQL says.


---

### Q38 · City Wise Opportunities YTD vs Last Year YTD

**Verdict:** ⚠️ capped — hit the 100-row cap — the answer shown is a prefix, not the whole set

*Captured 2026-08-14 10:39:40 · 58.9s end to end*


> **Why this question is here.** Same question as `Q37` one row down the list, and a **fifth** distinct column set for the comparison shape: no change column, no percentage. See OPEN-11.

**Clarification ladder**

| It asked | Options offered | Answer given | Picked by |
|---|---|---|---|
| Which measure should I compare city wise? | Number of opportunities (count) · Total opportunity amount (value) · Both count and amount · Only Closed Won amount | **Number of opportunities (count)** | first-option |
| City comes from the Account linked to each opportunity, and there are two heavily populated Account–Opportunity link se… | account_opportunity (50,915 links) · account_opportunity_1 (50,140 links) · account_opportunity_3 (49 links) · account_opportunity_2 (44 links) | **account_opportunity (50,915 links)** | first-option |


**What it said it would do** (confirmed before running):

> Opportunity counts by the linked Account's city, comparing this year to date (2026-01-01 to now) against the same period last year (2025-01-01 to 2025-08-14), in one table with both columns side by side.


**Explanation returned with the result:**

> Counts opportunities by the linked account's city for 2026 year to date alongside the same 1 January to 14 August window in 2025, one row per city, sorted by this year's count.


#### Query 1 · 100 groups · 1895 ms

**SQL (readable form — this is *not* what goes over the wire):**

```sql
SELECT accounts.city AS city, SUM(CASE WHEN opportunities.created_at >= '2026-01-01 00:00:00' THEN 1 ELSE 0 END) AS opportunities_ytd_2026, SUM(CASE WHEN opportunities.created_at >= '2025-01-01 00:00:00' AND opportunities.created_at < '2025-08-15 00:00:00' THEN 1 ELSE 0 END) AS opportunities_ytd_2025
FROM opportunities
JOIN account_opportunity ON account_opportunity.opportunity_id = opportunities.id AND account_opportunity.deleted_at IS NULL JOIN accounts ON accounts.id = account_opportunity.account_id AND accounts.deleted_at IS NULL
WHERE (opportunities.created_at >= '2026-01-01 00:00:00' OR (opportunities.created_at >= '2025-01-01 00:00:00' AND opportunities.created_at < '2025-08-15 00:00:00'))
GROUP BY accounts.city
ORDER BY opportunities_ytd_2026 DESC
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "accounts.city AS city, SUM(CASE WHEN opportunities.created_at >= '2026-01-01 00:00:00' THEN 1 ELSE 0 END) AS opportunities_ytd_2026, SUM(CASE WHEN opportunities.created_at >= '2025-01-01 00:00:00' AND opportunities.created_at < '2025-08-15 00:00:00' THEN 1 ELSE 0 END) AS opportunities_ytd_2025 FROM opportunities JOIN account_opportunity ON account_opportunity.opportunity_id = opportunities.id AND account_opportunity.deleted_at IS NULL JOIN accounts ON accounts.id = account_opportunity.account_id AND accounts.deleted_at IS NULL",
  "query": "(opportunities.created_at >= '2026-01-01 00:00:00' OR (opportunities.created_at >= '2025-01-01 00:00:00' AND opportunities.created_at < '2025-08-15 00:00:00')) GROUP BY accounts.city",
  "sort": "opportunities_ytd_2026",
  "order_by": "DESC",
  "limit": 100,
  "offset": 0
 }
}
```

**Result:**

| city | opportunities_ytd_2026 | opportunities_ytd_2025 |
|---|---|---|
| Mumbai | 1599 | 1449 |
| Pune | 782 | 596 |
| Bengaluru | 348 | 236 |
| Indore | 317 | 239 |
| Guwahati | 300 | 212 |
| Ahmedabad | 297 | 244 |
| Hyderabad | 294 | 193 |
| Delhi | 238 | 283 |
| Chennai | 235 | 145 |
| Surat | 123 | 124 |
| Kolkata | 107 | 82 |
| Dubai | 99 | 66 |

_… 88 more rows not shown._


> ⚠️ **Capped at 100 rows** (`RESULT_LIMIT`). There may be more — this result is a prefix of the real answer, ordered as the SQL says.


---

### R39 · Total leads

**Verdict:** ✅ ran

*Captured 2026-08-14 10:40:10 · 29.1s end to end*


> **Why this question is here.** The rung-C test, passed cleanly: a bare 'total leads' with no period produced exactly one question offering four concrete windows, and `COUNT(leads.id)` — not `COUNT(*)`.

**Clarification ladder**

| It asked | Options offered | Answer given | Picked by |
|---|---|---|---|
| Which period should the lead count cover? | This month (Aug 2026) · This quarter (from 2026-07-01) · This year to date (from 2026-01-01) · All time | **This year to date (from 2026-01-01)** | hint |


**What it said it would do** (confirmed before running):

> Total number of leads created this year to date (2026-01-01 to now), as a single number.


**Explanation returned with the result:**

> Returns the total number of leads created from 1 January 2026 up to now as a single number.


#### Query 1 · 1 records · 1517 ms

**SQL (readable form — this is *not* what goes over the wire):**

```sql
SELECT COUNT(leads.id) AS total_leads
FROM leads
WHERE leads.created_at >= '2026-01-01 00:00:00'
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "COUNT(leads.id) AS total_leads",
  "query": "leads.created_at >= '2026-01-01 00:00:00'",
  "limit": 100,
  "offset": 0
 }
}
```

**Result:**

| total_leads |
|---|
| 8565 |


---

### R40 · Show me everything about my best customer

**Verdict:** ⚠️ capped — hit the 100-row cap — the answer shown is a prefix, not the whole set

*Captured 2026-08-14 10:41:36 · 84.8s end to end*


> **Why this question is here.** Handled the vagueness well — asked what makes a customer 'best' and which account/opportunity link to use, then returned a wide 16-column profile. But it returned **100 rows** for a question about one customer; see OPEN-14.

**Clarification ladder**

| It asked | Options offered | Answer given | Picked by |
|---|---|---|---|
| How should I rank your customers to pick the best one? | Highest total won deal amount (all time) · Highest total won deal amount (this year to date) · Highest gross profit on won deals · Most won deals by count | **Highest total won deal amount (this year to date)** | hint |
| Opportunities are linked to accounts through more than one relationship — which link should decide whose deal an opport… | account_opportunity (50,915 links) · account_opportunity_1 (50,140 links) · account_opportunity_3 (49 links) · account_opportunity_2 (44 links) | **account_opportunity (50,915 links)** | first-option |


**What it said it would do** (confirmed before running):

> Accounts ranked by total Closed Won opportunity amount in 2026 year to date, linked through the account_opportunity pivot, with each account's profile details alongside — the top row is your best customer.


**Explanation returned with the result:**

> Returns one row per account with its profile details and total Closed Won opportunity amount, deal count and gross profit for deals closed since 1 January 2026, linked through the account_opportunity pivot and sorted so the highest-value customer appears first.


#### Query 1 · 100 groups · 3080 ms

**SQL (readable form — this is *not* what goes over the wire):**

```sql
SELECT accounts.id AS account_id, accounts.name AS account_name, accounts.customer_type AS customer_type, accounts.industry AS industry, accounts.city AS city, accounts.state AS state, accounts.country AS country, accounts.assigned_user_id AS assigned_user_id, accounts.phone_verification_status AS phone_verification_status, accounts.website AS website, accounts.annual_revenue AS annual_revenue, accounts.how_old_days AS how_old_days, accounts.untouched_since_days AS untouched_since_days, COUNT(opportunities.id) AS won_deals, SUM(opportunities.amount) AS won_amount, SUM(opportunities.gross_profit) AS won_gross_profit
FROM opportunities
JOIN account_opportunity ON account_opportunity.opportunity_id = opportunities.id AND account_opportunity.deleted_at IS NULL JOIN accounts ON accounts.id = account_opportunity.account_id AND accounts.deleted_at IS NULL
WHERE opportunities.sales_stage = 'Closed Won' AND opportunities.closed_date >= '2026-01-01 00:00:00'
GROUP BY accounts.id, accounts.name, accounts.customer_type, accounts.industry, accounts.city, accounts.state, accounts.country, accounts.assigned_user_id, accounts.phone_verification_status, accounts.website, accounts.annual_revenue, accounts.how_old_days, accounts.untouched_since_days
ORDER BY won_amount DESC
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "accounts.id AS account_id, accounts.name AS account_name, accounts.customer_type AS customer_type, accounts.industry AS industry, accounts.city AS city, accounts.state AS state, accounts.country AS country, accounts.assigned_user_id AS assigned_user_id, accounts.phone_verification_status AS phone_verification_status, accounts.website AS website, accounts.annual_revenue AS annual_revenue, accounts.how_old_days AS how_old_days, accounts.untouched_since_days AS untouched_since_days, COUNT(opportunities.id) AS won_deals, SUM(opportunities.amount) AS won_amount, SUM(opportunities.gross_profit) AS won_gross_profit FROM opportunities JOIN account_opportunity ON account_opportunity.opportunity_id = opportunities.id AND account_opportunity.deleted_at IS NULL JOIN accounts ON accounts.id = account_opportunity.account_id AND accounts.deleted_at IS NULL",
  "query": "opportunities.sales_stage = 'Closed Won' AND opportunities.closed_date >= '2026-01-01 00:00:00' GROUP BY accounts.id, accounts.name, accounts.customer_type, accounts.industry, accounts.city, accounts.state, accounts.country, accounts.assigned_user_id, accounts.phone_verification_status, accounts.website, accounts.annual_revenue, accounts.how_old_days, accounts.untouched_since_days",
  "sort": "won_amount",
  "order_by": "DESC",
  "limit": 100,
  "offset": 0
 }
}
```

**Result:**

| account_id | account_name | customer_type | industry | city | state | country | assigned_user_name | phone_verification_status | website | annual_revenue | how_old_days | untouched_since_days | won_deals | won_amount | won_gross_profit |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0286ee13-e0e2-4e95-85d5-b8e9b541996e | Government E Marketplace | Customer | Government | Delhi | Delhi | India | Bhoomi Ajugia | not verified | https://gem.gov.in/ | 16944000.00 | 1014 | 9 | 7 | 8992000.00 | 8992000.00 |
| d98ad7fb-3621-ee29-9061-530c903da855 | Elica Pb Whirlpool Kitchen Appliances Private Limited | Customer | Manufacturing | Pune | Maharashtra | India | Ishani Lad | invalid format | http://elicaindia.com/ | 2979000.00 | 4552 | 9 | 5 | 1979276.71 | 1979276.71 |
| 471f03f0-72cc-4db5-9a4c-20447df7d15f | Trent Limited (tata Trent) | Customer | QSR n Retail | Vapi | Gujarat | India | Bhoomi Ajugia | not verified |  | 1500000.00 | 721 | 9 | 2 | 1500000.00 | 1350000.60 |
| 20d8fea1-f08f-8640-f4da-5beb9c55e0f2 | Kamat Hotels (india) Ltd | Customer | Hotels | Mumbai | Maharashtra | India | Yashodeep Joshi | not verified | https://www.khil.com/who-we-are/about-us.html | 1180800.04 | 2829 | 9 | 3 | 1408440.00 | 1408440.00 |
| 2230c4d7-88ab-8499-b99b-596845753467 | QuaLiX Information System LLP | Customer | IT_System_Integrator | NOIDA | Uttar Pradesh | India | Vrushali Parekh | not verified |  | 18000.00 | 3317 | 9 | 10 | 1200000.00 | 1200000.00 |
| 79a8bd89-fccf-4caa-a35a-acdccad7e7b9 | Prabhudas Lilladher Private Limited | Customer | Financial_Services | Mumbai | Maharashtra | India | Nirbhay Patel | whatsapp personal | https://www.plindia.com/ | 33600.00 | 446 | 2 | 10 | 842800.00 | 842800.00 |
| 2e330ce5-a323-4515-8d55-0a053669240c | The Pride Hotel | Customer | Hotels | Mumbai | Maharashtra | India | Yashodeep Joshi | whatsapp personal | https://www.pridehotel.com/ | 1305000.00 | 1870 | 10 | 12 | 812250.00 | 806250.00 |
| 972db5cb-1aa3-52bb-8aa8-59438fce2304 | Eazy Erp Technologies Private Limited | Customer | IT_Software | Delhi | Delhi | India | Sridhar Padhy | whatsapp business | https://eazyerp.com/ | 1204800.00 | 3345 | 9 | 6 | 804600.00 | 804600.00 |
| 60dc036f-3f2c-473e-b369-65a9bbe924d2 | Rac It Solutions Pvt Ltd | Customer | IT_System_Integrator | Mumbai | Maharashtra | India | Sridhar Padhy | whatsapp business | https://www.racwg.com/ | 1365000.00 | 1135 | 9 | 1 | 804000.00 | 804000.00 |
| e9b9ecbf-8ee9-4a23-acd3-34e306fbee07 | Suhail Bahwan Automobiles Llc (bahwan International Group -… | Customer | CallCenterBPO | Muscat | Muscat | Oman | Sridhar Padhy | whatsapp personal | http://www.enjayworld.com | 676797.81 | 1696 | 9 | 3 | 784081.81 | 784081.81 |
| 118df47f-b325-786c-4c72-553f71241822 | Wysetek Systems Technologists Pvt. Ltd. | Customer | IT_Big_System_Integrator | Mumbai | Maharashtra | India | Sridhar Padhy | not verified |  | 1338552.00 | 4181 | 9 | 2 | 706776.50 | 706776.50 |
| 7e97a601-9b5b-9843-ef41-51b835f11ec9 | Nj India Invest Pvt. Ltd. (recruitment) | Customer | Financial_Services | Surat | Gujarat | India | Bhoomi Ajugia | invalid format | https://www.njgroup.in/ | 1016400.00 | 5301 | 9 | 3 | 702826.00 | 702826.00 |

_… 88 more rows not shown._


> ⚠️ **Capped at 100 rows** (`RESULT_LIMIT`). There may be more — this result is a prefix of the real answer, ordered as the SQL says.


---

### R47 · Top 5 customers by revenue this year

**Verdict:** ⚠️ capped — hit the 100-row cap — the answer shown is a prefix, not the whole set

*Captured 2026-08-14 10:42:36 · 59.2s end to end*


> **Why this question is here.** **See OPEN-14.** The question says *top 5*; the payload carries `limit: 100` and 100 rows come back. The ranking is correct, the count asked for is ignored.

**Clarification ladder**

| It asked | Options offered | Answer given | Picked by |
|---|---|---|---|
| Opportunities are linked to accounts through two different relationships in your CRM — which one should I use to attrib… | Primary account link (account_opportunity — 50,915 links) · Secondary account link (account_opportunity_1 — 50,140 links) | **Primary account link (account_opportunity — 50,915 links)** | first-option |
| What should count as revenue for this ranking? | Closed Won deal amount, dated by closed date · Closed Won deal amount, dated by created date · All opportunity amount regardless of stage, dated by created date · Closed Won total contract value (tot… | **Closed Won deal amount, dated by closed date** | hint |


**What it said it would do** (confirmed before running):

> Top 5 customers by Closed Won revenue in 2026 year to date, attributed through the primary account_opportunity link and dated by the opportunity's closed date.


**Explanation returned with the result:**

> Returns each customer's total Closed Won opportunity amount and deal count for opportunities closed in 2026 year to date, attributed via the primary account_opportunity link and ranked highest revenue first (take the top 5 rows).


#### Query 1 · 100 groups · 1991 ms

**SQL (readable form — this is *not* what goes over the wire):**

```sql
SELECT accounts.id AS account_id, accounts.name AS customer_name, SUM(opportunities.amount) AS won_revenue, COUNT(opportunities.id) AS won_deals
FROM opportunities
JOIN account_opportunity ON account_opportunity.opportunity_id = opportunities.id AND account_opportunity.deleted_at IS NULL JOIN accounts ON accounts.id = account_opportunity.account_id AND accounts.deleted_at IS NULL
WHERE opportunities.sales_stage = 'Closed Won' AND opportunities.closed_date >= '2026-01-01 00:00:00' AND opportunities.closed_date <= '2026-08-14 23:59:59'
GROUP BY accounts.id, accounts.name
ORDER BY won_revenue DESC
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "accounts.id AS account_id, accounts.name AS customer_name, SUM(opportunities.amount) AS won_revenue, COUNT(opportunities.id) AS won_deals FROM opportunities JOIN account_opportunity ON account_opportunity.opportunity_id = opportunities.id AND account_opportunity.deleted_at IS NULL JOIN accounts ON accounts.id = account_opportunity.account_id AND accounts.deleted_at IS NULL",
  "query": "opportunities.sales_stage = 'Closed Won' AND opportunities.closed_date >= '2026-01-01 00:00:00' AND opportunities.closed_date <= '2026-08-14 23:59:59' GROUP BY accounts.id, accounts.name",
  "sort": "won_revenue",
  "order_by": "DESC",
  "limit": 100,
  "offset": 0
 }
}
```

**Result:**

| account_id | customer_name | won_revenue | won_deals |
|---|---|---|---|
| 0286ee13-e0e2-4e95-85d5-b8e9b541996e | Government E Marketplace | 8992000.00 | 7 |
| d98ad7fb-3621-ee29-9061-530c903da855 | Elica Pb Whirlpool Kitchen Appliances Private Limited | 1979276.71 | 5 |
| 471f03f0-72cc-4db5-9a4c-20447df7d15f | Trent Limited (tata Trent) | 1500000.00 | 2 |
| 20d8fea1-f08f-8640-f4da-5beb9c55e0f2 | Kamat Hotels (india) Ltd | 1408440.00 | 3 |
| 2230c4d7-88ab-8499-b99b-596845753467 | QuaLiX Information System LLP | 1200000.00 | 10 |
| 79a8bd89-fccf-4caa-a35a-acdccad7e7b9 | Prabhudas Lilladher Private Limited | 842800.00 | 10 |
| 2e330ce5-a323-4515-8d55-0a053669240c | The Pride Hotel | 812250.00 | 12 |
| 972db5cb-1aa3-52bb-8aa8-59438fce2304 | Eazy Erp Technologies Private Limited | 804600.00 | 6 |
| 60dc036f-3f2c-473e-b369-65a9bbe924d2 | Rac It Solutions Pvt Ltd | 804000.00 | 1 |
| e9b9ecbf-8ee9-4a23-acd3-34e306fbee07 | Suhail Bahwan Automobiles Llc (bahwan International Group -… | 784081.81 | 3 |
| 118df47f-b325-786c-4c72-553f71241822 | Wysetek Systems Technologists Pvt. Ltd. | 706776.50 | 2 |
| 7e97a601-9b5b-9843-ef41-51b835f11ec9 | Nj India Invest Pvt. Ltd. (recruitment) | 702826.00 | 3 |

_… 88 more rows not shown._


> ⚠️ **Capped at 100 rows** (`RESULT_LIMIT`). There may be more — this result is a prefix of the real answer, ordered as the SQL says.


---

### R48 · Leads per user including users with no leads

**Verdict:** ⚠️ capped — hit the 100-row cap — the answer shown is a prefix, not the whole set

*Captured 2026-08-14 10:43:51 · 74.2s end to end*


> **Why this question is here.** Asked for users **with no leads** and returned only users who have them — an outer join from a user list would be needed, and the endpoint has no user table in scope. Same sort-instead-of-filter shape as `Q17`.

**Clarification ladder**

| It asked | Options offered | Answer given | Picked by |
|---|---|---|---|
| Which period should the lead counts cover? | This month (from 2026-08-01) · Last 30 days · This year to date (from 2026-01-01) · All time | **This year to date (from 2026-01-01)** | hint |
| Which users should appear in the list? | All 583 users · Only users with status = 'Active' · Only Active users in the Sales department (users_cstm.user_dept_c = 'Sales') | **All 583 users** | hint |


**What it said it would do** (confirmed before running):

> Lead counts per user for 2026 year-to-date, driven from the users table so that all 583 users appear — including those with zero leads (shown as 0).


**Explanation returned with the result:**

> Returns every one of the 583 users with the number of leads assigned to them created since 2026-01-01, showing 0 for users with no leads, sorted from most to fewest.


#### Query 1 · 100 groups · 2063 ms

**SQL (readable form — this is *not* what goes over the wire):**

```sql
SELECT users.id AS assigned_user_id, users.name AS user_name, COUNT(leads.id) AS total_leads
FROM users
LEFT JOIN leads ON leads.assigned_user_id = users.id AND leads.deleted_at IS NULL AND leads.created_at >= '2026-01-01 00:00:00'
GROUP BY users.id, users.name
ORDER BY total_leads DESC
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "users.id AS assigned_user_id, users.name AS user_name, COUNT(leads.id) AS total_leads FROM users LEFT JOIN leads ON leads.assigned_user_id = users.id AND leads.deleted_at IS NULL AND leads.created_at >= '2026-01-01 00:00:00'",
  "query": "1=1 GROUP BY users.id, users.name",
  "sort": "total_leads",
  "order_by": "DESC",
  "limit": 100,
  "offset": 0
 }
}
```

**Result:**

| assigned_user_name | user_name | total_leads |
|---|---|---|
| Dimple Patalia | Dimple Patalia | 2490 |
| Vrushali Parekh | Vrushali Parekh | 2004 |
| Arman Khan | Arman Khan | 660 |
| Dhaval Patel | Dhaval Patel | 570 |
| Abhijeet Singh | Abhijeet Singh | 333 |
| Shreya Parekh | Shreya Parekh | 279 |
| Simran Wadekar | Simran Wadekar | 244 |
| Hit Bhanushali | Hit Bhanushali | 238 |
| Nirbhay Patel | Nirbhay Patel | 200 |
| Pavan Joshi | Pavan Joshi | 177 |
| Mustafa Ghia | Mustafa Ghia | 175 |
| Shivani Patel | Shivani Patel | 156 |

_… 88 more rows not shown._


> ⚠️ **Capped at 100 rows** (`RESULT_LIMIT`). There may be more — this result is a prefix of the real answer, ordered as the SQL says.


---

### R49 · Account wise total leads, converted leads, opportunities won and lost

**Verdict:** ⚠️ partial merge — at least one side hit the row cap

*Captured 2026-08-14 10:45:01 · 69.0s end to end*


> **Why this question is here.** **The partial-merge case, behaving as designed.** Two 100-row queries merged into 198 rows keyed on `account_name`, with the warning raised because both sides filled their cap. A blank `opportunities_won` here means *that account was outside the other query's top 100*, not zero — which is exactly the distinction the merge warning exists to make.

**Clarification ladder**

| It asked | Options offered | Answer given | Picked by |
|---|---|---|---|
| Which period should these counts cover? | This month (Aug 2026) · This quarter (Jul 1 2026 onwards) · This year to date (2026) · Last 12 months · All time | **This year to date (2026)** | hint |
| Opportunities link to accounts through more than one populated relationship — which one should I use for the account-wi… | account_opportunity (50,915 links) · account_opportunity_1 (50,140 links) · account_opportunity_3 (49 links) · account_opportunity_2 (44 links) | **account_opportunity (50,915 links)** | first-option |


**What it said it would do** (confirmed before running):

> Account-wise view for 2026 year to date: total leads and converted leads from the leads module, plus opportunities won and lost from the opportunities module, merged into one table with one row per account.


**Explanation returned with the result:**

> For each account, total and converted leads created in 2026 to date alongside opportunities created in 2026 that closed won and closed lost, merged into a single account-wise table.


#### Query 1 — Leads per account (2026 YTD) · 100 groups · 1849 ms

**SQL (readable form — this is *not* what goes over the wire):**

```sql
SELECT accounts.id AS account_id, accounts.name AS account_name, COUNT(leads.id) AS total_leads, SUM(CASE WHEN leads.status = 'Converted' THEN 1 ELSE 0 END) AS converted_leads
FROM leads
JOIN account_lead ON account_lead.lead_id = leads.id AND account_lead.deleted_at IS NULL JOIN accounts ON accounts.id = account_lead.account_id AND accounts.deleted_at IS NULL
WHERE leads.created_at >= '2026-01-01 00:00:00'
GROUP BY accounts.id, accounts.name
ORDER BY total_leads DESC
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "accounts.id AS account_id, accounts.name AS account_name, COUNT(leads.id) AS total_leads, SUM(CASE WHEN leads.status = 'Converted' THEN 1 ELSE 0 END) AS converted_leads FROM leads JOIN account_lead ON account_lead.lead_id = leads.id AND account_lead.deleted_at IS NULL JOIN accounts ON accounts.id = account_lead.account_id AND accounts.deleted_at IS NULL",
  "query": "leads.created_at >= '2026-01-01 00:00:00' GROUP BY accounts.id, accounts.name",
  "sort": "total_leads",
  "order_by": "DESC",
  "limit": 100,
  "offset": 0
 }
}
```

**Result:**

| account_id | account_name | total_leads | converted_leads |
|---|---|---|---|
| d15a2645-c28b-f467-eff0-4d91b0148d87 | Enjay It Solutions Ltd Ho | 9 | 1 |
| ab87ad24-09cb-4b42-a885-221ab4d70560 | Avis Publication Kolhapur | 4 | 1 |
| f07c9d2f-a683-45e4-b8df-57d66165d1b6 | Aadinath Shares | 4 | 4 |
| 32d53630-c511-48c2-80e1-03058cda0bd1 | Productive Technologies Pvt Ltd | 3 | 0 |
| e26e2c82-9a12-4504-8499-082c3156c4fc | Royal Finserv | 3 | 2 |
| 36b249bf-674e-4d5b-bf02-9ef44bb65934 | KS Biomed | 3 | 1 |
| 8774c381-e67a-46f6-beb0-17b5acca31e0 | CIEL - Center For Investment Education and Learning | 3 | 0 |
| 306f7e8a-9cbf-482b-99a5-f12888acc408 | Vardhaman Capital Private Limited | 3 | 1 |
| 198754c9-2b0e-14ad-3a16-5bdd746fdb38 | Bombay Enterprises | 3 | 1 |
| 5cc80839-fd5c-4584-a398-84d69de9fb22 | Das FinServ | 3 | 0 |
| 0d9724cd-d3ff-435a-85f8-0f627d950c79 | CapTree FinServ Official | 3 | 1 |
| 63e2a264-ad6b-4765-880c-dee3c750b4cb | Medins Enterprise | 3 | 2 |

_… 88 more rows not shown._


> ⚠️ **Capped at 100 rows** (`RESULT_LIMIT`). There may be more — this result is a prefix of the real answer, ordered as the SQL says.


#### Query 2 — Opportunities won and lost per account (2026 YTD) · 100 groups · 1912 ms

**SQL (readable form — this is *not* what goes over the wire):**

```sql
SELECT accounts.id AS account_id, accounts.name AS account_name, SUM(CASE WHEN opportunities.sales_stage = 'Closed Won' THEN 1 ELSE 0 END) AS opportunities_won, SUM(CASE WHEN opportunities.sales_stage = 'Closed Lost' THEN 1 ELSE 0 END) AS opportunities_lost
FROM opportunities
JOIN account_opportunity ON account_opportunity.opportunity_id = opportunities.id AND account_opportunity.deleted_at IS NULL JOIN accounts ON accounts.id = account_opportunity.account_id AND accounts.deleted_at IS NULL
WHERE opportunities.created_at >= '2026-01-01 00:00:00'
GROUP BY accounts.id, accounts.name
ORDER BY opportunities_won DESC
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "accounts.id AS account_id, accounts.name AS account_name, SUM(CASE WHEN opportunities.sales_stage = 'Closed Won' THEN 1 ELSE 0 END) AS opportunities_won, SUM(CASE WHEN opportunities.sales_stage = 'Closed Lost' THEN 1 ELSE 0 END) AS opportunities_lost FROM opportunities JOIN account_opportunity ON account_opportunity.opportunity_id = opportunities.id AND account_opportunity.deleted_at IS NULL JOIN accounts ON accounts.id = account_opportunity.account_id AND accounts.deleted_at IS NULL",
  "query": "opportunities.created_at >= '2026-01-01 00:00:00' GROUP BY accounts.id, accounts.name",
  "sort": "opportunities_won",
  "order_by": "DESC",
  "limit": 100,
  "offset": 0
 }
}
```

**Result:**

| account_id | account_name | opportunities_won | opportunities_lost |
|---|---|---|---|
| 2e330ce5-a323-4515-8d55-0a053669240c | The Pride Hotel | 10 | 0 |
| 79a8bd89-fccf-4caa-a35a-acdccad7e7b9 | Prabhudas Lilladher Private Limited | 10 | 0 |
| f2e5b884-c7e1-4979-4305-5f9a9698e8d5 | Sukam Apps Services | 10 | 1 |
| 7ef8b9cf-52e6-4819-a6ca-ffe5d083273c | Mira Tech | 9 | 0 |
| 564a3e77-7d24-425d-83b4-f17256e1b1e6 | Tele Global Private Limited | 9 | 4 |
| 58fb8ae7-4c5b-403b-ac1b-5b55bd1b4893 | LAKHI RAM LUBRICANTS LIMITED | 9 | 0 |
| eeae9dbc-e398-46ad-a20c-ffd69a62e521 | Mahindra Susten | 9 | 0 |
| 2230c4d7-88ab-8499-b99b-596845753467 | QuaLiX Information System LLP | 9 | 2 |
| 3e880cf4-6648-4e86-91a1-7904e802fc84 | Jabsons Foods Pvt Ltd | 8 | 0 |
| 49f04210-6c59-966d-367d-55a49fb2b326 | Armeka Financial Consultants Private Limited | 8 | 0 |
| 054c2abd-e5f7-4f31-9f32-ec5efd55a364 | Gurumaa | 7 | 0 |
| 6fdffea6-47c1-b4b8-85ef-5baca3d5f9bf | Dynabook Singapore Pte. Ltd. | 7 | 0 |

_… 88 more rows not shown._


> ⚠️ **Capped at 100 rows** (`RESULT_LIMIT`). There may be more — this result is a prefix of the real answer, ordered as the SQL says.


#### Merged result — one row per `account_name`

> ⚠️ **Partial merge.** These sides hit the row cap, so the merge is missing rows: Leads per account (2026 YTD), Opportunities won and lost per account (2026 YTD)

> A blank cell means *that side had no row for this key* — it is not a zero.

| account_name | total_leads | converted_leads | opportunities_won | opportunities_lost |
|---|---|---|---|---|
| Enjay It Solutions Ltd Ho | 9 | 1 |  |  |
| Avis Publication Kolhapur | 4 | 1 |  |  |
| Aadinath Shares | 4 | 4 |  |  |
| Productive Technologies Pvt Ltd | 3 | 0 |  |  |
| Royal Finserv | 3 | 2 |  |  |
| KS Biomed | 3 | 1 |  |  |
| CIEL - Center For Investment Education and Learning | 3 | 0 |  |  |
| Vardhaman Capital Private Limited | 3 | 1 |  |  |
| Bombay Enterprises | 3 | 1 |  |  |
| Das FinServ | 3 | 0 |  |  |
| CapTree FinServ Official | 3 | 1 |  |  |
| Medins Enterprise | 3 | 2 |  |  |

_… 186 more rows not shown._


---

### S01 · Sales funnel

**Verdict:** ✅ ran

*Captured 2026-08-14 16:14:54 · 44.6s end to end*

**Clarification ladder**

| It asked | Options offered | Answer given | Picked by |
|---|---|---|---|
| Which period should the funnel cover? | This month (Aug 2026) · This quarter (Jul 2026 to now) · This year to date (2026) · All time | **This year to date (2026)** | hint |
| Should each funnel stage show the number of opportunities or the value? | Count of opportunities · Total amount · Both count and amount | **Count of opportunities** | first-option |


**What it said it would do** (confirmed before running):

> Sales funnel for 2026 year to date: opportunities grouped by sales_stage, showing the count of opportunities in each stage.


**Explanation returned with the result:**

> Counts opportunities created in 2026 year to date, grouped by sales stage, with the largest stages first.


#### Query 1 · 9 groups · 1159 ms

**SQL (readable form — this is *not* what goes over the wire):**

```sql
SELECT opportunities.sales_stage, COUNT(opportunities.id) AS opportunity_count
FROM opportunities
WHERE opportunities.created_at >= '2026-01-01 00:00:00'
GROUP BY opportunities.sales_stage
ORDER BY opportunity_count DESC
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "opportunities.sales_stage, COUNT(opportunities.id) AS opportunity_count",
  "query": "opportunities.created_at >= '2026-01-01 00:00:00' GROUP BY opportunities.sales_stage",
  "sort": "opportunity_count",
  "order_by": "DESC",
  "limit": 100,
  "offset": 0
 }
}
```

**Result:**

| sales_stage | opportunity_count |
|---|---|
| Closed Won | 5832 |
| Closed Lost | 1122 |
| Qualification Done | 235 |
| Demo | 190 |
| Proposal_Price Quote | 161 |
| Negotiation/Review | 64 |
| Won_Discontinued | 21 |
| On Hold | 20 |
|  | 1 |


---

### S02 · How many times expected close date was changed

**Verdict:** ✅ ran

*Captured 2026-08-14 16:15:46 · 51.0s end to end*

**Clarification ladder**

| It asked | Options offered | Answer given | Picked by |
|---|---|---|---|
| Which period should I count expected-close-date changes over? | This month (Aug 2026) · This quarter (Jul 2026 onward) · This year to date (2026) · All time | **This year to date (2026)** | hint |


**What it said it would do** (confirmed before running):

> Total number of expected-close-date changes on opportunities created in 2026 year to date, using the tracked change-counter field `expected_closedate_count_c`, shown as one summary row: opportunities with at least one recorded change, the total number of changes, and the average changes per opportunity. Note: this counter field is flagged STALE in the schema — it has had no new values in the last 6 months — so a 2026 YTD result may come back empty or very small; if it does, the field has stopped being maintained rather than the changes not happening.


**Explanation returned with the result:**

> Returns a single summary row for opportunities created in 2026 year to date that have at least one recorded expected-close-date change: how many such opportunities there are, the total number of changes, and the average number of changes per opportunity.


#### Query 1 · 1 records · 1367 ms

**SQL (readable form — this is *not* what goes over the wire):**

```sql
SELECT COUNT(opportunities.id) AS opportunities_with_changes, SUM(opportunities_cstm.expected_closedate_count_c) AS total_expected_close_date_changes, ROUND(AVG(opportunities_cstm.expected_closedate_count_c), 2) AS avg_changes_per_opportunity
FROM opportunities
WHERE opportunities.created_at >= '2026-01-01 00:00:00' AND opportunities_cstm.expected_closedate_count_c IS NOT NULL AND opportunities_cstm.expected_closedate_count_c > 0
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "COUNT(opportunities.id) AS opportunities_with_changes, SUM(opportunities_cstm.expected_closedate_count_c) AS total_expected_close_date_changes, ROUND(AVG(opportunities_cstm.expected_closedate_count_c), 2) AS avg_changes_per_opportunity",
  "query": "opportunities.created_at >= '2026-01-01 00:00:00' AND opportunities_cstm.expected_closedate_count_c IS NOT NULL AND opportunities_cstm.expected_closedate_count_c > 0",
  "limit": 100,
  "offset": 0
 }
}
```

**Result:**

| opportunities_with_changes | total_expected_close_date_changes | avg_changes_per_opportunity |
|---|---|---|
| 0 |  |  |


---

### S03 · Average deal size and sales cycle length this year

**Verdict:** ✅ ran

*Captured 2026-08-14 16:16:47 · 60.2s end to end*

**Clarification ladder**

| It asked | Options offered | Answer given | Picked by |
|---|---|---|---|
| Which deals should the averages cover? | Closed Won only · All closed deals (Won and Lost) · Closed Won plus Won_Discontinued · Every opportunity regardless of stage | **Closed Won only** | hint |
| Should "this year" be based on when the deal was closed or when it was created? | Closed this year (closed_date in 2026 YTD) · Created this year (created_at in 2026 YTD) | **Closed this year (closed_date in 2026 YTD)** | hint |


**What it said it would do** (confirmed before running):

> One overall row for Closed Won opportunities with closed_date in 2026 YTD: average deal size (AVG of amount) and average sales cycle length in days (closed_date minus created_at).


**Explanation returned with the result:**

> Returns a single row showing how many Closed Won opportunities were closed in 2026 year to date, their average deal amount, and the average number of days from creation to close.


#### Query 1 · 1 records · 1065 ms

**SQL (readable form — this is *not* what goes over the wire):**

```sql
SELECT COUNT(opportunities.id) AS won_deals, ROUND(AVG(opportunities.amount), 2) AS avg_deal_size, ROUND(AVG(DATEDIFF(opportunities.closed_date, opportunities.created_at)), 1) AS avg_sales_cycle_days
FROM opportunities
WHERE opportunities.sales_stage = 'Closed Won' AND opportunities.closed_date >= '2026-01-01 00:00:00' AND opportunities.closed_date < '2026-08-15 00:00:00'
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "COUNT(opportunities.id) AS won_deals, ROUND(AVG(opportunities.amount), 2) AS avg_deal_size, ROUND(AVG(DATEDIFF(opportunities.closed_date, opportunities.created_at)), 1) AS avg_sales_cycle_days",
  "query": "opportunities.sales_stage = 'Closed Won' AND opportunities.closed_date >= '2026-01-01 00:00:00' AND opportunities.closed_date < '2026-08-15 00:00:00'",
  "limit": 100,
  "offset": 0
 }
}
```

**Result:**

| won_deals | avg_deal_size | avg_sales_cycle_days |
|---|---|---|
| 6210 | 15629.83 | 16.5 |


---

### S04 · Win rate by sales stage the deal was lost at

**Verdict:** ✅ ran

*Captured 2026-08-14 16:18:09 · 81.4s end to end*

**Clarification ladder**

| It asked | Options offered | Answer given | Picked by |
|---|---|---|---|
| The schema has no field that records the stage a deal was sitting in when it was lost — `opportunities.sales_stage` onl… | _free text_ | **For lost opportunities, which stage they were sitting in when lost.** | freetext |
| That field doesn't exist in the schema I have — a lost opportunity's `sales_stage` is overwritten to 'Closed Lost', and… | _free text_ | **For lost opportunities, which stage they were sitting in when lost.** | freetext |
| I've checked the schema twice and there is genuinely no stage-at-loss field — `opportunities.sales_stage` is a single c… | Lost deals by lost_reason · Lost deals by product_sub_category · Lost deals by opportunity_type · Lost deals by owner (assigned_user_id) · It's stored elsewhere — I'll tell you where | **Lost deals by lost_reason** | first-option |
| Which period should I count lost deals over? | This month (Aug 2026) · This quarter (Jul 2026 to now) · This year to date (2026) · Last 12 months · All time | **This year to date (2026)** | hint |


**What it said it would do** (confirmed before running):

> Lost opportunities created in 2026 year to date, grouped by lost_reason, showing how many deals and their total amount, sorted by deal count descending.


**Explanation returned with the result:**

> Counts opportunities created in 2026 year to date that are marked Closed Lost, grouped by their lost reason, with the total amount for each reason, highest count first.


#### Query 1 · 18 groups · 1826 ms

**SQL (readable form — this is *not* what goes over the wire):**

```sql
SELECT opportunities.lost_reason, COUNT(opportunities.id) AS lost_deals, SUM(opportunities.amount) AS lost_amount
FROM opportunities
WHERE opportunities.sales_stage = 'Closed Lost' AND opportunities.created_at >= '2026-01-01 00:00:00'
GROUP BY opportunities.lost_reason
ORDER BY lost_deals DESC
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "opportunities.lost_reason, COUNT(opportunities.id) AS lost_deals, SUM(opportunities.amount) AS lost_amount",
  "query": "opportunities.sales_stage = 'Closed Lost' AND opportunities.created_at >= '2026-01-01 00:00:00' GROUP BY opportunities.lost_reason",
  "sort": "lost_deals",
  "order_by": "DESC",
  "limit": 100,
  "offset": 0
 }
}
```

**Result:**

| lost_reason | lost_deals | lost_amount |
|---|---|---|
| No Need | 438 | 11522906.70 |
| Discontinue | 400 | 3420806.03 |
|  | 56 | 6035520.00 |
| Not Contactable | 46 | 4027375.00 |
| Feature Lack | 44 | 2299632.00 |
| Finalize Other Solution | 33 | 4147270.00 |
| No Budget | 29 | 2680000.00 |
| Costly | 27 | 1026075.00 |
| Duplicate | 15 | 990020.00 |
| Only Info no requirement | 11 | 734625.00 |
| N/A | 9 | 1567578.00 |
| Less than 5 users | 4 | 338540.00 |

_… 6 more rows not shown._


---

### S05 · Pipeline coverage — open pipeline against last quarter's closed won

**Verdict:** ✅ ran

*Captured 2026-08-14 16:19:06 · 55.1s end to end*

**Clarification ladder**

| It asked | Options offered | Answer given | Picked by |
|---|---|---|---|
| For the open pipeline side, which opportunities should count? | All open opportunities, whatever their expected close date · Only those expected to close this quarter (2026-07-01 to 2026-09-30) · Only those expected to close by 2026-12-31 | **All open opportunities, whatever their expected close date** | hint |


**What it said it would do** (confirmed before running):

> Pipeline coverage on one row: total open pipeline (all opportunities in a non-closed stage, any expected close date) against Closed Won value for last quarter (Apr–Jun 2026), plus the coverage ratio.


**Explanation returned with the result:**

> Returns a single row with the total value and count of all open opportunities (any expected close date), the Closed Won value and count for last quarter (1 Apr–30 Jun 2026), and the open-pipeline-to-closed-won coverage ratio.


#### Query 1 · 1 records · 777 ms

**SQL (readable form — this is *not* what goes over the wire):**

```sql
SELECT SUM(CASE WHEN opportunities.sales_stage NOT IN ('Closed Won', 'Closed Lost', 'Won_Discontinued', 'Closed Trial') THEN opportunities.amount ELSE 0 END) AS open_pipeline_amount, COUNT(CASE WHEN opportunities.sales_stage NOT IN ('Closed Won', 'Closed Lost', 'Won_Discontinued', 'Closed Trial') THEN opportunities.id ELSE NULL END) AS open_opportunities, SUM(CASE WHEN opportunities.sales_stage = 'Closed Won' AND opportunities.closed_date >= '2026-04-01 00:00:00' AND opportunities.closed_date < '2026-07-01 00:00:00' THEN opportunities.amount ELSE 0 END) AS last_quarter_closed_won_amount, COUNT(CASE WHEN opportunities.sales_stage = 'Closed Won' AND opportunities.closed_date >= '2026-04-01 00:00:00' AND opportunities.closed_date < '2026-07-01 00:00:00' THEN opportunities.id ELSE NULL END) AS last_quarter_closed_won_count, ROUND(SUM(CASE WHEN opportunities.sales_stage NOT IN ('Closed Won', 'Closed Lost', 'Won_Discontinued', 'Closed Trial') THEN opportunities.amount ELSE 0 END) / SUM(CASE WHEN opportunities.sales_stage = 'Closed Won' AND opportunities.closed_date >= '2026-04-01 00:00:00' AND opportunities.closed_date < '2026-07-01 00:00:00' THEN opportunities.amount ELSE 0 END), 2) AS coverage_ratio
FROM opportunities
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "SUM(CASE WHEN opportunities.sales_stage NOT IN ('Closed Won', 'Closed Lost', 'Won_Discontinued', 'Closed Trial') THEN opportunities.amount ELSE 0 END) AS open_pipeline_amount, COUNT(CASE WHEN opportunities.sales_stage NOT IN ('Closed Won', 'Closed Lost', 'Won_Discontinued', 'Closed Trial') THEN opportunities.id ELSE NULL END) AS open_opportunities, SUM(CASE WHEN opportunities.sales_stage = 'Closed Won' AND opportunities.closed_date >= '2026-04-01 00:00:00' AND opportunities.closed_date < '2026-07-01 00:00:00' THEN opportunities.amount ELSE 0 END) AS last_quarter_closed_won_amount, COUNT(CASE WHEN opportunities.sales_stage = 'Closed Won' AND opportunities.closed_date >= '2026-04-01 00:00:00' AND opportunities.closed_date < '2026-07-01 00:00:00' THEN opportunities.id ELSE NULL END) AS last_quarter_closed_won_count, ROUND(SUM(CASE WHEN opportunities.sales_stage NOT IN ('Closed Won', 'Closed Lost', 'Won_Discontinued', 'Closed Trial') THEN opportunities.amount ELSE 0 END) / SUM(CASE WHEN opportunities.sales_stage = 'Closed Won' AND opportunities.closed_date >= '2026-04-01 00:00:00' AND opportunities.closed_date < '2026-07-01 00:00:00' THEN opportunities.amount ELSE 0 END), 2) AS coverage_ratio",
  "limit": 100,
  "offset": 0
 }
}
```

**Result:**

| open_pipeline_amount | open_opportunities | last_quarter_closed_won_amount | last_quarter_closed_won_count | coverage_ratio |
|---|---|---|---|---|
| 44286085.36 | 696 | 43252598.42 | 2679 | 1.02 |


---

### S06 · Leads with no follow-up scheduled

**Verdict:** ✅ ran

*Captured 2026-08-14 16:19:43 · 36.7s end to end*

**Clarification ladder**

| It asked | Options offered | Answer given | Picked by |
|---|---|---|---|
| Which period should I cover for these leads (based on when the lead was created)? | This month (Aug 2026) · Last 30 days · This year to date (2026) · All time | **This year to date (2026)** | hint |


**What it said it would do** (confirmed before running):

> Leads created in 2026 year to date that have no follow-up scheduled (next_followup_date is empty), broken down by assigned user and lead status, with a count of leads.


**Explanation returned with the result:**

> Counts leads created since 1 January 2026 that have no follow-up date set, broken down by the assigned user and the lead's status, with the largest groups first.


#### Query 1 · 17 groups · 429 ms

**SQL (readable form — this is *not* what goes over the wire):**

```sql
SELECT leads.assigned_user_id, leads.status, COUNT(leads.id) AS total_leads
FROM leads
WHERE leads.created_at >= '2026-01-01 00:00:00' AND leads.next_followup_date IS NULL
GROUP BY leads.assigned_user_id, leads.status
ORDER BY total_leads DESC
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "leads.assigned_user_id, leads.status, COUNT(leads.id) AS total_leads",
  "query": "leads.created_at >= '2026-01-01 00:00:00' AND leads.next_followup_date IS NULL GROUP BY leads.assigned_user_id, leads.status",
  "sort": "total_leads",
  "order_by": "DESC",
  "limit": 100,
  "offset": 0
 }
}
```

**Result:**

| assigned_user_name | status | total_leads |
|---|---|---|
| Dimple Patalia | Dead | 2259 |
| Prt Aditya Ramkishor | Dead | 47 |
| Pavan Joshi |  | 27 |
| Abhijeet Singh | New | 22 |
| Pavan Joshi | Assigned | 10 |
| Automation | Dead | 10 |
| Shreya Parekh | Assigned | 5 |
| Prt Harkirat Singh Bedi | New | 4 |
| Vrushali Parekh |  | 3 |
| Sagar Pal | Assigned | 2 |
| Arman Khan | Follow Up | 1 |
| Prt Harkirat Singh Bedi | In Process | 1 |

_… 5 more rows not shown._


---

### S07 · Which user has the oldest open opportunity

**Verdict:** ⚠️ capped — hit the 100-row cap — the answer shown is a prefix, not the whole set

*Captured 2026-08-14 16:20:40 · 56.2s end to end*

**Clarification ladder**

| It asked | Options offered | Answer given | Picked by |
|---|---|---|---|
| Which stages should count as "open"? | Everything except Closed Won, Closed Lost, Won_Discontinued and Closed Trial (includes On Hold) · Same as above but excluding On Hold · Only active selling stages: Qualification Done, Demo, Impl Seq … | **Everything except Closed Won, Closed Lost, Won_Discontinued and Closed Trial (includes On Hold)** | first-option |
| Should "oldest" mean created longest ago, or untouched the longest? | Created longest ago (earliest created_at) · Untouched the longest (untouched_since) | **Created longest ago (earliest created_at)** | first-option |


**What it said it would do** (confirmed before running):

> Open opportunities (all stages except Closed Won, Closed Lost, Won_Discontinued and Closed Trial), sorted by created_at ascending, showing the assigned user and the creation date of the single oldest one.


**Explanation returned with the result:**

> Lists open opportunities (every stage except Closed Won, Closed Lost, Won_Discontinued and Closed Trial) oldest first, so the top row is the oldest open opportunity and its assigned user.


#### Query 1 · 100 records · 1113 ms

**SQL (readable form — this is *not* what goes over the wire):**

```sql
SELECT opportunities.assigned_user_id, opportunities.name AS opportunity_name, opportunities.sales_stage, opportunities.created_at AS created_date
FROM opportunities
WHERE opportunities.sales_stage NOT IN ('Closed Won', 'Closed Lost', 'Won_Discontinued', 'Closed Trial') AND opportunities.created_at IS NOT NULL
ORDER BY opportunities.created_at ASC
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "opportunities.assigned_user_id, opportunities.name AS opportunity_name, opportunities.sales_stage, opportunities.created_at AS created_date",
  "query": "opportunities.sales_stage NOT IN ('Closed Won', 'Closed Lost', 'Won_Discontinued', 'Closed Trial') AND opportunities.created_at IS NOT NULL",
  "sort": "opportunities.created_at",
  "order_by": "ASC",
  "limit": 100,
  "offset": 0
 }
}
```

**Result:**

| assigned_user_name | opportunity_name | sales_stage | created_date |
|---|---|---|---|
| Arman Khan | For Demo Purpose TOC_5_ UJ Software | Proposal_Price Quote | 2024-09-21 05:06:26 |
| Mustafa Ghia | Smooth - bi integration \|\| wysetek systems technologists … | Qualification Done | 2024-10-24 03:31:50 |
| Taufik Patel | On hold - sap customization phoenix medical | Qualification Done | 2024-11-18 10:28:45 |
| Taufik Patel | Bi integration - icewarp | Qualification Done | 2024-11-28 10:03:33 |
| Arman Khan | For demo _2_4quadrant | Demo | 2025-04-10 10:17:35 |
| Aditya Dubey | Synapse_rajendra management group - aug-24-25 | Negotiation/Review | 2025-07-06 03:00:35 |
| Keyur Tandel | Sandesh_Vasu Chemicals | Demo | 2025-08-29 04:48:57 |
| Aditya Dubey | Crm delta-8 users - r. l. jain equipments private limited- … | On Hold | 2025-09-05 03:00:55 |
| Aditya Dubey | Sanchay_3users_for s9 ventures-nov-2025 | On Hold | 2025-10-20 03:00:54 |
| Aditya Dubey | Crm - revachemical private limited - jun 2025 - dec 2025 | On Hold | 2025-11-08 03:08:55 |
| Yashodeep Joshi | Gem - sla timer changes as per status marking | Proposal_Price Quote | 2025-11-08 07:25:33 |
| Dhaval Patel | Sarathi_75_rolli_wolf | Negotiation/Review | 2025-11-17 05:15:15 |

_… 88 more rows not shown._


> ⚠️ **Capped at 100 rows** (`RESULT_LIMIT`). There may be more — this result is a prefix of the real answer, ordered as the SQL says.


---

### S08 · Quotation to opportunity conversion rate

**Verdict:** ✅ ran

*Captured 2026-08-14 16:21:46 · 64.0s end to end*

**Clarification ladder**

| It asked | Options offered | Answer given | Picked by |
|---|---|---|---|
| Which period should I measure this over? | This month (Aug 2026) · This quarter (Jul 1 2026 onward) · This year to date (2026) · Last 12 months · All time | **This year to date (2026)** | hint |
| Which reading of "quotation to opportunity conversion" should I measure? | Share of 2026 quotations that are linked to an opportunity (via the opportunity–quotation link) · Share of 2026 opportunities that have at least one quotation raised against them · Share of 2026 quot… | **Share of 2026 quotations that are linked to an opportunity (via the opportunity–quotation link)** | first-option |


**What it said it would do** (confirmed before running):

> Share of 2026 quotations that are linked to an opportunity: one row giving total 2026 quotations, how many of them have a live opportunity–quotation link, and the linked share as a percentage.


**Explanation returned with the result:**

> Returns a single row for 2026 year to date showing the total number of quotations, how many of them have a live opportunity–quotation link, and that link rate as a percentage.


#### Query 1 · 1 records · 365 ms

**SQL (readable form — this is *not* what goes over the wire):**

```sql
SELECT COUNT(DISTINCT quotations.id) AS total_quotations, COUNT(DISTINCT opportunity_quotation.quotation_id) AS linked_quotations, ROUND(COUNT(DISTINCT opportunity_quotation.quotation_id) / 0.01 / COUNT(DISTINCT quotations.id), 2) AS linked_pct
FROM quotations
LEFT JOIN opportunity_quotation ON opportunity_quotation.quotation_id = quotations.id AND opportunity_quotation.deleted_at IS NULL
WHERE quotations.created_at >= '2026-01-01 00:00:00'
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "COUNT(DISTINCT quotations.id) AS total_quotations, COUNT(DISTINCT opportunity_quotation.quotation_id) AS linked_quotations, ROUND(COUNT(DISTINCT opportunity_quotation.quotation_id) / 0.01 / COUNT(DISTINCT quotations.id), 2) AS linked_pct FROM quotations LEFT JOIN opportunity_quotation ON opportunity_quotation.quotation_id = quotations.id AND opportunity_quotation.deleted_at IS NULL",
  "query": "quotations.created_at >= '2026-01-01 00:00:00'",
  "limit": 100,
  "offset": 0
 }
}
```

**Result:**

| total_quotations | linked_quotations | linked_pct |
|---|---|---|
| 1450 | 918 | 63.31 |


---

## 5 · Error log — every failure, and what fixed it

**Runtime failures from earlier sessions** (from `logs/errors.jsonl` — read with
`python3 app/errlog.py`):

| Ref | Question | Symptom | Root cause | Fix | Status |
|---|---|---|---|---|---|
| `121155` | *(probe)* deliberately broken query | 500 · `Unknown column 'leads.no_such_column_here'` | Intentional — proving the error path logs the raw SQL error server-side while the browser gets a sanitised line | None needed | ✅ by design |
| `121251` | *"average rainfall in Mumbai last monsoon"* | Planner refused | Out-of-domain question; router matched no module | None needed — honest refusal naming the record types it does know | ✅ by design |
| `145905` `150253` `150620` | *"state wise sales"* | 500 · `Unknown column 'opportunities.sales_stage' in 'where clause'`, and the SQL shows `from accounts` | **The join was never sent.** `/api/confirm` passed `plan.select` (bare columns) while *logging* `select_param()` (which carries `FROM…JOIN`). The API inferred the base table from the first column prefix — `accounts` — and dropped the join. The log looked right, so the bug pointed away from itself for four rounds. | Confirm route now sends `select_param()`; log and wire read the same field | ✅ fixed (v3.7) |
| `151848` | *"New vs Renewal sales month wise in this year"* | 500 · `Unknown column 'won_month' in 'group statement'` | **`GROUP BY` cannot use a select alias.** The endpoint runs `select count(*) as aggregate …` for pagination; that query has no select list, so the alias does not exist in it. Valid MySQL, still 500. | `query_param()` expands aliases to their expressions before firing. `sort` is unaffected — it *does* resolve aliases | ✅ fixed (v3.7) |
| `153310` | *"Leads to Opportunity conversion ratio user wise"* | LLM transport error → planner failed | Claude Code monthly spend limit reached | Environmental, not a code fault. `LLM_PROVIDER=openrouter` is the fallback | ✅ understood |
| `164923` | *"Leads to Opportunity conversion ratio user wise"* | 422 · `The select clause cannot contain wildcard (*)` | **The API's wildcard guard is a plain `*`-character scan**, so the arithmetic `COUNT(...) * 100` was rejected exactly like `SELECT *`. The SQL, the join and the pivot were all correct. | `fix_multiplication()` rewrites `x * 100` → `x / 0.01`; verifier now catches arithmetic `*` before firing. Rewrites only when the reciprocal is exact — `* 0.18`, `* 3`, `qty * rate` are raised as errors rather than silently approximated | ✅ fixed (v3.8) |
| `171448` | *"Sales person wise performance"* | Planner: model did not return usable JSON | Transient malformed model reply | Retried successfully; no code change | ⚠️ monitor |

**Failures found by testing rather than by a user** (no log ref):

| # | Symptom | Root cause | Fix | Status |
|---|---|---|---|---|
| A | *"Sales person wise performance"* → *"my verified schema covers only the Opportunity table … can you give me the leads table details?"* | **The module router ran once, on the opening question only.** The answer naming leads never re-routed, so Lead's schema block was missing for the rest of the session. The model's refusal was honest given what it could see. | `widen_modules()` re-routes on the accumulated answers and rebuilds the schema block | ✅ fixed (v3.9) |
| B | Model planned two queries; only one ran, silently | `/api/confirm` executed a single plan and ignored the rest | `queries` array: all plans verified before any fires, each runs and renders separately; one failure no longer cancels the others | ✅ fixed (v3.9) |
| C | Answer arrived as two tables to line up by eye | No post-query assembly existed | `app/combine.py` merges results sharing a group key into one row-per-key table | ✅ fixed (v3.10) |
| D | *"Customer wise …"* still returned two tables | **The merge key did not survive the select's aliases** — key sought as `name`, rows carried `account_name` | `key_columns()` resolves GROUP BY terms through `AS` aliases first | ✅ fixed (v3.11) |
| E | Merged customer table showed a UUID column, and blank cells that were really "outside the top 100" | Both queries filled `RESULT_LIMIT` exactly; on a grouped query `count` *is* the row count, so the usual truncation test can never fire | Merge on the id but display the name; a query that fills its limit marks the merge partial, with a warning above the table | ✅ fixed (v3.11) |
| F | My own `fix_multiplication`: `* 0.18` became `/ 5.5555…` | Exactness was verified at the *same* precision as the division, so a rounded reciprocal looked exact | Verify the round-trip at precision 60, wider than the division | ✅ fixed (v3.8) |
| G | My own `fix_multiplication`: `X / 100 * A` would have become `X / A / 0.01` | Moving a leading literal only preserves precedence when the literal starts its term | Refuse the leading-literal rewrite when preceded by `*`, `/` or `%` | ✅ fixed (v3.8) |
| H | `R43` shipped `/ 5.5555555556` for "18% tax", unflagged | **The guard is downstream of where the approximation is now made.** The code refuses inexact rewrites; the model, following the prompt rule, did the division itself, so there was no `*` left to refuse | **Not yet fixed** — see OPEN-5. Needs a verifier check on division by any literal with an inexact reciprocal | ❌ open |
| I | `R44` shipped `SUM(grand_total / (1 / quantity))` for "value × quantity" | Same root cause as H, generalised: the model found `a × b` ≡ `a / (1 / b)`, which passes the `*` scan on both sides. It was supposed to be impossible to express this product at all | **Not yet fixed** — see OPEN-5. The `x / (1 / y)` shape needs to be an ERROR in `sql_verify.py` | ❌ open |

**Historical schema bugs** (pre-date the error log; now regression-tested in
`sql_verify.py`): `leads.contact_id` · `opportunities.account_id` ·
`followup_date_count_c` · `opportunity.state` · `quotations.total_amount` ·
`status = 'Started'` — all the same class: a field or enum value that does not
exist, guessed from a plausible name. Each is now an `unknown-field` /
`enum-unknown` ERROR before anything is fired.

### 5.1 · Failures logged during **this** run

| Ref | Question | Kind | HTTP | What the CRM said | Diagnosis |
|---|---|---|---|---|---|
| `045928` | Event wise Event attendees City Wise | crm-query | 500 | {"status":null,"message":"SQLSTATE[42S22]: Column not found: 1054 Unknown column 'event_members.event_management_id' in 'on clause' (Connection: tenant, SQL: select count(*) as aggregate from `event_members` left join `event_members_cstm` on `event_members_cstm`.`id_c` = `event_members`.`id` inner j | Invented a direct FK: `event_members.event_management_id` does not exist — the link is the `event_management_event_member` pivot. Same root cause as `Q23`; see **OPEN-10** |
| `050700` | Sales Projection | crm-query | 500 | {"status":null,"message":"SQLSTATE[42000]: Syntax error or access violation: 1066 Not unique table\/alias: 'opportunities_cstm' (Connection: tenant, SQL: select count(*) as aggregate from `opportunities` left join `opportunities_cstm` on `opportunities_cstm`.`id_c` = `opportunities`.`id` inner join  | Joined `opportunities_cstm` explicitly when the API already auto-joins it, so the executed SQL carried it twice. See **OPEN-13** |

---

## 6 · Open issues

Ordered by what I would fix first, not by number. The top four share one
theme: **the system produces a confident wrong answer rather than a failure.**
That class matters more than anything that merely crashes, because a crash
gets reported and a plausible empty table gets acted on.

| # | Issue | Evidence | Severity |
|---|---|---|---|
| **OPEN-12** | **A text field was filtered as if it were a date, returning an empty table instead of an error.** `leads.untouched_since` holds a *human-readable duration string* (`'99 Days, 7 Hours, 55 Minutes'`), not a timestamp. Comparing it to `NOW() - INTERVAL 10 DAY` is valid SQL, matches nothing, and returns cleanly. | `Q30` below returned **0 rows**. Probed live against the CRM: `untouched_since >= NOW() - INTERVAL 10 DAY` → **0**; the same window using the numeric sibling `untouched_since_days <= 10` → **553 rows**. The answer was not "no untouched leads" — it was 553 leads, silently dropped | **High** — same family as OPEN-10: a wrong query that looks like a true negative. The schema index records `record_count` but not the field's *type or sample values*, so nothing could catch it. Both `untouched_since` and `untouched_since_days` have identical record counts (153,021), which is exactly why the wrong one was picked |
| **OPEN-10** | **An invented pivot table returns zero rows instead of an error, and zero rows look like a real answer.** The verifier rejects unknown *fields* but not unknown *join tables*. | `Q23` below: two of its three queries join through `event_management_lead`, which does not exist in the schema index. The real path is `event_management_event_member` → `EventMember` (11,720 links; `EventMember.convert_lead` holds 124,594 records). Both queries returned 0 rows, no error, no warning — indistinguishable from "these events genuinely have no leads" | **High** — a wrong answer that looks like a true negative is worse than a failure. `pivot_candidates` in `schema_index.json` is exactly the whitelist to validate every `JOIN` target against |
| **OPEN-8** | **The planner picks fields by name resemblance rather than verified meaning, and does not flag the choice.** The ladder exists for exactly this ambiguity and was not used. | `Q17` "decision maker" → `contacts_cstm.boss_c IS NOT NULL AND != ''`, a free-text custom field with no enum and no domain — while `contacts.hierarchy` is an enumerated field whose `'00'` value (21,727 records) *is* the decision-maker marker. `Q18` "owner contact" → `contacts.cs_owner`, which holds values like `'14.00'`; 4 rows returned. The intended field was `designation LIKE '%Owner%'` | **High** — both queries run, return plausible rows, and are wrong. Q18 is only visibly wrong because 4 rows is implausible; at 400 rows it would have passed review. A pre-flight check comparing the chosen field's shape (enum? domain? sample values?) against the concept named in the question would catch both |
| **OPEN-5** | **The `*` guard is downstream of where multiplication now happens, so the model routes around it.** `count_fix.fix_multiplication()` refuses to rewrite what it cannot rewrite exactly — but it only ever sees a `*`. The prompt rule taught the reciprocal trick, and the model now applies it *itself*, so no `*` reaches the code and nothing is checked. Two forms observed, both shipped unflagged: | **`R43`** — `ROUND(expected_amount_c / 5.5555555556, 2)` as `tax_18_percent`. The model computed the reciprocal of 0.18 by hand. Off by 8e-12 here; a model writing `/ 5.55` is off by 0.09% and passes identically. **`R44`** — `SUM(grand_total / (1 / quantity))`, a general `a × b` → `a / (1 / b)` escape hatch. Two floating-point divisions replace one exact product, and the "no multiplication is possible" guarantee turns out to be fiction | **High** — a verifier check is needed on *division by a literal with an inexact reciprocal* and on the `x / (1 / y)` shape, rather than a prompt rule the model can step around |
| **OPEN-1** | **Summary states a filter the SQL does not apply.** | Sample Q1: summary promised `status = 'Active'`, SQL had no status condition, `InActive` rows returned | **High** — the user confirms one thing and receives another. Nothing currently checks the summary's stated filters against the generated WHERE clause |
| **OPEN-9** | **`/api/confirm` can return a second `summarize` instead of a result or an error, which dead-ends the UI.** When the ladder hits its "I have asked as much as I should" backstop with an unresolved requirement, confirm replies with `action: "summarize"`, `produces: []`, `filters: []` and a list of `unresolved` items. The browser renders that as another summary with a confirm button — press it, get the same screen. | `Q22` "Opportunities closed by Frenil" below | **High** — it is a loop with no exit for the user. `server.py` already branches on `reply.get("action") != "generate"`; that branch should return an explicit error naming the missing input |
| **OPEN-2** | **Ratio columns do not state their denominator, and ratio *rankings* have no volume floor.** | An earlier run computed win % as won ÷ *all* opportunities while the summary said only "win %". `Q32` "which lead source is performing better" ranks **Cross Selling (3 leads, 100%)** and **Google Adwards (1 lead, 100%)** above **Partner (1,192 leads, 83.31%)** — four leads' worth of noise above the real answer | Medium-High — this is a question a sales head would act on. `HAVING` is unavailable on this endpoint, but the rows are already home: the post-query layer that performs the merge could apply a minimum-volume filter, or the summary could state that the ranking is by rate rather than volume |
| **OPEN-14** | **An explicit row count in the question never reaches the query.** `limit` is always the global `RESULT_LIMIT`; the planner never sets it from the question, and there is no filter step either — so "top 5" and "my best customer" both return 100 ranked rows. | `R47` "Top 5 customers by revenue this year" → `limit: 100`, 100 rows. `R40` "show me everything about my **best** customer" → 100 rows, with the summary noting "the top row is your best customer" | Medium — the ordering is correct, so the answer is on screen wrapped in 95 rows nobody asked for. For a compact top-N dashboard tile that is the difference between usable and not, and `limit` is already a parameter the planner could set |
| **OPEN-13** | **The model re-joins the `_cstm` table the API already joins automatically, and the query dies on a duplicate alias.** Every base table gets an automatic `left join <table>_cstm`; an explicit `JOIN opportunities_cstm` therefore appears twice in the executed SQL. | `Q35` below: `Not unique table/alias: 'opportunities_cstm'` (ref `050700`). The join was never needed — `opportunities_cstm.expected_month_c` is already in scope without it | Medium — a verifier rule rejecting any `JOIN <base>_cstm`, plus one prompt line saying custom-field columns need no join. **This is the fourth distinct join defect in this run** (invented pivot `Q23`, invented direct FK `Q24`, duplicate auto-join `Q35`, on top of the already-fixed dropped-join bug) — joins are the weakest area of the system |
| **OPEN-11** | **The same question shape produces a differently-shaped report each time it is asked.** Nothing normalises the output of a recognised pattern, so column sets and column *names* vary run to run. | The three period-over-period questions, asked minutes apart: `Q26` returns `change_value` **and** `change_percent`; `Q27` returns `change_amount` only; `Q28` returns `mom_difference` only. None guards against a zero prior period — `Q26`'s percentage would divide by zero for a product with no sales in the base month; it survived only because all 16 rows had June revenue | Medium — each query is individually correct, which is what makes this hard to notice. For a dashboard it is corrosive: the same report looks different depending on which way it was asked. A recognised comparison pattern should emit a fixed column set, with `NULLIF(prior, 0)` in the percentage |
| **OPEN-6** | **The merge does not fire on ungrouped summaries.** `combine.combine()` keys on `GROUP BY`, so two fan-out queries that each return a *single summary row* with no grouping have no key and stay as two tables — the exact "two tables I have to read side by side" problem the merge was built to remove. | `Q09` below: "Leads & Sales from Asirt event" returned one row of lead metrics and one row of opportunity metrics as separate tables. They are one row of six columns. | Medium — when every block returns exactly one row and none is grouped, the blocks should concatenate column-wise into a single row |
| **OPEN-7** | **The planner cannot filter by a person's name, though the app already holds the mapping.** `resolve.ResolveUsers.map()` supplies id→name to decorate results on the way out, but the planner never sees it, so a name in a *filter* has nowhere to resolve. | `Q13` "Opportunities created by Taufik Patel": four clarification rounds asking for a UUID, then the person filter was dropped and all users returned grouped. It disclosed this clearly, which is the right behaviour given the gap | Medium — expose a name→id lookup to the planner. Affects every "by \<person\>" question (Q13, Q22) |
| **OPEN-3** | `RESULT_LIMIT=100` truncates wide results | See every ⚠️ capped entry in the scoreboard | Medium — raising to 1000 (the API ceiling) would resolve most cases |
| **OPEN-4** | `check_library.py` cannot run | Looks for `Sangam_CRM_SQL_Queries_v1.9.xlsx` in the project root; the file is in `Sheets/` | Low — one path fix |

### The one-line version

| Fix first | Why |
|---|---|
| **OPEN-12, OPEN-10** | Two independent ways to return **0 rows that look like a real "none found"**. `Q30` should have returned 553 leads. |
| **OPEN-8** | Fields chosen by name resemblance (`boss_c` for decision maker, `cs_owner` for owner). Runs, looks fine, is wrong. |
| **OPEN-5** | The `*` guard is bypassed by the model doing the arithmetic differently. The guarantee it provides is not real. |
| **OPEN-1, OPEN-9** | The summary can promise a filter the SQL omits (OPEN-1), and confirm can dead-end the UI (OPEN-9). |

Everything below that line is real but cosmetic or capacity-related by
comparison.

## 7 · Reproducing this

The driver, the question list and the renderer live in the session scratchpad
(`testbook_run.py`, `questions.py`, `testbook_render.py`,
`testbook_assemble.py`). To re-run:

```bash
python3 -m uvicorn app.server:app --port 8000     # from sanjay/
python3 testbook_run.py                            # resumable; captures/<ID>.json
python3 testbook_render.py && python3 testbook_assemble.py
```

`testbook_run.py <ID> [<ID>…]` re-runs named questions only, overwriting their
captures — the way to re-test one question after a fix.
