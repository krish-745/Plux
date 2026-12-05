"""You page: the student's own settings, disputes and the habit reset are kept on the server."""

from __future__ import annotations

from prototype.api import db, you_prefs
from prototype.api.tests.fixtures import habits_seed as seed

SID = seed.SID  # S026


def _clean():
    with db.cursor() as cur:
        cur.execute(you_prefs.SCHEMA)
        cur.execute("DELETE FROM p1_you_settings WHERE student_id=%s", (SID,))
        cur.execute("DELETE FROM p1_you_disputes WHERE student_id=%s", (SID,))


def test_settings_roundtrip_and_validation(client):
    _clean()
    r = client.get(f"/api/students/{SID}/you/settings")
    assert r.status_code == 200 and r.json()["tone"] is None
    r = client.put(f"/api/students/{SID}/you/settings", json={"tone": "Crisp", "pick_ups": "Fewer"})
    assert r.status_code == 200 and r.json()["tone"] == "Crisp"
    client.put(f"/api/students/{SID}/you/settings", json={"lang": "Hinglish"})
    body = client.get(f"/api/students/{SID}/you/settings").json()
    assert body["tone"] == "Crisp" and body["lang"] == "Hinglish" and body["pick_ups"] == "Fewer"
    assert client.put(f"/api/students/{SID}/you/settings", json={"tone": "Shouty"}).status_code == 422
    assert client.get("/api/students/NOPE/you/settings").status_code == 404
    # Plux reads them: the S1 "how to talk" block carries the student's tone, language and effort as fixed sentences
    from prototype.api import context

    client.put(f"/api/students/{SID}/you/settings", json={"effort": "Deep"})
    line = context.tone_of(SID)
    assert "crisp" in line.lower() and "Hinglish" in line and "step by step" in line
    _clean()
    assert context.you_prefs_line(SID) == ""


def test_disputes_roundtrip(client):
    _clean()
    assert client.put(f"/api/students/{SID}/you/disputes/recursion", json={"yours": "I know this"}).status_code == 200
    d = client.get(f"/api/students/{SID}/you/disputes").json()["disputes"]
    assert [x["topic"] for x in d] == ["recursion"] and d[0]["yours"] == "I know this"
    assert client.delete(f"/api/students/{SID}/you/disputes/recursion").status_code == 200
    assert client.get(f"/api/students/{SID}/you/disputes").json()["disputes"] == []
    _clean()


def test_habit_reset_drops_earlier_events(client):
    seed.clean(SID)
    try:
        seed.insert(SID)
        client.post(f"/api/students/{SID}/habits/opt-in", json={"on": True})
        before = client.get(f"/api/students/{SID}/habits").json()
        assert before["opted_in"] is True
        assert sum(w["sessions"] for w in before["weeks"]) > 0
        assert client.post(f"/api/students/{SID}/habits/reset").json()["ok"] is True
        after = client.get(f"/api/students/{SID}/habits").json()
        assert after["opted_in"] is True and after["line"] is None
        assert sum(w["sessions"] for w in after["weeks"]) == 0
    finally:
        seed.clean(SID)
