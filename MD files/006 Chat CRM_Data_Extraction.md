# Sangam CRM — Data Extraction & Activity Analysis

**Document v2.0 · 08 Aug 2026**
Working notes + toolkit for building the business-process document from the Sangam CRM API (API-only, Ubuntu, Python).

---

## 1. Goal

Build a detailed **business-process document** for the organization:
- What **modules and fields** exist, and how they're structured.
- The **DB model** — tables, relationships, foreign keys.
- **Which processes are actually being used** — record activity compared across time windows (30d / 6m / 12m / 24m).
- Foundation for later **SQL generation** from the same data.

Constraint throughout: **API only** (no direct DB access).

---

## 2. Key API findings (hard-won — most contradicted the docs)

1. **Login** — `POST /api/v2/login` (`user_name` / `password`). Correct user is `Frenil.p`. Plaintext works; scripts keep an MD5 fallback.
2. **Metadata shape ≠ docs.** `POST /api/v2/mobile-layout` (`{"rest_data":{"type":"all"}}`) returns modules under **`web_layout`** (not `mobile_layout`/`modules`). Each field's attributes are nested under a **`properties`** key. `dom_list` (dropdown option sets) is **one global dict**, not per-module. ~100 modules, ~3,720 layout fields.
3. **Table names** = Laravel snake_case, per module as `table_name`. This is the **query alias** used in filters (`leads`, `accounts`, …).
4. **Relationships** — `POST /api/v2/get-relationships` (no body). Returns 157 definitions. **Real response includes fields the doc omitted:** `relationship_table` (the actual join/related table), `relation_config` (internal relationship id, e.g. `bug_ticket`), `text_relationship`, `is_custom` — in addition to modules, names, type, and FK fields.
5. **Usage stats** — `POST /api/v2/module-usage-stats` returns per-module `total_records`, per-field `record_count` (populated), per-dropdown-value `dom_wise_count`. **Now accepts `query` (date filter) and `assigned_id` (user filter)** — added in the v3 doc.
6. **List View** — `POST /api/v2/get-listview-data` returns **`total_count`** (matches before pagination) and supports a MySQL-style **`query`** with date ranges. One filtered count = one cheap call (`max_result: 1`).
7. **★ THE critical limitation:** with a date-range `query` on `module-usage-stats`, **`total_records` and per-field `record_count` ARE windowed, but `dom_wise_count` (per-value counts) is returned ALL-TIME** — it ignores the date filter. Proven on real data (every value flat across windows; a value count exceeding its field's windowed total). **Windowed per-value counts are only possible via `get-listview-data`** (one call per value per window).
8. **Rate limit:** 60 req/min. Scripts self-throttle to 50/min with 429 backoff.
9. **Dropdown value coverage:** metadata `dom_list` returns only ~34 lists; usage `dom_wise_count` covers far more, so value lists are best sourced from a fresh usage run.

---

## 3. The toolkit (scripts, in run order)

All scripts: credentials in a CONFIG block (no prompts), a full **process log** + a separate **anomaly log**, and **errors go to logs — never into the Excel sheets**. Most have a `PLAN_ONLY` gate that estimates API calls before spending them.

| # | Script | Ver | Purpose |
|---|--------|-----|---------|
| 1 | `sangam_export.py` | v2.4 | Fetch structure → JSON cache + multi-sheet Excel (Modules, Fields, Dropdown Values, Relationships, Anomalies). Also pulls usage stats per module. |
| 2 | `build_flat_excel.py` | v2.0 | Offline transform of the cache → flat "Fields & Modules" sheet (base row per field + row per dropdown value) + Relationships sheet. |
| 3 | `fetch_activity_windows.py` | v3.0 | Consolidated **counts master**: Totals, Field-wise, Dom-wise — all-time baseline + windowed (30d/6m/12m). Cheap (~400 calls). |
| 4 | `fetch_period_sheets.py` | v1.1 | "Fields & Modules" format, **one sheet per period** (30d/6m/12m/24m/All Time). `MODULES="all"` or a list. ~500 calls for all modules. |
| 5 | `fetch_value_windows.py` | v1.0 | **Windowed per-value counts** via List View (the only correct way). Scoped by key/named fields. Expensive: ~2h key fields, ~13h everything. |
| 6 | `fetch_relationships.py` | v1.2 | All relationships → Excel: Module Relationships (native `relationship_table`, `relation_config`, FK fields), Field Relationships (every `relate` field → target), Tables. |
| — | `inspect_cache.py` | v1.0 | Debug helper: reveals the structure of a metadata cache JSON. |

### Typical run order
```bash
pip3 install requests openpyxl

python3 sangam_export.py                 # 1. structure + usage cache -> output/sangam_metadata_<stamp>.json
python3 build_flat_excel.py output/sangam_metadata_<stamp>.json        # 2. flat reference
python3 fetch_activity_windows.py output/sangam_metadata_<stamp>.json  # 3. counts master (all-time + windowed)
python3 fetch_period_sheets.py output/sangam_metadata_<stamp>.json     # 4. per-period sheets
python3 fetch_relationships.py           # 6. relationships (self-contained, no cache needed)
python3 fetch_value_windows.py output/sangam_metadata_<stamp>.json     # 5. (optional) windowed per-value counts
```
Each fetch script defaults `PLAN_ONLY = True` (except the tiny ones) — run once to see the estimate, then set `PLAN_ONLY = False`.

---

## 4. What each count means (read before analysing)

| Metric | Windowed? | Source | Notes |
|--------|-----------|--------|-------|
| Module `total_records` | ✅ yes | usage-stats + `query` | New/active records in the window. |
| Field `record_count` (populated) | ✅ yes | usage-stats + `query` | Which fields are filled on recent records. |
| Dropdown value counts (`dom_wise_count`) | ❌ **all-time** | usage-stats | Ignores the date filter — identical across windows. |
| Dropdown value counts (windowed) | ✅ yes | **List View `total_count`** | Correct but 1 call per value per window (expensive). |

`created_at` = intake trend (new work). `updated_at` = active/touched (processes in use).

---

## 5. Relationships (DB model) — three views

`fetch_relationships.py` produces:
- **Module Relationships** — parent module+table ↔ related module+table, `relationship_table`, `relationship_name`/reverse, type, `relation_config`, `is_custom`, and both FK fields. 157 rows.
  - **One-To-Many (130):** `relationship_table` = the related table (FK lives there).
  - **Many-To-Many (27):** `relationship_table` = the junction table (e.g. `bugs_tickets`). Taken from the **API's native field**; derivation (`sorted(parent_table, related_table)`) is only a fallback, also stored as `relationship_table_derived` in the JSON.
- **Field Relationships** — every `relate` / `flex-relate` field → its target module+table (~559 links, e.g. `assigned_user_id → User/users`). The field-level view the relationship API doesn't give.
- **Tables** — module → table + field count.

---

## 6. Decisions & scope calls

- **Process modules vs all:** activity analysis defaults to ~12 process modules; expandable to all ~100 (the other ~85 are link/system tables).
- **User-wise breakdown** (`assigned_id`) is available but is the biggest call multiplier; kept off for all-module runs.
- **Value windowing is opt-in** because it's the one expensive path; keep it scoped to fields that drive the process story.
- **Prefer native API fields over derivation** (learned from the `relationship_table` overwrite bug — the script was discarding the API's real value and substituting a convention).
- **Errors never go into Excel sheets** — only the log files.

---

## 7. Known limitations

- **Windowed per-value (dropdown) counts** need the List View path — expensive at scale (~2h key fields / ~13h everything for all modules). In the cheap usage-stats sheets, value rows are **all-time** and repeat across period sheets; only base-row field counts window.
- **Many-To-Many junction names** are authoritative from the API now; if ever absent, the fallback is convention-based (`sorted(table_a, table_b)`) — verify against DB if used.
- **All-time totals** are distorted by legacy imports; windowed data (30d/6m/12m/24m) is the reliable analytical baseline.

---

## 8. Open items / next steps

- Decide whether windowed per-value counts are needed, and for which fields (drives a possibly long List View run).
- **SQL generation** — the metadata cache (`table_name` + `fielddefs`) + `fetch_relationships.py` output (module links, FK fields, relate columns, junction tables) already have everything for `CREATE TABLE` + foreign keys + joins. This is the next build.
- Optional: merge the windowed value sheet into the same workbook as the other activity sheets.

---

## 9. Changelog

| Version | Date | Change |
|---------|------|--------|
| v1.0 | 07 Aug 2026 | Initial journey doc (scripts through `fetch_period_sheets.py` v1.1). |
| v2.0 | 08 Aug 2026 | Added `fetch_relationships.py` (v1.2) + three relationship views; recorded native API relationship fields (`relationship_table`, `relation_config`, `is_custom`); added the "prefer native over derived" lesson; refreshed toolkit table and run order. |
