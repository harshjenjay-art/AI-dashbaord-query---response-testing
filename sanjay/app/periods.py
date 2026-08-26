"""The periods a sales team actually reviews, with real dates on them.

Every time-sensitive question needs a window, and the window the user means is
the one their business runs on: this month against last, this quarter against
last, the financial year to date. "All time" and a bare "year to date" are not
business questions — they are what you offer when you have not thought about
the question, and a founder ruling (19 Aug 2026) removed them.

The dates are computed at request time, never written into the prompt, so the
options move with the calendar instead of ageing into last year's quarters.

The financial year here is **India's: 1 April to 31 March**. It is a constant
rather than an assumption buried in arithmetic — a tenant on a different
calendar changes this one line.
"""
from __future__ import annotations

from datetime import date, datetime, timedelta, timezone

FY_START_MONTH = 4          # 1 April — the Indian financial year

QUARTER_NAMES = {1: "Jan–Mar", 2: "Apr–Jun", 3: "Jul–Sep", 4: "Oct–Dec"}
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun",
          "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")


def _month_start(d: date, back: int = 0) -> date:
    year, month = d.year, d.month - back
    while month < 1:
        month += 12
        year -= 1
    return date(year, month, 1)


def _add_months(d: date, ahead: int) -> date:
    """The first of the month `ahead` months from `d`'s month."""
    total = (d.year * 12 + d.month - 1) + ahead
    return date(total // 12, total % 12 + 1, 1)


def _next_month(d: date) -> date:
    return date(d.year + (d.month == 12), (d.month % 12) + 1, 1)


def _quarter_start(d: date, back: int = 0) -> date:
    start = date(d.year, ((d.month - 1) // 3) * 3 + 1, 1)
    for _ in range(back):
        start = _month_start(start, 3)
    return start


def _fy_start(d: date, back: int = 0) -> date:
    year = d.year if d.month >= FY_START_MONTH else d.year - 1
    return date(year - back, FY_START_MONTH, 1)


def _fy_label(start: date) -> str:
    return f"FY {start.year}-{str(start.year + 1)[-2:]}"


def named(today: date | None = None) -> list:
    """The business windows, newest-relevant first.

    Each entry is (label, start, end_exclusive). `end_exclusive` is None for a
    window still running, which is the honest shape: "this month" has no end
    yet, and writing one would quietly exclude anything logged later today.
    """
    d = today or datetime.now(timezone.utc).date()

    this_month = _month_start(d)
    last_month = _month_start(d, 1)
    this_q = _quarter_start(d)
    last_q = _quarter_start(d, 1)
    this_fy = _fy_start(d)
    last_fy = _fy_start(d, 1)

    def m(x: date) -> str:
        return f"{MONTHS[x.month - 1]} {x.year}"

    def q(x: date) -> str:
        return f"{QUARTER_NAMES[(x.month - 1) // 3 + 1]} {x.year}"

    return [
        (f"This month ({m(this_month)})", this_month, None),
        (f"Last month ({m(last_month)})", last_month, this_month),
        (f"This quarter ({q(this_q)})", this_q, None),
        (f"Last quarter ({q(last_q)})", last_q, this_q),
        (f"This financial year ({_fy_label(this_fy)}, from {this_fy:%d %b %Y})",
         this_fy, None),
        (f"Last financial year ({_fy_label(last_fy)})", last_fy, this_fy),
        ("Last 30 days", d - timedelta(days=30), None),
        ("Last 90 days", d - timedelta(days=90), None),
    ]


def block(today: date | None = None) -> str:
    """The prompt section: today's date, and every window spelled out."""
    d = today or datetime.now(timezone.utc).date()
    lines = [
        "# Today, and the periods this business reviews",
        f"Current UTC date: {d:%Y-%m-%d}. CRM timestamps are UTC — resolve every",
        "relative period against this date, never against your training cutoff.",
        f"The financial year runs 1 April to 31 March "
        f"({_fy_label(_fy_start(d))} is the one in progress).",
        "",
        "Windows, already worked out for you — use these dates verbatim:",
    ]
    for label, start, end in named(d):
        span = (f"{start} to before {end}" if end
                else f"{start} to now")
        lines.append(f"  {label:52} {span}")
    lines += [
        "",
        "When you ask WHICH PERIOD, offer the ones this question is actually",
        "asked about, with the dates in the label as written above. A pipeline",
        "or forecast question is asked about the current and next close window;",
        "a performance review is asked about the month or quarter just ended;",
        "an annual number is asked about the financial year. Offer three or",
        "four, never the whole list.",
        "NEVER offer \"All time\" or a bare \"This year to date\" — neither is a",
        "period a sales team reviews, and they are what gets offered instead of",
        "thinking about the question. If a question genuinely has no window",
        "(a lifetime total, a full change history), do not ask about the period",
        "at all — say so in the summary instead.",
    ]
    return "\n".join(lines)


# What the [CODE] backstop strips, and what it falls back to. Kept here so the
# banned list and the replacements cannot drift apart.
BANNED = ("all time", "alltime", "all-time", "any time", "no date limit",
          "no time limit", "since inception", "lifetime",
          "this year to date", "year to date", "ytd", "this year so far")

DEFAULT_KEYS = ("This month", "Last month", "This quarter",
                "This financial year")


def is_banned(option: str) -> bool:
    text = " ".join(str(option or "").lower().replace("(", " ").split())
    # Compare on the label's own words: "All time" is banned, but a real
    # window that merely contains the word "year" is not.
    head = text.split("(")[0].strip(" .")
    return any(head == b or head.startswith(b + " ") or head == b + "?"
               for b in BANNED)


def defaults(today: date | None = None) -> list:
    """Business windows to offer when the model's own list is unusable."""
    windows = named(today)
    out = []
    for key in DEFAULT_KEYS:
        for label, _s, _e in windows:
            if label.startswith(key):
                out.append(label)
                break
    return out


def standing(today: date | None = None) -> str:
    """Where we are standing in the business calendar, right now. **[CODE]**

    A list of reports built in the first week of a quarter should not be the
    same list as one built three days before it closes — at quarter end the
    question is what can still be pulled in, and in week one it is what last
    quarter actually did. Without this the suggester has no idea where in the
    cycle it is standing, and every list it wrote looked the same.

    Computed from the calendar, so it always works and costs nothing.
    """
    d = today or datetime.now(timezone.utc).date()

    q_start = _quarter_start(d)
    q_end = _add_months(q_start, 3)
    m_start = _month_start(d)
    m_end = _next_month(m_start)
    fy_start = _fy_start(d)
    fy_end = date(fy_start.year + 1, FY_START_MONTH, 1)

    q_left, m_left = (q_end - d).days, (m_end - d).days
    q_done = (d - q_start).days
    fy_left = (fy_end - d).days

    if q_left <= 14:
        phase = ("Quarter end is close. The live question is what can still be "
                 "pulled in, and which deals are slipping out.")
    elif q_done <= 14:
        phase = ("A new quarter has just started. The live question is what "
                 "the quarter just gone actually did, and whether there is "
                 "enough pipeline dated into this one.")
    else:
        phase = ("Mid-quarter. The live question is whether the pipeline "
                 "standing today can cover what is left of the quarter.")

    return "\n".join([
        "# Where the business is standing today",
        f"Today is {d:%d %b %Y}, a {d:%A}.",
        f"{m_left} day(s) left in {MONTHS[m_start.month - 1]}; "
        f"{q_left} day(s) left in this quarter "
        f"({QUARTER_NAMES[(q_start.month - 1) // 3 + 1]} {q_start.year}); "
        f"{fy_left} day(s) left in {_fy_label(fy_start)}.",
        phase,
        "Let this shape WHICH reports you propose and in what order. Do not "
        "mention the day count in a report name or description — it is why you "
        "chose, not what the report says.",
    ])


def window(label: str, today: date | None = None) -> tuple:
    """One named window as (label, start, end_exclusive), or () if unknown.

    A report definition names its period as a key ("This quarter"); the query
    needs the dates. Matching on the key rather than the whole label means the
    definition never has to carry a month name that goes stale.
    """
    key = str(label or "").strip().lower()
    for full, start, end in named(today):
        if full.lower() == key or full.lower().startswith(key):
            return (full, start, end)
    return ()


def spell(label: str, today: date | None = None) -> str:
    """A period as a sentence the planner can filter on."""
    found = window(label, today)
    if not found:
        return str(label or "")
    full, start, end = found
    return (f"{full} — from {start} to before {end}" if end
            else f"{full} — from {start} to today")


def short(label: str) -> str:
    """The period as a title bracket: "This quarter (Jul–Sep 2026)" -> "Jul–Sep 2026".

    The financial-year label spells itself out in full — "FY 2026-27, from
    01 Apr 2026" — which is right in a prompt, where the model needs the start
    date, and far too long on a card. Only the name survives here; the exact
    dates are on the report header, where there is room for them.
    """
    text = str(label or "")
    if "(" in text and text.endswith(")"):
        text = text[text.index("(") + 1:-1]
    return text.split(",")[0].strip()
