"""Verify the opt-in weekly path on the research Postgres and KG fixtures."""

import os
from datetime import timedelta

import pytest

from experiments.core_loop_final.goal_split.runtime import AcademicsGoalLoop
from experiments.core_loop_final.core import Item
from experiments.core_loop_final.store import PgStore
from experiments.core_loop_final.planner.engine import Engine
from experiments.core_loop_final.planner.onboarding import Onboarding
from experiments.core_loop_final.tests.planner import conftest

pytestmark = pytest.mark.skipif(not os.environ.get("DATABASE_URL"), reason="Postgres and the KG fixture are required")
pg = conftest.pg
pg_url = conftest.pg_url


def test_candidate_uses_the_real_catalogue_and_persists_replan_receipts(pg):
    student = "split-test"
    at = conftest.T0
    onboarding = Onboarding(Engine(pg))
    conftest.save_facts_with_first_year_passes(
        onboarding, pg, student, at, programme="cse", semester=5, hours_per_week=10, session_minutes=25,
        goals=[("goal_software_engineer", True)],
    )
    course_plan = onboarding.semester_plan(student, at)
    courses = course_plan["semesters"].get(5, [])
    kg = onboarding.eng.kg
    skills = {skill for course in courses for skill in kg.course_skills(course)}
    skills.update(kg.goal_needs("goal_software_engineer"))
    questions, _ = kg.study_material(tuple(sorted(skills)))
    store = PgStore(pg)
    store.migrate()
    loop = AcademicsGoalLoop(store)
    loop.register_items([Item(item, skill, item, fmt, 4 if fmt == "mcq" else None, 5)
                         for skill, rows in questions.items() for item, fmt in rows])

    first = loop.plan_week(onboarding, student, at, event_id="first")
    assert first["plan"]["course_ids"] == courses
    assert first["plan"]["split"]["focus"]["minutes"] == 25
    assert "revision" in first["plan"]["split"]
    assert any(block["source"] == "kg_questions" for block in first["plan"]["blocks"])
    assert loop.plan_week(onboarding, student, at, event_id="first") == first

    changed = at + timedelta(days=1)
    event = {"type": "availability_change", "weekly_total_minutes": 360}
    reduced = loop.plan_week(onboarding, student, changed, event_id="reduce", event=event)
    assert reduced["event"]["previous_weekly_minutes"] == 600
    assert reduced["plan"]["budget_minutes"] == 360
    assert {scenario["budget_minutes"] for scenario in reduced["scenarios"].values()} == {360}
    assert loop.plan_week(onboarding, student, changed, event_id="reduce", event=event) == reduced
    assert pg.execute("SELECT count(*) FROM cl_week_event WHERE learner_id=%s", (student,)).fetchone()[0] == 2
