"""LLM v2 step 8 core: explain_path, forward only (docs/prd_v2/04c-agent-and-tools.md §3, tool 12).

Decided 2026-12-01: the path is goal -> skill (needs) -> topic -> course (part_of), one branch each: the heaviest
topic, then a course from this semester's plan if one teaches it, else the first by code. The graph has no edge review
status yet, so every edge is "unreviewed" and hedge is always true. Wiring into tools.py is Claude-A's (wave 3)."""

from __future__ import annotations

import os

from prototype.api import explain_path as E

G = E.Graph(
    needs={("goal_software_engineer", "kruskal_mst"): 0.4},
    part_of={"kruskal_mst": [("network_models_queuing", 0.25), ("minimum_spanning_tree", 0.3333)],
             "minimum_spanning_tree": [("CSX03", None), ("CSX06", None), ("CSX09", None)]},
    names={"goal_software_engineer": "Software engineer", "kruskal_mst": "Kruskal's algorithm",
           "minimum_spanning_tree": "Minimum spanning trees", "CSX06": "Algorithms II"},
    kinds={"goal_software_engineer": "goal", "kruskal_mst": "skill", "minimum_spanning_tree": "topic",
           "network_models_queuing": "topic", "CSX03": "course", "CSX06": "course", "CSX09": "course"},
)
ROWS = {"kruskal_mst": {"topic": "kruskal_mst", "state": "practising", "progress": {"last_missed": True}}}


def test_forward_goal_skill_topic_course():
    out = E.forward("goal_software_engineer", "kruskal_mst", graph=G, rows=ROWS, semester_courses=["CSX06"])
    assert [p["id"] for p in out["path"]] == ["goal_software_engineer", "kruskal_mst", "minimum_spanning_tree", "CSX06"]
    assert [p["kind"] for p in out["path"]] == ["goal", "skill", "topic", "course"]
    assert out["path"][0]["edge"] is None
    assert out["path"][1]["edge"] == {"type": "needs", "weight": 0.4, "status": "unreviewed"}
    assert out["path"][2]["edge"] == {"type": "part_of", "weight": 0.3333, "status": "unreviewed"}
    assert out["path"][1]["name"] == "Kruskal's algorithm"
    assert out["hedge"] is True


def test_proof_word_only_on_the_skill():
    out = E.forward("goal_software_engineer", "kruskal_mst", graph=G, rows=ROWS, semester_courses=[])
    assert [p["proof_word"] for p in out["path"]] == [None, "Shaky", None, None]


def test_course_outside_this_semester_falls_back_to_first_by_code():
    out = E.forward("goal_software_engineer", "kruskal_mst", graph=G, rows={}, semester_courses=["HSX01"])
    assert out["path"][-1]["id"] == "CSX03"
    assert out["path"][1]["proof_word"] == "Not started"


def test_a_skill_the_goal_doesnt_need_starts_at_the_skill():
    out = E.forward("goal_founder", "kruskal_mst", graph=G, rows={}, semester_courses=[])
    assert out["path"][0]["id"] == "kruskal_mst" and out["path"][0]["edge"] is None


def test_unknown_skill_is_not_found():
    assert E.forward("goal_software_engineer", "no_such", graph=G, rows={}, semester_courses=[]) == {
        "error": "not_found", "detail": {"card": "no_such"}}


def test_back_is_gated():
    assert E.explain_path("kruskal_mst", "back") == {"error": "gated", "detail": {"gate": "G-EDGE"}}


def test_names_fall_back_to_the_id():
    out = E.forward("goal_software_engineer", "kruskal_mst", graph=G, rows={}, semester_courses=[])
    assert out["path"][-1]["name"] == "CSX03"


def test_graph_loads_from_postgres_when_up():
    import pytest

    try:
        with _dev_graph() as conn:
            g = E.graph(conn)
    except Exception as e:  # noqa: BLE001
        pytest.skip(f"graph not loadable here: {e}")
    if not g.kinds:
        pytest.skip("empty graph (test database)")
    some = next(iter(g.needs))
    out = E.forward(some[0], some[1], graph=g, rows={}, semester_courses=[])
    assert out["path"][0]["kind"] == "goal" and out["path"][1]["id"] == some[1]


def _dev_graph():
    """Its own connection to the graph (the dev database by default), so the app's shared connection stays unbound
    for the API tests that point it at funda_test."""
    import psycopg
    from psycopg.rows import dict_row

    url = os.environ.get("LLMV2_GRAPH_DB") or "postgresql://funda:funda@127.0.0.1:5433/funda"
    return psycopg.connect(url, connect_timeout=3, row_factory=dict_row)
