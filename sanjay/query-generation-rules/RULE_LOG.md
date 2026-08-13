# Rule Log — every rule added, newest first
**Companion to `QUERY_GENERATION_RULES.md`. Append at the top. Never delete a row.**

Each entry: date · stage · rule · tag · what triggered it.

---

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