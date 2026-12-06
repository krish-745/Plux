"""Check the public weekly planner and answer path against Postgres."""

import json
from datetime import date, timedelta
from pathlib import Path

import pytest

from experiments.core_loop_final.planner.engine import Engine
from experiments.core_loop_final.planner.evidence import AnswerEvent
from experiments.core_loop_final.planner.onboarding import Onboarding
from experiments.core_loop_final.tests.planner.conftest import T0, save_facts_with_first_year_passes

FIXTURE = Path(__file__).resolve().parent / "fixtures" / "adobe_case_1_study_load.json"  # copy of evals/fixtures/


def test_minor_eligibility_study_focus_requires_consent(pg):
    onboarding = Onboarding(Engine(pg))
    at = T0.replace(month=2, day=2)
    save_facts_with_first_year_passes(onboarding, pg, "student", at, programme="cse", semester=2, hours_per_week=5, session_minutes=25,
        constraints={"semester_plan": {"cpi": 7.2, "spi_last": 7.2}},
    )
    before = onboarding.weekly_plan("student", at)["plan"]
    eligibility = before["minor_eligibility"]
    assert eligibility["message"] == "Your CPI is 7.2. You need at least 7.5 to apply for a minor."
    assert "semester 2" in eligibility["academic_focus_offer"]
    assert not before["split"]["minor_academic_focus"]

    after = onboarding.set_minor_academic_focus("student", at + timedelta(minutes=1), enabled=True)["plan"]
    assert after["split"]["minor_academic_focus"]
    assert after["split"]["target_academic_minutes"] > before["split"]["target_academic_minutes"]
    assert after["split"]["target_academic_minutes"] > after["split"]["target_goal_minutes"]
    assert after["minor_eligibility"]["cpi"] == 7.2
    assert after["budget_minutes"] == before["budget_minutes"]

    declined = onboarding.set_minor_academic_focus("student", at + timedelta(minutes=2), enabled=False)["plan"]
    assert not declined["split"]["minor_academic_focus"]
    assert declined["minor_eligibility"]["academic_focus_offer"] is None


@pytest.mark.parametrize("case_index", [0, 1])
def test_hours_cut_preserves_required_work_and_reports_shortfall(pg, case_index):
    fixture = json.loads(FIXTURE.read_text())
    scenario = fixture["scenarios"][case_index]
    at = T0.replace(month=12, day=7)
    onboarding = Onboarding(Engine(pg))
    save_facts_with_first_year_passes(onboarding, pg, "student", at, programme="cse", semester=5, hours_per_week=fixture["initial_weekly_hours"],
        session_minutes=25, constraints={"weekly_plan": {"items": scenario["items"]}},
    )
    initial = onboarding.weekly_plan("student", at)
    changed_at = at + timedelta(minutes=1)
    onboarding.save_facts("student", changed_at, hours_per_week=fixture["admin_patch"]["weekly_hours_available"])
    record = onboarding.weekly_plan("student", changed_at)

    assert record["version"] == initial["version"] + 1
    assert record["plan"]["week_start"] == date.fromisoformat(fixture["week"]).isoformat()
    assert record["plan"]["budget_minutes"] == record["plan"]["minutes"] == 300
    for key, value in scenario["expected"].items():
        assert record["plan"][key] == value
    assert all(block["minutes"] <= 25 for block in record["plan"]["blocks"])
    assert onboarding.weekly_plan("student", changed_at) == record
    assert onboarding.weekly_history("student", changed_at) == [initial, record]


def test_answer_saves_a_replan_and_does_not_change_semester_courses(pg):
    onboarding = Onboarding(Engine(pg))
    save_facts_with_first_year_passes(onboarding, pg, "student", T0, programme="cse", semester=5, hours_per_week=1, session_minutes=5,
        goals=[("goal_software_engineer", True)],
    )
    initial = onboarding.weekly_plan("student", T0)
    action = initial["plan"]["next_action"]
    assert action and action["source"] == "kg_questions"
    answer = AnswerEvent("weekly-miss", "student", action["item_id"], False, T0 + timedelta(minutes=1),
                         time_spent_s=60)
    updated = onboarding.weekly_answer(answer)

    assert updated["version"] == initial["version"] + 1
    assert updated["change"]["reason"] == "weekly_check_missed"
    assert updated["change"]["event_id"] == answer.event_id
    assert updated["plan"]["course_ids"] == initial["plan"]["course_ids"]
    assert updated["plan"]["spent_minutes"] == 1
    assert updated["plan"]["minutes"] + updated["plan"]["spent_minutes"] <= 60
    assert all(block["item_id"] != answer.question_id for block in updated["plan"]["blocks"])
    assert onboarding.weekly_answer(answer) == updated
    assert onboarding.weekly_history("student", T0) == [initial, updated]


def test_weak_and_strong_answers_change_the_next_activity(pg, monkeypatch):
    from experiments.core_loop_final.planner import store
    from experiments.core_loop_final.planner.engine import ENGINE_VERSION
    from experiments.core_loop_final.planner.mastery import PRACTISING, SkillState

    onboarding = Onboarding(Engine(pg))
    engine = onboarding.eng
    kg = engine.kg
    # Pick actual released, keyed questions and isolate a two-skill path from the wider curriculum.
    all_skills = tuple(row[0] for row in pg.execute("SELECT DISTINCT canonical FROM kg_skill_canonical"))
    questions, _ = kg.study_material(all_skills)
    parent, child = next(
        (parent, child)
        for child in sorted(questions)
        for parent in kg.prereqs(child)
        if len(questions.get(parent, [])) >= engine.cfg.proven_min_items + 1
        and any(set(kg.tags(question)) == {parent} for question, _ in questions[parent])
    )
    question = next(question for question, _ in questions[parent] if set(kg.tags(question)) == {parent})
    old_passes = tuple(q for q, _ in questions[parent] if q != question)[:engine.cfg.proven_min_items - 1]
    ordered_questions = dict(questions)
    ordered_questions[parent] = [(q, fmt) for q, fmt in questions[parent] if q == question or q not in old_passes]
    monkeypatch.setattr(kg, "study_material",
                        lambda skills: ({k: ordered_questions[k] for k in skills if k in ordered_questions}, {}))
    monkeypatch.setattr(onboarding.diag, "_best_question",
                        lambda student, theta, choices: next((pick for pick in choices if pick[0] == question), choices[0]))
    monkeypatch.setattr(kg, "prereqs", lambda skill: (parent,) if skill == child else ())
    monkeypatch.setattr(kg, "goal_needs", lambda goal: {child: 1.0})
    monkeypatch.setattr(onboarding, "semester_plan", lambda student, at: {"semesters": {5: []}})

    for student, correct in (("weak", False), ("strong", True)):
        save_facts_with_first_year_passes(onboarding, pg, student, T0, programme="cse", semester=5, hours_per_week=1, session_minutes=5,
                              goals=[("goal_software_engineer", True)])
        store.save_state(
            pg, SkillState(student, parent, theta=6, var=0.04, b_ref=0, passed_items=old_passes,
                           status=PRACTISING, n_answers=len(old_passes), updated_at=T0),
            ENGINE_VERSION, engine.config_version,
        )
        initial = onboarding.weekly_plan(student, T0)["plan"]
        assert initial["next_action"]["item_id"] == question
        assert initial["held"][child] == [parent]

        answer = AnswerEvent(f"weekly-{student}", student, question, correct, T0 + timedelta(minutes=2),
                             time_spent_s=60, expected_time_s=60)
        revised = onboarding.weekly_answer(answer)["plan"]
        if correct:
            assert child not in revised["held"]
            assert revised["next_action"]["skill_id"] == child
        else:
            assert revised["held"][child] == [parent]
            assert revised["next_action"]["skill_id"] == parent
            assert revised["next_action"]["kind"] == "repair"


def test_year_and_week_show_vacation_exam_and_one_time_budget(pg):
    onboarding = Onboarding(Engine(pg))
    at = T0.replace(month=12, day=7)
    save_facts_with_first_year_passes(onboarding, pg, "calendar-student", at, programme="cse", semester=5, hours_per_week=3, session_minutes=25,
        goals=[("goal_software_engineer", True)],
        constraints={
            "semester_plan": {"cpi": 6.7, "goal_cpi_target": 7.5, "split_preset": "GOAL_SPRINT"},
            "academic_calendar": {"cohort": "continuing_ug"},
            "weekly_plan": {
                "items": [{"id": "make-it-fit", "kind": "exam", "minutes": 100, "exam_date": "2026-12-11"}],
                "available_minutes_by_date": {"2026-12-11": 60, "2026-12-12": 120},
                "other_study_minutes_by_date": {"2026-12-07": 20},
            },
        },
    )
    term = onboarding.semester_plan("calendar-student", at)
    terms = term["academic_year"]["terms"]
    assert set(terms) == {"spring_2026", "summer_2026", "autumn_2026"}
    assert terms["autumn_2026"]["windows"]["first_day_of_instruction"] == "2026-07-28"
    assert terms["autumn_2026"]["course_ids"] == term["semesters"][5]
    assert term["advising_policy"]["mode"] == "PROTECTED_GROWTH"

    weekly = onboarding.weekly_plan("calendar-student", at)["plan"]
    assert weekly["required_minutes_scheduled"] == 60 and weekly["required_shortfall_minutes"] == 40
    assert weekly["calendar_week"][4]["phase"] == "EXAM_WINDOW" and weekly["calendar_week"][4]["vacation"]
    assert weekly["split"]["applied_preset"] == "BALANCED"
    assert weekly["spent_minutes"] == 20
    assert weekly["minutes"] <= 160
    assert weekly["split"]["academic_minutes"] == 0
    assert all(b.get("study_date") == "2026-12-11" for b in weekly["blocks"] if b["kind"] == "exam")
