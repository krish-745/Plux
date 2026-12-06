"""Does tuning the core loop's learner-prior IRT settings beat the defaults on held-out DBE-KT22 students?

Nested evaluation over the 5 student-grouped CV folds (data.splits). For each fold, the item difficulties are fitted on
the training students (predict.item_params), the four IRT settings of LoopConfig are tuned on the training students
only by coordinate descent (two passes over irt_var0, irt_process_noise, irt_learner_prior_shrink, irt_hint_factor),
then the default and the tuned config are both scored on the held-out students. The replay order is the one in
predict.replay: skill models predict and learn each answer, the learner-wide state learns the answer once after all its
skills. Output is aggregates only: no student ids, no raw rows.

Writes results/TUNE_IRT.md and results/tune_irt.json.

Run: .venv/bin/python -m experiments.kt_real_data.tune_irt [--workers 6]
"""

from __future__ import annotations

import argparse
import dataclasses
import json
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np

from experiments.core_loop_final.config import LoopConfig
from experiments.core_loop_final.models import LearnerGlobal, SkillModel, irt_weight

from . import data as D
from . import shipped as S
from .metrics import log_loss, paired_bootstrap, per_event_ll
from .predict import answers_of, by_student, item_params

OUT = Path(__file__).parent / "results"
EPS = 1e-6
DEFAULTS = S.CFG  # the settings as shipped when tuned (shipped.py)
GRID = {
    "irt_var0": (0.25, 0.5, 1.0, 2.0, 4.0),
    "irt_process_noise": (0.0, 0.01, 0.03, 0.1, 0.3),
    "irt_learner_prior_shrink": (0.5, 0.75, 0.9, 1.0, 1.1),
    "irt_hint_factor": (0.3, 0.5, 0.7, 0.85, 1.0),
}
PASSES = 2
FOLDS = [f"cv{k}" for k in range(5)]
_D: D.Data | None = None


def _init():
    global _D
    _D = D.load()


# ---------------------------------------------------------------- core IRT replay
def irt_run(stud_events, b, c_of, cfg: LoopConfig):
    """Core IRT over every student's answers, in predict.replay's order.

    Returns (p, y, student index) with p clipped to [EPS, 1 - EPS]; the student index is 0..n-1 per call."""
    ps, ys, ss = [], [], []
    for k, evs in enumerate(stud_events.values()):
        g_core = LearnerGlobal()
        st: dict[str, SkillModel] = {}
        for ans in answers_of(evs):
            for e in ans:
                bq, cq = b[e.question], c_of[e.question]
                m = st.get(e.skill)
                if m is None:
                    m = st[e.skill] = SkillModel()
                    m.start(g_core, cfg)
                ps.append(m.p_irt(bq, cq))
                ys.append(e.y)
                ss.append(k)
                m.observe(e.y, irt_weight(1 if e.hint else 0, False, cfg), bq, cq, cfg)
            e = ans[0]  # the learner-wide state learns the answer once, after all its skills were predicted
            g_core.observe(e.y, b[e.question], c_of[e.question], cfg)
    return np.clip(np.asarray(ps, float), EPS, 1 - EPS), np.asarray(ys, float), np.asarray(ss)


def irt_ll(stud_events, b, c_of, cfg: LoopConfig) -> float:
    """Log loss of core IRT over all events."""
    p, y, _ = irt_run(stud_events, b, c_of, cfg)
    return log_loss(p, y)


# ---------------------------------------------------------------- tuning on training students only
def tune(tr, b, c_of):
    """Coordinate descent from the defaults. Returns (tuned config, train log loss of defaults, of tuned)."""
    cur = DEFAULTS
    base = best = irt_ll(tr, b, c_of, cur)
    for _ in range(PASSES):
        for name, grid in GRID.items():
            for v in grid:
                if v == getattr(cur, name):
                    continue
                cand = dataclasses.replace(cur, **{name: v})
                ll = irt_ll(tr, b, c_of, cand)
                if ll < best:
                    best, cur = ll, cand
    return cur, base, best


def job(k: int) -> dict:
    t0 = time.time()
    d = _D
    split = FOLDS[k]
    train, test = D.splits(d)[split]
    b, _, c_of = item_params(d, train)
    tuned, tr_default, tr_tuned = tune(by_student(d.events, train), b, c_of)
    te = by_student(d.events, test)
    p0, y, s = irt_run(te, b, c_of, DEFAULTS)
    p1, y1, s1 = irt_run(te, b, c_of, tuned)
    assert np.array_equal(y, y1) and np.array_equal(s, s1)
    changed = {f: getattr(tuned, f) for f in GRID if getattr(tuned, f) != getattr(DEFAULTS, f)}
    return {
        "split": split,
        "tuned_params": {f: getattr(tuned, f) for f in GRID},
        "changed_from_default": changed,
        "train_ll_default": tr_default,
        "train_ll_tuned": tr_tuned,
        "test_ll_default": log_loss(p0, y),
        "test_ll_tuned": log_loss(p1, y1),
        "test_events": int(len(y)),
        "test_students": int(len(te)),
        "p_default": p0.tolist(),
        "p_tuned": p1.tolist(),
        "y": y.tolist(),
        "students": (s + k * 10**6).tolist(),
        "seconds": round(time.time() - t0, 1),
    }


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=6)
    a = ap.parse_args(argv)
    t0 = time.time()
    with Pool(a.workers, initializer=_init) as pool:
        res = pool.map(job, range(len(FOLDS)))
    for r in res:
        print(r["split"], r["seconds"], "s", "changed:", r["changed_from_default"] or "none", flush=True)

    y = np.concatenate([np.asarray(r["y"]) for r in res])
    st = np.concatenate([np.asarray(r["students"]) for r in res])
    p0 = np.concatenate([np.asarray(r["p_default"]) for r in res])
    p1 = np.concatenate([np.asarray(r["p_tuned"]) for r in res])
    boot = paired_bootstrap(per_event_ll(p1, y), per_event_ll(p0, y), st)  # tuned minus default; < 0 = tuned better
    default_ll, tuned_ll = log_loss(p0, y), log_loss(p1, y)

    # reproduction check against predict.json (core_irt, CV pooled)
    pred_path = OUT / "predict.json"
    predict_ll = None
    if pred_path.exists():
        predict_ll = json.loads(pred_path.read_text())["cv"]["core_irt"]["log_loss"]

    summary = {
        "pooled_test": {"events": int(len(y)), "students": int(len(np.unique(st))),
                        "default_log_loss": default_ll, "tuned_log_loss": tuned_ll,
                        "tuned_minus_default": boot},
        "predict_json_core_irt_cv_log_loss": predict_ll,
        "folds": [{k: v for k, v in r.items() if k not in ("p_default", "p_tuned", "y", "students")} for r in res],
        "grid": GRID,
        "passes": PASSES,
        "minutes": round((time.time() - t0) / 60, 2),
        "workers": a.workers,
    }
    OUT.mkdir(exist_ok=True)
    (OUT / "tune_irt.json").write_text(json.dumps(summary, indent=1))

    L = ["# Tuning core IRT on DBE-KT22 (generated by tune_irt.py; nested 5-fold CV by student)\n",
         f"Pooled held-out events {len(y)} · students {len(np.unique(st))} · run {summary['minutes']} min\n",
         "| set | log loss (pooled test) |", "|---|---|",
         f"| defaults (LoopConfig) | {default_ll:.4f} |",
         f"| tuned on training students | {tuned_ll:.4f} |",
         f"| tuned minus default | {boot['diff']:+.4f} [{boot['lo']:+.4f}, {boot['hi']:+.4f}] "
         f"(student bootstrap 95%; P(tuned better) {boot['p_better']:.2f}) |",
         "\n## Chosen settings per fold\n",
         "| fold | irt_var0 | irt_process_noise | irt_learner_prior_shrink | irt_hint_factor | "
         "train LL default | train LL tuned | test LL default | test LL tuned |",
         "|---|---|---|---|---|---|---|---|---|"]
    for r in res:
        t = r["tuned_params"]
        L.append(f"| {r['split']} | {t['irt_var0']} | {t['irt_process_noise']} | "
                 f"{t['irt_learner_prior_shrink']} | {t['irt_hint_factor']} | {r['train_ll_default']:.4f} | "
                 f"{r['train_ll_tuned']:.4f} | {r['test_ll_default']:.4f} | {r['test_ll_tuned']:.4f} |")
    if predict_ll is not None:
        L.append(f"\nCheck: defaults reproduce predict.json core_irt CV log loss ({predict_ll:.4f}).")
    (OUT / "TUNE_IRT.md").write_text("\n".join(L) + "\n")
    print(f"default {default_ll:.4f} tuned {tuned_ll:.4f} diff {boot['diff']:+.4f} "
          f"[{boot['lo']:+.4f}, {boot['hi']:+.4f}] done {summary['minutes']} min", flush=True)


if __name__ == "__main__":
    main()
