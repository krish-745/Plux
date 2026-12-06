"""Exercise the public planner API against the imported curriculum and real CP-SAT."""

from datetime import timedelta
from types import SimpleNamespace

import pytest

from experiments.core_loop_final.planner.engine import Engine
from experiments.core_loop_final.planner.onboarding import Onboarding
from experiments.core_loop_final.planner.prior import CourseGrade
from experiments.core_loop_final.planner import store
from experiments.core_loop_final.planner.semester import SemesterConstraints, recommend_minors
from experiments.core_loop_final.tests.planner.conftest import T0, save_facts_with_first_year_passes


@pytest.mark.parametrize("approved_through", [None, 9])
def test_approved_withdrawal_shifts_the_public_semester_plan(pg, approved_through):
    student = Onboarding(Engine(pg))
    leave = {"start_semester": 5, "end_semester": 5, "approved_by": "Institute authority"}
    save_facts_with_first_year_passes(student, pg, "s", T0, programme="cse", semester=5, constraints={
        "semester_plan": {
            "approved_withdrawals": [leave],
            "academic_records": {"degree_extension_approved_through": approved_through},
        },
    })
    plan = student.semester_plan("s", T0)
    assert plan["current_registration"]["status"] == "approved_withdrawal"
    assert plan["semesters"][5] == []
    assert "CSX19" in plan["semesters"][6]
    assert "CSX66" in plan["semesters"][8]
    assert plan["temporary_withdrawal"]["planned_final_semester"] == (approved_through or 8)
    assert plan["degree_duration"]["extension_needs_confirmation"] == (approved_through is None)
    if approved_through:
        assert "CSX67" in plan["semesters"][9]
    else:
        assert 9 not in plan["semesters"]


def test_additional_withdrawal_requires_a_recorded_approver():
    first = {"start_semester": 3, "end_semester": 3, "approved_by": "Institute authority"}
    extra = {"start_semester": 6, "end_semester": 6, "approved_by": " "}
    with pytest.raises(ValueError, match="recorded approving authority"):
        SemesterConstraints(approved_withdrawals=[first, extra])
    extra["approved_by"] = "Institute authority"
    assert SemesterConstraints(approved_withdrawals=[first, extra]).withdrawal_terms == {3, 6}


@pytest.mark.parametrize(("programme", "stage_one", "stage_two"), [
    ("cse", "CSX66", "CSX67"), ("aids", "CSX66", "CSX67"),
    ("econ", "HSX66", "HSX78"), ("me", "MEX60", "MEX61"),
])
def test_project_order_comes_from_the_programme_curriculum(pg, programme, stage_one, stage_two):
    student = Onboarding(Engine(pg))
    save_facts_with_first_year_passes(student, pg, "s", T0, programme=programme, semester=8, constraints={
        "semester_plan": {
            "failed_courses": {stage_one: 7},
            "approved_backlog_offerings": {8: [stage_one]},
            "unregistered_semesters": [8],
        },
    })
    plan = student.semester_plan("s", T0, placements={stage_two: 8})
    assert stage_one in plan["semesters"][8]
    assert stage_two not in plan["semesters"][8]
    assert stage_two in plan["programme"]["not_placed"]

    passed = T0 + timedelta(days=1)
    student.save_facts("s", passed, constraints={"semester_plan": {"unregistered_semesters": [8]}})
    missing = student.semester_plan("s", passed)
    assert stage_one not in missing["assumed_passes"]
    assert stage_two not in missing["semesters"][8]

    passed += timedelta(days=1)
    student.save_facts("s", passed, constraints={"semester_plan": {
        "failed_courses": {stage_one: 7}, "passed_courses": [stage_one], "unregistered_semesters": [8],
    }})
    assert stage_two in student.semester_plan("s", passed)["semesters"][8]


def test_missing_first_year_results_hold_third_year_until_recorded(pg):
    student = Onboarding(Engine(pg))
    student.save_facts("s", T0, programme="cse", semester=5, constraints={
        "semester_plan": {"registered_courses": {5: ["CSX19"]}},
    })
    blocked = student.semester_plan("s", T0, placements={"CSX19": 5})
    clearance = blocked["first_year_clearance"]
    assert "MAX02" in clearance["outstanding_first_year_courses"]
    assert "MAX02" not in blocked["assumed_passes"]
    assert clearance["registered_courses_to_review"] == {"CSX19": 5}
    assert not blocked["semesters"][5]
    assert "CSX66" not in blocked["semesters"][7]

    later = T0 + timedelta(days=1)
    save_facts_with_first_year_passes(student, pg, "s", later, programme="cse", semester=5)
    cleared = student.semester_plan("s", later)
    assert "first_year_clearance" not in cleared
    assert cleared["semesters"][5] == ["CSX19"]


def test_published_ide_permission_overrides_an_incorrect_slot_option(pg):
    pg.execute("CREATE TEMP TABLE kg_programme_slots AS SELECT * FROM public.kg_programme_slots")
    pg.execute("""INSERT INTO kg_programme_slots (programme, slot, course_id, graph)
                  VALUES ('me', 'IDE-I', 'MEX57', 'me')""")
    student = Onboarding(Engine(pg))
    options = {"unregistered_semesters": [4], "ide_permission_confirmations": {4: {"MEX57": True}}}
    save_facts_with_first_year_passes(student, pg, "me", T0, programme="me", semester=4, constraints={"semester_plan": options})
    denied = student.semester_plan("me", T0, placements={"MEX57": 4})
    assert denied["excluded"]["MEX57"] == "IDE_NOT_OPEN_TO_PROGRAMME (me; OE-ME2205)"
    assert "MEX57" not in denied["semesters"][4]
    assert not denied["ide_permission_questions"]

    save_facts_with_first_year_passes(student, pg, "cse", T0, programme="cse", semester=4, constraints={"semester_plan": options})
    allowed = student.semester_plan("cse", T0, placements={"MEX57": 4})
    assert "MEX57" in allowed["semesters"][4]


def test_missing_ide_permission_requests_course_and_term_confirmation(pg):
    student = Onboarding(Engine(pg))
    save_facts_with_first_year_passes(student, pg, "s", T0, programme="cse", semester=6)
    placement = {"MEX41": 7}
    pending = student.semester_plan("s", T0, placements=placement)
    assert "MEX41" not in pending["semesters"][7]
    question, = pending["ide_permission_questions"]
    assert (question["course_id"], question["semester"]) == ("MEX41", 7)

    for offset, term, approved, placed, asks in [(1, 8, True, False, True), (2, 7, False, False, False),
                                                (3, 7, True, True, False)]:
        later = T0 + timedelta(days=offset)
        student.save_facts("s", later, constraints={"semester_plan": {
            "ide_permission_confirmations": {term: {"MEX41": approved}},
        }})
        plan = student.semester_plan("s", later, placements=placement)
        assert ("MEX41" in plan["semesters"][7]) == placed
        assert bool(plan["ide_permission_questions"]) == asks


def test_current_semester_changes_only_before_registration(pg):
    student = Onboarding(Engine(pg))
    save_facts_with_first_year_passes(student, pg, "s", T0, programme="cse", semester=7)
    original = student.semester_plan("s", T0)
    original_courses = original["semesters"][7]
    elective = original["programme"]["slots"]["DE-II"]["course"]
    assert original["current_registration"]["status"] == "unconfirmed"

    later = T0 + timedelta(days=1)
    preferences = {"rejected_courses": [elective]}
    student.save_facts("s", later, constraints={"semester_plan": preferences})
    assert student.semester_plan("s", later)["semesters"][7] == original_courses

    later += timedelta(days=1)
    student.save_facts("s", later, constraints={"semester_plan": {
        **preferences, "unregistered_semesters": [7],
    }})
    revised = student.semester_plan("s", later)
    assert revised["current_registration"]["status"] == "unregistered"
    replacement = revised["programme"]["slots"]["DE-II"]["course"]
    assert replacement != elective

    later += timedelta(days=1)
    student.save_facts("s", later, constraints={"semester_plan": {
        **preferences, "registered_courses": {7: [elective]},
    }})
    locked = student.semester_plan("s", later, placements={replacement: 7})
    assert locked["current_registration"]["status"] == "registered"
    assert locked["semesters"][7] == [elective]
    assert f"USER_PLACE_{replacement}_S7" in locked["dropped_requests"]


@pytest.mark.parametrize("programme", ["cse", "aids"])
def test_curriculum_slots_and_fixed_core(pg, programme):
    student = Onboarding(Engine(pg))
    save_facts_with_first_year_passes(student, pg, "s", T0, programme=programme, semester=5,
                       constraints={"semester_plan": {"rejected_courses": ["CSX19"]}})
    plan = student.semester_plan("s", T0, placements={"CSX19": 6})
    assert "CSX19" in plan["semesters"][5]
    assert "USER_PLACE_CSX19_S6" in plan["dropped_requests"]
    assert {"DE-I", "IDE-I"} <= plan["slot_semesters"].keys()

    for slot, pick in plan["programme"]["slots"].items():
        code = pick["course"]
        assert code in plan["semesters"][plan["slot_semesters"][slot]]
        assert pg.execute("""SELECT 1 FROM kg_programme_slots
                             WHERE programme = %s AND slot = %s AND course_id = %s""",
                          (programme, slot, code)).fetchone()
    assert any(slot.startswith("DE-") for slot in plan["programme"]["slots"])
    assert any(slot.startswith("IDE-") for slot in plan["programme"]["slots"])
    for load in plan["load"].values():
        assert load["credits"] <= 28
        assert load["weekly_contact_hours"] <= 32


@pytest.mark.parametrize("track", [None, "Data Analytics", "Finance & Risk Management"])
def test_economics_tracks_are_separate_from_elective_slots(pg, track):
    student = Onboarding(Engine(pg))
    save_facts_with_first_year_passes(student, pg, "s", T0, programme="econ", semester=1,
                       constraints={"semester_plan": {"econ_specialization_track": track}})
    placements = {"HSX58": 7}
    if track is None:
        placements.update({"HSX53": 7, "HSX72": 8, "HSX74": 8})
    plan = student.semester_plan("s", T0, placements=placements)
    programme = plan["programme"]
    assert plan["status"] == "OK"
    assert plan["slot_semesters"]["HSS-II"] == plan["slot_semesters"]["IDE-III"] == 7
    assert not any(slot.startswith("Spec-") for slot in plan["slot_semesters"])
    assert {programme["slots"][slot]["course"] for slot in ("HSS-II", "IDE-III")} <= set(plan["semesters"][7])
    electives = programme["economics_electives"]
    assert electives["track"] == track and electives["remaining"] == 0
    assert len(set(electives["planned"])) >= 4
    assert electives["planned"].count("HSX58") == 1
    assert placements.keys() <= set(electives["planned"])
    assert set(electives["planned"]) <= set(plan["semesters"][7] + plan["semesters"][8])


def test_economics_counts_completed_track_courses(pg):
    student = Onboarding(Engine(pg))
    save_facts_with_first_year_passes(student, pg, "s", T0, programme="econ", semester=8, constraints={"semester_plan": {
        "econ_specialization_track": "Spec-Finance-Risk", "passed_courses": ["HSX58", "HSX59"],
    }})
    plan = student.semester_plan("s", T0)
    report = plan["programme"]["economics_electives"]
    assert report["track"] == "Finance & Risk Management"
    assert report["completed"] == ["HSX58", "HSX59"]
    assert report["planned"] == ["HSX72", "HSX73"]
    assert report["remaining"] == 0


@pytest.mark.parametrize("slot, current", [("DE-I", 5), ("IDE-III", 7)])
def test_elective_ranking_retains_more_weight_for_uncertain_skills(pg, monkeypatch, slot, current):
    student = Onboarding(Engine(pg))
    save_facts_with_first_year_passes(student, pg, "s", T0, programme="cse", semester=current,
                       constraints={"semester_plan": {"unregistered_semesters": [current]}})
    baseline = student.semester_plan("s", T0)
    term = baseline["slot_semesters"][slot]
    first = baseline["programme"]["slots"][slot]["course"]
    options = [code for (code,) in pg.execute(
        "SELECT DISTINCT course_id FROM kg_programme_slots WHERE programme = 'cse' AND slot = %s ORDER BY 1",
        (slot,),
    ) if code != first]
    second = next((
        code for code in options
        if code in student.semester_plan("s", T0, placements={code: term})["semesters"][term]
    ), None)
    assert second is not None, f"{slot} needs two feasible options in the imported curriculum"
    skills = {first: ("skill_a",), second: ("skill_b",)}
    monkeypatch.setattr(student.eng.kg, "course_skills", lambda course: skills.get(course, ()))

    skill_a = SimpleNamespace(skill_id="skill_a", group="ready", weight=1.0,
                              view=SimpleNamespace(mastery=0.85, cautious=0.65))
    skill_b = SimpleNamespace(skill_id="skill_b", group="ready", weight=0.8,
                              view=SimpleNamespace(mastery=0.85, cautious=0.65))
    monkeypatch.setattr(student, "skill_maps", lambda *_: [
        SimpleNamespace(goal_id="g", goal_name="Goal", entries=[skill_a, skill_b]),
    ])

    assert student.semester_plan("s", T0)["programme"]["slots"][slot]["course"] == first
    skill_b.view.cautious = 0.30
    revised = student.semester_plan("s", T0)
    assert revised["programme"]["slots"][slot]["course"] == second
    assert revised["self_paced"] == ["skill_a"]

    skill_a.group = "proven"
    skill_a.view.mastery = 0.97
    skill_a.view.cautious = 0.95
    revised = student.semester_plan("s", T0)
    assert revised["programme"]["slots"][slot]["course"] == second
    assert revised["self_paced"] == []


def test_ordinary_backlog_keeps_unrelated_core_and_ignores_legacy_credit_cap(pg):
    student = Onboarding(Engine(pg))
    save_facts_with_first_year_passes(student, pg, "s", T0, programme="cse", semester=5, not_passed=["CSX11"],
                       constraints={"semester_plan": {
                           "failed_courses": {"CSX11": 4}, "offered_semesters": {"CSX11": [6]},
                           "credit_cap": 0, "mutex_course_pairs": [["CSX19", "CSX20"]],
                       }})
    plan = student.semester_plan("s", T0)
    recovery = plan["programme"]["backlog_recovery"]
    assert recovery["regular"] == {"CSX11": 6}
    assert recovery["conditional_courses"] == {}
    assert {"CSX19", "CSX20"} <= set(plan["semesters"][5])
    assert plan["ignored_course_pairs"] == [("CSX19", "CSX20")]
    assert plan["load"][5]["credits"] > 0


@pytest.mark.parametrize("passed", [True, False])
def test_first_year_summer_outcome_replans(pg, passed):
    student = Onboarding(Engine(pg))
    save_facts_with_first_year_passes(student, pg, "s", T0, programme="cse", semester=5, not_passed=["MAX02"],
                       constraints={"semester_plan": {
                           "failed_courses": {"MAX02": 2},
                           "summer_recovery": {4: {"MAX02": "repeat"}},
                           "offered_semesters": {"MAX02": []},
                       }})
    plan = student.semester_plan("s", T0)
    assert plan["programme"]["backlog_recovery"]["summer"] == {"MAX02": 4}
    assert plan["programme"]["backlog_recovery"]["conditional_courses"]["CSX19"] == ["MAX02"]
    revised = student.record_repeat_result("s", T0 + timedelta(days=1), course="MAX02", term=4,
                                           route="summer", passed=passed, next_semester=5)
    assert ("CSX19" in revised["semesters"][5]) == passed
    assert ("backlog_recovery" in revised["programme"]) != passed
    if not passed:
        assert revised["programme"]["backlog_recovery"]["regular"] == {"MAX02": None}


def test_legacy_backlog_without_failure_semester_remains_open(pg):
    student = Onboarding(Engine(pg))
    save_facts_with_first_year_passes(student, pg, "s", T0, programme="cse", semester=5, not_passed=["MAX02"])
    plan = student.semester_plan("s", T0)
    assert plan["programme"]["not_placed"]["MAX02"] == "failure semester needed to schedule recovery"
    assert "CSX19" in plan["programme"]["not_placed"]


def test_first_year_attendance_debarment_requires_clearance(pg):
    student = Onboarding(Engine(pg))
    options = {
        "academic_records": {"attendance_debarred_courses": ["MAX02"]},
        "approved_backlog_offerings": {6: ["MAX02"]},
    }
    save_facts_with_first_year_passes(student, pg, "s", T0, programme="cse", semester=5, constraints={"semester_plan": options})
    blocked = student.semester_plan("s", T0, placements={"CSX19": 5})
    assert "MAX02" not in blocked["assumed_passes"]
    assert blocked["programme"]["backlog_recovery"]["regular"]["MAX02"] == 6
    assert "CSX19" not in blocked["semesters"][5]
    assert "CSX66" not in blocked["semesters"][7]
    assert blocked["first_year_clearance"]["outstanding_first_year_courses"] == ["MAX02"]
    assert "Faculty Advisor and HoD" in blocked["first_year_clearance"]["message"]

    student.save_facts("s", T0, constraints={"semester_plan": {**options, "registered_courses": {5: ["CSX19"]}}})
    registered = student.semester_plan("s", T0)
    assert registered["first_year_clearance"]["registered_courses_to_review"] == {"CSX19": 5}
    assert not registered["semesters"][5]

    save_facts_with_first_year_passes(student, pg, "approved", T0, programme="cse", semester=5, constraints={"semester_plan": {
        **options, "approved_first_year_hod_exceptions": ["MAX02"],
    }})
    approved = student.semester_plan("approved", T0)
    assert "MAX02" not in approved["assumed_passes"]
    assert "first_year_clearance" not in approved
    assert "CSX19" in approved["semesters"][5]

    cleared = student.record_repeat_result("s", T0 + timedelta(days=1), course="MAX02", term=6,
                                           route="regular", passed=True, next_semester=7)
    assert "first_year_clearance" not in cleared
    assert "CSX19" not in cleared["assumed_passes"]
    assert cleared["excluded"].get("CSX66") != "FIRST_YEAR_CLEARANCE_REQUIRED"

    save_facts_with_first_year_passes(student, pg, "credits", T0, programme="cse", semester=5, constraints={"semester_plan": {
        **options, "enforce_graduation_credits": True,
    }})
    partial = student.semester_plan("credits", T0)
    assert partial["first_year_clearance"]["outstanding_first_year_courses"] == ["MAX02"]
    assert not partial["programme"]["graduation"]["credits_met"]


@pytest.mark.parametrize("debarred", [False, True])
def test_confirmed_theory_supplementary_exam_is_the_same_after_debarment(pg, debarred):
    student = Onboarding(Engine(pg))
    options = {
        "summer_recovery": {4: {"MAX02": "supplementary_exam"}},
        "approved_backlog_offerings": {6: ["MAX02"]},
    }
    if debarred:
        options["academic_records"] = {"attendance_debarred_courses": ["MAX02"]}
    else:
        options["failed_courses"] = {"MAX02": 4}
    save_facts_with_first_year_passes(student, pg, "s", T0, programme="cse", semester=5, constraints={"semester_plan": options})
    plan = student.semester_plan("s", T0)
    recovery = plan["programme"]["backlog_recovery"]
    assert recovery["supplementary"] == {"MAX02": 4}
    assert recovery["regular"]["MAX02"] == 6
    assert plan["calendar_snapshot"]["summer_exams"] == ["MAX02"]
    assert "MAX02" not in plan["assumed_passes"]


def test_attendance_debarred_practical_course_uses_regular_recovery(pg):
    student = Onboarding(Engine(pg))
    save_facts_with_first_year_passes(student, pg, "s", T0, programme="cse", semester=8, constraints={"semester_plan": {
        "academic_records": {"attendance_debarred_courses": ["CSX65"]},
        "summer_recovery": {8: {"CSX65": "supplementary_exam"}},
        "approved_backlog_offerings": {8: ["CSX65"]},
    }})
    plan = student.semester_plan("s", T0)
    recovery = plan["programme"]["backlog_recovery"]
    assert recovery["supplementary"] == {}
    assert recovery["regular"]["CSX65"] == 8
    assert not plan["calendar_snapshot"]["summer_exams"]


def test_attendance_debarred_theory_course_can_clear_through_summer_repeat(pg):
    student = Onboarding(Engine(pg))
    save_facts_with_first_year_passes(student, pg, "s", T0, programme="cse", semester=5, constraints={"semester_plan": {
        "academic_records": {"attendance_debarred_courses": ["MAX02"]},
        "summer_recovery": {4: {"MAX02": "repeat"}},
    }})
    plan = student.semester_plan("s", T0)
    assert plan["calendar_snapshot"]["summer_repeats"] == ["MAX02"]
    assert plan["programme"]["backlog_recovery"]["regular"] == {}
    assert "first_year_clearance" in plan

    cleared = student.record_repeat_result("s", T0 + timedelta(days=1), course="MAX02", term=4,
                                           route="summer", passed=True, next_semester=5, grade=0.6)
    assert "first_year_clearance" not in cleared
    assert not cleared["calendar_snapshot"]["summer_repeats"]
    transcript = cleared["transcripts"]["major"]
    assert transcript["recorded_summer_spi"][4] == 6
    grade = next(course for course in transcript["courses"] if course["course_id"] == "MAX02")
    assert grade["cpi_grade"] == grade["spi_grade"] == 0.6


def test_overload_cannot_move_a_curriculum_slot(pg):
    student = Onboarding(Engine(pg))
    options = {"cpi": 8, "approved_overloads": {5: "CSX49"}, "offered_semesters": {"CSX49": [5]}}
    # A slotted course cannot be moved into another semester by calling it an overload.
    save_facts_with_first_year_passes(student, pg, "s", T0, programme="cse", semester=5, constraints={"semester_plan": options})
    plan = student.semester_plan("s", T0, placements={"CSX49": 5})
    assert "CSX49" not in plan["semesters"][5]
    assert "USER_PLACE_CSX49_S5" in plan["dropped_requests"]


def test_approved_online_ide_uses_its_programme_slot(pg):
    student = Onboarding(Engine(pg))
    options = {
        "approved_sem7_internship": True,
        "unregistered_semesters": [7],
        "sem7_internship_online_electives": {"CBX03": "IDE-III"},
        "nptel_timetable_fits": {"CBX03": False},  # Legacy saved field yields to the approved mapping.
    }
    save_facts_with_first_year_passes(student, pg, "s", T0, programme="cse", semester=7, constraints={"semester_plan": options})
    plan = student.semester_plan("s", T0, placements={"CBX03": 7})
    assert plan["semesters"][7] == ["CBX03"]

    later = T0 + timedelta(days=1)
    options["sem7_internship_online_electives"] = {"CBX03": "IDE-II"}
    student.save_facts("s", later, constraints={"semester_plan": options})
    with pytest.raises(ValueError, match="cannot be used as an online elective in IDE-II"):
        student.semester_plan("s", later)


def test_regular_repeat_keeps_deferred_compulsory_courses_after_pass(pg):
    student = Onboarding(Engine(pg))
    options = {"failed_courses": {"MAX02": 4}}
    save_facts_with_first_year_passes(student, pg, "s", T0, programme="cse", semester=5, not_passed=["MAX02"],
                       constraints={"semester_plan": options})
    later = T0 + timedelta(days=1)
    with pytest.raises(ValueError, match="no recorded regular repeat"):
        student.record_repeat_result("s", later, course="MAX02", term=6,
                                     route="regular", passed=True, next_semester=7)
    options["approved_backlog_offerings"] = {6: ["MAX02"]}
    student.save_facts("s", later, constraints={"semester_plan": options})
    plan = student.semester_plan("s", later)
    assert not plan["semesters"][5]
    assert plan["programme"]["backlog_recovery"]["regular"] == {"MAX02": 6}

    revised = student.record_repeat_result("s", later + timedelta(days=1), course="MAX02", term=6,
                                           route="regular", passed=True, next_semester=7)
    assert "CSX19" not in revised["assumed_passes"]
    assert "CSX19" in revised["programme"]["required"]
    assert "CSX19" in revised["semesters"][7] or "CSX19" in revised["programme"]["not_placed"]


def test_approved_extra_ignores_legacy_contact_hours_cap(pg):
    student = Onboarding(Engine(pg))
    options = {"cpi": 8, "approved_overloads": {5: "CSX39_AIDS"}, "offered_semesters": {"CSX39_AIDS": [5]},
               "unregistered_semesters": [5]}
    save_facts_with_first_year_passes(student, pg, "s", T0, programme="cse", semester=5, constraints={"semester_plan": options})
    regular = student.semester_plan("s", T0)
    with_extra = student.semester_plan("s", T0, placements={"CSX39_AIDS": 5})
    assert "CSX39_AIDS" in with_extra["semesters"][5]
    assert with_extra["load"][5]["credits"] > regular["load"][5]["credits"]

    options["contact_hours_cap"] = 0
    later = T0 + timedelta(days=1)
    student.save_facts("s", later, constraints={"semester_plan": options})
    capped = student.semester_plan("s", later, placements={"CSX39_AIDS": 5})
    assert capped["semesters"] == with_extra["semesters"]


@pytest.mark.parametrize("admitted_minor", [None, "physics"])
def test_approval_cannot_add_a_course_from_another_minor(pg, admitted_minor):
    student = Onboarding(Engine(pg))
    save_facts_with_first_year_passes(student, pg, "s", T0, programme="cse", semester=3, constraints={"semester_plan": {
        "admitted_minor_id": admitted_minor,
        "approved_minor_additions": {3: {"CBX100": "physics"}},
    }})
    with pytest.raises(ValueError, match="CBX100 is not an option for the Physics minor"):
        student.semester_plan("s", T0, placements={"CBX100": 3})


@pytest.mark.parametrize(("cpi", "grade", "message"), [
    (None, None, r"What is your current CPI\? What grades did you receive in MAX02\?"),
    (4.8, None, r"What grades did you receive in MAX02\?"),
    (None, 0.4, r"What is your current CPI\?"),
    (5.0, 0.4, "requires an overall CPI below 5.00"),
    (4.8, 0.8, "requires a recorded DD grade for MAX02"),
    (4.8, 0.4, None),
])
def test_dd_improvement_requires_confirmed_eligibility_and_uses_repeat_offering(pg, cpi, grade, message):
    student = Onboarding(Engine(pg))
    grades = [CourseGrade("MAX02", grade, T0, semester=2)] if grade is not None else []
    options = {
        "cpi": cpi, "approved_dd_improvements": ["MAX02"],
        "offered_semesters": {"MAX02": [6]}, "unregistered_semesters": [6],
    }
    save_facts_with_first_year_passes(
        student, pg, "s", T0, programme="cse", semester=6, grades=grades,
        not_passed=["MAX02"] if grade is None else [], constraints={"semester_plan": options},
    )
    if message:
        with pytest.raises(ValueError, match=message):
            student.semester_plan("s", T0)
    else:
        plan = student.semester_plan("s", T0)
        assert "MAX02" in plan["semesters"][6]


def test_repeat_grades_use_the_better_grade_for_cpi_and_the_new_grade_for_spi(pg):
    student = Onboarding(Engine(pg))
    later = T0 + timedelta(days=1)
    student.save_facts("s", T0, programme="cse", semester=5, grades=[
        CourseGrade("MAX02", 0.8, T0, semester=2),
        CourseGrade("MAX01", 1.0, T0, semester=2),
    ])
    repeat = CourseGrade("MAX02", 0.6, later, semester=4)
    student.save_facts("s", later, grades=[repeat])
    student.save_facts("s", later + timedelta(days=1), grades=[repeat])
    record = student.transcripts("s", later)["major"]
    course = next(row for row in record["courses"] if row["course_id"] == "MAX02")
    assert [attempt["grade"] for attempt in course["attempts"]] == [0.8, 0.6]
    assert (course["cpi_grade"], course["spi_grade"]) == (0.8, 0.6)
    original = student.transcripts("s", T0)["major"]
    assert record["recorded_cpi"] == original["recorded_cpi"]
    assert record["recorded_spi_by_semester"][4] == 6
    assert record["recorded_spi_by_semester"][2] == record["recorded_cpi"]
    assert record["earned_credits"] == sum(row["credits"] for row in record["courses"])
    history = store.FactsHistory(pg, "s")
    assert history.at(T0).grades == store.facts_at(pg, "s", T0).grades
    assert history.at(later).grades == store.facts_at(pg, "s", later).grades
    assert next(g.grade for g in history.at(later).grades if g.course_id == "MAX02") == pytest.approx(0.6)


def test_minor_transcript_rejects_courses_outside_its_curriculum(pg):
    student = Onboarding(Engine(pg))
    save_facts_with_first_year_passes(student, pg, "s", T0, programme="cse", semester=3)
    with pytest.raises(ValueError, match="CBX100 is not an option for the Physics minor"):
        student.save_facts("s", T0, grades=[CourseGrade("CBX100", 0.9, T0, "physics")])
    assert student.transcripts("s", T0)["minor"] is None

    pg.execute("""INSERT INTO cl_p2_course_grade (student_id, course_id, grade, completed_at, minor_id)
                  VALUES ('s', 'CBX100', 0.9, %s, 'physics')""", (T0,))
    with pytest.raises(ValueError, match="CBX100 is not an option for the Physics minor"):
        student.transcripts("s", T0)


def test_minor_load_and_transcript_are_separate(pg):
    student = Onboarding(Engine(pg))
    major, minor = "CSX19", "EPX105"
    options = {
        "approved_minor_additions": {5: {minor: "physics"}},
        "offered_semesters": {minor: [5]},
        "unregistered_semesters": [5],
    }
    save_facts_with_first_year_passes(student, pg, "s", T0, programme="cse", semester=5, constraints={"semester_plan": options})
    plan = student.semester_plan("s", T0, placements={minor: 5})
    assert plan["minor_semesters"][5] == [minor]
    assert major in plan["major_semesters"][5]
    load = plan["load"][5]
    assert load["credits"] == load["major_credits"] + load["minor_credits"]

    later = T0 + timedelta(days=1)
    student.save_facts("s", later, grades=[CourseGrade(major, 0.8, later), CourseGrade(minor, 0.9, later, "physics")])
    records = student.transcripts("s", later)
    assert [row["course_id"] for row in records["major"]["courses"] if row["completed_at"] == later.isoformat()] == [major]
    assert [row["course_id"] for row in records["minor"]["courses"]] == [minor]
    assert records["major"]["earned_credits"] > 0
    assert records["minor"]["earned_credits"] == load["minor_credits"]
    assert minor not in student.semester_plan("s", later)["semesters"][5]
    with pytest.raises(ValueError, match="different transcript"):
        student.save_facts("s", later, grades=[CourseGrade(minor, 0.9, later)])


@pytest.mark.parametrize(
    "term, exception, offered, placed",
    [(4, False, None, True), (5, False, None, False), (5, True, None, True), (5, True, False, False)],
)
def test_minor_semester_requires_an_approved_exception(pg, term, exception, offered, placed):
    student = Onboarding(Engine(pg))
    course = "HSX18"
    options = {
        "approved_minor_additions": {term: {course: "business-studies"}},
        "approved_minor_semester_exceptions": {term: [course]} if exception else {},
        "unregistered_semesters": [4],
    }
    if offered is not None:
        options["offered_semesters"] = {course: [term] if offered else []}
    save_facts_with_first_year_passes(student, pg, "s", T0, programme="cse", semester=4, constraints={"semester_plan": options})
    plan = student.semester_plan("s", T0, placements={course: term})
    assert (course in plan["minor_semesters"][term]) == placed
    assert bool(plan["minor_semester_conflicts"]) == (term != 4 and not exception)


@pytest.mark.parametrize(
    "rejected, selected", [([], ["PHX103"]), (["PHX103"], ["PHX101"]),
                           (["PHX101", "PHX103"], [])],
)
def test_physics_minor_chooses_the_best_available_course(pg, monkeypatch, rejected, selected):
    student = Onboarding(Engine(pg))
    pg.execute(
        """INSERT INTO cl_p2_minor_course_goal_weight (course_id, goal_id, weight, skill_weights, source)
           VALUES ('PHX101', 'goal', 0.25, '{"optics": 0.25}', 'curated'),
                  ('PHX103', 'goal', 1.0, '{"lasers": 1.0}', 'curated')"""
    )
    monkeypatch.setattr(student, "skill_maps", lambda *_: [
        SimpleNamespace(goal_id="goal", goal_name="Goal", entries=[
            SimpleNamespace(skill_id="lasers", weight=1.0, group="ready",
                            view=SimpleNamespace(mastery=0.5, cautious=0.3)),
            SimpleNamespace(skill_id="optics", weight=0.25, group="ready",
                            view=SimpleNamespace(mastery=0.5, cautious=0.3)),
        ]),
    ])
    options = {
        "admitted_minor_id": "physics",
        "offered_semesters": {"PHX106": [], "PHX108": [], "PHX109": []},
        "rejected_courses": rejected,
    }
    save_facts_with_first_year_passes(student, pg, "s", T0, programme="cse", semester=3, constraints={"semester_plan": options})
    plan = student.semester_plan("s", T0)
    assert plan["minor_semesters"][3] == ["EPX100"]
    assert plan["minor_semesters"][4] == ["EPX102"]
    assert plan["minor_semesters"][5] == ["EPX105"]
    assert plan["minor_semesters"][6] == selected
    assert plan["minor_choices"]["physics_semester_6"]["selected"] == selected
    assert plan["minor_semesters"][7] == ["PHX107"]
    if not selected:
        choice = plan["minor_choices"]["physics_semester_6"]
        assert choice["status"] == "unfilled"
        assert "cannot be filled" in choice["message"]


def test_admitted_minor_preserves_completed_courses_and_reports_blocked_requirements(pg):
    student = Onboarding(Engine(pg))
    save_facts_with_first_year_passes(student, pg, "s", T0, programme="cse", semester=4,
        grades=[CourseGrade("CBX100", 0.8, T0, "chemical-engineering")],
        constraints={"semester_plan": {
            "admitted_minor_id": "chemical-engineering",
            "cpi": 7.2,
            "approved_minor_semester_exceptions": {6: ["CBX102"]},
            "offered_semesters": {"CBX102": [6]},
            "rejected_courses": ["CBX103"],
            "unregistered_semesters": [4],
        }},
    )
    plan = student.semester_plan("s", T0)
    assert plan["minor_eligibility"]["status"] == "below_minimum"
    assert "Your confirmed minor stays in your plan." in plan["minor_eligibility"]["message"]
    assert plan["minor_eligibility"]["academic_focus_offer"] is None
    assert plan["minor_required_courses"]["CBX100"]["status"] == "completed"
    assert plan["minor_required_courses"]["CBX103"]["status"] == "unfilled"
    assert plan["minor_semesters"][4] == ["CBX101"]
    assert plan["minor_semesters"][5] == ["CBX104"]
    assert plan["minor_semesters"][6] == ["CBX102"]
    assert plan["load"][4]["minor_credits"] == 3.5
    assert all(not set(codes).intersection(plan["major_semesters"][term])
               for term, codes in plan["minor_semesters"].items())


def test_minor_recommendations_use_goal_weights_without_assuming_admission(pg):
    pg.execute(
        """INSERT INTO cl_p2_minor_course_goal_weight (course_id, goal_id, weight, skill_weights, source)
           VALUES ('CSX06', 'goal', 1.0, '{"algorithms": 1.0}', 'curated'),
                  ('CSX08', 'goal', 0.7, '{"ai": 0.7}', 'curated'),
                  ('HSX43', 'goal', 0.25, '{"statistics": 0.25}', 'curated')"""
    )
    weights = {"algorithms": 1.0, "ai": 0.7, "statistics": 0.25}
    options = SemesterConstraints(cpi=8)
    ranked = recommend_minors(pg, "goal", "me", weights, options)
    assert [row["minor_id"] for row in ranked] == [
        "computer-science-and-engineering", "ai-and-data-science", "financial-analytics",
    ]
    assert recommend_minors(pg, "goal", "me", weights, SemesterConstraints(admitted_minor_id="physics")) == []



def test_keep_apart_applies_to_two_elective_options(pg):
    student = Onboarding(Engine(pg))
    save_facts_with_first_year_passes(student, pg, "s", T0, programme="cse", semester=5)
    plan = student.semester_plan("s", T0)
    slots = plan["programme"]["slots"]
    pair = [slots[slot]["course"] for slot in ("DE-II", "DE-III")]
    assert set(pair) <= set(plan["semesters"][7])

    later = T0 + timedelta(days=1)
    student.save_facts("s", later, constraints={"semester_plan": {"mutex_course_pairs": [pair]}})
    revised = student.semester_plan("s", later)
    assert revised["ignored_course_pairs"] == []
    assert not set(pair) <= set(revised["semesters"][7])
    assert {"DE-II", "DE-III"} <= revised["programme"]["slots"].keys()


def test_keep_apart_protects_core_and_replaces_ide(pg):
    student = Onboarding(Engine(pg))
    save_facts_with_first_year_passes(student, pg, "s", T0, programme="cse", semester=5,
                       constraints={"semester_plan": {"unregistered_semesters": [5]}})
    plan = student.semester_plan("s", T0)
    slot = next(slot for slot in plan["programme"]["slots"] if slot.startswith("IDE-"))
    term = plan["slot_semesters"][slot]
    elective = plan["programme"]["slots"][slot]["course"]
    core = next(code for code in plan["semesters"][term] if code in plan["programme"]["required"])

    later = T0 + timedelta(days=1)
    student.save_facts("s", later, constraints={"semester_plan": {
        "mutex_course_pairs": [[core, elective]], "unregistered_semesters": [5],
    }})
    revised = student.semester_plan("s", later, placements={elective: term})
    assert core in revised["semesters"][term]
    assert elective not in revised["semesters"][term]
    assert revised["programme"]["slots"][slot]["course"] != elective
    assert revised["ignored_course_pairs"] == []


def test_required_ide_overrides_keep_apart_when_only_one_option_is_offered(pg):
    student = Onboarding(Engine(pg))
    save_facts_with_first_year_passes(student, pg, "s", T0, programme="cse", semester=5)
    plan = student.semester_plan("s", T0)
    slot = next(slot for slot in plan["programme"]["slots"] if slot.startswith("IDE-"))
    term = plan["slot_semesters"][slot]
    elective = plan["programme"]["slots"][slot]["course"]
    core = next(code for code in plan["semesters"][term] if code in plan["programme"]["required"])
    unavailable = {code: [] for code, in pg.execute(
        "SELECT course_id FROM kg_programme_slots WHERE programme = %s AND slot = %s AND course_id <> %s",
        ("cse", slot, elective),
    ).fetchall()}
    later = T0 + timedelta(days=1)
    student.save_facts("s", later, constraints={"semester_plan": {
        "offered_semesters": unavailable, "mutex_course_pairs": [[core, elective]],
    }})
    revised = student.semester_plan("s", later)
    assert {core, elective} <= set(revised["semesters"][term])
    assert revised["programme"]["slots"][slot]["course"] == elective
    override, = revised["unmet_course_pair_preferences"]
    assert override["courses"] == (core, elective)
    assert override["semester"] == term
