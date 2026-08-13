"""Offline tests for the B-C-A enforcement and the verify/repair loop.

Uses a scripted stand-in for the model, so the pipeline is exercised with no
API key and no network. Run from the sanjay/ directory:

    python3 test_pipeline.py
"""
from __future__ import annotations

import asyncio
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
for path in (HERE, os.path.join(HERE, "app")):
    if path not in sys.path:
        sys.path.insert(0, path)

import schema_index as si          # noqa: E402
from bca import Conversation, Planner, QueryPlan   # noqa: E402
from llm import LLMError, _extract_json  # noqa: E402


class ScriptedLLM:
    """Returns queued replies in order; records the prompts it was given."""

    def __init__(self, replies):
        self.replies = list(replies)
        self.systems = []

    async def complete_json(self, system, messages, max_tokens=4000, model=""):
        self.systems.append(system)
        if not self.replies:
            raise AssertionError("scripted model ran out of replies")
        return self.replies.pop(0)


PASSED, FAILED = [], []


def check(name, condition, detail=""):
    (PASSED if condition else FAILED).append(name)
    mark = "ok  " if condition else "FAIL"
    print(f"  [{mark}] {name}" + (f"  — {detail}" if detail and not condition else ""))


async def main() -> None:
    idx = si.load()

    # --- 1. generation before confirmation is downgraded, not obeyed -------
    print("\nStep 4 — no generation without explicit confirmation")
    llm = ScriptedLLM([
        {"modules": ["Lead"]},
        {"action": "generate", "table": "leads",
         "select": "leads.lead_source, COUNT(leads.id) AS n",
         "group_by": "leads.lead_source", "explanation": "leads by source"},
    ])
    planner = Planner(llm, idx)
    convo = Conversation(question="leads by source")
    convo.add("user", convo.question)
    reply = await planner.step(convo)
    check("premature generate is downgraded to summarize",
          reply["action"] == "summarize", f"got {reply['action']}")

    # --- 2. the clarification ladder runs, and is capped ------------------
    print("\nB-C-A ladder")
    clarify = {"action": "clarify", "rung": "C", "question": "Which period?",
               "options": ["This month", "YTD"]}
    llm = ScriptedLLM([{"modules": ["Lead"]}] + [dict(clarify)] * 6)
    planner = Planner(llm, idx)
    convo = Conversation(question="leads by source")
    convo.add("user", convo.question)

    actions = []
    for _ in range(6):
        r = await planner.step(convo)
        actions.append(r["action"])
        convo.add("user", "YTD")

    asked = actions.count("clarify")
    check("asks one question at a time", all(a in ("clarify", "summarize") for a in actions))
    check("clarifications are capped at 4", asked == 4, f"asked {asked}")
    check("falls through to summarize once capped", actions[-1] == "summarize")

    # --- 2b. Stage 1 backstops never hand over an empty summary ------------
    print("\nStage 1 — the ladder is honest when it runs out")
    llm = ScriptedLLM([{"modules": ["Lead"]}] + [dict(clarify)] * 6)
    planner = Planner(llm, idx)
    convo = Conversation(question="leads by source")
    convo.add("user", convo.question)
    capped = None
    for _ in range(6):
        capped = await planner.step(convo)
        convo.add("user", "YTD")
    check("cap names what is still unresolved",
          bool(capped.get("unresolved")), str(capped))
    check("cap flags that input is wanted", capped.get("needs_input") is True)
    check("cap never claims to have assumed an answer",
          "assum" not in capped["summary"].lower(), capped["summary"])
    check("questions asked are recorded", len(convo.asked) == 4, str(convo.asked))

    print("\nStage 1 — a premature generate keeps its detail")
    llm = ScriptedLLM([{"modules": ["Lead"]},
                       {"action": "generate", "table": "leads",
                        "select": "leads.lead_source, COUNT(leads.id) AS n",
                        "where": "leads.status = 'Converted' AND leads.deleted_at IS NULL",
                        "group_by": "leads.lead_source", "sort": "n",
                        "explanation": "leads by source"}])
    planner = Planner(llm, idx)
    convo = Conversation(question="leads by source")
    convo.add("user", convo.question)
    downgraded = await planner.step(convo)
    check("downgrade is still a summary", downgraded["action"] == "summarize")
    check("downgrade says what it produces", bool(downgraded["produces"]),
          str(downgraded))
    check("downgrade lists each filter separately",
          len(downgraded["filters"]) == 2, str(downgraded["filters"]))

    print("\nStage 1 — rung and one-question-at-a-time")
    from bca import _rung, _one_question
    check("a valid rung passes through", _rung("b") == "B")
    check("a missing rung is not relabelled C", _rung(None) == "?")
    check("a bogus rung is not relabelled C", _rung("urgent") == "?")
    check("a single question is untouched",
          _one_question("Which period?") == "Which period?")
    check("stacked questions are cut to the first",
          _one_question("Which period? And which metric?") == "Which period?",
          _one_question("Which period? And which metric?"))

    # --- 3. bad SQL is caught and repaired before it can be fired ----------
    print("\nVerify-and-repair loop")
    bad = {"action": "generate", "table": "opportunities",
           "select": "opportunities.id, opportunities.followup_date_count_c",
           "where": "opportunities.sales_stage = 'Closed Won'"}
    good = {"action": "generate", "table": "opportunities",
            "select": "COUNT(opportunities.id) AS n",
            "where": "opportunities.sales_stage = 'Closed Won' AND "
                     "opportunities_cstm.followup_date_count_c > 30"}
    llm = ScriptedLLM([{"modules": ["Opportunity"]}, bad, good])
    planner = Planner(llm, idx)
    convo = Conversation(question="deals with many followup changes")
    convo.add("user", convo.question)
    convo.confirmed = True
    result = await planner.generate_verified(convo)
    check("invalid SQL is not returned",
          "opportunities_cstm" in result["plan"].where)
    check("repair was counted", result.get("repairs") == 1, str(result.get("repairs")))
    check("repair prompt named the real problem",
          "cstm" in convo.turns[-1].content.lower() or
          "custom field" in convo.turns[-1].content.lower())

    # --- 4. unfixable SQL fails honestly rather than firing ---------------
    print("\nUnfixable query")
    nonsense = {"action": "generate", "table": "leads",
                "select": "leads.imaginary_field"}
    llm = ScriptedLLM([{"modules": ["Lead"]}] + [nonsense] * 3)
    planner = Planner(llm, idx)
    convo = Conversation(question="something impossible")
    convo.add("user", convo.question)
    convo.confirmed = True
    try:
        await planner.generate_verified(convo)
        check("refuses to return unverifiable SQL", False, "it returned anyway")
    except LLMError as exc:
        check("refuses to return unverifiable SQL", "verification" in str(exc))

    # --- 5. blocked API constructs never survive generation ---------------
    print("\nAPI guardrails at generation time")
    for label, sel in [
        ("COUNT(*)", "leads.lead_source, COUNT(*) AS n"),
        ("trailing ;", "leads.lead_source, COUNT(leads.id) AS n;"),
    ]:
        llm = ScriptedLLM([{"modules": ["Lead"]},
                           {"action": "generate", "table": "leads", "select": sel,
                            "group_by": "leads.lead_source", "explanation": "x"}])
        planner = Planner(llm, idx)
        convo = Conversation(question="leads by source")
        convo.add("user", convo.question)
        convo.confirmed = True
        try:
            out = await planner.generate_verified(convo)
            sel = out["plan"].select
            clean = "COUNT(*)" not in sel and not sel.rstrip().endswith(";")
            check(f"{label} is removed before firing", clean, sel)
        except LLMError:
            check(f"{label} is removed before firing", False, "rejected outright")

    # --- 5b. endpoint-shape guards ---------------------------------------
    print("\nEndpoint limits")
    from bca import _endpoint_errors

    def codes(reply):
        return [f.code for f in _endpoint_errors(QueryPlan.from_reply(reply), idx)]

    silent = {"table": "leads", "select": "leads.lead_source, COUNT(leads.id) AS n"}
    check("aggregate without group_by is blocked",
          "aggregate-without-group-by" in codes(silent))
    check("same query with group_by passes",
          not codes({**silent, "group_by": "leads.lead_source"}))
    check("aggregate-only needs no group_by",
          not codes({"table": "leads", "select": "COUNT(leads.id) AS n"}))
    check("a column from an unjoined table is caught",
          "table-not-joined" in codes(
              {"table": "opportunities",
               "select": "opportunities.id, accounts.name"}))
    check("the same query passes once the join is declared",
          not codes({"table": "opportunities",
                     "select": "opportunities.id, accounts.name",
                     "join": "JOIN accounts AS a ON a.id = opportunities.id"}))
    # Two-hop pivot join — the shape "state wise sales" needs.
    hop = {"table": "opportunities",
           "select": "accounts.state, SUM(opportunities.amount) AS amt",
           "group_by": "accounts.state",
           "join": "JOIN account_opportunity ON account_opportunity.opportunity_id "
                   "= opportunities.id AND account_opportunity.deleted_at IS NULL "
                   "JOIN accounts ON accounts.id = account_opportunity.account_id "
                   "AND accounts.deleted_at IS NULL"}
    check("a two-hop pivot join passes", not codes(hop), str(codes(hop)))
    check("a pivot joined without its soft-delete guard is caught",
          "pivot-without-soft-delete" in codes(
              {**hop, "join": hop["join"].replace(
                  " AND account_opportunity.deleted_at IS NULL", "")}))
    check("joining ON a pivot-homed field is rejected",
          "join-on-pivot-field" in codes(
              {"table": "opportunities", "select": "opportunities.id, accounts.name",
               "join": "JOIN accounts AS a ON opportunities.account_id = a.id"}))
    check("HAVING is blocked",
          "unsupported-clause" in codes(
              {"table": "leads", "select": "COUNT(leads.id) AS n",
               "where": "1=1 HAVING COUNT(leads.id) > 5"}))

    print("\nGROUP BY is smuggled into the query parameter")
    p = QueryPlan.from_reply({"table": "leads",
                              "select": "leads.lead_source, COUNT(leads.id) AS n",
                              "group_by": "leads.lead_source"})
    check("bare group_by gets a leading condition",
          p.query_param() == "1=1 GROUP BY leads.lead_source", p.query_param())
    p2 = QueryPlan.from_reply({"table": "leads", "select": "COUNT(leads.id) AS n",
                               "where": "leads.status = 'Converted'",
                               "group_by": "leads.lead_source"})
    check("existing conditions are kept ahead of it",
          p2.query_param() == "leads.status = 'Converted' GROUP BY leads.lead_source",
          p2.query_param())
    check("no group_by leaves the query clean",
          QueryPlan.from_reply({"table": "leads", "select": "leads.id",
                                "where": "leads.status = 'Dead'"}).query_param()
          == "leads.status = 'Dead'")
    p3 = QueryPlan.from_reply({"table": "leads",
                               "select": "leads.lead_source, COUNT(leads.id) AS n",
                               "group_by": "leads.lead_source",
                               "sort": "n", "order_by": "DESC"})
    check("api payload matches what the client sends",
          p3.api_payload(200) == {"rest_data": {
              "select": "leads.lead_source, COUNT(leads.id) AS n",
              "query": "1=1 GROUP BY leads.lead_source",
              "sort": "n", "order_by": "DESC",
              "limit": 200, "offset": 0}}, str(p3.api_payload(200)))
    check("payload omits sort/query when unused",
          QueryPlan.from_reply({"table": "leads", "select": "leads.id"})
          .api_payload(50) == {"rest_data": {"select": "leads.id",
                                             "limit": 50, "offset": 0}})
    check("stray SELECT/WHERE keywords are stripped",
          QueryPlan.from_reply({"table": "leads", "select": "SELECT leads.id",
                                "where": "WHERE leads.id IS NOT NULL"}).select == "leads.id")

    # --- 6. the model only ever sees real schema -------------------------
    print("\nGrounding")
    llm = ScriptedLLM([{"modules": ["Lead"]},
                       {"action": "summarize", "summary": "s"}])
    planner = Planner(llm, idx)
    convo = Conversation(question="leads by source")
    convo.add("user", convo.question)
    await planner.step(convo)
    system = llm.systems[-1]
    check("schema block reaches the prompt", "table `leads`" in system)
    check("backend enum keys are supplied", "'Converted'" in system)
    check("pivot guidance is supplied", "pivot" in system.lower())
    check("unpopulated fields are withheld", "opportunities.city" not in system)

    # --- 7. JSON extraction survives fenced / chatty replies -------------
    print("\nModel output parsing")
    check("parses a fenced object",
          _extract_json('```json\n{"action":"clarify"}\n```')["action"] == "clarify")
    check("parses an object with preamble",
          _extract_json('Sure!\n{"action":"generate","sql":"x"}')["action"] == "generate")

    print(f"\n{len(PASSED)} passed, {len(FAILED)} failed")
    if FAILED:
        print("failed: " + ", ".join(FAILED))
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
