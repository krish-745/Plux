"""LLM v2 tool 7, forget(id) (docs/prd_v2/04c-agent-and-tools.md §3; 04h §3).

Decided 2026-12-01: only the student forgets (03f §6.2), so the tool never deletes. It puts a "Forget this?" card on
screen and the student's tap runs the You page's forget (DELETE /api/students/{sid}/memory/{id}). The result keeps
the PRD's key: {forgotten: false, asked: true, id}. Lanes main and talk; off on an untrusted turn."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from prototype.api.v2tools import forget as F

ROWS = {7: {"id": 7, "student_id": "s1", "status": "active", "type": "learning", "name": "evenings-free",
            "description": "Free after 8 pm on weekdays"},
        8: {"id": 8, "student_id": "s1", "status": "superseded", "type": "learning", "name": "old",
            "description": "Old fact"}}


@pytest.fixture(autouse=True)
def fake_store(monkeypatch):
    from prototype.api import memory_store

    monkeypatch.setattr(memory_store, "get", lambda sid, mid: ROWS.get(mid) if sid == "s1" else None)


def ctx(**kw):
    return SimpleNamespace(sid="s1", untrusted=False, actions=[], staged=[], lane="main", **kw)


def test_schema_is_strict_and_matches_04h():
    t = F.TOOL
    assert t["name"] == "forget" and t["strict"] is True
    p = t["parameters"]
    assert p["additionalProperties"] is False and p["required"] == ["id"]
    assert p["properties"]["id"] == {"type": "integer"}
    assert F.LANES == ("main", "talk") and F.ON_UNTRUSTED is False and F.STATUS == "Forgetting that"


def test_asks_with_a_card_and_deletes_nothing():
    c = ctx()
    out = F.run(c, {"id": 7})
    assert out == {"forgotten": False, "asked": True, "id": 7}
    assert c.staged == []
    assert c.actions == [{"type": "forget_memory", "label": "Forget it", "payload": {"id": 7},
                          "confirm": "Forget this? Free after 8 pm on weekdays"}]


def test_unknown_or_dead_ids_are_not_found():
    assert F.run(ctx(), {"id": 99}) == {"error": "not_found", "detail": {"id": 99}}
    assert F.run(ctx(), {"id": 8}) == {"error": "not_found", "detail": {"id": 8}}
    other = ctx()
    other.sid = "s2"
    assert F.run(other, {"id": 7})["error"] == "not_found"


def test_bad_id_is_not_found():
    assert F.run(ctx(), {"id": "seven"}) == {"error": "not_found", "detail": {"id": "seven"}}


def test_refused_on_an_untrusted_turn_and_outside_its_lanes():
    c = ctx()
    c.untrusted = True
    assert F.run(c, {"id": 7}) == {"error": "refused", "detail": {"reason": "untrusted turn"}}
    s = ctx()
    s.lane = "side"
    assert F.run(s, {"id": 7}) == {"error": "not_found", "detail": {"tool": "forget"}}
    assert c.actions == [] and s.actions == []
