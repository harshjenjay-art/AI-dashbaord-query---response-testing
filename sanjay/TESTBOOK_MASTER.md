# Sangam CRM — Sales Head Question Testbook

**50 of 50 questions · 18 Aug 2026 · IST**

> Every question comes from **`Sheets/Sangam_CRM_Sales_Questions_Master_v1.0.xlsx`** and was run **live** against `enjayworld.njcrm.in`. The SQL, the API payload, the row counts and the timings are captured output, not written by hand. Each entry carries the sheet's own category, modules, key fields and complexity, so an answer can be checked against what the sheet said it should touch.

---

## 1 · How to read an entry

| Field | Meaning |
|---|---|
| **From the sheet** | The row as written in the master workbook — the intended modules, fields and complexity |
| **Clarification ladder** | What the B-C-A ladder asked and the answer given. A different answer produces different SQL, so **the answer is part of the test case** |
| **Readable SQL** | What a person is shown. Never sent as-is — the endpoint takes no `SELECT` keyword |
| **Sent to API** | The literal `rest_data` body of `POST /api/v2/custom-query`. This is what actually ran |
| **Result** | Real rows, first 12 shown. Counts and timings as returned |
| **Verdict** | ✅ ran · ⚠️ ran but needs attention · ❌ failed |

**How the answers were chosen.** The run was unattended. Where the ladder asked something the sheet already answers — its *Key Fields* column names the status values, stages and date fields — the answer was steered by the sheet; the period came from the question's own wording ("this month vs last month", "next 60 days"). The **Picked by** column records which: `hint` means the sheet or the question determined it, `first-option` means neither did and the first choice was taken, `freetext` means the ladder offered no options. **A `first-option` row is the one to read** — it is where the test made a call the sheet did not.

### Environment

| | |
|---|---|
| CRM | `https://enjayworld.njcrm.in` · `POST /api/v2/custom-query` |
| Model | **opus** via `claude-code` (planner) · `sonnet` for module routing |
| Schema index | 84 modules · 3,391 fields |
| `RESULT_LIMIT` | 100 rows per query |
| Rules version | Query Generation Rules **v3.13** |

---

## 2 · Scoreboard

**38** ✅ ran · **9** ⚠️ capped · **1** ❌ failed · **1** ⚠️ zero rows · **1** ⚠️ partial merge

### By category

| Category | Questions | ✅ | ⚠️ | ❌ |
|---|---|---|---|---|
| Pipeline | 10 | 8 | 2 | 0 |
| Lead Lifecycle | 8 | 7 | 1 | 0 |
| Rep Performance | 7 | 7 | 0 | 0 |
| Source & Channel | 6 | 6 | 0 | 0 |
| Event ROI | 4 | 2 | 1 | 1 |
| Product | 4 | 3 | 1 | 0 |
| Geography | 4 | 0 | 4 | 0 |
| Renewal | 4 | 4 | 0 | 0 |
| Partner | 3 | 1 | 2 | 0 |

### Every question

| # | Category | Question | Complexity | Verdict |
|---|---|---|---|---|
| [M01](#m01--how-many-new-leads-came-in-this-month-vs-last-month) | Lead Lifecycle | How many new leads came in this month vs last month? | Simple | ✅ ran |
| [M02](#m02--what-is-our-lead-to-opportunity-conversion-rate-by-month-for-the-last-12-months) | Lead Lifecycle | What is our lead-to-opportunity conversion rate by month for … | Medium | ✅ ran |
| [M03](#m03--which-leads-have-been-sitting-in-new-or-assigned-status-for-more-than-15-days) | Lead Lifecycle | Which leads have been sitting in 'New' or 'Assigned' status f… | Simple | ⚠️ capped |
| [M04](#m04--how-many-leads-are-dead-vs-converted-vs-still-in-process-overall-and-by-month) | Lead Lifecycle | How many leads are dead vs converted vs still in process — ov… | Medium | ✅ ran |
| [M05](#m05--what-is-the-average-time-from-lead-creation-to-conversion-by-product) | Lead Lifecycle | What is the average time from lead creation to conversion, by… | Medium | ✅ ran |
| [M06](#m06--which-leads-have-a-followup-date-this-week-but-haven-t-been-touched-in-7-days) | Lead Lifecycle | Which leads have a followup date this week but haven't been t… | Simple | ✅ ran |
| [M07](#m07--how-many-leads-were-recycled-and-then-later-converted) | Lead Lifecycle | How many leads were recycled and then later converted? | Hard | ✅ ran |
| [M08](#m08--show-me-leads-with-no-assigned-user-unassigned-leads-count-and-age) | Lead Lifecycle | Show me leads with no assigned user (unassigned leads count a… | Simple | ✅ ran |
| [M09](#m09--which-lead-source-gives-us-the-best-conversion-rate) | Source & Channel | Which lead source gives us the best conversion rate? | Medium | ✅ ran |
| [M10](#m10--which-lead-source-has-the-highest-death-rate-and-why-are-we-still-spending-on-it) | Source & Channel | Which lead source has the highest death rate — and why are we… | Medium | ✅ ran |
| [M11](#m11--source-wise-revenue-contribution-which-sources-actually-bring-money-not-just-leads) | Source & Channel | Source-wise revenue contribution — which sources actually bri… | Hard | ✅ ran |
| [M12](#m12--how-do-partner-referred-leads-perform-compared-to-direct-leads) | Source & Channel | How do partner-referred leads perform compared to direct lead… | Medium | ✅ ran |
| [M13](#m13--campaign-wise-lead-and-opportunity-count-which-campaigns-actually-worked) | Source & Channel | Campaign-wise lead and opportunity count — which campaigns ac… | Hard | ✅ ran |
| [M14](#m14--what-percentage-of-website-leads-convert-vs-cold-calling-leads-trend-over-6-months) | Source & Channel | What percentage of website leads convert vs cold calling lead… | Medium | ✅ ran |
| [M15](#m15--event-wise-leads-generated-and-how-many-converted-to-opportunities) | Event ROI | Event-wise leads generated and how many converted to opportun… | Hard | ✅ ran |
| [M16](#m16--event-attendees-city-wise-where-are-our-event-audiences-coming-from) | Event ROI | Event attendees city-wise — where are our event audiences com… | Medium | ⚠️ capped |
| [M17](#m17--which-event-gave-the-highest-revenue-return-event-lead-opp-won-amount) | Event ROI | Which event gave the highest revenue return (event → lead → o… | Hard | ❌ failed |
| [M18](#m18--how-many-event-attendees-became-leads-within-30-days-of-the-event) | Event ROI | How many event attendees became leads within 30 days of the e… | Hard | ✅ ran |
| [M19](#m19--what-is-the-current-open-pipeline-value-total-and-by-sales-stage) | Pipeline | What is the current open pipeline value — total and by sales … | Medium | ✅ ran |
| [M20](#m20--new-vs-renewal-opportunity-count-and-revenue) | Pipeline | New vs Renewal opportunity count and revenue? | Simple | ✅ ran |
| [M21](#m21--how-many-opportunities-are-expected-to-close-this-month-and-what-s-the-total-value) | Pipeline | How many opportunities are expected to close this month — and… | Medium | ✅ ran |
| [M22](#m22--which-opportunities-have-been-in-the-same-stage-for-more-than-30-days-stalled-deals) | Pipeline | Which opportunities have been in the same stage for more than… | Medium | ✅ ran |
| [M23](#m23--open-opportunities-where-the-expected-close-date-has-already-passed-overdue-deals) | Pipeline | Open opportunities where the expected close date has already … | Medium | ✅ ran |
| [M24](#m24--what-is-our-win-rate-closed-won-vs-total-closed-won-lost-this-quarter) | Pipeline | What is our win rate — Closed Won vs total closed (Won + Lost… | Medium | ✅ ran |
| [M25](#m25--top-10-largest-open-deals-by-amount-who-owns-them-and-when-do-they-expect-to-close) | Pipeline | Top 10 largest open deals by amount — who owns them and when … | Medium | ⚠️ capped |
| [M26](#m26--how-many-deals-moved-to-won-discontinued-post-win-churn-in-the-last-90-days-by-product) | Pipeline | How many deals moved to Won Discontinued (post-win churn) in … | Medium | ✅ ran |
| [M27](#m27--average-deal-size-by-product-is-it-going-up-or-down-over-the-last-6-months) | Pipeline | Average deal size by product — is it going up or down over th… | Medium | ✅ ran |
| [M28](#m28--show-me-opportunities-with-more-than-20-followup-date-changes-high-churn-deals) | Pipeline | Show me opportunities with more than 20 followup date changes… | Medium | ⚠️ capped |
| [M29](#m29--user-wise-leads-count-converted-dead-pending-conversion-death) | Rep Performance | User-wise leads count, converted, dead, pending, conversion %… | Medium | ✅ ran |
| [M30](#m30--sales-rep-leaderboard-deals-closed-and-revenue-this-month-vs-last-month) | Rep Performance | Sales rep leaderboard — deals closed and revenue this month v… | Medium | ✅ ran |
| [M31](#m31--which-reps-have-the-most-untouched-leads-right-now) | Rep Performance | Which reps have the most untouched leads right now? | Simple | ✅ ran |
| [M32](#m32--rep-wise-pipeline-value-who-has-the-strongest-upcoming-pipeline) | Rep Performance | Rep-wise pipeline value — who has the strongest upcoming pipe… | Medium | ✅ ran |
| [M33](#m33--rep-wise-average-days-to-close-a-deal-who-closes-fastest) | Rep Performance | Rep-wise average days to close a deal — who closes fastest? | Medium | ✅ ran |
| [M34](#m34--rep-wise-weak-opportunities-deals-with-no-decision-maker-in-contacts) | Rep Performance | Rep-wise weak opportunities (deals with no decision maker in … | Hard | ✅ ran |
| [M35](#m35--which-reps-have-zero-pipeline-for-next-month-needs-immediate-attention) | Rep Performance | Which reps have zero pipeline for next month — needs immediat… | Medium | ✅ ran |
| [M36](#m36--product-wise-sales-contribution-revenue-share-of-total-closed-won) | Product | Product-wise sales contribution — revenue share % of total cl… | Medium | ✅ ran |
| [M37](#m37--product-wise-lead-count-which-products-generate-the-most-interest) | Product | Product-wise lead count — which products generate the most in… | Simple | ✅ ran |
| [M38](#m38--product-wise-conversion-rate-leads-to-won-deals-which-product-converts-best) | Product | Product-wise conversion rate — leads to won deals — which pro… | Hard | ✅ ran |
| [M39](#m39--month-on-month-revenue-trend-for-tally-on-cloud-specifically) | Product | Month-on-month revenue trend for Tally on Cloud specifically. | Medium | ⚠️ zero rows |
| [M40](#m40--city-wise-lead-count-for-each-product-where-s-the-demand) | Geography | City-wise lead count for each product — where's the demand? | Simple | ⚠️ capped |
| [M41](#m41--city-wise-leads-and-opportunities-ytd-vs-same-period-last-year-growing-or-not) | Geography | City-wise leads and opportunities YTD vs same period last yea… | Hard | ⚠️ partial merge |
| [M42](#m42--top-10-cities-by-revenue-closed-won-where-do-we-earn-the-most) | Geography | Top 10 cities by revenue (closed won) — where do we earn the … | Hard | ⚠️ capped |
| [M43](#m43--state-wise-lead-distribution-are-we-too-concentrated-in-one-state) | Geography | State-wise lead distribution — are we too concentrated in one… | Simple | ⚠️ capped |
| [M44](#m44--how-many-renewal-opportunities-are-due-in-the-next-60-days-by-product) | Renewal | How many renewal opportunities are due in the next 60 days — … | Medium | ✅ ran |
| [M45](#m45--what-is-our-renewal-rate-renewals-won-vs-renewals-due-this-quarter) | Renewal | What is our renewal rate — renewals won vs renewals due — thi… | Medium | ✅ ran |
| [M46](#m46--which-renewal-deals-are-overdue-expected-close-passed-still-open) | Renewal | Which renewal deals are overdue (expected close passed, still… | Medium | ✅ ran |
| [M47](#m47--renewal-revenue-vs-new-business-revenue-month-on-month-trend-for-the-last-12-months) | Renewal | Renewal revenue vs new business revenue — month-on-month tren… | Medium | ✅ ran |
| [M48](#m48--partner-wise-leads-referred-and-conversion-rate) | Partner | Partner-wise leads referred and conversion rate. | Medium | ⚠️ capped |
| [M49](#m49--partner-wise-commission-payable-deals-closed-with-commission-applicable) | Partner | Partner-wise commission payable — deals closed with commissio… | Hard | ✅ ran |
| [M50](#m50--which-partners-are-sending-leads-but-none-are-converting-dead-referral-channels) | Partner | Which partners are sending leads but none are converting — de… | Medium | ⚠️ capped |

---

## 3 · Entries

### M01 · How many new leads came in this month vs last month?

**Verdict:** ✅ ran

| From the sheet | |
|---|---|
| Category | Lead Lifecycle |
| Modules / tables | `leads` |
| Key fields | `created_at, id` |
| Complexity | Simple |
| Existing query? | Q7 (similar) |

*Captured 2026-08-18 12:03:35 · 27.5s end to end*

**Clarification ladder**

_No clarification was needed._


**What it said it would do** (confirmed before running):

> Count of leads created this month (Aug 2026) vs last month (Jul 2026), one row per month.


**Explanation returned with the result:**

> Counts leads created in July 2026 and August 2026, one row per month.


#### Query 1 · 2 groups · 941 ms

**SQL (readable form — not what goes over the wire):**

```sql
SELECT DATE_FORMAT(leads.created_at, '%Y-%m') AS lead_month, COUNT(leads.id) AS total_leads
FROM leads
WHERE leads.created_at >= '2026-07-01 00:00:00' AND leads.created_at < '2026-09-01 00:00:00'
GROUP BY lead_month
ORDER BY lead_month ASC
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "DATE_FORMAT(leads.created_at, '%Y-%m') AS lead_month, COUNT(leads.id) AS total_leads",
  "query": "leads.created_at >= '2026-07-01 00:00:00' AND leads.created_at < '2026-09-01 00:00:00' GROUP BY DATE_FORMAT(leads.created_at, '%Y-%m')",
  "sort": "lead_month",
  "order_by": "ASC",
  "limit": 100,
  "offset": 0
 }
}
```

**Result:**

| lead_month | total_leads |
|---|---|
| 2026-07 | 2176 |
| 2026-08 | 331 |


**Warnings:**

- group_by uses select alias(es) lead_month; the endpoint's pagination count query cannot see them.


---

### M02 · What is our lead-to-opportunity conversion rate by month for the last 12 months?

**Verdict:** ✅ ran

| From the sheet | |
|---|---|
| Category | Lead Lifecycle |
| Modules / tables | `leads` |
| Key fields | `status='Converted', created_at` |
| Complexity | Medium |
| Existing query? | Q8 (partial) |

*Captured 2026-08-18 12:04:30 · 40.5s end to end*

**Clarification ladder**

| It asked | Options offered | Answer given | Picked by |
|---|---|---|---|
| How should a lead count as converted — by the lead's own status, or by whether it has an opportunity linked to it? | Lead status = 'Converted' (single query on leads, month = lead created month) · Lead has a linked opportunity record via the Opportunity–Lead link table · Both, side by side, so you can com… | **Lead status = 'Converted' (single query on leads, month = lead created month)** | hint |


**What it said it would do** (confirmed before running):

> Leads created in the last 12 months (2025-09-01 onward), grouped by lead creation month, showing total leads, leads with status 'Converted', and the conversion percentage.


**Explanation returned with the result:**

> For each of the last 12 months of lead creation, this returns the total leads created, how many of them have status 'Converted', and the conversion percentage.


#### Query 1 · 12 groups · 2407 ms

**SQL (readable form — not what goes over the wire):**

```sql
SELECT DATE_FORMAT(leads.created_at, '%Y-%m') AS lead_month, COUNT(leads.id) AS total_leads, SUM(CASE WHEN leads.status = 'Converted' THEN 1 ELSE 0 END) AS converted_leads, ROUND(SUM(CASE WHEN leads.status = 'Converted' THEN 1 ELSE 0 END) / 0.01 / COUNT(leads.id), 2) AS conversion_pct
FROM leads
WHERE leads.created_at >= '2025-09-01 00:00:00'
GROUP BY DATE_FORMAT(leads.created_at, '%Y-%m')
ORDER BY lead_month ASC
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "DATE_FORMAT(leads.created_at, '%Y-%m') AS lead_month, COUNT(leads.id) AS total_leads, SUM(CASE WHEN leads.status = 'Converted' THEN 1 ELSE 0 END) AS converted_leads, ROUND(SUM(CASE WHEN leads.status = 'Converted' THEN 1 ELSE 0 END) / 0.01 / COUNT(leads.id), 2) AS conversion_pct",
  "query": "leads.created_at >= '2025-09-01 00:00:00' GROUP BY DATE_FORMAT(leads.created_at, '%Y-%m')",
  "sort": "lead_month",
  "order_by": "ASC",
  "limit": 100,
  "offset": 0
 }
}
```

**Result:**

| lead_month | total_leads | converted_leads | conversion_pct |
|---|---|---|---|
| 2025-09 | 539 | 178 | 33.02 |
| 2025-10 | 330 | 141 | 42.73 |
| 2025-11 | 384 | 177 | 46.09 |
| 2025-12 | 591 | 206 | 34.86 |
| 2026-01 | 1225 | 181 | 14.78 |
| 2026-02 | 757 | 207 | 27.34 |
| 2026-03 | 529 | 185 | 34.97 |
| 2026-04 | 546 | 197 | 36.08 |
| 2026-05 | 408 | 186 | 45.59 |
| 2026-06 | 2624 | 190 | 7.24 |
| 2026-07 | 2176 | 177 | 8.13 |
| 2026-08 | 331 | 90 | 27.19 |


---

### M03 · Which leads have been sitting in 'New' or 'Assigned' status for more than 15 days?

**Verdict:** ⚠️ capped — hit the 100-row cap — a prefix, not the whole set

| From the sheet | |
|---|---|
| Category | Lead Lifecycle |
| Modules / tables | `leads, users` |
| Key fields | `status, created_at, assigned_user_id` |
| Complexity | Simple |
| Existing query? | Q6 (similar) |

*Captured 2026-08-18 12:05:05 · 34.2s end to end*

**Clarification ladder**

| It asked | Options offered | Answer given | Picked by |
|---|---|---|---|
| How should I measure the 15 days for these New/Assigned leads? | Days since the lead was last touched (untouched_since_days) · Days since the lead was created (how_old_days) · Days since the record was last updated (updated_at) | **Days since the lead was last touched (untouched_since_days)** | first-option |


**What it said it would do** (confirmed before running):

> Leads currently in 'New' or 'Assigned' status that have gone untouched for more than 15 days, listed one row per lead with owner, source, status and days untouched, longest-idle first.


**Explanation returned with the result:**

> Lists every lead still in New or Assigned status that has gone more than 15 days without being touched, with its owner, source and days idle, longest-idle first.


#### Query 1 · 100 records · 548 ms

**SQL (readable form — not what goes over the wire):**

```sql
SELECT leads.name AS lead_name, leads.assigned_user_id, leads.status, leads.lead_source, leads.untouched_since_days AS days_untouched, leads.untouched_since, leads.created_at
FROM leads
WHERE leads.status IN ('New', 'Assigned') AND leads.untouched_since_days > 15
ORDER BY days_untouched DESC
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "leads.name AS lead_name, leads.assigned_user_id, leads.status, leads.lead_source, leads.untouched_since_days AS days_untouched, leads.untouched_since, leads.created_at",
  "query": "leads.status IN ('New', 'Assigned') AND leads.untouched_since_days > 15",
  "sort": "days_untouched",
  "order_by": "DESC",
  "limit": 100,
  "offset": 0
 }
}
```

**Result:**

| lead_name | assigned_user_name | status | lead_source | days_untouched | untouched_since | created_at |
|---|---|---|---|---|---|---|
| Gitanjali Jadhav | Prt Suhas Marathe | New | Event | 134 | 134 Days, 22 Hours, 27 Minutes | 2026-01-19 12:53:01 |
| Mahavir Rana | Prt Harkirat Singh Bedi | New | Partner | 134 | 134 Days, 22 Hours, 27 Minutes | 2026-03-16 14:40:40 |
| Hamzeh | (unassigned) | New | Web Site | 134 | 134 Days, 22 Hours, 27 Minutes | 2021-08-14 06:42:56 |
| Mr. Madhusudan Koyande | Prt Sanjay Pal | Assigned | Cold Calling | 119 | 119 Days, 5 Hours, 57 Minutes | 2026-03-05 12:08:21 |
| Mr. Mohammed S. Hashim Al Alawi | Prt Sanjay Pal | Assigned | Cold Calling | 119 | 119 Days, 5 Hours, 57 Minutes | 2026-03-05 12:22:09 |
| Visha Tandel | Sagar Pal | Assigned | Web Site | 114 | 114 Days, 10 Hours, 12 Minutes | 2026-03-28 09:11:14 |
| Swagata Kumar Panda | Sagar Pal | Assigned | Web Site | 114 | 114 Days, 10 Hours, 12 Minutes | 2026-04-16 06:53:16 |
| Charu Saigal | Prt Harkirat Singh Bedi | New | Partner | 112 | 112 Days, 5 Hours, 35 Minutes | 2026-04-16 06:27:43 |
| Chittaranjan Sahai | Prt Harkirat Singh Bedi | New | Partner | 112 | 112 Days, 5 Hours, 34 Minutes | 2026-04-14 12:40:57 |
| Abhishek Shridhar | Prt Harkirat Singh Bedi | New | Partner | 112 | 112 Days, 5 Hours, 34 Minutes | 2026-04-25 07:32:42 |
| Anil Kumar Duhan | Prt Harkirat Singh Bedi | New | Partner | 112 | 112 Days, 5 Hours, 33 Minutes | 2026-04-14 12:08:33 |
| Gaurav Sahni | Prt Harkirat Singh Bedi | Assigned | Web Site | 111 | 111 Days, 10 Hours, 2 Minutes | 2026-04-28 07:04:26 |

_… 88 more rows not shown._


> ⚠️ **Capped at 100 rows** (`RESULT_LIMIT`). There may be more — this is a prefix, ordered as the SQL says.


---

### M04 · How many leads are dead vs converted vs still in process — overall and by month?

**Verdict:** ✅ ran

| From the sheet | |
|---|---|
| Category | Lead Lifecycle |
| Modules / tables | `leads` |
| Key fields | `status (dom_wise_count), created_at` |
| Complexity | Medium |
| Existing query? | Q8 (partial) |

*Captured 2026-08-18 12:05:45 · 39.3s end to end*

**Clarification ladder**

| It asked | Options offered | Answer given | Picked by |
|---|---|---|---|
| Which period should I cover? | This year to date (2026) · Last 12 months · Last 6 months · All time | **This year to date (2026)** | hint |


**What it said it would do** (confirmed before running):

> Lead status breakdown for 2026 year to date: dead, converted and in-process counts, given both as one overall total row and as a month-by-month view.


**Explanation returned with the result:**

> One row per month of 2026 to date showing total leads created and how many are Dead, Converted and In Process, with the overall figures being the column totals across the rows.


#### Query 1 · 8 groups · 517 ms

**SQL (readable form — not what goes over the wire):**

```sql
SELECT DATE_FORMAT(leads.created_at, '%Y-%m') AS month, COUNT(leads.id) AS total_leads, SUM(CASE WHEN leads.status = 'Dead' THEN 1 ELSE 0 END) AS dead_leads, SUM(CASE WHEN leads.status = 'Converted' THEN 1 ELSE 0 END) AS converted_leads, SUM(CASE WHEN leads.status = 'In Process' THEN 1 ELSE 0 END) AS in_process_leads
FROM leads
WHERE leads.created_at >= '2026-01-01 00:00:00'
GROUP BY DATE_FORMAT(leads.created_at, '%Y-%m')
ORDER BY month ASC
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "DATE_FORMAT(leads.created_at, '%Y-%m') AS month, COUNT(leads.id) AS total_leads, SUM(CASE WHEN leads.status = 'Dead' THEN 1 ELSE 0 END) AS dead_leads, SUM(CASE WHEN leads.status = 'Converted' THEN 1 ELSE 0 END) AS converted_leads, SUM(CASE WHEN leads.status = 'In Process' THEN 1 ELSE 0 END) AS in_process_leads",
  "query": "leads.created_at >= '2026-01-01 00:00:00' GROUP BY DATE_FORMAT(leads.created_at, '%Y-%m')",
  "sort": "month",
  "order_by": "ASC",
  "limit": 100,
  "offset": 0
 }
}
```

**Result:**

| month | total_leads | dead_leads | converted_leads | in_process_leads |
|---|---|---|---|---|
| 2026-01 | 1225 | 992 | 181 | 43 |
| 2026-02 | 757 | 539 | 207 | 7 |
| 2026-03 | 529 | 323 | 185 | 7 |
| 2026-04 | 546 | 321 | 197 | 18 |
| 2026-05 | 408 | 195 | 186 | 16 |
| 2026-06 | 2624 | 2378 | 190 | 37 |
| 2026-07 | 2176 | 1742 | 177 | 136 |
| 2026-08 | 331 | 18 | 91 | 65 |


---

### M05 · What is the average time from lead creation to conversion, by product?

**Verdict:** ✅ ran

| From the sheet | |
|---|---|
| Category | Lead Lifecycle |
| Modules / tables | `leads` |
| Key fields | `created_at, updated_at, status, product_sub_category` |
| Complexity | Medium |
| Existing query? | No |

*Captured 2026-08-18 12:07:00 · 73.8s end to end*

**Clarification ladder**

| It asked | Options offered | Answer given | Picked by |
|---|---|---|---|
| Which period should I cover for the leads? | This month (Aug 2026) · This quarter (from 1 Jul 2026) · This year to date (from 1 Jan 2026) · Last 12 months · All time | **This year to date (from 1 Jan 2026)** | hint |
| Which field should I treat as "product"? | Product sub category (product_sub_category — filled on 147,332 leads) · Products (products_c — filled on 129,643 leads) · Product category (product_category_c — filled on 4,169 leads) | **Product sub category (product_sub_category — filled on 147,332 leads)** | first-option |
| How should I measure the elapsed time to conversion? | Calendar days between created_at and closed_date on converted leads · The stored conversation-days field on the lead (conversation_days_days_c) | **Calendar days between created_at and closed_date on converted leads** | first-option |


**What it said it would do** (confirmed before running):

> Converted leads created this year to date (1 Jan 2026 onwards), grouped by product sub category, showing how many converted and the average calendar days from created_at to closed_date.


**Explanation returned with the result:**

> For leads created since 1 Jan 2026 that reached Converted status, this shows each product sub category with how many converted and the average number of calendar days between creation and the closed date, fastest first.


#### Query 1 · 20 groups · 3496 ms

**SQL (readable form — not what goes over the wire):**

```sql
SELECT leads.product_sub_category, COUNT(leads.id) AS converted_leads, ROUND(AVG(DATEDIFF(leads.closed_date, leads.created_at)), 2) AS avg_days_to_convert
FROM leads
WHERE leads.status = 'Converted' AND leads.created_at >= '2026-01-01 00:00:00' AND leads.closed_date IS NOT NULL AND leads.product_sub_category IS NOT NULL
GROUP BY leads.product_sub_category
ORDER BY avg_days_to_convert ASC
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "leads.product_sub_category, COUNT(leads.id) AS converted_leads, ROUND(AVG(DATEDIFF(leads.closed_date, leads.created_at)), 2) AS avg_days_to_convert",
  "query": "leads.status = 'Converted' AND leads.created_at >= '2026-01-01 00:00:00' AND leads.closed_date IS NOT NULL AND leads.product_sub_category IS NOT NULL GROUP BY leads.product_sub_category",
  "sort": "avg_days_to_convert",
  "order_by": "ASC",
  "limit": 100,
  "offset": 0
 }
}
```

**Result:**

| product_sub_category | converted_leads | avg_days_to_convert |
|---|---|---|
| Sangam CRM QSR | 1 | 0.00 |
| Course | 1 | 0.00 |
| Sugam PRO | 1 | 0.00 |
| tallycloud | 980 | 0.19 |
| Samvad Tele Caller App | 12 | 2.83 |
| Partnership | 10 | 3.20 |
| Sangam CRM ITSM | 11 | 3.91 |
| Samvad Standard | 7 | 6.00 |
| sangam_crm | 86 | 6.00 |
| AI Voice Chat Analysis | 3 | 6.33 |
| Enjay Synapse | 14 | 6.50 |
| Saaransh | 39 | 9.95 |

_… 8 more rows not shown._


---

### M06 · Which leads have a followup date this week but haven't been touched in 7+ days?

**Verdict:** ✅ ran

| From the sheet | |
|---|---|
| Category | Lead Lifecycle |
| Modules / tables | `leads, users` |
| Key fields | `next_followup_date, updated_at, assigned_user_id` |
| Complexity | Simple |
| Existing query? | Q6 (variant) |

*Captured 2026-08-18 12:07:44 · 43.3s end to end*

**Clarification ladder**

| It asked | Options offered | Answer given | Picked by |
|---|---|---|---|
| How should I read "this week" for the followup date? | Calendar week Mon 17 Aug – Sun 23 Aug 2026 · Rest of this week: today 18 Aug – Sun 23 Aug · Next 7 days: 18 Aug – 25 Aug | **Rest of this week: today 18 Aug – Sun 23 Aug** | hint |


**What it said it would do** (confirmed before running):

> Open leads with a followup date between today 18 Aug and Sun 23 Aug 2026 that have gone 7 or more days without being touched, one row per lead, most-neglected first.


**Explanation returned with the result:**

> Lists every still-open lead whose next followup falls between 18 and 23 August 2026 and which has gone at least 7 days without being touched, most-neglected first, with its owner.


#### Query 1 · 4 records · 1957 ms

**SQL (readable form — not what goes over the wire):**

```sql
SELECT leads.name AS lead_name, leads.status AS lead_status, leads.lead_source AS lead_source, leads.next_followup_date AS next_followup_date, leads.next_followup_type AS next_followup_type, leads.untouched_since_days AS untouched_since_days, leads.untouched_since AS untouched_since, leads.assigned_user_id
FROM leads
WHERE leads.next_followup_date >= '2026-08-18 00:00:00' AND leads.next_followup_date <= '2026-08-23 23:59:59' AND leads.untouched_since_days >= 7 AND leads.status NOT IN ('Converted', 'Dead')
ORDER BY untouched_since_days DESC
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "leads.name AS lead_name, leads.status AS lead_status, leads.lead_source AS lead_source, leads.next_followup_date AS next_followup_date, leads.next_followup_type AS next_followup_type, leads.untouched_since_days AS untouched_since_days, leads.untouched_since AS untouched_since, leads.assigned_user_id",
  "query": "leads.next_followup_date >= '2026-08-18 00:00:00' AND leads.next_followup_date <= '2026-08-23 23:59:59' AND leads.untouched_since_days >= 7 AND leads.status NOT IN ('Converted', 'Dead')",
  "sort": "untouched_since_days",
  "order_by": "DESC",
  "limit": 100,
  "offset": 0
 }
}
```

**Result:**

| lead_name | lead_status | lead_source | next_followup_date | next_followup_type | untouched_since_days | untouched_since | assigned_user_name |
|---|---|---|---|---|---|---|---|
| Vivek Munot | In Process | Event | 2026-08-20 16:16:00 | Call | 19 | 19 Days, 12 Hours, 18 Minutes | Ashwathy Nair |
| Shree Kistam | In Process | Web Site | 2026-08-19 08:15:00 |  | 12 | 12 Days, 9 Hours, 14 Minutes | Taufik Patel |
| Siddhart Shankaran | In Process | Reference | 2026-08-20 11:19:00 | Demo | 12 | 12 Days, 5 Hours, 54 Minutes | Abhijeet Singh |
| Manish Kamdar | In Process | Call | 2026-08-21 04:30:00 |  | 12 | 12 Days, 11 Hours, 36 Minutes | Monika Shah |


---

### M07 · How many leads were recycled and then later converted?

**Verdict:** ✅ ran

| From the sheet | |
|---|---|
| Category | Lead Lifecycle |
| Modules / tables | `leads` |
| Key fields | `status='Recycled' history → 'Converted'` |
| Complexity | Hard |
| Existing query? | No — needs audit log |

*Captured 2026-08-18 12:08:59 · 73.4s end to end*

**Clarification ladder**

| It asked | Options offered | Answer given | Picked by |
|---|---|---|---|
| The lead table only stores each lead's current status (one value at a time — 'Recycled', 'Converted', 'Revived', etc.),… | _free text_ | **How many leads were recycled and then later converted? Use these fields: status='Recycled' history → 'Convert…** | freetext |
| There is no status-history stored on leads — only the current status — so a recycled-then-converted sequence can't be t… | Leads whose current status is 'Converted' (converted now, regardless of earlier recycling) · Leads whose current status is 'Revived' (came back after being recycled) · Leads whose current s… | **Leads whose current status is 'Converted' (converted now, regardless of earlier recycling)** | hint |
| Which period should I count over? | All time · This year to date (2026) · Last 12 months · This month | **This year to date (2026)** | hint |


**What it said it would do** (confirmed before running):

> Count of leads whose current status is 'Converted', created this year to date (2026-01-01 to now).


**Explanation returned with the result:**

> Total number of leads created since 1 January 2026 whose current status is 'Converted'.


#### Query 1 · 1 records · 678 ms

**SQL (readable form — not what goes over the wire):**

```sql
SELECT COUNT(leads.id) AS converted_leads
FROM leads
WHERE leads.status = 'Converted' AND leads.created_at >= '2026-01-01 00:00:00'
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "COUNT(leads.id) AS converted_leads",
  "query": "leads.status = 'Converted' AND leads.created_at >= '2026-01-01 00:00:00'",
  "limit": 100,
  "offset": 0
 }
}
```

**Result:**

| converted_leads |
|---|
| 1414 |


---

### M08 · Show me leads with no assigned user (unassigned leads count and age).

**Verdict:** ✅ ran

| From the sheet | |
|---|---|
| Category | Lead Lifecycle |
| Modules / tables | `leads` |
| Key fields | `assigned_user_id IS NULL, created_at` |
| Complexity | Simple |
| Existing query? | No |

*Captured 2026-08-18 12:09:36 · 36.9s end to end*

**Clarification ladder**

| It asked | Options offered | Answer given | Picked by |
|---|---|---|---|
| Which creation period should I cover for the unassigned leads? | This month (Aug 2026) · This year to date (2026) · Last 30 days · All time | **This year to date (2026)** | hint |


**What it said it would do** (confirmed before running):

> Leads created in 2026 year to date that have no assigned user, showing how many there are and their age in days (average and oldest).


**Explanation returned with the result:**

> Counts leads created since 1 January 2026 that have no assigned user, along with their average and maximum age in days.


#### Query 1 · 1 records · 450 ms

**SQL (readable form — not what goes over the wire):**

```sql
SELECT COUNT(leads.id) AS unassigned_leads, ROUND(AVG(leads.how_old_days), 2) AS avg_age_days, MAX(leads.how_old_days) AS oldest_age_days
FROM leads
WHERE leads.assigned_user_id IS NULL AND leads.created_at >= '2026-01-01 00:00:00'
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "COUNT(leads.id) AS unassigned_leads, ROUND(AVG(leads.how_old_days), 2) AS avg_age_days, MAX(leads.how_old_days) AS oldest_age_days",
  "query": "leads.assigned_user_id IS NULL AND leads.created_at >= '2026-01-01 00:00:00'",
  "limit": 100,
  "offset": 0
 }
}
```

**Result:**

| unassigned_leads | avg_age_days | oldest_age_days |
|---|---|---|
| 0 |  |  |


---

### M09 · Which lead source gives us the best conversion rate?

**Verdict:** ✅ ran

| From the sheet | |
|---|---|
| Category | Source & Channel |
| Modules / tables | `leads` |
| Key fields | `lead_source, status` |
| Complexity | Medium |
| Existing query? | Q8 |

*Captured 2026-08-18 12:10:09 · 31.4s end to end*

**Clarification ladder**

| It asked | Options offered | Answer given | Picked by |
|---|---|---|---|
| Which period should I measure conversion over? | This month (Aug 2026) · This quarter (Jul 2026 onwards) · This year to date (2026) · Last 12 months · All time | **This year to date (2026)** | hint |


**What it said it would do** (confirmed before running):

> Lead sources ranked by conversion rate for leads created in 2026 year to date, showing total leads, converted leads, and conversion % per source.


**Explanation returned with the result:**

> For leads created since 1 January 2026, this returns each lead source with its total leads, converted leads, and conversion percentage, ranked from best conversion rate to worst.


#### Query 1 · 29 groups · 714 ms

**SQL (readable form — not what goes over the wire):**

```sql
SELECT leads.lead_source, COUNT(leads.id) AS total_leads, SUM(CASE WHEN leads.status = 'Converted' THEN 1 ELSE 0 END) AS converted_leads, ROUND(SUM(CASE WHEN leads.status = 'Converted' THEN 1 ELSE 0 END) / 0.01 / COUNT(leads.id), 2) AS conversion_pct
FROM leads
WHERE leads.created_at >= '2026-01-01 00:00:00' AND leads.lead_source IS NOT NULL
GROUP BY leads.lead_source
ORDER BY conversion_pct DESC
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "leads.lead_source, COUNT(leads.id) AS total_leads, SUM(CASE WHEN leads.status = 'Converted' THEN 1 ELSE 0 END) AS converted_leads, ROUND(SUM(CASE WHEN leads.status = 'Converted' THEN 1 ELSE 0 END) / 0.01 / COUNT(leads.id), 2) AS conversion_pct",
  "query": "leads.created_at >= '2026-01-01 00:00:00' AND leads.lead_source IS NOT NULL GROUP BY leads.lead_source",
  "sort": "conversion_pct",
  "order_by": "DESC",
  "limit": 100,
  "offset": 0
 }
}
```

**Result:**

| lead_source | total_leads | converted_leads | conversion_pct |
|---|---|---|---|
| Cross Selling | 3 | 3 | 100.00 |
| Google Adwards | 1 | 1 | 100.00 |
| Partner | 1211 | 1009 | 83.32 |
| Free Sangam CRM | 3 | 2 | 66.67 |
| Walk_in | 6 | 4 | 66.67 |
| Razorpay | 23 | 12 | 52.17 |
| Campaign | 4 | 2 | 50.00 |
| Existing Customer | 38 | 18 | 47.37 |
| Call | 19 | 8 | 42.11 |
| WhatsAPP | 15 | 6 | 40.00 |
| Reference | 118 | 41 | 34.75 |
| Other | 19 | 4 | 21.05 |

_… 17 more rows not shown._


---

### M10 · Which lead source has the highest death rate — and why are we still spending on it?

**Verdict:** ✅ ran

| From the sheet | |
|---|---|
| Category | Source & Channel |
| Modules / tables | `leads` |
| Key fields | `lead_source, status='Dead'` |
| Complexity | Medium |
| Existing query? | Q8 |

*Captured 2026-08-18 12:10:50 · 40.2s end to end*

**Clarification ladder**

| It asked | Options offered | Answer given | Picked by |
|---|---|---|---|
| Which period should I measure death rate over? | This month · This quarter (Jul 1 onwards) · This year to date · Last 12 months · All time | **This year to date** | hint |


**What it said it would do** (confirmed before running):

> Leads created this year to date, grouped by lead source, showing total leads, dead leads, and dead % — sorted by dead % descending, so the highest death rate is the top row.


**Explanation returned with the result:**

> For leads created since 1 January 2026, this returns one row per lead source with the total number of leads, how many are marked Dead, and the dead percentage, highest death rate first.


#### Query 1 · 29 groups · 686 ms

**SQL (readable form — not what goes over the wire):**

```sql
SELECT leads.lead_source, COUNT(leads.id) AS total_leads, SUM(CASE WHEN leads.status = 'Dead' THEN 1 ELSE 0 END) AS dead_leads, ROUND(SUM(CASE WHEN leads.status = 'Dead' THEN 1 ELSE 0 END) / 0.01 / COUNT(leads.id), 2) AS dead_pct
FROM leads
WHERE leads.created_at >= '2026-01-01 00:00:00' AND leads.lead_source IS NOT NULL
GROUP BY leads.lead_source
ORDER BY dead_pct DESC
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "leads.lead_source, COUNT(leads.id) AS total_leads, SUM(CASE WHEN leads.status = 'Dead' THEN 1 ELSE 0 END) AS dead_leads, ROUND(SUM(CASE WHEN leads.status = 'Dead' THEN 1 ELSE 0 END) / 0.01 / COUNT(leads.id), 2) AS dead_pct",
  "query": "leads.created_at >= '2026-01-01 00:00:00' AND leads.lead_source IS NOT NULL GROUP BY leads.lead_source",
  "sort": "dead_pct",
  "order_by": "DESC",
  "limit": 100,
  "offset": 0
 }
}
```

**Result:**

| lead_source | total_leads | dead_leads | dead_pct |
|---|---|---|---|
| Email | 1 | 1 | 100.00 |
|  | 1638 | 1638 | 100.00 |
| Email_Campaign | 3 | 3 | 100.00 |
| Indiamart | 1 | 1 | 100.00 |
| Exhibition | 2 | 2 | 100.00 |
| Others | 2271 | 2264 | 99.69 |
| Facebook | 60 | 58 | 96.67 |
| Webinar | 50 | 44 | 88.00 |
| AI ChatBot | 40 | 34 | 85.00 |
| LinkedIn | 88 | 73 | 82.95 |
| Event | 1926 | 1441 | 74.82 |
| Cold Call | 13 | 9 | 69.23 |

_… 17 more rows not shown._


---

### M11 · Source-wise revenue contribution — which sources actually bring money, not just leads?

**Verdict:** ✅ ran

| From the sheet | |
|---|---|
| Category | Source & Channel |
| Modules / tables | `leads, opportunities (via opportunity_lead)` |
| Key fields | `lead_source, amount, sales_stage='Closed Won'` |
| Complexity | Hard |
| Existing query? | No |

*Captured 2026-08-18 12:11:35 · 44.3s end to end*

**Clarification ladder**

| It asked | Options offered | Answer given | Picked by |
|---|---|---|---|
| Which period should I use for the revenue? | This month (Aug 2026) · This quarter (Jul 2026 onwards) · This year to date (2026) · Last 12 months · All time | **This year to date (2026)** | hint |


**What it said it would do** (confirmed before running):

> Revenue contribution by lead source for 2026 year to date: one merged table, one row per source, showing lead volume alongside won opportunity count and won revenue, so high-volume-but-low-money sources are visible.


**Explanation returned with the result:**

> For records created in 2026 to date, this shows each lead source's lead volume beside its opportunity count, won count and won revenue, merged into one row per source so sources with many leads but little money stand out.


#### Query 1 — Leads by source · 29 groups · 466 ms

**SQL (readable form — not what goes over the wire):**

```sql
SELECT leads.lead_source AS lead_source, COUNT(leads.id) AS total_leads
FROM leads
WHERE leads.created_at >= '2026-01-01 00:00:00' AND leads.lead_source IS NOT NULL
GROUP BY leads.lead_source
ORDER BY total_leads DESC
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "leads.lead_source AS lead_source, COUNT(leads.id) AS total_leads",
  "query": "leads.created_at >= '2026-01-01 00:00:00' AND leads.lead_source IS NOT NULL GROUP BY leads.lead_source",
  "sort": "total_leads",
  "order_by": "DESC",
  "limit": 100,
  "offset": 0
 }
}
```

**Result:**

| lead_source | total_leads |
|---|---|
| Others | 2271 |
| Event | 1926 |
|  | 1638 |
| Partner | 1211 |
| Web Site | 925 |
| Reference | 118 |
| LinkedIn | 88 |
| Cold Calling | 71 |
| Facebook | 60 |
| Webinar | 50 |
| AI ChatBot | 40 |
| Existing Customer | 38 |

_… 17 more rows not shown._


#### Query 2 — Won opportunities and revenue by source · 24 groups · 1689 ms

**SQL (readable form — not what goes over the wire):**

```sql
SELECT opportunities.lead_source AS lead_source, COUNT(opportunities.id) AS total_opportunities, SUM(CASE WHEN opportunities.sales_stage = 'Closed Won' THEN 1 ELSE 0 END) AS won_opportunities, SUM(CASE WHEN opportunities.sales_stage = 'Closed Won' THEN opportunities.amount ELSE 0 END) AS won_revenue
FROM opportunities
WHERE opportunities.created_at >= '2026-01-01 00:00:00' AND opportunities.lead_source IS NOT NULL
GROUP BY opportunities.lead_source
ORDER BY won_revenue DESC
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "opportunities.lead_source AS lead_source, COUNT(opportunities.id) AS total_opportunities, SUM(CASE WHEN opportunities.sales_stage = 'Closed Won' THEN 1 ELSE 0 END) AS won_opportunities, SUM(CASE WHEN opportunities.sales_stage = 'Closed Won' THEN opportunities.amount ELSE 0 END) AS won_revenue",
  "query": "opportunities.created_at >= '2026-01-01 00:00:00' AND opportunities.lead_source IS NOT NULL GROUP BY opportunities.lead_source",
  "sort": "won_revenue",
  "order_by": "DESC",
  "limit": 100,
  "offset": 0
 }
}
```

**Result:**

| lead_source | total_opportunities | won_opportunities | won_revenue |
|---|---|---|---|
| Partner | 6079 | 4867 | 41473525.92 |
| Existing Customer | 863 | 664 | 30027356.07 |
| Web Site | 349 | 175 | 6431196.05 |
| Reference | 129 | 67 | 4500584.52 |
| Event | 95 | 25 | 1406525.00 |
| Cross Selling | 85 | 23 | 616100.00 |
| Email_Campaign | 11 | 10 | 461250.00 |
| Free Sangam CRM | 23 | 11 | 345500.00 |
| WhatsAPP | 12 | 3 | 209400.00 |
| Leadgen Agency | 11 | 8 | 207199.84 |
| Call | 10 | 2 | 200000.00 |
| Webinar | 7 | 2 | 184200.00 |

_… 12 more rows not shown._


#### Merged result — one row per `lead_source`

> A blank cell means *that side had no row for this key* — not a zero.

| lead_source | total_leads | total_opportunities | won_opportunities | won_revenue |
|---|---|---|---|---|
| Others | 2271 | 3 | 1 | 1080.00 |
| Event | 1926 | 95 | 25 | 1406525.00 |
|  | 1638 |  |  |  |
| Partner | 1211 | 6079 | 4867 | 41473525.92 |
| Web Site | 925 | 349 | 175 | 6431196.05 |
| Reference | 118 | 129 | 67 | 4500584.52 |
| LinkedIn | 88 | 10 | 0 | 0.00 |
| Cold Calling | 71 | 10 | 2 | 172875.00 |
| Facebook | 60 |  |  |  |
| Webinar | 50 | 7 | 2 | 184200.00 |
| AI ChatBot | 40 | 5 | 3 | 162500.00 |
| Existing Customer | 38 | 863 | 664 | 30027356.07 |

_… 19 more rows not shown._


---

### M12 · How do partner-referred leads perform compared to direct leads?

**Verdict:** ✅ ran

| From the sheet | |
|---|---|
| Category | Source & Channel |
| Modules / tables | `leads, leads_cstm` |
| Key fields | `lead_source='Partner', partner_code_c, status` |
| Complexity | Medium |
| Existing query? | No |

*Captured 2026-08-18 12:12:58 · 81.9s end to end*

**Clarification ladder**

| It asked | Options offered | Answer given | Picked by |
|---|---|---|---|
| Which period should I compare over? | Last 30 days · This quarter (from 2026-07-01) · This year to date (from 2026-01-01) · All time | **This year to date (from 2026-01-01)** | hint |
| How should I identify a partner-referred lead? | lead_source = 'Partner' · partner_code_c is filled in on the lead · customer_type is one of the partner values (Partner, Registered Sales Partner, Active Referral Partner, etc.) | **lead_source = 'Partner'** | first-option |
| What should count as a "direct" lead for the comparison? | Every lead whose source is not 'Partner' · Only leads with no lead_source recorded · Only leads sourced 'Existing Customer' · I'll name the exact sources | **Every lead whose source is not 'Partner'** | first-option |


**What it said it would do** (confirmed before running):

> Leads created this year to date (2026-01-01 onward), split into two groups — Partner-referred (lead_source = 'Partner') and Direct (every other source, including leads with no source) — comparing volume, conversion, dead rate and expected value.


**Explanation returned with the result:**

> Compares Partner-sourced leads against all other leads created since 1 January 2026 on volume, conversions, dead leads, their percentages, and expected value.


#### Query 1 · 2 groups · 810 ms

**SQL (readable form — not what goes over the wire):**

```sql
SELECT CASE WHEN leads.lead_source = 'Partner' THEN 'Partner-referred' ELSE 'Direct' END AS lead_group, COUNT(leads.id) AS total_leads, SUM(CASE WHEN leads.status = 'Converted' THEN 1 ELSE 0 END) AS converted_leads, ROUND(SUM(CASE WHEN leads.status = 'Converted' THEN 1 ELSE 0 END) / 0.01 / COUNT(leads.id), 2) AS conversion_pct, SUM(CASE WHEN leads.status = 'Dead' THEN 1 ELSE 0 END) AS dead_leads, ROUND(SUM(CASE WHEN leads.status = 'Dead' THEN 1 ELSE 0 END) / 0.01 / COUNT(leads.id), 2) AS dead_pct, SUM(leads_cstm.expected_amount_c) AS total_expected_amount, ROUND(AVG(leads_cstm.expected_amount_c), 2) AS avg_expected_amount
FROM leads
WHERE leads.created_at >= '2026-01-01 00:00:00'
GROUP BY CASE WHEN leads.lead_source = 'Partner' THEN 'Partner-referred' ELSE 'Direct' END
ORDER BY total_leads DESC
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "CASE WHEN leads.lead_source = 'Partner' THEN 'Partner-referred' ELSE 'Direct' END AS lead_group, COUNT(leads.id) AS total_leads, SUM(CASE WHEN leads.status = 'Converted' THEN 1 ELSE 0 END) AS converted_leads, ROUND(SUM(CASE WHEN leads.status = 'Converted' THEN 1 ELSE 0 END) / 0.01 / COUNT(leads.id), 2) AS conversion_pct, SUM(CASE WHEN leads.status = 'Dead' THEN 1 ELSE 0 END) AS dead_leads, ROUND(SUM(CASE WHEN leads.status = 'Dead' THEN 1 ELSE 0 END) / 0.01 / COUNT(leads.id), 2) AS dead_pct, SUM(leads_cstm.expected_amount_c) AS total_expected_amount, ROUND(AVG(leads_cstm.expected_amount_c), 2) AS avg_expected_amount",
  "query": "leads.created_at >= '2026-01-01 00:00:00' GROUP BY CASE WHEN leads.lead_source = 'Partner' THEN 'Partner-referred' ELSE 'Direct' END",
  "sort": "total_leads",
  "order_by": "DESC",
  "limit": 100,
  "offset": 0
 }
}
```

**Result:**

| lead_group | total_leads | converted_leads | conversion_pct | dead_leads | dead_pct | total_expected_amount | avg_expected_amount |
|---|---|---|---|---|---|---|---|
| Direct | 7387 | 406 | 5.50 | 6377 | 86.33 | 0.00 | 0.00 |
| Partner-referred | 1211 | 1010 | 83.40 | 132 | 10.90 | 0.00 | 0.00 |


---

### M13 · Campaign-wise lead and opportunity count — which campaigns actually worked?

**Verdict:** ✅ ran

| From the sheet | |
|---|---|
| Category | Source & Channel |
| Modules / tables | `leads, campaigns (via campaign_lead)` |
| Key fields | `campaign_id, status, amount` |
| Complexity | Hard |
| Existing query? | No |

*Captured 2026-08-18 12:14:14 · 74.7s end to end*

**Clarification ladder**

| It asked | Options offered | Answer given | Picked by |
|---|---|---|---|
| Which period should I count leads and opportunities for? | This month (Aug 2026) · This quarter (Jul 2026 onward) · This year to date (2026) · Last 12 months · All time | **This year to date (2026)** | hint |
| "Campaign" can mean two different things here — which one do you want? | Linked Campaign records (leads are linked to campaigns via the campaign pivot) — but the verified schema has no campaign link on opportunities, so this would give lead counts only · The lea… | **The lead_source value (e.g. 'Campaign', 'Email_Campaign', 'Google Adwards', 'Facebook') — this exists on both…** | hint |


**What it said it would do** (confirmed before running):

> Lead_source-wise performance for 2026 year to date: lead counts (with converted and dead) from leads, and opportunity counts (with closed-won and won amount) from opportunities, merged into one table with one row per lead_source.


**Explanation returned with the result:**

> For each lead source in 2026 year to date, the total, converted and dead lead counts alongside the opportunity count, closed-won count and won amount, merged into one row per source.


#### Query 1 — Leads by source · 29 groups · 1145 ms

**SQL (readable form — not what goes over the wire):**

```sql
SELECT leads.lead_source AS lead_source, COUNT(leads.id) AS total_leads, SUM(CASE WHEN leads.status = 'Converted' THEN 1 ELSE 0 END) AS converted_leads, SUM(CASE WHEN leads.status = 'Dead' THEN 1 ELSE 0 END) AS dead_leads
FROM leads
WHERE leads.created_at >= '2026-01-01 00:00:00' AND leads.lead_source IS NOT NULL
GROUP BY leads.lead_source
ORDER BY total_leads DESC
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "leads.lead_source AS lead_source, COUNT(leads.id) AS total_leads, SUM(CASE WHEN leads.status = 'Converted' THEN 1 ELSE 0 END) AS converted_leads, SUM(CASE WHEN leads.status = 'Dead' THEN 1 ELSE 0 END) AS dead_leads",
  "query": "leads.created_at >= '2026-01-01 00:00:00' AND leads.lead_source IS NOT NULL GROUP BY leads.lead_source",
  "sort": "total_leads",
  "order_by": "DESC",
  "limit": 100,
  "offset": 0
 }
}
```

**Result:**

| lead_source | total_leads | converted_leads | dead_leads |
|---|---|---|---|
| Others | 2271 | 2 | 2264 |
| Event | 1926 | 83 | 1441 |
|  | 1638 | 0 | 1638 |
| Partner | 1211 | 1010 | 132 |
| Web Site | 926 | 187 | 628 |
| Reference | 118 | 41 | 55 |
| LinkedIn | 88 | 9 | 73 |
| Cold Calling | 71 | 4 | 47 |
| Facebook | 60 | 1 | 58 |
| Webinar | 50 | 4 | 44 |
| AI ChatBot | 40 | 6 | 34 |
| Existing Customer | 38 | 18 | 10 |

_… 17 more rows not shown._


#### Query 2 — Opportunities by source · 24 groups · 2289 ms

**SQL (readable form — not what goes over the wire):**

```sql
SELECT opportunities.lead_source AS lead_source, COUNT(opportunities.id) AS total_opportunities, SUM(CASE WHEN opportunities.sales_stage = 'Closed Won' THEN 1 ELSE 0 END) AS won_opportunities, SUM(CASE WHEN opportunities.sales_stage = 'Closed Won' THEN opportunities.amount ELSE 0 END) AS won_amount
FROM opportunities
WHERE opportunities.created_at >= '2026-01-01 00:00:00' AND opportunities.lead_source IS NOT NULL
GROUP BY opportunities.lead_source
ORDER BY total_opportunities DESC
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "opportunities.lead_source AS lead_source, COUNT(opportunities.id) AS total_opportunities, SUM(CASE WHEN opportunities.sales_stage = 'Closed Won' THEN 1 ELSE 0 END) AS won_opportunities, SUM(CASE WHEN opportunities.sales_stage = 'Closed Won' THEN opportunities.amount ELSE 0 END) AS won_amount",
  "query": "opportunities.created_at >= '2026-01-01 00:00:00' AND opportunities.lead_source IS NOT NULL GROUP BY opportunities.lead_source",
  "sort": "total_opportunities",
  "order_by": "DESC",
  "limit": 100,
  "offset": 0
 }
}
```

**Result:**

| lead_source | total_opportunities | won_opportunities | won_amount |
|---|---|---|---|
| Partner | 6079 | 4868 | 41476025.92 |
| Existing Customer | 863 | 664 | 30027356.07 |
| Web Site | 349 | 175 | 6431196.05 |
| Reference | 129 | 67 | 4500584.52 |
| Event | 95 | 25 | 1406525.00 |
| Cross Selling | 85 | 23 | 616100.00 |
| Free Sangam CRM | 23 | 11 | 345500.00 |
| WhatsAPP | 12 | 3 | 209400.00 |
| Other | 12 | 1 | 80000.00 |
| Razorpay | 12 | 6 | 180000.00 |
| Leadgen Agency | 11 | 8 | 207199.84 |
| Email_Campaign | 11 | 10 | 461250.00 |

_… 12 more rows not shown._


#### Merged result — one row per `lead_source`

> A blank cell means *that side had no row for this key* — not a zero.

| lead_source | total_leads | converted_leads | dead_leads | total_opportunities | won_opportunities | won_amount |
|---|---|---|---|---|---|---|
| Others | 2271 | 2 | 2264 | 3 | 1 | 1080.00 |
| Event | 1926 | 83 | 1441 | 95 | 25 | 1406525.00 |
|  | 1638 | 0 | 1638 |  |  |  |
| Partner | 1211 | 1010 | 132 | 6079 | 4868 | 41476025.92 |
| Web Site | 926 | 187 | 628 | 349 | 175 | 6431196.05 |
| Reference | 118 | 41 | 55 | 129 | 67 | 4500584.52 |
| LinkedIn | 88 | 9 | 73 | 10 | 0 | 0.00 |
| Cold Calling | 71 | 4 | 47 | 10 | 2 | 172875.00 |
| Facebook | 60 | 1 | 58 |  |  |  |
| Webinar | 50 | 4 | 44 | 7 | 2 | 184200.00 |
| AI ChatBot | 40 | 6 | 34 | 5 | 3 | 162500.00 |
| Existing Customer | 38 | 18 | 10 | 863 | 664 | 30027356.07 |

_… 19 more rows not shown._


---

### M14 · What percentage of website leads convert vs cold calling leads — trend over 6 months?

**Verdict:** ✅ ran

| From the sheet | |
|---|---|
| Category | Source & Channel |
| Modules / tables | `leads` |
| Key fields | `lead_source IN ('Website','Cold Calling'), status, created_at` |
| Complexity | Medium |
| Existing query? | No |

*Captured 2026-08-18 12:15:29 · 74.1s end to end*

**Clarification ladder**

| It asked | Options offered | Answer given | Picked by |
|---|---|---|---|
| My verified list of `lead_source` values is cut off partway through the alphabet, so I can see 'Cold Calling' but canno… | _free text_ | **What percentage of website leads convert vs cold calling leads — trend over 6 months? Use these fields: lead_…** | freetext |


**What it said it would do** (confirmed before running):

> Month-by-month conversion rate for Website vs Cold Calling leads over the last 6 months (Mar 2026 – Aug 2026 to date): one row per month per source, with total leads, converted leads, and conversion %.


**Explanation returned with the result:**

> Monthly totals, converted counts and conversion % per lead source for leads created since 1 Mar 2026 — 'Website' is not a valid backend key for lead_source, so every source (including Cold Calling) is shown so you can pick the label your website enquiries actually use and I will then re-run it filtered to just those two.


#### Query 1 · 94 groups · 437 ms

**SQL (readable form — not what goes over the wire):**

```sql
SELECT DATE_FORMAT(leads.created_at, '%Y-%m') AS lead_month, leads.lead_source AS lead_source, COUNT(leads.id) AS total_leads, SUM(CASE WHEN leads.status = 'Converted' THEN 1 ELSE 0 END) AS converted_leads, ROUND(SUM(CASE WHEN leads.status = 'Converted' THEN 1 ELSE 0 END) / 0.01 / COUNT(leads.id), 2) AS conversion_pct
FROM leads
WHERE leads.created_at >= '2026-03-01 00:00:00' AND leads.lead_source IS NOT NULL
GROUP BY lead_month, leads.lead_source
ORDER BY lead_month ASC
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "DATE_FORMAT(leads.created_at, '%Y-%m') AS lead_month, leads.lead_source AS lead_source, COUNT(leads.id) AS total_leads, SUM(CASE WHEN leads.status = 'Converted' THEN 1 ELSE 0 END) AS converted_leads, ROUND(SUM(CASE WHEN leads.status = 'Converted' THEN 1 ELSE 0 END) / 0.01 / COUNT(leads.id), 2) AS conversion_pct",
  "query": "leads.created_at >= '2026-03-01 00:00:00' AND leads.lead_source IS NOT NULL GROUP BY DATE_FORMAT(leads.created_at, '%Y-%m'), leads.lead_source",
  "sort": "lead_month",
  "order_by": "ASC",
  "limit": 100,
  "offset": 0
 }
}
```

**Result:**

| lead_month | lead_source | total_leads | converted_leads | conversion_pct |
|---|---|---|---|---|
| 2026-03 | AI ChatBot | 1 | 0 | 0.00 |
| 2026-03 | Cold Calling | 6 | 2 | 33.33 |
| 2026-03 | Cross Selling | 2 | 2 | 100.00 |
| 2026-03 | Event | 159 | 1 | 0.63 |
| 2026-03 | Existing Customer | 3 | 3 | 100.00 |
| 2026-03 | Indiamart | 1 | 0 | 0.00 |
| 2026-03 | LinkedIn | 7 | 2 | 28.57 |
| 2026-03 | Other | 3 | 1 | 33.33 |
| 2026-03 | Partner | 162 | 134 | 82.72 |
| 2026-03 | Razorpay | 7 | 0 | 0.00 |
| 2026-03 | Reference | 23 | 9 | 39.13 |
| 2026-03 | Web Site | 140 | 27 | 19.29 |

_… 82 more rows not shown._


**Warnings:**

- group_by uses select alias(es) lead_month; the endpoint's pagination count query cannot see them.


_The verifier rejected the first attempt; the model repaired it 1× before this ran._


---

### M15 · Event-wise leads generated and how many converted to opportunities?

**Verdict:** ✅ ran

| From the sheet | |
|---|---|
| Category | Event ROI |
| Modules / tables | `leads, leads_cstm, opportunities (via opportunity_lead)` |
| Key fields | `event_name_c, status, sales_stage` |
| Complexity | Hard |
| Existing query? | S1 |

*Captured 2026-08-18 12:16:40 · 70.3s end to end*

**Clarification ladder**

| It asked | Options offered | Answer given | Picked by |
|---|---|---|---|
| Which period should I cover for the leads? | This month (Aug 2026) · This quarter (Jul 2026 onward) · This year to date (2026) · Last 12 months · All time | **This year to date (2026)** | hint |
| What should "event-wise" group by? | Lead source — one row per source, so 'Event' and 'Exhibition' appear alongside all other sources · Sub-source (individual event/campaign names), for leads whose source is Event or Exhibitio… | **Lead source — one row per source, so 'Event' and 'Exhibition' appear alongside all other sources** | first-option |


**What it said it would do** (confirmed before running):

> Leads created in 2026 year to date, grouped by lead source — one row per source showing total leads, leads flagged converted, and how many of those leads actually have a linked opportunity, merged into a single table by source.


**Explanation returned with the result:**

> For leads created since 1 January 2026, this returns one row per lead source with the total number of leads, how many are flagged converted, and how many have at least one linked opportunity.


#### Query 1 · 30 groups · 1201 ms

**SQL (readable form — not what goes over the wire):**

```sql
SELECT leads.lead_source, COUNT(DISTINCT leads.id) AS total_leads, COUNT(DISTINCT CASE WHEN leads.converted = 1 THEN leads.id END) AS converted_leads, COUNT(DISTINCT opportunity_lead.lead_id) AS leads_with_opportunity
FROM leads
LEFT JOIN opportunity_lead ON opportunity_lead.lead_id = leads.id AND opportunity_lead.deleted_at IS NULL
WHERE leads.created_at >= '2026-01-01 00:00:00'
GROUP BY leads.lead_source
ORDER BY total_leads DESC
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "leads.lead_source, COUNT(DISTINCT leads.id) AS total_leads, COUNT(DISTINCT CASE WHEN leads.converted = 1 THEN leads.id END) AS converted_leads, COUNT(DISTINCT opportunity_lead.lead_id) AS leads_with_opportunity FROM leads LEFT JOIN opportunity_lead ON opportunity_lead.lead_id = leads.id AND opportunity_lead.deleted_at IS NULL",
  "query": "leads.created_at >= '2026-01-01 00:00:00' GROUP BY leads.lead_source",
  "sort": "total_leads",
  "order_by": "DESC",
  "limit": 100,
  "offset": 0
 }
}
```

**Result:**

| lead_source | total_leads | converted_leads | leads_with_opportunity |
|---|---|---|---|
| Others | 2271 | 2 | 2 |
| Event | 1926 | 83 | 81 |
|  | 1638 | 0 | 0 |
| Partner | 1211 | 1010 | 992 |
| Web Site | 926 | 189 | 179 |
| Reference | 118 | 41 | 40 |
| LinkedIn | 88 | 9 | 8 |
| Cold Calling | 71 | 4 | 3 |
| Facebook | 60 | 1 | 0 |
| Webinar | 50 | 4 | 4 |
| AI ChatBot | 40 | 6 | 5 |
| Existing Customer | 38 | 18 | 17 |

_… 18 more rows not shown._


---

### M16 · Event attendees city-wise — where are our event audiences coming from?

**Verdict:** ⚠️ capped — hit the 100-row cap — a prefix, not the whole set

| From the sheet | |
|---|---|
| Category | Event ROI |
| Modules / tables | `event_members, event_members_cstm, event_management` |
| Key fields | `event_management_id, city_c` |
| Complexity | Medium |
| Existing query? | S2 |

*Captured 2026-08-18 12:17:40 · 58.7s end to end*

**Clarification ladder**

| It asked | Options offered | Answer given | Picked by |
|---|---|---|---|
| Who should count as an "attendee" for the city breakdown? | Everyone registered as an event member (city is filled on ~64,700 of them) · Only members marked attended (attendance_status = 'attended' — only ~3,255 records carry this) · Only members wh… | **Everyone registered as an event member (city is filled on ~64,700 of them)** | first-option |
| Which period should the city breakdown cover? | All time · This year to date (2026) · Last 12 months · Last 6 months | **This year to date (2026)** | hint |


**What it said it would do** (confirmed before running):

> Event members created in 2026 year to date, grouped by city, showing the number of event members per city, highest first.


**Explanation returned with the result:**

> Counts event members created since 1 January 2026 for each city recorded on the member record, listing the busiest cities first.


#### Query 1 · 100 groups · 2190 ms

**SQL (readable form — not what goes over the wire):**

```sql
SELECT event_members_cstm.city_c AS city, COUNT(event_members.id) AS total_members
FROM event_members
WHERE event_members.created_at >= '2026-01-01 00:00:00' AND event_members_cstm.city_c IS NOT NULL AND event_members_cstm.city_c != ''
GROUP BY event_members_cstm.city_c
ORDER BY total_members DESC
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "event_members_cstm.city_c AS city, COUNT(event_members.id) AS total_members",
  "query": "event_members.created_at >= '2026-01-01 00:00:00' AND event_members_cstm.city_c IS NOT NULL AND event_members_cstm.city_c != '' GROUP BY event_members_cstm.city_c",
  "sort": "total_members",
  "order_by": "DESC",
  "limit": 100,
  "offset": 0
 }
}
```

**Result:**

| city | total_members |
|---|---|
| Mumbai (Maharashtra) | 539 |
| Chennai | 237 |
| MUMBAI | 211 |
| Kolkata | 85 |
| Udaipur | 79 |
| Bengaluru (Karnataka) | 51 |
| Surat | 49 |
| AHMEDABAD | 41 |
| Pune | 36 |
| Navi Mumbai (Maharashtra) | 34 |
| BARODA | 34 |
| Hyderabad (Telangana) | 28 |

_… 88 more rows not shown._


> ⚠️ **Capped at 100 rows** (`RESULT_LIMIT`). There may be more — this is a prefix, ordered as the SQL says.


---

### M17 · Which event gave the highest revenue return (event → lead → opp won → amount)?

**Verdict:** ❌ failed — The CRM could not execute that query. The generated SQL was rejected by the database. (logged as 064840)

| From the sheet | |
|---|---|
| Category | Event ROI |
| Modules / tables | `leads_cstm, leads, opportunities (via opportunity_lead)` |
| Key fields | `event_name_c, amount, sales_stage='Closed Won'` |
| Complexity | Hard |
| Existing query? | No |

*Captured 2026-08-18 12:18:40 · 59.1s end to end*

**Clarification ladder**

| It asked | Options offered | Answer given | Picked by |
|---|---|---|---|
| Which period should the won opportunities be counted in? | This year to date (2026) · Last 12 months · Last 3 years · All time | **This year to date (2026)** | hint |


**What it said it would do** (confirmed before running):

> Won revenue traced back along event → lead → opportunity: won opportunities closed in 2026 year to date, joined to their leads and from there to the event members those leads came from, totalled per event.


**Explanation returned with the result:**

> For opportunities marked Closed Won with a closed date in 2026 year to date, this traces each one back through its lead to the event member record it came from and totals the won amount and number of won opportunities per event, highest revenue first.


#### Query 1

**SQL (readable form — not what goes over the wire):**

```sql
SELECT event_members.event_management_id AS event_id, SUM(opportunities.amount) AS won_amount, COUNT(opportunities.id) AS won_opportunities
FROM opportunities
JOIN opportunity_lead ON opportunity_lead.opportunity_id = opportunities.id AND opportunity_lead.deleted_at IS NULL JOIN leads ON leads.id = opportunity_lead.lead_id AND leads.deleted_at IS NULL JOIN lead_eventmember ON lead_eventmember.lead_id = leads.id AND lead_eventmember.deleted_at IS NULL JOIN event_members ON event_members.id = lead_eventmember.eventmember_id AND event_members.deleted_at IS NULL
WHERE opportunities.sales_stage = 'Closed Won' AND opportunities.closed_date >= '2026-01-01 00:00:00' AND opportunities.closed_date < '2026-08-19 00:00:00'
GROUP BY event_members.event_management_id
ORDER BY won_amount DESC
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "event_members.event_management_id AS event_id, SUM(opportunities.amount) AS won_amount, COUNT(opportunities.id) AS won_opportunities FROM opportunities JOIN opportunity_lead ON opportunity_lead.opportunity_id = opportunities.id AND opportunity_lead.deleted_at IS NULL JOIN leads ON leads.id = opportunity_lead.lead_id AND leads.deleted_at IS NULL JOIN lead_eventmember ON lead_eventmember.lead_id = leads.id AND lead_eventmember.deleted_at IS NULL JOIN event_members ON event_members.id = lead_eventmember.eventmember_id AND event_members.deleted_at IS NULL",
  "query": "opportunities.sales_stage = 'Closed Won' AND opportunities.closed_date >= '2026-01-01 00:00:00' AND opportunities.closed_date < '2026-08-19 00:00:00' GROUP BY event_members.event_management_id",
  "sort": "won_amount",
  "order_by": "DESC",
  "limit": 100,
  "offset": 0
 }
}
```

**Result — FAILED.** The CRM could not execute that query. The generated SQL was rejected by the database. (logged as 064840)


> **What the CRM actually said** (ref `064840`, HTTP 500):
>
> ```
> {"status":null,"message":"SQLSTATE[42S22]: Column not found: 1054 Unknown column 'event_members.event_management_id' in 'group statement' (Connection: tenant, SQL: select count(*) as aggregate from `opportunities` inner join opportunity_lead ON opportunity_lead.opportunity_id = opportunities.id AND opportunity_lead.deleted_at IS NULL inner join leads ON leads.id = opportunity_lead.lead_id AND leads.deleted_at IS NULL inner join lead_eventmember ON lead_eventmember.lead_id = leads.id AND lead_eventmember.deleted_at IS NULL inner join event_members ON event_members.id = lead_eventmember.eventmember_id AND event_members.deleted_at IS NULL where `opportunities`.`deleted_at` is null and opportunities.sales_stage = 'Closed Won' AND opportunities.closed_date >= '2026-01-01 00:00:00' AND opportuni
> ```


---

### M18 · How many event attendees became leads within 30 days of the event?

**Verdict:** ✅ ran

| From the sheet | |
|---|---|
| Category | Event ROI |
| Modules / tables | `event_members, leads, leads_cstm` |
| Key fields | `event_name_c, created_at, event date` |
| Complexity | Hard |
| Existing query? | No |

*Captured 2026-08-18 12:20:24 · 102.9s end to end*

**Clarification ladder**

| It asked | Options offered | Answer given | Picked by |
|---|---|---|---|
| Who should count as an "event attendee" for this? | Only members marked attended (attendance_status = 'attended') · Anyone registered for an event (registration_status = 'registered') · Every event member record, regardless of attendance · M… | **Only members marked attended (attendance_status = 'attended')** | first-option |
| I can link attended event members to their leads through the lead_eventmember pivot, but my verified schema covers only… | _free text_ | **How many event attendees became leads within 30 days of the event? Use these fields: event_name_c, created_at…** | freetext |
| My verified schema has no event-date field anywhere — event_name_c is a plain text name on leads_cstm (and it is stale:… | The event member record's created_at (registration date) · The event member's last_status_updated (when attendance was marked) · A fixed event window you give me, e.g. events held 2026-06-0… | **Skip the 30-day rule — just count attended members that have a linked lead at all** | hint |


**What it said it would do** (confirmed before running):

> A single count of event members marked attended (attendance_status = 'attended') that have at least one linked lead through the lead_eventmember pivot, all time.


**Explanation returned with the result:**

> Counts event member records marked attended that have at least one linked lead through the lead_eventmember pivot, across all time.


#### Query 1 · 1 records · 7562 ms

**SQL (readable form — not what goes over the wire):**

```sql
SELECT COUNT(event_members.id) AS attended_members_with_lead
FROM event_members
JOIN lead_eventmember ON lead_eventmember.eventmember_id = event_members.id AND lead_eventmember.deleted_at IS NULL JOIN leads ON leads.id = lead_eventmember.lead_id AND leads.deleted_at IS NULL
WHERE event_members.attendance_status = 'attended'
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "COUNT(event_members.id) AS attended_members_with_lead FROM event_members JOIN lead_eventmember ON lead_eventmember.eventmember_id = event_members.id AND lead_eventmember.deleted_at IS NULL JOIN leads ON leads.id = lead_eventmember.lead_id AND leads.deleted_at IS NULL",
  "query": "event_members.attendance_status = 'attended'",
  "limit": 100,
  "offset": 0
 }
}
```

**Result:**

| attended_members_with_lead |
|---|
| 39 |


---

### M19 · What is the current open pipeline value — total and by sales stage?

**Verdict:** ✅ ran

| From the sheet | |
|---|---|
| Category | Pipeline |
| Modules / tables | `opportunities` |
| Key fields | `sales_stage NOT IN (Won/Lost/Discontinued), amount` |
| Complexity | Medium |
| Existing query? | Q11 (partial) |

*Captured 2026-08-18 12:21:02 · 36.9s end to end*

**Clarification ladder**

| It asked | Options offered | Answer given | Picked by |
|---|---|---|---|
| Which stages should count as "open" pipeline? | Everything except Closed Won, Closed Lost, Won_Discontinued and Closed Trial (On Hold included) · Same as above but exclude On Hold as well · All stages except Closed Won and Closed Lost | **Everything except Closed Won, Closed Lost, Won_Discontinued and Closed Trial (On Hold included)** | first-option |


**What it said it would do** (confirmed before running):

> Open pipeline on opportunities: total value and record count broken down by sales stage, where open = every stage except Closed Won, Closed Lost, Won_Discontinued and Closed Trial (On Hold counted as open). No date restriction — all currently open opportunities.


**Explanation returned with the result:**

> Returns one row per open sales stage with the number of open opportunities and their total amount, sorted by value descending, so the stage rows sum to the overall open pipeline.


#### Query 1 · 5 groups · 2374 ms

**SQL (readable form — not what goes over the wire):**

```sql
SELECT opportunities.sales_stage, COUNT(opportunities.id) AS open_opportunities, SUM(opportunities.amount) AS open_pipeline_value
FROM opportunities
WHERE opportunities.sales_stage NOT IN ('Closed Won', 'Closed Lost', 'Won_Discontinued', 'Closed Trial') AND opportunities.sales_stage IS NOT NULL
GROUP BY opportunities.sales_stage
ORDER BY open_pipeline_value DESC
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "opportunities.sales_stage, COUNT(opportunities.id) AS open_opportunities, SUM(opportunities.amount) AS open_pipeline_value",
  "query": "opportunities.sales_stage NOT IN ('Closed Won', 'Closed Lost', 'Won_Discontinued', 'Closed Trial') AND opportunities.sales_stage IS NOT NULL GROUP BY opportunities.sales_stage",
  "sort": "open_pipeline_value",
  "order_by": "DESC",
  "limit": 100,
  "offset": 0
 }
}
```

**Result:**

| sales_stage | open_opportunities | open_pipeline_value |
|---|---|---|
| Qualification Done | 249 | 19651768.39 |
| Proposal_Price Quote | 197 | 11387770.66 |
| Demo | 203 | 5107825.99 |
| Negotiation/Review | 61 | 4607825.01 |
| On Hold | 32 | 3578541.30 |


---

### M20 · New vs Renewal opportunity count and revenue?

**Verdict:** ✅ ran

| From the sheet | |
|---|---|
| Category | Pipeline |
| Modules / tables | `opportunities` |
| Key fields | `opportunity_type, amount` |
| Complexity | Simple |
| Existing query? | S3 |

*Captured 2026-08-18 12:21:47 · 44.3s end to end*

**Clarification ladder**

| It asked | Options offered | Answer given | Picked by |
|---|---|---|---|
| Which period should I use for the New vs Renewal comparison? | This month (Aug 2026) · This quarter (Jul 2026 to now) · This year to date (2026) · All time | **This year to date (2026)** | hint |


**What it said it would do** (confirmed before running):

> New vs Renewal opportunities created in 2026 year to date, with total count and value plus the Closed Won count and value for each type, so you can see both pipeline and realised revenue.


**Explanation returned with the result:**

> Returns one row each for New and Renewal opportunities created since 1 January 2026, showing how many there are and their total value alongside the Closed Won count and won value.


#### Query 1 · 2 groups · 1600 ms

**SQL (readable form — not what goes over the wire):**

```sql
SELECT opportunities.opportunity_type, COUNT(opportunities.id) AS total_opportunities, SUM(opportunities.amount) AS total_value, SUM(CASE WHEN opportunities.sales_stage = 'Closed Won' THEN 1 ELSE 0 END) AS won_opportunities, SUM(CASE WHEN opportunities.sales_stage = 'Closed Won' THEN opportunities.amount ELSE 0 END) AS won_value
FROM opportunities
WHERE opportunities.created_at >= '2026-01-01 00:00:00' AND opportunities.opportunity_type IN ('New', 'Renewal')
GROUP BY opportunities.opportunity_type
ORDER BY total_value DESC
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "opportunities.opportunity_type, COUNT(opportunities.id) AS total_opportunities, SUM(opportunities.amount) AS total_value, SUM(CASE WHEN opportunities.sales_stage = 'Closed Won' THEN 1 ELSE 0 END) AS won_opportunities, SUM(CASE WHEN opportunities.sales_stage = 'Closed Won' THEN opportunities.amount ELSE 0 END) AS won_value",
  "query": "opportunities.created_at >= '2026-01-01 00:00:00' AND opportunities.opportunity_type IN ('New', 'Renewal') GROUP BY opportunities.opportunity_type",
  "sort": "total_value",
  "order_by": "DESC",
  "limit": 100,
  "offset": 0
 }
}
```

**Result:**

| opportunity_type | total_opportunities | total_value | won_opportunities | won_value |
|---|---|---|---|---|
| New | 2757 | 84859932.26 | 1991 | 24674862.26 |
| Renewal | 4292 | 77159607.61 | 3218 | 58133542.53 |


---

### M21 · How many opportunities are expected to close this month — and what's the total value?

**Verdict:** ✅ ran

| From the sheet | |
|---|---|
| Category | Pipeline |
| Modules / tables | `opportunities` |
| Key fields | `expected_closed_date, amount, sales_stage` |
| Complexity | Medium |
| Existing query? | Q11 |

*Captured 2026-08-18 12:22:28 · 39.7s end to end*

**Clarification ladder**

| It asked | Options offered | Answer given | Picked by |
|---|---|---|---|
| Should this cover every opportunity with an expected close date in August 2026, or only the ones still open (excluding … | All opportunities dated to close this month · Only still-open ones · Open ones, with already-won and already-lost shown as separate lines | **All opportunities dated to close this month** | hint |


**What it said it would do** (confirmed before running):

> All opportunities with an expected close date in August 2026, showing the record count and the total amount — no stage filter, so closed and open records are both included.


**Explanation returned with the result:**

> Returns a single row with the number of opportunities whose expected close date falls in August 2026 and the total value of those opportunities, across all sales stages.


#### Query 1 · 1 records · 5030 ms

**SQL (readable form — not what goes over the wire):**

```sql
SELECT COUNT(opportunities.id) AS total_opportunities, SUM(opportunities.amount) AS total_amount
FROM opportunities
WHERE opportunities.expected_closed_date >= '2026-08-01 00:00:00' AND opportunities.expected_closed_date < '2026-09-01 00:00:00'
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "COUNT(opportunities.id) AS total_opportunities, SUM(opportunities.amount) AS total_amount",
  "query": "opportunities.expected_closed_date >= '2026-08-01 00:00:00' AND opportunities.expected_closed_date < '2026-09-01 00:00:00'",
  "limit": 100,
  "offset": 0
 }
}
```

**Result:**

| total_opportunities | total_amount |
|---|---|
| 868 | 25998742.21 |


---

### M22 · Which opportunities have been in the same stage for more than 30 days (stalled deals)?

**Verdict:** ✅ ran

| From the sheet | |
|---|---|
| Category | Pipeline |
| Modules / tables | `opportunities` |
| Key fields | `sales_stage, updated_at` |
| Complexity | Medium |
| Existing query? | No |

*Captured 2026-08-18 12:23:10 · 41.1s end to end*

**Clarification ladder**

| It asked | Options offered | Answer given | Picked by |
|---|---|---|---|
| The CRM doesn't store a stage-entry date, so "in the same stage for 30+ days" has to be measured with one of the fields… | No activity for 30+ days (untouched_since_days > 30), still open · Deal age 30+ days since creation (how_old_days > 30), still open · Both columns side by side, so you can judge each deal ·… | **No activity for 30+ days (untouched_since_days > 30), still open** | first-option |


**What it said it would do** (confirmed before running):

> Open opportunities untouched for more than 30 days, one row per opportunity, showing name, number, stage, type, owner, amount, expected close date and days untouched, sorted by days untouched (longest first).


**Explanation returned with the result:**

> Lists every open opportunity with no activity for more than 30 days, showing its name, number, stage, type, owner, amount, expected close date and days untouched, longest-stalled first.


#### Query 1 · 24 records · 2025 ms

**SQL (readable form — not what goes over the wire):**

```sql
SELECT opportunities.name, opportunities.opportunity_number, opportunities.sales_stage, opportunities.opportunity_type, opportunities.assigned_user_id, opportunities.amount, opportunities.expected_closed_date, opportunities.untouched_since_days
FROM opportunities
WHERE opportunities.untouched_since_days > 30 AND opportunities.sales_stage NOT IN ('Closed Won', 'Closed Lost', 'Won_Discontinued', 'Closed Trial')
ORDER BY opportunities.untouched_since_days DESC
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "opportunities.name, opportunities.opportunity_number, opportunities.sales_stage, opportunities.opportunity_type, opportunities.assigned_user_id, opportunities.amount, opportunities.expected_closed_date, opportunities.untouched_since_days",
  "query": "opportunities.untouched_since_days > 30 AND opportunities.sales_stage NOT IN ('Closed Won', 'Closed Lost', 'Won_Discontinued', 'Closed Trial')",
  "sort": "opportunities.untouched_since_days",
  "order_by": "DESC",
  "limit": 100,
  "offset": 0
 }
}
```

**Result:**

| name | opportunity_number | sales_stage | opportunity_type | assigned_user_name | amount | expected_closed_date | untouched_since_days |
|---|---|---|---|---|---|---|---|
| CRM-20 users-Creative Public Sr sec school-Dec-2026 | 50871 | Qualification Done | Renewal | Aditya Dubey | 70833.40 | 2026-12-31 | 139 |
| Smooth_EdificeMedical_20_SangamCRMMedical | 50060 | On Hold | New | Shreya Parekh | 275000.00 | 2026-12-31 | 108 |
| Sarathi_10_sunfire tech pvt ltd | 50825 | Demo | New | Dhaval Patel | 48000.00 | 2026-09-30 | 103 |
| Hicarb TOC - 4 User | 52157 | Proposal_Price Quote | New | Prt Jiby Mathews | 13000.00 | 2027-05-20 | 98 |
| Smooth_sanchay_5user_ravi_sharma | 47271 | Demo | New | Prt Harkirat Singh Bedi | 95000.00 | 2026-07-31 | 77 |
| Smooth - synapse_parth infotech solutions pvt ltd - mumbai | 51138 | Qualification Done | Renewal | Aditya Dubey | 16000.00 | 2027-03-31 | 77 |
| Sanchay_25user_vsrk | 46339 | On Hold | New | Prt Harkirat Singh Bedi | 200000.00 | 2027-03-08 | 77 |
| Sanchay one for Dhananjay Mulay | 53217 | Qualification Done | New | Prt Shivani Gore | 7500.00 | 2026-06-04 | 74 |
| Smooth_sanchay _40 users_wise finserv ajay kumar yadav | 48333 | Proposal_Price Quote | New | Prt Harkirat Singh Bedi | 482000.00 | 2026-09-30 | 65 |
| Sanchay_5user_saras | 47488 | Demo | New | Prt Harkirat Singh Bedi | 100000.00 | 2026-09-30 | 65 |
| Lead status customisation | 53808 | Proposal_Price Quote | Customization | Vrushali Parekh | 40000.00 | 2026-06-30 | 62 |
| Sarathi_50_RADIAGO | 53648 | Qualification Done | New | Dhaval Patel | 120000.00 | 2026-09-30 | 56 |

_… 12 more rows not shown._


---

### M23 · Open opportunities where the expected close date has already passed (overdue deals)?

**Verdict:** ✅ ran

| From the sheet | |
|---|---|
| Category | Pipeline |
| Modules / tables | `opportunities` |
| Key fields | `expected_closed_date < NOW(), sales_stage NOT IN Won/Lost` |
| Complexity | Medium |
| Existing query? | Dashboard v2.0 |

*Captured 2026-08-18 12:23:56 · 44.7s end to end*

**Clarification ladder**

| It asked | Options offered | Answer given | Picked by |
|---|---|---|---|
| Which stages should count as "open"? | Everything except Closed Won, Closed Lost, Won_Discontinued and Closed Trial (includes On Hold) · Same as above but exclude On Hold as well · Only active pipeline stages: Qualification Done… | **Everything except Closed Won, Closed Lost, Won_Discontinued and Closed Trial (includes On Hold)** | first-option |


**What it said it would do** (confirmed before running):

> A list of open opportunities whose expected close date is already in the past as of 2026-08-18 — open meaning every stage except Closed Won, Closed Lost, Won_Discontinued and Closed Trial, so On Hold is included.


**Explanation returned with the result:**

> Lists every opportunity still in an open stage (all stages except Closed Won, Closed Lost, Won_Discontinued and Closed Trial, so On Hold is included) whose expected close date is before today, oldest overdue first.


#### Query 1 · 26 records · 1696 ms

**SQL (readable form — not what goes over the wire):**

```sql
SELECT opportunities.name, opportunities.opportunity_number, opportunities.sales_stage, opportunities.opportunity_type, opportunities.product_sub_category, opportunities.amount, opportunities.expected_closed_date, opportunities.next_followup_date, opportunities.assigned_user_id
FROM opportunities
WHERE opportunities.sales_stage NOT IN ('Closed Won', 'Closed Lost', 'Won_Discontinued', 'Closed Trial') AND opportunities.expected_closed_date < '2026-08-18 00:00:00'
ORDER BY opportunities.expected_closed_date ASC
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "opportunities.name, opportunities.opportunity_number, opportunities.sales_stage, opportunities.opportunity_type, opportunities.product_sub_category, opportunities.amount, opportunities.expected_closed_date, opportunities.next_followup_date, opportunities.assigned_user_id",
  "query": "opportunities.sales_stage NOT IN ('Closed Won', 'Closed Lost', 'Won_Discontinued', 'Closed Trial') AND opportunities.expected_closed_date < '2026-08-18 00:00:00'",
  "sort": "opportunities.expected_closed_date",
  "order_by": "ASC",
  "limit": 100,
  "offset": 0
 }
}
```

**Result:**

| name | opportunity_number | sales_stage | opportunity_type | product_sub_category | amount | expected_closed_date | next_followup_date | assigned_user_name |
|---|---|---|---|---|---|---|---|---|
| Sanchay one for Dhananjay Mulay | 53217 | Qualification Done | New | Sanchay ONE | 7500.00 | 2026-06-04 | 2026-06-04 05:30:00 | Prt Shivani Gore |
| Lead status customisation | 53808 | Proposal_Price Quote | Customization | Sanchay CRM | 40000.00 | 2026-06-30 | 2026-04-30 02:51:00 | Vrushali Parekh |
| Sanchay CRM 2 users for Tatvaa Trades | 54542 | Qualification Done | New | Sanchay CRM | 40000.00 | 2026-07-09 | 2026-07-06 05:30:00 | Prt Shivani Gore |
| Smooth_sanchay_5user_ravi_sharma | 47271 | Demo | New | Sanchay CRM | 95000.00 | 2026-07-31 | 2026-04-20 04:30:00 | Prt Harkirat Singh Bedi |
| Saaransh - 20- Unicorn Denmart | 55039 | Demo | New | Saaransh | 300000.00 | 2026-07-31 | 2026-08-03 05:15:00 | Shreya Parekh |
| Sanchay_Dashboard Customisation_Eastern | 54600 | Negotiation/Review | Customization | Sanchay CRM | 28000.00 | 2026-07-31 | 2026-07-10 10:28:00 | Vrushali Parekh |
| Channel partner Module_30 users | 54352 | Qualification Done | Additional Users | Sanchay CRM | 38000.00 | 2026-08-01 | 2026-07-31 05:15:00 | Vrushali Parekh |
| Automation Opportunity For Chimera builders and infrastruct… | 54742 | Demo | Renewal | tallycloud | 11700.00 | 2026-08-06 | 2026-08-13 06:25:00 | Radhika Saraswat |
| Automation Opportunity For Navpad Interior Solutions Pvt. L… | 54906 | Demo | Renewal | tallycloud | 19200.00 | 2026-08-11 | 2026-08-14 11:57:00 | Radhika Saraswat |
| Automation Opportunity For Matangi Traders | 54943 | Demo | Renewal | tallycloud | 5625.00 | 2026-08-12 | 2026-08-14 11:57:00 | Bhargav Halpati |
| Automation Opportunity For Raah Associates User_1 | 54948 | Demo | Renewal | tallycloud | 2750.00 | 2026-08-12 | 2026-08-18 12:17:00 | Radhika Saraswat |
| Automation Opportunity For Rahul Soni Toc | 54656 | Demo | Renewal | tallycloud | 2750.00 | 2026-08-12 | 2026-08-12 09:12:00 | Bhargav Halpati |

_… 14 more rows not shown._


---

### M24 · What is our win rate — Closed Won vs total closed (Won + Lost) — this quarter?

**Verdict:** ✅ ran

| From the sheet | |
|---|---|
| Category | Pipeline |
| Modules / tables | `opportunities` |
| Key fields | `sales_stage IN ('Closed Won','Closed Lost'), closed_date` |
| Complexity | Medium |
| Existing query? | No |

*Captured 2026-08-18 12:24:33 · 36.0s end to end*

**Clarification ladder**

| It asked | Options offered | Answer given | Picked by |
|---|---|---|---|
| Should 'this quarter' be measured on when the deal was closed, or when it was created? | Deals closed this quarter (closed_date from 2026-07-01) · Deals created this quarter (created_at from 2026-07-01) | **Deals closed this quarter (closed_date from 2026-07-01)** | hint |


**What it said it would do** (confirmed before running):

> Win rate on opportunities closed this quarter (closed_date from 2026-07-01 onward), counting only Closed Won and Closed Lost: won, lost, total closed, and win % as a single row.


**Explanation returned with the result:**

> Returns a single row with the number of opportunities closed won, closed lost, the total closed, and the win rate percentage for deals with a closed date on or after 1 July 2026.


#### Query 1 · 1 records · 739 ms

**SQL (readable form — not what goes over the wire):**

```sql
SELECT SUM(CASE WHEN opportunities.sales_stage = 'Closed Won' THEN 1 ELSE 0 END) AS won_count, SUM(CASE WHEN opportunities.sales_stage = 'Closed Lost' THEN 1 ELSE 0 END) AS lost_count, COUNT(opportunities.id) AS total_closed, ROUND(SUM(CASE WHEN opportunities.sales_stage = 'Closed Won' THEN 1 ELSE 0 END) / 0.01 / COUNT(opportunities.id), 2) AS win_rate_pct
FROM opportunities
WHERE opportunities.closed_date >= '2026-07-01 00:00:00' AND opportunities.sales_stage IN ('Closed Won', 'Closed Lost')
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "SUM(CASE WHEN opportunities.sales_stage = 'Closed Won' THEN 1 ELSE 0 END) AS won_count, SUM(CASE WHEN opportunities.sales_stage = 'Closed Lost' THEN 1 ELSE 0 END) AS lost_count, COUNT(opportunities.id) AS total_closed, ROUND(SUM(CASE WHEN opportunities.sales_stage = 'Closed Won' THEN 1 ELSE 0 END) / 0.01 / COUNT(opportunities.id), 2) AS win_rate_pct",
  "query": "opportunities.closed_date >= '2026-07-01 00:00:00' AND opportunities.sales_stage IN ('Closed Won', 'Closed Lost')",
  "limit": 100,
  "offset": 0
 }
}
```

**Result:**

| won_count | lost_count | total_closed | win_rate_pct |
|---|---|---|---|
| 1258 | 308 | 1566 | 80.33 |


---

### M25 · Top 10 largest open deals by amount — who owns them and when do they expect to close?

**Verdict:** ⚠️ capped — hit the 100-row cap — a prefix, not the whole set

| From the sheet | |
|---|---|
| Category | Pipeline |
| Modules / tables | `opportunities, users` |
| Key fields | `amount, assigned_user_id, expected_closed_date` |
| Complexity | Medium |
| Existing query? | No |

*Captured 2026-08-18 12:25:12 · 38.0s end to end*

**Clarification ladder**

| It asked | Options offered | Answer given | Picked by |
|---|---|---|---|
| Which stages should count as "open"? | Everything except Closed Won, Closed Lost, Won_Discontinued and Closed Trial (includes On Hold) · Same, but exclude On Hold as well · Only active late-stage deals (Proposal_Price Quote and … | **Everything except Closed Won, Closed Lost, Won_Discontinued and Closed Trial (includes On Hold)** | first-option |


**What it said it would do** (confirmed before running):

> Top 10 open opportunities by amount, showing the deal name, owner, amount, sales stage and expected close date — open meaning any stage other than Closed Won, Closed Lost, Won_Discontinued or Closed Trial (On Hold is included).


**Explanation returned with the result:**

> Lists the highest-value opportunities still in an open stage, with the deal name, owner, amount, current stage and expected close date, sorted by amount descending.


#### Query 1 · 100 records · 1192 ms

**SQL (readable form — not what goes over the wire):**

```sql
SELECT opportunities.name AS deal_name, opportunities.assigned_user_id, opportunities.amount AS amount, opportunities.sales_stage AS sales_stage, opportunities.expected_closed_date AS expected_closed_date
FROM opportunities
WHERE opportunities.sales_stage NOT IN ('Closed Won', 'Closed Lost', 'Won_Discontinued', 'Closed Trial') AND opportunities.sales_stage IS NOT NULL AND opportunities.amount IS NOT NULL
ORDER BY amount DESC
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "opportunities.name AS deal_name, opportunities.assigned_user_id, opportunities.amount AS amount, opportunities.sales_stage AS sales_stage, opportunities.expected_closed_date AS expected_closed_date",
  "query": "opportunities.sales_stage NOT IN ('Closed Won', 'Closed Lost', 'Won_Discontinued', 'Closed Trial') AND opportunities.sales_stage IS NOT NULL AND opportunities.amount IS NOT NULL",
  "sort": "amount",
  "order_by": "DESC",
  "limit": 100,
  "offset": 0
 }
}
```

**Result:**

| deal_name | assigned_user_name | amount | sales_stage | expected_closed_date |
|---|---|---|---|---|
| Sangam crm - emart digital | Taufik Patel | 3700000.00 | Qualification Done | 2026-09-23 |
| Varachha Bank_SanchayCRM | Vrushali Parekh | 3150000.00 | Qualification Done | 2026-09-29 |
| Sarathi_324_Zebronics | Dhaval Patel | 1728000.00 | Qualification Done | 2026-10-31 |
| Smooth - CRM - MACPOWER CNC MACHINES LIMITED | Mustafa Ghia | 1500000.00 | Negotiation/Review | 2026-08-31 |
| Automation Opportunity For CRM-353 users-Government E Marke… | Aditya Dubey | 1412000.00 | Proposal_Price Quote | 2026-09-01 |
| Automation Opportunity For CRM New Users - NR ( Newvest ) | Aditya Dubey | 1169350.00 | On Hold | 2026-10-03 |
| Smooth - CRM_Customisation_Mcdonald's India Pvt. Ltd. (sout… | Mustafa Ghia | 1000000.00 | Qualification Done | 2026-09-30 |
| CRM for Quest2Travel.Com Pvt Ltd-Aug -2026 | Aditya Dubey | 800000.00 | Proposal_Price Quote | 2026-08-31 |
| Crm -metro brands | Taufik Patel | 750000.00 | Qualification Done | 2026-09-24 |
| Sangam CRM : USAM | Ashwathy Nair | 735000.00 | Demo | 2026-09-02 |
| Sarathi_125_Synptics | Dhaval Patel | 600000.00 | Qualification Done | 2026-09-30 |
| Akas Infusions - 55 - Sangam CRM Medical | Shreya Parekh | 585000.00 | Qualification Done | 2026-08-24 |

_… 88 more rows not shown._


> ⚠️ **Capped at 100 rows** (`RESULT_LIMIT`). There may be more — this is a prefix, ordered as the SQL says.


---

### M26 · How many deals moved to Won Discontinued (post-win churn) in the last 90 days, by product?

**Verdict:** ✅ ran

| From the sheet | |
|---|---|
| Category | Pipeline |
| Modules / tables | `opportunities` |
| Key fields | `sales_stage='Won_Discontinued', product_sub_category, closed_date` |
| Complexity | Medium |
| Existing query? | Dashboard v1.0 |

*Captured 2026-08-18 12:26:10 · 57.0s end to end*

**Clarification ladder**

| It asked | Options offered | Answer given | Picked by |
|---|---|---|---|
| There's no stage-change history in the schema, so which date should mark the move to Won_Discontinued? | Record last updated in the last 90 days (opportunities.updated_at) · Closed date in the last 90 days (opportunities.closed_date) · Record created in the last 90 days (opportunities.created_… | **Record last updated in the last 90 days (opportunities.updated_at)** | first-option |
| Which product field should I group the churned deals by? | Product (products_c) — e.g. tallycloud, sangam_crm, Sanchay ONE · Product sub-category (product_sub_category) — e.g. Biz Analyst, Sangam CRM ITSM, Sugam PRO · Both, side by side in one table | **Product (products_c) — e.g. tallycloud, sangam_crm, Sanchay ONE** | first-option |


**What it said it would do** (confirmed before running):

> Opportunities at stage Won_Discontinued whose record was last updated in the last 90 days, grouped by product (products_c), showing deal count and total amount.


**Explanation returned with the result:**

> Counts opportunities at the Won_Discontinued stage whose record was updated in the last 90 days, grouped by product, with the total deal amount per product.


#### Query 1 · 1 groups · 352 ms

**SQL (readable form — not what goes over the wire):**

```sql
SELECT opportunities_cstm.products_c AS product, COUNT(opportunities.id) AS churned_deals, SUM(opportunities.amount) AS churned_amount
FROM opportunities
WHERE opportunities.sales_stage = 'Won_Discontinued' AND opportunities.updated_at >= NOW() - INTERVAL 90 DAY
GROUP BY opportunities_cstm.products_c
ORDER BY churned_deals DESC
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "opportunities_cstm.products_c AS product, COUNT(opportunities.id) AS churned_deals, SUM(opportunities.amount) AS churned_amount",
  "query": "opportunities.sales_stage = 'Won_Discontinued' AND opportunities.updated_at >= NOW() - INTERVAL 90 DAY GROUP BY opportunities_cstm.products_c",
  "sort": "churned_deals",
  "order_by": "DESC",
  "limit": 100,
  "offset": 0
 }
}
```

**Result:**

| product | churned_deals | churned_amount |
|---|---|---|
| Not Known | 20 | 700015.00 |


---

### M27 · Average deal size by product — is it going up or down over the last 6 months?

**Verdict:** ✅ ran

| From the sheet | |
|---|---|
| Category | Pipeline |
| Modules / tables | `opportunities` |
| Key fields | `amount, product_sub_category, closed_date` |
| Complexity | Medium |
| Existing query? | No |

*Captured 2026-08-18 12:27:11 · 60.1s end to end*

**Clarification ladder**

| It asked | Options offered | Answer given | Picked by |
|---|---|---|---|
| Which deals should count towards average deal size? | Only Closed Won deals (revenue actually booked) · All opportunities created in the period, regardless of stage · Only closed deals — Won and Lost together | **Only Closed Won deals (revenue actually booked)** | hint |
| Which product breakdown should I group by? | Product sub-category (product_sub_category on the opportunity) · Product (products_c custom field) | **Product sub-category (product_sub_category on the opportunity)** | first-option |


**What it said it would do** (confirmed before running):

> Average Closed Won deal size by product sub-category, broken out by month of close over the last 6 months, so the trend per product is visible.


**Explanation returned with the result:**

> For each product sub-category and each month of close since February 2026, this returns the number of Closed Won deals, the average deal amount and the total amount, so the per-product trend over the last six months is visible.


#### Query 1 · 89 groups · 1775 ms

**SQL (readable form — not what goes over the wire):**

```sql
SELECT opportunities.product_sub_category, DATE_FORMAT(opportunities.closed_date, '%Y-%m') AS close_month, COUNT(opportunities.id) AS won_deals, ROUND(AVG(opportunities.amount), 2) AS avg_deal_size, SUM(opportunities.amount) AS total_amount
FROM opportunities
WHERE opportunities.sales_stage = 'Closed Won' AND opportunities.closed_date >= '2026-02-01 00:00:00'
GROUP BY opportunities.product_sub_category, DATE_FORMAT(opportunities.closed_date, '%Y-%m')
ORDER BY close_month ASC
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "opportunities.product_sub_category, DATE_FORMAT(opportunities.closed_date, '%Y-%m') AS close_month, COUNT(opportunities.id) AS won_deals, ROUND(AVG(opportunities.amount), 2) AS avg_deal_size, SUM(opportunities.amount) AS total_amount",
  "query": "opportunities.sales_stage = 'Closed Won' AND opportunities.closed_date >= '2026-02-01 00:00:00' GROUP BY opportunities.product_sub_category, DATE_FORMAT(opportunities.closed_date, '%Y-%m')",
  "sort": "close_month",
  "order_by": "ASC",
  "limit": 100,
  "offset": 0
 }
}
```

**Result:**

| product_sub_category | close_month | won_deals | avg_deal_size | total_amount |
|---|---|---|---|---|
| tallycloud | 2026-02 | 559 | 7197.22 | 4023243.90 |
| Sarathi Field Tracking App | 2026-02 | 9 | 23355.90 | 210203.07 |
| Sugam PRO | 2026-02 | 1 | 10750.00 | 10750.00 |
| Sanchay CRM | 2026-02 | 14 | 67921.43 | 950900.00 |
| Sandesh Chat | 2026-02 | 10 | 27350.00 | 273500.00 |
| SynapseMini | 2026-02 | 2 | 32500.00 | 65000.00 |
| sangam_crm | 2026-02 | 50 | 87303.10 | 4365155.11 |
| Enjay Synapse | 2026-02 | 8 | 40062.50 | 320500.00 |
| Gateway | 2026-02 | 1 | 29661.02 | 29661.02 |
| Enjay Synapse CRM | 2026-02 | 1 | 21000.00 | 21000.00 |
| Samvad Tele Caller App | 2026-02 | 1 | 4800.00 | 4800.00 |
| Power BI Connector | 2026-02 | 1 | 150000.00 | 150000.00 |

_… 77 more rows not shown._


---

### M28 · Show me opportunities with more than 20 followup date changes — high-churn deals.

**Verdict:** ⚠️ capped — hit the 100-row cap — a prefix, not the whole set

| From the sheet | |
|---|---|
| Category | Pipeline |
| Modules / tables | `opportunities, opportunities_cstm` |
| Key fields | `followup_date_count_c, amount, sales_stage` |
| Complexity | Medium |
| Existing query? | No |

*Captured 2026-08-18 12:28:10 · 58.0s end to end*

**Clarification ladder**

| It asked | Options offered | Answer given | Picked by |
|---|---|---|---|
| The only followup-date-change counter I can see in the verified schema is `followup_date_change_count_c` on Leads — the… | Run it on Leads instead · It should be an Opportunity field — let me name it · Something else | **Run it on Leads instead** | first-option |
| Which period should the leads be from? | This month · This quarter · This year to date · All time | **This year to date** | hint |


**What it said it would do** (confirmed before running):

> Leads created this year to date with more than 20 followup date changes, listed individually with their churn count.


**Explanation returned with the result:**

> Lists each lead created since 1 January 2026 whose followup date has been changed more than 20 times, with its owner, status and next followup date, sorted from most changes to fewest.


#### Query 1 · 100 records · 997 ms

**SQL (readable form — not what goes over the wire):**

```sql
SELECT leads.lead_number, leads.name, leads.status, leads.assigned_user_id, leads_cstm.followup_date_change_count_c AS followup_date_changes, leads.next_followup_date, leads.created_at
FROM leads
WHERE leads.created_at >= '2026-01-01 00:00:00' AND leads_cstm.followup_date_change_count_c > 20
ORDER BY followup_date_changes DESC
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "leads.lead_number, leads.name, leads.status, leads.assigned_user_id, leads_cstm.followup_date_change_count_c AS followup_date_changes, leads.next_followup_date, leads.created_at",
  "query": "leads.created_at >= '2026-01-01 00:00:00' AND leads_cstm.followup_date_change_count_c > 20",
  "sort": "followup_date_changes",
  "order_by": "DESC",
  "limit": 100,
  "offset": 0
 }
}
```

**Result:**

| lead_number | name | status | assigned_user_name | followup_date_changes | next_followup_date | created_at |
|---|---|---|---|---|---|---|
| 163146 | Qadir Ar | In Process | Arman Khan | 99 | 2026-08-18 06:12:00 | 2026-04-21 06:44:55 |
| 163783 | Gaurav Shukla | In Process | Arman Khan | 98 | 2026-08-18 06:12:00 | 2026-05-10 05:47:30 |
| 163357 | Kalpesh Patel | In Process | Dimple Patalia | 98 | 2026-08-18 13:02:00 | 2026-04-27 06:33:34 |
| 163242 | Kamlesh Barot | In Process | Dimple Patalia | 98 | 2026-08-18 13:02:00 | 2026-04-24 07:00:58 |
| 159152 | Vaibhav Jain | Dead | Abhijeet Singh | 98 | 2026-02-10 06:06:00 | 2026-01-03 13:21:15 |
| 159221 | Shabbir Qureshi | Dead | Chaitanya Parekh | 98 | 2026-02-17 12:12:00 | 2026-01-07 18:29:23 |
| 159286 | Nitin Dhatrak | Dead | Vrushali Parekh | 97 | 2026-03-17 10:33:00 | 2026-01-10 12:20:47 |
| 161774 | Jigar Desai | Dead | Arman Khan | 96 | 2026-07-13 04:45:00 | 2026-02-14 04:56:16 |
| 163155 | Sajeesh K | In Process | Arman Khan | 95 | 2026-08-18 06:12:00 | 2026-04-21 11:32:06 |
| 161416 | Amrut Shastri | In Process | Dimple Patalia | 94 | 2026-08-20 11:24:00 | 2026-02-05 09:12:26 |
| 160880 | Gulamhusain Nasruddin Inamdar | Dead | Arman Khan | 93 | 2026-06-15 05:33:00 | 2026-01-25 17:23:34 |
| 162144 | Mohib Shaikh | In Process | Arman Khan | 93 | 2026-08-27 11:38:00 | 2026-03-03 07:20:42 |

_… 88 more rows not shown._


> ⚠️ **Capped at 100 rows** (`RESULT_LIMIT`). There may be more — this is a prefix, ordered as the SQL says.


---

### M29 · User-wise leads count, converted, dead, pending, conversion %, death %.

**Verdict:** ✅ ran

| From the sheet | |
|---|---|
| Category | Rep Performance |
| Modules / tables | `leads, users` |
| Key fields | `assigned_user_id, status` |
| Complexity | Medium |
| Existing query? | S9 |

*Captured 2026-08-18 12:28:51 · 39.5s end to end*

**Clarification ladder**

| It asked | Options offered | Answer given | Picked by |
|---|---|---|---|
| Which period should the lead counts cover? | This month (Aug 2026) · This quarter (from 1 Jul 2026) · This year to date (from 1 Jan 2026) · All time | **This year to date (from 1 Jan 2026)** | hint |


**What it said it would do** (confirmed before running):

> Leads created 1 Jan 2026 to now, grouped by assigned user, showing total leads, converted, dead, pending (anything not yet converted or dead), conversion % and death %.


**Explanation returned with the result:**

> For leads created since 1 January 2026, this returns one row per assigned user with total leads, converted, dead and pending counts plus conversion and death percentages, sorted by total leads descending.


#### Query 1 · 53 groups · 676 ms

**SQL (readable form — not what goes over the wire):**

```sql
SELECT leads.assigned_user_id, COUNT(leads.id) AS total_leads, SUM(CASE WHEN leads.status = 'Converted' THEN 1 ELSE 0 END) AS converted_leads, SUM(CASE WHEN leads.status = 'Dead' THEN 1 ELSE 0 END) AS dead_leads, SUM(CASE WHEN leads.status NOT IN ('Converted', 'Dead') THEN 1 ELSE 0 END) AS pending_leads, ROUND(SUM(CASE WHEN leads.status = 'Converted' THEN 1 ELSE 0 END) / 0.01 / COUNT(leads.id), 2) AS conversion_pct, ROUND(SUM(CASE WHEN leads.status = 'Dead' THEN 1 ELSE 0 END) / 0.01 / COUNT(leads.id), 2) AS death_pct
FROM leads
WHERE leads.created_at >= '2026-01-01 00:00:00'
GROUP BY leads.assigned_user_id
ORDER BY total_leads DESC
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "leads.assigned_user_id, COUNT(leads.id) AS total_leads, SUM(CASE WHEN leads.status = 'Converted' THEN 1 ELSE 0 END) AS converted_leads, SUM(CASE WHEN leads.status = 'Dead' THEN 1 ELSE 0 END) AS dead_leads, SUM(CASE WHEN leads.status NOT IN ('Converted', 'Dead') THEN 1 ELSE 0 END) AS pending_leads, ROUND(SUM(CASE WHEN leads.status = 'Converted' THEN 1 ELSE 0 END) / 0.01 / COUNT(leads.id), 2) AS conversion_pct, ROUND(SUM(CASE WHEN leads.status = 'Dead' THEN 1 ELSE 0 END) / 0.01 / COUNT(leads.id), 2) AS death_pct",
  "query": "leads.created_at >= '2026-01-01 00:00:00' GROUP BY leads.assigned_user_id",
  "sort": "total_leads",
  "order_by": "DESC",
  "limit": 100,
  "offset": 0
 }
}
```

**Result:**

| assigned_user_name | total_leads | converted_leads | dead_leads | pending_leads | conversion_pct | death_pct |
|---|---|---|---|---|---|---|
| Dimple Patalia | 2489 | 21 | 2387 | 80 | 0.84 | 95.90 |
| Vrushali Parekh | 2007 | 30 | 1943 | 32 | 1.49 | 96.81 |
| Arman Khan | 668 | 613 | 34 | 21 | 91.77 | 5.09 |
| Dhaval Patel | 574 | 382 | 168 | 24 | 66.55 | 29.27 |
| Abhijeet Singh | 339 | 9 | 281 | 49 | 2.65 | 82.89 |
| Shreya Parekh | 280 | 29 | 132 | 119 | 10.36 | 47.14 |
| Simran Wadekar | 244 | 27 | 217 | 0 | 11.07 | 88.93 |
| Hit Bhanushali | 242 | 26 | 153 | 63 | 10.74 | 63.22 |
| Nirbhay Patel | 200 | 35 | 165 | 0 | 17.50 | 82.50 |
| Pavan Joshi | 181 | 5 | 114 | 60 | 2.76 | 62.98 |
| Mustafa Ghia | 177 | 41 | 126 | 9 | 23.16 | 71.19 |
| Shivani Patel | 156 | 1 | 155 | 0 | 0.64 | 99.36 |

_… 41 more rows not shown._


---

### M30 · Sales rep leaderboard — deals closed and revenue this month vs last month.

**Verdict:** ✅ ran

| From the sheet | |
|---|---|
| Category | Rep Performance |
| Modules / tables | `opportunities, users` |
| Key fields | `assigned_user_id, closed_date, amount, sales_stage='Closed Won'` |
| Complexity | Medium |
| Existing query? | S4b |

*Captured 2026-08-18 12:29:36 · 44.6s end to end*

**Clarification ladder**

| It asked | Options offered | Answer given | Picked by |
|---|---|---|---|
| For "deals closed", which deals should count? | Closed Won only (revenue = won amount) · Won and Lost together, with a win % alongside · Every deal whose close date falls in the month, whatever the stage | **Closed Won only (revenue = won amount)** | hint |


**What it said it would do** (confirmed before running):

> Sales rep leaderboard: for each rep, count of Closed Won opportunities and their total won amount, split into this month (Aug 2026) and last month (Jul 2026), side by side in one table.


**Explanation returned with the result:**

> For each sales rep, the number of Closed Won opportunities and their total won amount for August 2026 and July 2026 side by side, ranked by this month's won revenue.


#### Query 1 · 50 groups · 521 ms

**SQL (readable form — not what goes over the wire):**

```sql
SELECT opportunities.assigned_user_id, SUM(CASE WHEN opportunities.closed_date >= '2026-08-01 00:00:00' THEN 1 ELSE 0 END) AS deals_this_month, SUM(CASE WHEN opportunities.closed_date >= '2026-08-01 00:00:00' THEN opportunities.amount ELSE 0 END) AS revenue_this_month, SUM(CASE WHEN opportunities.closed_date < '2026-08-01 00:00:00' THEN 1 ELSE 0 END) AS deals_last_month, SUM(CASE WHEN opportunities.closed_date < '2026-08-01 00:00:00' THEN opportunities.amount ELSE 0 END) AS revenue_last_month
FROM opportunities
WHERE opportunities.sales_stage = 'Closed Won' AND opportunities.closed_date >= '2026-07-01 00:00:00' AND opportunities.closed_date < '2026-09-01 00:00:00'
GROUP BY opportunities.assigned_user_id
ORDER BY revenue_this_month DESC
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "opportunities.assigned_user_id, SUM(CASE WHEN opportunities.closed_date >= '2026-08-01 00:00:00' THEN 1 ELSE 0 END) AS deals_this_month, SUM(CASE WHEN opportunities.closed_date >= '2026-08-01 00:00:00' THEN opportunities.amount ELSE 0 END) AS revenue_this_month, SUM(CASE WHEN opportunities.closed_date < '2026-08-01 00:00:00' THEN 1 ELSE 0 END) AS deals_last_month, SUM(CASE WHEN opportunities.closed_date < '2026-08-01 00:00:00' THEN opportunities.amount ELSE 0 END) AS revenue_last_month",
  "query": "opportunities.sales_stage = 'Closed Won' AND opportunities.closed_date >= '2026-07-01 00:00:00' AND opportunities.closed_date < '2026-09-01 00:00:00' GROUP BY opportunities.assigned_user_id",
  "sort": "revenue_this_month",
  "order_by": "DESC",
  "limit": 100,
  "offset": 0
 }
}
```

**Result:**

| assigned_user_name | deals_this_month | revenue_this_month | deals_last_month | revenue_last_month |
|---|---|---|---|---|
| Aditya Dubey | 27 | 1287633.59 | 73 | 4647102.38 |
| Radhika Saraswat | 139 | 1232679.00 | 374 | 3414493.50 |
| Dhaval Patel | 52 | 445753.00 | 82 | 434563.00 |
| Mustafa Ghia | 6 | 433900.00 | 11 | 2687232.00 |
| Arman Khan | 74 | 409570.00 | 107 | 559769.00 |
| Bhargav Halpati | 47 | 240615.00 | 39 | 219993.32 |
| Prt Anita Jaiswal | 20 | 100420.00 | 18 | 96730.00 |
| Hit Bhanushali | 2 | 89000.00 | 3 | 95190.00 |
| Prt Shivani Gore | 1 | 76000.00 | 0 | 0.00 |
| Pavan Joshi | 1 | 74900.00 | 1 | 50000.00 |
| Prt Yogesh Bhuvad. | 9 | 69810.00 | 12 | 36935.00 |
| Ashwathy Nair | 1 | 60000.00 | 3 | 134900.00 |

_… 38 more rows not shown._


---

### M31 · Which reps have the most untouched leads right now?

**Verdict:** ✅ ran

| From the sheet | |
|---|---|
| Category | Rep Performance |
| Modules / tables | `leads, users` |
| Key fields | `updated_at, assigned_user_id, next_followup_date` |
| Complexity | Simple |
| Existing query? | S6 |

*Captured 2026-08-18 12:30:27 · 50.3s end to end*

**Clarification ladder**

| It asked | Options offered | Answer given | Picked by |
|---|---|---|---|
| How many days without a touch should count as "untouched"? | 7+ days · 15+ days · 30+ days · 60+ days | **7+ days** | first-option |
| Should this count every lead untouched 7+ days, or only leads still in play? | Only open leads (exclude Converted and Dead) · All leads regardless of status | **Only open leads (exclude Converted and Dead)** | first-option |


**What it said it would do** (confirmed before running):

> Leads untouched for 7 or more days, counted per assigned rep, excluding Converted and Dead leads, sorted by the number of untouched leads descending.


**Explanation returned with the result:**

> Counts open leads (excluding Converted and Dead) that have gone 7 or more days without a touch, grouped by the rep they are assigned to, highest first.


#### Query 1 · 58 groups · 1815 ms

**SQL (readable form — not what goes over the wire):**

```sql
SELECT leads.assigned_user_id, COUNT(leads.id) AS untouched_leads
FROM leads
WHERE leads.untouched_since_days >= 7 AND leads.status NOT IN ('Converted', 'Dead')
GROUP BY leads.assigned_user_id
ORDER BY untouched_leads DESC
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "leads.assigned_user_id, COUNT(leads.id) AS untouched_leads",
  "query": "leads.untouched_since_days >= 7 AND leads.status NOT IN ('Converted', 'Dead') GROUP BY leads.assigned_user_id",
  "sort": "untouched_leads",
  "order_by": "DESC",
  "limit": 100,
  "offset": 0
 }
}
```

**Result:**

| assigned_user_name | untouched_leads |
|---|---|
| Raj Prajapati | 4333 |
| Taufik Patel | 2930 |
| Dhaval Patel | 1934 |
| Tally Linux | 1841 |
| Arman Khan | 608 |
| Enjay Sales | 315 |
| Ishani Lad | 147 |
| Shreya Parekh | 112 |
| Vishal Dake | 107 |
| Mohammedhussain Shaikh | 81 |
| (unknown user) | 78 |
| (unknown user) | 51 |

_… 46 more rows not shown._


---

### M32 · Rep-wise pipeline value — who has the strongest upcoming pipeline?

**Verdict:** ✅ ran

| From the sheet | |
|---|---|
| Category | Rep Performance |
| Modules / tables | `opportunities, users` |
| Key fields | `assigned_user_id, amount, expected_closed_date, sales_stage` |
| Complexity | Medium |
| Existing query? | Dashboard v2.0 |

*Captured 2026-08-18 12:31:09 · 40.6s end to end*

**Clarification ladder**

| It asked | Options offered | Answer given | Picked by |
|---|---|---|---|
| Which expected-close window should count as "upcoming" pipeline? | Expected to close this month (Aug 2026) · Expected to close this quarter (Jul–Sep 2026) · Expected to close in the next 90 days · All open opportunities, regardless of expected close date | **Expected to close this month (Aug 2026)** | first-option |


**What it said it would do** (confirmed before running):

> Open pipeline value per sales rep for opportunities expected to close in August 2026: total open amount, open deal count, and average deal size, one row per assigned user, biggest pipeline first.


**Explanation returned with the result:**

> Returns one row per sales rep showing the total value, number, and average size of their still-open opportunities expected to close in August 2026, ranked from largest pipeline down.


#### Query 1 · 20 groups · 1157 ms

**SQL (readable form — not what goes over the wire):**

```sql
SELECT opportunities.assigned_user_id, SUM(opportunities.amount) AS open_pipeline_amount, COUNT(opportunities.id) AS open_deals, ROUND(AVG(opportunities.amount), 2) AS avg_deal_size
FROM opportunities
WHERE opportunities.expected_closed_date >= '2026-08-01 00:00:00' AND opportunities.expected_closed_date < '2026-09-01 00:00:00' AND opportunities.sales_stage NOT IN ('Closed Won', 'Closed Lost', 'Won_Discontinued', 'Closed Trial')
GROUP BY opportunities.assigned_user_id
ORDER BY open_pipeline_amount DESC
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "opportunities.assigned_user_id, SUM(opportunities.amount) AS open_pipeline_amount, COUNT(opportunities.id) AS open_deals, ROUND(AVG(opportunities.amount), 2) AS avg_deal_size",
  "query": "opportunities.expected_closed_date >= '2026-08-01 00:00:00' AND opportunities.expected_closed_date < '2026-09-01 00:00:00' AND opportunities.sales_stage NOT IN ('Closed Won', 'Closed Lost', 'Won_Discontinued', 'Closed Trial') GROUP BY opportunities.assigned_user_id",
  "sort": "open_pipeline_amount",
  "order_by": "DESC",
  "limit": 100,
  "offset": 0
 }
}
```

**Result:**

| assigned_user_name | open_pipeline_amount | open_deals | avg_deal_size |
|---|---|---|---|
| Aditya Dubey | 3894354.03 | 70 | 55633.63 |
| Mustafa Ghia | 2128400.00 | 6 | 354733.33 |
| Shreya Parekh | 858000.00 | 4 | 214500.00 |
| Pavan Joshi | 824000.00 | 4 | 206000.00 |
| Bhargav Halpati | 771199.98 | 105 | 7344.76 |
| Radhika Saraswat | 557268.00 | 59 | 9445.22 |
| Ashwathy Nair | 459000.00 | 5 | 91800.00 |
| Dhaval Patel | 361425.00 | 14 | 25816.07 |
| Yashodeep Joshi | 324000.00 | 1 | 324000.00 |
| Monika Shah | 290000.00 | 3 | 96666.67 |
| Keyur Tandel | 273500.00 | 11 | 24863.64 |
| Taufik Patel | 230200.00 | 5 | 46040.00 |

_… 8 more rows not shown._


---

### M33 · Rep-wise average days to close a deal — who closes fastest?

**Verdict:** ✅ ran

| From the sheet | |
|---|---|
| Category | Rep Performance |
| Modules / tables | `opportunities, users` |
| Key fields | `created_at, closed_date, assigned_user_id, sales_stage='Closed Won'` |
| Complexity | Medium |
| Existing query? | No |

*Captured 2026-08-18 12:32:19 · 68.9s end to end*

**Clarification ladder**

| It asked | Options offered | Answer given | Picked by |
|---|---|---|---|
| Which closed deals should I measure? | Deals closed this year to date (2026) · Deals closed in the last 12 months · Deals closed this quarter (from 2026-07-01) · All time | **Deals closed this year to date (2026)** | hint |
| Which deals count as "closed" for the average? | Closed Won only · Closed Won and Closed Lost · Every closed stage (Won, Lost, Won_Discontinued, Closed Trial) | **Closed Won only** | hint |
| Where should the clock start when measuring days to close? | Opportunity created date · Original lead created date | **Opportunity created date** | first-option |


**What it said it would do** (confirmed before running):

> Average days to close per sales rep: Closed Won opportunities with a close date in 2026 year to date, measuring from the opportunity's created date to its closed date, one row per assigned rep, fastest first.


**Explanation returned with the result:**

> For each sales rep, this returns how many deals they closed won in 2026 year to date and the average number of days from opportunity creation to close, fastest rep first.


#### Query 1 · 75 groups · 1578 ms

**SQL (readable form — not what goes over the wire):**

```sql
SELECT opportunities.assigned_user_id, COUNT(opportunities.id) AS closed_won_deals, ROUND(AVG(DATEDIFF(opportunities.closed_date, opportunities.created_at)), 1) AS avg_days_to_close
FROM opportunities
WHERE opportunities.sales_stage = 'Closed Won' AND opportunities.closed_date >= '2026-01-01 00:00:00' AND opportunities.closed_date <= '2026-08-18 23:59:59' AND opportunities.created_at IS NOT NULL
GROUP BY opportunities.assigned_user_id
ORDER BY avg_days_to_close ASC
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "opportunities.assigned_user_id, COUNT(opportunities.id) AS closed_won_deals, ROUND(AVG(DATEDIFF(opportunities.closed_date, opportunities.created_at)), 1) AS avg_days_to_close",
  "query": "opportunities.sales_stage = 'Closed Won' AND opportunities.closed_date >= '2026-01-01 00:00:00' AND opportunities.closed_date <= '2026-08-18 23:59:59' AND opportunities.created_at IS NOT NULL GROUP BY opportunities.assigned_user_id",
  "sort": "avg_days_to_close",
  "order_by": "ASC",
  "limit": 100,
  "offset": 0
 }
}
```

**Result:**

| assigned_user_name | closed_won_deals | avg_days_to_close |
|---|---|---|
| Prt Sarath Kumar | 4 | 0.0 |
| Prt Devendra Acharya | 30 | 0.0 |
| Prt H K Software | 22 | 0.0 |
| Prt Sukh Ram Prajapati | 2 | 0.0 |
| Prt Rinki Gupta | 10 | 0.0 |
| Prt Shivam Rawat | 2 | 0.0 |
| Prt Imran Khan | 8 | 0.0 |
| Prt Vinod Kumar | 6 | 0.0 |
| Prt Rekha Shetty | 2 | 0.0 |
| (unknown user) | 5 | 0.0 |
| Prt Shyamkumar Panchareddy | 22 | 0.0 |
| Prt Priyesh Shah | 1 | 0.0 |

_… 63 more rows not shown._


---

### M34 · Rep-wise weak opportunities (deals with no decision maker in contacts).

**Verdict:** ✅ ran

| From the sheet | |
|---|---|
| Category | Rep Performance |
| Modules / tables | `opportunities, users, contacts (via contact_opportunity)` |
| Key fields | `hierarchy='00', assigned_user_id` |
| Complexity | Hard |
| Existing query? | S12 |

*Captured 2026-08-18 12:34:01 · 100.7s end to end*

**Clarification ladder**

| It asked | Options offered | Answer given | Picked by |
|---|---|---|---|
| How should I identify a "decision maker" among the contacts linked to an opportunity? | Contact flagged as boss (boss_c) · Contact flagged as admin (admin_c) · Contact flagged as team leader/boss/admin (are_you_teamleader_boss_admi_c) · Contact hierarchy code (tell me which co… | **Contact flagged as boss (boss_c)** | first-option |
| Which period should the opportunities be from? | This month (Aug 2026) · This quarter (from 1 Jul 2026) · This year to date (from 1 Jan 2026) · All time | **This year to date (from 1 Jan 2026)** | hint |


**What it said it would do** (confirmed before running):

> Opportunities created this year to date (1 Jan 2026 onwards), grouped by assigned sales rep, showing how many have no linked contact flagged as boss (boss_c) — i.e. no decision maker — alongside the rep's total.


**Explanation returned with the result:**

> For each sales rep, the number of opportunities created since 1 January 2026 that have no linked contact flagged as boss (no decision maker), shown next to the rep's total and the count that do have one.


#### Query 1 · 83 groups · 1541 ms

**SQL (readable form — not what goes over the wire):**

```sql
SELECT opportunities.assigned_user_id, COUNT(DISTINCT opportunities.id) AS total_opportunities, COUNT(DISTINCT CASE WHEN contacts_cstm.boss_c = 1 THEN opportunities.id END) AS with_decision_maker, COUNT(DISTINCT opportunities.id) - COUNT(DISTINCT CASE WHEN contacts_cstm.boss_c = 1 THEN opportunities.id END) AS weak_opportunities
FROM opportunities
LEFT JOIN contact_opportunity ON contact_opportunity.opportunity_id = opportunities.id AND contact_opportunity.deleted_at IS NULL LEFT JOIN contacts ON contacts.id = contact_opportunity.contact_id AND contacts.deleted_at IS NULL LEFT JOIN contacts_cstm ON contacts_cstm.id_c = contacts.id
WHERE opportunities.created_at >= '2026-01-01 00:00:00'
GROUP BY opportunities.assigned_user_id
ORDER BY weak_opportunities DESC
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "opportunities.assigned_user_id, COUNT(DISTINCT opportunities.id) AS total_opportunities, COUNT(DISTINCT CASE WHEN contacts_cstm.boss_c = 1 THEN opportunities.id END) AS with_decision_maker, COUNT(DISTINCT opportunities.id) - COUNT(DISTINCT CASE WHEN contacts_cstm.boss_c = 1 THEN opportunities.id END) AS weak_opportunities FROM opportunities LEFT JOIN contact_opportunity ON contact_opportunity.opportunity_id = opportunities.id AND contact_opportunity.deleted_at IS NULL LEFT JOIN contacts ON contacts.id = contact_opportunity.contact_id AND contacts.deleted_at IS NULL LEFT JOIN contacts_cstm ON contacts_cstm.id_c = contacts.id",
  "query": "opportunities.created_at >= '2026-01-01 00:00:00' GROUP BY opportunities.assigned_user_id",
  "sort": "weak_opportunities",
  "order_by": "DESC",
  "limit": 100,
  "offset": 0
 }
}
```

**Result:**

| assigned_user_name | total_opportunities | with_decision_maker | weak_opportunities |
|---|---|---|---|
| Radhika Saraswat | 1928 | 0 | 1928 |
| Bhargav Halpati | 1843 | 0 | 1843 |
| Arman Khan | 929 | 0 | 929 |
| Dhaval Patel | 605 | 2 | 603 |
| Aditya Dubey | 663 | 153 | 510 |
| Prt Anita Jaiswal | 160 | 0 | 160 |
| Mustafa Ghia | 132 | 8 | 124 |
| Prt Yogesh Bhuvad. | 92 | 0 | 92 |
| Prt Satya Jat | 90 | 0 | 90 |
| Keyur Tandel | 128 | 40 | 88 |
| Prt Ajay Malik | 85 | 0 | 85 |
| Ashwathy Nair | 94 | 17 | 77 |

_… 71 more rows not shown._


---

### M35 · Which reps have zero pipeline for next month — needs immediate attention?

**Verdict:** ✅ ran

| From the sheet | |
|---|---|
| Category | Rep Performance |
| Modules / tables | `opportunities, users` |
| Key fields | `expected_closed_date, amount, assigned_user_id` |
| Complexity | Medium |
| Existing query? | No |

*Captured 2026-08-18 12:35:32 · 89.9s end to end*

**Clarification ladder**

| It asked | Options offered | Answer given | Picked by |
|---|---|---|---|
| How should I measure "pipeline" for next month (September 2026)? | Number of open opportunities expected to close in September · Total value (amount) of open opportunities expected to close in September · Both count and value side by side | **Total value (amount) of open opportunities expected to close in September** | hint |
| Which set of reps should I check for zero September pipeline? | Active users in the Sales department · Active users in Sales or Renewal departments · All active users · Every user who owns any opportunity | **Active users in the Sales department** | first-option |


**What it said it would do** (confirmed before running):

> One user-wise table covering every Active user in the Sales department, showing their total open-opportunity value expected to close in September 2026 — reps with a blank or zero September figure are the ones needing attention.


**Explanation returned with the result:**

> Lists every Active user in the Sales department alongside the total value and count of their still-open opportunities expected to close in September 2026, so reps with a blank or zero September figure stand out as needing attention.


#### Query 1 — Active Sales department reps · 13 records · 665 ms

**SQL (readable form — not what goes over the wire):**

```sql
SELECT users.id AS user_id, users.status AS user_status, users_cstm.user_dept_c AS department
FROM users
WHERE users.status = 'Active' AND users_cstm.user_dept_c = 'Sales'
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "users.id AS user_id, users.status AS user_status, users_cstm.user_dept_c AS department",
  "query": "users.status = 'Active' AND users_cstm.user_dept_c = 'Sales'",
  "limit": 100,
  "offset": 0
 }
}
```

**Result:**

| user_name | user_status | department |
|---|---|---|
| Sakshi Jha | Active | Sales |
| Pavan Joshi | Active | Sales |
| Abhijeet Singh | Active | Sales |
| Shreya Parekh | Active | Sales |
| Arman Khan | Active | Sales |
| Monika Shah | Active | Sales |
| Enjay Sales | Active | Sales |
| Prt Shivam Rawat | Active | Sales |
| Dhaval Patel | Active | Sales |
| Taufik Patel | Active | Sales |
| Mustafa Ghia | Active | Sales |
| Vrushali Parekh | Active | Sales |

_… 1 more rows not shown._


#### Query 2 — September 2026 open pipeline value per rep · 18 groups · 1772 ms

**SQL (readable form — not what goes over the wire):**

```sql
SELECT opportunities.assigned_user_id AS user_id, SUM(opportunities.amount) AS sept_open_pipeline_value, COUNT(opportunities.id) AS sept_open_opportunities
FROM opportunities
WHERE opportunities.expected_closed_date >= '2026-09-01 00:00:00' AND opportunities.expected_closed_date < '2026-10-01 00:00:00' AND opportunities.sales_stage NOT IN ('Closed Won', 'Closed Lost', 'Won_Discontinued', 'Closed Trial')
GROUP BY opportunities.assigned_user_id
ORDER BY sept_open_pipeline_value ASC
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "opportunities.assigned_user_id AS user_id, SUM(opportunities.amount) AS sept_open_pipeline_value, COUNT(opportunities.id) AS sept_open_opportunities",
  "query": "opportunities.expected_closed_date >= '2026-09-01 00:00:00' AND opportunities.expected_closed_date < '2026-10-01 00:00:00' AND opportunities.sales_stage NOT IN ('Closed Won', 'Closed Lost', 'Won_Discontinued', 'Closed Trial') GROUP BY opportunities.assigned_user_id",
  "sort": "sept_open_pipeline_value",
  "order_by": "ASC",
  "limit": 100,
  "offset": 0
 }
}
```

**Result:**

| user_name | sept_open_pipeline_value | sept_open_opportunities |
|---|---|---|
| Automation | 111000.00 | 3 |
| Arman Khan | 306350.00 | 5 |
| Dimple Patalia | 333000.00 | 3 |
| Hit Bhanushali | 341500.00 | 6 |
| Prt Harkirat Singh Bedi | 582000.00 | 2 |
| Abhijeet Singh | 628000.00 | 4 |
| Keyur Tandel | 726000.00 | 38 |
| Bhargav Halpati | 850629.00 | 106 |
| Monika Shah | 871440.00 | 23 |
| Pavan Joshi | 880000.00 | 11 |
| Shreya Parekh | 909000.00 | 6 |
| Radhika Saraswat | 917785.00 | 86 |

_… 6 more rows not shown._


---

### M36 · Product-wise sales contribution — revenue share % of total closed won.

**Verdict:** ✅ ran

| From the sheet | |
|---|---|
| Category | Product |
| Modules / tables | `opportunities` |
| Key fields | `product_sub_category, amount, sales_stage='Closed Won'` |
| Complexity | Medium |
| Existing query? | S10 |

*Captured 2026-08-18 12:37:02 · 89.2s end to end*

**Clarification ladder**

| It asked | Options offered | Answer given | Picked by |
|---|---|---|---|
| Which period should I cover for closed-won revenue? | This month (Aug 2026) · This quarter (Jul 2026 onward) · This year to date (2026) · All time | **This year to date (2026)** | hint |
| Which product field should I group the revenue by? | Product (products_c) — the product name on the opportunity · Product sub-category (product_sub_category) — the sub-category classification | **Product (products_c) — the product name on the opportunity** | first-option |
| Which date should place a won deal in 2026 year-to-date? | Closed date (when the deal was won) · Created date (when the opportunity was raised) · Expected close date | **Closed date (when the deal was won)** | hint |


**What it said it would do** (confirmed before running):

> Closed-won revenue by product (products_c) for 2026 year-to-date, based on closed_date, with each product's revenue, deal count, and its share of the total won revenue.


**Explanation returned with the result:**

> Closed-won revenue and deal count per product (products_c) for deals closed between 1 Jan 2026 and today, sorted by revenue descending, so each product's share of the total won revenue reads directly off the ranked rows.


#### Query 1 · 1 groups · 2686 ms

**SQL (readable form — not what goes over the wire):**

```sql
SELECT opportunities_cstm.products_c AS product, SUM(opportunities.amount) AS won_revenue, COUNT(opportunities.id) AS won_deals
FROM opportunities
WHERE opportunities.sales_stage = 'Closed Won' AND opportunities.closed_date >= '2026-01-01 00:00:00' AND opportunities.closed_date <= NOW()
GROUP BY opportunities_cstm.products_c
ORDER BY won_revenue DESC
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "opportunities_cstm.products_c AS product, SUM(opportunities.amount) AS won_revenue, COUNT(opportunities.id) AS won_deals",
  "query": "opportunities.sales_stage = 'Closed Won' AND opportunities.closed_date >= '2026-01-01 00:00:00' AND opportunities.closed_date <= NOW() GROUP BY opportunities_cstm.products_c",
  "sort": "won_revenue",
  "order_by": "DESC",
  "limit": 100,
  "offset": 0
 }
}
```

**Result:**

| product | won_revenue | won_deals |
|---|---|---|
| Not Known | 97452062.15 | 6256 |


---

### M37 · Product-wise lead count — which products generate the most interest?

**Verdict:** ✅ ran

| From the sheet | |
|---|---|
| Category | Product |
| Modules / tables | `leads` |
| Key fields | `product_sub_category` |
| Complexity | Simple |
| Existing query? | S5 (partial) |

*Captured 2026-08-18 12:37:52 · 49.6s end to end*

**Clarification ladder**

| It asked | Options offered | Answer given | Picked by |
|---|---|---|---|
| Which period should I count leads over? | This month (Aug 2026) · This quarter (Jul 2026 to now) · This year to date (2026) · Last 12 months · All time | **This year to date (2026)** | hint |
| Which product field should I group by? | Product sub-category on the lead (e.g. Sangam CRM, Sandesh Chat, Sugam PRO) · Products of interest custom field (e.g. Enjay CRM, whitepapers, Tally Cloud) · Product category custom field (S… | **Product sub-category on the lead (e.g. Sangam CRM, Sandesh Chat, Sugam PRO)** | first-option |


**What it said it would do** (confirmed before running):

> Leads created in 2026 year to date, grouped by product sub-category, showing lead count per product, highest first.


**Explanation returned with the result:**

> Counts leads created since 1 January 2026, grouped by their product sub-category, with the most-requested products listed first.


#### Query 1 · 32 groups · 1159 ms

**SQL (readable form — not what goes over the wire):**

```sql
SELECT leads.product_sub_category, COUNT(leads.id) AS total_leads
FROM leads
WHERE leads.created_at >= '2026-01-01 00:00:00' AND leads.product_sub_category IS NOT NULL
GROUP BY leads.product_sub_category
ORDER BY total_leads DESC
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "leads.product_sub_category, COUNT(leads.id) AS total_leads",
  "query": "leads.created_at >= '2026-01-01 00:00:00' AND leads.product_sub_category IS NOT NULL GROUP BY leads.product_sub_category",
  "sort": "total_leads",
  "order_by": "DESC",
  "limit": 100,
  "offset": 0
 }
}
```

**Result:**

| product_sub_category | total_leads |
|---|---|
| Sanchay CRM | 3100 |
| Sangam CRM Medical | 2751 |
| tallycloud | 1135 |
| Sanchay ONE | 459 |
| sangam_crm | 407 |
| Saaransh | 143 |
| Partnership | 138 |
| Sarathi Field Tracking App | 133 |
| Samvad Tele Caller App | 87 |
| Sandesh Chat | 65 |
| Enjay Synapse | 32 |
| Samvad Standard | 26 |

_… 20 more rows not shown._


---

### M38 · Product-wise conversion rate — leads to won deals — which product converts best?

**Verdict:** ✅ ran

| From the sheet | |
|---|---|
| Category | Product |
| Modules / tables | `leads, opportunities (via opportunity_lead)` |
| Key fields | `product_sub_category, status, sales_stage` |
| Complexity | Hard |
| Existing query? | No |

*Captured 2026-08-18 12:38:52 · 58.3s end to end*

**Clarification ladder**

| It asked | Options offered | Answer given | Picked by |
|---|---|---|---|
| Which period should I measure this over? | This month (Aug 2026) · This quarter (Jul 2026 onwards) · This year to date (2026) · Last 12 months · All time | **This year to date (2026)** | hint |


**What it said it would do** (confirmed before running):

> Product-wise conversion for 2026 year to date, as one merged table keyed on product_sub_category: from leads, total leads created and how many reached Converted status (with a lead conversion %); from opportunities, how many closed Won and their value. Both sides use product_sub_category, the only product field whose values line up across leads and opportunities (leads.products_c holds content assets like whitepapers, so it is not comparable).


**Explanation returned with the result:**

> For 2026 year to date, one merged table per product sub-category showing leads created, leads converted and lead conversion %, alongside opportunities created, deals closed won and won value.


#### Query 1 — Leads by product · 32 groups · 770 ms

**SQL (readable form — not what goes over the wire):**

```sql
SELECT leads.product_sub_category AS product, COUNT(leads.id) AS total_leads, SUM(CASE WHEN leads.status = 'Converted' THEN 1 ELSE 0 END) AS converted_leads, ROUND(SUM(CASE WHEN leads.status = 'Converted' THEN 1 ELSE 0 END) / 0.01 / COUNT(leads.id), 2) AS lead_conversion_pct
FROM leads
WHERE leads.created_at >= '2026-01-01 00:00:00' AND leads.product_sub_category IS NOT NULL
GROUP BY leads.product_sub_category
ORDER BY lead_conversion_pct DESC
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "leads.product_sub_category AS product, COUNT(leads.id) AS total_leads, SUM(CASE WHEN leads.status = 'Converted' THEN 1 ELSE 0 END) AS converted_leads, ROUND(SUM(CASE WHEN leads.status = 'Converted' THEN 1 ELSE 0 END) / 0.01 / COUNT(leads.id), 2) AS lead_conversion_pct",
  "query": "leads.created_at >= '2026-01-01 00:00:00' AND leads.product_sub_category IS NOT NULL GROUP BY leads.product_sub_category",
  "sort": "lead_conversion_pct",
  "order_by": "DESC",
  "limit": 100,
  "offset": 0
 }
}
```

**Result:**

| product | total_leads | converted_leads | lead_conversion_pct |
|---|---|---|---|
| Lead_Reward | 1 | 1 | 100.00 |
| Course | 1 | 1 | 100.00 |
| Sugam PRO | 1 | 1 | 100.00 |
| tallycloud | 1135 | 982 | 86.52 |
| Sangam CRM ITSM | 13 | 11 | 84.62 |
| Sangam CRM QSR | 2 | 1 | 50.00 |
| Enjay Synapse | 32 | 14 | 43.75 |
| AI Voice Chat Analysis | 8 | 3 | 37.50 |
| Sandesh Chat | 65 | 22 | 33.85 |
| Saaransh | 143 | 40 | 27.97 |
| Samvad Standard | 26 | 7 | 26.92 |
| Sarathi Field Tracking App | 133 | 35 | 26.32 |

_… 20 more rows not shown._


#### Query 2 — Won opportunities by product · 24 groups · 1797 ms

**SQL (readable form — not what goes over the wire):**

```sql
SELECT opportunities.product_sub_category AS product, COUNT(opportunities.id) AS total_opportunities, SUM(CASE WHEN opportunities.sales_stage = 'Closed Won' THEN 1 ELSE 0 END) AS won_deals, SUM(CASE WHEN opportunities.sales_stage = 'Closed Won' THEN opportunities.amount ELSE 0 END) AS won_amount
FROM opportunities
WHERE opportunities.created_at >= '2026-01-01 00:00:00' AND opportunities.product_sub_category IS NOT NULL
GROUP BY opportunities.product_sub_category
ORDER BY won_deals DESC
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "opportunities.product_sub_category AS product, COUNT(opportunities.id) AS total_opportunities, SUM(CASE WHEN opportunities.sales_stage = 'Closed Won' THEN 1 ELSE 0 END) AS won_deals, SUM(CASE WHEN opportunities.sales_stage = 'Closed Won' THEN opportunities.amount ELSE 0 END) AS won_amount",
  "query": "opportunities.created_at >= '2026-01-01 00:00:00' AND opportunities.product_sub_category IS NOT NULL GROUP BY opportunities.product_sub_category",
  "sort": "won_deals",
  "order_by": "DESC",
  "limit": 100,
  "offset": 0
 }
}
```

**Result:**

| product | total_opportunities | won_deals | won_amount |
|---|---|---|---|
| tallycloud | 6263 | 5107 | 35413902.69 |
| sangam_crm | 556 | 378 | 36054852.47 |
| Sanchay CRM | 233 | 106 | 6817362.64 |
| Enjay Synapse | 150 | 95 | 2933293.72 |
| Sandesh Chat | 143 | 51 | 1046200.00 |
| Sarathi Field Tracking App | 101 | 46 | 934889.82 |
| Samvad Tele Caller App | 40 | 20 | 294440.00 |
| Sanchay ONE | 30 | 16 | 486000.00 |
| Sugam PRO | 17 | 15 | 1244500.00 |
| SynapseMini | 19 | 15 | 567500.01 |
| Enjay Synapse CRM | 9 | 7 | 171100.03 |
| Saaransh | 70 | 6 | 61280.00 |

_… 12 more rows not shown._


#### Merged result — one row per `product`

> A blank cell means *that side had no row for this key* — not a zero.

| product | total_leads | converted_leads | lead_conversion_pct | total_opportunities | won_deals | won_amount |
|---|---|---|---|---|---|---|
| Lead_Reward | 1 | 1 | 100.00 | 1 | 0 | 0.00 |
| Course | 1 | 1 | 100.00 |  |  |  |
| Sugam PRO | 1 | 1 | 100.00 | 17 | 15 | 1244500.00 |
| tallycloud | 1135 | 982 | 86.52 | 6263 | 5107 | 35413902.69 |
| Sangam CRM ITSM | 13 | 11 | 84.62 | 15 | 3 | 239900.00 |
| Sangam CRM QSR | 2 | 1 | 50.00 | 1 | 0 | 0.00 |
| Enjay Synapse | 32 | 14 | 43.75 | 150 | 95 | 2933293.72 |
| AI Voice Chat Analysis | 8 | 3 | 37.50 |  |  |  |
| Sandesh Chat | 65 | 22 | 33.85 | 143 | 51 | 1046200.00 |
| Saaransh | 143 | 40 | 27.97 | 70 | 6 | 61280.00 |
| Samvad Standard | 26 | 7 | 26.92 | 7 | 1 | 15000.00 |
| Sarathi Field Tracking App | 133 | 35 | 26.32 | 101 | 46 | 934889.82 |

_… 23 more rows not shown._


---

### M39 · Month-on-month revenue trend for Tally on Cloud specifically.

**Verdict:** ⚠️ zero rows — ran cleanly but returned nothing — check the filter

| From the sheet | |
|---|---|
| Category | Product |
| Modules / tables | `opportunities` |
| Key fields | `product_sub_category='Tally on Cloud', closed_date, amount` |
| Complexity | Medium |
| Existing query? | No |

*Captured 2026-08-18 12:40:14 · 81.7s end to end*

**Clarification ladder**

| It asked | Options offered | Answer given | Picked by |
|---|---|---|---|
| Which period should the month-on-month trend cover? | Last 12 months (Sep 2025 – Aug 2026) · This year to date (Jan–Aug 2026) · Last 24 months · All time | **This year to date (Jan–Aug 2026)** | hint |
| Which figure should I total as revenue for each month? | Deal amount on Closed Won opportunities (amount) · Total contract value on Closed Won opportunities (total_contract_value_c) · Gross profit on Closed Won opportunities (gross_profit) | **Deal amount on Closed Won opportunities (amount)** | hint |
| Which date should place each Closed Won deal into a month? | Closed date (closed_date) · Created date (created_at) · Expected close date (expected_closed_date) · Payment received date (payment_received_date_c) | **Closed date (closed_date)** | first-option |


**What it said it would do** (confirmed before running):

> Month-on-month Closed Won revenue for Tally on Cloud, Jan–Aug 2026, totalling deal amount by closed_date month.


**Explanation returned with the result:**

> Monthly count and total deal amount of Closed Won Tally on Cloud opportunities, placed by closed date, for January to August 2026.


#### Query 1 · 0 groups · 1578 ms

**SQL (readable form — not what goes over the wire):**

```sql
SELECT DATE_FORMAT(opportunities.closed_date, '%Y-%m') AS close_month, COUNT(opportunities.id) AS won_deals, SUM(opportunities.amount) AS won_amount
FROM opportunities
WHERE opportunities.sales_stage = 'Closed Won' AND opportunities_cstm.products_c = 'tallycloud' AND opportunities.closed_date >= '2026-01-01 00:00:00' AND opportunities.closed_date < '2026-09-01 00:00:00'
GROUP BY close_month
ORDER BY close_month ASC
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "DATE_FORMAT(opportunities.closed_date, '%Y-%m') AS close_month, COUNT(opportunities.id) AS won_deals, SUM(opportunities.amount) AS won_amount",
  "query": "opportunities.sales_stage = 'Closed Won' AND opportunities_cstm.products_c = 'tallycloud' AND opportunities.closed_date >= '2026-01-01 00:00:00' AND opportunities.closed_date < '2026-09-01 00:00:00' GROUP BY DATE_FORMAT(opportunities.closed_date, '%Y-%m')",
  "sort": "close_month",
  "order_by": "ASC",
  "limit": 100,
  "offset": 0
 }
}
```

**Result:**

_no columns returned_


**Warnings:**

- group_by uses select alias(es) close_month; the endpoint's pagination count query cannot see them.


---

### M40 · City-wise lead count for each product — where's the demand?

**Verdict:** ⚠️ capped — hit the 100-row cap — a prefix, not the whole set

| From the sheet | |
|---|---|
| Category | Geography |
| Modules / tables | `leads` |
| Key fields | `city, product_sub_category` |
| Complexity | Simple |
| Existing query? | S5 |

*Captured 2026-08-18 12:41:03 · 47.5s end to end*

**Clarification ladder**

| It asked | Options offered | Answer given | Picked by |
|---|---|---|---|
| Which period should I count leads over? | This month (Aug 2026) · This quarter (Jul 2026 to now) · This year to date (2026) · Last 12 months · All time | **This year to date (2026)** | hint |
| Which product field should I break the cities down by? | Product sub-category (e.g. Sangam CRM, Sandesh Chat, Sugam PRO) · Products (e.g. Enjay CRM, Tally Cloud, whitepaper/product-deck interest) | **Product sub-category (e.g. Sangam CRM, Sandesh Chat, Sugam PRO)** | first-option |


**What it said it would do** (confirmed before running):

> Lead counts by city and product sub-category, for leads created in 2026 year to date.


**Explanation returned with the result:**

> Counts leads created since 1 January 2026, one row per city and product sub-category combination, with the highest-volume combinations first.


#### Query 1 · 100 groups · 973 ms

**SQL (readable form — not what goes over the wire):**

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
| Pune | tallycloud | 185 |
| Mumbai | Sanchay CRM | 150 |
| Mumbai | tallycloud | 143 |
| Hyderabad | tallycloud | 70 |
| Mumbai | sangam_crm | 50 |
| Chennai | Sangam CRM Medical | 48 |
| Bengaluru | tallycloud | 44 |
| Chennai | tallycloud | 40 |
| Indore | tallycloud | 39 |
| Ahmedabad | Sanchay CRM | 36 |
| Pune | Sanchay CRM | 35 |

_… 88 more rows not shown._


> ⚠️ **Capped at 100 rows** (`RESULT_LIMIT`). There may be more — this is a prefix, ordered as the SQL says.


---

### M41 · City-wise leads and opportunities YTD vs same period last year — growing or not?

**Verdict:** ⚠️ partial merge — at least one side hit the row cap

| From the sheet | |
|---|---|
| Category | Geography |
| Modules / tables | `leads, opportunities (city via account_opportunity → accounts)` |
| Key fields | `city, created_at` |
| Complexity | Hard |
| Existing query? | S13a/b |

*Captured 2026-08-18 12:42:31 · 86.8s end to end*

**Clarification ladder**

| It asked | Options offered | Answer given | Picked by |
|---|---|---|---|
| For the opportunities side, should I measure the number of opportunities, the total amount, or both? | Count of opportunities only · Total amount only · Both count and amount | **Count of opportunities only** | first-option |
| Opportunities have no city of their own — the city has to come from the linked account, and opportunities carry two pop… | Primary account link (50,915 links) · Secondary account link (50,140 links) | **Primary account link (50,915 links)** | first-option |


**What it said it would do** (confirmed before running):

> City-wise comparison of leads and opportunity counts for 2026 year-to-date (1 Jan–18 Aug 2026) against the same window last year (1 Jan–18 Aug 2025), merged into one table with a growth figure for each side.


**Explanation returned with the result:**

> For each city, lead counts and opportunity counts created between 1 January and 18 August in 2026 and in 2025, with the percentage change for each, merged into one city-wise table.


#### Query 1 — Leads by city — YTD 2026 vs same period 2025 · 100 groups · 2490 ms

**SQL (readable form — not what goes over the wire):**

```sql
SELECT leads.city AS city, SUM(CASE WHEN leads.created_at >= '2026-01-01 00:00:00' AND leads.created_at < '2026-08-19 00:00:00' THEN 1 ELSE 0 END) AS leads_2026_ytd, SUM(CASE WHEN leads.created_at >= '2025-01-01 00:00:00' AND leads.created_at < '2025-08-19 00:00:00' THEN 1 ELSE 0 END) AS leads_2025_same_period, ROUND((SUM(CASE WHEN leads.created_at >= '2026-01-01 00:00:00' AND leads.created_at < '2026-08-19 00:00:00' THEN 1 ELSE 0 END) - SUM(CASE WHEN leads.created_at >= '2025-01-01 00:00:00' AND leads.created_at < '2025-08-19 00:00:00' THEN 1 ELSE 0 END)) / 0.01 / NULLIF(SUM(CASE WHEN leads.created_at >= '2025-01-01 00:00:00' AND leads.created_at < '2025-08-19 00:00:00' THEN 1 ELSE 0 END), 0), 2) AS leads_growth_pct
FROM leads
WHERE (leads.created_at >= '2026-01-01 00:00:00' AND leads.created_at < '2026-08-19 00:00:00') OR (leads.created_at >= '2025-01-01 00:00:00' AND leads.created_at < '2025-08-19 00:00:00')
GROUP BY leads.city
ORDER BY leads_2026_ytd DESC
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "leads.city AS city, SUM(CASE WHEN leads.created_at >= '2026-01-01 00:00:00' AND leads.created_at < '2026-08-19 00:00:00' THEN 1 ELSE 0 END) AS leads_2026_ytd, SUM(CASE WHEN leads.created_at >= '2025-01-01 00:00:00' AND leads.created_at < '2025-08-19 00:00:00' THEN 1 ELSE 0 END) AS leads_2025_same_period, ROUND((SUM(CASE WHEN leads.created_at >= '2026-01-01 00:00:00' AND leads.created_at < '2026-08-19 00:00:00' THEN 1 ELSE 0 END) - SUM(CASE WHEN leads.created_at >= '2025-01-01 00:00:00' AND leads.created_at < '2025-08-19 00:00:00' THEN 1 ELSE 0 END)) / 0.01 / NULLIF(SUM(CASE WHEN leads.created_at >= '2025-01-01 00:00:00' AND leads.created_at < '2025-08-19 00:00:00' THEN 1 ELSE 0 END), 0), 2) AS leads_growth_pct",
  "query": "(leads.created_at >= '2026-01-01 00:00:00' AND leads.created_at < '2026-08-19 00:00:00') OR (leads.created_at >= '2025-01-01 00:00:00' AND leads.created_at < '2025-08-19 00:00:00') GROUP BY leads.city",
  "sort": "leads_2026_ytd",
  "order_by": "DESC",
  "limit": 100,
  "offset": 0
 }
}
```

**Result:**

| city | leads_2026_ytd | leads_2025_same_period | leads_growth_pct |
|---|---|---|---|
|  | 4052 | 2445 | 65.73 |
| Chennai | 1799 | 75 | 2298.67 |
| Mumbai | 452 | 1479 | -69.44 |
| Pune | 269 | 619 | -56.54 |
| Ahmedabad | 149 | 129 | 15.50 |
| Delhi | 99 | 167 | -40.72 |
| Hyderabad | 96 | 85 | 12.94 |
| Bengaluru | 90 | 109 | -17.43 |
|  | 85 | 62 | 37.10 |
| Kolkata | 64 | 71 | -9.86 |
| Indore | 60 | 57 | 5.26 |
| Dubai | 42 | 34 | 23.53 |

_… 88 more rows not shown._


> ⚠️ **Capped at 100 rows** (`RESULT_LIMIT`). There may be more — this is a prefix, ordered as the SQL says.


#### Query 2 — Opportunities by city — YTD 2026 vs same period 2025 · 100 groups · 2613 ms

**SQL (readable form — not what goes over the wire):**

```sql
SELECT accounts.city AS city, SUM(CASE WHEN opportunities.created_at >= '2026-01-01 00:00:00' AND opportunities.created_at < '2026-08-19 00:00:00' THEN 1 ELSE 0 END) AS opportunities_2026_ytd, SUM(CASE WHEN opportunities.created_at >= '2025-01-01 00:00:00' AND opportunities.created_at < '2025-08-19 00:00:00' THEN 1 ELSE 0 END) AS opportunities_2025_same_period, ROUND((SUM(CASE WHEN opportunities.created_at >= '2026-01-01 00:00:00' AND opportunities.created_at < '2026-08-19 00:00:00' THEN 1 ELSE 0 END) - SUM(CASE WHEN opportunities.created_at >= '2025-01-01 00:00:00' AND opportunities.created_at < '2025-08-19 00:00:00' THEN 1 ELSE 0 END)) / 0.01 / NULLIF(SUM(CASE WHEN opportunities.created_at >= '2025-01-01 00:00:00' AND opportunities.created_at < '2025-08-19 00:00:00' THEN 1 ELSE 0 END), 0), 2) AS opportunities_growth_pct
FROM opportunities
JOIN account_opportunity ON account_opportunity.opportunity_id = opportunities.id AND account_opportunity.deleted_at IS NULL JOIN accounts ON accounts.id = account_opportunity.account_id AND accounts.deleted_at IS NULL
WHERE (opportunities.created_at >= '2026-01-01 00:00:00' AND opportunities.created_at < '2026-08-19 00:00:00') OR (opportunities.created_at >= '2025-01-01 00:00:00' AND opportunities.created_at < '2025-08-19 00:00:00')
GROUP BY accounts.city
ORDER BY opportunities_2026_ytd DESC
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "accounts.city AS city, SUM(CASE WHEN opportunities.created_at >= '2026-01-01 00:00:00' AND opportunities.created_at < '2026-08-19 00:00:00' THEN 1 ELSE 0 END) AS opportunities_2026_ytd, SUM(CASE WHEN opportunities.created_at >= '2025-01-01 00:00:00' AND opportunities.created_at < '2025-08-19 00:00:00' THEN 1 ELSE 0 END) AS opportunities_2025_same_period, ROUND((SUM(CASE WHEN opportunities.created_at >= '2026-01-01 00:00:00' AND opportunities.created_at < '2026-08-19 00:00:00' THEN 1 ELSE 0 END) - SUM(CASE WHEN opportunities.created_at >= '2025-01-01 00:00:00' AND opportunities.created_at < '2025-08-19 00:00:00' THEN 1 ELSE 0 END)) / 0.01 / NULLIF(SUM(CASE WHEN opportunities.created_at >= '2025-01-01 00:00:00' AND opportunities.created_at < '2025-08-19 00:00:00' THEN 1 ELSE 0 END), 0), 2) AS opportunities_growth_pct FROM opportunities JOIN account_opportunity ON account_opportunity.opportunity_id = opportunities.id AND account_opportunity.deleted_at IS NULL JOIN accounts ON accounts.id = account_opportunity.account_id AND accounts.deleted_at IS NULL",
  "query": "(opportunities.created_at >= '2026-01-01 00:00:00' AND opportunities.created_at < '2026-08-19 00:00:00') OR (opportunities.created_at >= '2025-01-01 00:00:00' AND opportunities.created_at < '2025-08-19 00:00:00') GROUP BY accounts.city",
  "sort": "opportunities_2026_ytd",
  "order_by": "DESC",
  "limit": 100,
  "offset": 0
 }
}
```

**Result:**

| city | opportunities_2026_ytd | opportunities_2025_same_period | opportunities_growth_pct |
|---|---|---|---|
| Mumbai | 1623 | 1463 | 10.94 |
| Pune | 796 | 605 | 31.57 |
| Bengaluru | 353 | 240 | 47.08 |
| Indore | 322 | 243 | 32.51 |
| Ahmedabad | 306 | 252 | 21.43 |
| Guwahati | 301 | 213 | 41.31 |
| Hyderabad | 299 | 196 | 52.55 |
| Chennai | 241 | 150 | 60.67 |
| Delhi | 241 | 284 | -15.14 |
| Surat | 124 | 125 | -0.80 |
| Kolkata | 107 | 83 | 28.92 |
| Dubai | 101 | 69 | 46.38 |

_… 88 more rows not shown._


> ⚠️ **Capped at 100 rows** (`RESULT_LIMIT`). There may be more — this is a prefix, ordered as the SQL says.


#### Merged result — one row per `city`

> ⚠️ **Partial merge.** These sides hit the row cap: Leads by city — YTD 2026 vs same period 2025, Opportunities by city — YTD 2026 vs same period 2025

> A blank cell means *that side had no row for this key* — not a zero.

| city | leads_2026_ytd | leads_2025_same_period | leads_growth_pct | opportunities_2026_ytd | opportunities_2025_same_period | opportunities_growth_pct |
|---|---|---|---|---|---|---|
|  | 4052 | 2445 | 65.73 | 74 | 61 | 21.31 |
| Chennai | 1799 | 75 | 2298.67 | 241 | 150 | 60.67 |
| Mumbai | 452 | 1479 | -69.44 | 1623 | 1463 | 10.94 |
| Pune | 269 | 619 | -56.54 | 796 | 605 | 31.57 |
| Ahmedabad | 149 | 129 | 15.50 | 306 | 252 | 21.43 |
| Delhi | 99 | 167 | -40.72 | 241 | 284 | -15.14 |
| Hyderabad | 96 | 85 | 12.94 | 299 | 196 | 52.55 |
| Bengaluru | 90 | 109 | -17.43 | 353 | 240 | 47.08 |
|  | 85 | 62 | 37.10 | 28 | 12 | 133.33 |
| Kolkata | 64 | 71 | -9.86 | 107 | 83 | 28.92 |
| Indore | 60 | 57 | 5.26 | 322 | 243 | 32.51 |
| Dubai | 42 | 34 | 23.53 | 101 | 69 | 46.38 |

_… 127 more rows not shown._


---

### M42 · Top 10 cities by revenue (closed won) — where do we earn the most?

**Verdict:** ⚠️ capped — hit the 100-row cap — a prefix, not the whole set

| From the sheet | |
|---|---|
| Category | Geography |
| Modules / tables | `opportunities, accounts (via account_opportunity)` |
| Key fields | `accounts.city, amount, sales_stage='Closed Won'` |
| Complexity | Hard |
| Existing query? | No |

*Captured 2026-08-18 12:43:21 · 49.6s end to end*

**Clarification ladder**

| It asked | Options offered | Answer given | Picked by |
|---|---|---|---|
| Which period should I use for closed-won revenue? | This year to date (2026) · Last 12 months · This quarter · All time | **This year to date (2026)** | hint |
| Opportunities link to accounts through two well-populated relationships — which one should I use to get the city? | The main account link (50,915 links) · The second account link (50,140 links) | **The main account link (50,915 links)** | first-option |


**What it said it would do** (confirmed before running):

> Top 10 cities by closed-won revenue for 2026 year to date, using the main Account–Opportunity link (account_opportunity) to get each opportunity's city.


**Explanation returned with the result:**

> Total closed-won opportunity value and deal count for each account city, for deals closed between 1 January 2026 and today, highest revenue first.


#### Query 1 · 100 groups · 2852 ms

**SQL (readable form — not what goes over the wire):**

```sql
SELECT accounts.city AS city, SUM(opportunities.amount) AS won_revenue, COUNT(opportunities.id) AS won_deals
FROM opportunities
JOIN account_opportunity ON account_opportunity.opportunity_id = opportunities.id AND account_opportunity.deleted_at IS NULL JOIN accounts ON accounts.id = account_opportunity.account_id AND accounts.deleted_at IS NULL
WHERE opportunities.sales_stage = 'Closed Won' AND opportunities.closed_date >= '2026-01-01 00:00:00' AND opportunities.closed_date <= '2026-08-18 23:59:59' AND accounts.city IS NOT NULL AND accounts.city != ''
GROUP BY accounts.city
ORDER BY won_revenue DESC
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "accounts.city AS city, SUM(opportunities.amount) AS won_revenue, COUNT(opportunities.id) AS won_deals FROM opportunities JOIN account_opportunity ON account_opportunity.opportunity_id = opportunities.id AND account_opportunity.deleted_at IS NULL JOIN accounts ON accounts.id = account_opportunity.account_id AND accounts.deleted_at IS NULL",
  "query": "opportunities.sales_stage = 'Closed Won' AND opportunities.closed_date >= '2026-01-01 00:00:00' AND opportunities.closed_date <= '2026-08-18 23:59:59' AND accounts.city IS NOT NULL AND accounts.city != '' GROUP BY accounts.city",
  "sort": "won_revenue",
  "order_by": "DESC",
  "limit": 100,
  "offset": 0
 }
}
```

**Result:**

| city | won_revenue | won_deals |
|---|---|---|
| Mumbai | 23777539.66 | 1373 |
| Delhi | 12702293.01 | 193 |
| Pune | 10385635.71 | 662 |
| Bengaluru | 3596376.00 | 293 |
| Surat | 3120806.05 | 86 |
| Ahmedabad | 3031070.01 | 222 |
| Chennai | 2692732.68 | 199 |
| Vapi | 1867943.00 | 42 |
| Hyderabad | 1618473.00 | 260 |
| Guwahati | 1568267.50 | 252 |
| Vadodara | 1421390.00 | 34 |
| Noida | 1362551.00 | 43 |

_… 88 more rows not shown._


> ⚠️ **Capped at 100 rows** (`RESULT_LIMIT`). There may be more — this is a prefix, ordered as the SQL says.


---

### M43 · State-wise lead distribution — are we too concentrated in one state?

**Verdict:** ⚠️ capped — hit the 100-row cap — a prefix, not the whole set

| From the sheet | |
|---|---|
| Category | Geography |
| Modules / tables | `leads` |
| Key fields | `state` |
| Complexity | Simple |
| Existing query? | No |

*Captured 2026-08-18 12:44:01 · 38.6s end to end*

**Clarification ladder**

| It asked | Options offered | Answer given | Picked by |
|---|---|---|---|
| Which period should I count leads over? | This month (Aug 2026) · This year to date (2026) · Last 12 months · All time | **This year to date (2026)** | hint |


**What it said it would do** (confirmed before running):

> Leads created in 2026 year to date, grouped by state, showing lead count and each state's share of the YTD total, sorted by lead count descending.


**Explanation returned with the result:**

> Leads created since 1 January 2026 counted per state, largest state first, so concentration is visible from each state's share of the column total.


#### Query 1 · 100 groups · 578 ms

**SQL (readable form — not what goes over the wire):**

```sql
SELECT leads.state AS state, COUNT(leads.id) AS total_leads
FROM leads
WHERE leads.created_at >= '2026-01-01 00:00:00' AND leads.state IS NOT NULL AND leads.state != ''
GROUP BY leads.state
ORDER BY total_leads DESC
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "leads.state AS state, COUNT(leads.id) AS total_leads",
  "query": "leads.created_at >= '2026-01-01 00:00:00' AND leads.state IS NOT NULL AND leads.state != '' GROUP BY leads.state",
  "sort": "total_leads",
  "order_by": "DESC",
  "limit": 100,
  "offset": 0
 }
}
```

**Result:**

| state | total_leads |
|---|---|
| Tamil Nadu | 1760 |
| Maharashtra | 706 |
| Gujarat | 356 |
| Karnataka | 133 |
| Delhi | 106 |
| Telangana | 96 |
| Uttar Pradesh | 79 |
| Madhya Pradesh | 77 |
| West Bengal | 72 |
| Rajasthan | 61 |
| Haryana | 52 |
| Dubai | 36 |

_… 88 more rows not shown._


> ⚠️ **Capped at 100 rows** (`RESULT_LIMIT`). There may be more — this is a prefix, ordered as the SQL says.


---

### M44 · How many renewal opportunities are due in the next 60 days — by product?

**Verdict:** ✅ ran

| From the sheet | |
|---|---|
| Category | Renewal |
| Modules / tables | `opportunities` |
| Key fields | `opportunity_type='Renewal', expected_closed_date, product_sub_category` |
| Complexity | Medium |
| Existing query? | No |

*Captured 2026-08-18 12:44:52 · 50.1s end to end*

**Clarification ladder**

| It asked | Options offered | Answer given | Picked by |
|---|---|---|---|
| Which date should "due in the next 60 days" be measured on? | Expected close date (expected_closed_date) · Contract end date (contract_end_date_c) | **Expected close date (expected_closed_date)** | first-option |
| Which product breakdown should I group by? | Product sub category (opportunities.product_sub_category) · Products custom field (products_c) | **Product sub category (opportunities.product_sub_category)** | first-option |


**What it said it would do** (confirmed before running):

> Renewal opportunities with an expected close date in the next 60 days (2026-08-18 to 2026-10-17), grouped by product sub category, showing how many there are and their total value.


**Explanation returned with the result:**

> Counts renewal opportunities with an expected close date between 2026-08-18 and 2026-10-17 and totals their amount, broken down by product sub category, highest count first.


#### Query 1 · 13 groups · 774 ms

**SQL (readable form — not what goes over the wire):**

```sql
SELECT opportunities.product_sub_category, COUNT(opportunities.id) AS renewal_opportunities, SUM(opportunities.amount) AS total_amount
FROM opportunities
WHERE opportunities.opportunity_type = 'Renewal' AND opportunities.expected_closed_date >= '2026-08-18 00:00:00' AND opportunities.expected_closed_date <= '2026-10-17 23:59:59'
GROUP BY opportunities.product_sub_category
ORDER BY renewal_opportunities DESC
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "opportunities.product_sub_category, COUNT(opportunities.id) AS renewal_opportunities, SUM(opportunities.amount) AS total_amount",
  "query": "opportunities.opportunity_type = 'Renewal' AND opportunities.expected_closed_date >= '2026-08-18 00:00:00' AND opportunities.expected_closed_date <= '2026-10-17 23:59:59' GROUP BY opportunities.product_sub_category",
  "sort": "renewal_opportunities",
  "order_by": "DESC",
  "limit": 100,
  "offset": 0
 }
}
```

**Result:**

| product_sub_category | renewal_opportunities | total_amount |
|---|---|---|
| tallycloud | 383 | 3155656.98 |
| sangam_crm | 61 | 6374851.30 |
| Sanchay CRM | 35 | 2159917.64 |
| Enjay Synapse | 25 | 506500.03 |
| Sarathi Field Tracking App | 12 | 231769.55 |
| Partnership | 9 | 740000.00 |
| Saaransh | 7 | 89280.00 |
| Sandesh Chat | 6 | 83500.00 |
| Samvad Tele Caller App | 3 | 50800.00 |
| Samvad Standard | 2 | 29750.00 |
| SynapseMini | 1 | 11500.01 |
| Sugam PRO | 1 | 64500.00 |

_… 1 more rows not shown._


---

### M45 · What is our renewal rate — renewals won vs renewals due — this quarter?

**Verdict:** ✅ ran

| From the sheet | |
|---|---|
| Category | Renewal |
| Modules / tables | `opportunities` |
| Key fields | `opportunity_type='Renewal', sales_stage, closed_date` |
| Complexity | Medium |
| Existing query? | No |

*Captured 2026-08-18 12:45:38 · 44.7s end to end*

**Clarification ladder**

| It asked | Options offered | Answer given | Picked by |
|---|---|---|---|
| Which date should decide that a renewal counts as falling in this quarter (2026-07-01 to now)? | Expected close date (when the renewal was due) · Actual closed date (when it was won or lost) · Created date (when the renewal opportunity was raised) | **Expected close date (when the renewal was due)** | hint |


**What it said it would do** (confirmed before running):

> Renewal rate for this quarter: all opportunities of type Renewal whose expected close date falls between 2026-07-01 and now, showing how many were due, how many were won, and won as a percentage of due.


**Explanation returned with the result:**

> Returns a single row with the number of Renewal opportunities due this quarter by expected close date, how many are Closed Won, and the won percentage.


#### Query 1 · 1 records · 1330 ms

**SQL (readable form — not what goes over the wire):**

```sql
SELECT COUNT(opportunities.id) AS renewals_due, SUM(CASE WHEN opportunities.sales_stage = 'Closed Won' THEN 1 ELSE 0 END) AS renewals_won, ROUND(SUM(CASE WHEN opportunities.sales_stage = 'Closed Won' THEN 1 ELSE 0 END) / 0.01 / COUNT(opportunities.id), 2) AS renewal_rate_pct
FROM opportunities
WHERE opportunities.opportunity_type = 'Renewal' AND opportunities.expected_closed_date >= '2026-07-01 00:00:00' AND opportunities.expected_closed_date <= NOW()
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "COUNT(opportunities.id) AS renewals_due, SUM(CASE WHEN opportunities.sales_stage = 'Closed Won' THEN 1 ELSE 0 END) AS renewals_won, ROUND(SUM(CASE WHEN opportunities.sales_stage = 'Closed Won' THEN 1 ELSE 0 END) / 0.01 / COUNT(opportunities.id), 2) AS renewal_rate_pct",
  "query": "opportunities.opportunity_type = 'Renewal' AND opportunities.expected_closed_date >= '2026-07-01 00:00:00' AND opportunities.expected_closed_date <= NOW()",
  "limit": 100,
  "offset": 0
 }
}
```

**Result:**

| renewals_due | renewals_won | renewal_rate_pct |
|---|---|---|
| 857 | 685 | 79.93 |


---

### M46 · Which renewal deals are overdue (expected close passed, still open)?

**Verdict:** ✅ ran

| From the sheet | |
|---|---|
| Category | Renewal |
| Modules / tables | `opportunities, users` |
| Key fields | `opportunity_type='Renewal', expected_closed_date, sales_stage, assigned_user_id` |
| Complexity | Medium |
| Existing query? | No |

*Captured 2026-08-18 12:46:31 · 52.8s end to end*

**Clarification ladder**

| It asked | Options offered | Answer given | Picked by |
|---|---|---|---|
| For an overdue renewal, which deals count as "still open"? | Every stage except Closed Won, Closed Lost, Won_Discontinued and Closed Trial (On Hold included) · Same, but exclude On Hold as well · Only active selling stages: Qualification Done, Demo, … | **Every stage except Closed Won, Closed Lost, Won_Discontinued and Closed Trial (On Hold included)** | first-option |


**What it said it would do** (confirmed before running):

> Renewal opportunities whose expected close date has already passed but which are still in an open stage — one row per deal, showing name, owner, expected close date, amount and current stage.


**Explanation returned with the result:**

> Lists every renewal opportunity whose expected close date has already passed while the deal is still in an open stage, oldest overdue first, with its owner, expected close date, amount and current stage.


#### Query 1 · 15 records · 1130 ms

**SQL (readable form — not what goes over the wire):**

```sql
SELECT opportunities.name AS opportunity_name, opportunities.assigned_user_id, opportunities.expected_closed_date, opportunities.amount, opportunities.sales_stage
FROM opportunities
WHERE opportunities.opportunity_type = 'Renewal' AND opportunities.expected_closed_date < '2026-08-18 00:00:00' AND opportunities.sales_stage NOT IN ('Closed Won', 'Closed Lost', 'Won_Discontinued', 'Closed Trial')
ORDER BY opportunities.expected_closed_date ASC
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "opportunities.name AS opportunity_name, opportunities.assigned_user_id, opportunities.expected_closed_date, opportunities.amount, opportunities.sales_stage",
  "query": "opportunities.opportunity_type = 'Renewal' AND opportunities.expected_closed_date < '2026-08-18 00:00:00' AND opportunities.sales_stage NOT IN ('Closed Won', 'Closed Lost', 'Won_Discontinued', 'Closed Trial')",
  "sort": "opportunities.expected_closed_date",
  "order_by": "ASC",
  "limit": 100,
  "offset": 0
 }
}
```

**Result:**

| opportunity_name | assigned_user_name | expected_closed_date | amount | sales_stage |
|---|---|---|---|---|
| Automation Opportunity For Chimera builders and infrastruct… | Radhika Saraswat | 2026-08-06 | 11700.00 | Demo |
| Automation Opportunity For Navpad Interior Solutions Pvt. L… | Radhika Saraswat | 2026-08-11 | 19200.00 | Demo |
| Automation Opportunity For Matangi Traders | Bhargav Halpati | 2026-08-12 | 5625.00 | Demo |
| Automation Opportunity For Rahul Soni Toc | Bhargav Halpati | 2026-08-12 | 2750.00 | Demo |
| Automation Opportunity For ANURAG SHARMA | Radhika Saraswat | 2026-08-12 | 2250.00 | Qualification Done |
| Automation Opportunity For SFJ Business Solutions Pvt Ltd | Radhika Saraswat | 2026-08-12 | 18750.00 | Qualification Done |
| Automation Opportunity For Tally on Cloud_1_Maheshwari Band… | Radhika Saraswat | 2026-08-12 | 4800.00 | Demo |
| Automation Opportunity For Ram Sahay Baijnath | Bhargav Halpati | 2026-08-13 | 6500.00 | Qualification Done |
| Automation Opportunity For Newsco Drilling Pvt. Ltd | Radhika Saraswat | 2026-08-13 | 3750.00 | Demo |
| Automation Opportunity For Narang Auto | Radhika Saraswat | 2026-08-13 | 3250.00 | Demo |
| Automation Opportunity For Sugam_01_Apex & Co | Radhika Saraswat | 2026-08-13 | 3250.00 | Demo |
| Automation Opportunity For Dadco international pvt ltd | Radhika Saraswat | 2026-08-13 | 13650.00 | Qualification Done |

_… 3 more rows not shown._


---

### M47 · Renewal revenue vs new business revenue — month-on-month trend for the last 12 months.

**Verdict:** ✅ ran

| From the sheet | |
|---|---|
| Category | Renewal |
| Modules / tables | `opportunities` |
| Key fields | `opportunity_type, amount, closed_date, sales_stage='Closed Won'` |
| Complexity | Medium |
| Existing query? | No |

*Captured 2026-08-18 12:47:35 · 62.9s end to end*

**Clarification ladder**

| It asked | Options offered | Answer given | Picked by |
|---|---|---|---|
| Which deals should count as revenue for each month? | Only Closed Won deals, bucketed by their closed month · Only Closed Won deals, bucketed by the month the opportunity was created · All opportunities regardless of stage, bucketed by created… | **Only Closed Won deals, bucketed by their closed month** | hint |
| How should the two buckets be defined? `opportunity_type` holds five values: New, Renewal, Customization, Additional Us… | Renewal vs New only (other three types excluded) · Renewal vs all non-renewal types combined as new business · One column per opportunity_type, so nothing is lumped or dropped | **Renewal vs New only (other three types excluded)** | first-option |


**What it said it would do** (confirmed before running):

> Closed Won revenue by close month for the last 12 calendar months (Sep 2025 through Aug 2026 to date), split into Renewal revenue and New revenue, one row per month.


**Explanation returned with the result:**

> Closed Won revenue and deal counts for each of the last 12 close months, split into Renewal and New business columns, oldest month first.


#### Query 1 · 12 groups · 1022 ms

**SQL (readable form — not what goes over the wire):**

```sql
SELECT DATE_FORMAT(opportunities.closed_date, '%Y-%m') AS close_month, SUM(CASE WHEN opportunities.opportunity_type = 'Renewal' THEN opportunities.amount ELSE 0 END) AS renewal_revenue, SUM(CASE WHEN opportunities.opportunity_type = 'New' THEN opportunities.amount ELSE 0 END) AS new_business_revenue, SUM(CASE WHEN opportunities.opportunity_type = 'Renewal' THEN 1 ELSE 0 END) AS renewal_deals, SUM(CASE WHEN opportunities.opportunity_type = 'New' THEN 1 ELSE 0 END) AS new_business_deals
FROM opportunities
WHERE opportunities.sales_stage = 'Closed Won' AND opportunities.opportunity_type IN ('Renewal', 'New') AND opportunities.closed_date >= '2025-09-01 00:00:00' AND opportunities.closed_date < '2026-09-01 00:00:00'
GROUP BY DATE_FORMAT(opportunities.closed_date, '%Y-%m')
ORDER BY close_month ASC
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "DATE_FORMAT(opportunities.closed_date, '%Y-%m') AS close_month, SUM(CASE WHEN opportunities.opportunity_type = 'Renewal' THEN opportunities.amount ELSE 0 END) AS renewal_revenue, SUM(CASE WHEN opportunities.opportunity_type = 'New' THEN opportunities.amount ELSE 0 END) AS new_business_revenue, SUM(CASE WHEN opportunities.opportunity_type = 'Renewal' THEN 1 ELSE 0 END) AS renewal_deals, SUM(CASE WHEN opportunities.opportunity_type = 'New' THEN 1 ELSE 0 END) AS new_business_deals",
  "query": "opportunities.sales_stage = 'Closed Won' AND opportunities.opportunity_type IN ('Renewal', 'New') AND opportunities.closed_date >= '2025-09-01 00:00:00' AND opportunities.closed_date < '2026-09-01 00:00:00' GROUP BY DATE_FORMAT(opportunities.closed_date, '%Y-%m')",
  "sort": "close_month",
  "order_by": "ASC",
  "limit": 100,
  "offset": 0
 }
}
```

**Result:**

| close_month | renewal_revenue | new_business_revenue | renewal_deals | new_business_deals |
|---|---|---|---|---|
| 2025-09 | 6913987.98 | 4374018.00 | 457 | 220 |
| 2025-10 | 5421956.32 | 2266881.00 | 336 | 183 |
| 2025-11 | 7915209.03 | 3664267.00 | 323 | 243 |
| 2025-12 | 8489851.99 | 3292054.77 | 464 | 263 |
| 2026-01 | 7665123.46 | 3617890.60 | 411 | 260 |
| 2026-02 | 6059283.18 | 3945289.02 | 347 | 225 |
| 2026-03 | 8791351.46 | 4856677.00 | 553 | 280 |
| 2026-04 | 11119429.36 | 4050635.00 | 533 | 304 |
| 2026-05 | 7897922.45 | 3420770.00 | 470 | 260 |
| 2026-06 | 11516012.90 | 3695150.00 | 564 | 271 |
| 2026-07 | 8210040.56 | 3981895.64 | 461 | 275 |
| 2026-08 | 2909788.59 | 1485585.00 | 211 | 164 |


---

### M48 · Partner-wise leads referred and conversion rate.

**Verdict:** ⚠️ capped — hit the 100-row cap — a prefix, not the whole set

| From the sheet | |
|---|---|
| Category | Partner |
| Modules / tables | `leads, leads_cstm` |
| Key fields | `lead_source='Partner', partner_code_c, status` |
| Complexity | Medium |
| Existing query? | No |

*Captured 2026-08-18 12:48:33 · 56.3s end to end*

**Clarification ladder**

| It asked | Options offered | Answer given | Picked by |
|---|---|---|---|
| Which period should I cover for the referred leads? | This month (Aug 2026) · This quarter (Jul 2026 onward) · This year to date (2026) · Last 12 months · All time | **This year to date (2026)** | hint |
| Which field identifies the referring partner on the lead? | Partner code (filled on 19,106 leads) · Partner name (filled on 1,339 leads) · Partner company (filled on 1,051 leads) | **Partner code (filled on 19,106 leads)** | first-option |


**What it said it would do** (confirmed before running):

> Leads grouped by partner code, created 1 Jan 2026 to date, showing total leads referred, converted leads, and conversion % — only leads that carry a partner code.


**Explanation returned with the result:**

> For leads created since 1 January 2026 that carry a partner code, this returns one row per partner code with the number of leads referred, how many reached Converted status, and the conversion percentage, sorted by referral volume.


#### Query 1 · 100 groups · 1081 ms

**SQL (readable form — not what goes over the wire):**

```sql
SELECT leads_cstm.partner_code_c AS partner_code, COUNT(leads.id) AS total_leads, SUM(CASE WHEN leads.status = 'Converted' THEN 1 ELSE 0 END) AS converted_leads, ROUND(SUM(CASE WHEN leads.status = 'Converted' THEN 1 ELSE 0 END) / 0.01 / COUNT(leads.id), 2) AS conversion_pct
FROM leads
WHERE leads.created_at >= '2026-01-01 00:00:00' AND leads_cstm.partner_code_c IS NOT NULL AND leads_cstm.partner_code_c != ''
GROUP BY leads_cstm.partner_code_c
ORDER BY total_leads DESC
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "leads_cstm.partner_code_c AS partner_code, COUNT(leads.id) AS total_leads, SUM(CASE WHEN leads.status = 'Converted' THEN 1 ELSE 0 END) AS converted_leads, ROUND(SUM(CASE WHEN leads.status = 'Converted' THEN 1 ELSE 0 END) / 0.01 / COUNT(leads.id), 2) AS conversion_pct",
  "query": "leads.created_at >= '2026-01-01 00:00:00' AND leads_cstm.partner_code_c IS NOT NULL AND leads_cstm.partner_code_c != '' GROUP BY leads_cstm.partner_code_c",
  "sort": "total_leads",
  "order_by": "DESC",
  "limit": 100,
  "offset": 0
 }
}
```

**Result:**

| partner_code | total_leads | converted_leads | conversion_pct |
|---|---|---|---|
| AAAA | 2861 | 363 | 12.69 |
| R317 | 99 | 15 | 15.15 |
| TC12 | 91 | 7 | 7.69 |
| SH11 | 71 | 65 | 91.55 |
| EBIZ | 70 | 70 | 100.00 |
| BRL6 | 53 | 0 | 0.00 |
| RREV | 41 | 35 | 85.37 |
| 4QS1 | 38 | 38 | 100.00 |
| GW11 | 37 | 6 | 16.22 |
| MTT2 | 35 | 35 | 100.00 |
| MS55 | 25 | 25 | 100.00 |
| KSS2 | 23 | 23 | 100.00 |

_… 88 more rows not shown._


> ⚠️ **Capped at 100 rows** (`RESULT_LIMIT`). There may be more — this is a prefix, ordered as the SQL says.


---

### M49 · Partner-wise commission payable — deals closed with commission applicable.

**Verdict:** ✅ ran

| From the sheet | |
|---|---|
| Category | Partner |
| Modules / tables | `opportunities, opportunities_cstm` |
| Key fields | `commission_applicable_c, commission_amount_c, commission_status_c` |
| Complexity | Hard |
| Existing query? | No |

*Captured 2026-08-18 12:50:15 · 101.8s end to end*

**Clarification ladder**

| It asked | Options offered | Answer given | Picked by |
|---|---|---|---|
| Which closing period should I cover? | This month (Aug 2026) · This quarter (Jul 2026 onward) · This year to date (2026) · All time | **This year to date (2026)** | hint |
| Which commission stream should this cover? | Implementation partner commission (impl_partner_commission_amount_c / impl_partner_commission_status_c) · Sales partner commission (sales_partner_commission_statu_c) · Referred partner comm… | **Implementation partner commission (impl_partner_commission_amount_c / impl_partner_commission_status_c)** | hint |
| What should "partner-wise" group by? | The opportunity's assigned user (partner users owning the deal) · The linked account (partner company) via the account relationship | **The opportunity's assigned user (partner users owning the deal)** | first-option |


**What it said it would do** (confirmed before running):

> Implementation-partner commission payable on deals closed won in 2026 year to date, grouped by the opportunity's assigned user, showing deal count, total implementation-partner commission, and the split between Pending and Done.


**Explanation returned with the result:**

> Implementation-partner commission payable on deals closed won so far in 2026, one row per assigned user, with the deal count, total commission and the Pending/Done split.


#### Query 1 · 12 groups · 1573 ms

**SQL (readable form — not what goes over the wire):**

```sql
SELECT opportunities.assigned_user_id, COUNT(opportunities.id) AS deals_closed_won, SUM(opportunities_cstm.impl_partner_commission_amount_c) AS total_impl_partner_commission, SUM(CASE WHEN opportunities_cstm.impl_partner_commission_status_c = 'Pending' THEN opportunities_cstm.impl_partner_commission_amount_c ELSE 0 END) AS commission_pending, SUM(CASE WHEN opportunities_cstm.impl_partner_commission_status_c = 'Done' THEN opportunities_cstm.impl_partner_commission_amount_c ELSE 0 END) AS commission_done
FROM opportunities
WHERE opportunities.sales_stage = 'Closed Won' AND opportunities.closed_date >= '2026-01-01 00:00:00' AND opportunities.closed_date <= '2026-08-18 23:59:59' AND opportunities_cstm.impl_partner_commission_amount_c IS NOT NULL
GROUP BY opportunities.assigned_user_id
ORDER BY total_impl_partner_commission DESC
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "opportunities.assigned_user_id, COUNT(opportunities.id) AS deals_closed_won, SUM(opportunities_cstm.impl_partner_commission_amount_c) AS total_impl_partner_commission, SUM(CASE WHEN opportunities_cstm.impl_partner_commission_status_c = 'Pending' THEN opportunities_cstm.impl_partner_commission_amount_c ELSE 0 END) AS commission_pending, SUM(CASE WHEN opportunities_cstm.impl_partner_commission_status_c = 'Done' THEN opportunities_cstm.impl_partner_commission_amount_c ELSE 0 END) AS commission_done",
  "query": "opportunities.sales_stage = 'Closed Won' AND opportunities.closed_date >= '2026-01-01 00:00:00' AND opportunities.closed_date <= '2026-08-18 23:59:59' AND opportunities_cstm.impl_partner_commission_amount_c IS NOT NULL GROUP BY opportunities.assigned_user_id",
  "sort": "total_impl_partner_commission",
  "order_by": "DESC",
  "limit": 100,
  "offset": 0
 }
}
```

**Result:**

| assigned_user_name | deals_closed_won | total_impl_partner_commission | commission_pending | commission_done |
|---|---|---|---|---|
| Mustafa Ghia | 11 | 426625 | 232475 | 194150 |
| Vrushali Parekh | 10 | 284125 | 284125 | 0 |
| Ashwathy Nair | 7 | 252535 | 62785 | 189750 |
| Nirbhay Patel | 6 | 224825 | 7500 | 217325 |
| Aditya Dubey | 14 | 159768 | 132580 | 27188 |
| Simran Wadekar | 2 | 60500 | 60500 | 0 |
| Pavan Joshi | 2 | 55100 | 55100 | 0 |
| Hit Bhanushali | 2 | 53500 | 53500 | 0 |
| Monika Shah | 1 | 25075 | 25075 | 0 |
| Keyur Tandel | 3 | 12750 | 9000 | 3750 |
| Prt Aditya Ramkishor | 1 | 9000 | 9000 | 0 |
| Arman Khan | 1 | 2250 | 2250 | 0 |


---

### M50 · Which partners are sending leads but none are converting — dead referral channels?

**Verdict:** ⚠️ capped — hit the 100-row cap — a prefix, not the whole set

| From the sheet | |
|---|---|
| Category | Partner |
| Modules / tables | `leads, leads_cstm` |
| Key fields | `partner_code_c, status='Dead' vs total` |
| Complexity | Medium |
| Existing query? | No |

*Captured 2026-08-18 12:51:21 · 64.7s end to end*

**Clarification ladder**

| It asked | Options offered | Answer given | Picked by |
|---|---|---|---|
| Which period should I look at for these partner-sourced leads? | Last 30 days · This quarter (from 1 Jul 2026) · This year to date (from 1 Jan 2026) · Last 12 months · All time | **This year to date (from 1 Jan 2026)** | hint |
| Which field should identify the individual partner on each lead? | Partner code (partner_code_c) · Partner name (partner_name_c) · Partner company (partner_company_c) · Sub-source channel (sub_source_c) | **Partner code (partner_code_c)** | first-option |


**What it said it would do** (confirmed before running):

> Partner-sourced leads created 1 Jan 2026 to date, grouped by partner code, showing total leads, converted, dead and conversion % — so partner codes with zero conversions stand out at the top.


**Explanation returned with the result:**

> Partner-sourced leads created since 1 Jan 2026, grouped by partner code, with total, converted and dead lead counts plus conversion percentage, sorted lowest conversion first so dead referral channels appear at the top.


#### Query 1 · 100 groups · 515 ms

**SQL (readable form — not what goes over the wire):**

```sql
SELECT leads_cstm.partner_code_c AS partner_code, COUNT(leads.id) AS total_leads, SUM(CASE WHEN leads.status = 'Converted' THEN 1 ELSE 0 END) AS converted_leads, SUM(CASE WHEN leads.status = 'Dead' THEN 1 ELSE 0 END) AS dead_leads, ROUND(SUM(CASE WHEN leads.status = 'Converted' THEN 1 ELSE 0 END) / 0.01 / COUNT(leads.id), 2) AS conversion_pct
FROM leads
WHERE leads.created_at >= '2026-01-01 00:00:00' AND leads.lead_source = 'Partner' AND leads_cstm.partner_code_c IS NOT NULL AND leads_cstm.partner_code_c != ''
GROUP BY leads_cstm.partner_code_c
ORDER BY conversion_pct ASC
```

**Sent to `POST /api/v2/custom-query`:**

```json
{
 "rest_data": {
  "select": "leads_cstm.partner_code_c AS partner_code, COUNT(leads.id) AS total_leads, SUM(CASE WHEN leads.status = 'Converted' THEN 1 ELSE 0 END) AS converted_leads, SUM(CASE WHEN leads.status = 'Dead' THEN 1 ELSE 0 END) AS dead_leads, ROUND(SUM(CASE WHEN leads.status = 'Converted' THEN 1 ELSE 0 END) / 0.01 / COUNT(leads.id), 2) AS conversion_pct",
  "query": "leads.created_at >= '2026-01-01 00:00:00' AND leads.lead_source = 'Partner' AND leads_cstm.partner_code_c IS NOT NULL AND leads_cstm.partner_code_c != '' GROUP BY leads_cstm.partner_code_c",
  "sort": "conversion_pct",
  "order_by": "ASC",
  "limit": 100,
  "offset": 0
 }
}
```

**Result:**

| partner_code | total_leads | converted_leads | dead_leads | conversion_pct |
|---|---|---|---|---|
| NF44 | 1 | 0 | 1 | 0.00 |
| SC95 | 1 | 0 | 1 | 0.00 |
| CUG1 | 1 | 0 | 0 | 0.00 |
| SY98 | 1 | 0 | 1 | 0.00 |
| MM22 | 1 | 0 | 0 | 0.00 |
| NA56 | 3 | 0 | 3 | 0.00 |
| NEX1 | 1 | 0 | 1 | 0.00 |
| TMS4 | 1 | 0 | 1 | 0.00 |
| BRL6 | 2 | 0 | 2 | 0.00 |
| DC12 | 1 | 0 | 1 | 0.00 |
| DD21 | 1 | 0 | 0 | 0.00 |
| CH14 | 1 | 0 | 1 | 0.00 |

_… 88 more rows not shown._


> ⚠️ **Capped at 100 rows** (`RESULT_LIMIT`). There may be more — this is a prefix, ordered as the SQL says.


---
