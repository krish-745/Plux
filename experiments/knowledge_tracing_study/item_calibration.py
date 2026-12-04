"""Research-only, 1PL anchored MAP item calibration; never updates live item versions."""

from collections import Counter, defaultdict
from dataclasses import dataclass
from math import exp, isfinite


def sigmoid(x):
    return 1 / (1 + exp(-max(-35, min(35, x))))


@dataclass(frozen=True)
class Calibration:
    difficulty: dict
    ability: dict
    counts: dict
    version: str
    converged: bool


def fit(events, *, version, prior_sd=1.0, max_iter=100, tolerance=1e-7):
    """Estimate learner ability and item difficulty on one frozen training partition.

    Each event is (learner ID, item ID, 0/1 outcome). Zero-centered Gaussian priors
    anchor scale. This exploratory 1PL method is not joint 3PL calibration, does not
    handle dynamic ability, and does not establish parameter readiness.
    """
    if not version or prior_sd <= 0 or max_iter < 1 or tolerance <= 0:
        raise ValueError("invalid calibration configuration")
    events = list(events)
    if not events:
        raise ValueError("no events")
    by_person, by_item = defaultdict(list), defaultdict(list)
    for person, item, y in events:
        if not person or not item or y not in (0, 1):
            raise ValueError("events require identifiers and binary outcomes")
        by_person[person].append((item, y))
        by_item[item].append((person, y))
    ability = dict.fromkeys(by_person, 0.0)
    difficulty = dict.fromkeys(by_item, 0.0)
    precision = 1 / prior_sd**2
    converged = False
    for _ in range(max_iter):
        biggest = 0.0
        for person, rows in sorted(by_person.items()):
            x = ability[person]
            for _ in range(12):
                ps = [sigmoid(x - difficulty[i]) for i, _ in rows]
                grad = sum(y - p for (_, y), p in zip(rows, ps, strict=False)) - precision * x
                curvature = sum(p * (1 - p) for p in ps) + precision
                change = grad / curvature
                x += change
                if abs(change) < tolerance:
                    break
            biggest = max(biggest, abs(x - ability[person]))
            ability[person] = x
        for item, rows in sorted(by_item.items()):
            x = difficulty[item]
            for _ in range(12):
                ps = [sigmoid(ability[u] - x) for u, _ in rows]
                grad = sum(p - y for (_, y), p in zip(rows, ps, strict=False)) - precision * x
                curvature = sum(p * (1 - p) for p in ps) + precision
                change = grad / curvature
                x += change
                if abs(change) < tolerance:
                    break
            biggest = max(biggest, abs(x - difficulty[item]))
            difficulty[item] = x
        if biggest < tolerance:
            converged = True
            break
    if not all(isfinite(x) for x in (*ability.values(), *difficulty.values())):
        raise ArithmeticError("nonfinite calibration")
    return Calibration(difficulty, ability, dict(Counter(item for _, item, _ in events)), version, converged)
