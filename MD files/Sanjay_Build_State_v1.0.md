# Sanjay — Build State & Handover

**Version 1.0 · 20 August 2026 · Enjay IT Solutions**
Prepared as a complete account of what exists, why each decision was taken, what
is proven, and what is still open. Written to be read cold by someone planning
the next phase.

---

## 1 · What Sanjay is

A natural-language reporting tool over **Sangam CRM**. A person tells it what
they want in ordinary business English; it works out which reports they might
have meant, asks only what it genuinely cannot decide, writes SQL, verifies that
SQL against the real schema before firing it, runs it against the live CRM, and
returns the answer as tables a sales person can read.

Two things distinguish it from a text-to-SQL wrapper:

1. **It refuses to guess.** Any choice that would change a number is put to the
   person, with real values and real record counts beside them. Nothing is
   silently assumed.
2. **It knows who is asking.** The same words mean different reports to a
   Director, a Sales Manager and a Sales Executive, and the tool serves each of
   them differently — by design, enforced in code, not left to the model.

**Status:** working prototype, running locally, verified end-to-end against live
production data. Not deployed, not multi-user, no authentication.

---

## 2 · Where the code lives

Repository: `harshjenjay-art/AI-dashbaord-query---response-testing`
Branch: `main` · Latest commit: `c603f79`

```
sanjay/
├── app/
│   ├── server.py        748  FastAPI: routes, session state, orchestration
│   ├── bca.py          1297  The planner: clarification ladder, SQL generation, repair
│   ├── views.py         317  "What do you want to see?" — reports proposed per role
│   ├── reports.py       627  Parameter grounding, option building, conversation seeding
│   ├── roles.py         305  Role definitions, business context, reference catalog
│   ├── process.py        —   The sales process, built from live enum counts
│   ├── grounding.py     310  Schema block assembly, module routing, catalog
│   ├── labels.py        385  CRM labels, Indian money format, dates
│   ├── periods.py       206  Indian financial year, business windows, calendar phase
│   ├── combine.py       166  Merging fan-out results on a shared key
│   ├── resolve.py       192  User id ↔ name, never exposing ids
│   ├── llm.py           335  Model client (Claude CLI or OpenRouter)
│   ├── crm_client.py    299  Sangam CRM API client, auth, retry
│   ├── activity.py      175  Dated activity log
│   ├── errlog.py        146  Durable error log with reference numbers
│   ├── querylog.py      166  Every query fired, with its outcome
│   ├── config.py        127  Environment settings
│   └── static/index.html      Single-page UI, vanilla JS, no build step
├── schema_index.py      619  The verified schema: 84 modules, 3,391 fields, 60 audit tables
├── sql_verify.py        418  Schema-as-judge: SQL checked before it is fired
├── count_fix.py         188  COUNT(*) and wildcard sanitisation
└── query-generation-rules/
    ├── QUERY_GENERATION_RULES.md   The rules, current version (v3.28)
    └── RULE_LOG.md                 Every rule ever added, newest first, never deleted
```

**Run it:** `python3 -m uvicorn app.server:app --host 127.0.0.1 --port 8000`
from the `sanjay/` directory. Configuration is environment variables
(`.env`, gitignored): `CRM_BASE_URL`, `CRM_USERNAME`, `CRM_PASSWORD`,
`LLM_PROVIDER` (default `claude-code`), `CLAUDE_MODEL` (default `opus`),
`CLAUDE_ROUTER_MODEL` (default `sonnet`), `PAGE_SIZE` (default 15).

---

## 3 · The journey through the tool

```
                    ┌─────────────────────────┐
                    │   Who is asking?        │   role + department
                    │   (role screen)         │   — replaced once answered
                    └───────────┬─────────────┘
                                │
              ┌─────────────────┴─────────────────┐
              │                                   │
    ┌─────────▼──────────┐            ┌───────────▼──────────┐
    │  FOUR REPORTS      │            │  Type your own       │
    │  covering the role │            │  question            │
    └─────────┬──────────┘            └───────────┬──────────┘
              │                                   │
              │                     ┌─────────────┴────────────┐
              │                     │                          │
              │            broad / topic?              precise question?
              │           "sales report"          "how many leads did X convert"
              │            "renewals"                          │
              │                     │                          │
              │           ┌─────────▼─────────┐      ┌─────────▼─────────┐
              │           │  4–5 closest      │      │  B-C-A ladder     │
              │           │  reports          │      │  one question     │
              │           └─────────┬─────────┘      │  at a time        │
              │                     │                └─────────┬─────────┘
              └──────────┬──────────┘                          │
                         │                             ┌───────▼────────┐
              ┌──────────▼───────────┐                 │  Summary       │
              │  BUILD CARD          │                 │  + Confirm     │
              │  · tables you'll get │                 └───────┬────────┘
              │  · every choice      │                         │
              │    already answered  │                         │
              │  · free-text extra   │                         │
              │  [Build this report] │                         │
              └──────────┬───────────┘                         │
                         │  (no confirmation — already shown)  │
                         └──────────────┬──────────────────────┘
                                        │
                         ┌──────────────▼───────────────┐
                         │  generate → verify → repair  │
                         │  → fire (up to 6 queries)    │
                         └──────────────┬───────────────┘
                                        │
                         ┌──────────────▼───────────────┐
                         │  Titled tables, one by one   │
                         │  All queries folded away     │
                         │  behind one toggle           │
                         └──────────────────────────────┘
```

---

## 4 · The three roles — the core design decision

The same renewal expiring in fifteen days is three different facts. This is the
axis the whole tool turns on.

| | **Director / MD** | **Sales Manager** | **Sales Executive** |
|---|---|---|---|
| **Asks** | Am I steering the ship right? | Is my team executing? | What should I do right now? |
| **Sees** | Money and direction | People and their work | The work in front of them |
| **Grain** | period, product, deal_type, source, region, partner, rep, stage, status, industry, reason | rep, source, deal, lead, period, stage, status, product, deal_type, region, industry, reason | deal, lead, period, stage, status, product, deal_type, reason |
| **Must have** | — | reps named, or specific deals/leads listed | rows someone can act on, with names and amounts |
| **Never given** | a bare list of deals as the main answer; the Manager's operational chasing | company strategy or financials with nobody named | rep-against-rep rankings; company strategy |
| **Voice** | "we", the business | "the team", "each rep" | the work itself — never "my" |
| **Triggers** | should I change something? | who do I speak to this week? | what do I do first? |

### What "sales report" produces for each

**Director** — four reports, 22 tables between them:
- *What we closed and which way it is going* — by month, product, deal kind,
  person, average deal size
- *What is still open and can it cover the quarter* — by stage, close month
  (with the 82% win-rate read), product, deal kind, no-movement, past-close-date
- *Where our business is coming from* — by lead source, partner vs direct, state,
  industry, new accounts per month
- *What is at risk in the book* — mid-term contract churn, by product, renewals
  won vs lost, lost value by reason, won-then-refunded, active base

**Sales Manager** — every report names reps or lists specific deals:
- *What each rep closed this quarter* · *Live pipeline for the rest of the
  quarter* · *Leads waiting on the team* · *Deals and renewals at risk right now*

**Sales Executive** — every report is a worklist:
- *Deals to push before the quarter ends* · *Leads waiting to be worked* ·
  *Renewals due and contracts at risk* · *What was closed and what was lost*

### Two rulings that shaped this

**Director gets names when the question is about people** (20 Aug). The original
handoff said "never show rep names in a problem context", which had hardened into
never showing them at all. `rep` is now an allowed Director grain: the default is
money by business dimension, but a question genuinely about people returns the
names. What stays barred is drifting into the Manager's operational grain
uninvited.

**A Sales Executive is a role, not a person** (20 Aug). The tool used to ask
which sales person was asking. It no longer does. The reports keep their grain —
one row per deal or lead, with an account to ring — but the voice changed with
it: *Deals To Push This Quarter*, not *My Deals*. Anyone wanting only their own
book names themselves in the question, and it filters through
`assigned_user_id` as before.

---

## 5 · A report is a bundle of metrics

This was the single most consequential change.

**Before:** one question → one query → one table. The rule "never more than one
query per base table" forced every metric onto one table as CASE columns, which
is why every answer arrived as one wide table.

**Now:** one query per **(base table, GROUP BY key)**, up to 6. "Open pipeline
by stage, and past its close date, and gone quiet" is three queries on
`opportunities`, because one row cannot be a stage and a deal and a date bucket
at once.

**The default is still ONE.** More is earned by exactly three things:
1. an explicit list of tables was handed over (the report path), or
2. the metrics sit on different record types and joining would distort counts, or
3. the question itself asks for the same thing cut several ways.

This distinction matters: relaxing the rule without restoring the default caused
a real accuracy regression, where ordinary questions began splitting when they
should not have.

**Cost:** a 6-table report is 6 CRM calls plus 6 verifications — **31–47 seconds**
measured. A single query is 2–5 seconds. The blocks currently run in sequence.

---

## 6 · Grounding — how guessing is prevented

Four layers, each answering a different failure.

### 6.1 The verified schema (`schema_index.py`)
84 modules, 3,391 fields, measured record counts per enum value, 60 audit tables.
Every table, field and WHERE value the model uses must appear here. `sql_verify.py`
checks the generated SQL against it *before* firing, and feeds findings back to
the model for repair (up to 2 attempts) rather than showing them to the user.

### 6.2 The sales process (`process.py`)
The schema lists *values*; only this says what they **mean**. Built from live
enum counts, so it moves with the CRM:

- **Lead lifecycle:** New → Assigned → In Process → Converted / Dead / Recycled.
  Recycled means it came back around — not dead, not converted.
- **Deal pipeline:** Qualification Done → Demo Done → Proposal/Price Quote →
  Negotiation Review → Closed Won / Closed Lost. On Hold sits outside the flow.
  **`Won_Discontinued` is a deal that was WON and later refunded**, not a loss.
  A quotation is optional and is never a stage.
- **Contract lifecycle:** Active (live) · InActive (ran its term) ·
  **Discontinued (ended MID-TERM — this is churn)** · waived_off.

Given to the planner, the suggester and the view proposer alike. A typed question
and a suggested report are grounded identically.

### 6.3 Business context (`roles.py`)
Facts a number needs to mean something:

| Fact | Value |
|---|---|
| Lead conversion (24m baseline) | 21% |
| Opportunity win rate (24m baseline) | 82% |
| Deal mix | 52% Renewal · 39% New · 8% Additional Users |
| Product concentration | Tally on Cloud ≈79% of revenue |
| #1 loss reason | "No Need" at 47% — a qualification gap, not price |
| Contract churn | 1.6% (`status = 'Discontinued'`) |
| New accounts | ≈4 per month |
| Quotations | 4,428 against 15,433 won deals — optional, never a funnel stage |

**Three separate things are called "discontinue"** and must never be added
together: lost reason `Discontinue` (lost before ever won) · `sales_stage =
'Won_Discontinued'` (won then refunded) · `contracts.status = 'Discontinued'`
(live contract ended mid-term).

**There are no targets in this CRM.** No target, quota or budget field exists.
No report may be built on attainment.

### 6.4 Data traps (verified against live data)
Each of these would otherwise produce a confidently wrong number:

- **`opportunities.city` has ZERO populated records.** City and state come from
  the Account, through the `account_opportunity` pivot.
- **Partner relate fields hold 1–2 records between them.** Partner business is
  `lead_source = 'Partner'` plus the Account self-relationship — never those fields.
- **A 30-day window always reads low.** 13.6% of recent leads are still open
  against 2.5% at 24 months. Say so, and give the baseline beside it.
- **15 fields are labelled retired by the CRM itself** (e.g. `products_c` is
  "Products(not used)"). Flagged in the schema block so the model does not pick
  one because its backend name looks obvious.

---

## 7 · Parameters — what is asked, and what is never assumed

Every choice that would change a number is put to the person. What gets asked,
walked from the sales process:

- the **period** — always
- which **deal stages** count. Asked **twice with different keys** where a report
  needs both: "which count as closed business" and "which count as live pipeline"
  are different questions with different answers.
- which **kinds of deal** — money splits three ways and the answer changes completely
- which **products** — the business is concentrated in one, so it always matters
- which **lead statuses** · which **contract statuses** · which **sources**,
  **regions**, **industries**, **lost reasons** where relevant
- plain **thresholds** where needed ("how many days with no movement counts as drifting?")

### How an option is written

```
Proposal / Price Quote (Proposal_Price Quote) · 193
└─ the label the user knows   └─ the value the query needs   └─ records behind it
```

Rendered at three weights so the label is what the eye lands on. The user picks
the label; the SQL fires the backend value.

### Rules earned the hard way

- **Every parameter arrives answered**, so the report builds on one click. Where
  the tool had to fall back rather than the model deciding, it is flagged
  **"assumed — please check"** rather than taken silently.
- **A value the model left out is a filter nobody agreed to.** It once proposed
  "New Business" for `opportunity_type` — the real value is `New` — and 28,205
  deals, the largest group on the field, silently vanished off the card.
  Multi-pick parameters now always show the field's real values; the model's
  judgement survives as the pre-ticked default.
- **"All of them" is a concept in code, never a value.** A literal "All products"
  reaching the WHERE clause would match nothing. `reports.is_every()` translates
  it to "do not filter on this at all".
- **A count is only shown when it cannot be wrong.** The same word lives on
  unrelated fields — "New" is 53 leads, 28,205 deals, 33,197 audit rows. Where
  ambiguous, no count is offered. A missing number is honest; a confident wrong
  one is not.
- **Zero-count values are not offered**, and **unticking the last value of a
  filter is refused** (an empty `IN ()` means "no records at all").

---

## 8 · The API constraints (hard-won)

`POST /api/v2/custom-query` is **not ordinary SQL**. Every one of these was
discovered by a live failure:

| Constraint | Consequence |
|---|---|
| No `SELECT` keyword | The app supplies parts; the endpoint assembles |
| No `*` **anywhere — including multiplication** | `x * 100` is rejected as a wildcard (422). Percentages divide by the reciprocal: `ROUND(COUNT(a.id) / 0.01 / COUNT(b.id), 2)` |
| No `group_by` parameter | GROUP BY rides inside `query` behind a `1=1` filler |
| `meta.total_records` lies on grouped queries | Counts join rows, not groups |
| Base table gets automatic `deleted_at IS NULL` | Pivots need it written explicitly |
| Base `_cstm` auto-joined | Other `_cstm` tables do not |
| A rejected login returns HTTP 200 | Auth failure must be detected in the body |
| `COUNT(id)`, never `COUNT(*)` | Enforced in `count_fix.py` |

**GROUP BY does work.** The original handoff (§6.1) said it did not and
prescribed client-side fan-out via `run_grouped_query()`. That was disproven on
13 Aug — 42 `lead_source` groups summing exactly to the ungrouped count — and
`run_grouped_query` was deliberately **not built**.

**History lives in `<module>_audit` tables** — 60 of 84 modules have them, with
columns `id, parent_id, field_name, old_value, new_value, updated_at, updated_by`.
This disproved the reference sheet's claim that "recycled → later converted"
could not be answered: it can, and the live answer is **636 leads**.

---

## 9 · Output formatting

- **Indian money**: ₹3,90,30,000 → **₹3.90 crore**. Anything at or above a lakh
  is scaled and named; below that the full grouped figure stays, because
  "0.4 lakh" is worse than "₹40,000".
- **A COUNT is a count, whatever it is called.** `COUNT(leads.id) AS total_leads`
  was rendering as **₹2,413** because "total" is a money word and only the alias
  was consulted. An aggregate's expression now decides, never its alias.
- **Derived amounts are amounts.** `SUM(amount) / 1.2195 AS realistic_close`
  renders as ₹2.02 crore — the fields inside the expression are read.
- **Not everything numeric is money.** A NOT_MONEY list (minutes, hours, days,
  calls, rates, ranks…) is checked first, so "productive_minutes" never gets a ₹.
- **Headers speak CRM**, not MySQL — `product_sub_category` shows as "Product
  Category". The SQL pane still shows the real name.
- **Numbers right-align in a tabular face**, decided from the values rather than
  the column name, because amounts arrive pre-formatted.
- **Indian English throughout**, business words never database words. The model
  is given a "How you speak" section, not just told what to say.
- **Periods are the ones a business reviews.** "All time" and a bare "year to
  date" are banned by founder ruling — they are what gets offered instead of
  thinking about the question. The financial year is 1 April – 31 March.

---

## 10 · What is proven

**End-to-end suite, 20 Aug, against live production data — 51 checks, all passed:**

| | Director | Manager | Executive |
|---|---|---|---|
| Four reports prepared | 47s | 44s | 43s |
| Every parameter pre-answered | ✓ | ✓ | ✓ |
| Build → result, no confirmation | 47s | 31s | 44s |
| Tables built | 6/6 | 5/5 | 6/6 |
| Repairs needed | 0 | 0 | 0 |
| Raw id leaked | none | none | none |

Also verified: no report name repeats within a role · every table titled ·
a typed topic ("renewals") returns 5 reports · a precise typed question keeps
its confirmation, stays one query, and renders counts as counts.

**Against the earlier testbook:** M01 reproduced the 18 Aug baseline exactly
(July 2,176 leads identical).

**Sample live output** (Director, *What we closed*):
- Won by month: Apr ₹1.43 crore / 916 deals · May ₹1.04 crore / 777 · Jun ₹1.52 crore / 898
- Won by product: Tally On Cloud ₹2.46 crore / 3,450 deals · Sangam CRM ₹2.46 crore / **260** deals
- Won by deal kind: Renewal ₹4.09 crore · New ₹1.42 crore · Additional Users ₹15.28 lakh

*(That product row is a good example of why a table is worth reading whole —
identical revenue, one from 3,450 deals and one from 260.)*

The test script is reusable and should be re-run after any change to the
generation path.

---

## 11 · Rules discipline

Every rule ever added is in `RULE_LOG.md`, newest first, **never deleted** — a
retracted rule is marked as corrected rather than removed (see v3.5 correcting
v3.4). Each entry records what triggered it, because a rule without its failure
is just an opinion.

Current: **v3.28**. Versions v3.21–v3.28 were all added in this phase:

| Version | What it settled |
|---|---|
| v3.21 | The tool suggests what to ask, before you have to know |
| v3.22 | The role screen comes first; nothing is decided for you |
| v3.23 | Grain separates the roles (later corrected — see v3.24) |
| v3.24 | A report is a bundle of metrics, not one table |
| v3.25 | The process is the grounding, everywhere |
| v3.26 | Four reports that cover the job, no menu underneath |
| v3.27 | Build means build — no confirmation behind the card |
| v3.28 | One accent, one neutral ramp, four type sizes |

Rules are tagged **[MODEL]** (told to the model) or **[CODE]** (enforced in
code). The pattern throughout: *tell the model, then enforce it anyway.* Every
`_police()` backstop exists because a prompt was not enough.

---

## 12 · Known limits and open questions

### Limits
1. **Speed.** A 6-table report is 31–47 seconds. Blocks run **in sequence**;
   running them concurrently is the obvious next win.
2. **Six tables is the ceiling.** The reference sheet's largest report
   (*Monthly Business Review Pack*) lists 9 metrics.
3. **Sales only.** Service and Project are disabled chips. "Dynamic by
   department" currently means Sales.
4. **Single-user prototype.** In-memory sessions, no auth, one shared CRM login.
   Sessions vanish on restart.
5. **No targets anywhere.** Not a defect — the CRM holds none — but it means
   attainment reporting needs an external target source.
6. **Activity data unverified.** Metrics depending on Calls/Meetings/Email
   population may return nothing. Flagged in the reference sheet's own caveats
   and **not yet measured**.
7. **`leads.product_category_c` has no display labels** in the CRM, so its
   options show backend values. A data limitation, not a code one.

### Open questions for the next phase
- **Concurrency** — fire the 6 blocks in parallel? Cuts 40s to roughly 10.
- **Rate columns need a volume floor** — a rep with one won deal currently sits
  at 100% win rate, above everyone.
- **The R40 id decision, still unanswered** — should `*_id` columns be hidden
  when a readable column survives? More visible now that audit `parent_id` is
  always an id.
- **Should stage parameters stay unticked?** They are pre-ticked for
  one-click building, which is normally the exact assumption the tool refuses.
  Allowed only because the answers are visible before Build.
- **Where does this live?** Deployment, authentication, per-user identity, and
  session persistence are all unaddressed.
- **Service and Project departments** — needs their modules mapped the way Sales
  was.

---

## 13 · Reference material

| Document | Role |
|---|---|
| `MD files/Sanjay_Report_Suggestion_Tool_Handoff_v1.0.md` | Role definitions §2, the 28-report catalog §3, business facts §8 |
| `Sheets/Sales_Reports_by_Role_v2.1.xlsx` | Key metrics and data points per report; data gaps and caveats |
| `Sheets/Sangam_CRM_Sales_Questions_Master_v1.0.xlsx` | The question set the tool is measured against |
| `sanjay/TESTBOOK_MASTER.md` | Captured runs with SQL, payloads and results |
| `sanjay/query-generation-rules/` | The rules and their full history |

**Two corrections to the handoff, both verified:**
1. §6.1's "GROUP BY is NOT supported" is **stale**. It works, proven 13 Aug.
   `run_grouped_query` was deliberately not built.
2. §6.4's `Contract_id` is `contract_id` lowercase in the relationship export.

Everything else in the handoff verified clean: every field it names exists with
the counts it claims (`commission_amount_c` 29,506 · `no_of_user_c` 27,381 ·
`partner_code_c` 19,106 · `event_name_c` 2,744 · `opportunities.city` really is
0), and all eight pivots are real.

---

## 14 · The principles, if nothing else survives

1. **Never assume anything that changes a number.** Ask, with real values and
   real counts.
2. **Tell the model, then enforce it in code.** Every backstop exists because a
   prompt was not enough.
3. **Measure, do not memorise.** Audit tables, pivot population, enum counts,
   retired fields — all discovered by probing, not by reading documentation.
4. **A missing number is honest; a confident wrong one is not.**
5. **The role is the question.** "Sales report" has no single answer.
6. **The data is the answer; the SQL is the receipt.** Show the working, but
   never in front of the result.
7. **Never delete a rule.** Mark it corrected, and record what proved it wrong.
