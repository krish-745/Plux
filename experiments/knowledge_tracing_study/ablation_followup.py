"""Exploratory, pre-answer FORGET-SE feature ablation (not a mastery study)."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import random
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

from .forget_se import load

SEED = "ablation-followup-v1"
FEATURES = ["intercept", "item", "learner_win", "learner_loss", "sequence_win", "sequence_loss", "recency"]
ARMS = {
    "full": list(range(7)),
    "no_item": [0, 2, 3, 4, 5, 6],
    "no_learner_history": [0, 1, 4, 5, 6],
    "no_sequence_history": [0, 1, 2, 3, 6],
    "no_recency": [0, 1, 2, 3, 4, 5],
    "intercept_only": [0],
}


def bucket(kind, value, modulo=100):
    return int.from_bytes(hashlib.sha256(f"{SEED}:{kind}:{value}".encode()).digest()[:8], "big") % modulo


def learner_split(value):
    b = bucket("learner", value)
    return "train" if b < 60 else "dev" if b < 80 else "test"


def item_split(value):
    b = bucket("item", value)
    return "train" if b < 60 else "dev" if b < 80 else "test"


def prepare(events):
    grouped = defaultdict(list)
    for e in events:
        grouped[e.learner].append(e)
    sequences, exclusions = {}, Counter()
    for learner, rows in grouped.items():
        ties = Counter(e.source_order_token for e in rows)
        seen = set()
        for e in sorted(rows, key=lambda e: (e.source_order_token, e.source_row)):
            repeated = e.item in seen
            seen.add(e.item)
            if ties[e.source_order_token] > 1:
                exclusions["tied_order"] += 1
            elif repeated:
                exclusions["repeated_item"] += 1
            elif e.binary_outcome is None:
                exclusions["partial_score"] += 1
            else:
                sequences.setdefault(learner, []).append(e)
    return sequences, dict(exclusions)


def item_counts(sequences, exclude_fold=None):
    counts = defaultdict(lambda: [0, 0])
    for learner, events in sequences.items():
        if learner_split(learner) != "train" or (
            exclude_fold is not None and bucket("fold", learner, 5) == exclude_fold
        ):
            continue
        for e in events:
            if item_split(e.item) == "train":
                counts[e.item][0] += e.binary_outcome
                counts[e.item][1] += 1
    return counts


def make_rows(sequences):
    """Train item estimates are out-of-fold by learner; all statistics are train-only."""
    all_counts = item_counts(sequences)
    folds = [item_counts(sequences, k) for k in range(5)]
    rows = {"train": [], "dev": [], "test": []}
    for learner, events in sequences.items():
        split = learner_split(learner)
        counts = folds[bucket("fold", learner, 5)] if split == "train" else all_counts
        wins = losses = trace = 0
        seq = defaultdict(lambda: [0, 0])
        for e in events:
            item_group = item_split(e.item)
            # Training sees neither reserved item's answer nor its history.
            # Dev/test only score their own reserved items plus training-pool items.
            if split == "train" and item_group != "train":
                continue
            s, n = counts.get(e.item, (0, 0))
            # Smoothed log odds; zero is a fixed, outcome-independent cold prior.
            item = math.log((s + 10) / (n - s + 10))
            sw, sl = seq[e.skill]
            x = [1, item, math.log1p(wins), math.log1p(losses), math.log1p(sw), math.log1p(sl), trace]
            if item_group == "train" or item_group == split:
                rows[split].append(
                    {
                        "x": x,
                        "y": e.binary_outcome,
                        "learner": learner,
                        "item_group": ("reserved" if item_group != "train" else "warm" if n else "unseen_train_item"),
                        "horizon": wins + losses,
                        "sequence_horizon": sw + sl,
                    }
                )
            # Other reserved items are not used in evaluation learner histories either.
            if item_group == "train" or item_group == split:
                y = e.binary_outcome
                wins += y
                losses += 1 - y
                seq[e.skill][0] += y
                seq[e.skill][1] += 1 - y
                trace = 0.7 * trace + 2 * y - 1
    return rows


def fit(x, y, penalty):
    beta = np.zeros(x.shape[1])
    reg = np.full(len(beta), penalty)
    reg[0] = 1e-6
    for _ in range(80):
        z = np.clip(x @ beta, -30, 30)
        p = 1 / (1 + np.exp(-z))
        grad = x.T @ (p - y) + reg * beta
        h = (x.T * (p * (1 - p))) @ x + np.diag(reg)
        step = np.linalg.solve(h, grad)
        beta -= step
        if np.max(np.abs(step)) < 1e-8:
            break
    return beta


def predict(x, beta):
    return 1 / (1 + np.exp(-np.clip(x @ beta, -30, 30)))


def metrics(y, p):
    if not len(y):
        return {"n": 0, "brier": None, "log_loss": None, "mean_prediction": None, "observed_rate": None}
    return {
        "n": len(y),
        "brier": float(np.mean((p - y) ** 2)),
        "log_loss": float(np.mean(-y * np.log(p) - (1 - y) * np.log1p(-p))),
        "mean_prediction": float(np.mean(p)),
        "observed_rate": float(np.mean(y)),
    }


def bootstrap(rows, y, predictions, draws=2000, seed=309):
    groups = defaultdict(list)
    for i, row in enumerate(rows):
        groups[row["learner"]].append(i)
    keys = sorted(groups)
    if not keys:
        return {}
    rng = random.Random(seed)
    # Resample the same learners for every arm; preserve observation weighting.
    results = {
        a: {"brier": [], "delta_brier_vs_full": [], "log_loss": [], "delta_log_loss_vs_full": []} for a in predictions
    }
    losses = {a: ((p - y) ** 2, -y * np.log(p) - (1 - y) * np.log1p(-p)) for a, p in predictions.items()}
    for _ in range(draws):
        ids = np.array([i for _ in keys for i in groups[rng.choice(keys)]], dtype=int)
        for a, (b, logloss) in losses.items():
            results[a]["brier"].append(float(np.mean(b[ids])))
            results[a]["log_loss"].append(float(np.mean(logloss[ids])))
            results[a]["delta_brier_vs_full"].append(float(np.mean((b - losses["full"][0])[ids])))
            results[a]["delta_log_loss_vs_full"].append(float(np.mean((logloss - losses["full"][1])[ids])))
    return {
        a: {k: [float(v) for v in np.quantile(vals, [0.025, 0.975])] for k, vals in d.items()}
        for a, d in results.items()
    }


def run(path, draws=2000):
    events = load(path)
    sequences, excluded = prepare(events)
    rows = make_rows(sequences)
    if any(not rows[s] for s in rows):
        raise ValueError("all learner splits must have eligible observations")
    arrays = {
        s: (np.array([r["x"] for r in rs], float), np.array([r["y"] for r in rs], float)) for s, rs in rows.items()
    }
    predictions, arm_results = {}, {}
    for arm, cols in ARMS.items():
        x, y = arrays["train"]
        dx, dy = arrays["dev"]
        candidates = []
        for penalty in [0.1, 1.0, 10.0, 100.0]:
            beta = fit(x[:, cols], y, penalty)
            candidates.append((metrics(dy, predict(dx[:, cols], beta))["log_loss"], penalty, beta))
        score, penalty, beta = min(candidates, key=lambda a: a[0])
        predictions[arm] = predict(arrays["test"][0][:, cols], beta)
        arm_results[arm] = {
            "features": [FEATURES[i] for i in cols],
            "penalty": penalty,
            "development_log_loss": score,
            "coefficients": beta.tolist(),
            "test": metrics(arrays["test"][1], predictions[arm]),
        }
    y = arrays["test"][1]
    strata = {}
    for label, mask in {
        "warm_items": [r["item_group"] == "warm" for r in rows["test"]],
        "held_out_items": [r["item_group"] == "reserved" for r in rows["test"]],
        "unseen_train_items": [r["item_group"] == "unseen_train_item" for r in rows["test"]],
        "first_observation": [r["horizon"] == 0 for r in rows["test"]],
        "history_1_4": [1 <= r["horizon"] <= 4 for r in rows["test"]],
        "history_5_plus": [r["horizon"] >= 5 for r in rows["test"]],
        "first_sequence_token": [r["sequence_horizon"] == 0 for r in rows["test"]],
        "seen_sequence_token": [r["sequence_horizon"] > 0 for r in rows["test"]],
    }.items():
        mask = np.asarray(mask, dtype=bool)
        strata[label] = {a: metrics(y[mask], p[mask]) for a, p in predictions.items()}
    subgroup_bootstrap = {}
    for group in ("warm", "reserved"):
        idx = np.array([i for i, r in enumerate(rows["test"]) if r["item_group"] == group], dtype=int)
        subgroup_bootstrap[group] = bootstrap(
            [rows["test"][i] for i in idx], y[idx], {a: p[idx] for a, p in predictions.items()}, draws, seed=310
        )
    calibration = {}
    for a, p in predictions.items():
        calibration[a] = []
        for i in range(10):
            mask = (p >= i / 10) & ((p < (i + 1) / 10) if i < 9 else (p <= 1))
            calibration[a].append({"range": [i / 10, (i + 1) / 10], **metrics(y[mask], p[mask])})
    raw = Path(path).read_bytes()
    return {
        "status": "exploratory observational prediction; chronology and semantics unverified",
        "source": {"filename": Path(path).name, "sha256": hashlib.sha256(raw).hexdigest(), "rows": len(events)},
        "protocol": {
            "seed": SEED,
            "learner_split": "hash 60/20/20 train/dev/test",
            "item_split": (
                "independent hash 60/20/20 train/dev/test; only train items used "
                "for training, dev reserved items for dev, test reserved items for"
                " test"
            ),
            "item_statistics": (
                "train learners and train items only; five learner folds for training features; fixed Beta(10,10) prior"
            ),
            "model_selection": "each arm selects L2 penalty by dev log loss; no refit",
            "history": (
                "strictly earlier eligible outcomes by provisional numeric log_id,"
                " predict then update; excluded events never update"
            ),
            "bootstrap": (
                f"{draws} paired learner-cluster percentile draws; conditional on fitted models and split; "
                "observation weighted"
            ),
            "primary_comparison": "paired ablation minus full; positive loss difference favors full",
            "strata": (
                "warm items have training item observations; reserved items are "
                "assigned exclusively to the split; unseen train-pool items are "
                "reported separately"
            ),
            "calibration_bins": "fixed equal-width probability bins; descriptive, no post-hoc calibration",
        },
        "counts": {
            "exclusions": excluded,
            "eligible_learners": len(sequences),
            "splits": {
                s: {
                    "learners": len({r["learner"] for r in rs}),
                    "observations": len(rs),
                    "item_groups": dict(Counter(r["item_group"] for r in rs)),
                }
                for s, rs in rows.items()
            },
        },
        "arms": arm_results,
        "test_strata": strata,
        "calibration": calibration,
        "test_learner_bootstrap_95": bootstrap(rows["test"], y, predictions, draws),
        "test_item_stratum_bootstrap_95": subgroup_bootstrap,
        "limitations": [
            "Numeric log_id is an unverified ordering proxy, not elapsed time; ties excluded.",
            "sequence_id is an unverified grouping token, not established skill or concept identity.",
            (
                "correct binary endpoints are used; partial scores excluded; score"
                " meaning, hints, feedback and independence of attempts are "
                "unknown."
            ),
            (
                "First observed item is not established as a true first attempt; "
                "ties and repeats excluded, potentially inducing selection bias."
            ),
            (
                "Global train item statistics can include interactions occurring "
                "after a test interaction in real time; cross-learner chronology "
                "and deployment date are unknown."
            ),
            (
                "Learner bootstrap ignores shared-item dependence, training "
                "uncertainty and split uncertainty; intervals are conditional and "
                "multiple comparisons exploratory."
            ),
            (
                "No independent mastery labels, causal learning effects, random "
                "assignment, temporal gaps, item text, or externally validated "
                "calibration are available."
            ),
            (
                "Development and test item and learner partitions reduce direct "
                "outcome leakage but cannot establish chronology or independence "
                "of source records."
            ),
        ],
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--forget-se", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--bootstrap-draws", type=int, default=2000)
    args = parser.parse_args()
    if args.bootstrap_draws < 1:
        parser.error("bootstrap draws must be positive")
    result = run(args.forget_se, args.bootstrap_draws)
    Path(args.output).write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    print(
        json.dumps(
            {
                "output": args.output,
                "counts": result["counts"],
                "test": {a: d["test"] for a, d in result["arms"].items()},
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
