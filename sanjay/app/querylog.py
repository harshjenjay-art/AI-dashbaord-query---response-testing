"""Durable log of every *answered* question — not just the failures.

`errlog` records what went wrong. That leaves the more dangerous case
invisible: a query that succeeds and is wrong. An invented pivot returning
zero rows logs identically to a correct query returning zero rows — which is
to say, it logs nothing at all, and the conversation dies with the process.

Every confirmed question now appends one record to logs/queries.jsonl,
carrying what a review actually needs: the question, the clarifications and
the answers that shaped it, the SQL, the exact payload, and what came back.

    from querylog import record_answer
    record_answer(convo, payload, model="sonnet")

Read it back:
    python3 app/querylog.py            # last 10, human-readable
    python3 app/querylog.py 3
"""
from __future__ import annotations

import json
import os
from datetime import datetime, timezone

import activity
import errlog

NAME = "queries.jsonl"


def _log_file() -> str:
    return activity.path(NAME)
KEEP_LINES = 5000
MAX_SAMPLE_ROWS = 3       # enough to see the shape; this is a log, not a store


def _ladder(convo) -> list:
    """What was asked and what came back, paired in order."""
    out, pending = [], None
    for turn in getattr(convo, "turns", []):
        content = str(getattr(turn, "content", ""))
        if turn.role == "assistant" and content.startswith("[asked] "):
            pending = content[len("[asked] "):]
        elif turn.role == "user" and pending is not None:
            out.append({"asked": pending, "answered": content})
            pending = None
    return out


def record_answer(convo, payload: dict, model: str = "") -> str:
    """Append one answered question. Never raises."""
    stamp = datetime.now(timezone.utc)
    ref = stamp.strftime("%H%M%S")

    blocks = []
    for block in payload.get("results") or []:
        rows = block.get("rows") or []
        blocks.append({
            "label": block.get("label", ""),
            "sql": block.get("sql", ""),
            "api_payload": block.get("api_payload"),
            "columns": block.get("columns"),
            "returned": block.get("returned"),
            "count": block.get("count"),
            "limit": block.get("limit"),
            "elapsed_ms": block.get("elapsed_ms"),
            "error": block.get("error"),
            "error_ref": block.get("error_ref"),
            "sample_rows": rows[:MAX_SAMPLE_ROWS],
        })

    combined = payload.get("combined") or {}
    entry = {
        "at": stamp.isoformat(timespec="seconds"),
        "ref": ref,
        "model": model,
        "question": getattr(convo, "question", ""),
        "modules": list(getattr(convo, "modules", []) or []),
        "ladder": _ladder(convo),
        "summary": _last_summary(convo),
        "explanation": payload.get("explanation", ""),
        "warnings": payload.get("warnings") or [],
        "repairs": payload.get("repairs", 0),
        "results": blocks,
        "combined": ({"key": combined.get("key"),
                      "columns": combined.get("columns"),
                      "rows": len(combined.get("rows") or []),
                      "truncated": combined.get("truncated")}
                     if combined else None),
        # The two quiet-failure signals, precomputed so a reviewer can grep
        # for them rather than having to notice them.
        "zero_rows": all(not (b.get("sample_rows") or [])
                         and not b.get("error") for b in blocks) if blocks else None,
        "capped": [b.get("label") or f"query {i + 1}"
                   for i, b in enumerate(blocks)
                   if b.get("limit") and (b.get("returned") or 0) >= b["limit"]],
    }

    try:
        with open(_log_file(), "a") as fh:
            fh.write(json.dumps(errlog._redact(entry), default=str) + "\n")
        _trim()
    except Exception:                              # noqa: BLE001
        pass
    return ref


def _last_summary(convo) -> str:
    for turn in reversed(getattr(convo, "turns", [])):
        content = str(getattr(turn, "content", ""))
        if turn.role == "assistant" and content.startswith("[summary] "):
            return content[len("[summary] "):]
    return ""


def _trim() -> None:
    try:
        today = _log_file()
        if os.path.getsize(today) < 20_000_000:
            return
        with open(today) as fh:
            lines = fh.readlines()
        if len(lines) > KEEP_LINES:
            with open(today, "w") as fh:
                fh.writelines(lines[-KEEP_LINES:])
    except Exception:                              # noqa: BLE001
        pass


def tail(n: int = 10) -> list:
    """The last n answered questions, across days."""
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


if __name__ == "__main__":
    import sys
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 10
    for e in tail(n):
        print(f"\n=== {e['at']}  ref {e['ref']}  [{e.get('model') or '?'}]")
        print(f"Q: {e['question']}")
        for step in e.get("ladder") or []:
            print(f"   ? {step['asked'][:100]}")
            print(f"   > {step['answered'][:100]}")
        if e.get("summary"):
            print(f"   = {e['summary'][:160]}")
        for b in e.get("results") or []:
            head = b.get("label") or "query"
            if b.get("error"):
                print(f"   [{head}] FAILED: {b['error']}")
            else:
                print(f"   [{head}] {b.get('returned')} rows, "
                      f"{b.get('elapsed_ms')}ms")
                print(f"      {(b.get('sql') or '')[:160]}")
        if e.get("capped"):
            print(f"   capped: {', '.join(e['capped'])}")
