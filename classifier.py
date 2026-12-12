"""Deterministic rules that back up the LLM's classification.

The LLM proposes an issue type and priority; these rules pick the team and
can escalate priority when safety keywords appear. This keeps routing
consistent and explainable instead of relying only on the model.
"""

ISSUE_TEAM_MAP = {
    "Electrical": "Electrical Team",
    "Plumbing": "Plumbing Team",
    "HVAC": "HVAC Team",
    "IT/Network": "IT Support",
    "Cleaning": "Housekeeping",
    "Security": "Security Team",
    "Fire Safety": "Fire & Safety Team",
    "Elevator": "Elevator Maintenance",
    "Structural": "Civil & Structural Team",
    "Furniture": "General Maintenance",
    "Other": "General Maintenance",
}
ISSUE_TYPES = list(ISSUE_TEAM_MAP.keys())
TEAMS = sorted(set(ISSUE_TEAM_MAP.values()))

CRITICAL_KEYWORDS = ["fire", "smoke", "gas leak", "sparks", "sparking", "electrocut",
                     "flood", "trapped", "stuck in lift", "stuck in elevator",
                     "collapse", "injur", "burning smell"]
HIGH_KEYWORDS = ["leak", "no power", "power outage", "outage", "broken glass",
                 "not working", "server down", "network down", "unsafe", "water overflow"]

PRIORITY_RANK = {"Low": 0, "Medium": 1, "High": 2, "Critical": 3}


def classify(issue_type: str, description: str, suggested_priority: str = "Medium"):
    issue_type = issue_type if issue_type in ISSUE_TEAM_MAP else "Other"
    team = ISSUE_TEAM_MAP[issue_type]
    text = description.lower()

    priority = suggested_priority if suggested_priority in PRIORITY_RANK else "Medium"
    reason = "Priority suggested by assistant"
    if any(k in text for k in CRITICAL_KEYWORDS):
        if PRIORITY_RANK[priority] < 3:
            reason = "Escalated to Critical: safety keyword detected"
        priority = "Critical"
    elif any(k in text for k in HIGH_KEYWORDS) and PRIORITY_RANK[priority] < 2:
        priority, reason = "High", "Escalated to High: service disruption keyword detected"

    if issue_type == "Fire Safety":
        priority, team = "Critical", "Fire & Safety Team"

    return {"issue_type": issue_type, "priority": priority,
            "assigned_team": team, "classification_reason": reason}