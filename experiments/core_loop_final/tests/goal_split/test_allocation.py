from datetime import date

import pytest

from experiments.core_loop_final.goal_split.allocation import (
    candidate_day_shares,
    course_priority_scores,
    exam_urgency,
    project_final_cpi,
    synergy_priority_scores,
)
from experiments.core_loop_final.planning_policy import (
    AssessmentSignal,
    CourseSignal,
    PlanningPolicyOptions,
    StudentAcademicProjection,
)
from experiments.core_loop_final.planner.calendar_plan import Day


def _day(on, *, phase="NORMAL_TERM", courses=("course",)):
    return Day(on, phase, "AUTUMN", courses, False, False, None, None, None, None,
               (), (), (), False)


def _share_args():
    return dict(
        cpi=6.5,
        spi=6.4,
        floor=7.0,
        mode="PROTECTED_GROWTH",
        evidence={"academic_adjustment": 0.0, "observed_skills": 0, "mapped_skills": 0},
        preset="BALANCED",
        sprint_windows=[],
        semester=4,
    )


def test_projection_requires_verified_credit_rules_and_explains_impossible_target():
    facts = StudentAcademicProjection(
        data_quality="verified", cpi=6, target_cpi=9,
        completed_cpi_credits=100, remaining_cpi_credits=20,
        standard_weighted_cpi_rules=True, repeats_resolved=True,
    )
    result = project_final_cpi(facts)
    assert result.valid and result.feasible is False
    assert result.required_remaining_average == 24
    assert result.achievable_max_cpi == pytest.approx(6.666667)
    assert project_final_cpi(facts.model_copy(update={"data_quality": "estimated"})).valid is False


def test_day_share_adapter_preserves_shape_and_marks_unavailable_credit_fallback():
    days = [_day(date(2026, 12, 5))]
    shares, detail = candidate_day_shares(days, **_share_args())
    assert set(shares) == {date(2026, 12, 5)}
    assert 0.15 <= shares[date(2026, 12, 5)] <= 0.95
    assert detail["policy_variant"] == "adaptive"
    assert detail["adjustment_source"] == "semester_fallback"
    assert detail["credit_goal_horizon"]["projection"]["valid"] is False


def test_day_share_adapter_keeps_recovery_lock_from_reducing_academic_protection():
    days = [_day(date(2026, 12, 5), phase="NORMAL_TERM")]
    args = {**_share_args(), "mode": "RECOVERY", "active_backlogs": 1, "preset": "GOAL_SPRINT"}
    shares, detail = candidate_day_shares(days, **args)
    assert detail["goal_sprint_lock"] == "backlog_recovery"
    assert detail["applied_preset"] == "BALANCED"
    assert shares[date(2026, 12, 5)] >= 0.77


def test_personalized_exam_urgency_reuses_a_bounded_monotonic_score():
    days = [_day(date(2026, 12, 5)), _day(date(2026, 12, 6))]
    assessment = AssessmentSignal(
        id="final", days_to_exam=5, mastery=0.35, mastery_confidence=0.9,
        weightage=0.8, uncovered_minutes=240, available_minutes=180, mandatory=True,
    )
    options = PlanningPolicyOptions(
        assessments=[assessment], enable_personalized_exam_urgency=True,
    )
    farther = exam_urgency(assessment)
    nearer = exam_urgency(assessment.model_copy(update={"days_to_exam": 2}))
    ready = exam_urgency(assessment.model_copy(update={"mastery": 0.95}))
    assert 0 <= ready < farther <= 0.25
    shares, _ = candidate_day_shares(days, **_share_args(), options=options)
    assert shares[days[1].on] > shares[days[0].on]


def test_course_priorities_are_stable_and_use_confident_mastery_deadline_and_risk():
    baseline = CourseSignal(id="baseline", credits=4)
    priority = CourseSignal(
        id="priority", credits=6, mastery=0.35, mastery_confidence=0.9,
        backlog_or_repeat=True, workload_minutes=800,
        assessments=[AssessmentSignal(id="exam", due_on=date(2026, 12, 7),
                                      deadline_quality="verified", weightage=0.8)],
    )
    scores = course_priority_scores([baseline, priority], as_of=date(2026, 12, 5))
    assert scores == course_priority_scores([priority, baseline], as_of=date(2026, 12, 5))
    assert scores["priority"] > scores["baseline"]


def test_course_priority_adapter_rejects_duplicate_ids_instead_of_silently_overwriting():
    signal = CourseSignal(id="same")
    with pytest.raises(ValueError, match="IDs must be unique"):
        course_priority_scores([signal, signal], as_of=date(2026, 12, 5))


def test_synergy_requires_mapping_evidence_and_scores_by_canonical_id():
    values = [
        {"id": "unknown", "overlap_strength": None, "mapping_confidence": 0.9},
        {"id": "shared", "overlap_strength": 0.8, "mapping_confidence": 0.9,
         "mastery": 0.2, "mastery_confidence": 0.9,
         "academic_days_to_deadline": 2, "career_days_to_deadline": 30},
    ]
    scores = synergy_priority_scores(values)
    assert scores["unknown"] == 0
    assert 0 < scores["shared"] <= 1
    assert scores == synergy_priority_scores(reversed(values))
