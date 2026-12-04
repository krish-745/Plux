"""Synthetic-only 3PL item calibration experiment; no production updates.

A discrete posterior integrates uncertain pre-answer ability using Gaussian
quadrature. The known population ability scale identifies item difficulty;
fixed discrimination and guessing are assumed known. Sequential grid updates
and a batch refit use exactly the same likelihood, without Gaussian projection.
"""

import argparse
import json
import math
import random
from pathlib import Path

GRID = tuple(-4 + i * 0.1 for i in range(81))
# Five-point Gauss-Hermite, transformed for the standard normal distribution.
NODES = (-2.8569700139, -1.3556261799, 0.0, 1.3556261799, 2.8569700139)
WEIGHTS = (0.0112574113, 0.2220759220, 0.5333333333, 0.2220759220, 0.0112574113)
ITEMS = ((-1.5, 0.8, 0.0), (-0.9, 1.2, 0.2), (-0.3, 1.0, 0.1), (0.3, 1.4, 0.2), (0.9, 0.9, 0.0), (1.5, 1.1, 0.15))


def probability(theta, b, a, c):
    z = max(-40.0, min(40.0, a * (theta - b)))
    return c + (1 - c) / (1 + math.exp(-z))


def likelihoods(mean, variance, a, c):
    """Probability of a correct response for each grid difficulty."""
    sd = math.sqrt(variance)
    return [sum(w * probability(mean + sd * n, b, a, c) for n, w in zip(NODES, WEIGHTS, strict=True)) for b in GRID]


def normalize(weights):
    total = math.fsum(weights)
    if not math.isfinite(total) or total <= 0:
        raise ValueError("posterior has no finite mass")
    return [x / total for x in weights]


def prior():
    return normalize([math.exp(-0.5 * b * b / 1.5**2) for b in GRID])


def update(posterior, probabilities, outcome):
    if outcome not in (0, 1):
        raise ValueError("outcome must be binary")
    return normalize([w * (p if outcome else 1 - p) for w, p in zip(posterior, probabilities, strict=True)])


def batch(rows):
    """Batch posterior in log space; rows contain (probabilities, outcome)."""
    logw = [math.log(x) for x in prior()]
    for probabilities, outcome in rows:
        if outcome not in (0, 1):
            raise ValueError("outcome must be binary")
        for i, p in enumerate(probabilities):
            logw[i] += math.log(p if outcome else 1 - p)
    top = max(logw)
    return normalize([math.exp(x - top) for x in logw])


def quantile(posterior, q):
    total = 0.0
    for b, weight in zip(GRID, posterior, strict=True):
        total += weight
        if total >= q:
            return b
    return GRID[-1]


def summary(posterior):
    mean = sum(b * w for b, w in zip(GRID, posterior, strict=True))
    variance = sum(w * (b - mean) ** 2 for b, w in zip(GRID, posterior, strict=True))
    return mean, math.sqrt(variance), quantile(posterior, 0.025), quantile(posterior, 0.975)


def entropy(p):
    return -p * math.log(p) - (1 - p) * math.log1p(-p)


def information(posterior, probabilities):
    """Expected posterior entropy reduction in difficulty from one response."""
    avg = sum(w * p for w, p in zip(posterior, probabilities, strict=True))
    return entropy(avg) - sum(w * entropy(p) for w, p in zip(posterior, probabilities, strict=True))


def run_pilot(seed, policy, n=360):
    if policy not in ("balanced", "information_aware") or n < len(ITEMS):
        raise ValueError("unknown policy or too few responses")
    # Common random inputs across policies; evaluation learners are independent.
    rng = random.Random(seed)
    persons = [(rng.gauss(0, 1), rng.gauss(0, 1), rng.random()) for _ in range(n)]
    posts = [prior() for _ in ITEMS]
    rows = [[] for _ in ITEMS]
    counts = [0] * len(ITEMS)
    ability_variance = 0.25
    for signal, noise, uniform in persons:
        # True theta conditional on the independently obtained pre-item estimate.
        mean = math.sqrt(1 - ability_variance) * signal
        theta = mean + math.sqrt(ability_variance) * noise
        probs = [likelihoods(mean, ability_variance, a, c) for _, a, c in ITEMS]
        # Maintain exposure balance within one response; information chooses among
        # least-exposed items. This prevents starving hard-to-calibrate items.
        eligible = [i for i, count in enumerate(counts) if count == min(counts)]
        chosen = eligible[0] if policy == "balanced" else max(eligible, key=lambda i: information(posts[i], probs[i]))
        b, a, c = ITEMS[chosen]
        y = int(uniform < probability(theta, b, a, c))
        posts[chosen] = update(posts[chosen], probs[chosen], y)
        rows[chosen].append((probs[chosen], y))
        counts[chosen] += 1
    batch_posts = [batch(item_rows) for item_rows in rows]
    difference = max(abs(x - y) for p, q in zip(posts, batch_posts, strict=True) for x, y in zip(p, q, strict=True))
    estimates = [summary(p) for p in posts]
    errors = [est[0] - item[0] for est, item in zip(estimates, ITEMS, strict=True)]
    evaluation = random.Random(seed + 100000)
    brier = logloss = 0.0
    ntest = 1000
    for _ in range(ntest):
        i = evaluation.randrange(len(ITEMS))
        signal, noise = evaluation.gauss(0, 1), evaluation.gauss(0, 1)
        mean = math.sqrt(1 - ability_variance) * signal
        theta = mean + math.sqrt(ability_variance) * noise
        b, a, c = ITEMS[i]
        y = int(evaluation.random() < probability(theta, b, a, c))
        pred = sum(w * p for w, p in zip(posts[i], likelihoods(mean, ability_variance, a, c), strict=True))
        brier += (pred - y) ** 2
        logloss -= math.log(pred if y else 1 - pred)
    return {
        "seed": seed,
        "policy": policy,
        "responses": n,
        "counts": counts,
        "difficulty_rmse": math.sqrt(sum(e * e for e in errors) / len(errors)),
        "mean_posterior_sd": sum(e[1] for e in estimates) / len(estimates),
        "interval_coverage": sum(e[2] <= item[0] <= e[3] for e, item in zip(estimates, ITEMS, strict=True))
        / len(ITEMS),
        "brier": brier / ntest,
        "log_loss": logloss / ntest,
        "max_incremental_batch_difference": difference,
        "items": [
            {"truth": item[0], "mean": est[0], "sd": est[1], "interval_95": list(est[2:])}
            for item, est in zip(ITEMS, estimates, strict=True)
        ],
    }


def experiment(seeds=(101, 102, 103, 104, 105), n=360):
    runs = [run_pilot(seed, policy, n) for seed in seeds for policy in ("balanced", "information_aware")]
    metrics = ("difficulty_rmse", "mean_posterior_sd", "interval_coverage", "brier", "log_loss")
    aggregate = {
        policy: {key: sum(r[key] for r in runs if r["policy"] == policy) / len(seeds) for key in metrics}
        for policy in ("balanced", "information_aware")
    }
    return {
        "scope": "Synthetic simulation only; no real-student validation or learning claims.",
        "design": {
            "seeds": list(seeds),
            "responses_per_run": n,
            "holdout_responses_per_run": 1000,
            "items": [list(x) for x in ITEMS],
            "ability_variance": 0.25,
            "prior": "N(0, 1.5^2) truncated to [-4, 4], discrete grid step 0.1",
            "pilot": "one response per simulated learner; both policies choose among least-exposed items",
            "incremental_vs_batch": "identical grid posterior and observations; batch uses log likelihood",
            "limitations": "Known fixed slopes and guessing; known ability distribution and conditional uncertainty; "
            "static independent responses; finite grid; 95% equal-tail intervals; "
            "no joint ability or item parameter estimation, no external anchors.",
        },
        "aggregate": aggregate,
        "runs": runs,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path(__file__).with_name("results_calibration_next.json"))
    args = parser.parse_args()
    args.output.write_text(json.dumps(experiment(), indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
