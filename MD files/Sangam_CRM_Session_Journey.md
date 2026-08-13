# Sangam CRM — Session Journey & Key Decisions

**Document v1.0 · 08 Aug 2026**
Complete record of the work done across this session: sales-process documentation, team verification, SQL query library, and the architecture discoveries that corrected them.

---

## 1. What we set out to do

Build a **business-process document** for Enjay IT Solutions describing the sales process inside Sangam CRM — grounded in real data extracted from the CRM API, not assumptions — and then generate a **SQL query library** for business reporting on the same modules.

**Inputs provided:**

| File | What it contains |
|---|---|
| `Sangam_CRM_Data_Extraction_Journey.md` | How the data was extracted (scripts, API findings, limitations) |
| `Sangam_CRM_Business_Process_Sheet.xlsx` | All modules, fields, dropdown values, record counts, and module relationships (all-time) |
| `Period_Sheets_20260807.xlsx` | Same structure but windowed: 30d / 6m / 12m / 24m / All Time (by `created_at`) |
| `period_responses_20260807.json` | Raw JSON with backend keys + labels + counts per field per module per window |
| `Relationships_20260808.xlsx` | Updated relationship export with `relation_config` column, Module Relationships + Field Relationships sheets |
| `phoenix-uat-schema-reference.html` | The verified DB architecture reference — pivot tables, `_cstm` tables, numbered suffixes |

---

## 2. Sales Process Document — the journey (v1.0 → v1.3)

### v1.0 — First draft (all-time + windowed)

Built the initial pipeline: **Lead → Opportunity → Quotation → Contract**, anchored to the Account/Contact hub, with Campaign feeding leads and Product/PriceBook supplying the catalogue.

- Confirmed the spine from 157 real foreign-key relationships (not assumed)
- Extracted stage/status/source value distributions across all windows
- Flagged stage ordering and stage meaning as **inferred, not verified**
- Identified: lead qualification is the weak point ("No Need" dominates losses), quoting step appears under-used

### v1.1 — Dropped all-time, windows only

**Why:** All-time counts were dominated by legacy imports (86% of leads were >24 months old), drowning out how the business actually runs today.

Key changes:
- **24m became the stated baseline**, 30d flagged as provisional
- **Discovered the renewal/expansion headline:** only 93 new accounts in 24m but 15,433 won deals (~166:1) — the business is overwhelmingly recurring revenue, not new-logo acquisition
- **Added maturation caveat:** lead conversion reads 8% at 30d but 21% at 24m, purely because recent leads haven't resolved yet (13.6% still open at 30d vs 2.5% at 24m) — not a performance decline
- Corrected windowed churn to 1.6% (vs 3.6% all-time)

### v1.2 — Team-verified, reframed as multi-product reseller

Sent 15 clarifying questions to the sales team (prioritised as HIGH/MED/LOW). Their answers reshaped the doc in two major ways:

**Correction 1 — Product mix:** Tally on Cloud is **79% of deal volume**; Sangam CRM is only 9%. Not a "CRM subscription business" — it's a **multi-product cloud reseller** with Tally on Cloud as the volume engine.

**Correction 2 — Renewal engine quantified:** `opportunity_type` field confirmed 52% Renewal / 39% New / 8% Additional Users. The auto-created renewal opportunity mechanism (Contract Completed → auto renewal opp → new Contract) was described by the team.

Other confirmations:
- Stage order verified: Qualification Done → Demo Done → Proposal/Price Quote → Negotiation Review → Closed Won/Lost
- "Closed Won" = a contract is created (not just a verbal yes)
- Converted lead = Account created alongside Lead, then Opportunity spun up
- Quoting is **optional by design** (not a leak) — removed the alarm
- AMFI is an event name (not a legacy import); "Others" is a live catch-all
- Partner channel: a dedicated Channel Partner Program with commission-based resellers
- Roles: Sales rep (new business) / Renewal rep (renewal cycle) / Partner team

### v1.3 — Last open item closed

"Won Discontinued" confirmed: a deal that was won (contract created), then the customer went silent → marked Won Discontinued and **refunded**. This is post-win churn, distinct from:
- **Lost reason "Discontinue"** (681 in 24m) = deal dropped *before* winning
- **Contract "Discontinued"** (233 in 24m) = a live contract that churned *in-term*

All three "discontinue" concepts are now separated in the doc.

---

## 3. Key numbers (24-month baseline)

| Metric | Value | Source |
|---|---|---|
| Leads created | 20,909 | Period sheet 24m |
| Lead conversion rate | 21.1% | status = 'Converted' / total |
| Lead death rate | 76.2% | status = 'Dead' |
| Top lead source | Partner (3,889) | lead_source windowed counts |
| Opportunities created | 19,676 | Period sheet 24m |
| Win rate (decided deals) | 81.8% | Won / (Won + Lost) |
| Deal mix — Renewal | 52% (10,172) | opportunity_type backend keys |
| Deal mix — New | 39% (7,772) | opportunity_type backend keys |
| Top product | Tally on Cloud (78.8%) | product_sub_category |
| #1 loss reason | "No Need" (1,604) | lost_reason |
| Quotations created | 4,428 | Period sheet 24m (optional step) |
| Contracts created | 14,246 | Period sheet 24m |
| Contract churn | 1.6% (233 Discontinued) | status windowed |
| New accounts | 93 | Period sheet 24m |

---

## 4. SQL Query Library — the journey (v1.0 → v1.4)

### v1.0 — First 15 queries

Generated for 15 business questions. Used display labels for dropdown values.

**Immediate correction from Harshh:** use backend keys, not display labels. This was the first critical catch — the JSON showed `key` ≠ `label` for many values:

| Backend key (DB stores) | Display label (UI shows) |
|---|---|
| `sangam_crm` | Sangam CRM |
| `sangam_mobile_crm` | Sangam Mobile CRM |
| `Free CRM` | Free Sangam CRM |
| `Sanchay CRM` | Sanchay Growth |
| `tallycloud` | Tally On Cloud |
| `Closed Won` | Closed Won |
| `Won_Discontinued` | Won Discontinued |
| `Proposal_Price Quote` | Proposal/Price Quote |
| `Demo` | Demo Done |
| `Active` (Contract) | Started |
| `InActive` (Contract) | Completed |

Using the label in a WHERE clause would silently return zero rows for many of these.

### v1.1 — Tested, issues found

Team tested all 15 queries against the live DB. Six issues reported:

| Query | Issue | Root cause |
|---|---|---|
| Q1 | Count mismatch with CRM | Recycled should count as pending |
| Q7 | `Unknown column 'l.contact_id'` | Column doesn't exist on `leads` table |
| Q8, Q11, Q12 | Need amount not count | Missing requirement |
| Q10 | Only returns "Not Set" | `Opportunity.state` has 0 records |
| Q13 | `Unknown column 'o.account_id'` | Column doesn't exist on `opportunities` table |
| Q15 | `Unknown column 'followup_date_count_c'` | Column doesn't exist on `opportunities` table |

Added 5 new questions (Q16–Q20): won opps with no quotes, leads without website, opportunity aging, sales person performance, contracts about to expire.

### v1.2 — _cstm hypothesis (partially right)

Hypothesised that `_c` fields live in `_cstm` extension tables and `relate` fields might too. Applied `_cstm` JOIN approach to Q7, Q13, Q15.

### v1.3 — Backtick hypothesis (wrong direction)

New Relationships export showed `contact_id`, `account_id` with 46K–50K records populated. Concluded columns exist but ODBC chokes on the names. Applied backtick-quoting. This was incorrect — the population counts came from the metadata layer, not from actual DB columns on the module tables.

### v1.4 — Architecture confirmed (correct)

The **Phoenix UAT Schema Reference** revealed the actual DB architecture and explained every error:

**Rule 1 — Cross-module FKs live on PIVOT tables:**
- `account_opportunity` is a **separate table** with columns `account_id` and `opportunity_id`
- `opportunities` does NOT have an `account_id` column
- Same pattern for `contact_lead`, `opportunity_quotation`, `account_contract`, etc.

**Rule 2 — Custom `_c` fields live in `_cstm` companion tables:**
- `followup_date_count_c` is in `opportunities_cstm`, joined via `id_c = id`
- Every module has a matching `_cstm` table for Studio-added fields

**Rule 3 — Numbered suffixes are distinct parallel relationships:**
- `account_opportunity` and `account_opportunity_1` are separate pivot tables with separate FK pairs
- Never assume they're duplicates

**Rule 4 — The `relationships` metadata table is the authoritative join map:**
- Column names on pivot tables don't follow a predictable pattern
- The `relation_config` column gives the real pivot table name

The corrected join patterns:

```sql
-- Account → Opportunity (PIVOT)
FROM opportunities o
JOIN account_opportunity ao ON ao.opportunity_id = o.id
JOIN accounts a ON a.id = ao.account_id

-- Contact → Lead (PIVOT)
FROM leads l
LEFT JOIN contact_lead cl ON cl.lead_id = l.id

-- Opportunity → Quotation (PIVOT)
FROM opportunities o
LEFT JOIN opportunity_quotation oq ON oq.opportunity_id = o.id

-- Custom _c fields (_CSTM)
FROM opportunities o
JOIN opportunities_cstm oc ON oc.id_c = o.id
WHERE oc.followup_date_count_c > 30
```

---

## 5. Architecture cheat sheet

### Database structure

| Convention | Pattern | Example |
|---|---|---|
| Module table | snake_case plural | `leads`, `opportunities`, `contracts` |
| Custom fields | `_cstm` companion table, join on `id_c = id` | `opportunities_cstm.followup_date_count_c` |
| Cross-module FK | Pivot/junction table named by `relation_config` | `account_opportunity`, `contact_lead` |
| Audit trail | `_audit` tables | `accounts_audit` |
| Numbered relationships | Separate pivot tables with `_N` suffix | `account_opportunity_1` with `account_id_1 / opportunity_id_1` |
| Soft delete | `deleted_at IS NULL` | All module tables |
| Dropdown backend keys | Stored in DB, often ≠ display label | `'sangam_crm'` not `'Sangam CRM'` |

### Sales pipeline join graph

```
Campaign ──┬── campaign_lead ──→ Lead
           └── campaign_opportunity ──→ Opportunity

Contact ──── contact_lead ──→ Lead
Account ──── account_lead ──→ Lead
Account ──── account_contact ──→ Contact
Account ──── account_opportunity ──→ Opportunity
Contact ──── contact_opportunity ──→ Opportunity (M:N)

Opportunity ── opportunity_quotation ──→ Quotation
Quotation ──── quotation_quotationlineitem ──→ QuotationLineItem
Opportunity ── opportunity_contract ──→ Contract
Account ──── account_contract ──→ Contract
Contract ──── contract_product ──→ Product (M:N)

PriceBook ── pricebook_productmaster ──→ ProductMaster (M:N)
```

### Key backend key ≠ label catches

| Module.Field | Backend key | Display label |
|---|---|---|
| Contract.status | `Active` | Started |
| Contract.status | `InActive` | Completed |
| Lead.product_sub_category | `sangam_crm` | Sangam CRM |
| Lead.product_sub_category | `sangam_mobile_crm` | Sangam Mobile CRM |
| Lead.product_sub_category | `Free CRM` | Free Sangam CRM |
| Lead.product_sub_category | `Sanchay CRM` | Sanchay Growth |
| Opportunity.sales_stage | `Demo` | Demo Done |
| Opportunity.sales_stage | `Proposal_Price Quote` | Proposal/Price Quote |
| Opportunity.sales_stage | `Won_Discontinued` | Won Discontinued |

---

## 6. Standing rules established

1. **SELECT/COUNT/aggregate only** — no CREATE, UPDATE, ALTER, DELETE, or any DDL/DML that modifies data
2. **Backend keys in all WHERE clauses** — never display labels
3. **Soft-delete guard:** `WHERE deleted_at IS NULL` on every query
4. **Cross-module joins via pivot tables** — never assume a FK column exists on the module table
5. **Custom `_c` fields via `_cstm` tables** — join on `id_c = id`
6. **Windowed data is the reliable baseline** — all-time is distorted by legacy imports
7. **24m is the operating baseline; 30d is provisional** (maturation effect)
8. **Errors and anomalies go to logs only** — never into Excel output sheets

---

## 7. Files produced

| File | Version | What it is |
|---|---|---|
| `Sangam_CRM_Sales_Process_v1.0.html` | v1.0 | Initial sales-process doc (all-time + windowed) |
| `Sangam_CRM_Sales_Process_v1.1.html` | v1.1 | Windows only, maturation caveat, renewal headline |
| `Sangam_CRM_Sales_Process_v1.2.html` | v1.2 | Team-verified, multi-product reseller, deal-type mix, product mix, roles |
| `Sangam_CRM_Sales_Process_v1.3.html` | v1.3 | Won Discontinued confirmed, three "discontinue" concepts separated |
| `Sangam_CRM_Sales_Process_Questions_v1.0.xlsx` | v1.0 | 15 clarifying questions for the sales team |
| `Sangam_CRM_SQL_Queries_v1.0.xlsx` | v1.0 | First 15 SQL queries (used display labels — wrong) |
| `Sangam_CRM_SQL_Queries_v1.1.xlsx` | v1.1 | Fixed 8 issues, added 5 new queries, tried _cstm joins |
| `Sangam_CRM_SQL_Queries_v1.2.xlsx` | v1.2 | Reverted to direct FK (wrong — based on incomplete relationship data) |
| `Sangam_CRM_SQL_Queries_v1.3.xlsx` | v1.3 | Backtick-quoted FKs (wrong — columns don't exist on module tables) |
| `Sangam_CRM_SQL_Queries_v1.4.xlsx` | v1.4 | **Correct architecture** — pivot tables + _cstm, from Phoenix UAT Schema Reference |

---

## 8. What's still open / next steps

- **Test v1.4 SQL queries** — Q7, Q10, Q13, Q15, Q16 are the ones with architectural fixes; if those pass, the pattern is locked
- **Extend to other processes** — Service/Support, Renewals (the schema reference already covers these domains)
- **SQL query library expansion** — more business questions as needed, now on the correct architecture
- **Sales process doc for Sanjay** — this doc feeds directly into the Sanjay AI analytics product as the business-context source
- **Per-value windowed counts** — the expensive List View run (`fetch_value_windows.py`) hasn't been done yet; needed only if channel/stage trends need to be fully time-accurate beyond what the period sheets provide

---

## 9. Lessons learned (for future sessions)

1. **Never trust metadata field lists as DB column confirmations.** The CRM metadata (`field_defs`) lists fields that exist in the application layer — many are virtual/computed or live in companion tables, not as direct columns on the module table.

2. **The `relationships` metadata table is the only reliable join map.** Column names on pivot tables don't follow a predictable convention; the `relation_config` column gives the actual pivot table name.

3. **Backend key ≠ display label is a silent-failure risk.** A `WHERE status = 'Started'` looks correct but returns zero rows because the backend key is `'Active'`. Always verify from the raw JSON (`key` field), never from the Excel sheet (which shows labels).

4. **All-time data is unreliable for process analysis.** Legacy imports, retired dropdown values, and historical bulk operations dominate the counts. Windowed data (30d/6m/12m/24m) strips that noise away.

5. **Narrow windows understate outcomes (maturation effect).** A 30-day lead conversion rate of 8% isn't a decline — 13.6% of those leads are still open. Always read narrow windows with the "still open" share in mind.

6. **Ask the team before asserting.** The "quoting is bypassed" alarm (v1.0–v1.1) was wrong — quoting is optional by design. The "CRM subscription business" framing was wrong — it's a multi-product cloud reseller. Data tells you *what*; the team tells you *why*.

---

## Changelog

| Version | Date | Change |
|---|---|---|
| v1.0 | 08 Aug 2026 | Initial session journey document. |
