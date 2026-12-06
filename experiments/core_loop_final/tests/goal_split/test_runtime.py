from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

import pytest

from experiments.core_loop_final.goal_split.runtime import AcademicsGoalLoop
from experiments.core_loop_final import core
from experiments.core_loop_final.core import AnswerEvent, Item
from experiments.core_loop_final.engine import CoreLoop
from experiments.core_loop_final.store import MemoryStore
from experiments.core_loop_final.planner import calendar_plan, weekly


AT = datetime(2026, 10, 12, 5, tzinfo=UTC)
MONDAY = AT.date()


@pytest.fixture
def onboarding(monkeypatch):
    class Graph:
        def course_skills(self, course):
            return ("shared",) if course == "CS101" else ()

        def goal_needs(self, _goal):
            return {"shared": 0.9, "career": 0.8}

        def prereqs(self, _skill):
            return ()

        def study_material(self, _skills):
            return {"shared": [("old", "numeric"), ("shared-q", "numeric")],
                    "career": [("career-q", "numeric")]}, {}

    profile = SimpleNamespace(semester=5, hours_per_week=10, session_minutes=45, constraints={
        "academic_calendar": {"cohort": "continuing_ug"},
        "semester_plan": {"cpi": 8.2},
    })
    facts = SimpleNamespace(profile=profile, goals=[SimpleNamespace(goal_id="career-goal")])
    term = calendar_plan.TermSnapshot(None, 5, autumn_courses=("CS101",))
    monkeypatch.setattr(weekly.store, "facts_at", lambda *_: facts)
    monkeypatch.setattr(weekly.store, "profile_at", lambda *_: profile)
    return SimpleNamespace(
        eng=SimpleNamespace(conn=None, kg=Graph(), cfg=SimpleNamespace(known_cautious=0.8)),
        semester_plan=lambda *_: {"semesters": {5: ["CS101"]}, "calendar_snapshot": term.to_json()},
    )


def _loop(cls=AcademicsGoalLoop):
    loop = cls(MemoryStore())
    loop.register_items([Item(item, skill, item, "numeric", None, 5)
                         for item, skill in [("old", "shared"), ("shared-q", "shared"), ("career-q", "career")]])
    return loop


def _answer(event, skill, item, at, minutes=0):
    return AnswerEvent(event, "learner", skill, item, at, "practice", True, True, active_ms=minutes * 60000)


def _assert_budget(plan):
    split = plan["split"]
    assert split["academic_minutes"] + split["goal_minutes"] + split["unallocated_minutes"] == split["discretionary_minutes"]
    assert sum(row["minutes"] for row in plan["blocks"]) == plan["minutes"]
    assert plan["minutes"] <= max(0, plan["budget_minutes"] - plan["spent_minutes"])
    for preview in (row for row in plan["blocks"] if row["source"] == "kg_questions"):
        assert sum(row["item_id"] == preview["item_id"] for row in plan["blocks"]) == 1


def test_existing_loop_is_baseline_and_candidate_reuses_evidence_and_recording(onboarding):
    baseline = _loop(CoreLoop)
    candidate = _loop()
    for loop in (baseline, candidate):
        loop.record_answer(_answer("first", "shared", "old", AT - timedelta(days=5)))
    week_options = weekly.WeekOptions(available_minutes_by_date={MONDAY: 60})
    arguments = {"event_id": "plan", "week_options": week_options}
    baseline_plan = baseline.plan_week(onboarding, "learner", AT, **arguments)["plan"]
    planned = candidate.plan_week(onboarding, "learner", AT, **arguments)
    assert candidate.plan_week(onboarding, "learner", AT, **arguments) == planned
    assert "revision" not in baseline_plan["split"]
    plan = planned["plan"]
    recalls = [block for block in plan["blocks"] if block["kind"] == "practising_recall"]
    assert len(recalls) == 1, (plan["blocks"], plan["split"].get("revision"), planned["snapshot"]["skills"])
    recall, = recalls
    assert recall["item_id"] == "shared-q" and recall["mode"] == "PRACTICE"
    assert recall["mastery_certification"] is False
    assert len(candidate.store.log) == 1
    _assert_budget(plan)
    answer = _answer("fresh-answer", "shared", "shared-q", AT + timedelta(minutes=5), minutes=5)
    result = candidate.answer_and_replan(onboarding, answer)
    assert candidate.answer_and_replan(onboarding, answer) == result
    assert result["replan"]["snapshot"]["actual_spent_minutes"] == 5
    assert result["replan"]["snapshot"]["today_actual_spent_minutes"] == 5
    assert result["answer"]["status"] == "practising"
    assert len(candidate.store.log) == 2
    _assert_budget(result["replan"]["plan"])


def test_availability_replan_preserves_history_and_restores_deferred_work(onboarding):
    loop = _loop()
    options = weekly.WeekOptions(items=[
        {"id": "required", "kind": "mandatory", "minutes": 300, "due_on": str(MONDAY + timedelta(days=4))},
        {"id": "optional", "kind": "optional", "minutes": 120},
    ])
    original = loop.plan_week(onboarding, "learner", AT, event_id="initial", week_options=options)
    assert original["plan"]["budget_minutes"] == 600
    tuesday = AT + timedelta(days=1)
    loop.plan_week(onboarding, "learner", tuesday, event_id="completion", event={
        "type": "session_completed", "actual_minutes": 180,
        "commitment_id": "required", "credited_work_minutes": 120,
    })
    wednesday = AT + timedelta(days=2)
    reduced_event = {"type": "availability_change", "weekly_total_minutes": 360,
                     "available_minutes_by_date": {str(wednesday.date()): 180}}
    reduced = loop.plan_week(onboarding, "learner", wednesday, event_id="reduce", event=reduced_event)
    assert loop.plan_week(onboarding, "learner", wednesday, event_id="reduce", event=reduced_event) == reduced
    assert reduced["snapshot"]["actual_spent_minutes"] == 180
    assert reduced["snapshot"]["remaining_minutes"] == 180
    assert reduced["plan"]["required_minutes"] == 180
    assert reduced["plan"]["deferred_optional"][0]["id"] == "optional"
    assert {row["budget_minutes"] for row in reduced["scenarios"].values()} == {360}
    _assert_budget(reduced["plan"])
    with pytest.raises(ValueError, match="event_id"):
        loop.plan_week(onboarding, "learner", wednesday, event_id="reduce",
                       event={**reduced_event, "weekly_total_minutes": 370})
    thursday = wednesday + timedelta(days=1)
    recovered = loop.plan_week(onboarding, "learner", thursday, event_id="restore", event={
        "type": "availability_change", "weekly_total_minutes": 600,
        "available_minutes_by_date": {str(thursday.date()): 420},
    })
    assert recovered["plan"]["spent_minutes"] == 180
    assert not recovered["plan"]["deferred_optional"]
    assert sum(block["minutes"] for block in recovered["plan"]["blocks"] if block["item_id"] == "optional") == 120
    _assert_budget(recovered["plan"])


def test_same_snapshot_replays_identically_and_reports_deadline_shortfall(onboarding):
    options = weekly.WeekOptions(items=[
        {"id": "exam", "kind": "exam", "course_id": "CS101", "minutes": 480, "due_on": str(MONDAY)},
    ])
    event = {"type": "availability_change", "weekly_total_minutes": 360,
             "available_minutes_by_date": {str(MONDAY): 360}}
    result = _loop().plan_week(onboarding, "learner", AT, event=event, week_options=options)
    replay = _loop().plan_week(onboarding, "learner", AT, event=event, week_options=options)
    assert result == replay
    assert result["plan"]["required_shortfall_minutes"] == 120
    assert result["plan"]["split"]["feasibility"]["status"] == "OVERLOADED"
    assert result["scenarios"]["GOAL_SPRINT"]["locked"]
    assert result["plan"]["deferred"][0]["due_on"] == str(MONDAY)
    _assert_budget(result["plan"])


def test_synergy_pass_has_one_minute_charge_and_leaves_normal_queue_available(onboarding):
    loop = _loop()
    result = loop.plan_week(onboarding, "learner", AT, event_id="synergy")
    plan = result["plan"]
    share = plan["split"]
    assert share["synergy_pass_minutes"] == 5
    assert share["overlap_minutes"] == 5
    assert share["academic_minutes"] == 5
    assert share["goal_minutes"] == 5
    assert [block["item_id"] for block in plan["blocks"] if block["is_synergy"]] in [["old"], ["shared-q"]]
    _assert_budget(plan)


def test_focus_uses_persisted_comparable_sessions_and_preserves_required_minutes(onboarding):
    loop = _loop()
    history = [
        {"event_id": str(index), "at": (AT - timedelta(minutes=5 - index)).isoformat(),
         "type": "session_completed" if index > 2 else "session_missed",
         "activity_kind": "problem_solving", "planned_minutes": 30 if index > 2 else 60,
         "actual_focused_minutes": 30 if index > 2 else 0, "actual_minutes": 30 if index > 2 else 0}
        for index in range(5)
    ]
    options = weekly.WeekOptions(items=[{"id": "required", "kind": "mandatory", "minutes": 95}],
                                 available_minutes_by_date={MONDAY: 180})
    loop.plan_week(onboarding, "learner", AT, event_id="observed", week_options=options, session_history=history)
    result = loop.plan_week(onboarding, "learner", AT + timedelta(minutes=1), event_id="after-observations")
    plan = result["plan"]
    assert plan["split"]["focus"]["minutes"] == 30
    assert plan["split"]["focus"]["source"] == "observed_behavior"
    assert plan["required_minutes_scheduled"] == 95
    assert max(block["minutes"] for block in plan["blocks"]) == 30
    _assert_budget(plan)


def test_pending_review_confirmation_preserves_core_loop_mode(onboarding):
    loop = _loop()
    state = core.SkillState("learner", "shared", status="proven", retention="at_risk", pending=core.REVIEW_CONFIRM)
    loop.store.save_skill(state, None)
    options = weekly.WeekOptions(available_minutes_by_date={MONDAY: 5})
    planned = loop.plan_week(onboarding, "learner", AT, event_id="due", week_options=options)
    block, = planned["plan"]["blocks"]
    assert block["kind"] == "review"
    assert block["mode"] == "REVIEW_CONFIRM"
    assert block["mastery_certification"] is False


def test_exam_keeps_unrelated_optional_recall_pending(onboarding):
    loop = _loop()
    loop.record_answer(_answer("previous", "shared", "old", AT - timedelta(days=5)))
    options = weekly.WeekOptions(items=[
        {"id": "exam", "kind": "exam", "course_id": "MA101", "minutes": 20, "due_on": str(MONDAY)},
    ], available_minutes_by_date={MONDAY: 120})
    plan = loop.plan_week(onboarding, "learner", AT, event_id="exam", week_options=options)["plan"]
    assert plan["required_minutes_scheduled"] == 20
    assert plan["split"]["revision"]["paused_optional_recall_skills"] == ["shared"]
    assert not any(block["kind"] == "practising_recall" for block in plan["blocks"])
    assert loop.state("learner", "shared", AT)["status"] == "practising"
    _assert_budget(plan)
