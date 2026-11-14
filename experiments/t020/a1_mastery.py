"""T020 round 1, slot A1: when is a card Proven? (master plan §7.1)

    HARNESS_PATH=<wbs/2.2-harness checkout> python -m experiments.t020.a1_mastery [--seeds 1 2 3]

Every arm (and every threshold of the sweep) watches the identical answer stream per (student, card, seed):
practice never stops for a Proven call in round 1, so the comparison is paired. Scored on sim-1 and on the
stand-in sim1b (a BKT-family, difficulty-blind answer model) as the cross-simulator check (§3.3).
"""
from __future__ import annotations

import argparse
import itertools
import math
import statistics

from experiments.t020 import models as M
from experiments.t020.common import harness, one_leaf_cards, provenance, write
from experiments.t020.loop import ece, first_proven_stats, run_card

HELD_OUT_SEED = 99
SWEEP = {"elo": [0.65, 0.7, 0.75, 0.8, 0.85], "bkt": [0.85, 0.9, 0.95, 0.98],
         "bar_plus_p": [0.7, 0.8, 0.85, 0.9, 0.95], "bar_plus_elo": [0.7, 0.75, 0.8, 0.85], "beta_lcb": [0.5, 0.55, 0.6, 0.65, 0.7],
         "pfa": [0.65, 0.7, 0.75, 0.8, 0.85]}
DEFAULT_TH = {"elo": 0.75, "bkt": 0.95, "bar_plus_p": 0.85, "bar_plus_elo": 0.8, "beta_lcb": 0.60, "pfa": 0.75}


class Recorder:
    """Collects (successes, failures, b, correct) for the PFA fit; never Proven."""
    def __init__(self):
        self.sx = self.fx = 0.0
        self.rows = []

    def observe(self, o):
        self.rows.append((self.sx, self.fx, o.b, o.correct))
        self.sx += o.score
        self.fx += 1 - o.score

    proven = False

    def belief(self):
        return None

    def predict(self, b):
        return None


def fit_pfa(hidden, cards, sim_variant):
    rows = []
    for h in hidden:
        for c in cards:
            r = Recorder()
            run_card(h, c, HELD_OUT_SEED, r, stop_on_proven=False, sim_variant=sim_variant)
            rows += r.rows
    best = None
    for beta, gamma, rho in itertools.product([x / 4 for x in range(-8, 5)], [x / 20 for x in range(0, 11)],
                                              [x / 20 for x in range(-4, 7)]):
        ll = 0.0
        for sx, fx, b, y in rows:
            p = min(max(M.sig(beta + gamma * sx + rho * fx - b), 1e-6), 1 - 1e-6)
            ll += math.log(p if y else 1 - p)
        if best is None or ll > best[0]:
            best = (ll, (beta, gamma, rho))
    return best[1], len(rows)


def arms_for(ctx, card):
    out = {}
    for name, cls in M.A1_ARMS.items():
        if name in SWEEP:
            for th in SWEEP[name]:
                out[f"{name}@{th}"] = cls(ctx, card, threshold=th)
        else:
            out[name] = cls(ctx, card)
    return out


def run_seed(seed, hidden, cards, sim_variant):
    H = harness()
    per = {}
    for h in hidden:
        for c in cards:
            arms = arms_for(H, c)
            names = list(arms)
            r = run_card(h, c, seed, arms[names[0]], observers=[arms[n] for n in names[1:]],
                         stop_on_proven=False, sim_variant=sim_variant)
            ms = [arms[n] for n in names]
            for i, n in enumerate(names):
                d = per.setdefault(n, {"first": [], "runs": [], "pred": [], "err": []})
                d["first"].append(r.track[id(ms[i])])
                d["runs"].append(r)
                d["pred"] += r.preds[i]
                d["err"] += r.berrs[i]
    out = {}
    for n, d in per.items():
        s = first_proven_stats(d["first"], d["runs"])
        s["calibration_ece"] = ece(d["pred"])
        s["belief_rmse"] = math.sqrt(statistics.mean(e * e for e in d["err"])) if d["err"] else None
        out[n] = s
    return out


def strong_vs_weak(hidden):
    """PS 'Demonstrating adaptation': the personas, a strong vs a weak quiz on day 21; does each arm's state
    right after the quiz differ? Share of (persona, card) pairs where it does."""
    H = harness()
    personas = [h for h in hidden if h["id"].startswith("N")]
    res = {}
    for h in personas:
        for c in one_leaf_cards():
            st = {}
            for q in ("strong", "weak"):
                arms = {n: M.A1_ARMS[n](H, c) for n in M.A1_ARMS}
                names = list(arms)
                r = run_card(h, c, 1, arms[names[0]], observers=[arms[n] for n in names[1:]],
                             stop_on_proven=False, quiz=q)
                st[q] = dict(zip(names, r.after_quiz))
            for n in st["strong"]:
                res.setdefault(n, []).append(st["strong"][n] != st["weak"][n])
    return {n: statistics.mean(v) for n, v in res.items()}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, nargs="+", default=[1, 2, 3])
    ap.add_argument("--students", type=int, default=0, help="limit for a quick run")
    a = ap.parse_args(argv)
    H = harness()
    hidden = H.hidden[: a.students] if a.students else H.hidden
    cards = one_leaf_cards()
    report = {"provenance": provenance(), "scope": f"{len(hidden)} students x {len(cards)} one-leaf cards",
              "seeds": a.seeds, "default_thresholds": DEFAULT_TH, "sims": {}}
    for sv in ("sim1", "sim1b"):
        params, n = fit_pfa(hidden, cards, sv)
        M.PFA.params = params
        report["sims"][sv] = {"pfa_fit": {"params": params, "rows": n, "seed": HELD_OUT_SEED},
                              "per_seed": {s: run_seed(s, hidden, cards, sv) for s in a.seeds}}
        print(sv, "pfa", params)
    report["strong_vs_weak"] = strong_vs_weak(H.hidden)
    M.PFA.params = report["sims"]["sim1"]["pfa_fit"]["params"]
    rerun = float(run_seed(1, hidden[:10], cards, "sim1") == run_seed(1, hidden[:10], cards, "sim1"))
    report["rerun_same"] = rerun
    write("a1_detail.json", report)
    # the scorecard file: default thresholds only, sim-1
    def arm_key(n):
        return f"{n}@{DEFAULT_TH[n]}" if n in DEFAULT_TH else n
    res = {"experiment": "A1", "stage": "mastery", "baseline": "prd_bar", "harness": report["provenance"]["harness"],
           "arms": {}}
    for n in M.A1_ARMS:
        col = [report["sims"]["sim1"]["per_seed"][s][arm_key(n)] for s in a.seeds]
        met = {}
        for k in ("false_proven", "checks_to_proven", "calibration_ece", "belief_rmse"):
            vals = [c[k] for c in col]
            if all(v is not None for v in vals):
                met[k] = [round(v, 4) for v in vals]
        met["rerun_same"] = rerun
        met["strong_vs_weak_differs"] = 1.0 if report["strong_vs_weak"][n] == 1.0 else round(report["strong_vs_weak"][n], 3)
        res["arms"][n] = {"complexity": M.A1_COMPLEXITY[n], "metrics": met}
    write("a1_results.json", res)
    for sv in report["sims"]:
        print("==", sv)
        for n in sorted(report["sims"][sv]["per_seed"][a.seeds[0]]):
            c = [report["sims"][sv]["per_seed"][s][n] for s in a.seeds]
            f = lambda k: [None if x[k] is None else round(x[k], 3) for x in c]
            print(f"{n:16} FP {f('false_proven')} FP.8 {f('false_proven_0.8')} share {f('proven_share')} "
                  f"checks {f('checks_to_proven')} ans {f('answers_to_proven')} missed {f('missed_proven')} ece {f('calibration_ece')} rmse {f('belief_rmse')}")
    print("strong_vs_weak", report["strong_vs_weak"])


if __name__ == "__main__":
    main()
