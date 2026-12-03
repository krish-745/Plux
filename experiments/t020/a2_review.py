"""T020 round 1, slot A2: review timing (master plan §7.3).

    HARNESS_PATH=... python -m experiments.t020.a2_review [--seeds 1 2 3]

Protocol (fixed before any run): every (student, card) starts just Proven, with mastery set to 0.85 on day 0.
For 120 days a review is one check item, alone, on the A2 schedule; the answer counts as practice in the
simulator (it learns). Retained = true mastery >= 0.70 that day. Run on sim-1 (exponential forgetting to a floor)
and on a power-law variant with the same floor and half-life, as the plan asks; trust only a winner of both.
Metrics: reviews per card; share of days retained; days under the bar before a review caught it.
"""
from __future__ import annotations

import argparse
import itertools
import math
import statistics

from experiments.t020.common import GOAL_LEVEL, harness, one_leaf_cards, provenance, write
from experiments.t020.loop import CHECK_IDX, make_sim
from experiments.t020.schedulers import A2_ARMS, HLR, Fixed

DAYS = 120
START = 0.85
HELD_OUT_SEED = 99


def run(h, card, seed, sched, variant, log=None):
    H = harness()
    sim = make_sim(h, seed, card, variant)
    sim.mastery[card] = START
    sim.last_day[card] = 0.0
    checks = [it for i, it in enumerate(H.bank[card]) if i in CHECK_IDX]
    sched.start(0.0)
    nxt, reviews, kept, under = sched.next_day(), 0, 0, 0
    for d in range(1, DAYS + 1):
        if d >= nxt:
            lag = d - sched.last
            a = sim.answer(checks[reviews % len(checks)], float(d), allow_hint=False)
            if log is not None:
                log.append((lag, getattr(sched, "right", 0), getattr(sched, "wrong", 0), a.correct))
            reviews += 1
            sched.record(float(d), a.correct)
            nxt = sched.next_day()
        if sim.effective(card, float(d)) >= GOAL_LEVEL:
            kept += 1
        else:
            under += 1
    return reviews, kept / DAYS, under


def fit_hlr(hidden, cards, variant):
    logs = []
    for h in hidden:
        for c in cards:
            s = HLR()
            s.theta = (1.5, 0.5, -0.5)  # a spread of lags to fit from
            run(h, c, HELD_OUT_SEED, s, variant, logs)
            f = Fixed()
            lg = []
            run(h, c, HELD_OUT_SEED, f, variant, lg)
            logs += [(lag, 1 + sum(x[3] for x in lg[:i]), sum(not x[3] for x in lg[:i]), y)
                     for i, (lag, _, _, y) in enumerate(lg)]
    best = None
    for t0, t1, t2 in itertools.product([x / 4 for x in range(0, 25)], [x / 4 for x in range(-4, 9)],
                                        [x / 4 for x in range(-8, 5)]):
        err = 0.0
        for lag, r, w, y in logs:
            hl = 2 ** (t0 + t1 * math.sqrt(1 + r) + t2 * math.sqrt(1 + w))
            err += (2 ** (-lag / hl) - y) ** 2
        if best is None or err < best[0]:
            best = (err, (t0, t1, t2))
    return best[1], len(logs)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, nargs="+", default=[1, 2, 3])
    a = ap.parse_args(argv)
    H = harness()
    cards = one_leaf_cards()
    detail = {"provenance": provenance(), "start": START, "days": DAYS, "shapes": {}}
    results = {}
    for variant in ("sim1", "sim1_power", "sim1_spacing", "sim1_power_spacing"):
        theta, n = fit_hlr(H.hidden, cards, variant)
        HLR.theta = theta
        shape = {"hlr_fit": {"theta": theta, "rows": n}, "per_seed": {}}
        for s in a.seeds:
            out = {}
            for name, cls in A2_ARMS.items():
                rv, kept, under = [], [], []
                for h in H.hidden:
                    for c in cards:
                        r, k, u = run(h, c, s, cls(), variant)
                        rv.append(r)
                        kept.append(k)
                        under.append(u)
                out[name] = {"reviews_per_card": statistics.mean(rv), "retained": statistics.mean(kept),
                             "days_under": statistics.mean(under)}
            shape["per_seed"][s] = out
        detail["shapes"][variant] = shape
        print("==", variant, "hlr", theta)
        for name in A2_ARMS:
            col = [shape["per_seed"][s][name] for s in a.seeds]
            print(f"{name:6} reviews {[round(c['reviews_per_card'], 2) for c in col]} retained "
                  f"{[round(c['retained'], 3) for c in col]} days_under {[round(c['days_under'], 1) for c in col]}")
        results[variant] = {"experiment": "A2", "stage": "mastery", "baseline": "fixed",
                            "harness": f"{provenance()['harness']} ({variant})", "arms": {
                                n_: {"complexity": cls.complexity, "metrics": {
                                    "reviews_per_card": [round(shape["per_seed"][s][n_]["reviews_per_card"], 3)
                                                         for s in a.seeds]}}
                                for n_, cls in A2_ARMS.items()}}
    write("a2_detail.json", detail)
    for v, r in results.items():
        write(f"a2_results_{v}.json", r)


if __name__ == "__main__":
    main()
