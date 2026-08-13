"""Build the schema source from the CRM API instead of exported spreadsheets.

The workbooks under Sheets/ are snapshots someone exported by hand, so they
drift the moment a custom field is added. Every fact in them is served live by
three endpoints:

  POST /api/v2/mobile-layout        modules, table names, dropdown definitions
  POST /api/v2/get-relationships    relationship + pivot definitions
  POST /api/v2/module-usage-stats   per-module field list, record counts,
                                    and per-dropdown key/label/count

The output is written to api_export.json, which schema_index.py can build from
in place of period_responses_*.json + Relationships_*.xlsx.

Cost note: mobile-layout and get-relationships are one call each; usage-stats
is one call PER MODULE. A full sweep of ~102 modules is ~104 calls, spaced by
the client's 60/min throttle — roughly two minutes. Use --modules to fetch a
subset while testing.

    python3 schema_fetch.py --modules Lead,Opportunity,Contact
    python3 schema_fetch.py --all
    python3 schema_fetch.py --all --compare      # report drift, write nothing
"""
from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
for path in (HERE, os.path.join(HERE, "app")):
    if path not in sys.path:
        sys.path.insert(0, path)

from crm_client import CRMError, SangamCRMClient   # noqa: E402

EXPORT = os.path.join(HERE, "api_export.json")

# module-usage-stats reports counts for whatever WHERE clause it is given, so
# the periods the index carries are the same call with a different filter.
# "All Time" is the unfiltered call and the only one needed to build an index.
PERIOD_QUERIES = {
    "All Time": "",
    "30d": "{table}.created_at >= DATE_SUB(NOW(), INTERVAL 30 DAY)",
    "6m": "{table}.created_at >= DATE_SUB(NOW(), INTERVAL 6 MONTH)",
    "12m": "{table}.created_at >= DATE_SUB(NOW(), INTERVAL 12 MONTH)",
    "24m": "{table}.created_at >= DATE_SUB(NOW(), INTERVAL 24 MONTH)",
}


async def fetch_layout(crm: SangamCRMClient) -> dict:
    """Module names, their tables, and the dropdown key -> label maps."""
    body = await crm._post_with_retry("/api/v2/mobile-layout",
                                      {"rest_data": {"type": "all"}})
    tables, labels = {}, {}
    for entry in body.get("web_layout") or []:
        name, table = entry.get("module_name"), entry.get("table_name")
        if name and table:
            tables[name] = table

    # dom_list maps a dropdown name to [{key: label}, ...]. Flattened here so
    # the index can show a backend key beside the words a user would say.
    for dom_name, options in (body.get("dom_list") or {}).items():
        flat = {}
        for opt in options or []:
            if isinstance(opt, dict):
                flat.update(opt)
        if flat:
            labels[dom_name] = flat
    return {"tables": tables, "dom_labels": labels}


async def fetch_relationships(crm: SangamCRMClient) -> list:
    body = await crm._post_with_retry("/api/v2/get-relationships", {"rest_data": {}})
    return body.get("data") or []


async def fetch_module(crm: SangamCRMClient, module: str, table: str,
                       periods: list) -> dict:
    """Field list, record counts and dropdown breakdowns for one module."""
    out = {}
    for period in periods:
        where = PERIOD_QUERIES[period].format(table=table) if PERIOD_QUERIES[period] else ""
        body = await crm._post_with_retry(
            "/api/v2/module-usage-stats",
            {"module": module, "assigned_id": "", "query": where})
        rows = body.get("data") or []
        if not rows:
            continue
        row = rows[0]
        out[period] = {
            "total_records": row.get("total_records", 0),
            "fields": row.get("fields") or [],
        }
    return out


async def build(modules: list, periods: list, compare: bool) -> dict:
    crm = SangamCRMClient()
    try:
        layout = await fetch_layout(crm)
        rels = await fetch_relationships(crm)
        tables = layout["tables"]

        wanted = modules or sorted(tables)
        missing = [m for m in wanted if m not in tables]
        if missing:
            print(f"  not in mobile-layout, skipped: {', '.join(missing)}")
        wanted = [m for m in wanted if m in tables]

        print(f"  {len(tables)} modules, {len(rels)} relationships, "
              f"{len(layout['dom_labels'])} dropdown maps")
        print(f"  fetching stats for {len(wanted)} module(s) "
              f"x {len(periods)} period(s) = {len(wanted) * len(periods)} calls")

        stats, failed = {}, []
        for i, module in enumerate(wanted, 1):
            try:
                stats[module] = await fetch_module(crm, module, tables[module], periods)
                total = stats[module].get("All Time", {}).get("total_records", "?")
                print(f"    [{i}/{len(wanted)}] {module:<26} {total:>10,} records"
                      if isinstance(total, int) else
                      f"    [{i}/{len(wanted)}] {module:<26} {total}")
            except Exception as exc:              # noqa: BLE001
                # A read timeout on one big module must not discard the other
                # 90. module-usage-stats scans every field of every row, so a
                # large module can exceed the client's 60s ceiling; that is a
                # property of the endpoint, not an error in the sweep.
                kind = type(exc).__name__
                detail = getattr(exc, "safe", "") or kind
                failed.append((module, detail))
                print(f"    [{i}/{len(wanted)}] {module:<26} SKIPPED — {detail}")
            sys.stdout.flush()

        if failed:
            print(f"\n  {len(failed)} module(s) could not be fetched:")
            for name, why in failed:
                print(f"    {name:<26} {why}")
            print("  Re-run with --modules <names> to retry just those.")

        export = {
            "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "source": "api",
            "tables": tables,
            "dom_labels": layout["dom_labels"],
            "relationships": rels,
            "module": stats,
        }
    finally:
        await crm.aclose()

    if compare:
        _compare(export)
    else:
        with open(EXPORT, "w") as fh:
            json.dump(export, fh, indent=1)
        print(f"\n  wrote {EXPORT} ({os.path.getsize(EXPORT):,} bytes)")
    return export


def _compare(export: dict) -> None:
    """Report drift between the live API and the index currently in use."""
    import schema_index as si
    idx = si.load()
    print("\n  module                     index      live      drift")
    print("  " + "-" * 52)
    for module, periods in sorted(export["module"].items()):
        live = periods.get("All Time", {}).get("total_records")
        mod = idx.modules.get(module)
        if live is None or mod is None:
            print(f"  {module:<24} {'—':>8} {live if live is not None else '—':>9}"
                  f"   {'not in index' if mod is None else 'no data'}")
            continue
        drift = live - mod.total_records
        flag = "" if drift == 0 else f"  {drift:+,}"
        print(f"  {module:<24} {mod.total_records:>8,} {live:>9,}{flag}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--modules", help="comma-separated module names")
    ap.add_argument("--all", action="store_true", help="every module in mobile-layout")
    ap.add_argument("--periods", default="All Time",
                    help="comma-separated: " + ", ".join(PERIOD_QUERIES))
    ap.add_argument("--compare", action="store_true",
                    help="report drift against the current index, write nothing")
    args = ap.parse_args()

    if not args.modules and not args.all:
        ap.error("give --modules NAME,NAME or --all")

    modules = [m.strip() for m in args.modules.split(",")] if args.modules else []
    periods = [p.strip() for p in args.periods.split(",")]
    bad = [p for p in periods if p not in PERIOD_QUERIES]
    if bad:
        ap.error(f"unknown period(s): {', '.join(bad)}")

    asyncio.run(build(modules, periods, args.compare))


if __name__ == "__main__":
    main()
