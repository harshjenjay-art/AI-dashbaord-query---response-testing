"""Turn the UUIDs a query returns into the names a person recognises.

custom-query reads one table and cannot join, so a report grouped by
`assigned_user_id` comes back as a column of UUIDs. That is a presentation
problem, not a query problem: the ids can be looked up once, after the rows
are home, and rendered alongside them.

This is deliberately NOT a join. The query still reads one table. The lookup
is a separate cached read of `users` (584 rows), applied to the result set on
the way to the browser, so nothing about the generated SQL changes.
"""
from __future__ import annotations

import logging
import time
from typing import Optional

log = logging.getLogger("sanjay.resolve")

# Columns holding a user UUID. SugarCRM-lineage schemas reuse these names
# across every module, so matching on the name is reliable.
USER_ID_COLUMNS = {
    "assigned_user_id", "created_by", "modified_user_id", "modified_by",
    "updated_by", "reports_to_id", "user_id",
}

CACHE_TTL = 900.0        # 15 minutes; the user list barely moves
# custom-query rejects a limit above 1000 ("bad limit"), so this is the ceiling
# rather than a chosen page size. 584 users today, so it fits; if the list ever
# passes 1000 this needs paging via `offset` and the log line below will show
# the count flatlining at the cap.
USER_FETCH_LIMIT = 1000


class UserNames:
    """Cached id -> display name map for the `users` table."""

    def __init__(self, crm):
        self._crm = crm
        self._map: dict = {}
        self._fetched_at = 0.0

    @property
    def fresh(self) -> bool:
        return bool(self._map) and (time.monotonic() - self._fetched_at) < CACHE_TTL

    async def map(self) -> dict:
        """The id -> name map, fetched at most once per TTL.

        A failure here must never fail the user's actual report, so the map
        falls back to empty and rows are returned with their UUIDs intact.
        """
        if self.fresh:
            return self._map
        try:
            result = await self._crm.custom_query(
                select="users.id, users.name, users.user_name",
                limit=USER_FETCH_LIMIT)
        except Exception as exc:                      # noqa: BLE001
            log.warning("could not refresh user names: %s", exc)
            return self._map

        built = {}
        for row in result.rows:
            uid = row.get("id")
            if not uid:
                continue
            built[uid] = (row.get("name") or row.get("user_name") or "").strip() \
                or str(uid)
        if built:
            self._map, self._fetched_at = built, time.monotonic()
            log.info("user names refreshed: %d entries", len(built))
        return self._map


def user_columns(columns: list) -> list:
    """Which of these result columns hold a user UUID."""
    return [c for c in columns
            if c in USER_ID_COLUMNS or c.lower().endswith("_user_id")]


def _name_column(col: str) -> str:
    """`assigned_user_id` -> `assigned_user_name`, `created_by` -> `created_by_name`."""
    base = col[:-3] if col.lower().endswith("_id") else col
    return f"{base}_name"


# Public alias: `combine` needs the same id -> name mapping to know what a
# GROUP BY column will be called by the time it reaches the browser.
name_column = _name_column


def annotate(rows: list, columns: list, names: dict) -> tuple:
    """Replace each user-id column with the person's name.

    The UUID is dropped, not kept alongside: it means nothing to the person
    reading the table, and a column of 36-character identifiers beside the
    numbers is noise. The id stays available server-side in the raw result if
    anything ever needs to trace a row back. Returns the new (rows, columns).
    """
    targets = user_columns(columns)
    if not targets or not names or not rows:
        return rows, columns

    renamed = {c: _name_column(c) for c in targets}
    out_cols = [renamed.get(c, c) for c in columns]

    out_rows = []
    for row in rows:
        new = {}
        for col in columns:
            if col in targets:
                uid = row.get(col)
                new[renamed[col]] = names.get(
                    uid, "(unknown user)" if uid else "(unassigned)")
            else:
                new[col] = row.get(col)
        out_rows.append(new)

    log.info("resolved %s -> %s",
             ", ".join(targets), ", ".join(renamed[c] for c in targets))
    return out_rows, out_cols
