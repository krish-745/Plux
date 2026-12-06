"""One event -> observations, one per skill (ARCHITECTURE.md 5.2). Replaces prototype 1's normalizer.py.

Two kinds of event:
* AnswerEvent: one question answered, or "I haven't covered this" (a miss at full weight, guessing floor 0).
  Right or wrong, never a score in between. Hints, a slow answer and the
  question's tag weight lower how much it counts (w). Retries count less for ability and separately from recall.
* AggregateEvent: a total score on a paper (exam, assignment, project): the share right counts as one observation per
  skill at the paper's difficulty, weighted by the paper's weight times the skill's share of it.
Module completion is never evidence and has no event here. Pure functions.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from datetime import datetime

from experiments.core_loop_final.planner.config import Config
from experiments.core_loop_final.planner.item_params import ItemParams

CONTEXTS = ("practice", "onboarding")


@dataclass(frozen=True)
class Hint:
    at: datetime
    kind: str = "nudge"  # nudge | step

    def __post_init__(self):
        if self.at.tzinfo is None or self.kind not in ("nudge", "step"):
            raise ValueError("a hint needs a timezone-aware timestamp and kind nudge or step")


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
    session_id: str | None = None
    hint_events: tuple[Hint, ...] = ()
    revealed_at: datetime | None = None

    kind = "answer"

    def __post_init__(self) -> None:
        if self.not_covered and self.correct:
            raise ValueError("an answer marked 'I haven't covered this' cannot be right")
        if self.context not in CONTEXTS:
            raise ValueError(f"context must be one of {CONTEXTS}")
        if self.attempt < 1 or self.hints < 0:
            raise ValueError("attempt starts at 1 and hints must be nonnegative")
        if self.revealed_at is not None and self.revealed_at.tzinfo is None:
            raise ValueError("reveal time must be timezone-aware")

    def to_json(self) -> dict:
        return {"kind": self.kind, "event_id": self.event_id, "student_id": self.student_id,
                "question_id": self.question_id, "correct": self.correct, "at": self.at.isoformat(),
                "hints": self.hints, "attempt": self.attempt, "time_spent_s": self.time_spent_s,
                "expected_time_s": self.expected_time_s, "not_covered": self.not_covered, "context": self.context,
                "session_id": self.session_id,
                "hint_events": [{"at": h.at.isoformat(), "kind": h.kind} for h in self.hint_events],
                "revealed_at": self.revealed_at.isoformat() if self.revealed_at else None}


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
                           d.get("context", "practice"), d.get("session_id"),
                           tuple(Hint(datetime.fromisoformat(h["at"]), h["kind"]) for h in d.get("hint_events", ())),
                           datetime.fromisoformat(d["revealed_at"]) if d.get("revealed_at") else None)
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
    memory_event: bool  # independent recall eligible for a memory review
    passed: bool  # a right answer on a question (CARD-09 counts these); False for totals
    hinted_or_slow: bool
    fast: bool
    note: str = ""
    assisted_success: bool = False
    session_id: str | None = None


def time_ratio(e: AnswerEvent) -> float | None:
    if e.time_spent_s is None or not e.expected_time_s:
        return None
    return e.time_spent_s / e.expected_time_s


def help_used(e: AnswerEvent) -> tuple[int, int, bool]:
    """Hints and reveals observed before submission. A timed receipt takes precedence over a legacy hint count."""
    kinds = [h.kind for h in e.hint_events if h.at <= e.at]
    nudges = kinds.count("nudge") if e.hint_events else e.hints
    return nudges, kinds.count("step"), e.revealed_at is not None and e.revealed_at <= e.at


def answer_weight(e: AnswerEvent, cfg: Config, fmt: str = "numeric") -> tuple[float, str]:
    """How much one answer counts before the tag weight, and why it is less than 1."""
    if e.attempt > 1 and not cfg.attempt_evidence:
        return 0.0, "retry"
    nudges, steps, revealed = help_used(e) if cfg.attempt_evidence else (e.hints, 0, False)
    if revealed:
        return 0.0, "solution revealed"
    if e.not_covered:
        return 1.0, "not covered"  # full weight: time and hints say nothing about a skill not yet met
    r = time_ratio(e)
    if r is not None and r < cfg.rapid_ratio and not e.correct:
        return 0.0, "rapid guess"
    w = cfg.hint_factor ** nudges * cfg.step_hint_factor ** steps
    if e.attempt > 1:
        w *= cfg.retry_weight * cfg.retry_decay ** (e.attempt - 2)
        if fmt in ("mcq", "msq"):
            w *= cfg.choice_retry_factor
    if r is not None and r > cfg.slow_ratio:
        w *= max(cfg.time_factor_floor, math.exp(-cfg.slow_gamma * (r - cfg.slow_ratio)))
    return w, "retry" if e.attempt > 1 else "hints" if nudges or steps else ""


def from_answer(e: AnswerEvent, item: ItemParams, tags: dict[str, float], cfg: Config) -> list[Observation]:
    """`tags`: the question's skills (canonical ids) and their tests weights."""
    w0, note = answer_weight(e, cfg, item.format)
    r = time_ratio(e)
    slow = r is not None and r > cfg.slow_ratio
    fast = r is not None and r < cfg.fast_ratio
    c = 0.0 if e.not_covered else item.c  # no guessing on a question the student chose not to try
    helped = (any(help_used(e)) if cfg.attempt_evidence else e.hints > 0) and not e.not_covered
    aided = cfg.attempt_evidence and (helped or e.attempt > 1)
    recall = w0 > 0 and not aided
    return [Observation(skill, 1.0 if e.correct else 0.0, w0 * tw, item.a, item.b, c, e.question_id,
                        memory_event=recall, passed=e.correct and recall,
                        hinted_or_slow=(helped or slow) and not e.not_covered,
                        fast=fast, note=note, assisted_success=aided and e.correct, session_id=e.session_id)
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
