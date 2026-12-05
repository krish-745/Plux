"""Cold-start prior for IRT difficulty b of XES3G5M items never seen in calibration.

Features per item = [question-content embedding (zeros if missing)] + [simple
metadata features]. A standardised, optionally PCA-reduced, weighted ridge
regression with intercept maps features to b. numpy only, fully deterministic.
"""

from __future__ import annotations

import json

import numpy as np

SIMPLE_FEATURE_NAMES = (
    "is_mcq",
    "n_options",
    "log1p_len_content",
    "n_kc_routes",
    "log1p_len_analysis",
)


def load_embeddings(path) -> dict[int, np.ndarray]:
    """Load a qid(str) -> list-of-floats JSON into qid(int) -> float32 vector."""
    with open(path, encoding="utf-8") as fh:
        raw = json.load(fh)
    return {int(qid): np.asarray(vec, dtype=np.float32) for qid, vec in raw.items()}


def simple_features(questions: dict) -> dict[int, np.ndarray]:
    """Per qid: [is_mcq, n_options, log1p(len(content)), n_kc_routes, log1p(len(analysis))]."""
    out: dict[int, np.ndarray] = {}
    for qid, q in questions.items():
        content = q.get("content", "") or ""
        analysis = q.get("analysis", "") or ""
        options = q.get("options", {}) or {}
        out[int(qid)] = np.array(
            [
                1.0 if q.get("type") == "单选" else 0.0,
                float(len(options)),
                np.log1p(len(content)),
                float(len(q.get("kc_routes", []) or [])),
                np.log1p(len(analysis)),
            ],
            dtype=np.float32,
        )
    return out


class RidgePrior:
    """Standardise X, optionally project onto top `pca_dims` principal axes of the
    standardised training X, then fit a weighted ridge regression with intercept."""

    def __init__(self, alpha: float = 10.0, pca_dims: int | None = 64):
        if alpha < 0:
            raise ValueError("alpha must be >= 0")
        if pca_dims is not None and pca_dims < 1:
            raise ValueError("pca_dims must be >= 1 or None")
        self.alpha = float(alpha)
        self.pca_dims = pca_dims
        self._fitted = False

    def _standardise(self, X: np.ndarray) -> np.ndarray:
        return (X - self._mu) / self._sd

    def _project(self, Z: np.ndarray) -> np.ndarray:
        return Z if self._comp is None else Z @ self._comp

    def fit(self, X: np.ndarray, b: np.ndarray, w: np.ndarray | None = None) -> "RidgePrior":
        X = np.asarray(X, dtype=np.float64)
        b = np.asarray(b, dtype=np.float64).ravel()
        if X.ndim != 2 or X.shape[0] != b.shape[0]:
            raise ValueError("X must be 2-D with one row per entry of b")
        n, d = X.shape
        w = np.ones(n) if w is None else np.asarray(w, dtype=np.float64).ravel()
        if w.shape[0] != n or np.any(w < 0) or w.sum() <= 0:
            raise ValueError("w must be non-negative, one per row, with positive sum")

        self._mu = X.mean(axis=0)
        sd = X.std(axis=0)
        sd[sd < 1e-12] = 1.0
        self._sd = sd
        Z = self._standardise(X)

        if self.pca_dims is not None and self.pca_dims < d:
            _, _, vt = np.linalg.svd(Z, full_matrices=False)
            k = min(self.pca_dims, vt.shape[0])
            self._comp = vt[:k].T
        else:
            self._comp = None
        Z = self._project(Z)

        w_sum = w.sum()
        x_bar = (w @ Z) / w_sum
        y_bar = (w @ b) / w_sum
        Zc = Z - x_bar
        bc = b - y_bar
        gram = Zc.T @ (Zc * w[:, None]) + self.alpha * np.eye(Z.shape[1])
        rhs = Zc.T @ (w * bc)
        self.coef_ = np.linalg.lstsq(gram, rhs, rcond=None)[0]
        self.intercept_ = float(y_bar - x_bar @ self.coef_)
        self._fitted = True
        return self

    def predict(self, X: np.ndarray) -> np.ndarray:
        if not self._fitted:
            raise RuntimeError("RidgePrior must be fitted before predict")
        X = np.asarray(X, dtype=np.float64)
        return self._project(self._standardise(X)) @ self.coef_ + self.intercept_


def choose_alpha(X, b, w, alphas=(0.1, 1, 10, 100, 1000), folds=5, seed=0) -> float:
    """Pick the ridge alpha with lowest weighted K-fold CV MSE (deterministic folds).

    Each candidate uses RidgePrior(alpha=a) with its default pca_dims.
    """
    X = np.asarray(X, dtype=np.float64)
    b = np.asarray(b, dtype=np.float64).ravel()
    n = X.shape[0]
    w = np.ones(n) if w is None else np.asarray(w, dtype=np.float64).ravel()
    if folds < 2 or folds > n:
        raise ValueError("folds must be between 2 and n")

    rng = np.random.default_rng(seed)
    perm = rng.permutation(n)
    fold_of = np.empty(n, dtype=np.int64)
    fold_of[perm] = np.arange(n) % folds

    best_alpha, best_mse = None, np.inf
    for a in alphas:
        sq_err = 0.0
        for f in range(folds):
            train = fold_of != f
            test = ~train
            model = RidgePrior(alpha=float(a)).fit(X[train], b[train], w[train])
            resid = model.predict(X[test]) - b[test]
            sq_err += float(np.sum(w[test] * resid**2))
        mse = sq_err / float(w.sum())
        if mse < best_mse:
            best_alpha, best_mse = a, mse
    return float(best_alpha)


def build_matrix(qids, emb: dict, feats: dict) -> np.ndarray:
    """Rows = [embedding (zeros if qid missing from emb), simple features], float32."""
    qids = [int(q) for q in qids]
    emb_dim = len(next(iter(emb.values()))) if emb else 0
    if emb_dim == 0:
        raise ValueError("emb is empty; cannot infer embedding dimension")
    feat_dim = len(next(iter(feats.values()))) if feats else 0
    out = np.zeros((len(qids), emb_dim + feat_dim), dtype=np.float32)
    for i, q in enumerate(qids):
        vec = emb.get(q)
        if vec is not None:
            out[i, :emb_dim] = vec
        out[i, emb_dim:] = feats[q]
    return out
