"""Final numbers on the REPORT half, one run, with the settings picked on the tune half (see RESULTS.md).
Fallback without a model: top-n skills by cosine above a cut-off, n and cut-off picked on the tune half."""
import sys, os, json, itertools
import numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
import run_stage2 as r2, retr, emb
D = retr.D
K, CTX, TAU, N, MIN = 30, True, 0.45, 5, 3
half = sys.argv[1] if len(sys.argv) > 1 else "report"
out = {}
for name in ("orig", "rew", "off"):
    jobs, picks = r2.run(name, half, K, 0, CTX)
    out[name] = [r for r in r2.score(name, jobs, picks, ns=(N,), mins=(MIN,), taus=(TAU,))][0]
    # no-model fallback: cosine only
    fb = {}
    for n, c in itertools.product((1, 2, 3), (0.50, 0.55, 0.60, 0.65, 0.70)):
        tp = fp = fn = linked = topics = 0
        for (cid, src, P, sd, shorts, sims, held) in jobs:
            for t in sd["topic_order"]:
                topics += 1; qv_ = "course" if name == "orig" else "cdesc"
                q = retr.queries(cid, t, qv_, sd); v = emb.embed([q])[0]; s = P.V_name @ v
                top = [i for i in np.argsort(-s)[:n] if s[i] >= c]; linked += bool(top)
                got = {P.ids[i] for i in top}
                if name == "off": fp += len(got); continue
                gold = {x for x in D["topic_skills"][t] if x in P.ix}; tp += len(got & gold); fp += len(got - gold); fn += len(gold - got)
        pr = tp / max(tp + fp, 1); rc = tp / max(tp + fn, 1)
        fb[(n, c)] = dict(P=round(pr, 3), R=round(rc, 3), F05=round(1.25 * pr * rc / max(.25 * pr + rc, 1e-9), 3), linked=round(linked / topics, 3))
    out[name + "_fallback"] = {f"n={k[0]} cos>={k[1]}": v for k, v in fb.items()}
json.dump(out, open(f"{H}/logs/report_{half}.json", "w"), indent=1)
print(f"half={half} K={K} ctx={CTX} gate={TAU} n={N} min={MIN}")
for k in ("orig", "rew", "off"): print(k, out[k])
for k in ("orig", "rew", "off"):
    best = sorted(out[k + "_fallback"].items(), key=lambda x: -x[1]["F05"])[:3] if k != "off" else sorted(out[k + "_fallback"].items(), key=lambda x: x[1]["linked"])[:0]
    print("fallback", k, best)
if "off" in out: print("fallback off linked at n=1:", {k: v["linked"] for k, v in out["off_fallback"].items() if k.startswith("n=1")})
