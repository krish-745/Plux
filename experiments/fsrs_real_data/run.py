"""Run the whole study: 5-fold grouped-by-student CV plus the year split (README.md section 5).

    .venv/bin/python -m experiments.fsrs_real_data.run [--zip PATH] [--workers N] [--quick]

Writes results/results.json (every number) and results/RESULTS.md (tables). The raw data is read from the zip
and never written anywhere.
"""

from __future__ import annotations

import argparse
import json
import platform
import random
import subprocess
import sys
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np

from . import data as D
from .fit import BOUNDS6, BOUNDS7, FIT6_ALL, FIT6_ALL_SAMEDAY, FIT6_PRODUCT, FIT7_ALL, fit, log_loss, scored
from .models import BOUNDS7_REF, W6_DEFAULT, W7_DEFAULT, fsrs6_recall, fsrs7_recall, fsrs7_ref_recall, ladder_recall

BOUNDS7_OFFICIAL = dict(enumerate(BOUNDS7_REF))

OUT = Path(__file__).parent / "results"
SEED = 20261206
N_FOLDS = 5
N_BOOT = 2000

# name: (family, same_day mode, base weights, weights to fit or None, bounds, role)
VARIANTS = {
    "ladder": ("ladder", False, None, None, None, "core"),
    "fsrs6_default": ("fsrs6", False, W6_DEFAULT, None, None, "core"),
    "fsrs6_fit_product": ("fsrs6", False, W6_DEFAULT, FIT6_PRODUCT, BOUNDS6, "core"),
    "fsrs7_default": ("fsrs7", False, W7_DEFAULT, None, None, "core"),
    "fsrs7_fit": ("fsrs7", False, W7_DEFAULT, FIT7_ALL, BOUNDS7, "core"),
    "fsrs6_fit_all": ("fsrs6", False, W6_DEFAULT, FIT6_ALL, BOUNDS6, "extra"),
    "fsrs6_default_sameday": ("fsrs6", True, W6_DEFAULT, None, None, "extra"),
    "fsrs6_fit_all_sameday": ("fsrs6", True, W6_DEFAULT, FIT6_ALL_SAMEDAY, BOUNDS6, "extra"),
    "fsrs7_default_sameday": ("fsrs7", True, W7_DEFAULT, None, None, "extra"),
    "fsrs7_fit_sameday": ("fsrs7", True, W7_DEFAULT, FIT7_ALL, BOUNDS7, "extra"),
    # FSRS-7 reference port (kutyel/haskell-fsrs = fsrs-rs), README.md section 13
    "fsrs7ref_default": ("fsrs7ref", False, W7_DEFAULT, None, None, "core"),
    "fsrs7ref_fit": ("fsrs7ref", False, W7_DEFAULT, FIT7_ALL, BOUNDS7_OFFICIAL, "core"),
    "fsrs7ref_fit_studybounds": ("fsrs7ref", False, W7_DEFAULT, FIT7_ALL, BOUNDS7, "extra"),
    "fsrs7ref_default_sameday": ("fsrs7ref", True, W7_DEFAULT, None, None, "extra"),
    "fsrs7ref_fit_sameday": ("fsrs7ref", True, W7_DEFAULT, FIT7_ALL, BOUNDS7_OFFICIAL, "extra"),
    "constant": ("constant", False, None, None, None, "reference"),
}
BASELINE = "fsrs6_default"

_DS: D.Dataset | None = None


def _recall_fn(family, same_day):
    if family == "fsrs6":
        return lambda w, b: fsrs6_recall(w, b, same_day=same_day)
    if family == "fsrs7ref":
        return fsrs7_ref_recall
    return lambda w, b: fsrs7_recall(w, b)


def splits(ds: D.Dataset) -> dict[str, tuple[set, set]]:
    studs = sorted(ds.first_year)
    rng = random.Random(SEED)
    rng.shuffle(studs)
    out = {}
    for k in range(N_FOLDS):
        test = set(studs[k::N_FOLDS])
        out[f"cv{k}"] = (set(studs) - test, test)
    out["year"] = (
        {s for s, y in ds.first_year.items() if y <= 2020},
        {s for s, y in ds.first_year.items() if y >= 2021},
    )
    out["all"] = (set(studs), set())  # final weights we would ship; nothing to test
    return out


def _init(zip_path):
    global _DS
    _DS = D.load(zip_path)


def job(args):
    split, train, test, name, quick = args
    family, same_day, base, idx, bounds, _ = VARIANTS[name]
    t0 = time.time()
    med, fb = D.median_seconds(_DS.answers, train)
    btr = D.build(_DS, train, med, fb, same_day)
    res = {
        "split": split,
        "variant": name,
        "n_train_targets": int(btr.target.sum()),
        "n_train_cards": int(len(btr.students)),
    }
    if family == "constant":
        rate = float(btr.y[btr.target].mean())
        res["weights"] = [rate]
    elif family == "ladder":
        res["weights"] = None
    else:
        fn = _recall_fn(family, same_day)
        if idx is None:
            res["weights"] = list(base)
        else:
            f = fit(fn, btr, base, idx, bounds, steps=(0.5,) if quick else (0.5, 0.25, 0.1))
            res.update(weights=f["weights"], fit_objective=f["objective"], fit_evals=f["evals"], at_bound=f["at_bound"])
        p, y, _ = scored(fn(res["weights"], btr), btr)
        res["train_log_loss"] = log_loss(p, y)
    if test:
        bte = D.build(_DS, test, med, fb, same_day)
        if family == "constant":
            m = bte.target
            p, y = np.clip(np.full(int(m.sum()), res["weights"][0]), 1e-4, 1 - 1e-4), bte.y[m]
            rows = np.nonzero(m)[0]
        elif family == "ladder":
            p, y, rows = scored(ladder_recall(bte), bte)
        else:
            p, y, rows = scored(_recall_fn(family, same_day)(res["weights"], bte), bte)
        res["test"] = {"students": bte.students[rows].tolist(), "p": p.tolist(), "y": y.tolist()}
    res["seconds"] = round(time.time() - t0, 1)
    return res


# ------------------------------------------------------------------------------------------------- metrics


def auc(p, y):
    p, y = np.asarray(p), np.asarray(y)
    order = np.argsort(p, kind="mergesort")
    ps = p[order]
    ranks = np.empty(len(p))
    i = 0
    while i < len(p):
        j = i
        while j + 1 < len(p) and ps[j + 1] == ps[i]:
            j += 1
        ranks[order[i : j + 1]] = (i + j) / 2 + 1
        i = j + 1
    npos, nneg = y.sum(), len(y) - y.sum()
    return float((ranks[y == 1].sum() - npos * (npos + 1) / 2) / (npos * nneg))


def calibration(p, y, bins=10):
    p, y = np.asarray(p), np.asarray(y)
    edges = np.linspace(0, 1, bins + 1)
    idx = np.clip(np.digitize(p, edges) - 1, 0, bins - 1)
    ece, table = 0.0, []
    for k in range(bins):
        m = idx == k
        if m.any():
            ece += m.mean() * abs(p[m].mean() - y[m].mean())
            table.append(
                [round(float(edges[k]), 1), int(m.sum()), round(float(p[m].mean()), 4), round(float(y[m].mean()), 4)]
            )
    return float(ece), table


def metrics(t):
    p, y = np.asarray(t["p"]), np.asarray(t["y"])
    ece, table = calibration(p, y)
    return {
        "n": int(len(y)),
        "log_loss": log_loss(p, y),
        "auc": auc(p, y),
        "ece": ece,
        "mean_p": float(p.mean()),
        "mean_y": float(y.mean()),
        "calibration_bins": table,
    }


def paired_bootstrap(a, b, n_boot=N_BOOT, seed=SEED):
    """Mean log-loss difference (a minus b) with a 95% interval, resampling students (answers of one student are
    not independent). a and b must be the same targets in the same order."""
    pa, pb, y = np.asarray(a["p"]), np.asarray(b["p"]), np.asarray(a["y"])
    assert a["students"] == b["students"] and np.array_equal(y, np.asarray(b["y"]))
    la = -(y * np.log(pa) + (1 - y) * np.log(1 - pa))
    lb = -(y * np.log(pb) + (1 - y) * np.log(1 - pb))
    studs = np.asarray(a["students"])
    uniq, inv = np.unique(studs, return_inverse=True)
    dsum = np.bincount(inv, weights=la - lb, minlength=len(uniq))
    cnt = np.bincount(inv, minlength=len(uniq)).astype(float)
    rng = np.random.default_rng(seed)
    draws = rng.integers(0, len(uniq), size=(n_boot, len(uniq)))
    boots = dsum[draws].sum(1) / cnt[draws].sum(1)
    return {
        "diff": float(dsum.sum() / cnt.sum()),
        "lo": float(np.percentile(boots, 2.5)),
        "hi": float(np.percentile(boots, 97.5)),
        "share_below_0": float((boots < 0).mean()),
    }


def _pool(results, variant, names):
    t = {"students": [], "p": [], "y": []}
    for s in names:
        r = results[(s, variant)]["test"]
        for k in t:
            t[k] += r[k]
    return t


def summarise(results, ds, meta):
    cv = [f"cv{k}" for k in range(N_FOLDS)]
    out = {
        "meta": meta,
        "cv_pooled": {},
        "cv_folds": {},
        "year": {},
        "vs_baseline": {"cv": {}, "year": {}},
        "weights": {},
        "fold_wins": {},
    }
    for v in VARIANTS:
        out["cv_pooled"][v] = metrics(_pool(results, v, cv))
        fl = [metrics(results[(s, v)]["test"])["log_loss"] for s in cv]
        out["cv_folds"][v] = {"log_loss": fl, "mean": float(np.mean(fl)), "sd": float(np.std(fl, ddof=1))}
        out["year"][v] = metrics(results[("year", v)]["test"])
        out["weights"][v] = {s: results[(s, v)].get("weights") for s in cv + ["year", "all"] if (s, v) in results}
    base_folds = out["cv_folds"][BASELINE]["log_loss"]
    for v in VARIANTS:
        out["fold_wins"][v] = int(sum(a < b for a, b in zip(out["cv_folds"][v]["log_loss"], base_folds, strict=True)))
        if v != BASELINE:
            out["vs_baseline"]["cv"][v] = paired_bootstrap(_pool(results, v, cv), _pool(results, BASELINE, cv))
            out["vs_baseline"]["year"][v] = paired_bootstrap(
                results[("year", v)]["test"], results[("year", BASELINE)]["test"]
            )
    # the two headline questions also against the other contenders
    pairs = [
        ("fsrs7_fit", "fsrs6_fit_product"),
        ("fsrs7_fit", "fsrs6_fit_all"),
        ("fsrs7_default", "fsrs6_default"),
        ("fsrs6_fit_product", "ladder"),
        ("fsrs6_default", "ladder"),
        ("fsrs7_fit_sameday", "fsrs7_fit"),
        ("fsrs6_fit_all_sameday", "fsrs6_fit_all"),
        ("fsrs6_fit_product", "constant"),
        ("fsrs7ref_default", "fsrs7_default"),
        ("fsrs7ref_fit", "fsrs7_fit"),
        ("fsrs7ref_fit_studybounds", "fsrs7_fit"),
        ("fsrs7ref_fit", "fsrs7ref_fit_studybounds"),
        ("fsrs7ref_fit", "fsrs6_fit_product"),
        ("fsrs7ref_fit", "constant"),
        ("fsrs7ref_fit_sameday", "fsrs7ref_fit"),
    ]
    out["pairs"] = {
        f"{a} - {b}": {
            "cv": paired_bootstrap(_pool(results, a, cv), _pool(results, b, cv)),
            "year": paired_bootstrap(results[("year", a)]["test"], results[("year", b)]["test"]),
        }
        for a, b in pairs
    }
    out["fit_info"] = {
        f"{s}/{v}": {
            k: results[(s, v)].get(k)
            for k in (
                "fit_evals",
                "fit_objective",
                "at_bound",
                "train_log_loss",
                "n_train_targets",
                "n_train_cards",
                "seconds",
            )
        }
        for (s, v) in results
    }
    return out


def write_md(S, path):
    L = []
    m = S["meta"]
    L.append("# FSRS on DBE-KT22: results (generated by run.py; read README.md for what they mean)\n")
    L.append(f"Run {m['finished']} · data sha256 {m['data_sha256'][:16]}… · git {m['git']} · {m['wall_minutes']} min\n")
    L.append(
        f"Students {m['students']} (hidden rows dropped: {m['dropped_hidden']}) · answers {m['answers']} · "
        f"targets (later-day reviews) {m['targets_all']}\n"
    )
    L.append("\n## 5-fold CV, grouped by student (each student tested once, out of fold)\n")
    L.append(
        "| model | role | log loss (pooled) | fold mean ± sd | beats FSRS-6 default in folds | AUC | ECE | mean p / mean y |"
    )
    L.append("|---|---|---|---|---|---|---|---|")
    for v, spec in VARIANTS.items():
        c, f = S["cv_pooled"][v], S["cv_folds"][v]
        L.append(
            f"| {v} | {spec[5]} | {c['log_loss']:.4f} | {f['mean']:.4f} ± {f['sd']:.4f} | {S['fold_wins'][v]}/5 | "
            f"{c['auc']:.4f} | {c['ece']:.4f} | {c['mean_p']:.3f} / {c['mean_y']:.3f} |"
        )
    L.append("\n## Year split (fit on students who started 2019-20, test on 2021-22)\n")
    L.append("| model | log loss | AUC | ECE | mean p / mean y | n |")
    L.append("|---|---|---|---|---|---|")
    for v in VARIANTS:
        c = S["year"][v]
        L.append(
            f"| {v} | {c['log_loss']:.4f} | {c['auc']:.4f} | {c['ece']:.4f} | {c['mean_p']:.3f} / {c['mean_y']:.3f} | {c['n']} |"
        )
    L.append(
        "\n## Difference in log loss against FSRS-6 default (negative = better), 95% interval by student bootstrap\n"
    )
    L.append("| model | CV diff [95% CI] | P(better) | year diff [95% CI] | P(better) |")
    L.append("|---|---|---|---|---|")
    for v in VARIANTS:
        if v == BASELINE:
            continue
        a, b = S["vs_baseline"]["cv"][v], S["vs_baseline"]["year"][v]
        L.append(
            f"| {v} | {a['diff']:+.4f} [{a['lo']:+.4f}, {a['hi']:+.4f}] | {a['share_below_0']:.2f} | "
            f"{b['diff']:+.4f} [{b['lo']:+.4f}, {b['hi']:+.4f}] | {b['share_below_0']:.2f} |"
        )
    L.append("\n## Head-to-head pairs (A − B, negative = A better)\n")
    L.append("| pair | CV diff [95% CI] | year diff [95% CI] |")
    L.append("|---|---|---|")
    for k, d in S["pairs"].items():
        a, b = d["cv"], d["year"]
        L.append(
            f"| {k} | {a['diff']:+.4f} [{a['lo']:+.4f}, {a['hi']:+.4f}] | {b['diff']:+.4f} [{b['lo']:+.4f}, {b['hi']:+.4f}] |"
        )
    L.append("\n## Weights fitted on all students (what we would ship)\n")
    for v in ("fsrs6_fit_product", "fsrs6_fit_all", "fsrs7_fit"):
        w = S["weights"][v]["all"]
        edge = S["fit_info"][f"all/{v}"]["at_bound"]
        L.append(f"- **{v}**: `{[round(x, 4) for x in w]}` · weights stopped at a bound: {edge}")
    path.write_text("\n".join(L) + "\n")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--zip", type=Path, default=D.DEFAULT_ZIP)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--quick", action="store_true", help="one step size only, for a smoke run")
    ap.add_argument("--out", type=Path, default=OUT)
    a = ap.parse_args(argv)
    t0 = time.time()
    ds = D.load(a.zip)
    sp = splits(ds)
    jobs = [
        (s, tr, te, v, a.quick)
        for s, (tr, te) in sp.items()
        for v in VARIANTS
        if not (s == "all" and VARIANTS[v][3] is None)
    ]
    jobs.sort(key=lambda j: not VARIANTS[j[3]][0].startswith("fsrs7"))  # slow ones first
    results = {}
    with Pool(a.workers, initializer=_init, initargs=(a.zip,)) as pool:
        for r in pool.imap_unordered(job, jobs):
            results[(r["split"], r["variant"])] = r
            print(
                f"{r['split']:>5} {r['variant']:<24} {r['seconds']:>7}s  "
                f"train_ll={r.get('train_log_loss', float('nan')):.4f}",
                flush=True,
            )
    med, fb = D.median_seconds(ds.answers, sp["all"][0])
    ball = D.build(ds, sp["all"][0], med, fb, False)
    git = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    meta = {
        "finished": time.strftime("%Y-%m-%d %H:%M"),
        "wall_minutes": round((time.time() - t0) / 60, 1),
        "data_sha256": ds.sha256,
        "git": git,
        "python": sys.version.split()[0],
        "numpy": np.__version__,
        "platform": platform.platform(),
        "seed": SEED,
        "quick": a.quick,
        "students": len(ds.first_year),
        "answers": len(ds.answers),
        "dropped_hidden": ds.dropped_hidden,
        "targets_all": int(ball.target.sum()),
        "cards_with_review": int(len(ball.students)),
        "grades_all_answers": {str(g): int((ball.grades[ball.active] == g).sum()) for g in (1, 2, 3)},
        "split_sizes": {s: [len(tr), len(te)] for s, (tr, te) in sp.items()},
    }
    S = summarise(results, ds, meta)
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "results.json").write_text(json.dumps(S, indent=1))
    write_md(S, a.out / "RESULTS.md")
    print(f"done in {meta['wall_minutes']} min -> {a.out}")


if __name__ == "__main__":
    main()
