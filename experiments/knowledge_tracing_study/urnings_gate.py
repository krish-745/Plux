"""Finite-urn proof comparator for fixed or explicitly modeled item selection.

Implements the one-dimensional differing-ball update and MH correction described
in https://pmc.ncbi.nlm.nih.gov/articles/PMC9796260/ . This research adaptation
starts item urns from fixed difficulty labels and has episode-local item states;
it is not a calibrated mastery test, shared population rating system, or 3PL.
"""

import hashlib
import math
import random

from .gates import Gate


class UrningsGate(Gate):
    def __init__(
        self, version, available_families, *, urn_size=32, initial=None, cutoff=0.5, seed=0, selection_probability=None
    ):
        super().__init__(version, available_families)
        if (
            type(urn_size) is not int
            or urn_size < 2
            or type(seed) is not int
            or not math.isfinite(cutoff)
            or (initial is not None and (type(initial) is not int or not 0 <= initial <= urn_size))
            or (selection_probability is not None and not callable(selection_probability))
        ):
            raise ValueError("invalid urn, threshold, seed or selection model")
        self.n, self.initial, self.cutoff, self.seed = (
            urn_size,
            urn_size // 2 if initial is None else initial,
            cutoff,
            seed,
        )
        self.selection_probability = selection_probability

    def urn_state(self):
        learner = self.initial
        item_urns = {}
        transitions = []
        for event in self.events:
            item = event.item
            # Source labels are experimental priors, not learned calibration.
            if item.id not in item_urns:
                q = 1 / (1 + math.exp(-max(-35, min(35, item.difficulty))))
                item_urns[item.id] = max(1, min(self.n - 1, round(self.n * q)))
            old_item = item_urns[item.id]
            old_disagreement = learner * (self.n - old_item) + (self.n - learner) * old_item
            if old_disagreement == 0:
                transitions.append({"event": event.event_id, "accepted": False, "reason": "absorbing"})
                continue
            source = f"urnings-v1:{self.seed}:{len(event.event_id)}:{event.event_id}".encode()
            rng = random.Random(int.from_bytes(hashlib.sha256(source).digest(), "big"))
            # Conditional on sampled balls differing, a green learner draw has this probability.
            sampled_correct = rng.random() < learner * (self.n - old_item) / old_disagreement
            new_learner = learner + int(event.correct) - int(sampled_correct)
            new_item = old_item - int(event.correct) + int(sampled_correct)
            new_disagreement = new_learner * (self.n - new_item) + (self.n - new_learner) * new_item
            ratio = old_disagreement / new_disagreement if new_disagreement else 0.0
            if self.selection_probability is not None:
                before = self.selection_probability(item, learner, old_item)
                after = self.selection_probability(item, new_learner, new_item)
                if not (math.isfinite(before) and math.isfinite(after) and 0 < before <= 1 and 0 <= after <= 1):
                    raise ValueError("invalid before/after selection probabilities")
                ratio *= after / before
            accepted = rng.random() < min(1.0, ratio)
            if accepted:
                learner, item_urns[item.id] = new_learner, new_item
            transitions.append(
                {
                    "event": event.event_id,
                    "accepted": accepted,
                    "before_selection": before if self.selection_probability else None,
                    "after_selection": after if self.selection_probability else None,
                }
            )
        return learner, item_urns, transitions

    def statistic(self):
        learner, _, _ = self.urn_state()
        p = (learner + 0.5) / (self.n + 1)
        return math.log(p / (1 - p))

    def passes(self):
        return self.statistic() >= self.cutoff
