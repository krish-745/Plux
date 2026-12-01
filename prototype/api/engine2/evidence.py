"""One event -> observations, one per skill (ARCHITECTURE.md 5.2). Replaces prototype 1's normalizer.py.

Two kinds of event:
* AnswerEvent: one question answered. Right or wrong, never a score in between. Hints, a slow answer and the
  question's tag weight lower how much it counts (w); a fast wrong answer is a random click (w = 0); only the first
  attempt is evidence.
* AggregateEvent: a total score on a paper (exam, assignment, project): the share right counts as one observation per
  skill at the paper's difficulty, weighted by the paper's weight times the skill's share of it.
Module completion is never evidence and has no event here. Pure functions.
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass, field
from datetime import datetime

from prototype.api.engine2.config import Config
from prototype.api.engine2.item_params import ItemParams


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
    source: str = "bank"
    mode: str = "M1"
    confidence: int | None = None
    family_answers: int = 0
    grader_validated: bool = False
    notebook_saved: bool = False
    legacy_weight: bool = False
    first_attempt: bool = True

    kind = "answer"

    def to_json(self) -> dict:
        return {**asdict(self), "kind": self.kind, "at": self.at.isoformat()}


@dataclass(frozen=True)
class AggregateEvent:
    event_id: str
    student_id: str
    at: datetime
    score: float  # share of the paper right, 0 to 1
    skills: dict[str, float] = field(default_factory=dict)  # skill -> its share of the paper (sums to 1)
    paper_weight: float = 1.0  # how much the whole paper counts, in answers
    difficulty: float | None = None  # the paper's median difficulty, 1 to 10; None: each skill's b_ref
    legacy_weight: bool = False

    kind = "aggregate"

    def to_json(self) -> dict:
        return {"kind": self.kind, "event_id": self.event_id, "student_id": self.student_id, "at": self.at.isoformat(),
                "score": self.score, "skills": self.skills, "paper_weight": self.paper_weight,
                "difficulty": self.difficulty, "legacy_weight": self.legacy_weight}


Event = AnswerEvent | AggregateEvent


def event_from_json(d: dict) -> Event:
    at = datetime.fromisoformat(d["at"])
    if d["kind"] == "answer":
        inputs = {key: value for key, value in d.items() if key in AnswerEvent.__dataclass_fields__}
        inputs.setdefault("legacy_weight", True)
        return AnswerEvent(**{**inputs, "at": at})
    if d["kind"] == "aggregate":
        return AggregateEvent(d["event_id"], d["student_id"], at, d["score"], d["skills"], d["paper_weight"],
                              d["difficulty"], d.get("legacy_weight", True))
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
    factors: Factors | None = None
    proof_eligible: bool = True


@dataclass(frozen=True)
class Factors:
    w_source: float = 1.0
    w_mode: float = 1.0
    hints: int = 0
    f_time: float = 1.0
    f_conf: float = 1.0
    t_skill: float = 1.0

    def weight(self, cfg: Config) -> float:
        return self.w_source * self.w_mode * cfg.hint_factor**self.hints * self.f_time * self.f_conf * self.t_skill


def time_ratio(e: AnswerEvent) -> float | None:
    if e.time_spent_s is None or not e.expected_time_s:
        return None
    return e.time_spent_s / e.expected_time_s


def answer_factors(e: AnswerEvent, cfg: Config) -> tuple[Factors, str]:
    source = {"bank": 1.0, "generated": .5, "proposed": .5, "calibrated": 1.0, "conversation": .3,
              "family": 1.0 if e.family_answers >= 10 else .5}.get(e.source, 0.0)
    mode = 1.0 if e.mode in {"M1", "M2", "M3", "M4", "M10", "M11"} else 0.0
    if e.mode in {"M5", "M6", "M7", "M8"}:
        mode = .6 if e.grader_validated else .3
    if e.mode == "M9":
        mode = .5
    r = time_ratio(e)
    time = 1.0
    note = "hints" if e.hints else ""
    if r is not None and r > cfg.slow_ratio:
        penalty = cfg.slow_gamma * (r - cfg.slow_ratio)
        time = max(cfg.time_factor_floor, math.exp(-penalty) if e.legacy_weight else 1.0 - penalty)
    if r is not None and r < cfg.rapid_ratio and not e.correct:
        time, note = 0.0, "rapid guess"
    if e.attempt > 1:
        time, note = 0.0, "retry"
    if not e.correct and e.confidence == 3 and time > 0 and source * mode > 0:
        note = "misconception"
    return Factors(source, mode, max(0, e.hints), time, .6 if e.correct and e.confidence == 1 else 1.0), note


def answer_weight(e: AnswerEvent, cfg: Config) -> tuple[float, str]:
    """How much one answer counts before the tag weight, and why it is less than 1."""
    factors, note = answer_factors(e, cfg)
    return factors.weight(cfg), note


def from_answer(e: AnswerEvent, item: ItemParams, tags: dict[str, float], cfg: Config) -> list[Observation]:
    """`tags`: the question's skills (canonical ids) and their tests weights."""
    factors, note = answer_factors(e, cfg)
    eligible = not e.notebook_saved and e.source in {"bank", "calibrated", "family"}
    eligible = eligible and (factors.w_mode == 1 or e.grader_validated and factors.w_mode == .6)
    r = time_ratio(e)
    slow = r is not None and r > cfg.slow_ratio
    fast = r is not None and r < cfg.fast_ratio
    rows = []
    for skill, share in sorted(tags.items()):
        if share <= 0:
            continue
        scaled = Factors(factors.w_source, factors.w_mode, factors.hints, factors.f_time, factors.f_conf, share)
        w = scaled.weight(cfg)
        rows.append(Observation(skill, float(e.correct), w, item.a, item.b, item.c, e.question_id,
                                memory_event=w > 0, passed=e.correct and w > 0 and eligible and e.first_attempt,
                                hinted_or_slow=e.hints > 0 or slow, fast=fast, note=note, factors=scaled,
                                proof_eligible=eligible))
    return rows


def from_aggregate(e: AggregateEvent, b_of_skill: dict[str, float], c: float, cfg: Config) -> list[Observation]:
    """`b_of_skill`: each skill's b_ref, used when the paper gives no difficulty."""
    y = min(max(e.score, 0.0), 1.0)
    out = []
    for skill, share in sorted(e.skills.items()):
        if share <= 0:
            continue
        b = (e.difficulty - cfg.diff_mid) / cfg.diff_scale if e.difficulty is not None else b_of_skill[skill]
        out.append(Observation(skill, y, e.paper_weight * share, cfg.a_default, b, c, None, memory_event=False,
                               passed=False, hinted_or_slow=False, fast=False, note="total score",
                               factors=Factors(w_source=e.paper_weight, t_skill=share),
                               proof_eligible=e.legacy_weight))
    return out
