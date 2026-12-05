"""A student's day 0 is a real date; /plan/semester carries the term timeline; /plan/degree carries a target."""
from datetime import date, datetime, timedelta

from prototype.api import calendar_research as calendar
from prototype.api.engine import world

SID = "S026"


def test_evidence_rows_carry_a_calendar_date(client):
    w = world()
    rows = client.get(f"/api/students/{SID}/model").json()["evidence"]
    anchor = date.fromisoformat(client.get(f"/api/calendar/student/{SID}").json()["today"]) - timedelta(days=int(w.clock(SID)))
    for row in rows:
        assert row["date"] == (anchor + timedelta(days=int(row["day"]))).isoformat()


def test_new_calendar_day_zero_is_the_real_date(client):
    w = world()
    w.set_clock(SID, 0.0)
    today = client.get(f"/api/calendar/student/{SID}").json()["today"]
    anchor = date.fromisoformat(today)
    w.set_clock(SID, 3.0)  # the lab's advance moves forward from the same day 0
    assert client.get(f"/api/calendar/student/{SID}").json()["today"] == (anchor + timedelta(days=3)).isoformat()
    w.set_clock(SID, 0.0)
    assert abs((datetime.now(calendar.TIMEZONE).date() - anchor).days) <= 400  # a real date, not a fixed term start


def test_semester_timeline_has_term_start_and_spans(client):
    t = client.get(f"/api/students/{SID}/plan/semester").json()["timeline"]
    assert t["term_start"] and t["weeks"] >= 1 and t["week_now"] >= 1
    kinds = {s["kind"] for s in t["spans"]}
    assert "teaching" in kinds or t["term_start"] is None
    for s in t["spans"]:
        assert s["start"] <= s["end"] and s["start_week"] <= s["end_week"]


def test_degree_has_a_target(client):
    d = client.get(f"/api/students/{SID}/plan/degree").json()
    assert set(d["target"]) >= {"cpi", "credits"}
    assert d["target"]["credits"] == d["credits_done"] + d["credits_planned_ahead"]
