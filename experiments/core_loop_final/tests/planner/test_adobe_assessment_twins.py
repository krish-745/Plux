"""Adobe cases 5/6: compare weak and strong assessment evidence from the same snapshot."""

from datetime import UTC, datetime, timedelta

import pytest

from experiments.core_loop_final.core import AnswerEvent, Item
from experiments.core_loop_final.engine import CoreLoop
from experiments.core_loop_final.planner.engine import Engine
from experiments.core_loop_final.planner.evidence import AggregateEvent
from experiments.core_loop_final.planner.onboarding import Onboarding
from experiments.core_loop_final.store import PgStore
from experiments.core_loop_final.tests.planner.conftest import save_facts_with_first_year_passes


def test_scheduled_assessment_twins(pg, monkeypatch):
    onboarding = Onboarding(Engine(pg))
    kg = onboarding.eng.kg
    skills = tuple(row[0] for row in pg.execute("SELECT DISTINCT canonical FROM kg_skill_canonical ORDER BY 1"))
    questions, _ = kg.study_material(skills)
    # Select a released assessment and a real one-edge dependency. Isolate that goal
    # so a change in the priority of an unrelated goal cannot hide the comparison.
    parent, child = next(
        (parent, child) for parent in skills if not kg.prereqs(parent) and len(questions.get(parent, ())) >= 2
        for child in kg.dependents(parent) if kg.prereqs(child) == (parent,) and questions.get(child)
        and any(q not in {item for item, _ in questions[parent]} for q, _ in questions[child])
    )
    monkeypatch.setattr(kg, "goal_needs", lambda goal: {child: 1.0})
    at = datetime(2026, 7, 13, 8, tzinfo=UTC)
    student = "assessment-twins"
    save_facts_with_first_year_passes(onboarding, pg, student, at, programme="cse", semester=5,
                                      hours_per_week=6, session_minutes=25, goals=[("goal_software_engineer", True)])
    store = PgStore(pg)
    store.migrate()
    loop = CoreLoop(store)
    registered = {}
    for skill in (parent, child):
        for i, (qid, fmt) in enumerate(questions[skill]):
            registered.setdefault(qid, Item(qid, skill, fmt, fmt, 4 if fmt == "mcq" else None, 5,
                                             "holdout" if skill == parent and i == 0 else "practice"))
    # The preceding history is synthetic. All scheduled questions come from the released graph.
    training = [Item(f"history-{i}", parent, f"history-family-{i % 4}", "numeric", None, 5) for i in range(25)]
    loop.register_items([*registered.values(), *training])
    for i, item in enumerate(training):
        when = at - timedelta(hours=24, minutes=30 - i)
        state = loop.record_answer(AnswerEvent(item.id, student, parent, item.id, when, "practice", True, True,
                                               active_ms=60000))
        if state["pending"] == "confirm":
            break
    assert state["pending"] == "confirm"
    baseline = loop.plan_week(onboarding, student, at, event_id="before")
    initial = baseline["plan"]
    check, = [block for block in initial["blocks"] if block.get("skill_id") == parent]
    assert check["mode"] == "CONFIRM" and initial["held"][child] == [parent]
    pg.commit()
    outcomes = {}
    semester_plans = {}
    for correct in (False, True):
        with pg.transaction(force_rollback=True):
            answer = AnswerEvent("assessment", student, parent, check["item_id"], at + timedelta(minutes=5),
                                 "confirm", correct, correct, active_ms=60000)
            result = loop.answer_and_replan(onboarding, answer)
            assert loop.answer_and_replan(onboarding, answer) == result
            assert CoreLoop(PgStore(pg)).state(student, parent, answer.at)["status"] == result["answer"]["status"]
            outcomes[correct] = result
            semester_plans[correct] = onboarding.semester_plan(student, answer.at)
            if correct:
                due = datetime.fromisoformat(result["answer"]["review_due_at"]) + timedelta(days=1)
                review = loop.plan_week(onboarding, student, due, event_id="review-due")["plan"]
                assert any(block.get("skill_id") == parent and block["kind"] == "review"
                           for block in review["blocks"])
        assert store.get_week_event(student, "assessment") is None
        assert store.get_week_event(student, "before") == baseline
    weak, strong = outcomes[False], outcomes[True]
    assert weak["answer"]["status"] == "practising" and strong["answer"]["status"] == "proven"
    weak_plan, strong_plan = weak["replan"]["plan"], strong["replan"]["plan"]
    assert weak_plan["held"][child] == [parent]
    assert any(b.get("skill_id") == parent and b["item_id"] != check["item_id"] for b in weak_plan["blocks"])
    assert child not in strong_plan["held"]
    assert any(b.get("skill_id") == child for b in strong_plan["blocks"])
    assert all(b.get("skill_id") != parent for b in strong_plan["blocks"])
    assert weak_plan["course_ids"] == strong_plan["course_ids"] == initial["course_ids"]
    assert semester_plans[False] == semester_plans[True]


class ScoreNotReflected(AssertionError):
    """The saved scores do not reach the final evidence state and both planners."""


@pytest.mark.xfail(strict=True, raises=ScoreNotReflected, reason="Aggregate scores are separate from final evidence")
def test_aggregate_scores_reach_final_core_loop_and_both_planners(pg, bank, monkeypatch):
    """The available score writer is separate from the final loop's evidence store."""
    onboarding = Onboarding(Engine(pg))
    skill = bank["skill"]
    monkeypatch.setattr(onboarding.eng.kg, "goal_needs", lambda goal: {skill: 1.0})
    at = datetime(2026, 7, 13, 8, tzinfo=UTC)
    student = "aggregate-twins"
    save_facts_with_first_year_passes(onboarding, pg, student, at, programme="cse", semester=5,
                                     hours_per_week=6, goals=[("goal_software_engineer", True)])
    store = PgStore(pg)
    store.migrate()
    loop = CoreLoop(store)
    pg.commit()
    results = {}
    for score in (0.1, 0.9):
        with pg.transaction(force_rollback=True):
            event = AggregateEvent("score", student, at, score, {skill: 1.0}, paper_weight=5)
            assert onboarding.eng.on_event(event)
            assert onboarding.eng.on_event(event) == []
            results[score] = {
                "engine": onboarding.eng.read(student, skill, at).mastery,
                "final": loop.state(student, skill, at),
                "semester": onboarding.semester_plan(student, at),
                "week": loop.plan_week(onboarding, student, at, event_id="score-plan")["plan"],
            }
    low, high = results[0.1], results[0.9]
    assert low["engine"] < high["engine"]
    unchanged = [field for field in ("final", "semester", "week") if low[field] == high[field]]
    if unchanged:
        raise ScoreNotReflected(f"Scores 0.1 and 0.9 produced identical results for {', '.join(unchanged)}")
