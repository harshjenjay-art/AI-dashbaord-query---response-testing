> ⚠ **SUPERSEDED** — this file is historical context only. For current rules,
> read `query-generation-rules/QUERY_GENERATION_RULES.md` (canonical, versioned).
> Where this file conflicts with the canonical rules, the rules win.

# Sangam CRM — Claude Code Handoff
**v1.0 · 11 Aug 2026 · Session 3 of 3**

> **What this file is:** A handoff from a planning/documentation chat (Claude.ai) to Claude Code. It carries the context, the locked rules, the assets that exist, and the two jobs to be done. Two earlier chat MD files accompany this one — read all three before acting.
>
> **Golden instruction to Claude Code:** Do NOT assume anything about the database, the API, or the files. Everything you need exists as a real file or a real API. **Demand every file and credential you need up front** (list in §7) before writing code. Never guess a table name, field name, pivot, or enum value — verify it against the metadata JSON or the live API.

---

## 1. WHO / WHAT / WHY

- **Company:** Enjay IT Solutions. **Product:** Sangam CRM (SugarCRM-lineage, PHP/Laravel 11 + MySQL/MariaDB).
- **Business model:** Multi-product cloud reseller, **renewal-led**. Tally on Cloud ≈ majority of deal volume, Sangam CRM ≈ smaller share. Revenue is renewal/expansion-driven.
- **The bigger project ("Sanjay"):** an AI analytics layer that turns plain-English business questions from non-technical users into safe SQL, runs it, and returns plain-English insight. This handoff builds the **first working slice** of that: question → AI-generated SQL → API execution → result shown.

### Two jobs for Claude Code
1. **Validate every query we've written** against the live CRM via the new `custom-query` API. Fix any that fail. Produce a pass/fail report.
2. **Build a first-level prototype:** a UI where a user types a business-language question → AI generates a backend-correct SQL query → the query runs through the `custom-query` API → the result (query + returned rows + record count) is shown below.

---

## 2. HARD RULES (these are non-negotiable, carried from earlier sessions)

### 2.1 The B-C-A Clarification Rule (applies to EVERY query/dashboard generation)
Full 4-step workflow — do not skip steps even if the request looks obvious:

1. **Step 1 — Build a role & process parameter knowledge base.** Work out who's asking (role) and what business process the question belongs to. Determine which parameters matter *for that role/process* (not the whole field list). Prioritize must-ask vs nice-to-have.
2. **Step 2 — Apply the B-C-A ladder, one question at a time:**
   - **C (Floor):** neutral parameter check against metadata — missing/ambiguous required field (date range, metric, scope). Cheapest, use first.
   - **B (Smart Fork):** genuine choice between valid interpretations (multiple modules/dimensions could answer). Must be a **neutral** fork, never a leading question. ✅ "By product, people, or timing?" ❌ "Which product is dragging revenue down?"
   - **A (Safety Net):** free-text escape hatch; re-parse against metadata.
   - Prefer C over B over A. One question at a time. Never lead. Never stack.
3. **Step 3 — Summarize before generating.** State exactly what will be produced (parameters, filters, period, grouping). Offer the user a chance to add conditions.
4. **Step 4 — Generate only after explicit confirmation.**

Core guardrails: **never assume; never go outside the defined parameter set; always follow the business process for the role; always summarize before generating; metadata is the source of truth.**

### 2.2 SQL discipline
- **`COUNT(id)` — never `COUNT(*)`.** (Also required because the API rejects `*`.)
- **Verify before generating** (4-step field/table check):
  1. Confirm the table exists.
  2. Confirm every field exists on that table — check `back_field_name` in the metadata JSON, **not** the Excel/UI labels.
  3. Confirm the relationship/pivot from `relation_config` / get-relationships.
  4. Only then generate.
- Use **backend keys** (`back_field_name`), never display labels.
- Soft deletes: `deleted_at IS NULL` (not `deleted = 0`).

---

## 3. DATABASE ARCHITECTURE (hard-won — do not re-derive, verify against files)

- **Cross-module foreign keys live on named pivot tables**, never as direct columns. Examples: `account_opportunity`, `contact_lead`, `contact_opportunity`, `opportunity_lead`, `account_account` (self-referencing). The authoritative pivot name is in the `relation_config` column / get-relationships response.
- **Custom `_c` fields live in `_cstm` companion tables**, joined `id_c = id` (e.g., `leads_cstm.event_name_c` joins on `leads_cstm.id_c = leads.id`).
- **Soft deletes:** `deleted_at IS NULL`.
- **Verified field conventions:**
  - "owner contact" = `designation LIKE '%Owner%'`
  - "decision maker" = `contacts.hierarchy = '00'` (backend key; label is "00 - Decision Maker")
  - "closed by" = `assigned_user_id` (not `created_by`)
  - "social media" = Facebook/LinkedIn/Instagram only
- **Known data facts (verified from metadata JSON):**
  - `opportunities.city` has **0 populated records** — source city from Account via `account_opportunity` pivot.
  - `opportunity_type` enum: `New` (7,772), `Renewal` (10,172), `Additional Users` (1,633), `Customization` (98).
  - `event_name_c` lives on `leads_cstm` (2,744 records). Opportunities have **no** event field — trace event via `opportunity_lead` pivot back to the lead.
  - **EventManagement** (195 events) → **EventMember** (103,692 attendees) via **direct** column `event_members.event_management_id` (no pivot). Attendee city is custom: `event_members_cstm.city_c`.
  - Lead status enum includes: `New`, `Assigned`, `In Process`, `Recycled`, `Converted`, `Dead`.
  - `closed_date` on opportunities (~18,953 populated) for actual close; `expected_closed_date` for projection.
  - `dom_wise_count` in module-usage-stats ignores date filters (always all-time); `total_records` and per-field `record_count` window correctly.

> **⚠ These are our notes. Claude Code must still verify each field/pivot against the metadata JSON or live API before trusting it. If a query fails, the schema note may be stale — re-verify, don't guess.**

---

## 4. THE EXECUTION API — `custom-query` (this is the new piece)

**Endpoint:** `POST /api/v2/custom-query` (v2, Bearer auth). Fires a SELECT and returns rows **plus** record count in one call.

### Request
```json
{
  "rest_data": {
    "select": "SELECT lead_source, COUNT(id) AS total FROM leads",
    "query":  "leads.status = 'Converted'",
    "sort":   "total",
    "order_by": "DESC",
    "limit":  100,
    "offset": 0
  }
}
```
- `select` (required): plain `table.column` list OR full `SELECT ... FROM ... [JOIN ...]`. **No `*`.** `SELECT` keyword allowed **only** here.
- `query` (optional): WHERE clause **without** the `WHERE` keyword.
- `sort` / `order_by` (`ASC`/`DESC`), `limit` (1–1000, default 100), `offset` (≥0).

### Response
```json
{
  "success": 200,
  "meta": { "total_records": 1234, "limit": 100, "offset": 0, "current_page": 1, "total_pages": 13 },
  "data": [ { "lead_source": "Partner", "total": 412 }, ... ]
}
```
- `meta.total_records` = the record count **ignoring** limit/offset — use this for counts, no separate COUNT query needed.

### Automatic behaviors (change how we write queries)
1. **Soft-delete auto-filter:** API auto-appends `WHERE {base_table}.deleted_at IS NULL` (uses alias if aliased). → The base-table `deleted_at IS NULL` can be dropped. **Pivot/joined tables still need it written manually** — auto-filter only fires on the base table.
2. **`_cstm` auto-join:** referencing `leads_cstm.event_name_c` auto-adds `LEFT JOIN leads_cstm ON leads_cstm.id_c = leads.id`. → Base-table `_cstm` join can be dropped. Keep explicit joins for non-base `_cstm` tables until verified.

### Guardrails / blocked (SQL-injection rule on `select`, `query`, `sort`)
- **Blocked chars:** `--`  `/*`  `#`  `;`
- **Blocked keywords (word-boundary):** insert, update, delete, drop, truncate, alter, create, union, into, load_file, outfile, dumpfile, information_schema, sleep, pg_sleep, waitfor, delay, dbms_lock, sysdates, substring, benchmark, hex, grant, revoke
- **No `*`** in select. Use `AS` for aliases (bare alias fails at runtime in Laravel 11).
- Supported funcs: `COUNT, SUM, AVG, ROUND, DATEDIFF, DATE_FORMAT, COALESCE, NULLIF, CASE WHEN`, subqueries, JOIN/INNER/LEFT/RIGHT/CROSS.

### Other API facts
- **Auth:** `POST /api/v2/login` with `user_name`+`password` → Bearer token. Include `Authorization: Bearer TOKEN` on all calls. `POST /api/v1/logout` to end.
- **Rate limit:** 60 req/user/min → batch/cache for multi-panel dashboards; add backoff on 429.
- **Timestamps are UTC.** Convert "today"/"this month"/"last 30 days" to UTC ranges.
- **Errors:** 422 (validation/blocked keyword/missing select/bad limit/order_by), 400 (table not found), 401 (auth), 500 (**leaks raw SQL error — never show to end user**).
- **Metadata discovery:** `POST /api/v2/mobile-layout` (module/field defs), `POST /api/v2/get-relationships` (authoritative pivots: `relationship_table`, `relation_config`, `is_custom`).

> **First thing to verify with a live test call:** does `_cstm` auto-join fire correctly when the base table is **aliased** (`FROM leads AS l` + `leads_cstm.event_name_c`)? This affects how we rewrite the event queries.

---

## 5. WHAT ALREADY EXISTS (assets to be handed over)

### 5.1 The Sales Team Questions — 13 questions, 16 queries (v1.0)
These are the queries to test **first**. All written to the schema in §3, all use `COUNT(id)`. Delivered as `Sales_Team_Questions_SQL_Query_v1.0.xlsx` (columns: # · Question · SQL Query · Notes · Version).

| # | Question | One-line intent |
|---|---|---|
| 1 | Event wise leads & opportunity summaries | Leads by `event_name_c`; opps traced via `opportunity_lead` pivot; leads count, converted count, opps won/lost |
| 2 | Event attendees city-wise | EventMember + EventManagement (direct `event_management_id`), city from `event_members_cstm.city_c` |
| 3 | New vs Renewal sales summary | `opportunity_type` IN (New, Renewal); count + `SUM(amount)` |
| 4a/4b/4c | Last month sales comparison (current vs previous month) | 3 queries: by product / by user / by opportunity_type; Closed Won by `closed_date` |
| 5 | City-wise leads for different product | `leads.city` × `product_sub_category` |
| 6 | Untouched leads (10+ days, followup this month) | `updated_at < NOW()-10d` AND `next_followup_date` in current month |
| 7 | Month-on-month leads flow | `DATE_FORMAT(created_at,'%Y-%m')`, rolling 12 months |
| 8 | Source-wise leads performance | Per `lead_source`: total, converted, dead, conversion %, death % |
| 9 | User-wise leads performance | Same as Q8 by `assigned_user_id` + pending (New+Assigned+In Process+Recycled) |
| 10 | Product-wise sales contribution | Closed Won revenue share % per `product_sub_category` |
| 11 | Sales projection (pipeline) | Open opps by `expected_closed_date` month, `SUM(amount)` |
| 12 | Weak opportunities | Open opps whose linked contacts have **no** `hierarchy='00'` (via `contact_opportunity`, `NOT EXISTS`) |
| 13a/13b | City-wise leads & opps YTD vs last YTD | Leads by `city`; opps' city via `account_opportunity` → `accounts.city` |

> Full SQL text is in the xlsx. **These were written before the `custom-query` API existed — they still carry manual `deleted_at IS NULL` on base tables and manual base `_cstm` joins. Part of testing is deciding whether to strip those (redundant) or leave them (harmless). Test both ways if a query errors.**

### 5.2 The broader SQL library — v1.9, 41 queries (`Sangam_CRM_SQL_Queries_v1_9.xlsx`)
Older, still `COUNT(*)` in places → needs a retroactive `COUNT(id)` audit. Lower priority than the 16 Sales Team queries but should also be validated eventually.

### 5.3 Two dashboards already built (HTML, illustrative data)
- `Sales_Head_Dashboard_v1.0.html` — 12 panels, each mapped to a query above.
- `Upcoming_Sales_Funnel_Dashboard_v2.0.html` — 9 panels, 60-day forward pipeline, stage-weighted. Built via the full B-C-A flow.

These are **presentation targets** — once queries validate live, their placeholder numbers get replaced with real API output.

---

## 6. THE TWO JOBS — DETAIL

### JOB 1 — Validate all queries against the live API
1. Authenticate (login → Bearer).
2. For each of the 16 Sales Team queries: fire via `custom-query`, capture status, `meta.total_records`, sample rows, and any error.
3. On failure: diagnose (blocked keyword? missing `AS`? wrong field/pivot? base-table filter redundancy?), re-verify the field/pivot against metadata JSON + get-relationships, fix, re-fire.
4. Output a **validation report** (MD or table): query # · status (pass/fail) · records returned · fix applied (if any) · final working SQL.
5. Then repeat for the v1.9 library (after `COUNT(id)` audit).

### JOB 2 — First-level prototype (the core deliverable)
A minimal working app with this flow:

```
┌─────────────────────────────────────────────┐
│  User types a business-language question     │
│  e.g. "show me source-wise lead performance" │
└───────────────────┬─────────────────────────┘
                    ▼
        ┌───────────────────────┐
        │  B-C-A clarification   │  ← if ambiguous, ask (C→B→A), one Q at a time,
        │  (per §2.1)            │     summarize, confirm
        └───────────┬───────────┘
                    ▼
        ┌───────────────────────┐
        │  AI generates SQL      │  ← backend-correct: verified table/field/pivot,
        │  (per §2.2 + §3)       │     COUNT(id), backend keys, no *
        └───────────┬───────────┘
                    ▼
        ┌───────────────────────┐
        │  Fire via custom-query │  ← §4 request shape, Bearer auth
        └───────────┬───────────┘
                    ▼
┌─────────────────────────────────────────────┐
│  Show BELOW the question:                    │
│   1. The generated SQL (read-only, copyable) │
│   2. The result table (data rows)            │
│   3. Record count (meta.total_records)       │
│   4. Any error (sanitized — never raw 500)   │
└─────────────────────────────────────────────┘
```

**Prototype requirements:**
- **Metadata-grounded generation.** The AI must generate SQL only from verified schema (load the metadata JSON + get-relationships at startup; never invent fields). If a field/pivot isn't found, it asks (A rung) rather than guessing.
- **B-C-A enforced.** Ambiguous question → clarify before generating. Don't fire on a guess.
- **Safety:** strip/deny anything the API would block before firing; show the sanitized error, never the raw 500.
- **Show the SQL.** Transparency is the point — user sees exactly what ran.
- **Keep it first-level.** One question box, one result panel. No auth UI, no multi-user, no saved history yet — that's later. A hardcoded/env Bearer token for the prototype is fine.
- **Stack:** Claude Code's call, but keep it simple and runnable locally (e.g., a small Python/FastAPI or Node backend + a single-page frontend). Reuse the existing dashboards' house style if convenient (Fraunces/Inter/Space Mono, green-brass-paper) but not required for v1.

---

## 7. WHAT CLAUDE CODE MUST DEMAND BEFORE STARTING

Do not proceed on assumptions. Ask the user (Harshh) for these explicitly:

**Files (from this and the two prior chats):**
1. `Sales_Team_Questions_SQL_Query_v1.0.xlsx` — the 16 queries to test first.
2. `period_responses_20260807.json` — the metadata JSON (field verification source; structure: `data['module'][ModuleName]['24m']['fields']` → list of `{back_field_name, front_field_name, record_count, [dom_wise_count]}`).
3. `Sangam_CRM_API_Complete_Documentation_V4.md` — full API doc (custom-query + auth + all endpoints).
4. `Relationships_20260808.xlsx` and/or `Relationship_Schema.md` — authoritative pivots.
5. `Sangam_CRM_SQL_Queries_v1_9.xlsx` — the 41-query library (for later validation).
6. `phoenix-uat-schema-reference.html` — DB architecture authority.
7. The two prior chat MD handoffs + `Sangam_CRM_Full_Context_Handoff.md`.
8. (Optional, for real dashboards) `Sales_Head_Dashboard_v1.0.html`, `Upcoming_Sales_Funnel_Dashboard_v2.0.html`.

**Credentials / environment:**
9. CRM **domain/base URL** (e.g., `enjayworld.njcrm.in` or the UAT domain).
10. API **username + password** (or a ready Bearer token) with `custom-query` permission enabled.
11. Confirmation of which environment to hit — **UAT/test, not production** (validation fires many read queries).
12. Any IP-whitelist requirement (the endpoint enforces `IPRestriction`).

**Decisions to confirm with the user:**
13. Prototype stack preference (Python/FastAPI vs Node) — or let Claude Code choose.
14. Which AI model generates the SQL inside the prototype, and how it's called (API key handling).
15. Scope confirmation: test the 16 Sales Team queries first, then v1.9 — agreed?

---

## 8. SUGGESTED ORDER OF WORK (Claude Code)
1. Demand §7 items. Don't code until domain + creds + metadata JSON + query xlsx are in hand.
2. Write the API client (login, custom-query wrapper, error handling, rate-limit backoff). Test with one trivial query (`SELECT accounts.id, accounts.name FROM accounts` limit 1).
3. Run the **aliased `_cstm` auto-join** verification test (§4).
4. Validate the 16 Sales Team queries → produce the report (Job 1).
5. Build the prototype (Job 2) reusing the validated client.
6. Wire the metadata JSON into the AI generation step so it can't invent fields.
7. Hand back: validation report + running prototype + list of any schema notes that turned out stale.

---

## 9. TONE / WORKING STYLE (the user's preferences)
- Talk like an assistant product head — friendly, direct, concise. Short answers; go long only for implementation steps or trade-offs.
- Simple English first; technical term in (brackets). Explain **why** before **how**.
- **Verified, not guessed.** Say "I'm not sure, let me verify" rather than confident fiction.
- Give **2–3 options with trade-offs**, then let the user pick.
- **Push back** on bad ideas, scope creep, wrong logic.
- Every file gets a **version** (v1.0…) and a changelog note on change.
- When giving code: say which file it goes in and where; give complete files/functions, not fragments.
- Re-read files before editing; don't touch code you weren't asked to.
- Never say "done" when it's half-done.

---

*End of handoff v1.0. Read the two prior chat MDs alongside this. Verify everything. Demand what you need. Then build.*
