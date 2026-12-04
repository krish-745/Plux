"""Checks for the synthetic calibration experiment."""

import math

import pytest

from experiments.knowledge_tracing_study import calibration_next as cal


def test_posterior_batch_matches_sequential_and_preserves_uncertainty():
    rows = [(cal.likelihoods(theta, 0.25, 1.2, 0.2), y) for theta, y in [(-1.0, 0), (0.2, 1), (1.1, 1), (-0.5, 0)]]
    posterior = cal.prior()
    for probabilities, outcome in rows:
        posterior = cal.update(posterior, probabilities, outcome)
    assert posterior == pytest.approx(cal.batch(rows), abs=1e-14)
    assert sum(posterior) == pytest.approx(1)
    mean, sd, low, high = cal.summary(posterior)
    assert low <= mean <= high
    assert 0 < sd < cal.summary(cal.prior())[1]


def test_correct_answers_shift_difficulty_down_and_uncertainty_changes_likelihood():
    probs = cal.likelihoods(0, 0, 1, 0.2)
    correct = cal.prior()
    incorrect = cal.prior()
    for _ in range(12):
        correct = cal.update(correct, probs, 1)
        incorrect = cal.update(incorrect, probs, 0)
    assert cal.summary(correct)[0] < 0 < cal.summary(incorrect)[0]
    assert cal.likelihoods(1, 1, 1, 0.2) != pytest.approx(cal.likelihoods(1, 0, 1, 0.2))
    assert cal.information(cal.prior(), probs) > 0


def test_pilot_is_reproducible_balanced_and_evaluated():
    result = cal.run_pilot(8, "information_aware", n=12)
    assert result == cal.run_pilot(8, "information_aware", n=12)
    assert result["counts"] == [2] * len(cal.ITEMS)
    assert result["max_incremental_batch_difference"] < 1e-12
    assert 0 <= result["brier"] <= 1
    assert math.isfinite(result["log_loss"])
    assert len(result["items"]) == len(cal.ITEMS)
    with pytest.raises(ValueError):
        cal.run_pilot(8, "unknown", n=12)
