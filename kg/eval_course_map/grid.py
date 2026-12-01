import sys, os, json
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
import run_stage2 as r2
K, ctx = int(sys.argv[1]), bool(int(sys.argv[2])); half = sys.argv[3] if len(sys.argv) > 3 else "tune"
taus = (0.0, 0.40, 0.45, 0.50)
res = {}
for name in ("orig", "rew", "off"):
    jobs, picks = r2.run(name, half, K, 0, ctx); res[name] = r2.score(name, jobs, picks, taus=taus)
key = lambda r: (r["tau"], r["n"], r["min"])
off = {key(r): r for r in res["off"]}; rew = {key(r): r for r in res["rew"]}
print(f"K={K} ctx={ctx} half={half}: D0 (real names) | D1 (reworded) | D2 false-link rate (topics linked / all off-subject topics)")
rows = []
for r in res["orig"]:
    k = key(r); rows.append((r["f05"], k, r, rew[k], off[k]))
for f, k, r, w, o in sorted(rows, key=lambda x: -x[0])[:14]:
    print(f"tau={k[0]:.2f} n={k[1]} min={k[2]} | P {r['precision']:.3f} R {r['recall']:.3f} F.5 {r['f05']:.3f} hit {r['topic_hit']:.3f} | D1 P {w['precision']:.3f} R {w['recall']:.3f} F.5 {w['f05']:.3f} | false-link {o['linked_topics']:.3f}")
json.dump(res, open(f"{H}/logs/grid_{K}_{int(ctx)}_{half}.json", "w"))
