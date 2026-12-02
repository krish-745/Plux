"""No-LLM learned ranker: per-topic z-scored signals -> logistic regression / gradient boosting, cross-validated by course."""
import sys, os, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
import graphmap as G, retr
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import GradientBoostingClassifier
D = retr.D
def X_of(r, P=None):
    F = r["F"]; z = (F - F.mean(1, keepdims=True)) / (F.std(1, keepdims=True) + 1e-9)
    rk = np.argsort(np.argsort(-F[0] * .5 - F[1] * .5)) ; npar = r["npar"]
    return np.vstack([F, z, (1 / (1 + rk))[None], np.log1p(npar)[None]]).T
def add_npar(R):
    for r in R: r["npar"] = np.array([len(D["skill_topics"][_ids[i]]) for i in r["cand"]]) if False else None
def metrics(rows, scores, n, margin, gq, gt=None):
    best = np.array([s.max() for s in scores]); gt = np.percentile(best, gq) if gt is None else gt; tp = fp = fn = 0
    for r, s in zip(rows, scores):
        o = np.argsort(-s)[:n]; top = s[o[0]]; got = {int(r["cand"][i]) for i in o if top >= gt and s[i] >= top - margin}
        tp += len(got & r["gold"]); fp += len(got - r["gold"]); fn += len(r["gold"] - got)
    p = tp / max(tp + fp, 1); rc = tp / max(tp + fn, 1); return p, rc, 1.25 * p * rc / max(.25 * p + rc, 1e-9), gt
if __name__ == "__main__":
    R = G.collect("orig", "tune"); ids = {}
    for r in R:
        g = D["courses"][r["cid"]]["graph"]; ids.setdefault(g, retr.pool_of(g))
        drop = set(D["course_topics"].get(r["cid"], [])); r["npar"] = np.array([len([t for t in D["skill_topics"][ids[g][i]] if t not in drop]) for i in r["cand"]])
    cids = sorted({r["cid"] for r in R}); fold = lambda r: cids.index(r["cid"]) % 3
    for name, mk in (("logreg", lambda: LogisticRegression(C=1.0, max_iter=500, class_weight=None)), ("gbm", lambda: GradientBoostingClassifier(n_estimators=150, max_depth=3, subsample=.8, random_state=0))):
        out = {}
        for k in range(3):
            tr = [r for r in R if fold(r) != k]; te = [r for r in R if fold(r) == k]
            Xtr = np.vstack([X_of(r) for r in tr]); ytr = np.concatenate([[int(int(c) in r["gold"]) for c in r["cand"]] for r in tr])
            m = mk().fit(Xtr, ytr); sc_tr = [m.predict_proba(X_of(r))[:, 1] for r in tr]; sc_te = [m.predict_proba(X_of(r))[:, 1] for r in te]
            for n in (3, 5):
                for mg in (.1, .2, 9):
                    for gq in (0, 25):
                        _, _, _, gt = metrics(tr, sc_tr, n, mg, gq); p, rc, f, _ = metrics(te, sc_te, n, mg, gq, gt)
                        out.setdefault((n, mg, gq), []).append((p, rc, f))
        best = sorted(((np.mean([x[2] for x in v]), np.mean([x[0] for x in v]), np.mean([x[1] for x in v]), k) for k, v in out.items()), reverse=True)[:3]
        if name=="logreg":
            m=mk().fit(np.vstack([X_of(r) for r in R]), np.concatenate([[int(int(c) in r["gold"]) for c in r["cand"]] for r in R]))
            nm=G.FEATS+["z_"+k for k in G.FEATS]+["rank","logpar"]; print("coef", sorted(zip(np.round(m.coef_[0],2),nm),key=lambda x:-abs(x[0]))[:10])
        print(name, [tuple(round(x, 3) if isinstance(x, float) else x for x in b) for b in best])
