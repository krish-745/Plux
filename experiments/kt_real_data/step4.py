"""Step 4: the LKT -> IRT switch, multi-skill double counting, and nightly difficulty calibration on DBE-KT22.

A. Switch (README section 7). Replays the core loop's SkillModel/LearnerGlobal on the test students of each CV fold
   (calibrated difficulty) and records, before every answer, both predictions and the switch inputs (belief
   variance, clean right answers). Reports how often the shipped rule fires, LKT vs IRT where it fires, and a
   sensitivity grid over irt_var_max x irt_min_clean_calibrated.
B. Multi-skill answers. 140 of 212 questions carry 2+ skills and the replay has one event per skill; the core loop
   has one skill per question. Three ways to update the learner-wide state (LKT's global counts, IRT's learner
   prior): "leak" after each skill event (the next skill of the same answer is predicted after seeing it: the first
   replay of steps 1-3 did this), "deferred" once per skill event but after all the answer's skills are predicted,
   and "once" once per answer (what predict.py and mastery_rules.py now do). Run for the shipped LKT, core IRT and LKT
   refitted under the same rule.
C. Calibration. 5 folds of questions: the held-out 20% are "new", start at their authored seed
   (items.to_b) and are recalibrated every night (calendar day) with core items.calibrate_bank from the answers that
   day, using the learner's skill belief before the answer as Answer(theta, var). Other questions keep the
   reference difficulty (joint 1PL on all answers). Learners update with the difficulty live at the time.
   Variants: core (anchor to seeds), no_anchor, and anchor to seeds shifted by the known questions' mean offset.

Run: .venv/bin/python -m experiments.kt_real_data.step4 [--workers 6]
"""

from __future__ import annotations

import argparse
import json
import time
from collections import defaultdict
from multiprocessing import Pool
from pathlib import Path

import numpy as np

from experiments.core_loop_final.items import Answer, anchor, calibrate_bank, guess_floor, item_update, to_b
from experiments.core_loop_final.models import LearnerGlobal, SkillModel, irt_weight
from experiments.knowledge_tracing_study.xes3g5m_coldstart import models as X
from experiments.knowledge_tracing_study.xes3g5m_coldstart.run import calibrate

from . import data as D
from . import shipped as S
from .metrics import log_loss, paired_bootstrap
from .predict import answers_of, by_student, item_params

OUT = Path(__file__).parent / "results"
EPS = 1e-6
CFG, ICFG = S.CFG, S.ICFG  # the core loop as it shipped when scored (shipped.py)
VAR_GRID = (0.30, 0.40, 0.50, 0.60, 0.70, 0.80)
CLEAN_GRID = (1, 2, 3, 4, 5)
SEED = 20261206
VARIANTS = ("core", "no_anchor", "shifted_seed", "anchor_bank")


# ---------------------------------------------------------------- A + B
MODES = ("leak", "deferred", "once")


def design_mode(stud_events, b_of, c_of, mode):
    Xs, Ys, Cs = [], [], []
    for evs in stud_events.values():
        g, st = X.LearnerState(), {}
        for ans in answers_of(evs):
            b, c = b_of[ans[0].question], c_of[ans[0].question]
            for e in ans:
                sk = st.setdefault(e.skill, X.SkillCounts())
                Xs.append(X.lkt_features(sk, g, b))
                Ys.append(e.y)
                Cs.append(c)
                sk.observe(e.y)
                if mode == "leak":
                    g.observe(b, c, e.y)
            for _ in ans if mode == "deferred" else ans[:1] if mode == "once" else ():
                g.observe(b, c, ans[0].y)
    return np.asarray(Xs), np.asarray(Ys, float), np.asarray(Cs)


def replay_core(te, b_cal, c_of, lkt_refit, mode):
    shipped = S.load_lkt_weights()
    rec = defaultdict(list)
    for sid, evs in te.items():
        g_core, g = LearnerGlobal(), X.LearnerState()
        st = {}
        for ans in answers_of(evs):
            for e in ans:
                b, c = b_cal[e.question], c_of[e.question]
                s = st.get(e.skill)
                if s is None:
                    m = SkillModel()
                    m.start(g_core, CFG)
                    s = st[e.skill] = {"m": m, "clean": 0, "n": 0, "counts": X.SkillCounts()}
                m = s["m"]
                rec["lkt"].append(S.p_lkt(m, g_core, b, c, shipped))
                rec["irt"].append(m.p_irt(b, c))
                rec["refit"].append(lkt_refit.predict_g(s["counts"], g, b, c))
                rec["var"].append(m.var)
                rec["clean"].append(s["clean"])
                rec["n"].append(s["n"])
                rec["y"].append(e.y)
                rec["student"].append(sid)
                rec["single"].append(e.n_skills == 1)
                m.observe(e.y, irt_weight(1 if e.hint else 0, False, CFG), b, c, CFG)
                s["counts"].observe(e.y)
                s["n"] += 1
                if e.y and not e.hint:
                    s["clean"] += 1
                if mode == "leak":
                    g_core.observe(e.y, b, c, CFG)
                    g.observe(b, c, e.y)
            e = ans[0]
            for _ in ans if mode == "deferred" else ans[:1] if mode == "once" else ():
                g_core.observe(e.y, b_cal[e.question], c_of[e.question], CFG)
                g.observe(b_cal[e.question], c_of[e.question], e.y)
    return {k: np.asarray(v) for k, v in rec.items()}


def job_switch(split):
    t0 = time.time()
    d = _D
    train, test = D.splits(d)[split]
    b_cal, _, c_of = item_params(d, train)
    tr, te = by_student(d.events, train), by_student(d.events, test)
    out = {"split": split}
    for mode in MODES:
        xs, ys, cs = design_mode(tr, b_cal, c_of, mode)
        refit = X.Logistic("lkt_refit", X.lkt_features, X.fit_logistic(xs, ys, cs))
        r = replay_core(te, b_cal, c_of, refit, mode)
        out[mode] = {k: v.tolist() for k, v in r.items()}
    out["seconds"] = round(time.time() - t0, 1)
    return out


# ---------------------------------------------------------------- C
def reference_b(d):
    first = {}
    for e in d.events:
        first.setdefault((e.student, e.question), e)
    ev = list(first.values())
    qs = sorted({e.question for e in ev})
    qi = {q: i for i, q in enumerate(qs)}
    c_of = {e.question: guess_floor("mcq", e.n_options, ICFG) for e in ev}
    _, b = calibrate(np.array([e.student for e in ev]), np.array([qi[e.question] for e in ev]),
                     np.array([e.y for e in ev], float), np.array([c_of[e.question] for e in ev]), len(qs))
    return {q: float(b[qi[q]]) for q in qs}, c_of


def nightly(bank, seeds, buf, variant):
    """One night's calibration of the new questions; returns the new bank and the still-pending buffer."""
    if variant == "anchor_bank":
        new, pending = nightly(bank, seeds, buf, "no_anchor")
        cal = {q: v[0] for q, v in new.items() if v[2] >= ICFG.min_n}
        for q, b in anchor(cal, seeds).items():
            new[q] = (b, new[q][1], new[q][2])
        return new, pending
    if variant == "no_anchor":
        new, pending = dict(bank), set()
        for q, answers in buf.items():
            b0, v0, n0 = bank.get(q, (seeds[q], ICFG.item_var0, 0))
            if n0 + len(answers) < ICFG.min_n:
                pending.add(q)
                continue
            b, v = item_update(b0, v0, answers, ICFG)
            new[q] = (b, v, n0 + len(answers))
        return new, pending
    if variant in ("core", "shifted_seed"):  # as shipped: anchor only tonight's updates
        return S.calibrate_bank_per_night_anchor(bank, seeds, buf, ICFG)
    return calibrate_bank(bank, seeds, buf, ICFG)  # core_loop_final now: anchor the whole calibrated bank


def job_calib(fold):
    t0 = time.time()
    d = _D
    b_ref, c_of = _REF
    qs = sorted(b_ref)
    rng = np.random.default_rng(SEED)
    perm = rng.permutation(len(qs))
    new_q = {qs[i] for i in perm if i % 5 == fold}
    seed_raw = {e.question: to_b(D.AUTHORED_TO_10[e.authored], ICFG) for e in d.events}
    known = [q for q in qs if q not in new_q]
    offset = float(np.mean([b_ref[q] - seed_raw[q] for q in known]))
    events = sorted(d.events, key=lambda e: (e.at, e.student, e.question))
    out = {"fold": fold, "n_new": len(new_q), "offset": offset}
    for variant in VARIANTS:
        seeds = {q: seed_raw[q] + (offset if variant in ("shifted_seed", "anchor_bank") else 0.0) for q in new_q}
        bank: dict = {}
        buf: dict = defaultdict(list)
        n_seen: dict = defaultdict(int)

        def live(q, bank=bank, seeds=seeds):
            if q not in new_q:
                return b_ref[q]
            return bank[q][0] if q in bank and bank[q][2] >= ICFG.min_n else seeds[q]

        learners: dict = {}
        day = None
        rows = []  # per new-question answer: n_before, y, p_seed, p_live, p_ref, student
        for i, e in enumerate(events):
            if day is not None and e.at.date() != day and buf:
                bank, pending = nightly(bank, seeds, dict(buf), variant)
                buf = defaultdict(list, {q: buf[q] for q in pending})
            day = e.at.date()
            L = learners.setdefault(e.student, {"g": LearnerGlobal(), "sk": {}})
            m = L["sk"].get(e.skill)
            if m is None:
                m = L["sk"][e.skill] = SkillModel()
                m.start(L["g"], CFG)
            b, c = live(e.question, bank, seeds), c_of[e.question]
            key = (e.student, e.question, e.at)
            first = i == 0 or (events[i - 1].student, events[i - 1].question, events[i - 1].at) != key
            last = i == len(events) - 1 or (events[i + 1].student, events[i + 1].question, events[i + 1].at) != key
            if e.question in new_q and first:
                rows.append((n_seen[e.question], e.y, m.p_irt(seeds[e.question], c), m.p_irt(b, c),
                             m.p_irt(b_ref[e.question], c), e.student))
                buf[e.question].append(Answer(m.theta, min(ICFG.var_max, m.var + ICFG.process_noise), float(e.y),
                                              irt_weight(1 if e.hint else 0, False, CFG), ICFG.a_default, c))
                n_seen[e.question] += 1
            m.observe(e.y, irt_weight(1 if e.hint else 0, False, CFG), b, c, CFG)
            if last:  # the learner prior learns the answer once, after every tagged skill has used it
                L["g"].observe(e.y, b, c, CFG)
        final = {q: bank[q][0] for q in new_q if q in bank}
        out[variant] = {"rows": rows, "final": final}
    out["b_ref"] = {q: b_ref[q] for q in new_q}
    out["seed_raw"] = {q: seed_raw[q] for q in new_q}
    out["seconds"] = round(time.time() - t0, 1)
    return out


# ---------------------------------------------------------------- driver
_D = None
_REF = None


def _init():
    global _D, _REF
    _D = D.load()
    _REF = reference_b(_D)


def run(task):
    kind, arg = task
    return job_switch(arg) if kind == "switch" else job_calib(arg)


def ll(p, y):
    return log_loss(np.clip(np.asarray(p, float), EPS, 1 - EPS), np.asarray(y, float))


def summarise_switch(res):
    cat = {mode: {k: np.concatenate([np.asarray(r[mode][k]) for r in res]) for k in res[0][mode]}
           for mode in MODES}
    r = cat["once"]
    y = r["y"].astype(float)
    out = {"answers": int(len(y))}
    ready = (r["var"] <= S.SWITCH_VAR_MAX) & (r["clean"] >= S.SWITCH_MIN_CLEAN)
    out["shipped_rule"] = {"share_switched": float(ready.mean()),
                           "switched_answers": int(ready.sum())}
    if ready.any():
        sub = lambda k: r[k][ready]  # noqa: E731
        pa, pb = np.clip(sub("lkt"), EPS, 1 - EPS), np.clip(sub("irt"), EPS, 1 - EPS)
        ya = y[ready]
        la = -(ya * np.log(pa) + (1 - ya) * np.log(1 - pa))
        lb = -(ya * np.log(pb) + (1 - ya) * np.log(1 - pb))
        bs = paired_bootstrap(lb, la, r["student"][ready])
        out["shipped_rule"].update({"ll_lkt": ll(pa, ya), "ll_irt": ll(pb, ya), "irt_minus_lkt": bs,
                                    "base_rate": float(ya.mean())})
    # variance after n answers in a skill (why the rule fires late or never)
    out["var_by_n"] = {int(n): float(np.median(r["var"][r["n"] == n])) for n in range(0, 12) if (r["n"] == n).any()}
    out["share_by_n"] = {int(n): float((r["n"] == n).mean()) for n in range(0, 12)}
    grid = []
    for vm in VAR_GRID:
        for mc in CLEAN_GRID:
            rd = (r["var"] <= vm) & (r["clean"] >= mc)
            p = np.where(rd, r["irt"], r["lkt"])
            grid.append({"var_max": vm, "min_clean": mc, "share": float(rd.mean()), "ll": ll(p, y),
                         "ll_subset_lkt": ll(r["lkt"][rd], y[rd]) if rd.any() else None,
                         "ll_subset_irt": ll(r["irt"][rd], y[rd]) if rd.any() else None})
    out["grid"] = grid
    out["always"] = {"lkt": ll(r["lkt"], y), "irt": ll(r["irt"], y), "refit": ll(r["refit"], y)}
    # B: double counting
    dc = {}
    for mode, rr in cat.items():
        yy = rr["y"].astype(float)
        s = rr["single"].astype(bool)
        dc[mode] = {k: {"all": ll(rr[k], yy), "single_skill": ll(rr[k][s], yy[s]), "multi_skill": ll(rr[k][~s], yy[~s])}
                    for k in ("lkt", "irt", "refit")}
    out["double_count"] = dc
    return out


def summarise_calib(res):
    out = {}
    buckets = ((0, 10), (10, 30), (30, 100), (100, 300), (300, 10**9))
    for variant in VARIANTS:
        rows = [row for r in res for row in r[variant]["rows"]]
        n = np.array([x[0] for x in rows])
        y = np.array([x[1] for x in rows], float)
        P = {k: np.array([x[i] for x in rows]) for i, k in ((2, "seed"), (3, "live"), (4, "reference"))}
        by = []
        for lo, hi in buckets:
            m = (n >= lo) & (n < hi)
            if m.any():
                by.append({"answers_before": f"{lo}-{hi - 1}" if hi < 10**9 else f"{lo}+", "n": int(m.sum()),
                           **{k: ll(P[k][m], y[m]) for k in P}})
        err_final, err_seed = [], []
        for r in res:
            for q, bq in r["b_ref"].items():
                if q in r[variant]["final"]:
                    err_final.append(r[variant]["final"][q] - bq)
                err_seed.append(r["seed_raw"][q] - bq)
        err_final, err_seed = np.array(err_final), np.array(err_seed)
        corr_f = [(r[variant]["final"][q], bq) for r in res for q, bq in r["b_ref"].items() if q in r[variant]["final"]]
        out[variant] = {
            "answers": int(len(y)), "overall": {k: ll(P[k], y) for k in P}, "by_answers_before": by,
            "final_rmse": float(np.sqrt(np.mean(err_final ** 2))), "final_bias": float(np.mean(err_final)),
            "final_corr": float(np.corrcoef(*zip(*corr_f, strict=True))[0, 1]) if corr_f else None,
            "seed_rmse": float(np.sqrt(np.mean(err_seed ** 2))), "seed_bias": float(np.mean(err_seed)),
            "seed_corr": float(np.corrcoef([r["seed_raw"][q] for r in res for q in r["b_ref"]],
                                           [bq for r in res for bq in r["b_ref"].values()])[0, 1]),
            "questions_calibrated": int(len(err_final)), "questions_new": int(sum(r["n_new"] for r in res)),
        }
    out["offset_known_minus_seed"] = [r["offset"] for r in res]
    return out


def write_md(s, path):
    sw, ca = s["switch"], s["calib"]
    L = ["# Step 4 on DBE-KT22 (generated by step4.py; read README.md for what it means)", "",
         f"Test answers (skill events) pooled over the 5 CV folds: {sw['answers']}.", "",
         "## A. The LKT -> IRT switch", "",
         f"Shipped rule (belief variance <= {S.SWITCH_VAR_MAX}, {S.SWITCH_MIN_CLEAN}+ clean right answers "
         f"in the skill): fires on {sw['shipped_rule']['share_switched']:.1%} of answers "
         f"({sw['shipped_rule']['switched_answers']}).", ""]
    sr = sw["shipped_rule"]
    if "ll_lkt" in sr:
        b = sr["irt_minus_lkt"]
        L += [f"Where it fires (base rate {sr['base_rate']:.3f}): LKT log loss {sr['ll_lkt']:.4f}, "
              f"IRT {sr['ll_irt']:.4f}; "
              f"IRT minus LKT {b['diff']:+.4f} [{b['lo']:+.4f}, {b['hi']:+.4f}].", ""]
    L += [f"Always LKT {sw['always']['lkt']:.4f}, always IRT {sw['always']['irt']:.4f}, "
          f"LKT refitted on DBE {sw['always']['refit']:.4f} (all answers).", "",
          "Median belief variance before the n-th answer in a skill, and the share of answers at that position:", "",
          "| n | " + " | ".join(str(k) for k in sw["var_by_n"]) + " |",
          "|---|" + "---|" * len(sw["var_by_n"]),
          "| variance | " + " | ".join(f"{v:.2f}" for v in sw["var_by_n"].values()) + " |",
          "| share | " + " | ".join(f"{sw['share_by_n'][k]:.1%}" for k in sw["var_by_n"]) + " |", "",
          "Sensitivity: log loss of the switch over all answers (always LKT = "
          f"{sw['always']['lkt']:.4f}); share switched; LKT vs IRT on the switched answers.", "",
          "| var_max | min clean | share switched | switch log loss | LKT on switched | IRT on switched |",
          "|---|---|---|---|---|---|"]
    for g in sw["grid"]:
        f = lambda v: f"{v:.4f}" if v is not None else "-"  # noqa: E731
        L.append(f"| {g['var_max']} | {g['min_clean']} | {g['share']:.1%} | {g['ll']:.4f} | {f(g['ll_subset_lkt'])} | "
                 f"{f(g['ll_subset_irt'])} |")
    L += ["", "## B. Multi-skill answers: leak and double counting", "",
          "leak: learner-wide state updated after each skill event, so an answer's second skill is predicted after the "
          "answer is seen. deferred: updated once per skill event, after all the answer's skills are predicted. once: "
          "once per answer (steps 1-3 now). LKT refit is refitted under each rule. Sections A and C use once.", "",
          "| model | mode | all | single-skill questions | multi-skill questions |", "|---|---|---|---|---|"]
    for mode, v in sw["double_count"].items():
        for k, x in v.items():
            L.append(f"| {k} | {mode} | {x['all']:.4f} | {x['single_skill']:.4f} | {x['multi_skill']:.4f} |")
    L += ["", "## C. Nightly difficulty calibration of new questions", "",
          "5 folds of questions; each fold's 20% start at the authored seed and are recalibrated nightly with "
          "items.calibrate_bank. Log loss of the learner's IRT prediction on answers to new questions, using the seed, "
          "the difficulty live at the time, or the reference (1PL on all answers; an upper bound).", "",
          f"Mean offset reference minus seed on known questions (per fold): "
          f"{', '.join(f'{x:+.2f}' for x in ca['offset_known_minus_seed'])}.", ""]
    for variant, v in ((k, ca[k]) for k in VARIANTS):
        L += [f"### {variant}", "",
              f"Answers {v['answers']}. Overall: seed {v['overall']['seed']:.4f}, live {v['overall']['live']:.4f}, "
              f"reference {v['overall']['reference']:.4f}. Final difficulty vs reference over "
              f"{v['questions_calibrated']}"
              f"/{v['questions_new']} questions: RMSE {v['final_rmse']:.2f}, bias {v['final_bias']:+.2f}, corr "
              f"{v['final_corr']:.2f} (seed: RMSE {v['seed_rmse']:.2f}, bias {v['seed_bias']:+.2f}, corr "
              f"{v['seed_corr']:.2f}).", "",
              "| answers to the question before | n | seed | live | reference |", "|---|---|---|---|---|"]
        for b in v["by_answers_before"]:
            L.append(f"| {b['answers_before']} | {b['n']} | {b['seed']:.4f} | {b['live']:.4f} | {b['reference']:.4f} |")
        L.append("")
    path.write_text("\n".join(L) + "\n")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=6)
    a = ap.parse_args(argv)
    t0 = time.time()
    d = D.load()
    tasks = [("switch", f"cv{i}") for i in range(5)] + [("calib", k) for k in range(5)]
    with Pool(a.workers, initializer=_init) as pool:
        res = list(pool.imap_unordered(run, tasks))
    sw = [r for r in res if "split" in r]
    ca = [r for r in res if "fold" in r]
    s = {"switch": summarise_switch(sw), "calib": summarise_calib(ca),
         "meta": {"events": len(d.events), "sha256": d.sha256, "minutes": round((time.time() - t0) / 60, 1),
                  "config": {"irt_var_max": S.SWITCH_VAR_MAX, "irt_min_clean": S.SWITCH_MIN_CLEAN,
                             "calib_min_n": ICFG.min_n, "item_var0": ICFG.item_var0}}}
    OUT.mkdir(exist_ok=True)
    (OUT / "step4.json").write_text(json.dumps(s, indent=1))
    write_md(s, OUT / "STEP4.md")
    print("done", s["meta"]["minutes"], "min")


if __name__ == "__main__":
    main()
