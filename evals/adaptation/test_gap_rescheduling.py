"""Replay check for a time gap: an overdue proven card is reviewed before new learning.

This is intentionally eval-only. Both arms replay the same fixed evidence fixture; only the clock differs.
"""

from __future__ import annotations

import json
from datetime import datetime, timedelta
from pathlib import Path

from engine import card_state, next_step, schedule_review
from engine.cards import Graph, load_card_map
from engine.types import Evidence, Journey, StudentSnapshot

DATA = Path(__file__).resolve().parents[2] / "engine" / "data"
PROOF_AT = datetime(2026, 11, 1, 9, 0)


def test_time_gap_reschedules_overdue_topic_without_new_mastery_evidence():
    graph = Graph.from_graph_json(json.loads((DATA / "graph.sample.json").read_text()))
    cmap = load_card_map(DATA / "cards.sample.json", graph)
    card = cmap.cards["arrays"]
    leaves = sorted(card.leaves)
    # Reuse the same existing two-item proof fixture in both arms.
    evidence = (
        Evidence("arrays-1", leaves[0], True, "strong", PROOF_AT, item_id="item-1"),
        Evidence("arrays-2", leaves[1], True, "strong", PROOF_AT + timedelta(hours=1),
                 item_id="item-2", unseen=True, alone=True),
    )
    last_evidence_at = PROOF_AT + timedelta(hours=1)
    due = schedule_review(card, evidence)
    assert due == last_evidence_at + timedelta(days=1)

    def replay(now: datetime):
        snapshot = StudentSnapshot("gap-eval", (Journey("sde", lead=True),), evidence,
                                   {card.id: due}, now)
        return next_step(snapshot, 20, cmap)

    before_gap = replay(last_evidence_at)
    after_gap = replay(last_evidence_at + timedelta(days=21))

    assert (before_gap.kind, before_gap.card_id) == ("learn", "recursion")
    assert (after_gap.kind, after_gap.card_id, after_gap.reason) == ("review", "arrays", "review_due")
    assert card_state(card, evidence, review_due=True).proof == "review_due"
    # The gap changes which work is due; it contributes no answer and cannot create or strengthen mastery.
    assert evidence == (
        Evidence("arrays-1", leaves[0], True, "strong", PROOF_AT, item_id="item-1"),
        Evidence("arrays-2", leaves[1], True, "strong", PROOF_AT + timedelta(hours=1),
                 item_id="item-2", unseen=True, alone=True),
    )
    assert after_gap == replay(last_evidence_at + timedelta(days=21))
