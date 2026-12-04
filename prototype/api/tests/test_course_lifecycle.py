"""Reset/replay and live thread behavior for course catalogue changes."""

from __future__ import annotations

from prototype.api import db

API = "/api/admin/course-changes"


def _rows(sql, args=()):
    with db.cursor() as cur:
        cur.execute(sql, args)
        return cur.fetchall()


def _course_hashes():
    return {r["id"]: r["digest"] for r in _rows(
        "SELECT c.id, md5(to_jsonb(c)::text) AS digest FROM kg_courses c ORDER BY c.id")}


def _revert(client, change_id):
    response = client.post(f"{API}/{change_id}/revert")
    assert response.status_code == 200, response.text


def _new_course(client):
    response = client.get(API + "/examples")
    assert response.status_code == 200, response.text
    return response.json()["1-new-course"]


def test_course_add_and_replay_leave_existing_course_rows_unchanged(client):
    before = _course_hashes()
    response = client.post(API + "/apply", json=_new_course(client))
    assert response.status_code == 200, response.text
    out = response.json()
    try:
        after_apply = _course_hashes()
        assert set(after_apply) - set(before) == {"CSX90"}
        assert {course: after_apply[course] for course in before} == before

        replay = client.post(API + "/replay")
        assert replay.status_code == 200, replay.text
        assert _course_hashes() == after_apply
    finally:
        _revert(client, out["id"])
    assert _course_hashes() == before


def test_course_change_is_used_by_next_turn_in_the_same_thread(client, monkeypatch):
    from prototype.api.engine import world
    from prototype.api import professor

    sid = world().student_ids[0]
    opened = client.post(f"/api/students/{sid}/threads", json={"kind": "dock"})
    assert opened.status_code == 200, opened.text
    tid = opened.json()["id"]
    first = client.post("/api/professor/turn", json={"student_id": sid, "thread_id": tid, "text": "Hi"})
    assert first.status_code == 200, first.text

    response = client.post(API + "/apply", json=_new_course(client))
    assert response.status_code == 200, response.text
    out = response.json()
    turn_worlds = []
    turn = professor.turn

    def observe_world(w, student_id, text, *args, **kwargs):
        if text == "What is CSX90?":
            turn_worlds.append(w)
        return turn(w, student_id, text, *args, **kwargs)

    monkeypatch.setattr(professor, "turn", observe_world)
    try:
        second = client.post("/api/professor/turn", json={
            "student_id": sid, "thread_id": tid, "text": "What is CSX90?"})
        assert second.status_code == 200, second.text
        reply = second.json()
        assert reply["thread_id"] == tid
        assert len(turn_worlds) == 1
        assert turn_worlds[0] is world()
        assert "CSX90" in turn_worlds[0].kg.courses
        assert "crypto_aes" in turn_worlds[0].kg.micro
    finally:
        _revert(client, out["id"])
        client.post(f"/api/threads/{tid}/close", json={"reason": "lesson_done"})


def test_reset_clears_course_changes_and_restores_the_catalogue(client):
    before = _course_hashes()
    change = _new_course(client)
    change["ops"][0]["topics"].append({"id": "reset_unmapped", "name": "Unmatched reset example"})
    change["ops"].extend([
        {"op": "remove_course", "id": "CSX12"},
        {"op": "set_available", "id": "CSX13", "available": False},
    ])
    applied = client.post(API + "/apply", json=change)
    assert applied.status_code == 200, applied.text
    change_id = applied.json()["id"]
    try:
        codes = _course_hashes()
        assert "CSX90" in codes and "CSX12" not in codes and "CSX13" not in codes
        assert _rows("SELECT 1 FROM p1_unmapped_topics WHERE topic_id = 'reset_unmapped'")
        assert _rows("SELECT 1 FROM p1_course_availability WHERE course_id = 'CSX13' AND NOT available")

        reset = client.post("/api/admin/reset")
        assert reset.status_code == 200, reset.text
        assert change_id in reset.json()["course_changes_undone"]
        assert _course_hashes() == before
        assert not _rows("SELECT 1 FROM p1_course_changes")
        assert not _rows("SELECT 1 FROM p1_unmapped_topics")
        assert not _rows("SELECT 1 FROM p1_course_availability")
    finally:
        if _rows("SELECT 1 FROM p1_course_changes WHERE id = %s AND status = 'applied'", (change_id,)):
            _revert(client, change_id)


def test_a_reply_that_started_before_a_course_change_finishes_and_says_so(client, monkeypatch):
    """R8 (R-379): the reply is not dropped; it carries course_data_changed, and a quiet turn does not."""
    from prototype.api import course_changes, main, professor

    sid = sorted(main.world().student_ids)[0]

    def edit_during_reply(*a, **k):
        course_changes.reload_planner()  # what apply does after a course change
        return {"text": "done", "kind": "words"}

    monkeypatch.setattr(professor, "turn", edit_during_reply)
    body = {"student_id": sid, "text": "hello", "session_id": "s-r8"}
    r = client.post("/api/professor/turn", json=body)
    assert r.status_code == 200, r.text
    assert r.json()["text"] == "done" and r.json()["course_data_changed"] is True

    monkeypatch.setattr(professor, "turn", lambda *a, **k: {"text": "quiet", "kind": "words"})
    r = client.post("/api/professor/turn", json=body)
    assert r.status_code == 200 and "course_data_changed" not in r.json()
