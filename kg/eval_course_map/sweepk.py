"""Shortlist-size sweep with the model pick, tune half, parent topics shown, gate .45. Usage: sweepk.py K"""
import sys, os, json
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
import run_stage2 as r2
K = int(sys.argv[1]); res = {}
for name in ("orig", "rew", "off"):
    jobs, picks = r2.run(name, "tune", K, 0, True); res[name] = r2.score(name, jobs, picks, taus=(0.45,))
json.dump(res, open(f"{H}/logs/sweepk_{K}.json", "w")); print("done", K)
