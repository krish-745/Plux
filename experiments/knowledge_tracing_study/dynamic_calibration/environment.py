"""Standalone generative student environment, with no routing-model imports.

Hidden item demand and learner state stay inside the environment. The response
interface receives only an item id, opportunity and practice flag. Worlds are
hand-specified and are not validated as models of real students.
"""

import hashlib
import math
import random
from dataclasses import dataclass


def uniform(*parts):
    data = "".join(f"{len(str(p))}:{p}" for p in parts).encode()
    return random.Random(int.from_bytes(hashlib.sha256(data).digest(), "big")).random()


def sigmoid(x):
    return 1 / (1 + math.exp(-max(-30, min(30, x))))


@dataclass(frozen=True)
class Observation:
    item_id: str
    correct: int
    time: int


class Environment:
    def __init__(self, seed, family, n_items=24, base_rate=0.5904815650865313):
        if family not in ("rasch", "nonlinear", "memorizer") or n_items < 4 or not 0 < base_rate < 1:
            raise ValueError("invalid world configuration")
        self.seed, self.family = seed, family
        self.base_offset = math.log(base_rate / (1 - base_rate))
        rng = random.Random(seed)
        self._difficulties = {f"q{i:03}": rng.gauss(0, 0.9) for i in range(n_items)}
        self._difficulties.update({f"fresh{i:03}": rng.gauss(0, 0.9) for i in range(12)})
        self._states = {}

    def initial(self, learner):
        if learner in self._states:
            raise ValueError("learner already initialized")
        rng = random.Random(int.from_bytes(hashlib.sha256(f"{self.seed}:{learner}".encode()).digest(), "big"))
        self._states[learner] = {"ability": rng.gauss(0, 0.8), "seen": set(), "practice": 0}

    def response(self, learner, item_id, time, *, practice=True):
        """Return outcome only; fresh probes never modify the latent learner."""
        state = self._states[learner]
        demand = self._difficulties[item_id]
        ability = state["ability"]
        if self.family == "rasch":
            p = sigmoid(ability - demand + self.base_offset)
        elif self.family == "nonlinear":
            p = 0.10 + 0.78 * sigmoid(1.55 * (ability - demand) + self.base_offset)
        else:
            p = 0.88 if item_id in state["seen"] else 0.18 + 0.28 * sigmoid(ability - demand)
        correct = int(uniform(self.seed, learner, item_id, time, "response") < p)
        if practice:
            state["seen"].add(item_id)
            if self.family != "memorizer":
                challenge = max(0.15, 1.0 - abs(ability - demand) / 4.0)
                state["ability"] += 0.035 * challenge * (1.0 if correct else 0.45)
            state["practice"] += 1
        return Observation(item_id, correct, time)

    def practice_items(self):
        return tuple(k for k in self._difficulties if k.startswith("q"))

    def assessment_items(self):
        return tuple(k for k in self._difficulties if k.startswith("fresh"))

    def assessment_probability(self, learner, item_id):
        state = self._states[learner]
        ability, demand = state["ability"], self._difficulties[item_id]
        if self.family == "rasch":
            return sigmoid(ability - demand + self.base_offset)
        if self.family == "nonlinear":
            return 0.10 + 0.78 * sigmoid(1.55 * (ability - demand) + self.base_offset)
        return 0.88 if item_id in state["seen"] else 0.18 + 0.28 * sigmoid(ability - demand)

    def evaluator_difficulties(self):
        """Offline evaluator only; never pass these to candidate algorithms."""
        return {item: self._difficulties[item] for item in self.practice_items()}
