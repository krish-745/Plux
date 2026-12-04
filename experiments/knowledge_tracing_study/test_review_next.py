"""Tests for the exploratory recall-ranked review policies."""

import pytest

from experiments.knowledge_tracing_study import memory_models, review_next


def test_recall_uses_observed_history_and_elapsed_time():
    model = memory_models.Model("time_logistic", (0.0, 1.0, -1.0, 1.0, -1.0))
    assert review_next.recall(model, [2, 0, 1], 2) > review_next.recall(model, [2, 0, 1], 8)
    assert review_next.recall(model, [2, 0, 1], 2) > review_next.recall(model, [0, 2, 0], 2)


def test_ranked_budgets_and_reproducibility():
    model = memory_models.Model("time_logistic", (0.0, 0.2, -0.2, 0.3, -1.0))
    for mode in ("due_only", "matched_spend"):
        args = (model, 43, "continuous", "power", mode)
        result = review_next.run_ranked(*args, skills=4, days=12, budget=2)
        assert result == review_next.run_ranked(*args, skills=4, days=12, budget=2)
        assert result["spent"] + result["unused"] == 24
        assert result["early"] == 0 if mode == "due_only" else result["spent"] == 24
        assert 0 <= result["fresh_expected_accuracy"] <= 1


def test_partitions_and_budget_rejected_before_fit():
    with pytest.raises(ValueError):
        review_next.benchmark((1,), (2,), (2, 3))
    with pytest.raises(ValueError):
        review_next.benchmark((1,), (2,), (3, 3))
    with pytest.raises(ValueError):
        review_next.benchmark((1,), (2,), (3, 4), skills=2, budget=3)


def test_all_arms_and_matched_spend_on_small_benchmark():
    result = review_next.benchmark((1,), (2,), (3000, 3001), skills=4, days=4, budget=2)
    assert len(result["summary"]) == 2 * 4 * 2 * len(review_next.POLICIES)
    assert {run["policy"] for run in result["runs"]} == set(review_next.POLICIES)
    assert all(run["spent"] == 8 for run in result["runs"] if run["mode"] == "matched_spend")
    assert all(run["early"] == 0 for run in result["runs"] if run["mode"] == "due_only")
    assert all(
        row["fresh_accuracy_difference_vs_d017"]["mean"] == 0 for row in result["summary"] if row["policy"] == "d017"
    )
