"""FSRS-7 in the core loop: the official numbers, the batch maths the tuner uses, due dates and the tuner's guards."""

from __future__ import annotations

import json
import random
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from experiments.core_loop_final import fsrs7
from experiments.core_loop_final.fsrs7 import AGAIN, DEFAULT_WEIGHTS, GOOD, HARD, Fsrs7
from experiments.core_loop_final.fsrs7_tune import Batch, batch_recall, forgetting, tune
from experiments.core_loop_final.reviews import Card

GOLDEN = json.loads((Path(__file__).parent / "fixtures" / "fsrs7_golden.json").read_text())
T0 = datetime(2026, 1, 5, 9, tzinfo=UTC)


def test_recall_matches_official_golden_vectors():
    for pi, t, (s, d, sf), want in GOLDEN["curve"]:
        assert fsrs7.recall_at(GOLDEN["params"][pi], t, s, d, sf) == pytest.approx(want, rel=1e-11, abs=1e-14)


def test_replay_matches_official_golden_vectors():
    """45 full review histories over three weight sets, all four grades, same-day gaps included."""
    for pi, reviews, want in GOLDEN["replay"]:
        got = fsrs7.replay(GOLDEN["params"][pi], [(t, g) for t, g in reviews])
        assert got == pytest.approx((want[0], want[1], want[2]), rel=1e-11)


def _random_cards(seed=0, n=40):
    rng = random.Random(seed)
    cards = []
    for k in range(n):
        at, h = T0, []
        for _ in range(rng.randint(2, 15)):
            h.append((at, rng.choice([AGAIN, HARD, GOOD, GOOD, GOOD])))
            at += timedelta(hours=rng.choice([0.1, 0.5, 3, 20, 26, 70, 200, 700]))
        cards.append((f"learner{k % 13}", h))
    return cards


def test_tuner_batch_matches_runtime_maths():
    cards = [h for _, h in _random_cards()]
    rng = random.Random(1)
    for w in (DEFAULT_WEIGHTS, fsrs7.clip([x * rng.uniform(0.8, 1.25) for x in DEFAULT_WEIGHTS])):
        R = batch_recall(w, Batch(cards))
        for i, h in enumerate(c for c in cards if len(c) >= 2):
            assert list(R[i, 1 : len(h)]) == pytest.approx(Fsrs7(w).predictions(h), rel=1e-12)


def test_old_fsrs6_weights_are_refused():
    with pytest.raises(ValueError, match="34 weights"):
        Fsrs7(tuple(range(1, 22)))


def test_due_dates_follow_retention_and_grades():
    good = [(T0, GOOD), (T0 + timedelta(days=3), GOOD)]
    lo, hi = Fsrs7(retention=0.80).due(good), Fsrs7(retention=0.95).due(good)
    assert hi < lo  # wanting more recall means reviewing sooner
    again = [(T0, GOOD), (T0 + timedelta(days=3), AGAIN)]
    assert Fsrs7().due(again) < Fsrs7().due(good)
    assert Fsrs7().due(again) >= again[-1][0] + timedelta(days=1)  # never due the same day
    r = Fsrs7().recall(good, Fsrs7().due(good))
    assert r == pytest.approx(0.90, abs=1e-6) or Fsrs7().due(good) - good[-1][0] == timedelta(days=1)


def test_card_keeps_same_day_answers():
    c = Card()
    for k, ok in enumerate([True, False, True]):
        c.observe(T0 + timedelta(minutes=10 * k), ok, False)
    assert [g for _, g in c.history] == [GOOD, AGAIN, GOOD]
    assert not c.is_new_day(T0 + timedelta(hours=1)) and c.is_new_day(T0 + timedelta(days=1))


def test_same_day_slip_counts_as_a_lapse_and_later_rights_soften_it():
    """FSRS-7 treats any wrong answer as a lapse, same day or not: a strong card (next review ~150 days out) that
    slips is reviewed again within days. Right answers later that session push it back a little. Recorded here so
    a change to this behaviour is a deliberate one (FSRS7_REPORT.md, "same-day slips")."""
    strong = [(T0 + timedelta(days=d), GOOD) for d in (0, 2, 6, 14, 30)]
    s_at = strong[-1][0]
    slip = strong + [(s_at + timedelta(minutes=5), AGAIN)]
    recovered = slip + [(s_at + timedelta(minutes=8), GOOD), (s_at + timedelta(minutes=12), GOOD)]
    gap = lambda h: (Fsrs7().due(h) - h[-1][0]).total_seconds() / 86400  # noqa: E731
    assert gap(strong) > 100
    assert 1.0 <= gap(slip) < gap(recovered) < 5


def test_default_curve_forgets_and_flat_curve_is_caught():
    assert forgetting(DEFAULT_WEIGHTS) > 0.05
    flat = list(DEFAULT_WEIGHTS)
    flat[24], flat[25], flat[26], flat[23] = 0.01, 0.85, 0.99, 0.01  # slowest decay the bounds allow
    flat[0:3] = [50.0, 100.0, 100.0]
    assert forgetting(flat) < forgetting(DEFAULT_WEIGHTS)


def _simulated_cards(seed, n_learners, scale):
    """Learners whose real forgetting is FSRS-7 with stabilities `scale` times the defaults."""
    rng = random.Random(seed)
    truth = list(DEFAULT_WEIGHTS)
    for i in range(4):
        truth[i] *= scale
    model = Fsrs7(truth)
    cards = []
    for k in range(n_learners):
        for _skill in range(4):
            at, h = T0 + timedelta(hours=rng.random() * 24), [(T0, GOOD)]
            for _ in range(rng.randint(3, 9)):
                at = h[-1][0] + timedelta(days=rng.choice([0.01, 1, 2, 4, 8, 16, 30]))
                p = model.recall(h, at)
                ok = rng.random() < 0.25 + 0.70 * p
                h.append((at, GOOD if ok else AGAIN))
            cards.append((f"L{k}-{seed}", h))
    return cards


def test_tuner_skips_without_enough_reviews():
    out = tune(_random_cards(n=10), DEFAULT_WEIGHTS, min_reviews=1000)
    assert out["adopt"] is False and "reviews" in out["reason"]


def test_tuner_learns_from_logs_and_passes_every_guard():
    cards = _simulated_cards(3, 300, scale=0.3)  # these learners forget much faster than the defaults assume
    out = tune(cards, DEFAULT_WEIGHTS, min_reviews=500, steps=(0.5, 0.25))
    assert out["held_out"]["fitted"] < out["held_out"]["current"]
    assert out["checks"]["still_forgets"]
    assert set(out["checks"]) == {"beats_current", "still_forgets"} and "beats_flat" in out
    assert out["adopt"] == all(out["checks"].values())


def test_tuner_refuses_weights_that_do_not_forget():
    """Logs where learners never forget: the fit flattens the curve, and the forgetting guard says no."""
    rng = random.Random(5)
    cards = []
    for k in range(250):
        at = T0
        h = [(at, GOOD)]
        for _ in range(6):
            at += timedelta(days=rng.choice([1, 5, 20, 60]))
            h.append((at, GOOD if rng.random() < 0.9 else AGAIN))
        cards.append((f"N{k}", h))
    out = tune(cards, DEFAULT_WEIGHTS, min_reviews=500, min_forgetting=0.5, steps=(0.5,))
    assert out["checks"]["still_forgets"] is False and out["adopt"] is False
