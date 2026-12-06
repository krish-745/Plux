"""Replay profile writes through both planners; no admin write API is wired to this prototype."""

import json
from datetime import timedelta
from pathlib import Path

import pytest

from experiments.core_loop_final.core import Item
from experiments.core_loop_final.engine import CoreLoop
from experiments.core_loop_final.planner import store as planner_store
from experiments.core_loop_final.planner.engine import Engine
from experiments.core_loop_final.planner.onboarding import Onboarding
from experiments.core_loop_final.store import PgStore
from experiments.core_loop_final.tests.planner.conftest import T0, save_facts_with_first_year_passes


@pytest.mark.parametrize("scenario_index", [0, 1], ids=["required-exceeds-budget", "required-fits-budget"])
def test_reduced_time_keeps_registration_and_trims_optional_work(pg, scenario_index):
    fixture = json.loads((Path(__file__).parent / "fixtures/adobe_case_1_study_load.json").read_text())
    scenario = fixture["scenarios"][scenario_index]
    at = T0.replace(month=12, day=7)
    onboarding = Onboarding(Engine(pg))
    save_facts_with_first_year_passes(
        onboarding, pg, "student", at, programme="cse", semester=5,
        hours_per_week=fixture["initial_weekly_hours"], session_minutes=25,
        constraints={"weekly_plan": {"items": scenario["items"]}},
    )
    term = onboarding.semester_plan("student", at)
    store = PgStore(pg)
    store.migrate()
    loop = CoreLoop(store)
    before_record = loop.plan_week(onboarding, "student", at)
    before = before_record["plan"]
    later = at + timedelta(minutes=1)
    onboarding.save_facts("student", later, hours_per_week=fixture["admin_patch"]["weekly_hours_available"])
    profile = planner_store.profile_at(pg, "student", later)
    assert (profile.programme, profile.semester, profile.hours_per_week, profile.session_minutes) == ("cse", 5, 5, 25)
    assert profile.constraints["weekly_plan"]["items"] == scenario["items"]
    revised_record = loop.plan_week(onboarding, "student", later)
    revised = revised_record["plan"]
    assert revised_record["version"] == before_record["version"] + 1
    assert term["semesters"][5] == onboarding.semester_plan("student", later)["semesters"][5]
    assert before["minutes"] == min(480, sum(item["minutes"] for item in scenario["items"]))
    assert revised["minutes"] == 300
    assert before["required_shortfall_minutes"] == 0
    expected = scenario["expected"]
    for field in ("required_minutes", "required_minutes_scheduled", "required_shortfall_minutes"):
        assert revised[field] == expected[field]
    deferred = [{"id": row["id"], "minutes": row["minutes"]} for row in revised["deferred_optional"]]
    assert deferred == expected["deferred_optional"]


def test_switching_leading_goal_retargets_courses_and_practice(pg):
    old, new = "goal_software_engineer", "goal_quant"
    at = T0.replace(month=8, day=10)
    engine = Engine(pg)
    onboarding = Onboarding(engine)
    save_facts_with_first_year_passes(
        onboarding, pg, "student", at, programme="cse", semester=5, goals=[(old, True)],
        hours_per_week=5, session_minutes=15,
    )
    before_term = onboarding.semester_plan("student", at)
    store = PgStore(pg)
    store.migrate()
    loop = CoreLoop(store)
    skills = engine.kg.goal_needs(old).keys() | engine.kg.goal_needs(new).keys()
    questions, _ = engine.kg.study_material(tuple(sorted(skills)))
    loop.register_items([
        Item(qid, skill, f"kg:{fmt}", fmt, 4 if fmt == "mcq" else None, 5.0)
        for skill, rows in questions.items() for qid, fmt in rows
    ])
    before_week = loop.plan_week(onboarding, "student", at)
    later = at + timedelta(minutes=1)
    onboarding.save_facts("student", later, goals=[(old, False), (new, True)])
    assert [(g.goal_id, g.leading) for g in planner_store.goals_at(pg, "student", later)] == [
        (new, True), (old, False)
    ]
    after_term = onboarding.semester_plan("student", later)
    after_week = loop.plan_week(onboarding, "student", later)

    assert after_term["assumed_passes"] == before_term["assumed_passes"]
    assert after_term["semesters"] != before_term["semesters"]
    assert after_term["academic_year"]["course_goal_value"] != before_term["academic_year"]["course_goal_value"]
    assert after_week["version"] == before_week["version"] + 1

    def practice(record):
        return {b["skill_id"] for b in record["plan"]["blocks"] if b.get("allocation") == "goal"}

    previous, revised = practice(before_week), practice(after_week)
    assert previous & (engine.kg.goal_needs(old).keys() - engine.kg.goal_needs(new).keys())
    assert revised != previous
    assert (revised - previous) & (engine.kg.goal_needs(new).keys() - engine.kg.goal_needs(old).keys())
