"""Exercise the weekly allocation through the public planner and the seeded knowledge graph."""

from collections import Counter
from datetime import UTC, date, datetime, timedelta

import pytest

from experiments.core_loop_final.planner.engine import Engine
from experiments.core_loop_final.planner.onboarding import Onboarding
from experiments.core_loop_final.tests.planner.conftest import save_facts_with_first_year_passes


def assert_budget(plan, availability, session_minutes):
    blocks, split = plan["blocks"], plan["split"]
    assert sum(block["minutes"] for block in blocks) == plan["minutes"]
    assert plan["minutes"] <= max(0, plan["budget_minutes"] - plan["spent_minutes"])
    assert all(0 < block["minutes"] <= session_minutes for block in blocks)
    assert split["target_academic_minutes"] + split["target_goal_minutes"] == split["discretionary_minutes"]
    assert split["academic_minutes"] + split["goal_minutes"] + split["unallocated_minutes"] == (
        split["discretionary_minutes"]
    )

    per_day = Counter()
    scheduled_items = set()
    for block in blocks:
        study_date = block["study_date"]
        per_day[study_date] += block["minutes"]
        if block.get("due_on"):
            assert study_date <= block["due_on"]
        if block.get("available_from"):
            assert study_date >= block["available_from"]
        if block["source"].startswith("kg_"):
            assert block["item_id"] not in scheduled_items
            scheduled_items.add(block["item_id"])
            if block["kind"] != "review":
                assert block["skill_id"] not in plan["held"]
    assert all(minutes <= availability[day] for day, minutes in per_day.items())


def test_teaching_week_splits_real_work_once_and_responds_to_preferences(pg):
    onboarding = Onboarding(Engine(pg))
    at = datetime(2026, 8, 10, 5, tzinfo=UTC)
    availability = {"2026-08-10": 45, "2026-08-11": 45, "2026-08-12": 45, "2026-08-13": 45}
    options = {
        "academic_calendar": {"cohort": "continuing_ug"},
        "weekly_plan": {
            "items": [{"id": "coursework", "kind": "mandatory", "minutes": 20, "due_on": "2026-08-11"}],
            "available_minutes_by_date": availability,
        },
    }
    plans = {}
    for index, preset in enumerate(("BALANCED", "PROTECT_CPI", "GOAL_SPRINT")):
        checked_at = at + timedelta(minutes=index)
        save_facts_with_first_year_passes(onboarding, pg, "term-student", checked_at, programme="cse", semester=5, hours_per_week=3, session_minutes=15,
            goals=[("goal_software_engineer", True)],
            constraints={**options, "semester_plan": {"cpi": 8.2, "goal_cpi_target": 7.8, "split_preset": preset}},
        )
        record = onboarding.weekly_plan("term-student", checked_at)
        plan = record["plan"]
        plans[preset] = plan
        assert_budget(plan, availability, 15)
        assert plan["required_minutes_scheduled"] == 20
        assert plan["split"]["applied_preset"] == preset
        assert plan["split"]["goal_sprint_lock"] is None
        assert onboarding.weekly_plan("term-student", checked_at) == record

    balanced = plans["BALANCED"]
    for key in ("target_academic_minutes", "academic_minutes"):
        assert plans["GOAL_SPRINT"]["split"][key] < balanced["split"][key] < plans["PROTECT_CPI"]["split"][key]
    split = balanced["split"]
    assert 0 < split["overlap_minutes"] <= split["academic_minutes"]
    assert split["goal_minutes"] > 0
    assert split["overlap_minutes"] == sum(
        block["minutes"] for block in balanced["blocks"]
        if block.get("allocation") == "academic" and block.get("serves_goal")
    )
    assert len(onboarding.weekly_history("term-student", at)) == 3


def test_exam_vacation_and_hours_change_in_the_same_week(pg):
    onboarding = Onboarding(Engine(pg))
    at = datetime(2026, 12, 7, 5, tzinfo=UTC)
    availability = {"2026-12-07": 45, "2026-12-11": 30, "2026-12-12": 105}
    options = {
        "academic_calendar": {"cohort": "continuing_ug"},
        "semester_plan": {"cpi": 8.2, "goal_cpi_target": 7.8, "split_preset": "GOAL_SPRINT"},
        "weekly_plan": {
            "items": [{"id": "winter-exam", "kind": "exam", "minutes": 100, "exam_date": "2026-12-11",
                       "course_id": "CSX19"}],
            "available_minutes_by_date": availability,
        },
    }
    student = "winter-student"
    save_facts_with_first_year_passes(onboarding, pg, student, at, programme="cse", semester=5, hours_per_week=3, session_minutes=25,
                          goals=[("goal_software_engineer", True)], constraints=options)

    initial = onboarding.weekly_plan(student, at)["plan"]
    assert_budget(initial, availability, 25)
    assert initial["required_minutes_scheduled"] == 75
    assert initial["required_shortfall_minutes"] == 25
    assert initial["split"]["goal_sprint_lock"] == "exam_or_revision"
    assert initial["split"]["applied_preset"] == "BALANCED"
    assert initial["split"]["goal_minutes"] > 0

    saturday = at + timedelta(days=5)
    options["weekly_plan"]["completed_minutes"] = {"winter-exam": 100}
    options["weekly_plan"]["other_study_minutes_by_date"] = {"2026-12-07": 30, "2026-12-11": 30}
    onboarding.save_facts(student, saturday, hours_per_week=2, constraints=options)
    record = onboarding.weekly_plan(student, saturday)
    revised = record["plan"]
    assert_budget(revised, availability, 25)
    assert record["change"]["reason"] == "study_time_changed"
    assert revised["required_minutes"] == 0 and revised["spent_minutes"] == 60
    assert revised["split"]["goal_sprint_lock"] is None
    assert revised["split"]["academic_minutes"] == 0 < revised["split"]["goal_minutes"]
    assert {block["study_date"] for block in revised["blocks"]} == {"2026-12-12"}


@pytest.mark.parametrize(("route", "timetable", "active_courses"), [
    (None, None, []),
    ("supplementary_exam", None, ["MAX02"]),
    ("repeat", "Monday", ["MAX02"]),
])
def test_summer_study_respects_actual_recovery_registration(pg, route, timetable, active_courses):
    onboarding = Onboarding(Engine(pg))
    at = datetime(2026, 7, 13, 5, tzinfo=UTC)
    availability = {date(2026, 7, day).isoformat(): 30 for day in range(13, 19)}
    semester_options = {"cpi": 7.8}
    if route:
        semester_options.update(failed_courses={"MAX02": 4}, summer_recovery={4: {"MAX02": route}})
    save_facts_with_first_year_passes(onboarding, pg, "summer-student", at, programme="cse", semester=5, hours_per_week=3, session_minutes=15,
        goals=[("goal_software_engineer", True)],
        constraints={
            "academic_calendar": {"cohort": "continuing_ug"},
            "semester_plan": semester_options,
            "weekly_plan": {"available_minutes_by_date": availability},
        },
    )
    plan = onboarding.weekly_plan("summer-student", at)["plan"]
    assert_budget(plan, availability, 15)
    assert plan["active_course_ids"] == active_courses
    assert plan["calendar_week"][0]["class_timetable"] == timetable
    assert bool(plan["split"]["target_academic_minutes"]) == bool(route)
    if route:
        assert plan["split"]["goal_sprint_lock"] == "exam_or_revision"
        assert all(
            "MAX02" in block["course_ids"] for block in plan["blocks"]
            if block["kind"] != "review" and block.get("serves_academics")
        )
    else:
        assert plan["split"]["academic_minutes"] == 0
        assert plan["split"]["goal_minutes"] > 0


def test_shared_skill_still_fits_goal_time_on_vacation_day(pg, monkeypatch):
    onboarding = Onboarding(Engine(pg))
    kg = onboarding.eng.kg
    course = "CSX19"
    questions, notes = kg.study_material(kg.course_skills(course))
    shared = next(skill for skill in kg.course_skills(course)
                  if not kg.prereqs(skill) and (questions.get(skill) or notes.get(skill)))
    # Keep the real graph and solver, but isolate a goal with only this course-backed skill.
    monkeypatch.setattr(kg, "goal_needs", lambda goal: {shared: 1.0})

    at = datetime(2026, 12, 7, 5, tzinfo=UTC)
    availability = {"2026-12-12": 30}
    save_facts_with_first_year_passes(onboarding, pg, "shared-skill-student", at, programme="cse", semester=5, hours_per_week=0.5, session_minutes=15,
        goals=[("goal_software_engineer", True)],
        constraints={
            "academic_calendar": {"cohort": "continuing_ug"},
            "weekly_plan": {
                "items": [{"id": "winter-exam", "kind": "exam", "minutes": 20, "exam_date": "2026-12-11",
                           "course_id": course}],
                "available_minutes_by_date": availability,
            },
        },
    )
    plan = onboarding.weekly_plan("shared-skill-student", at)["plan"]
    assert_budget(plan, availability, 15)
    assert plan["required_shortfall_minutes"] == 20
    assert plan["split"]["academic_minutes"] == 0
    assert plan["split"]["goal_minutes"] > 0
    assert [(block["skill_id"], block["study_date"]) for block in plan["blocks"]] == [(shared, "2026-12-12")]
    assert plan["blocks"][0]["allocation"] == "goal"
    assert plan["blocks"][0]["serves_goal"] and plan["blocks"][0]["serves_academics"]
