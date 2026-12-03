"""T020 round 1, slot A3: the diagnostic, 12 questions or fewer (evals/plans/4c-engine-master-plan.md section 7.2).

    HARNESS_PATH=<checkout of wbs/2.2-harness> python -m experiments.t020.a3_diagnose [--seeds 1 2 3] [--out DIR]
    HARNESS_PATH=... python -m experiments.t020.a3_diagnose --repro     # must match the harness's M-07 first

Runs on sim-1, on the engine's one-leaf cards only (same scope as the harness's M-07). Every item-selection policy
runs to 12 questions and logs its belief after each answer, so a stop rule is a point on the usable-vs-questions
curve, not a separate run. Nothing here is tuned on the students it is scored on: every parameter below is fixed
before the first run and written into the results file.

Arms (complexity rank in brackets; ties go to the simpler arm):
  fixed10 [1]  A3-a: the same 10 non-trap items for everyone, easiest first, Elo update as the engine's. Baseline.
  elo     [2]  A3-b: the engine's diagnose('gaps') as built (least-seen leaf, then p nearest 0.5; stops at 4).
  irt     [3]  A3-c: grid posterior over ability, next item = most Fisher information at the posterior mean,
               stop when the posterior SD < SD_STOP (or 12).
  elo_sd  [3]  A3-e: A3-b's item choice, with A3-c's posterior and stop rule.
A3-d (graph-aware) needs sim-2: not run.

Scoring truth: the student's mastery *before* the diagnostic (as M-07 defines it). sim-1 students learn while they
answer, so the truth at stop is reported beside it; long arms move the truth further.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import statistics
import subprocess
import sys
import types
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]

# ---- fixed arm parameters (set before any run; not tuned on the cohort)
USABLE = 0.15  # M-07 "usable diagnosis": |belief - truth| <= 0.15. Proposed by tech-pm; tech-2 and tech lead not yet
MAX_Q = 12  # PRD 8.6: "find my gaps" stops by 12
FIXED_N = 10  # A3-a
HINT_CREDIT = 0.5  # same for every arm: a hinted right answer counts half (the engine's rule)
PRIOR_SD = 1.5  # grid prior N(0, 1.5^2) on the engine's Elo (logit) scale; wide, centred on "average"
SD_STOP = 0.6  # posterior SD (logits) at which irt / elo_sd stop; 0.4 and 0.8 are reported as a sweep
SD_SWEEP = (0.4, 0.6, 0.8)
GRID = [(-60 + i) / 10 for i in range(121)]  # -6..6 logits in steps of 0.1


def _load():
    hp = os.environ.get("HARNESS_PATH")
    if not hp or not (Path(hp) / "evals").is_dir():
        sys.exit("set HARNESS_PATH to a checkout of wbs/2.2-harness")
    for p in (hp, str(REPO)):
        if p not in sys.path:
            sys.path.insert(0, p)
    # engine/__init__ pulls in the validator and SQLAlchemy; load the pure modules under a bare package (as the
    # harness adapter does) so this runs without database libraries.
    if "engine" not in sys.modules:
        pkg = types.ModuleType("engine")
        pkg.__path__ = [str(REPO / "engine")]
        sys.modules["engine"] = pkg
    import importlib
    T = importlib.import_module("engine.types")
    D = importlib.import_module("engine.diagnose")
    from evals.sim.items import bank
    from evals.sim.model import VERSION, SimStudent, from_elo, to_elo
    from evals.sim.validity import load_hidden
    return T, D, bank, SimStudent, from_elo, to_elo, load_hidden, VERSION, hp


def _commit(path) -> str:
    r = subprocess.run(["git", "-C", str(path), "rev-parse", "--short", "HEAD"], capture_output=True, text=True)
    return r.stdout.strip() or "unknown"


def one_leaf_cards() -> list[str]:
    raw = json.loads((REPO / "engine" / "data" / "cards.sample.json").read_text(encoding="utf-8"))["cards"]
    return sorted(c["id"] for c in raw if not c["topics"])


# ---- belief models

def _p(theta, b):
    return 1.0 / (1.0 + math.exp(-(theta - b)))


class Posterior:
    """Grid posterior over one ability (logits), Rasch likelihood, fractional credit for hinted answers."""

    def __init__(self):
        self.logw = [-(t * t) / (2 * PRIOR_SD ** 2) for t in GRID]

    def update(self, b, score):
        self.logw = [lw + score * math.log(_p(t, b)) + (1 - score) * math.log(1 - _p(t, b))
                     for lw, t in zip(self.logw, GRID)]

    def _w(self):
        m = max(self.logw)
        w = [math.exp(x - m) for x in self.logw]
        s = sum(w)
        return [x / s for x in w]

    def mean_sd(self):
        w = self._w()
        mu = sum(x * t for x, t in zip(w, GRID))
        return mu, math.sqrt(max(0.0, sum(x * (t - mu) ** 2 for x, t in zip(w, GRID))))


def _score(correct, hinted):
    return (HINT_CREDIT if hinted else 1.0) if correct else 0.0


# ---- one diagnostic, run to MAX_Q, logging belief (0..1) and posterior SD after each answer

def run_card(arm, sim, card, items, T, D, from_elo, to_elo):
    leaf = f"card:{card}"
    cdef = T.CardDef(id=card, name=card, topics=(), leaves=frozenset({leaf}), journeys=())
    ebank = {it.id: T.Item(it.id, {leaf: 1.0}, to_elo(it.difficulty)) for it in items}
    by_id = {it.id: it for it in items}
    start_truth = sim.mastery[card]
    answers, trace, post = [], [], Posterior()
    engine_stop = None  # question count at which the engine's own rule stopped (elo arm)
    fixed = sorted((it for it in items if not it.trap), key=lambda i: (i.difficulty, i.id))[:FIXED_N]
    limit = FIXED_N if arm == "fixed10" else MAX_Q
    for k in range(limit):
        if arm == "fixed10":
            nxt = fixed[k].id
        elif arm in ("elo", "elo_sd"):
            diag = D.diagnose(cdef, answers, ebank, "gaps")
            if diag.stop and engine_stop is None:
                engine_stop = diag.asked
            nxt = diag.next_item or D._pick(ebank, answers, diag.ability, {leaf: len(answers)}, "gaps")
        else:  # irt: max Fisher information p(1-p) at the posterior mean
            mu, _ = post.mean_sd()
            asked = {a.item_id for a in answers}
            left = [it for it in items if it.id not in asked]
            nxt = max(left, key=lambda it: (_p(mu, to_elo(it.difficulty)) * (1 - _p(mu, to_elo(it.difficulty))),
                                            it.id)).id
        a = sim.answer(by_id[nxt], day=0.0)
        answers.append(T.Answer(nxt, a.correct, a.hinted))
        post.update(to_elo(by_id[nxt].difficulty), _score(a.correct, a.hinted))
        mu, sd = post.mean_sd()
        elo_ab = D.diagnose(cdef, answers, ebank, "gaps").ability[leaf]
        belief = from_elo(elo_ab) if arm in ("fixed10", "elo") else from_elo(mu)
        trace.append({"belief": belief, "elo_belief": from_elo(elo_ab), "post_belief": from_elo(mu), "sd": sd,
                      "truth_now": sim.mastery[card]})
    if arm == "elo" and engine_stop is None:
        engine_stop = D.diagnose(cdef, answers, ebank, "gaps").asked
    return {"start_truth": start_truth, "trace": trace, "engine_stop": engine_stop}


def stop_at(arm, run, sd_stop=SD_STOP):
    """Questions asked under the arm's own stop rule."""
    if arm == "fixed10":
        return FIXED_N
    if arm == "elo":
        return run["engine_stop"]
    for k, t in enumerate(run["trace"], 1):
        if t["sd"] < sd_stop:
            return k
    return len(run["trace"])


ARMS = {"fixed10": 1, "elo": 2, "irt": 3, "elo_sd": 3}


def run_all(seed, hidden, cards, ctx, learning=True):
    T, D, bank, SimStudent, from_elo, to_elo = ctx
    items = bank()
    out = {arm: [] for arm in ARMS}
    for h in hidden:
        for card in cards:
            for arm in ARMS:
                # one simulated student per (student, card, seed): arms see the same student, cards don't share a stream
                sim = SimStudent.from_hidden(h, run_seed=f"{seed}-{card}")
                if not learning:  # side run: the student does not learn while answering
                    sim.learning_rate = 0.0
                out[arm].append(run_card(arm, sim, card, items[card], T, D, from_elo, to_elo))
    return out


def summarise(arm, runs, sd_stop=SD_STOP):
    usable, usable_now, sq, asked, bias_e, bias_p = [], [], [], [], [], []
    for r in runs:
        k = stop_at(arm, r, sd_stop)
        t = r["trace"][k - 1]
        usable.append(abs(t["belief"] - r["start_truth"]) <= USABLE)
        usable_now.append(abs(t["belief"] - t["truth_now"]) <= USABLE)
        sq.append((t["belief"] - r["start_truth"]) ** 2)
        asked.append(k)
        bias_e.append(t["elo_belief"] - r["start_truth"])
        bias_p.append(t["post_belief"] - r["start_truth"])
    curve = []
    for k in range(1, MAX_Q + 1):
        pts = [abs(r["trace"][k - 1]["belief"] - r["start_truth"]) <= USABLE for r in runs if len(r["trace"]) >= k]
        curve.append(round(statistics.mean(pts), 4) if pts else None)
    return {"usable": statistics.mean(usable), "usable_truth_at_stop": statistics.mean(usable_now),
            "rmse": math.sqrt(statistics.mean(sq)), "median_q": statistics.median(asked),
            "mean_q": statistics.mean(asked), "curve": curve,
            "bias_elo_belief": statistics.mean(bias_e), "bias_post_belief": statistics.mean(bias_p),
            "bands": _bands(arm, runs, sd_stop)}


def _bands(arm, runs, sd_stop):
    out = {}
    for lo, hi in ((0, .2), (.2, .4), (.4, 1.01)):
        pts = [abs(r["trace"][stop_at(arm, r, sd_stop) - 1]["belief"] - r["start_truth"]) <= USABLE
               for r in runs if lo <= r["start_truth"] < hi]
        out[f"{lo}-{min(hi, 1)}"] = [len(pts), round(statistics.mean(pts), 3) if pts else None]
    return out


def repro(ctx, hidden, cards):
    """The harness's M-07, re-run through this file's engine calls: one sim per student, run_seed 7, cards in order."""
    T, D, bank, SimStudent, from_elo, to_elo = ctx
    items = bank()
    asked, usable = [], []
    for h in hidden:
        sim = SimStudent.from_hidden(h, run_seed=7)
        for card in cards:
            leaf = f"card:{card}"
            cdef = T.CardDef(id=card, name=card, topics=(), leaves=frozenset({leaf}), journeys=())
            ebank = {it.id: T.Item(it.id, {leaf: 1.0}, to_elo(it.difficulty)) for it in items[card]}
            answers = []
            diag = D.diagnose(cdef, answers, ebank, "gaps")
            while diag.next_item:
                it = next(i for i in items[card] if i.id == diag.next_item)
                a = sim.answer(it, day=0.0)
                answers.append(T.Answer(it.id, a.correct, a.hinted))
                diag = D.diagnose(cdef, answers, ebank, "gaps")
            asked.append(diag.asked)
            usable.append(abs(from_elo(diag.ability[leaf]) - h["mastery"][card]) <= USABLE)
    return {"median_questions": statistics.median(asked), "usable_share": round(statistics.mean(usable), 3)}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, nargs="+", default=[1, 2, 3])
    ap.add_argument("--out", default=str(REPO / "experiments" / "t020" / "out"))
    ap.add_argument("--repro", action="store_true")
    ap.add_argument("--no-learning", action="store_true", help="side run: sim students do not learn while answering")
    a = ap.parse_args(argv)
    T, D, bank, SimStudent, from_elo, to_elo, load_hidden, sim_version, hp = _load()
    ctx = (T, D, bank, SimStudent, from_elo, to_elo)
    hidden, cards = load_hidden(), one_leaf_cards()
    cards = [c for c in cards if c in bank()]
    if a.repro:
        print(json.dumps(repro(ctx, hidden, cards)))
        return
    per_seed = {}
    for s in a.seeds:
        runs = run_all(s, hidden, cards, ctx, learning=not a.no_learning)
        per_seed[s] = {arm: summarise(arm, runs[arm]) for arm in ARMS}
        per_seed[s]["_sweep"] = {f"{arm}@sd{x}": summarise(arm, runs[arm], x) for arm in ("irt", "elo_sd")
                                 for x in SD_SWEEP}
    again = run_all(a.seeds[0], hidden, cards, ctx, learning=not a.no_learning)
    rerun_same = float(all(summarise(arm, again[arm]) == per_seed[a.seeds[0]][arm] for arm in ARMS))

    harness = f"{sim_version}@{_commit(hp)}"
    results = {"experiment": "A3", "stage": "mastery", "baseline": "fixed10", "harness": harness,
               "engine": _commit(REPO), "scope": f"sim-1 only; {len(cards)} engine one-leaf cards; "
               f"{len(hidden)} students; seeds {a.seeds}",
               "params": {"usable": USABLE, "max_q": MAX_Q, "fixed_n": FIXED_N, "hint_credit": HINT_CREDIT,
                          "prior_sd": PRIOR_SD, "sd_stop": SD_STOP, "truth": "mastery before the diagnostic",
                          "learning_during_test": not a.no_learning},
               "arms": {}}
    for arm, cx in ARMS.items():
        col = [per_seed[s][arm] for s in a.seeds]
        results["arms"][arm] = {"complexity": cx, "metrics": {
            "diagnosis_usable": [round(c["usable"], 4) for c in col],
            "diagnosis_questions": [c["median_q"] for c in col],
            "belief_rmse": [round(c["rmse"], 4) for c in col],
            "rerun_same": rerun_same}}
    detail = {"per_seed": {str(s): v for s, v in per_seed.items()}}
    out = Path(a.out) / ("no_learning" if a.no_learning else "")
    out.mkdir(parents=True, exist_ok=True)
    (out / "a3_results.json").write_text(json.dumps(results, indent=1), encoding="utf-8")
    (out / "a3_detail.json").write_text(json.dumps(detail, indent=1), encoding="utf-8")
    for arm in ARMS:
        c = [per_seed[s][arm] for s in a.seeds]
        print(f"{arm:8} usable {[round(x['usable'], 3) for x in c]}  at-stop-truth "
              f"{[round(x['usable_truth_at_stop'], 3) for x in c]}  medQ {[x['median_q'] for x in c]}  "
              f"rmse {[round(x['rmse'], 3) for x in c]}  bias elo/post {round(c[0]['bias_elo_belief'], 3)}/"
              f"{round(c[0]['bias_post_belief'], 3)}  bands {c[0]['bands']}")
    print("rerun_same", rerun_same, "->", out / "a3_results.json")


if __name__ == "__main__":
    main()
