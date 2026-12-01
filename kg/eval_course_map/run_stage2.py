"""Stage 2: shortlist -> model pick, scored. Usage: run_stage2.py <orig|rew|off> <tune|report|all> [K K2 ctx effort]"""
import json, sys, os, collections, itertools
from concurrent.futures import ThreadPoolExecutor
import numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
import retr, pick, emb, data
D = retr.D; split = json.load(open(f"{H}/split.json"))
def load_set(name):
    if name == "orig": return {c["id"]: c for c in json.load(open(f"{H}/courses_blind.json"))}
    if name == "rew": return {c["id"]: c for c in json.load(open(f"{H}/reworded.json"))}
    if name == "off": return {c["id"]: c for c in json.load(open(f"{H}/offsubject.json"))}
def off_half(src_all):
    """Off-subject courses alternate tune / report within each (graph, kind), so the halves are the same size."""
    n, out = collections.Counter(), {}
    for cid, c in src_all.items():
        k = (c["graph"], c["kind"]); out[cid] = "tune" if n[k] % 2 == 0 else "report"; n[k] += 1
    return out
def run(setname, half, K, K2, ctx, effort=None, qvar=None, maxpick=5):
    S = load_set(setname); qvar = qvar or ("cdesc" if setname != "orig" else "course")
    jobs = []
    for cid, src in S.items():
        if half != "all" and (off_half(S) if setname == "off" else split).get(cid) != half: continue
        if setname == "off": g = src["graph"]; held = None
        else: g = D["courses"][cid]["graph"]; held = cid
        P = retr.Pool(g, held); sd = {"course_name": src["name"], "topic_name": {t["id"]: t["name"] for t in src["topics"]},
             "desc": {t["id"]: t.get("desc", "") for t in src["topics"]}, "topic_order": [t["id"] for t in src["topics"]]}
        shorts, sims = {}, {}
        for t in sd["topic_order"]:
            q = retr.queries(cid, t, qvar, sd); qv = emb.embed([q])[0]
            top, s = retr.union_shortlist(P, qv, q, K, K2) if K2 else retr.shortlist(P, qv, q, "flat", K, vecs="name")
            shorts[t] = top; sims[t] = float(np.max(s))
        jobs.append((cid, src, P, sd, shorts, sims, held))
    def go(j):
        cid, src, P, sd, shorts, sims, held = j
        topics = [(t["id"], t["name"], t.get("desc", "") if setname != "orig" else "") for t in src["topics"]]
        return pick.pick_course(src["name"], topics, P, shorts, ctx=ctx, maxpick=maxpick, effort=effort)
    with ThreadPoolExecutor(6) as ex: picks = list(ex.map(go, jobs))
    return jobs, picks
def score(setname, jobs, picks, ns=(1, 2, 3, 5), mins=(1, 2, 3), taus=(0.0,)):
    rows = []
    for tau, n, m in itertools.product(taus, ns, mins):
        tp = fp = fn = linked = topics = hit = 0; shl = 0; gold_in_short = 0; ctp = cn = 0
        for (cid, src, P, sd, shorts, sims, held), pk in zip(jobs, picks):
            for t in sd["topic_order"]:
                topics += 1
                got = [s for s, sc in sorted(pk[t], key=lambda x: -x[1])[:n] if sc >= m] if sims[t] >= tau else []
                linked += bool(got); shl += len(shorts[t])
                if setname != "off":
                    gold = {s for s in D["topic_skills"][t] if s in P.ix}; got = set(got)
                    cg = {x for tt in D["course_topics"][held] for x in D["topic_skills"][tt]}  # any topic of this course
                    ctp += len(got & cg); cn += len(got)
                    tp += len(got & gold); fp += len(got - gold); fn += len(gold - got); hit += bool(got & gold)
                    gold_in_short += len(gold & {P.ids[i] for i in shorts[t]})
                else: fp += len(got)
        pr = tp / max(tp + fp, 1); rc = tp / max(tp + fn, 1); f05 = 1.25 * pr * rc / max(.25 * pr + rc, 1e-9)
        rows.append(dict(tau=tau, n=n, min=m, precision=round(pr, 3), recall=round(rc, 3), f05=round(f05, 3),
                         course_precision=round(ctp / max(cn, 1), 3) if setname != 'off' else None, linked_topics=round(linked / topics, 3), topic_hit=round(hit / topics, 3) if setname != "off" else None,
                         short_recall=round(gold_in_short / max(tp + fn, 1), 3) if setname != "off" else None, avg_short=round(shl / topics, 1)))
    return rows
if __name__ == "__main__":
    setname, half = sys.argv[1], sys.argv[2]
    K = int(sys.argv[3]) if len(sys.argv) > 3 else 30; K2 = int(sys.argv[4]) if len(sys.argv) > 4 else 0
    ctx = bool(int(sys.argv[5])) if len(sys.argv) > 5 else False; effort = sys.argv[6] if len(sys.argv) > 6 else None
    jobs, picks = run(setname, half, K, K2, ctx, effort)
    print(f"set={setname} half={half} K={K} K2={K2} ctx={ctx} effort={effort} courses={len(jobs)} calls={emb.calls}")
    for r in score(setname, jobs, picks): print(r)
