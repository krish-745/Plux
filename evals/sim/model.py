"""The student simulator (X00). Plays one synthetic student from evals/students/hidden/<id>.yaml.

Deliberately unlike every strategy T010 tests, so none wins by sharing the simulator's model:
- answers: probit with a guessing floor and a slip rate (not Elo, not logistic IRT, not BKT);
- forgetting: exponential decay toward a retained floor (not FSRS, not half-life regression);
- misconceptions: a trap item gets the same wrong answer until corrected N times (N >= 2);
- hints: asked more at low mastery; a hinted attempt succeeds more often.

Time is a simulated clock in days, passed in by the caller. Nothing reads wall time.
The model is frozen for T010 once 2026-11-17 experiments start: change it only with a new version.
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass, field

VERSION = "sim-1"
GUESS = 0.2        # chance of a lucky right answer on a closed item
SLIP = 0.05        # chance of a careless miss
SPREAD = 0.15      # probit spread: how sharply mastery vs difficulty decides the answer
HINT_BOOST = 0.3   # a hint closes this share of the gap to certainty
TRAP_WRONG = 0.85  # chance a held misconception produces its wrong answer


def phi(x: float) -> float:
    return 0.5 * (1 + math.erf(x / math.sqrt(2)))


def p_correct(mastery: float, difficulty: float, hinted: bool = False) -> float:
    """Both on 0..1. See README for the mapping to the engine's Elo scale."""
    p = GUESS + (1 - GUESS - SLIP) * phi((mastery - difficulty) / SPREAD)
    return p + HINT_BOOST * (1 - SLIP - p) if hinted else p


def to_elo(x: float) -> float:
    """0..1 (mastery or difficulty) to the engine's Elo scale centred on 0 (wbs/5.1 engine/diagnose.py)."""
    x = min(max(x, 0.01), 0.99)
    return math.log(x / (1 - x))


def from_elo(e: float) -> float:
    return 1 / (1 + math.exp(-e))


@dataclass(frozen=True)
class Item:
    id: str
    card: str
    difficulty: float  # 0..1
    trap: bool = False  # targets a common misconception


@dataclass(frozen=True)
class Attempt:
    item_id: str
    card: str
    day: float
    correct: bool
    hinted: bool
    confidence: float  # self-reported, 0..1
    misconception: bool  # the wrong answer came from a held misconception


@dataclass
class SimStudent:
    id: str
    mastery: dict[str, float]
    half_life_days: float
    retained_floor: float
    learning_rate: float
    hint_propensity: float
    claim_bias: float
    misconceptions: dict[str, int]  # card -> corrections still needed
    seed: str
    last_day: dict[str, float] = field(default_factory=dict)
    rng: random.Random = field(init=False)

    def __post_init__(self):
        self.rng = random.Random(self.seed)

    @classmethod
    def from_hidden(cls, hidden: dict, run_seed: int = 0) -> "SimStudent":
        s = hidden["sim"]
        return cls(id=hidden["id"], mastery=dict(hidden["mastery"]), half_life_days=s["half_life_days"],
                   retained_floor=s["retained_floor"], learning_rate=s["learning_rate"],
                   hint_propensity=s["hint_propensity"], claim_bias=hidden["claim_bias"],
                   misconceptions=dict(s["misconceptions"]), seed=f"{VERSION}-{hidden['id']}-{run_seed}")

    # ---- state over time

    def effective(self, card: str, day: float) -> float:
        """Mastery after forgetting since the card was last practised."""
        m = self.mastery[card]
        last = self.last_day.get(card)
        if last is None or day <= last:
            return m
        floor = m * self.retained_floor
        return floor + (m - floor) * 0.5 ** ((day - last) / self.half_life_days)

    def _practise(self, card: str, day: float, correct: bool):
        m = self.effective(card, day)
        gain = self.learning_rate * (1 - m) * (1.0 if correct else 0.4)
        self.mastery[card] = min(0.99, m + gain)
        self.last_day[card] = day

    # ---- what the app sees

    def answer(self, item: Item, day: float, allow_hint: bool = True) -> Attempt:
        m = self.effective(item.card, day)
        hinted = allow_hint and self.rng.random() < self.hint_propensity * (1 - m)
        held = item.trap and self.misconceptions.get(item.card, 0) > 0
        if held and self.rng.random() < TRAP_WRONG:
            correct, from_misc = False, True
        else:
            correct, from_misc = self.rng.random() < p_correct(m, item.difficulty, hinted), False
        conf = min(1.0, max(0.0, m + self.claim_bias + self.rng.gauss(0, 0.08)))
        self._practise(item.card, day, correct)
        return Attempt(item.id, item.card, day, correct, hinted, round(conf, 3), from_misc)

    def correct_misconception(self, card: str):
        """The app explains the error once. One correction is never enough (needs 2 to 4)."""
        if self.misconceptions.get(card, 0) > 0:
            self.misconceptions[card] -= 1

    def claim(self, card: str) -> float:
        """Self-reported level, 0..1, before any check."""
        return min(1.0, max(0.0, self.mastery[card] + self.claim_bias + self.rng.gauss(0, 0.08)))
