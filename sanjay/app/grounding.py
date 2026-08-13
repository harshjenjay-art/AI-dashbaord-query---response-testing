"""Turns the schema index into prompt context the model can't hallucinate past.

The index holds 84 modules and 3,391 fields — far too much for one prompt. So
grounding is two-stage:

  stage 1  a compact catalogue (one line per module) -> the model names the
           modules a question needs
  stage 2  full field detail, enum keys, and pivots for ONLY those modules

Stage 2 is what the SQL is written against, so every field and every WHERE
value the model can see is one that actually exists.
"""
from __future__ import annotations

import schema_index as si

# Fields shown per module in the compact catalogue.
CATALOG_FIELDS = 6
# Enum keys shown per dropdown field before truncating.
MAX_ENUM_KEYS = 24
# Modules with fewer records than this are omitted from the catalogue.
MIN_RECORDS = 1

# Telemetry, audit and scratch tables. They are large enough to dominate a
# size-sorted catalogue while never answering a business question, and every
# token of them is paid for on each routing call.
SKIP_MODULES = {
    "SugamStat", "UserActivity", "ErrorCode", "Tmp", "ApprovalJob",
    "Notification", "Audit", "AuditLog", "Session", "JobQueue",
}
SKIP_PREFIXES = ("Tmp", "Temp", "Log")


def catalog(idx: si.SchemaIndex) -> str:
    """One line per module: name, table, size, and its most-used fields."""
    lines = []
    for mod in sorted(idx.modules.values(), key=lambda m: -m.total_records):
        if mod.total_records < MIN_RECORDS or _is_noise(mod.name):
            continue
        top = sorted(mod.fields.values(), key=lambda f: -f.record_count)
        names = [f.back_name for f in top[:CATALOG_FIELDS] if f.populated]
        lines.append(f"{mod.name} (table: {mod.table}, {mod.total_records:,} records)"
                     f" — {', '.join(names)}")
    return "\n".join(lines)


def _is_noise(name: str) -> bool:
    return name in SKIP_MODULES or name.startswith(SKIP_PREFIXES)


def describe(idx: si.SchemaIndex, module_names: list, period: str = "All Time") -> str:
    """Full, verified detail for the named modules."""
    blocks = []
    for name in module_names:
        mod = idx.modules.get(name)
        if not mod:
            continue
        blocks.append(_describe_module(mod, period))
    rels = _relationships(idx, module_names)
    if rels:
        blocks.append(rels)
    return "\n\n".join(blocks)


def _describe_module(mod: si.Module, period: str) -> str:
    lines = [f"## {mod.name} — table `{mod.table}` ({mod.total_records:,} records)"]

    main, cstm, pivot = [], [], []
    for f in sorted(mod.fields.values(), key=lambda f: -f.record_count):
        if not f.populated:
            continue                     # never offer a field with no data
        entry = f"  {f.back_name}  ({f.count_in(period):,})"
        if f.enum:
            keys = list(f.enum)[:MAX_ENUM_KEYS]
            more = "" if len(f.enum) <= MAX_ENUM_KEYS else ", ..."
            entry += "  values: " + ", ".join(f"'{k}'" for k in keys) + more
        if f.home == si.FieldHome.MAIN:
            main.append(entry)
        elif f.home == si.FieldHome.CSTM:
            cstm.append(entry)
        else:
            pivot.append(_pivot_entry(f, mod))

    if main:
        lines.append(f"Columns on `{mod.table}`:")
        lines += main
    if cstm:
        lines.append(f"Custom fields — on `{mod.cstm_table}`, joined "
                     f"`{mod.cstm_table}.id_c = {mod.table}.id`:")
        lines += cstm
    if pivot:
        lines.append("NOT columns on this table — these are relationships; "
                     "join the pivot named below:")
        lines += pivot
    return "\n".join(lines)


def _pivot_entry(f: si.Field, mod: si.Module) -> str:
    if f.ambiguous_pivot:
        names = ", ".join(c["pivot"] for c in f.pivot_candidates)
        return (f"  {f.back_name} -> AMBIGUOUS: {len(f.pivot_candidates)} parallel "
                f"pivots exist ({names}). Do not guess — ask the user.")
    return (f"  {f.back_name} -> pivot `{f.pivot}`: "
            f"JOIN {f.pivot} ON {f.pivot}.{f.pivot_related_fk} = {mod.table}.id "
            f"AND {f.pivot}.deleted_at IS NULL")


def _relationships(idx: si.SchemaIndex, module_names: list) -> str:
    wanted = set(module_names)
    seen, lines = set(), []
    for r in idx.relationships:
        if r.parent_module in wanted and r.related_module in wanted and r.pivot:
            key = (r.parent_module, r.related_module, r.pivot)
            if key in seen:
                continue
            seen.add(key)
            lines.append(f"  {r.parent_module} <-> {r.related_module}: pivot "
                         f"`{r.pivot}` ({r.parent_fk} / {r.related_fk})")
    if not lines:
        return ""
    return ("## Pivots between these modules\n"
            "Cross-module foreign keys live ONLY on these pivot tables.\n"
            + "\n".join(sorted(lines)))


def resolve_modules(idx: si.SchemaIndex, names: list) -> list:
    """Map loose model output ('leads', 'Lead') onto real module names."""
    by_lower = {m.lower(): m for m in idx.modules}
    by_table = {mod.table: name for name, mod in idx.modules.items()}
    out = []
    for raw in names:
        key = str(raw).strip()
        hit = by_lower.get(key.lower()) or by_table.get(key.lower())
        if hit and hit not in out:
            out.append(hit)
    return out
