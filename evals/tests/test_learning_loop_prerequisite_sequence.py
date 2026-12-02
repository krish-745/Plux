"""Replay prerequisite selection from fixed development checkpoints."""

from evals.learning_loop.prerequisite_sequence import FIRST, SECOND, STUDENTS, compare_sequence
from evals.tests.test_learning_loop import loop_release, loop_world  # noqa: F401


def test_paired_second_prerequisite(loop_world):
    report = compare_sequence(loop_world)
    assert report["t3_unlock"] == "routine"
    assert set(report["cases"]) == set(STUDENTS)
    for case in report["cases"].values():
        initial, checkpoint = case["intake"], case["first_only"]
        checks = [(FIRST, case["first_check"])]
        snapshots = [initial, checkpoint]
        assert checkpoint["event_count"] == initial["event_count"] + case["first_check"]["attempts"]
        if checkpoint["proven"][FIRST]:
            for name in ("stock_second", "targeted_second"):
                arm = case[name]
                assert arm["before"] == checkpoint
                assert arm["after"]["event_count"] == checkpoint["event_count"] + arm["check"]["attempts"]
                checks.append((SECOND, arm["check"]))
                snapshots.append(arm["after"])
        else:
            assert "stock_second" not in case and "targeted_second" not in case
        for snapshot in snapshots:
            assert snapshot["fixed_inputs"]
            assert snapshot["planned_minutes"] <= snapshot["budget_minutes"] == initial["budget_minutes"]
            assert not snapshot["violations"]
        for topic, check in checks:
            result, events = check["result"], check["events"]
            assert result["error"] is None
            assert len({event["item_id"] for event in events}) == result["submitted"] == len(events)
            assert all(event["topic"] == topic and event["attempts"] == 1 and event["score"] == 100 for event in events)
            assert all(all(event["proof"][field] for field in ("eligible", "unseen", "strong")) for event in events)
