"""Run the whole v1.9 query library through the verification layer.

Reads the workbook read-only (it is reference input, never an output), applies
the COUNT(*) -> COUNT(id) fix and the pre-flight sanitiser, then verifies every
query against the schema index.

    python3 check_library.py            # summary
    python3 check_library.py --detail   # every finding, per query
"""
from __future__ import annotations

import os
import sys
from collections import Counter

import openpyxl

import schema_index as si
from count_fix import sanitize
from sql_verify import verify

WORKBOOK = os.path.join(si.REF, "Sangam_CRM_SQL_Queries_v1.9.xlsx")


def load_queries(path: str = WORKBOOK):
    """Yield (number, question, sql). Column G wins when it holds real SQL."""
    wb = openpyxl.load_workbook(path, read_only=True)
    ws = wb["SQL Queries"]
    for row in ws.iter_rows(min_row=4, values_only=True):
        row = (list(row) + [None] * 7)[:7]
        num, question, sql_c, _tables, _notes, _changelog, sql_g = row
        if not num:
            continue
        sql = sql_g if (sql_g and "SELECT" in str(sql_g).upper()) else sql_c
        if sql:
            yield str(num), str(question), str(sql)
    wb.close()


def main() -> None:
    detail = "--detail" in sys.argv
    idx = si.load()

    codes = Counter()
    blocking, clean = [], []

    for num, question, raw in load_queries():
        sql = sanitize(raw)
        findings = verify(sql, idx)
        errors = [f for f in findings if f.level == "ERROR"]
        codes.update(f.code for f in findings)
        (blocking if errors else clean).append(num)

        if detail and findings:
            print(f"\n=== Q{num} — {question}")
            for f in findings:
                print("  " + str(f).replace("\n", "\n  "))

    total = len(blocking) + len(clean)
    print(f"\n{'=' * 60}")
    print(f"{total} queries checked (after COUNT fix + sanitise)")
    print(f"  {len(clean):>3} pass every static check")
    print(f"  {len(blocking):>3} carry a blocking ERROR -> {', '.join('Q' + q for q in blocking)}")
    print("\nfindings by code:")
    for code, n in codes.most_common():
        print(f"  {n:>3}  {code}")


if __name__ == "__main__":
    main()
