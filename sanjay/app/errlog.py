"""Durable error log — everything needed to diagnose a failure, on disk.

The browser is shown a sanitised message on purpose: a 500 from custom-query
carries the raw SQL error, which must never reach a business user. That left
the real cause visible only in the console, where it scrolls away and dies
with the process.

Every failure now writes a record to logs/errors.jsonl — one JSON object per
line, newest last — carrying the parts you actually need to reproduce it: the
question, the generated SQL, the exact payload sent, and the upstream
response verbatim.

    from errlog import record
    record("crm-query", "custom-query rejected the query",
           detail=exc.detail, status=exc.status, sql=sql, payload=payload)

Read it back:
    python3 app/errlog.py            # last 10, human-readable
    python3 app/errlog.py 3          # last 3
"""
from __future__ import annotations

import json
import os
import traceback
from datetime import datetime, timezone

import activity

HERE = os.path.dirname(os.path.abspath(__file__))
# Records are filed under the day they happened, so a log is never one
# ever-growing file and "what happened on Tuesday" is a folder, not a search.
LOG_DIR = activity.LOGS
NAME = "errors.jsonl"


def _log_file() -> str:
    return activity.path(NAME)

# Keys whose values must never be written to disk, at any nesting depth.
# The log is for diagnosis, and a credential is never needed to diagnose.
_SECRET_KEYS = {"password", "token", "api_key", "authorization", "secret",
                "crm_password", "bearer", "access_token", "authorization_token"}
MAX_VALUE = 4000          # per field; upstream SQL errors can be long
KEEP_LINES = 2000         # trim the file when it grows past this


def _redact(value, depth: int = 0):
    """Strip credentials and cap size, at any depth."""
    if depth > 6:
        return "…"
    if isinstance(value, dict):
        return {k: ("***" if k.lower() in _SECRET_KEYS else _redact(v, depth + 1))
                for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_redact(v, depth + 1) for v in value[:50]]
    if isinstance(value, str) and len(value) > MAX_VALUE:
        return value[:MAX_VALUE] + f"… [{len(value) - MAX_VALUE} more chars]"
    return value


def record(kind: str, summary: str, exc: BaseException | None = None,
           **fields) -> str:
    """Append one failure. Returns a short reference to show the user.

    Never raises: a logging failure must not turn a handled error into an
    unhandled one.
    """
    stamp = datetime.now(timezone.utc)
    ref = stamp.strftime("%H%M%S")
    entry = {
        "at": stamp.isoformat(timespec="seconds"),
        "ref": ref,
        "kind": kind,
        "summary": summary,
    }
    entry.update({k: _redact(v) for k, v in fields.items() if v not in (None, "")})
    if exc is not None:
        entry["exception"] = f"{type(exc).__name__}: {exc}"
        entry["traceback"] = "".join(
            traceback.format_exception(type(exc), exc, exc.__traceback__))[-MAX_VALUE:]

    try:
        with open(_log_file(), "a") as fh:
            fh.write(json.dumps(entry, default=str) + "\n")
        _trim()
    except Exception:                              # noqa: BLE001
        pass
    return ref


def _trim() -> None:
    """Keep one day's file bounded so it never becomes the problem."""
    try:
        today = _log_file()
        if os.path.getsize(today) < 2_000_000:
            return
        with open(today) as fh:
            lines = fh.readlines()
        if len(lines) > KEEP_LINES:
            with open(today, "w") as fh:
                fh.writelines(lines[-KEEP_LINES:])
    except Exception:                              # noqa: BLE001
        pass


def tail(n: int = 10) -> list:
    """The last n entries, oldest first — across days, not just today."""
    lines: list = []
    for name in activity.files(NAME):
        with open(name) as fh:
            lines.extend(fh.readlines())
    lines = lines[-n:]
    out = []
    for line in lines:
        try:
            out.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return out


def _show(n: int = 10) -> None:
    entries = tail(n)
    if not entries:
        print(f"no errors logged yet ({activity.LOGS})")
        return
    for e in entries:
        print("=" * 78)
        print(f"{e.get('at')}  ref {e.get('ref')}  [{e.get('kind')}]")
        print(f"  {e.get('summary')}")
        for key in ("question", "sql", "payload", "status", "detail",
                    "findings", "exception"):
            if key in e:
                value = e[key]
                if isinstance(value, (dict, list)):
                    value = json.dumps(value, indent=2)
                text = str(value).replace("\n", "\n      ")
                print(f"  {key}:\n      {text}")
    print("=" * 78)
    print(f"{len(entries)} shown · {activity.LOGS}")


if __name__ == "__main__":
    import sys
    _show(int(sys.argv[1]) if len(sys.argv) > 1 else 10)
