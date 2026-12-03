"""diagnose(card): one step of an adaptive check. The caller loops: ask `next_item`, append the answer, call again.

Default strategy is Elo-adaptive (D009 EXP A3; T010 may swap it without changing this signature).
Limits come from docs/product.md 8.1 and 8.6: test-out is three items of rising difficulty, placement is at most
three, "find my gaps" stops by 12.
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence

from engine.types import Answer, CardDef, DiagnoseMode, Diagnosis, Item

K = 0.4  # Elo step
HINT_CREDIT = 0.5  # a hinted correct answer counts half
LIMITS: dict[str, int] = {"test_out": 3, "placement": 3, "gaps": 12}


def p_correct(ability: float, difficulty: float) -> float:
    return 1.0 / (1.0 + math.exp(-(ability - difficulty)))


def diagnose(card: CardDef, answers: Sequence[Answer], bank: Mapping[str, Item], mode: DiagnoseMode = "gaps",
             prior: Mapping[str, float] | None = None) -> Diagnosis:
    items = {i.id: i for i in bank.values() if set(i.tests) & card.leaves}
    ability = {leaf: (prior or {}).get(leaf, 0.0) for leaf in sorted(card.leaves)}
    seen: dict[str, int] = dict.fromkeys(ability, 0)
    for a in answers:
        item = items.get(a.item_id)
        if item is None:
            raise ValueError(f"{a.item_id} does not test card {card.id}")
        score = (HINT_CREDIT if a.hinted else 1.0) if a.correct else 0.0
        for leaf, w in item.tests.items():
            if leaf in ability:
                ability[leaf] += K * w * (score - p_correct(ability[leaf], item.difficulty))
                seen[leaf] += 1
    ability = {k: round(v, 6) for k, v in ability.items()}
    asked = len(answers)
    proven = mode == "test_out" and asked == LIMITS["test_out"] and all(a.correct and not a.hinted for a in answers)

    stop = None
    if proven:
        stop = "proven"
    elif mode == "test_out" and answers and not answers[-1].correct:
        stop = "clear"  # a miss ends a test-out; the card goes to learning
    elif asked >= LIMITS[mode]:
        stop = "limit"
    elif mode == "gaps" and asked >= 4 and all(n >= 2 for n in seen.values()):
        stop = "clear"
    nxt = None if stop else _pick(items, answers, ability, seen, mode)
    if stop is None and nxt is None:
        stop = "bank_empty"
    return Diagnosis(card.id, mode, ability, asked, nxt, stop, proven)


def _pick(items: Mapping[str, Item], answers: Sequence[Answer], ability: Mapping[str, float],
          seen: Mapping[str, int], mode: DiagnoseMode) -> str | None:
    asked = {a.item_id for a in answers}
    left = [i for i in items.values() if i.id not in asked]
    if not left:
        return None
    if mode == "test_out":  # rising difficulty: the next harder item than the last one asked
        last = max((items[a].difficulty for a in asked), default=-math.inf)
        harder = sorted((i for i in left if i.difficulty > last), key=lambda i: (i.difficulty, i.id))
        return harder[0].id if harder else None

    def score(i: Item) -> tuple[float, float, str]:
        # least-seen leaf first, then most informative (p closest to 0.5), then id for a stable order
        cover = min(seen.get(leaf, 0) for leaf in i.tests if leaf in ability)
        info = sum(w * abs(p_correct(ability[leaf], i.difficulty) - 0.5)
                   for leaf, w in i.tests.items() if leaf in ability)
        return (cover, info, i.id)

    return min(left, key=score).id
