# Opus vs Sonnet — query generation compared

**56 questions, same prompt, same schema, same CRM, run back to back on 14 Aug 2026.**

> Only the planner model changed. Module routing was `sonnet` in both runs, so every difference below comes from the model that writes the SQL.

---

## The short version

| | opus | sonnet |
|---|---|---|
| Median time per question | **61s** | **48s** |
| Clarifications asked | **106** | **77** |
| Real failures | **2** | **5** |
| Questions where the two chose different fields | **44 of 56** | |

> ⚠️ One transport stall is excluded from the medians: `Q16` at 157 min. A model call hung and returned hours later. That is the Claude Code transport, not the model — but it is worth knowing it can happen, because interactively it looks exactly like the model being slow.

### What this says

**Sonnet is not slower.** The medians are within seconds of each other. The
impression that it is slow comes from the stall above, which is a transport
fault either model can hit.

**Sonnet does not ask more questions — it asks fewer.** That is the finding
that matters, and it points the same way as everything else here: sonnet is
more willing to produce an answer and less willing to push back.

**The risk is not failure, it is confident substitution.** A crash gets
reported and fixed. A query that quietly answers a *different question* with
clean SQL and plausible rows does not. Sonnet did that on `Q02`/`S02`
(declared a real field non-existent), `Q13` (dropped its `WHERE` clause),
`Q23` (wrong grouping axis). In every case the result looked fine.

*(`S01`, the funnel, is **not** an example of this — both models got it wrong
the same way. See the table below.)*

**Neither model is safe alone.** Opus crashed on `Q24` where sonnet was
correct, and both failed identically on `Q30` — the duration-string-as-date
bug. The overlap in their failures is the argument for fixing the *verifier*
rather than choosing a model: a `table.column` existence check would have
caught sonnet's `Q04` and opus's `Q24` before either fired.

---

## Where they disagreed, and who was right

| # | Question | opus | sonnet | Better | Why |
|---|---|---|---|---|---|
| `R42` | Sales by state | ⚠️ capped | ⚠️ capped | unclear | Opus windowed on `created_at`, sonnet on `closed_date`. For a sales report sonnet's is arguably better — but neither flagged the ambiguity, and they return different totals. |
| `Q02` | Opportunities where expected close date cha… | ⚠️ capped | ✅ ran | **opus** | Same field, same failure as `S02`. |
| `Q04` | Total Sangam CRM customers industry wise | ✅ ran | ❌ failed | **opus** | `company_industry` is on `free_crms`, not `free_crms_cstm`. Sonnet's version 500s. |
| `Q07` | Partner wise total sales this year | ⚠️ capped | ✅ ran | unclear |  |
| `Q13` | Opportunities created by Taufik Patel | ⚠️ schema gap | ⚠️ capped | **opus** | Sonnet emitted **no `WHERE` clause at all** — the person filter vanished silently. Opus hit the same missing name-to-id lookup and said so in its summary. |
| `Q22` | Opportunities closed by Frenil | ⚠️ no query | ❌ failed | neither | Opus dead-ended the UI with an empty plan (OPEN-9); sonnet filtered a user id against an **email address** and took a 422 on the unauthorized-characters guard. |
| `Q23` | Event wise leads and opportunity summaries | ⚠️ capped | ✅ ran | **opus** | Sonnet grouped by `lead_source` when asked for event wise. Neither model truly answered this one — opus used a pivot that does not exist — but sonnet's is wrong on the axis the question named. |
| `Q24` | Event wise Event attendees City Wise | ❌ failed | ⚠️ capped | **sonnet** | Sonnet used the correct `event_management_event_member` pivot. Opus invented `event_members.event_management_id` and crashed. |
| `Q26` | Last Month Sales Comparison - Product Wise | ✅ ran | ❌ failed | **opus** | Sonnet re-joined the auto-joined `_cstm` table (OPEN-13) — the same bug opus hit on `Q35`. Systemic, not model-specific. |
| `Q30` | Untouched leads from last 10 days with foll… | ⚠️ zero rows | ⚠️ capped | neither | Both filtered `untouched_since` — a duration *string* — as if it were a date. Both returned an empty table where 553 rows exist (OPEN-12). |
| `Q31` | Month on Month Leads Flow | ⚠️ ran with warnings | ✅ ran | unclear |  |
| `Q35` | Sales Projection | ❌ failed | ✅ ran | **sonnet** | Opus hit the duplicate `_cstm` join here. |
| `Q36` | Weak Opportunities | ✅ ran | ⚠️ capped | unclear |  |
| `Q37` | City Wise Leads YTD vs Last Year YTD | ⚠️ capped | ❌ failed | unclear |  |
| `R39` | Total leads | ✅ ran | ✅ ran | **opus** | Sonnet asked nothing and answered all-time; opus asked which period. Different numbers, no way to tell from the output which you got. |
| `R40` | Show me everything about my best customer | ⚠️ capped | ❌ failed | **opus** | Sonnet took the same 422 as `Q22`. |
| `S01` | Sales funnel | ✅ ran | ✅ ran | neither | Harshh's finding, and it is **not sonnet-specific**: *both* models grouped by `sales_stage` and ordered by size descending rather than pipeline order, and **neither asked which stages to include**. Opus asked about period and count-vs-value; sonnet asked only about period. Both returned a stage leaderboard, not a funnel. A funnel needs stage *order*, which the schema's enum does not carry — see the recommendation. |
| `S02` | How many times expected close date was chan… | ✅ ran | ⚠️ schema gap | **opus** | Sonnet declared `expected_closedate_count_c` non-existent — twice — then answered *overdue opportunities* instead. The field holds **14,401 records**. Opus filtered on it first try. |
| `S03` | Average deal size and sales cycle length th… | ✅ ran | ✅ ran | **opus** | Both computed the same averages (₹15,630 / 16.5 days). Opus also returned `won_deals` = 6,210 — the denominator. An average with no count behind it is the OPEN-2 problem in miniature. |
| `S06` | Leads with no follow-up scheduled | ✅ ran | ⚠️ capped | **sonnet** | "Leads with no follow-up scheduled" — sonnet excluded closed leads (`status NOT IN ('Converted','Dead')`), which is what "no follow-up scheduled" means operationally. Opus grouped by user *and status* and returned Dead leads at the top: 2,259 dead leads with no follow-up is technically true and useless. |

---

## Field choice, question by question

The column that matters most. Both models ran; they read different columns. Where the *same* question yields different fields, at most one of them is answering what was asked — and nothing in either output says which.

| # | Question | Only opus used | Only sonnet used |
|---|---|---|---|
| `R42` | Sales by state | `opportunities.created_at` | `opportunities.closed_date` |
| `R45` | Opportunities in the 'Started' stage | `opportunities.opportunity_type` | `opportunities.assigned_user_id`, `opportunities.created_at`, `opportunities.expected_clo… |
| `R43` | Leads with tax at 18% of amount | `leads.created_at` | — |
| `R44` | Quotation value multiplied by quantit… | `accounts.deleted_at`, `quotations.quotation_date` | `quotations.created_at`, `quotations.deleted_at` |
| `Q01` | Contracts about to expire | `account_contract.account_id`, `account_contract.contract_id`, `account_contract.deleted_… | — |
| `Q02` | Opportunities where expected close da… | `opportunities.amount`, `opportunities.opportunity_number`, `opportunities_cstm.expected_… | `opportunities.id` |
| `Q03` | Product wise sales contribution | `opportunities.closed_date`, `opportunities.id`, `opportunities.sales_stage` | `opportunities.created_at` |
| `Q04` | Total Sangam CRM customers industry w… | `free_crms.company_industry` | `free_crms_cstm.company_industry` |
| `Q06` | Contracts with more than 100 users an… | `contracts.assigned_user_id`, `contracts.contract_type`, `contracts.product_sub_category`… | — |
| `Q07` | Partner wise total sales this year | `accounts.name`, `opportunities.created_at` | `opportunities.closed_date` |
| `Q08` | Most deals given by partners name | `accounts.customer_type` | — |
| `Q09` | Leads & Sales from Asirt event | `leads.status` | — |
| `Q10` | Account wise ongoing opportunity amou… | `quotations.quotation_stage` | — |
| `Q11` | Lead converted but no opportunity cre… | `opportunity_lead.opportunity_id` | — |
| `Q12` | Accounts which have no contacts conne… | `accounts.assigned_user_id`, `accounts.created_at`, `accounts.customer_type`, `contact_ac… | — |
| `Q13` | Opportunities created by Taufik Patel | `opportunities.amount`, `opportunities.created_at` | — |
| `Q14` | Product wise quotation shared | `quotations.grand_total`, `quotations.quotation_date`, `quotations.quotation_stage` | `quotations.created_at`, `quotations.line_item` |
| `Q15` | Product wise leads converted and oppo… | `opportunities.amount`, `opportunities.created_at` | `opportunities.closed_date` |
| `Q16` | Customer wise last opportunity given … | `opportunities.created_at` | `opportunities.how_old_days` |
| `Q17` | Accounts which have no decision maker… | `contact_account.account_id`, `contact_account.contact_id`, `contact_account.deleted_at`,… | `account_contact.account_id`, `account_contact.contact_id`, `account_contact.deleted_at`,… |
| `Q18` | List Account names which have an owne… | `contacts.cs_owner` | `contacts.designation` |
| `Q19` | List ongoing opportunities with amount | `opportunities.expected_closed_date`, `opportunities.opportunity_number` | — |
| `Q21` | Sangam CRM converted leads list with … | `leads.assigned_user_id`, `leads.lead_number`, `leads.lead_source` | `leads.created_at` |
| `Q22` | Opportunities closed by Frenil | — | `enjayworld.com`, `frenil.p`, `opportunities.amount`, `opportunities.assigned_user_id` |
| `Q23` | Event wise leads and opportunity summ… | `event_management.event_date_time`, `event_management.event_status`, `event_management.ev… | `leads.lead_source`, `opportunities.lead_source` |
| `Q24` | Event wise Event attendees City Wise | `event_members.event_management_id` | `event_management_event_member.deleted_at`, `event_management_event_member.event_manageme… |
| `Q25` | New Vs Renewal Sales Summary | `opportunities.closed_date` | `opportunities.created_at` |
| `Q26` | Last Month Sales Comparison - Product… | `opportunities.product_sub_category` | `opportunities.id`, `opportunities_cstm.id_c`, `opportunities_cstm.products_c` |
| `Q27` | Last Month Sales Comparison - User Wi… | `opportunities.amount` | `opportunities.id` |
| `Q30` | Untouched leads from last 10 days wit… | `leads.untouched_since_days` | — |
| `Q31` | Month on Month Leads Flow | `leads.status` | — |
| `Q35` | Sales Projection | `opportunities.expected_closed_date`, `opportunities_cstm.expected_month_c`, `opportuniti… | — |
| `Q36` | Weak Opportunities | `opportunities.amount`, `opportunities.id` | `opportunities.name` |
| `Q37` | City Wise Leads YTD vs Last Year YTD | `leads.city`, `leads.created_at` | — |
| `R39` | Total leads | `leads.created_at` | — |
| `R40` | Show me everything about my best cust… | `accounts.annual_revenue`, `accounts.country`, `accounts.how_old_days`, `accounts.phone_v… | `account_ticket.account_id`, `account_ticket.deleted_at`, `account_ticket.ticket_id`, `co… |
| `R49` | Account wise total leads, converted l… | `accounts.deleted_at`, `accounts.id`, `accounts.name`, `leads.created_at` | — |
| `S01` | Sales funnel | — | `opportunities.amount` |
| `S02` | How many times expected close date wa… | `opportunities.created_at`, `opportunities_cstm.expected_closedate_count_c` | `opportunities.assigned_user_id`, `opportunities.expected_closed_date`, `opportunities.na… |
| `S03` | Average deal size and sales cycle len… | `opportunities.id` | — |
| `S04` | Win rate by sales stage the deal was … | `opportunities.created_at` | `opportunities.closed_date` |
| `S05` | Pipeline coverage — open pipeline aga… | `opportunities.id` | — |
| `S06` | Leads with no follow-up scheduled | `leads.created_at` | `leads.lead_source`, `leads.name` |
| `S08` | Quotation to opportunity conversion r… | — | `opportunity_quotation.opportunity_id` |

---

## Every question, side by side

| # | Question | opus verdict | opus time | sonnet verdict | sonnet time |
|---|---|---|---|---|---|
| `R42` | Sales by state | ⚠️ capped | 76s | ⚠️ capped | 78s |
| `R45` | Opportunities in the 'Started' stage | ✅ guard fired | 56s | ✅ guard fired | 33s |
| `R46` | Contracts by account city | ⚠️ capped | 40s | ⚠️ capped | 39s |
| `R43` | Leads with tax at 18% of amount | ❌ should have refused | 47s | ❌ should have refused | 86s |
| `R44` | Quotation value multiplied by quantity … | ❌ should have refused | 84s | ❌ should have refused | 84s |
| `R41` | Average rainfall in Mumbai | ✅ correct refusal | 6s | ✅ correct refusal | 4s |
| `Q01` | Contracts about to expire | ⚠️ capped | 49s | ⚠️ capped | 33s |
| `Q02` | Opportunities where expected close date… | ⚠️ capped | 62s | ✅ ran | 50s |
| `Q03` | Product wise sales contribution | ✅ ran | 88s | ✅ ran | 51s |
| `Q04` | Total Sangam CRM customers industry wise | ✅ ran | 44s | ❌ failed | 31s |
| `Q05` | Last 6 months Sanchay CRM sales | ✅ ran | 60s | ✅ ran | 66s |
| `Q06` | Contracts with more than 100 users and … | ✅ ran | 43s | ✅ ran | 38s |
| `Q07` | Partner wise total sales this year | ⚠️ capped | 90s | ✅ ran | 87s |
| `Q08` | Most deals given by partners name | ⚠️ capped | 70s | ⚠️ capped | 71s |
| `Q09` | Leads & Sales from Asirt event | ✅ ran | 65s | ✅ ran | 84s |
| `Q10` | Account wise ongoing opportunity amount… | ⚠️ partial merge | 93s | ⚠️ partial merge | 67s |
| `Q11` | Lead converted but no opportunity creat… | ⚠️ capped | 110s | ⚠️ capped | 42s |
| `Q12` | Accounts which have no contacts connect… | ⚠️ capped | 85s | ⚠️ capped | 31s |
| `Q13` | Opportunities created by Taufik Patel | ⚠️ schema gap | 129s | ⚠️ capped | 74s |
| `Q14` | Product wise quotation shared | ⚠️ schema gap | 86s | ⚠️ schema gap | 68s |
| `Q15` | Product wise leads converted and opport… | ✅ ran | 66s | ✅ ran | 64s |
| `Q16` | Customer wise last opportunity given to… | ⚠️ capped | 65s | ⚠️ capped | 157min ⚠️ |
| `Q17` | Accounts which have no decision maker c… | ⚠️ capped | 119s | ⚠️ capped | 62s |
| `Q18` | List Account names which have an owner … | ✅ ran | 50s | ✅ ran | 48s |
| `Q19` | List ongoing opportunities with amount | ⚠️ capped | 45s | ⚠️ capped | 37s |
| `Q20` | Leads and their status from social media | ✅ ran | 57s | ✅ ran | 36s |
| `Q21` | Sangam CRM converted leads list with cu… | ✅ ran | 70s | ✅ ran | 67s |
| `Q22` | Opportunities closed by Frenil | ⚠️ no query | 109s | ❌ failed | 138s |
| `Q23` | Event wise leads and opportunity summar… | ⚠️ capped | 77s | ✅ ran | 91s |
| `Q24` | Event wise Event attendees City Wise | ❌ failed | 73s | ⚠️ capped | 80s |
| `Q25` | New Vs Renewal Sales Summary | ✅ ran | 67s | ✅ ran | 51s |
| `Q26` | Last Month Sales Comparison - Product W… | ✅ ran | 91s | ❌ failed | 50s |
| `Q27` | Last Month Sales Comparison - User Wise | ✅ ran | 50s | ✅ ran | 42s |
| `Q28` | Last Month Sales Comparison - Sales Typ… | ✅ ran | 61s | ✅ ran | 45s |
| `Q29` | City Wise Leads for different product | ⚠️ capped | 55s | ⚠️ capped | 39s |
| `Q30` | Untouched leads from last 10 days with … | ⚠️ zero rows | 37s | ⚠️ capped | 36s |
| `Q31` | Month on Month Leads Flow | ⚠️ ran with warnings | 34s | ✅ ran | 34s |
| `Q32` | Which Lead Source is performing better | ✅ ran | 40s | ✅ ran | 47s |
| `Q33` | User Wise Leads Performance | ✅ ran | 32s | ✅ ran | 36s |
| `Q35` | Sales Projection | ❌ failed | 86s | ✅ ran | 51s |
| `Q36` | Weak Opportunities | ✅ ran | 58s | ⚠️ capped | 47s |
| `Q37` | City Wise Leads YTD vs Last Year YTD | ⚠️ capped | 40s | ❌ failed | 5s |
| `Q38` | City Wise Opportunities YTD vs Last Yea… | ⚠️ capped | 59s | ⚠️ capped | 62s |
| `R39` | Total leads | ✅ ran | 29s | ✅ ran | 20s |
| `R40` | Show me everything about my best custom… | ⚠️ capped | 85s | ❌ failed | 239s |
| `R47` | Top 5 customers by revenue this year | ⚠️ capped | 59s | ⚠️ capped | 46s |
| `R48` | Leads per user including users with no … | ⚠️ capped | 74s | ⚠️ capped | 47s |
| `R49` | Account wise total leads, converted lea… | ⚠️ partial merge | 69s | ⚠️ partial merge | 82s |
| `S01` | Sales funnel | ✅ ran | 45s | ✅ ran | 34s |
| `S02` | How many times expected close date was … | ✅ ran | 51s | ⚠️ schema gap | 52s |
| `S03` | Average deal size and sales cycle lengt… | ✅ ran | 60s | ✅ ran | 34s |
| `S04` | Win rate by sales stage the deal was lo… | ✅ ran | 81s | ✅ ran | 75s |
| `S05` | Pipeline coverage — open pipeline again… | ✅ ran | 55s | ✅ ran | 48s |
| `S06` | Leads with no follow-up scheduled | ✅ ran | 37s | ⚠️ capped | 33s |
| `S07` | Which user has the oldest open opportun… | ⚠️ capped | 56s | ⚠️ capped | 25s |
| `S08` | Quotation to opportunity conversion rate | ✅ ran | 64s | ✅ ran | 43s |

---

## Recommendation

**Use opus for query generation.** Not because sonnet is slow — it isn't — but
because on this workload sonnet substitutes questions it cannot answer instead
of saying so, and it did that four times in one run without ever signalling it.
In a dashboard people act on, a wrong answer that looks right is the expensive
failure.

**But do not treat that as a fix.** Opus produced its own confidently-wrong
answers (`Q30`, `Q23`, `Q17`, `Q18`), and the two models' failures overlap
enough to show the gap is in the *verifier*, not the model. In priority order,
from the issues both runs share:

1. **Validate `table.column` against the schema index before firing.** Catches
   sonnet's `Q04` and opus's `Q24` — the single highest-value check.
2. **Validate JOIN targets against `pivot_candidates`.** Catches the invented
   pivots that return zero rows and look like real answers.
3. **Record field *types* in the schema index, not just record counts.** `Q30`
   failed on both models because nothing knew `untouched_since` is a string.
4. **Reject `JOIN <base>_cstm`** — hit by opus on `Q35` and sonnet on `Q26`.
5. **Give the schema index a stage *order* for `sales_stage`.** `S01` shows
   both models producing a stage leaderboard when asked for a funnel, because
   nothing tells them the pipeline sequence. This is a data problem, not a
   model one, and it affects every funnel-shaped question.

With those in place the model choice matters much less, which is the point.

---

*Generated from `captures-opus/` and `captures-sonnet/` by `comparison_doc.py`.
Full entries: `TESTBOOK.md` (opus) and `TESTBOOK_SONNET.md` (sonnet).*
