"""Measure which modules have a `<table>_audit` companion, and record it.

The CRM's metadata API enumerates modules; audit tables are not modules, so
nothing in the export mentions them. Their existence has to be measured against
the live database, one probe per module table — asking for a `<table>_audit`
that does not exist is a 500, not an empty result, so guessing is not an option.

    python3 audit_probe.py          # probe and write into schema_index.json
    python3 audit_probe.py --dry    # probe and print, change nothing

Re-run when modules are added. `schema_index.build()` carries the measured list
across a rebuild so a rebuild does not silently drop it.
"""
from __future__ import annotations

import asyncio
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "app"))

import schema_index as si                      # noqa: E402
from crm_client import SangamCRMClient, CRMError  # noqa: E402


async def probe() -> list:
    idx = si.load()
    tables = sorted({m.table for m in idx.modules.values()})
    client = SangamCRMClient()
    found = []
    try:
        for t in tables:
            audit = f"{t}{si.AUDIT_SUFFIX}"
            try:
                r = await client.custom_query(
                    select=f"{audit}.id, {audit}.field_name", limit=1)
                found.append(audit)
                print(f"  yes  {audit:44} ~{r.total_records:,} rows", flush=True)
            except CRMError:
                print(f"  no   {audit}", flush=True)
    finally:
        await client.aclose()
    return found


def main() -> None:
    found = asyncio.run(probe())
    print(f"\n{len(found)} audit tables")
    if "--dry" in sys.argv:
        return
    with open(si.CACHE) as fh:
        cached = json.load(fh)
    cached["audit_tables"] = found
    with open(si.CACHE, "w") as fh:
        json.dump(cached, fh)
    print(f"written to {si.CACHE}")


if __name__ == "__main__":
    main()
