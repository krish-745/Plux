"""Compare Proven confidence and shared item parameters on the independent learner release."""

from __future__ import annotations

import argparse
import json
import math
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor, as_completed
from dataclasses import replace
from itertools import product
from multiprocessing import get_context
from pathlib import Path
from statistics import NormalDist

from experiments.prototype_2 import belief, item_params
from experiments.prototype_2.config import Config

from .calibrate_release import FROZEN, ReferenceTrace, closed_loop, compare_predictions
from .run_release import CHECKPOINTS, RELEASE, Episode, IrtArm, Release, digest, paired_accuracy, summarize

# Zero means the original parameter in log space. These priors shrink sparse format fits towards the defaults.
PRIOR_SD = (0.35, 0.50)
LOG_LIMITS = ((math.log(0.35), math.log(1.8)), (math.log(0.4), math.log(2.5)))


def fit_format(rows, default_a, *, fit_a, fit_c):
    """Fit directly to before-answer forecasts, starting from the original model's estimated ability."""
    directions = tuple(product((-1, 0, 1) if fit_a else (0,), (-1, 0, 1) if fit_c else (0,)))

    def objective(point):
        log_a, log_odds = point
        a, odds = default_a * math.exp(log_a), math.exp(log_odds)
        penalty = sum((x / sd) ** 2 / 2 for x, sd in zip(point, PRIOR_SD, strict=True))
        loss = 0.0
        for gap, c, y, w in rows:
            p = belief.p_right(gap, a, 0.0, item_params.adjust_guess_floor(c, odds))
            loss -= w * math.log(max(1e-9, p if y else 1.0 - p))
        return loss + penalty

    point = (0.0, 0.0)
    start = best = objective(point)
    for step in (0.25, 0.1, 0.04, 0.015):
        while True:
            candidates = {
                tuple(max(lo, min(hi, x + d * step)) for x, d, (lo, hi) in zip(
                    point, direction, LOG_LIMITS, strict=True,
                ))
                for direction in directions
            }
            candidates.discard(point)
            candidate = min(((objective(p), p) for p in candidates), default=(best, point))
            if candidate[0] >= best - 1e-8:
                break
            best, point = candidate
    return {
        "responses": len(rows), "a": default_a * math.exp(point[0]), "guess_odds_multiplier": math.exp(point[1]),
        "objective_before": start, "objective_after": best,
    }


def format_candidates(trace, cases, cfg, weights):
    observations = defaultdict(list)
    for cid in cases:
        arm = trace.replay(cid, cfg, weights)
        for row in arm.practice_rows.values():
            fmt = trace.release.graph.items[row["question_id"]]["format"]
            observations[fmt].append((row["theta_before"] - row["b"], row["c"], row["y"], row["weight"]))
    candidates, fits = {}, {}
    for name, fit_a, fit_c in (("a", True, False), ("c", False, True), ("a_c", True, True)):
        fitted = {fmt: fit_format(rows, cfg.a_default, fit_a=fit_a, fit_c=fit_c)
                  for fmt, rows in sorted(observations.items())}
        candidates[name] = replace(
            cfg,
            a_by_format={fmt: value["a"] for fmt, value in fitted.items()} if fit_a else {},
            guess_odds_by_format={fmt: value["guess_odds_multiplier"] for fmt, value in fitted.items()} if fit_c else {},
        )
        fits[name] = fitted
    return candidates, fits


def same_windows(release, cases, cfg, weights, cap):
    return [
        Episode(release, cid, IrtArm(release.graph, release.cases[cid], cfg, weights), cap).run()
        for cid in cases
    ]


def pair_results(original, changed):
    for a, b in zip(original, changed, strict=True):
        assert a["budget_ms"] == b["budget_ms"] and a["case_id"] == b["case_id"]
    return {k: paired_accuracy(changed, original, k) for k in CHECKPOINTS}


def experiment(release, evaluation, baseline, candidates, weights, cap, jobs):
    matched_names = ("original_90", "original_95", "a_c_75", "a_c_90", "a_c_95")
    # Each job has its own learner states. Matching stops by window against its own original-picker control.
    with ProcessPoolExecutor(max_workers=jobs, mp_context=get_context("fork")) as pool:
        tasks = {
            pool.submit(same_windows, release, evaluation, settings, weights, cap): ("same_windows", name)
            for name, settings in candidates.items()
        }
        tasks.update({
            pool.submit(closed_loop, release, evaluation, baseline, weights, None, cap,
                        matched=True, candidate_cfg=candidates[name]): ("matched_presentations", name)
            for name in matched_names
        })
        same, matched = {}, {}
        for task in as_completed(tasks):
            mode, name = tasks[task]
            (same if mode == "same_windows" else matched)[name] = task.result()
            print(f"Completed {mode}, {name}: {len(evaluation)} cases", flush=True)
    original = same.pop("original_75")
    same_results = {name: {"summary": summarize(rows), "paired": pair_results(original, rows)}
                    for name, rows in sorted(same.items())}
    same_results["original_75"] = {"summary": summarize(original)}
    return {"same_windows": same_results, "matched_presentations": matched}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--jobs", type=int, default=4)
    parser.add_argument("--smoke", action="store_true")
    args = parser.parse_args()
    if args.jobs < 1:
        parser.error("--jobs must be positive")

    frozen = json.loads(FROZEN.read_text())
    manifest_sha = digest(RELEASE / "manifest.json")
    if frozen["release_manifest_sha256"] != manifest_sha:
        raise ValueError("The frozen FSRS weights belong to a different learner release.")
    # The release predates the later forgetting and predictive inference options.
    cfg = Config.from_json({"forget_theta_beta": 0.0, "marginalize_var": False, **frozen["prototype2_config"]})
    weights, cap = frozen["fsrs_development"]["active"], frozen["review_cap_per_week"]
    release = Release()
    cases = {
        split: [cid for cid, c in release.cases.items() if release.learners[c["learner_id"]] == split]
        for split in ("development", "evaluation")
    }
    if args.smoke:
        cases = {split: ids[:2] for split, ids in cases.items()}
    trace = ReferenceTrace(release)
    fitted, fit_rows = format_candidates(trace, cases["development"], cfg, weights)
    print("Fitted on development only:", {k: r["responses"] for k, r in fit_rows["a_c"].items()}, flush=True)

    forecasts = {
        label: compare_predictions(trace, cases["evaluation"], cfg, weights, None, candidate_cfg=variant)
        for label, variant in fitted.items()
    }
    print("Finished predictions on the fixed evaluation trace", flush=True)
    conf90, conf95 = (NormalDist().inv_cdf(level) for level in (0.90, 0.95))
    configs = {
        "original_75": cfg,
        "original_90": replace(cfg, lcb_z=conf90),
        "original_95": replace(cfg, lcb_z=conf95),
        "a_75": fitted["a"],
        "c_75": fitted["c"],
        "a_c_75": fitted["a_c"],
        "a_c_90": replace(fitted["a_c"], lcb_z=conf90),
        "a_c_95": replace(fitted["a_c"], lcb_z=conf95),
    }
    runs = experiment(release, cases["evaluation"], cfg, configs, weights, cap, args.jobs)
    if not args.smoke:
        if runs["same_windows"]["original_75"]["summary"] != frozen["runs"]["same_windows"]["arms"]["irt_fsrs"]:
            raise ValueError("The original IRT baseline did not reproduce.")
    report = {
        "smoke": args.smoke, "release_manifest_sha256": manifest_sha, "frozen_benchmark_sha256": digest(FROZEN),
        "source_sha256": {name: digest(Path(__file__).with_name(name)) for name in (
            "arms.py", "run_release.py", "calibrate_release.py", "tune_irt_release.py",
        )},
        "model_source_sha256": {name: digest(Path(__file__).resolve().parents[1] / name) for name in (
            "config.py", "item_params.py", "diagnostic.py", "belief.py", "mastery.py",
        )},
        "cases_by_split": {key: len(ids) for key, ids in cases.items()},
        "learners_by_split": {key: len({release.cases[cid]["learner_id"] for cid in ids}) for key, ids in cases.items()},
        "fsrs_weights": weights, "review_cap_per_week": cap,
        "configurations": {key: value.to_json() for key, value in configs.items()},
        "fit_prior_sd_log_scale": PRIOR_SD, "fit_bounds_log_scale": LOG_LIMITS,
        "development_fit": fit_rows, "prediction": forecasts, "closed_loop": runs,
    }
    args.out.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    main()
