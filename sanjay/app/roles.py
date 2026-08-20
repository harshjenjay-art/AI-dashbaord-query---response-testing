"""Who is asking, and what they are owed.

The same renewal expiring in fifteen days is three different facts. To a
Director it is revenue at risk. To a Sales Manager it is one rep's workload
next week. To the Sales Executive who owns it, it is a call to make today.
Same row in `contracts`; three different reports.

Everything in this file is context handed to the model — role framing, the
business facts that make a number mean something, and the reference catalog
the suggester learns the shape of a good report from. **Nothing here filters a
query.** The one hard filter that comes out of a role — an Executive seeing
only their own book — is applied as a real `assigned_user_id` condition by the
planner, from an id resolved out of the `users` table, not from anything here.

Source: MD files/Sanjay_Report_Suggestion_Tool_Handoff_v1.0.md, sections 2, 3
and 8.
"""
from __future__ import annotations

DEFAULT_ROLE = "director"
DEFAULT_DEPARTMENT = "sales"

ROLES = {
    "director": {
        "label": "Director / MD",
        "asks": "Am I steering the ship right?",
        "job": "Strategic decisions and business health. Manages the business "
               "outcome, not individual deals.",
        "wants": "Patterns, trends and risk signals that need their decision.",
        "framing": "Business health — revenue closed and its growth "
                   "direction, pipeline coverage, churn risk, product "
                   "dependency, partner return.",
        "grain": "Company level and product level — money grouped by a "
                 "business dimension: month, quarter, product, deal type, lead "
                 "source, region, partner.",
        "grain_allowed": ["period", "product", "deal_type", "source",
                          "region", "partner", "rep", "stage", "status",
                          "industry", "reason"],
        # Grain alone cannot tell a Director's report from a Manager's — both
        # legitimately look at pipeline by product. What separates them is
        # whether the answer is a LIST OF WORK. A Director reads totals.
        "must_not": "a bare list of individual deals or leads as the report's "
                    "main answer, and the day-to-day chasing that belongs to "
                    "the Sales Manager: whose follow-up is overdue, which "
                    "lead is untouched",
        "voice": "The business. Say \"we\" and \"the business\" — never "
                 "\"my\", and never one rep's book.",
        "tone": "Here is what needs your decision.",
        "never_show": [
            "one row per deal as the main answer — a Director reads totals "
            "and trends, not a list of deals",
            "the day-to-day operational grain that belongs to the Sales "
            "Manager: which lead is unworked, which follow-up is overdue",
        ],
        "shape": "Number against the period → where the gap is → whether the "
                 "pipeline can cover it → two or three flags to decide on.",
    },
    "sales_manager": {
        "label": "Sales Manager",
        "asks": "Is my team executing?",
        "job": "Pipeline management and team output. Owns the forecast, the "
               "team's activity rhythm and deal quality.",
        "wants": "Per-rep performance, lead follow-up gaps, pipeline quality, "
                 "weak deals needing intervention.",
        "framing": "Team execution — who has pipeline, who is coasting, which "
                   "leads are rotting, which deals are drifting.",
        "grain": "Per rep and per source. May drill into one rep's pipeline, "
                 "or list the specific deals and leads needing intervention "
                 "with the rep's name on them.",
        "grain_allowed": ["rep", "source", "deal", "lead", "period", "stage",
                          "status", "product", "deal_type", "region",
                          "industry", "reason"],
        # A Manager's report must lead somewhere: a name to speak to, or a
        # deal to step into. Company-shaped totals with nobody in them are the
        # Director's report wearing a Manager's title.
        "must_have": "reps named, or specific deals and leads listed — every "
                     "report must end in someone to speak to or something to "
                     "step into",
        "must_not": "company-level strategy, pricing decisions or company "
                    "financials with nobody named in them",
        "voice": "The team, and each rep by name. Say \"the team\", \"each "
                 "rep\", \"who\" — NEVER \"my deals\" or \"my leads\", "
                 "which is how a Sales Executive speaks about their own book.",
        "tone": "Here is who needs intervention, and why.",
        "never_show": [
            "executive-level strategy or pricing decisions",
            "company financials",
        ],
        "shape": "Per-rep status → lead follow-up gaps → the weak deals that "
                 "need stepping in on.",
    },
    "sales_executive": {
        "label": "Sales Executive",
        "asks": "What should I do right now?",
        "job": "Working the book day to day — chasing leads, pushing deals, "
               "saving renewals.",
        "wants": "A prioritised action list, and the health of the pipeline "
                 "in front of them.",
        "framing": "A worklist — the deals, leads and renewals that need "
                   "action, with account names, amounts and dates.",
        "grain": "Per deal and per lead — named rows someone can act on "
                 "today, never a company-level total.",
        "grain_allowed": ["deal", "lead", "period", "stage", "status",
                          "product", "deal_type", "reason"],
        "must_have": "rows someone can act on — an account to ring, a deal "
                     "to push, a renewal to save — with names, amounts and "
                     "dates on them",
        "must_not": "rankings of reps against each other, or company-level "
                    "strategy figures",
        "voice": "The work itself, not a person. Say \"deals to push\", "
                 "\"leads waiting\", \"renewals due\" — NOT \"my deals\", "
                 "because nobody has said who is asking. If they want only "
                 "their own book they will name themselves in the question, "
                 "and then it is filtered to them.",
        "tone": "Here is what to do first today.",
        "never_show": [
            "one rep measured against another — this is a worklist, not a "
            "league table",
            "business strategy metrics",
        ],
        "shape": "A prioritised action list with account names and amounts, "
                 "most urgent first.",
    },
}

DEPARTMENTS = {
    "sales": {"label": "Sales", "live": True},
    "service": {"label": "Service", "live": False},
    "project": {"label": "Project", "live": False},
}

# Facts a number needs to mean something. Without these the model reports 19%
# conversion as a finding; with them it knows 19% is slightly below a 21%
# baseline, which is a different sentence.
BUSINESS_CONTEXT = """\
# What is normal in this business — read a number against these
- Lead conversion, 24-month baseline: 21%. Below this is a problem. A 30-day
  window always looks worse because recent leads are still open (13.6% of them,
  against 2.5% at 24 months) — that is maturation, not a collapse. Say so when
  reporting a short window.
- Opportunity win rate, 24-month baseline: 82%. This is the number pipeline is
  converted at when talking about what will realistically close.
- Deal mix: 52% Renewal, 39% New, 8% Additional Users. This is a renewal-led
  business — a dip in renewals is more serious than a dip in new business.
- Product concentration: Tally on Cloud is about 79% of revenue. The question
  is whether that dependency is growing or shrinking.
- Loss reasons: "No Need" is #1 at 47% — that is a qualification gap, not price
  and not competition. "Discontinue" is #2 at 20%. Competitive losses are about
  4%, so do not over-react to them.
- New accounts arrive at roughly 4 a month (93 in 24 months). Slow new-logo
  acquisition is the model, not a failure.
- A quotation is optional: 4,428 quotes against 15,433 won deals. Most renewals
  close without one, so it is never a funnel stage.

# Three separate things are called "discontinue" — never add them together
1. Lost reason `'Discontinue'` — the deal was lost before it was ever won.
2. `opportunities.sales_stage = 'Won_Discontinued'` — won, then refunded.
3. `contracts.status = 'Discontinued'` — a live contract ended mid-term.
Report whichever one was asked for, and name which it is.

# Traps that produce wrong numbers — from the verified data audit
- `opportunities.city` has ZERO populated records. City and state come from the
  Account, through the `account_opportunity` pivot. Never read a city off an
  opportunity.
- The partner relate fields on Opportunity (`com_referral_partner_c`,
  `com_sales_partner_c`) have 1-2 records between them. Partner business is
  identified by `leads.lead_source = 'Partner'` and the Account-to-Account
  self-relationship, never by those fields.
- Contract churn baseline is 1.6%, measured as `contracts.status =
  'Discontinued'` — a contract that ended MID-TERM.
- A 30-day window always reads low: 13.6% of recent leads are still open
  against 2.5% at 24 months, and nearly half of recent opportunities are still
  open. Always say so when reporting a short window, and give the 24-month
  baseline beside it.

# Targets are not in this CRM
There is no target, quota or budget field anywhere. Never estimate one, never
imply attainment, and do not propose a report whose main number is "against
target". Report what was actually closed."""

# The 28 reports from the handoff. These are EXAMPLES for the suggester — the
# shape of a report worth proposing to each role — and are never served to the
# browser as a fixed list. Suggestions are generated per role and department so
# they can follow the schema and the question actually being asked.
REFERENCE_REPORTS = {
    "director": [
        ("Revenue This Period", "What have we actually closed this month or quarter, and which product is lagging behind last period?", "P0", "Daily / Weekly"),
        ("Deals Likely To Close", "How much will actually close? What is the weighted reality against wishful thinking?", "P0", "Weekly"),
        ("How Fast Deals Are Moving", "How long is a deal taking to close this period against last, by product? Is conversion improving or declining?", "P0", "Monthly"),
        ("Closed Business By Rep", "What each rep closed this period, named and ranked, so the Director can see where the delivery is concentrated.", "P0", "Monthly"),
        ("Renewals At Risk", "Which renewals are safe and which are at risk? What revenue is at stake?", "P0", "Monthly"),
        ("Which Lead Sources Pay Off", "Which lead sources actually produce revenue, not just volume? Where should we invest?", "P1", "Monthly"),
        ("Which Products Bring The Revenue", "Are we diversifying, or still dependent on Tally on Cloud?", "P1", "Quarterly"),
        ("How Partners Are Performing", "Is the partner programme earning its keep? Which partners drive real revenue?", "P1", "Monthly"),
        ("Monthly Review Pack", "One consolidated view for the monthly leadership meeting.", "P0", "Monthly"),
        ("This Period Against Last Year", "Are we growing or shrinking? How does this period compare with last year?", "P0", "Monthly / Quarterly"),
        ("Business From Events", "Which events actually produce revenue? Are we spending on events that do not convert?", "P1", "Post-event / Quarterly"),
    ],
    "sales_manager": [
        ("Team Pipeline By Rep", "What is the team's pipeline worth, rep by rep? Which deals need pushing?", "P0", "Daily / Weekly"),
        ("Leads Waiting For Follow-up", "Are leads being followed up? Any falling through the cracks? Where is the bottleneck?", "P0", "Daily"),
        ("Who Has Deals For Next Month", "Is the team doing enough? Who is coasting? Which rep has no pipeline for next month?", "P0", "Daily"),
        ("Why We Win And Lose", "Why are we winning and losing? Which loss reasons should we fix?", "P1", "Monthly"),
        ("Rep Closing Comparison", "What has each rep closed this period, against what they closed last period?", "P0", "Weekly"),
        ("Renewals Coming Up", "Which renewals are coming up, and who is handling them?", "P1", "Weekly"),
        ("Where Our Deals Come From", "Where are our deals coming from? Any untapped regions?", "P1", "Monthly"),
        ("Rep By Rep Performance", "How is each rep performing across the full cycle — leads, pipeline, closing?", "P0", "Weekly / Monthly"),
        ("Which Lead Sources Work", "Which lead sources are working? Where should reps focus their follow-up energy?", "P1", "Monthly"),
        ("Deals Needing Intervention", "Which deals have stalled, and which rep needs to be stepped in with before they die?", "P0", "Daily / Weekly"),
    ],
    "sales_executive": [
        ("What To Do First Today", "What should I do first today?", "P0", "Daily"),
        ("My Pipeline", "Where do all my deals stand?", "P0", "Daily"),
        ("What I Have Closed", "What have I closed this period, and how does it compare with my last period?", "P0", "Weekly"),
        ("My Leads To Call", "Which leads need attention, and in what order?", "P0", "Daily"),
        ("What I Did This Week", "What did I do this week? Am I doing enough?", "P1", "Daily / Weekly"),
        ("My Renewals Coming Up", "Which of my accounts are up for renewal, and when?", "P1", "Weekly"),
        ("Prepare For A Client Call", "What happened on this deal? Quick preparation before a client call.", "P1", "On-demand"),
    ],
}

# Handoff §7.2 — P0 before P1, and inside a priority the more frequently run
# report first. A daily report is the one someone opens without being asked.
FREQUENCY_ORDER = {
    "Daily": 0, "Daily / Weekly": 1, "Weekly": 2, "Weekly / Monthly": 3,
    "Monthly": 4, "Monthly / Quarterly": 5, "Quarterly": 6,
    "Post-event / Quarterly": 7, "On-demand": 8,
}


def role_key(value: str) -> str:
    """Map whatever the browser sent onto a real role key."""
    key = str(value or "").strip().lower().replace(" ", "_").replace("/", "_")
    if key in ROLES:
        return key
    for name, spec in ROLES.items():
        if key and (key in name or key in spec["label"].lower()):
            return name
    return DEFAULT_ROLE


def department_key(value: str) -> str:
    key = str(value or "").strip().lower()
    return key if key in DEPARTMENTS else DEFAULT_DEPARTMENT


def frequency_order(frequency: str) -> int:
    return FREQUENCY_ORDER.get(str(frequency or "").strip(), 9)


def role_block(role: str, person: str = "") -> str:
    """The framing handed to the model for this role, on every turn."""
    spec = ROLES.get(role_key(role))
    if not spec:
        return ""
    never = "\n".join(f"  - {n}" for n in spec["never_show"])
    lines = [
        f"# Who is asking: {spec['label']}",
        f"They are asking, underneath everything: \"{spec['asks']}\"",
        f"Their job: {spec['job']}",
        f"What they want out of a report: {spec['wants']}",
        f"Frame it as: {spec['framing']}",
        f"Grain: {spec['grain']}",
        f"Grain codes you may use for this role: "
        f"{', '.join(spec['grain_allowed'])}",
        f"Voice: {spec['voice']}",
    ]
    if spec.get("must_have"):
        lines.append(f"Every report for this person MUST have: {spec['must_have']}")
    if spec.get("must_not"):
        lines.append(f"Never give this person: {spec['must_not']}")
    lines += [
        f"Shape of a good answer: {spec['shape']}",
        f"Tone: \"{spec['tone']}\"",
        "Never show this person:",
        never,
    ]
    if role_key(role) == "director":
        lines.append(
            "\nOn naming people: a Director's DEFAULT grain is the business — "
            "money by month, product, deal type, source, region or partner. "
            "But when the question is genuinely about people — what each rep "
            "closed, who is carrying the delivery — show the names. Founder "
            "ruling, 20 Aug 2026: if the Director asks by rep, they get the "
            "names. What is barred is sliding into the Sales Manager's "
            "operational grain uninvited: whose follow-up is overdue, which "
            "lead is unworked.")
    if person:
        lines.append(
            f"\nThis person is {person}. The report is about their own book: "
            f"every query must be filtered to their `assigned_user_id`, using "
            f"the id given to you under \"Users named in this conversation\". "
            f"Never widen it to the team, and never show the id itself.")
    return "\n".join(lines)


def reference_block(role: str) -> str:
    """Worked examples of reports that suit this role."""
    rows = REFERENCE_REPORTS.get(role_key(role)) or []
    if not rows:
        return ""
    lines = [f"- {name} — {question} [{priority}, {freq}]"
             for name, question, priority, freq in rows]
    return ("# Reports this role has been served before — the SHAPE to follow, "
            "not a list to copy\n" + "\n".join(lines))
