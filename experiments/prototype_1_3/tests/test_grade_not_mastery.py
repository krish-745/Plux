import pytest

from experiments.prototype_1_3 import divergence, kt_variants, macro, micro, settings
from experiments.prototype_1_3.event_store import Store
from experiments.prototype_1_3.graph import KnowledgeGraph, mock_seed
from experiments.prototype_1_3.orchestrator import Buddy
from experiments.prototype_1_3.schemas import Calibration, EvidenceEvent, StudentProfile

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
def test_remediation_schedules_a_bridge_for_a_high_grade_unassessed_prerequisite(store, method):
    profile = add_student(store, 1.0)
    item = micro.bridge(DEPENDENT_SKILL, store.kg, store.state(profile.student_id, DEPENDENT_SKILL))["items"][0]["id"]
    record_result(store, profile, "diagnostic_quiz", item=item, topic=DEPENDENT_SKILL)
    states = store.planning_states(profile.student_id)
    goal = store.kg.goals[profile.goal_id]
    assert states[SKILL].assessments_taken == 0
    assert states[SKILL].lcb_25 >= micro.MASK_BELOW
    path = micro.remediation_path(DEPENDENT_SKILL, store.kg, states, method)["path"]
    assert path == [SKILL, DEPENDENT_SKILL]

    week = micro.build_week(profile, goal, store.kg, states, {DEPENDENT_SKILL: path})
    prerequisite, = [block for block in week["blocks"] if block["micro"] == SKILL]
    assert prerequisite == micro.bridge(SKILL, store.kg, states[SKILL], fresh=True)
    assert any(block["reason"] == f"REMEDIATE:{DEPENDENT_SKILL}" for block in week["blocks"])


def record_result(store, profile, signal, *, item=None, topic=SKILL):
    event = EvidenceEvent(
        event_id=0, student_id=profile.student_id, node_id=topic, signal_type=signal,
        item_id=item, raw_score=0, timestamp_days=0, expected_time_mins=15,
    )
    return store.append_event(event)[2]


@pytest.mark.parametrize("method", ["baseline", "ra4kt"])
def test_remediation_masks_high_unassessed_self_claims_without_course_credit(store, method):
    profile = add_student(store, 1.0).model_copy(update={
        "completed_courses": {}, "self_declared_skills": {SKILL: 0.85},
    })
    store.update_profile(profile)
    store.replay(profile.student_id)
    # A module can be marked complete without adding either an assessment or course credit.
    skill = record_result(store, profile, "module_completion")
    assert skill.assessments_taken == 0 and skill.lcb_25 >= micro.MASK_BELOW
    states = store.planning_states(profile.student_id)
    path = micro.remediation_path(DEPENDENT_SKILL, store.kg, states, method)["path"]
    assert SKILL not in path


def test_legacy_saved_state_recovers_course_credit_for_the_repair_bridge(store):
    profile = add_student(store, 1.0)
    sid = profile.student_id
    legacy = store.state(sid, SKILL).model_dump_json(exclude={"course_credited"})
    store.db.execute(
        "UPDATE student_skill_state SET state_json=? WHERE student_id=? AND skill_id=?",
        (legacy, sid, SKILL),
    )
    state = store.planning_states(sid)[SKILL]
    block = micro.repair_block(SKILL, store.kg, profile, state, f"REMEDIATE:{DEPENDENT_SKILL}")
    assert block["reason"] == "BRIDGE_VERIFY"


def test_grade_prior_alone_does_not_close_a_gap(store):
    profile = add_student(store, 1.0)
    states = store.planning_states(profile.student_id)
    goal = store.kg.goals[profile.goal_id]
    decisions = {divergence.key(goal.id, SKILL): divergence.A}
    assert states[SKILL].predicted_mean >= divergence.GAP_TARGET
    assert divergence.settle(decisions, goal, states) == decisions
    assert divergence.gap_paths(decisions, goal, store.kg, states)[SKILL] == [SKILL]


@pytest.mark.parametrize("restore_material", [False, True])
def test_active_gap_with_no_material_returns_to_choice_screen(store, restore_material):
    profile = add_student(store, 1.0)
    sid = profile.student_id
    buddy = Buddy(store)
    buddy.initial_plan(sid)
    previous = buddy._current(sid)
    decision = divergence.key(profile.goal_id, SKILL)
    # A previous A can survive an evidence replay that holds all earlier assessments.
    previous["decisions"][decision] = divergence.A
    store.save_plan(sid, previous, "T4_RESTORED", None, None)
    resources = store.kg.resources
    store.kg.resources = {rid: r for rid, r in resources.items() if r.micro != SKILL}
    state = store.state(sid, SKILL)
    assert state.assessments_taken == 0 and state.predicted_mean >= divergence.GAP_TARGET

    result = buddy.admin_change_rule("t3_unlock", buddy.rules["t3_unlock"], [sid])[sid]

    plan = buddy._current(sid)
    assert plan["decisions"][decision] not in (divergence.A, divergence.A_DONE)
    assert SKILL in plan["week"]["no_check_material"]
    assert not any(block["micro"] == SKILL for block in plan["week"]["blocks"])
    offer = buddy.options(sid)[SKILL]
    assert offer["A_close_gap"]["unavailable_reason"] == "NO_GAP_MATERIAL"
    assert offer["B_pivot"]["goal"]
    assert result["delta"].options[SKILL]["A_close_gap"]["unavailable_reason"] == "NO_GAP_MATERIAL"
    assert "no check or lesson material" in result["explanation"]["text"]
    with pytest.raises(ValueError, match="no check or lesson material"):
        buddy.choose_option(sid, "A", SKILL)

    again = buddy.admin_change_rule("t3_unlock", buddy.rules["t3_unlock"], [sid])[sid]
    assert not again["changed"]
    if restore_material:
        store.kg.resources = resources
        buddy.admin_change_rule("t3_unlock", buddy.rules["t3_unlock"], [sid])
        assert "unavailable_reason" not in buddy.options(sid)[SKILL]["A_close_gap"]
        buddy.choose_option(sid, "A", SKILL)
        assert buddy._current(sid)["decisions"][decision] == divergence.A
    else:
        buddy.choose_option(sid, "B", SKILL)
        assert store.profile(sid).goal_id == offer["B_pivot"]["goal"]


@pytest.mark.xfail(strict=True, reason="tech lead: does T4 need a positive result? (§6 draft)")
def test_rapid_failed_check_with_zero_passes_should_not_close_t4(store):
    profile = add_student(store, 1.0)
    completed = record_result(store, profile, "module_completion")
    item = micro.bridge(SKILL, store.kg, completed, fresh=True)["items"][0]["id"]
    state = record_result(store, profile, "diagnostic_quiz", item=item)
    assert state.assessments_taken == 1
    assert state.predicted_mean == pytest.approx(0.7811, abs=0.00005)
    assert state.consecutive_misses == 1 and state.passed_items == []
    assert not state.proficiency_demonstrated
    assert not divergence.gap_closed(state)
