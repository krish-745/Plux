import numpy as np

from experiments.core_loop.fastk import FastK as CoreFastK
from experiments.knowledge_tracing_study.xes3g5m_coldstart import models as m
from experiments.knowledge_tracing_study.xes3g5m_coldstart.run import calibrate, score


def test_fastk_matches_core_loop():
    ours, core = m.FastK(), CoreFastK()
    s = ours.new_skill(None)
    item = {"format": "mcq", "options": ["a", "b", "c", "d"]}
    from experiments.core_loop.fastk import guess
    c = guess(item)
    for b, y in [(0.3, 1), (-0.5, 0), (1.2, 1), (0.0, 1)]:
        assert abs(ours.predict(s, b, c) - core.p(item, b)) < 1e-12
        ours.observe(s, b, c, y)
        core.observe(item, b, bool(y))


def test_probabilities_in_bounds_and_predict_before_observe():
    g = m.LearnerState()
    for model in [m.FastK(), m.FastK(True), m.Laplace1PL(), m.Grid1PL(), m.Grid1PL(0.5, True, 1.0), m.BKT()]:
        s = model.new_skill(g)
        for b, c, y in [(0, 0.25, 1), (2, 0.02, 0), (-3, 0.02, 1)]:
            p = model.predict(s, b, c)
            assert 0 <= p <= 1
            model.observe(s, b, c, y)


def test_calibrate_recovers_difficulty():
    rng = np.random.default_rng(0)
    n_u, n_i = 400, 30
    th, b = rng.normal(0, 1, n_u), rng.normal(0, 1, n_i)
    u = np.repeat(np.arange(n_u), n_i)
    q = np.tile(np.arange(n_i), n_u)
    c = np.full(len(u), 0.02)
    y = (rng.random(len(u)) < c + (1 - c) / (1 + np.exp(-(th[u] - b[q])))).astype(float)
    _, bh = calibrate(u, q, y, c, n_i)
    assert np.corrcoef(bh, b)[0, 1] > 0.95


def test_score_paired_diff_zero_for_identical_models():
    y = np.array([1, 0, 1, 1, 0, 1.0])
    p = np.array([0.7, 0.4, 0.6, 0.8, 0.3, 0.5])
    rows = score({"fastk": p, "copy": p.copy()}, y, np.zeros(6, int), np.array([1, 1, 2, 2, 3, 3]), draws=50)
    r = [x for x in rows if x["model"] == "copy" and x["bucket"] == "0"][0]
    assert r["diff_vs_fastk"] == 0 and r["ci95"] == [0.0, 0.0]
