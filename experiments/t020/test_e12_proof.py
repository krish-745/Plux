"""Checks for e12: the hook leaves the default run unchanged, placeholder items are well formed, the bar needs two
different questions, and the aggregate counts what it says. Run with HARNESS_PATH set:
    python -m pytest experiments/t020/test_e12_proof.py -q
"""
import hashlib
import os

import pytest

from experiments.prototype_1 import real_run as RR
from experiments.t020 import e12_proof as E
from experiments.t020.common import GRAPH_REF


@pytest.fixture
def graph_ref():
    return os.environ.get("E12_GRAPH_REF", GRAPH_REF)


def test_difficulty_unchanged_for_real_items_and_spread_for_synthetic():
    u = int(hashlib.sha256(b"quiz_x__y").hexdigest()[:8], 16) / 2**32
    assert abs(RR.difficulty_of("quiz_x__y") - (0.3 + 0.4 * u)) < 1e-12
    d = [E.padded_difficulty(f"syn:leaf:{n:02d}", RR.difficulty_of) for n in (1, 2, 3)]
    assert d == sorted(d) and 0.3 < d[0] < d[2] < 0.7 and abs(d[1] - 0.5) < 1e-9


def test_padding_gives_every_leaf_three_questions_and_never_touches_real_ones(graph_ref):
    kg0, _ = E.make_world(0, graph_ref=graph_ref)
    kg3, _ = E.make_world(3, graph_ref=graph_ref)
    for lf in list(kg0.micro)[:200]:
        assert E.qcount(kg3, lf) == max(3, E.qcount(kg0, lf))
        assert {r.id for r in kg0.resources_for(lf)} <= {r.id for r in kg3.resources_for(lf)}
    assert sum(1 for lf in kg0.micro if E.qcount(kg0, lf) < 3) > 0


def test_simulation_graph_preserves_planner_queries(graph_ref):
    from experiments.prototype_1.graph import KnowledgeGraph

    indexed, _ = E.make_world(0, graph_ref=graph_ref)
    baseline = KnowledgeGraph(indexed.seed)
    assert indexed.topo_micro() == baseline.topo_micro()
    for node in list(indexed.micro)[::50]:
        assert indexed.resources_for(node) == baseline.resources_for(node)
        assert indexed.prereqs(node) == baseline.prereqs(node)
        assert indexed.descendants(node) == baseline.descendants(node)


def test_bar_needs_two_different_questions_and_a_high_elo():
    from experiments.t020 import common as C
    from experiments.t020 import models as M
    t = M.BarPlusElo(C.harness(), "L", threshold=0.85)
    for i in range(12):  # the same question twelve times: Elo climbs, the bar never has two different strong passes
        t.observe(M.Obs("q1", 0.0, True, False, i == 0, "check", float(i)))
    assert t.belief() >= 0.7 and not t.proven
    t.observe(M.Obs("q2", 0.0, True, False, True, "check", 13.0))
    assert t.bar.proven


def test_summarise_counts_false_proven_and_missed():
    rec = dict(arms=["b"], targets={"t1": 0.9, "t2": 0.5}, topics={
        "t1": dict(answers=5, checks=3, seen=3, qcount=3, end_truth=0.9, first={"b": dict(truth=0.65, checks=3, answers=5)},
                   belief_b=0.9, bar_b=True, elo_b=True),
        "t2": dict(answers=4, checks=2, seen=2, qcount=2, end_truth=0.85, first={},
                   belief_b=0.6, bar_b=True, elo_b=False),
    })
    s = E.summarise(rec, "b")
    assert (s["proven"], s["fp70"], s["fp80"], s["missed"], s["blocked_exhausted"], s["not_proven_elo_low"]) == (1, 1, 1, 1, 1, 1)
    assert s["goal_true70"] == 0.5 and s["goal_proven_true70"] == 0.5
