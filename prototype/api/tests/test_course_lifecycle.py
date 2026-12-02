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


def _where(sid: str, code: str):
    from prototype.api.engine import world

    latest = world().store.latest_plan(sid)
    if not latest:
        return None
    return next((int(semester) for semester, courses in latest[1].get("semesters", {}).items()
                 if code in courses), None)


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


def test_reset_replays_course_change_before_regenerating_plans(client):
    response = client.post(API + "/apply", json=_new_course(client))
    assert response.status_code == 200, response.text
    out = response.json()
    try:
        placed = [sid for sid in (out["follow_up"].get("replans") or {}) if _where(sid, "CSX90")]
        assert placed, out["follow_up"]
        reset = client.post("/api/admin/reset")
        assert reset.status_code == 200, reset.text
        assert _rows("SELECT 1 AS x FROM kg_courses WHERE id = 'CSX90'")
        assert any(_where(sid, "CSX90") for sid in placed)
    finally:
        _revert(client, out["id"])
    assert not _rows("SELECT 1 AS x FROM kg_courses WHERE id = 'CSX90'")
