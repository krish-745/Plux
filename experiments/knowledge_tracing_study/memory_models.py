"""Observation-only prediction of repeat responses from verified event times.

Inputs are independent, chronologically ordered histories of Event objects. Times
must be timezone-aware datetimes, measured at a consistent event boundary, and
strictly increasing within each history. The caller is responsible for verifying
clock provenance, deduplicating events, and splitting learners before fitting.
A history should contain all observed events for its learners; unobserved practice
and selection into practice can confound the results. No timestamp is inferred
from row order, IDs, or durations. Items are tracked separately per learner.

Only repeats are scored: a first encounter has no observed elapsed time. Features
use prior outcomes only, and the current outcome is added after prediction. HLR
uses p=2**(-gap/half_life), with log2(half_life in days) linear in log counts;
this is an HLR-style Bernoulli fit, not a reproduction of published HLR's loss.
The comparison is predictive and observational; it does not evaluate scheduling,
learning gains, or causal effects. See https://aclanthology.org/P16-1174/ and
https://proceedings.mlr.press/v339/ilidio26a.html for HLR context.
"""

import math
from dataclasses import dataclass
from datetime import UTC, datetime

import numpy as np


@dataclass(frozen=True)
class Event:
    learner: str
    item: str
    timestamp: datetime
    outcome: int


def examples(histories):
    """Return (features, gap_days, outcome) for observed repeats only.

    Features: intercept, log1p(successes), log1p(failures), last outcome,
    and log1p(gap in days). No current response is included in its features.
    Each history starts with empty state and must be independent of the others.
    """
    rows = []
    seen_learners = set()
    for history in histories:
        state = {}
        previous = None
        learners = set()
        for event in history:
            if not isinstance(event, Event) or not event.learner or not event.item:
                raise ValueError("events need learner and item identifiers")
            if not isinstance(event.timestamp, datetime) or event.timestamp.utcoffset() is None:
                raise ValueError("timestamps must be timezone-aware datetimes")
            if event.outcome not in (0, 1) or event.outcome is None:
                raise ValueError("outcome must be binary")
            time = event.timestamp.astimezone(UTC)
            if previous is not None and time <= previous:
                raise ValueError("history timestamps must be strictly increasing")
            previous = time
            learners.add(event.learner)
            key = (event.learner, event.item)
            if key in state:
                last_time, successes, failures, last = state[key]
                gap = (time - last_time).total_seconds() / 86400
                rows.append(
                    (
                        (1.0, math.log1p(successes), math.log1p(failures), float(last), math.log1p(gap)),
                        gap,
                        int(event.outcome),
                    )
                )
            else:
                successes = failures = 0
            state[key] = (time, successes + int(event.outcome), failures + 1 - int(event.outcome), int(event.outcome))
        if seen_learners.intersection(learners):
            raise ValueError("a learner cannot occur in multiple independent histories")
        seen_learners.update(learners)
    return rows


def _probabilities(kind, coef, x, gap):
    if kind == "time_logistic":
        z = np.clip(x @ coef, -30, 30)
        return 1 / (1 + np.exp(-z))
    if kind == "hlr":
        # Restrict half-lives to a numerically stable range, in days.
        log_half = np.clip(x[:, :4] @ coef, -20, 20)
        return np.exp(-math.log(2) * gap / np.exp2(log_half))
    raise ValueError("unknown model")


@dataclass(frozen=True)
class Model:
    kind: str
    coefficients: tuple[float, ...]

    def predict(self, features, gap_days):
        if not math.isfinite(gap_days) or gap_days <= 0:
            raise ValueError("repeat gap must be positive and finite")
        x = np.asarray([features], dtype=float)
        if x.shape != (1, 5) or not np.isfinite(x).all():
            raise ValueError("expected five finite features")
        return float(_probabilities(self.kind, np.asarray(self.coefficients), x, np.asarray([gap_days]))[0])


def fit(histories, kind, penalty=1.0, iterations=300):
    """Fit only supplied training histories, with regularized Bernoulli loss.

    HLR and time logistic use the same repeat rows. Fixed zero initialization and
    backtracking make the small, CPU-only fit deterministic. The intercept has a
    small penalty to keep single-class training sets finite.
    """
    if kind not in ("hlr", "time_logistic"):
        raise ValueError("unknown model")
    if not math.isfinite(penalty) or penalty < 0 or iterations <= 0:
        raise ValueError("invalid optimization settings")
    rows = examples(histories)
    if not rows:
        raise ValueError("no timestamped repeat training observations")
    x = np.asarray([r[0] for r in rows])
    gaps = np.asarray([r[1] for r in rows])
    y = np.asarray([r[2] for r in rows])
    beta = np.zeros(4 if kind == "hlr" else 5)
    reg = np.asarray([0.01] + [penalty] * (len(beta) - 1))

    def objective(b):
        p = np.clip(_probabilities(kind, b, x, gaps), 1e-12, 1 - 1e-12)
        return float(np.mean(-y * np.log(p) - (1 - y) * np.log1p(-p)) + 0.5 * np.sum(reg * b * b))

    for _ in range(iterations):
        # Central differences keep the clipped HLR objective and gradient aligned.
        eps = 1e-5
        grad = np.array(
            [
                (objective(beta + np.eye(len(beta))[i] * eps) - objective(beta - np.eye(len(beta))[i] * eps))
                / (2 * eps)
                for i in range(len(beta))
            ]
        )
        old = objective(beta)
        step = 1.0
        for _ in range(30):
            candidate = beta - step * grad
            if objective(candidate) <= old:
                break
            step *= 0.5
        if np.linalg.norm(candidate - beta) < 1e-8:
            break
        beta = candidate
    return Model(kind, tuple(float(v) for v in beta))


def compare(models, histories):
    """Evaluate fixed fitted models on the same supplied held-out repeat rows.

    Returns count, Brier score and log loss; no model fitting occurs here. The
    caller must enforce a train/test learner split. Test outcomes enter later
    predictions only as previous observed history, never the current prediction.
    """
    rows = examples(histories)
    if not rows:
        raise ValueError("no timestamped repeat evaluation observations")
    result = {}
    for name, model in models.items():
        predictions = np.asarray([model.predict(x, gap) for x, gap, _ in rows])
        outcomes = np.asarray([y for _, _, y in rows])
        p = np.clip(predictions, 1e-12, 1 - 1e-12)
        result[name] = {
            "n": len(rows),
            "brier": float(np.mean((predictions - outcomes) ** 2)),
            "log_loss": float(np.mean(-outcomes * np.log(p) - (1 - outcomes) * np.log1p(-p))),
        }
    return result
