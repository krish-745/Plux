"""Checks that the study's models are the ones we mean (README.md section 6)."""

from __future__ import annotations

import random
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import numpy as np

from engine.fsrs import FsrsScheduler
from engine.review import Review
from experiments.fsrs_real_data import data as D
from experiments.fsrs_real_data.models import (
    W6_DEFAULT,
    W7_DEFAULT,
    fsrs6_recall,
    fsrs7_parts,
    fsrs7_recall,
    ladder_recall,
)

TZ = ZoneInfo("Australia/Sydney")


def _toy_dataset(seed=0, n_students=30):
    rng = random.Random(seed)
    answers = []
    for s in range(n_students):
        t = datetime(2020, 3, 1, 9, tzinfo=TZ)
        for _ in range(rng.randint(3, 25)):
            t += timedelta(hours=rng.choice([0.2, 1, 5, 20, 30, 70, 200, 500]))
            answers.append(
                D.Answer(
                    f"s{s}", f"q{rng.randint(0, 5)}", t, rng.random() < 0.7, rng.random() < 0.1, rng.uniform(5, 120)
                )
            )
    q_kcs = {f"q{i}": [f"k{i % 3}"] + ([f"k{(i + 1) % 3}"] if i == 5 else []) for i in range(6)}
    ds = D.Dataset(answers, q_kcs, {f"q{i}": 4 for i in range(6)}, {}, "toy", 0)
    students = {a.student for a in answers}
    med, fb = D.median_seconds(answers, students)
    return ds, students, med, fb


def test_fsrs6_matches_engine_replay():
    ds, students, med, fb = _toy_dataset()
    b = D.build(ds, students, med, fb, same_day=False)
    rng = random.Random(1)
    for w in (W6_DEFAULT, tuple(x * rng.uniform(0.7, 1.4) for x in W6_DEFAULT)):
        R = fsrs6_recall(w, b)
        for i, h in enumerate(b.histories):
            revs = [Review(at, ok, "answer", g, f"r{j}") for j, (at, g, ok) in enumerate(h)]
            preds = FsrsScheduler(w).replay(revs, predict=True)[3]
            ours = [R[i, j] for j in range(1, len(h))]
            assert len(preds) == len(ours)
            np.testing.assert_allclose([p for _, p in preds], ours, rtol=1e-9)


def test_targets_are_same_in_both_modes():
    ds, students, med, fb = _toy_dataset()
    a = D.build(ds, students, med, fb, same_day=False)
    b = D.build(ds, students, med, fb, same_day=True)
    assert a.target.sum() == b.target.sum() > 0
    assert b.active.sum() > a.active.sum()  # same-day mode feeds more answers
    assert not a.same_day[a.active].any()  # day mode never has two answers on one date


def test_target_is_first_answer_on_a_later_day():
    t0 = datetime(2020, 3, 2, 10, tzinfo=TZ)
    ans = [
        D.Answer("s", "q0", t0 + timedelta(hours=h), ok, False, 30.0)
        for h, ok in ((0, True), (1, False), (26, False), (27, True), (75, True))
    ]
    ds = D.Dataset(ans, {"q0": ["k"]}, {"q0": 4}, {}, "x", 0)
    b = D.build(ds, {"s"}, {"q0": 30.0}, 30.0, same_day=True)
    assert b.target[0, :5].tolist() == [False, False, True, False, True]
    assert b.y[0, 2] == 0.0 and b.y[0, 4] == 1.0
    assert b.same_day[0, :5].tolist() == [False, True, False, True, False]


def test_grade_rule():
    med = {"q": 20.0}
    mk = lambda ok, hint, sec: D.Answer("s", "q", datetime(2020, 1, 1, tzinfo=TZ), ok, hint, sec)  # noqa: E731
    assert D.grade(mk(False, False, 5), med, 20) == D.AGAIN
    assert D.grade(mk(True, True, 5), med, 20) == D.HARD
    assert D.grade(mk(True, False, 31), med, 20) == D.HARD  # > 1.5 x 20 s
    assert D.grade(mk(True, False, 29), med, 20) == D.GOOD
    assert D.grade(mk(True, False, None), med, 20) == D.GOOD


def test_fsrs7_curve_shape():
    w = np.array(W7_DEFAULT)
    t = np.array([0.0, 0.5, 1, 3, 10, 30, 100])
    R, _ = fsrs7_parts(w, t, np.full(7, 5.0), np.full(7, 4.0), np.full(7, 5.0))
    assert abs(R[0] - 1.0) < 1e-12
    assert np.all(np.diff(R) < 0) and R[-1] > 0


def test_fsrs7_good_beats_again():
    t0 = datetime(2020, 3, 2, 10, tzinfo=TZ)

    def run(second_ok):
        ans = [
            D.Answer("s", "q0", t0, True, False, 30.0),
            D.Answer("s", "q0", t0 + timedelta(days=2), second_ok, False, 30.0),
            D.Answer("s", "q0", t0 + timedelta(days=9), True, False, 30.0),
        ]
        ds = D.Dataset(ans, {"q0": ["k"]}, {"q0": 4}, {}, "x", 0)
        return fsrs7_recall(W7_DEFAULT, D.build(ds, {"s"}, {"q0": 30.0}, 30.0, same_day=False))[0, 2]

    assert run(True) > run(False)


def test_ladder_starts_at_one_day():
    ds, students, med, fb = _toy_dataset()
    b = D.build(ds, students, med, fb, same_day=False)
    R = ladder_recall(b)
    m = b.active.copy()
    m[:, 0] = False
    assert np.all((R[m] > 0) & (R[m] <= 1))


# ---------------------------------------------------------------- FSRS-7 reference port (README.md section 13)

GOLDEN = __import__("json").loads(
    (__import__("pathlib").Path(__file__).parent / "fixtures" / "fsrs7_golden.json").read_text()
)


def test_fsrs7_ref_curve_matches_golden():
    from experiments.fsrs_real_data.models import _ref_recall

    for pi, t, (s, d, sf), want in GOLDEN["curve"]:
        got = _ref_recall(np.asarray(GOLDEN["params"][pi]), t, s, sf, d)
        np.testing.assert_allclose(got, want, rtol=1e-11, atol=1e-14)


def test_fsrs7_ref_replay_matches_golden():
    from experiments.fsrs_real_data.models import fsrs7_ref_replay

    for pi, reviews, want in GOLDEN["replay"]:
        np.testing.assert_allclose(fsrs7_ref_replay(GOLDEN["params"][pi], reviews), want, rtol=1e-11)


def test_fsrs7_ref_vectorised_matches_replay():
    """The batch version predicts the same recall at each step as the one-card replay."""
    from experiments.fsrs_real_data.models import _ref_recall, _ref_start, _ref_step, fsrs7_ref_recall

    ds, students, med, fb = _toy_dataset()
    b = D.build(ds, students, med, fb, same_day=True)
    w = np.asarray(W7_DEFAULT)
    R = fsrs7_ref_recall(w, b)
    for i, h in enumerate(b.histories):
        s, sf, d = _ref_start(w, np.array(b.grades[i, 0]))
        for j in range(1, len(h)):
            want = _ref_recall(w, max(b.t[i, j], 0.0), s, sf, d)
            np.testing.assert_allclose(R[i, j], want, rtol=1e-12)
            _, s, sf, d = _ref_step(w, b.t[i, j], b.grades[i, j], s, sf, d)


def test_fsrs7_ref_close_to_wiki_version_on_defaults():
    """The wiki-based fsrs7_recall and the reference port differ only in small details (README.md 13)."""
    from experiments.fsrs_real_data.models import fsrs7_ref_recall

    ds, students, med, fb = _toy_dataset()
    b = D.build(ds, students, med, fb, same_day=True)
    a, r = fsrs7_recall(W7_DEFAULT, b), fsrs7_ref_recall(W7_DEFAULT, b)
    m = ~np.isnan(a)
    assert np.nanmax(np.abs(a[m] - r[m])) < 0.02
