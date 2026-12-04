"""Pure, offline item calibration with fixed 3PL parameters.

Like prototype_2.calibrate, this uses pre-answer ability and variance, a
Gaussian previous-version prior, Fisher information, and a whole-bank seed
anchor. It does not fit abilities or persist/adopt versions. The bounded MAP
is found by a grid followed by local refinement because 3PL likelihoods need
not be concave. Posterior variance is the prototype's expected-information
approximation, not the inverse observed Hessian or anchored joint covariance.
"""

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class Answer:
    item: str
    theta: float  # estimate before this answer
    variance: float  # variance before this answer, including any process noise
    outcome: int
    weight: float = 1.0


@dataclass(frozen=True)
class ItemPrior:
    difficulty: float
    variance: float
    seed: float
    discrimination: float
    guessing: float


@dataclass(frozen=True)
class Calibration:
    items: dict
    counts: dict
    prior_version: str
    version: str
    anchor_shift: float


def _terms(b, row, item):
    # hypot avoids squaring large discrimination/variance values.
    a = item.discrimination / math.hypot(1.0, math.sqrt(math.pi / 8) * item.discrimination * math.sqrt(row.variance))
    z = max(-1e100, min(1e100, a * (row.theta - b)))
    # log(sigmoid(z)) and log(1-sigmoid(z)), without overflow or log(0).
    log_l = -max(-z, 0.0) - math.log1p(math.exp(-abs(z)))
    log_one_l = -max(z, 0.0) - math.log1p(math.exp(-abs(z)))
    log_c = math.log(item.guessing) if item.guessing else -math.inf
    log_p_component = math.log1p(-item.guessing) + log_l
    m = max(log_c, log_p_component)
    log_p = m + math.log(math.exp(log_c - m) + math.exp(log_p_component - m))
    log_q = math.log1p(-item.guessing) + log_one_l
    loglike = log_p if row.outcome else log_q
    # Fisher information = (dP/db)^2 / (P(1-P)).
    log_info = 2 * (math.log1p(-item.guessing) + log_l + log_one_l) - log_p - log_q
    info = a * a * math.exp(min(0.0, log_info))
    return row.weight * loglike, row.weight * info


def fit(answers, priors, *, prior_version, version, max_shift=3.0):
    """Calibrate a complete bank from supplied pre-answer estimates.

    ``priors`` maps item IDs to ItemPrior from one named version; seeds are
    immutable anchors. ``max_shift`` bounds each unanchored MAP, but the final
    common anchor shift can move any item beyond that bound. Include unanswered
    items in the bank; they retain prior variance and participate in anchoring.
    Returned ItemPrior values carry fixed a, c and seed into the next version.
    No records are read, written, or deduplicated by this function.
    """
    if (
        not isinstance(prior_version, str)
        or not prior_version.strip()
        or not isinstance(version, str)
        or not version.strip()
        or version == prior_version
    ):
        raise ValueError("distinct nonempty version identifiers required")
    if not math.isfinite(max_shift) or max_shift <= 0 or not priors:
        raise ValueError("nonempty bank and finite positive max_shift required")
    groups = {key: [] for key in priors}
    for key, p in priors.items():
        if (
            not key
            or not isinstance(p, ItemPrior)
            or not all(math.isfinite(v) for v in (p.difficulty, p.variance, p.seed, p.discrimination, p.guessing))
            or p.variance <= 0
            or p.discrimination <= 0
            or p.discrimination > 1e100
            or not 0 <= p.guessing < 1
            or not math.isfinite(1 / p.variance)
            or not math.isfinite(p.difficulty - max_shift)
            or not math.isfinite(p.difficulty + max_shift)
            or not math.isfinite(2 * max_shift)
        ):
            raise ValueError("invalid item prior")
    for row in answers:
        if (
            not isinstance(row, Answer)
            or row.item not in groups
            or not all(math.isfinite(v) for v in (row.theta, row.variance, row.weight))
            or row.variance < 0
            or row.weight < 0
            or row.outcome not in (0, 1)
        ):
            raise ValueError("invalid answer")
        groups[row.item].append(row)

    updated = {}
    for key, p in priors.items():
        rows = groups[key]

        def objective(b, item_prior=p, observations=rows):
            return (
                math.fsum(_terms(b, r, item_prior)[0] for r in observations)
                - 0.5 * ((b - item_prior.difficulty) / math.sqrt(item_prior.variance)) ** 2
            )

        if not rows or all(r.weight == 0 for r in rows):
            b = p.difficulty
        else:
            lo, hi = p.difficulty - max_shift, p.difficulty + max_shift
            grid = [lo + (hi - lo) * i / 256 for i in range(257)]
            scores = [objective(x) for x in grid]
            candidates = [(scores[i], grid[i]) for i in (0, 256)]
            for i in range(1, 256):
                if scores[i] >= scores[i - 1] and scores[i] >= scores[i + 1]:
                    left, right = grid[i - 1], grid[i + 1]
                    for _ in range(60):
                        x = left + (right - left) * 0.3819660112501051
                        y = right - (right - left) * 0.3819660112501051
                        if objective(x) < objective(y):
                            left = x
                        else:
                            right = y
                    b = (left + right) / 2
                    candidates.append((objective(b), b))
            b = max(candidates)[1]
        information = math.fsum(_terms(b, r, p)[1] for r in rows)
        updated[key] = ItemPrior(b, 1 / (1 / p.variance + information), p.seed, p.discrimination, p.guessing)
    shift = math.fsum(p.difficulty - p.seed for p in updated.values()) / len(updated)
    anchored = {
        key: ItemPrior(p.difficulty - shift, p.variance, p.seed, p.discrimination, p.guessing)
        for key, p in updated.items()
    }
    return Calibration(anchored, {key: len(rows) for key, rows in groups.items()}, prior_version, version, shift)
