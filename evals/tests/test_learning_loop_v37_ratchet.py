"""Keep the v37 development census tied to its released inputs."""

from evals.learning_loop.__main__ import _fixtures
from evals.learning_loop.adapters import offline_world
from evals.learning_loop.bank_comparison import _intake_summary
from evals.learning_loop.cohort import build_intake
from evals.tests.test_learning_loop import loop_release  # noqa: F401


def test_v37_zero_eligible_held_pool_ratchet(loop_release):
    assert loop_release.sha256 == "a6dd65d6e75007143dcd93ee830b09caf227fb00a1a682d470f04a33a133fc20"
    assert loop_release.bank_sha == "7ae3ae3c77df5801c5b94e829decc159bd2a5188584a04eab33482439b249425"
    assert loop_release.graph_sha256 == "db0b802fa56fda3dcc157f231c4bcf4ac8b99c7621841d3c580dd3f7dfe3bb9e"
    with offline_world(loop_release) as world:
        world.fixtures, _ = _fixtures()
        intake = build_intake(world)
    summary = _intake_summary(intake["profiles"])
    assert intake["counts"]["with_verifier_errors"] == 0
    assert summary["intake_errors"] == summary["budget_overruns"] == 0
    assert (summary["learners_with_empty_held_pool"], summary["first_weeks"], summary["held_on_empty_pool_pairs"]) == (
        93, 132, 1524,
    )
