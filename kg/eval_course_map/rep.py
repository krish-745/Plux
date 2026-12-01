"""Repeatability: the same input three times with the cache bypassed. Share of topics whose kept picks are identical."""
import sys, os, itertools
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
import run_stage2 as r2, emb
runs = []
for salt in ("r1", "r2", "r3"):
    os.environ["FUNDA_SALT"] = salt
    jobs, picks = r2.run("orig", "tune", 30, 0, True); runs.append((jobs, picks))
def kept(pk, t): return frozenset(s for s, sc in sorted(pk[t], key=lambda x: -x[1])[:5] if sc >= 3)
jobs = runs[0][0]; same = share = tot = 0
for a, b in itertools.combinations(range(3), 2):
    for j in range(len(jobs)):
        for t in jobs[j][3]["topic_order"]:
            x, y = kept(runs[a][1][j], t), kept(runs[b][1][j], t); tot += 1; same += x == y
            share += (len(x & y) / len(x | y)) if (x | y) else 1
print(f"topics x pairs={tot}  identical picks={same/tot:.3f}  mean Jaccard={share/tot:.3f}  llm calls={emb.calls['llm']}")
