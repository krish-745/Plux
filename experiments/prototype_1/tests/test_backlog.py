import pytest
from pydantic import ValidationError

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


def test_withdrawal_pauses_and_shifts_the_curriculum():
    from experiments.prototype_1.macro import solve_macro

    planner, profile = _planner(
        [_course("CORE", 5), _course("NEXT", 6, prereqs=("CORE",)), _course("FINAL", 8)],
        withdrawal_terms={5}, last_semester=9, academic_records={"degree_extension_approved_through": 9},
    )
    rules = {**REAL_RULES, "keep_curriculum_terms": True, "planned_load_only": True, "prefer_programme": True}
    result = solve_macro(profile, planner.kg.goals[profile.goal_id], planner.kg, {}, rules=rules)
    assert result.semesters[5] == []
    assert result.semesters[6] == ["CORE"]
    assert result.semesters[7] == ["NEXT"]
    assert result.semesters[9] == ["FINAL"]
    assert not verify_plan({"semesters": result.semesters, "programme": result.programme},
                           profile, planner.kg, {}, rules)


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


def test_approved_regular_repeat_and_pass_unlock_deferred_core():
    planner, profile = _planner([
        _course("FIRST_YEAR", 2, offerings=[6]),
        _course("THIRD_YEAR", 5, offerings=[5, 7]),
    ], failed_courses={"FIRST_YEAR": 4}, summer_recovery={4: {"FIRST_YEAR": "supplementary_exam"}},
       approved_backlog_offerings={6: {"FIRST_YEAR"}})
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


@pytest.mark.parametrize(("permission", "expected_regular", "expected_summer"), [
    ({}, None, {}),
    ({"approved_backlog_offerings": {7: {"FIRST_YEAR"}}}, 7, {}),
    ({"summer_recovery": {4: {"FIRST_YEAR": "repeat"}}}, None, {"FIRST_YEAR": 4}),
])
def test_first_year_repeat_needs_only_term_specific_permission(permission, expected_regular, expected_summer):
    planner, profile = _planner(
        [_course("FIRST_YEAR", 2, offerings=[6])], failed_courses={"FIRST_YEAR": 2},
        confirmed_summer_offerings={4: set()}, **permission,
    )
    planner.initial_plan(profile.student_id)
    _, plan = planner.store.latest_plan(profile.student_id)
    recovery = plan["programme"]["backlog_recovery"]
    assert recovery["summer"] == expected_summer
    assert recovery["regular"] == ({} if expected_summer else {"FIRST_YEAR": expected_regular})
    assert verify_plan(plan, profile, planner.kg, {}, planner.rules) == []


@pytest.mark.parametrize("approval_field", ["approved_backlog_offerings", "approved_backlog_cap_exemptions"])
def test_backlog_cap_exemption_requires_approval_for_the_repeat_semester(approval_field):
    courses = [
        dict(_course("BACKLOG", 4), weekly_workload_hrs=4),
        dict(_course("CORE", 6), credits=27, weekly_workload_hrs=30),
    ]
    planner, profile = _planner(
        courses, current_semester=6, failed_courses={"BACKLOG": 4},
        **{approval_field: {6: {"BACKLOG"}}},
    )
    planner.initial_plan(profile.student_id)
    _, plan = planner.store.latest_plan(profile.student_id)
    assert set(plan["semesters"]["6"]) == {"BACKLOG", "CORE"}
    assert verify_plan(plan, profile, planner.kg, {}, planner.rules) == []

    wrong_term = profile.model_copy(update={approval_field: {8: {"BACKLOG"}}})
    violations = verify_plan(plan, wrong_term, planner.kg, {}, planner.rules)
    assert any("over the cap of 28" in violation for violation in violations)
    assert any("over the cap of 32" in violation for violation in violations)


def test_no_confirmed_offering_keeps_backlog_and_dependents_unplaced():
    planner, profile = _planner([
        _course("BACKLOG", 3, offerings=[]), _course("DEPENDENT", 4, prereqs=("BACKLOG",)),
    ], current_semester=4, failed_courses={"BACKLOG": 3})
    planner.initial_plan(profile.student_id)
    _, plan = planner.store.latest_plan(profile.student_id)
    assert plan["programme"]["not_placed"] == {
        "BACKLOG": "no available summer recovery or confirmed regular offering",
        "DEPENDENT": "blocked by unscheduled backlog: BACKLOG",
    }
    recovery = plan["programme"]["backlog_recovery"]
    assert recovery["regular"] == {"BACKLOG": None}
    assert recovery["summer"] == {}


def test_next_confirmed_or_approved_offering_places_backlog_outside_plus_two():
    planner, profile = _planner([
        _course("BACKLOG", 4, offerings=[5]), _course("DEPENDENT", 6, prereqs=("BACKLOG",), offerings=[6]),
    ], current_semester=5, failed_courses={"BACKLOG": 4})
    planner.initial_plan(profile.student_id)
    _, plan = planner.store.latest_plan(profile.student_id)
    assert plan["programme"]["backlog_recovery"]["regular"] == {"BACKLOG": 5}
    assert plan["semesters"]["5"] == ["BACKLOG"]
    assert plan["semesters"]["6"] == ["DEPENDENT"]

    approved_planner, approved_profile = _planner([
        _course("BACKLOG", 4, offerings=[]), _course("DEPENDENT", 6, prereqs=("BACKLOG",), offerings=[6]),
    ], current_semester=5, failed_courses={"BACKLOG": 4}, approved_backlog_offerings={5: {"BACKLOG"}})
    approved_planner.initial_plan(approved_profile.student_id)
    _, approved_plan = approved_planner.store.latest_plan(approved_profile.student_id)
    assert approved_plan["programme"]["backlog_recovery"]["regular"] == {"BACKLOG": 5}
    assert approved_plan["semesters"]["5"] == ["BACKLOG"]
    assert approved_plan["semesters"]["6"] == ["DEPENDENT"]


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
    ({"EXAM": "supplementary_exam"}, {"A": 4, "D": 4}, {"B": 6, "C": 6, "EXAM": 6}),
])
def test_summer_capacity_sends_remaining_backlog_to_regular_repeat(exams, expected_summer, expected_regular):
    courses = ["A", "B", "C", "D"]
    planner, profile = _planner(
        [_course(code, 4) for code in [*courses[:-1], *exams]] + [_course("D", 4, offerings=[])],
        failed_courses=dict.fromkeys(courses, 4),
        summer_recovery={4: {**dict.fromkeys(courses, "repeat"), **exams}},
        academic_records={"attendance_debarred_courses": list(exams)},
    )
    planner.initial_plan(profile.student_id)
    _, plan = planner.store.latest_plan(profile.student_id)
    recovery = plan["programme"]["backlog_recovery"]
    assert recovery["summer"] == expected_summer
    assert recovery["supplementary"] == dict.fromkeys(exams, 4)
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


def test_failed_elective_can_be_replaced_within_same_slot():
    def _elective(code, semester, slot, *, offerings=None):
        return {
            "code": code, "title": code, "semester": semester, "credits": 3,
            "course_type": "Dept_Elective", "elective_slot": slot,
            "semester_offered": "Odd" if semester % 2 else "Even",
            "offered_semesters": offerings,
        }

    planner, profile = _planner([
        _elective("DE_FAILED", 4, "DE-I", offerings=[]),
        _elective("DE_REPLACEMENT", 4, "DE-I", offerings=[5]),
    ], current_semester=5, failed_courses={"DE_FAILED": 4})
    planner.initial_plan(profile.student_id)
    _, plan = planner.store.latest_plan(profile.student_id)
    assert plan["semesters"]["5"] == ["DE_REPLACEMENT"]
    assert plan["programme"]["slots"]["DE-I"]["course"] == "DE_REPLACEMENT"
    assert not plan["programme"]["not_placed"]
    assert "DE_FAILED" in planner.store.profile(profile.student_id).failed_courses
    assert "DE_FAILED" not in planner.store.profile(profile.student_id).completed_courses
    assert verify_plan(plan, profile, planner.kg, {}, planner.rules) == []


def test_used_supplementary_attempt_junior_batch_exam_and_confirmed_summer_offerings():
    courses = [
        dict(_course("CORE", 6), credits=24, weekly_workload_hrs=30),
        dict(_course("BACKLOG", 4, offerings=[6]), credits=3, weekly_workload_hrs=4),
        dict(_course("UNCONFIRMED_SUMMER", 4, offerings=[6]), credits=1, weekly_workload_hrs=1),
    ]
    planner, profile = _planner(
        courses, current_semester=6, failed_courses={"BACKLOG": 4, "UNCONFIRMED_SUMMER": 4},
        summer_recovery={4: {"BACKLOG": "supplementary_exam", "UNCONFIRMED_SUMMER": "repeat"}},
        used_supplementary_attempts={"BACKLOG"},
        junior_batch_exams={"BACKLOG": "exam_only"},
        confirmed_summer_offerings={4: set()},
    )
    planner.initial_plan(profile.student_id)
    _, plan = planner.store.latest_plan(profile.student_id)
    assert set(plan["semesters"]["6"]) == {"BACKLOG", "CORE", "UNCONFIRMED_SUMMER"}
    recovery = plan["programme"]["backlog_recovery"]
    assert recovery["summer"] == {}
    assert recovery["regular"] == {"BACKLOG": 6, "UNCONFIRMED_SUMMER": 6}
    assert recovery["junior_batch_exams"] == {"BACKLOG": "exam_only"}
    assert verify_plan(plan, profile, planner.kg, {}, planner.rules) == []


def test_special_backlog_cases_hod_exception_lab_eaa_and_dd_improvement():
    courses = [
        _course("FIRST_YEAR", 2, offerings=[6]),
        _course("THIRD_YEAR", 5, offerings=[5]),
        dict(_course("LAB_FAIL", 4, offerings=[6]), course_type="Lab"),
        dict(_course("EAA_FAIL", 4, offerings=[6]), course_type="EAA", credits=1),
        _course("DD_COURSE", 4, offerings=[6]),
    ]
    planner, profile = _planner(
        courses, current_semester=5, cgpa=4.8,
        failed_courses={"FIRST_YEAR": 2, "LAB_FAIL": 4, "EAA_FAIL": 4},
        completed_courses={"DD_COURSE": 0.4},
        approved_first_year_hod_exceptions={"FIRST_YEAR"},
        approved_backlog_offerings={6: {"FIRST_YEAR"}},
        approved_dd_improvements={"DD_COURSE"},
    )
    planner.initial_plan(profile.student_id)
    _, plan = planner.store.latest_plan(profile.student_id)
    assert plan["semesters"]["5"] == ["THIRD_YEAR"]
    assert set(plan["semesters"]["6"]) == {"DD_COURSE", "EAA_FAIL", "FIRST_YEAR", "LAB_FAIL"}
    assert verify_plan(plan, profile, planner.kg, {}, planner.rules) == []


@pytest.mark.parametrize("prefer_programme", [False, True])
@pytest.mark.parametrize("has_hard_conflict", [False, True])
def test_approved_dd_improvement_is_cap_exempt_and_keeps_required_courses(prefer_programme, has_hard_conflict):
    from experiments.prototype_1.macro import Request, solve_macro

    slots = {"IDE-I": "Open_Elective", "DE-I": "Dept_Elective", "HSS-I": "Open_Elective"}
    courses = [
        dict(_course("REPEAT", 4, offerings=[6]), credits=4, weekly_workload_hrs=4),
        dict(_course("CORE", 6), credits=8, weekly_workload_hrs=9),
        *[
            dict(_course(f"{slot}-{option}", 6), course_type=kind, elective_slot=slot,
                 credits=6, weekly_workload_hrs=7)
            for slot, kind in slots.items() for option in ("A", "B")
        ],
    ]
    planner, profile = _planner(
        courses, current_semester=6, last_semester=6, cgpa=4.8,
        completed_courses={"REPEAT": 0.4}, approved_dd_improvements={"REPEAT"},
    )
    if has_hard_conflict:
        planner.kg.mutex.append(("CORE", "REPEAT"))
    rules = {**REAL_RULES, "planned_load_only": True, "keep_curriculum_terms": True,
             "prefer_programme": prefer_programme}
    goal = planner.kg.goals[profile.goal_id]
    result = solve_macro(profile, goal, planner.kg, {}, [Request("REPEAT", 6)], rules)
    picks = result.programme["slots"]
    assert picks.keys() == slots.keys()
    expected = {"CORE", *(pick["course"] for pick in picks.values())}
    if has_hard_conflict:
        assert result.programme["not_placed"] == {
            "REPEAT": "The DD improvement could not fit alongside the rule that keeps CORE and REPEAT apart, compulsory course CORE.",
        }
    else:
        expected.add("REPEAT")
        assert result.programme["not_placed"] == {}
        assert sum(planner.kg.courses[code].credits for code in result.semesters[6]) == 30
        assert sum(planner.kg.courses[code].weekly_workload_hrs for code in result.semesters[6]) == 34
    assert set(result.semesters[6]) == expected
    assert verify_plan({"semesters": result.semesters, "programme": result.programme},
                       profile, planner.kg, {}, rules) == []


@pytest.mark.parametrize(("slot", "credits", "hours", "cap"), [
    (None, 29, 20, "28-credit cap in semester 6"),
    ("IDE-I", 8, 14, "32-contact-hour cap in semester 6"),
])
def test_unscheduled_curriculum_names_the_blocking_rule(slot, credits, hours, cap):
    from experiments.prototype_1.macro import solve_macro

    courses = [dict(_course("REQUIRED", 6), credits=credits, weekly_workload_hrs=hours)]
    if slot:
        courses[0].update(course_type="Open_Elective", elective_slot=slot)
        courses.append(dict(_course("CORE", 6), credits=8, weekly_workload_hrs=20))
    planner, profile = _planner(courses, current_semester=6, last_semester=6)
    rules = {**REAL_RULES, "keep_curriculum_terms": True, "planned_load_only": True, "prefer_programme": True}
    result = solve_macro(profile, planner.kg.goals[profile.goal_id], planner.kg, {}, rules=rules)
    assert result.status == "INFEASIBLE_RELAXED"
    reason = result.programme["not_placed"][slot or "REQUIRED"]
    assert "still required" in reason and cap in reason
    assert set(result.semesters[6]) == ({"CORE"} if slot else set())


def test_solver_search_limit_does_not_relax_requirements(monkeypatch):
    from experiments.prototype_1.macro import cp_model

    planner, profile = _planner([_course("CORE", 5)])
    monkeypatch.setattr(cp_model.CpSolver, "Solve", lambda *_: cp_model.UNKNOWN)
    with pytest.raises(RuntimeError, match="search limit before it could verify a schedule"):
        planner.initial_plan(profile.student_id)


def test_elective_eligibility_running_threshold_and_tentative_status():
    def _el(code, slot, course_type="Dept_Elective", **extra):
        return {
            "code": code, "title": code, "semester": 5, "credits": 3,
            "course_type": course_type, "elective_slot": slot,
            "semester_offered": "Odd", "offered_semesters": [5], **extra,
        }

    courses = [
        _el("IDE_HOME", "IDE-I", "Open_Elective", offering_department="Engineering", outside_department_only=True),
        _el("IDE_OK", "IDE-I", "Open_Elective", offering_department="Physics", outside_department_only=True, running_status="confirmed"),
        _el("DE_CANCELLED", "DE-I"),
        _el("DE_LOW_REGS", "DE-I", registrations=4),
        _el("DE_TENTATIVE", "DE-I"),
    ]
    planner, profile = _planner(
        courses, current_semester=5,
        dept_elective_offerings={"DE_CANCELLED": "cancelled", "DE_TENTATIVE": "tentative"},
    )
    planner.initial_plan(profile.student_id)
    _, plan = planner.store.latest_plan(profile.student_id)
    assert set(plan["semesters"]["5"]) == {"DE_TENTATIVE", "IDE_OK"}
    assert plan["programme"]["tentative_electives"] == ["DE_TENTATIVE"]
    assert verify_plan(plan, profile, planner.kg, {}, planner.rules) == []


def test_normal_minimum_semester_load_warns_excluding_minor_and_overload():
    from experiments.prototype_1.macro import Request, solve_macro

    courses = [
        dict(_course("CORE5", 5, offerings=[5]), credits=12),
        dict(_course("OVER5", 5, offerings=[5]), course_type="Extra", credits=4),
        dict(_course("MIN5", 5, offerings=[5]), course_type="Extra", credits=4),
    ]
    planner, profile = _planner(
        courses, current_semester=5, cgpa=8.5,
        approved_overloads={5: "OVER5"},
        approved_minor_additions={5: {"MIN5": "business-studies"}},
    )
    res = solve_macro(
        profile, planner.kg.goals[profile.goal_id], planner.kg, planner.store.planning_states(profile.student_id),
        requests=[Request("OVER5", 5), Request("MIN5", 5)], rules=REAL_RULES,
    )
    assert set(res.semesters[5]) == {"CORE5", "MIN5", "OVER5"}
    assert 5 in res.programme["load_warnings"]


def test_nptel_course_requires_internship_ide_approval():
    from experiments.prototype_1.macro import Request, solve_macro

    courses = [
        dict(_course("IDE_OPTION", 5, offerings=[5]), course_type="Open_Elective", elective_slot="IDE-I"),
        dict(_course("ONLINE", 5, offerings=[5]), course_type="Open_Elective", is_nptel=True),
    ]
    planner, profile = _planner(courses, current_semester=5)
    result = solve_macro(
        profile, planner.kg.goals[profile.goal_id], planner.kg, {},
        requests=[Request("ONLINE", 5)], rules=REAL_RULES,
    )
    assert result.semesters[5] == ["IDE_OPTION"]
    assert result.excluded["ONLINE"] == "SEM7_ONLINE_IDE_NOT_APPROVED"


@pytest.mark.parametrize(("credits", "expected"), [((4, 3.5), 2), ((4, 4), 1), ((2, 2, 2), 2)])
def test_sem7_online_ide_count_and_strict_credit_cap(credits, expected):
    from experiments.prototype_1.macro import Request, solve_macro

    courses, mapping = [], {}
    for i, credit in enumerate(credits, 1):
        slot = f"IDE-{i}"
        courses.append(dict(_course(f"CAMPUS_{i}", 7, offerings=[7, 8]), course_type="Open_Elective",
                            elective_slot=slot))
        code = f"ONLINE_{i}"
        courses.append(dict(_course(code, 7), course_type="Open_Elective", credits=credit, is_nptel=True))
        mapping[code] = slot
    planner, profile = _planner(courses, current_semester=7, approved_sem7_internship=True,
                                sem7_internship_online_electives=mapping)
    result = solve_macro(
        profile, planner.kg.goals[profile.goal_id], planner.kg, {},
        requests=[Request(code, 7) for code in mapping], rules=REAL_RULES,
    )
    selected = result.semesters[7]
    assert len(selected) == expected
    assert sum(planner.kg.courses[code].credits for code in selected) < 8
    assert verify_plan({"semesters": result.semesters}, profile, planner.kg, {}, REAL_RULES) == []
    if len(mapping) > expected:
        violations = verify_plan({"semesters": {7: list(mapping)}}, profile, planner.kg, {}, REAL_RULES)
        expected_message = "at most 2 online IDEs" if len(mapping) > 2 else "must total less than 8"
        assert any(expected_message in violation for violation in violations)


def test_sem7_internship_and_two_stage_project():
    courses = [
        dict(_course("PROJ1", 7, offerings=[6, 7]), course_type="Core"),
        dict(_course("PROJ2", 8, offerings=[8]), course_type="Core"),
        dict(_course("IDE1_INST", 7, offerings=[7]), course_type="Open_Elective", elective_slot="IDE-I"),
        dict(_course("IDE2_INST", 7, offerings=[7]), course_type="Open_Elective", elective_slot="IDE-II"),
        dict(_course("NPTEL_E1", 7, offerings=[7]), course_type="Dept_Elective", is_nptel=True, running_status="confirmed"),
        dict(_course("NPTEL_E2", 7, offerings=[7]), course_type="Dept_Elective", is_nptel=True, running_status="confirmed"),
    ]
    planner, profile = _planner(
        courses, current_semester=6,
        approved_sem7_internship=True,
        sem7_internship_online_electives={"NPTEL_E1": "IDE-I", "NPTEL_E2": "IDE-II"},
        project_stages=("PROJ1", "PROJ2"),
    )
    planner.initial_plan(profile.student_id)
    _, plan = planner.store.latest_plan(profile.student_id)
    assert set(plan["semesters"]["7"]) == {"NPTEL_E1", "NPTEL_E2"}
    assert "PROJ1" in plan["semesters"]["6"]
    assert "PROJ2" in plan["semesters"]["8"]
    assert "summer_internship" in plan["programme"]
    assert verify_plan(plan, profile, planner.kg, {}, planner.rules) == []


def test_special_degree_rules_ep_phx110_and_econ_track():
    ep_kg = KnowledgeGraph({
        "programme": "Engineering Physics",
        "courses": [
            dict(_course("OTHER_DE4", 8, offerings=[8]), course_type="Dept_Elective", elective_slot="DE-IV"),
            dict(_course("PHX110", 8, offerings=[8]), course_type="Dept_Elective", elective_slot="DE-IV"),
        ],
        "micro": [], "resources": [], "milestones": [],
        "goals": [{"id": "goal", "name": "Goal", "targets": {}, "weights": {}, "milestones": []}],
    })
    ep_profile = StudentProfile(
        student_id="ep", programme="Engineering Physics", year=4, cgpa=8.0,
        current_semester=8, goal_id="goal", curriculum_version="NEP-2020",
    )
    ep_store = Store(ep_kg, Calibration())
    ep_store.reset_all([ep_profile.model_dump()])
    ep_planner = Buddy(ep_store, rules=REAL_RULES)
    ep_planner.initial_plan("ep")
    _, ep_plan = ep_planner.store.latest_plan("ep")
    assert ep_plan["semesters"]["8"] == ["PHX110"]
    assert verify_plan(ep_plan, ep_profile, ep_kg, {}, REAL_RULES) == []

    econ_kg = KnowledgeGraph({
        "programme": "BS Economics",
        "courses": [
            dict(_course("DA1", 7, offerings=[7]), course_type="Dept_Elective", elective_slot="DE-I", specialization_track="Data Analytics"),
            dict(_course("DA2", 7, offerings=[7]), course_type="Dept_Elective", elective_slot="DE-II", specialization_track="Data Analytics"),
            dict(_course("DA3", 8, offerings=[8]), course_type="Dept_Elective", elective_slot="DE-III", specialization_track="Data Analytics"),
            dict(_course("DA4", 8, offerings=[8]), course_type="Dept_Elective", elective_slot="DE-IV", specialization_track="Data Analytics"),
            dict(_course("ET1", 7, offerings=[7]), course_type="Dept_Elective", elective_slot="DE-I", specialization_track="Economic Theories"),
        ],
        "micro": [], "resources": [], "milestones": [],
        "goals": [{"id": "goal", "name": "Goal", "targets": {}, "weights": {}, "milestones": []}],
    })
    econ_profile = StudentProfile(
        student_id="econ", programme="BS Economics", year=4, cgpa=8.0,
        current_semester=7, goal_id="goal", curriculum_version="NEP-2020",
        econ_specialization_track="Data Analytics",
    )
    econ_store = Store(econ_kg, Calibration())
    econ_store.reset_all([econ_profile.model_dump()])
    econ_planner = Buddy(econ_store, rules=REAL_RULES)
    econ_planner.initial_plan("econ")
    _, econ_plan = econ_planner.store.latest_plan("econ")
    assert set(econ_plan["semesters"]["7"] + econ_plan["semesters"]["8"]) == {"DA1", "DA2", "DA3", "DA4"}
    assert verify_plan(econ_plan, econ_profile, econ_kg, {}, REAL_RULES) == []


def test_graduation_credits_168_with_a_later_planning_horizon():
    kg = KnowledgeGraph({
        "programme": "Mathematics and Computing",
        "courses": [
            dict(_course("MNC_DONE", 1, offerings=[1]), credits=164),
            dict(_course("MNC_LAST", 10, offerings=[10]), credits=4),
            dict(_course("MNC_LATER", 12, offerings=[12]), credits=4),
        ],
        "micro": [], "resources": [], "milestones": [],
        "goals": [{"id": "goal", "name": "Goal", "targets": {}, "weights": {}, "milestones": []}],
    })
    profile = StudentProfile(
        student_id="mnc", programme="Mathematics and Computing", year=5, cgpa=7.5,
        current_semester=9, last_semester=12, goal_id="goal",
        academic_records={"degree_extension_approved_through": 12},
        completed_courses={"MNC_DONE": 0.7},
        enforce_graduation_credits=True,
    )
    store = Store(kg, Calibration())
    store.reset_all([profile.model_dump()])
    planner = Buddy(store, rules=REAL_RULES)
    planner.initial_plan("mnc")
    _, plan = planner.store.latest_plan("mnc")
    assert plan["semesters"]["10"] == ["MNC_LAST"]
    assert plan["semesters"]["12"] == ["MNC_LATER"]
    grad = plan["programme"]["graduation"]
    assert grad["required_credits"] == 168.0
    assert grad["credits_met"] is True
    assert "168" in grad["credit_discrepancy_note"]
    assert verify_plan(plan, profile, kg, {}, REAL_RULES) == []
    assert "semester 13 is beyond the permitted degree duration" in verify_plan(
        {"semesters": {13: []}}, profile, kg, {}, REAL_RULES,
    )


@pytest.mark.parametrize(("requested_term", "approved_term"), [(9, None), (11, 10), (13, 12)])
def test_planning_horizon_rejects_semesters_beyond_permission(requested_term, approved_term):
    with pytest.raises(ValidationError, match="degree extension|less than or equal to 12"):
        _planner(
            [_course("CORE", 5)], last_semester=requested_term,
            academic_records={"degree_extension_approved_through": approved_term},
        )


def test_confirmed_academic_records_pending_and_conditional_courses():
    from experiments.prototype_1.schemas import AcademicRecords

    planner, profile = _planner(
        [
            _course("SUPP_PENDING", 4, offerings=[6]),
            _course("DEPENDENT_5", 5, prereqs=("SUPP_PENDING",), offerings=[5]),
        ],
        current_semester=5,
        cgpa=4.7,
        academic_records=AcademicRecords(
            registration_cleared=False,
            add_drop_open=False,
            pending_grade_changes={"SUPP_PENDING"},
            dapc_iapc_continuation_approved=False,
            dues_cleared=False,
        ),
    )
    planner.initial_plan(profile.student_id)
    _, plan = planner.store.latest_plan(profile.student_id)
    records = plan["programme"]["academic_records"]
    assert records["conditional_courses"] == {"DEPENDENT_5": ["SUPP_PENDING"]}
    assert any("registration clearance pending" in msg for msg in records["pending"])
    assert any("DAPC recommendation and IAPC approval pending" in msg for msg in records["pending"])
    assert plan["programme"]["graduation"]["clearance_pending"] == ["dues clearance"]


def test_eaa_contact_hours_are_outside_the_weekly_cap():
    courses = [
        dict(_course("CORE", 6), credits=20, weekly_workload_hrs=30),
        dict(_course("EAA_FAIL", 4, offerings=[6]), course_type="EAA", credits=0, weekly_workload_hrs=6),
    ]
    planner, profile = _planner(courses, current_semester=6, failed_courses={"EAA_FAIL": 4})
    planner.initial_plan(profile.student_id)
    _, plan = planner.store.latest_plan(profile.student_id)
    assert set(plan["semesters"]["6"]) == {"CORE", "EAA_FAIL"}
    assert verify_plan(plan, profile, planner.kg, {}, planner.rules) == []
