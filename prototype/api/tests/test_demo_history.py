"""DEMO_HISTORY=1: a reset gives the walk-through students two lived-in weeks before the demo date, replayed through
their own routes, and leaves the /model states their onboarding diagnostic gives."""

from __future__ import annotations

import math
from datetime import timedelta, timezone

from prototype.api import calendar_student, db, riff_pages
from prototype.api.engine import world
from prototype.api.tests.test_demo_model_states import _cards

DEMO = ("N01", "C011", "S037")
IST = timezone(timedelta(hours=5, minutes=30))


def test_demo_students_have_two_lived_in_weeks(client, monkeypatch):
    monkeypatch.setenv("DEMO_HISTORY", "1")
    out = client.post("/api/admin/reset").json()
    assert set(out["demo_history"]["students"]) == set(DEMO)
    w = world()
    demo_date = calendar_student.today_date().isoformat()
    for sid in DEMO:
        assert len(client.get(f"/api/students/{sid}/notebook").json()) >= 3, sid
        anchor = calendar_student.student_anchor(w, sid)
        answered = [e for e in w.store.events(sid) if e.item_id and not str(e.item_id).startswith("profile")]
        dates = {calendar_student.date_of_day(w, sid, e.timestamp_days, anchor=anchor) for e in answered}
        assert len(answered) >= 5 and all(d < demo_date for d in dates), sid
        assert len(dates) >= 4, sid
        today = math.floor(w.clock(sid))
        last_week = {d for d in riff_pages.proof_days(w, sid) if today // 7 - 1 == d // 7}
        assert last_week, sid
        with db.cursor() as cur:
            cur.execute("SELECT count(*) AS n FROM p1_arena_runs WHERE student_id=%s AND finished_at IS NOT NULL", (sid,))
            assert cur.fetchone()["n"] >= 1, sid
            # every row the replay kept is dated on or before the demo date, never the day the reset ran
            cur.execute("SELECT created_at AS at FROM p1_notebook_versions WHERE student_id=%s UNION ALL "
                        "SELECT created_at FROM p1_arena_runs WHERE student_id=%s UNION ALL "
                        "SELECT finished_at FROM p1_arena_runs WHERE student_id=%s AND finished_at IS NOT NULL",
                        (sid, sid, sid))
            stamps = [r["at"].astimezone(IST).date().isoformat() for r in cur.fetchall()]
            assert stamps and max(stamps) <= demo_date, (sid, max(stamps))
    # the onboarding diagnostic's states stay as seeded
    n01, s037 = _cards(client, "N01"), _cards(client, "S037")
    assert n01["proven"] == {"arrays"} and n01["shaky"] == {"recursion"}
    assert "framing_a_problem" in s037["practising"] and s037["shaky"] == {"getting_users"} and not s037["proven"]


def test_history_runs_only_with_the_flag(monkeypatch):
    from prototype.api import demo_history

    monkeypatch.delenv("DEMO_HISTORY", raising=False)
    assert not demo_history.enabled()
    monkeypatch.setenv("DEMO_HISTORY", "0")
    assert not demo_history.enabled()
    monkeypatch.setenv("DEMO_HISTORY", "1")
    assert demo_history.enabled()
