"""Exercise the public planner API against the imported curriculum and real CP-SAT."""

from datetime import timedelta
from types import SimpleNamespace

import pytest

from experiments.prototype_2.engine import Engine
from experiments.prototype_2.onboarding import Onboarding
from experiments.prototype_2.prior import CourseGrade
from experiments.prototype_2.semester import SemesterConstraints, recommend_minors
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


def test_minor_load_and_transcript_are_separate(pg):
    student = Onboarding(Engine(pg))
    major, minor = "CSX19", "CSX39_AIDS"
    options = {
        "approved_minor_additions": {5: {minor: "aids"}},
        "offered_semesters": {minor: [5]},
    }
    student.save_facts("s", T0, programme="cse", semester=5, constraints={"semester_plan": options})
    plan = student.semester_plan("s", T0, placements={minor: 5})
    assert plan["minor_semesters"][5] == [minor]
    assert major in plan["major_semesters"][5]
    load = plan["load"][5]
    assert load["credits"] == load["major_credits"] + load["minor_credits"]

    later = T0 + timedelta(days=1)
    student.save_facts("s", later, grades=[CourseGrade(major, 0.8, later), CourseGrade(minor, 0.9, later, "aids")])
    records = student.transcripts("s", later)
    assert [row["course_id"] for row in records["major"]["courses"]] == [major]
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
    }
    if offered is not None:
        options["offered_semesters"] = {course: [term] if offered else []}
    student.save_facts("s", T0, programme="cse", semester=4, constraints={"semester_plan": options})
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
        """INSERT INTO p2_minor_course_goal_weight (course_id, goal_id, weight, skill_weights, source)
           VALUES ('PHX101', 'goal', 0.25, '{"optics": 0.25}', 'curated'),
                  ('PHX103', 'goal', 1.0, '{"lasers": 1.0}', 'curated')"""
    )
    monkeypatch.setattr(student, "skill_maps", lambda *_: [
        SimpleNamespace(goal_id="goal", goal_name="Goal", entries=[
            SimpleNamespace(skill_id="lasers", weight=1.0, group="ready"),
            SimpleNamespace(skill_id="optics", weight=0.25, group="ready"),
        ]),
    ])
    options = {
        "admitted_minor_id": "physics",
        "offered_semesters": {"PHX106": [], "PHX108": [], "PHX109": []},
        "rejected_courses": rejected,
    }
    student.save_facts("s", T0, programme="cse", semester=3, constraints={"semester_plan": options})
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
    student.save_facts(
        "s", T0, programme="cse", semester=4,
        grades=[CourseGrade("CBX100", 0.8, T0, "chemical-engineering")],
        constraints={"semester_plan": {
            "admitted_minor_id": "chemical-engineering",
            "approved_minor_semester_exceptions": {6: ["CBX102"]},
            "offered_semesters": {"CBX102": [6]},
            "rejected_courses": ["CBX103"],
        }},
    )
    plan = student.semester_plan("s", T0)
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
        """INSERT INTO p2_minor_course_goal_weight (course_id, goal_id, weight, skill_weights, source)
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
