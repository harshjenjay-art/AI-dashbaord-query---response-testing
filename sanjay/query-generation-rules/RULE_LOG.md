# Rule Log — every rule added, newest first
**Companion to `QUERY_GENERATION_RULES.md`. Append at the top. Never delete a row.**

Each entry: date · stage · rule · tag · what triggered it.

---

### 2026-08-13 — v3.7 · two live failures
- **[Stage 4] GROUP BY cannot reference a select alias** · [CODE] · `GROUP BY won_month` -> 500 `Unknown column 'won_month'`. The endpoint runs `select count(*) as aggregate from <table> where <your query>` for pagination, and that query has no select list, so the alias does not exist in it. Repeat the full expression instead. `sort` DOES resolve aliases — only GROUP BY is affected. Enforced: `QueryPlan.query_param()` expands aliases; a WARN records that it happened. Triggered: "New vs Renewal sales month wise", ref 151848.
- **[Stage 6] The wire and the log must read the same field** · [CODE] · confirm sent `plan.select` (bare columns) while logging `plan.api_payload()` (which uses `select_param()`, carrying FROM/JOIN). The API therefore inferred the base table from the first column prefix — `accounts` — and dropped the join, while the logged payload looked perfect and passed every manual replay. Cost four wrong hypotheses (column order, date filters, limit, the pivot trial) before the mismatch was spotted. A diagnostic that does not read the sent bytes will confidently point away from the bug.

### 2026-08-13 — v3.6 · measure, do not memorise
- **[Stage 5] Parallel pivots are ranked by running the actual question** · [CODE] · `app/trial.py`. Founder ruling: a manual pivot mapping breaks when the schema changes, so nothing is stored. Each candidate is run against this question, compared to a no-join baseline, and ranked by coverage. Live on state-wise closed-won: account_opportunity_1 99.1% (34,421 of 34,723), account_opportunity 98.4%, _2/_3 0.1%. The recommendation is the OPPOSITE of the one I would have hardcoded.
- **[Stage 2] Similar fields are ranked by RECENT record count** · [MODEL] · the schema block now carries a 6-month count beside each field and flags STALE where a field has history but nothing in 6 months. Two fields can both look populated while only one is still written to; a dead field returns rows that stop at some date, which reads as a real answer.
- **[bug] The trial ranked nothing until the base pivot was read from the plan** · it assumed `candidates[0]`, which is export order (`account_opportunity_2`), not the pivot the query actually joins. Every swap was a no-op, so all four variants ran the identical query and reported identical coverage — which reads as "they agree" rather than "the test did not run". Caught because the numbers contradicted an earlier manual test.

### 2026-08-13 — v3.5 · parallel pivots measured, not guessed (CORRECTS v3.4)
- **[Stage 2] RETRACTED: "the unnumbered pivot is the live one"** · the v3.4 claim was wrong. It rested on probing all four candidates with `opportunity_id`, which only the unnumbered pivot has — the others use `opportunity_id_1/_2/_3`, so they failed for the wrong reason and I read that as "not real". Probed with each pivot's own FK: account_opportunity 50,915 links, account_opportunity_1 50,140, _3 49, _2 44. All four carry data.
- **[Stage 2] Parallel pivots give DIFFERENT answers — never auto-pick** · [CODE] · same state-wise closed-won question: account_opportunity -> 100 states, 34,050 deals, top Maharashtra 1.19B; account_opportunity_1 -> 66 states, 34,420 deals, top **Gujarat** 1.48B. True ungrouped total 34,722 deals, so neither is complete. Two plausible answers naming different top states is exactly the silent-wrong-answer class.
- **[Stage 2] `pivot_probe.py` measures every ambiguous pivot** · [CODE] · one COUNT per candidate using its own FKs, cached to pivot_probe.json. The schema block now carries the measured link counts, so the planner can offer a rung-B fork with real numbers rather than asking "which of these four?" — a question no business user can answer.

### 2026-08-13 — v3.4 · multi-join lifted (state wise sales)
- **[Stage 4] Any number of joins is accepted** · [MODEL] · three verified live, including a two-hop pivot; LEFT JOIN works too. The single-join limit was OURS, not the API's — written conservatively when only one join had been tested. Triggered: founder asked whether the single join was a real constraint.
- **[Stage 2] Cross-module fields go through the pivot in two hops** · [MODEL] · `opportunities -> account_opportunity -> accounts`. Needed because `opportunities.state` and `opportunities.city` exist with **0 records** — the Stage 2 zero-record rule showing up in a real question. Live: state-wise closed-won, Maharashtra 1,192,570,337.50 across 11,722 deals.
- **[Stage 3] Every joined pivot needs its own soft-delete guard** · [MODEL] → **[CODE]** · a pivot joined without `deleted_at IS NULL` counts deleted links, which inflates an aggregate rather than erroring. Enforced in `_endpoint_errors` as `pivot-without-soft-delete`.
- **[Stage 4] The ON-column pivot check runs on every join** · [CODE] · it previously inspected only the first ON clause, so a bad second join passed verification.
- **[Stage 2] Of parallel numbered pivots, the UNNUMBERED one is live** · [CODE-relevant] · `account_opportunity` carries 50,915 rows; `account_opportunity_1/_2/_3` do not even have `opportunity_id` (500, unknown column in on clause). Verified by probing each.

### 2026-08-13 — v3.3 · durable error log
- **[Stage 6] Every failure writes to `logs/errors.jsonl`** · [CODE] · question, generated SQL, exact rest_data, upstream response verbatim, traceback; user gets a short ref to quote. Triggered: founder request. `exc.detail` carries the raw SQL error and is correctly kept from the browser, but it was only reaching stdout — so the one thing needed to diagnose a failure died with the process. Six paths wired: CRM query, generation/verification, planner, unhandled, LLM transport, CRM login. Secrets redacted at any depth; file self-trims at 2 MB.

### 2026-08-13 — v3.2 · result presentation
- **[Stage 6] Never show a raw id in the result table** · [CODE] · `assigned_user_id` is replaced by `assigned_user_name`, not shown beside it. Triggered: founder ruling. The earlier build kept both columns deliberately — the id was what the query grouped on — but a UUID is noise to the reader, and the id is still in the raw result server-side. Enforced: `resolve.annotate()`.

### 2026-08-13 — v3.1 · rulings executed (audit steps 3-8)
- **[Stage 3] `NOW()` + `INTERVAL` supported** · [CODE] · added to DOCUMENTED_FUNCTIONS. Triggered: F2 live test — `leads.created_at >= NOW() - INTERVAL 30 DAY` returned 200 / 2,319 rows. Cleared 9 spurious warnings across S4a/S4b/S4c/S6/S7/S11 and others; one remains (`FIELD` in Q12, still undocumented).
- **[Stage 3] `NOW()` is server-local, not UTC** · [MODEL] · keep it in ported queries (the data was written in the same clock); prefer explicit UTC ranges in generated SQL when day boundaries matter.
- **[Stage 4] `SELECT` blocked in every parameter, incl. `select`** · [CODE] · 422 `forbidden keyword: 'select'`, with a bare-column control returning 200 on the identical query. Doc V4 is wrong. **Corollary: `FROM`/`JOIN` are not blocked** — the inline-join capability survives, so the F1 unlock is unaffected.
- **[Stage 4] `meta.total_records` on grouped calls** · [CODE] · returns the largest group, not the row count. Use `len(data[])`.
- **[Stage 2] Foreign-qualified fields are no longer invisible** · [CODE] · `accounts.name` inside a `FROM opportunities` query was silently passed and then rejected by the API as `Unknown column`. Now `unknown-table`. This was the only gap where verification could report success on a query that cannot run.
- **[Stage 3] Bare table aliases rejected** · [MODEL] → **[CODE]** promotion · `FROM leads l` parses and fails at runtime in Laravel 11. The rule claimed [CODE] while nothing enforced it; 84 instances across the 57 legacy queries were invisible.
- **[Stage 2] `event_members.event_management_id` is a DIRECT relate column** · [CODE] · added to `DIRECT_RELATE_EXCEPTIONS`; the classifier had guessed "pivot" from the `_id` suffix and the parallel pivots, wrongly rejecting Sales query S2. Founder-verified against the metadata; the Stage 2 conventions table was right and the verifier was wrong.
- **[infra] The schema index could not be rebuilt at all** · found while applying the above. `RELATIONSHIPS_XLSX` pointed at the project root, but the workbooks had been moved into `Sheets/`; the cached index kept working, so the breakage was invisible until someone ran `--build`. Both paths are now accepted.

### 2026-08-13 — v3.0 · Stage 4/5 corrected by live test (closes pending decision #2)
Twelve probes against `enjayworld.njcrm.in`, read-only, small limits.

- **[Stage 4] GROUP BY belongs at the end of `query`** · [CODE] · **REVERSES the v2.0 rule.** The soft-delete filter is **prepended**, not appended — proven by SQL leaked in a 500: `where leads.deleted_at is null and 1=1 GROUP BY leads.lead_source`. Your text ends the WHERE clause, which is where GROUP BY goes. Correctness: 42 `lead_source` groups summed to **153,224**, matching the ungrouped `COUNT(leads.id)` exactly.
- **[Stage 4] Something must precede GROUP BY** · [CODE] · bare `GROUP BY ...` = 500 syntax error; prefix `1=1`.
- **[Stage 4] Nothing may follow GROUP BY** · [CODE] · trailing `ORDER BY` fails with `Unknown column 'n' in 'order clause'` — the endpoint runs a `count(*) as aggregate` pagination query where the alias does not exist; trailing `LIMIT` is a syntax error. Use the `sort`/`order_by`/`limit` **parameters**. *(This, not the GROUP BY, was the true cause of the Q7 failure that produced the wrong v2.0 rule.)*
- **[Stage 5] Fan-out demoted from mandate to fallback** · [CODE] · structural. One native grouped call is the default: one request instead of N, atomically consistent, proven exact.
- **[Stage 4] Multi-table JOINs work** · [MODEL] · `leads.id, users.name FROM leads JOIN users ON users.id = leads.assigned_user_id` returns rows; the same join with `COUNT` + `GROUP BY users.name` also works. **The ON column must be main-homed** — `opportunities.account_id` is pivot-homed and fails with `Unknown column ... in 'on clause'`, which is Stage 2's pivot rule showing up at the SQL layer. Closes pending decision #2. To be promoted to [CODE] once the verifier can validate a second table.
- **[Stage 4] Subqueries are impossible** · [CODE] · they require `SELECT`, blocked in every parameter. Doc V4's claim that select-list subqueries are allowed is wrong.
- **[Stage 3] `SELECT` is forbidden in every parameter** · [CODE] · corrected from "allowed only in `select`". 422 in `select`, `query` and `sort` alike.
- **[Stage 4] No cross-module auto-resolution** · [CODE] · naming `accounts.name` while querying `opportunities` does not make the API join for you — `Unknown column` in the field list. Write the JOIN.
- **[Meta] `HOW_TO_EXTEND.md` worked example rewritten** · it had been teaching the disproven rule as the model to copy. Added the lesson that produced it: infer a rule from the SQL the server built, not from the bare fact that a query failed.

### 2026-08-13 — v2.1 · Stage 1 hardened (closes pending decision #1)
- **[Stage 1] At the cap, name the gaps** · [CODE] · list every unanswered question in `unresolved` and set `needs_input`; never state or imply an assumed answer. Triggered: founder ruling 13 Aug 2026. The cap previously returned `"Proceeding with the details gathered so far."` with empty `produces`/`filters` — a confirmation with nothing behind it, which is a silent assumption wearing a confirm button. Enforced: `_police()` in `app/bca.py`, questions tracked on `Conversation.asked`.
- **[Stage 1] Correction to the record** · [CODE] · the build never auto-generated after 4 rounds; it downgrades to `summarize`, and `/api/confirm` was always the only path that runs anything. Triggered: audit of `_police()` while answering "are we following the B-C-A rule". The v2.0 OPEN POINT overstated the conflict.
- **[Stage 1] Every summary states what it produces** · [CODE] · a summary downgraded from a premature `generate` now derives `produces`/`filters` from the parts the model already sent instead of emitting `[]`. Triggered: same audit.
- **[Stage 1] Rung validated to C/B/A** · [CODE] · anything missing or invalid becomes `"?"` and is logged, never silently relabelled `C`. Triggered: `reply.setdefault("rung", "C")` was putting the wrong chip text in front of the user.
- **[Stage 1] One question at a time** · [MODEL] → **[CODE]** promotion · a stacked clarify is cut to its first question and the drift logged. Triggered: audit found the rule had never been checked by anything.

### 2026-08-11 — canonical v2.0 reconciliation
- **[Stage 3] No UNION** · [CODE] · a/b/c multi-dimension reports must stay separate calls. Triggered: `union` confirmed in the API's blocked-keyword list; our Q4/Q13 splits would break if merged.
- **[Stage 4] No GROUP BY, cannot be smuggled** · [CODE] · fan-out only. Triggered: Q7 month-on-month returned "SQL rejected by database" — auto-filter appended after a smuggled GROUP BY.
- **[Stage 4] `meta.total_records` only trustworthy on ungrouped queries** · [CODE] · read per fan-out call, never from an attempted-grouped call. Triggered: reconciliation of Claude Code's "total_records lies on grouped queries" note.
- **[Stage 4] Corrected over-restriction** · [MODEL] · "one table / no subqueries" softened to "allowed by API, verify per case." Triggered: contradiction between Claude Code's build and API doc V4.
- **[Stage 2] Decision maker = `hierarchy = '00'`** · [CODE] · not `designation LIKE '%Decision Maker%'`. Triggered: metadata proved `hierarchy` is a structured enum (key '00', 4,760 records); `designation` is free text (unreliable). Q12 depends on it.
- **[Stage 3] `COUNT(id)` not `COUNT(*)`** · [CODE] · qualified to driving table when joined. Triggered: `*` blocked by API + founder rule.
- **[All] Every rule tagged [MODEL]/[CODE]** · structural · so safety-critical rules are visibly guarantees, not hopes.

### (earlier) — v1.0 baseline (Claude Code's first summary)
- B-C-A clarification ladder · [MODEL] · one question at a time, C→B→A, summarize before generate.
- Schema grounding · [CODE] · every table/field/value checked against verified index; zero-record fields withheld; backend keys not labels.
- Verification-before-fire · [CODE] · 13 failure classes + endpoint checks; repair-prompt loop; fail honestly rather than fire bad SQL.
- Execution safety · [CODE] · throttle ~1/s, 401 re-login, 429 backoff, raw 500 never surfaced, user IDs resolved to names on the way out, result rows never returned to model.

*End of log.*