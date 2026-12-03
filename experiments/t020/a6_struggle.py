"""T020 round 1, slot A6: detecting struggle (master plan §6.2).

    HARNESS_PATH=... python -m experiments.t020.a6_struggle [--seeds 1 2 3]

Detectors only watch here (no step-down), so all arms see the same practice stream; a detector restarts after
each flag, as it would in the product. Truth (fixed before any run, from the hidden student):
  struggling = an uncorrected misconception on the card, OR mastery < 0.70 and the student would need more than
  20 further answers to reach 0.70 at their own learning rate (sim-1's update, assuming half right).
Metrics: detection lead time (practice answers from the start of a struggle episode to the first flag in it; an
episode with no flag counts its full length) and false alarms per 100 practice answers outside struggle.
A6-e (rapid-guess filter) needs response times, which sim-1 does not produce: not run.
"""
from __future__ import annotations

import argparse
import math
import statistics

from experiments.t020 import models as M
from experiments.t020.common import harness, one_leaf_cards, provenance, write
from experiments.t020.loop import run_card

NEED = 20
HELD_OUT_SEED = 99


class Never:
    proven = False

    def observe(self, o):
        pass

    def belief(self):
        return None

    def predict(self, b):
        return None


def truth(sim, card, day):
    if sim.misconceptions.get(card, 0) > 0:
        return True
    m = sim.effective(card, day)
    if m >= 0.70:
        return False
    step = sim.learning_rate * 0.7  # expected share of the gap closed per answer at half right
    if step <= 0:
        return True
    need = math.log(0.30 / (1 - m)) / math.log(1 - step)
    return need > NEED


def stream(h, card, seed, arms, sim_variant="sim1"):
    """Per arm: list of (truth, flagged) per practice answer."""
    rows = {n: [] for n in arms}
    feats = []

    def hook(sim, o):
        if o.kind != "practice":
            return
        t = truth(sim, card, o.day)
        for n, d in arms.items():
            d.observe(o)
            f = d.flag()
            rows[n].append((t, f))
            if f:
                d.hist.clear()
        # features for the learned detector's fit: computed on the raw stream, last 10 practice answers
        feats.append((t, list(arms.values())[0]))
    run_card(h, card, seed, Never(), stop_on_proven=False, on_answer=hook, sim_variant=sim_variant)
    return rows


def lead_and_alarms(rows):
    leads, alarms, calm = [], 0, 0
    i, n = 0, len(rows)
    while i < n:
        t, f = rows[i]
        if not t:
            calm += 1
            alarms += f
            i += 1
            continue
        j, hit = i, None
        while j < n and rows[j][0]:
            if rows[j][1] and hit is None:
                hit = j - i
            j += 1
        leads.append(hit if hit is not None else j - i)
        i = j
    return leads, alarms, calm


def fit_learned(hidden, cards):
    """Logistic regression (gradient descent, L2) on held-out seed 99 features -> truth."""
    X, Y = [], []

    class Feat(M.Struggle):
        def flag(self):
            return False
    for h in hidden:
        for c in cards:
            f = Feat()

            def hook(sim, o, f=f, c=c):
                if o.kind != "practice":
                    return
                f.observe(o)
                if len(f.hist) >= 10:
                    X.append(M.LearnedDetector.features(f.hist))
                    Y.append(1.0 if truth(sim, c, o.day) else 0.0)
            run_card(h, c, HELD_OUT_SEED, Never(), stop_on_proven=False, on_answer=hook)
    w = [0.0] * 5
    for _ in range(300):
        g = [0.0] * 5
        for x, y in zip(X, Y):
            p = M.sig(sum(a * b for a, b in zip(w, x)))
            for k in range(5):
                g[k] += (p - y) * x[k]
        w = [a - 0.5 * (gk / len(X) + 1e-3 * a) for a, gk in zip(w, g)]
    return tuple(round(a, 4) for a in w), len(X), statistics.mean(Y)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, nargs="+", default=[1, 2, 3])
    a = ap.parse_args(argv)
    H = harness()
    cards = one_leaf_cards()
    coef, n, base = fit_learned(H.hidden, cards)
    M.LearnedDetector.coef = coef
    print("learned fit", coef, n, "struggle base rate", round(base, 3))
    per_seed = {}
    for s in a.seeds:
        agg = {n_: ([], 0, 0) for n_ in M.A6_ARMS}
        for h in H.hidden:
            for c in cards:
                rows = stream(h, c, s, {n_: cls() for n_, cls in M.A6_ARMS.items()})
                for n_, r in rows.items():
                    l, al, ca = lead_and_alarms(r)
                    L, A, C = agg[n_]
                    agg[n_] = (L + l, A + al, C + ca)
        per_seed[s] = {n_: {"lead_time": statistics.mean(L) if L else None, "episodes": len(L),
                            "false_alarms_per_100": 100 * A / C if C else None, "calm_answers": C}
                       for n_, (L, A, C) in agg.items()}
    res = {"experiment": "A6", "stage": "adaptation", "baseline": "str03", "harness": provenance()["harness"],
           "arms": {}}
    for n_, cls in M.A6_ARMS.items():
        col = [per_seed[s][n_] for s in a.seeds]
        res["arms"][n_] = {"complexity": cls.complexity, "metrics": {
            "struggle_lead_time": [round(c["lead_time"], 3) for c in col],
            "struggle_false_alarms": [round(c["false_alarms_per_100"], 3) for c in col]}}
    write("a6_results.json", res)
    write("a6_detail.json", {"provenance": provenance(), "learned_fit": {"coef": coef, "rows": n, "base_rate": base},
                             "need": NEED, "per_seed": per_seed})
    for n_ in M.A6_ARMS:
        col = [per_seed[s][n_] for s in a.seeds]
        print(f"{n_:12} lead {[round(c['lead_time'], 2) for c in col]} alarms/100 "
              f"{[round(c['false_alarms_per_100'], 2) for c in col]} episodes {col[0]['episodes']}")


if __name__ == "__main__":
    main()
