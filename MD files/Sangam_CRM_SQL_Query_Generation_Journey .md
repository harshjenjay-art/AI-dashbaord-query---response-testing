# Sangam CRM — SQL Query Generation Journey

**Document v1.0 · 10 Aug 2026**
Complete record of how the SQL query library was built, what went wrong, why, and how it was corrected — from the first query to 41 verified queries.

---

## 1. What we built

A library of **41 SQL queries** for business reporting on the Sangam CRM database, covering leads, opportunities, quotations, contracts, accounts, contacts, partners, and users.

**Hard constraints from the start:**
- SELECT/COUNT/SUM only — no CREATE, UPDATE, ALTER, DELETE, or any DDL/DML
- Record counts only, not raw data exposure
- All dropdown filters must use **backend keys**, not display labels
- Soft-delete guard: `WHERE deleted_at IS NULL` on every query

**What evolved (learned the hard way):**
- Cross-module joins must use **pivot tables**, not direct FK columns on module tables
- Custom `_c` fields live in **`_cstm` companion tables**, not on the main module table
- Every field, table, and relationship must be **verified from the schema export** before use — no assumptions

---

## 2. The query generation flow (final, locked version)

Every query now follows this strict 4-step verification before a single line of SQL is written:

### Step 1 → Confirm the table
Check the module's `table_name` exists in the schema/metadata export.

**Example:** "Lead" module → table `leads`. "Opportunity" → `opportunities`. "Contract" → `contracts`.

### Step 2 → Confirm every field
For each column in SELECT, WHERE, GROUP BY, ORDER BY — verify it exists on that table:

- **Standard field** → lives on the main table (e.g. `leads.status`, `opportunities.amount`)
- **Custom `_c` field** → lives in the `_cstm` companion table, joined via `id_c = id` (e.g. `opportunities_cstm.followup_date_count_c`)
- **Dropdown values** → must use the **backend key** from the JSON export's `key` field, never the `label`

### Step 3 → Confirm relationships
If the query needs data from a second module:

- Look up the `relation_config` in the relationships export — this gives the **pivot table name**
- Use `parent_id_name` and `related_id_name` as the FK columns **on the pivot table**
- **Never** assume a FK column exists on the module table itself

### Step 4 → Generate
Only after Steps 1–3 pass, write the query. Document the verification in the Notes column.

**If any step can't be confirmed → ask the user, don't guess.**

---

## 3. How relationships work in Sangam CRM

This was the single biggest source of errors and the hardest lesson. There are **three types** of field-to-table mappings:

### Type A — Direct columns (Scenario 1 relate)

Some fields are real columns directly on the module table. These are ownership/audit fields:

| Field | On table | Points to |
|---|---|---|
| `assigned_user_id` | leads, opportunities, contracts | users.id |
| `created_by` | leads, opportunities | users.id |
| `updated_by` | leads, opportunities | users.id |

**How to identify:** In the API metadata, these have `relate='default'`. They don't need a pivot table — you JOIN directly.

```sql
-- Direct column join (correct)
FROM opportunities o
JOIN users u ON u.id = o.assigned_user_id
```

### Type B — Pivot table joins (Scenario 2 relate)

Cross-module relationships use **separate junction/pivot tables**. The FK columns exist **on the pivot table**, not on either module table.

| Relationship | Pivot table (relation_config) | FK columns on pivot |
|---|---|---|
| Account → Opportunity | `account_opportunity` | `account_id` / `opportunity_id` |
| Contact → Lead | `contact_lead` | `contact_id` / `lead_id` |
| Account → Contact | `account_contact` | `account_id` / `contact_id` |
| Opportunity → Quotation | `opportunity_quotation` | `opportunity_id` / `quotation_id` |
| Account → Contract | `account_contract` | `account_id` / `contract_id` |
| Opportunity → Contract | `opportunity_contract` | `opportunity_id` / `contract_id` |
| Opportunity → Lead | `opportunity_lead` | `opportunity_id` / `lead_id` |
| Account → Lead | `account_lead` | `account_id` / `lead_id` |
| Account → Quotation | `account_quotation` | `account_id` / `quotation_id` |
| Account → Account (self-ref) | `account_account` | `account_id` / `account_id_id` |
| Quotation → QuotationLineItem | `quotation_quotationlineitem` | `quotation_id` / `quotationlineitem_id` |

**How to identify:** The `relation_config` column in the relationships export gives the pivot table name. The `parent_id_name` and `related_id_name` give the FK columns.

```sql
-- Pivot table join (correct)
FROM opportunities o
JOIN account_opportunity ao ON ao.opportunity_id = o.id
JOIN accounts a ON a.id = ao.account_id

-- NOT this (wrong — column doesn't exist on opportunities):
FROM opportunities o
JOIN accounts a ON a.id = o.account_id  -- ERROR: Unknown column
```

**Numbered suffixes:** `account_opportunity_1`, `account_opportunity_2` etc. are **separate parallel relationships**, each with its own pivot table and FK pair (`account_id_1`/`opportunity_id_1`). They are NOT duplicates.

### Type C — Custom fields in _cstm tables

Fields ending in `_c` are Studio-added custom fields stored in a companion table:

| Module table | _cstm table | Join |
|---|---|---|
| `opportunities` | `opportunities_cstm` | `opportunities_cstm.id_c = opportunities.id` |
| `leads` | `leads_cstm` | `leads_cstm.id_c = leads.id` |
| `contracts` | `contracts_cstm` | `contracts_cstm.id_c = contracts.id` |
| `accounts` | `accounts_cstm` | `accounts_cstm.id_c = accounts.id` |
| `contacts` | `contacts_cstm` | `contacts_cstm.id_c = contacts.id` |

```sql
-- Custom field join (correct)
FROM opportunities o
JOIN opportunities_cstm oc ON oc.id_c = o.id
WHERE oc.followup_date_count_c > 30

-- NOT this (wrong — column doesn't exist on opportunities):
WHERE o.followup_date_count_c > 30  -- ERROR: Unknown column
```

---

## 4. The backend key vs display label problem

The CRM database stores **backend keys** that often differ from the **display labels** shown in the UI. A WHERE clause must match the stored key, not the label.

### Critical catches that would have silently returned zero rows

| Module.Field | Backend key (use this) | Display label (never use) |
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
| Account.industry | `'Consulting_CA_Tax'` | "Consulting, CA, Tax" |
| Account.industry | `'Banking_NBFC'` | "Banking /NBFC" |
| Account.industry | `'Automobile_Retail'` | "Automobile-Retail" |
| Contact.customer_type | `'Dormant_User'` | "Dormant" |
| Contact.customer_type | `'customer n partner'` | "Customer n Partner" |
| Lead.lead_source | `'Google Adwards'` | "Google Adwards" (typo is in the key) |

### How to verify the correct key

The raw JSON export (`period_responses_*.json`) contains both:
```json
{"key": "sangam_crm", "label": "Sangam CRM", "count": 5627}
```
Always use the `key` value in SQL. The Excel sheet shows `label` — never trust it for WHERE clauses.

### Keys that happen to match their labels (safe but still verify)

`'Closed Won'`, `'Closed Lost'`, `'Converted'`, `'Dead'`, `'New'`, `'Assigned'`, `'Renewal'`, `'Partner'`, `'Event'`, `'Facebook'`, `'LinkedIn'`, `'Instagram'`.

---

## 5. How tables and fields are chosen

### For single-table queries (no cross-module data needed)

Most queries only touch one module table. The decision tree:

1. **Identify the module** from the question (e.g. "leads by source" → `leads` table)
2. **Check each field** in the JSON export — confirm `back_field_name` exists with `record_count > 0`
3. **Check if any field is `_c`** — if yes, add a JOIN to the `_cstm` table
4. **Check dropdown values** — use `key` not `label` from `dom_wise_count`

**Examples of single-table queries:** Q1 (source wise pending leads), Q3 (month wise leads flow), Q8 (product wise sales), Q9 (stale deals), Q18 (opportunity aging).

### For cross-module queries (need data from 2+ modules)

1. **Identify both modules** (e.g. "state wise sales" needs opportunities + accounts)
2. **Check if a direct column exists** (Type A) — only for `assigned_user_id`, `created_by`, `updated_by`
3. **If not Type A → look up the pivot table** in the relationships export's `relation_config` column
4. **Chain pivots if needed** — e.g. Opportunity → `account_opportunity` → Account → `account_account` → Partner Account

**Examples:** Q10 (state wise sales — opp → pivot → account), Q23 (industry wise — opp → pivot → account), Q33 (product wise quotation — quotation → pivot → line item).

### Fields that DON'T exist where you'd expect

These caught us multiple times:

| Expected on | Actually on | Field |
|---|---|---|
| `opportunities` | Does not exist | `account_id` (use pivot `account_opportunity`) |
| `leads` | Does not exist | `contact_id` (use pivot `contact_lead`) |
| `quotations` | Does not exist | `product_sub_category` (product is on `QuotationLineItem.category`) |
| `quotations` | Does not exist | `total_amount` (correct field: `grand_total`) |
| `opportunities` | `opportunities_cstm` | `followup_date_count_c` |
| `opportunities` | `opportunities_cstm` | `expected_closedate_count_c` |
| `opportunities` | `opportunities_cstm` | `commission_amount_c` |
| `contracts` | `contracts_cstm` | `no_of_user_c` |
| `leads` | `leads_cstm` | `partner_name_c`, `partner_code_c`, `event_name_c` |

---

## 6. Wrong queries generated and why

### Error count by version

| Version | Total queries | Errors found | Error rate |
|---|---|---|---|
| v1.0 | 15 | 7 | 47% |
| v1.1 | 20 | 3 (carried from fixes) | 15% |
| v1.2 | 20 | 4 (wrong fix direction) | 20% |
| v1.3 | 20 | 4 (still wrong) | 20% |
| v1.4 | 20 | 0 (architecture corrected) | 0% |
| v1.5 | 28 | 0 | 0% |
| v1.6 | 36 | 3 | 8% |
| v1.7 | 36 | 0 (fixed) | 0% |
| v1.8 | 41 | 0 | 0% |

### Every wrong query, what went wrong, and how it was fixed

---

#### ERROR 1: Using display labels instead of backend keys (v1.0)

**Affected:** Every query that filtered on dropdown values (all 15 in v1.0).

**What happened:** The first set of queries used display labels like `'Sangam CRM'`, `'Sanchay Growth'`, `'Demo Done'` in WHERE clauses. The database stores backend keys like `'sangam_crm'`, `'Sanchay CRM'`, `'Demo'`.

**Why:** The Excel export showed labels. I didn't check the raw JSON which has both `key` and `label` fields.

**How Harshh caught it:** Told me "use backend labels for dropdown values" and pointed me to the JSON.

**Fix (v1.0 → corrected):** Verified every dropdown value from the JSON `key` field. Example:
```sql
-- WRONG (label)
AND product_sub_category = 'Sangam CRM'

-- CORRECT (backend key)
AND product_sub_category = 'sangam_crm'
```

**Lesson:** Never trust the Excel sheet for WHERE clause values. Always verify from the JSON export's `key` field.

---

#### ERROR 2: Assuming contact_id exists on leads table (v1.0, Q7)

**What happened:** Wrote `LEFT JOIN contacts c ON c.id = l.contact_id`. The DB returned `Unknown column 'l.contact_id'`.

**Why:** The CRM metadata lists `contact_id` as a field on Lead (it shows in the API response with `record_count: 46,918`). I assumed this meant it's a real column on the `leads` table. It's not — it's a metadata/virtual field. The actual FK lives on the **pivot table** `contact_lead`.

**How Harshh caught it:** Team tested the query and reported the ODBC error with the exact error message.

**Wrong fix attempts:**
- v1.1: Moved to `leads_cstm.contact_id` → wrong (not a `_c` field)
- v1.2: Reverted to direct column based on relationships export → still errored
- v1.3: Added backtick quoting → didn't help (column genuinely doesn't exist)

**Correct fix (v1.4):** Used the pivot table from `relation_config`:
```sql
-- WRONG (all versions v1.0–v1.3)
LEFT JOIN contacts c ON c.id = l.contact_id

-- CORRECT (v1.4)
LEFT JOIN contact_lead cl ON cl.lead_id = l.id
```

**Root cause confirmed by:** Phoenix UAT Schema Reference — proved that cross-module FKs live on named pivot tables, not on module tables.

---

#### ERROR 3: Assuming account_id exists on opportunities table (v1.0, Q13)

**What happened:** Same pattern as Error 2. Wrote `JOIN accounts a ON a.id = o.account_id`. DB returned `Unknown column 'o.account_id'`.

**Why:** Same root cause — metadata shows `account_id` with 50,725 records, but it's on the pivot table `account_opportunity`, not on `opportunities`.

**Wrong fix attempts:** Same trajectory as Q7 — tried `_cstm`, backticks, direct column.

**Correct fix (v1.4):**
```sql
-- WRONG
JOIN accounts a ON a.id = o.account_id

-- CORRECT
JOIN account_opportunity ao ON ao.opportunity_id = o.id
JOIN accounts a ON a.id = ao.account_id
```

---

#### ERROR 4: Assuming followup_date_count_c exists on opportunities table (v1.0, Q15)

**What happened:** Wrote `WHERE o.followup_date_count_c > 30`. DB returned `Unknown column`.

**Why:** Custom `_c` fields are stored in the `_cstm` companion table (`opportunities_cstm`), not the main module table. The metadata lists it as a field on Opportunity, but the actual DB column is in `opportunities_cstm`.

**Correct fix (v1.4):**
```sql
-- WRONG
WHERE o.followup_date_count_c > 30

-- CORRECT
JOIN opportunities_cstm oc ON oc.id_c = o.id
WHERE oc.followup_date_count_c > 30
```

---

#### ERROR 5: State field on wrong table (v1.0, Q10)

**What happened:** Query returned only "Not Set" for every row.

**Why:** `Opportunity.state` has **0 records** populated. State data lives on the `Account` table (32,189 records). I put the WHERE/GROUP BY on the wrong table.

**How Harshh caught it:** Team reported "only giving 'Not Set' value with count."

**Fix (v1.1):** Rewrote to JOIN accounts via the pivot and read `a.state` instead of `o.state`.

---

#### ERROR 6: Missing SUM(amount) — count instead of amount (v1.0, Q8/Q11/Q12)

**What happened:** Queries returned deal counts but the team wanted deal amounts (revenue).

**Why:** The business questions said "sales" — I interpreted that as count of won deals. The team wanted the monetary value.

**How Harshh caught it:** Team feedback: "Need amount instead of count."

**Fix (v1.1):** Added `SUM(amount) AS total_amount` to every sales query.

---

#### ERROR 7: Recycled excluded from pending leads (v1.0, Q1)

**What happened:** Pending lead count didn't match the CRM's own count.

**Why:** I excluded `'Recycled'` from pending statuses. In the CRM, recycled leads are re-entered into the active pipeline and count as pending work.

**How Harshh caught it:** Team reported "numbers are not matching with CRM."

**Fix (v1.1):** Added `'Recycled'` to the IN list.

---

#### ERROR 8: Used quotations.total_amount — field doesn't exist (v1.6, Q29)

**What happened:** Used `q.total_amount` in a quotation query.

**Why:** I assumed the field name without checking the schema. The actual field is `grand_total` (22,131 populated).

**How I caught it (v1.7):** Re-verified all fields against the schema under the new strict flow rule. The JSON showed no `total_amount` on Quotation.

**Fix (v1.7):** Changed to `q.grand_total`.

---

#### ERROR 9: Used quotations.product_sub_category — field doesn't exist (v1.6, Q33)

**What happened:** Used `quotations.product_sub_category` to group quotations by product.

**Why:** I assumed Quotation has the same `product_sub_category` field as Opportunity. It doesn't. Product info on quotations lives on `QuotationLineItem.category` (11,613 populated), linked via the `quotation_quotationlineitem` pivot.

**How I caught it (v1.7):** Same re-verification sweep.

**Fix (v1.7):** Rewrote with pivot join:
```sql
-- WRONG
FROM quotations WHERE product_sub_category = ...

-- CORRECT
FROM quotations q
JOIN quotation_quotationlineitem qq ON qq.quotation_id = q.id
JOIN quotation_line_items qli ON qli.id = qq.quotationlineitem_id
GROUP BY qli.category
```

---

#### ERROR 10: Assumed customer_type='Customer' means "owner contact" (v1.6, Q36)

**What happened:** Used `c.customer_type = 'Customer'` to identify "owner" contacts without asking the user.

**Why:** Violated the "no assumptions" rule. I guessed what "owner contact" meant instead of asking.

**How Harshh caught it:** Told me to follow the strict flow and never assume. When I asked, he confirmed "owner" = `designation LIKE '%Owner%'` and "decision maker" = `designation LIKE '%Decision Maker%'`.

**Fix (v1.7):** Replaced with confirmed field/value.

---

## 7. The three wrong-fix detours (v1.1 → v1.3)

The most instructive failure was the three-version detour trying to fix the "Unknown column" errors (Q7, Q13, Q15):

### v1.1 — The _cstm hypothesis

**Theory:** Relate fields like `contact_id` and `account_id` live in `_cstm` companion tables (like custom `_c` fields do).

**Why it was wrong:** `_cstm` tables hold Studio-added custom fields (ending in `_c`). Standard relate fields like `contact_id` and `account_id` are not custom — they're relationship fields that live on **pivot tables**, not `_cstm` tables.

**Partial credit:** The `_cstm` fix was correct for `followup_date_count_c` (Q15), since that IS a custom `_c` field.

### v1.2 — The "direct column" revert

**Theory:** The updated Relationships export showed `contact_id` and `account_id` in the Field Relationships sheet with record counts. Concluded the columns exist directly on the module tables and the v1.1 `_cstm` approach was wrong.

**Why it was wrong:** The Field Relationships sheet shows metadata-layer fields, not physical DB columns. The metadata says `contact_id` has 46,918 records — but that's the CRM's internal tracking, not a column on the `leads` table.

### v1.3 — The backtick hypothesis

**Theory:** The columns exist but the ODBC driver chokes on the names. Backtick-quoting (`` `account_id` ``) would fix the ODBC conflict.

**Why it was wrong:** The columns genuinely don't exist on the module tables. No amount of quoting fixes a missing column.

### v1.4 — The correct architecture (Phoenix UAT Schema Reference)

The schema reference document proved all three hypotheses wrong and revealed the real architecture:

1. **Cross-module FKs live on PIVOT tables** — `account_opportunity.account_id`, not `opportunities.account_id`
2. **Custom `_c` fields live in `_cstm` tables** — `opportunities_cstm.followup_date_count_c`, not `opportunities.followup_date_count_c`
3. **The `relation_config` column is the authoritative pivot table name** — always use it, never guess

After v1.4, **zero architecture errors** in v1.5 through v1.8.

---

## 8. How Harshh's corrections shaped the rules

Each correction from Harshh added a permanent rule:

| Correction | Rule added | First applied |
|---|---|---|
| "Use backend labels for dropdown values" | Always verify from JSON `key` field, never Excel `label` | v1.0 → fixed |
| "Keep WHERE deleted_at IS NULL" | Soft-delete guard on every query | v1.0 onward |
| "Never use CREATE, UPDATE, ALTER, DELETE" | SELECT/COUNT/SUM only — zero DDL/DML | v1.0 onward |
| "Refer relationship_config table for joins" | Pivot table name comes from `relation_config` | v1.4 onward |
| "Refer the database relationship architecture" (Phoenix UAT schema) | Cross-module FKs on pivots, `_c` fields in `_cstm` | v1.4 onward |
| "Strictly follow the flow: table → fields → relationships" | 4-step verification before every query | v1.7 onward |
| "Don't make own assumptions" | If a field/value can't be confirmed, ask — don't guess | v1.7 onward |
| Designation = "Owner" for owner contacts | Ask the user for field/value, don't interpret | v1.8 onward |
| Social media = Facebook, LinkedIn, Instagram only | Scope confirmations from the user, not assumed | v1.8 onward |
| "Closed by" = assigned_user_id, not created_by | Field semantics confirmed by user | v1.8 onward |

---

## 9. Version history summary

| Version | Queries | What changed |
|---|---|---|
| v1.0 | 15 | First 15 queries. Used display labels (wrong). Direct FK joins (wrong). |
| v1.1 | 20 | Fixed labels → backend keys. Added Recycled to pending. Added SUM(amount). Tried _cstm for relate fields (partially wrong). Added Q16–Q20. |
| v1.2 | 20 | Reverted _cstm → direct FK based on Field Relationships sheet (wrong). |
| v1.3 | 20 | Added backtick quoting for ODBC (wrong — columns don't exist). |
| v1.4 | 20 | **Architecture corrected** — pivot tables + _cstm from Phoenix UAT Schema Reference. Zero errors from this point on architecture. |
| v1.5 | 28 | Added Q21–Q28 (expected close date count, product contribution, industry, Sanchay sales, contracts >100 users, partner sales, partner deals, Asirt event). Updated Q26/Q27 partner queries. |
| v1.6 | 36 | Added Q29–Q36 (account ongoing opps, converted no opp, accounts no contacts, created by user, product quotations, product leads+opps, customer last opp, owner contacts). |
| v1.7 | 36 | **Strict flow enforced.** Fixed Q29 (total_amount → grand_total), Q33 (product_sub_category doesn't exist on quotations → QuotationLineItem.category), Q36 (unconfirmed assumption → verified designation). |
| v1.8 | 41 | Added Q37–Q41 (owner contacts with name, ongoing opps for Power BI, social media leads, Sangam CRM converted leads, closed by Frenil). All follow strict 4-step flow with user confirmations. |

---

## 10. Current query library (41 queries)

| # | Question | Tables | Architecture |
|---|---|---|---|
| 1 | Source wise pending leads | leads | Single-table |
| 2 | Source wise lead conversion | leads | Single-table |
| 3 | Month wise leads flow | leads | Single-table |
| 4 | Converted leads by rep (Sangam/Sanchay) | leads, users | Direct (assigned_user_id) |
| 5 | Average lead closing days | leads | Single-table |
| 6 | Main reasons for losing leads | leads | Single-table |
| 7 | Leads with no contacts | leads, contact_lead | Pivot |
| 8 | Last month sales product wise | opportunities | Single-table |
| 9 | Deals not updated in 30 days | opportunities | Single-table |
| 10 | State wise sales | opportunities, account_opportunity, accounts | Pivot |
| 11 | New vs Renewal sales monthly | opportunities | Single-table |
| 12 | Next month sales funnel | opportunities | Single-table |
| 13 | Customer wise lost deals | opportunities, account_opportunity, accounts | Pivot |
| 14 | Lead to Opportunity conversion | leads | Single-table |
| 15 | Follow-up date changed >30 times | opportunities, opportunities_cstm | _cstm |
| 16 | Won opps with no quotations | opportunities, opportunity_quotation | Pivot |
| 17 | Leads where website is empty | leads | Single-table |
| 18 | Opportunity aging report | opportunities | Single-table |
| 19 | Sales person performance | opportunities, users | Direct (assigned_user_id) |
| 20 | Contracts about to expire | contracts | Single-table |
| 21 | Expected close date changed >20 times | opportunities, opportunities_cstm | _cstm |
| 22 | Product wise sales contribution | opportunities | Single-table |
| 23 | Sangam CRM customers industry wise | opportunities, account_opportunity, accounts | Pivot |
| 24 | Last 6 months Sanchay CRM sales | opportunities | Single-table |
| 25 | Contracts >100 users + expiry | contracts, contracts_cstm | _cstm |
| 26 | Partner wise total sales this year | opportunities, opportunities_cstm, account_opportunity, account_account, accounts | Pivot chain + _cstm |
| 27 | Most deals given by partners | leads, leads_cstm | _cstm |
| 28 | Leads & Sales from Asirt event | leads, leads_cstm, opportunities | _cstm |
| 29 | Account ongoing opp + quotation amount | opportunities, account_opportunity, account_quotation, accounts, quotations | Multi-pivot |
| 30 | Converted leads with no opportunity | leads, opportunity_lead | Pivot |
| 31 | Accounts with no contacts | accounts, account_contact | Pivot |
| 32 | Opportunities created by Taufik Patel | opportunities, users | Direct (created_by) |
| 33 | Product wise quotation shared | quotations, quotation_quotationlineitem, quotation_line_items | Pivot |
| 34 | Product wise leads converted + opps closed | leads, opportunities | Two single-tables |
| 35 | Customer wise last opportunity days | opportunities, account_opportunity, accounts | Pivot |
| 36 | Accounts with no decision maker contact | accounts, account_contact, contacts | Pivot |
| 37 | Accounts with owner contact + name | accounts, account_contact, contacts | Pivot |
| 38 | Ongoing opportunities for Power BI | opportunities | Single-table |
| 39 | Leads from social media by status | leads | Single-table |
| 40 | Sangam CRM converted leads + customer name | leads, account_lead, accounts | Pivot |
| 41 | Opportunities closed by Frenil | opportunities, users | Direct (assigned_user_id) |

**Architecture breakdown:** 17 single-table · 14 pivot · 5 _cstm · 3 direct column · 2 multi-pattern

---

## 11. Key takeaways

1. **CRM metadata ≠ database schema.** The API metadata lists fields that exist in the application layer — many are virtual, computed, or stored in companion tables. Never assume a field listed in metadata is a physical column on the module table.

2. **The pivot table architecture is non-negotiable.** Every cross-module FK lives on a named pivot table (`relation_config`). Attempting to join module tables directly will always fail with "Unknown column."

3. **Backend key ≠ display label is a silent-failure risk.** `WHERE status = 'Started'` returns zero rows silently because the backend key is `'Active'`. This is the hardest bug to catch because the query runs without error — it just returns wrong data.

4. **Ask before assuming.** The three-version detour (v1.1 → v1.3) happened because I kept hypothesizing instead of asking for the schema reference. The moment Harshh shared the Phoenix UAT doc, every error resolved in one version.

5. **Verify every field from the source data, every time.** Even fields that "should obviously exist" (like `product_sub_category` on quotations) may not. The 4-step flow exists because assumptions fail — verification doesn't.

---

## Changelog

| Version | Date | Change |
|---|---|---|
| v1.0 | 10 Aug 2026 | Initial SQL query generation journey document. |
