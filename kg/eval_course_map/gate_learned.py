import sys, os, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
import graphmap as G, retr, learned as L
from sklearn.linear_model import LogisticRegression
D = retr.D
import run_stage2 as r2
OFFG = {c: v["graph"] for c, v in r2.load_set("off").items()}
def prep(R, off=False):
    ids = {}
    for r in R:
        g = OFFG[r["cid"]] if off else D["courses"][r["cid"]]["graph"]; ids.setdefault(g, retr.pool_of(g))
        drop = set() if off else set(D["course_topics"].get(r["cid"], []))
        r["npar"] = np.array([len([t for t in D["skill_topics"][ids[g][i]] if t not in drop]) for i in r["cand"]])
R = G.collect("orig", "tune"); prep(R); O = G.collect("off", "tune"); prep(O, True)
cids = sorted({r["cid"] for r in R}); fold = lambda r: cids.index(r["cid"]) % 3
cvbest = []
for k in range(3):
    tr = [r for r in R if fold(r) != k]; te = [r for r in R if fold(r) == k]
    m = LogisticRegression(C=1.0, max_iter=500).fit(np.vstack([L.X_of(r) for r in tr]), np.concatenate([[int(int(c) in r["gold"]) for c in r["cand"]] for r in tr]))
    cvbest += [m.predict_proba(L.X_of(r))[:, 1].max() for r in te]
m = LogisticRegression(C=1.0, max_iter=500).fit(np.vstack([L.X_of(r) for r in R]), np.concatenate([[int(int(c) in r["gold"]) for c in r["cand"]] for r in R]))
ob = [m.predict_proba(L.X_of(r))[:, 1].max() for r in O]
print("off topics", len(O), "real topics", len(R))
for g in (0.0, .05, .1, .15, .2, .3, .4):
    print("gate %.2f  real topics kept %.3f   off-subject topics linked (false link) %.3f" % (g, np.mean(np.array(cvbest) >= g), np.mean(np.array(ob) >= g)))
