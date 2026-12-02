"""Tech-2's two designs behind switches (adaptive.py): off by default; when on, practice questions are picked by
target chance at the same minutes, and spare minutes become reviews of proven topics."""

from __future__ import annotations

import pytest

from prototype.api import adaptive, db
from prototype.api.engine import world

SID = "S026"


@pytest.fixture()
def fresh(client):
    client.post("/api/admin/reset")
    with db.cursor() as cur:
        assert cur.connection.info.dbname.startswith("funda_test"), cur.connection.info.dbname
    return world()


def _week(w):
    return w.latest(SID)[1]["week"]


def test_both_switches_are_off_by_default(monkeypatch):
    monkeypatch.delenv("P1_ADAPTIVE_PICK", raising=False)
    monkeypatch.delenv("P1_REVISION_SHARE", raising=False)
    assert not adaptive.adaptive_on() and adaptive.revision_share() == 0.0
    wk = {"blocks": [{"micro": "x", "items": []}], "minutes": 1}
    assert adaptive.apply(wk, None, {}) == wk


def test_adaptive_pick_keeps_every_block_s_minutes_and_shape(fresh, monkeypatch):
    w = fresh
    wk = _week(w)
    states = w.store.planning_states(SID)
    monkeypatch.setenv("P1_ADAPTIVE_PICK", "1")
    out = adaptive.apply(wk, w.kg, states)
    for a, b in zip(wk["blocks"], out["blocks"]):
        assert a["micro"] == b["micro"] and len(a["items"]) == len(b["items"])
        assert sum(i["minutes"] for i in a["items"]) == sum(i["minutes"] for i in b["items"])
        ids = [i["id"] for i in b["items"]]
        assert len(ids) == len(set(ids))  # no question twice in a block
        assert {i["activity"] for i in b["items"]} == {i["activity"] for i in a["items"]}


def test_adaptive_pick_moves_toward_the_target_chance(fresh, monkeypatch):
    w = fresh
    states = w.store.planning_states(SID)
    monkeypatch.setenv("P1_ADAPTIVE_PICK", "1")
    for b in _week(w)["blocks"]:
        s = states[b["micro"]]
        theta = adaptive._ability(s)
        before = [abs(adaptive._chance(theta, i["id"], i.get("format"))[0] - 0.75)
                  for i in b["items"] if i["activity"] == "quiz_item"]
        after_b = adaptive.pick_items(b, w.kg, states)
        after = [abs(adaptive._chance(theta, i["id"], i.get("format"))[0] - 0.75)
                 for i in after_b["items"] if i["activity"] == "quiz_item"]
        assert sum(after) <= sum(before) + 1e-9


def test_revision_share_uses_spare_minutes_only(fresh, monkeypatch):
    w = fresh
    wk = _week(w)
    monkeypatch.setenv("P1_REVISION_SHARE", "0.10")
    out = adaptive.apply(wk, w.kg, w.store.planning_states(SID))
    assert out["minutes"] <= max(wk["minutes"], out.get("budget_minutes") or 0)
    added = out.get("revision", [])
    assert all(w.store.planning_states(SID)[k].proficiency_demonstrated for k in added)
    assert out["minutes"] - wk["minutes"] <= (wk.get("budget_minutes") or 0) * 0.10 + 1e-9
