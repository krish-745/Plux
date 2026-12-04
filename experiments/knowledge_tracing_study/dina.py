"""Two-skill DINA proof gate for offline experiments.

The Q-matrix and item slip/guess rates are fixed externally before the episode;
no parameters are fitted from the learner's responses. Responses are assumed
locally independent conditional on a stable two-skill mastery profile. The
posterior and decision are conditional on those assumptions and the supplied
parameters, and provide no formal certification or error-rate guarantee. The
caller must ensure proof evidence is independent of selection and practice.
"""

from math import exp, isfinite, log, log1p
from types import MappingProxyType

from .gates import Gate


class DINA(Gate):
    """Posterior probability that both skills are mastered.

    ``q_matrix`` maps item IDs to two binary skill requirements; ``slip`` and
    ``guess`` map the same IDs to probabilities. ``prior`` gives positive
    weights for profiles (0,0), (0,1), (1,0), (1,1), in that order.
    Replay snapshots with the same externally fixed configuration.
    """

    profiles = ((0, 0), (0, 1), (1, 0), (1, 1))

    def __init__(self, version, available_families, q_matrix, slip, guess, prior, threshold):
        super().__init__(version, available_families)
        prior = tuple(prior)
        if (
            len(prior) != 4
            or any(not isfinite(w) or w <= 0 for w in prior)
            or not isfinite(threshold)
            or not 0 < threshold <= 1
        ):
            raise ValueError("invalid profile prior or threshold")
        if not q_matrix or set(q_matrix) != set(slip) or set(q_matrix) != set(guess):
            raise ValueError("item parameters must cover the same nonempty bank")
        params = {}
        for item_id, row in q_matrix.items():
            row = tuple(row)
            s, g = slip[item_id], guess[item_id]
            if (
                not item_id
                or len(row) != 2
                or any(type(x) not in (int, bool) or x not in (0, 1) for x in row)
                or not any(row)
                or not isfinite(s)
                or not isfinite(g)
                or not 0 < s < 1
                or not 0 < g < 1
                or s + g >= 1
            ):
                raise ValueError("invalid Q row, slip or guess")
            params[item_id] = (row, s, g)
        self.parameters = MappingProxyType(params)
        self.log_prior = tuple(log(w) for w in prior)
        self.threshold = threshold

    def eligible(self, event):
        return super().eligible(event) and event.item.id in self.parameters

    def posterior(self):
        scores = []
        for profile, initial in zip(self.profiles, self.log_prior, strict=False):
            score = initial
            for event in self.events:
                row, slip, guess = self.parameters[event.item.id]
                capable = all(not required or mastered for required, mastered in zip(row, profile, strict=False))
                p = 1 - slip if capable else guess
                score += log(p) if event.correct else log1p(-p)
            scores.append(score)
        top = max(scores)
        masses = tuple(exp(score - top) for score in scores)
        total = sum(masses)
        return dict(zip(self.profiles, (mass / total for mass in masses), strict=False))

    def statistic(self):
        return self.posterior()[(1, 1)]

    def passes(self):
        return self.statistic() >= self.threshold
