"""Tests for the vendored S2 mastery score (pure, no database).

Five mastery tests are ported from experiments/core_loop/tests/test_stages.py. The parity and round-trip tests
check the vendored score against the original core_loop MasteryScore where that module is available.
"""

import dataclasses
import json
import random
from datetime import UTC, datetime, timedelta

import pytest

from experiments.core_loop_final.mastery import (
    S2_PARAMS_CUT_070,
    S2_PARAMS_CUT_080,
    MasteryScore,
    Signal,
)

T0 = datetime(2026, 1, 1, tzinfo=UTC)


def sig(item_id="x", family="f1", correct=True, at=T0, kind="practice", hints=0, revealed=False,
        first_exposure=True):
    return Signal(at=at, kind=kind, item_id=item_id, family=family, fmt="mcq", n_options=4, difficulty=5.5,
                  first_correct=correct, final_correct=correct, attempts=1, hints_before_first=hints,
                  hint_kinds=("nudge",) * hints, revealed=revealed, active_ms=None, expected_ms=None,
                  first_exposure=first_exposure, quiz_score=None)


def _run(score, outcomes):
    for i, (fam, correct) in enumerate(outcomes):
        score.update(sig(item_id=f"i{i}", family=fam, correct=correct, at=T0 + timedelta(minutes=i)))


# --- mastery (ported from core_loop/tests/test_stages.py) ---------------------

def test_mastery_six_clean_from_three_families_wants_confirm():
    m = MasteryScore()
    _run(m, [("f1", True), ("f2", True), ("f3", True), ("f1", True), ("f2", True), ("f3", True)])
    assert m.wants_confirm()


def test_mastery_alternating_does_not_want_confirm():
    m = MasteryScore()
    _run(m, [("f1", True), ("f2", False), ("f3", True), ("f1", False), ("f2", True), ("f3", False)])
    assert not m.wants_confirm()


def test_mastery_on_confirm_correct_certifies():
    m = MasteryScore()
    _run(m, [("f1", True), ("f2", True), ("f3", True), ("f1", True), ("f2", True), ("f3", True)])
    assert m.on_confirm(sig(item_id="c1", family="f4", kind="confirm")) is True


def test_mastery_on_confirm_wrong_or_aided_does_not_certify():
    m = MasteryScore()
    _run(m, [("f1", True), ("f2", True), ("f3", True), ("f1", True), ("f2", True), ("f3", True)])
    assert m.on_confirm(sig(item_id="c2", family="f4", correct=False, kind="confirm")) is False
    m2 = MasteryScore()
    _run(m2, [("f1", True), ("f2", True), ("f3", True), ("f1", True), ("f2", True), ("f3", True)])
    assert m2.on_confirm(sig(item_id="c3", family="f4", kind="confirm", hints=1)) is False


def test_mastery_cut_params_and_bad_cut():
    assert MasteryScore(cut=0.80).cut == 0.80
    with pytest.raises(ValueError):
        MasteryScore(cut=0.5)


# --- new API: defaults, reset ------------------------------------------------

def test_default_params_are_the_cut_070_s2_params():
    assert MasteryScore()._score.p == S2_PARAMS_CUT_070
    assert MasteryScore(cut=0.80)._score.p == S2_PARAMS_CUT_080
    assert S2_PARAMS_CUT_070["bar"] == 0.75 and S2_PARAMS_CUT_080["bar"] == 0.85


def test_reset_restarts_the_score_and_keeps_params():
    m = MasteryScore()
    fresh = MasteryScore()
    _run(m, [("f1", True), ("f2", True), ("f3", True), ("f1", True), ("f2", True), ("f3", True)])
    assert m.wants_confirm() and m.score() > fresh.score()
    m.reset()
    assert m.score() == fresh.score()
    assert not m.wants_confirm()
    assert m._score.p == fresh._score.p and m.cut == 0.70


# --- parity and round-trip ---------------------------------------------------

def _random_signals(rng: random.Random, length: int, strong: bool = False) -> list[Signal]:
    """Random answers covering hints, retries, reveals, timing (incl. None), repeats and gaps.

    ``strong`` gives a mostly-correct, unaided learner so the certification gate is actually reached.
    """
    out, at = [], T0
    for _ in range(length):
        at = at + timedelta(seconds=rng.uniform(0.0, 20 * 86400.0))
        if strong:
            hints = 0 if rng.random() < 0.8 else rng.randint(1, 2)
            first = True if rng.random() < 0.9 else rng.choice([False, None])
            final = bool(first is True or rng.random() < 0.5)
            revealed = rng.random() < 0.02
            first_exposure = rng.random() < 0.95
        else:
            hints = rng.randint(0, 2)
            first = rng.choice([True, False, None])
            if first is None:
                final = rng.choice([True, False, None])
            elif first is False:
                final = rng.choice([True, False])      # False then True is a retry
            else:
                final = rng.random() < 0.8
            revealed = rng.random() < 0.15
            first_exposure = rng.random() < 0.7
        fmt = rng.choice(["mcq", "msq", "numeric"])
        out.append(Signal(
            at=at,
            kind=rng.choice(["practice", "confirm"]),
            item_id=f"i{rng.randint(0, 7)}",
            family=rng.choice(["f1", "f2", "f3", "f4"]),
            fmt=fmt,
            n_options=rng.choice([None, 2, 4]),
            difficulty=rng.uniform(1.0, 10.0),
            first_correct=first,
            final_correct=final,
            attempts=rng.randint(1, 3),
            hints_before_first=hints,
            hint_kinds=tuple(rng.choice(["nudge", "step"]) for _ in range(hints)),
            revealed=revealed,
            active_ms=rng.choice([None, rng.randint(100, 60000)]),
            expected_ms=rng.choice([None, rng.uniform(1000.0, 60000.0)]),
            first_exposure=first_exposure,
            quiz_score=None,
        ))
    return out


def _step(score, s: Signal):
    """Apply one signal the way the core loop does: confirms go through on_confirm, the rest through update."""
    if s.kind == "confirm":
        return score.on_confirm(s)
    score.update(s)
    return None


def test_parity_with_original_core_loop_mastery():
    pytest.importorskip("experiments.core_loop.mastery")
    from experiments.core_loop.mastery import MasteryScore as OrigMastery
    try:
        from experiments.knowledge_tracing_study.proof_gates_v2.scores import Signal as OrigSignal
    except ImportError:
        pytest.skip("proof_gates_v2 reference is not in this package")

    fields = [f.name for f in dataclasses.fields(OrigSignal)]
    ours = dataclasses.fields(Signal)
    # S2's fields come first, unchanged; B1PL's extra fields (engine 1.2) follow, all with defaults, and S2 ignores them
    assert [f.name for f in ours[: len(fields)]] == fields
    assert all(f.default is not dataclasses.MISSING for f in ours[len(fields):])

    for seed in range(300):
        rng = random.Random(seed)
        new, old = MasteryScore(), OrigMastery()
        for s in _random_signals(rng, rng.randint(1, 25), strong=seed % 2 == 0):
            o = OrigSignal(**{k: getattr(s, k) for k in fields})
            r_new, r_old = _step(new, s), _step(old, o)
            assert (r_new is None) == (r_old is None)
            if r_new is not None:
                assert r_new == r_old, f"on_confirm differs (seed {seed})"
            assert abs(new.score() - old.score()) <= 1e-12, f"score differs (seed {seed})"
            assert new.wants_confirm() == old.wants_confirm(), f"wants_confirm differs (seed {seed})"


def test_round_trip_gives_identical_behaviour():
    rng = random.Random(12345)
    m = MasteryScore()
    for s in _random_signals(rng, 15):
        _step(m, s)

    # Through JSON text as well, so the dict is proven JSON-safe.
    restored = MasteryScore.from_dict(json.loads(json.dumps(m.to_dict())))
    assert restored.to_dict() == m.to_dict()

    for s in _random_signals(rng, 10):
        assert _step(m, s) == _step(restored, s)
        assert m.score() == restored.score()
        assert m.wants_confirm() == restored.wants_confirm()
    assert restored.to_dict() == m.to_dict()
