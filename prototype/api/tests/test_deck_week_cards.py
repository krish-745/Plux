"""The Daily Deck for a goal whose own topics have no graded questions (founder) deals from the graded topics in the
student's plan this week, and says so; a goal with graded topics keeps its own cards."""

from __future__ import annotations

from prototype.api import db


def _deck(client, sid):
    r = client.get(f"/api/students/{sid}/deck")
    assert r.status_code == 200, r.text
    return r.json()


def test_founder_deck_deals_from_this_weeks_courses(client, monkeypatch):
    monkeypatch.setenv("P1_DAILY_CHALLENGE", "1")
    with db.cursor() as cur:
        cur.execute("TRUNCATE p1_challenge_days, p1_challenge_ghosts")
    s037 = _deck(client, "S037")
    assert s037["status"] == "ready" and len(s037["cards"]) >= 3
    assert s037["reason"] == "from your courses this week"
    assert all(c["from"] == "week" for c in s037["cards"])
    for sid in ("N01", "C011"):  # goals with graded topics: their own cards, no reason
        deck = _deck(client, sid)
        assert deck["status"] == "ready" and deck["reason"] is None, sid
        assert all(c["from"] == "goal" for c in deck["cards"]), sid
    with db.cursor() as cur:
        cur.execute("TRUNCATE p1_challenge_days, p1_challenge_ghosts")
