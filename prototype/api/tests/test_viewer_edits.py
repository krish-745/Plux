"""T186 (PS 6.1): an edit made in the database viewer (Adminer) reaches the next request.

Each test writes with plain SQL, as Adminer does (no API, no engine), then makes ONE student request and checks what
that request shows. Nothing here calls an admin endpoint before the check: admin reads run their own sync, so they
would hide a broken request path. Offline, no model."""

from __future__ import annotations

import threading

import pytest

from prototype.api import db, reasons, views
from prototype.api.engine import world

SID = "S026"


@pytest.fixture(scope="module")
def base(client):
    import os

    with db.cursor() as cur:  # every write below goes to this run's own database, never the shared one
        cur.execute("SELECT current_database() AS d")
        assert cur.fetchone()["d"] == os.environ.get("P1_TEST_DB", "funda_test")
    client.post("/api/admin/reset")
    client.get("/api/admin/edits")  # settle: a first sync after a reset
    yield client
    client.post("/api/admin/reset")  # leave the seed for the next module


def _sql(sql: str, args: tuple = ()) -> None:
    with db.cursor() as cur:  # an autocommit connection, like Adminer's: the trigger is not told to stay quiet
        cur.execute(sql, args)


def _one(sql: str, args: tuple = ()) -> dict:
    with db.cursor() as cur:
        cur.execute(sql, args)
        return dict(cur.fetchone())


def _open_queue() -> int:
    return _one("SELECT count(*) n FROM p1_edit_queue WHERE processed_at IS NULL")["n"]


def _last_audit() -> dict:
    return _one("SELECT * FROM p1_admin_edits ORDER BY id DESC LIMIT 1")


def _set_hours(hours: float) -> None:
    _sql("UPDATE engine.students SET profile_json = jsonb_set(profile_json::jsonb, '{weekly_hours_available}', "
         "to_jsonb(%s::float8))::text WHERE student_id=%s", (hours, SID))


def _course_in_plan(w) -> dict:
    latest = w.store.latest_plan(SID)[1]
    for c in (c for cs in latest.get("semesters", {}).values() for c in cs):
        if c in w.buddy.kg.courses:
            r = _one("SELECT count(*) n FROM kg_courses WHERE course_code=%s", (c,))
            if r["n"]:
                return _one("SELECT id, course_code, name, credits FROM kg_courses WHERE course_code=%s", (c,))
    pytest.skip("no planned course in kg_courses")


def test_engine_triggers_are_installed(base):
    with db.cursor() as cur:
        cur.execute("SELECT tgname FROM pg_trigger WHERE NOT tgisinternal AND tgname LIKE 'p1_engine_%'")
        assert {r["tgname"] for r in cur.fetchall()} == {"p1_engine_students_edit", "p1_engine_evidence_edit"}


def test_profile_edit_in_the_viewer_moves_the_next_plan(base):
    """(a) a profile, and the case "an edit that moves the plan"."""
    w = world()
    v0 = w.latest(SID)[0]
    h0 = w.profile(SID).weekly_hours_available
    hours = 4.0 if h0 > 6 else 20.0
    _set_hours(hours)
    assert _open_queue() == 1, "the trigger queued the viewer's write"
    top = base.get(f"/api/students/{SID}/history", params={"limit": 1}).json()[0]  # the next request
    assert top["version"] == v0 + 1, "the next request already sees the re-plan"
    assert top["trigger"] == reasons.slug("T7_ADMIN_EDIT") and "weekly study time" in top["reason"]
    assert _open_queue() == 0
    a = _last_audit()
    assert (a["source"], a["kind"], a["target"], a["status"]) == ("database", "student", SID, "applied")
    assert a["before"]["weekly_hours_available"] == h0 and a["after"]["weekly_hours_available"] == hours
    assert w.profile(SID).weekly_hours_available == hours
    _set_hours(h0)  # back, through the same loop
    assert base.get(f"/api/students/{SID}/history", params={"limit": 1}).json()[0]["version"] == v0 + 2
    assert w.profile(SID).weekly_hours_available == h0


def test_invalid_profile_edits_in_the_viewer_are_put_back(base):
    w = world()
    v0, p0 = w.latest(SID)[0], w.profile(SID)
    _set_hours(500)  # the API refuses this too
    assert base.get(f"/api/students/{SID}/today").status_code == 200
    a = _last_audit()
    assert a["status"] == "refused" and a["message"].startswith("Put back: weekly hours must be above 0")
    assert w.profile(SID).weekly_hours_available == p0.weekly_hours_available and w.latest(SID)[0] == v0
    _sql("UPDATE engine.students SET profile_json = jsonb_set(profile_json::jsonb, '{cgpa}', '1.23')::text "
         "WHERE student_id=%s", (SID,))  # not a field the admin editor offers
    assert base.get(f"/api/students/{SID}/today").status_code == 200
    a = _last_audit()
    assert a["status"] == "refused" and "can be changed here, not cgpa" in a["message"]
    assert w.profile(SID).model_dump() == p0.model_dump() and w.latest(SID)[0] == v0
    _sql("UPDATE engine.students SET profile_json = 'not json' WHERE student_id=%s", (SID,))
    assert base.get(f"/api/students/{SID}/today").status_code == 200
    assert _last_audit()["status"] == "refused" and w.profile(SID).model_dump() == p0.model_dump()
    n = _one("SELECT count(*) n FROM p1_admin_edits")["n"]
    _sql("UPDATE engine.students SET profile_json = profile_json::jsonb::text WHERE student_id=%s", (SID,))  # a reformat
    assert base.get(f"/api/students/{SID}/today").status_code == 200
    assert _open_queue() == 0 and _one("SELECT count(*) n FROM p1_admin_edits")["n"] == n, "same values: no edit"


def test_score_edit_in_the_viewer_reaches_her_beliefs_on_the_next_request(base):
    """(b) a score: one evidence row, rewritten by hand."""
    w = world()
    assert base.post(f"/api/sim/{SID}/week", json={"quality": "mixed"}).status_code == 200
    ev = w.store.events(SID)[-1]
    new = 0.0 if ev.raw_score >= 50 else 100.0
    before = {t["topic"]: t for t in base.get(f"/api/students/{SID}/model").json()["topics"]}[ev.node_id]
    v0 = w.latest(SID)[0]
    _sql("UPDATE engine.evidence_log SET payload_json = jsonb_set(payload_json::jsonb, '{raw_score}', "
         "to_jsonb(%s::float8))::text WHERE event_id=%s", (new, ev.event_id))
    model = base.get(f"/api/students/{SID}/model").json()  # the next request
    after = {t["topic"]: t for t in model["topics"]}[ev.node_id]
    assert after != before, "her belief on that topic was replayed from the new score"
    assert next(e for e in model["evidence"] if e["event_id"] == ev.event_id)["score"] == new
    assert _open_queue() == 0
    a = _last_audit()
    assert (a["source"], a["kind"], a["target"], a["status"]) == ("database", "score", SID, "applied")
    assert a["before"]["score"] == ev.raw_score and a["after"]["score"] == new
    status = a["replans"][0]["status"]
    assert status in ("replanned", "unchanged") and (w.latest(SID)[0] == v0 + 1) == (status == "replanned")
    # an invalid score is put back, with her beliefs as they were
    _sql("UPDATE engine.evidence_log SET payload_json = jsonb_set(payload_json::jsonb, '{raw_score}', '150')::text "
         "WHERE event_id=%s", (ev.event_id,))
    assert {t["topic"]: t for t in base.get(f"/api/students/{SID}/model").json()["topics"]}[ev.node_id] == after
    a = _last_audit()
    assert a["status"] == "refused" and "between 0 and 100" in a["message"]
    assert next(e for e in w.store.events(SID) if e.event_id == ev.event_id).raw_score == new


def test_course_edit_in_the_viewer_reaches_the_next_reply_and_changes_no_plan(base):
    """(c) a course, and the case "an edit that changes nothing": a new name reaches the next reply, every student
    who plans the course is checked, and no plan moves (the log says so, and no new change card appears)."""
    w = world()
    c = _course_in_plan(w)
    code, name0 = c["course_code"], c["name"]
    v0 = w.latest(SID)[0]
    _sql("UPDATE kg_courses SET name=%s WHERE id=%s", ("Renamed in the viewer", c["id"]))
    sem = base.get(f"/api/students/{SID}/plan/semester").json()  # the next request
    assert "Renamed in the viewer" in str(sem)
    assert w.buddy.kg.courses[code].title == "Renamed in the viewer"
    assert _open_queue() == 0
    a = _last_audit()
    assert (a["source"], a["kind"], a["target"], a["status"]) == ("database", "course", code, "applied")
    assert a["replans"] and all(r["status"] == "unchanged" for r in a["replans"]), "a name moves no plan"
    assert base.get(f"/api/students/{SID}/history", params={"limit": 1}).json()[0]["version"] == v0
    assert w.latest(SID)[0] == v0
    _sql("UPDATE kg_courses SET name=%s WHERE id=%s", (name0, c["id"]))
    assert name0 in str(base.get(f"/api/students/{SID}/plan/semester").json())


def test_an_edit_made_while_a_reply_is_in_flight(base, monkeypatch):
    """The in-flight reply finishes on what it started with; the next request sees the edit."""
    w = world()
    v0 = w.latest(SID)[0]
    h0 = w.profile(SID).weekly_hours_available
    hours = 4.0 if h0 > 6 else 20.0
    started, release = threading.Event(), threading.Event()
    orig = views.today

    def gated(world_, sid, minutes):
        if sid == SID and not release.is_set():
            with world_.lock:  # a reply mid-way through, holding the world
                started.set()
                assert release.wait(30)
        return orig(world_, sid, minutes)

    monkeypatch.setattr(views, "today", gated)
    out: dict = {}
    a = threading.Thread(target=lambda: out.__setitem__("a", base.get(f"/api/students/{SID}/today")))
    a.start()
    assert started.wait(30), "the first reply is in flight"
    _set_hours(hours)  # the viewer writes while it is
    b = threading.Thread(target=lambda: out.__setitem__("b", base.get(f"/api/students/{SID}/history", params={"limit": 1})))
    b.start()  # the next request: its sync waits for the world
    release.set()
    a.join(30)
    b.join(30)
    assert out["a"].status_code == 200, out["a"].text
    assert out["b"].status_code == 200 and out["b"].json()[0]["version"] == v0 + 1
    assert _open_queue() == 0 and _last_audit()["status"] == "applied"
    _set_hours(h0)
    assert base.get(f"/api/students/{SID}/today").status_code == 200 and w.profile(SID).weekly_hours_available == h0
