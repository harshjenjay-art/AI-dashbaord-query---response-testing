# Sanjay v3.29 — Master Prompt for Claude Code
**Version:** v1.3
**Date:** 21 Aug 2026
**Changelog v1.2 → v1.3:** Four corrections shipped together.
(1) §2 replaced. Suggestions are dynamic-with-rotation from a pool of ~15 per role, not the same 3 fixed cores + 2 unknown-unknowns every time. Every session picks 5 fresh suggestions that haven't been shown to this user recently; ranking factors in what the CRM data is actually saying right now.
(2) §3 replaced. Instead of a rigid 3-aspect map, the pool covers the full sales process (lead handling → qualification → deal movement → closing → renewals → churn → partner → event → cross-cutting). Each pool report tagged with its process stage; the selector guarantees no two picked reports overlap in stage.
(3) §8 extended. Modification loop now handles cross-field, drill-down, and multi-grain requests properly. When intent is unclear, up to 3 clarifiers asked one at a time; after 3, tool offers 2-3 concrete report options as buttons instead of asking a 4th. Failures produce a clarifier, never silence.
(4) §8A.3 replaced. Table rendering rules rewritten: no dead space anywhere, matching heights and widths within a row, tables become vertically scrollable when their data exceeds card height, card wrappers control the geometry not the tables themselves.
Corresponding rules v3.32 through v3.35 added.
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

## 2 · THE FIVE SUGGESTIONS — DYNAMIC WITH ROTATION

Every role screen shows exactly **5 suggestion cards**, but they are **not the same 5 every time**. They are selected fresh each session from a **pool of ~15 possible suggestions per role**, ranked by what the live CRM data is actually saying right now, then filtered to avoid repeating what this user saw recently.

**Why dynamic:** static suggestions become invisible. A user who sees the same "Closed Business & Growth" card three days running stops reading suggestion text. Dynamic suggestions with real variety keep the surface interesting and surface facts the user might not have thought to ask for.

**Why a pool, not fully random:** every suggestion in the pool is pre-validated (metrics defined, fields verified per §5). Random generation would risk drifting off the sales process or requesting fields that don't exist. The pool guarantees every suggestion is valid; the selector picks which 5 to show.

### 2.1 The suggestion pool per role

Each role has a pool of **12–18 pre-defined suggestions** (target: ~15). See §3 for the full pool per role, tagged by sales-process stage.

### 2.2 The selector algorithm

At role-screen load time, the selector runs this ranking:

```
1. Start with the full pool for the role.
2. Drop any suggestion this user has seen in the last 5 sessions (rotation).
   If fewer than 5 remain after dropping, relax to last 3 sessions.
   If still fewer than 5, take from all.
3. For each remaining suggestion, compute a relevance score:
   - Data recency signal: is there fresh CRM data this report would highlight?
     e.g., "Contracts Expiring in 30 Days" scores high if there ARE contracts
     expiring; low if the CRM has zero such records right now.
   - Anomaly signal: is a metric this report tracks unusual vs baseline?
     e.g., "Win/Loss Analysis" scores high if lost-reason distribution shifted
     >10pp in the last 30 days.
   - Calendar signal: quarter-end approaching → pipeline-and-closing reports score
     higher; mid-quarter → early-funnel reports.
   - Coverage signal: does this suggestion cover a sales-process stage the other
     top-scoring suggestions don't? Enforces no-overlap (see §2.3).
4. Pick top 5 by combined score, subject to the no-overlap rule.
```

The selector runs cheaply — it uses the same live pattern-detector queries from §6 (unknown-unknowns) plus small counts on stage/status distributions. Target: under 2 seconds for the whole 5-suggestion selection.

### 2.3 The no-overlap rule

The 5 picked suggestions must cover **5 distinct sales-process stages** (see §3 for the stage list). No two picks from the same stage. This guarantees variety within a session.

**Exception:** if only one stage has active data (unusual — e.g., a brand-new tenant with only leads and no deals yet), the rule relaxes and multiple picks from the same stage are allowed with a diversity penalty in ranking.

### 2.4 What the user sees

The user does not see which suggestions are "static core" vs "unknown-unknown" vs "anomaly-driven" — from their perspective, they are all just suggestions. No labels like "unknown-unknown" or "core" appear on the cards. Each card shows:

- Report name (title)
- Business question (one line)
- "You will see:" — the specific metrics (from the report definition)
- Default period (visible, editable via chat)

Each card also carries an invisible tag internally: the sales-process stage it covers (for the no-overlap rule) and its ranking signal (for logging / future tuning). Neither is shown to the user.

### 2.5 Rotation state

Sanjay tracks which suggestion IDs each user has seen, per session, in a lightweight session store. In the current single-user prototype this is in-memory; when multi-user auth is added (open question in the handover), this becomes per-user state.

**Session boundaries:** a session = one continuous use of the tool. Reopening the tool after 4+ hours counts as a new session for rotation purposes.

### 2.6 What replaces the old §2

The v1.2 structure of "Top 3 fixed core reports + bottom 2 unknown-unknowns" is dropped. Everything is now one unified pool. The unknown-unknown pattern detectors from §6 are folded into the pool as anomaly-driven suggestions — they compete with the always-relevant suggestions in the ranking.

The metric bundles from the old §3 tables (Closed Business & Growth, Pipeline Health, Risk & Renewals, Team Performance, Live Pipeline, Win/Loss Analysis, Deals To Close, Leads To Work, Renewals Due) are all preserved — they become 9 of the ~45 total pool entries (15 per role × 3 roles). See §3 for the full pool.

---

## 3 · THE SUGGESTION POOL — GROUNDED IN THE SALES PROCESS

The pool is organised by **sales-process stages**, not by role-generic "aspects". Every suggestion is tagged with the stage(s) it covers, which the selector uses to enforce no-overlap (§2.3).

### 3.1 The sales-process stages (shared vocabulary)

From `process.py` — the live enum-driven sales process. Every pool suggestion belongs to one of these stages:

| Stage | Covers | Fields in play |
|---|---|---|
| **LEAD_INTAKE** | New leads arriving, source distribution, first-touch SLA | `leads.status IN ('New','Assigned')`, `lead_source`, `created_at`, `assigned_user_id` |
| **LEAD_QUALIFICATION** | Converting leads, dead-reasons, qualification quality | `leads.status IN ('Converted','Dead','Recycled')`, `lost_reason`, `leads_cstm.next_followup_date` |
| **DEAL_PIPELINE** | Open opportunities, stage distribution, pipeline health | `opportunities.sales_stage`, `amount`, `expected_closed_date`, `updated_at` |
| **DEAL_MOVEMENT** | Deals moving forward/backward, drift, stalls, close-date churn | `opportunities.updated_at`, `opportunities_cstm.followup_date_count_c`, `expected_closedate_count_c`, audit tables |
| **DEAL_CLOSING** | Won/lost outcomes, win rate, loss reasons, avg deal size | `sales_stage IN ('Closed Won','Closed Lost')`, `lost_reason`, `amount`, `opportunity_type` |
| **RENEWAL_HEALTH** | Contract expiries, renewal opps, renewal win rate | `contracts.status='Active'`, `end_date`, `contracts_cstm.no_of_user_c`, `opportunities.opportunity_type='Renewal'` |
| **POST_WIN_CHURN** | Won-then-refunded deals, mid-term contract churn | `sales_stage='Won_Discontinued'`, `contracts.status='Discontinued'` |
| **PARTNER_CHANNEL** | Partner-referred business, commission health, dead referral channels | `lead_source='Partner'`, `leads_cstm.partner_code_c`, `opportunities_cstm.commission_amount_c`, `commission_status_c`, `account_account` pivot |
| **EVENT_ATTRIBUTION** | Event-generated leads, event-to-revenue funnel | `lead_source='Event'`, `leads_cstm.event_name_c`, `event_members`, `opportunity_lead` pivot |
| **REP_EXECUTION** | Rep-level activity, team performance, rep-wise patterns | `assigned_user_id`, cross-cutting with all above |
| **GEOGRAPHY_SEGMENT** | State/city/industry-wise distribution | `accounts.state`, `accounts.city`, `accounts.industry` via `account_opportunity` pivot |
| **PRODUCT_MIX** | Product concentration, cross-sell opportunity, product-wise health | `product_sub_category` across leads, opps, contracts |

### 3.2 The pool per role

Each role has ~15 suggestions drawn across these stages. Not every role touches every stage:

- **Director** — pool of ~15 spanning all 12 stages, most business-level (money, direction, risk, ratios).
- **Sales Manager** — pool of ~15 spanning LEAD_INTAKE through DEAL_MOVEMENT, plus REP_EXECUTION and PARTNER_CHANNEL. Everything named or per-rep.
- **Sales Executive** — pool of ~12 focused on DEAL_PIPELINE, DEAL_MOVEMENT, LEAD_INTAKE, RENEWAL_HEALTH — worklists with account names and amounts.

### 3.3 Director pool (target: 15 suggestions)

| # | Report | Stage(s) | Metric bundle (4-5 metrics) |
|---|---|---|---|
| D1 | Closed Business & Growth | DEAL_CLOSING | Won revenue by month · by product · by deal kind · YoY growth % · new account count |
| D2 | Pipeline Health | DEAL_PIPELINE | Open pipeline by stage · by close month · weighted (×82%) · past close date · stale 30+ days |
| D3 | Risk & Renewals | RENEWAL_HEALTH + POST_WIN_CHURN | Contracts expiring 30/60/90 · mid-term churn · won-then-refunded · overdue renewal opps · renewal vs new win rate |
| D4 | Partner Channel Health | PARTNER_CHANNEL | Partner-referred leads count · partner conversion rate · commission pending vs done · top 5 partners by revenue · dead partner channels (>N leads, 0 conversions) |
| D5 | Product Mix & Dependency | PRODUCT_MIX | Revenue share by product · Tally dependency ratio trend · single-product accounts (cross-sell targets) · product-wise win rate · product-wise avg deal size |
| D6 | Lead Source ROI | LEAD_INTAKE + DEAL_CLOSING | Leads by source · conversion rate by source · revenue attributed by source · dead-reason breakdown by source · 6-month trend by source |
| D7 | Geography & Segment | GEOGRAPHY_SEGMENT | State-wise won revenue · top 10 cities · industry breakdown (Sangam CRM) · concentration risk (top 3 states share) · new-account geographic spread |
| D8 | Event ROI | EVENT_ATTRIBUTION | Event-wise leads generated · conversion rate per event · revenue attributed per event · city-wise attendance · top 3 events by ROI |
| D9 | Team Performance Overview | REP_EXECUTION | Won revenue by rep · win rate by rep · avg deal size by rep · deals closed by rep · pipeline strength by rep |
| D10 | Sales Velocity | DEAL_MOVEMENT | Avg deal cycle (lead → won) · avg dwell time per stage · velocity trend · velocity by product · stuck deals count |
| D11 | Anomaly: Revenue Concentration | PRODUCT_MIX (anomaly-driven) | Top N accounts by product-wise revenue · % share of product total · contract status of these accounts · days since last touch · renewal exposure |
| D12 | Anomaly: Loss-Reason Shift | DEAL_CLOSING (anomaly-driven) | Loss-reason distribution this period vs 6m baseline · biggest movers (>10pp shift) · shift-driven revenue impact · rep-wise contribution to shift · product-wise contribution |
| D13 | Anomaly: Renewal Slippage | RENEWAL_HEALTH (anomaly-driven) | Renewal opps closed later than 6m avg · slippage days by product · slippage days by rep · slipped renewals lost after slippage · value at slippage risk |
| D14 | Cross-Sell Opportunity | PRODUCT_MIX + RENEWAL_HEALTH | Accounts on Tally only (Sangam CRM target) · accounts on Sangam only (Sanchay target) · accounts by contract count · high-value single-product accounts · upcoming renewals as cross-sell trigger |
| D15 | Monthly Business Review Pack | Multi-stage summary | Revenue vs last month · top win reasons · top loss reasons · pipeline for next month · risk callouts (renewals + churn) |

### 3.4 Sales Manager pool (target: 15 suggestions)

| # | Report | Stage(s) | Metric bundle |
|---|---|---|---|
| M1 | Team Performance | REP_EXECUTION | Won revenue by rep · win rate by rep · avg deal size by rep · deals closed this quarter by rep · deals moved forward last 14 days |
| M2 | Live Pipeline & Follow-ups | DEAL_PIPELINE + REP_EXECUTION | Open pipeline by rep · leads in New/Assigned by rep · leads sitting >15 days without action · stale deals 14+ days · deals with expected close this month by rep |
| M3 | Win/Loss Analysis | DEAL_CLOSING | Win/loss ratio · loss reasons ranked · win rate by lead source · win rate by product · won-then-refunded count |
| M4 | Lead Qualification Quality | LEAD_INTAKE + LEAD_QUALIFICATION | Lead-to-qualified conversion by rep · dead-lead rate by rep · dead reason distribution by rep · avg time to first touch · leads sitting untouched >15 days |
| M5 | Deal Drift & Stalls | DEAL_MOVEMENT | Deals with expected_closedate_count_c > 20 · followup_date_count_c > 20 · stage dwell > 60 days · stalled deal value at risk · rep-wise drift pattern |
| M6 | Renewal Book by Rep | RENEWAL_HEALTH | Renewals due 30/60/90 by rep · overdue renewal opps by rep · renewal value at risk by rep · renewal win rate by rep · rep-wise days-since-last-touch on renewal accounts |
| M7 | Partner Referral by Rep | PARTNER_CHANNEL + REP_EXECUTION | Partner-referred leads assigned by rep · conversion of partner leads by rep · partner-lead first-response time by rep · commission earned by rep · top 3 partners per rep |
| M8 | Rep Activity Signal | REP_EXECUTION | Deals moved forward last 14 days by rep · leads touched last 7 days by rep · new deals created last 30 days by rep · zero-activity days per rep · rep-wise stage change count |
| M9 | Rep Product Mix | PRODUCT_MIX + REP_EXECUTION | Won revenue by product per rep · win rate per product per rep · avg deal size per product per rep · pipeline product mix per rep · single-product-focused reps |
| M10 | Team Quota Coverage | DEAL_PIPELINE + REP_EXECUTION | Pipeline coverage ratio by rep (pipeline / gap) · deals expected close this month by rep · weighted pipeline by rep · rep-wise close probability · reps mathematically off-target |
| M11 | Anomaly: Rep Win-Rate Drop | REP_EXECUTION (anomaly-driven) | Reps with win rate down >10pp vs 6m baseline · affected products · deal-count vs value impact · possible causes surface (source, stage bottleneck) · action prompt (deal review targets) |
| M12 | Anomaly: Leads Rotting by Source | LEAD_INTAKE (anomaly-driven) | Sources where leads sit >15 days · leads count by rotting source · rep-wise responsibility · dead-rate on rotting sources · trend of rotting |
| M13 | Anomaly: Stage Bottleneck | DEAL_MOVEMENT (anomaly-driven) | Stage with avg dwell time up >20% vs baseline · deal count in bottleneck stage · value stuck · rep-wise distribution · product-wise pattern |
| M14 | Weak Opportunities (Composite) | DEAL_MOVEMENT + DEAL_PIPELINE | Deals overdue · deals stale · deals drifting (followup_date_count_c > 20) · deals stuck (stage dwell > 60 days) · high-value weak deals (top 20% × any signal) |
| M15 | Geography by Rep | GEOGRAPHY_SEGMENT + REP_EXECUTION | Won revenue by rep by state · pipeline by rep by state · lead source × geography by rep · concentration risk per rep · geographic gaps in coverage |

### 3.5 Sales Executive pool (target: 12 suggestions)

| # | Report | Stage(s) | Metric bundle |
|---|---|---|---|
| E1 | Deals To Close This Quarter | DEAL_PIPELINE + DEAL_MOVEMENT | Open deals with expected close this quarter · deals past expected close date · deals in Negotiation Review · deals not updated 14+ days · high-value open deals (top 25%) |
| E2 | Leads Waiting To Be Worked | LEAD_INTAKE | Leads in New/Assigned · leads by source · partner-referred leads · lead age distribution · product interest breakdown |
| E3 | Renewals Due & At Risk | RENEWAL_HEALTH | Contracts expiring 30/60/90 · contract value + user count · overdue renewal opps · days since last touch on renewal accounts · cross-sell flag on renewals |
| E4 | Deal Prep Sheet | DEAL_PIPELINE (on-demand) | Account details · contacts with roles (Owner/Decision Maker) · quotation status · deal timeline (stage changes) · related deals on same account |
| E5 | My Daily Action List | DEAL_PIPELINE + LEAD_INTAKE + RENEWAL_HEALTH | Untouched leads · overdue follow-ups · deals needing action this week · renewals in 30 days · stale deals |
| E6 | Deals I'm Losing Traction On | DEAL_MOVEMENT | Deals with high followup_date_count_c · deals not moved stage in 30 days · deals with expected close date pushed >3 times · loss-risk score · call-to-action prompt |
| E7 | Partner-Referred Book | PARTNER_CHANNEL | Partner-referred leads assigned · partner-referred deals in pipeline · partner-lead conversion rate · commission on won deals · partner accounts needing update |
| E8 | Cross-Sell in My Renewals | RENEWAL_HEALTH + PRODUCT_MIX | Renewal accounts on single product · matching cross-sell targets · account revenue history · contract value + user count · days until renewal (window to pitch) |
| E9 | New Deals I Created | DEAL_PIPELINE + DEAL_MOVEMENT | Deals created last 30 days · stage · value · expected close · days since last activity |
| E10 | Won This Quarter | DEAL_CLOSING | Deals closed won this quarter · revenue by product · new vs renewal split · avg deal size · win-rate this quarter vs last |
| E11 | Anomaly: Silent Active Accounts | RENEWAL_HEALTH (anomaly-driven) | Accounts with active contracts · no touch in 60+ days · renewal in next 90 days · contract value · action prompt |
| E12 | Anomaly: Lead Partner Urgency | PARTNER_CHANNEL (anomaly-driven) | Partner-referred leads untouched · days sitting · partner-name (waiting for update) · lead-value proxy · partner-relationship risk |

### 3.6 Rules for pool authors

When adding new pool entries (this pool is expected to grow):

1. **Every entry must have a stage tag** (from §3.1) for the no-overlap rule.
2. **Every entry must have a fixed 4-5 metric bundle.** No open-ended entries.
3. **Every metric must be schema-verified** via `validate_report()` at boot.
4. **Every entry must be role-relevant.** Director sees business grain, Manager sees team grain, Executive sees personal-book grain.
5. **No entry may duplicate another entry's stage + role + grain** — that's what the pool is for, variety.
6. **Anomaly-driven entries** (like D11, M11, E11) are pool members like any other. They score higher when the anomaly is detected, lower when it isn't. If the anomaly isn't detected in the current period, they can still be picked — the report just shows "no anomaly detected right now" and offers the underlying pattern data for context.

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

### 8.7 Cross-field, drill-down, and clarifier ladder

The modification loop must handle three request shapes that the earlier §8.1-§8.6 rules only sketch. These are where the current build fails silently and produces nothing. This subsection is the fix.

#### 8.7.1 Cross-field requests

The user asks for a metric that involves **two or more grains at once**:

- "break the pipeline by rep AND by product"
- "show me won revenue by month, split by deal kind"
- "loss reasons by product"

**How Sanjay handles it:**

1. Parse the request to extract the grains involved (e.g., `assigned_user_id` + `product_sub_category`).
2. Verify both grains exist on the base table (or reachable via joined tables).
3. If both are valid → generate a query with `GROUP BY grain1, grain2` and render as a matrix table (rows = grain1, columns = grain2, cells = the metric).
4. If one grain is on a different table → generate a query with the required JOIN, validated via §5.
5. If the combination genuinely can't be built (e.g., the grains sit on tables that don't join meaningfully) → say so explicitly and offer the two grains as separate cuts.

**Never fail silently.** If the request can't be built, return a message like:
> "I can show pipeline by rep, or pipeline by product, but combining them needs a join between users and products that doesn't exist in the CRM. Want me to show both as separate tables instead?"

Options offered: `[Show both separately]` `[Cancel]`

#### 8.7.2 Drill-down requests

The user asks to go deeper into what a metric shows:

- "drill into just the losses and show me why they were lost" (drills from win/loss ratio into loss_reason)
- "show me the deals behind that 47% Discontinue number"
- "which reps have the most stale deals"

**How Sanjay handles it:**

1. Identify the table the user is drilling from (from the report state).
2. Identify the filter implied by the drill (e.g., "the losses" → `sales_stage='Closed Lost'`).
3. Identify the new grain or list requested (e.g., "why they were lost" → `GROUP BY lost_reason`; "the deals behind" → list of individual deals).
4. Generate the drill query as a **new metric added to the same report** (per §8.2 aspect check — usually same aspect, so silent add).
5. Update title with the drill-down descriptor (per §8.3).

**Example flow:**

Current report: Win/Loss Analysis. User says: "drill into the losses and show me why."

Result: adds a new metric "Loss reasons ranked" (if not already in the bundle — if it is, filter it to the current period) OR "Loss reasons by product" if the user's phrasing implies a cross-cut. Title becomes "Win/Loss Analysis (+loss reasons drill) (Q3 FY26)".

#### 8.7.3 Multi-grain / high-level push requests

The user asks for something that could mean several things — "high level view", "roll it up", "give me the top-line".

**How Sanjay handles it:**

1. Do NOT guess what "high level" means.
2. Ask ONE clarifier with 2-3 concrete options:
   > "By 'high level' do you mean: `[Just the totals]` `[By product]` `[Trend over time]`?"
3. Apply the chosen interpretation.

The clarifier is buttons, not free text, so the user answers in one tap.

#### 8.7.4 The clarifier ladder (max 3 questions, then buttons)

When the user's request is unclear enough that Sanjay can't act, the tool asks clarifying questions — but with a hard limit.

**Rules:**

1. **Ask at most 3 clarifiers in sequence**, one at a time. Each clarifier must be a genuine narrowing question with 2-4 button options (not free text).
2. **After 3 clarifiers**, if intent is still unclear, stop asking. Offer 2-3 concrete report shapes as buttons:
   > "I'm not fully sure what you want. Here are three shapes I could build — pick one:
   > `[Losses by reason, this quarter]` `[Losses by rep, this quarter]` `[Losses by product, this quarter]`"
3. **Never ask a 4th clarifier.** Show buttons instead. The user picks; the tool builds.
4. **A clarifier must never be about a parameter that has a valid default.** Period? Use current quarter unless the user's phrasing says otherwise. Product? Use "all products" unless the user narrows. Only ask when the answer genuinely changes the report shape.
5. **If the user answers "just build something"** at any point in the ladder, stop asking and build the most likely interpretation. State it in the header ("Interpreted as: losses by reason, this quarter — change if wrong").

**Example ladder:**

User: "show me the bad stuff"

Sanjay: (clarifier 1) "Do you mean:
`[Deals we're losing right now]` `[Deals we already lost]` `[Deals at risk (stalled/overdue)]`"

User: "at risk"

Sanjay: (clarifier 2) "By 'at risk' do you mean:
`[Stalled (no update 30+ days)]` `[Overdue (past close date)]` `[Both]`"

User: "both"

Sanjay: builds. Title: "Weak Opportunities (stalled + overdue) · Q3 FY26"

**Why the 3-question cap:** users get fatigued past 3. If the tool needs more than 3 to understand, the request is genuinely ambiguous and buttons are better than a 4th question.

#### 8.7.5 Never silence

Every modification request produces one of exactly four responses:

1. **Build.** The tool understood, applied the change, re-fired, re-rendered.
2. **Clarify.** The tool asked 1-3 clarifiers (§8.7.4), got the answer, then built.
3. **Buttons.** The tool couldn't fully clarify after 3 questions, offered 2-3 shapes for the user to pick from.
4. **Cannot build.** The request genuinely can't be built (schema doesn't support it). Tool says so explicitly and offers the closest alternative: "I can show X or Y — which would help?"

**Silence is never acceptable.** If the modification handler returns nothing, that's a bug — falls back to response type 4 with a generic "I didn't understand — could you rephrase, or pick from these shapes?" plus 2-3 button options based on the report's aspect.

#### 8.7.6 Update to `ReportState`

The `ReportState` dataclass from §8.6 gains one method:

```python
@dataclass
class ReportState:
    # ... existing fields from §8.6
    clarifier_count: int = 0    # resets to 0 after each successful build
    pending_intent: dict | None = None    # holds partial interpretation across clarifiers

    def can_ask_clarifier(self) -> bool:
        return self.clarifier_count < 3

    def next_clarifier_or_buttons(self) -> Union[Clarifier, ButtonOptions]:
        """
        Called when intent is unclear.
        Returns a Clarifier object if can_ask_clarifier(), otherwise a
        ButtonOptions object with 2-3 concrete report shapes to pick from.
        """
        if self.can_ask_clarifier():
            self.clarifier_count += 1
            return self._compose_clarifier()
        return self._compose_button_options()
```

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

Tables render in a **responsive grid with strict alignment**. The visual target: no blank space anywhere on the page, every table in a row matches its neighbours in height and width, tables with more data than fits become scrollable within their card — the grid geometry never bends around the data.

**The three rules (in priority order):**

1. **No dead space.** Every row of the grid is fully occupied. If a row has one narrow table and no companion, that table stretches to full width for that row — no half-empty rows, ever.

2. **Matching geometry within a row.** All tables in a row have the same height and the same width. If two tables sit side-by-side, they are the same width. If three sit side-by-side, all three are the same width. Card heights match by the tallest card in that row — shorter tables' cards match height (their scrollable region just doesn't scroll).

3. **Scroll, don't grow.** Tables with more data than fits in the row's card height become **vertically scrollable within the card**. The card height itself is fixed for the row; the table's `<tbody>` gets `overflow-y: auto`. Sticky column headers so scroll still shows what column is what.

**How Claude Code decides widths and row composition:**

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
    aspect_group: str | None = None    # optional grouping key
```

- `"auto"` — renderer decides by inspecting the result. >6 columns OR any column with text >30 chars (account names, deal names) → treat as wide. Else narrow.
- `"wide"` — force full-width row (this table sits alone in its row).
- `"narrow"` — willing to share a row with 1-2 other narrow tables.

**Row composition algorithm (runs after all queries have returned):**

```
1. Collect all tables in metric-definition order (respecting aspect_group blocks — 
   see 8A.3.5 below).
2. Walk the list. For each table:
   a. If wide → put it in its own row (full-width).
   b. If narrow → try to pack it with the next narrow table(s) in the same 
      aspect_group. Pack up to 3 narrow tables per row on wide viewports, 
      2 per row on medium viewports, 1 per row on mobile.
   c. If a narrow table has no narrow companion available (last in list, or 
      end of aspect_group with no partner) → promote to full-width for that 
      row (no half-empty rows, per rule 1).
3. Compute the row height:
   - Take the natural rendered height of each card in the row.
   - Cap at MAX_CARD_HEIGHT (default 420px on desktop, 320px on tablet, no cap on mobile).
   - Set all cards in the row to the tallest natural height OR the cap, whichever is smaller.
4. For each card whose natural table content exceeds the cap:
   - Set the tbody to overflow-y: auto.
   - Set thead to position: sticky.
5. Ensure all cards in the row share equal width via CSS Grid `grid-template-columns: repeat(N, 1fr)`.
```

**Viewport rules:**

| Viewport | Narrow tables per row | Wide tables | Card cap |
|---|---|---|---|
| Desktop (>1200px) | up to 3 | full-width | 420px |
| Tablet (768-1200px) | up to 2 | full-width | 320px |
| Mobile (<768px) | 1 (always full-width) | full-width | none — natural height |

Each row's tables share `grid-template-columns: repeat(<row-count>, 1fr)` so widths are exactly equal.

**Aspect grouping (§8A.3.5):**

When metrics belong to the same aspect within a report, they can be tagged with the same `aspect_group` string. Metrics sharing an `aspect_group` render as a contiguous block — the row-composition algorithm packs them together before starting a new group.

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

Rendered on desktop:
```
Row 1: [Win/loss ratio]     [Loss reasons ranked]           ← overview group, both narrow, 50/50
Row 2: [Win rate by lead source — full width]               ← cuts group starts, wide
Row 3: [Win rate by product] [Won-then-refunded count]      ← cuts group narrows, 50/50
```

If the cuts group had 3 narrow tables instead of the wide one on row 2, they'd all sit at 33/33/33 on row 3 (desktop). Mobile: everything stacks full-width.

**Rules on groups:**
- Renderer respects group order — never interleaves groups.
- Within a group: narrow tables pack up to viewport-max per row, wide tables take a full row of their own.
- A narrow table at the end of a group with no companion → promote to full-width for that row.
- If no `aspect_group` is specified, all metrics are treated as one group in metric-list order.

**CSS implementation summary:**

```css
.dashboard-grid { display: flex; flex-direction: column; gap: 16px; }
.dashboard-row { display: grid; gap: 16px; }
.dashboard-row.cols-1 { grid-template-columns: 1fr; }
.dashboard-row.cols-2 { grid-template-columns: 1fr 1fr; }
.dashboard-row.cols-3 { grid-template-columns: 1fr 1fr 1fr; }
.table-card { 
  display: flex; flex-direction: column;
  border: 1px solid var(--line);
  border-radius: 8px;
  overflow: hidden;
  height: var(--row-card-height);    /* set per-row from the composition algo */
}
.table-card > .table-scroll {
  flex: 1; overflow-y: auto;
}
.table-card table thead th {
  position: sticky; top: 0; background: var(--panel);
}
@media (max-width: 1200px) { .dashboard-row.cols-3 { grid-template-columns: 1fr 1fr; } }
@media (max-width: 768px)  { .dashboard-row { grid-template-columns: 1fr; } .table-card { height: auto; } }
```

**What this fixes vs the previous rules:**

- Old rule: "narrow tables pair up side-by-side" — silent about what happens if there's only one narrow left. New rule: it promotes to full-width. No dead space.
- Old rule: "tables render at natural height" — different heights in the same row looked ragged. New rule: all cards in a row match height; overflow scrolls inside the card.
- Old rule: unclear on width. New rule: `grid-template-columns: repeat(N, 1fr)` — mathematically equal widths within a row.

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

Also add v3.32 for dynamic-rotation suggestions:

```
### v3.32 · 21 August 2026 · Suggestions are dynamic with rotation, drawn from a pool

**Trigger:** Static "3 core reports + 2 unknown-unknowns" made suggestions
predictable and invisible. Users stopped reading them. Founder ruling:
suggestions must be dynamic — different each session — drawn from a wider
pool of ~15 per role, ranked by live CRM signal, and rotated so the user
sees variety.

**Rule [CODE]:** Each role has a pool of 12-18 pre-defined suggestions
(target ~15), tagged by sales-process stage. Pools live in
`report_definitions.py` alongside the individual `Report` objects.

**Rule [CODE]:** Selector at role-screen load: (1) drop suggestions seen
in last 5 sessions (relax to 3, then to 0 if too few remain);
(2) score remaining by data-recency, anomaly, calendar, and coverage
signals; (3) pick top 5 subject to no-overlap on sales-process stage.

**Rule [CODE]:** No two picked suggestions share a sales-process stage
in a session. Exception: only relaxed when the CRM has active data in
just one stage (unusual tenant state).

**Rule [CODE]:** User never sees suggestion typing (core/anomaly/rotation).
All cards present identically. Card labels are report name + question +
"you will see" bundle + period.

**Corrects:** v3.29 §2 — replaces "top 3 fixed + bottom 2 unknown-unknowns"
with unified dynamic pool. Unknown-unknown pattern detectors become
anomaly-scored pool members.

**Kept from:** v3.29 (metric bundles are code-defined and schema-validated
at boot).
```

Also add v3.33 for the sales-process stage taxonomy:

```
### v3.33 · 21 August 2026 · The sales process is the coverage grammar

**Trigger:** The 3-aspect map (closed/pipeline/risk for Director, etc.) was
too coarse. Coverage gaps: partner channel, event ROI, geography, cross-sell,
lead qualification quality were all missing. Founder ruling: the coverage
vocabulary is the actual sales process stages, not role-generic aspects.

**Rule [CODE]:** 12 sales-process stages defined in §3.1 as the shared
taxonomy: LEAD_INTAKE, LEAD_QUALIFICATION, DEAL_PIPELINE, DEAL_MOVEMENT,
DEAL_CLOSING, RENEWAL_HEALTH, POST_WIN_CHURN, PARTNER_CHANNEL,
EVENT_ATTRIBUTION, REP_EXECUTION, GEOGRAPHY_SEGMENT, PRODUCT_MIX.

**Rule [CODE]:** Every pool entry (per §3.3-§3.5) carries at least one
stage tag. Selector uses stage tags for the no-overlap rule (v3.32).

**Rule [CODE]:** New pool entries require a stage tag. `validate_report()`
refuses to load a Report without one.

**Kept from:** v3.25 (process is the grounding, everywhere) — this
formalises which parts of the process the pool must cover.
```

Also add v3.34 for cross-field / drill-down / clarifier ladder:

```
### v3.34 · 21 August 2026 · Modifications never fail silently

**Trigger:** Cross-field requests ("break pipeline by rep AND product"),
drill-downs ("show me why we lost"), and vague high-level asks ("give me
the top-line") were returning empty responses. Founder ruling: every
modification request produces one of exactly four responses — build,
clarify, buttons, or explicit cannot-build. Never silence.

**Rule [CODE]:** Cross-field requests (multi-grain) generate a query with
GROUP BY grain1, grain2 (or a JOIN) — rendered as a matrix table. If the
combination can't be built, explicitly offer both grains as separate cuts.

**Rule [CODE]:** Drill-down requests add a new metric to the same report
(per §8.2 aspect check). Filters implied by the drill (e.g., "the losses"
= sales_stage='Closed Lost') apply to the new metric.

**Rule [CODE]:** Clarifier ladder capped at 3 questions. Each clarifier
must have 2-4 button options (not free text). After 3, tool offers 2-3
concrete report shapes as buttons instead of asking a 4th.

**Rule [CODE]:** Never ask a clarifier about a parameter with a valid
default. Only ask when the answer genuinely changes the report shape.

**Rule [CODE]:** "Just build it" from the user at any point in the ladder
stops asking and builds the most likely interpretation, stating it in the
header.

**Rule [CODE]:** Silence is a bug. If the modification handler returns
nothing, fall back to the "cannot build" response with 2-3 button
alternatives based on the report's aspect.

**Kept from:** v3.30 (modifications happen in the same report) —
clarifiers are part of the same conversation, not a new report path.
```

Also add v3.35 for strict table alignment:

```
### v3.35 · 21 August 2026 · No dead space, matching geometry, scroll inside cards

**Trigger:** Multi-table dashboard renders left ragged edges, mismatched
card heights within rows, tables of different widths side-by-side, and
blank space when a narrow table had no companion. Founder ruling: no dead
space anywhere; matching heights and widths within a row; tables scroll
inside the card when data exceeds card height.

**Rule [CODE]:** Row composition: narrow tables pack up to viewport-max
per row (3 desktop / 2 tablet / 1 mobile). Wide tables take full row.
A narrow table with no companion in its group is PROMOTED to full-width
for that row. Never leave half-empty rows.

**Rule [CODE]:** All cards in a row share equal width via CSS Grid
`grid-template-columns: repeat(N, 1fr)`. Mathematically equal, not
approximately equal.

**Rule [CODE]:** All cards in a row match height. Height set to the
tallest natural card in the row, capped at MAX_CARD_HEIGHT (420px desktop
/ 320px tablet / uncapped mobile).

**Rule [CODE]:** Tables exceeding card height scroll vertically inside
the card (`tbody { overflow-y: auto }`). Column headers stay visible
via `thead th { position: sticky; top: 0 }`.

**Rule [CODE]:** Mobile (<768px) always stacks all tables full-width
with natural height — no pairing, no card cap.

**Corrects:** v3.31 layout rules — makes the alignment explicit and
tight. Adds the "promote to full-width" rule for lonely narrow tables.

**Kept from:** v3.31 (rendering layer only, table content unchanged).
```

---

## 12 · TESTING GATE

The existing 51-check end-to-end suite must still pass after this change. Re-run it after implementation. Additional new tests:

**Dynamic suggestions:**
- **Role screen returns exactly 5 cards** for each role, drawn from the pool
- **Consecutive sessions for same role show different suggestions** (rotation working)
- **No two picked suggestions share a sales-process stage** in a session (no-overlap rule)
- **Selector completes in under 2 seconds** for the whole 5-suggestion pick
- **Anomaly-driven suggestions score higher when the anomaly is detected** in live data
- **Every pool entry has a stage tag** (validated at boot; missing tag = server refuses)

**Report generation:**
- **Report generation from a suggestion card takes 0 questions** end-to-end
- **Free-text question with a period phrase takes 0 questions** end-to-end
- **Free-text question without a period, when needed, asks 1 question and only 1**

**Modification loop — clarifier ladder:**
- **Chat modification "change to last quarter" re-fires without asking anything else, same report page**
- **Chat modification "add source breakdown" on Win/Loss Analysis adds silently (same aspect)**
- **Chat modification "add contract churn" on Deals report prompts `[Add here]` / `[Switch]` (different aspect)**
- **Cross-field request "break pipeline by rep AND product" generates a matrix table**
- **Drill-down "show me why we lost" adds loss_reason grouping to the same report**
- **Vague request "give me the top-line" triggers a clarifier with 2-3 button options**
- **Clarifier ladder caps at 3 questions** — 4th unclear message triggers buttons instead
- **"Just build it" at any point stops asking and builds** with interpretation stated in header
- **Modification handler never returns empty** — silence triggers fallback with button alternatives

**State & titles:**
- **Chat modification title evolves** — after "just Frenil", title shows "Win/Loss Analysis (Frenil) · Q3 FY26"
- **"Reset to default" restores original metrics** — title returns to base name
- **Soft-limit prompt fires exactly once** when all original metrics removed; no repeat prompt in same session
- **A metric addition referencing a nonexistent field is refused** and the user is told why
- **A report with a schema-invalid field refuses to boot** (deliberately break one, verify server rejects)

**Rendering:**
- **Queries footer is collapsed on report load** — the "Show queries (N)" toggle is present and closed by default
- **Header shows title with period in brackets** — e.g., "Win/Loss Analysis (Q3 FY26)"
- **No dead space in the grid** — a row with one narrow table promotes it to full-width (no half-empty row)
- **All cards in a row share equal width** — measured via `getBoundingClientRect().width` after render, differences ≤1px
- **All cards in a row share equal height** — measured same way, differences ≤1px
- **Card height caps at MAX_CARD_HEIGHT** — a table with 100 rows in a 420px card scrolls internally, doesn't push the card taller
- **Sticky column headers on scrollable tables** — scroll the tbody, headers stay visible
- **Aspect groups render contiguously** — metrics sharing `aspect_group` sit next to each other, never interleaved with other groups
- **Mobile viewport stacks all tables full-width** — no side-by-side pairing below 768px, no card cap
- **After a modification, the queries footer reflects re-fired queries** — no stale SQL from previous state

---

## 13 · SPEED IS THE OPEN QUESTION

Current build: 31–47 seconds for a 6-metric report, blocks fire sequentially. This change doesn't fix that. But it does mean the first-time cost is more visible — the user no longer spends 20 seconds answering questions before the 40-second wait.

Recommend parallel firing of independent queries as the next work after this change lands. Not in scope for v3.29 itself.

---

## 14 · WHAT TO CHECK WITH THE FOUNDER BEFORE SHIPPING

Ask the founder (Harshh) before merging:

1. **Are the 15-per-role pool entries the right coverage?** Especially: Director pool includes Event ROI, Partner Channel Health, Cross-Sell Opportunity, Anomaly detectors — confirm these are genuinely useful. Manager pool includes Rep Product Mix and Geography by Rep — confirm value. Executive pool includes "Won This Quarter" and "New Deals I Created" — confirm these read as worklists, not reports.
2. **Are the sales-process stage tags right?** 12 stages listed in §3.1. If any tag should be renamed or merged, catch it before implementation.
3. **Rotation window** — currently set to "last 5 sessions" for the drop-recently-seen rule. Adjust if too aggressive or too lenient.
4. **Cross-field request behaviour** — matrix tables can get wide fast. Confirm the render approach (pivot-style matrix) rather than long-form (grain1, grain2, value rows).
5. **Card height caps** — 420px desktop, 320px tablet. Adjust if wrong for your typical data volumes.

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
