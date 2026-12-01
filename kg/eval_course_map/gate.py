"""Topic-level max cosine (flat, name vectors) for real vs off-subject topics, and the model's link decision on off-subject."""
import json, sys, os, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
import retr, emb, run_stage2 as r2
D = retr.D; out = {}
for name in ("orig", "rew", "off"):
    S = r2.load_set(name); qv_ = "course" if name == "orig" else "cdesc"; rows = []
    for cid, src in S.items():
        if name != "off" and r2.split.get(cid) != "tune": continue
        g = src["graph"] if name == "off" else D["courses"][cid]["graph"]
        P = retr.Pool(g, None if name == "off" else cid)
        sd = {"course_name": src["name"], "topic_name": {t["id"]: t["name"] for t in src["topics"]}, "desc": {t["id"]: t.get("desc", "") for t in src["topics"]}, "topic_order": [t["id"] for t in src["topics"]]}
        for t in sd["topic_order"]:
            q = retr.queries(cid, t, qv_, sd); v = emb.embed([q])[0]
            s = np.sort(P.V_name @ v)[::-1]; rows.append((cid, t, float(s[0]), float(s[:5].mean()), src.get("kind", "real")))
    out[name] = rows
for name, rows in out.items():
    a = np.array([x[2] for x in rows]); b = np.array([x[3] for x in rows])
    print(name, len(rows), "max-cos pct10/25/50/75/90:", np.round(np.percentile(a, [10, 25, 50, 75, 90]), 3), "| top5-mean pct 10/50/90:", np.round(np.percentile(b, [10, 50, 90]), 3))
import collections
for kind in ("clear", "near"):
    a = np.array([x[2] for x in out["off"] if x[4] == kind]); print("off", kind, len(a), np.round(np.percentile(a, [10, 50, 90, 100]), 3))
print("tau  keep_real(orig) keep_real(rew)  blocked_off")
for tau in (0.35, 0.40, 0.45, 0.50, 0.55):
    ko = np.mean([x[2] >= tau for x in out["orig"]]); kr = np.mean([x[2] >= tau for x in out["rew"]]); bo = np.mean([x[2] < tau for x in out["off"]])
    print(f"{tau:.2f} {ko:.3f} {kr:.3f} {bo:.3f}")
