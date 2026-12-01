"""LLM v2 tool 9, open_lesson(card, level, instructions) (04c §3; 04h §3; 04b A.5).

Decided 2026-12-02: a black box. The tool opens the lesson screen with the page or question context and Plux's own
teaching instructions (goal, steps, an ending check), through handoff.deliver. The board lesson runner is a TODO:
until one registers, `scene` is null and the model is told to teach in chat. Read only; runs on untrusted turns."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from prototype.api.v2tools import handoff
from prototype.api.v2tools import open_lesson as L

INS = {"goal": "Pick the cheapest safe edge each time", "steps": ["Sort the edges", "Skip an edge that makes a cycle"],
       "check": "Which edge goes in next?"}


@pytest.fixture(autouse=True)
def seams(monkeypatch):
    monkeypatch.setattr(L, "_graph", lambda: ({"kruskal_mst": "skill", "graphs": "topic"},
                                              {"kruskal_mst": "Kruskal's algorithm"}))
    monkeypatch.setattr(handoff, "RUNNERS", {})


def ctx(**kw):
    base = dict(sid="s1", untrusted=False, actions=[], staged=[], lane="main", page=None, focused=None)
    base.update(kw)
    return SimpleNamespace(**base)


def a(**kw):
    base = {"card": "kruskal_mst", "level": "beginner", "instructions": INS}
    base.update(kw)
    return base


def test_schema():
    p = L.TOOL["parameters"]
    assert L.TOOL["name"] == "open_lesson" and L.TOOL["strict"] is True
    assert p["required"] == ["card", "level", "instructions"] and p["additionalProperties"] is False
    assert p["properties"]["level"] == {"type": ["string", "null"],
                                        "enum": ["beginner", "intermediate", "advanced", None]}
    ins = p["properties"]["instructions"]
    assert ins["additionalProperties"] is False and ins["required"] == ["goal", "steps", "check"]
    assert L.LANES == ("main", "talk") and L.ON_UNTRUSTED is True and L.STATUS == "Opening the lesson"


def test_opens_with_context_and_instructions_and_no_runner_yet():
    c = ctx(page={"screen": "practise", "topic": "kruskal_mst", "item_id": "q42", "secret": "x"},
            focused={"kind": "question", "id": "q42"})
    out = L.run(c, a())
    assert c.actions == [{"type": "show", "kind": "lesson", "data": {
        "tool": "open_lesson", "card": "kruskal_mst", "name": "Kruskal's algorithm", "level": "beginner",
        "context": {"page": {"screen": "practise", "topic": "kruskal_mst", "item_id": "q42"},
                    "focused": {"kind": "question", "id": "q42"}},
        "instructions": INS, "todo": L.TODO, "run": None}}]
    assert out == {"shown": "lesson", "card": "kruskal_mst", "level": "beginner", "scene": None, "note": L.NOTE}
    assert c.staged == []


def test_a_registered_runner_gets_the_handoff_and_its_scene_comes_back():
    got = []
    handoff.register("open_lesson", lambda h: got.append(h) or {"scene_id": "sc1"})
    c = ctx()
    out = L.run(c, a(level=None))
    assert out == {"shown": "lesson", "card": "kruskal_mst", "level": None, "scene": {"scene_id": "sc1"}}
    assert got[0]["instructions"] == INS and got[0]["todo"] is None
    assert c.actions[0]["data"]["run"] == {"scene_id": "sc1"}


def test_a_failing_runner_still_opens():
    handoff.register("open_lesson", lambda h: 1 / 0)
    out = L.run(ctx(), a())
    assert out["scene"] is None and out["note"] == L.NOTE


def test_instructions_are_trimmed():
    c = ctx()
    L.run(c, a(instructions={"goal": "x" * 500, "steps": [f"s{i}" for i in range(20)] + ["  "], "check": None}))
    ins = c.actions[0]["data"]["instructions"]
    assert len(ins["goal"]) == 200 and len(ins["steps"]) == L.MAX_STEPS and ins["check"] is None


def test_missing_instructions_unknown_card_or_bad_level():
    assert L.run(ctx(), a(instructions=None))["error"] == "unsupported"
    assert L.run(ctx(), a(instructions={"goal": "g", "steps": [], "check": None}))["error"] == "unsupported"
    assert L.run(ctx(), a(card="graphs")) == {"error": "not_found", "detail": {"card": "graphs"}}
    assert L.run(ctx(), a(level="expert"))["error"] == "unsupported"


def test_runs_on_untrusted_turns_but_not_in_side_lane():
    assert L.run(ctx(untrusted=True), a())["shown"] == "lesson"
    assert L.run(ctx(lane="side"), a())["error"] == "not_found"
