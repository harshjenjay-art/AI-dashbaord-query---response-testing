"""Scope-aware COUNT(*) -> COUNT(id) rewrite, plus pre-flight sanitising.

The custom-query API rejects `*`, so every COUNT(*) must become COUNT(id).
A naive replace produces broken SQL: in a UNION branch or a correlated
subquery the correct qualifier is that scope's driving table, not the outer
one. This module resolves each COUNT to its own scope.
"""
from __future__ import annotations

import re
from decimal import Decimal, InvalidOperation, localcontext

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


# ---- multiplication ------------------------------------------------------
#
# The API's wildcard guard is a plain `*` character scan of the select, so an
# arithmetic `x * 100` is rejected with the same "cannot contain wildcard (*)"
# 422 as `SELECT *`. Multiplying by a literal is the same as dividing by its
# reciprocal, which the guard never sees.
#
# Probed live 13 Aug 2026: `COUNT(DISTINCT leads.id) * 100` -> 422;
# `COUNT(DISTINCT leads.id) / 0.01` -> rows.

NUM = r"\d+(?:\.\d+)?"
RIGHT_LITERAL = re.compile(r"\s*(" + NUM + r")(?![\w.(])")
LEFT_LITERAL = re.compile(r"(?<![\w.])(" + NUM + r")\s*$")


def _reciprocal(literal: str):
    """`1/literal` as an exact decimal string, or None if it does not divide."""
    try:
        d = Decimal(literal)
    except InvalidOperation:
        return None
    if d == 0:
        return None
    with localcontext() as ctx:
        ctx.prec = 28
        r = Decimal(1) / d
    with localcontext() as ctx:        # verify wider than the division, or a
        ctx.prec = 60                  # rounded 1/0.18 would look exact
        if r * d != 1:                 # 1/3, 1/0.18: no exact rewrite exists
            return None
    return format(r.normalize(), "f")


def _term_after(sql: str, i: int):
    """(start, end) of the term at/after `i` — name, number, call, or group."""
    n = len(sql)
    while i < n and sql[i].isspace():
        i += 1
    if i >= n:
        return None
    start = i
    if sql[i] == "(":
        return start, _matching_close(sql, i) + 1
    while i < n and (sql[i].isalnum() or sql[i] in "_."):
        i += 1
    if i == start:
        return None
    if i < n and sql[i] == "(":        # function call
        i = _matching_close(sql, i) + 1
    return start, i


def fix_multiplication(sql: str) -> str:
    """`x * 100` -> `x / 0.01`. Leaves what it cannot rewrite for the verifier."""
    out, i = [], 0
    while True:
        star = sql.find("*", i)
        if star < 0:
            out.append(sql[i:])
            return "".join(out)

        right = RIGHT_LITERAL.match(sql, star + 1)
        left = LEFT_LITERAL.search(sql, i, star)
        recip_r = _reciprocal(right.group(1)) if right else None
        # `100 * x` -> `x / 0.01` moves the literal, which only preserves
        # precedence if the literal starts its term: in `X / 100 * A` it does
        # not, and swapping would compute X / A / 0.01.
        if left and sql[i:left.start()].rstrip()[-1:] in {"*", "/", "%"}:
            left = None
        recip_l = _reciprocal(left.group(1)) if left else None
        term = _term_after(sql, star + 1) if recip_l else None

        if recip_r:                                     # x * 100
            out.append(sql[i:star])
            out.append(f"/ {recip_r}")
            i = right.end()
        elif recip_l and term:                          # 100 * x  ->  x / 0.01
            out.append(sql[i:left.start()])
            out.append(f"{sql[term[0]:term[1]]} / {recip_l}")
            i = term[1]
        else:                                           # column * column, etc.
            out.append(sql[i:star + 1])
            i = star + 1


def sanitize(sql: str) -> str:
    """Everything that must happen before a query is handed to custom-query."""
    sql, _ = fix_counts(sql)
    sql = fix_multiplication(sql)
    sql = sql.strip().rstrip(";").strip()
    return re.sub(r"\s+\n", "\n", sql)
