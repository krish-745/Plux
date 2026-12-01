"""V1's "Plan changed with no reason" counts only versions with no trigger and no trigger event (version 1 excluded)."""

from __future__ import annotations

from prototype.api import admin
from prototype.api.engine import world


def test_no_reason_counts_only_versions_with_no_trigger_and_no_event(client):
    client.post("/api/admin/reset")
    w = world()
    sid = "S013"
    client.post(f"/api/sim/{sid}/week", json={"quality": "weak"})  # NO_TRIGGER versions with answers behind them
    assert not [k for k, _ in admin._problems(w, sid) if k == "no_reason"]
    w.store.db.execute("INSERT INTO plan_versions VALUES (?, 99, 'NO_TRIGGER', NULL, '{}', NULL)", (sid,))
    try:
        assert [r for k, r in admin._problems(w, sid) if k == "no_reason"], "no trigger and no event is flagged"
    finally:
        w.store.db.execute("DELETE FROM plan_versions WHERE student_id=? AND version=99", (sid,))
        w.store.db.commit()
