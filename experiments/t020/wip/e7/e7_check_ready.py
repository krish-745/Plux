"""E7 side sweep: loop.CHECK_READY (the tutor-ability level at which a Check is offered) x0.5 / x1.5, A1 setting.
Every arm watches one answer stream per (student, card, seed); only the check schedule changes with CHECK_READY.
Arms: prd_bar, bar_plus_elo@0.8 (D017 bar), kt_v7. 10 students x one-leaf cards, seeds 1,2,3 (as a1_mastery).
HARNESS_PATH=<harness> python -m experiments.t020.e7_check_ready
"""
import json, math, statistics, sys
from experiments.t020 import loop, models as M
from experiments.t020.common import harness, one_leaf_cards, provenance
from experiments.t020.loop import ece, first_proven_stats, run_card

ARMS = {"prd_bar": lambda H, c: M.A1_ARMS["prd_bar"](H, c), "bar_plus_elo@0.8": lambda H, c: M.A1_ARMS["bar_plus_elo"](H, c, threshold=0.8),
        "kt_v7": lambda H, c: M.A1_ARMS["kt_v7"](H, c)}

def run(seeds, n_students=10):
    H = harness(); hidden = H.hidden[:n_students]; cards = one_leaf_cards(); out = {}
    for sd in seeds:
        per = {}
        for h in hidden:
            for c in cards:
                arms = {n: f(H, c) for n, f in ARMS.items()}; names = list(arms)
                r = run_card(h, c, sd, arms[names[0]], observers=[arms[n] for n in names[1:]], stop_on_proven=False)
                for i, n in enumerate(names):
                    d = per.setdefault(n, {"first": [], "runs": [], "err": [], "checks": 0})
                    d["first"].append(r.track[id(arms[n])]); d["runs"].append(r); d["err"] += r.berrs[i]
        for n, d in per.items():
            s = first_proven_stats(d["first"], d["runs"])
            s["belief_rmse"] = math.sqrt(statistics.mean(e * e for e in d["err"])) if d["err"] else None
            out.setdefault(n, []).append(s)
    return out

if __name__ == "__main__":
    seeds = [1, 2, 3]; res = {"provenance": provenance(), "seeds": seeds, "students": 10}
    for v in (0.30, 0.60, 0.90):
        loop.CHECK_READY = v
        o = run(seeds)
        res[str(v)] = {n: {k: (None if any(s[k] is None for s in ss) else round(statistics.mean(s[k] for s in ss), 4))
                           for k in ("proven_share", "false_proven", "false_proven_0.8", "checks_to_proven", "belief_rmse", "missed_proven")}
                       for n, ss in o.items()}
        print(v, json.dumps(res[str(v)]), flush=True)
    json.dump(res, open("experiments/t020/out/e7/check_ready.json", "w"), indent=1)
