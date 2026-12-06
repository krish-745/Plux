from collections import Counter
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

import pytest

from experiments.core_loop_final.core import AnswerEvent, Item
from experiments.core_loop_final.engine import CoreLoop
from experiments.core_loop_final.planner import calendar_plan, weekly
from experiments.core_loop_final.store import MemoryStore

AT = datetime(2026, 10, 12, 5, tzinfo=UTC)


@pytest.fixture
def scenario(monkeypatch, study_hours):
    courses = {"A": ("topic_a",), "B": ("topic_b",)}
    prerequisites = {}
    profile = SimpleNamespace(semester=5, hours_per_week=study_hours[0], session_minutes=25, constraints={})
    facts = SimpleNamespace(profile=profile, goals=[])
    monkeypatch.setattr(weekly.store, "facts_at", lambda *_: facts)
    monkeypatch.setattr(weekly.store, "profile_at", lambda *_: profile)
    graph = SimpleNamespace(
        course_skills=lambda course: courses.get(course, ()),
        prereqs=lambda skill: prerequisites.get(skill, ()),
        study_material=lambda skills: ({skill: [(f"{skill}-{i}", "numeric") for i in range(5)]
                                        for skill in skills}, {}),
    )
    snapshot = calendar_plan.TermSnapshot(None, 5, autumn_courses=tuple(courses))
    onboarding = SimpleNamespace(
        eng=SimpleNamespace(conn=None, kg=graph, cfg=SimpleNamespace(known_cautious=0.8)),
        semester_plan=lambda *_: {"semesters": {5: list(courses)}, "calendar_snapshot": snapshot.to_json()},
    )
    loop = CoreLoop(MemoryStore())
    loop.register_items([Item(f"{skill}-{i}", skill, f"family-{i}", "numeric", None, 5)
                         for skill in ("topic_a", "topic_b", "foundation", "blocked") for i in range(5)])
    return loop, onboarding, profile, courses, prerequisites


@pytest.fixture(params=[(8, 5), (10, 6), (6, 3)], ids=["8-to-5-hours", "10-to-6-hours", "6-to-3-hours"])
def study_hours(request):
    return request.param


def _plan_cut(scenario, study_hours, *, spare_minutes, optional=60, planning_options=None):
    loop, onboarding, *_ = scenario
    original_hours, reduced_hours = study_hours
    original_budget, reduced_budget = original_hours * 60, reduced_hours * 60
    options = weekly.WeekOptions(available_minutes_by_date={AT.date(): original_budget}, items=[
        {"id": "required", "kind": "mandatory", "minutes": reduced_budget - spare_minutes},
        {"id": "extra", "kind": "optional", "minutes": optional},
    ])
    before = loop.plan_week(onboarding, "student", AT, event_id="initial", week_options=options,
                            planning_options=planning_options)["plan"]
    at = AT + timedelta(minutes=1)
    after = loop.plan_week(onboarding, "student", at, event_id="reduce",
                           event={"type": "availability_change", "weekly_hours": reduced_hours})["plan"]
    assert before["budget_minutes"] == original_budget and after["budget_minutes"] == reduced_budget
    assert after["minutes"] <= reduced_budget and after["required_shortfall_minutes"] == 0
    return before, after


@pytest.mark.parametrize("signal", ["exam", "mastery", "backlog"])
def test_reduction_prioritizes_the_course_with_the_stronger_signal(scenario, study_hours, signal):
    loop, _, profile, *_ = scenario
    options = None
    if signal == "exam":
        options = {"assessments": [
            {"id": "later", "course_id": "A", "due_on": (AT.date() + timedelta(days=12)).isoformat(),
             "deadline_quality": "verified"},
            {"id": "sooner", "course_id": "B", "due_on": (AT.date() + timedelta(days=2)).isoformat(),
             "deadline_quality": "verified"},
        ]}
    elif signal == "mastery":
        for skill, correct in [("topic_a", True), ("topic_b", False)]:
            loop.record_answer(AnswerEvent(skill, "student", skill, f"{skill}-0", AT - timedelta(days=2),
                                           "practice", correct, correct))
    else:
        profile.constraints = {"semester_plan": {"failed_courses": {"B": 4}}}
    before, after = _plan_cut(scenario, study_hours, spare_minutes=5, planning_options=options)

    assert {block.get("skill_id") for block in before["blocks"]} >= {"topic_a", "topic_b"}
    assert [block["skill_id"] for block in after["blocks"] if "skill_id" in block] == ["topic_b"]
    weights = after["split"]["course_priority_weights"]
    assert weights["B"] > weights["A"]


def test_reduction_keeps_ready_topic_ahead_of_foundation_and_keeps_the_gate(scenario, study_hours):
    _, _, _, courses, prerequisites = scenario
    courses["A"] = ("blocked", "topic_a")
    prerequisites["blocked"] = ("foundation",)
    before, after = _plan_cut(scenario, study_hours, spare_minutes=5)

    assert any(block.get("skill_id") == "foundation" for block in before["blocks"])
    assert [block["skill_id"] for block in after["blocks"] if "skill_id" in block] == ["topic_a"]
    assert after["held"]["blocked"] == ["foundation"]
    assert any(block.get("skill_id") == "foundation" for block in after["deferred"])


def test_reduction_prioritizes_the_weaker_ready_topic_within_a_course(scenario, study_hours):
    loop, _, _, courses, _ = scenario
    courses.update(A=("topic_a", "topic_b"), B=())
    for skill, correct in [("topic_a", True), ("topic_b", False)]:
        loop.record_answer(AnswerEvent(skill, "student", skill, f"{skill}-0", AT - timedelta(days=2),
                                       "practice", correct, correct))

    _, after = _plan_cut(scenario, study_hours, spare_minutes=5)

    assert [block["skill_id"] for block in after["blocks"] if "skill_id" in block] == ["topic_b"]


def test_reduction_trims_optional_work_and_practice_depth_across_active_topics(scenario, study_hours):
    before, after = _plan_cut(scenario, study_hours, spare_minutes=40, optional=40)

    def question_counts(plan):
        questions = [block for block in plan["blocks"] if block["source"] == "kg_questions"]
        assert len({block["item_id"] for block in questions}) == len(questions)
        return Counter(block["skill_id"] for block in questions)

    assert question_counts(before) == {"topic_a": 5, "topic_b": 5}
    assert any(block["kind"] == "optional" for block in before["blocks"])
    assert question_counts(after) == {"topic_a": 4, "topic_b": 4}
    assert [item["id"] for item in after["deferred_optional"]] == ["extra"]

    loop, onboarding, *_ = scenario
    follow_up = loop.plan_week(onboarding, "student", AT + timedelta(minutes=2), event_id="follow-up")["plan"]
    assert question_counts(follow_up) == question_counts(after)


@pytest.mark.parametrize("study_hours", [(10, 6)], ids=["10-to-6-hours"])
def test_reduction_keeps_optional_work_when_the_original_workload_still_fits(scenario, study_hours):
    # The same 260 required minutes from the 8-to-5-hour practice-depth test.
    _, after = _plan_cut(scenario, study_hours, spare_minutes=100, optional=40)

    assert after["minutes"] == 350
    assert Counter(block["skill_id"] for block in after["blocks"] if block["source"] == "kg_questions") == {
        "topic_a": 5, "topic_b": 5,
    }
    assert any(block["kind"] == "optional" for block in after["blocks"])
    assert not after["deferred_optional"]
