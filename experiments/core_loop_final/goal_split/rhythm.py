"""Deterministic, opt-in focus and review allocation policies.

These helpers consume observations and read-only learning snapshots. They do
not update mastery or decide when a review is due; that remains the learning
engine's responsibility.
"""
from __future__ import annotations

from datetime import date, datetime, timedelta
from math import isfinite


DEFAULT_FOCUS_MINUTES = 45
FOCUS_PREFERENCES = (25, 45, 60)
MIN_FOCUS_MINUTES = 20
MAX_FOCUS_MINUTES = 90

# Candidate caps from the academics/goal split plan. These are allocation
# ceilings, never quotas; unused review capacity stays available for new work.
REVIEW_SHARE_BY_PHASE = {
    "NORMAL_TERM": 0.25,
    "SUMMER_TERM": 0.25,
    "PRE_EXAM_WEEK": 0.35,
    "EXAM_WINDOW": 0.35,
    "SUMMER_EXAM_PREP": 0.35,
    "PROJECT_ASSESSMENT": 0.35,
    "VACATION_BREAK": 0.20,
    "MIDSEM_BREAK": 0.20,
}
DEFAULT_REVIEW_SHARE = 0.25

_DEEP_WORK = {"deep_work", "problem_solving", "reading", "coursework"}
_EXEMPT_INTERRUPTION_REASONS = {
    "illness", "availability_change", "lecture", "device", "network", "conflict",
}


def focus_duration_for(
    session_history,
    *,
    default_minutes: int = DEFAULT_FOCUS_MINUTES,
    preference: int | None = None,
    activity_kind: str | None = None,
) -> dict:
    """Recommend a focused block from comparable observations.

    Explicit preference has precedence. Behavior changes require at least five
    comparable observations and multiple examples; known interruptions are
    excluded. A longer recommendation requires satisfactory learning checks.
    """
    if preference is not None:
        if preference not in FOCUS_PREFERENCES:
            raise ValueError(f"preference must be one of {FOCUS_PREFERENCES}")
        return {"minutes": preference, "source": "student_preference", "observations": 0,
                "reason": "explicit_focus_preference"}
    if not isinstance(default_minutes, int) or isinstance(default_minutes, bool):
        raise ValueError("default_minutes must be an integer")
    current = max(MIN_FOCUS_MINUTES, min(MAX_FOCUS_MINUTES, default_minutes))
    eligible = []
    for event in session_history or ():
        kind = event.get("activity_kind") or event.get("activity_type")
        if kind not in _DEEP_WORK or (activity_kind and kind != activity_kind):
            continue
        planned = event.get("planned_minutes")
        if not isinstance(planned, int) or isinstance(planned, bool) or planned <= 0:
            continue
        reason = str(event.get("interruption_reason") or "").strip().lower()
        if reason in _EXEMPT_INTERRUPTION_REASONS:
            continue
        status = str(event.get("status") or event.get("type") or "").lower()
        actual = event.get("actual_focused_minutes", event.get("actual_minutes"))
        actual = actual if isinstance(actual, int) and not isinstance(actual, bool) and actual >= 0 else 0
        completed = status in {"completed", "session_completed"}
        early = status in {"early_stop", "session_early_stop", "abandoned"}
        skipped = status in {"skipped", "session_missed", "missed"}
        if completed and actual < planned * 0.7:
            early = True
        if not (completed or early or skipped):
            continue
        eligible.append({"planned": planned, "completed": completed and not early,
                         "abandoned": early or skipped,
                         "learning_ok": event.get("learning_check_satisfactory") is True
                         or event.get("learning_check") is True})

    result = {"minutes": current, "source": "default", "observations": len(eligible),
              "reason": "insufficient_comparable_session_evidence"}
    if len(eligible) < 5:
        return result
    long_abandoned = [row for row in eligible if row["abandoned"] and row["planned"] >= current + 10]
    short_completed = [row for row in eligible if row["completed"] and row["planned"] <= current - 5]
    if len(long_abandoned) >= 3 and len(short_completed) >= 2:
        average = sum(row["planned"] for row in short_completed) / len(short_completed)
        target = int(5 * ((average + 2.5) // 5))
        result.update(minutes=max(MIN_FOCUS_MINUTES, min(current, target)), source="observed_behavior",
                      reason="repeated_long_blocks_skipped_or_abandoned")
    elif all(row["completed"] and row["learning_ok"] for row in eligible):
        result.update(minutes=min(MAX_FOCUS_MINUTES, current + 5), source="observed_behavior",
                      reason="completed_blocks_with_satisfactory_learning_checks")
    return result


def subject_batch_limits(available_minutes: int, *, overrides: bool = False) -> dict:
    """Return soft daily batching targets; callers retain deadline overrides."""
    if not isinstance(available_minutes, int) or isinstance(available_minutes, bool) or available_minutes < 0:
        raise ValueError("available_minutes must be a nonnegative integer")
    if available_minutes <= 60:
        count = 2
    elif available_minutes <= 150:
        count = 3
    else:
        count = 4
    return {
        "max_subjects": None if overrides else count,
        "contiguous_minutes": None if overrides else 90,
        "overlong_day_warning": available_minutes > 360,
        "overridden": bool(overrides),
        "reason": "urgent_or_mandatory_work_override" if overrides else "soft_batching_target",
    }


def review_budget_for_day(
    *,
    phase: str | None,
    available_minutes: int,
    due_review_minutes: int,
    unfinished_new_minutes: int | None = None,
    exam_relevance: float | None = None,
    enable_phase_caps: bool = True,
) -> dict:
    """Allocate a review ceiling while reserving known due work first.

    ``available_minutes`` must be the real minutes remaining after fixed work.
    Due workload is supplied by the authoritative review queue and is never
    reclassified as optional or deleted. The returned optional amount can only
    use spare capacity within the phase cap and after unfinished new work.
    """
    for name, value in (("available_minutes", available_minutes), ("due_review_minutes", due_review_minutes)):
        if not isinstance(value, int) or isinstance(value, bool) or value < 0:
            raise ValueError(f"{name} must be a nonnegative integer")
    if unfinished_new_minutes is not None and (
        not isinstance(unfinished_new_minutes, int) or isinstance(unfinished_new_minutes, bool)
        or unfinished_new_minutes < 0
    ):
        raise ValueError("unfinished_new_minutes must be a nonnegative integer or None")
    if exam_relevance is not None and (not isfinite(exam_relevance) or not 0 <= exam_relevance <= 1):
        raise ValueError("exam_relevance must be between 0 and 1")

    known_phase = str(phase or "").upper()
    share = REVIEW_SHARE_BY_PHASE.get(known_phase, DEFAULT_REVIEW_SHARE) if enable_phase_caps else DEFAULT_REVIEW_SHARE
    reason = "phase_cap" if enable_phase_caps and known_phase in REVIEW_SHARE_BY_PHASE else "bounded_default_cap"
    if unfinished_new_minutes is None:
        # Unknown syllabus status must not be interpreted as complete.
        optional_ceiling = 0
        reason += "+new_work_status_unknown"
    else:
        cap = int(available_minutes * share)
        if enable_phase_caps and share > DEFAULT_REVIEW_SHARE and exam_relevance is not None:
            baseline = int(available_minutes * DEFAULT_REVIEW_SHARE)
            cap = baseline + int((cap - baseline) * exam_relevance)
            reason += "+exam_relevance"
    due_reserved = min(available_minutes, due_review_minutes)
    if unfinished_new_minutes is not None:
        optional_ceiling = min(max(0, cap - due_reserved),
                               max(0, available_minutes - due_reserved - unfinished_new_minutes))
    optional = min(optional_ceiling, max(0, available_minutes - due_reserved))
    return {
        "budget_minutes": due_reserved + optional,
        "due_review_minutes": due_reserved,
        "due_review_shortfall_minutes": max(0, due_review_minutes - due_reserved),
        "optional_review_minutes": optional,
        "reason": reason,
    }


def practising_recall_candidates(
    views,
    *,
    at: datetime,
    due_skill_ids=(),
    min_gap_days: int = 3,
    limit: int | None = None,
) -> list[str]:
    """Filter eligible low-stakes recall candidates without changing their state.

    Only explicit PRACTISING views with a known independent attempt timestamp
    are eligible. Due/proven/new/unknown records stay under their normal path.
    Results are oldest-attempt-first with stable skill-ID ties.
    """
    if at.tzinfo is None:
        raise ValueError("at must be timezone-aware")
    if not isinstance(min_gap_days, int) or isinstance(min_gap_days, bool) or min_gap_days < 1:
        raise ValueError("min_gap_days must be a positive integer")
    if limit is not None and (not isinstance(limit, int) or isinstance(limit, bool) or limit < 0):
        raise ValueError("limit must be a nonnegative integer or None")
    due = set(due_skill_ids or ())
    now = at
    eligible = []
    for skill, raw in (views or {}).items():
        if skill in due:
            continue
        row = raw if isinstance(raw, dict) else vars(raw)
        status = str(row.get("status", "")).upper()
        if status != "PRACTISING":
            continue
        stamp = row.get("last_independent_at")
        if isinstance(stamp, str):
            try:
                stamp = datetime.fromisoformat(stamp)
            except ValueError:
                continue
        if not isinstance(stamp, datetime) or stamp.tzinfo is None:
            continue
        if stamp > now or now - stamp < timedelta(days=min_gap_days):
            continue
        eligible.append((stamp, str(skill)))
    eligible.sort(key=lambda pair: (pair[0], pair[1]))
    skills = [skill for _, skill in eligible]
    return skills if limit is None else skills[:limit]
