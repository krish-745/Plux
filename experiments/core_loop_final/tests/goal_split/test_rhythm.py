from datetime import datetime, timezone, timedelta

import pytest

from experiments.core_loop_final.goal_split.rhythm import (
    focus_duration_for,
    practising_recall_candidates,
    review_budget_for_day,
    subject_batch_limits,
)


NOW = datetime(2026, 12, 5, 12, tzinfo=timezone.utc)


def _event(planned, status, actual=None, **extra):
    return {"activity_kind": "problem_solving", "planned_minutes": planned,
            "status": status, "actual_focused_minutes": actual, **extra}


def test_focus_prefers_student_choice_and_rejects_invalid_values():
    assert focus_duration_for([], preference=25)["source"] == "student_preference"
    with pytest.raises(ValueError):
        focus_duration_for([], preference=37)


def test_focus_shortens_only_after_repeated_long_abandonment_and_short_success():
    history = [_event(60, "skipped") for _ in range(3)] + [_event(30, "completed", 30) for _ in range(2)]
    result = focus_duration_for(history, default_minutes=45)
    assert result["minutes"] == 30
    assert result["source"] == "observed_behavior"
    assert result["reason"] == "repeated_long_blocks_skipped_or_abandoned"


def test_focus_ignores_single_skip_and_known_interruptions_and_only_grows_with_learning_checks():
    assert focus_duration_for([_event(60, "skipped")], default_minutes=45)["minutes"] == 45
    interrupted = [_event(60, "skipped", interruption_reason="illness") for _ in range(5)]
    assert focus_duration_for(interrupted, default_minutes=45)["observations"] == 0
    good = [_event(45, "completed", 45, learning_check_satisfactory=True) for _ in range(5)]
    assert focus_duration_for(good)["minutes"] == 50
    no_check = [_event(45, "completed", 45) for _ in range(5)]
    assert focus_duration_for(no_check)["minutes"] == 45


@pytest.mark.parametrize("minutes,count", [(45, 2), (60, 2), (61, 3), (150, 3), (151, 4), (361, 4)])
def test_subject_count_is_a_soft_candidate_and_long_day_is_flagged(minutes, count):
    result = subject_batch_limits(minutes)
    assert result["max_subjects"] == count
    assert result["overlong_day_warning"] is (minutes > 360)
    assert subject_batch_limits(minutes, overrides=True)["max_subjects"] is None


def test_review_budget_reserves_authoritative_due_work_and_never_fills_unused_cap():
    result = review_budget_for_day(phase="EXAM_WINDOW", available_minutes=100,
                                  due_review_minutes=30, unfinished_new_minutes=50,
                                  exam_relevance=0.5)
    assert result["due_review_minutes"] == 30
    assert result["optional_review_minutes"] == 0
    assert result["budget_minutes"] == 30
    assert review_budget_for_day(phase="NORMAL_TERM", available_minutes=100,
                                 due_review_minutes=0, unfinished_new_minutes=0)["budget_minutes"] == 25


def test_review_budget_reports_due_shortfall_and_unknown_new_work_blocks_optional_reviews():
    result = review_budget_for_day(phase="NORMAL_TERM", available_minutes=20,
                                  due_review_minutes=35, unfinished_new_minutes=None)
    assert result["budget_minutes"] == 20
    assert result["due_review_shortfall_minutes"] == 15
    assert result["optional_review_minutes"] == 0


def test_practising_recall_requires_independent_gap_and_excludes_due_or_unknown_skills():
    views = {
        "old": {"status": "PRACTISING", "last_independent_at": NOW - timedelta(days=8)},
        "recent": {"status": "PRACTISING", "last_independent_at": NOW - timedelta(days=2)},
        "due": {"status": "PRACTISING", "last_independent_at": NOW - timedelta(days=8)},
        "proven": {"status": "PROVEN", "last_independent_at": NOW - timedelta(days=12)},
        "unknown": {"status": "PRACTISING"},
    }
    assert practising_recall_candidates(views, at=NOW, due_skill_ids={"due"}) == ["old"]


def test_practising_candidates_are_oldest_first_stable_and_require_timezone():
    views = {
        "z": {"status": "PRACTISING", "last_independent_at": (NOW - timedelta(days=4)).isoformat()},
        "a": {"status": "PRACTISING", "last_independent_at": NOW - timedelta(days=4)},
    }
    assert practising_recall_candidates(views, at=NOW, limit=1) == ["a"]
    with pytest.raises(ValueError):
        practising_recall_candidates(views, at=datetime(2026, 12, 5))
