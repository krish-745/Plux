"""Focused contract tests for the reusable deterministic review clock slice."""

from datetime import datetime, timedelta

from evals.learning_loop.reviews import evaluate_review_slice


def test_due_boundary_reads_are_idempotent_and_keep_proof_until_due():
    result = evaluate_review_slice()
    rows = result["due_boundaries"]
    assert rows["before"]["proof"] == "proven"
    assert (rows["before"]["next_plan"]["kind"], rows["before"]["next_plan"]["card_id"]) == (
        "learn", "recursion")
    for boundary in ("at", "after"):
        assert rows[boundary]["proof"] == "review_due"
        assert (rows[boundary]["next_plan"]["kind"], rows[boundary]["next_plan"]["card_id"],
                rows[boundary]["next_plan"]["minutes"]) == ("review", "arrays", 10)
    assert all(row["repeat_read_identical"] for row in rows.values())


def test_steady_passes_climb_ladder_and_keep_proof():
    result = evaluate_review_slice()
    schedule = result["steady_schedule"]
    assert [row["ladder_interval_days"] for row in schedule] == [1, 3, 7, 14]
    assert [row["rung_after_review"] for row in schedule] == [1, 2, 3, 4]
    assert all(row["proof_after_review"] == "proven" for row in schedule)
    assert all(row["plan"]["reason"] == "review_due" for row in schedule)


def test_missed_review_return_and_failed_review_are_distinct():
    result = evaluate_review_slice()
    missed = result["missed_return"]
    assert missed["late_days"] == 21
    assert missed["evidence_count_unchanged"]
    assert missed["proof_without_review"] == "proven"
    assert missed["proof"] == "review_due"
    assert (missed["next_plan"]["kind"], missed["next_plan"]["card_id"],
            missed["next_plan"]["minutes"]) == ("review", "arrays", 10)

    failed = result["failed_return"]
    failed_at = datetime.fromisoformat(failed["review_at"])
    assert failed["proof_after_failed_assessment"] == "practising"
    assert failed["failing_leaves"]
    assert datetime.fromisoformat(failed["next_review"]) == failed_at + timedelta(days=1)
    assert failed["next_plan"]["kind"] == "practise"


def test_clock_advance_refreshes_next_plan_without_changing_evidence():
    refresh = evaluate_review_slice()["plan_read_refresh"]
    assert refresh["model"] == "stateless_engine_recompute"
    assert refresh["changed"] and refresh["evidence_unchanged"]
    assert (refresh["previous_read"]["kind"], refresh["previous_read"]["card_id"]) == ("learn", "recursion")
    assert (refresh["refreshed_read"]["kind"], refresh["refreshed_read"]["card_id"]) == ("review", "arrays")
    assert (refresh["proof_before"], refresh["proof_after"]) == ("proven", "review_due")
    assert refresh["repeat_refreshed_read_identical"]


def test_evaluator_emits_repeatable_json_ready_result():
    result = evaluate_review_slice()
    assert result == evaluate_review_slice()
    assert [(row["minutes_available"], row["next_plan"]["kind"], row["next_plan"]["minutes"])
            for row in result["available_time_sweep"]] == [(5, "review", 5), (10, "review", 10), (20, "review", 10)]
