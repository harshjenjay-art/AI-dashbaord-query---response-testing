"""One readable record of everything the tool did, filed by date.

The machine logs (`errors.jsonl`, `queries.jsonl`) are for reproducing a
failure. They are not something a person reads. This is: one plain-language
entry per activity, timestamped in IST, so anyone can open today's file and
see what was asked, what was decided, what ran, and what came back.

    logs/
      2026-08-19/
        activity.log      <- this, in words
        queries.jsonl     <- every answered question, machine-readable
        errors.jsonl      <- every failure, with the raw upstream response
        server.log        <- uvicorn's own output
      archive/
        2026-08-18_16-47/ <- logs that were lying loose before this layout

Read it:
    cat logs/$(date +%F)/activity.log
    python3 app/activity.py           # today, last 20 entries
"""
from __future__ import annotations

import os
import shutil
from datetime import datetime, timedelta, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
LOGS = os.path.join(os.path.dirname(HERE), "logs")
ARCHIVE = os.path.join(LOGS, "archive")

# Everyone reading these files is in India; UTC timestamps would mean doing
# arithmetic to answer "when did this happen". The CRM's own data stays UTC —
# only what a person reads is converted.
IST = timezone(timedelta(hours=5, minutes=30))

ACTIVITY = "activity.log"
# Only actual log files are swept up. README.md explains the layout and
# belongs at the top of it.
LOOSE_LOGS = ("errors.jsonl", "queries.jsonl", "server.log",
              "activity.log", "server-boot.log")

# Width of the label column, so entries line up when read in a terminal.
LABEL = 14


def now() -> datetime:
    return datetime.now(IST)


def day_dir(when: datetime | None = None) -> str:
    """Today's folder, created if it is not there yet."""
    stamp = (when or now()).strftime("%Y-%m-%d")
    path = os.path.join(LOGS, stamp)
    os.makedirs(path, exist_ok=True)
    return path


def path(name: str, when: datetime | None = None) -> str:
    return os.path.join(day_dir(when), name)


def archive_loose() -> list:
    """Move pre-layout log files out of logs/ and into logs/archive/<stamp>/.

    Run once at startup. Nothing is deleted and nothing is rewritten — the old
    files keep their names and contents, they simply stop sitting loose beside
    the dated folders. Returns what was moved, so startup can say so.
    """
    loose = [n for n in LOOSE_LOGS if os.path.isfile(os.path.join(LOGS, n))]
    if not loose:
        return []
    stamp = now().strftime("%Y-%m-%d_%H-%M")
    target = os.path.join(ARCHIVE, stamp)
    os.makedirs(target, exist_ok=True)
    moved = []
    for name in loose:
        src = os.path.join(LOGS, name)
        dst = os.path.join(target, name)
        if os.path.exists(dst):                  # two restarts in one minute
            base, ext = os.path.splitext(name)
            dst = os.path.join(target, f"{base}-{now():%S}{ext}")
        shutil.move(src, dst)
        moved.append(os.path.relpath(dst, LOGS))
    return moved


def _fold(text: str, width: int = 96) -> list:
    """Wrap a long value under its label, so nothing runs off the screen."""
    words, lines, current = str(text).split(), [], ""
    for word in words:
        if current and len(current) + 1 + len(word) > width:
            lines.append(current)
            current = word
        else:
            current = f"{current} {word}".strip()
    if current:
        lines.append(current)
    return lines or [""]


def record(kind: str, title: str, **fields) -> None:
    """Append one readable entry to today's activity log.

    Never raises: a log that can break the request it is logging is worse than
    no log. Values are printed as given — this file is written for a person,
    so a long SQL statement is folded rather than escaped.
    """
    try:
        stamp = now().strftime("%d %b %Y, %H:%M:%S")
        lines = [f"[{stamp} IST]  {kind.upper()}  —  {title}"]
        for key, value in fields.items():
            if value is None or value == "" or value == [] or value == {}:
                continue
            label = key.replace("_", " ")
            if isinstance(value, (list, tuple)):
                lines.append(f"  {label:<{LABEL}}:")
                for item in value:
                    for i, part in enumerate(_fold(item, 88)):
                        lines.append(f"  {'':<{LABEL}}  {'-' if not i else ' '} {part}")
                continue
            text = str(value)
            if "\n" in text:
                lines.append(f"  {label:<{LABEL}}:")
                for row in text.splitlines():
                    lines.append(f"  {'':<{LABEL}}    {row}")
                continue
            folded = _fold(text)
            lines.append(f"  {label:<{LABEL}}: {folded[0]}")
            for extra in folded[1:]:
                lines.append(f"  {'':<{LABEL}}  {extra}")
        lines.append("")
        with open(path(ACTIVITY), "a") as fh:
            fh.write("\n".join(lines) + "\n")
    except Exception:                              # noqa: BLE001
        pass


def days() -> list:
    """Dated folders, oldest first."""
    if not os.path.isdir(LOGS):
        return []
    out = []
    for name in sorted(os.listdir(LOGS)):
        full = os.path.join(LOGS, name)
        if os.path.isdir(full) and len(name) == 10 and name[4] == "-":
            out.append(full)
    return out


def files(name: str) -> list:
    """Every dated copy of one log file, oldest first.

    The readers need this: a record written yesterday is in yesterday's
    folder, and "the last 10 errors" must not stop at midnight.
    """
    return [os.path.join(d, name) for d in days()
            if os.path.isfile(os.path.join(d, name))]


def _tail(text: str, entries: int) -> str:
    blocks = [b for b in text.split("\n\n") if b.strip()]
    return "\n\n".join(blocks[-entries:])


if __name__ == "__main__":
    import sys

    count = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else 20
    found = files(ACTIVITY)
    if not found:
        print("No activity logged yet.")
    else:
        print(f"--- {found[-1]} ---\n")
        with open(found[-1]) as fh:
            print(_tail(fh.read(), count))
