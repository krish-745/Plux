import pytest

from experiments.prototype_1.event_store import Store
from experiments.prototype_1.graph import KnowledgeGraph
from experiments.prototype_1.orchestrator import Buddy
from experiments.prototype_1.rules import REAL_RULES
from experiments.prototype_1.schemas import Calibration, StudentProfile
from experiments.prototype_1.verify import verify_plan


def _course(code, semester, *, prereqs=(), offerings=None):
    return {
        "code": code, "title": code, "semester": semester, "credits": 3,
        "course_type": "Core", "semester_offered": "Odd" if semester % 2 else "Even",
        "prereqs": list(prereqs), "offered_semesters": offerings,
    }


def _planner(courses, **profile_fields):
    kg = KnowledgeGraph({
        "programme": "Engineering", "courses": courses, "micro": [], "resources": [],
        "milestones": [], "goals": [{"id": "goal", "name": "Goal", "targets": {}, "weights": {}, "milestones": []}],
    })
    profile = StudentProfile(**{
        "student_id": "student", "programme": "Engineering", "year": 3, "cgpa": 7,
        "current_semester": 5, "goal_id": "goal", **profile_fields,
    })
    store = Store(kg, Calibration())
    store.reset_all([profile.model_dump()])
    return Buddy(store, rules=REAL_RULES), profile


def test_summer_repeat_takes_priority_over_regular_repeat(tmp_path):
    planner, profile = _planner([
        _course("BACKLOG", 4), _course("DEPENDENT", 5, prereqs=("BACKLOG",)),
        _course("FOLLOW_ON", 6, prereqs=("DEPENDENT",)), _course("UNRELATED", 5),
    ], failed_courses={"BACKLOG": 4}, summer_recovery={4: {"BACKLOG": "repeat"}})
    planner.initial_plan(profile.student_id)
    plan = planner.store.latest_plan(profile.student_id)[1]
    recovery = plan["programme"]["backlog_recovery"]
    assert plan["semesters"] == {"5": ["DEPENDENT", "UNRELATED"], "6": ["FOLLOW_ON"], "7": [], "8": []}
    assert recovery["summer"] == {"BACKLOG": 4}
    assert recovery["regular"] == {}
    assert recovery["conditional_courses"] == {"DEPENDENT": ["BACKLOG"], "FOLLOW_ON": ["BACKLOG"]}
    assert "BACKLOG" not in planner.store.profile(profile.student_id).completed_courses

    violations = verify_plan(
        {"semesters": plan["semesters"]}, profile, planner.kg, {}, planner.rules,
    )
    assert "DEPENDENT in semester 5 needs BACKLOG first" in violations

    from experiments.prototype_1.full_run import report_student

    report_student(planner.kg, planner.store, profile.student_id, tmp_path, weeks=0, notes=[])
    report = (tmp_path / "student_semester_plan.md").read_text()
    assert "BACKLOG repeats in summer after semester 4" in report
    assert "DEPENDENT requires a pass in BACKLOG" in report


def test_regular_repeat_at_plus_two_and_pass_unlocks_deferred_core():
    planner, profile = _planner([
        _course("FIRST_YEAR", 2, offerings=[6]),
        _course("THIRD_YEAR", 5, offerings=[5, 7]),
    ], failed_courses={"FIRST_YEAR": 4}, summer_recovery={4: {"FIRST_YEAR": "supplementary_exam"}})
    planner.initial_plan(profile.student_id)
    _, plan = planner.store.latest_plan(profile.student_id)
    assert plan["semesters"] == {"5": [], "6": ["FIRST_YEAR"], "7": ["THIRD_YEAR"], "8": []}
    assert plan["programme"]["backlog_recovery"]["summer"] == {}
    assert plan["programme"]["backlog_recovery"]["regular"] == {"FIRST_YEAR": 6}

    cleared = profile.model_copy(update={"current_semester": 7, "completed_courses": {"FIRST_YEAR": 0.4}})
    planner.store.update_profile(cleared)
    planner.initial_plan(profile.student_id)
    _, updated = planner.store.latest_plan(profile.student_id)
    assert updated["semesters"] == {"7": ["THIRD_YEAR"], "8": []}
    assert "backlog_recovery" not in updated["programme"]


def test_backlog_cap_exemption_requires_approval_for_the_repeat_semester():
    courses = [
        dict(_course("BACKLOG", 4), weekly_workload_hrs=4),
        dict(_course("CORE", 6), credits=27, weekly_workload_hrs=30),
    ]
    planner, profile = _planner(
        courses, current_semester=6, failed_courses={"BACKLOG": 4},
        approved_backlog_cap_exemptions={6: {"BACKLOG"}},
    )
    planner.initial_plan(profile.student_id)
    _, plan = planner.store.latest_plan(profile.student_id)
    assert set(plan["semesters"]["6"]) == {"BACKLOG", "CORE"}
    assert verify_plan(plan, profile, planner.kg, {}, planner.rules) == []

    wrong_term = profile.model_copy(update={"approved_backlog_cap_exemptions": {8: {"BACKLOG"}}})
    violations = verify_plan(plan, wrong_term, planner.kg, {}, planner.rules)
    assert any("over the cap of 28" in violation for violation in violations)
    assert any("over the cap of 32" in violation for violation in violations)


@pytest.mark.parametrize("offerings", [[], [6]])
def test_no_offering_at_plus_two_keeps_backlog_and_dependents_unplaced(offerings):
    planner, profile = _planner([
        _course("BACKLOG", 3, offerings=offerings), _course("DEPENDENT", 4, prereqs=("BACKLOG",)),
    ], current_semester=4, failed_courses={"BACKLOG": 3})
    planner.initial_plan(profile.student_id)
    _, plan = planner.store.latest_plan(profile.student_id)
    assert plan["programme"]["not_placed"] == {
        "BACKLOG": "no available summer repeat or regular repeat in semester 5",
        "DEPENDENT": "blocked by unscheduled backlog: BACKLOG",
    }
    recovery = plan["programme"]["backlog_recovery"]
    assert recovery["regular"] == {"BACKLOG": None}
    assert recovery["summer"] == {}


def test_odd_semester_failure_repeats_after_the_following_even_semester():
    planner, profile = _planner([
        _course("BACKLOG", 3), _course("DEPENDENT", 4, prereqs=("BACKLOG",)),
    ], current_semester=4, failed_courses={"BACKLOG": 3}, summer_recovery={4: {"BACKLOG": "repeat"}})
    planner.initial_plan(profile.student_id)
    _, plan = planner.store.latest_plan(profile.student_id)
    assert plan["programme"]["backlog_recovery"]["summer"] == {"BACKLOG": 4}
    assert plan["semesters"]["4"] == []
    assert plan["semesters"]["6"] == ["DEPENDENT"]


@pytest.mark.parametrize("exams, expected_summer, expected_regular", [
    ({}, {"A": 4, "B": 4, "D": 4}, {"C": 6}),
    ({"EXAM": "supplementary_exam"}, {"A": 4, "D": 4}, {"B": 6, "C": 6}),
])
def test_summer_capacity_sends_remaining_backlog_to_regular_repeat(exams, expected_summer, expected_regular):
    courses = ["A", "B", "C", "D"]
    planner, profile = _planner(
        [_course(code, 4) for code in courses[:-1]] + [_course("D", 4, offerings=[])],
        failed_courses=dict.fromkeys(courses, 4),
        summer_recovery={4: {**dict.fromkeys(courses, "repeat"), **exams}},
    )
    planner.initial_plan(profile.student_id)
    _, plan = planner.store.latest_plan(profile.student_id)
    recovery = plan["programme"]["backlog_recovery"]
    assert recovery["summer"] == expected_summer
    assert recovery["regular"] == expected_regular


def test_summer_route_can_clear_a_backlog_after_the_last_regular_semester():
    planner, profile = _planner(
        [_course("FINAL", 8)], current_semester=9, failed_courses={"FINAL": 8},
        summer_recovery={8: {"FINAL": "repeat"}},
    )
    planner.initial_plan(profile.student_id)
    _, plan = planner.store.latest_plan(profile.student_id)
    recovery = plan["programme"]["backlog_recovery"]
    assert recovery["regular"] == {}
    assert recovery["summer"] == {"FINAL": 8}
