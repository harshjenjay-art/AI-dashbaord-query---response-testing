"""Stitch several grouped results into one table on their shared key.

A question like "sales person wise performance — total leads, converted leads,
opportunities won and lost, won %" fans out to one query per record type,
because joining leads to opportunities multiplies the lead rows (one lead can
have many opportunities) and drops every opportunity that has no lead. That
fan-out is correct arithmetic but poor reading: the answer arrives as two
tables the user has to line up by eye.

So the queries stay separate and the ROWS are merged afterwards, on the group
key they already share. This is the same move `resolve.py` makes with user
names — the SQL is untouched; the assembly happens after the rows are home,
where an outer join costs nothing and cannot distort a count.

Merging is refused rather than guessed at: different group keys, a failed
query, or a single result all mean no combined table.
"""
from __future__ import annotations

import logging
import re

import resolve

log = logging.getLogger("sanjay.combine")


ALIAS_RE = re.compile(r"([\w.]+\s*\([^()]*\)|[\w.]+)\s+AS\s+(\w+)", re.I)


def _aliases(select: str) -> dict:
    """`accounts.name AS account_name` -> {'accounts.name': 'account_name'}.

    Both the qualified and bare forms are indexed, because a GROUP BY may
    qualify a column the select aliased, or the other way round.
    """
    out = {}
    for expr, alias in ALIAS_RE.findall(select or ""):
        expr = expr.strip().lower()
        out[expr] = alias
        out.setdefault(expr.split(".")[-1], alias)
    return out


def key_columns(plan) -> list:
    """The result columns this plan's GROUP BY produces, as the rows name them.

    Three renamings sit between `GROUP BY accounts.name` and the column the
    browser receives, and the key has to survive all of them:

      1. the API drops the table prefix — `accounts.name` comes back as `name`
      2. an `AS` alias in the select wins over that — `accounts.name AS
         account_name` comes back as `account_name`. Missing this step was why
         two queries both keyed on the account merged as nothing: the key was
         looked up as `name` while the rows carried `account_name`.
      3. `resolve.annotate` then turns a user id into a name column

    Order matters: the alias decides what the column is called, and only then
    can it be tested for being a user id.
    """
    if not plan.group_by:
        return []
    aliases = _aliases(plan.select)
    out = []
    for part in plan.group_by.split(","):
        term = re.sub(r"\s+(ASC|DESC)$", "", part.strip(), flags=re.I).strip()
        if not term:
            return []
        col = (aliases.get(term.lower())
               or aliases.get(term.lower().split(".")[-1])
               or term.split(".")[-1])
        out.append(resolve.name_column(col) if resolve.user_columns([col])
                   else col)
    return out


def _is_id(col: str) -> bool:
    """A raw identifier column — meaningless to the reader, useful as a key."""
    c = col.lower()
    return c == "id" or c.endswith("_id")


def _slug(label: str, fallback: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "_", (label or "").lower()).strip("_")
    return s or fallback


def combine(blocks: list, plans: list) -> dict:
    """One row per key, carrying every query's metrics — or {} if they don't fit.

    A blank cell means that key had no matching row in that query. It is left
    blank rather than filled with 0: for a count, zero and "not present" are
    usually the same thing, but for a percentage they are not, and a fabricated
    0% win rate reads as bad performance instead of no deals.
    """
    if len(blocks) < 2 or any(b.get("error") for b in blocks):
        return {}

    keys = key_columns(plans[0])
    if not keys or any(key_columns(p) != keys for p in plans[1:]):
        return {}
    if any(not set(keys) <= set(b.get("columns") or []) for b in blocks):
        return {}

    # Name each query's metric columns, disambiguating only on collision —
    # `total_leads` reads better than `leads_per_user_total_leads`, but two
    # queries both returning `total` need telling apart.
    seen, renames = set(keys), []
    for i, (block, plan) in enumerate(zip(blocks, plans)):
        mapping = {}
        for col in block["columns"]:
            if col in keys:
                continue
            name = col
            if name in seen:
                name = f"{_slug(plan.label or block.get('label'), f'q{i + 1}')}_{col}"
            while name in seen:               # still colliding: number it
                name = f"{name}_{i + 1}"
            seen.add(name)
            mapping[col] = name
        renames.append(mapping)

    columns = list(keys) + [n for m in renames for n in m.values()]

    merged: dict = {}
    order: list = []
    for block, mapping in zip(blocks, renames):
        for row in block["rows"]:
            k = tuple(row.get(c) for c in keys)
            if k not in merged:
                merged[k] = {c: row.get(c) for c in keys}
                order.append(k)
            merged[k].update({new: row.get(old) for old, new in mapping.items()})

    rows = [{c: merged[k].get(c) for c in columns} for k in order]

    # Merge on the id, show the name. Two accounts can share a name, so the id
    # has to be the key — but a column of UUIDs beside the numbers is noise,
    # the same reason `resolve.annotate` drops user ids. Only hide it when a
    # human-readable key column survives.
    labelled = [c for c in keys if not _is_id(c)]
    shown = [c for c in columns if labelled and not _is_id(c)] or columns

    # Each query is capped at RESULT_LIMIT rows. If any came back capped, a
    # blank cell may mean "outside that query's top N" rather than "no such
    # record" — which would read as a real zero. Say so rather than imply it.
    #
    # On a GROUPED query `count` is the row count itself, so it can never
    # exceed `returned`; a page filled exactly to the limit is the only signal
    # there that groups were cut off.
    truncated = [b.get("label") or f"query {i + 1}"
                 for i, b in enumerate(blocks)
                 if (b.get("limit") and b.get("returned", 0) >= b["limit"])
                 or (b.get("count", 0) > b.get("returned", 0))]

    log.info("combined %d results into one table on %s (%d rows)%s",
             len(blocks), ", ".join(keys), len(rows),
             f" — capped: {', '.join(truncated)}" if truncated else "")
    return {
        "columns": shown,
        "rows": rows,
        "key": [c for c in keys if c in shown] or keys,
        "truncated": truncated,
        "sources": [b.get("label") or f"query {i + 1}"
                    for i, b in enumerate(blocks)],
    }
