"""Glicko-inspired educational proof gate, not a validated certification rule.

One response forms one rating period. Item difficulty acts as an opponent
rating on the logistic ability scale and item uncertainty is an explicit fixed
parameter. The optional guessing extension is a score/Fisher-information
approximation to a 3PL response, not canonical Glicko or Glicko-2.
"""

import math

from .gates import Gate


class GlickoGate(Gate):
    def __init__(
        self,
        version,
        available_families,
        rating=0.0,
        deviation=1.0,
        item_deviation=0.5,
        cutoff=0.5,
        z=1.96,
        guess_aware=False,
    ):
        super().__init__(version, available_families)
        if (
            not all(math.isfinite(v) for v in (rating, deviation, item_deviation, cutoff, z))
            or deviation <= 0
            or item_deviation < 0
            or z < 0
            or type(guess_aware) is not bool
        ):
            raise ValueError("invalid rating, uncertainty or cutoff")
        self.initial, self.deviation = rating, deviation
        self.item_deviation, self.cutoff, self.z = item_deviation, cutoff, z
        self.guess_aware = guess_aware

    def rating_state(self):
        rating, variance = self.initial, self.deviation**2
        attenuation = 1 / math.sqrt(1 + 3 * self.item_deviation**2 / math.pi**2)
        for event in self.events:
            slope = attenuation * event.item.discrimination
            logit = max(-35, min(35, slope * (rating - event.item.difficulty)))
            q = 1 / (1 + math.exp(-logit))
            floor = event.item.guess if self.guess_aware else 0.0
            p = min(1 - 1e-12, max(1e-12, floor + (1 - floor) * q))
            derivative = (1 - floor) * slope * q * (1 - q)
            information = derivative**2 / (p * (1 - p))
            posterior_variance = 1 / (1 / variance + information)
            rating += posterior_variance * derivative * (int(event.correct) - p) / (p * (1 - p))
            variance = posterior_variance
        return rating, math.sqrt(variance)

    def statistic(self):
        rating, deviation = self.rating_state()
        return rating - self.z * deviation

    def passes(self):
        return self.statistic() >= self.cutoff
