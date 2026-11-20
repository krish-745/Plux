"""The engine's records (D009 section 4). Plain frozen data: no database, no LLM, no clock.

The card map follows the T007 proposal (ops/decisions/D010-cards-and-engine-interfaces.md):
a card groups leaf skills from the graph, evidence is recorded per leaf, and the bar sits on the card.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Literal

Strength = Literal["strong", "medium", "weak"]
Weight = Literal["core", "support", "stretch"]
ProofState = Literal["not_started", "you_said_so", "practising", "proven", "review_due"]
StepKind = Literal["review", "unblock", "learn", "test_out", "practise", "outside", "none"]
Support = Literal["guided", "free"]
DiagnoseMode = Literal["test_out", "placement", "gaps"]

OUTSIDE_PREFIX = "card:"  # a card with no graph leaves gets one synthetic leaf, so evidence is always per leaf


@dataclass(frozen=True)
class Membership:
    """How one card sits in one journey. The same card can be core in one journey and support in another."""

    journey_id: str
    branch: str
    weight: Weight
    order: int  # position in the journey, branch by branch (docs/product.md Appendix A)


@dataclass(frozen=True)
class Bar:
    """What proves the card. `default` is docs/product.md 8.1: two strong passes on different items,
    at least one an unseen variant done alone. Other kinds are graded elsewhere and arrive as strong evidence
    on the card's own leaf."""

    kind: Literal["default", "timed_set", "rubric", "milestone"] = "default"
    text: str = "Two strong passes on different items, one an unseen variant done alone"
    min_strong: int = 2


@dataclass(frozen=True)
class CardDef:
    id: str
    name: str
    topics: tuple[str, ...]  # graph topic or leaf ids as written in the card map; empty for outside cards
    leaves: frozenset[str]  # expanded leaf skills; {"card:<id>"} for outside cards
    journeys: tuple[Membership, ...]
    bar: Bar = Bar()

    @property
    def outside(self) -> bool:
        return not self.topics


@dataclass(frozen=True)
class Evidence:
    """One recorded fact about what the student did (docs/product.md vocabulary). Always on a leaf."""

    id: str
    leaf: str
    passed: bool
    strength: Strength
    at: datetime
    item_id: str | None = None
    unseen: bool = False  # an item variant the student had not seen
    alone: bool = False  # no hint, no walk-through
    kind: Literal["check", "claim", "grade", "review", "milestone"] = "check"


@dataclass(frozen=True)
class CardState:
    card_id: str
    proof: ProofState
    value: float  # contribution to readiness (docs/product.md 8.1 table)
    leaves_seen: int  # leaves with any assessed evidence
    leaves_total: int
    failing_leaves: tuple[str, ...]  # latest assessed evidence on the leaf is a fail
    struggling: bool  # 2 of the last 3 assessed attempts on the card failed
    test_out_offered: bool


@dataclass(frozen=True)
class Journey:
    id: str
    lead: bool = False


@dataclass(frozen=True)
class StudentSnapshot:
    """Everything next_step needs, read by the caller. The engine never reads the store itself."""

    student_id: str
    journeys: tuple[Journey, ...]
    evidence: tuple[Evidence, ...]
    reviews_due: dict[str, datetime] = field(default_factory=dict)  # card -> due (schedule_review's output)
    now: datetime = datetime(2026, 11, 11)


@dataclass(frozen=True)
class Step:
    kind: StepKind
    card_id: str | None
    minutes: int
    support: Support
    reason: str  # a code; the Professor writes the sentence from `facts` (claim-checked)
    leaves: tuple[str, ...] = ()
    facts: dict[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class Item:
    id: str
    tests: dict[str, float]  # leaf -> weight, weights sum to 1 (kg question `tests`)
    difficulty: float  # Elo scale, 0 = average; D2 estimates it, Elo refines it


@dataclass(frozen=True)
class Answer:
    item_id: str
    correct: bool
    hinted: bool = False


@dataclass(frozen=True)
class Diagnosis:
    card_id: str
    mode: DiagnoseMode
    ability: dict[str, float]  # leaf -> Elo ability
    asked: int
    next_item: str | None  # None means stop
    stop: Literal["proven", "clear", "limit", "bank_empty"] | None
    proven: bool  # test-out passed: the caller records strong evidence and the card is Proven
