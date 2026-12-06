"""CoreLoop as the live learning engine (core_loop_runtime): one question at a time from the week's topic, graded on
the server, recorded once, and its proof seen by the same planning state every screen reads."""

from __future__ import annotations

from prototype.api.tests.test_onboarding import ANSWER_FIELDS, _right


def _topic_with_bank(client, sid):
    """A topic in this student's week with the most question families in CoreLoop's bank (proof needs two practice
    families and a fresh question to confirm)."""
    from prototype.api import db

    topics = [b["topic"] for b in client.get(f"/api/students/{sid}/plan/week").json()["blocks"]]
    with db.cursor() as cur:
        cur.execute("SELECT skill_id, count(DISTINCT family) AS f FROM cl_item WHERE active AND skill_id = ANY(%s)"
                    " GROUP BY skill_id ORDER BY f DESC, skill_id LIMIT 1", (topics,))
        r = cur.fetchone()
    return r and r["skill_id"]


def _student_with_bank(client):
    for s in client.get("/api/students").json():
        if t := _topic_with_bank(client, s["id"]):
            return s["id"], t
    raise AssertionError("no seed student has a week topic with registered questions")


def test_core_loop_is_live_and_proves_a_topic_through_one_question_at_a_time(client):
    from prototype.api import core_loop_runtime

    st = core_loop_runtime.status()  # what /api/admin/status shows under engine.learning
    assert st["engine"] == "core_loop" and st["items"] > 0 and st["topics"] > 0, st

    sid, topic = _student_with_bank(client)
    n = client.post(f"/api/students/{sid}/blocks/{topic}/next")
    assert n.status_code == 200, n.text
    first = n.json()
    q = first["question"]
    assert q and not (ANSWER_FIELDS & set(q)), "the key never reaches the browser before answering"
    again = client.post(f"/api/students/{sid}/blocks/{topic}/next").json()
    assert again["attempt_id"] == first["attempt_id"] and again["resumed"], "a reload gets the same question"

    url = f"/api/students/{sid}/attempts/{first['attempt_id']}/answer"
    right = _right(q["item_id"])
    r = client.post(url, json={"response": right, "seconds": 30})
    assert r.status_code == 200, r.text
    res = r.json()
    assert res["correct"] is True and res["recorded"] and res["state"]["status"] in ("practising", "proven")
    assert client.post(url, json={"response": right, "seconds": 30}).json()["duplicate"], "a retry returns the result"
    wrong = 0 if right != 0 else 1
    assert client.post(url, json={"response": wrong}).status_code == 409, "a different answer can't overwrite"

    proven = False
    for _ in range(25):  # right first time, no hints: S2 readiness, then a fresh unaided confirm
        nx = client.post(f"/api/students/{sid}/blocks/{topic}/next").json()
        if nx["question"] is None:
            break
        out = client.post(f"/api/students/{sid}/attempts/{nx['attempt_id']}/answer",
                          json={"response": _right(nx["question"]["item_id"]), "seconds": 40}).json()
        if out["certified"]:
            assert nx["mode"] == "confirm", "only the confirm question certifies"
            proven = True
            break
    assert proven, "steady right answers prove the topic"

    learning = client.get(f"/api/students/{sid}/learning").json()
    view = next(t for t in learning["topics"] if t["skill_id"] == topic)
    assert view["status"] == "proven" and view["review_due_at"], "a proof starts the FSRS card"
    from prototype.api import views
    from prototype.api.main import world

    assert topic in views.proven_set(world(), sid), "the planner, Today, Plan and You read CoreLoop's proof"


def test_a_proof_from_before_core_loop_is_carried_not_undone(client):
    """A topic proven before CoreLoop first asks on it (onboarding placement, the old engine) stays proven while
    CoreLoop works on it; one practice answer must not un-prove it."""
    from prototype.api import db, views
    from prototype.api.main import world

    w = world()
    with db.cursor() as cur:
        cur.execute("SELECT DISTINCT skill_id FROM cl_item WHERE active")
        banked = {r["skill_id"] for r in cur.fetchall()}
    for s in client.get("/api/students").json():
        sid = s["id"]
        try:
            r = client.get(f"/api/students/{sid}/plan/week")
        except KeyError:  # a seeded student with no plan yet
            continue
        if r.status_code != 200:
            continue
        week = {b["topic"] for b in r.json()["blocks"]} | set(r.json().get("reviews_due") or [])
        with db.cursor() as cur:  # a topic CoreLoop proved itself is not "before CoreLoop": it has nothing to ask until due
            cur.execute("SELECT skill_id FROM cl_skill_state WHERE learner_id=%s", (sid,))
            seen = {r["skill_id"] for r in cur.fetchall()}
        topic = next((t for t in sorted(views.proven_set(w, sid) & banked & week - seen)), None)
        if topic:
            break
    else:
        import pytest

        pytest.skip("no seed student has a proven topic in this week's plan with banked questions")
    nx = client.post(f"/api/students/{sid}/blocks/{topic}/next").json()
    assert nx["question"] is not None, nx
    client.post(f"/api/students/{sid}/attempts/{nx['attempt_id']}/answer",
                json={"response": _right(nx["question"]["item_id"]), "seconds": 30})
    assert topic in views.proven_set(w, sid), "the earlier proof is carried as history"


def test_shown_answers_are_recorded_as_a_reveal_and_off_plan_topics_are_refused(client, monkeypatch):
    sid, topic = _student_with_bank(client)
    nx = client.post(f"/api/students/{sid}/blocks/{topic}/next").json()
    if nx["question"] is not None:
        out = client.post(f"/api/students/{sid}/attempts/{nx['attempt_id']}/answer",
                          json={"response": _right(nx["question"]["item_id"]), "shown": True}).json()
        assert out["correct"] is None and out["recorded"], "a revealed answer is recorded as a give-up, never as right"
        from prototype.api import db

        with db.cursor() as cur:
            cur.execute("SELECT revealed, first_correct, final_correct FROM cl_answer_log WHERE event_id=%s", (nx["attempt_id"],))
            ev = cur.fetchone()
        assert ev == {"revealed": True, "first_correct": False, "final_correct": False}
    assert client.post(f"/api/students/{sid}/blocks/NOT_A_TOPIC/next").status_code == 409
    monkeypatch.setenv("P1_LEARNING_ENGINE", "d017")
    assert client.post(f"/api/students/{sid}/blocks/{topic}/next").status_code == 409, "rollback switches it off"
