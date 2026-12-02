"""Exercise the public planner API against the imported curriculum and real CP-SAT."""

from datetime import timedelta

import pytest

from experiments.prototype_2.engine import Engine
from experiments.prototype_2.onboarding import Onboarding
from experiments.prototype_2.tests.conftest import T0


@pytest.mark.parametrize("programme", ["cse", "aids"])
def test_curriculum_slots_and_fixed_core(pg, programme):
    student = Onboarding(Engine(pg))
    student.save_facts("s", T0, programme=programme, semester=5,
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


def test_ordinary_backlog_keeps_unrelated_core_and_ignores_legacy_credit_cap(pg):
    student = Onboarding(Engine(pg))
    student.save_facts("s", T0, programme="cse", semester=5, not_passed=["CSX11"],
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
    student.save_facts("s", T0, programme="cse", semester=5, not_passed=["MAX02"],
                       constraints={"semester_plan": {
                           "failed_courses": {"MAX02": 4},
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
    student.save_facts("s", T0, programme="cse", semester=5, not_passed=["MAX02"])
    plan = student.semester_plan("s", T0)
    assert plan["programme"]["not_placed"]["MAX02"] == "failure semester needed to schedule recovery"
    assert "CSX19" in plan["programme"]["not_placed"]


def test_overload_cannot_move_a_curriculum_slot(pg):
    student = Onboarding(Engine(pg))
    options = {"cpi": 8, "approved_overloads": {5: "CSX49"}, "offered_semesters": {"CSX49": [5]}}
    # A slotted course cannot be moved into another semester by calling it an overload.
    student.save_facts("s", T0, programme="cse", semester=5, constraints={"semester_plan": options})
    plan = student.semester_plan("s", T0, placements={"CSX49": 5})
    assert "CSX49" not in plan["semesters"][5]
    assert "USER_PLACE_CSX49_S5" in plan["dropped_requests"]


def test_regular_repeat_keeps_deferred_compulsory_courses_after_pass(pg):
    student = Onboarding(Engine(pg))
    student.save_facts("s", T0, programme="cse", semester=5, not_passed=["MAX02"],
                       constraints={"semester_plan": {"failed_courses": {"MAX02": 4}}})
    plan = student.semester_plan("s", T0)
    assert not plan["semesters"][5]
    assert plan["programme"]["backlog_recovery"]["regular"] == {"MAX02": 6}

    revised = student.record_repeat_result("s", T0 + timedelta(days=1), course="MAX02", term=6,
                                           route="regular", passed=True, next_semester=7)
    assert "CSX19" not in revised["assumed_passes"]
    assert "CSX19" in revised["programme"]["required"]
    assert "CSX19" in revised["semesters"][7] or "CSX19" in revised["programme"]["not_placed"]


def test_approved_extra_ignores_legacy_contact_hours_cap(pg):
    student = Onboarding(Engine(pg))
    options = {"cpi": 8, "approved_overloads": {5: "CSX39_AIDS"}, "offered_semesters": {"CSX39_AIDS": [5]}}
    student.save_facts("s", T0, programme="cse", semester=5, constraints={"semester_plan": options})
    regular = student.semester_plan("s", T0)
    with_extra = student.semester_plan("s", T0, placements={"CSX39_AIDS": 5})
    assert "CSX39_AIDS" in with_extra["semesters"][5]
    assert with_extra["load"][5]["credits"] > regular["load"][5]["credits"]

    options["contact_hours_cap"] = 0
    later = T0 + timedelta(days=1)
    student.save_facts("s", later, constraints={"semester_plan": options})
    capped = student.semester_plan("s", later, placements={"CSX39_AIDS": 5})
    assert capped["semesters"] == with_extra["semesters"]



def test_keep_apart_applies_to_two_elective_options(pg):
    student = Onboarding(Engine(pg))
    student.save_facts("s", T0, programme="cse", semester=5)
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
    student.save_facts("s", T0, programme="cse", semester=5)
    plan = student.semester_plan("s", T0)
    slot = next(slot for slot in plan["programme"]["slots"] if slot.startswith("IDE-"))
    term = plan["slot_semesters"][slot]
    elective = plan["programme"]["slots"][slot]["course"]
    core = next(code for code in plan["semesters"][term] if code in plan["programme"]["required"])

    later = T0 + timedelta(days=1)
    student.save_facts("s", later, constraints={"semester_plan": {"mutex_course_pairs": [[core, elective]]}})
    revised = student.semester_plan("s", later, placements={elective: term})
    assert core in revised["semesters"][term]
    assert elective not in revised["semesters"][term]
    assert revised["programme"]["slots"][slot]["course"] != elective
    assert revised["ignored_course_pairs"] == []


def test_required_ide_overrides_keep_apart_when_only_one_option_is_offered(pg):
    student = Onboarding(Engine(pg))
    student.save_facts("s", T0, programme="cse", semester=5)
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
