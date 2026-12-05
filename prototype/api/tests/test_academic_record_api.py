"""T198 routes, reset, and the academic-record edit loop on Postgres."""

from concurrent.futures import ThreadPoolExecutor
from threading import Event

import pytest
from fastapi.testclient import TestClient

from prototype.api import admin_edit, db, pgshim
from prototype.api.engine import world
from experiments.prototype_1_3.orchestrator import PlanInvalid

SID = "S026"
RECORD = f"/api/students/{SID}/record"
ADMIN = f"/api/admin/edit/record/{SID}"
PLAN = f"/api/students/{SID}/plan/semester"


@pytest.fixture(scope="module")
def api(client):
    reset = client.post("/api/admin/reset")
    assert reset.status_code == 200, reset.text
    yield client
    client.post("/api/admin/reset")


def test_reset_restores_seed_transcript_and_discards_revisions(api):
    response = api.get(RECORD)
    assert response.status_code == 200, response.text
    baseline = response.json()
    assert len(baseline["credits_done_by_term"]) >= 3
    assert {row["source"] for row in baseline["records"]} == {"transcript"}
    row = baseline["records"][0]
    edited = api.patch(RECORD, json={
        "term": row["term"], "course_code": row["course_code"], "expected_revision": 1,
        "grade": 7.5 if row["grade"] != 7.5 else 8,
    })
    assert edited.status_code == 200, edited.text
    assert edited.json()["row"]["revision"] == 2
    reset = api.post("/api/admin/reset")
    assert reset.status_code == 200, reset.text
    assert api.get(RECORD).json() == baseline
    assert len(world().store.academic_record_history(SID, row["term"], row["course_code"])) == 1


def test_student_add_patch_history_and_validation(api):
    body = {"term": 2, "course_code": "RECORD-TEST-1", "credits": 2.5, "grade_scale": 10,
            "grade": 3, "result": "failed", "backlog": True}
    r = api.post(RECORD, json=body)
    assert r.status_code == 201, r.text
    assert r.json()["row"]["source"] == "student"
    assert api.post(RECORD, json=body).status_code == 409
    key = {"term": 2, "course_code": body["course_code"], "expected_revision": 1}
    assert api.patch(RECORD, json={**key, "grade": 12}).status_code == 422
    assert api.patch(RECORD, json={**key, "grade": None}).status_code == 422
    assert api.patch(RECORD, json={**key, "source": "admin", "grade": 8}).status_code == 422
    r = api.patch(RECORD, json={**key, "grade": 8, "result": "passed", "backlog": False})
    assert r.status_code == 200, r.text
    assert r.json()["row"]["revision"] == 2
    assert api.patch(RECORD, json={**key, "grade": 9}).status_code == 409
    assert api.patch(RECORD, json={**key, "course_code": "ABSENT", "grade": 8}).status_code == 404
    found = api.get(RECORD, params={"term": 2, "course_code": body["course_code"]}).json()
    assert [(row["grade"], row["revision"]) for row in found["history"]] == [(3, 1), (8, 2)]
    assert api.get("/api/students/ABSENT/record").status_code == 404


def test_admin_edit_replans_and_the_next_plan_reads_the_record(api):
    # Credit a course the live plan would otherwise schedule.
    before = api.get(PLAN).json()
    course = next(c for semester in before["semesters"] if not semester["current"]
                  for c in semester["courses"] if c["compulsory"] and c["code"] not in before["completed"])
    code = course["code"]
    body = {"term": 4, "course_code": code, "credits": course["credits"], "grade_scale": 10,
            "grade": 3, "result": "failed"}
    added = api.post(RECORD, json=body)
    assert added.status_code == 201, added.text
    before = api.get(PLAN).json()
    r = api.patch(ADMIN, json={"term": 4, "course_code": code, "expected_revision": 1,
                               "grade": 8, "result": "passed"})
    assert r.status_code == 200, r.text
    assert r.json()["audit"]["after"]["source"] == "admin"
    assert r.json()["audit"]["before"]["source"] == "student"
    after = api.get(PLAN).json()
    assert after["version"] > before["version"]
    assert code in after["completed"]
    assert all(code != c["code"] for s in after["semesters"] for c in s["courses"])
    assert world().store.plan_history(SID)[-1]["trigger"] == "T7_ADMIN_EDIT"


def test_viewer_edit_is_validated_appended_and_read_on_the_next_request(api):
    plan = api.get(PLAN).json()
    course = next(c for semester in plan["semesters"] if not semester["current"]
                  for c in semester["courses"] if c["compulsory"] and c["code"] not in plan["completed"])
    code = course["code"]
    added = api.post(RECORD, json={"term": 4, "course_code": code, "credits": course["credits"],
                                  "grade_scale": 10, "grade": 3, "result": "failed"})
    assert added.status_code == 201, added.text
    version = api.get(PLAN).json()["version"]
    key = (SID, 4, code)
    with db.cursor() as cur:
        cur.execute("UPDATE engine.academic_record_current SET grade=8, result='passed' "
                    "WHERE student_id=%s AND term=%s AND course_code=%s", key)
    assert code not in world().profile(SID).completed_courses
    after = api.get(PLAN)
    assert after.status_code == 200, after.text
    assert after.json()["version"] > version
    assert code in after.json()["completed"]
    assert all(code != c["code"] for s in after.json()["semesters"] for c in s["courses"])
    history = {"term": 4, "course_code": code}
    response = api.get(RECORD, params=history)
    assert response.status_code == 200, response.text
    revisions = response.json()["history"]
    assert [(r["grade"], r["source"], r["revision"]) for r in revisions] == [(3, "student", 1), (8, "admin", 2)]
    with db.cursor() as cur:
        cur.execute("UPDATE engine.academic_record_current SET grade=100 "
                    "WHERE student_id=%s AND term=%s AND course_code=%s", key)
    assert api.get(PLAN).json()["version"] == after.json()["version"]
    assert api.get(RECORD, params=history).json()["history"] == revisions
    audits = api.get("/api/admin/edits").json()["rows"]
    assert any(a["source"] == "database" and a["kind"] == "record" and a["status"] == "refused" for a in audits)


def test_empty_viewer_queue_and_noop_viewer_edit_do_not_replan(api, monkeypatch):
    before = api.get(PLAN).json()["version"]
    row = api.get(RECORD).json()["records"][0]
    calls = []
    lookups = []
    replan = world().buddy._replan_macro
    execute = pgshim.PgConn.execute

    def track_replan(*args, **kwargs):
        calls.append((args, kwargs))
        return replan(*args, **kwargs)

    def track_lookup(self, sql, params=None):
        if sql.startswith("SELECT") and "FROM academic_record_pending" in sql:
            lookups.append(params)
        return execute(self, sql, params)

    monkeypatch.setattr(world().buddy, "_replan_macro", track_replan)
    monkeypatch.setattr(pgshim.PgConn, "execute", track_lookup)
    assert api.get(PLAN).json()["version"] == before
    assert lookups == [(SID,)]
    with db.cursor() as cur:
        cur.execute("UPDATE engine.academic_record_current SET grade=grade "
                    "WHERE student_id=%s AND term=%s AND course_code=%s", (SID, row["term"], row["course_code"]))
    assert api.get(PLAN).json()["version"] == before
    assert lookups == [(SID,), (SID,)]
    assert calls == []


def _queue_grade(row, grade, result="passed"):
    with db.cursor() as cur:
        cur.execute("UPDATE engine.academic_record_current SET grade=%s, result=%s "
                    "WHERE student_id=%s AND term=%s AND course_code=%s",
                    (grade, result, SID, row["term"], row["course_code"]))
        assert cur.rowcount == 1


def _pending_edits():
    with db.cursor() as cur:
        cur.execute("SELECT * FROM engine.academic_record_pending WHERE student_id=%s ORDER BY id", (SID,))
        return cur.fetchall()


def test_viewer_audit_failure_rolls_back_record_and_keeps_edit_queued(api, monkeypatch):
    plan = api.get(PLAN).json()
    course = next(c for semester in plan["semesters"] if not semester["current"]
                  for c in semester["courses"] if c["compulsory"] and c["code"] not in plan["completed"])
    added = api.post(RECORD, json={"term": 4, "course_code": course["code"], "credits": course["credits"],
                                  "grade_scale": 10, "grade": 3, "result": "failed"})
    assert added.status_code == 201, added.text
    row = added.json()["row"]
    w = world()
    states, plans = w.states(SID), w.store.plan_history(SID)
    audits = api.get("/api/admin/edits").json()["rows"]
    _queue_grade(row, 8)
    queued = _pending_edits()
    assert len(queued) == 1
    audit = admin_edit._audit

    def fail_audit(*args, **kwargs):
        audit(*args, **kwargs)
        raise RuntimeError("injected failure after the audit insert")

    with monkeypatch.context() as patch:
        patch.setattr(admin_edit, "_audit", fail_audit)
        response = TestClient(api.app, raise_server_exceptions=False).get(PLAN)
    assert response.status_code == 500, response.text
    assert _pending_edits() == queued
    assert [r.model_dump() for r in w.store.academic_record_history(SID, row["term"], row["course_code"])] == [row]
    assert w.states(SID) == states
    assert w.store.plan_history(SID) == plans
    assert api.get("/api/admin/edits").json()["rows"] == audits

    retried = api.get(PLAN)
    assert retried.status_code == 200, retried.text
    assert course["code"] in retried.json()["completed"]
    assert not _pending_edits()
    new_audits = [r for r in api.get("/api/admin/edits").json()["rows"] if r not in audits]
    assert len(new_audits) == 1
    assert new_audits[0]["after"]["revision"] == 2


def test_viewer_edit_fetched_before_reset_cannot_claim_reused_queue_id(api, monkeypatch):
    reset = api.post("/api/admin/reset")
    assert reset.status_code == 200, reset.text
    first, second = api.get(RECORD).json()["records"][:2]
    _queue_grade(first, 6 if first["grade"] != 6 else 7)
    fetched, resume = Event(), Event()
    execute = pgshim.PgConn.execute
    fetched_ids = []

    def pause_after_lookup(self, sql, params=None):
        result = execute(self, sql, params)
        if sql.startswith("SELECT") and "FROM academic_record_pending" in sql and not fetched.is_set():
            rows = result.fetchall()
            fetched_ids.append(rows[0]["id"])
            fetched.set()
            assert resume.wait(30), "request was never resumed after reset"
            return pgshim.Cursor(rows, result.rowcount, result.lastrowid)
        return result

    monkeypatch.setattr(pgshim.PgConn, "execute", pause_after_lookup)
    with ThreadPoolExecutor(max_workers=1) as pool:
        request = pool.submit(api.get, PLAN)
        try:
            assert fetched.wait(30), "request never fetched the pre-reset edit"
            reset = api.post("/api/admin/reset")
            assert reset.status_code == 200, reset.text
            assert not _pending_edits()
            _queue_grade(second, 7 if second["grade"] != 7 else 8)
            queued = _pending_edits()
            assert [r["id"] for r in queued] == fetched_ids
        finally:
            resume.set()
        response = request.result(timeout=30)
    assert response.status_code == 200, response.text
    assert _pending_edits() == queued
    for row in (first, second):
        history = world().store.academic_record_history(SID, row["term"], row["course_code"])
        assert [r.model_dump() for r in history] == [row]
    next_plan = api.get(PLAN)
    assert next_plan.status_code == 200, next_plan.text
    history = world().store.academic_record_history(SID, second["term"], second["course_code"])
    assert history[-1].grade == queued[0]["changes"]["grade"]
    assert not _pending_edits()


def test_invalid_replan_rolls_back_record_and_beliefs(api, monkeypatch):
    baseline = api.get(RECORD).json()
    row = baseline["records"][0]
    w = world()
    states = w.states(SID)
    version = w.latest(SID)[0]

    def reject_plan(*args, **kwargs):
        raise PlanInvalid("forced invalid plan")

    monkeypatch.setattr(w.buddy, "_replan_macro", reject_plan)
    response = api.patch(ADMIN, json={
        "term": row["term"], "course_code": row["course_code"], "expected_revision": row["revision"],
        "grade": 7 if row["grade"] != 7 else 8,
    })
    assert response.status_code == 422, response.text
    assert api.get(RECORD).json() == baseline
    assert w.states(SID) == states
    assert w.latest(SID)[0] == version


def test_examination_check_in_chat_writes_no_academic_marks(api):
    from prototype.api import memory_store

    before = api.get(RECORD)
    assert before.status_code == 200, before.text
    w = world()
    evidence = w.store.events(SID)
    memories = memory_store.rows(SID, ("active", "pending"))
    response = api.post("/api/professor/turn", json={
        "student_id": SID, "text": "The mid-sem felt shaky. I scored 37 out of 41.",
    })
    assert response.status_code == 200, response.text
    assert api.get(RECORD).json() == before.json()
    assert w.store.events(SID) == evidence
    assert memory_store.rows(SID, ("active", "pending")) == memories


def test_a_grade_edit_moves_the_cgpa_and_the_degree_page(api):
    from experiments.prototype_1_3.academic_record import record_cpi

    degree = f"/api/students/{SID}/plan/degree"
    rows = api.get(RECORD).json()["records"]
    row = max(rows, key=lambda r: r["grade"] / r["grade_scale"])
    start = api.get(degree).json()["cpi"]
    low = api.patch(ADMIN, json={"term": row["term"], "course_code": row["course_code"],
                                 "expected_revision": row["revision"], "grade": 4})
    assert low.status_code == 200, low.text
    latest = world().store.latest_academic_record(SID)
    lowered = api.get(degree).json()["cpi"]
    assert lowered < start and lowered == record_cpi(latest) == world().profile(SID).cgpa
    # the student's own edit goes through the same path and brings it back
    back = api.patch(RECORD, json={"term": row["term"], "course_code": row["course_code"],
                                   "expected_revision": low.json()["row"]["revision"], "grade": row["grade"]})
    assert back.status_code == 200, back.text
    assert api.get(degree).json()["cpi"] == record_cpi(world().store.latest_academic_record(SID))
