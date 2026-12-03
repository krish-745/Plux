import importlib
import math
import os
from pathlib import Path

import pytest

if not os.environ.get("T020_PATH") or not (Path(os.environ["T020_PATH"]) / "experiments" / "t020").is_dir():
    pytest.skip("T020_PATH not set (checkout of wbs/5.1-research)", allow_module_level=True)

P = importlib.import_module("evals.t020_plus")
Obs = P.M.Obs


def _o(correct, b=0.0, unseen=True, kind="check"):
    return Obs("i", b, correct, False, unseen, kind, 1.0)


def test_guess_floor_lowers_credit_for_a_right_answer():
    plain, guess = P.EloPlus(None, "c"), P.EloPlus(None, "c", guess=0.25)
    assert guess.predict(0.0) == pytest.approx(0.25 + 0.75 * 0.5)
    plain.observe(_o(True))
    guess.observe(_o(True))
    assert guess.theta < plain.theta  # a right answer on a guessable item proves less


def test_warm_start_uses_claim_shrunk_by_half():
    P._CUR["h"] = {"id": "S1", "mastery": {"c": 0.7}, "claim_bias": 0.0}
    m = P.EloPlus(None, "c", warm=True)
    c = P._claim(P._CUR["h"], "c")
    assert m.theta == pytest.approx(0.5 * math.log(c / (1 - c)))
    assert P._claim(P._CUR["h"], "c") == c  # seeded: same claim on rerun
    P._CUR["h"] = None


def test_fast_k_moves_more_early_then_settles():
    fast = P.EloPlus(None, "c", fastk=True)
    fast.observe(_o(True))
    first = fast.theta
    for _ in range(30):
        fast.observe(_o(True))
    before = fast.theta
    fast.observe(_o(True))
    assert first > 0.4 * 0.5 and (fast.theta - before) < first


def test_flat_detector_needs_ten_and_no_improvement():
    f = P.Flat()
    for c in [1, 0, 1, 0, 0] + [0, 1, 0, 0, 0]:
        f.observe(_o(bool(c)))
    assert f.flag()
    g = P.Flat()
    for c in [0, 0, 0, 0, 0] + [1, 1, 0, 1, 1]:
        g.observe(_o(bool(c)))
    assert not g.flag()
