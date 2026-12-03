"""Synthetic T171 sources and T194 dated records for the to-do catalogue."""

import logging
from datetime import date

from prototype.api.todo_dated_goals import BY_ID, BY_KIND, GRAPH_TO_ENGINE, GoalJoin
from seed.dated import loader


DATED_DIRECTORY = loader.DATA_DIR
DATED_PREFIX = "dated:"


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


def _goal_join(row) -> GoalJoin | None:
    if not row.goal_ids:
        return BY_ID.get(row.id, BY_KIND.get(row.kind))
    goals = tuple(GRAPH_TO_ENGINE[goal_id] for goal_id in row.goal_ids if goal_id in GRAPH_TO_ENGINE)
    unknown = sorted(set(row.goal_ids) - GRAPH_TO_ENGINE.keys())
    if unknown:
        logging.getLogger(__name__).warning(
            "dated row %s ignored unknown goal_ids: %s", row.id, ", ".join(unknown)
        )
    if not goals:
        return None
    return GoalJoin(goals, "This dated item is linked to goals recorded in the source catalog.")


def dated_rows(mode: str, today: date) -> list[dict]:
    if mode == "release":
        candidates = loader.load_release_rows(as_of=today, directory=DATED_DIRECTORY)
    elif mode == "demo":
        candidates = (
            row for row in loader.load_review_rows(directory=DATED_DIRECTORY)
            if row.status == "published" and today <= row.valid_to
            and 0 <= (today - row.last_checked).days <= row.refresh_days
        )
    else:
        return []

    sources = []
    for row in candidates:
        join = _goal_join(row)
        if join is None:
            continue
        dates = str(row.valid_to)
        if row.valid_from != row.valid_to:
            dates = f"{row.valid_from} to {row.valid_to}"
        label = {
            "event": "Scheduled for",
            "application_window": "Application window",
            "application_deadline": "Application deadline",
        }[row.date_kind]
        sources.append({
            "id": f"{DATED_PREFIX}{mode}:{row.id}",
            "kind": "exam" if row.kind == "exam" else "opportunity",
            "label": row.title[:100], "action": f"{label} {dates}. Check eligibility.",
            "source": row.published_by[:160],
            "source_url": str(row.source_url), "skill_tags": [], "minutes": 2,
            "eligibility": {"goals": list(join.goals)},
            "valid_from": row.valid_from, "valid_to": row.valid_to, "last_checked": row.last_checked,
            "verified": row.verified_by is not None, "demo": mode == "demo",
            "dated": row, "reason": join.reason,
        })
    return sources


def schedule_for(row_id: str, today: date) -> loader.DatedRow | str:
    return loader.schedule_for(row_id, as_of=today, directory=DATED_DIRECTORY)
