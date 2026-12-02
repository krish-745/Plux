"""No-LLM mapper: several retrieval and graph signals per skill, fused with weights fitted on the tune courses, then a gate and top-n."""
import sys, os, json, itertools
import numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
import retr, emb, run_stage2 as r2
D = retr.D
FEATS = ["name", "ctx", "bm25", "tvote", "hier", "prop", "sib", "crs", "common", "tv3", "pmax"]
def features(P, qv, qtext, sibv, cv=None):
    """Per-skill signals for one topic (arrays over the pool)."""
    s = P.V_name @ qv; c = P.V_ctx @ qv; b = P.bm25(qtext); b = b / b.max() if b.max() > 0 else b
    ts = P.TV @ qv; order = np.argsort(-ts)[:8]; w = np.zeros(len(P.T)); w[order] = np.maximum(ts[order] - ts[order].min(), 0) + 1e-3
    tv = np.array([sum(w[j] for j in ps) for ps in P.parents]); tv = tv / tv.max() if tv.max() > 0 else tv        # topic-to-topic vote
    hier = np.array([max((ts[j] for j in ps), default=0.0) for ps in P.parents])                                  # best parent topic
    base = .5 * s + .5 * c; top = np.argsort(-base)[:3]; tops = set()
    for i in top: tops |= set(P.parents[i])
    prop = np.array([len(tops & set(ps)) / max(len(ps), 1) for ps in P.parents])                                 # shares parents with the top hits
    sib = P.V_name @ sibv
    crs = P.V_name @ cv
    common = np.array([float(D["skills"][x]["graph"] == "common") for x in P.ids])
    o3 = np.argsort(-ts)[:3]; w3 = np.zeros(len(P.T)); w3[o3] = 1.0
    tv3 = np.array([sum(w3[j] for j in ps) for ps in P.parents])
    pmax = np.array([max((float(ts[j]) for j in ps), default=0.0) - 0 for ps in P.parents]) * 0 + np.array([len(ps) for ps in P.parents])
    return dict(name=s, ctx=c, bm25=b, tvote=tv, hier=hier, prop=prop, sib=sib, crs=crs, common=common, tv3=tv3, pmax=pmax)
def collect(setname, half):
    S = r2.load_set(setname); qvar = "course" if setname == "orig" else "cdesc"; rows = []
    for cid, src in S.items():
        if half != "all" and (r2.off_half(S) if setname == "off" else r2.split).get(cid) != half: continue
        g = src["graph"] if setname == "off" else D["courses"][cid]["graph"]; P = retr.Pool(g, None if setname == "off" else cid)
        sd = {"course_name": src["name"], "topic_name": {t["id"]: t["name"] for t in src["topics"]}, "desc": {t["id"]: t.get("desc", "") for t in src["topics"]}, "topic_order": [t["id"] for t in src["topics"]]}
        for t in sd["topic_order"]:
            q = retr.queries(cid, t, qvar, sd); qs = retr.queries(cid, t, "sib", sd); qv, sv, cv = emb.embed([q, qs, src["name"]])
            f = features(P, qv, q, sv, cv); cand = np.argsort(-(.5 * f["name"] + .5 * f["ctx"]))[:300]
            gold = {P.ix[x] for x in D["topic_skills"][t] if x in P.ix} if setname != "off" else set()
            rows.append(dict(cid=cid, F=np.stack([f[k][cand] for k in FEATS]), cand=cand, gold=gold))
    return rows
def fuse(row, w): return w @ row["F"]
def evaluate(rows, w, n, gate_q, margin, gate=None):
    sc = [fuse(r, w) for r in rows]; best = np.array([s.max() for s in sc]); gt = np.percentile(best, gate_q) if gate is None else gate
    tp = fp = fn = linked = 0
    for r, s in zip(rows, sc):
        order = np.argsort(-s)[:n]; top = s[order[0]]
        got = {int(r["cand"][i]) for i in order if top >= gt and s[i] >= top - margin}; linked += bool(got)
        tp += len(got & r["gold"]); fp += len(got - r["gold"]); fn += len(r["gold"] - got)
    pr = tp / max(tp + fp, 1); rc = tp / max(tp + fn, 1); return pr, rc, 1.25 * pr * rc / max(.25 * pr + rc, 1e-9), linked / len(rows), gt
def search(rows, iters=1500, seed=0):
    rng = np.random.default_rng(seed); res = []
    cands = [np.eye(len(FEATS))[i] for i in range(len(FEATS))] + [rng.dirichlet(np.ones(len(FEATS)) * .7) for _ in range(iters)]
    for w in cands:
        for n, gq, mg in itertools.product((3, 5), (0, 25), (.05, .1, 9)):
            pr, rc, f, lk, gt = evaluate(rows, w, n, gq, mg); res.append((f, pr, rc, lk, w, n, gq, mg))
    res.sort(key=lambda x: -x[0]); return res
if __name__ == "__main__":
    half = sys.argv[1] if len(sys.argv) > 1 else "tune"
    R = collect("orig", half); print(len(R), "topics"); cids = sorted({r["cid"] for r in R})
    # single signals
    for i, k in enumerate(FEATS):
        w = np.eye(len(FEATS))[i]; best = max((evaluate(R, w, n, 0, mg) + (n, mg) for n in (1, 3, 5) for mg in (.05, .1, 9)), key=lambda x: x[2]); print("single", k, [round(x, 3) for x in best[:4]], best[5:])
    # fit on one fold, test on the other (courses split), both ways
    A = [r for r in R if cids.index(r["cid"]) % 2 == 0]; B = [r for r in R if cids.index(r["cid"]) % 2 == 1]
    for tr, te, nm in ((A, B, "A->B"), (B, A, "B->A")):
        top = search(tr)[0]; f, pr, rc, lk, w, n, gq, mg = top
        pr2, rc2, f2, lk2, _ = evaluate(te, w, n, gq, mg, gate=evaluate(tr, w, n, gq, mg)[4])
        print(nm, "train F05 %.3f  held-out F05 %.3f (P %.3f R %.3f)" % (f, f2, pr2, rc2), dict(zip(FEATS, np.round(w, 2))), n, gq, mg)
    top = search(R)[0]; print("all-tune best F05 %.3f P %.3f R %.3f linked %.3f" % top[:4], dict(zip(FEATS, np.round(top[4], 2))), top[5:])
