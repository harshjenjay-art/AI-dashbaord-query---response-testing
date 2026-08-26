---
title: Sanjay — §13 Analysis & Phase A1 Plan
version: 1.0
date: 2026-08-24
produced_for: Sanjay_Master_Implementation_Prompt_v2.0.md §13
state_measured_at: 2026-08-24 14:20 IST
tags: [sanjay, analysis, phase-a1, director, role-suggestions]
---

# §13 Analysis — Read Before Any Code Change

> [!warning] The repo has moved since the architecture doc was written
> `Sanjay_Working_Architecture_and_Token_Economics_v1.0.md` measured **9 reports / 45 metrics / 12 wired detectors**. As of this morning (file mtimes 09:50–10:56 today) the repo is at **19 reports / 88 metrics / 0 wired detectors**, and a new file `app/selector.py` (302 lines) exists. A substantial part of v1.3 §2 and §3 has already been implemented.
>
> Every number below is re-measured against the working tree as it stands now, not against the architecture doc. **The architecture doc's §13 inventory is stale and should be re-run before it is quoted again.**

---

## 1 · Current architecture summary

Unchanged in shape from the architecture doc: FastAPI backend, one-file vanilla-JS frontend, schema index of 84 modules / 3,391 fields loaded once at boot, two-stage grounding, Opus planner behind a verify-and-repair loop, `POST /api/v2/custom-query` as the only data endpoint.

What changed today, in the suggestion layer only:

| | Architecture doc (22 Aug) | Working tree (24 Aug) |
|---|---|---|
| Reports | 9 (3 per role, fixed) | **19** (7 / 6 / 6) |
| Metrics | 45 | **88** |
| Stage tags on reports | none — only 9 role-generic `aspect`s | **`Report.stage`, all 19 tagged** |
| Selection | `rd.for_role(role)[:CORE]` — first 3, always | **`selector.pick()` — scored, rotated, no-overlap** |
| Cards per screen | 3 core + 2 mined | **5, one pool, no core/found split** |
| Unknown-unknown detectors | 12, wired into `/api/profile` | **12, present, completely unwired** |
| Boot gate | 45 metrics clean | **88 metrics clean — verified just now** |

The v1.3 §2.6 instruction ("the core/unknown split is dropped, everything is one pool") has been followed for the split. It has **not** been followed for the second half of the same sentence — the detectors were meant to be *folded into* the pool as anomaly-driven members, and instead they were disconnected.

---

## 2 · Current user flow, per role

Identical for all three roles today — which is itself part of the finding.

```mermaid
graph LR
    G["Role gate<br/>Director / Manager / Executive<br/>+ optional person"] --> P["POST /api/profile"]
    P --> S1["selector.scores(role, crm)<br/>12 stage probes, parallel,<br/>8s deadline, 30-min cache"]
    S1 --> S2["selector.pick(role, person, scored)<br/>rank → no-overlap on stage → top 5"]
    S2 --> S3["selector.remember()<br/>rotation state, in-memory"]
    S3 --> C["5 cards"]
    C --> CL["POST /api/card"]
    CL --> ST["mod_loop.from_report()<br/>metrics are FIXED per report"]
    ST --> B["views.seed → Opus → verify → CRM → grid"]

    style S1 fill:#0ea5e9,color:#fff
    style ST fill:#f59e0b,color:#000
```

`state_for()` now rejects a card whose `report.role` is not the current role — so a Director genuinely cannot open a Manager's report even by id. **Role isolation is real and enforced in code.** That is a solid foundation and should not be touched.

---

## 3 · Current role model — where it is deep, where it is shallow

### Deep (leave alone)

| Mechanism | Where | Status |
|---|---|---|
| Report pool filtered by role | `rd.pool()` — `[r for r in ALL_REPORTS if r.role == role]` | ✅ Mechanism 1 of v2.0 §4.2 is **done** |
| Card-id authorisation | `views.state_for()` rejects cross-role ids | ✅ deterministic, not LLM-decided (v2.0 §6.4 satisfied) |
| Role framing in the prompt | `roles.role_block()` — asks / job / wants / framing / grain / grain_allowed / voice / must_have / must_not / shape / tone / never_show | ✅ substantial, ~473 tokens, injected on **every** turn including the confirmed generate turn |
| Person scope | `role_block(person)` + `_name_facts()` → real `assigned_user_id` filter | ✅ id resolved from the `users` table, never from the prompt |
| Business baselines | `roles.BUSINESS_CONTEXT` — 21% lead conversion, 82% win rate, 52/39/8 deal mix, 79% Tally concentration, the three "discontinue" traps, "targets are not in this CRM" | ✅ 664 tokens, injected every call |

### Shallow (this is the work)

| Gap | Evidence | Impact on the stated goal |
|---|---|---|
| **Pool depth** | Director 7 (target 15), Manager 6 (15), Executive 6 (12) | Rotation barely functions — see §5 P1.1 |
| **Stage coverage** | 10 of 12 stages have a report. **EVENT_ATTRIBUTION and POST_WIN_CHURN have none.** | Two parts of the sales process cannot be suggested at all |
| **Manager stage spread** | 6 reports across only **5** distinct stages (`D_PIPELINE` and `M_COVERAGE` both `DEAL_PIPELINE`) | The no-overlap rule can field exactly 5 — so a Manager sees **the same 5 every single time**, and the relaxation branch fires |
| **Anomaly signal** | `selector.scores()` has a data term and a calendar term. **There is no anomaly term.** | v1.3 §2.2's third signal is absent |
| **Data signal granularity** | `scores()` keys the data weight on `report.stage`, so every report sharing a stage gets an identical score | "Is there fresh data *this report* would highlight" is not what is measured |
| **Role-keyed metric bundles** | `Report.role` is a single `str`; `Report.metrics` is one flat list. No `metric_bundles: dict[role, …]`. | Mechanism 2 of v2.0 §4.2 does **not** exist |
| **Insight structure** | No WHAT/WHY/WHO/ACTION anywhere in the code or the prompts | v2.0 §4.6 unimplemented |
| **Stale comment** | `server.py:240` still documents "the other two are found by looking at the live CRM" | The code no longer does this; the docstring lies |

---

## 4 · Current report / insight system

**19 reports, 88 metrics, boot gate clean (verified: 0 problems).**

| Role | Pool | Distinct stages | Reports |
|---|---:|---:|---|
| Director | 7 | 7 | `D_CLOSED_BUSINESS` (DEAL_CLOSING, 6 tables) · `D_PIPELINE` (DEAL_PIPELINE, 5) · `D_RISK` (RENEWAL_HEALTH, 4) · `D_PARTNER` (PARTNER_CHANNEL, 4) · `D_PRODUCT_MIX` (PRODUCT_MIX, 4) · `D_SOURCE_ROI` (LEAD_INTAKE, 5) · `D_GEOGRAPHY` (GEOGRAPHY_SEGMENT, 4) |
| Sales Manager | 6 | **5** | `M_TEAM_PERF` (REP_EXECUTION, 5) · `M_LIVE_PIPELINE` (DEAL_PIPELINE, 5) · `M_WIN_LOSS` (DEAL_CLOSING, 5) · `M_LEAD_QUALITY` (LEAD_QUALIFICATION, 5) · `M_DRIFT` (DEAL_MOVEMENT, 5) · `M_COVERAGE` (DEAL_PIPELINE, 5) |
| Sales Executive | 6 | 6 | `E_DEALS_TO_CLOSE` (DEAL_PIPELINE, 5) · `E_LEADS_TO_WORK` (LEAD_INTAKE, 5) · `E_RENEWALS` (RENEWAL_HEALTH, 5) · `E_TRACTION` (DEAL_MOVEMENT, 4) · `E_WON` (DEAL_CLOSING, 4) · `E_PARTNER_BOOK` (PARTNER_CHANNEL, 3) |

**The 12 detectors in `unknown_unknowns.py` (918 lines) are dead code.** `grep` for `unknown_unknowns` in `views.py` and `server.py` returns nothing. They still work — they are just never called.

---

## 5 · Top product problems, ranked

### P0 — none

Correctness, security and the data boundary are all intact. Boot gate clean, role isolation enforced in code, no CRM row reaches a prompt.

### P1.1 — The pool is too shallow for rotation to mean anything

**Director sees 5 of 7. Manager sees 5 of 6 across 5 stages — which is to say, the same 5 every time.** The no-overlap rule (§2.3) and the rotation penalty (`STALENESS = 0.55`) are both implemented correctly and both are starved of candidates. The author of `selector._staleness()` saw this coming and documented it in the docstring: *"With a pool of seven and five slots, 'too few' is every time."*

Against the stated goal — suggestions specific to the role — the Manager's screen is currently **not** dynamic at all.

### P1.2 — The anomaly signal is missing, so the data barely steers the choice

v1.3 §2.2 specifies three ranking signals. Two are built:

```python
out[report.id] = BASE_SCORE + data + boost.get(report.stage, 0.0)
```

`data` is a stage-level liveness count. `boost` is the calendar. **There is no anomaly term**, and the 12 detectors that computed real anomalies against live CRM data are unwired.

This is the sharpest gap against "suggestions must be specifically based on CRM fields". Today the selector asks *"does this part of the CRM have records in it?"* — a question that returns the same answer every morning for an established tenant. It does not ask *"is anything unusual here right now?"*, which is the question that makes a suggestion worth reading.

### P1.3 — The data signal is stage-level, not report-level

`D_RISK` (RENEWAL_HEALTH) scores on "active contracts ending within 90 days" — correct for that report. But any second RENEWAL_HEALTH report would receive the identical score regardless of what it shows. As the pool grows to 15 per role (P1.1), reports will start sharing stages and the data signal degrades to a constant.

### P2.1 — Two sales-process stages cannot be suggested at all

`EVENT_ATTRIBUTION` and `POST_WIN_CHURN` have no report in any pool. `selector.STAGE_PROBES` probes both on every refresh — two CRM round-trips per cache miss whose results can never influence anything.

`POST_WIN_CHURN` matters here specifically: `roles.BUSINESS_CONTEXT` already warns that three different things are called "discontinue", and mid-term churn is the one the Director is told to watch.

### P2.2 — Mechanism 2 (role-keyed metric bundles) does not exist

Every report belongs to exactly one role today, so nothing is currently broken. But v2.0 §4.2 asks for it explicitly, and the moment a shared report is wanted — "Renewal Health" read three ways — there is no structure to hang it on.

### P2.3 — Insight structure (WHAT / WHY / WHO / ACTION) is unimplemented

Nothing in the prompts or the code carries these four fields. The `empty` message in `_report_payload` is the closest thing to an insight the tool produces.

### P3 — `unknown_unknowns.py` is 918 lines of unreachable code

Either fold it back in (P1.2) or delete it. Leaving it is how someone later assumes the tool has anomaly detection when it does not.

### P4 — Stale docstring at `server.py:240`

---

## 6 · Top technical problems

| # | Problem | Rank |
|---|---|---|
| T1 | No verified-plan cache. Re-measured: the pool doubled, so repeat builds went **up**, not down. | P3 |
| T2 | `_run_plans` still serial; `_throttle` still ~1 s | P3 |
| T3 | `change_period` still regenerates all tables through Opus | P3 |
| T4 | Selector adds **12 CRM probes** per cache miss on top of the report's own queries | P3 |
| T5 | OpenRouter path still `max_tokens=4000` against a measured 4,565-token reply | P2 — latent, fires only on transport switch |
| T6 | `reports.py`, 627 lines, still unimported | P4 |

T4 is new since the architecture doc and worth stating plainly: the role screen went from **0 LLM + 3–5 CRM calls** to **0 LLM + 12 CRM calls**. Still zero model tokens, still inside the 8-second deadline, still cached 30 minutes — but it is a real cost that did not exist two days ago, and two of those twelve probes feed stages with no reports.

---

## 7 · Phase A1 — Director implementation plan

Ordered so each step is independently shippable and provable. **A1.0 is new** — it did not exist in v2.0 §4.3 because v2.0 was written before this morning's changes.

---

### Problem A1.0 — Restore the anomaly signal (fold the detectors into the pool)

**A1.0.1 Problem.** The selector ranks on data-liveness and calendar only. The anomaly signal from v1.3 §2.2 is absent, and the 12 detectors that computed it are unwired.

**A1.0.2 Root cause.** v1.3 §2.6 dropped the "3 core + 2 found" split. The split was removed; the folding-in that was supposed to replace it was not done.

**A1.0.3 Current behaviour.** `views.cards()` calls `selector` only. `unknown_unknowns.mine()` has no caller.

**A1.0.4 Proposed solution.** Add an `anomaly` term to `selector.scores()`. Each Director detector is mapped to the pool report whose stage it speaks to; when a detector fires, that report's score is raised by the detector's own `score` field, and the detector's headline is carried onto the card as a one-line reason. Detectors keep computing in Python from live numbers — the model is not involved and no row enters a prompt.

**A1.0.5 Alternative A.** Make each detector its own pool entry (literal v1.3 §2.6). Truer to the spec, larger change, and a detector that does not fire has to render as "no anomaly right now" — a weak card.

**A1.0.6 Alternative B.** Leave detectors out; grow the pool only. Cheapest, but leaves the screen saying the same thing every morning, which is the problem being solved.

**A1.0.7 Recommended.** The proposed solution. It restores the third signal with the least new surface, and it makes an existing 918-line asset live again. Revisit Alternative A once the pool reaches 15.

**A1.0.8 Accuracy impact.** None to SQL. Detector headlines are already computed in code from CRM numbers. Card ordering changes — which is the intent — so the A1.6 baseline must be captured **before** this ships.

**A1.0.11 UX impact.** The Director's top card becomes the thing that is actually unusual today, with the evidence on it.

**A1.0.12 Files.** `app/selector.py`, `app/views.py`, `app/unknown_unknowns.py` (mapping only).
**A1.0.13 Functions.** `selector.scores()`, `selector.anomaly_weights()` (new), `views._card()`.

**A1.0.14 Validation.** Detectors run and return live numbers; a report whose detector fires outranks one whose detector does not; `/api/profile` stays under its deadline; boot gate passes; no row in any prompt.

**A1.0.15 Rollback.** `ANOMALY_SIGNAL_ENABLED=false` — score falls back to `data + calendar`.

**A1.0.16 Acceptance.** All 5 Director detectors fire against live data and measurably move the ranking.

---

### Problem A1.1 — Grow the Director pool 7 → 15

**Proposed.** Add the 8 missing v1.3 §3.3 entries: `D8` Event ROI (**EVENT_ATTRIBUTION** — closes a stage gap), `D9` Team Performance Overview, `D10` Sales Velocity, `D11` Revenue Concentration, `D12` Loss-Reason Shift, `D13` Renewal Slippage, `D14` Cross-Sell Opportunity, `D15` Monthly Review Pack. Add one **POST_WIN_CHURN** entry (won-then-refunded + mid-term churn) — v1.3 §3.3 folds this into D3, but as its own entry it closes the second stage gap and gives the no-overlap rule a 9th distinct stage to work with.

**Accuracy impact.** Each new report is 4–5 metrics through `validate_report()` at boot. A metric naming a field the CRM lacks stops the server — so the risk is a failed boot, not a wrong number. **Check `opportunities_cstm.expected_closedate_count_c` and `followup_date_count_c` exist and are populated before writing D10/D13**; the architecture doc records `opportunities.city` as a zero-population trap, and `com_referral_partner_c` as a 1–2 record trap.

**Validation.** Boot gate passes with 15 Director reports; each opens cleanly and produces expected SQL; ≥9 distinct stages so rotation has room.

---

### Problem A1.2 — Make the data signal report-level

**Proposed.** Let a report optionally carry its own probe (`Report.probe`), falling back to the stage probe when absent. Give the anomaly-driven entries from A1.1 the probe that matches what they claim.

**Accuracy impact.** None to SQL — probes are `COUNT(id)` only. Ranking changes.

---

### Problem A1.3 — Director framing

`roles.role_block("director")` already carries voice / grain / must_not / never_show / shape / tone and the 20 Aug founder ruling on naming people. Missing from v2.0 §4.3:

- "Numbers always with context: vs last period, vs baseline, ratio to whole"
- "At least one decision flag per report, with the evidence beneath it"

**Note a conflict to resolve before writing this.** v2.0 §4.3 says *"vs target"*, and `roles.BUSINESS_CONTEXT` says: *"There is no target, quota or budget field anywhere. Never estimate one, never imply attainment."* The v2.0 worked example ("₹18.2L — 78% of target") **cannot be produced from this CRM.** I will implement "vs last period / vs baseline / ratio to whole" and leave "vs target" out unless you tell me a target source exists.

---

### Problem A1.4 — Director anomaly coverage

A1.0 rewires the existing 5. This adds the 5 new ones from v2.0 §4.3: partner-channel effectiveness, event ROI shift, cross-sell buildup, geographic concentration shift, loss-reason distribution shift. Each computed live, headline composed in Python, business-level grain.

---

### Problem A1.5 — Insight structure

`UnknownFact` gains `what` / `why` / `who` / `action` as separate fields, populated in Python. `why` and `action` stay empty when the data does not support them — no manufactured causes (v2.0 §4.6).

---

### Problem A1.6 — Director regression baseline

**Capture before A1.0 ships, not after.** A1.0 deliberately changes card ordering, so a baseline taken afterwards records the new behaviour as if it were the old.

Capture: every Director report's `display_sql()` and output · three consecutive `/api/profile` calls · every detector headline with its live numbers · `test_pipeline.py` result · token and latency p50/p90.

---

## 8 · B1 parallel track

Unchanged from v2.0 §5.1 in design; re-costed against today's pool.

| Fix | Re-costed | Note |
|---|---|---|
| **B1.1** verified plan cache | **Better than v2.0 says.** 19 reports × ~8 period/filter combinations is still a small, highly repeated key space. | Cache key must include `report.stage` and the report-definition version — the file changed twice today |
| **B1.2** concurrent CRM | **Better than v2.0 says.** Now also applies to the selector's 12 stage probes — though `stage_weights()` already uses `asyncio.gather`, so the win is in `_run_plans` and in letting `_throttle` burst | |
| **B1.3** code-side period rewrite | Unchanged | Must re-verify after substitution |

Sequencing note: **B1.1 depends on A1.1 settling.** Caching plans against a report-definition file that is being edited daily means either a stale cache or a cache that never hits. Land the Director pool first, then cache.

---

## 9 · Phase A2 sketch — Sales Manager

The Manager is **worse off than the Director today**: 6 reports across 5 stages means the screen is fixed. A2 must add ~9 entries and, critically, spread them across stages — `M6` renewal book by rep (RENEWAL_HEALTH), `M7` partner by rep (PARTNER_CHANNEL), `M15` geography by rep (GEOGRAPHY_SEGMENT) each add a stage the Manager pool does not currently touch. Manager framing (`must_have`: reps named or specific deals listed) is already in `roles.py` and is strong.

## 10 · Phase A3 sketch — Sales Executive

6 across 6 stages — rotation works, just barely. Add `E4` deal prep, `E5` daily action list, `E8` cross-sell in own renewals, `E9` new deals created, plus the two anomaly entries. The 20 Aug "never say *my*" ruling is already enforced in `roles.py`.

---

## 11 · What I need from you before writing code

1. **Greenlight the order:** A1.6 baseline → A1.0 anomaly rewiring → A1.1 pool growth → A1.2 report-level probes → A1.3 framing → A1.4 new detectors → A1.5 insight structure.
2. **The "vs target" conflict** (§7 A1.3) — confirm there is no target field, or tell me where one lives.
3. **Who else is editing this repo.** `report_definitions.py`, `views.py`, `selector.py`, `mod_loop.py` and `periods.py` all changed between 09:50 and 10:56 today. If another session is mid-flight on the Director pool, I should not be editing the same files.
4. **`unknown_unknowns.py`** — fold back in (my recommendation) or delete.
