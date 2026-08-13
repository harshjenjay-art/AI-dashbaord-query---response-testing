"""Scope-aware COUNT(*) -> COUNT(id) rewrite, plus pre-flight sanitising.

The custom-query API rejects `*`, so every COUNT(*) must become COUNT(id).
A naive replace produces broken SQL: in a UNION branch or a correlated
subquery the correct qualifier is that scope's driving table, not the outer
one. This module resolves each COUNT to its own scope.
"""
from __future__ import annotations

import re

COUNT_STAR = re.compile(r"COUNT\s*\(\s*\*\s*\)", re.I)
FROM_RE = re.compile(
    r"\bFROM\s+([A-Za-z_][A-Za-z0-9_]*)\s*(?:AS\s+)?([A-Za-z_][A-Za-z0-9_]*)?", re.I)
UNION_RE = re.compile(r"\bUNION\s+(?:ALL\s+)?", re.I)
SCOPE_KEYWORDS = {"where", "join", "inner", "left", "right", "cross", "group",
                  "order", "limit", "having", "on", "as", "union", "select"}


def _mask_parens(sql: str) -> str:
    """Blank parenthesised spans so a FROM search only sees the current scope."""
    out, depth = [], 0
    for ch in sql:
        if ch == "(":
            depth += 1
            out.append(" ")
        elif ch == ")":
            depth -= 1
            out.append(" ")
        else:
            out.append(" " if depth > 0 else ch)
    return "".join(out)


def driving_table(sql: str):
    """(table, alias) for this scope's own FROM, ignoring subqueries."""
    m = FROM_RE.search(_mask_parens(sql))
    if not m:
        return None, None
    table, alias = m.group(1), m.group(2)
    if alias and alias.lower() in SCOPE_KEYWORDS:
        alias = None
    return table, alias


def _matching_close(sql: str, open_i: int) -> int:
    depth = 0
    for i in range(open_i, len(sql)):
        if sql[i] == "(":
            depth += 1
        elif sql[i] == ")":
            depth -= 1
            if depth == 0:
                return i
    return len(sql)


def scope_of(sql: str, pos: int) -> str:
    """The SELECT scope enclosing `pos` — innermost subquery, else UNION branch."""
    open_stack = []
    for i, ch in enumerate(sql[:pos]):
        if ch == "(":
            open_stack.append(i)
        elif ch == ")" and open_stack:
            open_stack.pop()
    for open_i in reversed(open_stack):
        body = sql[open_i + 1:_matching_close(sql, open_i)]
        if re.search(r"\bSELECT\b", body, re.I) and re.search(r"\bFROM\b", body, re.I):
            return body
    bounds = [0] + [m.end() for m in UNION_RE.finditer(sql)] + [len(sql)]
    for a, b in zip(bounds, bounds[1:]):
        if a <= pos < b:
            return sql[a:b]
    return sql


def fix_counts(sql: str):
    """Return (rewritten_sql, [replacement_exprs])."""
    parts, exprs, last = [], [], 0
    for m in COUNT_STAR.finditer(sql):
        table, alias = driving_table(scope_of(sql, m.start()))
        scope = scope_of(sql, m.start())
        if alias:
            expr = f"COUNT({alias}.id)"
        elif re.search(r"\bJOIN\b", scope, re.I) and table:
            expr = f"COUNT({table}.id)"
        else:
            expr = "COUNT(id)"
        parts.append(sql[last:m.start()])
        parts.append(expr)
        exprs.append(expr)
        last = m.end()
    parts.append(sql[last:])
    return "".join(parts), exprs


def sanitize(sql: str) -> str:
    """Everything that must happen before a query is handed to custom-query."""
    sql, _ = fix_counts(sql)
    sql = sql.strip().rstrip(";").strip()
    return re.sub(r"\s+\n", "\n", sql)
