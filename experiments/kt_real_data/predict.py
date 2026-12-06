"""Steps 1 and 2: which model predicts a student's next first-try answer best on DBE-KT22? (README sections 4-5)

Every model predicts each answer before it sees it, per (student, skill), in time order. Models are reused, not
rewritten:
- experiments/core_loop_final/models.py: the shipped LKT (pooled XES3G5M weights) and learner-prior IRT, run with the
  core loop's own LoopConfig and update order (core.py apply_answer).
- experiments/knowledge_tracing_study/xes3g5m_coldstart/models.py: item-only, Fast-K, Laplace/Grid 1PL (with and
  without a learner prior), BKT, PFA and LKT as pooled logistic models (refitted here on DBE-KT22).
Only BKT's fit is new (vectorised; the old grid search is too slow at this size) and the 1PL item calibration is the
XES study's `calibrate`.

Item difficulty: "cal" = 1PL difficulty fitted on the training students only; "seed" = the authored 1-3 difficulty
mapped onto the core loop's 1-10 scale and items.to_b (what Funda has before calibration). Guess floor:
items.guess_floor("mcq", options).

Run: .venv/bin/python -m experiments.kt_real_data.predict [--workers 6]
"""

from __future__ import annotations

import argparse
import json
import time
from collections import defaultdict
from multiprocessing import Pool
from pathlib import Path

import numpy as np

from experiments.core_loop_final.items import guess_floor, to_b
from experiments.core_loop_final.models import LearnerGlobal, SkillModel, irt_weight
from experiments.knowledge_tracing_study.xes3g5m_coldstart import models as X
from experiments.knowledge_tracing_study.xes3g5m_coldstart.run import calibrate

from . import data as D
from . import shipped as S
from .metrics import summarise_split, write_tables

OUT = Path(__file__).parent / "results"
EPS = 1e-6
CFG, ICFG = S.CFG, S.ICFG  # the core loop as it shipped when scored (shipped.py)
SHRINKS = (0.0, 0.25, 0.5, 0.75, 1.0)

# name -> description (the table's order)
MODELS = {
    "flat": "pass rate of the training students",
    "item_only": "question difficulty only (calibrated)",
    "fastk": "Fast-K Elo per skill (the core loop's old opener)",
    "fastk_learner_prior": "Fast-K starting from the learner's ability",
    "laplace_1pl": "1PL IRT, Laplace, new skill starts at 0",
    "laplace_1pl_learner_prior": "1PL IRT, Laplace, starts from learner ability (shrink fitted)",
    "grid_1pl": "1PL IRT, exact grid posterior",
    "grid_1pl_learner_prior": "1PL IRT, grid, learner prior (shrink fitted)",
    "bkt": "BKT, pooled parameters fitted on DBE",
    "pfa": "PFA (wins/fails per skill), pooled logistic fitted on DBE",
    "lkt_refit": "LKT features as the core loop, weights refitted on DBE",
    "core_lkt_shipped": "CORE LOOP: LKT with the shipped XES3G5M weights",
    "core_irt": "CORE LOOP: learner-prior IRT (core config)",
    "core_switch": "CORE LOOP: LKT until the switch rule holds, then IRT (step 4)",
    "lkt_refit_seed": "LKT refitted, authored difficulty only",
    "core_lkt_shipped_seed": "CORE LOOP LKT shipped, authored difficulty only (day one)",
    "core_irt_seed": "CORE LOOP IRT, authored difficulty only (day one)",
}
BASE = "core_lkt_shipped"


# ---------------------------------------------------------------- item parameters
def item_params(d: D.Data, train: set[str]):
    qs = sorted({e.question for e in d.events})
    qi = {q: i for i, q in enumerate(qs)}
    first = {}
    for e in d.events:
        if e.student in train and (e.student, e.question) not in first:
            first[(e.student, e.question)] = e
    ev = list(first.values())
    c_of = {e.question: guess_floor("mcq", e.n_options, ICFG) for e in d.events}
    u = np.array([e.student for e in ev])
    q = np.array([qi[e.question] for e in ev])
    y = np.array([e.y for e in ev], float)
    c = np.array([c_of[e.question] for e in ev])
    _, b = calibrate(u, q, y, c, len(qs))
    cal = {qq: float(b[qi[qq]]) for qq in qs}
    seed = {e.question: to_b(D.AUTHORED_TO_10[e.authored], ICFG) for e in d.events}
    return cal, seed, c_of


# ---------------------------------------------------------------- BKT fit (vectorised grid search)
def fit_bkt(streams: list[list[int]]) -> X.BKT:
    L = max(len(s) for s in streams)
    Y = np.zeros((len(streams), L))
    M = np.zeros((len(streams), L), bool)
    for i, s in enumerate(streams):
        Y[i, : len(s)], M[i, : len(s)] = s, True
    best = None
    for prior in (0.3, 0.5, 0.7, 0.85):
        for learn in (0.02, 0.05, 0.1, 0.2):
            for slip in (0.05, 0.1, 0.15, 0.2):
                for guess in (0.1, 0.25, 0.4, 0.6):
                    k = np.full(len(streams), prior)
                    ll = 0.0
                    for j in range(L):
                        p = np.clip(k * (1 - slip) + (1 - k) * guess, 1e-9, 1 - 1e-9)
                        y, m = Y[:, j], M[:, j]
                        ll += float(np.sum(np.where(m, y * np.log(p) + (1 - y) * np.log(1 - p), 0.0)))
                        num = np.where(y == 1, k * (1 - slip), k * slip)
                        den = np.where(y == 1, k * (1 - slip) + (1 - k) * guess, k * slip + (1 - k) * (1 - guess))
                        k = np.where(m, num / den + (1 - num / den) * learn, k)
                    if best is None or ll > best[0]:
                        best = (ll, prior, learn, slip, guess)
    return X.BKT(*best[1:])


# ---------------------------------------------------------------- replay
def by_student(events: list[D.Event], students: set[str]) -> dict[str, list[D.Event]]:
    out: dict[str, list[D.Event]] = defaultdict(list)
    for e in events:
        if e.student in students:
            out[e.student].append(e)
    return out


def answers_of(evs: list[D.Event]) -> list[list[D.Event]]:
    """Group a student's per-skill events into answers (same question, same time), keeping order.

    A DBE question can carry several skills; the core loop has one skill per question. Every skill of an answer is
    predicted before the learner-wide state (LKT global counts, learner prior) learns the answer, and that state
    learns it once. Updating it per skill event leaks the answer into the prediction for its next skill."""
    out: list[list[D.Event]] = []
    for e in evs:
        if out and e.question == out[-1][0].question and e.at == out[-1][0].at:
            out[-1].append(e)
        else:
            out.append([e])
    return out


def design(stud_events, b_of, c_of, featurize):
    """Pooled-logistic training rows: features before each answer (XES study's logistic_design, inlined)."""
    Xs, Ys, Cs = [], [], []
    for evs in stud_events.values():
        g, st = X.LearnerState(), {}
        for ans in answers_of(evs):
            b, c = b_of[ans[0].question], c_of[ans[0].question]
            for e in ans:
                sk = st.setdefault(e.skill, X.SkillCounts())
                Xs.append(featurize(sk, g, b))
                Ys.append(e.y)
                Cs.append(c)
                sk.observe(e.y)
            g.observe(b, c, ans[0].y)
    return np.asarray(Xs), np.asarray(Ys, float), np.asarray(Cs)


def switch_ready(m: SkillModel, clean_cal: int) -> bool:
    """core loop LKT -> IRT switch (README step 4): gate assumed open; enough belief and clean calibrated answers.
    Every DBE question is calibrated and the bank has unseen questions left, so the fresh-items condition holds."""
    return m.started and m.var <= S.SWITCH_VAR_MAX and clean_cal >= S.SWITCH_MIN_CLEAN


def replay(stud_events, models: dict, b_cal, b_seed, c_of, lkt_w, lkt_seed_w, pfa, lkt_refit, lkt_refit_seed,
           flat_rate, collect=True):
    """Run every model over every student's answers; returns {model: array of p} plus y and student arrays."""
    preds = defaultdict(list)
    ys, studs, single = [], [], []
    shipped = S.load_lkt_weights()
    for sid, evs in stud_events.items():
        g = X.LearnerState()
        g_core, g_core_seed = LearnerGlobal(), LearnerGlobal()
        st: dict[str, dict] = {}
        for ans in answers_of(evs):
            for e in ans:
              b, bs, c = b_cal[e.question], b_seed[e.question], c_of[e.question]
              s = st.get(e.skill)
              if s is None:
                  s = st[e.skill] = {n: m.new_skill(g) for n, m in models.items() if n != "item_only"}
                  s["_counts"] = X.SkillCounts()
                  s["_core"], s["_core_seed"] = SkillModel(), SkillModel()
                  s["_core"].start(g_core, CFG)
                  s["_core_seed"].start(g_core_seed, CFG)
                  s["_clean"] = 0
              for n, m in models.items():
                  if n == "item_only":
                      preds[n].append(m.predict(None, b, c))
                  else:
                      preds[n].append(m.predict(s[n], b, c))
              preds["flat"].append(flat_rate)
              preds["pfa"].append(pfa.predict_g(s["_counts"], g, b, c))
              preds["lkt_refit"].append(lkt_refit.predict_g(s["_counts"], g, b, c))
              preds["lkt_refit_seed"].append(lkt_refit_seed.predict_g(s["_counts"], g, bs, c))
              core, core_s = s["_core"], s["_core_seed"]
              p_l, p_i = S.p_lkt(core, g_core, b, c, shipped), core.p_irt(b, c)
              preds["core_lkt_shipped"].append(p_l)
              preds["core_irt"].append(p_i)
              preds["core_switch"].append(p_i if switch_ready(core, s["_clean"]) else p_l)
              preds["core_lkt_shipped_seed"].append(S.p_lkt(core_s, g_core_seed, bs, c, shipped))
              preds["core_irt_seed"].append(core_s.p_irt(bs, c))
              ys.append(e.y)
              studs.append(sid)
              single.append(e.n_skills == 1)
              # updates, in the core loop's order: skill model now, learner once the answer's skills are all predicted
              for n, m in models.items():
                  if n != "item_only":
                      m.observe(s[n], b, c, e.y)
              w = irt_weight(1 if e.hint else 0, False, CFG)
              core.observe(e.y, w, b, c, CFG)
              core_s.observe(e.y, w, bs, c, CFG)
              if e.y and not e.hint:
                  s["_clean"] += 1
              s["_counts"].observe(e.y)
            e = ans[0]
            b, bs, c = b_cal[e.question], b_seed[e.question], c_of[e.question]
            g_core.observe(e.y, b, c, CFG)
            g_core_seed.observe(e.y, bs, c, CFG)
            g.observe(b, c, e.y)
    return ({k: np.clip(np.asarray(v, float), EPS, 1 - EPS) for k, v in preds.items()}, np.asarray(ys, float),
            np.asarray(studs), np.asarray(single))


def log_loss(p, y):
    return float(-np.mean(y * np.log(p) + (1 - y) * np.log(1 - p)))


def fit_shrink(train_events, b_cal, c_of, cls):
    best = None
    for sh in SHRINKS:
        m = cls(learner_prior=True, shrink=sh)
        ps, ys = [], []
        for evs in train_events.values():
            g, st = X.LearnerState(), {}
            for ans in answers_of(evs):
                b, c = b_cal[ans[0].question], c_of[ans[0].question]
                for e in ans:
                    s = st.get(e.skill)
                    if s is None:
                        s = st[e.skill] = m.new_skill(g)
                    ps.append(m.predict(s, b, c))
                    ys.append(e.y)
                    m.observe(s, b, c, e.y)
                g.observe(b, c, ans[0].y)
        ll = log_loss(np.clip(np.asarray(ps), EPS, 1 - EPS), np.asarray(ys, float))
        if best is None or ll < best[0]:
            best = (ll, sh)
    return best[1]


_D: D.Data | None = None


def _init():
    global _D
    _D = D.load()


def job(split: str) -> dict:
    t0 = time.time()
    d = _D
    train, test = D.splits(d)[split]
    b_cal, b_seed, c_of = item_params(d, train)
    tr = by_student(d.events, train)
    te = by_student(d.events, test)
    fit_info = {}
    xs, ys_, cs = design(tr, b_cal, c_of, X.pfa_features)
    pfa = X.Logistic("pfa", X.pfa_features, X.fit_logistic(xs, ys_, cs))
    xs, ys_, cs = design(tr, b_cal, c_of, X.lkt_features)
    lkt_refit = X.Logistic("lkt_refit", X.lkt_features, X.fit_logistic(xs, ys_, cs))
    xs, ys_, cs = design(tr, b_seed, c_of, X.lkt_features)
    lkt_refit_seed = X.Logistic("lkt_refit_seed", X.lkt_features, X.fit_logistic(xs, ys_, cs))
    fit_info["pfa_coef"] = [round(float(v), 4) for v in pfa.coef]
    fit_info["lkt_refit_coef"] = [round(float(v), 4) for v in lkt_refit.coef]
    fit_info["lkt_shipped_coef"] = list(S.load_lkt_weights())
    streams = [[e.y for e in v] for v in D.streams(d.events, train).values()]
    bkt = fit_bkt(streams)
    fit_info["bkt"] = {"prior": bkt.prior, "learn": bkt.learn, "slip": bkt.slip, "guess": bkt.guess}
    sh_l = fit_shrink(tr, b_cal, c_of, X.Laplace1PL)
    sh_g = fit_shrink(tr, b_cal, c_of, X.Grid1PL)
    fit_info["shrink"] = {"laplace": sh_l, "grid": sh_g}
    flat = float(np.mean([e.y for evs in tr.values() for e in evs]))
    models = {
        "item_only": X.ItemOnly(),
        "fastk": X.FastK(),
        "fastk_learner_prior": X.FastK(learner_prior=True),
        "laplace_1pl": X.Laplace1PL(),
        "laplace_1pl_learner_prior": X.Laplace1PL(learner_prior=True, shrink=sh_l),
        "grid_1pl": X.Grid1PL(),
        "grid_1pl_learner_prior": X.Grid1PL(learner_prior=True, shrink=sh_g),
        "bkt": bkt,
    }
    preds, y, studs, single = replay(te, models, b_cal, b_seed, c_of, None, None, pfa, lkt_refit, lkt_refit_seed, flat)
    return {"split": split, "preds": {k: v.tolist() for k, v in preds.items()}, "y": y.tolist(),
            "students": studs.tolist(), "single": single.tolist(), "fit": fit_info,
            "seconds": round(time.time() - t0, 1)}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=6)
    a = ap.parse_args(argv)
    t0 = time.time()
    d = D.load()
    names = list(D.splits(d))
    with Pool(a.workers, initializer=_init) as pool:
        res = {r["split"]: r for r in pool.imap_unordered(job, names)}
        for r in res.values():
            print(r["split"], r["seconds"], "s", flush=True)
    summary = summarise_split(res, list(MODELS), BASE)
    summary["meta"] = {"events": len(d.events), "students": len(d.first_year), "sha256": d.sha256,
                       "dropped_hidden": d.dropped_hidden, "dropped_repeats": d.dropped_repeats,
                       "minutes": round((time.time() - t0) / 60, 1)}
    summary["fit"] = {k: r["fit"] for k, r in res.items()}
    summary["descriptions"] = MODELS
    OUT.mkdir(exist_ok=True)
    (OUT / "predict.json").write_text(json.dumps(summary, indent=1))
    write_tables(summary, OUT / "PREDICT.md", MODELS, BASE)
    print("done", summary["meta"]["minutes"], "min")


if __name__ == "__main__":
    main()
