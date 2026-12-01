"""LLM v2 step 12 core: the graph claim matcher (docs/prd_v2/04c-agent-and-tools.md §6, DSY-04).

Deterministic, no model call, under 2 ms a sentence. Mentions come from the graph's names and aliases as whole words;
short or common names count only when this turn's tools or the frontier named that node. A prerequisite or course
claim must be backed by a direct edge; a proof claim by the frontier or a tool result. Every edge is unreviewed for
now (decided 2026-12-01 with explain_path), so a prerequisite claim also fails on "must", "have to", "need to first".
Count claims stay with the existing number check. Wiring next to leak() is Claude-A's (wave 3)."""

from __future__ import annotations

import json
import os
import time
from pathlib import Path

import pytest

from prototype.api import claims as K

LEX = K.Lexicon.build(
    nodes=[("kruskal_mst", "skill", ["Kruskal's algorithm"]),
           ("disjoint_set_union", "skill", ["Disjoint set union", "Union-find"]),
           ("bellman_ford", "skill", ["Bellman-Ford and negative edges", "Bellman-Ford"]),
           ("dijkstra", "skill", ["Dijkstra's algorithm"]),
           ("shortest_paths", "topic", ["Shortest distance"]),
           ("dynamic_programming", "topic", ["Dynamic programming"]),
           ("CSX06", "course", ["Algorithm", "CSX06"]),
           ("CSX03", "course", ["Data Structures", "CSX03"]),
           ("bfs", "skill", ["Breadth-first search", "BFS"]),
           ("trees", "topic", ["Tree"])],
    requires=[("kruskal_mst", "disjoint_set_union"), ("bellman_ford", "dijkstra")],
    part_of=[("bellman_ford", "shortest_paths"), ("shortest_paths", "CSX03"), ("dynamic_programming", "CSX06")],
)


def fails(s: str, **kw) -> list[str]:
    return K.check(s, LEX, **kw)


# ---- mentions ----

def test_mentions_are_whole_words_and_longest_first():
    ids = [m.ids for m in K.mentions("Bellman-Ford and negative edges builds on Dijkstra's algorithm.", LEX)]
    assert ids == [{"bellman_ford"}, {"dijkstra"}]


def test_short_and_common_names_need_the_turn_to_name_them():
    assert K.mentions("Draw the tree and run BFS.", LEX) == []
    got = K.mentions("Draw the tree and run BFS.", LEX, allowed={"bfs", "trees"})
    assert [m.ids for m in got] == [{"trees"}, {"bfs"}]


# ---- prerequisite claims ----

@pytest.mark.parametrize("s", [
    "Kruskal's algorithm requires Union-find to spot cycles.",
    "Kruskal's algorithm leans on Disjoint set union.",
    "Dijkstra's algorithm comes before Bellman-Ford.",
    "Dijkstra's algorithm feeds right into Bellman-Ford and negative edges.",
    "Before you try Kruskal's algorithm, refresh Union-find.",
])
def test_backed_prerequisites_pass(s):
    assert fails(s) == []


@pytest.mark.parametrize("s", [
    "Union-find requires Kruskal's algorithm.",  # reversed
    "Bellman-Ford comes before Dijkstra's algorithm.",  # reversed
    "Kruskal's algorithm builds on Dijkstra's algorithm.",  # missing
])
def test_unbacked_prerequisites_fail(s):
    assert fails(s) and fails(s)[0].startswith("prerequisite")


def test_unreviewed_edge_needs_hedged_words():
    assert fails("Kruskal's algorithm requires Union-find, so you must learn it.")
    assert fails("Kruskal's algorithm requires Union-find; you have to learn it.")
    assert fails("Kruskal's algorithm requires Union-find; you need to first learn it.")
    assert fails("Kruskal's algorithm requires Union-find, so it helps to review it.") == []


def test_a_tool_result_edge_backs_a_claim():
    assert fails("Kruskal's algorithm builds on Dijkstra's algorithm.",
                 tool_edges=[("kruskal_mst", "dijkstra", "requires")]) == []


# ---- course claims ----

@pytest.mark.parametrize("s", [
    "Algorithm (CSX06) teaches Dynamic programming.",
    "Dynamic programming is in CSX06.",
    "CSX03 covers Bellman-Ford and negative edges.",  # two hops: skill -> topic -> course
    "The Shortest distance topic covers Bellman-Ford.",
])
def test_backed_course_claims_pass(s):
    assert fails(s) == []


@pytest.mark.parametrize("s", ["CSX03 covers Dynamic programming.", "Bellman-Ford is in CSX06."])
def test_wrong_course_fails(s):
    assert fails(s) and fails(s)[0].startswith("course")


# ---- proof claims ----

def test_proof_claim_needs_the_frontier_or_a_tool():
    s = "You've proven Kruskal's algorithm already."
    assert fails(s)
    assert fails(s, frontier=["kruskal_mst | Kruskal's algorithm | Proven | 3"]) == []
    assert fails("Kruskal's algorithm is still shaky for you.",
                 frontier=["kruskal_mst | Kruskal's algorithm | Shaky | 3"]) == []


# ---- no claim, no check ----

def test_a_mention_with_no_claim_pattern_passes():
    assert fails("Let's look at Kruskal's algorithm together.") == []
    assert fails("Take a short break before you try to graph your weekly hours.") == []


def test_under_2ms_a_sentence():
    s = "Dijkstra's algorithm feeds right into Bellman-Ford and negative edges, so it helps to review it."
    t = time.perf_counter()
    for _ in range(200):
        K.check(s, LEX)
    assert (time.perf_counter() - t) / 200 < 0.002


# ---- AG-3's gold (evals/llmv2/graph_claims), against the real graph: drafts until accepted ----

GOLD = Path(os.environ.get("LLMV2_GOLD_DIR") or Path(__file__).resolve().parents[3] / "evals" / "llmv2") \
    / "graph_claims" / "claims_gold.jsonl"


@pytest.fixture(scope="module")
def real():
    if not GOLD.exists():
        pytest.skip(f"no gold at {GOLD} (set LLMV2_GOLD_DIR)")
    try:
        with _dev_graph() as conn:
            return K.lexicon(conn)
    except Exception as e:  # noqa: BLE001
        pytest.skip(f"graph not loadable: {e}")


def test_claims_gold_rows(real):
    rows = [json.loads(x) for x in GOLD.read_text().splitlines() if x.strip()]
    wrong = [r["id"] for r in rows if (not K.check(r["sentence"], real)) != r["backed"]]
    assert wrong == []


def test_real_lexicon_speed(real):
    s = "Dijkstra's algorithm feeds right into Bellman-Ford and negative edges, so it helps to review it."
    t = time.perf_counter()
    for _ in range(200):
        K.check(s, real)
    assert (time.perf_counter() - t) / 200 < 0.002


def _dev_graph():
    """Its own connection to the graph (the dev database by default), so the app's shared connection stays unbound
    for the API tests that point it at funda_test."""
    import psycopg
    from psycopg.rows import dict_row

    url = os.environ.get("LLMV2_GRAPH_DB") or "postgresql://funda:funda@127.0.0.1:5433/funda"
    return psycopg.connect(url, connect_timeout=3, row_factory=dict_row)
