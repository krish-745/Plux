"""LLM v2 tool 9, open_lesson(card, level) (04c §3; 04h §3; 04b A.5).

Decided 2026-12-02: the tool opens the lesson screen with the page or question context Plux will teach from, and
stops there. The teaching itself (Plux typing on the board from that context, frontend and backend) is a TODO:
`scene` is null and TEACHING_BUILT is False until it lands. Read only; runs on untrusted turns; lanes main and talk."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from prototype.api.v2tools import open_lesson as L


@pytest.fixture(autouse=True)
def seams(monkeypatch):
    monkeypatch.setattr(L, "_graph", lambda: ({"kruskal_mst": "skill", "graphs": "topic"},
                                              {"kruskal_mst": "Kruskal's algorithm"}))


def ctx(**kw):
    base = dict(sid="s1", untrusted=False, actions=[], staged=[], lane="main", page=None, focused=None)
    base.update(kw)
    return SimpleNamespace(**base)


def test_schema_matches_04h():
    p = L.TOOL["parameters"]
    assert L.TOOL["name"] == "open_lesson" and L.TOOL["strict"] is True
    assert p["required"] == ["card", "level"] and p["additionalProperties"] is False
    assert p["properties"]["card"] == {"type": "string"}
    assert p["properties"]["level"] == {"type": ["string", "null"],
                                        "enum": ["beginner", "intermediate", "advanced", None]}
    assert L.LANES == ("main", "talk") and L.ON_UNTRUSTED is True and L.STATUS == "Opening the lesson"
    assert L.TEACHING_BUILT is False


def test_opens_with_the_page_and_question_context():
    c = ctx(page={"screen": "practise", "topic": "kruskal_mst", "item_id": "q42", "secret": "x"},
            focused={"kind": "question", "id": "q42"})
    out = L.run(c, {"card": "kruskal_mst", "level": "beginner"})
    assert c.actions == [{"type": "show", "kind": "lesson", "data": {
        "card": "kruskal_mst", "name": "Kruskal's algorithm", "level": "beginner",
        "context": {"page": {"screen": "practise", "topic": "kruskal_mst", "item_id": "q42"},
                    "focused": {"kind": "question", "id": "q42"}},
        "scene": None, "todo": L.TODO}}]
    assert out == {"shown": "lesson", "card": "kruskal_mst", "level": "beginner", "scene": None,
                   "note": L.NOTE}
    assert c.staged == []


def test_no_page_or_level_still_opens():
    c = ctx()
    out = L.run(c, {"card": "kruskal_mst", "level": None})
    assert out["shown"] == "lesson" and out["level"] is None
    assert c.actions[0]["data"]["context"] == {"page": {}, "focused": None}


def test_unknown_card_or_bad_level():
    assert L.run(ctx(), {"card": "graphs", "level": None}) == {"error": "not_found", "detail": {"card": "graphs"}}
    assert L.run(ctx(), {"card": "kruskal_mst", "level": "expert"})["error"] == "unsupported"


def test_runs_on_untrusted_turns_but_not_in_side_lane():
    assert L.run(ctx(untrusted=True), {"card": "kruskal_mst", "level": None})["shown"] == "lesson"
    assert L.run(ctx(lane="side"), {"card": "kruskal_mst", "level": None})["error"] == "not_found"
