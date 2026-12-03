"""Card map and roll-up: leaf evidence -> card proof state.

The card map is data (`engine/data/cards.sample.json` until stream 4 owns the real one). Topics expand to
leaves through the graph's `part_of` edges, the way kg/SCHEMA.md expands a topic in `requires`.
Card prerequisites are derived from leaf `requires` edges and never hand-written.
"""

from __future__ import annotations

import json
from collections import defaultdict
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path

from engine.types import OUTSIDE_PREFIX, Bar, CardDef, CardState, Evidence, Membership, ProofState

READINESS_VALUE: dict[ProofState, float] = {  # docs/product.md 8.1
    "not_started": 0.0, "you_said_so": 0.1, "practising": 0.4, "proven": 1.0, "review_due": 0.7,
}
WEIGHT_POINTS = {"core": 3, "support": 2, "stretch": 0}


@dataclass(frozen=True)
class Graph:
    """The two edge families the engine needs from stream 4's graph.json."""

    part_of: Mapping[str, tuple[str, ...]]  # parent -> children
    requires: Mapping[str, tuple[str, ...]]  # leaf -> leaves it requires (topics already expanded)

    def leaves_under(self, node: str) -> frozenset[str]:
        out: set[str] = set()
        stack, seen = [node], set()
        while stack:
            n = stack.pop()
            if n in seen:
                continue
            seen.add(n)
            kids = self.part_of.get(n, ())
            if kids:
                stack.extend(kids)
            else:
                out.add(n)
        return frozenset(out)

    @classmethod
    def from_graph_json(cls, data: dict) -> Graph:
        part_of: dict[str, list[str]] = defaultdict(list)
        requires: dict[str, list[str]] = defaultdict(list)
        for e in data["edges"]:
            if e["type"] == "part_of":
                part_of[e["to"]].append(e["from"])
            elif e["type"] == "requires":
                requires[e["from"]].append(e["to"])
        g = cls({k: tuple(sorted(v)) for k, v in part_of.items()}, {})
        expanded = {k: tuple(sorted({leaf for t in v for leaf in g.leaves_under(t)})) for k, v in requires.items()}
        return cls(g.part_of, expanded)


@dataclass(frozen=True)
class CardMap:
    cards: Mapping[str, CardDef]
    card_requires: Mapping[str, frozenset[str]]  # card -> cards it needs first (derived)
    leaf_to_cards: Mapping[str, frozenset[str]]

    def journey(self, journey_id: str) -> list[tuple[CardDef, Membership]]:
        rows = [(c, m) for c in self.cards.values() for m in c.journeys if m.journey_id == journey_id]
        return sorted(rows, key=lambda r: (r[1].order, r[0].id))


def build_card_map(raw: Iterable[dict], graph: Graph) -> CardMap:
    cards: dict[str, CardDef] = {}
    for r in raw:
        topics = tuple(r.get("topics", ()))
        leaves = frozenset().union(*(graph.leaves_under(t) for t in topics)) if topics else frozenset(
            {OUTSIDE_PREFIX + r["id"]})
        bar = Bar(**r["bar"]) if "bar" in r else Bar()
        members = tuple(Membership(**m) for m in r["journeys"])
        cards[r["id"]] = CardDef(r["id"], r["name"], topics, leaves, members, bar)
    leaf_to_cards: dict[str, set[str]] = defaultdict(set)
    for c in cards.values():
        for leaf in c.leaves:
            leaf_to_cards[leaf].add(c.id)
    card_requires: dict[str, frozenset[str]] = {}
    for c in cards.values():
        needs = {other for leaf in c.leaves for req in graph.requires.get(leaf, ()) if req not in c.leaves
                 for other in leaf_to_cards.get(req, ())}
        card_requires[c.id] = frozenset(needs - {c.id})
    return CardMap(cards, card_requires, {k: frozenset(v) for k, v in leaf_to_cards.items()})


def load_card_map(cards_path: Path, graph: Graph) -> CardMap:
    return build_card_map(json.loads(cards_path.read_text())["cards"], graph)


def card_state(card: CardDef, evidence: Iterable[Evidence], review_due: bool = False) -> CardState:
    """Roll leaf evidence up to the card. Pure; order of `evidence` doesn't matter."""
    ev = sorted((e for e in evidence if e.leaf in card.leaves), key=lambda e: (e.at, e.id))
    assessed = [e for e in ev if e.kind != "claim" and e.strength != "weak"]
    latest: dict[str, Evidence] = {}
    for e in assessed:
        latest[e.leaf] = e
    failing = tuple(sorted(leaf for leaf, e in latest.items() if not e.passed))
    last3 = assessed[-3:]
    struggling = len(last3) >= 2 and sum(not e.passed for e in last3) >= 2

    proof: ProofState
    if not ev:
        proof = "not_started"
    elif not assessed:
        proof = "you_said_so"  # weak evidence only: never Proven (8.1)
    elif _bar_met(card, assessed) and not failing:
        proof = "review_due" if review_due else "proven"
    else:
        proof = "practising"
    grade_only = bool(assessed) and all(e.kind == "grade" for e in assessed)
    return CardState(
        card_id=card.id, proof=proof, value=READINESS_VALUE[proof],
        leaves_seen=len(latest), leaves_total=len(card.leaves), failing_leaves=failing, struggling=struggling,
        test_out_offered=proof in ("you_said_so",) or (grade_only and proof == "practising"),
    )


def _bar_met(card: CardDef, assessed: list[Evidence]) -> bool:
    strong = [e for e in assessed if e.passed and e.strength == "strong"]
    if card.bar.kind != "default":
        return len(strong) >= card.bar.min_strong
    items = {e.item_id or e.id for e in strong}
    return len(items) >= card.bar.min_strong and any(e.unseen and e.alone for e in strong)


def readiness(cmap: CardMap, journey_id: str, states: Mapping[str, CardState]) -> float:
    """Weighted share of proof across a journey's cards; core 3, support 2, stretch excluded (8.1)."""
    num = den = 0.0
    for card, m in cmap.journey(journey_id):
        w = WEIGHT_POINTS[m.weight]
        den += w
        num += w * states[card.id].value if card.id in states else 0.0
    return round(num / den, 4) if den else 0.0
