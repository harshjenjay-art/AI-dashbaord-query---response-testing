# Sanjay v3.29 — Master Prompt for Claude Code
**Version:** v1.2
**Date:** 21 Aug 2026
**Changelog v1.1 → v1.2:** New §8A added covering report rendering. Report renders as a dashboard-shaped screen with title + period in the header, tables in an auto-flowing grid grouped by aspect (narrow tables pair up, wide tables full-width), chat modification box below, and all queries collapsed under a single toggle at the bottom. `ReportMetric` gains `layout_hint` and `aspect_group` fields so the report definition drives layout. Corresponding v3.31 rule added.
**Changelog v1.0 → v1.1:** §8 rewritten. Modifications now happen in the same report (not spawning a new one), cover all metric changes (not just parameters), evolve the report title with a parenthetical, and use a soft-limit prompt only when all original metrics have been removed. §8.2 replaces the earlier "scope expansion = different report" logic with a related-vs-different aspect check that only prompts when the requested metric belongs to a different aspect.
**For:** Claude Code inside `harshjenjay-art/AI-dashbaord-query---response-testing`
**Supersedes:** Parts of v3.21–v3.28. Rules below take precedence where they conflict.
**Do not delete existing rules.** Mark superseded ones as corrected, per §11 discipline.

---

## 0 · WHY THIS CHANGE EXISTS

Current tool asks too many questions before showing anything. Users pick a role, get a report suggestion, then walk through a B-C-A parameter ladder (period, stages, deal types, products, statuses, sources, thresholds…) before a single number appears. That was correct for accuracy in Phase 1. It is now the biggest friction point.

The new rule: **do the thinking upfront, show the answer, let the user modify by chat if they want changes.**

This is not a relaxation of the "never assume anything that changes a number" principle. It is a change in **where** the assumption is surfaced. Assumptions used to be surfaced as questions before the report. They are now surfaced as **explicit, visible defaults inside the report description** — with a chat modification path.

Also new: **suggestions must be fixed-shape and self-contained.** A suggestion is a promise of exactly what the user will see. Loss Analysis must show loss data, not drift into pipeline or velocity. This is enforced by the report definition, not by the model.

Also new: **the bottom two suggestions are unknown-unknowns** — facts the AI finds by looking at the actual CRM data for this role, not by pattern-matching to a catalog.

---

## 1 · THE NEW FLOW (WHAT TO BUILD)

```
User opens Sanjay
    │
    ▼
Role screen (Director / Manager / Executive) + Department (Sales)
    │
    ▼
┌─────────────────────────────────────────────────────────┐
│  Suggestion screen                                       │
│                                                          │
│  ● 3 fixed core reports for this role                    │
│  ● 2 unknown-unknown reports mined from live CRM data    │
│                                                          │
│  Each card shows:                                        │
│  ─ Report name                                           │
│  ─ Business question (one line)                          │
│  ─ "You will see:" — 4-5 specific metrics, no more       │
│  ─ Default period (visible, editable via chat)           │
│                                                          │
│  [text box] "Or ask a question…"                         │
└─────────────────────────────────────────────────────────┘
    │
    ├── User clicks a suggestion ──────────────┐
    │                                          │
    ├── User types a question ─────────┐       │
    │                                  │       │
    │              ┌───────────────────▼─────┐ │
    │              │  Router:                │ │
    │              │  Map to closest         │ │
    │              │  suggestion.            │ │
    │              │  If clear match → use   │ │
    │              │  it. If ambiguous       │ │
    │              │  period-wise → ask      │ │
    │              │  period ONLY.           │ │
    │              │  If nothing fits → build│ │
    │              │  custom (rare path).    │ │
    │              └───────────────────┬─────┘ │
    │                                  │       │
    └──────────────────┬───────────────┘       │
                       │                       │
                       ▼                       │
        ┌──────────────────────────────────────▼──┐
        │  Report generation (existing path)      │
        │  ● Fixed metric bundle for this report  │
        │  ● Verified SQL → fire → tables         │
        │  ● NO parameter card, NO confirmation   │
        └──────────────────┬──────────────────────┘
                           │
                           ▼
        ┌─────────────────────────────────────────┐
        │  Result screen                          │
        │                                         │
        │  Header: report name + defaults used    │
        │  ("Q3 FY26 · All products · Won deals   │
        │   count as Closed Won only")            │
        │                                         │
        │  Tables (titled, one after another)     │
        │                                         │
        │  Chat box: "Change anything? Ask below" │
        └──────────────────┬──────────────────────┘
                           │
                           ▼
        ┌─────────────────────────────────────────┐
        │  Chat modification loop                 │
        │  ● Change period                        │
        │  ● Drop / add a table                   │
        │  ● Change a filter                      │
        │  ● Cut by different grain               │
        │  Each change → re-fire only affected    │
        │  queries, re-render tables in place     │
        └─────────────────────────────────────────┘
```

---

## 2 · THE FIVE SUGGESTIONS PER ROLE

Every role screen shows exactly **5 suggestion cards**. Structure is fixed:

- **Top 3:** Core reports covering the main aspects of the role's job.
- **Bottom 2:** Unknown-unknown facts mined from live CRM data at page-load time.

### 2.1 Top 3 — Fixed core reports

Each of the 3 core reports must:
1. Be **different from the others** — no overlapping metrics between reports.
2. Cover a **distinct aspect** of the role's job (see §3 for the aspect map).
3. Have a **fixed metric bundle** — the report definition dictates the metrics; the AI does not add or remove.
4. Be **self-contained** — a report titled "Loss Analysis" shows loss data. It does not drift into pipeline or velocity. If a related metric is genuinely needed for context, it belongs in a different suggestion.

### 2.2 Bottom 2 — Unknown-unknowns from live data

At role-selection time, Sanjay runs a background query set on the CRM to find 2 patterns worth surfacing that a human wouldn't have thought to ask for. Examples:

- Director: *"3 accounts contribute 47% of Sangam CRM revenue — concentration risk climbing"*
- Manager: *"Frenil's win rate on Sanchay deals dropped from 71% to 34% this quarter — worth a look"*
- Executive: *"2 of your active accounts have 60+ day gaps in touch and both have renewals in the next 90 days"*

**Rules for unknown-unknowns:**
- Must be **factually true** — computed live from CRM data, not made up by the model.
- Must be **role-relevant** — Director gets business-level facts, Manager gets team-level facts, Executive gets book-level facts.
- Must be **actionable or interesting** — not "you had 23 deals last month" (a report metric).
- Each unknown-unknown IS a suggestion — clicking it opens a report showing the underlying data plus the immediate context needed to act on it.

---

## 3 · THE ASPECT MAP — WHAT EACH ROLE'S TOP 3 MUST COVER

Each role has 3 core aspects that the top 3 suggestions must cover — one report per aspect. This enforces non-overlap.

### Director / MD
| Aspect | Report | The 4-5 metrics (fixed bundle) |
|---|---|---|
| **What we closed and which way it's going** | Closed Business & Growth | Won revenue by month · Won revenue by product · Won revenue by deal kind (New/Renewal/Additional Users) · YoY growth % vs same period last year · New account acquisition count |
| **What's still open and can it cover the quarter** | Pipeline Health | Open pipeline by stage (count + value) · Open pipeline by close month · Weighted pipeline (×82% win rate) · Deals past expected close date · Deals with no update in 30+ days |
| **What's at risk in the book** | Risk & Renewals | Contracts expiring in 30/60/90 days · Mid-term contract churn (status='Discontinued') · Won then refunded (sales_stage='Won_Discontinued') · Overdue renewal opps (opportunity_type='Renewal' past close date) · Renewal win rate vs new-business win rate |

### Sales Manager
| Aspect | Report | The 4-5 metrics (fixed bundle) |
|---|---|---|
| **What the team closed** | Team Performance | Won revenue by rep · Win rate by rep · Avg deal size by rep · Deals closed this quarter by rep · Rep-wise activity signal (deals moved forward last 14 days) |
| **What's in play right now** | Live Pipeline & Follow-ups | Open pipeline by rep · Leads in New/Assigned by rep · Leads sitting >15 days without action · Deals with no update in 14+ days · Deals with expected close this month by rep |
| **What's going wrong or right (patterns)** | Win/Loss Analysis | Win/loss ratio for period · Loss reasons ranked (No Need dominates) · Win rate by lead source · Win rate by product · Won-then-refunded count (post-win churn) |

### Sales Executive
| Aspect | Report | The 4-5 metrics (fixed bundle) |
|---|---|---|
| **Deals to push** | Deals To Close This Quarter | Open deals with expected close this quarter · Deals past their expected close date · Deals in Negotiation Review stage · Deals not updated in 14+ days · High-value open deals (top 25% by amount) |
| **Leads to work** | Leads Waiting To Be Worked | Leads in New/Assigned status · Leads by source · Partner-referred leads (lead_source='Partner') · Lead age (days since created) · Product interest (product_sub_category) |
| **Renewals coming up** | Renewals Due & At Risk | Contracts expiring in 30/60/90 days · Contract value + user count (no_of_user_c) · Overdue renewal opportunities · Days since last touch on renewal accounts · Cross-sell opportunity flag (single-product accounts) |

**Rule for the report author (Claude Code):** these metric bundles are the source of truth. When defining each report in code:
1. The metric list is **closed**. Do not add "just one more useful thing."
2. Each metric maps to a specific query (or one query with multiple grain cuts).
3. Every metric must be backed by verified CRM fields (§5).
4. If a metric can't be built with available fields, drop it and flag it — never fake it.

---

## 4 · THE ROUTER — FREE-TEXT QUESTION HANDLING

When the user types a question instead of clicking a card:

```
User types: "how many leads did Frenil convert last month"
    │
    ▼
Router (Sonnet is fine — this is a classification job):
    1. Extract intent (leads · conversion · rep-name · time-period)
    2. Compare against the 5 suggestions for this role
    3. Score match confidence
    │
    ▼
┌─── Clear match (>0.75) ───┐   ┌── Ambiguous match ──┐   ┌── No match ──┐
│                           │   │                     │   │              │
│ Use the matched           │   │ Ask ONE clarifier   │   │ Build custom │
│ suggestion.               │   │ (period only, if    │   │ report using │
│ Apply the specific        │   │ that's the missing  │   │ existing SQL │
│ filter the user           │   │ piece — never       │   │ generation   │
│ mentioned                 │   │ anything else).     │   │ path.        │
│ (e.g., filter to Frenil,  │   │                     │   │              │
│ filter to last month).    │   │ Otherwise show the  │   │              │
│                           │   │ 2 closest cards to  │   │              │
│                           │   │ pick from.          │   │              │
└─────────────┬─────────────┘   └──────────┬──────────┘   └──────┬───────┘
              │                            │                     │
              └────────────────────────────┴─────────────────────┘
                                     │
                                     ▼
                          Generate → Fire → Show tables
                          (no parameter card, no B-C-A ladder)
```

### 4.1 Rules for the router

- **Only one clarifier is allowed, and only for period.** All other parameters use defaults and are stated in the header.
- **Never ask about stages, deal types, products, statuses, sources, thresholds upfront.** The user modifies these via chat after seeing the report.
- **Never ask "did you mean X or Y?" for more than 2 options.** If 3+ options fit, show them as suggestion cards instead of a question.
- **Never guess a specific value the user didn't say.** If the user says "leads" without a status, default to "all statuses" and state it in the header. Don't silently filter to Converted.
- **A rep name in the question filters to that rep.** Never ask "which rep" if a name is present.
- **A time phrase in the question sets the period.** "Last month" = last calendar month. "This quarter" = current FY quarter. Never ask if a time phrase is present.

### 4.2 Custom report path (rare)

Only trigger this if no suggestion matches even loosely. Uses the existing SQL generation path from `bca.py`. Same rules apply: defaults visible in header, chat modification afterwards.

---

## 5 · METRIC-TO-FIELD ENFORCEMENT

Every metric in every report definition must map to verified CRM fields before it ships. Enforce in code.

### 5.1 Verification function (build this)

```python
# In app/report_definitions.py (new file)

@dataclass
class ReportMetric:
    label: str                  # "Won revenue by product"
    query_type: str             # "grouped_sum" | "count" | "ratio" | etc.
    base_table: str             # "opportunities"
    fields_needed: list[str]    # ["amount", "sales_stage", "product_sub_category"]
    filters: dict               # {"sales_stage": ["Closed Won"], "closed_date": "@period"}
    group_by: str | None        # "product_sub_category" or None
    joins: list[str]            # ["account_opportunity"] if needed

@dataclass
class Report:
    id: str                     # "D_CLOSED_BUSINESS"
    name: str                   # "Closed Business & Growth"
    aspect: str                 # "closed_business"
    role: str                   # "director"
    question: str               # "What we closed and which way it's going"
    metrics: list[ReportMetric] # exactly 4-5 metrics
    default_period: str         # "current_quarter"

def validate_report(report: Report, schema_index) -> list[str]:
    """
    Returns list of errors. Report ships only if list is empty.
    Called at server startup.
    """
    errors = []
    for m in report.metrics:
        # 1. Base table must exist
        if m.base_table not in schema_index.tables:
            errors.append(f"{report.id}/{m.label}: table {m.base_table} not in schema")
            continue
        # 2. Every field must exist on that table (or via named join)
        for f in m.fields_needed:
            if not schema_index.field_exists(m.base_table, f, joins=m.joins):
                errors.append(f"{report.id}/{m.label}: field {f} not found")
        # 3. Every filter value must be a valid enum value or a variable (@period, @me)
        for field, values in m.filters.items():
            if isinstance(values, list):
                for v in values:
                    if not v.startswith("@") and not schema_index.enum_value_exists(m.base_table, field, v):
                        errors.append(f"{report.id}/{m.label}: value {v!r} not in {field} enum")
        # 4. Group-by field must exist and be groupable
        if m.group_by and not schema_index.field_exists(m.base_table, m.group_by, joins=m.joins):
            errors.append(f"{report.id}/{m.label}: group_by {m.group_by} not found")
    return errors

# At server startup:
for report in ALL_REPORTS:
    errors = validate_report(report, schema_index)
    if errors:
        raise RuntimeError(f"Report {report.id} failed validation:\n" + "\n".join(errors))
```

**Why:** if a metric references a field that doesn't exist, or an enum value that isn't real, the server refuses to start. This is the "never assume, verify against schema" principle applied at report-definition time, not query-fire time.

### 5.2 The metric bundles map to fields as follows

Below is the mapping. Claude Code must implement each as a `ReportMetric` with these exact fields. All fields verified against `schema_index.py`.

**D_CLOSED_BUSINESS — Director · Closed Business & Growth**
1. Won revenue by month → `opportunities`: SUM(amount), GROUP BY MONTH(closed_date), WHERE sales_stage='Closed Won'
2. Won revenue by product → `opportunities`: SUM(amount), GROUP BY product_sub_category, WHERE sales_stage='Closed Won'
3. Won revenue by deal kind → `opportunities`: SUM(amount), GROUP BY opportunity_type, WHERE sales_stage='Closed Won'
4. YoY growth % → `opportunities`: two SUM(amount) — this period vs same period last year — divide via reciprocal (no `*` allowed)
5. New account count → `accounts`: COUNT(id), WHERE created_at within period

**D_PIPELINE — Director · Pipeline Health**
1. Open pipeline by stage → `opportunities`: COUNT(id), SUM(amount), GROUP BY sales_stage, WHERE sales_stage NOT IN ('Closed Won','Closed Lost','Won_Discontinued')
2. Open pipeline by close month → `opportunities`: SUM(amount), GROUP BY MONTH(expected_closed_date), WHERE stage open
3. Weighted pipeline → derived: SUM(amount) / (1/0.82) — apply reciprocal, no `*`
4. Overdue deals → `opportunities`: COUNT(id), SUM(amount), WHERE expected_closed_date < CURRENT_DATE AND stage open
5. Stale deals → `opportunities`: COUNT(id), SUM(amount), WHERE updated_at < CURRENT_DATE - INTERVAL 30 DAY AND stage open

**D_RISK — Director · Risk & Renewals**
1. Contracts expiring 30/60/90 → `contracts`: COUNT(id), SUM via `contracts_cstm.no_of_user_c` bucketed by DATEDIFF(end_date, CURRENT_DATE), WHERE status='Active'
2. Mid-term contract churn → `contracts`: COUNT(id), WHERE status='Discontinued', GROUP BY month of updated_at
3. Won-then-refunded → `opportunities`: COUNT(id), SUM(amount), WHERE sales_stage='Won_Discontinued'
4. Overdue renewal opps → `opportunities`: COUNT(id), SUM(amount), WHERE opportunity_type='Renewal' AND expected_closed_date < CURRENT_DATE AND stage open
5. Renewal vs New win rate → `opportunities`: two ratios via reciprocal, GROUP BY opportunity_type, WHERE sales_stage IN ('Closed Won','Closed Lost')

**M_TEAM_PERF — Manager · Team Performance**
1. Won revenue by rep → `opportunities` + `users`: SUM(amount), GROUP BY assigned_user_id, join users for name
2. Win rate by rep → `opportunities` + `users`: reciprocal-based ratio, GROUP BY assigned_user_id, WHERE sales_stage IN closed
3. Avg deal size by rep → `opportunities` + `users`: SUM(amount) / COUNT(id) via reciprocal, GROUP BY assigned_user_id, WHERE sales_stage='Closed Won'
4. Deals closed this quarter → `opportunities` + `users`: COUNT(id), GROUP BY assigned_user_id, WHERE sales_stage='Closed Won' AND closed_date in quarter
5. Deals moved forward last 14 days → `opportunities` + `users`: COUNT(id), GROUP BY assigned_user_id, WHERE updated_at > CURRENT_DATE - 14 DAY AND stage NOT IN closed
   *(Note: this is a proxy. If audit table `opportunities_audit` shows stage changes, prefer it. `bca.py` already handles audit routing.)*

**M_LIVE_PIPELINE — Manager · Live Pipeline & Follow-ups**
1. Open pipeline by rep → `opportunities` + `users`: SUM(amount), GROUP BY assigned_user_id, WHERE stage open
2. Leads in New/Assigned by rep → `leads` + `users`: COUNT(id), GROUP BY assigned_user_id, WHERE status IN ('New','Assigned')
3. Leads sitting >15 days without action → `leads` + `users`: COUNT(id), GROUP BY assigned_user_id, WHERE status IN ('New','Assigned') AND updated_at < CURRENT_DATE - 15 DAY
4. Stale deals (14+ days) → `opportunities` + `users`: COUNT(id), GROUP BY assigned_user_id, WHERE updated_at < CURRENT_DATE - 14 DAY AND stage open
5. Deals with expected close this month → `opportunities` + `users`: COUNT(id), SUM(amount), GROUP BY assigned_user_id, WHERE MONTH(expected_closed_date) = current AND stage open

**M_WIN_LOSS — Manager · Win/Loss Analysis**
1. Win/loss ratio for period → `opportunities`: COUNT split by sales_stage, WHERE sales_stage IN ('Closed Won','Closed Lost')
2. Loss reasons ranked → `opportunities`: COUNT(id), GROUP BY lost_reason, WHERE sales_stage='Closed Lost'
3. Win rate by lead source → `opportunities`: reciprocal-based ratio, GROUP BY lead_source, WHERE sales_stage IN closed
4. Win rate by product → `opportunities`: reciprocal-based ratio, GROUP BY product_sub_category, WHERE sales_stage IN closed
5. Won-then-refunded count → `opportunities`: COUNT(id), SUM(amount), WHERE sales_stage='Won_Discontinued', GROUP BY MONTH(closed_date)

**E_DEALS_TO_CLOSE — Executive · Deals To Close This Quarter**
1. Open deals expected close this quarter → `opportunities` + `accounts` via `account_opportunity`: list of deals with account name, amount, expected_closed_date, sales_stage, WHERE expected_closed_date within quarter AND stage open
2. Deals past expected close date → same base, WHERE expected_closed_date < CURRENT_DATE AND stage open
3. Deals in Negotiation Review → same base, WHERE sales_stage='Negotiation/Review'
4. Deals not updated 14+ days → same base, WHERE updated_at < CURRENT_DATE - 14 DAY AND stage open
5. High-value open deals (top 25%) → same base, WHERE stage open, ORDER BY amount DESC, LIMIT to top quartile
   *(Note: no `@me` filter by default — "Executive" is a role, not a person, per 20 Aug ruling. If user names themselves, filter through assigned_user_id.)*

**E_LEADS_TO_WORK — Executive · Leads Waiting To Be Worked**
1. Leads in New/Assigned → `leads` + `leads_cstm`: list with lead name, source, age (DATEDIFF), status
2. Leads by source → `leads`: COUNT(id), GROUP BY lead_source, WHERE status IN ('New','Assigned')
3. Partner-referred leads → `leads` + `leads_cstm`: list with partner_name_c, WHERE lead_source='Partner' AND status IN ('New','Assigned')
4. Lead age distribution → `leads`: COUNT(id), bucketed by DATEDIFF(CURRENT_DATE, created_at) into 0-7, 8-15, 16-30, 30+
5. Product interest breakdown → `leads`: COUNT(id), GROUP BY product_sub_category, WHERE status IN ('New','Assigned')

**E_RENEWALS — Executive · Renewals Due & At Risk**
1. Contracts expiring 30/60/90 → `contracts` + `contracts_cstm` + `accounts` via `account_contract`: list with account name, no_of_user_c, end_date, DATEDIFF
2. Contract value + user count → part of above list, shown as columns
3. Overdue renewal opps → `opportunities` + `accounts` via pivot: list, WHERE opportunity_type='Renewal' AND expected_closed_date < CURRENT_DATE AND stage open
4. Days since last touch on renewal accounts → derived: MAX(updated_at) on any opp for the account, expressed as DATEDIFF
5. Cross-sell flag → `accounts`: flag accounts with only one product across their opportunity history (single distinct product_sub_category)

---

## 6 · UNKNOWN-UNKNOWN GENERATION

The bottom 2 suggestion cards are generated fresh each time the role screen loads. They are not from a catalog.

### 6.1 What qualifies as an unknown-unknown

A fact that is:
- **True** — computed from live CRM data, verified at fetch time
- **Non-obvious** — not something the user would think to ask for
- **Role-relevant** — same rules as the aspect map (Director = business level, Manager = team level, Executive = book level)
- **Actionable or insight-shaped** — something the user can do about it, or a pattern worth knowing

**Not qualified:** raw metric readings ("you closed ₹5 crore last quarter"), routine status ("renewals are due next month"), generic industry facts.

### 6.2 How to generate them

Build a set of **candidate pattern detectors** in code — small, cheap queries that look for specific patterns. Each returns either a fact or nothing. Pick the 2 most interesting facts to surface.

Example detectors (implement as small functions in `app/unknown_unknowns.py`):

**For Director:**
- `detect_revenue_concentration()` — if top N accounts contribute >X% of a product's revenue, flag it
- `detect_product_growth_reversal()` — if a product was growing MoM for 3 months and just dropped, flag it
- `detect_source_efficiency_shift()` — if a lead source's conversion rate moved >X pp vs its 6m average, flag it
- `detect_partner_dead_channel()` — if a partner sent >N leads in period with zero conversions, flag it
- `detect_renewal_slippage_pattern()` — if renewal opps are being closed later than they were 6 months ago on average, flag it

**For Manager:**
- `detect_rep_win_rate_drop()` — if a rep's win rate on a specific product dropped >X pp vs their 6m average, flag it
- `detect_leads_rotting_by_source()` — if leads from a specific source consistently sit >15 days before touch, flag it
- `detect_stage_bottleneck()` — if avg dwell time in one stage climbed >X% vs 6m baseline, flag it
- `detect_lost_reason_spike()` — if a specific lost_reason grew from <10% to >20% of losses in one month, flag it

**For Executive:**
- `detect_silent_active_accounts()` — accounts with active contracts and no touch in 60+ days
- `detect_renewal_cross_sell_opportunity()` — renewal accounts on only one product with matching profile for a second product
- `detect_lead_partner_urgency()` — Partner-referred leads sitting untouched (partner is expecting an update)

### 6.3 Ranking rule

Score each detected fact by:
- **Magnitude** — how big the number is relative to baseline
- **Recency** — did this shift happen recently?
- **Actionability** — can the user do something specific?

Pick the top 2. If fewer than 2 qualify (unusual), fall back to a 4th and 5th core report from the catalog (§7).

### 6.4 The unknown-unknown card

Each unknown-unknown becomes a suggestion card with:
- **A short insight line** as the card title (not a generic report name)
- **The role's aspect it fits under**
- **"You will see:"** a 3-4 metric mini-bundle that surfaces the underlying data + immediate context

Example card:

```
┌─────────────────────────────────────────────────┐
│ UNKNOWN-UNKNOWN                                  │
│                                                  │
│ 3 accounts contribute 47% of Sangam CRM revenue │
│                                                  │
│ You will see:                                    │
│  ─ Top 5 Sangam CRM accounts by revenue         │
│  ─ Their revenue share of total Sangam CRM      │
│  ─ Contract status and renewal dates            │
│  ─ Days since last touch                        │
│                                                  │
│ Period: last 12 months                           │
└─────────────────────────────────────────────────┘
```

Clicking generates a real report with those 3-4 metrics.

---

## 7 · REPORT DEFINITION FILE

Create `app/report_definitions.py`. Put all 9 core reports (3 per role × 3 roles) in it as `Report` objects. Do not scatter them across files. Validation runs at startup.

Add `app/unknown_unknowns.py` for pattern detectors. Each detector is a function returning `Optional[UnknownFact]`.

`views.py` currently proposes reports. It becomes a thin layer: for a role, return the 3 core reports + the top 2 detected unknown-unknowns.

---

## 8 · CHAT MODIFICATION LOOP

After the report renders, the user sees a chat box: *"Change anything? Ask below."*

**The core principle: modifications happen IN the same report.** Same page, same context, tables update in place. The user is having a conversation with one report — not spinning up a new one every time they tweak something. A modification changes the report's runtime definition; it does not create a new report.

### 8.1 What the modification loop handles

Modifications span **five categories** — every parameter and every metric of the report is modifiable in the same conversation:

**Period changes**
- "show me last quarter instead" → update period, re-fire all queries

**Filter changes** (add / remove / narrow / broaden)
- "just Frenil's numbers" → apply `assigned_user_id` filter, re-fire
- "only Tally deals" → apply `product_sub_category='tallycloud'` filter, re-fire
- "exclude On Hold deals" → add stage exclusion, re-fire
- "remove the product filter" → drop the filter, re-fire

**Grain changes** (change what a table is grouped by)
- "show the revenue table by region instead of by product" → change `GROUP BY` on that metric, re-fire it
- "cut the pipeline table by rep" → change `GROUP BY`, re-fire

**Table-level actions** (add / drop / reorder)
- "hide the by-stage table" → remove from render, no re-fire
- "drop the loss reasons table" → remove from render
- "add lead source breakdown" → this is a **metric addition** (see below)

**Metric changes** (add / remove / swap)
- "also show me win rate by product" → add a new metric to the current report
- "add lost reason breakdown" → add a new metric
- "swap the by-month table for a by-rep table" → remove one metric, add another
- "drop the weighted pipeline metric" → remove a metric

Every one of these happens in the **same report**. Same page. Same title (see §8.3 for how the title evolves). Modification changes the report's runtime `metrics` list, filters, or grain — it does not create a new report.

### 8.2 The related-vs-different check

Two kinds of "add a metric" requests exist and must be handled differently:

**Kind A: Related to the current report's aspect.**
- Current report: Win/Loss Analysis (aspect: patterns of winning and losing)
- User asks: "add win rate by industry"
- **Action:** add the metric, no confirmation needed. Industry-cut win rate belongs in Win/Loss Analysis.

**Kind B: Genuinely belongs to a different aspect.**
- Current report: Deals To Close This Quarter (aspect: deals worklist)
- User asks: "now show me contract churn rate"
- **Action:** ask before adding. Contract churn belongs to Risk & Renewals, not to a deals worklist.

The ask, when needed, is one line:

> "That's more of a Risk & Renewals topic. Do you want to add it to this report anyway, or switch to Risk & Renewals?"

**Options presented:** `[Add here]` `[Switch to Risk & Renewals]`

**Rules for the check:**
- Only ask when the requested metric's aspect is different from the current report's aspect (see §3 aspect map)
- If aspect matches → add silently
- If ambiguous → default to adding, don't ask (avoid question fatigue)
- The user can always undo via "drop that metric" or "reset to default"

### 8.3 The evolving title

When the report is modified, the title updates to reflect the change. The base name stays; a parenthetical describes the modification.

**Examples:**
- Start: "Win/Loss Analysis · Q3 FY26"
- After "add source breakdown" → "Win/Loss Analysis (with source breakdown) · Q3 FY26"
- After "just Frenil's numbers" → "Win/Loss Analysis (Frenil) · Q3 FY26"
- After "last quarter instead" → "Win/Loss Analysis (Frenil) · Q2 FY26"
- After "add contract churn" (from switch prompt: user chose Add here) → "Win/Loss Analysis (Frenil, +contract churn) · Q2 FY26"

**Title rules:**
- Base name from the original report definition never changes
- Modifications listed in parentheses, comma-separated, in the order applied
- Period always shown after the base name / modifications, prefixed with " · "
- Filters described in short form (`Frenil` not `assigned_user_id=Frenil`)
- Added metrics prefixed with `+`, dropped metrics prefixed with `−`
- Grain changes described as `by X` (e.g., "by region")

**Why the parenthetical, not a new name:** the user needs to remember they're still on Win/Loss Analysis — the modifications are stacked on top, not a replacement. If they want to reset, they know what the base is.

### 8.4 Soft limit — when modification has replaced the report

Every modification is tracked in state. The system watches for one threshold:

**Trigger:** the modification history has removed **all original metrics** from the report bundle (i.e., zero metrics from the source `Report.metrics` list remain).

**Action:** the tool prompts once:

> "You've changed every metric from the original Win/Loss Analysis. This is now a different report. Do you want to save it as a custom report, or keep going?"
>
> `[Save as custom]` `[Keep going]` `[Reset to default]`

**Rules:**
- Only triggers on **zero original metrics remaining**, not on percentage or count of changes
- Only prompts **once** per session per report — if the user says "keep going", no further prompts
- No hard limit — the user can modify as much as they want
- Reset always available via "back to default" or "reset" chat command

### 8.5 What the modification loop does NOT do

- **Does not switch to a different report silently.** "Now show me pipeline instead" → treat as a new question, run through the router (§4). This is a report switch, not a modification.
- **Does not accept a value that fails schema verification.** "Filter to product 'Xyz'" where Xyz isn't a real enum value → respond with the real values available.
- **Does not add a metric that references a nonexistent field.** All metric additions run through `validate_report()` (§5) before firing.
- **Does not fabricate a metric.** If the requested metric can't be built from available fields, the tool says so and offers the closest thing it can build.

### 8.6 Implementation

The chat message is classified by intent:

| Intent | Action |
|---|---|
| `change_period` | Update period, re-fire all queries |
| `add_filter` | Parse target field + value, verify against schema, re-fire affected queries |
| `remove_filter` | Remove from state, re-fire affected queries |
| `change_grain` | Update `GROUP BY` for one or more metrics, re-fire |
| `drop_table` / `drop_metric` | Remove metric from state, no re-fire needed |
| `add_metric` | Run aspect check (§8.2). If same aspect → add and re-fire. If different aspect → prompt with `[Add here]` / `[Switch]` options. Validate via `validate_report()`. Update title. Check soft limit trigger. |
| `swap_metric` | Combination of drop + add. Same aspect check applies to the add. |
| `reset` | Clear all modifications, restore original `Report.metrics`, refresh title, re-fire |
| `new_report` | Route through §4 router (this is a report switch, not a modification) |
| `unclear` | Ask one clarifier, max one — offer 2 button options where possible |

State for the current report is held in a `ReportState` object:

```python
@dataclass
class ReportState:
    source_report_id: str            # "M_WIN_LOSS"
    source_metrics: list[ReportMetric]   # original bundle — never mutated
    current_metrics: list[ReportMetric]  # mutable — modifications applied here
    active_filters: dict              # {"assigned_user_id": "Frenil_user_id"}
    period: str                       # "Q3_FY26" or explicit date range
    modification_history: list[str]   # ["Frenil", "+contract churn"] — for title + reset
    soft_limit_prompted: bool         # ensures single prompt

    def title(self) -> str: ...       # composed from base + history + period
    def original_metrics_remaining(self) -> int: ...  # for soft limit check
    def apply_modification(self, intent: str, args: dict) -> None: ...
    def reset(self) -> None: ...      # restore from source_metrics
```

Each modification updates `current_metrics`, `active_filters`, `period`, or `modification_history` — then re-fires only the affected queries and re-renders the changed tables in place. The report page stays; only the tables update.

---

## 8A · REPORT RENDERING — DASHBOARD LAYOUT

The report renders as a **dashboard-shaped screen**, not a linear stack of query-then-table blocks. Tables are the answer; queries are the receipt and belong at the bottom.

### 8A.1 The screen structure

```
┌─────────────────────────────────────────────────────────────┐
│  Win/Loss Analysis (Q3 FY26)                                 │
│  Period: 1 Jul 2026 – 30 Sep 2026 · All products · [Modify]  │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│  ┌────────────────────────┐  ┌────────────────────────────┐ │
│  │  Win/Loss ratio         │  │  Loss reasons ranked        │ │
│  │  [table]                │  │  [table]                    │ │
│  └────────────────────────┘  └────────────────────────────┘ │
│                                                              │
│  ┌─────────────────────────────────────────────────────────┐ │
│  │  Win rate by lead source                                 │ │
│  │  [table — wide, full-width]                              │ │
│  └─────────────────────────────────────────────────────────┘ │
│                                                              │
│  ┌────────────────────────┐  ┌────────────────────────────┐ │
│  │  Win rate by product    │  │  Won-then-refunded count    │ │
│  │  [table]                │  │  [table]                    │ │
│  └────────────────────────┘  └────────────────────────────┘ │
│                                                              │
├─────────────────────────────────────────────────────────────┤
│  Chat: "Change anything? Ask below…"                         │
│  [input]                                                     │
├─────────────────────────────────────────────────────────────┤
│  ▸ Show queries (5)                    ← collapsed by default│
└─────────────────────────────────────────────────────────────┘
```

Three zones, in this order:

1. **Header** — report title, period in brackets, one-line default summary, `[Modify]` shortcut
2. **Dashboard body** — tables laid out in a responsive grid (see §8A.3)
3. **Chat box** — the modification loop from §8
4. **Queries footer** — collapsed by default, one toggle to reveal all queries for the current report state

### 8A.2 The header

**Title format:**
```
[Base report name] ([modifications, comma-separated]) ([period in short form])
```

**Examples:**
- `Win/Loss Analysis (Q3 FY26)`
- `Win/Loss Analysis (Frenil) (Q3 FY26)`
- `Win/Loss Analysis (Frenil, +contract churn) (Q2 FY26)`

Period always in the **last** bracket. Modifications in the middle bracket if any exist. Base name never changes (per §8.3 title rules).

**Sub-line under the title:**
```
Period: [full date range] · [applied defaults in short form] · [Modify]
```

Example:
```
Period: 1 Jul 2026 – 30 Sep 2026 · All products · Closed Won only · [Modify]
```

The sub-line makes every default visible so the user knows what was assumed. `[Modify]` is a shortcut to focus the chat input.

### 8A.3 The dashboard body — layout rules

Tables are placed in an **auto-flowing responsive grid**. Layout is decided by table width, not by manual pairing:

- **Wide tables** (>6 columns, or containing long text like account names / lead names / detailed rows) → **full-width row**
- **Narrow tables** (≤6 columns and short-form data like counts, sums, ratios by a single grain) → **side-by-side, 2 per row**
- On mobile (< 768px) → **all tables stack full-width**, no pairing

**How Claude Code decides width per table:**

Each `ReportMetric` in the report definition carries a `layout_hint`:

```python
@dataclass
class ReportMetric:
    label: str
    query_type: str
    base_table: str
    fields_needed: list[str]
    filters: dict
    group_by: str | None
    joins: list[str]
    layout_hint: str = "auto"    # "auto" | "wide" | "narrow"
    aspect_group: str | None = None  # optional grouping key for related metrics
```

- `"auto"` — the renderer inspects the result: >6 columns or row count >20 → wide; else narrow. This is the default.
- `"wide"` — force full-width. Use for list-shaped tables (e.g., "Overdue deals with account names").
- `"narrow"` — force half-width. Use for count/summary tables (e.g., "Win/loss ratio").

**Aspect grouping (optional):**

When metrics belong to the same aspect within a report, they can be tagged with the same `aspect_group` string. Metrics sharing an `aspect_group` are rendered as a **contiguous block** — the renderer places them next to each other (or in the same 2-column row when both are narrow) before flowing to the next group.

Example — Win/Loss Analysis metric definitions:

```python
metrics = [
    ReportMetric(label="Win/loss ratio", ..., layout_hint="narrow", aspect_group="overview"),
    ReportMetric(label="Loss reasons ranked", ..., layout_hint="narrow", aspect_group="overview"),
    ReportMetric(label="Win rate by lead source", ..., layout_hint="wide", aspect_group="cuts"),
    ReportMetric(label="Win rate by product", ..., layout_hint="narrow", aspect_group="cuts"),
    ReportMetric(label="Won-then-refunded count", ..., layout_hint="narrow", aspect_group="cuts"),
]
```

Rendered as:
```
[Win/loss ratio]         [Loss reasons ranked]      ← "overview" group, 2 narrow together
[Win rate by lead source (full width)]              ← "cuts" group starts, this one wide
[Win rate by product]    [Won-then-refunded count]  ← "cuts" group continues, 2 narrow
```

**Rules:**
- Report definitions **should** specify `aspect_group` where metrics logically belong together. If not specified, tables flow in metric-list order under the auto rule.
- The renderer respects group order — never interleaves groups.
- Within a group: narrow tables pair up, wide tables take full width, break to next row only when a wide table appears or the row is full.

### 8A.4 The table itself

Every table has:
- **Title** (metric label from `ReportMetric.label`)
- **Column headers** (CRM-speak from `labels.py`, not database column names)
- **Rows** (data, with Indian money formatting from §9 of the handover)
- **A row count footer** if >10 rows ("Showing 10 of 47 · [Show all]")

The current build already does most of this — no changes to `labels.py`, money formatting, or headers. What changes is only the **layout container** around the tables.

### 8A.5 The queries footer

All queries fired for the current report state are hidden by default under **one** toggle at the bottom:

```
▸ Show queries (5)
```

When expanded:

```
▾ Hide queries (5)

  ┌─ 1. Win/loss ratio ─────────────────────────────────────┐
  │  SELECT sales_stage, COUNT(id) FROM opportunities ...   │
  │  ⏱ 1.2s · ✓ verified                                   │
  └─────────────────────────────────────────────────────────┘

  ┌─ 2. Loss reasons ranked ────────────────────────────────┐
  │  ...                                                    │
  └─────────────────────────────────────────────────────────┘

  ... etc
```

Each query card shows:
- The metric label (so the user knows which table this query produced)
- The SQL as fired
- Time taken + verified badge (from the existing `sql_verify.py` layer)

**Rules for the footer:**
- **One toggle** for all queries. Not one toggle per query.
- **Collapsed by default.** Every report load starts with queries hidden.
- **Follows the current state.** After a modification, the footer shows the re-fired queries — not stale ones from the previous state.
- **Copy button per query** so the user can grab any SQL for their own use.

### 8A.6 What this replaces in the current UI

The current build renders each metric block as: query pane → table pane → next query pane → next table pane, top to bottom. Everything visible from the start.

This changes to:
- **All tables visible in the dashboard grid** (top)
- **All queries collapsed at the bottom** (footer)

Users who never want to see queries never see them. Users who want the receipt always know where to find it.

### 8A.7 Implementation

New file / new sections:

- `app/static/index.html` — update the report render section:
  - Header component (title + period + defaults line + Modify shortcut)
  - Dashboard grid component (CSS grid with auto-fit rules per §8A.3)
  - Chat input (already exists — position between grid and footer)
  - Queries footer component with single toggle

- `app/report_definitions.py` — extend `ReportMetric` with `layout_hint` and `aspect_group` fields (§8A.3)

- `app/server.py` — the report render payload now returns:
  ```json
  {
    "title": "Win/Loss Analysis",
    "modifications": ["Frenil"],
    "period_label": "Q3 FY26",
    "period_full": "1 Jul 2026 – 30 Sep 2026",
    "defaults_summary": "All products · Closed Won only",
    "grid": [
      {
        "aspect_group": "overview",
        "tables": [
          {"label": "Win/loss ratio", "layout": "narrow", "columns": [...], "rows": [...]},
          {"label": "Loss reasons ranked", "layout": "narrow", "columns": [...], "rows": [...]}
        ]
      },
      ...
    ],
    "queries": [
      {"label": "Win/loss ratio", "sql": "...", "time_ms": 1234, "verified": true},
      ...
    ]
  }
  ```

- CSS: use `display: grid; grid-template-columns: repeat(auto-fit, minmax(400px, 1fr));` for narrow tables, `grid-column: 1 / -1;` for wide tables. Media query for mobile stacks everything.

### 8A.8 What stays unchanged

- Every existing formatting rule from §9 of the handover (Indian money, COUNT-is-a-count, CRM-speak headers, right-aligned numbers)
- Every existing rule about what a table shows (§7 of the handover — parameters, verified values, no bare "all time")
- The chat modification loop (§8 of this doc)
- The report generation path (§5 of this doc — metric bundles, schema validation)

Only the rendering layer changes.

---

## 9 · WHAT'S PRESERVED FROM THE CURRENT BUILD

Don't rewrite what's working. Keep:

- `schema_index.py` — verified schema (already the source of truth)
- `sql_verify.py` — schema-as-judge, still runs on every SQL before firing
- `count_fix.py` — COUNT sanitisation
- `crm_client.py` — auth, retry, page size
- `labels.py` — Indian money, dates, headers-speak-CRM
- `periods.py` — Indian FY, business windows
- `combine.py` — merging fan-out results
- `resolve.py` — user id ↔ name
- `roles.py` — role definitions, business context, catalog reference
- `process.py` — sales process from live enum counts
- `grounding.py` — schema block assembly
- `errlog.py`, `querylog.py`, `activity.py` — logging discipline
- `RULE_LOG.md` — never delete

Keep the SQL generation and repair path in `bca.py` for the custom report path (§4.2). What changes: reports no longer walk through the B-C-A clarification ladder by default. That ladder becomes fallback for the rare custom report case.

---

## 10 · WHAT CHANGES IN CODE

New:
- `app/report_definitions.py` — the 9 core reports as `Report` objects with `ReportMetric` bundles
- `app/unknown_unknowns.py` — pattern detectors + ranking
- `app/router.py` — free-text question → suggestion match / clarifier / custom (§4)
- `app/mod_loop.py` — chat modification classifier + executor (§8)
- Validation gate in `server.py` startup — refuse to boot if any report fails schema verification

Changed:
- `views.py` — becomes thin: for role, return 3 core + 2 unknown-unknown
- `server.py` — new route for role selection returning suggestion cards; new route for chat modification; existing report generation route accepts a `Report` object directly instead of walking parameters
- `reports.py` — parameter grounding still used for the custom path (§4.2); removed from the default core-report path
- `bca.py` — B-C-A clarification ladder becomes fallback only (kept for custom path, not run by default)

Removed from default path (but kept in code for custom path):
- Parameter card UI
- Confirmation step before Build
- Multi-question B-C-A walk

---

## 11 · RULES DISCIPLINE

Add these to `RULE_LOG.md` as v3.29. Do not delete v3.21–v3.28.

```
### v3.29 · 21 August 2026 · A suggestion is a promise of specific data

**Trigger:** Users experienced parameter-question fatigue. A suggestion titled
"Loss Analysis" was drifting into pipeline and velocity data because the model
was interpreting the suggestion loosely. Founder ruling: suggestions are fixed
metric bundles, defined in code, not composed by the model.

**Rule [CODE]:** Every core report is a `Report` object with a closed list of
4-5 `ReportMetric`s. The model does not add or remove metrics. Validation
gates server startup — a report with a nonexistent field or invalid enum
value refuses to boot.

**Rule [CODE]:** The role screen shows exactly 5 suggestions — 3 fixed core
reports covering the role's three aspects, 2 unknown-unknowns mined from
live CRM data at page-load.

**Rule [CODE]:** No parameter card before showing data. Defaults are applied
and stated in the report header. User modifies via chat after seeing the
result.

**Rule [MODEL]:** Router asks at most ONE clarifier, and only for period.
All other parameters use defaults. If more than one thing is unclear,
show 2 suggestion cards instead of a question.

**Corrects:** v3.27 (Build means build — no confirmation) — extended: not
just no confirmation, but no parameter card either.

**Kept from:** v3.24 (a report is a bundle of metrics) — the bundle is now
defined in code, not composed at run-time.
```

Also add v3.30 for the modification loop rule:

```
### v3.30 · 21 August 2026 · A report is a conversation, not a series of reports

**Trigger:** First draft of §8 said scope-expanding modifications should be
routed to a different report. Founder correction: modifications happen IN the
same report — every parameter, filter, grain, AND metric is modifiable in
the same conversation. The report evolves; it does not get replaced per change.

**Rule [CODE]:** Every modification updates the same `ReportState` object
and re-fires only affected queries. No new report is created for a
modification. The report page stays; only affected tables re-render.

**Rule [CODE]:** Report title evolves with a parenthetical listing the
modifications applied, in the order applied. Base name never changes so
the user knows what they started from.

**Rule [CODE]:** Adding a metric with a different aspect than the current
report triggers a one-line prompt: `[Add here]` or `[Switch to X]`.
Same-aspect additions happen silently. Aspect defined per §3.

**Rule [CODE]:** Soft limit only. When all original metrics have been
removed, prompt ONCE offering `[Save as custom]`, `[Keep going]`,
`[Reset to default]`. No hard cap.

**Rule [CODE]:** Every metric added via modification runs through
`validate_report()` before firing. A modification cannot introduce a
schema-invalid field.

**Corrects:** v3.29 §8.2 — replaces "scope expansion routes to different
report" with "aspect check offers a choice, then adds here by default."

**Kept from:** v3.24 (a report is a bundle of metrics), v3.29 (metric
bundles are code-defined) — bundles are the starting point; modifications
extend the same bundle rather than composing a new one.
```

Also add v3.31 for the rendering change:

```
### v3.31 · 21 August 2026 · Tables are the answer, queries are the receipt

**Trigger:** Current UI renders queries and tables in a linear stack, top to
bottom, everything visible from the start. Users have to scroll past SQL to
read data. Queries are the working, not the deliverable. Founder ruling:
tables render as a dashboard-shaped screen; all queries collapse to a single
toggle at the bottom.

**Rule [CODE]:** Report screen has three zones in this order:
(1) header — title with period in brackets, defaults sub-line
(2) dashboard grid — tables laid out per §8A.3
(3) chat input for modifications
(4) queries footer — collapsed by default, one toggle for all queries

**Rule [CODE]:** Tables lay out in an auto-flowing responsive grid. Narrow
tables (≤6 cols, short data) pair up side-by-side. Wide tables (>6 cols or
long row content) span full width. On mobile, all tables stack full-width.

**Rule [CODE]:** Layout hints live on the report definition, not decided
by the model. Each `ReportMetric` carries `layout_hint` ('auto' | 'wide' |
'narrow') and optional `aspect_group` (string). Metrics sharing an
`aspect_group` render as a contiguous block. Groups render in order —
never interleaved.

**Rule [CODE]:** One toggle for all queries. Not one per query. Collapsed
by default on every report load. Each query card in the footer shows the
metric label, the SQL as fired, time taken, and a verified badge from
sql_verify.

**Rule [CODE]:** After a modification, the queries footer shows the
re-fired queries — not stale ones from the previous state.

**Kept from:** v3.24 (a report is a bundle of metrics), v3.29 (metric
bundles are code-defined), v3.30 (modifications happen in the same report)
— the rendering layer honors the same bundle, just presents it as a
dashboard instead of a linear list.
```

---

## 12 · TESTING GATE

The existing 51-check end-to-end suite must still pass after this change. Re-run it after implementation. Additional new tests:

- **Role screen returns exactly 5 cards** for each role
- **Top 3 cards are the three aspect reports** for that role
- **Bottom 2 cards are unknown-unknowns** with detected facts
- **Report generation from a suggestion card takes 0 questions** end-to-end
- **Free-text question with a period phrase takes 0 questions** end-to-end
- **Free-text question without a period, when needed, asks 1 question and only 1**
- **Chat modification "change to last quarter" re-fires without asking anything else, same report page**
- **Chat modification "add source breakdown" on Win/Loss Analysis adds silently (same aspect)**
- **Chat modification "add contract churn" on Deals report prompts `[Add here]` / `[Switch]` (different aspect)**
- **Chat modification title evolves** — after "just Frenil", title shows "Win/Loss Analysis (Frenil) · Q3 FY26"
- **"Reset to default" restores original metrics** — title returns to base name
- **Soft-limit prompt fires exactly once** when all original metrics removed; no repeat prompt in same session
- **A metric addition referencing a nonexistent field is refused** and the user is told why
- **A report with a schema-invalid field refuses to boot** (deliberately break one, verify server rejects)
- **Queries footer is collapsed on report load** — the "Show queries (N)" toggle is present and closed by default
- **Header shows title with period in brackets** — e.g., "Win/Loss Analysis (Q3 FY26)"
- **Narrow tables pair up in the grid** — two narrow tables (≤6 cols) render side-by-side on desktop viewport
- **Wide tables take full width** — a table marked `layout_hint="wide"` (or auto-detected as wide) spans the grid full-width
- **Aspect groups render contiguously** — metrics sharing `aspect_group` sit next to each other, never interleaved with other groups
- **Mobile viewport stacks all tables full-width** — no side-by-side pairing below 768px
- **After a modification, the queries footer reflects re-fired queries** — no stale SQL from previous state

---

## 13 · SPEED IS THE OPEN QUESTION

Current build: 31–47 seconds for a 6-metric report, blocks fire sequentially. This change doesn't fix that. But it does mean the first-time cost is more visible — the user no longer spends 20 seconds answering questions before the 40-second wait.

Recommend parallel firing of independent queries as the next work after this change lands. Not in scope for v3.29 itself.

---

## 14 · WHAT TO CHECK WITH THE FOUNDER BEFORE SHIPPING

Ask the founder (Harshh) before merging:
1. **Are the aspect assignments right?** Director's three aspects are "closed / pipeline / risk". Manager's are "team perf / live pipeline / patterns". Executive's are "deals / leads / renewals". If any of these should shift, catch it before implementation.
2. **Are the metric bundles the right 4-5?** Especially for Win/Loss Analysis, which is the one the founder flagged as currently drifting. The bundle above (win/loss ratio + loss reasons + win by source + win by product + won-refunded) is what "loss analysis" should show and nothing else.
3. **Unknown-unknown examples.** The pattern detectors listed are a starting set. Founder may want specific ones added (e.g., a partner-specific one, an event-specific one).
4. **Chat modification scope.** Which modifications are in scope vs which trigger a "that's a different report" response? Draft above; confirm before wiring.

---

## 15 · PRINCIPLES (UNCHANGED)

The seven principles from §14 of the handover still apply. This change reinforces them, doesn't replace them:

1. Never assume anything that changes a number. Ask, with real values — **but now surface the assumption as a visible default, not a blocking question.**
2. Tell the model, then enforce it in code. **The metric bundle enforcement is the new backstop.**
3. Measure, do not memorise.
4. A missing number is honest; a confident wrong one is not.
5. The role is the question. **Now enforced by the 3-aspect map.**
6. The data is the answer; the SQL is the receipt.
7. Never delete a rule.

---

*End of master prompt. Claude Code: read this entire document before touching any file. Ask the founder if any of §14 needs adjustment before you start.*
