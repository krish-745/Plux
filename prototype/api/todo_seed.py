"""Synthetic T171 source records. T194 supplies independently verified release rows."""

from datetime import date


DEMO_SOURCES = [
    ("demo-reading", "resource", "Spacing practice", "Review a spacing example and sketch your own."),
    ("demo-platform", "platform", "Practice worksheet", "Compare two layouts using an eight-point grid."),
    ("demo-person", "faculty", "Faculty member", "Ask how designers evaluate consistent spacing."),
    ("demo-club", "club", "Design club", "Ask about an introductory design practice session."),
    ("demo-opportunity", "opportunity", "Practice challenge", "Draft a response for a sample design challenge."),
    ("demo-exam", "exam", "Sample assessment", "Review the sample assessment outline for spacing."),
    ("demo-calendar", "calendar", "Sample calendar", "Review the example dates with your study plan."),
]


def rows(mode: str) -> list[dict]:
    if mode != "demo":
        return []
    return [
        {
            "id": source_id, "kind": kind, "label": label, "action": action,
            "source": "Synthetic demo", "skill_tags": ["des_8pt_spacing_system"],
            "minutes": 10, "eligibility": {"goals": ["GOAL_DESIGNER"]},
            "valid_from": date(2026, 12, 1), "valid_to": date(2027, 1, 15),
            "last_checked": date(2026, 12, 1), "verified": True, "demo": True,
        }
        for source_id, kind, label, action in DEMO_SOURCES
    ]
