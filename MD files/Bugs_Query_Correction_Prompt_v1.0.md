# CORRECTION — rules for every Sangam CRM query you generate for the Bugs module

Every query you have produced so far that touches a custom field has failed with
`SQLSTATE[42S22] Column not found: 1054`. Stop and re-read these rules, then
regenerate ALL queries in this conversation from scratch. Do not patch them one
at a time — reissue the complete set.

---

## RULE 1 — the one that broke 13 queries

**A field whose name ends in `_c` does NOT live on the base table.** It lives on
the companion table `<base>_cstm`. Writing `bugs.how_old_days_c` is always
wrong. Write `bugs_cstm.how_old_days_c`.

This applies in the SELECT list, in the WHERE clause, in GROUP BY, in ORDER BY,
and inside aggregate functions — everywhere.

```
WRONG   AVG(bugs.how_old_days_c)              WHERE bugs.expected_hours_c > 0
RIGHT   AVG(bugs_cstm.how_old_days_c)         WHERE bugs_cstm.expected_hours_c > 0
```

**Never write a JOIN to `bugs_cstm`.** The API joins it automatically. Adding
your own produces `1066 Not unique table/alias`. Just reference
`bugs_cstm.<field>` directly with no join at all.

Before you emit any query, scan it for the regex `bugs\.\w+_c\b`. If it matches,
you have made this mistake.

---

## RULE 2 — the Bugs field map. Use it; never guess a table prefix.

### On `bugs` (base table — prefix `bugs.`)
```
id, bug_number, name (=Subject), description, status, priority, type, source,
product_category, resolution, assigned_user_id, team_id, created_by, updated_by,
created_at, updated_at, due_date, solution_date, work_log, latest_comment,
total_time_spent, total_bug_cost, found_in_release, fixed_in_release,
approval_job_status, auto_updated_at, auto_updated_by, first_response,
first_response_end_date_time, resolution_end_date_time,
response_sla_met, resolution_sla_met
```

### On `bugs_cstm` (custom — prefix `bugs_cstm.`)
```
how_old_c, how_old_days_c, untouched_since_c, untouched_since_days_c,
expected_hours_c, bug_cost_c, release_month_c, direct_server_changes_on_c,
server_ip_c, root_cause_c, error_type_c, frequency_c, qa_status_c, qa_team_c,
code_reviwer_c, bug_reported_by_c, changes_done_by_c, db_operation_c,
assigned_date_c, approved_date_c, development_completed_at_c, reopen_at_c,
stack_trace_c, error_screenshot_video_c, reassigned_record_c, tenancy_id_c,
no_of_customers_c
```
Note the spelling `code_reviwer_c` (missing 'e') — that is the real column name.

### On pivot tables (need an explicit join)
```
project_id   -> project_bug
feature_list_id -> feature_list_bug
```

### Dead fields — do not build a metric on these
```
no_of_customers_c        0 rows
first_response           0 rows
untouched_since_days_c   populated but reads 0.0000 for nearly every bug
resolution_sla_met       18 rows out of 33,867
response_sla_met         18 rows out of 33,867
```

---

## RULE 3 — units and semantics you got wrong

- **`expected_hours_c` holds MINUTES, not hours**, despite the name and the
  "Expected Time" label. Typical values: 60, 120, 240, 1080. `bugs.total_time_spent`
  is also minutes. Never print either as "hours" without dividing by 60.
- **`how_old_days_c` is age since creation**, not time in the current status. It
  cannot answer "where is the bottleneck / which stage is slow". Say so rather
  than substituting it silently.
- **`untouched_since_days_c` is not a usable staleness metric** — it reads ~0 for
  almost every bug. Do not swap it in for anything.

---

## RULE 4 — filter the population, or the number is meaningless

**Open vs closed.** These three statuses are terminal and account for 33,650 of
33,867 bugs. Any "pending / backlog / bottleneck / ageing" metric MUST exclude
them, or Closed (22,004) swamps the answer:
```
bugs.status NOT IN ('Closed','Rejected','Not Required Now')     -- open work
bugs.status IN ('Closed','Rejected','Not Required Now')         -- completed work
```

**Estimate vs actual.** 21,701 done bugs have an estimate; only 11,566 have an
actual. Summing both columns across all rows compares two different populations
and reports a 57% overrun where the truth is 16.7%. Always restrict to rows that
have both:
```
AND bugs_cstm.expected_hours_c > 0 AND bugs.total_time_spent > 0
```

**`release_month_c` is dirty free text.** 43 distinct values for ~33 months.
`NA` alone is 3,993 rows — the largest bucket — and `IS NOT NULL AND <> ''` does
NOT exclude it. `Mar 25` and `march_25` are the same month split in two. Casing
and separators are inconsistent throughout (`Sept_23`, `Sept 24`, `sept_25`).
It also sorts alphabetically, never chronologically. So:
```
AND bugs_cstm.release_month_c NOT IN ('', 'NA')
```
and do not present it as an ordered trend line without normalising the values.

---

## RULE 5 — how this endpoint actually works

You are NOT writing a `SELECT` statement. You supply parts and the app assembles
them. Emit each query as these fields:

```
table:    bugs
select:   <column list — NO "SELECT" keyword>
query:    <WHERE text, with GROUP BY appended to the end>
sort:     <column or alias>
order_by: DESC | ASC
join:     <optional, e.g. JOIN users AS u ON u.id = bugs.assigned_user_id>
```

Hard constraints, all verified against the live API:

1. **No `SELECT` keyword** in `select`. It is rejected.
2. **There is no `group_by` parameter.** Append `GROUP BY ...` to the end of the
   `query` text. A bare `GROUP BY` with no preceding condition is a syntax
   error — use `1=1 GROUP BY ...` when there is no filter.
3. **GROUP BY must repeat the full expression. An alias is rejected.**
   ```
   WRONG   ... AS bucket, COUNT(bugs.id) ...   GROUP BY bucket
   RIGHT   ... AS bucket, COUNT(bugs.id) ...   GROUP BY CASE WHEN ... END
   ```
4. **`COUNT(bugs.id)`, never `COUNT(*)`.**
5. **No `*` character anywhere — including multiplication.** The API scans for
   `*` and rejects it as a wildcard (422). For a percentage divide by the
   reciprocal: `ROUND(COUNT(a.id) / 0.01 / COUNT(b.id), 2)`.
6. **Alias every computed column** with `AS`.
7. `deleted_at IS NULL` on the base table is added for you. Pivot tables still
   need `AND <pivot>.deleted_at IS NULL` written explicitly.
8. **WHERE values must be the backend enum key, not the display label.** A label
   returns zero rows silently. Results come back translated to labels, so never
   feed a value you saw in output back into a WHERE clause.
9. `CASE WHEN ... END` is supported. Prefer one bucketed CASE query over N
   separate COUNT queries — seven age-bucket round trips is one query's work.
10. Read-only. No INSERT/UPDATE/DELETE/DROP/ALTER/CREATE/TRUNCATE/UNION/INTO,
    no SUBSTRING or HEX, no semicolons, no SQL comments.
11. `meta.total_records` is meaningless on a GROUP BY query — it returns one
    group's count, not the row total. Never quote it as a total.

---

## RULE 6 — self-check before you emit anything

Run this checklist over every query, and state in one line that you did:

- [ ] No occurrence of `bugs.<something>_c` — every `_c` field is on `bugs_cstm`
- [ ] No JOIN to `bugs_cstm`
- [ ] Every field name appears in the Rule 2 map (no invented fields)
- [ ] No `*` character, no `SELECT` keyword, no semicolon
- [ ] `COUNT(bugs.id)` not `COUNT(*)`
- [ ] GROUP BY repeats the expression, not the alias
- [ ] Open/closed status filter present and correct for what is being measured
- [ ] Estimate-vs-actual restricted to rows having both values
- [ ] `release_month_c` excludes `'NA'`
- [ ] Minute-valued columns labelled as minutes, or divided by 60

If a field you need is not in the Rule 2 map, **ask me** — do not guess a name.

---

## Reference — correct versions of the queries that failed

```
# Age buckets, open bugs — one query instead of seven
select: CASE WHEN bugs_cstm.how_old_days_c <= 7 THEN '0-7'
             WHEN bugs_cstm.how_old_days_c <= 30 THEN '8-30'
             WHEN bugs_cstm.how_old_days_c <= 60 THEN '31-60'
             WHEN bugs_cstm.how_old_days_c <= 90 THEN '61-90'
             WHEN bugs_cstm.how_old_days_c <= 180 THEN '91-180'
             WHEN bugs_cstm.how_old_days_c <= 365 THEN '181-365'
             ELSE '365+' END AS bucket,
        COUNT(bugs.id) AS bugs
query:  bugs.status NOT IN ('Closed','Rejected','Not Required Now')
        GROUP BY CASE WHEN bugs_cstm.how_old_days_c <= 7 THEN '0-7'
             WHEN bugs_cstm.how_old_days_c <= 30 THEN '8-30'
             WHEN bugs_cstm.how_old_days_c <= 60 THEN '31-60'
             WHEN bugs_cstm.how_old_days_c <= 90 THEN '61-90'
             WHEN bugs_cstm.how_old_days_c <= 180 THEN '91-180'
             WHEN bugs_cstm.how_old_days_c <= 365 THEN '181-365'
             ELSE '365+' END
# verified: 7 rows, 419 open bugs

# Ageing per status
select: bugs.status, COUNT(bugs.id) AS pending,
        AVG(bugs_cstm.how_old_days_c) AS avg_age_days
query:  bugs.status NOT IN ('Closed','Rejected','Not Required Now')
        GROUP BY bugs.status
sort:   pending
# verified: 15 rows

# Estimate vs actual (minutes)
select: COUNT(bugs.id) AS bugs,
        SUM(bugs_cstm.expected_hours_c) AS est_minutes,
        SUM(bugs.total_time_spent) AS actual_minutes
query:  bugs.status IN ('Closed','Rejected','Not Required Now')
        AND bugs_cstm.expected_hours_c > 0 AND bugs.total_time_spent > 0
# verified: 7,265 bugs, 1,714,318 est vs 2,001,052 actual = 16.7% overrun

# Estimate vs actual per developer
select: u.name AS dev, COUNT(bugs.id) AS bugs,
        SUM(bugs_cstm.expected_hours_c) AS est_minutes,
        SUM(bugs.total_time_spent) AS actual_minutes
query:  bugs.status IN ('Closed','Rejected','Not Required Now')
        AND bugs_cstm.expected_hours_c > 0 AND bugs.total_time_spent > 0
        GROUP BY u.name
join:   JOIN users AS u ON u.id = bugs.assigned_user_id

# Release quality
select: bugs_cstm.release_month_c AS release_month, COUNT(bugs.id) AS bugs
query:  bugs_cstm.release_month_c NOT IN ('', 'NA')
        AND bugs_cstm.release_month_c IS NOT NULL
        GROUP BY bugs_cstm.release_month_c

# Hotfixes by server
select: bugs_cstm.direct_server_changes_on_c AS server, COUNT(bugs.id) AS hotfixes
query:  bugs_cstm.direct_server_changes_on_c IS NOT NULL
        AND bugs_cstm.direct_server_changes_on_c <> ''
        GROUP BY bugs_cstm.direct_server_changes_on_c
# verified: DB Server 973, Application Server 896, app_job 416,
#           App_Db 106, Job Server 56, All 26
```

---

Now regenerate every query in this conversation against these rules, and for
each one state which rule it previously violated.
