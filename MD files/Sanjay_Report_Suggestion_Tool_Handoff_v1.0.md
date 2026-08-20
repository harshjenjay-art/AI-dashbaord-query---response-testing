# Sanjay — Report Suggestion Tool · Claude Code Handoff
**Version:** v1.0  
**Date:** 19 Aug 2026  
**Author:** Harshh (Enjay IT Solutions) + Claude  
**Purpose:** Everything Claude Code needs to build the report suggestion feature inside Sanjay.

---

## 1. WHAT THIS TOOL DOES

When a user opens Sanjay, the tool asks two questions:
1. **What is your role?** (Director/MD, Sales Manager, Sales Executive)
2. **What is your department?** (Sales — Phase 1 only; Service/Project deferred)

Based on the answers, Sanjay suggests a list of relevant reports — each with:
- **Report name** (e.g., "Revenue vs Target Dashboard")
- **Business question it answers** (one line, in plain English — e.g., "Are we on track this month?")
- **Priority tag** (P0 = must have, P1 = important)
- **Frequency** (Daily / Weekly / Monthly / Quarterly / On-demand)

The user picks a report → Sanjay generates it using the CRM API.

### Design principles
- **Same data, different lens.** A renewal expiring in 15 days shows as revenue-at-risk for the Director, workload distribution for the Manager, and "call this account today" for the Executive.
- **Counsels, never commands.** Sanjay stops at recommendation — it shows options and evidence, never auto-acts.
- **No fiction.** Every metric maps to verified CRM fields. If data isn't available (e.g., targets not in CRM), say so — don't fake it.

---

## 2. ROLE RESPONSIBILITIES — WHY EACH ROLE SEES WHAT THEY SEE

### Director / MD — "Am I steering the ship right?"
- **Job:** Strategic decisions and business health. Manages the business outcome, not individual deals.
- **Wants:** Patterns, trends, risk signals that need their decision.
- **Framing:** Business health — revenue vs target, growth direction, pipeline coverage, churn risk, product dependency, partner ROI.
- **Grain:** Company-level and product-level. Never individual deal rows.
- **Tone:** "Here's what needs your decision."
- **Never show:** Individual deal names or rep names in problem contexts. Raw data tables.

### Sales Manager — "Is my team executing?"
- **Job:** Pipeline management and team output. Owns the forecast, team activity rhythm, deal quality.
- **Wants:** Per-rep performance, lead follow-up gaps, pipeline quality, weak deals needing intervention.
- **Framing:** Team execution — who has pipeline, who's coasting, which leads are rotting, which deals are drifting.
- **Grain:** Per-rep, per-source. Can drill into specific rep's pipeline.
- **Tone:** "Here's who needs intervention and why."
- **Never show:** Executive-level strategy, pricing decisions, company financials.

### Sales Executive — "What should I do right now?"
- **Job:** Working their own book — leads, deals, renewals.
- **Wants:** Prioritized action list and personal pipeline health.
- **Framing:** My to-do list — my leads, my deals, my renewals with account names and amounts.
- **Grain:** Per-deal, per-lead. Everything filtered to `assigned_user_id = @me`.
- **Tone:** "Here's what to do first today."
- **Never show:** Team-level comparisons, business strategy metrics, other reps' data.

---

## 3. REPORT CATALOG — SALES DEPARTMENT

### 3.1 Director / MD Reports (11 total)

| # | Report Name | Business Question (What It Answers) | Priority | Frequency |
|---|---|---|---|---|
| D1 | Revenue vs Target Dashboard | Are we on track this month/quarter? Where's the gap? Which product is lagging? | P0 | Daily / Weekly |
| D2 | Pipeline Health Summary | How much will actually close? What's the weighted reality vs wishful thinking? | P0 | Weekly |
| D3 | Sales Velocity & Conversion | How fast are deals moving? Where do they stall? Is conversion improving or declining? | P0 | Monthly |
| D4 | Team Performance Scorecard | Who's delivering, who needs intervention? Not to punish — to decide where to act. | P0 | Monthly |
| D5 | Renewal & Churn Risk | Which renewals are safe, which are at risk? What revenue is at stake? Post-win churn? | P0 | Monthly |
| D6 | Lead Source ROI | Which lead sources actually produce revenue, not just volume? Where to invest? | P1 | Monthly |
| D7 | Product Mix & Dependency | Are we diversifying or still 79% dependent on Tally on Cloud? | P1 | Quarterly |
| D8 | Partner Channel Performance | Is the partner program earning its keep? Which partners drive real revenue? | P1 | Monthly |
| D9 | Monthly Business Review Pack | One consolidated view for the monthly leadership meeting. | P0 | Monthly |
| D10 | Past Sales Comparison (Growth %) | Are we growing or shrinking? How does this period compare to last year? | P0 | Monthly / Quarterly |
| D11 | Event ROI | Which events actually produce revenue? Are we spending on events that don't convert? | P1 | Post-event / Quarterly |

### 3.2 Sales Manager Reports (10 total)

| # | Report Name | Business Question (What It Answers) | Priority | Frequency |
|---|---|---|---|---|
| M1 | Team Pipeline Detail | What's my team's pipeline really worth? Which deals need pushing? | P0 | Daily / Weekly |
| M2 | Lead Follow-up & Qualification | Are leads being followed up? Any falling through cracks? Where's the qualification bottleneck? | P0 | Daily |
| M3 | Rep Activity & Pipeline | Is my team doing enough activity? Who's coasting? Who has zero pipeline for next month? | P0 | Daily |
| M4 | Win/Loss Analysis | Why are we winning and losing? Which loss reasons should we fix? | P1 | Monthly |
| M5 | Quota & Target Tracking | Where does each rep stand vs their number? | P0 | Weekly |
| M6 | Renewal Calendar | Which renewals are coming up and who's handling them? | P1 | Weekly |
| M7 | Geography & Segment View | Where are our deals coming from? Any untapped regions? | P1 | Monthly |
| M8 | Team Performance Report | How is each rep performing across the full sales cycle — leads, pipeline, closing? | P0 | Weekly / Monthly |
| M9 | Lead Source Performance | Which lead sources are working? Where should reps focus follow-up energy? | P1 | Monthly |
| M10 | Weak Opportunities (Need Help) | Which deals are in trouble and need manager intervention before they die? | P0 | Daily / Weekly |

### 3.3 Sales Executive Reports (7 total)

| # | Report Name | Business Question (What It Answers) | Priority | Frequency |
|---|---|---|---|---|
| E1 | My Daily Action List | What should I do first today? | P0 | Daily |
| E2 | My Pipeline | Where do all my deals stand? | P0 | Daily |
| E3 | My Target vs Actual | Am I on track to hit my number? | P0 | Weekly |
| E4 | My Lead Queue | Which leads need attention and in what order? | P0 | Daily |
| E5 | My Activity Summary | What did I do this week? Am I doing enough? | P1 | Daily / Weekly |
| E6 | My Renewal Book | Which of my accounts are up for renewal and when? | P1 | Weekly |
| E7 | Deal Detail / Prep Sheet | What happened on this deal? Quick prep before a client call. | P1 | On-demand |

---

## 4. KEY METRICS PER REPORT — WITH CRM FIELD MAPPING

### 4.1 Director / MD — Field Mapping

#### D1: Revenue vs Target Dashboard
- **Metrics:** Total won revenue vs target · Revenue by product · New vs Renewal vs Add-Users split · MoM & QoQ growth %
- **Tables:** `opportunities`
- **Fields:** `amount` · `sales_stage = 'Closed Won'` · `closed_date` · `product_sub_category` (backend: `'tallycloud'`, `'sangam_crm'`, `'Sanchay CRM'`, `'synapse'`) · `opportunity_type` (`'New'`, `'Renewal'`, `'Additional Users'`)
- **JOINs:** None — single table
- **Caveat:** Target is external — not in CRM. Sanjay needs target config input.

#### D2: Pipeline Health Summary
- **Metrics:** Total open pipeline value · Pipeline by stage with count + value · Overdue deals · Pipeline-to-target coverage · Stale deals (30+ days)
- **Tables:** `opportunities`
- **Fields:** `amount` · `sales_stage` NOT IN (`'Closed Won'`, `'Closed Lost'`, `'Won_Discontinued'`) · `expected_closed_date` · `updated_at`
- **Stage backend keys:** `'Qualification Done'`, `'Demo'`, `'Proposal_Price Quote'`, `'Negotiation/Review'`, `'On Hold'`
- **JOINs:** None
- **Caveat:** Backend keys ≠ labels: `'Demo'` = Demo Done, `'Proposal_Price Quote'` = Proposal/Price Quote.

#### D3: Sales Velocity & Conversion
- **Metrics:** Avg deal cycle · Lead conversion rate (21% baseline) · Opp win rate (82% baseline) · Stage-wise dwell time · Velocity by product
- **Tables:** `leads` + `opportunities`
- **Fields (leads):** `status = 'Converted'` · `created_at` · `closed_date`
- **Fields (opps):** `sales_stage` · `created_at` · `closed_date` · `product_sub_category`
- **Caveat:** 30-day conversion looks low (13.6% still open = maturation effect). Always use 24m baseline (21%).

#### D4: Team Performance Scorecard
- **Metrics:** Per rep: won deals + revenue · win rate % · avg deal size · pipeline value · lead conversion rate
- **Tables:** `opportunities` + `leads` + `users`
- **Fields:** `assigned_user_id` · `amount` · `sales_stage` · `closed_date` · `users.name` (JOIN: `u.id = o.assigned_user_id` — DIRECT column, not a pivot)
- **Caveat:** "Closed by" = `assigned_user_id`, NOT `created_by` — confirmed.

#### D5: Renewal & Churn Risk
- **Metrics:** Contracts expiring 30/60/90 days · Contract churn rate (1.6%) · Won Discontinued (112 in 24m) · Overdue renewal opps
- **Tables:** `contracts` + `contracts_cstm` + `opportunities`
- **Fields (contracts):** `status = 'Active'` (backend — label is "Started") · `end_date`
- **Fields (contracts_cstm):** `no_of_user_c` (27,381 populated) · JOIN: `cc.id_c = c.id` (direct `_cstm` companion, NOT a pivot)
- **Fields (opps):** `opportunity_type = 'Renewal'` · `expected_closed_date` · `sales_stage = 'Won_Discontinued'`
- **CRITICAL:** THREE different "discontinue" concepts — NEVER conflate:
  1. Lost reason `'Discontinue'` → pre-win loss (681 in 24m)
  2. `sales_stage = 'Won_Discontinued'` → post-win refund churn (112 in 24m)
  3. Contract `status = 'Discontinued'` → in-term contract churn (233 in 24m)

#### D6: Lead Source ROI
- **Metrics:** Leads by source · Conversion rate by source · Revenue attributed by source · Partner vs direct · Dead rate by source
- **Tables:** `leads` + `leads_cstm` + `opportunities`
- **Fields (leads):** `lead_source` · `status` · `lost_reason`
- **Fields (leads_cstm):** `partner_code_c` (19,106 populated) · `partner_name_c` (1,339) · JOIN: `lc.id_c = l.id`
- **Fields (opps):** `lead_source` · `amount` · `sales_stage = 'Closed Won'`
- **Caveat:** #1 dead reason = "No Need" (47%) — this is a qualification gap, not a source quality issue.

#### D7: Product Mix & Dependency
- **Metrics:** Revenue split by product (%) · Tally dependency ratio · Cross-sell pipeline · Product-wise lead interest vs revenue
- **Tables:** `opportunities` + `leads` + `accounts` (via `account_opportunity` pivot)
- **Fields:** `product_sub_category` · `amount` · `sales_stage`
- **Caveat:** Tally on Cloud ≈ 79% of revenue. Track whether dependency is growing or shrinking.

#### D8: Partner Channel Performance
- **Metrics:** Partner-wise leads + conversion · Partner-wise revenue + commission (paid vs pending) · Dead referral channels
- **Tables:** `leads` + `leads_cstm` + `opportunities` + `opportunities_cstm` + `accounts` (via pivots)
- **Fields (leads_cstm):** `partner_code_c` · `partner_name_c`
- **Fields (opp_cstm):** `commission_applicable_c` · `commission_amount_c` (29,506 populated) · `commission_percentage_c` · `commission_status_c` (`'Pending'`/`'Done'`)
- **Partner chain:** Lead `partner_code_c` → Opp `lead_source = 'Partner'` + commission fields → Account `is_memberof` + `account_account` self-ref pivot
- **Caveat:** Direct relate fields on Opp (`com_referral_partner_c`, `com_sales_partner_c`) are almost empty (1-2 records). Don't use them.

#### D9: Monthly Business Review Pack
- **Metrics:** Aggregation of D1-D8 — revenue vs target, pipeline, win/loss (top reasons), team scorecard, renewal health, product mix, partner highlights, top 5 wins, top 5 losses with reasons.
- **Tables:** Same as above — no new fields needed.
- **Curation:** Max 2 pages. Executive summary at top (3-4 bullet insights). Every number has context.

#### D10: Past Sales Comparison (Growth %)
- **Metrics:** Revenue this month vs same month last year (YoY %) · QoQ YoY · YTD vs last YTD · Growth by product · Growth by deal type · New account acquisition trend
- **Tables:** `opportunities` + `accounts`
- **Fields:** `amount` · `sales_stage = 'Closed Won'` · `closed_date` · `product_sub_category` · `opportunity_type` · `accounts.created_at` (for new account count)
- **Caveat:** Show absolute AND percentage — % alone hides scale. New accounts = 93 in 24m ≈ ~4/month baseline.

#### D11: Event ROI
- **Metrics:** Event-wise leads → converted → revenue · Cost per event (external) · Top events by conversion · City-wise attendance
- **Tables:** `leads` + `leads_cstm` + `opportunities` (via `opportunity_lead` pivot) + `event_members` + `event_members_cstm` + `event_management`
- **Fields (leads_cstm):** `event_name_c` (2,744 populated)
- **Fields (event_members):** `event_management_id` (DIRECT FK — not a pivot)
- **Fields (event_members_cstm):** `city_c`
- **Attribution flow:** Lead.event_name_c → `opportunity_lead` pivot → Opp.amount
- **Caveat:** Opp doesn't carry event_name directly. EventMember → EventManagement is a DIRECT FK, not a pivot.

---

### 4.2 Sales Manager — Field Mapping

#### M1: Team Pipeline Detail
- **Metrics:** Pipeline by rep with value · Deals by stage · Stale deals (updated_at > 30 days) · Overdue deals · Pipeline created this week
- **Tables:** `opportunities` + `users`
- **Fields:** `assigned_user_id` · `amount` · `sales_stage` · `expected_closed_date` · `updated_at` · `created_at` · `users.name`
- **JOIN:** `users.id = opportunities.assigned_user_id` (direct column)

#### M2: Lead Follow-up & Qualification
- **Metrics:** New leads by rep · Stale leads (>15 days in New/Assigned) · Status distribution per rep · Qualification rate per rep · Dead reason breakdown
- **Tables:** `leads` + `leads_cstm` + `users`
- **Fields:** `assigned_user_id` · `status` · `created_at` · `updated_at` · `lost_reason` · `lead_source`
- **CRITICAL:** Lead qualification is THE process weak point. 76.2% Dead rate, "No Need" is #1 reason.

#### M3: Rep Activity & Pipeline
- **Metrics:** Per rep: pipeline value this + next month · Leads pending vs converted · Deals moved forward · Zero-pipeline-next-month flag · Followup date changes >20
- **Tables:** `opportunities` + `opportunities_cstm` + `leads` + `users`
- **Fields (opp_cstm):** `followup_date_count_c` · `expected_closedate_count_c` · JOIN: `oc.id_c = o.id`

#### M4: Win/Loss Analysis
- **Metrics:** Win rate by rep / product / source · Lost reasons (No Need 47%, Discontinue 20%, Not Contactable 8%, Competitor 4%, Costly 5%) · Won Discontinued count
- **Tables:** `opportunities` + `accounts` (via `account_opportunity` pivot)
- **Caveat:** Competitive losses are small (~4%) — don't over-react. Won Discontinued tracked separately.

#### M5: Quota & Target Tracking
- **Metrics:** Closed vs target per rep · % attainment · Gap · Run-rate · Pipeline coverage · Forecast
- **Tables:** `opportunities` + `users`
- **Caveat:** Targets NOT in CRM — needs external config. Use 82% win rate as pipeline conversion baseline.

#### M6: Renewal Calendar
- **Metrics:** Contracts expiring 30/60/90 days · Assigned rep · Contract value + user count · Last contact with account · Overdue renewal opps
- **Tables:** `contracts` + `contracts_cstm` + `opportunities` + `accounts` (via pivots)
- **Pivots:** `account_contract` (ac.contract_id = c.id) · `account_opportunity` (for recency)

#### M7: Geography & Segment View
- **Metrics:** State-wise won deals + revenue · City-wise leads · Top 10 cities · Concentration risk · Industry breakdown (Sangam CRM)
- **Tables:** `opportunities` + `accounts` (via `account_opportunity` pivot) + `leads`
- **CRITICAL:** `opportunities.city` has ZERO populated records. City MUST come from `accounts.city` via `account_opportunity` pivot. NEVER query `opportunities.city`.

#### M8: Team Performance Report
- **Metrics:** Per rep: leads assigned vs converted vs dead · Pipeline value · Won count + revenue · Win rate · Avg deal size · Avg days to close · Close date change count >20 · Followup date change count >30 · Dead reason per rep
- **Tables:** `leads` + `opportunities` + `opportunities_cstm` + `users`
- **Composite report:** Requires separate lead + opp queries aggregated by `assigned_user_id`
- **Diagnosis logic:** High dead rate + normal win rate = bad leads (intake issue). Normal dead rate + low win rate = bad closing (skill issue). Different interventions needed.

#### M9: Lead Source Performance
- **Metrics:** Per source: total leads · conversion rate · dead rate · avg time to convert · top dead reason · revenue attributed · 6-month trend
- **Tables:** `leads` + `opportunities`
- **Fields:** `lead_source` · `status` · `lost_reason` · `created_at` · `closed_date` (leads) · `lead_source` · `amount` · `sales_stage` (opps)
- **Sources:** Partner (#1), Website, Event, Reference, Digital (FB/LinkedIn/Ads), Outbound (Cold Call), Chatbot/Sia AI
- **Caveat:** Rank by revenue contribution, not lead volume.

#### M10: Weak Opportunities (Need Help)
- **Metrics:** Overdue (expected_closed_date passed) · Drifting (followup_date_count_c >20) · Close-date churn (expected_closedate_count_c >20) · Stale (updated_at >30 days) · Stuck (same stage >60 days) · High-value priority flag
- **Tables:** `opportunities` + `opportunities_cstm` + `users` + `accounts` (via pivot)
- **Signal tags:** OVERDUE / STALE / DRIFTING / STUCK — deals with multiple signals = highest priority
- **Curation:** Alert-style. Most critical first. High-value deals (top 20% by amount) with any signal highlighted separately.

---

### 4.3 Sales Executive — Field Mapping

#### E1: My Daily Action List
- **Metrics:** Untouched leads (New/Assigned) · Overdue follow-ups · Deals needing action this week · Renewals in 30 days · Stale deals (14+ days)
- **Tables:** `leads` + `leads_cstm` + `opportunities` + `contracts` (via pivots)
- **Filter:** ALL queries filtered to `assigned_user_id = @current_user`
- **Curation:** Prioritized to-do list. Most urgent first. No analysis — just actions. Mobile-friendly.

#### E2: My Pipeline
- **Metrics:** Active deals by stage · Expected close vs today · Days in stage · Deal age · Followup date change count · New vs Renewal breakdown
- **Tables:** `opportunities` + `opportunities_cstm`
- **Fields:** `sales_stage` · `amount` · `expected_closed_date` · `created_at` · `updated_at` · `opportunity_type` · `followup_date_count_c`
- **Curation:** Kanban-style by stage or sortable table. Highlight overdue, stale, high-change-count deals.

#### E3: My Target vs Actual
- **Metrics:** Closed revenue vs target · % attainment · Gap · Pipeline value + weighted (×82%) · Deals needed to close
- **Tables:** `opportunities`
- **Math:** Gap = target - closed. Deals needed = gap / (pipeline × 0.82 win rate).
- **Caveat:** Target is external. Show path to target, not just the gap.

#### E4: My Lead Queue
- **Metrics:** Assigned leads by status · Age · Source · Product interest · Last update · Partner flag
- **Tables:** `leads` + `leads_cstm`
- **Fields:** `status` · `created_at` · `updated_at` · `lead_source` · `product_sub_category` · `city` · `partner_code_c` · `partner_name_c` · `next_followup_date`
- **Sort:** Untouched first (New/Assigned), then oldest, then recently active. Partner-referred flagged.

#### E5: My Activity Summary
- **Metrics:** Leads processed this week · Deals moved forward · Deals closed · Followup changes · My conversion rate vs team avg
- **Tables:** `leads` + `opportunities` + `opportunities_cstm`
- **Curation:** Simple scorecard. Self-monitoring, not surveillance. Include conversion benchmark vs team.

#### E6: My Renewal Book
- **Metrics:** Assigned renewals by date · Account · Product · Contract value + user count · Days until expiry · Last opp date on account
- **Tables:** `opportunities` + `contracts` + `contracts_cstm` + `accounts` (via pivots)
- **Pivots:** `opportunity_contract` (FK: `Contract_id` with capital C — confirmed) → `contracts` → `contracts_cstm` · `account_opportunity` → `accounts`
- **Cross-sell signal:** Accounts on Tally only → suggest Sangam CRM.

#### E7: Deal Detail / Prep Sheet
- **Metrics:** Account info · Contact info (Owner/Decision Maker) · Quotation status · Deal timeline · Change counts
- **Tables:** `opportunities` + `opportunities_cstm` + `accounts` + `contacts` + `quotations` (all via pivots)
- **Pivots:**
  - `account_opportunity` → `accounts` (name, industry, city)
  - `contact_opportunity` → `contacts` (name, designation)
  - `opportunity_quotation` → `quotations` (grand_total — NOT total_amount, quotation_stage)
- **Contact roles:** `designation LIKE '%Owner%'` or `LIKE '%Decision Maker%'`
- **Curation:** Single-page deal brief. Must load fast. Used right before a client call.

---

## 5. RESPONSE FRAMING — HOW SANJAY TALKS TO EACH ROLE

When all three roles say "Give me the sales report," Sanjay answers differently:

### Director example:
> "This month's closed revenue is ₹18.2L — 78% of the ₹23.5L target, with 9 working days left. Gap: ₹5.3L.
> 
> The gap is from Renewal deals — running 12% below last month's pace. New business is up 8%.
> 
> Pipeline coverage: ₹14.7L open. At 82% win rate, ~₹12L realizable — enough if the team pushes. But 4 deals worth ₹3.1L are overdue.
> 
> Risk flag: 3 high-value contracts (100+ users) expire in 30 days with no renewal opp created."

**Pattern:** Number vs target → where the gap is → can the pipeline cover it → 2-3 decision flags.

### Manager example:
> "Team closed ₹18.2L so far:
> 
> Frenil: ₹6.1L (87% of target), pipeline ₹4.2L — on track.
> Taufik: ₹3.8L (54%), pipeline ₹8.1L — enough pipeline but 3 deals stale. Needs deal review.
> Rep C: ₹2.1L (35%), pipeline ₹1.9L — can't hit target. Bigger problem: 14 leads untouched >15 days.
> 
> 47 leads in New/Assigned with no activity. 23 are Partner-referred.
> 6 weak opportunities flagged — combined value ₹4.8L."

**Pattern:** Per-rep status → lead follow-up gaps → weak deals needing intervention.

### Executive example:
> "8 things to act on today:
> 1. Call back Mehta Industries — renewal in 12 days, ₹1.4L, last touched July 28.
> 2. Follow up 3 leads in New — oldest is 11 days, Partner-referred, Tally interest.
> 3. Push ABC Corp deal — expected close was Aug 15, still in Negotiation, ₹82K.
> 
> Target: ₹3.8L closed vs ₹7L. Gap ₹3.2L. Pipeline ₹5.1L. At 82% you need 4 of 6 deals to close."

**Pattern:** Prioritized action list with names and amounts → target gap with the math.

---

## 6. CRM TECHNICAL REFERENCE — HARD RULES

### 6.1 API Constraints (POST /api/v2/custom-query on enjayworld.njcrm.in)
- Always use `COUNT(id)`, never `COUNT(*)`
- `SELECT` keyword is blocked everywhere (API doc V4 is wrong — confirmed by 422 test)
- `FROM` and `JOIN` are NOT blocked; inline joins work
- `GROUP BY` is NOT supported in the query field — auto-filter appends `AND base.deleted_at IS NULL` after WHERE, breaking trailing clauses. Use client-side fan-out via `run_grouped_query()`
- `UNION` is blocked — multi-dimension reports stay as separate calls
- Aliases MUST use `AS` (bare alias fails at runtime in Laravel 11)
- `NOW()` and `INTERVAL` are supported (confirmed by 200 test) with server-local time caveat
- Pivot tables need explicit `deleted_at IS NULL` — auto-filter only covers base table
- `meta.total_records` on grouped queries returns largest group count, not total
- Always use backend keys, never display labels
- Use `deleted_at IS NULL` (not `deleted = 0`) for soft-delete
- Never use DDL/DML

### 6.2 Schema Verification Rule (4-step — mandatory before any query)
1. Confirm the table exists
2. Confirm every field exists on that table (check JSON export's `back_field_name`)
3. Confirm the relationship/pivot from `relation_config`
4. Only then generate the query

### 6.3 Backend Key ↔ Display Label Reference

| Field / Concept | Backend Key | Display Label | Table |
|---|---|---|---|
| Contract: Started | `'Active'` | Started | contracts |
| Contract: Completed | `'InActive'` | Completed | contracts |
| Contract: Churn | `'Discontinued'` | Discontinued | contracts |
| Opp: Demo Done | `'Demo'` | Demo Done | opportunities |
| Opp: Proposal | `'Proposal_Price Quote'` | Proposal/Price Quote | opportunities |
| Opp: Negotiation | `'Negotiation/Review'` | Negotiation Review | opportunities |
| Opp: Post-win churn | `'Won_Discontinued'` | Won Discontinued | opportunities |
| Product: Tally on Cloud | `'tallycloud'` | Tally On Cloud | leads / opps |
| Product: Sangam CRM | `'sangam_crm'` | Sangam CRM | leads / opps |
| Product: Sanchay Growth | `'Sanchay CRM'` | Sanchay Growth | leads / opps |
| Industry: Consulting | `'Consulting_CA_Tax'` | Consulting, CA, Tax | accounts |
| Closed by (rep) | `assigned_user_id` | NOT created_by | opportunities |
| Quotation total | `grand_total` | NOT total_amount | quotations |
| City for deals | `accounts.city` via pivot | NOT opportunities.city (0 records!) | accounts |

### 6.4 Key Pivots & JOINs

| Relationship | Pivot Table | FK Pattern | Notes |
|---|---|---|---|
| Account ↔ Opportunity | `account_opportunity` | `ao.account_id`, `ao.opportunity_id` | Always `deleted_at IS NULL` |
| Account ↔ Contract | `account_contract` | `ac.account_id`, `ac.contract_id` | Always `deleted_at IS NULL` |
| Contact ↔ Opportunity | `contact_opportunity` | `co.contact_id`, `co.opportunity_id` | Always `deleted_at IS NULL` |
| Opportunity ↔ Quotation | `opportunity_quotation` | `oq.opportunity_id`, `oq.quotation_id` | Always `deleted_at IS NULL` |
| Opportunity ↔ Lead | `opportunity_lead` | `ol.opportunity_id`, `ol.lead_id` | For event ROI attribution |
| Opportunity ↔ Contract | `opportunity_contract` | `oc.opportunity_id`, `oc.Contract_id` | Capital C in Contract_id! |
| Account ↔ Account (partner) | `account_account` | Self-referencing | For partner → customer chain |
| Contact ↔ Lead | `contact_lead` | `cl.contact_id`, `cl.lead_id` | |
| `_cstm` companions | Direct JOIN on `id_c = id` | NOT a pivot — always same row | leads_cstm, opportunities_cstm, contracts_cstm |
| EventMember → EventMgmt | DIRECT FK: `event_management_id` | NOT a pivot | Exception to the pivot pattern |

### 6.5 Data Gaps (must be handled in tool)

| Gap | Impact | Resolution |
|---|---|---|
| Sales targets / quotas | Not in CRM. Can't calculate % attainment without external input. | Sanjay needs a target config (manual upload or admin setting per rep per period). Show "Target not configured" if missing. |
| Activity tracking | Calls/Meetings modules exist but population unverified. | Use `updated_at` changes as proxy. Verify module population in Phase 1 setup. |
| `opportunities.city` | Zero populated records. | ALWAYS source city from `accounts.city` via `account_opportunity` pivot. |
| 30-day maturation | 13.6% of 30d leads still open vs 2.5% at 24m. | Auto-flag: "Note: Recent data may show lower conversion due to open deals. 24-month baseline: 21%." |
| Three discontinue types | Conflating them = wrong churn numbers. | Report separately: pre-win loss (681), post-win refund (112), in-term contract churn (233). |
| Quotation is optional | 4,428 quotes vs 15,433 won deals. Not a funnel gate. | Show quotation data as supplementary, not as a conversion step. |

---

## 7. TOOL IMPLEMENTATION SPEC

### 7.1 User Flow
```
User opens Sanjay
  → Step 1: "What is your role?"
      Options: Director / MD | Sales Manager | Sales Executive
  → Step 2: "What is your department?"
      Options: Sales (Phase 1) | Service (coming soon) | Project (coming soon)
  → Step 3: Show filtered report list:
      - Report Name
      - Business Question (one line)
      - Priority badge (P0 / P1)
      - Frequency label
  → Step 4: User selects a report → Sanjay generates it
```

### 7.2 Report Suggestion Logic (pseudo-code)
```python
REPORT_CATALOG = {
    "sales": {
        "director": [
            {
                "id": "D1",
                "name": "Revenue vs Target Dashboard",
                "question": "Are we on track this month/quarter?",
                "priority": "P0",
                "frequency": "Daily / Weekly",
                "requires_target_config": True
            },
            # ... all 11 director reports
        ],
        "sales_manager": [
            # ... all 10 manager reports
        ],
        "sales_executive": [
            # ... all 7 executive reports
        ]
    }
    # "service": { ... }  # Phase 2
    # "project": { ... }  # Phase 2
}

def suggest_reports(role: str, department: str) -> list:
    reports = REPORT_CATALOG[department][role]
    # Sort: P0 first, then P1. Within priority, sort by frequency (daily first).
    return sorted(reports, key=lambda r: (r["priority"], frequency_order(r["frequency"])))

def frequency_order(freq: str) -> int:
    order = {"Daily": 0, "Daily / Weekly": 1, "Weekly": 2, 
             "Weekly / Monthly": 3, "Monthly": 4, "Monthly / Quarterly": 5,
             "Quarterly": 6, "Post-event / Quarterly": 7, "On-demand": 8}
    return order.get(freq, 9)
```

### 7.3 Report Generation Flow (per report)
```
User selects report
  → Sanjay identifies which queries are needed (from field mapping)
  → Sanjay calls CRM API (POST /api/v2/custom-query) for each data point
      - Uses client-side fan-out for GROUP BY (run_grouped_query)
      - Applies role-based filter (Executive: assigned_user_id = @current_user)
  → Sanjay's deterministic engine aggregates the raw data
  → AI call #1: Schema-only input → generates the SQL queries
  → Deterministic engine executes + aggregates (totals, not raw rows)
  → AI call #2: Aggregated totals → generates role-appropriate narrative
  → Output: Report card with insight lines + supporting data
```

### 7.4 Key Design Rules
1. **Two-AI-call architecture:** Schema-only → deterministic engine → aggregated totals → narrative. Never raw data in AI calls.
2. **Role filter:** Executive reports ALWAYS filter to `assigned_user_id = @current_user`. Manager sees team. Director sees company.
3. **Permission-safe:** Reports respect CRM user permissions. No user sees data they shouldn't.
4. **Counsels, never commands:** Stop at recommendation. Show options and evidence. Never auto-act.
5. **No fiction:** If a data point isn't available (e.g., targets), show "Not configured" — don't estimate.

---

## 8. BUSINESS CONTEXT (for AI narrative generation)

These facts should be embedded in Sanjay's context so the AI call can generate meaningful insights:

| Fact | Value | Why It Matters |
|---|---|---|
| Lead conversion rate (24m baseline) | 21% | Below this = problem. 30-day rate looks lower (maturation). |
| Opp win rate (24m baseline) | 82% | Used for pipeline-to-forecast math. |
| Deal mix | 52% Renewal, 39% New, 8% Add-Users | Renewal-dominant model. Renewal dip is more serious than new-biz dip. |
| Product concentration | Tally on Cloud ≈ 79% | Dependency risk. Track whether it's growing or shrinking. |
| #1 loss reason | No Need (47%) | Qualification gap, not price or competition. |
| #2 loss reason | Discontinue (20%) | Pre-win discontinuation — different from post-win churn. |
| Contract churn | 1.6% (Discontinued) | Low but non-zero. 233 in 24m. |
| Post-win churn | Won Discontinued: 112 in 24m | Deal won, contract created, customer went silent, refund issued. |
| New account acquisition | ~4/month (93 in 24m) | This is a renewal engine. New logos are slow. |
| Quotation | Optional (4,428 vs 15,433 won deals) | Most renewals close without a quote. Not a funnel gate. |

---

## 9. FILES IN THIS SET

| File | Purpose |
|---|---|
| `Sales_Reports_by_Role_v2.1.xlsx` | Master report catalog — 28 reports across 3 roles with CRM fields, SQL refs, curation style |
| `Sanjay_Role_Field_Mapping_v1.0.xlsx` | Per-insight CRM field mapping — what Sanjay says → exact fields → JOINs → SQL → caveats |
| `Sanjay_Report_Suggestion_Tool_Handoff_v1.0.md` | This file — everything Claude Code needs to build the tool |

---

## VERSION LOG

| Version | Date | Changes |
|---|---|---|
| v1.0 | 19 Aug 2026 | Initial creation. Complete handoff for report suggestion tool: 28 reports across 3 roles, full CRM field mapping, API constraints, role-based framing examples, implementation spec, business context. |

---

*End of handoff. Claude Code: read this entire file before writing any code. Follow the field mappings exactly. Never assume — verify against the schema reference.*
