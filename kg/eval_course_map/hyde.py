"""Option C: the model only WRITES likely skill names per topic (one call per course); embedding search does the choosing."""
import sys, os, json, itertools, re
import numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
import retr, emb, run_stage2 as r2, nonai
D = retr.D
GEN = """A new university course is being added to a curriculum. For each topic below, write the specific skills (micro-topics) a student
learns in it, as short noun phrases of 2 to 8 words, the way a syllabus names them (for example "Binary search tree insertion",
"Karush-Kuhn-Tucker conditions", "Static and kinetic dry friction"). Write 6 to 8 per topic, most important first. No generic words.

Answer with one JSON object per line and nothing else: {{"topic": "<topic id>", "skills": ["...", "..."]}}

Course: {course}
"""
def gen_lines(src, with_desc):
    body = GEN.format(course=src["name"])
    for t in src["topics"]: body += f"\nTopic {t['id']}: {t['name']}" + (f" - {t.get('desc','')}" if with_desc and t.get("desc") else "")
    txt = emb.chat([{"role": "user", "content": body}], tag="hyde"); out = {t["id"]: [] for t in src["topics"]}
    for ln in txt.splitlines():
        ln = ln.strip().strip("`")
        if ln.startswith("{"):
            try: o = json.loads(ln)
            except Exception: continue
            if o.get("topic") in out and isinstance(o.get("skills"), list): out[o["topic"]] = [x for x in o["skills"] if isinstance(x, str)][:8]
    return out
def collect(setname, half):
    S = r2.load_set(setname); rows = []
    for cid, src in S.items():
        if half != "all" and (r2.off_half(S) if setname == "off" else r2.split).get(cid) != half: continue
        g = src["graph"] if setname == "off" else D["courses"][cid]["graph"]; P = retr.Pool(g, None if setname == "off" else cid)
        lines = gen_lines(src, setname != "orig")
        sd = {"course_name": src["name"], "topic_name": {t["id"]: t["name"] for t in src["topics"]}, "desc": {t["id"]: t.get("desc", "") for t in src["topics"]}, "topic_order": [t["id"] for t in src["topics"]]}
        for t in sd["topic_order"]:
            q = retr.queries(cid, t, "course" if setname == "orig" else "cdesc", sd); qv = emb.embed([q])[0]
            L = emb.embed(lines[t]) if lines[t] else np.zeros((0, qv.shape[0]), np.float32)
            plain = P.V_name @ qv; hy = (P.V_name @ L.T).max(1) if len(L) else plain * 0
            gold = {P.ix[x] for x in D["topic_skills"][t] if x in P.ix} if setname != "off" else set()
            rows.append(({"plain": plain, "hyde": hy, "mix": .5 * plain + .5 * hy, "hyde_mean3": np.sort(P.V_name @ L.T, 1)[:, -3:].mean(1) if len(L) else plain * 0}, gold))
    return rows
if __name__ == "__main__":
    half = sys.argv[1] if len(sys.argv) > 1 else "tune"
    R = {k: collect(k, half) for k in ("orig", "rew", "off")}
    for sc in ("plain", "hyde", "mix"):
        rec = {K: np.mean([len(set(np.argsort(-r[0][sc])[:K]) & r[1]) / max(len(r[1]), 1) for r in R["orig"]]) for K in (10, 20, 30, 50)}
        print("shortlist recall", sc, {k: round(float(v), 3) for k, v in rec.items()})
    out = []
    for sc in ("plain", "hyde", "mix"):
        best = np.array([r[0][sc].max() for r in R["orig"]]); floors = [float(np.percentile(best, p)) for p in (0, 10, 25, 50, 75)]
        for n, fl, mg in itertools.product((1, 2, 3, 5, 8), floors, (0.03, 0.05, 0.08, 0.12, 9)):
            o = nonai.evaluate(R["orig"], sc, n, fl, mg); w = nonai.evaluate(R["rew"], sc, n, fl, mg); f = nonai.evaluate(R["off"], sc, n, fl, mg)
            out.append(dict(scorer=sc, n=n, floor=round(fl, 3), margin=mg, P=round(o[0], 3), R=round(o[1], 3), F05=round(o[2], 3), F05_rew=round(w[2], 3), false_link=round(f[3], 3)))
    for sc in ("plain", "hyde", "mix"):
        for r in sorted([r for r in out if r["scorer"] == sc and r["false_link"] <= 0.08], key=lambda r: -r["F05"])[:2]: print(r)
    print("llm calls", emb.calls)
