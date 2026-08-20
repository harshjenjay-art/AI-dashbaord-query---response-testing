"""SQL verifier — checks a query against the schema index BEFORE it is fired.

Catches, without touching the network, the four classes of bug that cost this
project nine versions:

  ERROR  unknown table / unknown field                 -> "Unknown column" at runtime
  ERROR  field used on the wrong physical table        -> `leads.contact_id` (it's on a pivot)
  ERROR  WHERE value that is not a real backend key    -> silent zero rows, no error
  ERROR  anything the custom-query API blocks          -> 422 before it ever runs

plus warnings for zero-population fields, ambiguous numbered pivots, and pivot
joins missing their soft-delete guard.

Usage:
    from sql_verify import verify
    for f in verify(sql):
        print(f)
"""
from __future__ import annotations

import re
from dataclasses import dataclass

import schema_index as si

# ---------------------------------------------------------------------------
# custom-query API guardrails (handoff §4)
# ---------------------------------------------------------------------------

BLOCKED_CHARS = ["--", "/*", "#", ";"]
BLOCKED_KEYWORDS = [
    "insert", "update", "delete", "drop", "truncate", "alter", "create",
    "union", "into", "load_file", "outfile", "dumpfile", "information_schema",
    "sleep", "pg_sleep", "waitfor", "delay", "dbms_lock", "sysdates",
    "substring", "benchmark", "hex", "grant", "revoke",
]
DOCUMENTED_FUNCTIONS = {
    "count", "sum", "avg", "round", "datediff", "date_format", "coalesce",
    "nullif", "case",
    # Verified live 13 Aug 2026 (F2): `leads.created_at >= NOW() - INTERVAL 30 DAY`
    # returned 200. Absent from doc V4's list, which is not the same as blocked.
    "now", "interval",
}

SQL_KEYWORDS = {
    "select", "from", "where", "group", "by", "order", "having", "limit",
    "offset", "join", "inner", "left", "right", "cross", "outer", "on", "as",
    "and", "or", "not", "in", "is", "null", "like", "between", "case", "when",
    "then", "else", "end", "distinct", "asc", "desc", "union", "all", "exists",
    "interval", "day", "month", "year", "over", "partition",
    # barewords that look like identifiers but are SQL, not columns
    "current_date", "current_time", "current_timestamp", "utc_date",
    "utc_time", "utc_timestamp", "localtime", "localtimestamp", "true",
    "false", "unknown", "week", "quarter", "hour", "minute", "second",
    "microsecond", "default", "binary", "collate",
}

# Words that can follow a table name but are never an alias. Without this the
# alias group swallowed the NEXT keyword — `FROM leads JOIN accounts` matched
# as table=leads alias=JOIN, consuming the JOIN so the second table was never
# registered at all. Every joined query was silently verified as single-table.
_NOT_AN_ALIAS = (r"(?:ON|JOIN|LEFT|RIGHT|INNER|CROSS|OUTER|FULL|NATURAL|USING|"
                 r"WHERE|GROUP|ORDER|LIMIT|OFFSET|HAVING|AND|OR|SET|UNION)")
TABLE_RE = re.compile(
    rf"\b(?:FROM|JOIN)\s+([A-Za-z_][A-Za-z0-9_]*)"
    rf"(?:\s+(?:AS\s+)?(?!{_NOT_AN_ALIAS}\b)([A-Za-z_][A-Za-z0-9_]*))?",
    re.I)
QUALIFIED_RE = re.compile(r"\b([A-Za-z_][A-Za-z0-9_]*)\.([A-Za-z_][A-Za-z0-9_]*)\b")
ALIAS_DEF_RE = re.compile(r"\bAS\s+([A-Za-z_][A-Za-z0-9_]*)", re.I)
IDENT_RE = re.compile(r"\b([A-Za-z_][A-Za-z0-9_]*)\b(?!\s*\()")
EQ_RE = re.compile(
    r"(?:([A-Za-z_][A-Za-z0-9_]*)\.)?([A-Za-z_][A-Za-z0-9_]*)\s*=\s*'([^']*)'")
IN_RE = re.compile(
    r"(?:([A-Za-z_][A-Za-z0-9_]*)\.)?([A-Za-z_][A-Za-z0-9_]*)\s+IN\s*\(([^)]*)\)",
    re.I)
STRING_RE = re.compile(r"'[^']*'")


@dataclass
class Finding:
    level: str      # ERROR | WARN | INFO
    code: str
    message: str
    hint: str = ""

    def __str__(self) -> str:
        s = f"[{self.level}] {self.code}: {self.message}"
        return f"{s}\n         -> {self.hint}" if self.hint else s


def _strip_strings(sql: str) -> str:
    """Blank string literals so they can't be mistaken for identifiers."""
    return STRING_RE.sub(lambda m: "'" + " " * (len(m.group(0)) - 2) + "'", sql)


def _table_map(sql: str, idx: si.SchemaIndex):
    """Return (alias_or_table -> table) and the ordered list of table refs."""
    refs, mapping = [], {}
    for m in TABLE_RE.finditer(sql):
        table, alias = m.group(1), m.group(2)
        if alias and alias.lower() in SQL_KEYWORDS:
            alias = None
        refs.append((table, alias))
        mapping[(alias or table).lower()] = table.lower()
        mapping.setdefault(table.lower(), table.lower())

    # The API auto-joins each base table's `_cstm` companion, so a reference to
    # it is legitimate even with no explicit JOIN. Register it so its fields
    # get checked rather than being mistaken for an unknown column.
    for table, _alias in list(refs):
        cstm = f"{table.lower()}_cstm"
        if cstm not in mapping and idx.is_cstm(cstm):
            mapping[cstm] = cstm
    return mapping, refs


def _check_field(table: str, name: str, idx: si.SchemaIndex,
                 shown_as: str, out: list, seen: set):
    """Verify one field reference against the physical schema."""
    key = (table, name)
    if key in seen or name.lower() in si.SYSTEM_COLUMNS:
        return
    seen.add(key)

    kind = idx.table_kind(table)
    if kind in ("pivot", None):
        return  # pivot FK columns aren't in the field export; nothing to check

    # An audit table has a fixed seven-column shape of its own — its parent
    # module's fields are VALUES in `field_name`, not columns. Checking it
    # against the module would reject every valid audit query, and letting it
    # through unchecked would pass `leads_audit.before_value_string`, which
    # the endpoint answers with a 500.
    if kind == "audit":
        if name.lower() not in si.AUDIT_COLUMNS:
            out.append(Finding(
                "ERROR", "unknown-field",
                f"`{shown_as}` does not exist on {table}.",
                f"audit tables have exactly these columns: "
                f"{', '.join(si.AUDIT_COLUMNS)}. A module field name belongs "
                f"in `field_name`, e.g. {table}.field_name = '{name}'."))
        return

    mod = idx.module_for_table(table)
    if not mod:
        return
    f = mod.fields.get(name)

    if f is None:
        near = [k for k in mod.fields if name.split("_")[0] in k][:4]
        out.append(Finding(
            "ERROR", "unknown-field",
            f"`{shown_as}` does not exist on {mod.name} ({mod.table}).",
            f"closest fields: {', '.join(near)}" if near else
            "verify the back_field_name in the metadata export."))
        return

    # right field, wrong physical table
    if f.home == si.FieldHome.CSTM and kind != "cstm":
        out.append(Finding(
            "ERROR", "field-on-cstm",
            f"`{shown_as}` is a custom field — it is NOT a column on {mod.table}.",
            f"join {mod.cstm_table} ON {mod.cstm_table}.id_c = {mod.table}.id "
            f"(the API auto-joins this only for the base table)."))
    elif f.home == si.FieldHome.PIVOT and kind == "module":
        if f.ambiguous_pivot:
            names = ", ".join(c["pivot"] for c in f.pivot_candidates)
            out.append(Finding(
                "ERROR", "field-on-pivot-ambiguous",
                f"`{shown_as}` is not a column on {mod.table} — the FK lives on a "
                f"pivot, and {len(f.pivot_candidates)} parallel pivots exist.",
                f"candidates: {names}. These are separate relationships, not "
                f"duplicates — confirm which one live before using it."))
        else:
            out.append(Finding(
                "ERROR", "field-on-pivot",
                f"`{shown_as}` is not a column on {mod.table} — the FK lives on "
                f"the pivot `{f.pivot}`.",
                f"join {f.pivot} ON {f.pivot}.{f.pivot_related_fk} = {mod.table}.id "
                f"AND {f.pivot}.deleted_at IS NULL"))
    elif not f.populated:
        out.append(Finding(
            "WARN", "field-empty",
            f"`{shown_as}` exists but has 0 records in any window — it will "
            f"return empty/NULL for every row.",
            "this fails silently; confirm the data lives on another module."))


def _check_unqualified_multi(name: str, tables: set, idx: si.SchemaIndex,
                             out: list, seen: set):
    """An unqualified column in a joined query.

    With one table an unqualified name is unambiguous. Across a join it is
    not, and MySQL rejects it — so this used to be skipped entirely, meaning
    every unqualified column in all 31 join queries went unchecked. Resolve it
    against each table and say which of the three cases it is.
    """
    key = ("<multi>", name)
    if key in seen or name.lower() in si.SYSTEM_COLUMNS:
        return
    seen.add(key)

    owners = [t for t in sorted(tables)
              if idx.table_kind(t) == "module" and idx.get_field(t, name)]

    if len(owners) == 1:
        _check_field(owners[0], name, idx, name, out, set())
    elif len(owners) > 1:
        out.append(Finding(
            "ERROR", "ambiguous-column",
            f"`{name}` is unqualified but exists on {', '.join(owners)}.",
            f"qualify it — MySQL rejects an ambiguous column outright."))
    elif not any(idx.table_kind(t) == "pivot" for t in tables):
        # No pivot in the query to hide an unexported FK column, so a name
        # nothing owns is a genuine typo rather than a join key.
        out.append(Finding(
            "ERROR", "unknown-field",
            f"`{name}` is unqualified and exists on none of "
            f"{', '.join(sorted(tables))}.",
            "check the spelling, or qualify it with the right table."))


def _check_enums(sql: str, tmap: dict, idx: si.SchemaIndex, out: list,
                 base: str = ""):
    """Validate literal comparisons against real backend keys."""
    pairs = []
    for m in EQ_RE.finditer(sql):
        pairs.append((m.group(1), m.group(2), [m.group(3)]))
    for m in IN_RE.finditer(sql):
        vals = [v.strip().strip("'") for v in m.group(3).split(",")
                if v.strip().startswith("'")]
        if vals:
            pairs.append((m.group(1), m.group(2), vals))

    for qual, name, values in pairs:
        table = tmap.get((qual or "").lower()) if qual else base
        if not table:
            continue
        f = idx.get_field(table, name)
        if not f or not f.enum:
            continue
        for v in values:
            if v in f.enum:
                continue
            lower = {k.lower(): k for k in f.enum}
            shown = f"{qual + '.' if qual else ''}{name}"
            if v.lower() in lower:
                out.append(Finding(
                    "ERROR", "enum-case",
                    f"`{shown} = '{v}'` — wrong case. The backend key is "
                    f"'{lower[v.lower()]}'.",
                    "returns zero rows silently; it does not error."))
            else:
                near = [k for k in f.enum
                        if v.lower()[:4] in k.lower() or k.lower()[:4] in v.lower()]
                out.append(Finding(
                    "ERROR", "enum-unknown",
                    f"`{shown} = '{v}'` is not a backend key for {name}.",
                    (f"did you mean: {', '.join(near[:4])}?" if near else
                     f"valid keys: {', '.join(list(f.enum)[:8])}")))


def _check_api_guardrails(sql: str, out: list):
    for ch in BLOCKED_CHARS:
        if ch in sql:
            out.append(Finding(
                "ERROR", "blocked-char",
                f"contains blocked character `{ch}` — the API rejects it (422).",
                "strip the statement terminator / comment before firing."
                if ch == ";" else "rewrite without it."))
    for kw in BLOCKED_KEYWORDS:
        if re.search(r"\b" + kw + r"\b", sql, re.I):
            out.append(Finding(
                "ERROR", "blocked-keyword",
                f"contains blocked keyword `{kw}` — the API rejects it (422).",
                "split into separate calls and merge client-side."
                if kw == "union" else "rewrite without it."))
    # The API scans the select for the `*` character, so multiplication 422s
    # with the same "cannot contain wildcard" message as a real wildcard.
    if re.search(r"SELECT\s+\*|COUNT\s*\(\s*\*\s*\)", sql, re.I):
        out.append(Finding(
            "ERROR", "star-not-allowed",
            "uses `*` as a wildcard — the API rejects it.",
            "use COUNT(id), qualified to the driving table when joined."))
    elif "*" in sql:
        out.append(Finding(
            "ERROR", "star-not-allowed",
            "multiplies with `*` — the API's wildcard guard is a plain "
            "character scan, so it rejects arithmetic `*` too (422).",
            "divide by the reciprocal instead: `x * 100` -> `x / 0.01`. "
            "Two columns multiplied cannot be rewritten — drop the term."))

    used = {m.group(1).lower() for m in re.finditer(r"\b([A-Za-z_]\w*)\s*\(", sql)}
    exotic = sorted(used - DOCUMENTED_FUNCTIONS - SQL_KEYWORDS - {"if", "min", "max"})
    if exotic:
        out.append(Finding(
            "WARN", "undocumented-function",
            f"uses function(s) outside the documented supported list: "
            f"{', '.join(exotic).upper()}.",
            "the list may not be exhaustive — confirm with one live call."))


# FROM/JOIN <table> <alias> with no AS between them. Laravel 11 parses this
# and then fails at runtime, so it is a silent-wrong-SQL class, not a style nit.
BARE_ALIAS_RE = re.compile(
    r"\b(?:FROM|JOIN)\s+([A-Za-z_]\w*)\s+(?!AS\b)([A-Za-z_]\w*)\b", re.I)


def _check_bare_aliases(sql: str, out: list):
    """Table aliases must be introduced with AS."""
    for m in BARE_ALIAS_RE.finditer(sql):
        table, alias = m.group(1), m.group(2)
        if alias.lower() in SQL_KEYWORDS:
            continue                       # `FROM leads WHERE`, `JOIN x ON`
        out.append(Finding(
            "ERROR", "bare-alias",
            f"`{table} {alias}` aliases without AS — this parses but fails at "
            f"runtime in Laravel 11.",
            f"write `{table} AS {alias}`."))


def _check_pivot_guards(sql: str, refs: list, idx: si.SchemaIndex, out: list):
    for table, alias in refs:
        if not idx.is_pivot(table):
            continue
        ref = alias or table
        if not re.search(rf"\b{re.escape(ref)}\.deleted_at\s+IS\s+NULL", sql, re.I):
            out.append(Finding(
                "WARN", "pivot-no-soft-delete",
                f"pivot `{table}` is joined without a soft-delete guard.",
                f"add AND {ref}.deleted_at IS NULL — the API's auto-filter only "
                f"covers the base table."))


def verify(sql: str, idx: si.SchemaIndex | None = None) -> list:
    """Return all findings for one query. Empty list = nothing detectable."""
    idx = idx or si.load()
    out: list[Finding] = []
    clean = _strip_strings(sql)
    tmap, refs = _table_map(clean, idx)

    for table, _alias in refs:
        if not idx.table_exists(table):
            out.append(Finding(
                "ERROR", "unknown-table",
                f"table `{table}` does not exist in the schema export.",
                "check the Tables sheet for the correct table name."))

    aliases = {a.lower() for _t, a in refs if a}
    aliases |= {m.group(1).lower() for m in ALIAS_DEF_RE.finditer(clean)}

    seen: set = set()
    unknown_quals: set = set()
    for m in QUALIFIED_RE.finditer(clean):
        qual, name = m.group(1), m.group(2)
        table = tmap.get(qual.lower())
        if table:
            _check_field(table, name, idx, f"{qual}.{name}", out, seen)
        elif qual.lower() not in aliases and qual.lower() not in unknown_quals:
            # A qualifier we cannot resolve. Previously skipped in silence,
            # which let `accounts.name` pass verification inside a query whose
            # FROM is `opportunities` — and the API then rejects it with
            # "Unknown column 'accounts.name' in 'field list'". Verified
            # passing something the endpoint refuses is the worst failure this
            # file can have, so it is an error either way.
            unknown_quals.add(qual.lower())
            if idx.table_exists(qual):
                out.append(Finding(
                    "ERROR", "unknown-table",
                    f"`{qual}.{name}` refers to table `{qual}`, which is not in "
                    f"this query's FROM/JOIN — the API does not resolve "
                    f"relationships for you.",
                    f"join `{qual}` explicitly, or drop the column."))
            else:
                out.append(Finding(
                    "ERROR", "unknown-table",
                    f"`{qual}.{name}` is qualified by `{qual}`, which is "
                    f"neither a table in the schema nor an alias in this query.",
                    "check the table name or define the alias."))

    # Unqualified columns belong to the base table. Only explicit FROM/JOIN
    # refs count here — the auto-joined `_cstm` must not make a single-table
    # query look ambiguous, or every unqualified check silently stops running.
    explicit = {t.lower() for t, _alias in refs}
    base_table = next(iter(explicit)) if len(explicit) == 1 else ""
    if base_table or len(explicit) > 1:
        for m in IDENT_RE.finditer(clean):
            tok = m.group(1)
            low = tok.lower()
            after = clean[m.end():m.end() + 1]
            if (low in SQL_KEYWORDS or low in aliases or low in tmap
                    or clean[max(0, m.start() - 1)] == "."
                    or after == "."):     # it's a qualifier, not a column
                continue
            if base_table:
                _check_field(base_table, tok, idx, tok, out, seen)
            else:
                _check_unqualified_multi(tok, explicit, idx, out, seen)

    # enum checks need the real literals, so they run on the original text
    _check_enums(sql, tmap, idx, out, base_table)
    _check_pivot_guards(clean, refs, idx, out)
    _check_bare_aliases(clean, out)
    _check_api_guardrails(clean, out)

    order = {"ERROR": 0, "WARN": 1, "INFO": 2}
    return sorted(out, key=lambda f: order[f.level])


if __name__ == "__main__":
    import sys

    sql = sys.stdin.read() if not sys.stdin.isatty() else " ".join(sys.argv[1:])
    findings = verify(sql)
    if not findings:
        print("clean — nothing detectable before firing.")
    for f in findings:
        print(f)
