"""Fit difficulty from balanced, unaided development responses on a neutral scale."""

from collections import defaultdict
from dataclasses import dataclass, replace
from hashlib import sha256
from statistics import fmean

from experiments.prototype_2 import belief
from experiments.prototype_2.calibrate import Answer, item_update

PILOT_BLOCK = 8
FIELD_BLOCK = 3
MIN_ANSWERS = 12
MAX_VARIANCE = 0.50
NEUTRAL_VARIANCE = 2.25
FIT_PASSES = 8


def stable_order(*parts):
    return sha256("/".join(parts).encode()).digest()


def block(items, index, size):
    size = min(size, len(items))
    return tuple(items[(index * size + position) % len(items)] for position in range(size))


@dataclass(frozen=True)
class Estimate:
    difficulty: float
    variance: float
    n: int

    def ready(self):
        return self.n >= MIN_ANSWERS and self.variance <= MAX_VARIANCE


def ability(responses, estimates, parameters):
    """Fit one person's short diagnostic block with a neutral N(0, 1) prior."""
    theta = 0.0
    information = 1.0
    for _ in range(5):
        gradient, information = -theta, 1.0
        for question, correct in responses:
            params = parameters[question]
            difficulty = estimates[question].difficulty
            score, info = belief.grad_info(theta, float(correct), 1.0, params.a, difficulty, params.c)
            gradient += score
            information += info
        theta += max(-1.0, min(1.0, gradient / information))
    return theta, 1.0 / information


def by_question(blocks, estimates, parameters):
    answers = defaultdict(list)
    for reference, field in blocks:
        theta, variance = ability(reference, estimates, parameters)
        for question, correct in field:
            params = parameters[question]
            answers[question].append(Answer(theta, variance, float(correct), 1.0, params.a, params.c))
    return answers


def item_estimates(answers, cfg):
    estimates = {}
    for question, rows in answers.items():
        difficulty, variance = item_update(0.0, NEUTRAL_VARIANCE, rows, cfg)
        estimates[question] = Estimate(difficulty, variance, len(rows))
    return estimates


def fit_pilot(blocks, parameters, cfg):
    """Alternate learner and item fits and center difficulty within each skill."""
    rows = [(observed, observed) for observed in blocks if observed]
    estimates = {question: Estimate(0.0, NEUTRAL_VARIANCE, 0) for obs in blocks for question, _ in obs}
    for _ in range(FIT_PASSES):
        estimates = item_estimates(by_question(rows, estimates, parameters), cfg)
        if estimates:
            center = fmean(item.difficulty for item in estimates.values())
            estimates = {q: replace(item, difficulty=item.difficulty - center) for q, item in estimates.items()}
    return estimates


def fit_skill(training, validation, parameters, cfg):
    pilot = fit_pilot([references for references, _ in training], parameters, cfg)
    train_field = [
        (tuple((q, correct) for q, correct in references if q in pilot and pilot[q].ready()), field)
        for references, field in training
    ]
    field = item_estimates(by_question([(ref, new) for ref, new in train_field if len(ref) >= 2],
                                      pilot, parameters), cfg)
    metrics = defaultdict(list)
    for references, candidates in validation:
        known = tuple((q, correct) for q, correct in references if q in pilot and pilot[q].ready())
        if len(known) < 2:
            continue
        estimates = {
            "authored": {q: Estimate(parameters[q].b, 0.0, 0) for q, _ in known},
            "neutral": pilot,
            "empirical": pilot,
        }
        fitted = {name: ability(known, items, parameters) for name, items in estimates.items()}
        for q, correct in candidates:
            if q not in field:
                continue
            item = parameters[q]
            difficulties = {"authored": item.b, "neutral": 0.0, "empirical": field[q].difficulty}
            for name, difficulty in difficulties.items():
                theta, variance = fitted[name]
                p = belief.p_right(theta, item.a, difficulty, item.c, variance)
                metrics[q, name].append((p - correct) ** 2)

    promoted = {}
    for q, estimate in field.items():
        observed = metrics[q, "empirical"]
        if estimate.ready() and len(observed) >= 4 and fmean(observed) <= fmean(metrics[q, "neutral"]):
            promoted[q] = estimate
    return pilot, field, promoted, metrics
