"""The retention pipeline (engine/RETENTION_PIPELINE.md): scheduler swap, shadow log, pooled FSRS, personal scale."""

from __future__ import annotations

import json
import random
from datetime import datetime, timedelta
from pathlib import Path

import pytest

from engine import schedule_review
from engine.cards import Graph, load_card_map
from engine.fsrs import (
    DEFAULT_WEIGHTS,
    FsrsScheduler,
    adopt_if_better,
    fit_pooled,
    ladder_log_loss,
    load_weights,
    log_loss,
)
from engine.personal import TopicCoeffs, fit_topic_coeffs, student_scale
from engine.review import LADDER, Review, retention_level
from engine.review_log import history_from_rows, review_rows, score_rows
from engine.types import Evidence

DATA = Path(__file__).resolve().parents[1] / "data"
T0 = datetime(2026, 11, 1, 9, 0)


@pytest.fixture(scope="module")
def card():
    graph = Graph.from_graph_json(json.loads((DATA / "graph.sample.json").read_text()))
    return load_card_map(DATA / "cards.sample.json", graph).cards["arrays"]


def ev(card, id, day, passed=True, kind="review", strength="strong"):
    return Evidence(id, sorted(card.leaves)[0], passed, strength, T0 + timedelta(days=day), kind=kind)


def rv(day, passed=True, grade=None):
    return Review(T0 + timedelta(days=day), passed, "review", grade or (3 if passed else 1), f"r{day}")


# ---- step 1: swappable scheduler ---------------------------------------------------------------------------

def test_default_scheduler_is_still_the_ladder(card):
    assert schedule_review(card, [ev(card, "a", 0, kind="check")]) == T0 + timedelta(days=1)


def test_another_scheduler_plugs_in_without_touching_the_caller(card):
    evs = [ev(card, "a", 0, kind="check"), ev(card, "r1", 1)]
    d = schedule_review(card, evs, FsrsScheduler())
    assert d > T0 + timedelta(days=1)
    assert schedule_review(card, []) is None and schedule_review(card, [], FsrsScheduler()) is None


def test_bucket_level_is_nine_tenths_on_the_ladder_due_date_and_falls_after(card):
    evs = [ev(card, "a", 0, kind="check")]
    assert retention_level(card, evs, T0 + timedelta(days=1)) == pytest.approx(0.9)
    assert retention_level(card, evs, T0 + timedelta(days=30)) < 0.5
    assert retention_level(card, [], T0) is None


# ---- step 3: FSRS-6 -----------------------------------------------------------------------------------------

def test_fsrs_matches_the_t020_reference_implementation():
    pytest.importorskip("experiments.t020.schedulers")
    from experiments.t020.schedulers import FSRS
    rng = random.Random(3)
    for _ in range(25):
        ref, mine, h, day = FSRS(), FsrsScheduler(), [rv(0)], 0
        ref.start(0.0)
        for _ in range(8):
            day = max(ref.next_day(), day + 1) + rng.choice([0, 0, 3])
            ok = rng.random() < 0.8
            ref.record(float(day), ok)
            h.append(rv(day, ok))
            assert mine.due(h) == T0 + timedelta(days=ref.next_day())


def test_fsrs_level_is_about_ninety_percent_on_its_due_date_and_a_lapse_shortens_the_interval():
    s = FsrsScheduler()
    h = [rv(0), rv(2), rv(8)]
    assert s.level(h, s.due(h)) == pytest.approx(0.9, abs=0.03)
    assert s.due(h + [rv(20, False)]) - (T0 + timedelta(days=20)) < s.due(h) - (T0 + timedelta(days=8))


def test_default_weights_load_without_a_params_file(tmp_path):
    assert load_weights(tmp_path / "none.json") == DEFAULT_WEIGHTS


# ---- step 2: shadow mode and the log -------------------------------------------------------------------------

def test_log_replays_the_due_dates_the_live_scheduler_gave(card):
    evs = [ev(card, "a", 0, kind="check"), ev(card, "r1", 1), ev(card, "r2", 4), ev(card, "r3", 11, passed=False)]
    rows = review_rows(card, evs, shadows=[FsrsScheduler()])
    assert rows == review_rows(card, list(reversed(evs)), shadows=[FsrsScheduler()])  # order does not matter
    assert rows[0]["live"] is None and rows[0]["gap_days"] is None
    for i, row in enumerate(rows[1:], start=1):
        assert row["live"]["due"] == schedule_review(card, evs[:i]).isoformat()
        assert set(row["shadows"]) == {"fsrs"} and row["gap_days"] > 0
    assert rows[3]["grade"] == 1 and rows[3]["passed"] is False
    assert [r["live"]["rung"] for r in rows[1:]] == [0, 1, 2]


def test_a_scheduler_can_be_replayed_from_stored_rows_alone(card):
    evs = [ev(card, "a", 0, kind="check"), ev(card, "r1", 1), ev(card, "r2", 4), ev(card, "r3", 11, passed=False)]
    rows = review_rows(card, evs, shadows=[FsrsScheduler()])
    for i, row in enumerate(rows[1:], start=1):
        before = history_from_rows(rows[:i])
        assert LADDER.due(before).isoformat() == row["live"]["due"]
        assert FsrsScheduler().due(before).isoformat() == row["shadows"]["fsrs"]["due"]


def test_scoring_ranks_every_scheduler_in_the_log(card):
    hist = card_history([(2, True), (6, True), (20, False), (3, True), (9, True)])
    evs = [Evidence(r.evidence_id, sorted(card.leaves)[0], r.passed, "strong", r.at, kind=r.kind) for r in hist]
    out = score_rows(review_rows(card, evs, shadows=[FsrsScheduler()]))
    assert set(out) == {"ladder", "fsrs"} and all(v["answers"] > 0 and v["log_loss"] > 0 for v in out.values())


# ---- step 3: pooled fit and the guard ----------------------------------------------------------------------------
# These use small hand-built histories with an unmistakable signal. Real data carries about 0.01 nats of signal per
# answer (experiments/retention/REPORT.md, e6), so a real fit needs thousands of answers, not dozens.

def card_history(gaps_ok):
    """Proof on day 0, then reviews after the given gaps (days) with the given outcomes."""
    h, day = [Review(T0, True, "check", 3, "a")], 0
    for gap, ok in gaps_ok:
        day += gap
        h.append(Review(T0 + timedelta(days=day), ok, "review", 3 if ok else 1, f"r{day}"))
    return h


REMEMBERS = [card_history([(2, True), (6, True), (20, True), (60, True), (120, True)]) for _ in range(30)]
FORGETS = [card_history([(2, True), (6, False), (4, False), (3, False), (5, False)]) for _ in range(30)]


def test_pooled_fit_beats_the_defaults_on_students_who_remember_longer():
    fit = fit_pooled(REMEMBERS[:15])
    held = REMEMBERS[15:]
    assert log_loss(held, lambda: FsrsScheduler(fit["weights"])) < log_loss(held, lambda: FsrsScheduler())


def test_guard_adopts_a_real_gain_and_rejects_a_fit_from_the_wrong_population():
    fit = fit_pooled(REMEMBERS[:15])["weights"]
    held = [card_history([(3, True), (8, True), (25, True), (70, True), (110, True)]) for _ in range(30)]
    gain = adopt_if_better(fit, held)  # same kind of student, different gaps: a real held-out gain over both baselines
    assert gain["adopt"] is True and gain["fitted"] < gain["base"] and gain["fitted"] < gain["ladder"]
    stale = adopt_if_better(fit, FORGETS)  # weights fitted on people who remember, used on people who forget
    assert stale["adopt"] is False and stale["fitted"] > stale["base"]
    assert set(stale) == {"adopt", "fitted", "base", "ladder"}


def test_fit_stays_inside_its_bounds_and_reports_edges():
    fit = fit_pooled(REMEMBERS, sweeps=3)
    assert 0.1 <= fit["weights"][20] <= 0.8
    fitted = [i for i in (0, 1, 2, 3, 8, 9, 10, 11)]
    assert all(DEFAULT_WEIGHTS[i] * 0.25 <= fit["weights"][i] <= DEFAULT_WEIGHTS[i] * 4 for i in fitted)
    assert isinstance(fit["edge"], list)
    assert ladder_log_loss(REMEMBERS) > 0


# ---- step 4: per-student scale and topic features ------------------------------------------------------------------

def test_student_scale_follows_the_student_only_as_answers_accumulate():
    assert student_scale([], DEFAULT_WEIGHTS) == 1.0
    assert student_scale(FORGETS, DEFAULT_WEIGHTS) < 0.7          # forgets fast: shorter intervals
    assert student_scale(REMEMBERS, DEFAULT_WEIGHTS) > 1.3        # remembers long: longer intervals
    one = student_scale(FORGETS[:1], DEFAULT_WEIGHTS)
    assert student_scale(FORGETS, DEFAULT_WEIGHTS) < one <= 1.0   # one card moves it less than thirty


def test_topic_coefficients_find_the_sign_of_a_difficulty_effect():
    items = [(1.0, 0.0, h) for h in FORGETS[:15]] + [(0.0, 0.0, h) for h in REMEMBERS[:15]]  # hard topics fade
    c = fit_topic_coeffs(items, DEFAULT_WEIGHTS)
    assert c.difficulty < 0 and c.prereq_fading == 0.0
    assert TopicCoeffs().multiplier(1, 1) == 1.0 and c.multiplier(1, 0) < 1.0


def test_a_scale_changes_the_schedule_in_the_expected_direction(card):
    h = card_history([(2, True), (6, True)])
    assert FsrsScheduler(scale=0.5).due(h) < FsrsScheduler().due(h) < FsrsScheduler(scale=2.0).due(h)
