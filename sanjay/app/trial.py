"""Decide between parallel pivots by running the user's actual question.

A relationship that resolves to several pivots cannot be settled by a hardcoded
table — `account_opportunity` vs `_1` is a fact about today's schema, and a new
numbered pivot appears the moment someone adds a relationship in the CRM. So
nothing here is written down: each candidate is run against THIS question, the
answers are compared to a no-join baseline, and the one that accounts for most
of the real total is recommended.

Coverage is the measure, because the failure mode is a join that silently drops
rows. If the CRM says 34,722 closed-won deals and a pivot returns 34,050, that
pivot loses 672 of them — and the numbers still look plausible, which is what
makes it dangerous.

    from trial import rank_pivots
    options = await rank_pivots(crm, plan, candidates)
    # -> [{pivot, coverage, deals, rows, recommended, sample}, ...]
"""
from __future__ import annotations

import asyncio
import logging
import re

log = logging.getLogger("sanjay.trial")

TRIAL_LIMIT = 100          # enough rows to compare shape, small enough to be cheap
AGG = re.compile(r"\b(COUNT|SUM)\s*\(\s*([A-Za-z_][\w.]*)\s*\)", re.I)


def _baseline_select(plan) -> str:
    """The same aggregate, with no join at all — the true population size."""
    m = AGG.search(plan.select)
    if not m:
        return f"COUNT({plan.table}.id) AS n"
    return f"{m.group(1)}({m.group(2)}) AS n"


def _swap(text: str, old: str, new: str, fks: dict) -> str:
    """Rewrite a join/where for a different pivot, FK names included."""
    out = re.sub(rf"\b{re.escape(old)}\b", new, text)
    for old_fk, new_fk in fks.items():
        if old_fk and new_fk and old_fk != new_fk:
            out = re.sub(rf"\b{re.escape(new)}\.{re.escape(old_fk)}\b",
                         f"{new}.{new_fk}", out)
    return out


async def rank_pivots(crm, plan, candidates: list, base_pivot: str = "") -> list:
    """Run `plan` once per candidate pivot and rank by coverage.

    `candidates` is the field's `pivot_candidates` from the schema index.
    Returns one entry per pivot that ran, best first, with `recommended` set
    on the winner. Never raises — a candidate that errors is reported, not
    fatal.
    """
    # The base is whichever candidate the plan ACTUALLY joins — not
    # candidates[0], whose order comes from the relationship export. Getting
    # this wrong makes every swap a no-op, so all variants run the original
    # query and report identical coverage, which reads as "they agree".
    if not base_pivot:
        joined = {t.lower() for t in re.findall(r"\bJOIN\s+(\w+)", plan.join, re.I)}
        base_pivot = next((c["pivot"] for c in candidates
                           if c["pivot"].lower() in joined), "")
    if not base_pivot:
        return []

    # How many records exist at all under the same filters, without the join.
    where = re.sub(r"\s*GROUP BY.*$", "", plan.query_param(), flags=re.I | re.S)
    total = 0
    try:
        r = await crm.custom_query(select=_baseline_select(plan),
                                   query=where.strip(), limit=1)
        total = int(float(r.rows[0].get("n") or 0)) if r.rows else 0
    except Exception as exc:                            # noqa: BLE001
        log.warning("trial baseline failed: %s", exc)

    results = []
    for cand in candidates:
        pivot = cand["pivot"]
        fks = {}
        base = next((c for c in candidates if c["pivot"] == base_pivot), {})
        fks[base.get("related_fk")] = cand.get("related_fk")
        fks[base.get("parent_fk")] = cand.get("parent_fk")

        select = _swap(plan.select_param(), base_pivot, pivot, fks)
        query = _swap(plan.query_param(), base_pivot, pivot, fks)
        try:
            res = await crm.custom_query(
                select=select, query=query, sort=plan.sort,
                order_by=plan.order_by if plan.sort else "",
                limit=TRIAL_LIMIT, grouped=plan.grouped)
        except Exception as exc:                        # noqa: BLE001
            results.append({"pivot": pivot, "error": str(exc), "covered": 0,
                            "coverage": 0.0, "rows": 0})
            continue

        # Sum the aggregate across groups — that is what the join accounted for.
        covered, key = 0, ""
        if res.rows:
            for k, v in res.rows[0].items():
                if isinstance(v, (int, float)) or str(v).replace(".", "", 1).isdigit():
                    key = k
                    break
            if key:
                covered = sum(float(r.get(key) or 0) for r in res.rows)

        results.append({
            "pivot": pivot,
            "rows": len(res.rows),
            "covered": covered,
            "coverage": (covered / total) if total else 0.0,
            "sample": res.rows[:3],
        })

    ran = [r for r in results if not r.get("error")]
    ran.sort(key=lambda r: (-r["coverage"], -r["rows"]))
    for i, r in enumerate(ran):
        r["recommended"] = (i == 0 and r["coverage"] > 0)
    for r in results:
        r.setdefault("recommended", False)
        r["baseline_total"] = total

    if ran:
        log.info("pivot trial: %s", "  ".join(
            f"{r['pivot']}={r['coverage']:.1%}" for r in ran))
    return sorted(results, key=lambda r: (-r.get("coverage", 0), r["pivot"]))


def as_options(ranked: list) -> list:
    """Render the ranking as clarification options a person can choose from."""
    out = []
    for r in ranked:
        if r.get("error"):
            continue
        pct = f"{r['coverage']:.0%}" if r["baseline_total"] else "—"
        tag = "  ← recommended (most complete)" if r.get("recommended") else ""
        out.append(f"{r['pivot']}: covers {pct} of the total, "
                   f"{r['rows']} groups{tag}")
    return out
