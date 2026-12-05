"""CoreLoop's read-only learning adapter feeds the verified Prototype 2 weekly scheduler."""

from experiments.core_loop_final.core import AnswerEvent, Item
from experiments.core_loop_final.engine import CoreLoop
from experiments.core_loop_final.store import PgStore
from experiments.core_loop_final.planner.engine import Engine
from experiments.core_loop_final.planner.onboarding import Onboarding
from experiments.core_loop_final.tests.planner.conftest import T0, save_facts_with_first_year_passes


def test_core_loop_weekly_plan_uses_verified_semester_and_persists_event(pg):
    onboarding = Onboarding(Engine(pg))
    save_facts_with_first_year_passes(onboarding, pg, "bridge-student", T0, programme="cse", semester=5,
                                      hours_per_week=10, session_minutes=25,
                                      goals=[("goal_software_engineer", True)])
    semester = onboarding.semester_plan("bridge-student", T0)
    courses = semester["semesters"].get(5, [])
    skills = {skill for course in courses for skill in onboarding.eng.kg.course_skills(course)}
    skills.update(onboarding.eng.kg.goal_needs("goal_software_engineer"))
    questions, _ = onboarding.eng.kg.study_material(tuple(sorted(skills)))
    items = []
    for skill, rows in questions.items():
        for question_id, fmt in rows:
            items.append(Item(question_id, skill, f"kg:{fmt}", fmt, 4 if fmt == "mcq" else None, 5.0))
    assert items, "verified semester and goal should expose released study questions"

    core_store = PgStore(pg)
    core_store.migrate()
    loop = CoreLoop(core_store)
    loop.register_items(items)
    result = loop.plan_week(onboarding, "bridge-student", T0, event_id="bridge-week-1")

    assert result["version"] == 1
    assert result["plan"]["course_ids"] == courses
    assert result["versions"]["engine"] == loop.v.item_version
    assert any(block.get("source") == "kg_questions" for block in result["plan"]["blocks"])
    assert pg.execute("SELECT count(*) FROM cl_week_event WHERE learner_id=%s", ("bridge-student",)).fetchone()[0] == 1
    retry = loop.plan_week(onboarding, "bridge-student", T0, event_id="bridge-week-1")
    assert retry == result

    block = next(block for block in result["plan"]["blocks"] if block.get("source") == "kg_questions")
    item = loop.store.get_item(block["item_id"])
    changed_at = T0.replace(day=T0.day + 1)
    loop.record_answer(AnswerEvent("bridge-session", "bridge-student", item.skill_id, item.id, changed_at,
                                   "practice", True, True, active_ms=3 * 60 * 60 * 1000))
    revised = loop.plan_week(onboarding, "bridge-student", changed_at, event_id="availability-6h",
        event={"type": "availability_change", "weekly_hours": 6,
               "available_minutes_by_date": {changed_at.date().isoformat(): 120}},
        session_history=[{"event_id": "bridge-session", "type": "completed", "actual_minutes": 180}])

    assert revised["event"]["effective_at"] == changed_at.isoformat()
    assert revised["event"]["previous_weekly_minutes"] == 600
    assert revised["snapshot"]["availability"] == 360
    assert revised["snapshot"]["actual_spent_minutes"] == 180
    assert revised["snapshot"]["remaining_minutes"] == 180
    assert revised["plan"]["budget_minutes"] == 360
    assert revised["plan"]["spent_minutes"] == 180
    assert revised["snapshot"]["session_history"][0]["event_id"] == "bridge-session"
