"""Port a standalone SQL statement into custom-query's `rest_data` parts.

The 57 reviewed queries in Sheets/ are ordinary SQL. The endpoint accepts no
SQL: it takes a column list, a WHERE fragment, and sort/limit parameters, and
rejects the `SELECT` keyword outright. Regenerating the queries would risk
re-introducing errors that three sessions of review already removed, so they
are transformed mechanically instead.

Steps 1-7 of the ruling are done here. Steps 8-9 (subqueries, UNION) cannot be
done mechanically and are reported for a per-query decision.

    from port import port_query
    rest, notes = port_query(sql)

    python3 port.py            # port both workbooks and report
"""
from __future__ import annotations

import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
for p in (HERE, os.path.join(HERE, "app")):
    if p not in sys.path:
        sys.path.insert(0, p)

from count_fix import sanitize                       # noqa: E402

DEFAULT_LIMIT = 100

# Clause heads, in the order MySQL requires them.
_ORDER_BY = re.compile(r"\bORDER\s+BY\b", re.I)
_GROUP_BY = re.compile(r"\bGROUP\s+BY\b", re.I)
_WHERE = re.compile(r"\bWHERE\b", re.I)
_FROM = re.compile(r"\bFROM\b", re.I)
_LIMIT = re.compile(r"\bLIMIT\s+\d+(?:\s*,\s*\d+)?", re.I)
_HAVING = re.compile(r"\bHAVING\b", re.I)
_UNION = re.compile(r"\bUNION\b", re.I)
_SUBQUERY = re.compile(r"\(\s*SELECT\b", re.I)
# `FROM leads l` / `JOIN users u` — an alias with no AS.
_BARE_ALIAS = re.compile(
    r"\b(FROM|JOIN)\s+([A-Za-z_]\w*)\s+(?!AS\b)([A-Za-z_]\w*)\b", re.I)
_ALIAS_STOP = {
    "on", "join", "left", "right", "inner", "cross", "outer", "full",
    "natural", "using", "where", "group", "order", "limit", "offset",
    "having", "and", "or", "union", "set",
}


def _split_top(text: str, pattern: re.Pattern):
    """Split on the first match of `pattern` that is not inside parentheses."""
    depth = 0
    for i, ch in enumerate(text):
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
        elif depth == 0:
            m = pattern.match(text, i)
            if m:
                return text[:i], text[m.end():]
    return text, ""


def _fix_bare_aliases(sql: str) -> tuple:
    """`FROM leads l` -> `FROM leads AS l`. Returns (sql, count)."""
    fixed = 0

    def repl(m):
        nonlocal fixed
        kw, table, alias = m.group(1), m.group(2), m.group(3)
        if alias.lower() in _ALIAS_STOP:
            return m.group(0)
        fixed += 1
        return f"{kw} {table} AS {alias}"

    return _BARE_ALIAS.sub(repl, sql), fixed


def port_query(raw_sql: str, limit: int = DEFAULT_LIMIT) -> tuple:
    """Turn one SQL statement into (rest_data, notes).

    `notes` records every transformation applied and every thing that cannot
    be ported mechanically. A non-empty "BLOCKED" note means the query needs a
    human decision before it can run.
    """
    notes = []
    sql = raw_sql.strip()

    # 1 + 6. sanitize() does both: strips `;` and rewrites COUNT(*) ->
    # COUNT(id), scope-aware and qualified to the driving table when joined.
    had_star = bool(re.search(r"COUNT\s*\(\s*\*\s*\)", sql, re.I))
    had_semi = ";" in sql
    sql = sanitize(sql)
    if had_semi:
        notes.append("stripped `;`")
    if had_star:
        notes.append("COUNT(*) -> COUNT(id)")

    # 8-9. things no transform can fix
    if _UNION.search(sql):
        notes.append("BLOCKED: UNION — split into separate calls")
    if _SUBQUERY.search(sql):
        notes.append("BLOCKED: subquery — SELECT is refused in every parameter")
    if _HAVING.search(sql):
        notes.append("BLOCKED: HAVING — unsupported by the endpoint")

    # 7. bare table aliases
    sql, n = _fix_bare_aliases(sql)
    if n:
        notes.append(f"added AS to {n} alias(es)")

    # 2. drop the leading SELECT — forbidden in every parameter
    sql = re.sub(r"^\s*SELECT\s+", "", sql, flags=re.I)

    # 3-5. peel the clauses off the end, in reverse order
    sql = _LIMIT.sub("", sql).strip()
    head, order_part = _split_top(sql, _ORDER_BY)
    head, group_part = _split_top(head, _GROUP_BY)
    head, where_part = _split_top(head, _WHERE)
    columns, from_part = _split_top(head, _FROM)

    sort, order_by = "", ""
    if order_part.strip():
        bits = order_part.strip().rstrip(",").split()
        sort = bits[0].rstrip(",")
        order_by = bits[1].upper() if len(bits) > 1 and \
            bits[1].upper() in ("ASC", "DESC") else "DESC"
        notes.append(f"ORDER BY -> sort={sort} order_by={order_by}")

    where = where_part.strip()
    group = group_part.strip()

    # GROUP BY rides at the END of `query`, and needs something before it.
    query = where
    if group:
        query = f"{query} GROUP BY {group}" if query else f"1=1 GROUP BY {group}"
        notes.append("GROUP BY appended to `query`"
                     + ("" if where else " behind a 1=1 filler"))

    # A join lives in `select` after the columns, since there is no FROM param.
    select = columns.strip().rstrip(",")
    from_clause = from_part.strip()
    table = ""
    if from_clause:
        table = from_clause.split()[0]
        # Keep FROM always, not just for joins. The API infers the table from a
        # qualified column prefix, so a query written with UNQUALIFIED columns
        # ("opportunity_type, COUNT(id)") leaves it nothing to infer from and
        # fails with "Table 'unknown' ... could not be determined from the
        # select clause". Carrying FROM through removes the guesswork.
        select = f"{select} FROM {from_clause}"
        notes.append("kept FROM in `select` (there is no FROM parameter)")

    rest = {"select": select}
    if query:
        rest["query"] = query
    if sort:
        rest["sort"] = sort
        rest["order_by"] = order_by
    rest["limit"] = limit
    rest["offset"] = 0
    return rest, notes, table


def _load_workbooks():
    import openpyxl
    sheets = os.path.join(os.path.dirname(HERE), "Sheets")
    out = []

    wb = openpyxl.load_workbook(
        os.path.join(sheets, "Sales_Team_Questions_SQL_Query_v1.0.xlsx"),
        read_only=True, data_only=True)
    for r in wb["Sales Team Queries"].iter_rows(min_row=3, values_only=True):
        if r and r[0] and r[2] and "select" in str(r[2]).lower():
            out.append((f"S{r[0]}", str(r[2]).strip()))
    wb.close()

    wb = openpyxl.load_workbook(
        os.path.join(sheets, "Sangam_CRM_SQL_Queries_v1.9.xlsx"),
        read_only=True, data_only=True)
    for r in wb["SQL Queries"].iter_rows(min_row=4, values_only=True):
        if not r or not r[0]:
            continue
        sql = r[6] if r[6] and "select" in str(r[6]).lower() else r[2]
        if sql and "select" in str(sql).lower():
            out.append((f"Q{r[0]}", str(sql).strip()))
    wb.close()
    return out


def main() -> None:
    import json
    import schema_index as si
    from sql_verify import verify

    idx = si.load()
    rows = _load_workbooks()
    ported, blocked = {}, []

    print(f"porting {len(rows)} queries\n" + "=" * 72)
    for qid, sql in rows:
        rest, notes, table = port_query(sql)
        stops = [n for n in notes if n.startswith("BLOCKED")]

        # Verify the ported form the same way the pipeline would.
        recon = f"SELECT {rest['select']}"
        if table and " FROM " not in rest["select"].upper():
            recon += f" FROM {table}"
        if rest.get("query"):
            recon += f" WHERE {rest['query']}"
        errs = [f.code for f in verify(recon, idx) if f.level == "ERROR"]

        status = "BLOCKED" if stops else ("CHECK" if errs else "ok")
        print(f"  {qid:<5} {status:<8} {', '.join(errs) if errs else ''}")
        for n in stops:
            print(f"         {n}")
        if stops:
            blocked.append((qid, stops))
        else:
            ported[qid] = {"rest_data": rest, "notes": notes, "verify": errs}

    with open(os.path.join(HERE, "ported_queries.json"), "w") as fh:
        json.dump(ported, fh, indent=1)

    clean = sum(1 for v in ported.values() if not v["verify"])
    print("=" * 72)
    print(f"  ported cleanly : {clean}")
    print(f"  ported, verifier still objects : {len(ported) - clean}")
    print(f"  blocked (need a decision) : {len(blocked)}")
    for qid, why in blocked:
        print(f"     {qid}: {'; '.join(w.split(': ',1)[1] for w in why)}")
    print(f"\n  wrote ported_queries.json ({len(ported)} entries)")


if __name__ == "__main__":
    main()
