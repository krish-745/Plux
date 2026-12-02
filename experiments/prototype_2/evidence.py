"""One event -> observations, one per skill (ARCHITECTURE.md 5.2). Replaces prototype 1's normalizer.py.

Two kinds of event:
* AnswerEvent: one question answered, or "I haven't covered this" (a miss at full weight, guessing floor 0).
  Right or wrong, never a score in between. Hints, a slow answer and the
  question's tag weight lower how much it counts (w); a fast wrong answer is a random click (w = 0); only the first
  attempt is evidence.
* AggregateEvent: a total score on a paper (exam, assignment, project): the share right counts as one observation per
  skill at the paper's difficulty, weighted by the paper's weight times the skill's share of it.
Module completion is never evidence and has no event here. Pure functions.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from datetime import datetime

from experiments.prototype_2.config import Config
from experiments.prototype_2.item_params import ItemParams

CONTEXTS = ("practice", "onboarding")


@dataclass(frozen=True)
class AnswerEvent:
    event_id: str
    student_id: str
    question_id: str
    correct: bool
    at: datetime  # timezone-aware
    hints: int = 0
    attempt: int = 1
    time_spent_s: float | None = None
    expected_time_s: float | None = None
    not_covered: bool = False  # "I haven't covered this": a miss at full weight with no guessing (ONBOARDING.md 3)
    context: str = "practice"  # practice | onboarding: only onboarding answers spread (ONBOARDING.md 6.1)

    kind = "answer"

    def __post_init__(self) -> None:
        if self.not_covered and self.correct:
            raise ValueError("an answer marked 'I haven't covered this' cannot be right")
        if self.context not in CONTEXTS:
            raise ValueError(f"context must be one of {CONTEXTS}")

    def to_json(self) -> dict:
        return {"kind": self.kind, "event_id": self.event_id, "student_id": self.student_id,
                "question_id": self.question_id, "correct": self.correct, "at": self.at.isoformat(),
                "hints": self.hints, "attempt": self.attempt, "time_spent_s": self.time_spent_s,
                "expected_time_s": self.expected_time_s, "not_covered": self.not_covered, "context": self.context}


@dataclass(frozen=True)
class AggregateEvent:
    event_id: str
    student_id: str
    at: datetime
    score: float  # share of the paper right, 0 to 1
    skills: dict[str, float] = field(default_factory=dict)  # skill -> its share of the paper (sums to 1)
    paper_weight: float = 1.0  # how much the whole paper counts, in answers
    difficulty: float | None = None  # the paper's median difficulty, 1 to 10; None: each skill's b_ref

    kind = "aggregate"

    def to_json(self) -> dict:
        return {"kind": self.kind, "event_id": self.event_id, "student_id": self.student_id, "at": self.at.isoformat(),
                "score": self.score, "skills": self.skills, "paper_weight": self.paper_weight,
                "difficulty": self.difficulty}


Event = AnswerEvent | AggregateEvent


def event_from_json(d: dict) -> Event:
    at = datetime.fromisoformat(d["at"])
    if d["kind"] == "answer":
        return AnswerEvent(d["event_id"], d["student_id"], d["question_id"], d["correct"], at, d["hints"], d["attempt"],
                           d["time_spent_s"], d["expected_time_s"], d.get("not_covered", False),
                           d.get("context", "practice"))
    if d["kind"] == "aggregate":
        return AggregateEvent(d["event_id"], d["student_id"], at, d["score"], d["skills"], d["paper_weight"],
                              d["difficulty"])
    raise ValueError(f"unknown event kind {d['kind']!r}")


@dataclass(frozen=True)
class Observation:
    skill_id: str
    y: float
    w: float
    a: float
    b: float
    c: float
    question_id: str | None
    memory_event: bool  # may count as an FSRS review (single answers only, first attempt, w > 0)
    passed: bool  # a right answer on a question (CARD-09 counts these); False for totals
    hinted_or_slow: bool
    fast: bool
    note: str = ""


def time_ratio(e: AnswerEvent) -> float | None:
    if e.time_spent_s is None or not e.expected_time_s:
        return None
    return e.time_spent_s / e.expected_time_s


def answer_weight(e: AnswerEvent, cfg: Config) -> tuple[float, str]:
    """How much one answer counts before the tag weight, and why it is less than 1."""
    if e.attempt > 1:
        return 0.0, "retry"
    if e.not_covered:
        return 1.0, "not covered"  # full weight: time and hints say nothing about a skill not yet met
    r = time_ratio(e)
    if r is not None and r < cfg.rapid_ratio and not e.correct:
        return 0.0, "rapid guess"
    w = cfg.hint_factor ** max(0, e.hints)
    if r is not None and r > cfg.slow_ratio:
        w *= max(cfg.time_factor_floor, math.exp(-cfg.slow_gamma * (r - cfg.slow_ratio)))
    return w, "hints" if e.hints else ""


def from_answer(e: AnswerEvent, item: ItemParams, tags: dict[str, float], cfg: Config) -> list[Observation]:
    """`tags`: the question's skills (canonical ids) and their tests weights."""
    w0, note = answer_weight(e, cfg)
    r = time_ratio(e)
    slow = r is not None and r > cfg.slow_ratio
    fast = r is not None and r < cfg.fast_ratio
    c = 0.0 if e.not_covered else item.c  # no guessing on a question the student chose not to try
    return [Observation(skill, 1.0 if e.correct else 0.0, w0 * tw, item.a, item.b, c, e.question_id,
                        memory_event=w0 > 0, passed=e.correct and w0 > 0,
                        hinted_or_slow=(e.hints > 0 or slow) and not e.not_covered,
                        fast=fast, note=note)
            for skill, tw in sorted(tags.items()) if tw > 0]


def from_aggregate(e: AggregateEvent, b_of_skill: dict[str, float], c: float, cfg: Config) -> list[Observation]:
    """`b_of_skill`: each skill's b_ref, used when the paper gives no difficulty."""
    y = min(max(e.score, 0.0), 1.0)
    out = []
    for skill, share in sorted(e.skills.items()):
        if share <= 0:
            continue
        b = (e.difficulty - cfg.diff_mid) / cfg.diff_scale if e.difficulty is not None else b_of_skill[skill]
        out.append(Observation(skill, y, e.paper_weight * share, cfg.a_default, b, c, None, memory_event=False,
                               passed=False, hinted_or_slow=False, fast=False, note="total score"))
    return out
