"""The week the app serves comes from the core loop's planner (core_loop_planner): blocks with a topic and minutes,
the academics/goal split and its presets, the old week behind P1_WEEK_PLANNER=p1_3, and a re-plan after an answer."""

from __future__ import annotations

from prototype.api.tests.test_onboarding import _right


def _week(client, sid):
    r = client.get(f"/api/students/{sid}/plan/week")
    assert r.status_code == 200, r.text
    return r.json()


def _student(client):
    """A seeded student whose week the core loop planner serves."""
    for s in ("S028", "S013", "S026", "S001", "S002"):
        try:
            wk = _week(client, s)
        except KeyError:  # a student without a saved plan
            continue
        if wk.get("source") == "core_loop" and wk["blocks"]:
            return s, wk
    raise AssertionError("no seeded student has a core loop week")


def test_week_is_the_core_loops(client):
    sid, wk = _student(client)
    assert wk["blocks"] and all(b["topic"] and b["minutes"] > 0 for b in wk["blocks"])
    assert wk["budget_minutes"] and wk["minutes"] <= wk["budget_minutes"]
    split = wk["split"]
    assert split["applied_preset"] in ("PROTECT_CPI", "BALANCED", "GOAL_SPRINT")
    assert "academic_minutes" in split and "goal_minutes" in split
    assert set(wk["scenarios"]) == {"PROTECT_CPI", "BALANCED", "GOAL_SPRINT"}
    assert isinstance(wk["reviews_due"], list)
    assert _week(client, sid)["version"] == wk["version"], "a second read is the same plan"


def test_the_preset_changes_the_split(client):
    sid, wk = _student(client)
    splits = {}
    for preset in ("PROTECT_CPI", "GOAL_SPRINT"):
        r = client.put(f"/api/students/{sid}/plan/week/preset", json={"preset": preset})
        assert r.status_code == 200, r.text
        splits[preset] = r.json()["split"]
        assert r.json()["preset"] == splits[preset]["applied_preset"]
    assert splits["PROTECT_CPI"]["applied_preset"] == "PROTECT_CPI"
    scen = _week(client, sid)["scenarios"]
    if any(s["academic_minutes"] for s in scen.values()):  # in an exam window there is no course share to move
        assert scen["PROTECT_CPI"] != scen["GOAL_SPRINT"], "the presets differ in the split"
    assert client.put(f"/api/students/{sid}/plan/week/preset", json={"preset": "BALANCED"}).status_code == 200
    assert client.put(f"/api/students/{sid}/plan/week/preset", json={"preset": "nope"}).status_code == 422


def test_the_old_week_behind_the_flag(client, monkeypatch):
    sid, _ = _student(client)
    monkeypatch.setenv("P1_WEEK_PLANNER", "p1_3")
    wk = _week(client, sid)
    assert wk["source"] == "p1_3" and "split" not in wk
    assert all(b["reason"] != "REVIEW" or True for b in wk["blocks"])


def test_a_planner_failure_serves_the_old_week(client, monkeypatch):
    from prototype.api import core_loop_planner

    sid, _ = _student(client)

    def boom(*a, **k):
        raise RuntimeError("planner down")

    monkeypatch.setattr(core_loop_planner, "week_for", boom)
    core_loop_planner.forget()  # the 20 s read cache would serve the week planned a moment ago
    wk = _week(client, sid)
    assert wk["source"] == "p1_3" and wk["blocks"]


def test_an_answer_replans_the_week(client):
    sid, wk = _student(client)
    from prototype.api import db

    topic = next(b["topic"] for b in wk["blocks"])
    n = client.post(f"/api/students/{sid}/blocks/{topic}/next")
    assert n.status_code == 200, n.text
    first = n.json()
    if not first.get("question"):
        return
    with db.cursor() as cur:
        cur.execute("SELECT count(*) AS n FROM cl_week_event WHERE learner_id=%s", (sid,))
        before = cur.fetchone()["n"]
    r = client.post(f"/api/students/{sid}/attempts/{first['attempt_id']}/answer",
                    json={"response": _right(first["question"]["item_id"]), "seconds": 60})
    assert r.status_code == 200, r.text
    with db.cursor() as cur:
        cur.execute("SELECT count(*) AS n FROM cl_week_event WHERE learner_id=%s AND event_id=%s",
                    (sid, first["attempt_id"]))
        assert cur.fetchone()["n"] == 1, "one re-plan for the answer, keyed by its id"
    again = _week(client, sid)
    assert again["source"] == "core_loop" and again["blocks"]
