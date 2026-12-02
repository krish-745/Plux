"""LLM v2 tool 8, show_cards(ids, around) (04c §3; 04h §3; 03e DAT-05, DSY-03).

Cards: up to 6 skill ids (the prototype's cards are skills), each with its name and proof word from views.model rows.
The map (around = {skill, steps 1 or 2}) is DAT-05: direct `requires` edges, what feeds the skill and what leans on it,
two steps at most, never the whole graph. Decided 2026-12-01: built in full, but returns gated G-EDGE until MAP_GATED
is flipped (03e §4). Read only, so it runs on an untrusted turn; lanes main and talk."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from prototype.api.v2tools import show_cards as SC

KINDS = {s: "skill" for s in ("a", "b", "c", "d", "e", "f", "g")}
NAMES = {"a": "Arrays", "b": "Binary search", "c": "Complexity", "d": "Divide and conquer", "e": "Edge cases"}
# src requires dst: b needs a and c; d needs b; e needs d; g needs d
REQUIRES = {"b": ["a", "c"], "d": ["b"], "e": ["d"], "g": ["d"]}
ROWS = {"a": {"topic": "a", "state": "proven"}, "b": {"topic": "b", "state": "practising", "progress": {}}}


@pytest.fixture(autouse=True)
def seams(monkeypatch):
    monkeypatch.setattr(SC, "_graph", lambda: (KINDS, NAMES, REQUIRES))
    monkeypatch.setattr(SC, "_rows", lambda ctx: ROWS)


def ctx(**kw):
    base = dict(w=None, sid="s1", untrusted=False, actions=[], staged=[], lane="main")
    base.update(kw)
    return SimpleNamespace(**base)


def test_schema_matches_04h():
    p = SC.TOOL["parameters"]
    assert SC.TOOL["name"] == "show_cards" and SC.TOOL["strict"] is True
    assert p["required"] == ["ids", "around"] and p["additionalProperties"] is False
    assert p["properties"]["ids"] == {"type": ["array", "null"], "items": {"type": "string"}, "maxItems": 6}
    around = p["properties"]["around"]
    assert around["type"] == ["object", "null"] and around["additionalProperties"] is False
    assert around["required"] == ["skill", "steps"]
    assert around["properties"]["steps"] == {"type": "integer", "enum": [1, 2]}
    assert SC.LANES == ("main", "talk") and SC.ON_UNTRUSTED is True and SC.STATUS == "Pulling your cards"


def test_cards_event_filled_by_code():
    c = ctx()
    out = SC.run(c, {"ids": ["b", "a", "e"], "around": None})
    cards = [{"id": "b", "name": "Binary search", "proof_word": "In progress"},
             {"id": "a", "name": "Arrays", "proof_word": "Proven"},
             {"id": "e", "name": "Edge cases", "proof_word": "Not started"}]
    assert c.actions == [{"type": "show", "kind": "cards", "data": {"cards": cards}}]
    assert out == {"shown": "cards", "cards": cards}
    assert c.staged == []


def test_duplicate_ids_collapse_and_unknown_ids_are_not_found():
    c = ctx()
    assert SC.run(c, {"ids": ["a", "a"], "around": None})["cards"] == [
        {"id": "a", "name": "Arrays", "proof_word": "Proven"}]
    assert SC.run(ctx(), {"ids": ["a", "zz"], "around": None}) == {"error": "not_found", "detail": {"ids": ["zz"]}}


def test_more_than_six_or_none_is_unsupported():
    assert SC.run(ctx(), {"ids": list("abcdefg"), "around": None})["error"] == "unsupported"
    assert SC.run(ctx(), {"ids": None, "around": None})["error"] == "unsupported"
    assert SC.run(ctx(), {"ids": [], "around": None})["error"] == "unsupported"


def test_map_is_gated_until_g_edge():
    c = ctx()
    assert SC.run(c, {"ids": None, "around": {"skill": "d", "steps": 2}}) == {
        "error": "gated", "detail": {"gate": "G-EDGE"}}
    assert c.actions == []


def test_map_one_step(monkeypatch):
    monkeypatch.setattr(SC, "MAP_GATED", False)
    c = ctx()
    out = SC.run(c, {"ids": None, "around": {"skill": "d", "steps": 1}})
    assert out == {"shown": "map", "skill": "d", "before": 1, "after": 2, "hedge": True}
    data = c.actions[0]["data"]
    assert c.actions[0]["kind"] == "map"
    assert [(n["id"], n["side"], n["step"]) for n in data["nodes"]] == [
        ("d", "center", 0), ("b", "before", 1), ("e", "after", 1), ("g", "after", 1)]
    assert data["nodes"][1]["proof_word"] == "In progress" and data["nodes"][3]["name"] == "g"
    assert data["edges"] == [{"src": "d", "dst": "b", "type": "requires", "status": "unreviewed"},
                             {"src": "e", "dst": "d", "type": "requires", "status": "unreviewed"},
                             {"src": "g", "dst": "d", "type": "requires", "status": "unreviewed"}]


def test_map_two_steps_reaches_prerequisites_of_prerequisites(monkeypatch):
    monkeypatch.setattr(SC, "MAP_GATED", False)
    c = ctx()
    out = SC.run(c, {"ids": None, "around": {"skill": "d", "steps": 2}})
    assert out["before"] == 3 and out["after"] == 2
    ids = [(n["id"], n["step"]) for n in c.actions[0]["data"]["nodes"]]
    assert ("a", 2) in ids and ("c", 2) in ids
    assert {"src": "b", "dst": "a", "type": "requires", "status": "unreviewed"} in c.actions[0]["data"]["edges"]


def test_map_caps_each_side(monkeypatch):
    monkeypatch.setattr(SC, "MAP_GATED", False)
    many = {f"x{i}": ["d"] for i in range(30)}
    monkeypatch.setattr(SC, "_graph", lambda: ({**KINDS, **{k: "skill" for k in many}}, NAMES, {**REQUIRES, **many}))
    c = ctx()
    out = SC.run(c, {"ids": None, "around": {"skill": "d", "steps": 1}})
    assert out["after"] == 32  # the true count, for "{after} lean on it"
    assert sum(n["side"] == "after" for n in c.actions[0]["data"]["nodes"]) == SC.SIDE_CAP
    assert c.actions[0]["data"]["after_total"] == 32 and c.actions[0]["data"]["before_total"] == 1


def test_map_unknown_skill_or_bad_steps(monkeypatch):
    monkeypatch.setattr(SC, "MAP_GATED", False)
    assert SC.run(ctx(), {"ids": None, "around": {"skill": "zz", "steps": 1}}) == {
        "error": "not_found", "detail": {"skill": "zz"}}
    assert SC.run(ctx(), {"ids": None, "around": {"skill": "d", "steps": 3}})["error"] == "unsupported"


def test_runs_on_untrusted_turns_but_not_in_side_lane():
    assert SC.run(ctx(untrusted=True), {"ids": ["a"], "around": None})["shown"] == "cards"
    assert SC.run(ctx(lane="side"), {"ids": ["a"], "around": None})["error"] == "not_found"


def test_rows_failure_still_shows_cards(monkeypatch):
    def boom(ctx):
        raise RuntimeError("no profile")
    monkeypatch.setattr(SC, "_rows", boom)
    assert SC.run(ctx(), {"ids": ["a"], "around": None})["cards"][0]["proof_word"] == "Not started"


def test_map_on_the_real_graph(monkeypatch):
    """The dev graph, through its own connection: the busiest skill's two-step map stays small and well formed."""
    import os

    import psycopg
    from psycopg.rows import dict_row

    from prototype.api import explain_path

    url = os.environ.get("LLMV2_GRAPH_DB") or "postgresql://funda:funda@127.0.0.1:5433/funda"
    try:
        with psycopg.connect(url, connect_timeout=3, row_factory=dict_row) as conn:
            g = explain_path.graph(conn)
            req: dict[str, list[str]] = {}
            for r in conn.execute("SELECT src, dst FROM kg_edges WHERE type = 'requires'").fetchall():
                req.setdefault(r["src"], []).append(r["dst"])
    except Exception as e:  # noqa: BLE001
        pytest.skip(f"graph not loadable here: {e}")
    if not req:
        pytest.skip("no requires edges")
    monkeypatch.setattr(SC, "_graph", lambda: (g.kinds, g.names, req))
    monkeypatch.setattr(SC, "_rows", lambda ctx: {})
    monkeypatch.setattr(SC, "MAP_GATED", False)
    busiest = max((s for s in req if g.kinds.get(s) == "skill"), key=lambda s: len(req[s]))
    c = ctx()
    out = SC.run(c, {"ids": None, "around": {"skill": busiest, "steps": 2}})
    assert out["shown"] == "map" and out["before"] >= len(set(req[busiest]))
    nodes = c.actions[0]["data"]["nodes"]
    assert len(nodes) <= 1 + 2 * SC.SIDE_CAP
    shown = {n["id"] for n in nodes}
    assert all(e["src"] in shown and e["dst"] in shown for e in c.actions[0]["data"]["edges"])
