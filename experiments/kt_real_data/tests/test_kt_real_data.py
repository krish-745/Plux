"""Checks for the DBE-KT22 study. Synthetic inputs only, except the loader test, which skips when the dataset zip
(kept outside the repo, licence forbids redistribution) is absent."""

from __future__ import annotations

from datetime import datetime, timedelta

import numpy as np
import pytest

from experiments.core_loop_final.items import Answer, ItemConfig, anchor, calibrate_bank
from experiments.knowledge_tracing_study.xes3g5m_coldstart import models as X
from experiments.kt_real_data import data as D
from experiments.kt_real_data import metrics as M
from experiments.kt_real_data.mastery_rules import Streak
from experiments.kt_real_data.predict import answers_of, design
from experiments.kt_real_data.step4 import nightly

T0 = datetime(2020, 3, 1, 10, 0)


def ev(student, skill, question, minutes, y, n_skills=1):
    return D.Event(student, skill, question, T0 + timedelta(minutes=minutes), y, False, 30.0, False, 4, 2, n_skills)


def test_answers_of_groups_the_skills_of_one_answer():
    evs = [ev("s", "a", "q1", 0, 1, 2), ev("s", "b", "q1", 0, 1, 2), ev("s", "a", "q2", 1, 0), ev("s", "a", "q1", 5, 1)]
    assert [len(a) for a in answers_of(evs)] == [2, 1, 1]


def test_design_does_not_leak_an_answer_into_its_second_skill():
    """Both skills of a multi-skill answer see the same learner-wide state: the answer is learned after both."""
    evs = {"s": [ev("s", "a", "q1", 0, 1, 2), ev("s", "b", "q1", 0, 1, 2), ev("s", "c", "q2", 1, 0)]}
    xs, ys, _ = design(evs, {"q1": 0.0, "q2": 0.0}, {"q1": 0.25, "q2": 0.25}, X.lkt_features)
    np.testing.assert_array_equal(xs[0], xs[1])
    assert not np.array_equal(xs[1], xs[2])  # the next answer does see it
    assert ys.tolist() == [1, 1, 0]


def test_metrics_on_known_values():
    y = np.array([1, 0, 1, 0])
    assert M.log_loss(np.full(4, 0.5), y) == pytest.approx(np.log(2))
    assert M.brier(np.full(4, 0.5), y) == pytest.approx(0.25)
    assert M.auc(np.array([0.9, 0.1, 0.8, 0.2]), y) == pytest.approx(1.0)
    assert M.auc(np.full(4, 0.5), y) == pytest.approx(0.5)


def test_paired_bootstrap_of_identical_models_is_zero():
    ll = np.random.default_rng(0).random(200)
    r = M.paired_bootstrap(ll, ll, np.repeat(np.arange(20), 10))
    assert r["diff"] == 0 and r["lo"] == 0 and r["hi"] == 0


def test_streak_proves_after_three_right():
    s = Streak(3)
    assert [s.step(ev("s", "a", f"q{i}", i, y), {}) for i, y in enumerate([1, 1, 0, 1, 1, 1])] == [
        False, False, False, False, False, True]


def test_core_anchor_resets_a_lone_update_to_its_seed():
    """The finding of step 4C: anchoring only tonight's updated items undoes their shift (one item: back to seed)."""
    assert anchor({"q": 2.0}, {"q": 0.0}) == {"q": 0.0}
    cfg = ItemConfig()
    answers = [Answer(0.0, 0.3, 0.0, 1.0, 1.0, 0.25)] * 30  # every learner of average ability got it wrong
    new, _ = calibrate_bank({}, {"q": 0.0}, {"q": answers}, cfg)
    assert new["q"][0] == pytest.approx(0.0)
    moved, _ = nightly({}, {"q": 0.0}, {"q": answers}, "no_anchor")
    assert moved["q"][0] > 1.0


@pytest.mark.skipif(not D.DEFAULT_ZIP.exists(), reason="DBE-KT22 zip not present")
def test_loader_counts():
    d = D.load()
    assert len(d.events) == 299_566
    assert d.dropped_hidden == 3_564 and d.dropped_repeats == 351
    assert len({(e.student, e.question) for e in d.events}) == 158_389 - 351  # hidden rows dropped, then repeats
    train, test = D.splits(d)["cv0"]
    assert not train & test
