"""R-020 rapid fire: a 3 to 8 question check on the goal's top-weight skills, started from the student's claims,
stopped when one more answer would not change week one. All choices are code; no model, no network, no randomness.

Week one is proxied by the K skills with the most "need" = goal weight x chance the student can't yet do it. After each
answer the check asks: for the best next question, would a right answer and a wrong answer leave the same K skills?
If yes (and 3 questions are in), it stops. It never grades belief itself: answers go to the engine's evidence log as
`diagnostic_quiz` events (loop_router), so the proof rule (fast-K bar + Elo) stays the only thing that can say Proven.
Because of that, a claimed skill's card shows "untested" or "Beginner" here, never Intermediate.

Numbers are proposals (as diagnostic.py's): MIN 3 and MAX 8 are the row's; WEEK_K 5 and the claim bonus are not tuned.
"""

from __future__ import annotations

from dataclasses import dataclass

from prototype.api import diagnostic as D

MIN_Q = 3
MAX_Q = 8
WEEK_K = 5
CLAIM_BONUS = 0.25  # a strong claim on a heavy skill is where an overclaim would hurt week one most
MIN_WEIGHT = 0.7
POOL = 40  # candidate skills kept (heaviest first); the rest never get asked in 8 questions anyway
Answer = tuple[D.Item, bool, bool]  # item, correct, dont_know


@dataclass(frozen=True)
class Cand:
    micro: str
    weight: float
    items: list
    claim: float | None = None  # 0..1 from the student's own claim (profile.self_declared_skills); None: said nothing


@dataclass(frozen=True)
class Decision:
    done: bool
    item: D.Item | None
    reason: str  # why this question, or why we stopped
    asked: int = 0


def basis(claim: float | None) -> str:
    if claim is None or claim <= 0:
        return "none"
    return "comfortable" if claim >= 0.7 else "a_little"


def _on(answers: list[Answer], micro: str) -> list[Answer]:
    return [a for a in answers if a[0].micro == micro]


def p_known(c: Cand, answers: list[Answer]) -> float:
    return D.solve_chance(D.posterior(basis(c.claim), _on(answers, c.micro)))


def week_one(cands: list[Cand], answers: list[Answer], k: int = WEEK_K) -> tuple[str, ...]:
    need = sorted(cands, key=lambda c: (-c.weight * (1.0 - p_known(c, answers)), c.micro))
    return tuple(sorted(c.micro for c in need[:k]))


def card_status(claim: float | None, answers_on_topic: list[Answer]) -> str:
    """What a claimed skill's card may say after the check. Never Intermediate: that is the proof rule's word."""
    return "untested" if not answers_on_topic else "Beginner"


def pool(cands: list[Cand]) -> list[Cand]:
    keep = [c for c in cands if c.items and c.weight >= MIN_WEIGHT]
    return sorted(keep, key=lambda c: (-c.weight, -(c.claim or 0.0), c.micro))[:POOL]


def _best_item(c: Cand, answers: list[Answer], seed: str) -> D.Item | None:
    sub = D.Subject(code=c.micro, name=c.micro, basis=basis(c.claim), items=list(c.items))
    return D.next_item(sub, _on(answers, c.micro), seed)


def _priority(c: Cand, answers: list[Answer]) -> float:
    p = p_known(c, answers)
    return c.weight * (p * (1.0 - p) + (CLAIM_BONUS if (c.claim or 0) >= 0.7 else 0.0))


def decide(cands: list[Cand], answers: list[Answer], seed: str) -> Decision:
    n = len(answers)
    if n >= MAX_Q:
        return Decision(True, None, "cap", n)
    cs = pool(cands)
    asked = {a[0].micro for a in answers}
    fresh = [c for c in cs if c.micro not in asked]
    if not fresh:
        return Decision(True, None, "no_more_questions", n)
    best = min(fresh, key=lambda c: (-round(_priority(c, answers), 6), c.micro))
    item = _best_item(best, answers, seed)
    if item is None:
        return Decision(True, None, "no_more_questions", n)
    if n >= MIN_Q:
        same = {week_one(cs, answers + [(item, ok, False)]) for ok in (True, False)}
        if same == {week_one(cs, answers)}:
            return Decision(True, None, "settled", n)
    why = "you said you are comfortable with it" if (best.claim or 0) >= 0.7 else "it weighs a lot for your goal"
    return Decision(False, item, why, n)
