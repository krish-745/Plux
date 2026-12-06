from datetime import date

import pytest
from pydantic import ValidationError

from experiments.core_loop_final.planning_policy import (
    AssessmentSignal, CourseSignal, PlanningPolicyOptions, StudentAcademicProjection,
    SynergySignal, course_priorities, exam_urgency, project_final_cpi, select_course_order,
    smooth_exam_boost, synergy_score,
)


def test_credit_projection_requires_verified_rules_and_reports_infeasibility():
    facts = StudentAcademicProjection(data_quality="verified", cpi=6, target_cpi=9,
                                     completed_cpi_credits=100, remaining_cpi_credits=20,
                                     standard_weighted_cpi_rules=True, repeats_resolved=True)
    result = project_final_cpi(facts)
    assert result.valid and not result.feasible
    assert result.required_remaining_average == 24
    assert result.achievable_max_cpi == pytest.approx(6.666667)
    assert not project_final_cpi(facts.model_copy(update={"data_quality": "estimated"})).valid


def test_zero_remaining_credits_and_unresolved_repeats_are_explicit():
    facts = StudentAcademicProjection(data_quality="verified", cpi=7, target_cpi=8,
                                     completed_cpi_credits=100, remaining_cpi_credits=0,
                                     standard_weighted_cpi_rules=True, repeats_resolved=True)
    assert project_final_cpi(facts).reason == "no_remaining_cpi_credits"
    assert not project_final_cpi(facts.model_copy(update={"repeats_resolved": False})).valid


def test_cpi_projection_clamps_negative_required_average_and_rejects_zero_credits():
    facts = StudentAcademicProjection(data_quality="verified", cpi=8, target_cpi=3,
                                     completed_cpi_credits=10, remaining_cpi_credits=10,
                                     standard_weighted_cpi_rules=True, repeats_resolved=True)
    assert project_final_cpi(facts).required_remaining_average == 0
    empty = facts.model_copy(update={"completed_cpi_credits": 0, "remaining_cpi_credits": 0})
    assert project_final_cpi(empty).reason == "zero_total_cpi_credits"


def test_smooth_urgency_is_monotonic_bounded_and_personalized():
    vals = [smooth_exam_boost(None, day) for day in (14, 7, 3, 1)]
    assert vals == sorted(vals) and all(0 < value < .20 for value in vals)
    weak = AssessmentSignal(id="mid", days_to_exam=5, mastery=.3, mastery_confidence=.9,
                            weightage=.5, uncovered_minutes=300, available_minutes=100)
    ready = weak.model_copy(update={"mastery": .95})
    assert exam_urgency(weak) > exam_urgency(ready)
    assert exam_urgency(weak) <= .25
    assert smooth_exam_boost(None, 0) > smooth_exam_boost(None, 1)


def test_synergy_needs_mapping_and_rewards_relevance_readiness_and_both_deadlines():
    unknown = SynergySignal(id="topic", overlap_strength=None, mapping_confidence=.9)
    distant = SynergySignal(id="topic", overlap_strength=.8, mapping_confidence=.9, mastery=.2,
                            mastery_confidence=.8, academic_days_to_deadline=20,
                            career_days_to_deadline=60)
    imminent = distant.model_copy(update={"academic_days_to_deadline": 2})
    assert synergy_score(unknown) == 0
    assert synergy_score(imminent) > synergy_score(distant)


def test_course_order_uses_bounded_factors_and_stable_ties():
    strong = CourseSignal(id="a", credits=4, mastery=.9, mastery_confidence=1)
    weak = CourseSignal(id="b", credits=6, mastery=.4, mastery_confidence=.9,
                        backlog_or_repeat=True, workload_minutes=1200)
    scores = course_priorities([strong, weak], as_of=date(2026, 12, 5))
    assert scores["b"] > scores["a"]
    order = select_course_order([strong, weak], as_of=date(2026, 12, 5))
    assert order == ["b", "a"]


def test_course_priority_uses_verified_assessment_dates():
    soon = AssessmentSignal(id="soon", due_on=date(2026, 12, 7), deadline_quality="verified")
    later = AssessmentSignal(id="later", due_on=date(2026, 12, 15), deadline_quality="verified")
    base = CourseSignal(id="base", credits=4)
    priority = CourseSignal(id="priority", credits=4, assessments=[soon])
    distant = CourseSignal(id="distant", credits=4, assessments=[later])
    scores = course_priorities([base, priority, distant], as_of=date(2026, 12, 5))
    assert scores["priority"] > scores["distant"] > scores["base"]


def test_nested_options_validate_unique_ids_and_allow_missing_facts():
    assert PlanningPolicyOptions().assessments == []
    with pytest.raises(ValidationError):
        PlanningPolicyOptions(assessments=[AssessmentSignal(id="x"), AssessmentSignal(id="x")])
