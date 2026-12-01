import sys, os, random
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
import run_stage2 as r2, retr
D = retr.D
jobs, picks = r2.run("orig", "tune", 30, 0, True)
fps, miss = [], []
for (cid, src, P, sd, shorts, sims, held), pk in zip(jobs, picks):
    for t in sd["topic_order"]:
        gold = {s for s in D["topic_skills"][t] if s in P.ix}
        for s, sc in pk[t]:
            if sc >= 3 and s not in gold:
                v = D["skills"][s]; fps.append((src["name"], sd["topic_name"][t], v["name"], v["course_id"], sorted(gold)[:0]))
random.seed(1); print(len(fps), "false picks at min 3; sample:")
for x in random.sample(fps, 22): print(f"  [{x[0]}] {x[1]}  ->  {x[2]}  (home {x[3]})")
