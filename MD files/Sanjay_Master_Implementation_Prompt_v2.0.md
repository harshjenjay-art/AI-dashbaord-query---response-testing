# Sanjay — Master Implementation Prompt for Claude Code
**Version:** v2.0
**Date:** 22 Aug 2026
**Supersedes:** v1.0 dated 22 Aug 2026
**Changelog v1.0 → v2.0:** Priority order reversed. Business usefulness is now Objective A (primary); optimisation is Objective B (secondary). Zero-risk optimisations (plan cache, concurrent CRM, code-side period rewrite) run in parallel with the usefulness track because they provably don't touch quality — everything else waits. Role differentiation clarified as both-and: separate report pools per role AND separate framing within reports that appear for more than one role. Rollout is one role at a time — Director experience fully shipped and stable before Manager, before Executive.
**Merges:** `Sanjay_AI_CRM_Product_Instructions.md` + `CLAUDE.md` (both dated 21 Aug 2026)
**Anchored in:** `Sanjay_Working_Architecture_and_Token_Economics_v1_0.md` (the measured truth of the current build)
**For:** Claude Code inside `harshjenjay-art/AI-dashbaord-query---response-testing`
**Reads with:** `Sanjay_v3.29_Master_Prompt_for_Claude_Code_v1.3.md` (product behaviour spec, still in force)

---

## 0 · YOUR JOB, IN ONE PARAGRAPH

Sanjay works — 51 end-to-end checks pass, 9 core reports boot-validated against the live schema, real production data, real users. It has two gaps that need to be closed in a specific order. **The primary gap: the tool feels more like an SQL generator than a business assistant. Role context is thin, insight framing is generic, and the same underlying CRM data doesn't yet get presented differently to a Director vs a Manager vs an Executive the way it should.** The secondary gap: it costs more tokens and takes more seconds than it needs to — because it regenerates identical SQL it has already produced and verified before, and because CRM queries fire serially. Your job is to fix the primary gap first, role by role — Director experience shipped and stable before Manager, before Executive. In parallel, run the zero-risk optimisations (plan cache, concurrent CRM execution, code-side period rewrite) because they don't touch quality and they buy back headroom for the usefulness work. Everything else — prompt compression, model downgrades — waits. Never optimise away context that makes the tool useful.

---

## 1 · THE TWO OBJECTIVES — ORDER, PARALLELISM, AND WHY

### Objective A — Business usefulness (primary, one role at a time)

**Make the tool feel like an AI business assistant inside Sangam CRM, not an SQL generator.**

The specific work:

1. **Role-based report pools** — Director never sees an Executive report card and vice versa. Each role has its own suggestion pool built from its own responsibilities. Overlap is allowed only where two roles genuinely share a business concern (renewals, for example, matter to both Executive and Manager, but they see different tables and different framing on the same underlying data).

2. **Role-based response framing** — same underlying report definition, three lenses. When a Director asks "sales report" they get business-level totals with concentration risk and trend flags. When a Manager asks the same thing they get per-rep numbers with follow-up flags. When an Executive asks they get a worklist with account names and amounts. Same data. Three different lenses. Both are needed because a Director report the Manager occasionally sees still needs to reframe when the Manager opens it — the pool decides what shows up, the framing decides how it reads.

3. **Insight quality** — every insight must answer WHAT, WHY DOES IT MATTER, WHO SHOULD CARE, WHAT CAN THEY DO. Never invent business recommendations that the data doesn't support. See §5.

4. **Better anomaly detection** — extend the 12 unknown-unknown detectors to cover the gaps (partner channel, event ROI, cross-sell, geography, loss-reason shifts). See §5.4.

**Rollout is incremental — one role at a time:**
- Ship Director experience fully. Prove it. Get founder sign-off.
- Then Manager. Prove it. Sign-off.
- Then Executive.

Do not attempt all three roles simultaneously. Nail Director's report pool + framing + insight quality + anomaly coverage first, use what you learn to inform Manager, then Executive. Each role gets its own regression baseline captured before the next role begins.

### Objective B — Optimisation (secondary, mostly waits)

**Reduce token consumption, latency, and unnecessary LLM work — without changing a single answer the model produces.**

The measured baseline from `Sanjay_Working_Architecture_and_Token_Economics_v1_0.md`:
- ~1.2M input tokens / day for a typical testing session
- ~45 seconds per report build
- Subscription limit reached before lunch

The token/latency cost is real. It just isn't the primary thing. The tool being expensive to run isn't the reason to change it — the tool feeling like an SQL generator instead of a business assistant is the reason. Cost is what you fix so the usefulness work doesn't stall out.

### The parallel track — zero-risk optimisations only

Three specific fixes from the architecture doc are approved to run **in parallel with Objective A**, because they cannot possibly change what the model produces:

1. **Verified plan cache** (Fix 1.1 from arch doc §12) — caches SQL that has already been verified. On a hit, the model is skipped entirely and the same verified SQL fires. Byte-for-byte identical output.
2. **Concurrent CRM execution** (Fix L2 from arch doc §10.5.4) — replace serial loop with `asyncio.gather`. Same queries, same offsets, run in parallel. No output change.
3. **Code-side period rewrite** (Fix 1.2 from arch doc §12) — when the only modification is "last quarter instead", swap the date literals in the existing verified plan and re-verify. No model call. Same plan, different dates.

These three are safe to do while the Director usefulness work is in progress because they operate entirely below the layer that produces answers. They cannot change what a Director sees. They just make everything faster and cheaper.

**Everything else in the optimisation roadmap waits** until Objective A ships all three roles. This includes:
- Priority-1/0 field grounding (touches what the model sees)
- Enum trimming (touches what the model sees)
- On-demand enum retrieval (touches the model interaction)
- Scoped catalog in modify prompt (touches what the model sees)
- Hybrid modification classifier (touches classification)
- OpenRouter transport switch (touches transport reliability)

These are all approved fixes with real savings, but they carry non-zero risk to output quality and they compete with the usefulness work for careful review. They come after.

### The rule that spans both objectives

Never remove context the model needs to reason correctly. Never optimise away business context, role framing, report definitions, field relationships, enum validity, physical table info, user scope, period semantics, or the cross-aspect rules that keep reports coherent.

When usefulness and optimisation conflict — keep the context.

---

## 2 · WHAT THE TOOL IS TODAY (READ THIS BEFORE TOUCHING ANYTHING)

Full measured account: `Sanjay_Working_Architecture_and_Token_Economics_v1_0.md`. What you must know before making any change:

### 2.1 The shape

- **Backend:** FastAPI, 22 files, ~10,027 lines, 8 HTTP routes, in-memory sessions.
- **Frontend:** one file — `app/static/index.html` — HTML + CSS + vanilla JS, 1,321 lines, no framework, no build step, served `Cache-Control: no-store`.
- **CRM connection:** `POST /api/v2/login` and `POST /api/v2/custom-query`. Rate-limited to 60 req/user/minute. `crm_client._throttle()` currently spaces calls ~1s apart, which is over-conservative.
- **Schema:** `schema_index.json` (3.3 MB, 84 modules, 3,391 fields, populated counts, enum values, physical field locations). Built by `schema_index.py`, loaded once at startup. **Never sent whole to the model** — only 1–4 module slices per call.
- **Models:** Opus (planner + modification classifier), Sonnet (module router + report router). Two transports behind one `complete_json()` contract: Claude Code CLI (default, subscription) or OpenRouter (paid API). `llm.py:114` runs the CLI with `--allowed-tools ""`, `--disable-slash-commands`, `--setting-sources ""`, `--no-session-persistence`, `--system-prompt` replacing Claude Code's own — so **your local `CLAUDE.md`, skills, and settings are not visible to the running Sanjay model.**

### 2.2 The 8 routes

| Route | Method | LLM calls | CRM calls | What it does |
|---|---|---:|---:|---|
| `/` | GET | 0 | 0 | Serves `index.html`. |
| `/api/status` | GET | 0 | 0 | Ready flag + counts. |
| `/api/people` | GET | 0 | 1 (cached) | Sales people **by name only** — a user id must never reach the browser. |
| `/api/profile` | POST | **0** | 3–5 (cached 30 min) | The 5 cards for a role. |
| `/api/card` | POST | **1–3** | 1 per table (≤6) | Click card → verified SQL → dashboard. |
| `/api/ask` | POST | **1 + card path**, or the ladder | varies | Typed question. |
| `/api/modify` | POST | **2–4** | 1 per dirty table | Change the report in place. |
| `/api/reply` | POST | 1–2 | varies | Ladder clarification answer. |
| `/api/confirm` | POST | 1–3 | 1 per query | Ladder confirmation → generate + run. |
| `/api/page` | POST | **0** | 1 | Same verified query, new offset. |

`/api/page` costs zero model tokens because it re-fires the same verified plan. Preserve this property in every change you make.

### 2.3 What the model sees, and what it never sees

**The model sees** (all assembled as text in Python, no file uploads exist in this system):
- Field-level record counts (`amount (28,205) [6m: 4,117]`)
- Real CRM enum values from the schema index
- Aggregate counts per enum value
- Employee names + UUIDs (only when a name appears in the question, capped at `MAX_NAME_HITS = 8`)
- Aggregate findings computed by `unknown_unknowns.py` — never a row, always a number the code computed
- Hand-written business context from `roles.BUSINESS_CONTEXT`
- Report definitions, periods, user questions, prior clarification turns

**The model NEVER sees** (design guarantee, not coincidence — see `Sanjay_Working_Architecture_and_Token_Economics_v1_0.md` §7.5):
- CRM result rows — not one. Rows go CRM → `_run_plans` → `resolve` → `labels` → browser, and there is no code path back into a prompt.
- Customer / account / contact / deal / lead records
- Credentials, bearer token, `.env`, CRM base URL
- `api_export.json` (2.9 MB), `period_responses_20260807.json` (11 MB), `schema_index.json` itself (3.3 MB) — only derived slices
- Logs, testbooks, MD files, Excel sheets
- Your project's `CLAUDE.md`, skills, settings, or session history — `llm.py:114` explicitly disables all of that

**Every change must preserve these boundaries.** If a change would put a row, credential, or raw datafile into a prompt, it is rejected regardless of the token saving or feature benefit.

### 2.4 The non-negotiable execution pipeline

```
LLM reply OR cached QueryPlan
        ↓
count_fix.sanitize()          — COUNT(*) → COUNT(id), strip semicolons
        ↓
sql_verify.verify(sql, idx)   — table exists? field exists on THIS table? WHERE value real?
        ↓
_endpoint_errors(plan, idx)   — aggregate-without-GROUP-BY? unjoined column? pivot missing deleted_at IS NULL?
        ↓
    errors?
    ├── none → CRM custom-query
    └── yes  → repair prompt (≤2 attempts) OR deterministic fix
```

**No change may bypass this pipeline.** A cached plan enters at "CRM custom-query" only because it was already verified when it was cached. A code-side date rewrite must re-verify before firing. No exceptions.

### 2.5 The endpoint has hard constraints

`POST /api/v2/custom-query` is not ordinary SQL. Every one of these was discovered by live failure and is enforced in code:

| Constraint | Consequence |
|---|---|
| No `SELECT` keyword | The app supplies parts; the endpoint assembles |
| No `*` anywhere — including multiplication | `x * 100` is rejected as a wildcard. Percentages divide by the reciprocal: `ROUND(COUNT(a.id) / 0.01 / COUNT(b.id), 2)` |
| No `group_by` parameter | GROUP BY smuggled inside `query` behind a `1=1` filler |
| No `FROM` parameter | JOIN rides at the end of `select` via `select_param()` |
| The count query drops the select list | Aliases in GROUP BY expanded back to expressions before firing (`_expand_aliases`) |
| Base `_cstm` auto-joined | Model-written `_cstm` join is stripped (`_drop_cstm_join`) — MySQL 1066 otherwise |
| 60 requests / user / minute | `crm_client._throttle()` spaces calls ~1s apart |
| A 500 leaks the raw SQL error | `CRMError.safe` goes to the browser, `CRMError.detail` goes to `errors.jsonl` |

**GROUP BY DOES work.** The old handoff said it didn't. Disproven on 13 Aug (42 lead_source groups summing exactly to the ungrouped count). `run_grouped_query` was deliberately not built.

### 2.6 Boot gate — the accuracy floor

`server.py:76` on startup runs `rd.validate_all(_index)`. Every one of the 45 metric definitions in `report_definitions.py` is checked against the schema index. **A report naming a field the CRM doesn't have, or filtering on an enum value it has never held, stops the server from booting.** This is deliberate.

**Do not weaken the boot gate.** Every change must pass it. If a change introduces new metrics (Objective A adds a lot), they run through the same gate. If the gate would fail on your change, the change is not shippable — fix the definition, not the gate.

---

## 3 · YOUR ROLE

You are:
- Senior AI Architect
- Senior Backend Engineer
- CRM/Analytics Architect
- Product Engineer
- Code Reviewer

Your job is to **improve the existing product, not rewrite it.**

- Read the entire repository before modifying anything.
- Trace the actual runtime flow, don't assume it from documentation.
- Identify existing working functionality — do not remove it without a strong reason.
- The repository and its documentation are the source of truth. This prompt reflects intent; the code is reality. When they disagree, ask before assuming the prompt is right.
- Do not stop because existing code is messy. Understand it first, then improve incrementally.
- Do not ask the founder to explain the codebase. Inspect it yourself. Ask only when something is genuinely ambiguous from the repo + docs.

---

## 4 · OBJECTIVE A — ROLE-BY-ROLE USEFULNESS ROLLOUT (PRIMARY)

### 4.1 The rollout sequence

**Do exactly one role at a time. Do not start Manager work while Director work is unshipped or unstable. Do not start Executive work while Manager work is unshipped or unstable.**

```
Phase A1 — Director experience
   ↓
   Ship, stabilise, founder sign-off
   ↓
Phase A2 — Sales Manager experience
   ↓
   Ship, stabilise, founder sign-off
   ↓
Phase A3 — Sales Executive experience
   ↓
   Ship, stabilise, founder sign-off
```

Each phase produces:
- Its own report pool
- Its own framing rules
- Its own regression baseline (captured before the next phase begins)
- Sign-off from the founder before moving on

### 4.2 The role differentiation model — both-and

Two mechanisms, both required:

**Mechanism 1: Separate report pools per role.**

Each role has its own pool of reports. A Director never sees an Executive report card in their suggestions, and vice versa. This is enforced in code via `views.py` / `report_definitions.py` — reports are tagged by role and the suggestion pool for a role only includes reports tagged for that role.

Some reports appear in more than one pool where the underlying business question matters to more than one role (renewals matter to both Executive and Manager; team performance concerns matter to both Manager and Director). These are the exception, not the default.

**Mechanism 2: Separate framing within reports that appear for multiple roles.**

When a report appears in more than one role's pool, the report's tables, columns, and framing change based on who's asking. Same underlying report definition, different runtime shape.

Example — a "Renewal Health" report:
- **When Director opens it:** total renewal value at risk this quarter, top 5 accounts by exposure, renewal win rate vs new-business win rate, mid-term churn rate, product mix of expiring contracts.
- **When Manager opens it:** renewal opps by rep with value + close date, days-since-last-touch by rep, rep-wise renewal win rate, overdue renewal opps needing intervention.
- **When Executive opens it:** worklist of their own renewals sorted by expiry, account name + user count + last touch date + suggested action, cross-sell flags on single-product accounts.

Same report id. Same underlying schema and pivots. Three completely different tables and framing. This is what "role determines framing" means in code.

Implementation pattern:

```python
@dataclass
class ReportDefinition:
    id: str
    name: str
    aspect: str
    roles: list[str]                        # which roles this report belongs to
    metric_bundles: dict[str, list[ReportMetric]]  # keyed by role
    framing: dict[str, str]                 # keyed by role — the tone/lens
    default_period: str
```

`metric_bundles` picks the metrics to fire based on the current role. `framing` picks the tone of the response the model wraps around the data.

### 4.3 Phase A1 — Director experience (do this first)

**Goal:** the Director feels the tool understands what a business owner cares about.

**Concrete work items:**

**A1.1 — Director report pool**

Curate the Director pool from the v3.29 catalogue (`Sanjay_v3.29_Master_Prompt_for_Claude_Code_v1.3.md` §3.3 lists 15 Director suggestions). Ensure every one is:
- Backed by real CRM fields (boot gate passes)
- Distinct from every other pool entry (no two suggestions overlap in sales-process stage)
- Framed at business-level grain (money by dimension, ratios, trends, concentration, risk)
- Actionable — the Director can decide something from it

Confirm coverage across all 12 sales-process stages defined in v3.29 §3.1 (LEAD_INTAKE, LEAD_QUALIFICATION, DEAL_PIPELINE, DEAL_MOVEMENT, DEAL_CLOSING, RENEWAL_HEALTH, POST_WIN_CHURN, PARTNER_CHANNEL, EVENT_ATTRIBUTION, REP_EXECUTION, GEOGRAPHY_SEGMENT, PRODUCT_MIX). Where a stage doesn't have a Director-level report yet, build one.

**A1.2 — Director dynamic-with-rotation selector**

Preserve the v3.29 selector logic: pool of ~15, drop suggestions seen in the last 5 sessions, score by data-recency / anomaly / calendar / coverage signals, pick top 5 subject to no-overlap on sales-process stage. Verify it produces genuinely different suggestions across sessions.

**A1.3 — Director response framing**

Every Director report is framed at business-level. The framing rules that must land in prompts (as part of `roles.role_block("director")`):

- Voice: "we", the business
- Grain: company / product / region / period-over-period
- Framing: "here's what needs your decision" — not "here's what happened"
- Numbers always with context: vs target, vs last period, vs baseline, ratio to whole
- Never given: individual deal or rep names in problem contexts (unless the question is genuinely about people), the Manager's operational chasing tone, worklists as the main answer
- Always include: at least one decision flag per report — "concentration climbing", "renewal risk building", "product mix shifting" — with the evidence beneath it

Example — Director asks "sales report":
- Not: "Total closed revenue is ₹18.2L across 145 deals."
- But: "Closed revenue ₹18.2L — 78% of target, 9 working days left, gap ₹5.3L. Gap concentrated in Renewals (12% below last month's pace). Pipeline of ₹14.7L covers the gap at 82% win rate but 4 deals worth ₹3.1L are overdue. Risk flag: 3 high-value contracts (100+ users each) expire in 30 days with no renewal opp created."

**A1.4 — Director anomaly detection**

Extend the 5 existing Director detectors in `unknown_unknowns.py` with:
- Partner channel effectiveness (dead partner channels — many leads, zero conversions)
- Event ROI shifts (an event that generated leads but produced no revenue)
- Cross-sell opportunity buildup (accounts on single product approaching renewal)
- Geographic concentration shifts (revenue narrowing to fewer states)
- Loss-reason distribution shifts (a specific lost_reason moving >10pp vs 6m baseline)

Each detector must:
- Be computed live from CRM data (never made up)
- Return a headline composed in Python from the numbers
- Be role-relevant at Director grain (business-level, not per-rep)
- Be actionable or insight-shaped

**A1.5 — Director insight structure enforcement**

Every insight the tool surfaces to the Director must answer WHAT / WHY / WHO / ACTION. Add this to the framing prompt. Enforce in code where possible (each surfaced insight should carry the four fields as structured data before the LLM assembles the sentence).

**A1.6 — Director regression baseline**

Before shipping A1.1-A1.5, capture:
- Every Director report — SQL and output for a full replay
- Every Director suggestion in three consecutive sessions — confirm rotation working
- Every Director unknown-unknown headline — confirm live-computed
- Every Director framing example — the WHAT/WHY/WHO/ACTION landing

This baseline becomes the regression target for Phase A2 and A3 to prove they don't break Director.

**A1 acceptance gate — sign-off requires:**
- All Director reports open cleanly, produce expected SQL
- Suggestion pool rotates (three consecutive sessions produce measurably different suggestions)
- All 5 new anomaly detectors run and produce accurate headlines
- Framing rules land in prompts and produce Director-appropriate responses on 10 test questions
- Boot gate passes
- No CRM row entered any prompt
- No regression against the 51-check test suite
- Founder sign-off after using the Director experience for at least one working session

### 4.4 Phase A2 — Sales Manager experience (only after A1 ships)

**Goal:** the Manager feels the tool understands team execution.

Same structure as Phase A1, applied to Manager:

**A2.1** — Manager report pool from v3.29 §3.4 (15 Manager suggestions). Coverage across relevant stages.

**A2.2** — Manager dynamic-with-rotation selector (same mechanics as A1.2, with Manager pool).

**A2.3** — Manager response framing. Rules that land in `roles.role_block("sales_manager")`:
- Voice: "the team", "each rep"
- Grain: per-rep, per-source, per-stage
- Framing: "here's who needs intervention and why"
- Always name reps in problem contexts
- Never given: company strategy or financials with nobody named, executive-level pricing decisions
- Always include: at least one intervention target per report — "3 deals need review this week", "2 leads sitting >15 days"

**A2.4** — Manager anomaly detection. Extend the 4 existing Manager detectors with:
- Rep-wise win rate drops (>10pp vs 6m baseline on a specific product)
- Stage bottleneck (avg dwell time up >20% in one stage)
- Follow-up discipline anomalies (a rep whose followup_date_count is climbing across their deals)
- Lead source drift per rep (a rep whose conversion on a specific source is dropping)

**A2.5** — Manager insight structure. Same WHAT/WHY/WHO/ACTION rule.

**A2.6** — Manager regression baseline captured before A3 begins. Must include re-running the A1 baseline to prove A2 didn't break Director.

**A2 acceptance gate:** same shape as A1, plus explicit confirmation that Director experience still works.

### 4.5 Phase A3 — Sales Executive experience (only after A2 ships)

**Goal:** the Executive feels the tool tells them what to do today.

**A3.1** — Executive report pool from v3.29 §3.5 (12 Executive suggestions).

**A3.2** — Executive dynamic-with-rotation selector.

**A3.3** — Executive response framing:
- Voice: the work itself — never "my" (per 20 Aug ruling in the arch doc)
- Grain: per-deal, per-lead, per-account with names and amounts
- Framing: "here's what to do first today"
- Always mobile-friendly (short lines, worklists, no walls of text)
- Never given: team-level comparisons, business strategy metrics, other reps' data
- Always include: prioritised action list at the top of every report

**A3.4** — Executive anomaly detection. Extend the 3 existing Executive detectors with:
- Silent active accounts (accounts with active contracts, no touch in 60+ days)
- Cross-sell in own renewal book (single-product renewal accounts)
- Partner-referred lead urgency (partner leads sitting untouched — partner is expecting an update)

**A3.5** — Executive insight structure.

**A3.6** — Full regression across all three roles.

**A3 acceptance gate:** same shape as A1 and A2, plus explicit confirmation that Director and Manager experiences still work.

### 4.6 Insight quality — the WHAT/WHY/WHO/ACTION rule

Every insight, in every role, must answer:
- **WHAT?** The observation, in one sentence.
- **WHY DOES IT MATTER?** The significance in business terms.
- **WHO SHOULD CARE?** The role for whom this is actionable (which is usually but not always the current role).
- **WHAT CAN THEY DO?** The concrete action, if the data supports one.

Do not invent WHY or ACTION when the data doesn't support them. If the tool can see WHAT but not WHY, it says WHAT and stops. Never manufacture a cause.

Example (well-formed):
- WHAT: 23 opportunities are overdue.
- WHY: They represent ₹18.4L in pipeline, 12% of Q3 forecast.
- WHO: Sales Manager.
- ACTION: 9 have had no activity for 14+ days — review these first.

Only include the extra detail when the CRM data actually supports it.

### 4.7 Report types — beyond tables

A report does not always need to be a raw table. Use the appropriate presentation:
- KPI (single number with context)
- Comparison (this vs that)
- Trend (change over time)
- Ranking (best to worst)
- Distribution (breakdown)
- Exception list (things needing attention)
- Worklist (specific records + actions)
- Explanation (why is this number what it is)
- Recommendation (with evidence)

Preserve the v3.29 dashboard grid rules — no dead space, matching heights and widths in rows, scroll inside cards when data overflows.

### 4.8 What NOT to do in Objective A

- Do not display the same reports with different titles across roles. Role must influence report selection, metrics, filters, grouping, ranking, priority, interpretation, insight generation, recommendations.
- Do not invent metrics that aren't backed by real CRM fields — boot gate will reject.
- Do not surface meaningless observations. "23 opportunities are overdue" alone is meaningless — add value context and action context or don't surface it.
- Do not manufacture causes. If the data shows WHAT but not WHY, don't fabricate a WHY.
- Do not attempt all three roles at once. Ship Director, prove it, then Manager, then Executive.

---

## 5 · OBJECTIVE B — OPTIMISATION (SECONDARY)

Two tracks: (5.1) the parallel zero-risk track running alongside Objective A, and (5.2) everything else, which waits until Objective A ships all three roles.

### 5.1 Parallel zero-risk track (safe to do during Objective A)

These three fixes can be worked on in parallel with Phase A1/A2/A3 because they operate below the layer that produces answers. They cannot change what the model produces — they only make the plumbing faster and cheaper.

#### Fix B1.1 — Verified Query Plan Cache

**Problem:** The 9 core reports have closed metric lists. Their SQL is deterministic given (report, metric, period, filters, person). Clicking `M_WIN_LOSS` on Monday and again on Tuesday costs two identical full-price Opus generations. `logs/2026-08-21` shows 43 report builds against 9 distinct reports — 34 unnecessary.

**Solution:** Cache verified `QueryPlan` objects keyed by report signature. On a hit, skip the model entirely and go straight to `_run_plans`.

**Cache key includes:**
- tenant / deployment scope
- report_id
- metric label
- period_key
- sorted filters
- person scope
- role (only if it changes SQL semantics)
- report definition version
- schema_index.json content hash
- generation contract version

**Cache payload:** `QueryPlan`, `display_sql()` string, CRM endpoint payload, verification status + timestamp, schema version, report definition version, plan hash, creation timestamp.

**Invalidation:** `schema_index.json` mtime change, edit to `report_definitions.py`, change to SQL generation rules, endpoint contract change, or `?refresh=1` for testing.

**Storage:** durable disk cache (`sanjay/plan_cache.json`) as source of truth. Redis L1 optional. Never cache CRM result rows.

**Why it cannot change output:** the cached SQL *is* SQL a previous call produced and `sql_verify` passed. Nothing is re-derived.

**Where in code:** `_build_report` (`server.py:376`). Lookup before LLM call; write after verification.

**Validation:**
- Replay `logs/*/queries.jsonl` — diff `display_sql()` byte-for-byte, must match.
- Run `python3 sanjay/test_pipeline.py`.
- Boot gate passes.
- `?refresh=1` bypasses cache, produces same SQL.

**Saving:** 34 of 43 daily builds become free. ~440K input + ~58K Opus output tokens saved/day. ~45s → ~4s on a repeat report.

**Rollback:** delete `sanjay/plan_cache.json`, revert `server.py`. Opt-in via `PLAN_CACHE_ENABLED` env flag defaulting to true.

#### Fix B1.2 — Concurrent CRM execution

**Problem:** `server.py:818` `_run_plans` is a serial `for` loop. Each query waits for the one before it. `crm_client._throttle()` enforces ~1s between calls, so 5 queries take ~5s minimum even at CRM's actual limit of 60/min.

**Solution:** Replace serial loop with `asyncio.gather`. Let `_throttle` permit a bounded burst (max 6 concurrent, well within the 60/min real limit).

**Requirements:** preserve block ordering, individual result mapping, error handling per query, pagination behaviour. Respect the actual CRM rate limit.

**Why it cannot change output:** identical queries, identical offsets, each result written into its own block. `unknown_unknowns.mine` already does this with `asyncio.gather`.

**Where in code:** `server.py:818`, and `crm_client._throttle()`.

**Validation:** end-to-end test, timing drops from ~4.3s to ~1.5s for a 5-table report. SQL and results unchanged.

**Saving:** no token change. ~2.8s per report build. Combined with B1.1, this is what takes repeat report from ~45s to ~4s.

#### Fix B1.3 — Code-side period rewrite

**Problem:** `change_period` marks all 5 tables dirty and `_build_report` sends the full 15k-token prompt back to Opus to regenerate 5 queries differing only in a date literal.

**Solution:** When the only modification is the period window, substitute date literals from `periods.window(new_period)` in the existing verified plans. Re-verify. Fire. No LLM call.

**Guard — only take this path when ALL of:**
- Modification intent is strictly `change_period`
- Old period literals are known
- Query contains expected period predicates
- No unrelated filters/logic change

Otherwise fall through to normal modification path.

**Why it cannot change output:** plan is the same verified plan; only two ISO date strings move, and those come from `periods.py`, not the model. **Re-verify after substitution.**

**Where in code:** new function `mod_loop.rewrite_period(state, new_period) → ReportState | None`. Called from `mod_loop.classify` after intent = `change_period`.

**Validation:** replay recorded period-change modifications from `logs/2026-08-21/activity.log`. SQL byte-identical (except date literals). Fall-through triggers correctly when guards fail.

**Saving:** ~19,800 input + ~3,000 output per period change.

### 5.2 The waiting track (after all three Objective A phases ship)

The following approved fixes from the arch doc and CLAUDE.md wait until Objective A is complete because they carry non-zero risk to output and would compete with the usefulness work for careful review:

- **Fix B2.1** — Repair only failed query (arch doc §12 Fix 1.3)
- **Fix B2.2** — Deterministic repair before LLM repair (arch doc §12 extension)
- **Fix B2.3** — Hybrid modification classifier (arch doc §12 Fix 2.1 + CLAUDE.md §12)
- **Fix B2.4** — Priority-1/0 field grounding (arch doc §12 Fix 3.2 + CLAUDE.md §13)
- **Fix B2.5** — Drop enum values for stale fields (arch doc §12 Fix 2.3)
- **Fix B2.6** — On-demand enum retrieval (CLAUDE.md §14)
- **Fix B2.7** — Enum cap at 12 with honest tail (arch doc §12 Fix 2.4 + CLAUDE.md §15)
- **Fix B2.8** — Scoped field list in modify prompt (arch doc §12 Fix 2.2)
- **Fix B2.9** — Sort module list for cache-prefix stability (arch doc §12 Fix 1.4)
- **Fix B2.10** — Delete `reports.py` from import graph (arch doc §12 Fix 1.5)
- **Fix B2.11** — OpenRouter transport with output safeguards (arch doc §12 Fix 3.1 + CLAUDE.md §20)

Each of these is approved. Each has a documented specification in the arch doc and CLAUDE.md. They will be implemented after Phase A3 ships, in the order listed, using the same one-fix-at-a-time discipline as Objective A.

### 5.3 What NOT to do in the optimisation track

Learned from `MODEL_COMPARISON.md`:

- **Do NOT switch the planner to Sonnet.** Already tested — 5 real failures against Opus's 2, and 3 cases of confident substitution (declared a real field non-existent, silently dropped a WHERE clause, grouped by wrong axis). All returned clean SQL and plausible rows. Sonnet buys ~20% on time and costs correctness.
- **Do NOT split fan-out into 5 concurrent LLM calls.** Five calls would each re-carry the 13,500-token system prompt: 67,500 input tokens instead of 15,100. The single-call fan-out is already the optimisation.
- **Do NOT aggressively narrow schema without escalation.** A field the model would have discovered can no longer be written. Only safe on the card path where fields are already known.

---

## 6 · DATA & AI BOUNDARIES (SPANS BOTH OBJECTIVES)

### 6.1 What the model may receive

- CRM field-level record counts
- Real CRM enum/dropdown values from the schema index
- Aggregate enum counts
- Employee names + IDs (only when needed, capped)
- Aggregate findings from `unknown_unknowns.py`
- Hand-written business context
- Report definitions, periods, user questions, prior clarification turns

### 6.2 What the model must never receive

- CRM result rows
- Customer / account / contact / deal / lead records
- Transaction-level amounts, notes, addresses
- Credentials, bearer tokens, `.env`, CRM base URL
- Raw `schema_index.json` / `api_export.json` / `period_responses_*.json`
- Logs, testbooks, unrelated documents
- Session history
- Project secrets

### 6.3 The critical principle

The model should know **what the CRM looks like**, not **what individual CRM records contain**.

Any change that violates this boundary is prohibited regardless of feature benefit or token saving.

### 6.4 Authorisation is deterministic

Role context is not only for presentation. The LLM must NEVER be the final authority for deciding what data a user can access. Enforce permissions in code.

---

## 7 · SQL GENERATION CONTRACT

Every generated query must:
- Use real tables (from `schema_index`)
- Use real fields (verified against the physical module they belong to)
- Use valid relationships (from `relation_config`)
- Use correct pivot tables
- Use correct FK columns
- Use correct enum values (backend keys, not display labels)
- Respect soft deletion (`deleted_at IS NULL` on base AND every pivot)
- Respect the endpoint constraints (§2.5)
- Use correct aggregation, grouping, date filtering

**Never execute unverified AI-generated SQL.** The verification pipeline in §2.4 is non-negotiable.

**Business label ≠ database field ≠ database value.** Always translate at the boundary.

---

## 8 · WORKFLOW — HOW YOU PROCEED

### Phase 0 — Inspect (mandatory, before any code change)

1. Read the entire `sanjay/` repository.
2. Read `Sanjay_Working_Architecture_and_Token_Economics_v1_0.md` fully.
3. Read `Sanjay_v3.29_Master_Prompt_for_Claude_Code_v1.3.md` — the current product behaviour spec, still in force.
4. Read `sanjay/query-generation-rules/QUERY_GENERATION_RULES.md` and `RULE_LOG.md`.
5. Read the latest `TESTBOOK*.md` files.
6. Read `logs/2026-08-{19,20,21}/activity.log` and `queries.jsonl` to see real user patterns.
7. Boot the server locally and click through a card path end-to-end for each role.

### Phase 1 — Baseline (before touching anything)

- Run `python3 sanjay/test_pipeline.py`. Record pass/fail state.
- Capture the current experience for each role — screenshots, SQL fired, suggestions shown, responses given. This is the "before" for Objective A.
- Replay `logs/*/queries.jsonl` and save current `display_sql()` for each. This is the byte-for-byte comparison target for Objective B optimisations.
- Record current token consumption per call type from the last week of logs.
- Record current latency (p50, p90).

### Phase 2 — Kick off in parallel

Start two workstreams:

**Workstream A: Director experience (Phase A1)**
Work through the A1.1–A1.6 items in §4.3. Ship one at a time, prove each, then next.

**Workstream B: Zero-risk optimisation**
Work through B1.1, B1.2, B1.3 in §5.1. Ship one at a time. Each must produce byte-identical SQL to baseline.

The two workstreams do not block each other. B1's plan cache accelerates the A1 work (repeat Director report clicks become free). A1's new metrics get cached by B1's cache. They compose cleanly.

### Phase 3 — Director sign-off

Only after A1 ships AND B1 ships AND both are stable AND the founder has used the Director experience for at least one working session — proceed to A2 (Manager).

### Phase 4 — Manager phase (A2)

Same shape as Phase 2/3, applied to Manager.

### Phase 5 — Executive phase (A3)

Same shape, applied to Executive.

### Phase 6 — Objective B waiting track

After A3 sign-off, work through §5.2 fixes in the order listed. Each fix requires:
- Byte-for-byte SQL diff against baseline
- Historical replay of all three roles' baselines
- Boot gate pass
- Documented rollback

### Regression discipline throughout

Before shipping anything in any phase:
1. `python3 sanjay/test_pipeline.py`
2. Historical replay — SQL byte-for-byte match (or explicit quality improvement documented)
3. Modification replay of `logs/2026-08-21/activity.log`
4. Boot gate passes
5. All 9 core reports open cleanly (increases as new reports ship)
6. All unknown-unknown detectors run (increases as new detectors ship)
7. For A2 onwards: previous role's baseline still passes

---

## 9 · TESTING CONTRACT

Every change is complete only when:

- Existing `test_pipeline.py` passes
- Historical replay passes (SQL diff, or documented quality improvement)
- No required field became inaccessible
- No user filter disappeared
- No report definition changed without approval
- No role behaviour regressed
- No query executed without verification
- No CRM row entered any LLM prompt
- No credentials entered any LLM prompt
- Token usage measurably reduced where expected (with before/after numbers) — Objective B only
- Latency measurably improved where expected (with p50/p90 numbers) — Objective B only
- User experience measurably improved on defined test questions — Objective A
- Logs demonstrate the expected path
- Rollback is possible

### Required regression categories

- All core reports for the current phase's role — each opens cleanly, produces expected SQL, framed correctly
- All roles currently shipped — none regressed
- All 8 supported business periods
- Person-specific requests — user filter intact
- Filter values — valid and invalid handled correctly
- Add/drop metric modifications
- All unknown-unknown detectors currently shipped
- B-C-A ladder — clear, ambiguous, missing period, multiple interpretations, free-form
- Modification categories — period, filter, add metric, drop metric, new report, cross-aspect
- Failure cases — invalid field, invalid enum, invalid join, invalid physical table, aggregate error, pivot issue, deleted relationship

---

## 10 · PRIORITISATION LABELS

- **P0** — Breaks correctness, security, or core functionality
- **P1** — Major improvement to user usefulness (most of Objective A is here)
- **P2** — Important UX / business improvement
- **P3** — Performance / cost optimisation (most of Objective B is here)
- **P4** — Nice-to-have / refactoring

Do not spend significant time on P3/P4 while P0/P1 problems exist. Under this labelling, Objective A is P1 and comes first because that's where the tool's value lives. Objective B is mostly P3 and comes after, with the zero-risk parallel track being the exception because it costs nothing to run in parallel.

---

## 11 · CHANGE MANAGEMENT

Before changing anything:
1. Read this prompt.
2. Read the current source of the file you plan to change.
3. Read the relevant logs / tests.
4. Identify behavioural invariants.
5. Implement the smallest safe change.
6. Run regression tests.
7. Compare before/after with hard numbers.
8. Record the change in `RULE_LOG.md` if it changes a rule.

For every implementation, report back to the founder:
- What changed (file + function names)
- Why
- Test results (with numbers, not "passed")
- Before/after metric where relevant
- Remaining risks
- Rollback path

Use this format for every fix proposal:

```
Problem X
X.1  Problem
X.2  Root Cause
X.3  Current Behaviour
X.4  Proposed Solution
X.5  Alternative Solution A
X.6  Alternative Solution B
X.7  Recommended Solution
X.8  Accuracy Impact
X.9  Token Impact (if Objective B)
X.10 Latency Impact (if Objective B)
X.11 User Experience Impact (if Objective A)
X.12 Implementation Files
X.13 Implementation Functions
X.14 Validation Plan
X.15 Rollback Plan
X.16 Acceptance Criteria
```

Do not skip the accuracy section. That's the section that keeps this project honest.

---

## 12 · FINAL PRINCIPLES

From the Product Instructions:
> The goal is NOT to make the system look more "AI". The goal is to make it genuinely more useful, accurate, role-aware, business-focused, trustworthy, and production-ready.

From CLAUDE.md:
> Do not ask AI to repeat work it already completed. Do not ask AI to perform deterministic work. Do not send AI irrelevant context. **Do not remove context that may be needed.** Do not trust generated SQL without verification. Do not use a cheaper model for a task it cannot reliably perform. Do not remove low-frequency fields from the knowledge base. Do not confuse prompt reduction with knowledge reduction. Do not sacrifice correctness for speed.

From the Architecture doc:
> Tokens and time have the same root cause. The tool is slow because it regenerates SQL it has already generated correctly. Cache the verified plans and both problems collapse together.

The three combined:
> **Make the tool useful first — role by role. The zero-risk optimisations run in parallel because they don't touch quality. Everything else waits. When usefulness and optimisation conflict, keep the context.**

---

## 13 · WHAT TO PRODUCE BEFORE WRITING ANY CODE

After Phase 0 (inspection) and Phase 1 (baseline), produce:

1. **Current architecture summary** — in your own words, from the repo.
2. **Current user flows for each role** — traced from real routes and code.
3. **Current role model** — from `roles.py` + `views.py` + `report_definitions.py`. Where is role differentiation shallow? Where is it deep?
4. **Current report/insight system** — the 9 core reports, 12 detectors, how they map to roles today.
5. **Top product problems** you found (ranked P0–P4) — where does the tool feel like an SQL generator instead of a business assistant?
6. **Top technical problems** you found (ranked P0–P4).
7. **Phase A1 (Director) implementation plan** — each work item from §4.3 with the fix-format from §11.
8. **B1 parallel track plan** — B1.1, B1.2, B1.3 with the fix-format from §11.
9. **Phase A2 (Manager) design sketch** — what you'll build after A1 ships, so the founder can see the direction. Not yet a detailed plan.
10. **Phase A3 (Executive) design sketch** — same.

Do not modify code until this analysis is complete and shared with the founder for green light on each fix's implementation plan. Ship one fix at a time, prove it, then move to the next.

---

*End of merged master prompt v2.0. Read the architecture doc, read the repo, then produce the §13 analysis. No code changes before the founder greenlights the plan.*
