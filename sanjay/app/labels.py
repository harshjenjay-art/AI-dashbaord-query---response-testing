"""Column headers in the words the user reads in the CRM.

The query is written in backend names — `lead_source`, `product_sub_category`,
`hierarchy` — because that is what MySQL answers to. The person reading the
result has never seen those. They know the labels on the CRM's own screens,
and the schema export carries them: every field has a `front_field_name`
beside its `back_field_name`.

So the SQL keeps the backend name (it must — it is the query that ran, shown
verbatim) and the table header carries the front-end label. Nothing here
changes a query; it only decides what to print above a column.

A label is only ever offered when the schema actually has one. Anything this
cannot resolve is tidied rather than invented — `total_leads` becomes
"Total leads", never a guess at which field the model meant.
"""
from __future__ import annotations

import re

import schema_index as si

# The audit tables are not modules, so the export has no labels for them.
# These are the words a salesperson would use for the same seven columns.
AUDIT_LABELS = {
    "parent_id": "Record",
    "field_name": "Changed field",
    "old_value": "Previous value",
    "new_value": "New value",
    "updated_at": "Changed on",
    "updated_by": "Changed by",
    "id": "Change",
}

# `resolve.annotate` renames a user-id column on the way out, so by the time a
# label is needed the column is `assigned_user_name`, not `assigned_user_id`.
NAME_SUFFIX = "_name"

# `expr AS alias`, and a bare `table.column`.
_ALIAS = re.compile(r"(.+?)\s+AS\s+([A-Za-z_]\w*)\s*$", re.I)
_PLAIN_COL = re.compile(r"^([A-Za-z_]\w*)\.([A-Za-z_]\w*)$")


def _split_select(select: str) -> list:
    """Top-level comma-separated select items, ignoring commas inside ()."""
    items, depth, current = [], 0, []
    for ch in select:
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
        if ch == "," and depth == 0:
            items.append("".join(current).strip())
            current = []
        else:
            current.append(ch)
    if current:
        items.append("".join(current).strip())
    return [i for i in items if i]


def humanize(name: str) -> str:
    """Last resort: make a backend-ish name readable without inventing meaning."""
    text = re.sub(r"_c$", "", str(name))          # the custom-field marker
    text = re.sub(r"_id$", "", text)
    text = text.replace("_", " ").strip()
    return text[:1].upper() + text[1:] if text else str(name)


def _tables(plan) -> list:
    """The plan's tables, base first — the order labels are looked up in."""
    out = [plan.table]
    out += re.findall(r"\bJOIN\s+(\w+)", plan.join or "", re.I)
    seen, ordered = set(), []
    for t in out:
        key = (t or "").lower()
        if key and key not in seen:
            seen.add(key)
            ordered.append(key)
    return ordered


def _front_name(table: str, field: str, idx) -> str:
    f = idx.get_field(table, field) if idx else None
    return (f.front_name or "").strip() if f else ""


def _lookup(field: str, tables: list, idx) -> str:
    """The front-end label for a field, searching the plan's tables in order."""
    for table in tables:
        if idx and idx.is_audit(table) and field in AUDIT_LABELS:
            return AUDIT_LABELS[field]
        label = _front_name(table, field, idx)
        if label:
            return label
        # A custom field is exported under the module, but the query qualifies
        # it to `<table>_cstm`; the reverse also happens. Try the companion.
        base = table[:-5] if table.endswith("_cstm") else f"{table}_cstm"
        label = _front_name(base, field, idx)
        if label:
            return label
    return ""


def for_columns(columns: list, plan, idx) -> dict:
    """Map each result column to the label the CRM shows for it.

    Only columns that resolve to a real schema label, or to one of the audit
    columns, get a mapping; the rest are humanized. Returns {column: label},
    omitting any column whose label would equal the column itself.
    """
    if not columns:
        return {}

    tables = _tables(plan)
    # alias -> the expression it renames, so `COUNT(leads.id) AS total_leads`
    # and `leads.lead_source AS source` are both traceable back to a field.
    aliases = {}
    for item in _split_select(getattr(plan, "select", "") or ""):
        m = _ALIAS.match(item)
        if m:
            aliases[m.group(2).lower()] = m.group(1).strip()

    out = {}
    for col in columns:
        key = str(col)
        label = ""

        expr = aliases.get(key.lower())
        if expr:
            plain = _PLAIN_COL.match(expr)
            if plain:
                # An alias over one plain column is just a rename — the field's
                # own label is more familiar than the alias the model invented.
                label = _lookup(plain.group(2), [plain.group(1).lower()], idx) \
                    or _lookup(plain.group(2), tables, idx)
            # An alias over an aggregate or an expression describes something
            # the schema has no name for. Keep the model's wording, tidied.
            if not label:
                label = humanize(key)

        if not label:
            label = _lookup(key, tables, idx)

        # `assigned_user_id` reaches the browser as `assigned_user_name`.
        if not label and key.lower().endswith(NAME_SUFFIX):
            stem = key[: -len(NAME_SUFFIX)]
            label = (_lookup(f"{stem}_id", tables, idx)
                     or _lookup(stem, tables, idx))

        if not label:
            label = humanize(key)

        if label and label != key:
            out[key] = label
    return out


def merge(blocks: list) -> dict:
    """One label map for a table stitched together from several blocks."""
    out = {}
    for block in blocks or []:
        for col, label in (block.get("labels") or {}).items():
            out.setdefault(col, label)
    return out


# ---------------------------------------------------------------------------
# values
# ---------------------------------------------------------------------------
# The same principle as the headers, one layer down: the query filters on the
# backend key (`hierarchy = '00'`), and the table shows what the CRM shows
# ("00 - Decision Maker"). Rows are formatted on the way to the browser; the
# SQL, the payload and the log keep the raw values.

MONEY_WORDS = ("amount", "value", "price", "revenue", "cost", "margin",
               "total", "commission", "salary", "budget")
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun",
          "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
EMPTY = "—"


# Units that are plainly not currency. Checked FIRST, because a money word can
# ride along on a column that measures something else: "productive_minutes"
# came out of a SUM over a field named "…_total…" and was printed as ₹7,503.
NOT_MONEY = ("minute", "hour", "day", "week", "month", "year", "second",
             "count", "quantity", "qty", "call", "email", "login", "message",
             "visit", "task", "session", "pct", "percent", "rate", "ratio",
             "age", "number", "score", "rank")


# COUNT(...) in any spelling, with or without DISTINCT.
_COUNTS = re.compile(r"^\s*COUNT\s*\(", re.I)


def _is_money(column: str, field: str) -> bool:
    text = f"{column} {field}".lower()
    if any(w in text for w in NOT_MONEY):
        return False
    return any(w in text for w in MONEY_WORDS)


def _indian_group(whole: str) -> str:
    """1234567 -> 12,34,567. The grouping every Indian invoice uses."""
    sign, digits = ("-", whole[1:]) if whole.startswith("-") else ("", whole)
    if len(digits) <= 3:
        return sign + digits
    head, tail = digits[:-3], digits[-3:]
    parts = []
    while len(head) > 2:
        parts.insert(0, head[-2:])
        head = head[:-2]
    if head:
        parts.insert(0, head)
    return sign + ",".join(parts + [tail])


CRORE = 10_000_000
LAKH = 100_000


def _money(number: float) -> str:
    """₹3,90,30,000 -> ₹3.90 crore. How the amount is actually said aloud.

    Full digits stay for anything under a lakh, where "0.4 lakh" is worse than
    "40,000". Above that the scale is the point: nobody reads 24693036 and
    thinks "two and a half crore" without counting the digits first.
    """
    sign = "-" if number < 0 else ""
    n = abs(number)
    if n >= CRORE:
        return f"{sign}₹{n / CRORE:,.2f} crore".replace(".00 ", " ")
    if n >= LAKH:
        return f"{sign}₹{n / LAKH:,.2f} lakh".replace(".00 ", " ")
    whole = _indian_group(str(int(n))) if float(n).is_integer() \
        else f"{_indian_group(f'{n:.2f}'.split('.')[0])}.{f'{n:.2f}'.split('.')[1]}"
    return f"{sign}₹{whole}"


def _number(value) -> str:
    """Grouped digits, or "" if this is not a number worth grouping."""
    if isinstance(value, bool):
        return ""
    try:
        number = float(value)
    except (TypeError, ValueError):
        return ""
    if abs(number) < 10000:
        # Below this a separator adds nothing, and grouping would turn a year
        # (2026) into "2,026".
        return ""
    if float(number).is_integer():
        return _indian_group(str(int(number)))
    whole, _, frac = f"{number:.2f}".partition(".")
    return f"{_indian_group(whole)}.{frac}"


def _timestamp(value) -> str:
    """`2026-08-13 18:45:36` -> `13 Aug 2026, 18:45`. Dates lose the 00:00."""
    text = str(value)
    m = re.match(r"^(\d{4})-(\d{2})-(\d{2})(?:[ T](\d{2}):(\d{2}))?", text)
    if not m or len(text) < 10:
        return ""
    year, month, day, hh, mm = m.groups()
    try:
        name = MONTHS[int(month) - 1]
    except (ValueError, IndexError):
        return ""
    out = f"{int(day)} {name} {year}"
    if hh and (hh, mm) != ("00", "00"):
        out += f", {hh}:{mm}"
    return out


_ANY_COL = re.compile(r"\b([A-Za-z_]\w*)\.([A-Za-z_]\w*)\b")


def _expression_fields(expr: str) -> list:
    """Every `table.field` mentioned inside an expression."""
    return [field for _table, field in _ANY_COL.findall(expr or "")]


def _sources(columns: list, plan, idx) -> dict:
    """column -> (table, field) for the columns that are plain fields."""
    tables = _tables(plan)
    aliases = {}
    for item in _split_select(getattr(plan, "select", "") or ""):
        m = _ALIAS.match(item)
        if m:
            aliases[m.group(2).lower()] = m.group(1).strip()

    out = {}
    for col in columns:
        key = str(col)
        expr = aliases.get(key.lower())
        plain = _PLAIN_COL.match(expr) if expr else None
        if plain:
            out[key] = (plain.group(1).lower(), plain.group(2))
            continue
        if expr:
            continue                     # an aggregate — no single source field
        for table in tables:
            if idx and idx.get_field(table, key):
                out[key] = (table, key)
                break
    return out


def format_rows(rows: list, columns: list, plan, idx) -> list:
    """Rows as a person reads them: labels, grouped amounts, real dates.

    Presentation only. Nothing here is fed back into a query — the plan, the
    payload and the log all keep the raw values, so a filter still compares
    `hierarchy = '00'` and a page still asks for the same offset.
    """
    if not rows or not columns:
        return rows

    sources = _sources(columns, plan, idx)
    # A ₹ would be a guess on a module that carries its own currency column.
    money_ok = not any(str(c).lower().endswith("currency") for c in columns)

    # An aggregate has no single source field, so its alias is all we have to
    # go on — and the model's alias does not always contain a money word.
    # `SUM(opportunities.amount) / 1.2195 AS realistic_close_at_82pct` is money
    # by construction, and printing it as bare digits beside "₹4.26 crore" in
    # the next column reads as two different kinds of number.
    derived = {}
    for item in _split_select(getattr(plan, "select", "") or ""):
        m = _ALIAS.match(item)
        if not m or _PLAIN_COL.match(m.group(1).strip()):
            continue
        expression = m.group(1)
        # A COUNT is a count whatever it counts and whatever it is called.
        # `COUNT(leads.id) AS total_leads` was rendering as **₹2,413** because
        # "total" is a money word and the alias was all that got looked at.
        if _COUNTS.match(expression.strip()):
            derived[m.group(2).lower()] = False
            continue
        fields = _expression_fields(expression)
        derived[m.group(2).lower()] = any(_is_money("", f) for f in fields)

    out = []
    for row in rows:
        new = {}
        for col in columns:
            value = row.get(col)
            table, field = sources.get(str(col), ("", ""))

            if value is None or value == "":
                new[col] = EMPTY
                continue

            label = idx.enum_label(table, field, value) if table and idx else ""
            if label:
                new[col] = label
                continue

            stamp = _timestamp(value) if isinstance(value, str) else ""
            if stamp:
                new[col] = stamp
                continue

            # An aggregate's own expression is stronger evidence than its
            # alias — the alias is the model's prose, the expression is what
            # will actually be summed. So when the column IS an aggregate, the
            # expression decides, and the alias is not consulted at all.
            alias = str(col).lower()
            is_money = (derived[alias] if alias in derived
                        else _is_money(str(col), field))
            if money_ok and is_money:
                try:
                    new[col] = _money(float(value))
                    continue
                except (TypeError, ValueError):
                    pass

            number = _number(value)
            if number:
                new[col] = number
                continue

            new[col] = value
        out.append(new)
    return out
