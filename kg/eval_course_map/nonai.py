"""Selection without the model: score skills several ways, keep the top n above a floor and within a margin of the best."""
import sys, os, json, itertools, collections
import numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
import retr, emb, run_stage2 as r2
D = retr.D
def scorers(P, qv):
    s = P.V_name @ qv; c = P.V_ctx @ qv
    top = np.argsort(-s)[:3]; qp = qv + 1.0 * P.V_name[top].mean(0); qp /= np.linalg.norm(qp)
    return {"name": s, "name+ctx": .7 * s + .3 * c, "ctx": c, "prf": P.V_name @ qp}
def collect(setname, half):
    S = r2.load_set(setname); qvar = "course" if setname == "orig" else "cdesc"; rows = []
    for cid, src in S.items():
        if half != "all" and (r2.off_half(S) if setname == "off" else r2.split).get(cid) != half: continue
        g = src["graph"] if setname == "off" else D["courses"][cid]["graph"]; P = retr.Pool(g, None if setname == "off" else cid)
        sd = {"course_name": src["name"], "topic_name": {t["id"]: t["name"] for t in src["topics"]}, "desc": {t["id"]: t.get("desc", "") for t in src["topics"]}, "topic_order": [t["id"] for t in src["topics"]]}
        for t in sd["topic_order"]:
            q = retr.queries(cid, t, qvar, sd); qv = emb.embed([q])[0]
            gold = {P.ix[x] for x in D["topic_skills"][t] if x in P.ix} if setname != "off" else set()
            rows.append((scorers(P, qv), gold))
    return rows
def evaluate(rows, scorer, n, floor, margin):
    tp = fp = fn = linked = 0
    for sc, gold in rows:
        s = sc[scorer]; order = np.argsort(-s)[:n]; top = s[order[0]]
        got = {int(i) for i in order if s[i] >= floor and s[i] >= top - margin}; linked += bool(got)
        tp += len(got & gold); fp += len(got - gold); fn += len(gold - got)
    pr = tp / max(tp + fp, 1); rc = tp / max(tp + fn, 1)
    return pr, rc, 1.25 * pr * rc / max(.25 * pr + rc, 1e-9), linked / len(rows)
if __name__ == "__main__":
    half = sys.argv[1] if len(sys.argv) > 1 else "tune"
    R = {k: collect(k, half) for k in ("orig", "rew", "off")}
    out = []
    for sc in ("name", "name+ctx", "ctx", "prf"):
        # floors are per scorer because the cosine scale differs; use the 20th..90th percentile of best scores on real topics
        best = np.array([r[0][sc].max() for r in R["orig"]]); floors = [float(np.percentile(best, p)) for p in (0, 10, 25, 50, 75)] + [0.0]
        for n, fl, mg in itertools.product((1, 2, 3, 5, 8), floors, (0.03, 0.05, 0.08, 0.12, 9)):
            o = evaluate(R["orig"], sc, n, fl, mg); w = evaluate(R["rew"], sc, n, fl, mg); f = evaluate(R["off"], sc, n, fl, mg)
            out.append(dict(scorer=sc, n=n, floor=round(fl, 3), margin=mg, P=round(o[0], 3), R=round(o[1], 3), F05=round(o[2], 3), F05_rew=round(w[2], 3), false_link=round(f[3], 3)))
    json.dump(out, open(f"{H}/logs/nonai_{half}.json", "w"))
    for sc in ("name", "name+ctx", "ctx", "prf"):
        rows = sorted([r for r in out if r["scorer"] == sc and r["false_link"] <= 0.08], key=lambda r: -r["F05"])[:2]
        for r in rows: print(r)
