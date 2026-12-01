import sys, os
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
import run_stage2 as r2, retr
D = retr.D
jobs, picks = r2.run("off", "report", 30, 0, True)
n = 0
for (cid, src, P, sd, shorts, sims, held), pk in zip(jobs, picks):
    for t in sd["topic_order"]:
        got = [s for s, sc in sorted(pk[t], key=lambda x: -x[1])[:5] if sc >= 3] if sims[t] >= 0.45 else []
        n += 1
        if got: print(f"[{src['graph']}/{src['kind']}] {src['name']} / {sd['topic_name'][t]} (cos {sims[t]:.2f}) -> " + "; ".join(D['skills'][s]['name'] for s in got))
print(n, "topics")
