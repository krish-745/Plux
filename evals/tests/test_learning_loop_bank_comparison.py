"""Check paired release comparison on fixed synthetic development inputs."""

from evals.learning_loop.__main__ import _fixtures
from evals.learning_loop.bank_comparison import compare_banks
from evals.learning_loop.candidate_bank import BankArm, default_reference
from evals.tests.test_learning_loop import loop_release  # noqa: F401


def test_same_learner_cases_and_policy_in_each_bank_arm(loop_release):
    shipped = BankArm(loop_release)
    reference = default_reference(loop_release)
    fixtures, _ = _fixtures()
    inputs = tuple((sid, path) for sid, path in fixtures if sid in {"S026", "C001"})
    assert 0 < len(reference.question_ids) < len(shipped.question_ids)
    report = compare_banks(shipped, reference, inputs, seed=0, policy="candidate")
    banks = report["bank_comparison"]
    assert banks["mode"] == "released_membership_counterfactual"
    assert banks["targeted_skills"] > 0
    assert banks["paired_cases"] == len(inputs)
    for arm in ("shipped", "reference"):
        intake = banks[arm]["intake"]
        assert intake["first_weeks"] == len(inputs)
        assert intake["intake_errors"] == intake["budget_overruns"] == 0
        assert banks[arm]["longitudinal"]["attempted"] == banks["paired_cases"]
        assert banks[arm]["longitudinal"]["error"] == 0
