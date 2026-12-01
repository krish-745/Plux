import json, sys, os, collections, itertools
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import retr, data, emb
H = os.path.dirname(os.path.abspath(__file__))
D = retr.D; split = json.load(open(f"{H}/split.json"))
blind = {c["id"]: c for c in json.load(open(f"{H}/courses_blind.json"))}
rew = {c["id"]: c for c in json.load(open(f"{H}/reworded.json"))} if os.path.exists(f"{H}/reworded.json") else {}
KS = [5, 10, 20, 30, 50]
# gold = the real skills of the topic that are in the pool
def run(setname, variants, modes, vecs_list, lams=(0.5,)):
    res = collections.defaultdict(lambda: collections.defaultdict(lambda: [0, 0, 0, 0, 0]))  # cfg -> split -> counters per K
    for cid, sp in split.items():
        src = (blind if setname == "orig" else rew).get(cid)
        if not src: continue
        g = D["courses"][cid]["graph"]; P = retr.Pool(g, cid)
        tname = {t["id"]: t["name"] for t in src["topics"]}; desc = {t["id"]: t.get("desc", "") for t in src["topics"]}
        sd = {"course_name": src["name"], "topic_name": tname, "desc": desc, "topic_order": [t["id"] for t in src["topics"]]}
        for t in sd["topic_order"]:
            gold = {P.ix[s] for s in D["topic_skills"][t] if s in P.ix}
            shared = {i for i in gold if P.parents[i]}
            for v in variants:
                q = retr.queries(cid, t, v, sd); qv = emb.embed([q])[0]
                for mode, vecs, lam in itertools.product(modes, vecs_list, lams if "hier" in modes else (0.5,)):
                    if mode != "hier" and lam != lams[0]: continue
                    top, _ = retr.shortlist(P, qv, q, mode, max(KS), lam, vecs)
                    cfg = (v, mode, vecs, lam if mode == "hier" else "")
                    r = res[cfg][sp]
                    for j, K in enumerate(KS): r[j] += len(gold & set(top[:K]))
                    res[cfg][sp + "_n"] = res[cfg].get(sp + "_n", [0, 0, 0, 0, 0]); 
                    res[cfg][sp + "_n"][0] += len(gold); res[cfg][sp + "_n"][1] += 1
                    res[cfg][sp + "_sh"] = res[cfg].get(sp + "_sh", [0, 0, 0, 0, 0])
                    res[cfg][sp + "_sh"][0] += len(shared & set(top[:20])); res[cfg][sp + "_sh"][1] += len(shared)
    return res
def show(res, title, only="tune"):
    print("\n==", title, f"({only} half)  recall@K of the real skills [K=5,10,20,30,50]  | shared-skill recall@20")
    rows = []
    for cfg, d in res.items():
        n = d[only + "_n"][0]; rec = [d[only][j] / n for j in range(5)]; sh = d[only + "_sh"]
        rows.append((rec[2], cfg, rec, sh[0] / max(sh[1], 1)))
    for _, cfg, rec, sh in sorted(rows, key=lambda x: -x[0]):
        print(f"{str(cfg):38s}", " ".join(f"{x:.3f}" for x in rec), f"| {sh:.3f}")
if __name__ == "__main__":
    r = run("orig", ["name", "course", "sib"], ["flat", "bm25", "rrf", "hier"], ["ctx", "name"], lams=(0.3, 0.6))
    show(r, "D0 hidden-link course names only", "tune")
