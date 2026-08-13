# sanjay — metadata verification layer

**v1.0 · 12 Aug 2026**

Makes "never guess a field" mechanical instead of a promise. Every check runs
offline against the reference exports — no credentials, no network.

The spreadsheets and the JSON export are **read-only reference input**. Nothing
here writes to them.

## Files

| File | What it does |
|---|---|
| `schema_index.py` | Builds the index from the JSON export + relationships xlsx. Caches to `schema_index.json`. |
| `sql_verify.py` | Checks a SQL string against the index and returns findings. |
| `count_fix.py` | Scope-aware `COUNT(*)` → `COUNT(id)` rewrite + pre-flight sanitiser. |
| `check_library.py` | Runs the whole v1.9 workbook through the layer. |

## Setup

```bash
python3 schema_index.py --build     # one-off, ~10s
```

## Use

```bash
echo "SELECT o.id FROM opportunities o WHERE o.followup_date_count_c > 30" \
  | python3 sql_verify.py
```

```python
from sql_verify import verify
from count_fix import sanitize

for f in verify(sanitize(sql)):
    print(f.level, f.code, f.message)
```

## What it catches

| Code | Level | Catches |
|---|---|---|
| `unknown-table` | ERROR | table not in the export |
| `unknown-field` | ERROR | field not on that module — suggests near matches |
| `field-on-cstm` | ERROR | `_c` field used on the main table |
| `field-on-pivot` | ERROR | relate FK used as a column; names the pivot and the join |
| `field-on-pivot-ambiguous` | ERROR | several numbered pivots exist; lists them rather than guessing |
| `enum-unknown` / `enum-case` | ERROR | WHERE value is not a real backend key (the silent-zero-rows bug) |
| `blocked-char` / `blocked-keyword` / `star-not-allowed` | ERROR | the API would 422 it |
| `field-empty` | WARN | field exists but has 0 records in every window |
| `pivot-no-soft-delete` | WARN | pivot joined without `deleted_at IS NULL` |
| `undocumented-function` | WARN | function outside the documented supported list |

Regression-tested against all 8 historical bugs from the error history
(`leads.contact_id`, `opportunities.account_id`, `followup_date_count_c`,
`opportunity.state`, `quotations.total_amount`, `status = 'Started'`, …).

## Index contents

84 modules · 99 tables · 157 relationships · 3,391 fields
(2,499 main · 800 `_cstm` · 92 pivot-only) · 543 enum fields.

Counts and enum keys are stored **per period** (`30d`, `6m`, `12m`, `24m`,
`All Time`).

## Two corrections to the handoff notes

1. The JSON path is `module[<Module>][<period>]['fields']` — there is **no
   `data` wrapper** as handoff §7 states.
2. `dom_wise_count` **does** window by period. The export's own `note` and
   handoff §3 both claim it is always all-time; the data contradicts them
   (`opportunity_type = 'Renewal'`: 503 in 30d → 20,459 all-time).

## Limits

Validates against the **7 Aug export**, not live MySQL. It cannot confirm a
column physically exists, nor that the API accepts a query. It narrows the
failure set before spending credential-gated calls — it does not replace them.
