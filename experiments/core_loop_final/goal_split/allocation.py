"""Injectable adapters for the Steps 1–4 allocation candidates.

The models and scoring rules live in ``core_loop_final.planning_policy``. This
package gives sibling experiments a stable, isolated entry point without
changing Prototype 2's default behavior or duplicating policy logic.
"""
from __future__ import annotations

from datetime import date
from typing import Iterable

from experiments.core_loop_final.planning_policy import (
    AssessmentSignal,
    CourseSignal,
    PlanningPolicyOptions,
    StudentAcademicProjection,
    SynergySignal,
    course_priorities,
    policy_day_shares,
    project_final_cpi as _project_final_cpi,
    synergy_score,
)


def candidate_day_shares(
    days,
    *,
    cpi: float | None,
    spi: float | None,
    floor: float | None,
    mode: str,
    evidence: dict,
    preset: str,
    sprint_windows,
    options: PlanningPolicyOptions | dict | None = None,
    semester: int | None = None,
    **kwargs,
) -> tuple[dict[date, float], dict]:
    """Return candidate academic shares and diagnostics in the baseline shape.

    All hard allocation locks remain delegated to the existing allocator. The
    candidate is deterministic and opt-in: callers must pass planning options
    with the relevant flags enabled. The input days and options are not mutated.
    """
    if options is not None and not isinstance(options, PlanningPolicyOptions):
        options = PlanningPolicyOptions.model_validate(options)
    args = dict(
        cpi=cpi, spi=spi, floor=floor, mode=mode,
        evidence={"academic_adjustment": 0.0, **dict(evidence)}, preset=preset,
        sprint_windows=list(sprint_windows), semester=semester, **kwargs,
    )
    if options is not None and options.enable_personalized_exam_urgency:
        known = [assessment for assessment in options.assessments
                 if assessment.days_to_exam is not None or
                 (assessment.due_on is not None and assessment.deadline_quality == "verified")]
        options = options.model_copy(update={"assessments": known, "enable_personalized_exam_urgency": bool(known)})
    variant = "adaptive"
    if options is not None and not (options.enable_credit_goal_horizon_scaling or
                                    options.enable_personalized_exam_urgency):
        variant = "baseline"
    shares, diagnostics = policy_day_shares(
        days,
        options=options,
        variant=variant,
        **args,
    )
    return shares, diagnostics


def project_final_cpi(facts: StudentAcademicProjection | dict):
    """Project CPI only when the supplied data and institution rules permit it."""
    if not isinstance(facts, StudentAcademicProjection):
        facts = StudentAcademicProjection.model_validate(facts)
    return _project_final_cpi(facts)


def course_priority_scores(
    courses: Iterable[CourseSignal | dict], *, as_of: date
) -> dict[str, float]:
    """Return stable bounded priorities keyed by course ID.

    Converting mappings at this boundary keeps adapter callers independent of
    Pydantic construction details while preserving the core policy's validation.
    """
    normalized = [
        course if isinstance(course, CourseSignal) else CourseSignal.model_validate(course)
        for course in courses
    ]
    ids = [course.id for course in normalized]
    if len(ids) != len(set(ids)):
        raise ValueError("course signal IDs must be unique")
    return course_priorities(normalized, as_of=as_of)


def synergy_priority_scores(
    signals: Iterable[SynergySignal | dict],
) -> dict[str, float]:
    """Return explainable candidate synergy benefits keyed by canonical work ID."""
    normalized = [
        signal if isinstance(signal, SynergySignal) else SynergySignal.model_validate(signal)
        for signal in signals
    ]
    ids = [signal.id for signal in normalized]
    if len(ids) != len(set(ids)):
        raise ValueError("synergy signal IDs must be unique")
    return {signal.id: synergy_score(signal) for signal in sorted(normalized, key=lambda x: x.id)}


def exam_urgency(signal: AssessmentSignal | dict) -> float:
    """Expose the same bounded urgency component used by the share and course policies."""
    from experiments.core_loop_final.planning_policy import exam_urgency as _exam_urgency

    if not isinstance(signal, AssessmentSignal):
        signal = AssessmentSignal.model_validate(signal)
    return _exam_urgency(signal)
