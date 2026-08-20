"""Schema index — the single source of truth for what exists in Sangam CRM.

Builds an in-memory index from the two reference exports (read-only):

  * period_responses_20260807.json   -> modules, fields, record counts, enum keys
  * Relationships_20260808.xlsx      -> tables, pivots, relate-field targets

The point of this module is to answer four questions mechanically, so no query
is ever written against a guessed field:

  1. does this table exist?
  2. does this field exist on it, and is it populated (in which window)?
  3. where does the field PHYSICALLY live -- main table, _cstm, or a pivot?
  4. is this WHERE value a real backend key?

Question 3 is the one the CRM metadata actively gets wrong: it lists
`contact_id` on Lead with 46,918 records, but there is no such column on
`leads` -- the FK lives on the `contact_lead` pivot. See FieldHome.

Two notes about the export, both verified against the data:

  * `dom_wise_count` DOES window by period, despite the export's own `note`
    claiming it is always all-time. Enum counts are therefore stored per
    period, and callers must say which window they mean.
  * Some relate fields resolve to several numbered pivots
    (`account_opportunity`, `_2`, `_4`). Those are parallel relationships, not
    duplicates. The index never picks one -- it exposes all candidates and
    lets the caller flag the ambiguity.

Build the cache once:
    python3 schema_index.py --build
"""
from __future__ import annotations

import json
import os
from dataclasses import dataclass, field as dc_field, asdict
from typing import Optional

HERE = os.path.dirname(os.path.abspath(__file__))
REF = os.path.dirname(HERE)  # reference exports live one level up

JSON_EXPORT = os.path.join(REF, "period_responses_20260807.json")
# The workbooks were moved into Sheets/ after this cache was first built, so a
# rebuild broke while the cached index kept working — the failure only surfaces
# when someone actually runs --build. Both locations are accepted so neither
# layout breaks it again.
RELATIONSHIPS_XLSX = next(
    (p for p in (os.path.join(REF, "Sheets", "Relationships_20260808.xlsx"),
                 os.path.join(REF, "Relationships_20260808.xlsx"))
     if os.path.exists(p)),
    os.path.join(REF, "Sheets", "Relationships_20260808.xlsx"))
CACHE = os.path.join(HERE, "schema_index.json")

PERIODS = ["30d", "6m", "12m", "24m", "All Time"]
# Widest window: a field with 0 here has genuinely never been populated.
BASE_PERIOD = "All Time"

# Relate fields that ARE real columns on the module table (Type A in the
# architecture notes). Every other relate field resolves to a pivot.
DIRECT_RELATE_FIELDS = {
    "assigned_user_id",
    "created_by",
    "updated_by",
    "modified_user_id",
    "modified_by",
}
# (module, field) pairs confirmed as plain relate despite not being audit fields.
DIRECT_RELATE_EXCEPTIONS = {
    # ("Lead", "account_id") was here and was WRONG. MySQL: "Unknown column
    # 'leads.account_id' in 'on clause'" — there is no such column. The live
    # API shows FOUR parallel Account->Lead pivots (account_lead, _1, _2, _3),
    # so forcing it to `main` also hid that ambiguity: pivot_candidates came
    # back 0 and the verifier had nothing to warn about. Removed 13 Aug 2026.
    # Verified against the metadata 13 Aug 2026: event_members points at
    # event_management through a plain relate column, with no pivot in
    # between. Without this the classifier reads the `_id` suffix and the
    # parallel pivots and guesses "pivot", which made the verifier reject
    # Sales query S2 for a join that is actually correct.
    ("EventMember", "event_management_id"),
}

# Columns present on every table but not always enumerated in the metadata
# export. Never flag these as unknown.
SYSTEM_COLUMNS = {
    "id", "deleted_at", "created_at", "updated_at", "date_entered",
    "date_modified", "id_c",
}

# Every audited module has a `<table>_audit` companion holding one row per
# field change. It is NOT a module, so the metadata export never mentions it —
# which is why the planner used to answer history questions with "the schema
# stores only the current status". These seven columns were read off the live
# database (18 Aug 2026); the SuiteCRM names (before_value_string,
# date_created, created_by, data_type) do NOT exist here.
AUDIT_COLUMNS = (
    "id",           # the audit row's own uuid -- links to nothing
    "parent_id",    # the record that changed: leads_audit.parent_id = leads.id
    "field_name",   # which field, e.g. 'status', 'sales_stage'
    "old_value",    # NULL on a record's first write
    "new_value",
    "updated_at",
    "updated_by",   # user id -- resolve to a name, never show the id
)
AUDIT_SUFFIX = "_audit"


class FieldHome:
    """Where a field physically lives in MySQL."""

    MAIN = "main"      # column on the module table
    CSTM = "cstm"      # column on <table>_cstm, joined id_c = id
    PIVOT = "pivot"    # NOT a column anywhere on the module table


@dataclass
class Field:
    back_name: str
    front_name: str
    record_count: int                                   # All Time
    counts: dict = dc_field(default_factory=dict)       # period -> count
    home: str = FieldHome.MAIN
    physical_table: str = ""
    # populated for home == PIVOT
    pivot: Optional[str] = None            # set only when unambiguous
    pivot_parent_fk: Optional[str] = None
    pivot_related_fk: Optional[str] = None
    pivot_candidates: list = dc_field(default_factory=list)
    target_module: Optional[str] = None
    # populated for dropdown fields
    dom_name: Optional[str] = None
    enum: Optional[dict] = None            # backend_key -> All Time count
    enum_counts: Optional[dict] = None     # period -> {backend_key: count}

    @property
    def populated(self) -> bool:
        return self.record_count > 0

    @property
    def ambiguous_pivot(self) -> bool:
        return self.home == FieldHome.PIVOT and len(self.pivot_candidates) > 1

    def count_in(self, period: str = BASE_PERIOD) -> int:
        return self.counts.get(period, 0)

    def enum_in(self, period: str = BASE_PERIOD) -> dict:
        if not self.enum_counts:
            return {}
        return self.enum_counts.get(period, {})


@dataclass
class Module:
    name: str
    table: str
    total_records: int
    fields: dict = dc_field(default_factory=dict)  # back_field_name -> Field

    @property
    def cstm_table(self) -> str:
        return f"{self.table}_cstm"

    @property
    def has_cstm(self) -> bool:
        return any(f.home == FieldHome.CSTM for f in self.fields.values())


@dataclass
class Relationship:
    parent_module: str
    parent_table: str
    related_module: str
    related_table: str
    pivot: str                # relation_config -- the authoritative pivot name
    relationship_table: str
    parent_fk: str
    related_fk: str
    rel_type: str
    is_custom: bool


class SchemaIndex:
    def __init__(self, modules: dict, relationships: list, tables: dict,
                 audit_tables=None, dom_labels=None):
        self.modules: dict[str, Module] = modules
        self.relationships: list[Relationship] = relationships
        self.tables: dict[str, str] = tables  # table_name -> module_name
        self._pivots = {r.pivot for r in relationships if r.pivot}
        self._cstm = {m.cstm_table for m in modules.values() if m.has_cstm}
        # Measured, not derived: only some modules are audited, and asking for
        # a `<table>_audit` that does not exist is a 500 rather than an empty
        # result. Populated by `audit_probe.py`.
        self._audit = {t.lower() for t in (audit_tables or ())}
        # dropdown name -> {backend key: the label the CRM shows}. The query
        # must filter on the key ('00'), but a result table showing '00' to a
        # sales head is unreadable — this is how it becomes "Decision Maker".
        self.dom_labels: dict = dom_labels or {}

    # ---- question 1: does this table exist? --------------------------------

    def table_exists(self, table: str) -> bool:
        return self.table_kind(table) is not None

    def table_kind(self, table: str) -> Optional[str]:
        t = table.lower()
        if t in self.tables:
            return "module"
        if t in self._pivots:
            return "pivot"
        if t in self._cstm:
            return "cstm"
        if t in self._audit:
            return "audit"
        return None

    def module_for_table(self, table: str) -> Optional[Module]:
        t = table.lower()
        if t in self.tables:
            return self.modules.get(self.tables[t])
        if t.endswith("_cstm"):
            base = t[: -len("_cstm")]
            if base in self.tables:
                return self.modules.get(self.tables[base])
        if t in self._audit:
            base = t[: -len(AUDIT_SUFFIX)]
            if base in self.tables:
                return self.modules.get(self.tables[base])
        return None

    # ---- questions 2 & 3: does the field exist, and where does it live? ----

    def get_field(self, table: str, field_name: str) -> Optional[Field]:
        # An audit table's columns are its own seven, not its module's — the
        # module's field names live in `field_name` as values. Resolving
        # `leads_audit.status` to the Lead's `status` field would let callers
        # reason about a column that is not there.
        if self.is_audit(table):
            return None
        mod = self.module_for_table(table)
        if not mod:
            return None
        return mod.fields.get(field_name)

    # ---- question 4: is this a real backend key? ---------------------------

    def enum_keys(self, table: str, field_name: str,
                  period: str = BASE_PERIOD) -> Optional[dict]:
        f = self.get_field(table, field_name)
        if not f or not f.enum:
            return None
        return f.enum_in(period) or f.enum

    def enum_label(self, table: str, field_name: str, key) -> str:
        """The display label for one dropdown value, or "" if there is none."""
        f = self.get_field(table, field_name)
        if not f or not f.dom_name:
            return ""
        return (self.dom_labels.get(f.dom_name) or {}).get(str(key), "")

    def enum_field(self, table: str, field_name: str) -> bool:
        f = self.get_field(table, field_name)
        return bool(f and f.dom_name and f.dom_name in self.dom_labels)

    # ---- pivot lookup ------------------------------------------------------

    def pivot_between(self, parent_module: str, related_module: str) -> list:
        return [r for r in self.relationships
                if r.parent_module == parent_module
                and r.related_module == related_module
                and r.pivot]

    def is_pivot(self, table: str) -> bool:
        return table.lower() in self._pivots

    def is_cstm(self, table: str) -> bool:
        return table.lower() in self._cstm

    # ---- audit tables ------------------------------------------------------

    def is_audit(self, table: str) -> bool:
        return table.lower() in self._audit

    def audit_tables(self) -> set:
        return set(self._audit)

    def audit_table_for(self, table_or_module: str) -> Optional[str]:
        """The audit companion of a module, or None if it is not audited."""
        key = (table_or_module or "").lower()
        mod = self.modules.get(table_or_module)
        if mod:
            key = mod.table.lower()
        cand = f"{key}{AUDIT_SUFFIX}"
        return cand if cand in self._audit else None

    # ---- persistence -------------------------------------------------------

    def to_dict(self) -> dict:
        return {
            "modules": {
                name: {
                    "name": m.name, "table": m.table,
                    "total_records": m.total_records,
                    "fields": {k: asdict(v) for k, v in m.fields.items()},
                }
                for name, m in self.modules.items()
            },
            "relationships": [asdict(r) for r in self.relationships],
            "tables": self.tables,
            "audit_tables": sorted(self._audit),
            "dom_labels": self.dom_labels,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "SchemaIndex":
        modules = {}
        for name, md in d["modules"].items():
            fields = {k: Field(**v) for k, v in md["fields"].items()}
            modules[name] = Module(md["name"], md["table"],
                                   md["total_records"], fields)
        rels = [Relationship(**r) for r in d["relationships"]]
        # An index built before audit tables were measured simply has none.
        return cls(modules, rels, d["tables"], d.get("audit_tables") or [],
                   d.get("dom_labels") or {})


# ---------------------------------------------------------------------------
# building
# ---------------------------------------------------------------------------

def _rows(ws, width):
    """Yield data rows (skipping the header) padded to `width` columns."""
    for i, row in enumerate(ws.iter_rows(values_only=True)):
        if i == 0:
            continue
        yield (list(row) + [None] * width)[:width]


API_EXPORT = os.path.join(HERE, "api_export.json")


def _load_relationships_api(path: str, field_rels: dict):
    """Relationships and tables straight from the CRM, via schema_fetch.py.

    The workbook is a hand-made export and drifts; get-relationships is live.
    `field_rels` still comes from the workbook — the API has no equivalent of
    the Field Relationships sheet — but _classify no longer depends on that
    sheet being complete (see the FK-name fallback there).
    """
    with open(path) as fh:
        export = json.load(fh)

    tables = {t.lower(): m for m, t in (export.get("tables") or {}).items()}

    rels = []
    for r in export.get("relationships") or []:
        parent, related = r.get("parent_module"), r.get("related_module")
        if not parent or not related:
            continue
        rels.append(Relationship(
            parent_module=str(parent).strip(),
            parent_table=str((export.get("tables") or {}).get(parent, "")).lower(),
            related_module=str(related).strip(),
            related_table=str((export.get("tables") or {}).get(related, "")).lower(),
            pivot=str(r.get("relation_config") or "").strip().lower(),
            relationship_table=str(r.get("relation_config") or "").strip().lower(),
            parent_fk=str(r.get("parent_id_name") or "").strip(),
            related_fk=str(r.get("related_id_name") or "").strip(),
            rel_type=str(r.get("relationship_type") or "").strip(),
            is_custom=bool(r.get("is_custom")),
        ))
    return tables, rels, field_rels


def _load_relationships(path: str):
    import openpyxl

    wb = openpyxl.load_workbook(path, read_only=True)

    tables = {}
    for module, table, _count in _rows(wb["Tables"], 3):
        if module and table:
            tables[str(table).strip().lower()] = str(module).strip()

    rels = []
    for row in _rows(wb["Module Relationships"], 13):
        (parent_module, parent_table, related_module, related_table,
         relationship_table, _rel_name, _rev_name, rel_type,
         relation_config, is_custom, parent_fk, related_fk, _id) = row
        if not parent_module or not related_module:
            continue
        rels.append(Relationship(
            parent_module=str(parent_module).strip(),
            parent_table=str(parent_table or "").strip().lower(),
            related_module=str(related_module).strip(),
            related_table=str(related_table or "").strip().lower(),
            pivot=str(relation_config or "").strip().lower(),
            relationship_table=str(relationship_table or "").strip().lower(),
            parent_fk=str(parent_fk or "").strip(),
            related_fk=str(related_fk or "").strip(),
            rel_type=str(rel_type or "").strip(),
            is_custom=bool(is_custom),
        ))

    field_rels = {}
    for module, table, field_name, field_type, target_module, target_table in \
            _rows(wb["Field Relationships"], 6):
        if module and field_name:
            field_rels[(str(module).strip(), str(field_name).strip())] = {
                "field_type": str(field_type or "").strip(),
                "target_module": str(target_module or "").strip(),
                "target_table": str(target_table or "").strip().lower(),
            }

    wb.close()
    return tables, rels, field_rels


def _classify(module_name: str, back_name: str, field_rels: dict,
              rels: list, module_table: str):
    """Decide where a field physically lives. Returns (home, table, extras).

    Never collapses multiple numbered pivots into one guess -- all candidates
    are returned so the caller can flag the ambiguity.
    """
    if back_name.endswith("_c"):
        return FieldHome.CSTM, f"{module_table}_cstm", {}

    fr = field_rels.get((module_name, back_name))
    if not fr or fr["field_type"] != "relate":
        # The Field Relationships sheet is not complete. It lists Lead's
        # account_id_1/_2/_3 but not plain `account_id`, so this returned MAIN
        # and the verifier let `leads.account_id` through — a column MySQL says
        # does not exist. The relationship data DOES know the field: the
        # account_lead pivots carry parent_fk `account_id`. So when the sheet
        # has nothing, match the field name against pivot FK names instead.
        by_fk = [r for r in rels if r.pivot and
                 ((r.parent_fk == back_name and r.related_module == module_name)
                  or (r.related_fk == back_name and r.parent_module == module_name))]
        if by_fk:
            listed = [{"pivot": r.pivot, "parent_fk": r.parent_fk,
                       "related_fk": r.related_fk, "rel_type": r.rel_type}
                      for r in by_fk]
            target = (by_fk[0].parent_module if by_fk[0].related_module == module_name
                      else by_fk[0].related_module)
            extras = {"pivot_candidates": listed, "target_module": target}
            if len(listed) == 1:
                extras.update(pivot=listed[0]["pivot"],
                              pivot_parent_fk=listed[0]["parent_fk"],
                              pivot_related_fk=listed[0]["related_fk"])
            return (FieldHome.PIVOT,
                    listed[0]["pivot"] if len(listed) == 1 else "", extras)
        return FieldHome.MAIN, module_table, {}

    if (back_name in DIRECT_RELATE_FIELDS
            or (module_name, back_name) in DIRECT_RELATE_EXCEPTIONS):
        return FieldHome.MAIN, module_table, {"target_module": fr["target_module"]}

    # A relate field pointing at another module: the FK is on a pivot, not here.
    target = fr["target_module"]
    candidates = [r for r in rels
                  if r.parent_module == module_name
                  and r.related_module == target and r.pivot]
    if not candidates:
        candidates = [r for r in rels
                      if r.parent_module == target
                      and r.related_module == module_name and r.pivot]
    if not candidates:
        # Relate field with no discoverable pivot. Treat as main so the
        # verifier warns rather than asserting a pivot that may not exist.
        return FieldHome.MAIN, module_table, {"target_module": target}

    listed = [{"pivot": r.pivot, "parent_fk": r.parent_fk,
               "related_fk": r.related_fk, "rel_type": r.rel_type}
              for r in candidates]
    extras = {"pivot_candidates": listed, "target_module": target}
    if len(listed) == 1:
        extras.update(pivot=listed[0]["pivot"],
                      pivot_parent_fk=listed[0]["parent_fk"],
                      pivot_related_fk=listed[0]["related_fk"])
    # physical_table is only meaningful when unambiguous
    phys = listed[0]["pivot"] if len(listed) == 1 else ""
    return FieldHome.PIVOT, phys, extras


def build(json_export: str = JSON_EXPORT,
          relationships_xlsx: str = RELATIONSHIPS_XLSX) -> SchemaIndex:
    tables, rels, field_rels = _load_relationships(relationships_xlsx)
    # Prefer the live relationships when a fetch has been run. The workbook
    # still supplies field_rels; only tables + pivots are taken from the API.
    if os.path.exists(API_EXPORT):
        try:
            tables, rels, field_rels = _load_relationships_api(API_EXPORT, field_rels)
            print(f"  relationships: api_export.json ({len(rels)} live)")
        except Exception as exc:                       # noqa: BLE001
            print(f"  relationships: api_export.json unusable ({exc}); using workbook")

    with open(json_export) as fh:
        export = json.load(fh)

    module_to_table = {mod: tbl for tbl, mod in tables.items()}

    modules = {}
    for module_name, periods in export["module"].items():
        module_table = module_to_table.get(module_name)
        if not module_table:
            # No table in the Tables sheet -- nothing can be verified about it.
            continue
        base = periods.get(BASE_PERIOD) or periods.get("24m")
        if not base:
            continue

        # per-period lookups so counts can be reported in the window asked for
        by_period = {}
        for p in PERIODS:
            block = periods.get(p) or {}
            by_period[p] = {f.get("back_field_name"): f
                            for f in block.get("fields", [])}

        fields = {}
        for f in base.get("fields", []):
            back = (f.get("back_field_name") or "").strip()
            if not back:
                continue
            home, phys, extra = _classify(module_name, back, field_rels,
                                          rels, module_table)

            counts, enum_counts = {}, {}
            for p in PERIODS:
                pf = by_period[p].get(back)
                if not pf:
                    continue
                counts[p] = int(pf.get("record_count") or 0)
                if pf.get("dom_wise_count"):
                    enum_counts[p] = {d["key"]: d.get("count", 0)
                                      for d in pf["dom_wise_count"]
                                      if d.get("key") != ""}

            fields[back] = Field(
                back_name=back,
                front_name=(f.get("front_field_name") or "").strip(),
                record_count=counts.get(BASE_PERIOD, 0),
                counts=counts,
                home=home,
                physical_table=phys,
                dom_name=f.get("dom_name"),
                enum=enum_counts.get(BASE_PERIOD) or None,
                enum_counts=enum_counts or None,
                **extra,
            )

        modules[module_name] = Module(
            name=module_name,
            table=module_table,
            total_records=int(base.get("total_records") or 0),
            fields=fields,
        )

    return SchemaIndex(modules, rels, tables, _measured_audit_tables(),
                       _dom_labels())


def _dom_labels() -> dict:
    """The CRM's dropdown labels, straight from the live export."""
    if not os.path.exists(API_EXPORT):
        return {}
    try:
        with open(API_EXPORT) as fh:
            return json.load(fh).get("dom_labels") or {}
    except Exception:                                  # noqa: BLE001
        return {}


def _measured_audit_tables() -> list:
    """Carry the measured audit tables across a rebuild.

    They cannot be derived from the export — the CRM's metadata API lists
    modules, and `<table>_audit` is not one — so a rebuild would otherwise
    silently drop them and history questions would start being refused again.
    Re-measure with `audit_probe.py` when modules change.
    """
    if not os.path.exists(CACHE):
        return []
    try:
        with open(CACHE) as fh:
            return json.load(fh).get("audit_tables") or []
    except Exception:
        return []


def load(rebuild: bool = False) -> SchemaIndex:
    """Load the index, building (and caching) it on first use."""
    if not rebuild and os.path.exists(CACHE):
        with open(CACHE) as fh:
            return SchemaIndex.from_dict(json.load(fh))
    idx = build()
    with open(CACHE, "w") as fh:
        json.dump(idx.to_dict(), fh)
    return idx


if __name__ == "__main__":
    import sys

    idx = load(rebuild="--build" in sys.argv)
    n_fields = sum(len(m.fields) for m in idx.modules.values())
    homes, ambiguous = {}, 0
    for m in idx.modules.values():
        for f in m.fields.values():
            homes[f.home] = homes.get(f.home, 0) + 1
            ambiguous += f.ambiguous_pivot
    enums = sum(1 for m in idx.modules.values()
                for f in m.fields.values() if f.enum)
    print(f"modules         {len(idx.modules)}")
    print(f"tables          {len(idx.tables)}")
    print(f"relationships   {len(idx.relationships)}")
    print(f"fields          {n_fields}  {homes}")
    print(f"ambiguous pivot {ambiguous}")
    print(f"enum fields     {enums}")
    print(f"cache           {CACHE}")
