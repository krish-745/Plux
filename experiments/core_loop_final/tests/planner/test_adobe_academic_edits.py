"""Adobe cases 2–4 through the PostgreSQL-backed semester and weekly planners."""

from datetime import timedelta

import pytest

from experiments.core_loop_final.engine import CoreLoop
from experiments.core_loop_final.planner import store
from experiments.core_loop_final.planner.engine import Engine
from experiments.core_loop_final.planner.onboarding import Onboarding
from experiments.core_loop_final.store import PgStore
from experiments.core_loop_final.tests.planner.conftest import T0, save_facts_with_first_year_passes


@pytest.fixture
def student_and_loop(pg):
    core_store = PgStore(pg)
    core_store.migrate()
    return Onboarding(Engine(pg)), CoreLoop(core_store)


def plans(onboarding, loop, at):
    return onboarding.semester_plan("s", at), loop.plan_week(onboarding, "s", at)["plan"]


def test_student_crosses_minor_threshold(pg, student_and_loop):
    student, loop = student_and_loop
    at = T0.replace(month=2, day=2)
    save_facts_with_first_year_passes(student, pg, "s", at, programme="cse", semester=2,
                                      constraints={"semester_plan": {"cpi": 7.49}})
    before, week = plans(student, loop, at)
    assert before["minor_eligibility"]["status"] == week["minor_eligibility"]["status"] == "below_minimum"
    assert week["minor_eligibility"]["academic_focus_offer"]
    later = at + timedelta(minutes=1)
    student.save_facts("s", later, constraints={"semester_plan": {"cpi": 7.5}})
    revised, week = plans(student, loop, later)
    assert revised["minor_eligibility"]["status"] == week["minor_eligibility"]["status"] == "meets_minimum"
    assert week["minor_eligibility"]["academic_focus_offer"] is None


def test_moved_backlog_offering_leaves_current_week(pg, student_and_loop):
    student, loop = student_and_loop
    at = T0.replace(month=10, day=5)
    options = {"failed_courses": {"CSX11": 4}, "offered_semesters": {"CSX11": [5]},
               "unregistered_semesters": [5]}
    save_facts_with_first_year_passes(student, pg, "s", at, programme="cse", semester=5,
                                      not_passed=["CSX11"], constraints={"semester_plan": options})
    before, week = plans(student, loop, at)
    assert "CSX11" in before["semesters"][5] and "CSX11" in week["active_course_ids"]
    later = at + timedelta(minutes=1)
    options["offered_semesters"] = {"CSX11": [6]}
    student.save_facts("s", later, constraints={"semester_plan": options})
    revised, week = plans(student, loop, later)
    assert "CSX11" not in revised["semesters"][5] and "CSX11" in revised["semesters"][6]
    assert "CSX11" not in week["active_course_ids"]


class AllowanceIgnored(AssertionError):
    """The revised plan exceeds the newly saved learner allowance."""


@pytest.mark.xfail(strict=True, raises=AllowanceIgnored, reason="Semester planner lacks remaining-allowance inputs")
@pytest.mark.parametrize("field", ["remaining_credits", "remaining_elective_slots"])
def test_reduced_allowance_constrains_planned_courses(pg, student_and_loop, field):
    student, loop = student_and_loop
    options = {"unregistered_semesters": [5], field: 20}
    save_facts_with_first_year_passes(student, pg, "s", T0, programme="cse", semester=5,
                                      constraints={"semester_plan": options})
    before, _ = plans(student, loop, T0)
    assert before["load"][5]["credits"] > 0
    assert any(slot["course"] for slot in before["programme"]["slots"].values())
    later = T0 + timedelta(minutes=1)
    student.save_facts("s", later, constraints={"semester_plan": {**options, field: 0}})
    assert store.profile_at(pg, "s", later).constraints["semester_plan"][field] == 0
    after, week_after = plans(student, loop, later)
    if field == "remaining_credits":
        scheduled_credits = sum(load["credits"] for load in after["load"].values())
        if scheduled_credits or week_after["course_ids"]:
            raise AllowanceIgnored(f"Zero credits saved; semester has {scheduled_credits} credits and "
                                   f"week has {week_after['course_ids']}")
    else:
        prior_electives = {slot["course"] for slot in before["programme"]["slots"].values()}
        filled = {slot["course"] for slot in after["programme"]["slots"].values() if slot["course"]}
        weekly_electives = prior_electives.intersection(week_after["course_ids"])
        if filled or weekly_electives:
            raise AllowanceIgnored(f"Zero elective slots saved; semester fills {sorted(filled)} and "
                                   f"week contains {sorted(weekly_electives)}")


def test_regular_course_moved_outside_curriculum_term_is_left_unplaced(pg, student_and_loop):
    student, loop = student_and_loop
    at = T0.replace(month=10, day=5)
    options = {"offered_semesters": {"CSX19": [5]}, "unregistered_semesters": [5]}
    save_facts_with_first_year_passes(student, pg, "s", at, programme="cse", semester=5,
                                      constraints={"semester_plan": options})
    before, week = plans(student, loop, at)
    assert "CSX19" in before["semesters"][5] and "CSX19" in week["active_course_ids"]
    later = at + timedelta(minutes=1)
    options["offered_semesters"] = {"CSX19": [6]}
    student.save_facts("s", later, constraints={"semester_plan": options})
    revised, week = plans(student, loop, later)
    assert all("CSX19" not in courses for courses in revised["semesters"].values())
    assert "CSX19" in revised["programme"]["not_placed"]
    assert "CSX19" not in week["active_course_ids"]


def test_catalogue_curriculum_term_edit_moves_recommended_core(pg, student_and_loop):
    # Shadow the shared catalogue so a judge's table edit is isolated to this connection.
    pg.execute("CREATE TEMP TABLE kg_courses AS SELECT * FROM public.kg_courses")
    student, loop = student_and_loop
    at = T0.replace(month=10, day=5)
    save_facts_with_first_year_passes(student, pg, "s", at, programme="cse", semester=5,
                                      constraints={"semester_plan": {"unregistered_semesters": [5]}})
    before, week = plans(student, loop, at)
    assert "CSX19" in before["semesters"][5] and "CSX19" in week["active_course_ids"]
    assert pg.execute("UPDATE kg_courses SET semester = 6 WHERE id = 'CSX19'").rowcount == 1
    pg.commit()
    revised, week = plans(student, loop, at + timedelta(minutes=1))
    assert "CSX19" not in revised["semesters"][5] and "CSX19" in revised["semesters"][6]
    assert "CSX19" not in week["active_course_ids"]
