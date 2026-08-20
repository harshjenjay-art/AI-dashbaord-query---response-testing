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
CATALOG_FIELDS = 7

# Bookkeeping columns. Nearly every row has them, so a size-sorted catalogue
# fills up with these and tells the router nothing about what a module is FOR
# — the reason "product wise sales" once routed to ProductMaster instead of
# Opportunity, whose `amount` and `product_sub_category` were never shown.
CATALOG_BOILERPLATE = {
    "id", "created_at", "created_by", "updated_at", "updated_by",
    "modified_user_id", "modified_by", "assigned_user_id", "deleted_at",
    "team_id", "team_set_id", "date_entered", "date_modified",
    "untouched_since", "untouched_since_days", "how_old", "how_old_days",
    "converted", "card_scanned", "is_today_birthday", "is_today_anniversary",
    "is_today_special_event", "recurring_wise_status",
}

# What a business question actually asks for: a number to measure, and a
# dimension to slice it by. Fields whose names carry these win a catalogue slot.
MEASURE_HINTS = ("amount", "total", "value", "price", "revenue", "cost",
                 "qty", "quantity", "count", "margin", "discount", "commission")
DIMENSION_HINTS = ("status", "stage", "source", "type", "category", "group",
                   "product", "reason", "priority", "rating", "industry",
                   "region", "territory", "department", "hierarchy")


def _tier(field) -> int:
    """0 = a number to measure, 1 = a dimension to slice by, 2 = other,
    3 = bookkeeping."""
    name = field.back_name.lower()
    if name in CATALOG_BOILERPLATE:
        return 3
    if any(h in name for h in MEASURE_HINTS):
        return 0
    if field.enum or any(h in name for h in DIMENSION_HINTS):
        return 1
    return 2


def _catalog_names(mod) -> list:
    """The fields that say what this module is for.

    A business question needs both a number and something to slice it by, so
    the line reserves slots for each rather than letting whichever tier is
    larger take every slot — Opportunity has enough `_c` amount fields to fill
    the line with measures alone and push `product_sub_category` off it.
    """
    buckets = {0: [], 1: [], 2: [], 3: []}
    for f in mod.fields.values():
        if f.populated:
            buckets[_tier(f)].append(f)
    for group in buckets.values():
        group.sort(key=lambda f: -f.record_count)

    quota = {0: 3, 1: 3}
    chosen = [f for tier, n in quota.items() for f in buckets[tier][:n]]
    for tier in (0, 1, 2, 3):                 # fill any spare slots
        for f in buckets[tier]:
            if len(chosen) >= CATALOG_FIELDS:
                break
            if f not in chosen:
                chosen.append(f)
    chosen.sort(key=lambda f: (_tier(f), -f.record_count))
    return [f.back_name for f in chosen[:CATALOG_FIELDS]]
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
        names = _catalog_names(mod)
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
    audit = _audit(idx, module_names)
    if audit:
        blocks.append(audit)
    return "\n\n".join(blocks)


def _audit(idx: si.SchemaIndex, module_names: list) -> str:
    """History: what a field USED to be, and when it changed.

    Without this block the module description reads as "one current status per
    lead", and every "recycled then converted", "how long in stage", "how many
    times pushed" question gets refused as underivable. The history is there —
    it just lives in a table the metadata export does not list.
    """
    lines = []
    for name in module_names:
        mod = idx.modules.get(name)
        if not mod:
            continue
        table = idx.audit_table_for(mod.table)
        if table:
            lines.append(f"  {mod.name}: `{table}` "
                         f"(parent_id = {mod.table}.id)")
    if not lines:
        return ""
    return (
        "## Change history — the `_audit` tables\n"
        "Each row is ONE field change on ONE record. Available here:\n"
        + "\n".join(sorted(lines)) + "\n"
        "Columns (exactly these seven, on every audit table):\n"
        "  parent_id    the record that changed\n"
        "  field_name   WHICH field changed — the module's field names are\n"
        "               VALUES here, not columns: leads_audit.field_name = 'status'\n"
        "  old_value    what it was. NULL on the record's first write\n"
        "  new_value    what it became\n"
        "  updated_at   when\n"
        "  updated_by   which user id made the change\n"
        "  id           the audit row's own uuid — it links to nothing\n"
        "How to use them:\n"
        "- A question about a PAST state, a SEQUENCE of states, or HOW MANY\n"
        "  TIMES something changed is answered here, not from the current row.\n"
        "  Do not say the history is unavailable while an audit table is listed.\n"
        "- 'X then later Y' is a self-join on parent_id ordered by updated_at:\n"
        "    COUNT(DISTINCT a.parent_id) AS n\n"
        "    FROM leads_audit AS a JOIN leads_audit AS b ON b.parent_id = a.parent_id\n"
        "    WHERE a.field_name='status' AND a.new_value='Recycled'\n"
        "      AND b.field_name='status' AND b.new_value='Converted'\n"
        "      AND b.updated_at > a.updated_at\n"
        "- Filter on new_value. old_value is NULL for a record's first write,\n"
        "  so an old_value filter silently drops those rows.\n"
        "- Values in old_value/new_value are the same backend keys as the\n"
        "  module field ('Converted', '00'), never display labels.\n"
        "- An audit table gets NO automatic deleted_at filter and NO _cstm\n"
        "  auto-join, and has no deleted_at column of its own. Join the module\n"
        "  itself when the record must still exist.\n"
        "- meta.total_records counts join rows on a self-join — read the\n"
        "  COUNT(DISTINCT ...) aggregate, not the meta."
    )


# The CRM's own front-end label is where a retired field admits it. An admin
# renames a field "Products(not used)" or "Linkedin Url (Dont use)" precisely
# so nobody picks it off a list — and the model was picking it anyway, because
# the backend name (`products_c`) still reads like the obvious choice. Matched
# on the label, never the backend name: `how_old_days` is a live field whose
# name merely contains "old".
RETIRED_MARKERS = ("not used", "not use", "dont use", "don't use", "do not use",
                   "not in use", "unused", "deprecated", "obsolete")


def _retired(field) -> bool:
    label = (field.front_name or "").lower()
    return any(marker in label for marker in RETIRED_MARKERS)


def _describe_module(mod: si.Module, period: str) -> str:
    lines = [f"## {mod.name} — table `{mod.table}` ({mod.total_records:,} records)"]

    main, cstm, pivot = [], [], []
    for f in sorted(mod.fields.values(), key=lambda f: -f.record_count):
        if not f.populated:
            continue                     # never offer a field with no data
        # Immediately after the name, not at the end of the line: a field with
        # 68 dropdown values pushes anything trailing far off to the right,
        # where it is exactly as easy to miss as no warning at all.
        retired = (f"  << RETIRED: the CRM itself labels this "
                   f"\"{f.front_name}\" — do not use it unless the user names "
                   f"it themselves >>") if _retired(f) else ""
        entry = f"  {f.back_name}{retired}  ({f.count_in(period):,})"
        # Two fields can both look populated while only one is still in use.
        # Showing the recent window lets the model prefer the live one when a
        # question could be answered by either — a dead field returns rows
        # that stop at some date, which reads as a real answer.
        recent = f.count_in("6m")
        if recent or f.count_in("24m"):
            entry += f" [6m: {recent:,}]"
            if not recent:
                entry += " STALE — nothing in 6 months"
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


def _probe_counts(module: str, field: str) -> dict:
    """Measured link counts per candidate pivot, from `pivot_probe.py`."""
    try:
        import pivot_probe
        return pivot_probe.resolved(module, field).get("checked", {}) or {}
    except Exception:                                  # noqa: BLE001
        return {}


def _pivot_entry(f: si.Field, mod: si.Module) -> str:
    if f.ambiguous_pivot:
        # If the pivots have been probed, give the model the measured link
        # counts. "Ask the user" is right, but a question with no numbers in
        # it is unanswerable — nobody knows which of four identically-named
        # pivots they want. With counts the fork becomes a real choice.
        probed = _probe_counts(mod.name, f.back_name)
        if probed:
            ranked = sorted(probed.items(), key=lambda kv: -kv[1])
            shown = ", ".join(f"{p} ({n:,} links)" for p, n in ranked if n > 0)
            fks = {c["pivot"]: c for c in f.pivot_candidates}
            best = ranked[0][0]
            c = fks.get(best, {})
            return (f"  {f.back_name} -> {len([n for _p, n in ranked if n > 0])} "
                    f"parallel pivots CARRY DATA: {shown}. These are different "
                    f"relationships and give DIFFERENT answers — offer the "
                    f"populated ones as a rung-B fork with their link counts, "
                    f"and do not pick one silently. Join form for {best}: "
                    f"JOIN {best} ON {best}.{c.get('related_fk')} = {mod.table}.id "
                    f"AND {best}.deleted_at IS NULL")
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
