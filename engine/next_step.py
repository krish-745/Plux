"""next_step(student, minutes): one step. Fixed rule from D009 section 4:
review due > struggling prerequisite > lead journey's next core card.
"""

from __future__ import annotations

from engine.cards import CardMap, card_state
from engine.types import CardState, Step, StudentSnapshot

MIN_MINUTES = 5
REVIEW_MINUTES = 10
STEP_MINUTES = 20


def next_step(student: StudentSnapshot, minutes: int, cmap: CardMap) -> Step:
    if minutes < MIN_MINUTES:
        return Step("none", None, 0, "free", "too_short", facts={"minutes": str(minutes)})
    states = {cid: card_state(c, student.evidence, review_due=_due(student, cid)) for cid, c in cmap.cards.items()}

    due = sorted((student.reviews_due[cid], cid) for cid, s in states.items()
                 if s.proof == "review_due" and cid in student.reviews_due)
    if due:
        cid = due[0][1]
        return Step("review", cid, min(minutes, REVIEW_MINUTES), "free", "review_due",
                    leaves=tuple(sorted(cmap.cards[cid].leaves)), facts={"due": due[0][0].date().isoformat()})

    target = _next_core(student, cmap, states)
    if target is None:
        return Step("none", None, 0, "free", "journey_done")

    blocker = _struggling_prereq(target, cmap, states)
    if blocker is not None:
        s = states[blocker]
        return Step("unblock", blocker, min(minutes, STEP_MINUTES), "guided", "struggling_prerequisite",
                    leaves=s.failing_leaves or tuple(sorted(cmap.cards[blocker].leaves)),
                    facts={"blocks": target})

    target = _deepest_unproven_prereq(target, cmap, states)
    return _work_on(target, minutes, cmap, states[target])


def _due(student: StudentSnapshot, cid: str) -> bool:
    return cid in student.reviews_due and student.reviews_due[cid] <= student.now


def _lead(student: StudentSnapshot) -> str | None:
    leads = [j.id for j in student.journeys if j.lead]
    return leads[0] if leads else (student.journeys[0].id if student.journeys else None)


def _next_core(student: StudentSnapshot, cmap: CardMap, states: dict[str, CardState]) -> str | None:
    jid = _lead(student)
    if jid is None:
        return None
    for card, m in cmap.journey(jid):
        if m.weight == "core" and states[card.id].proof not in ("proven", "review_due"):
            return card.id
    return None


def _ancestors(cid: str, cmap: CardMap) -> list[str]:
    out, stack, seen = [], list(sorted(cmap.card_requires.get(cid, ()))), {cid}
    while stack:
        c = stack.pop(0)
        if c in seen:
            continue
        seen.add(c)
        out.append(c)
        stack.extend(sorted(cmap.card_requires.get(c, ())))
    return out


def _struggling_prereq(target: str, cmap: CardMap, states: dict[str, CardState]) -> str | None:
    for c in [target, *_ancestors(target, cmap)]:
        if states[c].struggling:
            return c
    return None


def _deepest_unproven_prereq(target: str, cmap: CardMap, states: dict[str, CardState]) -> str:
    """Never send a student to a card whose prerequisite card hasn't been started."""
    current, seen = target, {target}
    while True:
        open_reqs = sorted(c for c in cmap.card_requires.get(current, ())
                           if states[c].proof in ("not_started", "you_said_so") and c not in seen)
        if not open_reqs:
            return current
        current = open_reqs[0]
        seen.add(current)


def _work_on(cid: str, minutes: int, cmap: CardMap, s: CardState) -> Step:
    card = cmap.cards[cid]
    leaves = tuple(sorted(card.leaves))
    m = min(minutes, STEP_MINUTES)
    if card.outside:
        return Step("outside", cid, m, "free", "outside_card", leaves=leaves)
    if s.test_out_offered:
        return Step("test_out", cid, min(minutes, REVIEW_MINUTES), "free", "claim_or_grade_untested", leaves=leaves)
    if s.proof == "not_started":
        return Step("learn", cid, m, "guided", "next_core_card", leaves=leaves)
    return Step("practise", cid, m, "free", "below_bar", leaves=s.failing_leaves or leaves)
