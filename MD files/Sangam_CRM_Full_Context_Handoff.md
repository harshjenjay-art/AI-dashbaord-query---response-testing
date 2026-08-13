> ⚠ **SUPERSEDED** — this file is historical context only. For current rules,
> read `query-generation-rules/QUERY_GENERATION_RULES.md` (canonical, versioned).
> Where this file conflicts with the canonical rules, the rules win.

# Sangam CRM — Full Context Handoff

**Document v1.0 · 11 Aug 2026**
Everything needed to continue this work in a new chat session. Read this entire file before doing anything.

---

## FILES TO ATTACH WITH THIS DOCUMENT

Attach these files when starting the new chat. Without them, the context is incomplete.

### Required (attach all)

| File | What it is | Why needed |
|---|---|---|
| **This file** (`Sangam_CRM_Full_Context_Handoff.md`) | Context handoff | Bootstraps the new session |
| `Sangam_CRM_Business_Process_Sheet.xlsx` | All modules, fields, dropdown values, record counts, relationships | The primary schema reference for field verification |
| `Period_Sheets_20260807.xlsx` | Windowed record counts: 30d / 6m / 12m / 24m / All Time | Activity data for business-process analysis |
| `period_responses_20260807.json` | Raw JSON with backend keys + labels + counts | The ONLY reliable source for dropdown backend keys |
| `Relationships_20260808.xlsx` | Module Relationships + Field Relationships sheets | Pivot table names, FK columns, relate field mappings |
| `phoenix-uat-schema-reference.html` | Verified DB architecture reference | Confirms pivot tables, _cstm tables, numbered suffixes |
| `Relationship_Schema.md` | Complete relationship schema with field glossary, relationship map (69 rows), query templates | The authoritative join reference — overrides everything else |
| `Sangam_CRM_API_Complete_Documentation_V2.md` | Updated API documentation | Soft-delete confirmation, field types, module naming |
| `Sangam_CRM_Sales_Process_v1.4.html` | Current sales process document | The latest verified business-process doc |
| `Sangam_CRM_SQL_Queries_v1.9.xlsx` | Current SQL query library (41 queries) | Old queries in Col C, improved in Col G |
| `Sangam_CRM_SQL_Query_Generation_Journey.md` | Full query generation journey | Error history, architecture learnings, rules |
| `Sangam_CRM_Session_Journey.md` | Overall session journey | Everything done, decisions made, open items |

### Optional (attach if continuing that specific work)

| File | When to attach |
|---|---|
| `Sangam_CRM_Data_Extraction_Journey.md` | If modifying the Python extraction toolkit |
| `Sangam_CRM_Sales_Process_Questions_v1.0.xlsx` | If revisiting team Q&A (already incorporated) |

---

## WHAT WE BUILT

### 1. Sales Process Document (HTML, v1.4)

A business-process document for Enjay IT Solutions describing the Sangam CRM sales process, grounded entirely in real data from the CRM API export.

**The pipeline:** Lead → Opportunity → Quotation (optional) → Contract, anchored to Account/Contact hub, with a renewal loop (Contract Completed → auto renewal Opportunity → new Contract).

**Current sections:**
- §00 Method (rolling windows, no all-time)
- §01 Executive summary (renewal/expansion business headline)
- §02 Pipeline flow diagram + intake trend + roles
- §03 Lead stage (qualify or kill, 21% conversion, sources)
- §04 Opportunity stage (82% win rate, deal mix, lost reasons)
- §05 Quotation (optional step, not a leak)
- §06 Contract (renewal loop, 1.6% churn)
- §07 Partner referral & commission loop (NEW in v1.4)
- §08 Caveats (how to trust the numbers)
- §09 Process scorecard

### 2. SQL Query Library (Excel, v1.9, 41 queries)

Business reporting queries covering leads, opportunities, quotations, contracts, accounts, contacts, partners, and users. All SELECT/COUNT/SUM only — zero DDL/DML.

**Architecture:** 17 single-table · 14 pivot · 5 _cstm · 3 direct column · 2 multi-pattern

---

## CRITICAL ARCHITECTURE RULES (non-negotiable)

These were learned through trial and error across 9 versions. Violating any of them produces wrong queries.

### Rule 1 — Query generation flow (4-step, strict)

**Step 1 → Table:** Confirm the module's table name exists.
**Step 2 → Fields:** Confirm every column exists on that table. Standard field = main table. Custom `_c` field = `_cstm` companion table.
**Step 3 → Relationships:** If crossing modules, look up the pivot table from `relation_config`. Never assume a FK exists on the module table.
**Step 4 → Generate:** Only after 1–3 pass. If anything can't be confirmed, ASK — don't guess.

### Rule 2 — Cross-module FKs live on PIVOT tables

Every relationship uses its own soft-deletable pivot table. The FK columns are on the pivot, NOT on the module table.

```sql
-- CORRECT
FROM opportunities o
JOIN account_opportunity ao ON ao.opportunity_id = o.id AND ao.deleted_at IS NULL
JOIN accounts a ON a.id = ao.account_id

-- WRONG (column doesn't exist)
FROM opportunities o
JOIN accounts a ON a.id = o.account_id
```

**Exception:** Some fields are "plain relate" (direct columns on the module table):
- `assigned_user_id` — direct on leads, opportunities, contracts
- `created_by`, `updated_by` — direct on most modules
- `account_id` on leads — confirmed as plain relate by the Relationship Schema doc

### Rule 3 — Pivot tables need `deleted_at IS NULL`

The Relationship Schema doc confirms: "every relationship is implemented as its own soft-deletable pivot table." Always add `AND pivot.deleted_at IS NULL` on pivot JOINs.

### Rule 4 — Custom `_c` fields live in `_cstm` tables

```sql
-- CORRECT
JOIN opportunities_cstm oc ON oc.id_c = o.id
WHERE oc.followup_date_count_c > 30

-- WRONG (column doesn't exist on main table)
WHERE o.followup_date_count_c > 30
```

### Rule 5 — Backend keys ≠ display labels

The DB stores backend keys. WHERE clauses must match the key, not the label. Verify from the JSON export's `key` field, never from the Excel sheet (which shows labels).

**Critical catches:**

| Module.Field | Backend key | Display label |
|---|---|---|
| Contract.status | `'Active'` | "Started" |
| Contract.status | `'InActive'` | "Completed" |
| Lead.product_sub_category | `'sangam_crm'` | "Sangam CRM" |
| Lead.product_sub_category | `'sangam_mobile_crm'` | "Sangam Mobile CRM" |
| Lead.product_sub_category | `'Free CRM'` | "Free Sangam CRM" |
| Lead.product_sub_category | `'Sanchay CRM'` | "Sanchay Growth" |
| Opportunity.sales_stage | `'Demo'` | "Demo Done" |
| Opportunity.sales_stage | `'Proposal_Price Quote'` | "Proposal/Price Quote" |
| Opportunity.sales_stage | `'Won_Discontinued'` | "Won Discontinued" |
| Opportunity.sales_stage | `'Negotiation/Review'` | "Negotiation Review" |
| Opportunity.product_sub_category | `'tallycloud'` | "Tally On Cloud" |
| Account.industry | `'Consulting_CA_Tax'` | "Consulting, CA, Tax" |

### Rule 6 — Soft-delete guard

`WHERE deleted_at IS NULL` on every query. Confirmed as timestamp (not integer `deleted`).

### Rule 7 — SELECT/COUNT/SUM only

No CREATE, UPDATE, ALTER, DELETE, DROP, INSERT, TRUNCATE. No DDL/DML of any kind.

### Rule 8 — Record counts only

Don't expose raw data. Use COUNT(*), SUM(), AVG(), GROUP BY.

---

## KEY PIVOT TABLE MAP (verified from Relationship Schema)

| Parent → Related | Pivot table | Parent FK | Related FK | Type |
|---|---|---|---|---|
| Account → Account (self-ref) | `account_account` | `account_id` | `account_id_id` | 1:N |
| Account → Contact | `account_contact` | `account_id` | `contact_id` | 1:N |
| Account → Contract | `account_contract` | `account_id` | `contract_id` | 1:N |
| Account → Lead | `account_lead` | `account_id` | `lead_id` | 1:N ◆ |
| Account → Opportunity | `account_opportunity` | `account_id` | `opportunity_id` | 1:N |
| Account → Quotation | `account_quotation` | `account_id` | `quotation_id` | 1:N |
| Account → Ticket | `account_ticket` | `account_id` | `ticket_id` | 1:N |
| Campaign → Lead | `campaign_lead` | `campaign_id` | `lead_id` | 1:N |
| Campaign → Opportunity | `campaign_opportunity` | `campaign_id` | `opportunity_id` | 1:N |
| Contact → Account | `contact_account` | `contact_id` | `account_id` | 1:N ◆ |
| Contact → Lead | `contact_lead` | `contact_id` | `lead_id` | 1:N ◆ |
| Contact → Opportunity | `contact_opportunity` | `contact_id` | `opportunity_id` | N:N |
| Contact → Ticket | `contact_ticket` | `contact_id` | `ticket_id` | 1:N |
| Contract → Product | `contract_product` | `contract_id` | `product_id` | N:N |
| Contract → Ticket | `contract_ticket` | `contract_id` | `ticket_id` | 1:N |
| Opportunity → Contract | `opportunity_contract` | `opportunity_id` | `Contract_id` | 1:N |
| Opportunity → Lead | `opportunity_lead` | `opportunity_id` | `lead_id` | 1:N |
| Opportunity → Quotation | `opportunity_quotation` | `opportunity_id` | `quotation_id` | 1:N |
| Opportunity → QuotationLineItem | `opportunity_quotationlineitem` | `opportunity_id` | `quotationlineitem_id` | 1:N |
| Quotation → QuotationLineItem | `quotation_quotationlineitem` | `quotation_id` | `quotationlineitem_id` | 1:N |

◆ = `text_relationship = 1` (tab only, no dropdown on the edit form)

**Note:** `Opportunity → Contract` has FK `Contract_id` with a capital C.

---

## BUSINESS CONTEXT (verified with the sales team)

### What Enjay is
A **multi-product cloud & SaaS reseller**. Sells subscriptions — led by **Tally on Cloud** (~79% of deal volume), plus its own products (Sangam CRM ~9%, Sanchay Growth ~3%, Synapse ~2.5%, and others).

### The sales pipeline
Lead (qualify) → Opportunity (work the deal) → Quotation (optional PDF) → Contract (subscription live) → Renewal loop (auto-created renewal opp → new contract).

### Deal mix (24m)
52% Renewal · 39% New · 8% Additional Users · 0.5% Customization

### Key rates (24m baseline)
- Lead conversion: 21.1%
- Opportunity win rate (decided): 81.8%
- Contract churn: 1.6%
- #1 loss reason: "No Need" (qualification gap, not price)

### Partner process
- Partner companies have their own Account in CRM
- Lead: `partner_code_c` / `partner_name_c` in `leads_cstm` track which partner referred
- Opportunity: `lead_source = 'Partner'` (23,899 deals), commission tracked via `commission_applicable_c`, `commission_amount_c`, `commission_percentage_c`, `commission_status_c` (Pending→Done) in `opportunities_cstm`
- Account: `is_memberof` checkbox (35,148) marks customer as member of a partner; Account→Account self-ref pivot links to partner Account

### Roles
- Sales rep: owns Leads and new-business Opportunities
- Renewal rep: owns auto-created renewal Opportunities and their Contracts
- Channel Partner team: runs the Partner Program

### Three "discontinue" concepts (don't conflate)
- Lost reason "Discontinue" (681 in 24m) = deal dropped BEFORE winning
- Sales stage "Won Discontinued" (~112 in 24m) = won, then customer went silent → refunded
- Contract status "Discontinued" (233 in 24m) = live contract churned in-term

### Confirmed field meanings
- "Closed Won" = a contract is created (not just a verbal yes)
- Converted lead = Account created alongside Lead, then Opportunity spun up
- "Dead" lead = permanent disqualification, but can be "Recycled" back
- Quoting is optional by design (not a leak)
- Contract "Completed" = term finished (healthy) → feeds renewal loop
- Contract status key `'Active'` = label "Started" (live)
- "Decision maker" contact = `designation LIKE '%Decision Maker%'`
- "Owner" contact = `designation LIKE '%Owner%'`
- Social media lead sources = Facebook, LinkedIn, Instagram only
- "Closed by" on Opportunity = `assigned_user_id` (the rep who owns the deal)

---

## FIELDS THAT DON'T EXIST WHERE YOU'D EXPECT

| Expected on | Actually on | Field |
|---|---|---|
| `opportunities` | Pivot `account_opportunity` | `account_id` |
| `leads` | Pivot `contact_lead` | `contact_id` |
| `quotations` | Does NOT exist | `product_sub_category` (use `QuotationLineItem.category` via pivot) |
| `quotations` | Does NOT exist | `total_amount` (correct field: `grand_total`) |
| `opportunities` | `opportunities_cstm` | `followup_date_count_c`, `expected_closedate_count_c`, `commission_amount_c`, `commission_status_c`, `commission_percentage_c`, `commission_applicable_c` |
| `contracts` | `contracts_cstm` | `no_of_user_c` |
| `leads` | `leads_cstm` | `partner_name_c`, `partner_code_c`, `partner_company_c`, `event_name_c` |
| `leads` | Direct column (plain relate) | `account_id` (confirmed — no pivot needed) |

---

## WHAT'S STILL OPEN

### Unresolved questions
1. **"Referred by company" field** — the user says a specific field exists on both Lead and Opportunity to track which partner referred. I searched exhaustively and couldn't find it by that name. The closest candidates are `partner_company_c` on Lead (1,051 populated) and `com_referral_partner_c` on Opportunity (2 records). The user was asked to check the backend field name — answer pending.

2. **Partner-wise sales queries (Q26)** — uses the `account_account` self-ref pivot, but there are 3 variants (`account_account`, `_2`, `_4`). Which one is the customer→partner link hasn't been confirmed by testing.

### Next steps flagged
- **Test v1.9 SQL queries** — especially Q7, Q10, Q13, Q16 (pivot guard improvement) and Q40 (simplified to direct column)
- **Extend to other processes** — Service/Support, Renewals (schema already covers Tickets, Contracts, Products)
- **Sanjay AI analytics product** — this work feeds into the Sanjay product roadmap (see userMemories for full context)
- **Per-value windowed counts** — the expensive List View run hasn't been done; needed if channel/stage trends need full time-accuracy

---

## ERROR HISTORY (so you don't repeat them)

| Error | Versions affected | Root cause | Lesson |
|---|---|---|---|
| Used display labels in WHERE | v1.0 | Excel shows labels, DB stores keys | Always verify from JSON `key` field |
| `leads.contact_id` errored | v1.0–v1.3 | FK is on pivot `contact_lead`, not on leads | Cross-module FKs are on pivot tables |
| `opportunities.account_id` errored | v1.0–v1.3 | FK is on pivot `account_opportunity` | Same root cause |
| `followup_date_count_c` errored | v1.0–v1.3 | Custom `_c` field in `opportunities_cstm` | `_c` fields live in `_cstm` tables |
| State returned "Not Set" only | v1.0 | `Opportunity.state` has 0 records; state is on Account | Check field population before using |
| Count instead of amount | v1.0 | "Sales" question wanted revenue, not deal count | Clarify count vs amount |
| Recycled excluded from pending | v1.0 | CRM counts Recycled as pending | Verify CRM behaviour |
| Used `quotations.total_amount` | v1.6 | Field doesn't exist; correct = `grand_total` | Verify every field |
| Used `quotations.product_sub_category` | v1.6 | Field doesn't exist; product is on LineItem | Verify every field |
| Assumed "owner contact" = customer_type | v1.6 | Guessed without asking | Always ask, never assume |
| Missing pivot `deleted_at` guard | v1.4–v1.8 | Pivots are soft-deletable | Always add `AND pivot.deleted_at IS NULL` |
| Three-version wrong-fix detour | v1.1→v1.3 | Tried _cstm → direct → backticks before getting pivot tables right | Ask for the architecture reference earlier |

---

## USER PREFERENCES (for how to work with Harshh)

- **Talk like an Assistant Product Head** — friendly, casual, direct
- **Short answers** unless implementation steps or tradeoff decisions
- **Push back** — flag bad ideas, wrong logic, scope creep
- **2-3 options with tradeoffs** on decisions, let him pick
- **Verify, don't guess** — say "I'm not sure" rather than confident fiction
- **Complete files/functions** — no partial snippets
- **Version everything** — bump version, note what changed
- **Re-read before editing** — never edit without re-reading the file first
- **Don't lose context** — if he references something, ask which file/feature
- **No walls of text** when a few lines will do
- **No "You can also..." tangents** he didn't ask for

---

## PROMPT TO START THE NEW CHAT

Paste this after attaching the files:

```
I'm continuing a session on the Sangam CRM project. I've attached:
1. The full context handoff MD (read this FIRST — it has all architecture rules, decisions, and open items)
2. The schema files (Business Process Sheet, Period Sheets, JSON, Relationships export)
3. The architecture references (Phoenix UAT schema, Relationship Schema MD, API V2 doc)
4. The current outputs (Sales Process v1.4 HTML, SQL Queries v1.9 xlsx, journey docs)

Read the handoff doc completely before responding. Then tell me:
- What version we're at on each deliverable
- What's still open
- And ask me what we're doing next.
```

---

## Changelog

| Version | Date | Change |
|---|---|---|
| v1.0 | 11 Aug 2026 | Initial context handoff document. |
