"""Independent toy environments for controlled study, version 1.

These are hand-specified, uncalibrated stress environments, not models of real
students. They do not establish learning effects or simulator fidelity. In
particular they are not the empirical replay, expert-reviewed procedural agent,
or full benchmark described in plan section 18. Policies receive Observation
only; Truth is returned separately for an evaluator and must not be shared.
Randomness is keyed by seed, learner, item, opportunity and noise type so changing
one draw does not shift unrelated draws. Opportunity IDs must be assigned by the
experiment independently of policy choices for paired comparisons.
"""

import copy
from collections.abc import Mapping
from dataclasses import dataclass, field
from hashlib import sha256
from math import exp, isfinite, sqrt
from random import Random

VERSION = "independent-worlds-1"
LIMITATIONS = (
    "Hand-specified and uncalibrated; synthetic truth is not measured "
    "student knowledge. No empirical fidelity or causal validity is established."
)


@dataclass(frozen=True)
class Item:
    id: str
    skill: str
    family: str
    difficulty: float = 0.5
    prerequisite: str | None = None

    def __post_init__(self):
        if (
            not all((self.id, self.skill, self.family))
            or not isfinite(self.difficulty)
            or not 0 <= self.difficulty <= 1
        ):
            raise ValueError("item requires identifiers and difficulty in [0, 1]")


@dataclass(frozen=True)
class Action:
    item: Item
    time: float
    opportunity: str
    feedback: bool = True
    help: bool = False
    practice: bool = True

    def __post_init__(self):
        if not isfinite(self.time) or self.time < 0 or not self.opportunity:
            raise ValueError("action requires nonnegative finite time and an opportunity id")


@dataclass(frozen=True)
class Observation:
    learner: str
    item: str
    skill: str
    family: str
    time: float
    opportunity: str
    first_correct: bool
    help_requested: bool
    assisted_correct: bool | None


@dataclass(frozen=True)
class Truth:
    """Evaluator-only pre-action state and response probability."""

    learner: str
    opportunity: str
    skill_strength: float
    recall: float
    success_probability: float
    misconception: bool


@dataclass
class _Skill:
    strength: float
    misconception: bool
    last_time: float = 0.0
    repetitions: int = 0
    known_items: set = field(default_factory=set)


class World:
    """One learner; step returns (observable event, evaluator-only truth).

    A probe uses a deep clone and leaves the live trajectory untouched. A caller
    must enforce access control when storing and delivering the two outputs.
    """

    def __init__(
        self,
        family: str,
        seed: int,
        learner: str,
        skills: Mapping[str, float],
        *,
        memory: str = "power",
        learning_rate: float = 0.14,
        forgetting_rate: float = 0.04,
    ):
        if family not in ("continuous", "competency", "memorizer", "no_learning"):
            raise ValueError("unknown world family")
        if memory not in ("power", "mixture"):
            raise ValueError("unknown memory family")
        if not learner or not skills or any(not k or not isfinite(v) or not 0 <= v <= 1 for k, v in skills.items()):
            raise ValueError("skills require identifiers and strengths in [0, 1]")
        if (
            not isfinite(learning_rate)
            or not 0 <= learning_rate <= 1
            or not isfinite(forgetting_rate)
            or forgetting_rate < 0
        ):
            raise ValueError("invalid learning or forgetting rate")
        self.family, self.seed, self.learner = family, seed, learner
        self.memory, self.learning_rate, self.forgetting_rate = memory, learning_rate, forgetting_rate
        self._skills = {k: _Skill(v, v < 0.45) for k, v in skills.items()}
        self._time = 0.0
        self._opportunities = set()

    def _draw(self, opportunity, item, kind):
        # Length-prefixed representations avoid ambiguous concatenation.
        parts = (str(self.seed), self.learner, opportunity, item, kind)
        key = "".join(f"{len(p)}:{p}" for p in parts).encode()
        return Random(int.from_bytes(sha256(key).digest(), "big")).random()

    def clone(self):
        return copy.deepcopy(self)

    def probe(self, action: Action):
        """Evaluate a no-practice action on a clone, without advancing the world."""
        if action.practice:
            raise ValueError("probes must not be practice actions")
        return self.clone().step(action)

    def step(self, action: Action):
        if action.time < self._time or action.opportunity in self._opportunities:
            raise ValueError("time must be chronological and opportunity ids unique")
        item = action.item
        if item.skill not in self._skills or (item.prerequisite is not None and item.prerequisite not in self._skills):
            raise ValueError("unknown skill or prerequisite")
        s = self._skills[item.skill]
        gap = action.time - s.last_time
        rate = self.forgetting_rate / sqrt(1 + s.repetitions)
        if self.memory == "power":
            recall = (1 + rate * gap) ** -0.7
        else:
            recall = 0.45 * exp(-rate * gap * 3) + 0.55 * exp(-rate * gap / 5)
        effective = s.strength * recall
        prereq = self._skills[item.prerequisite].strength if item.prerequisite else 1.0
        if self.family == "competency":
            # Two required operations with a persistent misconception penalty.
            p = (0.2 + 0.75 * effective) * (0.45 + 0.5 * prereq)
            p *= 0.55 if s.misconception else 1.0
            p *= 1 - 0.55 * item.difficulty
        elif self.family == "memorizer":
            p = 0.9 * recall if item.id in s.known_items else 0.15 + 0.15 * effective
        else:
            # Smooth non-logistic response with guessing and lapse floors.
            margin = effective * (0.4 + 0.6 * prereq) - item.difficulty
            p = 0.08 + 0.84 * (0.5 + margin / (2 * (1 + abs(margin))))
        p = max(0.01, min(0.99, p))
        correct = self._draw(action.opportunity, item.id, "first") < p
        assisted = (correct or self._draw(action.opportunity, item.id, "help") < 0.7) if action.help else None
        observation = Observation(
            self.learner,
            item.id,
            item.skill,
            item.family,
            action.time,
            action.opportunity,
            correct,
            action.help,
            assisted,
        )
        truth = Truth(self.learner, action.opportunity, s.strength, recall, p, s.misconception)
        if action.practice:
            if self.family == "memorizer":
                s.known_items.add(item.id)
            elif self.family != "no_learning":
                gain = self.learning_rate * (1 - s.strength) * (0.35 + 0.65 * prereq)
                gain *= 1.0 if action.feedback else 0.35
                s.strength = min(1.0, s.strength + gain)
                if s.misconception and action.feedback and self._draw(action.opportunity, item.id, "repair") < gain:
                    s.misconception = False
            if self.family != "no_learning":
                s.last_time = action.time
                s.repetitions += 1
        self._time = action.time
        self._opportunities.add(action.opportunity)
        return observation, truth
