"""Deterministic candidate policies for balancing academic and career study.

These experimental helpers consume only supplied facts. Missing or unverified
inputs are neutral and exposed in the returned diagnostics; they never call a model.
"""
from __future__ import annotations

from datetime import date
from math import exp
from typing import Literal

from pydantic import BaseModel, Field, model_validator

from experiments.core_loop_final.planner.split_allocator import day_shares as baseline_day_shares

Quality = Literal["verified", "estimated", "missing"]


class StudentAcademicProjection(BaseModel):
    """Credit facts. Simple CPI math is allowed only for verified, standard rules."""
    data_quality: Quality = "missing"
    cpi: float | None = Field(None, ge=0, le=10)
    target_cpi: float | None = Field(None, ge=0, le=10)
    completed_cpi_credits: float | None = Field(None, ge=0)
    remaining_cpi_credits: float | None = Field(None, ge=0)
    maximum_grade_point: float = Field(10, gt=0, le=10)
    standard_weighted_cpi_rules: bool = False
    repeats_resolved: bool = False


class GoalHorizon(BaseModel):
    deadline: date | None = None
    data_quality: Quality = "missing"


class AssessmentSignal(BaseModel):
    id: str = Field(min_length=1)
    course_id: str | None = None
    days_to_exam: int | None = Field(None, ge=0)
    due_on: date | None = None
    deadline_quality: Quality = "missing"
    phase: str | None = None
    weightage: float | None = Field(None, ge=0, le=1)
    mastery: float | None = Field(None, ge=0, le=1)
    mastery_confidence: float | None = Field(None, ge=0, le=1)
    uncovered_minutes: int | None = Field(None, ge=0)
    available_minutes: int | None = Field(None, ge=0)
    mandatory: bool = False


class CourseSignal(BaseModel):
    id: str = Field(min_length=1)
    credits: float | None = Field(None, ge=0)
    mastery: float | None = Field(None, ge=0, le=1)
    mastery_confidence: float | None = Field(None, ge=0, le=1)
    backlog_or_repeat: bool = False
    workload_minutes: int | None = Field(None, ge=0)
    assessments: list[AssessmentSignal] = Field(default_factory=list)


class SynergySignal(BaseModel):
    """A task/skill signal keyed by the upstream canonical work item ID."""
    id: str = Field(min_length=1)
    overlap_strength: float | None = Field(None, ge=0, le=1)
    mapping_confidence: float | None = Field(None, ge=0, le=1)
    mastery: float | None = Field(None, ge=0, le=1)
    mastery_confidence: float | None = Field(None, ge=0, le=1)
    academic_days_to_deadline: int | None = Field(None, ge=0)
    career_days_to_deadline: int | None = Field(None, ge=0)


class PlanningPolicyOptions(BaseModel):
    credits: StudentAcademicProjection | None = None
    goal: GoalHorizon | None = None
    assessments: list[AssessmentSignal] = Field(default_factory=list)
    courses: list[CourseSignal] = Field(default_factory=list)
    synergy: list[SynergySignal] = Field(default_factory=list)
    enable_credit_goal_horizon_scaling: bool = False
    enable_personalized_exam_urgency: bool = False
    enable_synergy_scoring: bool = False
    enable_adaptive_focus: bool = False
    enable_phase_review_allocation: bool = False
    enable_practising_recall: bool = False
    focus_duration_minutes: Literal[25, 45, 60] | None = None
    practising_recall_min_gap_days: int = Field(default=3, ge=1, le=30)

    @model_validator(mode="after")
    def unique_ids(self):
        for values, label in ((self.assessments, "assessment"), (self.courses, "course")):
            ids = [item.id for item in values]
            if len(ids) != len(set(ids)):
                raise ValueError(f"{label} IDs must be unique")
        return self


class CPIProjection(BaseModel):
    valid: bool
    reason: str
    current_cpi: float | None = None
    target_cpi: float | None = None
    required_remaining_average: float | None = None
    achievable_max_cpi: float | None = None
    achievable_min_cpi: float | None = None
    feasible: bool | None = None


def project_final_cpi(facts: StudentAcademicProjection) -> CPIProjection:
    """Project CPI under the simple credit-weighted rule, declining unsafe claims."""
    if facts.data_quality != "verified":
        return CPIProjection(valid=False, reason="credit_data_not_verified", current_cpi=facts.cpi,
                             target_cpi=facts.target_cpi)
    if not facts.standard_weighted_cpi_rules or not facts.repeats_resolved:
        return CPIProjection(valid=False, reason="institution_rules_or_repeats_unresolved",
                             current_cpi=facts.cpi, target_cpi=facts.target_cpi)
    vals = (facts.cpi, facts.target_cpi, facts.completed_cpi_credits, facts.remaining_cpi_credits)
    if any(value is None for value in vals):
        return CPIProjection(valid=False, reason="required_grade_or_credit_missing",
                             current_cpi=facts.cpi, target_cpi=facts.target_cpi)
    cpi, target, done, left = vals
    assert cpi is not None and target is not None and done is not None and left is not None
    total = done + left
    if cpi > facts.maximum_grade_point:
        return CPIProjection(valid=False, reason="current_cpi_outside_grade_scale", current_cpi=cpi,
                             target_cpi=target)
    if total == 0:
        return CPIProjection(valid=False, reason="zero_total_cpi_credits", current_cpi=cpi,
                             target_cpi=target)
    if left == 0:
        return CPIProjection(valid=True, reason="no_remaining_cpi_credits", current_cpi=cpi,
                             target_cpi=target, achievable_max_cpi=cpi, achievable_min_cpi=cpi,
                             required_remaining_average=None, feasible=(target <= cpi))
    needed = max(0.0, (target * total - cpi * done) / left)
    max_final = (cpi * done + facts.maximum_grade_point * left) / total
    min_final = (cpi * done) / total
    return CPIProjection(valid=True, reason="projected", current_cpi=cpi, target_cpi=target,
                         required_remaining_average=round(needed, 6),
                         achievable_max_cpi=round(max_final, 6),
                         achievable_min_cpi=round(min_final, 6),
                         feasible=(needed <= facts.maximum_grade_point))


def smooth_exam_boost(phase: str | None, days_to_exam: int | None) -> float:
    """Time-only candidate: 0.20*exp(-d/5) through days 1–14; 0.25 in exam window."""
    if phase == "EXAM_WINDOW":
        return 0.25
    if days_to_exam is None or not 0 <= days_to_exam <= 14:
        return 0.0
    return 0.20 * exp(-days_to_exam / 5)


def exam_urgency(signal: AssessmentSignal) -> float:
    """Bounded personalized urgency; absent evidence leaves the neutral time signal."""
    time = smooth_exam_boost(signal.phase, signal.days_to_exam)
    readiness_gap = 0.5
    if signal.mastery is not None and signal.mastery_confidence is not None:
        effective_mastery = 0.5 + signal.mastery_confidence * (signal.mastery - 0.5)
        readiness_gap = 1 - effective_mastery
    importance = 1.0 if signal.weightage is None else 0.5 + signal.weightage
    workload = 1.0
    if signal.uncovered_minutes is not None and signal.available_minutes is not None:
        workload = 0.5 + 0.5 * min(1.0, signal.uncovered_minutes / max(1, signal.available_minutes))
    mandatory = 1.1 if signal.mandatory else 1.0
    return round(min(0.25, time * readiness_gap * importance * workload * mandatory), 6)


def synergy_score(signal: SynergySignal) -> float:
    """A benefit-only score requiring evidence for actual cross-domain overlap."""
    if signal.overlap_strength is None or signal.mapping_confidence is None:
        return 0.0
    mastery_gap = 0.5
    if signal.mastery is not None and signal.mastery_confidence is not None:
        mastery_gap = 1 - (0.5 + signal.mastery_confidence * (signal.mastery - 0.5))
    urgency = 0.5
    known = [d for d in (signal.academic_days_to_deadline, signal.career_days_to_deadline) if d is not None]
    if known:
        urgency = 0.5 + 0.5 * max((exp(-d / 14) if d >= 0 else 0.0) for d in known)
    return round(signal.overlap_strength * signal.mapping_confidence * mastery_gap * urgency, 6)


def _course_score(course: CourseSignal, as_of: date) -> float:
    # Unknown credits/mastery/weightage remain neutral. All factors are bounded.
    credits = 1.0 if course.credits is None else max(0.25, min(2.5, course.credits / 4))
    mastery_gap = 1.0
    if course.mastery is not None and course.mastery_confidence is not None:
        effective_mastery = 0.5 + course.mastery_confidence * (course.mastery - 0.5)
        mastery_gap = 1 + 0.75 * (1 - effective_mastery)
    assessment_urgencies = []
    for assessment in course.assessments:
        if assessment.due_on is not None and assessment.deadline_quality == "verified":
            days = (assessment.due_on - as_of).days
            if days < 0:
                continue
            assessment = assessment.model_copy(update={"days_to_exam": days, "phase": None})
        assessment_urgencies.append(exam_urgency(assessment))
    urgency = max((1 + 2 * value for value in assessment_urgencies), default=1.0)
    risk = 1.5 if course.backlog_or_repeat else 1.0
    # Remaining workload affects useful capacity, capped to avoid dominating priority.
    workload = 1.0 if course.workload_minutes is None else min(1.25, 0.75 + course.workload_minutes / 1200)
    return round(min(12.0, credits * mastery_gap * urgency * risk * workload), 6)


def course_priorities(courses: list[CourseSignal], *, as_of: date) -> dict[str, float]:
    """Stable bounded priority per active course (candidate vs equal round-robin)."""
    return {course.id: _course_score(course, as_of) for course in sorted(courses, key=lambda c: c.id)}


def select_course_order(courses: list[CourseSignal], *, as_of: date) -> list[str]:
    """Stable ranked tie-break order; weighted shares come from course_priorities."""
    scores = course_priorities(courses, as_of=as_of)
    return sorted(scores, key=lambda course_id: (-scores[course_id], course_id))


def focus_duration_for(session_history, *, default_minutes: int = 45,
                       preference: int | None = None) -> dict:
    """Recommend a bounded deep-work block from comparable, non-exempt observations.

    A stated preference wins. Behavior changes require repeated evidence; one-off
    interruptions are excluded, and longer blocks grow only with satisfactory checks.
    """
    if preference is not None:
        return {"minutes": preference, "source": "student_preference", "observations": 0,
                "reason": "explicit_focus_preference"}
    eligible = []
    excluded_reasons = {"illness", "availability_change", "lecture", "device", "network", "conflict"}
    for event in session_history or ():
        kind = event.get("activity_kind") or event.get("activity_type")
        planned = event.get("planned_minutes")
        status = event.get("status") or event.get("type")
        status = str(status).lower()
        interruption = str(event.get("interruption_reason") or "").lower()
        if kind not in {"deep_work", "problem_solving", "reading", "coursework"}:
            continue
        if interruption in excluded_reasons or not isinstance(planned, int) or planned <= 0:
            continue
        actual = event.get("actual_focused_minutes", event.get("actual_minutes"))
        actual = actual if isinstance(actual, int) and actual >= 0 else 0
        completed = status in {"completed", "session_completed"}
        early = status in {"early_stop", "session_early_stop", "abandoned"} or (completed and actual < planned * 0.7)
        skipped = status in {"skipped", "session_missed", "missed"}
        if not (completed or early or skipped):
            continue
        eligible.append({"planned": planned, "actual": actual, "completed": completed and not early,
                         "abandoned": early or skipped,
                         "learning_ok": event.get("learning_check_satisfactory") is True
                         or event.get("learning_check") is True})
    current = max(20, min(90, int(default_minutes)))
    result = {"minutes": current, "source": "default", "observations": len(eligible),
              "reason": "insufficient_comparable_session_evidence"}
    if len(eligible) < 5:
        return result
    long_abandoned = [row for row in eligible if row["abandoned"] and row["planned"] >= current + 10]
    short_completed = [row for row in eligible if row["completed"] and row["planned"] <= current - 5]
    if len(long_abandoned) >= 3 and len(short_completed) >= 2:
        target = round((sum(row["planned"] for row in short_completed) / len(short_completed)) / 5) * 5
        result.update(minutes=max(20, min(current, target)), source="observed_behavior",
                      reason="repeated_long_blocks_skipped_or_abandoned")
    elif len(eligible) >= 5 and all(row["completed"] and row["learning_ok"] for row in eligible):
        result.update(minutes=min(90, current + 5), source="observed_behavior",
                      reason="completed_blocks_with_satisfactory_learning_checks")
    return result


def _semester_leverage(semester: int | None) -> float | None:
    return None if semester is None else max(0.40, 1 - 0.085 * (semester - 1))


def _credit_adjustment(facts: StudentAcademicProjection | None, goal: GoalHorizon | None, at: date | None) -> tuple[float, dict]:
    projection = project_final_cpi(facts) if facts else CPIProjection(valid=False, reason="credit_data_missing")
    if not projection.valid or facts is None or facts.cpi is None or facts.target_cpi is None:
        return 0.0, {"projection": projection.model_dump(), "credit_signal": 0.0, "goal_urgency": 0.0}
    total = (facts.completed_cpi_credits or 0) + (facts.remaining_cpi_credits or 0)
    fraction = facts.remaining_cpi_credits / total if total else 0.0
    gap = max(0.0, facts.target_cpi - facts.cpi)
    feasibility = 1.0 if projection.feasible else min(1.0, (facts.maximum_grade_point - facts.cpi) / max(0.01, gap))
    urgency = 0.0
    if goal and goal.deadline and goal.data_quality == "verified" and at:
        days = max(0, (goal.deadline - at).days)
        urgency = exp(-days / 180) if days >= 0 else 0.0
    # Small bounded candidate; no invented deadline and modest influence near graduation.
    credit_signal = fraction * min(0.18, gap * 0.12) * max(0.4, feasibility)
    adjustment = max(-0.05, min(0.05, credit_signal * (1 - 0.25 * urgency)))
    return adjustment, {"projection": projection.model_dump(), "credit_signal": round(credit_signal, 6),
                        "remaining_credit_fraction": round(fraction, 6), "goal_urgency": round(urgency, 6),
                        "applied_adjustment": round(adjustment, 6)}


def policy_day_shares(days, *, cpi, spi, floor, mode, evidence, preset, sprint_windows,
                      options: PlanningPolicyOptions | None = None,
                      variant: Literal["baseline", "semester", "adaptive"] = "baseline",
                      **kwargs):
    """Compare baselines and the candidate while delegating existing hard locks."""
    kwargs = dict(kwargs)
    semester = kwargs.pop("semester", None)
    shares, diagnostics = baseline_day_shares(days, cpi=cpi, spi=spi, floor=floor, mode=mode,
                                               evidence=evidence, preset=preset,
                                               sprint_windows=sprint_windows, **kwargs)
    if variant == "baseline":
        diagnostics.update({"policy_variant": variant, "experimental_adjustment": 0.0})
        return shares, diagnostics
    if variant == "semester":
        factor = _semester_leverage(semester)
        candidate = (factor if factor is not None else 1.0) * min(0.18, max(0.0, (floor - cpi) * 0.12)) if cpi is not None and floor is not None else 0.0
        legacy = min(0.15, max(0.0, (floor - cpi) * 0.10)) if cpi is not None and floor is not None else 0.0
        adjustment = candidate - legacy
        source = "semester" if factor is not None else "semester_missing_unscaled_fallback"
    else:
        use_credit_policy = bool(options and options.enable_credit_goal_horizon_scaling)
        candidate, breakdown = _credit_adjustment(options.credits if use_credit_policy else None,
                                                  options.goal if use_credit_policy else None,
                                                  min((day.on for day in days), default=None))
        diagnostics["credit_goal_horizon"] = breakdown
        # Only fall back to semester leverage when no valid projection is present.
        if not breakdown["projection"]["valid"]:
            factor = _semester_leverage(semester)
            candidate = factor * min(0.18, max(0.0, (floor - cpi) * 0.12)) if factor is not None and cpi is not None and floor is not None else 0.0
            source = "semester_fallback" if factor is not None else "neutral_missing_credit_and_semester"
        else:
            source = "credit_goal_horizon"
        legacy = min(0.15, max(0.0, (floor - cpi) * 0.10)) if cpi is not None and floor is not None else 0.0
        adjustment = candidate - legacy
        exam_signals = options.assessments if options and options.enable_personalized_exam_urgency else []
        diagnostics["personalized_exam_enabled"] = bool(exam_signals)
    diagnostics.update({"policy_variant": variant, "experimental_adjustment": round(adjustment, 6), "adjustment_source": source})
    # Apply a candidate only to discretionary days and clamp to existing share bounds.
    first_day = min((day.on for day in days), default=None)
    for day in days:
        if day.courses and day.on in shares:
            delta = adjustment
            if variant == "adaptive":
                # Replace the inherited phase step with a smooth, assessment-specific signal.
                legacy_exam = 0.20 if day.phase == "EXAM_WINDOW" else 0.10 if day.phase in ("PRE_EXAM_WEEK", "SUMMER_EXAM_PREP", "PROJECT_ASSESSMENT") else 0.0
                if options and options.enable_personalized_exam_urgency and first_day is not None:
                    candidates = []
                    for signal in options.assessments:
                        if signal.due_on is not None and signal.deadline_quality == "verified":
                            remaining = (signal.due_on - day.on).days
                        else:
                            remaining = None if signal.days_to_exam is None else signal.days_to_exam - (day.on - first_day).days
                        if remaining is not None and remaining < 0:
                            continue
                        phase = "EXAM_WINDOW" if remaining == 0 and signal.phase == "EXAM_WINDOW" else None
                        adjusted_signal = signal.model_copy(update={"days_to_exam": remaining, "phase": phase})
                        candidates.append(exam_urgency(adjusted_signal))
                    new_exam = max(candidates, default=0.0)
                    delta += max(candidates, default=0.0) - legacy_exam
            # A safety lock can preserve or increase study protection, never be lowered by an experiment.
            if diagnostics.get("goal_sprint_lock") is not None:
                delta = max(0.0, delta)
            shares[day.on] = round(min(0.95, max(0.15, shares[day.on] + delta)), 4)
            if kwargs.get("minor_academic_focus"):
                shares[day.on] = max(0.65, shares[day.on])
    return shares, diagnostics
