"""Independent held-out temporal forecast of ASSISTments composite scores.

Run as a module. Only outcomes of events ending strictly before prediction time
are visible. HLR and time-logistic reproduce memory_models' parameterization;
the third model augments its features with skill-level time-window counts.
"""

import argparse
import csv
import hashlib
import heapq
import io
import json
import math
import zipfile
from collections import Counter, defaultdict
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path

import numpy as np

from .assistments_sample import sample_user
from .memory_models import _probabilities
from .replay import split

WINDOWS = (1, 7, 30, float("inf"))
PENALTIES = (0.0001, 0.001, 0.01, 0.1, 1.0)


def load_sample(path, modulus):
    if modulus < 1:
        raise ValueError("modulus must be positive")
    records, counts = defaultdict(list), Counter()
    with zipfile.ZipFile(path) as z:
        names = [n for n in z.namelist() if n.lower().endswith(".csv")]
        if len(names) != 1:
            raise ValueError("expected exactly one CSV member")
        with z.open(names[0]) as f, io.TextIOWrapper(f, encoding="utf-8-sig", newline="") as stream:
            for row in csv.DictReader(stream):
                counts["source_rows"] += 1
                user = row.get("user_id", "")
                if not sample_user(user, modulus):
                    continue
                counts["sampled_rows"] += 1
                item, skill, event_id = (row.get(k, "") for k in ("problem_id", "skill_id", "problem_log_id"))
                if (
                    not item
                    or not skill
                    or not event_id
                    or row.get("original") != "1"
                    or row.get("problem_type") == "open_response"
                ):
                    counts["excluded_metadata"] += 1
                    continue
                try:
                    start = datetime.fromisoformat(row.get("start_time", ""))
                    end = datetime.fromisoformat(row.get("end_time", ""))
                    score = Decimal(row.get("correct", ""))
                    if (
                        start.tzinfo is not None
                        or end.tzinfo is not None
                        or end < start
                        or not score.is_finite()
                        or not 0 <= score <= 1
                    ):
                        raise ValueError("invalid timestamp or score")
                except (ValueError, InvalidOperation):
                    counts["excluded_invalid_time_or_score"] += 1
                    continue
                records[user].append((start, end, event_id, item, skill, int(score == 1)))
    # Multiple skill tags for an event cannot safely be resolved by choosing one.
    for user, rows in records.items():
        ids = Counter(r[2] for r in rows)
        records[user] = [r for r in rows if ids[r[2]] == 1]
        counts["excluded_duplicate_id_rows"] += sum(ids[r[2]] != 1 for r in rows)
    return records, dict(counts)


def examples(records):
    """Make one paired example per repeated item with strictly completed history."""
    result = []
    for learner in sorted(records):
        item_history, skill_history, pending = defaultdict(list), defaultdict(list), []
        for start, end, event_id, item, skill, outcome in sorted(records[learner]):
            while pending and pending[0][0] < start:
                finish, _, old_start, old_item, old_skill, y = heapq.heappop(pending)
                item_history[old_item].append((old_start, y))
                skill_history[old_skill].append((finish, y))
            previous = item_history[item]
            if previous:
                # Most recent encounter by start time, not completion order.
                last_start, last = max(previous, key=lambda r: r[0])
                gap = (start - last_start).total_seconds() / 86400
                successes = sum(y for _, y in previous)
                base = [1.0, math.log1p(successes), math.log1p(len(previous) - successes), float(last), math.log1p(gap)]
                window = []
                for days in WINDOWS:
                    past = [y for finish, y in skill_history[skill] if (start - finish).total_seconds() / 86400 <= days]
                    window.extend((math.log1p(sum(past)), math.log1p(len(past) - sum(past))))
                result.append((learner, base, gap, window, outcome))
            heapq.heappush(pending, (end, event_id, start, item, skill, outcome))
    return result


def arrays(rows, model):
    x = np.asarray([r[1] + (r[3] if model == "multiscale" else []) for r in rows], dtype=float)
    return x, np.asarray([r[2] for r in rows]), np.asarray([r[4] for r in rows])


def probabilities(model, beta, x, gap):
    if model in ("hlr", "time_logistic"):
        return _probabilities(model, beta, x, gap)
    return 1 / (1 + np.exp(-np.clip(x @ beta, -30, 30)))


def fit(rows, model, penalty, iterations=350):
    x, gap, y = arrays(rows, model)
    ncoef = 4 if model == "hlr" else x.shape[1]
    beta = np.zeros(ncoef)
    reg = np.array([0.01] + [penalty] * (ncoef - 1))

    def loss(b):
        p = np.clip(probabilities(model, b, x, gap), 1e-12, 1 - 1e-12)
        return float(np.mean(-y * np.log(p) - (1 - y) * np.log1p(-p)) + 0.5 * np.sum(reg * b * b))

    for _ in range(iterations):
        if model == "hlr":
            eps = 1e-5
            grad = np.array(
                [
                    (loss(beta + np.eye(ncoef)[i] * eps) - loss(beta - np.eye(ncoef)[i] * eps)) / (2 * eps)
                    for i in range(ncoef)
                ]
            )
        else:
            grad = x.T @ (probabilities(model, beta, x, gap) - y) / len(y) + reg * beta
        old, step = loss(beta), 1.0
        for _ in range(30):
            candidate = beta - step * grad
            if loss(candidate) <= old:
                break
            step *= 0.5
        if np.linalg.norm(candidate - beta) < 1e-8:
            beta = candidate
            break
        beta = candidate
    return beta


def metrics(p, y):
    pclip = np.clip(p, 1e-12, 1 - 1e-12)
    return {
        "n": len(y),
        "brier": float(np.mean((p - y) ** 2)),
        "log_loss": float(np.mean(-y * np.log(pclip) - (1 - y) * np.log1p(-pclip))),
    }


def evaluate(rows, draws=1000, seed=31):
    parts = {part: [r for r in rows if split(r[0]) == part] for part in ("train", "development", "test")}
    if any(not part for part in parts.values()):
        raise ValueError("every partition must contain repeat events")
    models, predictions, selections = {}, {}, {}
    for name in ("hlr", "time_logistic", "multiscale"):
        dx, dg, dy = arrays(parts["development"], name)
        trials = []
        for penalty in PENALTIES:
            beta = fit(parts["train"], name, penalty)
            trials.append((metrics(probabilities(name, beta, dx, dg), dy)["log_loss"], penalty, beta))
        _, penalty, beta = min(trials, key=lambda t: (t[0], t[1]))
        selections[name] = {
            "penalty": penalty,
            "dev_log_loss_by_penalty": {str(p): score for score, p, _ in trials},
            "coefficients": beta.tolist(),
        }
        tx, tg, ty = arrays(parts["test"], name)
        predictions[name] = probabilities(name, beta, tx, tg)
        models[name] = metrics(predictions[name], ty)
    # Cluster bootstrap reweights complete learners and preserves model pairing.
    learners = sorted({r[0] for r in parts["test"]})
    groups = [np.array([i for i, r in enumerate(parts["test"]) if r[0] == u]) for u in learners]
    rng = np.random.default_rng(seed)
    intervals = {}
    boot = {name: [] for name in predictions}
    paired = {name: [] for name in predictions if name != "hlr"}
    multiscale_vs_time = []
    losses = {name: (p - ty) ** 2 for name, p in predictions.items()}
    for _ in range(draws):
        idx = np.concatenate([groups[i] for i in rng.integers(len(groups), size=len(groups))])
        for name in predictions:
            boot[name].append(float(np.mean(losses[name][idx])))
        for name in paired:
            paired[name].append(float(np.mean(losses[name][idx] - losses["hlr"][idx])))
        multiscale_vs_time.append(float(np.mean(losses["multiscale"][idx] - losses["time_logistic"][idx])))
    for name in predictions:
        intervals[name] = {"brier_95": np.quantile(boot[name], [0.025, 0.975]).tolist()}
        if name != "hlr":
            intervals[name]["brier_difference_vs_hlr"] = float(np.mean(losses[name] - losses["hlr"]))
            intervals[name]["paired_difference_95"] = np.quantile(paired[name], [0.025, 0.975]).tolist()
    intervals["multiscale"]["brier_difference_vs_time_logistic"] = float(
        np.mean(losses["multiscale"] - losses["time_logistic"])
    )
    intervals["multiscale"]["paired_difference_vs_time_logistic_95"] = np.quantile(
        multiscale_vs_time, [0.025, 0.975]
    ).tolist()
    return {
        "partitions": {
            k: {
                "learners_with_repeats": len({r[0] for r in v}),
                "repeat_events": len(v),
                "score_one_rate": float(np.mean([r[4] for r in v])),
            }
            for k, v in parts.items()
        },
        "selection": selections,
        "test_metrics": models,
        "bootstrap": {"draws": draws, "seed": seed, "intervals": intervals},
    }


def run(path, modulus=200, draws=1000):
    records, counts = load_sample(path, modulus)
    result = evaluate(examples(records), draws)
    sha = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            sha.update(chunk)
    return {
        "archive_sha256": sha.hexdigest(),
        "sample_modulus": modulus,
        "source_counts": counts,
        "sampled_learners_with_eligible_events": sum(bool(v) for v in records.values()),
        "protocol": {
            "split": "SHA256 learner split 60/20/20, seed funda-kt-1",
            "selection": "minimum development log loss; fit on train only; smaller penalty breaks ties",
            "target": "recorded score == 1, otherwise 0",
            ("population"): (
                "eligible original non-open events with item, skill, unique log id, valid "
                "start/end and score; repeated item with prior completed event"
            ),
            ("features"): (
                "existing HLR/time-logistic item history features; multiscale additionally "
                "uses log1p success/failure counts on same skill within 1, 7, 30 days and "
                "all history, measured from completion to current start"
            ),
            "visibility": "only events with end strictly before current start; gaps use start times",
            ("bootstrap"): (
                "test learners resampled with replacement, event-weighted, paired Brier "
                "differences versus HLR; fitted models fixed"
            ),
        },
        "evaluation": result,
        "limitations": [
            (
                "Composite scores below one include partial credit, hints and scoring "
                "policy; this is not first-answer accuracy or recall."
            ),
            (
                "Naive timestamps have unknown timezone and daylight-saving transitions; "
                "elapsed times can be distorted. Completion timestamps gate visibility but "
                "may be inaccurate."
            ),
            (
                "Ambiguous duplicate log IDs, missing metadata and invalid timestamps/scores "
                "are excluded; sampled learners and repeated items may not represent the "
                "population."
            ),
            (
                "Prior eligible events only: missing or excluded practice is invisible. "
                "Repeat selection is observational, not evidence of learning gains or "
                "scheduling effects."
            ),
            (
                "Multiscale is DAS3H-inspired, not a reproduction: shared coefficients and "
                "cumulative skill windows, without item/skill fixed effects."
            ),
            (
                "Bootstrap quantifies test learner sampling variation conditional on the "
                "fitted models and development selection, not training or model-selection "
                "uncertainty."
            ),
        ],
    }


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--archive", required=True)
    p.add_argument("--output", required=True)
    p.add_argument("--modulus", type=int, default=200)
    p.add_argument("--bootstrap", type=int, default=1000)
    args = p.parse_args()
    if args.bootstrap < 1:
        p.error("--bootstrap must be positive")
    result = run(args.archive, args.modulus, args.bootstrap)
    Path(args.output).write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
