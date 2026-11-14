"""Summarise out/e6/runs.json into a table (markdown on stdout)."""
import json, statistics as S, sys
from collections import defaultdict

d = json.load(open(sys.argv[1] if len(sys.argv) > 1 else "experiments/t020/out/e6/runs.json"))
R = d["runs"]
by = defaultdict(list)
for r in R:
    by[r["arm"]].append(r)
idx = {(r["arm"], r["sid"], r["seed"]): r for r in R}
print("| arm | runs | wall s / student-week | compose calls / run | plan versions / run | boundaries identical to (a) same-state | boundaries identical to (a) raw | proven | false<0.70 | false<0.80 | goal targets true>=0.70 | MAE after |")
print("|---|---|---|---|---|---|---|---|---|---|---|---|")
for arm in "abc":
    rs = by.get(arm, [])
    if not rs: continue
    n_same = n_b = n_raw = 0
    for r in rs:
        for w, s in r["same_state"].items():
            n_b += 1; n_same += s["week_same"]
            a = idx.get(("a", r["sid"], r["seed"]))
            if a and a["weekplans"].get(w) is not None or a: 
                n_raw += (a["weekplans"].get(w) == r["weekplans"].get(w)) if a else 0
    m = lambda k: sum(r["row"].get(k, 0) for r in rs)
    print(f"| {arm} | {len(rs)} | {S.fmean(r['wall_per_week_s'] for r in rs):.2f} | {S.fmean(r['compose_calls'] for r in rs):.0f} | {S.fmean(r['versions'] for r in rs):.0f} | {n_same}/{n_b} | {n_raw}/{n_b} | {m('proven')} | {m('false_proven_0.6')} | {m('false_proven_0.8')} | {m('goal_true_ge_0.70')}/{m('goal_targets')} | {S.fmean(r['row']['mae_after'] for r in rs if 'mae_after' in r['row']):.3f} |")
print("\nPer student/seed (a vs b vs c): proven / fp0.8 / goal>=0.7 / MAE / versions / boundaries same-state")
for sid in sorted({r["sid"] for r in R}):
    for sd in sorted({r["seed"] for r in R}):
        cells = []
        for arm in "abc":
            r = idx.get((arm, sid, sd))
            if r:
                o = r["row"]; ss = sum(s["week_same"] for s in r["same_state"].values())
                cells.append(f"{arm}: {o.get('proven')}/{o.get('false_proven_0.8')}/{o.get('goal_true_ge_0.70')}/{o.get('mae_after')}/v{r['versions']}/{ss}of{len(r['same_state'])}")
        print(f"- {sid} s{sd}: " + " | ".join(cells))
worst = []
for r in R:
    if r["arm"] == "b":
        for w, s in r["same_state"].items():
            if not s["week_same"]: worst.append((s["blocks_changed"] + s["topics_only_in_ref"] + s["topics_only_in_arm"], r["sid"], r["seed"], w, s))
worst.sort(key=lambda x: -x[0])
print("\nWorst arm-b boundaries:"); [print(" ", x) for x in worst[:3]]
print("arm c mismatches:", [(r["sid"], r["seed"], w) for r in by.get("c", []) for w, s in r["same_state"].items() if not s["week_same"]])
