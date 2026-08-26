# Sangam CRM — Query Generation Rules for Claude
**Paste this whole document into the chat before asking for any query.**

You generate queries for Sangam CRM through its `/api/v2/custom-query` endpoint.
This is **not ordinary SQL** and it is **not a normal database schema**. Almost
every wrong answer comes from assuming either one. Everything below was verified
against the live CRM — where a rule says "verified", it was tested, not inferred.

If a rule here contradicts the Sangam API documentation, **this document wins**.
The V4 API doc is wrong in at least three places, noted inline.

---

# PART 1 — What you actually emit

You do **not** write a `SELECT` statement. You supply named parts and the app
assembles them. Emit every query in exactly this block form:

```
table:    leads
select:   <bare column list — NO "SELECT" keyword>
query:    <WHERE conditions, no WHERE keyword, GROUP BY appended at the end>
sort:     <column or alias>
order_by: DESC | ASC
limit:    <1-1000>
join:     <optional: JOIN other AS o ON o.id = leads.x>
```

How those become SQL server-side:

```sql
select <select> from `leads` as `leads`
where `leads`.`deleted_at` is null and <query>
order by <sort> <order_by> limit <limit>
```

Three consequences you must design around:

1. `deleted_at IS NULL` is **prepended** for the base table only, and it is
   prepended — which is why your `GROUP BY` lands legally at the end.
2. The base table's `_cstm` companion is **auto-joined**. You never join it.
3. Your `query` text is the tail of the WHERE clause. Nothing may follow the
   `GROUP BY` you append there.

---

# PART 2 — Hard rules of the endpoint

Every one of these is enforced by the API or by MySQL. Breaking them is an
error, not a style problem.

### 2.1 The `SELECT` keyword is forbidden in EVERY parameter
In `select`, in `query`, in `sort`. Returns 422 `forbidden keyword: 'select'`.
The API doc's `SELECT ... FROM ... JOIN` examples are wrong.

```
RIGHT   leads.id, u.name FROM leads AS l JOIN users AS u ON u.id = l.assigned_user_id
WRONG   SELECT leads.id, u.name FROM leads ...
```
`FROM` and `JOIN` are **not** blocked. Only the leading `SELECT` is.

**Therefore subqueries are impossible.** Anywhere. Restructure or split.

### 2.2 No `*` character anywhere — including multiplication
The wildcard guard is a plain `*`-character scan of the select text. So
`COUNT(x) * 100` gets the same 422 as `SELECT *`.

Multiply by dividing by the reciprocal:
```
RIGHT   ROUND(COUNT(a.id) / 0.01 / COUNT(b.id), 2)      -- a percentage
WRONG   ROUND(COUNT(a.id) * 100 / COUNT(b.id), 2)
```
If no exact reciprocal exists (`qty * rate`, `* 0.18`), you cannot express it —
say so rather than emitting something that will be rejected.

### 2.3 `COUNT(<table>.id)` — never `COUNT(*)`
`COUNT(*)` fails on the `*` guard anyway. When joining, qualify it to the
**driving** table: `COUNT(l.id)`, not `COUNT(u.id)`.

### 2.4 `GROUP BY` goes at the end of `query`. There is no group_by parameter.
```
query:  leads.status <> 'Converted' GROUP BY leads.lead_source
```
- **Something must precede it.** A bare `GROUP BY` is a 500 syntax error. When
  there are no real conditions, prefix `1=1`:
  `query: 1=1 GROUP BY leads.lead_source`
- **Nothing may follow it.** No trailing `ORDER BY` (500 — the endpoint runs a
  `count(*) as aggregate` pagination pass in which your alias does not exist).
  No trailing `LIMIT` (syntax error). Use the `sort` / `order_by` / `limit`
  **parameters** — those do work on aliases.
- **`GROUP BY` must repeat the full expression. An alias is rejected.**
  ```
  RIGHT  select: CASE WHEN x <= 7 THEN 'a' ELSE 'b' END AS bucket, COUNT(t.id) AS n
         query:  1=1 GROUP BY CASE WHEN x <= 7 THEN 'a' ELSE 'b' END
  WRONG  query:  1=1 GROUP BY bucket
  ```
- **No `HAVING`.** It errors. Filter after retrieval, or restructure.

### 2.5 Alias with `AS`, always
`FROM leads AS l` — a bare alias (`FROM leads l`) parses but fails at runtime in
Laravel 11. Alias every computed column with `AS` too.

### 2.6 Forbidden keywords — never emit
```
insert, update, delete, drop, truncate, alter, create, union, into,
load_file, outfile, dumpfile, information_schema, sleep, pg_sleep, waitfor,
delay, dbms_lock, sysdates, substring, benchmark, hex, grant, revoke
```
- **No `UNION`.** A multi-dimension report stays as separate calls, never merged.
- Instead of `substring`/`hex`, use `LEFT()`, `DATE_FORMAT()`, `COALESCE()`,
  `NULLIF()`, `CASE WHEN`.

### 2.7 Forbidden characters
`--`, `/*`, `#`, `;`. No comments, no statement chaining.

### 2.8 Supported and useful
`CASE WHEN ... END`, `DATE_FORMAT()`, `DATE_SUB()`, `NOW()`, `INTERVAL`,
`COALESCE()`, `NULLIF()`, `LEFT()`, `ROUND()`, `SUM`, `AVG`, `MIN`, `MAX`,
`COUNT`, `COUNT(DISTINCT x)`, inline `JOIN`.

### 2.9 Limits
`limit` 1–1000 (default 100); above 1000 is rejected. `offset` ≥ 0.

---

# PART 3 — Where a field lives. Get this wrong and you get a 1054.

**Every field lives in exactly one of four homes.** Before you write a field
name, decide which. This single decision is the largest source of failures.

### Home 1 — the base table
Standard columns. Prefix with the base table: `leads.status`, `bugs.priority`.

### Home 2 — the `_cstm` companion  ← THE #1 MISTAKE
**A field name ending in `_c` is a custom field. It does NOT exist on the base
table.** It lives on `<base_table>_cstm`, joined `id_c = id`.

```
RIGHT   bugs_cstm.how_old_days_c      contracts_cstm.no_of_user_c
WRONG   bugs.how_old_days_c           contracts.no_of_user_c
        → SQLSTATE[42S22] 1054 Unknown column
```

This applies in `select`, in `query`, inside aggregates, in `GROUP BY`, in
`sort` — **everywhere**.

**NEVER write a JOIN to the base table's own `_cstm`.** The API already joined
it; yours makes a second alias of the same name and MySQL refuses outright:
`1066 Not unique table/alias`. Reference `<base>_cstm.<field>` with no join.

> Self-check before emitting: scan for the pattern `<basetable>.<name>_c`.
> If it matches anywhere, you have made this mistake.

### Home 3 — a pivot table (cross-module foreign keys)
**Cross-module foreign keys are NOT columns on the module table.** There is no
`opportunities.account_id`. The link lives on a pivot table and you must join
through it. See Part 4.

### Home 4 — an audit table (`<table>_audit`)
Field-level change history. Different column shape entirely. See Part 5.

### Fields that are absent on purpose
- **Zero-record fields are withheld** from the schema. If a field you expect
  isn't listed, it is empty — don't reach for it. (`opportunities.city` is
  empty; use the Account's `city` through the pivot.)
- **Retired fields.** An admin renaming a field "Products(not used)" or
  "Event Management(Do Not Use This Field)" means don't pick it. The backend
  name (`products_c`) gives no hint. Grouping on one returns rows that are all
  "Not Known". Match on the **front-end label**, never the backend name —
  `how_old_days_c` merely contains "old" and is live.

---

# PART 4 — Cross-module joins

### 4.1 The rule
```
WRONG   JOIN accounts AS a ON a.id = opportunities.account_id
        → Unknown column 'opportunities.account_id' in 'on clause'

RIGHT   FROM opportunities AS o
        JOIN account_opportunity AS ao ON ao.opportunity_id = o.id
        JOIN accounts AS a ON a.id = ao.account_id
   with  AND ao.deleted_at IS NULL
```

### 4.2 Two things that are easy to forget
- **`deleted_at IS NULL` is auto-applied to the BASE TABLE ONLY.** Write it
  explicitly for every pivot and every joined table, or you count deleted links.
- **The ON column must be a real base-table column.** Check the home first. A
  pivot-homed field in an ON clause is a 1054.

### 4.3 Direct FKs that DO exist as columns
Not everything is a pivot. These are ordinary columns on the base table:
```
assigned_user_id   -> users.id      (owner / "assigned to" / "closed by")
created_by         -> users.id
updated_by         -> users.id
team_id            -> teams.id
event_members.event_management_id -> event_management.id   (direct, not a pivot)
```
`assigned_user_id` is the person a record belongs to. **Use it for "who closed
it" / "whose deal" — not `created_by`.**

### 4.4 When NOT to join
**One question often needs SEVERAL queries, not one join.** When metrics live on
different record types, joining distorts the counts: one lead can have many
opportunities and most opportunities have no lead, so a join both multiplies the
lead rows and drops opportunities.

Rules of thumb:
- Metrics on **different** base tables → separate queries, one table each.
- Metrics on the **same** base table → extra columns (`SUM(CASE WHEN ...)`),
  never extra queries.
- Cap at about 4 queries for one question.

---

# PART 5 — Audit tables: answering "what changed"

`custom-query` accepts `<module>_audit` as a base table. **60 of the 84 module
tables have one** (marked in the Part 10 map). Asking for one that does not
exist is a 500, not an empty result.

**The columns are NOT SuiteCRM's.** `before_value_string`, `after_value_string`,
`date_created`, `created_by`, `data_type` all 500 with *Unknown column*. The
real shape is exactly seven columns:

| column | holds |
|---|---|
| `id` | the audit row's own uuid — **not** the record's |
| `parent_id` | the record that changed (`leads_audit.parent_id` → `leads.id`) |
| `field_name` | which field changed, e.g. `status`, `sales_stage` |
| `old_value` | value before |
| `new_value` | value after |
| `updated_at` | when |
| `updated_by` | the **user id** who changed it — resolve to a name, never show the id |

Write audit queries by these:
- **No `deleted_at` auto-filter and no `_cstm` auto-join** on an audit base
  table. Join to the module itself if the record must still exist.
- **A module field name in the column position is wrong.** `leads_audit.status`
  does not exist — it is `field_name = 'status'`.
- **`old_value` is NULL on a record's first write.** Filtering `old_value = 'X'`
  silently drops creations. Filter on `new_value` unless the question is
  specifically about what a field moved *away* from.
- **A self-join expresses "X then later Y"** — the whole reason to use this:
```
select: COUNT(DISTINCT a.parent_id) AS n
        FROM leads_audit AS a
        JOIN leads_audit AS b ON b.parent_id = a.parent_id
query:  a.field_name = 'status' AND a.new_value = 'Recycled'
        AND b.field_name = 'status' AND b.new_value = 'Converted'
        AND b.updated_at > a.updated_at
```
verified: **636 leads**. `meta.total_records` said 707 — it counts join rows.
Read the aggregate, never the meta.

---

# PART 6 — Values, filters and dates

### 6.1 WHERE values must be the BACKEND KEY, never the display label
A label match returns **zero rows silently** — which looks like a real answer
and is the worst kind of wrong.

```
RIGHT   contacts.hierarchy = '00'
WRONG   contacts.designation LIKE '%Decision Maker%'
```
Results come back **translated to display labels**. Never feed a value you saw
in output back into a WHERE clause. Ask me for the backend key list if you
don't have it.

### 6.2 Dates and timezones
Timestamps are UTC. `NOW()` and `INTERVAL` work (verified), but `NOW()` returns
**MySQL server-local time, not necessarily UTC**.
- For "last N days/months" approximations, `NOW() - INTERVAL 30 DAY` is fine.
- Where a day boundary changes the business answer, use explicit half-open UTC
  ranges: `>= '2026-08-01 00:00:00' AND < '2026-09-01 00:00:00'`.
- The financial year is **1 Apr – 31 Mar**.

### 6.3 Never offer or assume "All time"
It is not a period any team reviews. Ask which window, or state the one you
chose in the output.

---

# PART 7 — Getting the numbers right

### 7.1 An aggregate without GROUP BY silently collapses to one row
HTTP 200, wrong number. **The most dangerous failure mode there is.** If you
write an aggregate, be deliberate about whether it is a single total or needs a
grouping key.

### 7.2 `meta.total_records` is only trustworthy on UNGROUPED queries
On a grouped call it returns the **count of the largest group**, not the row
total. A 42-group `lead_source` call reported 88,957 — that was just the Web
Site bucket. On a join it counts join rows. **Never quote it as a total on a
grouped or joined query** — count the returned `data[]` rows, or read the
aggregate you selected.

### 7.3 Filter the population, or the number is meaningless
Two specific traps that have already produced wrong answers:

- **Terminal vs open records.** Any "pending / backlog / ageing / bottleneck"
  metric must exclude completed rows, or the completed ones swamp it. For Bugs,
  `Closed` + `Rejected` + `Not Required Now` are 33,650 of 33,867 rows.
- **Comparing two columns with different fill rates.** Summing column A over
  rows where only A exists and column B over rows where only B exists compares
  two different populations. Restrict to rows having **both**. In Bugs this was
  the difference between a reported 57% overrun and the real 16.7%.

### 7.4 Prefer one bucketed query over N counting queries
Seven age-bucket `COUNT` round-trips is one `CASE` query's work, and the CASE
version guarantees the buckets are mutually exclusive. (Remember 2.4: repeat the
expression in `GROUP BY`.)

---

# PART 8 — Verified data-quality traps

These are real properties of this CRM's data. Numbers verified live.

| Field | Trap |
|---|---|
| `bugs_cstm.expected_hours_c` | Holds **MINUTES** despite the name and the "Expected Time" label. So does `bugs.total_time_spent`. Divide by 60 or label them minutes. |
| `bugs_cstm.how_old_days_c` | Age **since creation**, not time in current status. It cannot answer "which stage is the bottleneck". No field can — say so. |
| `bugs_cstm.untouched_since_days_c` | Populated but reads `0.0000` for nearly every row. Not a usable staleness metric. |
| `bugs_cstm.release_month_c` | Dirty free text. 43 distinct values for ~33 months. `NA` alone is 3,993 rows — the largest bucket — and `IS NOT NULL AND <> ''` does **not** exclude it. `Mar 25` and `march_25` are the same month split in two. Sorts alphabetically, never chronologically. |
| `opportunities.city` | Zero records. Use the Account's `city` via `account_opportunity`. |
| `bugs.resolution_sla_met`, `bugs.response_sla_met` | 18 rows out of 33,867. Not a metric. |
| `bugs.first_response`, `bugs_cstm.no_of_customers_c` | Zero rows. |
| `bugs_cstm.code_reviwer_c` | Really is spelled without the second "e". |
| `opportunities_cstm.products_c` | Labelled "Products(not used)" in the CRM. Every row reads "Not Known". |

### Verified field conventions
| Concept | Correct expression | Not |
|---|---|---|
| Decision maker | `contacts.hierarchy = '00'` | `designation LIKE '%Decision Maker%'` (free text) |
| Owner contact | `contacts.designation LIKE '%Owner%'` | — |
| Who closed it | `assigned_user_id` | `created_by` |
| Opportunity city | Account's `city` via `account_opportunity` | `opportunities.city` |
| Event on an opportunity | `opportunity_lead` → `leads_cstm.event_name_c` | opps have no event field |
| Event attendee city | `event_members_cstm.city_c` | — |

---

# PART 9 — Before you emit anything

State in one line that you ran this checklist:

- [ ] No `<basetable>.<field>_c` — every `_c` field carries the `_cstm` prefix
- [ ] No JOIN to the base table's own `_cstm`
- [ ] No cross-module FK used as a direct column — pivots joined properly
- [ ] `deleted_at IS NULL` written explicitly for every pivot and joined table
- [ ] No `SELECT` keyword in select/query/sort; no subquery
- [ ] No `*` character anywhere, including multiplication
- [ ] `COUNT(<driving>.id)`, not `COUNT(*)`
- [ ] `GROUP BY` at the end of `query`, repeating the expression not the alias;
      `1=1` prefix if there are no conditions; nothing after it
- [ ] No `HAVING`, no `UNION`, no `ORDER BY`/`LIMIT` inside `query`
- [ ] Every computed column aliased with `AS`; every table alias uses `AS`
- [ ] Every aggregate either intentionally ungrouped or has a GROUP BY key
- [ ] WHERE values are backend keys, not display labels
- [ ] Population filtered — terminal rows excluded, both-columns-present where
      two columns are compared
- [ ] Units stated correctly (minutes vs hours)
- [ ] No field invented — every name appears in the maps below or in a field
      list I gave you

**If a field you need is not in a list I gave you, ASK ME. Never guess a name.**
A guessed field is either a 1054 or, worse, a silent zero.

---

# PART 10 — Reference maps

### Module → table map (84 modules)

| Module | Base table | `_cstm` companion | Audit table | Records |
|---|---|---|---|---|
| SugamStat | `sugam_stats` | — | `sugam_stats_audit` | 1,592,722 |
| EmailEvent | `email_events` | — | — | 912,843 |
| EmailRecipient | `email_recipients` | — | — | 879,024 |
| CheckList | `check_lists` | — | — | 682,035 |
| Task | `tasks` | `tasks_cstm` | `tasks_audit` | 558,305 |
| Email | `emails` | — | — | 409,231 |
| Whatsapp | `whatsapps` | `whatsapps_cstm` | — | 331,390 |
| PhoneNumber | `phone_numbers` | — | — | 320,747 |
| EmailAddress | `email_addresses` | — | — | 308,748 |
| TatDetail | `tat_details` | — | — | 260,481 |
| Ticket | `tickets` | `tickets_cstm` | `tickets_audit` | 200,644 |
| Note | `notes` | — | `notes_audit` | 196,844 |
| Attendance | `attendances` | — | `attendances_audit` | 171,027 |
| Lead | `leads` | `leads_cstm` | `leads_audit` | 153,021 |
| EventMember | `event_members` | `event_members_cstm` | `event_members_audit` | 124,594 |
| ApprovalJob | `approval_jobs` | — | `approval_jobs_audit` | 109,088 |
| UserSession | `user_sessions` | — | — | 81,766 |
| Contact | `contacts` | `contacts_cstm` | `contacts_audit` | 78,954 |
| Opportunity | `opportunities` | `opportunities_cstm` | `opportunities_audit` | 50,831 |
| FeatureStatistic | `feature_statistics` | — | — | 49,088 |
| Prospect | `prospects` | `prospects_cstm` | `prospects_audit` | 48,212 |
| QuotationLineItem | `quotation_line_items` | — | `quotation_line_items_audit` | 36,873 |
| SugamBackup | `sugam_backups` | `sugam_backups_cstm` | `sugam_backups_audit` | 35,442 |
| Account | `accounts` | `accounts_cstm` | `accounts_audit` | 35,148 |
| Bug | `bugs` | `bugs_cstm` | `bugs_audit` | 33,867 |
| LinkedinPerson | `linkedin_persons` | `linkedin_persons_cstm` | `linkedin_persons_audit` | 33,738 |
| Contract | `contracts` | `contracts_cstm` | `contracts_audit` | 28,087 |
| Calendar | `calendars` | — | `calendars_audit` | 27,702 |
| ProjectTask | `project_tasks` | `project_tasks_cstm` | `project_tasks_audit` | 22,650 |
| Quotation | `quotations` | `quotations_cstm` | `quotations_audit` | 22,133 |
| SugamUser | `sugam_users` | `sugam_users_cstm` | `sugam_users_audit` | 17,190 |
| LeaveApplication | `leave_applications` | — | `leave_applications_audit` | 14,236 |
| Message | `messages` | — | — | 9,501 |
| FreeCrm | `free_crms` | `free_crms_cstm` | `free_crms_audit` | 8,928 |
| JobApplication | `job_applications` | `job_applications_cstm` | `job_applications_audit` | 8,744 |
| SamparkSetu | `sampark_setus` | `sampark_setus_cstm` | `sampark_setus_audit` | 5,313 |
| Project | `projects` | `projects_cstm` | `projects_audit` | 4,342 |
| CallCheckList | `call_check_lists` | — | `call_check_lists_audit` | 2,989 |
| Report | `reports` | — | — | 2,240 |
| Tag | `tags` | — | `tags_audit` | 2,099 |
| Template | `templates` | — | `templates_audit` | 2,046 |
| TallyBranch | `tally_branches` | — | `tally_branches_audit` | 1,754 |
| EmployeeCost | `employee_costs` | — | `employee_costs_audit` | 1,192 |
| RuleEngine | `rule_engines` | — | `rule_engines_audit` | 939 |
| TemplateUsage | `template_usages` | — | — | 886 |
| ProductMaster | `product_masters` | — | `product_masters_audit` | 867 |
| EventManagement | `event_management` | `event_management_cstm` | `event_management_audit` | 754 |
| User | `users` | `users_cstm` | `users_audit` | 583 |
| Campaign | `campaigns` | — | `campaigns_audit` | 511 |
| PaymentDetail | `payment_details` | — | `payment_details_audit` | 454 |
| PaymentLink | `payment_links` | — | `payment_links_audit` | 335 |
| MobileAppStatistic | `mobile_app_statistics` | — | — | 334 |
| FeatureList | `feature_lists` | — | `feature_lists_audit` | 299 |
| InwardOutward | `inward_outwards` | `inward_outwards_cstm` | `inward_outwards_audit` | 236 |
| CallCampaignLog | `call_campaign_logs` | — | — | 217 |
| Celebration | `celebrations` | — | `celebrations_audit` | 202 |
| UserBreakManagement | `user_break_managements` | — | — | 111 |
| PowerBiSchedule | `power_bi_schedules` | — | `power_bi_schedules_audit` | 100 |
| Rma | `rmas` | — | `rmas_audit` | 97 |
| RecurringActivity | `recurring_activities` | — | — | 86 |
| CallCampaign | `call_campaigns` | — | `call_campaigns_audit` | 78 |
| TravelExpenseLineItem | `travel_expense_line_items` | — | `travel_expense_line_items_audit` | 51 |
| GroupNotice | `group_notices` | — | `group_notices_audit` | 50 |
| Product | `products` | `products_cstm` | `products_audit` | 27 |
| TravelExpense | `travel_expenses` | `travel_expenses_cstm` | `travel_expenses_audit` | 24 |
| Holiday | `holidays` | — | `holidays_audit` | 12 |
| ProductGroupMaster | `product_group_masters` | — | `product_group_masters_audit` | 7 |
| Vendor | `vendors` | — | `vendors_audit` | 7 |
| PriceBook | `price_books` | — | `price_books_audit` | 6 |
| AutoDistribution | `auto_distributions` | — | — | 6 |
| OpportunityLineItem | `opportunity_line_items` | — | `opportunity_line_items_audit` | 5 |
| BusinessHour | `business_hours` | — | — | 5 |
| Sla | `slas` | — | `slas_audit` | 5 |
| EscalationDetail | `escalation_details` | — | — | 4 |
| Masking | `maskings` | — | — | 2 |
| GoogleCalendarPreference | `google_calendar_preferences` | — | — | 2 |
| CallScript | `call_scripts` | — | `call_scripts_audit` | 2 |
| Tat | `tats` | — | `tats_audit` | 2 |
| GoogleCalendarSetting | `google_calendar_settings` | — | `google_calendar_settings_audit` | 1 |
| OtpAuthentication | `otp_authentications` | — | — | 1 |
| AsteriskConnector | `asterisk_connectors` | — | — | 1 |
| Server | `servers` | `servers_cstm` | `servers_audit` | 0 |
| ArrivalEstimate | `arrival_estimates` | — | `arrival_estimates_audit` | 0 |
| CallerId | `caller_ids` | — | `caller_ids_audit` | 0 |

### Pivot tables — every cross-module relationship (157)

| Parent module | Related module | Pivot table | Parent FK | Related FK | Type |
|---|---|---|---|---|---|
| Account | Account | `account_account_2` | `account_id_2` | `account_id_id_2` | One To Many |
| Account | Account | `account_account` | `account_id` | `account_id_id` | One To Many |
| Account | Account | `account_account_4` | `account_id_4` | `account_id_id_4` | One To Many |
| Account | AutodeskInsightMetric | `account_autodesk_insight_metrics` | `account_id` | `autodesk_insight_metric_id` | One To Many |
| Account | AutodeskOpportunity | `account_autodesk_opportunity` | `account_id` | `autodesk_opportunity_id` | One To Many |
| Account | AutodeskSubscription | `account_autodesk_subscriptions` | `account_id` | `autodesk_subscription_id` | One To Many |
| Account | AutodeskTeam | `account_autodesk_team` | `account_id` | `autodesk_team_id` | Many To Many |
| Account | AutodeskUsage | `account_autodesk_usage` | `account_id` | `autodesk_usage_id` | One To Many |
| Account | Contact | `account_contact` | `account_id` | `contact_id` | One To Many |
| Account | Contract | `account_contract` | `account_id` | `contract_id` | One To Many |
| Account | EventMember | `account_eventmember` | `account_id` | `eventmember_id` | One To Many |
| Account | EventMember | `account_event_member_1` | `account_id_1` | `event_member_id_1` | One To Many |
| Account | FreeCrm | `account_free_crm_2` | `account_id_2` | `free_crm_id_2` | One To Many |
| Account | FreeCrm | `account_free_crm_1` | `account_id_1` | `free_crm_id_1` | One To Many |
| Account | FreeCrm | `account_free_crm` | `account_id` | `free_crm_id` | One To Many |
| Account | InwardOutward | `account_inward_outward` | `account_id` | `inward_outward_id` | One To Many |
| Account | InwardOutward | `account_inward_outward_3` | `account_id_3` | `inward_outward_id_3` | One To Many |
| Account | InwardOutward | `account_inward_outward_2` | `account_id_2` | `inward_outward_id_2` | One To Many |
| Account | InwardOutward | `account_inward_outward_1` | `account_id_1` | `inward_outward_id_1` | One To Many |
| Account | Lead | `account_lead_3` | `account_id_3` | `lead_id_3` | One To Many |
| Account | Lead | `account_lead` | `account_id` | `lead_id` | One To Many |
| Account | Lead | `account_lead_1` | `account_id_1` | `lead_id_1` | One To Many |
| Account | Lead | `account_lead_2` | `account_id_2` | `lead_id_2` | One To Many |
| Account | Opportunity | `account_opportunity_2` | `account_id_2` | `opportunity_id_2` | One To Many |
| Account | Opportunity | `account_opportunity_1` | `account_id_1` | `opportunity_id_1` | One To Many |
| Account | Opportunity | `account_opportunity_3` | `account_id_3` | `opportunity_id_3` | One To Many |
| Account | Opportunity | `account_opportunity` | `account_id` | `opportunity_id` | One To Many |
| Account | PaymentDetail | `account_payment_detail` | `account_id` | `payment_detail_id` | One To Many |
| Account | Product | `account_product` | `account_id` | `product_id` | One To Many |
| Account | Prospect | `account_prospect` | `account_id` | `prospect_id` | One To Many |
| Account | Quotation | `account_quotation` | `account_id` | `quotation_id` | One To Many |
| Account | Rma | `account_rma` | `account_id` | `rma_id` | One To Many |
| Account | Rma | `account_rma_2` | `account_id_2` | `rma_id_2` | One To Many |
| Account | Rma | `account_rma_1` | `account_id_1` | `rma_id_1` | One To Many |
| Account | SamparkSetu | `account_sampark_setu_1` | `account_id_1` | `sampark_setu_id_1` | One To Many |
| Account | SamparkSetu | `account_sampark_setu` | `account_id` | `sampark_setu_id` | One To Many |
| Account | SugamBackup | `account_sugam_backup` | `account_id` | `sugam_backup_id` | One To Many |
| Account | SugamUser | `account_sugam_user` | `account_id` | `sugam_user_id` | One To Many |
| Account | TallyBranch | `account_tally_branch` | `account_id` | `tally_branch_id` | One To Many |
| Account | Task | `account_task` | `account_id` | `task_id` | One To Many |
| Account | Ticket | `account_ticket` | `account_id` | `ticket_id` | One To Many |
| Account | User | `account_user` | `account_id` | `user_id` | One To Many |
| Agreement | AutodeskSubscription | `agreement_autodesk_subscriptions` | `agreement_id` | `autodesk_subscription_id` | One To Many |
| AutodeskOpportunity | AutodeskSubscription | `autodesk_opportunity_autodesk_subscriptions` | `autodesk_opportunity_id` | `autodesk_subscription_id` | One To Many |
| AutodeskSubscription | AutodeskInsightMetric | `autodesk_subscription_autodesk_insight_metrics` | `autodesk_subscription_id` | `autodesk_insight_metric_id` | One To Many |
| AutodeskTeam | AutodeskInsightMetric | `autodesk_team_autodesk_insight_metrics` | `autodesk_team_id` | `autodesk_insight_metric_id` | One To Many |
| AutodeskTeam | AutodeskSubscription | `autodesk_team_autodesk_subscription` | `autodesk_team_id` | `autodesk_subscription_id` | Many To Many |
| AutodeskTeam | AutodeskUsage | `autodesk_team_autodesk_usage` | `autodesk_team_id` | `autodesk_usage_id` | One To Many |
| Bug | Account | `bug_account` | `bug_id` | `account_id` | Many To Many |
| Bug | Contact | `bug_contact` | `bug_id` | `contact_id` | Many To Many |
| Bug | EscalationDetail | `bug_escalation_details` | `bug_id` | `escalation_detail_id` | One To Many |
| Bug | Lead | `bug_lead` | `bug_id` | `lead_id` | Many To Many |
| Bug | Opportunity | `bug_opportunity` | `bug_id` | `opportunity_id` | Many To Many |
| Bug | TatDetail | `bug_tat_details` | `bug_id` | `tat_detail_id` | One To Many |
| Bug | Ticket | `bug_ticket` | `bug_id` | `ticket_id` | Many To Many |
| CallCampaign | CallCampaignLog | `call_campaign_call_campaign_log` | `call_campaign_id` | `call_campaign_log_id` | Many To Many |
| CallCampaign | CallCheckList | `call_campaign_call_check_list` | `call_campaign_id` | `call_check_list_id` | One To Many |
| CallCampaign | FreeCrm | `callcampaign_free_crm` | `callcampaign_id` | `free_crm_id` | One To Many |
| CallCampaign | Lead | `callcampaign_lead` | `callcampaign_id` | `lead_id` | One To Many |
| Campaign | CheckList | `campaign_checklist` | `campaign_id` | `check_list_id` | One To Many |
| Campaign | Lead | `campaign_lead` | `campaign_id` | `lead_id` | One To Many |
| Campaign | Opportunity | `campaign_opportunity` | `campaign_id` | `opportunity_id` | One To Many |
| Campaign | Whatsapp | `campaign_whatsapp` | `campaign_id` | `whatsapp_id` | One To Many |
| Contact | Account | `contact_account` | `contact_id` | `account_id` | One To Many |
| Contact | EventMember | `contact_event_member` | `contact_id` | `event_member_id` | One To Many |
| Contact | FreeCrm | `contact_free_crm` | `contact_id` | `free_crm_id` | One To Many |
| Contact | InwardOutward | `contact_inwardoutward` | `contact_id` | `inwardoutward_id` | One To Many |
| Contact | Lead | `contact_lead` | `contact_id` | `lead_id` | One To Many |
| Contact | Lead | `contact_lead_1` | `contact_id_1` | `lead_id_1` | One To Many |
| Contact | Opportunity | `contact_opportunity_1` | `contact_id_1` | `opportunity_id_1` | One To Many |
| Contact | Opportunity | `contact_opportunity` | `contact_id` | `opportunity_id` | Many To Many |
| Contact | Ticket | `contact_ticket` | `contact_id` | `ticket_id` | One To Many |
| Contact | User | `contact_user` | `contact_id` | `user_id` | One To Many |
| Contract | Product | `contract_product` | `contract_id` | `product_id` | Many To Many |
| Contract | Ticket | `contract_ticket` | `contract_id` | `ticket_id` | One To Many |
| Email | EmailEvent | `email_email_events` | `email_id` | `email_event_id` | One To Many |
| Email | EmailRecipient | `email_email_recipients` | `email_id` | `email_recipient_id` | One To Many |
| EventManagement | EventMember | `event_management_event_member` | `event_management_id` | `event_member_id` | One To Many |
| EventManagement | Lead | `event_management_lead` | `event_management_id` | `lead_id` | One To Many |
| EventMember | FreeCrm | `eventmember_free_crm` | `eventmember_id` | `free_crm_id` | Many To Many |
| FeatureList | Bug | `feature_list_bug` | `feature_list_id` | `bug_id` | One To Many |
| FeatureList | Project | `feature_list_project` | `feature_list_id` | `project_id` | Many To Many |
| FeatureList | Ticket | `feature_list_ticket` | `feature_list_id` | `ticket_id` | One To Many |
| FreeCrm | Opportunity | `freecrm_opportunity` | `freecrm_id` | `opportunity_id` | Many To Many |
| FreeCrm | TatDetail | `free_crm_tat_details` | `free_crm_id` | `tat_detail_id` | One To Many |
| FreeCrm | Ticket | `free_crm_ticket` | `free_crm_id` | `ticket_id` | One To Many |
| GoogleCalendarSetting | User | `google_calendar_setting_user` | `google_calendar_setting_id` | `user_id` | Many To Many |
| IPRestriction | User | `i_p_restriction_user` | `i_p_restriction_id` | `user_id` | Many To Many |
| InwardOutward | InwardOutward | `inward_outward_inward_outward` | `inward_outward_id` | `inward_outward_id_id` | One To Many |
| JobApplication | EventMember | `job_application_event_member` | `job_application_id` | `event_member_id` | One To Many |
| Lead | EventMember | `lead_eventmember` | `lead_id` | `eventmember_id` | Many To Many |
| Lead | FreeCrm | `lead_free_crm` | `lead_id` | `free_crm_id` | Many To Many |
| Lead | Lead | `lead_lead` | `lead_id` | `lead_id_id` | Many To Many |
| Lead | Quotation | `lead_quotation` | `lead_id` | `quotation_id` | One To Many |
| Lead | Ticket | `lead_ticket` | `lead_id` | `ticket_id` | One To Many |
| LinkedinCompany | Account | `linkedincompany_account` | `linkedincompany_id` | `account_id` | One To Many |
| LinkedinCompany | Contact | `linkedincompany_contact` | `linkedincompany_id` | `contact_id` | One To Many |
| LinkedinCompany | EventMember | `linkedincompany_event_member` | `linkedincompany_id` | `event_member_id` | One To Many |
| LinkedinCompany | FreeCrm | `linkedincompany_free_crm` | `linkedincompany_id` | `free_crm_id` | One To Many |
| LinkedinCompany | Lead | `linkedincompany_lead` | `linkedincompany_id` | `lead_id` | One To Many |
| LinkedinPerson | Contact | `linkedinperson_contact` | `linkedinperson_id` | `contact_id` | One To Many |
| LinkedinPerson | EventMember | `linkedinperson_event_member` | `linkedinperson_id` | `event_member_id` | One To Many |
| LinkedinPerson | FreeCrm | `linkedinperson_free_crm` | `linkedinperson_id` | `free_crm_id` | One To Many |
| LinkedinPerson | Lead | `linkedinperson_lead` | `linkedinperson_id` | `lead_id` | One To Many |
| Opportunity | AutodeskSubscription | `opportunity_autodesk_subscriptions` | `opportunity_id` | `autodesk_subscription_id` | One To Many |
| Opportunity | Contract | `opportunity_contract` | `opportunity_id` | `contract_id` | One To Many |
| Opportunity | Lead | `opportunity_lead` | `opportunity_id` | `lead_id` | One To Many |
| Opportunity | PaymentDetail | `opportunity_payment_detail` | `opportunity_id` | `payment_detail_id` | One To Many |
| Opportunity | Product | `opportunity_product` | `opportunity_id` | `product_id` | One To Many |
| Opportunity | Quotation | `opportunity_quotation` | `opportunity_id` | `quotation_id` | One To Many |
| Opportunity | QuotationLineItem | `opportunity_quotationlineitem` | `opportunity_id` | `quotationlineitem_id` | One To Many |
| Opportunity | Ticket | `opportunity_ticket` | `opportunity_id` | `ticket_id` | One To Many |
| PriceBook | Account | `pricebook_account` | `pricebook_id` | `account_id` | One To Many |
| PriceBook | ProductMaster | `pricebook_productmaster` | `pricebook_id` | `productmaster_id` | Many To Many |
| Product | Product | `product_product` | `product_id` | `product_id_id` | One To Many |
| Product | Rma | `product_rma_2` | `product_id_2` | `rma_id_2` | One To Many |
| Product | Rma | `product_rma` | `product_id` | `rma_id` | One To Many |
| Product | Rma | `product_rma_1` | `product_id_1` | `rma_id_1` | One To Many |
| Product | Ticket | `product_ticket` | `product_id` | `ticket_id` | One To Many |
| ProductGroupMaster | ProductMaster | `productgroupmaster_productmaster` | `productgroupmaster_id` | `product_master_id` | Many To Many |
| Project | Account | `project_account` | `project_id` | `account_id` | Many To Many |
| Project | Bug | `project_bug` | `project_id` | `bug_id` | One To Many |
| Project | Contact | `project_contact` | `project_id` | `contact_id` | Many To Many |
| Project | Opportunity | `project_opportunity` | `project_id` | `opportunity_id` | Many To Many |
| Project | Project | `project_project` | `project_id` | `project_id_id` | One To Many |
| Project | ProjectTask | `project_project_task` | `project_id` | `project_task_id` | One To Many |
| Project | Ticket | `project_ticket` | `project_id` | `ticket_id` | One To Many |
| Project | User | `project_user` | `project_id` | `user_id` | Many To Many |
| Prospect | Lead | `prospect_lead` | `prospect_id` | `lead_id` | One To Many |
| Quotation | CollectionLineItem | `quotation_collection_line_item` | `quotation_id` | `collection_line_item_id` | One To Many |
| Quotation | Product | `quotation_product` | `quotation_id` | `product_id` | One To Many |
| Quotation | QuotationLineItem | `quotation_quotationlineitem` | `quotation_id` | `quotationlineitem_id` | One To Many |
| Quotation | Task | `quotation_task` | `quotation_id` | `task_id` | One To Many |
| Rma | InwardOutward | `rma_inward_outward` | `rma_id` | `inward_outward_id` | One To Many |
| SamparkSetu | PaymentLink | `sampark_setu_payment_link` | `sampark_setu_id` | `payment_link_id` | One To Many |
| Server | Account | `server_account` | `server_id` | `account_id` | One To Many |
| Sla | Account | `sla_account` | `sla_id` | `account_id` | One To Many |
| SugamUser | SugamStat | `sugamuser_sugam_stat` | `sugamuser_id` | `sugam_stat_id` | One To Many |
| Template | TemplateUsage | `template_template_usage` | `template_id` | `template_usage_id` | One To Many |
| Ticket | ArrivalEstimate | `ticket_arrival_estimate` | `ticket_id` | `arrival_estimate_id` | One To Many |
| Ticket | EscalationDetail | `ticket_escalation_details` | `ticket_id` | `escalation_detail_id` | One To Many |
| Ticket | Quotation | `ticket_quotation` | `ticket_id` | `quotation_id` | One To Many |
| Ticket | Rma | `ticket_rma` | `ticket_id` | `rma_id` | One To Many |
| Ticket | TatDetail | `ticket_tat_details` | `ticket_id` | `tat_detail_id` | One To Many |
| Ticket | Ticket | `ticket_ticket` | `ticket_id` | `ticket_id_id` | One To Many |
| TourPlanning | TourPlanningLineItem | `tour_planning_tour_planning_line_item` | `tour_planning_id` | `tour_planning_line_item_id` | One To Many |
| TravelExpense | TravelExpenseLineItem | `travel_expense_travel_expense_line_item` | `travel_expense_id` | `travel_expense_line_item_id` | One To Many |
| User | Account | `user_account` | `user_id` | `account_id` | One To Many |
| User | Account | `user_account_1` | `user_id_1` | `account_id_1` | One To Many |
| User | EmployeeCost | `user_employeecost` | `user_id` | `employee_cost_id` | One To Many |
| User | GoogleCalendarPreference | `google_calendar_preference_user` | `user_id` | `google_calendar_preference_id` | Many To Many |
| User | GoogleCalendarSetting | `google_calendar_setting_user` | `user_id` | `google_calendar_setting_id` | Many To Many |
| User | IPRestriction | `i_p_restriction_user` | `user_id` | `i_p_restriction_id` | Many To Many |
| User | LeaveApplication | `user_leave_application` | `user_id` | `leave_application_id` | One To Many |
| User | Masking | `user_masking` | `user_id` | `masking_id` | One To Many |
| User | Masking | `user_masking` | `user_id` | `masking_id` | One To Many |
| User | MobileAppStatistic | `mobileappstatistics_user` | `user_id` | `mobileappstatistics_id` | One To Many |

> A `_cstm` companion in the map above means that module **has** custom fields.
> It does not list them — ask me for the field list of a module before writing
> against it, unless I have already given you one.

---

# PART 11 — Worked examples (all verified live)

### Simple grouped count
```
table:    bugs
select:   bugs.status, COUNT(bugs.id) AS bugs
query:    1=1 GROUP BY bugs.status
sort:     bugs
order_by: DESC
```

### Custom field in an aggregate — note the `_cstm` prefix
```
table:    bugs
select:   bugs.status, COUNT(bugs.id) AS pending,
          AVG(bugs_cstm.how_old_days_c) AS avg_age_days
query:    bugs.status NOT IN ('Closed','Rejected','Not Required Now')
          GROUP BY bugs.status
sort:     pending
order_by: DESC
```
→ 15 rows. Without the status filter, Closed (22,004) and Rejected (11,613)
dominate and the column labelled "pending" is a lie.

### Bucketing with CASE — one query, not seven
```
table:    bugs
select:   CASE WHEN bugs_cstm.how_old_days_c <= 7   THEN '0-7'
               WHEN bugs_cstm.how_old_days_c <= 30  THEN '8-30'
               WHEN bugs_cstm.how_old_days_c <= 90  THEN '31-90'
               WHEN bugs_cstm.how_old_days_c <= 365 THEN '91-365'
               ELSE '365+' END AS bucket,
          COUNT(bugs.id) AS bugs
query:    bugs.status NOT IN ('Closed','Rejected','Not Required Now')
          GROUP BY CASE WHEN bugs_cstm.how_old_days_c <= 7   THEN '0-7'
               WHEN bugs_cstm.how_old_days_c <= 30  THEN '8-30'
               WHEN bugs_cstm.how_old_days_c <= 90  THEN '31-90'
               WHEN bugs_cstm.how_old_days_c <= 365 THEN '91-365'
               ELSE '365+' END
```
The `GROUP BY` repeats the whole expression. `GROUP BY bucket` is rejected.

### Direct FK join to users
```
table:    bugs
select:   u.name AS dev, COUNT(bugs.id) AS bugs,
          SUM(bugs_cstm.expected_hours_c) AS est_minutes,
          SUM(bugs.total_time_spent) AS actual_minutes
          FROM bugs JOIN users AS u ON u.id = bugs.assigned_user_id
query:    bugs.status IN ('Closed','Rejected','Not Required Now')
          AND bugs_cstm.expected_hours_c > 0 AND bugs.total_time_spent > 0
          GROUP BY u.name
sort:     bugs
order_by: DESC
```
Note the both-columns-present filter, and that the totals are minutes.

### Cross-module join through a pivot
```
table:    opportunities
select:   a.city AS city, COUNT(o.id) AS deals, SUM(o.amount) AS value
          FROM opportunities AS o
          JOIN account_opportunity AS ao ON ao.opportunity_id = o.id
          JOIN accounts AS a ON a.id = ao.account_id
query:    ao.deleted_at IS NULL AND a.deleted_at IS NULL
          AND o.sales_stage = 'Closed Won'
          GROUP BY a.city
sort:     value
order_by: DESC
```
`opportunities.account_id` does not exist. The pivot needs its own
`deleted_at IS NULL` — only the base table gets one automatically.

### A percentage, without the `*` character
```
select:   bugs.product_category,
          COUNT(bugs.id) AS bugs,
          ROUND(COUNT(bugs.id) / 0.01 / 33867, 2) AS pct_of_all
query:    1=1 GROUP BY bugs.product_category
```

### Change history — "X then later Y"
```
table:    leads_audit
select:   COUNT(DISTINCT a.parent_id) AS n
          FROM leads_audit AS a
          JOIN leads_audit AS b ON b.parent_id = a.parent_id
query:    a.field_name = 'status' AND a.new_value = 'Recycled'
          AND b.field_name = 'status' AND b.new_value = 'Converted'
          AND b.updated_at > a.updated_at
```
→ 636. Read the aggregate, not `meta.total_records` (707 = join rows).

---

# PART 12 — How to answer me

For each query you produce, give me:

1. **What it answers**, in one business sentence.
2. **The query block** in the Part 1 format.
3. **The assumptions** — which period, which statuses count, which population,
   what units the numbers are in. Anything that would change the number.
4. **The checklist line** from Part 9.

If the question cannot be answered from what exists — no field measures it, the
field is empty, the values are too dirty to group — **say that plainly and stop**.
Do not substitute a nearby field that answers a different question. A silently
wrong number is far more expensive than "this CRM doesn't record that".
