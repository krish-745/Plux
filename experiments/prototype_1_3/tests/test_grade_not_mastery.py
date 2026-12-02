import pytest

from experiments.prototype_1_3 import divergence, kt_variants, macro, micro, settings
from experiments.prototype_1_3.event_store import Store
from experiments.prototype_1_3.graph import KnowledgeGraph, mock_seed
from experiments.prototype_1_3.schemas import Calibration, StudentProfile

SKILL = "micro_arrays"
DEPENDENT_SKILL = "micro_pointers"


@pytest.fixture
def store(monkeypatch):
    monkeypatch.setattr(settings, "ACTIVE", dict(settings.PRESETS["d017"]))
    seed, _ = mock_seed()
    with kt_variants.installed(kt_variants.VARIANTS["V7_floor_decay"]):
        st = Store(KnowledgeGraph(seed), Calibration())
        yield st
        st.db.close()


def add_student(store, grade):
    profile = StudentProfile(
        student_id=f"grade-{grade}",
        programme="Computer Science",
        year=2,
        cgpa=8.0,
        goal_id="GOAL_SWE",
        completed_courses={"CS101": grade},
        weekly_hours_available=20,
        current_semester=3,
        last_semester=8,
    )
    store.add_student(profile)
    return profile


@pytest.mark.parametrize("grade", [0.70, 0.701, 1.0])
def test_grade_never_gives_d017_proof_or_removes_the_check(store, grade):
    profile = add_student(store, grade)
    sid = profile.student_id
    states = store.replay(sid)
    skill = states[SKILL]
    goal = store.kg.goals[profile.goal_id]

    assert store.events(sid) == []
    assert skill.assessments_taken == 0 and skill.passed_items == [] and skill.elo_theta == 0
    assert not skill.proficiency_demonstrated and not skill.routine_unlocked
    assert skill.module_completed
    assert SKILL in macro.unmet_targets(goal, states, profile)
    week = micro.build_week(profile, goal, store.kg, states, {})
    block = next(b for b in week["blocks"] if b["micro"] == SKILL)
    assert block["reason"] == "BRIDGE_VERIFY"
    assert block["checks_left"] == 3


def test_high_grade_changes_the_prior_and_lesson_minutes(store):
    # Use a lesson with no direct skill dependency on the completed course's topics,
    # so its course-grade pacing is visible before any bridge checks are answered.
    course = store.kg.courses["CS201"]
    course.semester = 3
    course.teaches = {"micro_sets_logic": 1.0}

    def lesson(grade):
        profile = add_student(store, grade)
        states = store.planning_states(profile.student_id)
        goal = store.kg.goals[profile.goal_id]
        week = micro.build_week(profile, goal, store.kg, states, {}, current_courses=[course.code])
        block = next(b for b in week["blocks"] if b["micro"] == "micro_sets_logic")
        assert block["reason"] == "COURSE_PATH"
        return states[SKILL].predicted_mean, sum(item["minutes"] for item in block["items"])

    low_prior, low_minutes = lesson(0.6)
    high_prior, high_minutes = lesson(1.0)
    assert high_prior > low_prior
    assert high_minutes < low_minutes


@pytest.mark.parametrize("method", ["baseline", "ra4kt"])
def test_remediation_keeps_an_unassessed_prerequisite_despite_its_high_grade(store, method):
    profile = add_student(store, 1.0)
    states = store.planning_states(profile.student_id)
    assert states[SKILL].lcb_25 >= micro.MASK_BELOW
    path = micro.remediation_path(DEPENDENT_SKILL, store.kg, states, method)["path"]
    assert path == [SKILL, DEPENDENT_SKILL]


def test_grade_prior_alone_does_not_close_a_gap(store):
    profile = add_student(store, 1.0)
    states = store.planning_states(profile.student_id)
    goal = store.kg.goals[profile.goal_id]
    decisions = {divergence.key(goal.id, SKILL): divergence.A}
    assert states[SKILL].predicted_mean >= divergence.GAP_TARGET
    assert divergence.settle(decisions, goal, states) == decisions
    assert divergence.gap_paths(decisions, goal, store.kg, states)[SKILL] == [SKILL]
