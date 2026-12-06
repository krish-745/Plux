"""Tests for core_loop_final.items: parity with prototype_2 (skipped if it cannot be imported) and calibrate_bank."""

from __future__ import annotations

import random

import pytest

from experiments.core_loop_final.items import (
    Answer,
    ItemConfig,
    anchor,
    calibrate_bank,
    guess_floor,
    item_update,
    to_b,
)

try:
    from experiments.core_loop_final.planner import item_params as p2_item_params
    from experiments.core_loop_final.planner.config import Config as P2Config

    P2Config(guess_odds_by_format={})  # the reference this package was vendored from (research branch version)
    HAVE_P2 = True
except ImportError:  # pragma: no cover - depends on the environment
    HAVE_P2 = False

try:
    from experiments.core_loop_final.planner import calibrate as p2_calibrate
except ImportError:  # calibrate is not vendored; its parity test skips
    p2_calibrate = None

needs_p2 = pytest.mark.skipif(not HAVE_P2, reason="prototype_2 reference not present (parity runs on research branch)")
needs_p2_calibrate = pytest.mark.skipif(p2_calibrate is None, reason="planner calibrate is not vendored")

FORMATS = [("mcq", 2), ("mcq", 3), ("mcq", 4), ("mcq", 5), ("mcq", None), ("msq", None), ("numeric", None),
           ("open", None)]


# parity with prototype_2

@needs_p2
@pytest.mark.parametrize("difficulty", list(range(1, 11)))
def test_to_b_matches_prototype_2(difficulty):
    assert to_b(float(difficulty), ItemConfig()) == pytest.approx(
        p2_item_params.to_b(float(difficulty), P2Config()), abs=1e-12)


@needs_p2
def test_to_b_none_matches_prototype_2():
    assert to_b(None, ItemConfig()) == p2_item_params.to_b(None, P2Config()) == 0.0


@needs_p2
@pytest.mark.parametrize("odds", [{}, {"mcq": 2.0, "msq": 0.5}])
@pytest.mark.parametrize("fmt,n_options", FORMATS + [("numeric", 4), ("short", None), (None, None)])
def test_guess_floor_matches_prototype_2(fmt, n_options, odds):
    ours = ItemConfig(guess_odds_by_format=dict(odds))
    theirs = P2Config(guess_odds_by_format=dict(odds))
    assert guess_floor(fmt, n_options, ours) == pytest.approx(
        p2_item_params.guess_floor(fmt, n_options, theirs), abs=1e-12)


def test_guess_floor_values():
    cfg = ItemConfig()
    assert guess_floor("mcq", 4, cfg) == pytest.approx(0.25)
    assert guess_floor("mcq", None, cfg) == pytest.approx(cfg.c_mcq_default)
    assert guess_floor("msq", None, cfg) == pytest.approx(cfg.c_msq)
    assert guess_floor("numeric", None, cfg) == pytest.approx(cfg.c_open)


@needs_p2
@needs_p2_calibrate
def test_item_update_matches_prototype_2_on_random_cases():
    rng = random.Random(20261205)
    ours_cfg, theirs_cfg = ItemConfig(), P2Config()
    for _ in range(200):
        b0 = rng.uniform(-3.0, 3.0)
        var0 = rng.uniform(0.05, 2.0)
        answers_ours, answers_theirs = [], []
        for _ in range(rng.randint(1, 15)):
            fields = dict(
                theta=rng.uniform(-3.0, 3.0),
                var=rng.uniform(0.0, 1.0),
                y=float(rng.random() < 0.5),
                w=rng.uniform(0.1, 1.0),
                a=rng.uniform(0.5, 2.0),
                c=rng.uniform(0.0, 0.3),
            )
            answers_ours.append(Answer(**fields))
            answers_theirs.append(p2_calibrate.Answer(**fields))
        b, v = item_update(b0, var0, answers_ours, ours_cfg)
        b_p2, v_p2 = p2_calibrate.item_update(b0, var0, answers_theirs, theirs_cfg)
        assert abs(b - b_p2) <= 1e-12
        assert abs(v - v_p2) <= 1e-12


# anchor

def test_anchor_centres_shift_on_seeds():
    seeds = {"q1": 0.0, "q2": 1.0, "q3": -1.0}
    new_b = {"q1": 0.6, "q2": 1.2, "q3": -0.6}
    out = anchor(new_b, seeds)
    mean_offset = sum(out[q] - seeds[q] for q in out) / len(out)
    assert mean_offset == pytest.approx(0.0, abs=1e-12)
    # Items move together by one shift: the spread between them is unchanged.
    assert out["q2"] - out["q1"] == pytest.approx(new_b["q2"] - new_b["q1"])


def test_anchor_empty_returns_empty():
    assert anchor({}, {}) == {}


# calibrate_bank

def _answers(n, y, theta=0.0):
    return [Answer(theta=theta, var=0.1, y=y, w=1.0, a=1.0, c=0.0) for _ in range(n)]


def test_tuned_calibration_settings():
    cfg = ItemConfig()
    assert (cfg.item_var0, cfg.min_n, cfg.item_max_shift) == (4.0, 3, 3.0)  # IRT_REPORT.md, tuned on DBE-KT22


def test_below_min_n_answers_stay_unchanged_and_pending():
    cfg = ItemConfig(min_n=10)
    current = {"q1": (0.5, 1.0, 0)}
    seeds = {"q1": 0.0}
    new_map, pending = calibrate_bank(current, seeds, {"q1": _answers(9, 1.0)}, cfg)
    assert new_map["q1"] == (0.5, 1.0, 0)
    assert pending == {"q1"}


def test_min_n_answers_move_and_are_not_pending():
    cfg = ItemConfig(min_n=10)
    current = {"q1": (0.5, 1.0, 0)}
    seeds = {"q1": 0.0}
    new_map, pending = calibrate_bank(current, seeds, {"q1": _answers(10, 1.0)}, cfg)
    b, v, n = new_map["q1"]
    assert b != pytest.approx(0.5)
    assert v < 1.0  # more evidence, less uncertainty
    assert n == 10
    assert pending == set()


def test_items_without_answers_keep_var_and_n_and_move_only_with_the_anchor():
    cfg = ItemConfig()
    current = {"q1": (0.5, 1.0, 0), "q2": (-0.2, 0.4, 12), "q3": (0.7, 1.0, 1)}  # q3 is below min_n: untouched
    seeds = {"q1": 0.0, "q2": 0.0, "q3": 0.0}
    new_map, pending = calibrate_bank(current, seeds, {"q1": _answers(10, 0.0)}, cfg)
    assert new_map["q2"][1:] == (0.4, 12) and new_map["q3"] == (0.7, 1.0, 1)
    assert pending == set()
    shift = new_map["q2"][0] - (-0.2)
    assert sum(new_map[q][0] - seeds[q] for q in ("q1", "q2")) == pytest.approx(0.0, abs=1e-12)
    assert shift != 0.0


def test_easy_answered_item_gets_lower_b_than_hard_answered_item():
    cfg = ItemConfig()
    current = {"easy": (0.0, 1.0, 0), "hard": (0.0, 1.0, 0)}
    seeds = {"easy": 0.0, "hard": 0.0}
    new_map, _ = calibrate_bank(
        current, seeds, {"easy": _answers(10, 1.0), "hard": _answers(10, 0.0)}, cfg)
    assert new_map["easy"][0] < new_map["hard"][0]


def test_a_lone_update_is_not_put_back_on_its_seed():
    """The DBE-KT22 finding (IRT_REPORT.md): anchoring only tonight's updates reset a lone update to its seed."""
    cfg = ItemConfig()
    current = {"q1": (0.0, 1.0, 20), "q2": (0.0, 1.0, 20)}
    seeds = {"q1": 0.0, "q2": 0.0}
    new_map, _ = calibrate_bank(current, seeds, {"q1": _answers(30, 0.0)}, cfg)  # everyone got q1 wrong
    assert new_map["q1"][0] > 0.5  # harder than its seed
    assert new_map["q1"][0] > new_map["q2"][0]


def test_anchoring_keeps_mean_offset_zero_over_the_calibrated_bank():
    cfg = ItemConfig()
    current = {"q1": (0.3, 1.0, 0), "q2": (-0.4, 0.8, 0), "q3": (1.0, 1.0, 0)}
    seeds = {"q1": 0.0, "q2": -0.5, "q3": 1.5}
    new_answers = {"q1": _answers(10, 1.0), "q2": _answers(12, 0.0), "q3": _answers(10, 1.0, theta=1.0)}
    new_map, pending = calibrate_bank(current, seeds, new_answers, cfg)
    assert pending == set()
    offsets = [new_map[q][0] - seeds[q] for q in new_answers]
    assert sum(offsets) / len(offsets) == pytest.approx(0.0, abs=1e-12)


def test_pending_answers_accumulate_across_nights():
    cfg = ItemConfig(min_n=10)
    seeds = {"q1": 0.0}
    state = {"q1": (0.0, 1.0, 0)}
    # Night 1: 6 answers, caller keeps them buffered.
    state, pending = calibrate_bank(state, seeds, {"q1": _answers(6, 1.0)}, cfg)
    assert pending == {"q1"} and state["q1"][2] == 0
    # Night 2: the buffer (6) plus 4 new answers reaches min_n = 10 in one update.
    state, pending = calibrate_bank(state, seeds, {"q1": _answers(10, 1.0)}, cfg)
    assert pending == set() and state["q1"][2] == 10
