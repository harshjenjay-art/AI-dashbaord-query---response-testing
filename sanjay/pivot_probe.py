"""Resolve parallel pivots by asking the database which one carries the data.

Some relationships resolve to several numbered pivots — Opportunity's
`account_id` offers `account_opportunity`, `_1`, `_2`, `_3`. The index refuses
to guess (correctly: they are separate relationships, not duplicates), so the
schema block says "AMBIGUOUS — ask the user", and the planner then asks a
question no business user can answer.

The database knows. This fires one tiny COUNT per candidate and records which
are real and how many links each holds, so the schema block can name the live
pivot instead of asking. A pivot whose FK columns do not exist errors; an
empty one returns 0.

Findings are cached in pivot_probe.json — a relationship's shape does not
change between deployments, so this is run once, not per question.

    python3 pivot_probe.py            # probe every ambiguous pivot
    python3 pivot_probe.py --show     # print what is already known
"""
from __future__ import annotations

import asyncio
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
for p in (HERE, os.path.join(HERE, "app")):
    if p not in sys.path:
        sys.path.insert(0, p)

import schema_index as si                              # noqa: E402
from crm_client import CRMError, SangamCRMClient       # noqa: E402

CACHE = os.path.join(HERE, "pivot_probe.json")


def load() -> dict:
    """{"<module>.<field>": {"pivot": name, "links": n, "checked": [...]}}"""
    if not os.path.exists(CACHE):
        return {}
    try:
        with open(CACHE) as fh:
            return json.load(fh)
    except Exception:                                  # noqa: BLE001
        return {}


def resolved(module: str, field: str) -> dict:
    """What probing decided for one ambiguous field, or {}."""
    return load().get(f"{module}.{field}", {})


def ambiguous_fields(idx: si.SchemaIndex) -> list:
    """Every (module, field) the index could not resolve to one pivot."""
    out = []
    for mod in idx.modules.values():
        for name, f in mod.fields.items():
            if f.ambiguous_pivot:
                out.append((mod, name, f))
    return out


async def _links(crm, pivot: str, fk: str, base_table: str) -> int:
    """Rows in this pivot, or -1 if the pivot/FK does not really exist."""
    try:
        result = await crm.custom_query(
            select=f"COUNT({pivot}.{fk}) AS n "
                   f"FROM {base_table} "
                   f"JOIN {pivot} ON {pivot}.{fk} = {base_table}.id "
                   f"AND {pivot}.deleted_at IS NULL",
            limit=1)
        rows = result.rows
        return int(rows[0].get("n") or 0) if rows else 0
    except CRMError:
        return -1                                      # unknown column


async def probe(only: str = "") -> dict:
    """Probe every ambiguous pivot and cache the verdicts."""
    idx = si.load()
    crm = SangamCRMClient()
    found = load()

    targets = ambiguous_fields(idx)
    if only:
        targets = [t for t in targets if f"{t[0].name}.{t[1]}" == only]
    print(f"probing {len(targets)} ambiguous field(s)\n" + "=" * 66)

    try:
        for mod, name, f in targets:
            key = f"{mod.name}.{name}"
            print(f"\n{key}  ({len(f.pivot_candidates)} candidates)")
            checked = {}
            for cand in f.pivot_candidates:
                pivot = cand["pivot"]
                # The FK pointing back at THIS module is the related side when
                # we are the related module, else the parent side.
                for fk in (cand.get("related_fk"), cand.get("parent_fk")):
                    if not fk:
                        continue
                    n = await _links(crm, pivot, fk, mod.table)
                    if n >= 0:
                        checked[pivot] = n
                        print(f"    {pivot:<28} {n:>9,} links")
                        break
                else:
                    checked[pivot] = -1
                if pivot not in checked:
                    checked[pivot] = -1
                    print(f"    {pivot:<28}    (FK column does not exist)")

            live = {p: n for p, n in checked.items() if n > 0}
            if len(live) == 1:
                winner = next(iter(live))
                print(f"  -> RESOLVED: {winner} ({live[winner]:,} links)")
            elif len(live) > 1:
                winner = max(live, key=live.get)
                print(f"  -> {len(live)} populated; largest is {winner} "
                      f"({live[winner]:,}) — still ambiguous, will ask")
                winner = ""
            else:
                winner = ""
                print("  -> none populated")

            found[key] = {"pivot": winner, "links": live.get(winner, 0),
                          "checked": checked}
    finally:
        await crm.aclose()

    with open(CACHE, "w") as fh:
        json.dump(found, fh, indent=1, sort_keys=True)
    solved = sum(1 for v in found.values() if v.get("pivot"))
    print("\n" + "=" * 66)
    print(f"  {solved}/{len(found)} resolved to a single live pivot")
    print(f"  wrote {CACHE}")
    return found


def _show() -> None:
    data = load()
    if not data:
        print("nothing probed yet — run: python3 pivot_probe.py")
        return
    for key, v in sorted(data.items()):
        if v.get("pivot"):
            print(f"  {key:<34} -> {v['pivot']} ({v['links']:,} links)")
        else:
            live = [p for p, n in v.get("checked", {}).items() if n > 0]
            print(f"  {key:<34} -> unresolved ({len(live)} populated)")


if __name__ == "__main__":
    if "--show" in sys.argv:
        _show()
    else:
        only = next((a for a in sys.argv[1:] if not a.startswith("-")), "")
        asyncio.run(probe(only))
