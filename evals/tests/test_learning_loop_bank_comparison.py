"""Check a fixed-learner comparison against the PostgreSQL-backed planner."""

import os

import pytest

from evals.learning_loop.bank_comparison import compare_banks
from evals.learning_loop.question_wave import generate_wave
from evals.metamorphic import run as meta


def test_same_learner_and_skill_in_each_bank_arm(tmp_path, monkeypatch):
    if not os.environ.get("P1_TEST_DB_ADMIN") or not os.environ.get("P1_TEST_DB", "").startswith("funda_test_"):
        pytest.skip("Set a disposable P1_TEST_DB_ADMIN and funda_test_ database for the bank comparison")
    monkeypatch.setenv("P1_DATA_DIR", str(tmp_path))
    assert meta._ensure_env_and_db(), "Disposable PostgreSQL server is unavailable"
    report = compare_banks(
        generate_wave(wave="priority"), students=("S026", "C001"),
        reference_groups=generate_wave(wave="first"), replay_limit=-1,
    )
    selected = {row["student"]: row for row in report["selection"]["selected"]}
    assert set(selected) == {"S026", "C001"}
    for student, arms in report["journeys"].items():
        assert set(arms) == {"shipped", "reference_drafts", "with_drafts"}
        assert all(journey["scenario"] == selected[student] for journey in arms.values())
    before, after = (report["intake"][arm] for arm in ("shipped", "with_drafts"))
    assert before["profiles"] == after["profiles"] == 2
    assert before["budget_overruns"] == after["budget_overruns"] == 0
    assert after["held_on_empty_pool_pairs"] < before["held_on_empty_pool_pairs"]
    assert report["replay"]["with_drafts"]["proof"] > report["replay"]["shipped"]["proof"]
    assert report["replay"]["with_drafts"]["fresh_return_review_passed"] == 1
