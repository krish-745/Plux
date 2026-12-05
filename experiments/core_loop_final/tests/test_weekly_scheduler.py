from datetime import date

from experiments.core_loop_final.planner.weekly import (
    WorkItem, WeekOptions, _course_queues, _dated_work_assessments, _history_minutes, _learning_views,
)


def test_only_confirmed_dated_exam_work_becomes_assessment_signal():
    options = WeekOptions(items=[
        WorkItem(id="exam-a", kind="exam", minutes=90, course_id="CS101", due_on=date(2026, 12, 12)),
        WorkItem(id="task-b", kind="mandatory", minutes=30),
    ])
    week = [type("Day", (), {"on": date(2026, 12, 7), "phase": "REGULAR"})(),
            type("Day", (), {"on": date(2026, 12, 12), "phase": "EXAM_WINDOW"})()]

    signal, = _dated_work_assessments(options, week, date(2026, 12, 7), {date(2026, 12, 12): 120})

    assert signal.id == "exam-a"
    assert signal.due_on == date(2026, 12, 12)
    assert signal.days_to_exam == 5
    assert signal.phase == "EXAM_WINDOW"
    assert signal.weightage is None and signal.mastery is None
    assert signal.uncovered_minutes == 90
    assert signal.available_minutes == 120
    assert signal.deadline_quality == "verified"


def test_learning_adapter_uses_core_snapshot_and_due_reviews_without_p2_state():
    class Adapter:
        def snapshot(self, learner_id, skill_ids, at):
            assert learner_id == "learner"
            return {"s1": {"status": "practising", "theta": 0.3, "var": 0.5,
                            "mastery_score": 0.61, "answers": 4, "seen_items": ["q1"],
                            "independent_evidence": 3}}

        def due_reviews(self, learner_id, at):
            return [{"skill_id": "s1", "status": "proven", "review_due_now": True,
                     "review_due_at": "2026-12-05T00:00:00+00:00", "last_attempt_at": None,
                     "mastery_score": 0.8, "theta": 0.5, "var": 0.2,
                     "answers": 8, "seen_items": ["q1", "q2"]}]

    view, = _learning_views(Adapter(), "learner", {"s1"}, None).values()

    assert view.status == "due"
    assert view.theta == 0.5
    assert view.seen_items == ("q1", "q2")
    assert view.cautious == 0.0
    assert view.state.last_was_miss is False
    assert view.independent_evidence == 3


def test_weighted_course_queue_gives_each_course_a_first_opportunity():
    def block(course, index):
        return {"course_id": course, "skill_id": f"{course}-s{index}", "item_id": f"{course}-q{index}",
                "reason": "current_course", "serves_goal": False, "serves_academics": True}

    academic, _ = _course_queues(
        [block("a", i) for i in range(4)] + [block("b", i) for i in range(4)],
        course_order=["a", "b"], course_weights={"a": 2.0, "b": 1.0},
    )

    assert [item["course_id"] for item in academic[:2]] == ["a", "b"]
    assert [item["course_id"] for item in academic[:5]].count("a") == 3


def test_session_history_counts_only_timestamped_minutes_in_current_week():
    from datetime import datetime, timezone

    history = [
        {"at": datetime(2026, 12, 7, 10, tzinfo=timezone.utc), "spent_minutes": 20},
        {"at": datetime(2026, 12, 6, 10, tzinfo=timezone.utc), "spent_minutes": 90},
        {"at": "2026-12-08T10:00:00+00:00", "spent_minutes": 15},
    ]

    assert _history_minutes(history, date(2026, 12, 7), date(2026, 12, 8),
                            datetime(2026, 12, 8, 12, tzinfo=timezone.utc)) == (35, 15)
