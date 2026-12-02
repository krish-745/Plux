"""The lab's confident_elo proof rule (wbs/5.lab-flexible-proof). Simulated behaviour only; d017 stays live."""

import pytest

from experiments.prototype_1_3 import kt_engine as kt
from experiments.prototype_1_3 import settings
from experiments.prototype_1_3.schemas import Calibration


@pytest.fixture(autouse=True)
def _restore():
    settings.use("confident")
    yield
    settings.use("baseline")


def _feed(results, items=None):
    s = kt.init_skill("t", Calibration())
    for k, y in enumerate(results):
        it = (items or [f"q{i % 5}" for i in range(len(results))])[k]
        s = kt.update_skill(s, y, 1.2, it, float(k + 1), Calibration())
    return s


def test_default_and_d017_unchanged():
    settings.use("baseline")
    assert settings.ACTIVE["proof_rule"] == "baseline"
    assert settings.PRESETS["d017"]["proof_rule"] == "bar_elo"


def test_uncertainty_shrinks_with_answers():
    a, b = _feed([1.0] * 3), _feed([1.0] * 10)
    assert b.elo_var < a.elo_var < settings.CONF_PRIOR_VAR


def test_steady_student_proves_before_an_erratic_one():
    steady = [1.0] * 30
    erratic = [1.0, 0.0, 1.0] * 10
    first = lambda rs: next((k for k in range(1, 31) if _feed(rs[:k]).proficiency_demonstrated), None)
    assert first(steady) is not None
    assert first(erratic) is None or first(erratic) > first(steady)


def test_two_lucky_answers_never_prove():
    assert not _feed([1.0, 1.0]).proficiency_demonstrated


def test_one_question_repeated_never_proves():
    assert not _feed([1.0] * 20, items=["q0"] * 20).proficiency_demonstrated


def test_latest_miss_blocks_proof():
    s = _feed([1.0] * 25 + [0.0])
    assert not s.proficiency_demonstrated


def test_hinted_pass_moves_the_score_less():
    clean, hinted = _feed([1.0] * 5), _feed([0.6] * 5)
    assert hinted.elo_theta < clean.elo_theta


def test_uncertainty_grows_back_after_a_gap():
    s = kt.init_skill("t", Calibration())
    s = kt.update_skill(s, 1.0, 1.2, "q0", 1.0, Calibration())
    near = kt.update_skill(s, 1.0, 1.2, "q1", 2.0, Calibration())
    far = kt.update_skill(s, 1.0, 1.2, "q1", 200.0, Calibration())
    assert far.elo_var > near.elo_var


def test_middle_setting_is_pinned():
    """Proof-3 (3 Dec): the middle setting, chosen on simulated students only."""
    assert settings.CONF_Z == 1.28
    assert settings.CONF_BAR == 0.75
    assert settings.PRESETS["confident"]["proof_rule"] == "confident_elo"
