"""p1.1 C1: admin edits that take effect (PS 6.1): profile, score, course, question, the audit log, and edits made
in the database viewer (the trigger and its queue). Offline, no model."""

from __future__ import annotations

import pytest

from prototype.api import db, kg_read, reasons
from prototype.api.engine import world

SID = "S026"


@pytest.fixture(scope="module")
def base(client):
    client.post("/api/admin/reset")
    client.get("/api/admin/edits")  # settle: a first sync after a reset
    return client


def _course_in_plan(w):
    """A catalogue course that SID's plan holds, and its kg_courses row."""
    latest = w.store.latest_plan(SID)[1]
    codes = [c for cs in latest.get("semesters", {}).values() for c in cs]
    with db.cursor() as cur:
        for c in codes:
            if c in w.buddy.kg.courses:
                cur.execute("SELECT course_code, name, credits FROM kg_courses WHERE course_code=%s", (c,))
                r = cur.fetchone()
                if r:
                    return dict(r)
    pytest.skip("no planned course in kg_courses")


def _question_in_plan(w):
    latest = w.store.latest_plan(SID)[1]
    for b in latest["week"]["blocks"]:
        for it in b["items"]:
            qid = kg_read.question_id(it["id"])
            k = kg_read.key_for(qid)
            if k and k[0].gradable and k[0].format == "mcq" and it["activity"] == "quiz_item":
                return qid
    pytest.skip("no gradable mcq in the week")


def test_the_trigger_is_installed(base):
    with db.cursor() as cur:
        cur.execute("SELECT tgname FROM pg_trigger WHERE NOT tgisinternal AND tgname LIKE 'p1_kg_%'")
        assert {r["tgname"] for r in cur.fetchall()} == {"p1_kg_courses_edit", "p1_kg_questions_edit", "p1_kg_answers_edit"}


def test_profile_edit_replans_with_the_admin_reason_and_is_audited(base):
    w = world()
    v0 = w.latest(SID)[0]
    old = w.profile(SID)
    goal = next(g for g in w.buddy.kg.goals if g != old.goal_id and w.buddy.kg.goals[g].targets)
    r = base.patch(f"/api/admin/edit/student/{SID}", json={"goal_id": goal, "weekly_hours_available": 11})
    assert r.status_code == 200, r.text
    j = r.json()
    assert j["audit"]["kind"] == "student" and j["audit"]["before"]["goal_id"] == old.goal_id and j["audit"]["after"]["goal_id"] == goal
    assert j["audit"]["students_checked"] == 1 and j["message"]
    assert w.profile(SID).goal_id == goal and w.profile(SID).weekly_hours_available == 11
    assert w.latest(SID)[0] == v0 + 1
    assert w.store.plan_history(SID)[-1]["trigger"] == "T7_ADMIN_EDIT"
    jr = base.get(f"/api/admin/journey/{SID}").json()
    last = [x for x in jr["timeline"] if x["kind"] == "change"][-1]
    assert last["why"] == reasons.sentence("T7_ADMIN_EDIT")
    log = base.get("/api/admin/edits").json()
    assert log["rows"][0]["id"] == j["audit"]["id"] and log["rows"][0]["students_replanned"] == 1
    assert log["count"] >= 1 and log["tag"] and log["students"]["count"]


def test_claimed_skills_edit_changes_her_priors(base):
    w = world()
    topic = sorted(w.buddy.kg.micro)[0]
    r = base.patch(f"/api/admin/edit/student/{SID}", json={"self_declared_skills": {topic: 0.9}})
    assert r.status_code == 200, r.text
    assert w.profile(SID).self_declared_skills == {topic: 0.9}
    assert r.json()["audit"]["after"]["self_declared_skills"] == {topic: 0.9}


@pytest.mark.parametrize("body,fragment", [
    ({}, "Nothing to change"),
    ({"goal_id": "GOAL_NOPE"}, "Unknown goal"),
    ({"self_declared_skills": {"no_such_topic": 0.5}}, "Not a topic"),
    ({"self_declared_skills": {"x": 2}}, "Not a topic"),
])
def test_invalid_profile_edits_are_refused_with_a_message(base, body, fragment):
    n = base.get("/api/admin/edits").json()["count"]
    r = base.patch(f"/api/admin/edit/student/{SID}", json=body)
    assert r.status_code == 422 and fragment in r.json()["detail"]
    assert base.get("/api/admin/edits").json()["count"] == n, "a refused edit leaves no audit row"


def _says(r, fragment):
    assert r.status_code == 422, r.text
    assert isinstance(r.json()["detail"], str) and fragment in r.json()["detail"], r.json()


def test_year_edit_moves_her_semester_and_replans(base):
    w = world()
    p = w.profile(SID)
    year = 1 if p.year != 1 else 2
    r = base.patch(f"/api/admin/edit/student/{SID}", json={"year": year})
    assert r.status_code == 200, r.text
    q = w.profile(SID)
    assert q.year == year and q.current_semester == 2 * year - 1
    a = r.json()["audit"]
    assert a["before"]["current_semester"] == p.current_semester and a["after"]["current_semester"] == 2 * year - 1
    assert w.store.plan_history(SID)[-1]["trigger"] == "T7_ADMIN_EDIT"
    back = base.patch(f"/api/admin/edit/student/{SID}", json={"year": p.year})
    assert back.status_code == 200, back.text


def test_out_of_range_profile_values_and_unknown_student(base):
    _says(base.patch(f"/api/admin/edit/student/{SID}", json={"weekly_hours_available": -3}), "Weekly hours")
    _says(base.patch(f"/api/admin/edit/student/{SID}", json={"year": 99}), "Year must be")
    assert base.patch("/api/admin/edit/student/NOPE", json={"year": 2}).status_code == 404
    assert base.patch(f"/api/admin/edit/student/{SID}~ff", json={"year": 2}).status_code == 404
    same = world().profile(SID).weekly_hours_available
    r = base.patch(f"/api/admin/edit/student/{SID}", json={"weekly_hours_available": same})
    assert r.status_code == 422 and "already" in r.json()["detail"]


def test_score_edit(base):
    w = world()
    base.post(f"/api/sim/{SID}/week", json={"quality": "mixed"})
    ev = w.store.events(SID)[0]
    new = 0.0 if ev.raw_score >= 50 else 100.0
    r = base.post("/api/admin/edit/score", json={"student_id": SID, "event_id": ev.event_id, "score": new})
    assert r.status_code == 200, r.text
    a = r.json()["audit"]
    assert a["kind"] == "score" and a["before"]["score"] == ev.raw_score and a["after"]["score"] == new
    assert next(e for e in w.store.events(SID) if e.event_id == ev.event_id).raw_score == new
    assert base.post("/api/admin/edit/score", json={"student_id": SID, "event_id": ev.event_id, "score": new}).status_code == 422
    assert base.post("/api/admin/edit/score", json={"student_id": SID, "event_id": 99999999, "score": 10}).status_code == 422
    _says(base.post("/api/admin/edit/score", json={"student_id": SID, "event_id": ev.event_id, "score": 150}), "between 0 and 100")
    assert base.post("/api/admin/edit/score", json={"student_id": "NOPE", "event_id": 1, "score": 10}).status_code == 404


def test_course_edit_reaches_postgres_memory_caches_and_plans(base):
    w = world()
    c = _course_in_plan(w)
    code, cr0 = c["course_code"], float(c["credits"])
    r = base.patch(f"/api/admin/edit/course/{code}", json={"credits": cr0 + 1, "name": "Renamed in a test"})
    assert r.status_code == 200, r.text
    a = r.json()["audit"]
    assert a["kind"] == "course" and a["before"]["credits"] == cr0 and a["after"]["credits"] == cr0 + 1
    assert a["students_checked"] >= 1 and all(x["status"] in ("replanned", "unchanged") for x in a["replans"])
    assert w.buddy.kg.courses[code].credits == cr0 + 1 and w.buddy.kg.courses[code].title == "Renamed in a test"
    assert kg_read.course_names()[code]["name"] == "Renamed in a test"
    with db.cursor() as cur:
        cur.execute("SELECT name, credits FROM kg_courses WHERE course_code=%s", (code,))
        assert float(cur.fetchone()["credits"]) == cr0 + 1
        cur.execute("SELECT count(*) n FROM p1_edit_queue WHERE processed_at IS NULL")
        assert cur.fetchone()["n"] == 0, "the API's own write doesn't go through the queue"
    for body, words in (({"credits": 0}, "Credits must"), ({"credits": 99}, "Credits must"), ({"name": "  "}, "can't be empty"),
                        ({}, "Nothing to change")):
        _says(base.patch(f"/api/admin/edit/course/{code}", json=body), words)
    assert base.patch("/api/admin/edit/course/NOPE", json={"credits": 3}).status_code == 404
    assert base.patch(f"/api/admin/edit/course/{code}", json={"credits": cr0 + 1}).status_code == 422  # already so
    back = base.patch(f"/api/admin/edit/course/{code}", json={"credits": cr0, "name": c["name"]})
    assert back.status_code == 200 and w.buddy.kg.courses[code].credits == cr0


def test_question_edit_text_key_and_retire(base):
    w = world()
    qid = _question_in_plan(w)
    q = kg_read._row(qid)
    old_text, old_key = q["question_text"], q["answer"]
    new_key = next(c for c in "ABCD" if c != old_key.strip())
    r = base.patch(f"/api/admin/edit/question/{qid}", json={"question_text": (old_text or "") + " (edited)", "answer": new_key})
    assert r.status_code == 200, r.text
    assert kg_read._row(qid)["answer"] == new_key and kg_read._row(qid)["question_text"].endswith("(edited)")
    assert r.json()["audit"]["kind"] == "question" and SID in {x["student"] for x in r.json()["audit"]["replans"]}
    assert base.patch(f"/api/admin/edit/question/{qid}", json={"answer": "Z"}).status_code == 422
    assert "can't be read" in base.patch(f"/api/admin/edit/question/{qid}", json={"answer": "Z"}).json()["detail"]
    assert base.patch(f"/api/admin/edit/question/{qid}", json={"question_text": " "}).status_code == 422
    assert base.patch("/api/admin/edit/question/q_nope", json={"answer": "A"}).status_code == 404
    assert base.patch(f"/api/admin/edit/question/{qid}", json={"retired": False}).status_code == 422  # not retired yet
    held = [i for i in w.buddy.kg.resources if w.wraps(i, qid)]
    assert held
    r = base.patch(f"/api/admin/edit/question/{qid}", json={"retired": True})
    assert r.status_code == 200, r.text
    assert not [i for i in w.buddy.kg.resources if w.wraps(i, qid)], "retired: out of the catalogue"
    assert base.patch(f"/api/admin/edit/question/{qid}", json={"retired": True}).status_code == 422
    plan = w.store.latest_plan(SID)[1]
    assert qid not in str(plan["week"]), "and out of her week"
    r = base.patch(f"/api/admin/edit/question/{qid}", json={"retired": False, "answer": old_key, "question_text": old_text})
    assert r.status_code == 200, r.text
    assert sorted(i for i in w.buddy.kg.resources if w.wraps(i, qid)) == sorted(held)
    assert kg_read._row(qid)["answer"] == old_key


def test_an_edit_in_the_database_viewer_is_caught_replanned_and_audited(base):
    w = world()
    c = _course_in_plan(w)
    code, cr0 = c["course_code"], float(c["credits"])
    with db.cursor() as cur:  # what Adminer does: a plain UPDATE, no API, no engine
        cur.execute("UPDATE kg_courses SET credits=%s WHERE course_code=%s", (cr0 + 2, code))
        cur.execute("SELECT count(*) n FROM p1_edit_queue WHERE processed_at IS NULL")
        assert cur.fetchone()["n"] >= 1, "the trigger queued it"
    assert w.buddy.kg.courses[code].credits == cr0, "memory still has the old value until the next admin read"
    log = base.get("/api/admin/edits").json()
    top = log["rows"][0]
    assert top["source"] == "database" and top["kind"] == "course" and top["status"] == "applied"
    assert top["after"]["credits"] == cr0 + 2 and top["students_checked"] >= 1
    assert w.buddy.kg.courses[code].credits == cr0 + 2 and log["pending"] == 0
    with db.cursor() as cur:  # an invalid one is put back
        cur.execute("UPDATE kg_courses SET credits=-4 WHERE course_code=%s", (code,))
    top = base.get("/api/admin/edits").json()["rows"][0]
    assert top["status"] == "refused" and "Put back" in top["message"]
    with db.cursor() as cur:
        cur.execute("SELECT credits FROM kg_courses WHERE course_code=%s", (code,))
        assert float(cur.fetchone()["credits"]) == cr0 + 2
        cur.execute("UPDATE kg_courses SET credits=%s WHERE course_code=%s", (cr0, code))
    base.get("/api/admin/edits")
    assert w.buddy.kg.courses[code].credits == cr0


def test_a_database_edit_to_a_question_key_is_caught(base):
    w = world()
    qid = _question_in_plan(w)
    old = kg_read._row(qid)["answer"]
    with db.cursor() as cur:
        cur.execute("UPDATE kg_answers SET answer='Z' WHERE question_id=%s", (qid,))
    top = base.get("/api/admin/edits").json()["rows"][0]
    assert top["status"] == "refused" and top["target"] == qid
    assert kg_read._row(qid)["answer"] == old


def test_a_reset_undoes_edits_in_the_catalogue_too(base):
    w = world()
    c = _course_in_plan(w)
    code, cr0 = c["course_code"], float(c["credits"])
    qid = _question_in_plan(w)
    base.patch(f"/api/admin/edit/course/{code}", json={"credits": cr0 + 3})
    base.patch(f"/api/admin/edit/question/{qid}", json={"retired": True})
    base.post("/api/admin/reset")
    w = world()
    log = base.get("/api/admin/edits").json()
    reverted = [r for r in log["rows"] if r["status"] == "reverted"]
    assert reverted and all("reset" in r["message"] for r in reverted)
    with db.cursor() as cur:
        cur.execute("SELECT credits FROM kg_courses WHERE course_code=%s", (code,))
        assert float(cur.fetchone()["credits"]) == cr0
        cur.execute("SELECT count(*) n FROM p1_retired_questions WHERE question_id=%s", (qid,))
        assert cur.fetchone()["n"] == 0
    assert w.buddy.kg.courses[code].credits == cr0
    assert [i for i in w.buddy.kg.resources if w.wraps(i, qid)], "the question is back"
