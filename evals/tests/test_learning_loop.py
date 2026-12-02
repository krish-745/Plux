"""Exercise the learner-loop report against an explicitly selected disposable DB."""
import json
import os
from pathlib import Path

import pytest

from evals.learning_loop.run import SCENARIOS, STUDY_GAP_DAYS, Scenario, build_report, evaluate_bank_and_policy
from evals.metamorphic import run as meta


def test_shared_journeys_and_all_loaded_skill_pools(tmp_path, monkeypatch):
    if not os.environ.get("P1_TEST_DB_ADMIN") or not os.environ.get("P1_TEST_DB"):
        pytest.skip("Set a disposable P1_TEST_DB_ADMIN and P1_TEST_DB to run the learner loop")
    monkeypatch.setenv("P1_DATA_DIR", str(tmp_path))
    assert meta._ensure_env_and_db(), "Disposable PostgreSQL server is unavailable"
    report = build_report(meta.build_world(), include_coverage=True)
    if output := os.environ.get("FUNDA_LEARNING_LOOP_REPORT"):
        Path(output).write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    assert [row["scenario"]["student"] for row in report["journeys"]] == [s.student for s in SCENARIOS]
    for row in report["journeys"]:
        snapshots = row["snapshots"]
        initial = snapshots["initial"]
        after_proof = snapshots["after_proof"]
        after_goal = snapshots["after_goal_change"]
        after_gap = snapshots["after_gap"]
        after_return = snapshots["after_budget_change"]
        assert row["proof"]["submitted"] == after_proof["evidence"] - initial["evidence"]
        assert after_goal["goal"] == row["scenario"]["next_goal"]
        assert not row["lost_proven_on_goal_change"]
        assert after_gap["day"] == pytest.approx(after_goal["day"] + STUDY_GAP_DAYS)
        assert after_gap["evidence"] == after_goal["evidence"] == after_return["evidence"]
        assert after_return["budget_minutes"] < initial["budget_minutes"]
        for phase, snapshot in snapshots.items():
            assert snapshot["planned_minutes"] <= snapshot["budget_minutes"]
            if phase != "after_gap":
                assert not snapshot["violations"]

    # The clock advances the learner state without refreshing the stored plan.
    # This is a tracked baseline issue, with validity restored when the return replans.
    cse, mechanical = report["journeys"]
    assert cse["snapshots"]["after_gap"]["violations"]
    assert cse["snapshots"]["after_gap"]["plan_version"] == cse["snapshots"]["after_goal_change"]["plan_version"]
    assert cse["proof"]["submitted"] == 7 and not cse["proof"]["demonstrated"]
    assert mechanical["eligible_quiz_items"] == 0
    assert report["status"] == "BLOCKED"
    assert {(row["student"], row["stage"]) for row in report["blockers"]} == {
        ("S026", "proof"), ("C001", "proof"), ("S026", "after_gap"),
    }

    coverage = report["coverage"]
    assert coverage["all"]["skills"] > coverage["prerequisites"]["skills"]
    all_skills = coverage["all"]
    assert all_skills["zero_eligible"] == all_skills["zero_mapped"] + all_skills["mapped_but_zero_eligible"]
    assert coverage["all"]["below_minimum"] == len(coverage["generation_candidates"])
    assert len({row["skill"] for row in coverage["generation_candidates"]}) == len(coverage["generation_candidates"])
    assert coverage["all"]["eligible_generated_skill_question_pairs"] > 0
    zero_pool = sum(row["eligible_quizzes"] == 0 for row in coverage["generation_candidates"])
    assert zero_pool == all_skills["zero_eligible"]
    assert any(
        row["skill"] == "area_moment_of_inertia" and row["eligible_quizzes"] == 0
        and "me" in row["programmes"]
        for row in coverage["generation_candidates"]
    )


def test_candidate_proof_and_fresh_return_share_a_persisted_journey(tmp_path, monkeypatch):
    if not os.environ.get("P1_TEST_DB_ADMIN") or not os.environ.get("P1_TEST_DB"):
        pytest.skip("Set a disposable P1_TEST_DB_ADMIN and P1_TEST_DB to run the learner loop")
    monkeypatch.setenv("P1_DATA_DIR", str(tmp_path))
    assert meta._ensure_env_and_db(), "Disposable PostgreSQL server is unavailable"
    world = meta.build_world()

    stock_picker = build_report(world, scenarios=SCENARIOS[:1], prerequisite_policy=True)["journeys"][0]
    fresh_picker = build_report(
        world, scenarios=SCENARIOS[:1], prerequisite_policy=True, include_ranking=True, fresh_review=True,
    )["journeys"][0]
    assert stock_picker["proof"] == fresh_picker["proof"]
    assert stock_picker["proof"]["demonstrated"]
    assert stock_picker["first_return_review"]["outcome"] == "due target review offered no fresh eligible quiz"
    assert stock_picker["first_return_review"]["fresh_eligible_pool"] > 0

    review = fresh_picker["first_return_review"]
    assert not fresh_picker["lost_proven_on_goal_change"]
    assert fresh_picker["ranking_perturbation"]["sweep_eligibility_stable"]
    assert review["retained_proof_in_perfect_answer_replay"]
    assert review["after"]["evidence"] == fresh_picker["snapshots"]["after_budget_change"]["evidence"] + 1
    assert not review["after"]["violations"]
    assert review["after"]["planned_minutes"] <= review["after"]["budget_minutes"]


def test_mechanical_bank_and_policy_factorial(tmp_path, monkeypatch):
    if not os.environ.get("P1_TEST_DB_ADMIN") or not os.environ.get("P1_TEST_DB", "").startswith("funda_test_"):
        pytest.skip("Set a disposable P1_TEST_DB_ADMIN and a funda_test_ database for staged questions")
    from evals.learning_loop.question_families import generate
    from prototype.api import db

    monkeypatch.setenv("P1_DATA_DIR", str(tmp_path))
    assert meta._ensure_env_and_db(), "Disposable PostgreSQL server is unavailable"
    items = generate(seed=0, quick_only=True)
    report = evaluate_bank_and_policy(
        items, graph="me", scenario=Scenario("C001", "normal_shear_stress", "GOAL_AI"),
    )
    if output := os.environ.get("FUNDA_LEARNING_LOOP_FACTORIAL_REPORT"):
        Path(output).write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    assert report["assumed_admission_draft_questions"] == 12
    for arm, row in report["arms"].items():
        staged = arm in {"bank_only", "bank_and_policy"}
        assert row["eligible_quiz_items"] == (12 if staged else 0)
        assert row["proof"]["demonstrated"] is staged
        assert len(row["prerequisite_policy"]["original_holds_cleared"]) == (5 if staged else 0)
        assert not row["lost_proven_on_goal_change"]
        if staged:
            review = row["first_return_review"]
            assert review["retained_proof_in_perfect_answer_replay"]
            assert not review["after"]["violations"]
            assert review["after"]["planned_minutes"] <= review["after"]["budget_minutes"]
    with db.cursor() as cursor:
        cursor.execute("SELECT count(*) AS count FROM kg_nodes WHERE id = ANY(%s)", ([item["id"] for item in items],))
        assert cursor.fetchone()["count"] == 0
