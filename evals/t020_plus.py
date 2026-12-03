"""T020+: recent-paper arms (2024-2026) against the D017 pipeline, on T020's own loop (stream 5 code, read only).

    T020_PATH=<checkout of wbs/5.1-research> HARNESS_PATH=<this repo> python -m evals.t020_plus [--sim sim1|sim1b] [--quick]

Baseline (D017): fixed diagnostic, bar + Elo >= 0.85, fixed review ladder, wheel-spin.
Each challenger changes ONE slot. Arms and the paper behind each:
  A  thr@0.80/0.90/0.95   mastery threshold (Zhang, Baker et al., EDM 2025: 0.98 > 0.95 on real data)
  B  warm                 Elo starts from the student's own claim, shrunk by half (Kandemir, Vie et al., LAK 2024)
  C  fastk                Elo with K that starts high and settles, for skill that grows while answering
                          (an approximation of Sigfrid et al. 2024's growth model, not the paper's estimator)
  E  guess                guess-aware Elo: P(correct) = g + (1 - g) * sig(theta - b) on 4-option items
                          (Liu et al. 2025: guessing corrupts learner models; 3PL-style floor). sim-1 has no time
  D  flat                 struggle = 10+ answers and the success rate of the last 5 is no better than the 5 before
                          and under 0.6 (Yamauchi et al., ICCE 2024: progression, not a fixed mastery rule)
  BE warm+guess           B and E together
The app never reads the hidden truth: the warm start uses the student's claim (truth + claim_bias + noise).
"""
from __future__ import annotations

import argparse
import json
import math
import os
import random
import statistics
import sys
from pathlib import Path

T020 = os.environ.get("T020_PATH")
if not T020 or not (Path(T020) / "experiments" / "t020").is_dir():
    sys.exit("set T020_PATH to a checkout of wbs/5.1-research")
sys.path.insert(0, T020)

from experiments.t020 import models as M  # noqa: E402
from experiments.t020 import rounds as R  # noqa: E402

OUT = Path(__file__).resolve().parent / "out" / "t020_plus"
_CUR = {"h": None, "card": None}


def _claim(h, card):
    """What the app may see: the student's self-report, biased like real claims. Seeded, so reruns match."""
    m = h["mastery"].get(card)
    if m is None:
        return None
    r = random.Random(f"{h['id']}|{card}")
    return min(0.95, max(0.05, m + float(h.get("claim_bias") or 0) + r.gauss(0, 0.15)))


class EloPlus(M.EloModel):
    def __init__(self, ctx, card, threshold=0.85, k=0.4, warm=False, guess=0.0, fastk=False):
        super().__init__(ctx, card, threshold=threshold, k=k)
        self.g, self.fastk = guess, fastk
        if warm and _CUR["h"] is not None:
            c = _claim(_CUR["h"], card)
            if c is not None:
                self.theta = 0.5 * math.log(c / (1 - c))  # shrink: a claim is weak evidence (PS 2.2)

    def _p(self, b):
        return self.g + (1 - self.g) * M.sig(self.theta - b)

    def observe(self, o):
        k = self.k * (2.0 / (1 + 0.15 * self.n) + 0.5) if self.fastk else self.k
        self.theta += k * (o.score - self._p(o.b))
        self.n += 1

    def predict(self, b):
        return self._p(b)


def bar_plus(**kw):
    class BarPlus(M._State):
        name, complexity = "bar_plus_custom", 3

        def __init__(self, ctx, card, threshold=0.85):
            self.bar = M.PrdBar(ctx, card)
            self.p = EloPlus(ctx, card, threshold=threshold, **kw)
            self.th = threshold

        def observe(self, o):
            self.bar.observe(o)
            self.p.observe(o)

        @property
        def proven(self):
            return M.sig(self.p.theta) >= self.th and self.bar.proven

        def belief(self):
            return M.sig(self.p.theta)

        def predict(self, b):
            return self.p.predict(b)
    return BarPlus


class Flat(M.Struggle):
    name, complexity = "flat", 1

    def flag(self):
        h = self.hist
        if len(h) < 10:
            return False
        last, prev = h[-5:], h[-10:-5]
        acc = lambda xs: sum(o.correct for o in xs) / len(xs)
        return acc(last) <= acc(prev) and acc(last) < 0.6


M.A1_ARMS.update({"plus_warm": bar_plus(warm=True), "plus_fastk": bar_plus(fastk=True),
                  "plus_guess": bar_plus(guess=M.GUESS_FORMAT),
                  "plus_warm_guess": bar_plus(warm=True, guess=M.GUESS_FORMAT)})
R.STRUGGLE["flat"] = Flat
for k in ("plus_warm", "plus_fastk", "plus_guess", "plus_warm_guess", "flat"):
    R.COMPLEX[k] = 3 if k.startswith("plus") else 1

_orig_run_card = R.run_card


def _run_card(h, card, *a, **kw):
    _CUR["h"], _CUR["card"] = h, card
    return _orig_run_card(h, card, *a, **kw)


R.run_card = _run_card

BASE = ("fixed", "bar_plus_elo@0.85", "fixed", "wheel_spin")
PATHS = {
    "D017 baseline": BASE,
    "A thr 0.80": ("fixed", "bar_plus_elo@0.8", "fixed", "wheel_spin"),
    "A thr 0.90": ("fixed", "bar_plus_elo@0.9", "fixed", "wheel_spin"),
    "A thr 0.95": ("fixed", "bar_plus_elo@0.95", "fixed", "wheel_spin"),
    "B warm start": ("fixed", "plus_warm@0.85", "fixed", "wheel_spin"),
    "C fast-K Elo": ("fixed", "plus_fastk@0.85", "fixed", "wheel_spin"),
    "E guess-aware": ("fixed", "plus_guess@0.85", "fixed", "wheel_spin"),
    "BE warm+guess": ("fixed", "plus_warm_guess@0.85", "fixed", "wheel_spin"),
    "D flat struggle": ("fixed", "bar_plus_elo@0.85", "fixed", "flat"),
}


def summarise(per_seed):
    keys = ("false_proven", "proven_share", "checks_to_proven", "lapsed_share", "reached_goal", "truth_end",
            "flags_per_run")
    out = {}
    for k in keys:
        vals = [p[k] for p in per_seed if p[k] is not None]
        out[k] = round(statistics.mean(vals), 4) if vals else None
        out[k + "_sd"] = round(statistics.pstdev(vals), 4) if len(vals) > 1 else 0.0
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--sim", default="sim1")
    ap.add_argument("--quick", action="store_true", help="10 students, 1 seed (smoke test)")
    a = ap.parse_args(argv)
    H = R.harness()
    hidden, cards = H.hidden, R.one_leaf_cards()
    seeds = R.SEEDS
    if a.quick:
        hidden, seeds = hidden[:10], (1,)
    res = {"sim": a.sim, "provenance": R.provenance(), "students": len(hidden), "cards": len(cards),
           "seeds": list(seeds), "arms": {}}
    for label, p in PATHS.items():
        s = summarise(R.run_path(p, hidden, cards, a.sim, seeds=seeds))
        res["arms"][label] = {"path": p, **s}
        print(f"{label:16} FP {s['false_proven']}  proven {s['proven_share']}  checks {s['checks_to_proven']}  "
              f"lapsed {s['lapsed_share']}  goal {s['reached_goal']}  flags {s['flags_per_run']}", flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    f = OUT / f"{a.sim}{'_quick' if a.quick else ''}.json"
    f.write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(f"written {f}")


if __name__ == "__main__":
    main()
