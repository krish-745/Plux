"""E3: guess-aware scoring, done fairly. Elo+bar vs guess-aware Elo+bar, each with and without fast-K.

    HARNESS_PATH=<wbs/2.2-harness> python -m experiments.t020.e3_guess [--sim NAME ...] [--quick] [--workers 4]

Parameters fixed before the first run:
- Guess-aware P(correct) = g + (1-g)*sig(theta-b), g = 1/options for an MCQ item, 0 otherwise. Options per item are not
  recorded anywhere in the graph (it has `format`; option counts live outside it), so g = 0.25 (4 options), as in t020_plus.
- Fast-K: k = 0.4 * (2/(1+0.15 n) + 0.5), exactly t020_plus.
- Pipeline = D017: fixed diag, fixed review ladder, wheel_spin, threshold 0.85, 63 students x one-leaf cards x seeds 1-3.
- Simulators: sim1 (built-in 0.2 floor), sim1_g0 (GUESS=0, set by env T020_GUESS=0), sim1b (difficulty-blind, guess 0.15),
  mixed (sim-1; items with an odd index in the card's bank have no floor, even-index items keep 0.2). In `mixed` the
  arm is told which items are MCQ. In the other sims every item is MCQ to the arm (g=0.25), so sim1_g0 is the arm
  being wrong about the floor.
- The Proven call is attributed to the format of the answer that triggered it.
"""
from __future__ import annotations

import argparse
import json
import statistics
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from experiments.t020 import loop as L
from experiments.t020 import models as M
from experiments.t020 import rounds as R
from experiments.t020.common import GOAL_LEVEL, commit, harness, one_leaf_cards, provenance

OUT = Path(__file__).resolve().parent / "out" / "e3"
G_MCQ = M.GUESS_FORMAT  # 0.25


def is_mcq(item_id: str) -> bool:
    """Mixed rule: even index in the card's bank = MCQ, odd = no floor (sim side and arm side use the same rule)."""
    return int(item_id.rsplit(":", 1)[1]) % 2 == 0


_MIXED = []


def _mixed_cls():
    if not _MIXED:
        H = harness()

        class SimMixed(H.SimStudent):
            def answer(self, item, day, allow_hint=True):
                if is_mcq(item.id):
                    return super().answer(item, day, allow_hint)
                old = H.model.GUESS
                H.model.GUESS = 0.0
                try:
                    return super().answer(item, day, allow_hint)
                finally:
                    H.model.GUESS = old
        _MIXED.append(SimMixed)
    return _MIXED[0]


_orig_make = L.make_sim


def make_sim(h, seed, card, variant="sim1"):
    if variant == "mixed":
        H = harness()
        sim = H.SimStudent.from_hidden(h, run_seed=f"{seed}-{card}")
        sim.__class__ = _mixed_cls()
        return sim
    return _orig_make(h, seed, card, "sim1b" if variant == "sim1b" else "sim1")


L.make_sim = make_sim


class EloG(M.EloModel):
    def __init__(self, ctx, card, threshold=0.85, k=0.4, guess=False, fastk=False, told=False):
        super().__init__(ctx, card, threshold=threshold, k=k)
        self.guess, self.fastk, self.told = guess, fastk, told

    def _g(self, item_id):
        if not self.guess:
            return 0.0
        return G_MCQ if (not self.told or is_mcq(item_id)) else 0.0

    def observe(self, o):
        g = self._g(o.item_id)
        k = self.k * (2.0 / (1 + 0.15 * self.n) + 0.5) if self.fastk else self.k
        self.theta += k * (o.score - (g + (1 - g) * M.sig(self.theta - o.b)))
        self.n += 1

    def predict(self, b):
        g = G_MCQ if self.guess else 0.0
        return g + (1 - g) * M.sig(self.theta - b)


def bar_g(**kw):
    class BarG(M._State):
        name, complexity = "bar_g", 3

        def __init__(self, ctx, card, threshold=0.85):
            self.bar = M.PrdBar(ctx, card)
            self.p = EloG(ctx, card, threshold=threshold, **kw)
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
    return BarG


def build_arms(told):
    return {"elo": bar_g(), "guess": bar_g(guess=True, told=told),
            "fastk": bar_g(fastk=True), "fastk_guess": bar_g(fastk=True, guess=True, told=told)}


def run_one(args):
    """One (sim, arm) cell over all students, cards and seeds. Per-seed stats, split by trigger format."""
    sim, arm, quick = args
    H = harness()
    hidden, cards, seeds = H.hidden, one_leaf_cards(), R.SEEDS
    if quick:
        hidden, seeds = hidden[:6], (1,)
    if arm == "asbuilt":
        path = ("engine", "prd_bar", "none", "engine_2of3")
        mk = R.mastery("prd_bar")
    else:
        path = ("fixed", "bar", "fixed", "wheel_spin")
        cls = build_arms(told=(sim == "mixed"))[arm]
        mk = lambda c, k: cls(c, k, threshold=0.85)
    d, _, r, s = path
    per_seed = []
    for seed in seeds:
        runs = []
        for h in hidden:
            for c in cards:
                ids = []
                run = L.run_card(h, c, seed, mk(H, c), diag=R.DIAG[d], review=R.REVIEW[r](),
                                 struggle=R.STRUGGLE[s]() if R.STRUGGLE[s] else None, sim_variant=sim,
                                 on_answer=lambda sm, o, ids=ids: ids.append(o.item_id))
                run.trigger = ids[run.proven_at - 1] if run.proven_at else None
                runs.append(run)
        proven = [x for x in runs if x.proven_at]

        def fp(sel):
            return (sum(x.truth_at_proven < GOAL_LEVEL for x in sel), len(sel))
        mc = [x for x in proven if sim != "mixed" or is_mcq(x.trigger)]
        nm = [x for x in proven if sim == "mixed" and not is_mcq(x.trigger)]
        per_seed.append({
            "fp_all": fp(proven), "fp_mcq": fp(mc), "fp_nonmcq": fp(nm),
            "proven_share": len(proven) / len(runs), "n_runs": len(runs),
            "checks": statistics.mean(x.checks_at_proven for x in proven) if proven else None,
            "lapsed": sum(x.lapsed_days for x in proven) / max(1, sum(x.proven_days for x in proven)),
            "reached_goal": statistics.mean(x.truth_end >= GOAL_LEVEL for x in runs),
            "truth_end": statistics.mean(x.truth_end for x in runs),
            "worst": sorted((round(x.truth_at_proven, 3), x.student, x.card) for x in proven)[:3]})
    return sim, arm, per_seed


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--sim", nargs="*", default=["sim1", "sim1b", "mixed"])
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--tag", default="")
    a = ap.parse_args(argv)
    tasks = [(s, arm, a.quick) for s in a.sim for arm in ("asbuilt", "elo", "guess", "fastk", "fastk_guess")]
    OUT.mkdir(parents=True, exist_ok=True)
    repo = Path(R.__file__).resolve().parents[2]
    res = {"provenance": {**provenance(), "graph": json.loads((repo / "experiments/kg/base/SOURCE.json").read_text())["commit"],
                          "branch": commit(repo)}, "quick": a.quick, "cells": {}}
    name = f"results{'_quick' if a.quick else ''}{a.tag}.json"
    with ProcessPoolExecutor(a.workers) as ex:
        for sim, arm, ps in ex.map(run_one, tasks):
            res["cells"][f"{sim}|{arm}"] = ps
            print(sim, arm, "FP", [p["fp_all"] for p in ps], "checks", [round(p["checks"] or 0, 2) for p in ps], flush=True)
            (OUT / name).write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
