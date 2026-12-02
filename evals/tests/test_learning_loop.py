"""Exercise the learner-loop report over an isolated packaged release."""

import pytest

from evals.learning_loop.__main__ import _fixtures
from evals.learning_loop.adapters import DEFAULT_RELEASE, load_release, offline_world
from evals.learning_loop.run import SCENARIOS, STUDY_GAP_DAYS, build_report


@pytest.fixture(scope="session")
def loop_release():
    return load_release(DEFAULT_RELEASE)


@pytest.fixture
def loop_world(loop_release):
    with offline_world(loop_release) as world:
        world.fixtures, _ = _fixtures()
        yield world


def test_shared_journeys_and_all_loaded_skill_pools(loop_world):
    report = build_report(loop_world, include_coverage=True, prerequisite_policy=True, fresh_review=True)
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

    for row in report["journeys"]:
        if row["first_return_review"].get("retained_proof_in_perfect_answer_replay"):
            after = row["first_return_review"]["after"]
            assert after["evidence"] == row["snapshots"]["after_budget_change"]["evidence"] + 1
            assert not after["violations"]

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
