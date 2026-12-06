"""A student's busy day: the route re-places the week off that day, the busy_day proposal round-trips through the
Change card, and a scripted agent turn proposes busy_day when the student names an event on a day."""

from __future__ import annotations

from datetime import date, timedelta

import pytest

from prototype.api import calendar_busy, proposals

SID = "S026"


@pytest.fixture(autouse=True)
def midweek():
    """Move the student's calendar so today is a Wednesday (the run's real date may be a Sunday, with no days left
    in the week to move study to), and put it back after."""
    from prototype.api import calendar_student, db
    from prototype.api.engine import world

    w = world()
    anchor = calendar_student.student_anchor(w, SID)
    shift = (calendar_busy.today_of(w, SID).weekday() - 2) % 7
    with db.cursor() as cur:
        cur.execute("UPDATE p1_calendar_settings SET anchor_date=%s WHERE student_id=%s",
                    (anchor - timedelta(days=shift), SID))
    yield
    with db.cursor() as cur:
        cur.execute("UPDATE p1_calendar_settings SET anchor_date=%s WHERE student_id=%s", (anchor, SID))
        cur.execute("DELETE FROM p1_calendar_busy WHERE student_id=%s", (SID,))


def _topics(week: dict) -> set[str]:
    return {s["card"] for d in week["days"] for s in d["sessions"]}


def _busy_target(client):
    week = client.get(f"/api/students/{SID}/plan/days").json()
    later = [d for d in week["days"] if d["on"] > week["today"] and d["sessions"]]
    if not later:
        pytest.skip("no study placed later this week to move")
    return week, date.fromisoformat(later[0]["on"])


def test_the_route_moves_a_busy_days_study_to_other_days_and_delete_undoes_it(client):
    week, day = _busy_target(client)
    r = client.post(f"/api/calendar/student/{SID}/busy", json={"date": day.isoformat(), "label": "hackathon"})
    assert r.status_code == 200, r.text
    out = r.json()
    after = {d["on"]: d for d in out["week"]["days"]}
    assert after[day.isoformat()]["sessions"] == []
    assert _topics(out["week"]) == _topics(week)  # nothing dropped: it moved
    assert out["busy"]["freed"] > 0 and out["busy"]["moved_to"] and "hackathon" in out["busy"]["words"]
    assert all(m["on"] != day.isoformat() and m["on"] >= week["today"] for m in out["busy"]["moved_to"])

    undone = client.delete(f"/api/calendar/student/{SID}/busy/{day.isoformat()}").json()
    assert undone["deleted"] is True
    assert [len(d["sessions"]) for d in undone["week"]["days"]] == [len(d["sessions"]) for d in week["days"]]


def test_past_and_far_days_are_refused(client):
    from prototype.api.engine import world

    today = calendar_busy.today_of(world(), SID)
    for d in (today - timedelta(days=1), today + timedelta(days=calendar_busy.MAX_AHEAD_DAYS + 1)):
        r = client.post(f"/api/calendar/student/{SID}/busy", json={"date": d.isoformat(), "label": "x"})
        assert r.status_code == 422


def test_reflow_keeps_the_free_minutes_and_splits_the_rest_between_the_two_nearest_days():
    days = [f"2026-10-{n}" for n in range(19, 26)]
    targets = [{"on": d, "minutes": 60, "reasons": []} for d in days]
    cal = {"today": "2026-10-21", "busy": [{"on": "2026-10-24", "minutes_free": 20, "label": "fest"}]}
    out = {t["on"]: t for t in calendar_busy.reflow(cal, targets)}
    assert out["2026-10-24"]["minutes"] == 20 and out["2026-10-24"]["busy"] == "fest"
    assert out["2026-10-23"]["minutes"] == 80 and out["2026-10-25"]["minutes"] == 80  # 40 freed, 20 each
    assert out["2026-10-19"]["minutes"] == 60  # the past keeps what it had
    assert sum(t["minutes"] for t in out.values()) == 60 * 7


def test_the_busy_day_proposal_round_trips(client):
    from prototype.api.engine import world

    _, day = _busy_target(client)
    w = world()
    made = proposals.create(w, SID, "busy_day", {"date": day.isoformat(), "minutes_free": 0, "label": "hackathon"},
                            origin="student_request", reason="keep the day free")
    assert made["status"] == "proposed"
    card = made["card"]
    assert card["kind"] == "busy_day" and card["busy"]["on"] == day.isoformat() and "hackathon" in card["reason"]
    assert calendar_busy.busy_days(SID, day, day) == []  # nothing changes until the student accepts

    r = client.post(f"/api/students/{SID}/proposals/{made['id']}/approve").json()
    assert r["status"] == "applied"
    assert calendar_busy.busy_days(SID, day, day)[0]["label"] == "hackathon"
    after = {d["on"]: d for d in client.get(f"/api/students/{SID}/plan/days").json()["days"]}
    assert after[day.isoformat()]["sessions"] == []
    client.delete(f"/api/calendar/student/{SID}/busy/{day.isoformat()}")

    past = proposals.create(w, SID, "busy_day", {"date": "2000-01-01", "minutes_free": 0, "label": "x"},
                            origin="student_request")
    assert past["status"] == "refused" and "passed" in past["blocked_by"]


def test_a_scripted_agent_turn_proposes_busy_day(client, monkeypatch):
    """The student names an event on a day; the agent proposes busy_day in the same turn, and the reply carries the
    Change card. The script stands in for the model: it checks the rules and the date it is given, then calls."""
    import prototype.api.main as main
    from prototype.api.engine import world
    from prototype.api.plux import agent

    monkeypatch.setenv("PLUX_CUTOVER", "1")
    monkeypatch.setenv("PLUX_AGENT_TOOLS", "1")
    _, day = _busy_target(client)
    today = calendar_busy.today_of(world(), SID)
    seen = []

    class Script:
        def next(self, offered, messages):
            if any(m.get("role") == "tool" for m in messages):
                return {"text": f"I'll keep {day.strftime('%A')} free for the hackathon and move its study to nearby "
                                "days. Accept it if that works."}
            seen.append((sorted(offered), "\n".join(str(m.get("content")) for m in messages)))
            return {"tool": "propose_change", "args": {
                "kind": "busy_day", "why": "a hackathon that day",
                "args": {"card": None, "minutes": 0, "steps": None, "goal": None, "date": day.isoformat(),
                         "label": "hackathon"}}}

    monkeypatch.setattr(agent, "_default_model", lambda lane: Script())
    r = client.post("/api/professor/turn", json={"student_id": SID, "text": "I have a hackathon this Saturday, move "
                                                 "my plan around it"}).json()
    assert seen, "the agent ran"
    offered, text = seen[0]
    assert "propose_change" in offered and "busy_day" in text and today.isoformat() in text
    assert r["proposal"] and r["proposal"]["kind"] == "busy_day" and r["proposal"]["busy"]["on"] == day.isoformat()
    assert {a["type"] for a in r["actions"]} >= {"approve_proposal", "decline_proposal"}
    main.proposals.decline(world(), SID, int(r["proposal"]["id"]))


def test_the_plux_stream_turns_a_busy_day_into_an_open_proposal(client, monkeypatch):
    """POST /api/plux/turn (the chat the web app uses): the agent's propose_change busy_day becomes one open proposal
    row, a `show` event of kind proposal carries its card before the words, and approving it empties that day."""
    import json

    from prototype.api.plux import agent

    monkeypatch.setenv("PLUX_AGENT_TOOLS", "1")
    week, _ = _busy_target(client)
    later = [d for d in week["days"] if d["on"] > week["today"] and d["sessions"]]
    day = next((d for d in later if d["d"] == "Sat"), later[0])["on"]

    class Script:
        def next(self, offered, messages):
            if any(m.get("role") == "tool" for m in messages):
                return {"text": "I'll keep that day free for the hackathon and move its study to nearby days. "
                                "Approve it below, or tell me another day."}
            return {"tool": "propose_change", "args": {
                "kind": "busy_day", "why": "a hackathon that day",
                "args": {"card": None, "minutes": 0, "steps": None, "goal": None, "date": day, "label": "hackathon"}}}

    monkeypatch.setattr(agent, "_default_model", lambda lane: Script())
    assert client.get(f"/api/students/{SID}/proposals").json() == []
    raw = client.post("/api/plux/turn", json={"student_id": SID, "text": "I have a hackathon on Saturday"}).text
    evs = [json.loads(line[6:]) for line in raw.splitlines() if line.startswith("data: ")]
    shown = [e for e in evs if e["type"] == "show" and e["kind"] == "proposal"]
    texts = [i for i, e in enumerate(evs) if e["type"] == "text"]
    assert len(shown) == 1 and texts and evs.index(shown[0]) < texts[0], [e["type"] for e in evs]
    open_ = client.get(f"/api/students/{SID}/proposals").json()
    assert [p["id"] for p in open_] == [shown[0]["data"]["id"]]
    assert open_[0]["kind"] == "busy_day" and open_[0]["busy"]["on"] == day

    r = client.post(f"/api/students/{SID}/proposals/{open_[0]['id']}/approve").json()
    assert r["status"] == "applied"
    after = {d["on"]: d for d in client.get(f"/api/students/{SID}/plan/days").json()["days"]}
    assert sum(s["m"] for s in after[day]["sessions"]) == 0
    assert client.get(f"/api/students/{SID}/proposals").json() == []


def test_a_kept_free_day_is_named_in_every_week_view(client):
    """After the student keeps a day free, plan/days, the calendar week, /today's week and the plan context all name
    it: the label as said, a capitalised word for display, and the minutes kept."""
    from prototype.api import context
    from prototype.api.engine import world

    week, day = _busy_target(client)
    on = day.isoformat()
    client.post(f"/api/calendar/student/{SID}/busy", json={"date": on, "label": "hackathon"})
    kept = {"label": "hackathon", "word": "Hackathon", "minutes_free": 0}

    days = {d["on"]: d for d in client.get(f"/api/students/{SID}/plan/days").json()["days"]}
    assert days[on]["kept_free"] == kept and days[on]["label"] == {"word": "Hackathon", "kind": "event"}
    assert all(d["kept_free"] is None for o, d in days.items() if o != on)
    cal = {d["on"]: d for d in client.get(f"/api/calendar/student/{SID}").json()["days"]}
    assert cal[on]["kept_free"] == kept
    wk = client.get(f"/api/students/{SID}/plan/week").json()
    assert {d["on"]: d for d in wk["calendar"]["days"]}[on]["kept_free"] == kept
    assert {"on": on, "label": "hackathon", "minutes_free": 0} in context.plan_of(world(), SID)["kept_free"]

    client.delete(f"/api/calendar/student/{SID}/busy/{on}")
    days = {d["on"]: d for d in client.get(f"/api/students/{SID}/plan/days").json()["days"]}
    assert days[on]["kept_free"] is None and (days[on]["label"] or {}).get("word") != "Hackathon"
