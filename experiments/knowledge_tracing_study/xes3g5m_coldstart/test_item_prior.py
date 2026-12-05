import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from item_prior import RidgePrior, build_matrix, choose_alpha  # noqa: E402

ALPHAS = (0.1, 1, 10, 100, 1000)


def _synthetic(n=300, d=20, seed=0):
    rng = np.random.default_rng(seed)
    X = rng.normal(size=(n, d))
    w_true = rng.normal(size=d)
    b = X @ w_true + 0.05 * rng.normal(size=n)
    return X, b


def test_held_out_correlation_and_shape():
    X, b = _synthetic()
    model = RidgePrior(pca_dims=None).fit(X[:200], b[:200])
    pred = model.predict(X[200:])
    assert pred.shape == (100,)
    assert np.corrcoef(pred, b[200:])[0, 1] > 0.9


def test_weighted_fit_predict_shape_on_full_matrix():
    X, b = _synthetic()
    w = np.arange(1, len(b) + 1, dtype=float)
    model = RidgePrior(alpha=1.0, pca_dims=5).fit(X, b, w)
    assert model.predict(X).shape == (len(b),)


def test_choose_alpha_returns_candidate():
    X, b = _synthetic()
    alpha = choose_alpha(X, b, np.ones(len(b)), alphas=ALPHAS, folds=5, seed=0)
    assert alpha in ALPHAS
    assert choose_alpha(X, b, None, alphas=ALPHAS, folds=5, seed=0) == alpha


def test_build_matrix_zero_fills_missing_qid():
    emb = {1: np.ones(4, dtype=np.float32), 2: np.full(4, 2.0, dtype=np.float32)}
    feats = {
        1: np.array([1, 4, 2.0, 1, 3.0], dtype=np.float32),
        2: np.array([0, 0, 1.0, 2, 1.0], dtype=np.float32),
        3: np.array([0, 0, 5.0, 3, 2.0], dtype=np.float32),
    }
    M = build_matrix([1, 3, 2], emb, feats)
    assert M.shape == (3, 4 + 5)
    assert np.all(M[1, :4] == 0)
    assert np.array_equal(M[1, 4:], feats[3])
    assert np.array_equal(M[0, :4], emb[1])
    assert np.array_equal(M[2, 4:], feats[2])
