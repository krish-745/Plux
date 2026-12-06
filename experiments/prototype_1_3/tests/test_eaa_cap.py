"""EAA contact hours sit outside the weekly cap (ported from the core loop's degree rules; step 8.3)."""

from experiments.prototype_1_3.event_store import Store
from experiments.prototype_1_3.graph import KnowledgeGraph
from experiments.prototype_1_3.orchestrator import Buddy
from experiments.prototype_1_3.rules import REAL_RULES
from experiments.prototype_1_3.schemas import Calibration, StudentProfile
from experiments.prototype_1_3.verify import verify_plan


def _course(code, semester, *, prereqs=()):
    return {
        "code": code, "title": code, "semester": semester, "credits": 3,
        "course_type": "Core", "semester_offered": "Odd" if semester % 2 else "Even",
        "prereqs": list(prereqs),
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


def test_eaa_contact_hours_are_outside_the_weekly_cap():
    courses = [
        dict(_course("CORE", 6), credits=20, weekly_workload_hrs=30),
        dict(_course("EAA_FAIL", 6), course_type="EAA", credits=0, weekly_workload_hrs=6),
    ]
    planner, profile = _planner(courses, current_semester=6)
    plan = {"semesters": {"6": ["CORE", "EAA_FAIL"]}, "programme": {}}
    assert not [v for v in verify_plan(plan, profile, planner.kg, {}, planner.rules) if "contact hours" in v]


def test_the_same_hours_on_a_core_course_do_break_the_cap():
    courses = [dict(_course("CORE", 6), credits=20, weekly_workload_hrs=30),
               dict(_course("OTHER", 6), weekly_workload_hrs=6)]
    planner, profile = _planner(courses, current_semester=6)
    plan = {"semesters": {"6": ["CORE", "OTHER"]}, "programme": {}}
    assert any("contact hours" in v for v in verify_plan(plan, profile, planner.kg, {}, planner.rules))
