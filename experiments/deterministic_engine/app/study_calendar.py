"""Date policy for study placement, shared by the planner and validator."""

from datetime import date, timedelta

from app.domain import BlockedMilestone, MilestoneReason

WEEKDAYS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
StudySlot = tuple[date, date, frozenset[str] | None]


def blocks_day(window: BlockedMilestone, day: date) -> bool:
    return window.start_date <= day <= window.end_date


def first_study_day(start: date, end: date, weekdays: frozenset[str] | None,
                    windows: list[BlockedMilestone]) -> date | None:
    for offset in range((end - start).days + 1):
        day = start + timedelta(days=offset)
        if weekdays is not None and WEEKDAYS[day.weekday()] not in weekdays:
            continue
        if not any(blocks_day(window, day) for window in windows):
            return day
    return None


def missed_deadline_reason(offerings: list[StudySlot], has_offerings: bool,
                           windows: list[BlockedMilestone]) -> MilestoneReason:
    """Classify a missed deadline from the eligible offerings before it."""
    def has_day(blocks: list[BlockedMilestone]) -> bool:
        return any(first_study_day(start, end, weekdays, blocks) is not None for start, end, weekdays in offerings)

    if not has_offerings:
        return "no_eligible_offering"
    if has_day(windows):
        return "constraint_conflict"
    if not has_day([]):
        return "insufficient_days"
    if has_day([w for w in windows if w.kind != "exam_window"]):
        return "conflicts_with_exam_window"
    if has_day([w for w in windows if w.kind != "booking"]):
        return "conflicts_with_booking"
    return "conflicts_with_calendar"
