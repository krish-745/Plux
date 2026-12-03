"""schedule_review: the fixed ladder (T020 section 2.4, D009 EXP A2)."""

from __future__ import annotations

import json
from datetime import datetime, timedelta
from pathlib import Path

import pytest

from engine import schedule_review
from engine.cards import CardMap, Graph, load_card_map
from engine.types import Evidence

DATA = Path(__file__).resolve().parents[1] / "data"
T0 = datetime(2026, 11, 1, 9, 0)


@pytest.fixture(scope="module")
def card():
    graph = Graph.from_graph_json(json.loads((DATA / "graph.sample.json").read_text()))
    cmap: CardMap = load_card_map(DATA / "cards.sample.json", graph)
    return cmap.cards["arrays"]


def e(card, id, day, passed=True, kind="check", strength="strong"):
    return Evidence(id, sorted(card.leaves)[0], passed, strength, T0 + timedelta(days=day), kind=kind)


def test_no_assessed_evidence_means_no_schedule(card):
    assert schedule_review(card, []) is None
    assert schedule_review(card, [e(card, "c", 0, kind="claim", strength="weak")]) is None


def test_first_review_is_one_day_after_proof(card):
    assert schedule_review(card, [e(card, "a", 0)]) == T0 + timedelta(days=1)


def test_each_passed_review_climbs_the_ladder(card):
    ev, day, expect = [e(card, "a", 0)], 0, [3, 7, 14, 30, 60, 120, 120]
    for i, gap in enumerate(expect):
        day += [1, 3, 7, 14, 30, 60, 120][i]
        ev.append(e(card, f"r{i}", day, kind="review"))
        assert schedule_review(card, ev) == T0 + timedelta(days=day + gap)


def test_a_failed_assessment_restarts_the_ladder(card):
    ev = [e(card, "a", 0), e(card, "r1", 1, kind="review"), e(card, "r2", 4, kind="review"),
          e(card, "r3", 11, passed=False, kind="review")]
    assert schedule_review(card, ev) == T0 + timedelta(days=12)


def test_order_of_evidence_does_not_matter(card):
    ev = [e(card, "a", 0), e(card, "r1", 1, kind="review"), e(card, "r2", 4, kind="review")]
    assert schedule_review(card, ev) == schedule_review(card, list(reversed(ev)))


def test_evidence_on_other_cards_is_ignored(card):
    other = Evidence("x", "not_a_leaf_of_this_card", False, "strong", T0 + timedelta(days=9))
    assert schedule_review(card, [e(card, "a", 0), other]) == T0 + timedelta(days=1)
