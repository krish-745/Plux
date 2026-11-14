"""T020 rounds 2 and 3: whole card-level paths through the composed loop (loop.run_card).

    HARNESS_PATH=... python -m experiments.t020.rounds round2 [--sim sim1]
    HARNESS_PATH=... python -m experiments.t020.rounds round3 [--sim sim1]

Round 2 crosses the top two arms of every card-level slot that has two runnable arms (A3, A1, A2, A6): 16 paths.
R1 (one runnable arm) and A4 (its arms give identical plans on the prototype, see a4_replan) are fixed.
Round 3 runs the named pipelines of master plan §4 that can run without a key, plus the engine as built today.
Each path: 63 students x 15 one-leaf cards x 3 seeds, six weeks, Proven stops practice, reviews after Proven.
"""
from __future__ import annotations

import argparse
import itertools
import math
import statistics

from experiments.t020 import models as M
from experiments.t020 import schedulers as S
from experiments.t020.common import GOAL_LEVEL, harness, one_leaf_cards, provenance, write
from experiments.t020.loop import ece, run_card

SEEDS = (1, 2, 3)
DIAG_Q = 6  # A3's posterior arms peak at about 6 questions (I-501)


# ---------------------------------------------------------------- diagnostics (A3 arms inside the loop)

def diag_none(sim, items, feed):
    return [], None, 0


def diag_fixed(sim, items, feed):
    """A3-a in the loop: the easiest non-trap practice items, in order (5 exist outside the check pool)."""
    H = harness()
    fixed = sorted((i for i in items if not i.trap), key=lambda i: (i.difficulty, i.id))[:DIAG_Q]
    theta, obs = 0.0, []
    for it in fixed:
        o = feed(it, 0.0, "diag", True)
        theta += 0.4 * (o.score - M.sig(theta - o.b))
        obs.append(o)
    return obs, M.sig(theta), len(obs)


def diag_irt(sim, items, feed):
    """A3-c in the loop: grid posterior, most-informative item, DIAG_Q questions."""
    H = harness()
    post, obs, asked = M.GridPosterior(), [], set()
    for _ in range(min(DIAG_Q, len(items))):
        mu, _ = post.mean_sd()
        left = [i for i in items if i.id not in asked]
        it = max(left, key=lambda i: (M.sig(mu - H.to_elo(i.difficulty)) * (1 - M.sig(mu - H.to_elo(i.difficulty))), i.id))
        asked.add(it.id)
        o = feed(it, 0.0, "diag", True)
        post.update(o.b, o.score)
        obs.append(o)
    return obs, M.sig(post.mean_sd()[0]), len(obs)


def diag_elo_sd(sim, items, feed):
    """A3-e in the loop: the engine's item choice, posterior belief, DIAG_Q questions."""
    H = harness()
    T, D = H.T, H.D
    card = items[0].card
    leaf = f"card:{card}"
    cdef = T.CardDef(id=card, name=card, topics=(), leaves=frozenset({leaf}), journeys=())
    ebank = {i.id: T.Item(i.id, {leaf: 1.0}, H.to_elo(i.difficulty)) for i in items}
    by_id = {i.id: i for i in items}
    answers, post, obs = [], M.GridPosterior(), []
    for _ in range(min(DIAG_Q, len(items))):
        d = D.diagnose(cdef, answers, ebank, "gaps")
        nxt = d.next_item or D._pick(ebank, answers, d.ability, {leaf: len(answers)}, "gaps")
        if nxt is None:
            break
        o = feed(by_id[nxt], 0.0, "diag", True)
        answers.append(T.Answer(nxt, o.correct, o.hinted))
        post.update(o.b, o.score)
        obs.append(o)
    return obs, M.sig(post.mean_sd()[0]), len(obs)


def diag_engine(sim, items, feed):
    """As built: the engine's diagnose('gaps') with its own stop rule (4 questions on a one-leaf card)."""
    H = harness()
    T, D = H.T, H.D
    card = items[0].card
    leaf = f"card:{card}"
    cdef = T.CardDef(id=card, name=card, topics=(), leaves=frozenset({leaf}), journeys=())
    ebank = {i.id: T.Item(i.id, {leaf: 1.0}, H.to_elo(i.difficulty)) for i in items}
    by_id = {i.id: i for i in items}
    answers, obs = [], []
    d = D.diagnose(cdef, answers, ebank, "gaps")
    while d.next_item:
        o = feed(by_id[d.next_item], 0.0, "diag", True)
        answers.append(T.Answer(d.next_item, o.correct, o.hinted))
        obs.append(o)
        d = D.diagnose(cdef, answers, ebank, "gaps")
    return obs, M.sig(d.ability[leaf]), len(obs)


DIAG = {"fixed": diag_fixed, "irt": diag_irt, "elo_sd": diag_elo_sd, "engine": diag_engine, "none": diag_none}


def mastery(name):
    base, _, th = name.partition("@")
    cls = M.A1_ARMS[base]
    return (lambda c, k: cls(c, k, threshold=float(th))) if th else (lambda c, k: cls(c, k))


class NoReview:
    name, complexity = "none", 0

    def start(self, day):
        self.last = day

    def next_day(self):
        return math.inf

    def record(self, day, passed):
        pass


REVIEW = {**S.A2_ARMS, "none": NoReview}
STRUGGLE = {**M.A6_ARMS, "none": None}


# ---------------------------------------------------------------- one path

def run_path(path, hidden, cards, sim_variant, seeds=SEEDS):
    H = harness()
    d, m, r, s = path
    per_seed = []
    for seed in seeds:
        runs, diag_ok, preds, errs = [], [], [], []
        for h in hidden:
            for c in cards:
                arm = mastery(m)(H, c)
                run = run_card(h, c, seed, arm, diag=DIAG[d], review=REVIEW[r](),
                               struggle=STRUGGLE[s]() if STRUGGLE[s] else None, sim_variant=sim_variant)
                runs.append(run)
                if run.diag_belief is not None:
                    diag_ok.append(abs(run.diag_belief - run.start_truth) <= 0.15)
                preds += run.preds[0]
                errs += run.berrs[0]
        proven = [x for x in runs if x.proven_at]
        per_seed.append({
            "false_proven": statistics.mean(x.truth_at_proven < GOAL_LEVEL for x in proven) if proven else None,
            "proven_share": len(proven) / len(runs),
            "checks_to_proven": statistics.mean(x.checks_at_proven for x in proven) if proven else None,
            "diagnosis_usable": statistics.mean(diag_ok) if diag_ok else None,
            "diagnosis_questions": statistics.median(x.diag_q for x in runs),
            "calibration_ece": ece(preds), "belief_rmse": math.sqrt(statistics.mean(e * e for e in errs)) if errs else None,
            "reviews_per_card": statistics.mean(x.reviews for x in proven) if proven else 0.0,
            "lapsed_share": (sum(x.lapsed_days for x in proven) / max(1, sum(x.proven_days for x in proven))),
            "truth_end": statistics.mean(x.truth_end for x in runs),
            "reached_goal": statistics.mean(x.truth_end >= GOAL_LEVEL for x in runs),
            "flags_per_run": statistics.mean(x.flags for x in runs),
            "answers_per_run": statistics.mean(x.answers for x in runs)})
    return per_seed


def personas_and_worst(path, hidden, cards, sim_variant):
    """Seed 1: per persona (N01-N03) false-Proven, proven share and reached goal; the 3 worst Proven calls."""
    H = harness()
    d, m, r, s = path
    calls, per = [], {}
    for h in hidden:
        for c in cards:
            arm = mastery(m)(H, c)
            run = run_card(h, c, 1, arm, diag=DIAG[d], review=REVIEW[r](),
                           struggle=STRUGGLE[s]() if STRUGGLE[s] else None, sim_variant=sim_variant)
            if run.proven_at:
                calls.append((run.truth_at_proven, h["id"], c, run.checks_at_proven, round(run.truth_end, 3)))
            if h["id"].startswith("N"):
                per.setdefault(h["id"], []).append(run)
    out = {"worst": [{"truth_at_proven": round(t, 3), "student": sid, "card": c, "checks": k, "truth_end": e}
                     for t, sid, c, k, e in sorted(calls)[:3]]}
    for sid, runs in per.items():
        pr = [x for x in runs if x.proven_at]
        out[sid] = {"proven_share": round(len(pr) / len(runs), 3),
                    "false_proven": round(statistics.mean(x.truth_at_proven < GOAL_LEVEL for x in pr), 3) if pr else None,
                    "reached_goal": round(statistics.mean(x.truth_end >= GOAL_LEVEL for x in runs), 3)}
    return out


def strong_vs_weak(path, hidden):
    """Gate: same persona, strong vs weak day-21 quiz, does the mastery arm's state right after differ?"""
    H = harness()
    d, m, r, s = path
    out = []
    for h in [x for x in hidden if x["id"].startswith("N")]:
        for c in one_leaf_cards():
            st = []
            for q in ("strong", "weak"):
                arm = mastery(m)(H, c)
                run = run_card(h, c, 1, arm, diag=DIAG[d], review=REVIEW[r](),
                               struggle=STRUGGLE[s]() if STRUGGLE[s] else None, stop_on_proven=False, quiz=q)
                st.append(run.after_quiz[0])
            out.append(st[0] != st[1])
    return statistics.mean(out)


METRICS = ("false_proven", "checks_to_proven", "diagnosis_usable", "diagnosis_questions", "calibration_ece",
           "belief_rmse", "reviews_per_card")
COMPLEX = {"fixed": 1, "engine": 1, "none": 0, "irt": 2, "elo_sd": 2, "prd_bar": 1, "elo@0.75": 2,
           "bar_plus_elo@0.85": 3, "beta_lcb@0.6": 3, "kt_v6": 4, "kt_v7": 4, "hlr": 2, "fsrs": 2, "sm2": 1,
           "wheel_spin": 1, "engine_2of3": 1, "str03": 1, "str03_plus": 2}


def results_file(name, paths, rows, svw, sim_variant, baseline, rerun):
    res = {"experiment": name, "stage": "all", "baseline": baseline,
           "harness": f"{provenance()['harness']} ({sim_variant})", "arms": {}}
    for label, path in paths.items():
        per = rows[label]
        met = {}
        for k in METRICS:
            vals = [p[k] for p in per]
            if all(v is not None for v in vals):
                met[k] = [round(v, 4) for v in vals]
        met["strong_vs_weak_differs"] = round(svw[label], 3)
        met["rerun_same"] = rerun[label]
        res["arms"][label] = {"complexity": sum(COMPLEX.get(x, 2) for x in path), "metrics": met}
    return res


ROUND2 = {"A3": ["irt", "fixed"], "A1": ["bar_plus_elo@0.85", "elo@0.75"], "A2": ["fixed", "hlr"],
          "A6": ["wheel_spin", "engine_2of3"]}
ROUND3 = {"P-asbuilt": ("engine", "prd_bar", "none", "engine_2of3"),
          "P-A_rules": ("fixed", "prd_bar", "fixed", "str03"),
          "P-B_classic": ("elo_sd", "beta_lcb@0.6", "fsrs", "str03"),
          "P-C_frontier": ("irt", "kt_v6", "fsrs", "str03_plus")}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("round", choices=["round2", "round3"])
    ap.add_argument("--sim", default="sim1")
    ap.add_argument("--best", default="", help="round3: the P-best path as d,m,r,s")
    a = ap.parse_args(argv)
    H = harness()
    hidden, cards = H.hidden, one_leaf_cards()
    if a.round == "round2":
        paths = {"|".join(p): p for p in itertools.product(*ROUND2.values())}
        baseline = "|".join(x[1] for x in ROUND2.values())  # the runners-up path as the baseline
    else:
        paths = dict(ROUND3)
        if a.best:
            paths["P-best"] = tuple(a.best.split(","))
        baseline = "P-asbuilt"
    rows, svw = {}, {}
    for label, p in paths.items():
        rows[label] = run_path(p, hidden, cards, a.sim)
        svw[label] = strong_vs_weak(p, hidden)
        r0 = rows[label][0]
        print(f"{label:45} FP {r0['false_proven'] and round(r0['false_proven'], 3)} share {round(r0['proven_share'], 3)} "
              f"checks {r0['checks_to_proven'] and round(r0['checks_to_proven'], 2)} diagOK {r0['diagnosis_usable'] and round(r0['diagnosis_usable'], 3)} "
              f"reviews {round(r0['reviews_per_card'], 1)} lapsed {round(r0['lapsed_share'], 3)} goal {round(r0['reached_goal'], 3)} "
              f"end {round(r0['truth_end'], 3)} flags {round(r0['flags_per_run'], 2)} svw {round(svw[label], 3)}", flush=True)
    # rerun check per path: 10 students, seed 1, run twice in this process
    rerun = {label: float(run_path(p, hidden[:10], cards, a.sim, seeds=(1,)) ==
                          run_path(p, hidden[:10], cards, a.sim, seeds=(1,))) for label, p in paths.items()}
    extra = {label: personas_and_worst(p, hidden, cards, a.sim) for label, p in paths.items()}
    res = results_file(a.round.upper(), paths, rows, svw, a.sim, baseline, rerun)
    write(f"{a.round}_{a.sim}_results.json", res)
    write(f"{a.round}_{a.sim}_detail.json", {"provenance": provenance(), "paths": {k: list(v) for k, v in paths.items()},
                                            "per_seed": rows, "strong_vs_weak": svw, "rerun_same": rerun,
                                            "personas_and_worst": extra})


if __name__ == "__main__":
    main()
