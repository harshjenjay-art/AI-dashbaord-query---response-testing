---
title: Sanjay — Working Architecture & Token Economics
version: 1.0
date: 2026-08-21
scope: sanjay/ (backend + frontend), measured against the live code and the real logs
tags: [architecture, sanjay, crm, llm, tokens, sangam]
---

# Sanjay — How the Whole Thing Actually Works

> [!abstract] What this document is
> A complete, measured walk through the tool: every file, what talks to what, exactly what text is sent to the model on each call, how many tokens that costs, why the usage limit runs out so fast, and what can be changed to fix it **without changing a single answer the model produces**.
>
> Every number in here is measured — either computed from the live `schema_index.json` or read out of `sanjay/logs/`. Nothing is estimated from memory.

---

## 1. The one-paragraph version

A person picks a **role** (Director / Sales Manager / Sales Executive). The server hands back **five report cards** — three written down in code, two mined out of the live CRM that morning. Clicking a card sends a fixed bundle of 4–5 table definitions to **Claude Opus**, which writes the SQL for all of them in **one** reply. That SQL is **verified against a schema index** of the real CRM before it is allowed to run, repaired by the model if it fails, then fired at `POST /api/v2/custom-query`. The rows come back, get user-IDs swapped for names and raw keys swapped for labels **in code**, and land in a grid of tables in the browser. Underneath the grid is a text box: typing "last quarter instead" changes *that same report* in place rather than starting a new one.

The model is used for exactly four jobs. It never sees a single row of CRM data.

---

## 2. Repository map — everything, counted

### 2.1 The application (`sanjay/app/`) — 22 files, 10,027 lines

| File | Lines | Job |
|---|---:|---|
| `server.py` | 970 | FastAPI app. 8 HTTP routes, startup gate, in-memory session state. |
| `bca.py` | 1,401 | The B-C-A clarification ladder, `QueryPlan`, the **planner system prompt**, verify + repair loop. |
| `unknown_unknowns.py` | 901 | 12 detectors that mine the live CRM for the two "found" cards. No model involved. |
| `report_definitions.py` | 742 | The **9 core reports**, 45 closed metric definitions, startup validator. |
| `mod_loop.py` | 629 | `ReportState` + the "change it in place" loop and its classifier prompt. |
| `reports.py` | 627 | Legacy suggester. **Not imported by `server.py` any more** — dead weight on the v3.29 path. |
| `labels.py` | 385 | Backend column names → the labels the user sees in their CRM. Formats money/dates. |
| `llm.py` | 335 | Two transports (`claude-code` CLI / OpenRouter) behind one `complete_json()`. |
| `grounding.py` | 310 | Turns the schema index into prompt text. **The single biggest token spender.** |
| `roles.py` | 305 | Role framing, `BUSINESS_CONTEXT`, the 28 reference reports. |
| `crm_client.py` | 299 | Login, token refresh, 60 req/min throttle, error sanitising. |
| `periods.py` | 239 | The business calendar (Indian FY, 1 Apr). Computed fresh, never hardcoded. |
| `views.py` | 195 | Assembles the 5 cards; turns a click into a seeded conversation. |
| `resolve.py` | 192 | UUID → person's name, after the rows are home. |
| `router.py` | 179 | Typed question → one of the 5 cards on screen. |
| `activity.py` | 175 | Human-readable daily log. |
| `querylog.py` | 166 | Every *answered* question, machine-readable. |
| `combine.py` | 166 | Merges fanned-out results on a shared group key. |
| `errlog.py` | 146 | Every failure, with the raw upstream response. |
| `trial.py` | 140 | Ranks parallel pivots by coverage. **Off the request path** (see `server.py:716`). |
| `config.py` | 127 | `.env` loader + `Settings`. |
| `process.py` | 77 | "How selling actually works here", read off live enum counts. |
| `static/index.html` | 1,321 | **The entire frontend.** One file: HTML + CSS + vanilla JS. No framework, no build step. |

### 2.2 Supporting tools (`sanjay/`) — 9 files, 2,254 lines

| File | Lines | Job |
|---|---:|---|
| `schema_index.py` | 619 | Builds/loads the schema index. Answers: does this table exist, does this field exist, where does it *physically* live, is this WHERE value real. |
| `sql_verify.py` | 418 | Checks generated SQL against the index **before** it is fired. |
| `port.py` | 238 | Ports standalone SQL into `rest_data` parts. |
| `schema_fetch.py` | 206 | Rebuilds the schema source from 3 live CRM endpoints (~104 calls, ~2 min). |
| `count_fix.py` | 188 | Scope-aware `COUNT(*)` → `COUNT(id)` rewrite + pre-flight sanitising. |
| `pivot_probe.py` | 158 | Asks the DB which of several parallel pivots actually carries data. |
| `test_pipeline.py` | 294 | End-to-end harness. |
| `check_library.py` / `audit_probe.py` | 133 | One-off probes. |

### 2.3 Data files on disk

| File | Size | Read by | Sent to the model? |
|---|---:|---|---|
| `sanjay/schema_index.json` | 3.3 MB | `schema_index.load()` at startup | **Never whole.** A ~2.8k-token catalogue or a ~2–8.5k-token per-module slice is derived from it. |
| `period_responses_20260807.json` | 11 MB | `schema_index.build()` only | ❌ Never |
| `sanjay/api_export.json` | 2.9 MB | `schema_index.build()` only | ❌ Never |
| `sanjay/pivot_probe.json` | 1.4 KB | `grounding._pivot_entry()` | ✅ Only the line for an ambiguous pivot actually in scope |
| `sanjay/ported_queries.json` | 37 KB | `port.py` | ❌ Never |
| `sanjay/.env` | 942 B | `config.py` | ❌ **Never — credentials never leave the process** |
| `TESTBOOK*.md` (4 files) | 634 KB | Humans only | ❌ Never |
| `MD files/*.md` (12 files) | — | Humans only | ❌ Never |
| `logs/<date>/*` | — | Humans / debugging | ❌ Never |

> [!important] There are no file attachments anywhere in this system.
> Nothing is uploaded to the model. Every byte the model sees is **assembled as plain text in Python** by `grounding.py`, `process.py`, `periods.py`, `roles.py`, `views.py`, `mod_loop.py` and `router.py`. There is no file API, no vector store, no RAG index, no document upload.

---

## 3. The shape of the system

```mermaid
graph TB
    subgraph Browser["FRONTEND — static/index.html (1 file)"]
        GATE["Role gate<br/>Director / Manager / Executive"]
        CARDS["5 report cards"]
        GRID["Dashboard grid<br/>tables + pagers"]
        MOD["'Change anything?' box"]
        PROOF["&lt;details&gt; Show the queries behind this"]
    end

    subgraph API["BACKEND — FastAPI (server.py)"]
        P["/api/profile"]
        C["/api/card"]
        A["/api/ask"]
        M["/api/modify"]
        R["/api/reply"]
        PG["/api/page"]
        S["/api/status · /api/people · /api/confirm"]
    end

    subgraph Brain["DECISION LAYER"]
        VIEWS["views.py<br/>3 core + 2 found"]
        UU["unknown_unknowns.py<br/>12 detectors"]
        RD["report_definitions.py<br/>9 reports · 45 metrics"]
        ROUTER["router.py<br/>question → card"]
        MODL["mod_loop.py<br/>ReportState"]
        BCA["bca.py<br/>planner + ladder"]
    end

    subgraph Ground["GROUNDING — what the model is allowed to know"]
        SI["schema_index.json<br/>84 modules · 3,391 fields"]
        GR["grounding.py"]
        PR["process.py"]
        PE["periods.py"]
        RO["roles.py"]
    end

    subgraph Out["EXECUTION"]
        VER["sql_verify.py + count_fix.py"]
        CRM["crm_client.py → POST /api/v2/custom-query"]
        POST["resolve.py · labels.py · combine.py"]
    end

    LLM(["LLM<br/>claude CLI (opus/sonnet)<br/>or OpenRouter"])

    GATE --> P --> VIEWS
    VIEWS --> RD & UU
    CARDS --> C --> MODL
    MOD --> M --> MODL
    GRID --> PG --> CRM
    A --> ROUTER
    ROUTER -.->|no match| BCA
    MODL --> BCA
    BCA --> GR
    GR --> SI
    BCA -->|4 kinds of call| LLM
    LLM -->|JSON only| BCA
    BCA --> VER --> CRM --> POST --> GRID
    PR & PE & RO --> BCA
    UU --> CRM

    style LLM fill:#8b5cf6,color:#fff
    style SI fill:#0ea5e9,color:#fff
    style VER fill:#16a34a,color:#fff
```

---

## 4. Backend — startup

`server.py:76` `@app.on_event("startup")` does five things, in order:

1. **`si.load()`** — reads `schema_index.json` (3.3 MB) into memory. Result: **84 modules, 3,391 fields**, their enum keys, their record counts, and where each field *physically* lives (main table / `_cstm` companion / pivot).
2. **`LLMClient()`** — picks the transport from `.env`. Current setting: `LLM_PROVIDER=claude-code`, `CLAUDE_MODEL=opus`, `CLAUDE_ROUTER_MODEL=sonnet`.
3. **`SangamCRMClient()` + `resolve.UserNames`** — the CRM connection and the id→name map (584 users, cached).
4. **`activity.archive_loose()`** — sweeps stray log files into `logs/archive/<stamp>/`.
5. **`rd.validate_all(_index)` — the boot gate.** Every one of the 45 metric definitions is checked against the schema index. A report naming a field the CRM does not have, or filtering on an enum value it has never held, **stops the server from booting**. This is deliberate: a broken report should fail at start, not at 4 pm in front of whoever clicked it.

---

## 5. Backend — the eight routes

| Route | Method | LLM calls | CRM calls | What it does |
|---|---|---:|---:|---|
| `/` | GET | 0 | 0 | Serves `index.html` with `Cache-Control: no-store`. |
| `/api/status` | GET | 0 | 0 | Ready flag, module/field counts, active model. |
| `/api/people` | GET | 0 | 1 (cached) | Sales people **by name only** — a user id must never reach the browser. |
| `/api/profile` | POST | **0** | 3–5 (cached 30 min) | The 5 cards for a role. |
| `/api/card` | POST | **1–3** | 1 per table (≤6) | A clicked card → verified SQL → rows → dashboard. |
| `/api/ask` | POST | **1 + card path**, or the ladder | varies | A typed question. |
| `/api/modify` | POST | **2–4** | 1 per dirty table | Change the report on screen, in place. |
| `/api/reply` | POST | 1–2 | varies | Answer to a clarification. |
| `/api/confirm` | POST | 1–3 | 1 per query | Confirmed ladder question → generate + run. |
| `/api/page` | POST | **0** | 1 | The same verified query at a new offset. |

> [!tip] `/api/page` costs zero model tokens
> Page 2 re-fires the *same verified plan* with a new `offset` (`server.py:818`). It cannot quietly answer a differently-worded version of the question, and it never touches the LLM.

---

## 6. The five journeys, end to end

### 6.1 Journey A — Role screen (0 LLM calls)

```mermaid
sequenceDiagram
    participant B as Browser
    participant S as server.py
    participant V as views.py
    participant U as unknown_unknowns.py
    participant C as Sangam CRM

    B->>S: POST /api/profile {role, department, person}
    S->>V: cards(role, crm, idx)
    V->>V: rd.for_role(role)[:3]  — the 3 written-down reports
    V->>U: mine(role, crm, idx)
    Note over U: 30-min cache. On a miss:<br/>3–5 detectors fire in parallel,<br/>12-second deadline
    U->>C: 3–5 small COUNT/SUM queries
    C-->>U: rows
    U->>U: headline assembled IN CODE from the numbers
    U-->>V: ≤2 UnknownFacts
    V-->>S: 5 cards
    S-->>B: {action:"cards", cards:[...]}
```

**No model call happens here at all.** The two "found" cards are computed, never composed — `unknown_unknowns.py` builds every headline string in Python from numbers the CRM just returned. That is the only way the claim on the card can be trusted.

The 12 detectors:

| Role | Detectors |
|---|---|
| Director (5) | product concentration · mid-term churn climbing · source win rate · renewal overdue pile · pipeline stage pileup |
| Sales Manager (4) | rep stale pile · leads rotting by source · lost-reason spike · rep win-rate outlier |
| Sales Executive (3) | overdue deal pile · renewals next 30 days · partner leads waiting |

### 6.2 Journey B — Click a card (the main path, 1–3 LLM calls)

```mermaid
sequenceDiagram
    participant B as Browser
    participant S as server.py
    participant M as mod_loop.ReportState
    participant V as views.seed
    participant P as bca.Planner
    participant L as LLM (opus)
    participant Q as sql_verify
    participant C as CRM

    B->>S: POST /api/card {card_id, role, person}
    S->>M: from_report(report) → ReportState (all 5 tables dirty)
    S->>V: seed(state, only=dirty, idx)
    Note over V: modules resolved FROM THE DEFINITION —<br/>no router call needed
    V->>V: grounding.describe(idx, modules)  ← the expensive part
    V-->>P: Conversation (already confirmed, asks nothing)
    P->>L: ONE call: system(13.5k) + messages(1.6k)
    L-->>P: {"action":"generate","queries":[5 objects]}
    P->>P: count_fix.sanitize() on every select
    P->>Q: verify(display_sql, idx) + _endpoint_errors(plan)
    alt findings
        Q-->>P: ERROR list
        P->>L: repair prompt (up to 2 more full calls)
    end
    P-->>S: 5 verified QueryPlans
    loop each plan
        S->>C: POST /api/v2/custom-query
        C-->>S: rows + meta
        S->>S: resolve.annotate() · strip_user_ids() · labels.format_rows()
    end
    S-->>B: {action:"report", grid:[...], queries:[...]}
```

**The critical design choice:** all 5 tables are written in **one** model call, not five. Five calls would each carry the same 13.5k-token system prompt.

### 6.3 Journey C — Typed question (`/api/ask`)

```mermaid
graph LR
    Q["Typed question"] --> HAS{"Role set AND<br/>cards on screen?"}
    HAS -->|no| LADDER
    HAS -->|yes| RT["router.route()<br/>1 SONNET call · ~1.5k tok"]
    RT --> CONF{confidence}
    CONF -->|"≥ 0.75"| CARD["→ /api/card<br/>with period + person + filters applied"]
    CONF -->|"0.40 – 0.75"| CHOOSE["Show 2 cards, let them pick"]
    CONF -->|"< 0.40"| LADDER["B-C-A ladder<br/>bca.Planner.step()"]
    RT --> NEEDP{"no time phrase<br/>and period matters?"}
    NEEDP -->|yes| ASKP["Ask the period — the ONE<br/>clarifier this layer may ask"]

    style RT fill:#8b5cf6,color:#fff
    style LADDER fill:#f59e0b,color:#000
```

The router exists because the ladder used to ask four questions to reach a report that was already sitting on the screen.

### 6.4 Journey D — The B-C-A ladder (the fallback, up to 8 LLM calls)

Only reached when the question matches **none** of the five cards.

1. **Stage 1 — `pick_modules()`** (sonnet). The 84-module catalogue (~2,789 tok) goes in; up to `MAX_MODULES = 4` module names come out.
2. **Stage 2 — the ladder** (opus, ≤ `MAX_CLARIFICATIONS = 4` questions). One question at a time, cheapest rung first:
   - **C** — a missing parameter (period, metric, scope)
   - **B** — a genuine fork between valid readings, stated neutrally
   - **A** — free text, re-parsed against the schema
3. **Stage 3 — `summarize`.** Exactly what will be produced, then stop.
4. **Stage 4 — `generate`**, only after `/api/confirm`.

> [!warning] The model cannot talk its way past step 4
> `bca.Planner._police()` (`bca.py:856`) is a code backstop for every prompt rule. A `generate` that arrives before confirmation is **downgraded to a summary**, keeping the parts the model already worked out. A stacked two-part question is cut to the first question. An invalid rung becomes `?` rather than a quiet `C`. Filler options ("Any", "All time", "Not sure") are stripped in code.

### 6.5 Journey E — Modify in place (`/api/modify`)

```mermaid
graph TB
    T["'last quarter instead'"] --> CL["mod_loop.classify()<br/>1 LLM call · ~4.7k tok<br/>⚠ currently OPUS"]
    CL --> I{intent}
    I -->|change_period| AP1["all 5 tables marked dirty"]
    I -->|add_filter| AP2["values checked against real enum keys"]
    I -->|drop_metric| AP3["1 table removed · nothing re-fired"]
    I -->|add_metric| AP4["validate_report() gate, then 1 table dirty"]
    I -->|new_report| RT["handed back to the router"]
    AP1 --> RB["_build_report(): regenerate ONLY the dirty tables<br/>1 more OPUS call · ~15k tok"]
    AP2 --> RB
    AP4 --> RB
    AP3 --> PAY["_report_payload(): repaint, no model call"]
    RB --> PAY

    style CL fill:#8b5cf6,color:#fff
    style RB fill:#dc2626,color:#fff
```

Two guards live here:
- A modification **cannot introduce a field the CRM does not have** — every added metric goes through the same `validate_report()` gate the 9 core reports pass at startup.
- Adding something belonging to a **different aspect of the job** asks first. "Contract churn" on a deals worklist is `risk`, not `deals`, and quietly folding it in is how "Loss Analysis" once ended up showing pipeline.

---

## 7. What is sent to the AI — exactly, and nothing else

There are **four kinds of model call** in the whole system. Here is the complete composition of each. Token figures are `characters ÷ 4`, computed against the live `schema_index.json`, and cross-checked against the `cached_input_tokens` the Claude CLI itself reports in `logs/2026-08-19/server.log`.

### 7.1 Call type 1 — Module router (`bca.pick_modules`) · **sonnet**

| Part | Source | Tokens |
|---|---|---:|
| `ROUTER_SYSTEM` | `bca.py:42` | 294 |
| Module catalogue | `grounding.catalog(idx)` — 84 modules, 7 fields each | 2,789 |
| The question | user | ~20 |
| **Total in** | | **~3,100** |
| **Out** | `{"modules":[...], "reasoning":"..."}` | **~60** |

Measured in the logs: sonnet calls average **12,786 cached input / 61 output / 2.7 s**. (The larger figure is the report-router variant, §7.4.)

### 7.2 Call type 2 — Planner: clarify / summarize / **generate** · **opus**

This is the expensive one. System prompt, assembled fresh in `bca.Planner.step()` (`bca.py:785`):

| Part | Source | Tokens |
|---|---|---:|
| `PLANNER_SYSTEM` | `bca.py:67` — schema rules, endpoint limits, B-C-A rules, reply shapes | **3,421** |
| `periods.block()` | today's UTC date + 8 dated windows, computed | 412 |
| `process.block(idx)` | 8 lifecycle steps with **real enum values and record counts** | 1,100 |
| `grounding.describe(idx, modules)` | **full field detail for 1–4 modules** | **2,769 – 12,841** |
| **System total** | | **7,700 – 17,800** |

Then, appended **at the end of the message list** (never in the system prompt, so the cached prefix stays byte-identical):

| Part | Source | Tokens |
|---|---|---:|
| `views.metric_block()` | the 4–5 tables to produce, named exactly, with filters spelled out | ~413 |
| `roles.role_block(role, person)` | who is asking, what they must never be shown | ~473 |
| `roles.BUSINESS_CONTEXT` | baselines, the three "discontinue" traps, "targets are not in this CRM" | 664 |
| `_name_facts()` | resolved `name: uuid` pairs, only when a person was named | ~60 |
| Conversation turns | the ladder so far | 0 – 2,000 |

**Measured total for a real card click:**

| Report | Modules pulled | Schema block | Total input |
|---|---|---:|---:|
| `D_CLOSED_BUSINESS` | Opportunity + Account | 8,515 | **~15,100** |
| `M_LIVE_PIPELINE` | Opportunity + Lead | 6,367 | ~13,000 |
| `E_LEADS_TO_WORK` | Lead | 3,991 | ~10,600 |
| `D_RISK`, `E_RENEWALS` | Contract + Opportunity | 3,455 | ~10,000 |
| `D_PIPELINE`, `M_TEAM_PERF`, `M_WIN_LOSS`, `E_DEALS_TO_CLOSE` | Opportunity | 2,769 | ~9,300 |

Output: **1,500 – 4,565 tokens** — because one reply contains all five queries as JSON.

### 7.3 Call type 3 — Modification classifier (`mod_loop.classify`) · **opus**

| Part | Source | Tokens |
|---|---|---:|
| `MOD_SYSTEM` | `mod_loop.py:216` — 10 intent names and their rules | 755 |
| `state_block(state)` | the report as it stands: tables, filters, period, the 9 aspects | 478 |
| `roles.BUSINESS_CONTEXT` | passed as `context_block` from `server.py:344` | 664 |
| **`grounding.catalog(idx)`** | **the entire 84-module catalogue** | **2,789** |
| **Total in** | | **~4,700** |
| **Out** | one small JSON intent | ~100–300 |

### 7.4 Call type 4 — Report router (`router.route`) · **sonnet**

| Part | Source | Tokens |
|---|---|---:|
| `ROUTER_SYSTEM` | `router.py:34` | 380 |
| `cards_block(cards)` | the 5 cards + the 8 period labels | ~450 |
| `roles.BUSINESS_CONTEXT` | | 664 |
| **Total in** | | **~1,500** |

### 7.5 What is **never** sent to the model

> [!danger] This list is a design guarantee, not a coincidence
> - ❌ **Query result rows. Not one.** Rows go CRM → `_run_plans` → `resolve` → `labels` → browser, and there is no code path back into a prompt. This is why the model cannot hallucinate a number: it never sees the answer, only writes the question.
> - ❌ Any customer, account, contact, deal or lead **record** — no names of companies, no contact details, no deal amounts, no notes, no addresses.
> - ❌ Credentials, the bearer token, `.env`, the CRM base URL.
> - ❌ `api_export.json` (2.9 MB), `period_responses_20260807.json` (11 MB), `schema_index.json` itself (3.3 MB) — only derived slices.
> - ❌ Logs, testbooks, handoff MD files, Excel sheets.
> - ❌ **Your project's `CLAUDE.md`, skills, settings or session history.** `llm.py:114` runs the CLI in a scratch cwd with `--allowed-tools ""`, `--disable-slash-commands`, `--setting-sources ""`, `--no-session-persistence`, and `--system-prompt` *replaces* Claude Code's own system prompt outright.

### 7.6 What business data **does** reach the model

"No rows" is not the same as "no data". Six categories of real information from the CRM are sent, all of them **aggregate, structural or identity** — never a transactional record. This is the honest and complete list, traced call site by call site.

| # | What | Where it comes from | Example of the literal text sent | Which calls |
|---|---|---|---|---|
| 1 | **Field-level record counts** | `grounding._describe_module` | `amount  (28,205) [6m: 4,​117]` | every planner call |
| 2 | **Dropdown (enum) values — your real CRM configuration** | schema index → `grounding` + `process.block` | `values: 'Closed Won', 'Closed Lost', 'Won_Discontinued', …` | every planner call |
| 3 | **Aggregate counts per enum value** | `bca.enum_choices` → `process.block` | `Tally on Cloud: 34,585` · `No Need: 47%` | every planner call |
| 4 | **Employee names and their user UUIDs** | `resolve.find()` → `Planner._name_facts` | `- Aditya Dubey: \`a1f3…\`` — up to `MAX_NAME_HITS = 8` people | only when a name appears in the question or the person-picker |
| 5 | **Mined findings — real numbers computed from real rows** | `unknown_unknowns` headline → `state.name` → `views.seed` | `79% of the last year's closed revenue came from Tally on Cloud` | only when a **found** card is clicked |
| 6 | **Hand-written business baselines** | `roles.BUSINESS_CONTEXT` (a constant in the source) | `Product concentration: Tally on Cloud is about 79% of revenue` | every planner and modify call |

Plus, obviously: **the question the user typed**, verbatim, and their prior answers in the conversation.

> [!note] The one path worth knowing about
> Category 5 is the only place where a number the CRM returned *today* travels back into a prompt. `unknown_unknowns.py` fires a detector query, builds a headline **in code** from the result, and that headline becomes the card's title. If the user clicks that card, `views.seed` writes `convo.add("user", f"{state.name}: {state.question}")` — so the sentence *"79% of the last year's closed revenue came from Tally on Cloud"* is sent to the model as context for writing the SQL. It is one aggregate sentence, not a row, and it is assembled by Python rather than by the model.

**In plain terms:** the model is told *what your CRM is shaped like* and *what is normal in your business*. It is never told *what is in it*.

If even category 4 (employee names + ids) is unacceptable for a given deployment, it is the only one that can be removed without redesigning anything — `_name_facts` would be replaced by a placeholder token that `_run_plans` substitutes for the real id just before firing. Categories 1–3 cannot be removed; they are what stops the model inventing fields and filter values.

---

## 8. Verification — the reason the model can be trusted

Every generated query passes three gates before it is allowed near the CRM:

```mermaid
graph LR
    G["model reply"] --> S1["count_fix.sanitize()<br/>COUNT(*)→COUNT(id), strip ';'"]
    S1 --> S2["sql_verify.verify(sql, idx)"]
    S2 --> S3["bca._endpoint_errors(plan, idx)"]
    S3 --> OK{errors?}
    OK -->|none| FIRE["fire at custom-query"]
    OK -->|yes| REP["_repair_prompt(errors)<br/>→ model, ≤2 retries"]
    REP --> G
    OK -->|"still failing<br/>after 2 repairs"| HON["honest failure —<br/>never a guessed query"]

    style S2 fill:#16a34a,color:#fff
    style S3 fill:#16a34a,color:#fff
    style HON fill:#dc2626,color:#fff
```

`sql_verify` catches: unknown table, unknown field, a field used on the wrong *physical* table (`leads.contact_id` actually lives on a pivot), and a WHERE value that is not a real backend key — that last one returns **zero rows with no error**, which reads exactly like "there is no business here".

`_endpoint_errors` catches what is specific to this endpoint:
- an **aggregate with no `GROUP BY`** — returns HTTP 200 with plausible, wrong numbers
- a column from a table nobody joined
- a join `ON` a pivot *relationship* rather than a real column
- a pivot joined without `deleted_at IS NULL` — silently counts deleted links
- `HAVING` / `ORDER BY` / subqueries inside the conditions

### The endpoint's own hard limits (why the SQL looks odd)

`POST /api/v2/custom-query` is **not** ordinary SQL. It takes parts, and the app assembles them:

| Constraint | Consequence in the code |
|---|---|
| The `SELECT` keyword is rejected | `QueryPlan.select` is a bare column list |
| `*` is scanned for as a wildcard — **including multiplication** | a percentage is `ROUND(COUNT(a.id) / 0.01 / COUNT(b.id), 2)`, never `* 100` |
| No `group_by` parameter exists | GROUP BY is **smuggled into `query`** after the WHERE, with `1=1` filler when there is no WHERE (`QueryPlan.query_param`) |
| No `FROM` parameter exists | a JOIN rides at the end of `select` via `select_param()` |
| The pagination count query drops the select list | aliases in GROUP BY are **expanded back to their expression** before firing (`_expand_aliases`) |
| The base `_cstm` is auto-joined | a model-written `_cstm` join is **stripped** (`_drop_cstm_join`) — MySQL error 1066 otherwise |
| 60 requests / user / minute | `crm_client._throttle()` spaces calls ~1 s apart |
| A 500 leaks the raw SQL error | `CRMError.safe` goes to the browser, `CRMError.detail` goes to `errors.jsonl` with a reference code |

---

## 9. Frontend — `static/index.html`, one file, 1,321 lines

No framework, no bundler, no dependencies. Served with `Cache-Control: no-store` so a stale copy can never masquerade as a change that did not work.

```mermaid
graph TB
    LOAD["loadStatus() → /api/status"] --> GATE["drawGate(): role + department + person chips"]
    GATE --> PROF["loadReports() → /api/profile"]
    PROF --> RENDER["render(res) — one switch over res.action"]
    RENDER --> A1["cards → card grid"]
    RENDER --> A2["report → drawReport()"]
    RENDER --> A3["clarify → question + option pills + free-text box"]
    RENDER --> A4["summarize → produces/filters + Confirm"]
    RENDER --> A5["result → linear tables (ladder path)"]
    RENDER --> A6["period / error"]
    A1 --> OPEN["openCard() → /api/card"]
    OPEN --> A2
    A2 --> MODBOX["modify() → /api/modify — repaints the SAME element"]
    A2 --> PAGER["wirePager() → /api/page — swaps rows in place"]
```

Notable behaviours:
- **`drawReport` repaints the same DOM element** when the session id matches. A modification updates what is on screen; it does not stack another copy underneath.
- **Per-block pagers.** Each table has its own pager, and `/api/page` fires **only that block** (`block` index) — previously all four fanned-out queries re-fired per click, three of them at an offset nobody asked for.
- **`pageCache`** — a `Map` keyed `resultId|block|offset` so paging back is free.
- **Client-side formatting only:** `numericColumns()`, `MONEY` regex, `grouped()` for Indian digit grouping. The raw values are preserved server-side.
- **The receipt.** A `<details>` panel at the bottom shows every query in two tabs — "The query" (readable SQL) and "What was sent" (the literal `rest_data` payload) — with elapsed time and a verified/failed chip.

---

## 10. Token consumption — the measured reality

### 10.1 What the logs actually say

Parsed from every `claude … — Xs, in N, cached N, out N, $N` line in `sanjay/logs/`:

| | Calls | Avg time | Avg input | Max input | Avg output | Max output | Total cost |
|---|---:|---:|---:|---:|---:|---:|---:|
| **opus** | 94 | 18.4 s | **14,267** | 30,514 | **1,670** | 4,565 | $9.88 |
| **sonnet** | 66 | 2.7 s | 12,786 | 20,652 | 61 | 83 | $2.87 |
| **Total** | **160** | — | — | — | — | — | **$12.75** |

**2,185,260 input tokens and 160,942 output tokens across 160 calls** — and that is a handful of days of *testing*, not production use.

### 10.2 Cost of one interaction

| Interaction | Model calls | Input tokens | Output tokens |
|---|---:|---:|---:|
| Open the role screen | **0** | 0 | 0 |
| Page 2 of a table | **0** | 0 | 0 |
| Drop a table from a report | 1 (opus classify) | ~4,700 | ~150 |
| **Click a card** (clean) | 1 opus | 9,300 – 15,100 | 1,500 – 4,500 |
| Click a card (1 repair) | 2 opus | 19,000 – 31,000 | 3,000 – 9,000 |
| Click a card (2 repairs) | 3 opus | 28,000 – 46,000 | 4,500 – 13,500 |
| Typed question → matched card | 1 sonnet + 1–3 opus | 10,800 – 47,500 | 1,560 – 13,560 |
| **"Last quarter instead"** | 1 opus classify + 1 opus rebuild | **~19,800** | ~1,800 – 4,800 |
| Typed question → full ladder | 1 sonnet + up to 8 opus | **60,000 – 120,000** | 3,000 – 15,000 |

### 10.3 A realistic working session

From `logs/2026-08-21/activity.log`: **43 report builds, 55 answers, 33 modifications, 41 profile loads** in one day.

> 43 builds × ~13,000 input + 33 modifications × ~19,800 input
> ≈ **559,000 + 653,000 ≈ 1.2 million input tokens in a single day**, plus roughly 130,000 opus output tokens.

That is why the limit runs out before lunch.

### 10.4 Where the tokens actually go — one card click, broken down

```mermaid
pie showData
    title "D_CLOSED_BUSINESS — 15,100 input tokens per build"
    "grounding.describe (schema)" : 8515
    "PLANNER_SYSTEM" : 3421
    "process.block" : 1100
    "roles (framing + context)" : 1137
    "periods.block" : 412
    "metric_block (the actual ask)" : 413
    "the user's question" : 102
```

**The instruction that is actually specific to this request is 413 tokens out of 15,100 — 2.7%.** Everything else is the same text, re-sent on every call.

And the schema block itself is mostly not needed:

| Module | Total fields | Populated | Enum fields | **Stale (0 records in 6 months)** | Block size | Of which enum values |
|---|---:|---:|---:|---:|---:|---:|
| Account | 306 | 293 | 79 | **93** | 5,559 tok | ~2,000 tok |
| Lead | 189 | 180 | 40 | **48** | 3,529 tok | ~1,106 tok |
| Opportunity | 150 | 111 | 27 | 14 | 2,339 tok | ~882 tok |
| Contract | 35 | 29 | 5 | 4 | 626 tok | ~183 tok |

---

## 10.5 Why every response takes so long

Measured the same way — from the CLI's own timing lines and from `elapsed_ms` in `logs/*/queries.jsonl`.

### 10.5.1 The measurements

| Stage | p50 | p90 | max |
|---|---:|---:|---:|
| **opus call** (planner / generate) | **14.5 s** | **36.6 s** | 42.4 s |
| sonnet call (either router) | 2.6 s | 3.3 s | 5.6 s |
| One CRM query | 0.95 s | 1.70 s | 5.66 s |
| **All CRM queries for one answer** (3.4 on average) | **4.3 s** | **5.5 s** | 9.7 s |

### 10.5.2 The cause is output length, and nothing else

| opus calls where… | Count | Average duration |
|---|---:|---:|
| output **> 2,500 tokens** (a 5-table generate) | 28 | **35.1 s** |
| output **< 800 tokens** (a clarify or a summary) | 41 | **7.4 s** |

Median generation speed: **69 output tokens per second.** Input size barely registers — calls with 30,514 cached input tokens finish in 3 seconds when the reply is short.

> [!important] The equation is simply `time ≈ output_tokens ÷ 69`
> A card click asks opus to write **five complete SQL queries as one JSON object**. That is 3,000–4,500 output tokens. At 69 tok/s that is **43–65 seconds of pure generation**, and no amount of prompt trimming touches it. Cutting the 8,515-token schema block to zero would save perhaps two seconds.

### 10.5.3 Where a 45-second card click actually goes

```mermaid
gantt
    title One card click — measured, seconds
    dateFormat X
    axisFormat %S
    section Model
    opus writes 5 queries (35s)      :crit, 0, 35
    section CRM
    query 1 (1s)                     :35, 36
    query 2 (1s)                     :36, 37
    query 3 (1s)                     :37, 38
    query 4 (1s)                     :38, 39
    query 5 (1s)                     :39, 40
    section Render
    resolve names + labels + paint   :40, 41
```

**~85% of the wait is one model call. ~12% is five CRM queries fired one after another.**

Two structural facts make the CRM half worse than it needs to be:
- `server.py:818` `_run_plans` is a **serial `for` loop** — each query waits for the one before it.
- `crm_client._throttle()` holds a lock and enforces **~1 second between calls**, so five queries cannot overlap even in principle.

### 10.5.4 Fixes for latency, ranked

> [!success] Fix L1 — The plan cache (§12, Fix 1.1) is also the latency fix
> On a cache hit the 35-second opus call **disappears entirely**. The response becomes CRM time only: **~4 seconds instead of ~45.** Same for Fix 1.2 (code-side date rewrite on a period change). These are the same two changes already recommended for tokens — they are worth roughly **10× on perceived speed**, and they cannot change an answer.

> [!success] Fix L2 — Fire the CRM queries concurrently
> Replace the serial loop in `_run_plans` with `asyncio.gather`, and let `_throttle` permit a **burst** (the real limit is 60/minute — six queries in one second is well inside it; the current 1-second spacing is a self-imposed extra). **~4.3 s → ~1.5 s.**
> **Risk to output: none.** Identical queries, identical offsets, each result written into its own block. The detectors in `unknown_unknowns.mine` already do exactly this with `asyncio.gather`.

> [!success] Fix L3 — Stream the tables in as they arrive
> The model call is one blob, but the five CRM queries are not. Send the grid skeleton first and fill each table as its query returns (SSE or one poll). Does not reduce total time; removes the blank screen. Medium effort, no risk to correctness.

> [!warning] Fix L4 — Parallel generation: a real trade-off, not a free win
> Splitting the fan-out into five concurrent model calls of ~800 output tokens each would cut generation from ~35 s to ~12 s — but each call re-carries the 13,500-token system prompt, taking input from 15,100 to **67,500 tokens**. **Faster, 4.5× more expensive.** Only sensible *after* the plan cache exists, and only for first-time builds.

> [!failure] Fix L5 — Switching the planner to sonnet does NOT fix this
> The project already ran this experiment. `MODEL_COMPARISON.md`: **56 questions, same prompt, same schema, back to back on 14 Aug 2026.** Median 61 s (opus) vs 48 s (sonnet) — within seconds once a transport stall is excluded — while sonnet produced **5 real failures against opus's 2**, and worse, three cases of *confident substitution*: it declared a real field non-existent (`Q02`), silently **dropped a `WHERE` clause** so a person-filter vanished (`Q13`), and grouped by the wrong axis (`Q23`). Every one of those returned clean SQL and plausible rows.
> **Sonnet buys ~20% on time and costs correctness.** That is precisely the trade the user asked not to make.

> [!note] Fix L6 — What the transport can do to you
> `MODEL_COMPARISON.md` records one call that **hung and returned 157 minutes later**. That is the Claude Code CLI transport, not the model. `CLAUDE_TIMEOUT=180` now caps it, but interactively a stall is indistinguishable from slowness — worth remembering before optimising something that was not actually slow.

---

## 11. Why the limit dies so fast — the five root causes

> [!bug] Cause 1 — The schema block is re-sent whole, every single call
> `grounding.describe()` dumps **every populated field of every module in scope**, with up to 24 enum values each. For `D_CLOSED_BUSINESS` that is 8,515 tokens, 5,559 of them the Account module, of which ~93 fields have had **no record touched in six months**. The query that gets written touches perhaps 8 fields.

> [!bug] Cause 2 — Every modification re-pays the entire build
> `change_period` marks all five tables dirty, and `_build_report` sends the whole 15k-token prompt back to opus to regenerate five queries **that differ from the previous five only in a date literal**. Cost: ~19,800 input + up to 4,800 opus output, for a change the code could have made itself.

> [!bug] Cause 3 — The same nine reports are regenerated from scratch, forever
> The 9 core reports have **closed** metric lists. Their SQL is deterministic given (metric, period, filters, person). Clicking `M_WIN_LOSS` on Monday and again on Tuesday costs two identical full-price opus generations. `logs/2026-08-21` shows **43 report builds against 9 distinct reports.**

> [!bug] Cause 4 — Opus is doing sonnet's job in two places
> `mod_loop.classify()` picks one of ten intent labels from a 10-item list — and runs on **opus** at ~4,700 input tokens, because `server.py:342` passes the default `_llm`. `router.route()` does a comparable job on sonnet for a third of the cost.

> [!bug] Cause 5 — The repair loop multiplies everything by three
> `MAX_REPAIR_ATTEMPTS = 2` means up to **three full 15k-token calls**. Worse: the repair prompt sends back *all five queries* and asks for the corrected SQL of all of them, so opus re-emits four queries that were already correct — 3,000+ wasted output tokens at the most expensive rate in the system.

---

## 12. How to fix it — ranked, with the risk to output stated

The constraint is absolute: **the answers must not change.** So the fixes are graded by whether they can possibly alter what the model sees or produces.

### 🟢 Tier 1 — Zero risk. The model's inputs and outputs are bit-identical.

#### Fix 1.1 — Cache verified plans by report signature *(biggest single win)*

The 9 core reports are closed definitions. Key a disk cache on `(report_id, metric_label, period_key, sorted(filters), bool(person))` and store the verified `QueryPlan`. On a hit, **skip the model entirely** and go straight to `_run_plans`.

- **Why it cannot change output:** the cached SQL *is* the SQL a previous call produced and `sql_verify` passed. Nothing is re-derived.
- **Saving:** on `logs/2026-08-21`'s 43 builds over 9 distinct reports — 34 builds become free. **~440,000 input + ~58,000 opus output tokens saved in one day.**
- **Where:** a dict in `_build_report` (`server.py:376`), persisted to `sanjay/plan_cache.json`.
- **Invalidation:** clear on `schema_index.json` mtime change, and on any edit to `report_definitions.py`. A `?refresh=1` bypass for testing.

#### Fix 1.2 — Rewrite dates in code for a pure `change_period`

When the only change is the window, take the existing verified plans and substitute the date literals from `periods.window(new_period)`. Fire. **No LLM call at all.**

- **Why it cannot change output:** the plan is the same verified plan; only the two ISO date strings move, and those come from `periods.py`, not from the model.
- **Guard:** only take this path when the plan's `where` contains exactly the old window's literals. Anything else falls through to the current behaviour.
- **Saving:** ~19,800 input + ~3,000 output per period change. `logs/2026-08-21` recorded **33 modifications**.

#### Fix 1.3 — Repair only the query that failed

`generate_verified` (`bca.py:951`) currently sends every plan back on a repair. Send back only the labels whose findings were `ERROR`, and keep the already-verified plans.

- **Why it cannot change output:** the passing queries were already accepted by the verifier; re-emitting them can only introduce drift, never fix anything.
- **Saving:** on a 5-table report with one bad query, roughly **80% of the repair call's output tokens**.

#### Fix 1.4 — Normalise the module list order for cache-prefix stability

`grounding.describe(idx, ["Opportunity","Account"])` and `["Account","Opportunity"]` build different byte strings, so they are two separate prompt-cache entries. Sort the module list before building the block.

- **Why it cannot change output:** the model is given the same facts; only the section order changes, and the section order is arbitrary already.
- **Saving:** more cache hits, fewer full-price first calls. The logs already show caching working well (`in 2, cached 17551`) — this widens it.

#### Fix 1.5 — Delete `reports.py` from the import graph

627 lines, no longer imported by `server.py`. It costs no tokens but it costs comprehension, and it is a live risk of someone reviving the old parameter-card path.

### 🟡 Tier 2 — Low risk. The model sees *less noise*, not less signal.

#### Fix 2.1 — Move `mod_loop.classify` to the router model

Pass `model=settings.llm_router_model` in the `complete_json` call at `mod_loop.py:626`.

- **Risk:** low. It is a 10-way classification over an explicit list — the same difficulty as `router.route()`, which already runs sonnet successfully.
- **Validation before shipping:** replay the 33 modifications in `logs/2026-08-21/activity.log` through both models and diff the intents. Ship only on an exact match.
- **Saving:** ~5× on the cost of every modification's first call.

#### Fix 2.2 — Replace the full catalogue in the modify prompt with the in-scope field list

`server.py:344` passes `grounding.catalog(idx)` — all **84 modules, 2,789 tokens** — so the model would stop proposing `opportunities.industry`. But the report on screen touches 1–2 modules. Send **those modules' field names** instead.

- **Risk:** low, and it arguably *strengthens* the guard — the model currently sees 84 modules' worth of temptation.
- **Caveat:** `new_report` detection uses the breadth of the catalogue to recognise an off-topic subject. Keep a one-line-per-module name list (84 names ≈ 250 tokens) alongside the in-scope fields.
- **Saving:** ~2,400 tokens per modification.

#### Fix 2.3 — Drop enum value lists for stale fields in the schema block

`grounding._describe_module` already computes `f.count_in("6m")` and prints `STALE — nothing in 6 months`. For those fields, print the name and the STALE marker but **omit the up-to-24 enum values**.

- **Risk:** low-medium. A historical question could legitimately need a stale field's values. Mitigated because the field name and its STALE marker still appear, so the model can still name it and reach rung A.
- **Saving:** Account alone has 93 stale fields; realistically **1,200–1,800 tokens per call** on Account-bearing reports.
- **Validation:** re-run `TESTBOOK.md`'s recorded questions and diff the generated SQL.

#### Fix 2.4 — Cap enum values per field at 12, with an honest tail

`MAX_ENUM_KEYS = 24` today. `process.py` already uses `MAX_VALUES = 12` and says `… and N more values` — apply the same in `grounding.py`, sorted by record count so the values with data survive.

- **Risk:** medium — a real WHERE value could fall off the list. **Mitigation that removes the risk entirely:** the values are sorted by record count and the tail line names the count, and `sql_verify` will reject any invented value anyway, so a wrong guess becomes a repair, not a wrong answer.
- **Saving:** several hundred tokens per call.

### 🔴 Tier 3 — Structural. Fixes the ceiling, changes the operating model.

#### Fix 3.1 — Switch to `LLM_PROVIDER=openrouter` for anything multi-user

`llm.py`'s own docstring is explicit: *"A Claude Code plan covers interactive use by its owner… a deployment serving other people needs API billing."* The subscription limit is not a bug to optimise around; it is the wrong meter for a server.

- **Risk to output: none** — both transports implement the identical `complete_json()` contract and nothing above `llm.py` knows which is live.
- ⚠️ **But fix this first:** the OpenRouter path sends `max_tokens=4000` (`llm.py:281`). The logs show a real generate reaching **4,565 output tokens**. On OpenRouter that reply is **truncated**, and a truncated JSON reply fails `_extract_json`. Raise it to 8,000 before ever flipping the switch.

#### Fix 3.2 — A field-relevance pass in front of `grounding.describe`

Rather than dumping 293 Account fields, send the fields the *report definition* actually names (`metric.fields_needed`, `group_by`, `joins`, `filters` keys) plus every enum field among them, plus the pivots joining the modules in scope.

- **Risk: high.** This is the one change that can genuinely alter output — a query the model would have written using a field it discovered in the block can no longer be written. It would break `add_metric` modifications outright.
- **Only safe as a two-tier scheme:** narrow block on the card path (where the tables are already fixed and known), full block on the ladder and `add_metric` paths (where discovery is the point).
- **Saving if adopted for the card path only:** the schema block drops from 8,515 to roughly 800–1,200 tokens — **a ~60% cut to the whole prompt.**

#### Fix 3.3 — Do NOT split the fan-out into one call per table

Worth stating explicitly, because it is the intuitive move and it is wrong. Five separate calls would each carry the 13,500-token system prompt: 67,500 input tokens instead of 15,100. The current single-call fan-out is already the optimisation.

### 12.1 Recommended order

| # | Fix | Effort | Token saving | **Time saving** | Risk to output |
|---:|---|---|---|---|---|
| 1 | 1.1 Plan cache by report signature | Medium | ~70% of build calls | **45 s → 4 s** on a repeat | **None** |
| 2 | 1.2 Code-side date rewrite for `change_period` | Medium | ~100% of period changes | **45 s → 4 s** | **None** |
| 3 | L2 Concurrent CRM queries (`asyncio.gather`) | Trivial | none | 4.3 s → 1.5 s | **None** |
| 4 | 2.1 Modify classifier → sonnet | Trivial | ~5× per modification | ~5 s faster | Low |
| 5 | 1.3 Repair only the failing query | Small | ~80% of repair output | ~25 s per repair | **None** |
| 6 | 2.2 Scoped field list in the modify prompt | Small | 2,400 tok / modification | ~0 | Low |
| 7 | 2.3 + 2.4 Trim stale enums | Small | 1,200–1,800 tok / call | ~1 s | Low-medium |
| 8 | 1.4 Sorted module list | Trivial | better cache hit rate | ~1 s on a miss | **None** |
| 9 | 3.1 OpenRouter (+ raise `max_tokens`) | Trivial | removes the ceiling | ~0 | **None** |
| 10 | L3 Stream tables in as they arrive | Medium | none | perceived only | **None** |
| 11 | 3.2 Two-tier schema block | Large | ~60% of the prompt | ~2 s | **High — card path only** |

Fixes 1–6 take a working day from roughly **1.2 M input tokens to under 350 K**, and take the common interactions from **~45 seconds to ~4**. Fixes 1, 2, 3, 5 and 8 are provably incapable of changing a single answer.

> [!tip] The single most important observation
> **Tokens and time have the same root cause and the same fix.** The tool is slow *because* it regenerates 3,000–4,500 output tokens of SQL that it has already generated correctly before. Cache the verified plans and both problems collapse together — no prompt is trimmed, no model is downgraded, and the SQL that runs is byte-for-byte the SQL that ran last time.

### 12.2 How to prove nothing broke

Before and after any of the above:

1. `python3 sanjay/test_pipeline.py` — the end-to-end harness.
2. Replay the questions recorded in `logs/*/queries.jsonl` and **diff the generated `display_sql()` string by string.** `querylog.py` exists precisely because "a query that succeeds and is wrong" is otherwise invisible.
3. Boot the server — `rd.validate_all()` refuses to start if any of the 45 metric definitions has drifted from the schema.
4. Diff the intents from the 33 modifications in `logs/2026-08-21/activity.log` for any model change.

---

## 13. Counted inventory

| Thing | Count |
|---|---:|
| Python modules in `app/` | 22 |
| Lines of Python in `app/` | 8,706 |
| Lines of frontend (HTML + CSS + JS, one file) | 1,321 |
| Supporting tools in `sanjay/` | 9 files, 2,254 lines |
| HTTP routes | 8 (+ 2 lifecycle events) |
| CRM endpoints used | 2 (`/api/v2/login`, `/api/v2/custom-query`) — plus 3 more for schema rebuild |
| Schema modules indexed | 84 |
| Schema fields indexed | 3,391 |
| Core reports | 9 (3 per role × 3 roles) |
| Metric (table) definitions | 45 |
| Unknown-unknown detectors | 12 (5 Director, 4 Manager, 3 Executive) |
| Roles | 3 live · Departments 1 live of 3 |
| Filter variables (`@period`, `@overdue`, …) | 12 |
| Aspects (parts of the job) | 9 |
| Modification intents | 10 |
| Ladder rungs | 3 (C, B, A) |
| Max clarifications | 4 |
| Max repair attempts | 2 |
| Max modules in a prompt | 4 |
| Max queries per question | 6 |
| Max metrics on one report | 8 |
| Business periods offered | 8 |
| Distinct model call types | 4 |
| Models in use | 2 (opus = planner + modify, sonnet = both routers) |
| Python dependencies | 5 (`fastapi`, `uvicorn`, `httpx`, `python-dotenv`, `openpyxl`) |
| Frontend dependencies | **0** |

---

## 14. Cross-references

- Master spec: `MD files/Sanjay_v3.29_Master_Prompt_for_Claude_Code_v1.2.md`
- Build state: `MD files/Sanjay_Build_State_v1.0.md`
- CRM API: `MD files/Sangam_CRM_API_Complete_Documentation_V4.md`
- Query rules and their history: `sanjay/query-generation-rules/QUERY_GENERATION_RULES.md`, `RULE_LOG.md`
- Model comparison: `sanjay/MODEL_COMPARISON.md`
- Recorded runs: `sanjay/TESTBOOK.md` (235 KB), `TESTBOOK_MASTER.md`, `TESTBOOK_SONNET.md`
- Live evidence used for §10: `sanjay/logs/2026-08-19/server.log`, `logs/2026-08-{19,20,21}/activity.log`
