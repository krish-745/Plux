"""The core loop as the one learning engine (V2_FINAL_INTEGRATION steps 3 to 4.3): every signal reaches the loop through
the HTTP routes, a new student goes from first answer to a proven topic to a due review, the Arena desk asks one
question at a time, and the host routes that only graded before (rapid fire, mock, topic check, daily deck) also send
their answers to the loop, once."""

from __future__ import annotations

from prototype.api.tests.test_core_loop_runtime import _student_with_bank
from prototype.api.tests.test_onboarding import _right, _wrong


def _log(event_id: str) -> dict | None:
    from prototype.api import db

    with db.cursor() as cur:
        cur.execute("SELECT * FROM cl_answer_log WHERE event_id=%s", (event_id,))
        return cur.fetchone()


def _log_like(prefix: str) -> dict | None:
    from prototype.api import db

    with db.cursor() as cur:
        cur.execute("SELECT * FROM cl_answer_log WHERE event_id LIKE %s", (prefix + ":d%",))
        return cur.fetchone()


def _count(prefix: str, sid: str | None = None) -> int:
    from prototype.api import db

    with db.cursor() as cur:
        cur.execute("SELECT count(*) AS n FROM cl_answer_log WHERE event_id LIKE %s AND (%s::text IS NULL OR learner_id=%s)",
                    (prefix + "%", sid, sid))
        return cur.fetchone()["n"]


def _wrong_of(q: dict):
    return _wrong(q["item_id"], q["format"], q.get("options") or [])


def _next(client, sid, topic, **params):
    r = client.post(f"/api/students/{sid}/blocks/{topic}/next", params=params)
    assert r.status_code == 200, r.text
    return r.json()


def test_a_hint_a_retry_and_a_reveal_each_reach_the_loop_with_their_signals(client):
    from prototype.api import db

    client.post("/api/admin/reset")
    sid, topic = _student_with_bank(client)
    first = _next(client, sid, topic)
    q = first["question"]
    assert q and first["mode"] == "practice" and first["retry"] is False
    aid = first["attempt_id"]
    # a nudge then a worked step, each kind kept on the attempt
    for rung in (1, 2):
        assert client.post(f"/api/students/{sid}/attempts/{aid}/hint", json={"rung": rung}).status_code == 200
    with db.cursor() as cur:
        cur.execute("SELECT hints, hint_kinds FROM cl_attempt WHERE attempt_id=%s", (aid,))
        row = cur.fetchone()
    assert row["hints"] == 2 and row["hint_kinds"] == ["nudge", "step"]
    url = f"/api/students/{sid}/attempts/{aid}/answer"
    miss = client.post(url, json={"response": _wrong_of(q), "seconds": 20}).json()
    assert miss["retry"] is True and miss["recorded"] is False and miss["correct"] is False and "answer" not in miss
    assert _log(aid) is None, "a first miss that can still be retried is not evidence yet"
    assert client.post(url, json={"response": _wrong_of(q), "seconds": 21}).json()["retry"] is True, "sent again"
    again = _next(client, sid, topic)
    assert again["attempt_id"] == aid and again["retry"] and again["hints"] == 2, "a reload keeps the open retry"
    done = client.post(url, json={"response": _right(q["item_id"]), "seconds": 5}).json()
    assert done["correct"] is True and done["recorded"] and done["final"] and done["attempts"] == 2
    ev = _log(aid)
    assert ev["first_correct"] is False and ev["final_correct"] is True and ev["hints"] == 2
    assert ev["revealed"] is False and ev["active_ms"] == 20000, "time of the first try, not the retry"
    assert client.post(url, json={"response": _right(q["item_id"]), "seconds": 5}).json()["duplicate"]

    # a reveal: recorded as a give-up with the first try missed
    nxt = _next(client, sid, topic)
    if nxt["question"] is None:
        return
    bid = nxt["attempt_id"]
    shown = client.post(f"/api/students/{sid}/attempts/{bid}/answer", json={"shown": True, "seconds": 7}).json()
    assert shown["recorded"] is True and shown["shown"] is True and shown["correct"] is None
    ev = _log(bid)
    assert ev["revealed"] is True and ev["first_correct"] is False and ev["final_correct"] is False
    assert ev["active_ms"] == 7000 and ev["hints"] == 0


def test_a_new_student_goes_from_first_answer_to_proof_to_a_due_review(client):
    from prototype.api import core_loop_runtime as cl, views
    from prototype.api.main import world

    client.post("/api/admin/reset")
    w = world()
    sid, topic = _student_with_bank(client)

    def view():
        learning = client.get(f"/api/students/{sid}/learning").json()
        return next((t for t in learning["topics"] if t["skill_id"] == topic), None)

    def play(nx, seconds=40):
        out = client.post(f"/api/students/{sid}/attempts/{nx['attempt_id']}/answer",
                          json={"response": _right(nx["question"]["item_id"]), "seconds": seconds}).json()
        assert out["recorded"] and out["correct"] is True, out
        return out

    nx = _next(client, sid, topic)
    assert nx["mode"] == "practice"
    play(nx)
    s1 = view()["mastery_score"]
    assert s1 > 0, "a right answer moves the mastery score"
    modes, certified, last = [], None, None
    for _ in range(25):
        nx = _next(client, sid, topic)
        if nx["question"] is None:
            break
        modes.append(nx["mode"])
        last = play(nx)
        if last["certified"]:
            certified = nx["mode"]
            break
    assert view()["mastery_score"] > s1 or certified, "more right answers keep moving it"
    assert "confirm" in modes, "a fresh question to confirm the topic comes before proof"
    assert certified == "confirm", "a right, unaided confirm proves the topic"
    v = view()
    assert v["status"] == "proven" and v["review_due_at"]
    assert last["proven_now"] and last["proven_now"][0]["id"] == topic

    # /learning and the dashboard read the same state
    assert topic in views.proven_set(w, sid)
    host = w.states(sid)[topic]
    due = __import__("datetime").datetime.fromisoformat(v["review_due_at"])
    assert abs(host.next_review_day - cl._clock_days(w, sid, due)) < 0.01, "the planner shows the FSRS date"

    # the review becomes due on that date (the loop checks reviews once a day, so from the next calendar day)
    assert topic not in [r["topic"] for r in client.get(f"/api/students/{sid}/learning").json()["reviews_due"]]
    w.set_clock(sid, cl._clock_days(w, sid, due) + 1.5)
    try:
        learning = client.get(f"/api/students/{sid}/learning").json()
        assert topic in [r["topic"] for r in learning["reviews_due"]]
        rv = _next(client, sid, topic)
        assert rv["mode"] in ("review", "review_confirm")
    finally:
        w.set_clock(sid, 0)


def test_the_arena_desk_asks_one_question_at_a_time_through_the_loop(client):
    from prototype.api import arena, db

    client.post("/api/admin/reset")
    sid = next(s["id"] for s in client.get("/api/students").json())
    URL = f"/api/students/{sid}/arena"
    old = client.get(f"{URL}/practice/trees").json()
    assert "loop" not in old and old["questions"], "the old route is still the fixed set"
    desk = client.get(f"{URL}/practice/trees/loop").json()
    assert desk["loop"] is True and desk["topics"] and desk["n"] == arena.PRACTICE["trees"]["n"]
    topic = desk["next_topic"]
    with db.cursor() as cur:
        cur.execute("SELECT count(*) AS n FROM cl_item WHERE active AND skill_id = ANY(%s)", (arena.PRACTICE["trees"]["skills"],))
        banked = cur.fetchone()["n"]
    if not banked:
        import pytest

        pytest.skip("none of the trees desk's topics has questions in the loop's bank")
    assert topic in arena.PRACTICE["trees"]["skills"], "the loop chose a topic of this room"
    # a topic outside the week is allowed when it is one of the room's own, and refused otherwise
    assert client.post(f"/api/students/{sid}/blocks/NOT_A_TOPIC/next", params={"room": "trees"}).status_code == 409
    attempts = []
    for _ in range(arena.PRACTICE["trees"]["n"]):
        nx = _next(client, sid, topic, room="trees")
        if nx["question"] is None:
            break
        aid = nx["attempt_id"]
        assert client.post(f"/api/students/{sid}/attempts/{aid}/hint", json={"rung": 1}).status_code == 200
        out = client.post(f"/api/students/{sid}/attempts/{aid}/answer",
                          json={"response": _right(nx["question"]["item_id"]), "seconds": 9}).json()
        assert out["recorded"] and out["correct"] is True
        attempts.append(aid)
        topic = client.get(f"{URL}/practice/trees/loop").json()["next_topic"] or topic
    assert attempts
    fin = client.post(f"{URL}/practice/trees/finish-loop", json={"attempts": attempts})
    assert fin.status_code == 200, fin.text
    body = fin.json()
    assert body["tried"] == len(attempts) and body["alone"] == 0, "every answer had a hint, so none was alone"
    assert client.post(f"{URL}/practice/trees/finish-loop", json={"attempts": attempts}).json()["run_id"] == body["run_id"]
    home = client.get(URL).json()
    assert home["played"][-1]["state"] == "practice" and home["levels"] == {}
    assert home["solo"]["tried"] >= len(attempts)
    assert client.post(f"{URL}/practice/trees/finish-loop", json={"attempts": ["nope"]}).status_code == 409


def test_the_practise_flag_returns_the_old_desk(client, monkeypatch):
    sid = client.get("/api/students").json()[0]["id"]
    monkeypatch.setenv("P1_PRACTISE", "blocks")
    assert client.get(f"/api/students/{sid}/arena/practice/trees/loop").status_code == 409
    assert client.get(f"/api/students/{sid}/arena/practice/trees").json()["questions"]


def test_a_bridged_answer_lands_once_however_often_it_is_sent(client):
    from prototype.api import core_loop_runtime as cl, db
    from prototype.api.main import world

    client.post("/api/admin/reset")
    w = world()
    sid, topic = _student_with_bank(client)
    with db.cursor() as cur:
        cur.execute("SELECT item_id FROM cl_item WHERE active AND skill_id=%s ORDER BY item_id LIMIT 3", (topic,))
        qids = [r["item_id"].split("::", 1)[1] for r in cur.fetchall()]
    for _ in range(2):
        cl.bridge(w, sid, topic, qids[0], source="unit", key="k1", correct=True, hints=1, seconds=12)
    cl.bridge(w, sid, topic, qids[1], source="unit", key="k2", correct=None, shown=True)
    cl.bridge(w, sid, topic, qids[2], source="unit", key="k3", correct=None)  # ungradable: nothing
    assert _count("bridge:unit:", sid) == 2
    ev = _log_like(f"bridge:unit:{sid}:{topic}::{qids[0]}:k1")
    assert ev["first_correct"] is True and ev["hints"] == 1 and ev["active_ms"] == 12000 and ev["mode"] == "practice"
    rv = _log_like(f"bridge:unit:{sid}:{topic}::{qids[1]}:k2")
    assert rv["revealed"] is True and rv["first_correct"] is False


def test_rapid_fire_mock_topic_check_and_deck_answers_each_reach_the_loop_once(client, monkeypatch):
    from prototype.api import kg_read
    from prototype.api.engine import world
    from prototype.api.tests.test_challenges import correct_answer, enable
    from prototype.api.tests.test_pass_and_topic_check import _topic_with_a_check

    client.post("/api/admin/reset")
    w = world()

    # topic check
    sid = client.get("/api/students").json()[0]["id"]
    topic = _topic_with_a_check(client, sid)
    qs = client.get(f"/api/students/{sid}/topics/{topic}/check").json()["questions"]
    body = {"answers": [{"item_id": q["item_id"], "response": _right(q["item_id"]), "seconds": 15} for q in qs]}
    before = _count("bridge:topic_check:", sid)
    for _ in range(2):
        assert client.post(f"/api/students/{sid}/topics/{topic}/check/answers", json=body).status_code == 200
    banked = _count("bridge:topic_check:", sid) - before
    assert banked == len([q for q in qs if _in_bank(topic, q["item_id"])]), "once each, and only questions in the bank"

    # mock
    w.simulate_week("S028", "good", seed=1)
    m = client.get("/api/students/S028/mock").json()
    assert m["ready"], m.get("why")
    answers = [{"item_id": q["item_id"], "response": _right(q["item_id"]), "seconds": 40} for q in m["questions"]]
    from prototype.api import mock

    served = mock.build(w, "S028")["questions"]
    assert client.post("/api/students/S028/mock/answers", json={"answers": answers, "seconds": 300}).status_code == 200
    once = _count("bridge:mock:", "S028")
    # the same request again: the served mock moves on after a sitting (400), or is graded again; either way, once
    client.post("/api/students/S028/mock/answers", json={"answers": answers, "seconds": 300})
    assert _count("bridge:mock:", "S028") == once
    expect = len([1 for q in served if _in_bank(q["topic"], q["item_id"])])
    assert _count("bridge:mock:", "S028") == expect

    # rapid fire: one answer, sent twice (the second is refused as no longer the question being asked)
    rf_sid = "S028"
    nxt = client.post(f"/api/engine2/{rf_sid}/rapid-fire/next").json()
    if not nxt.get("done"):
        q = nxt["question"]
        a = {"item_id": q["item_id"], "response": _right(q["item_id"]), "seconds": 6}
        client.post(f"/api/engine2/{rf_sid}/rapid-fire/answer", json=a)
        client.post(f"/api/engine2/{rf_sid}/rapid-fire/answer", json=a)
        n = _count("bridge:rapid_fire:", rf_sid)
        assert n == (1 if _in_bank(nxt["topic"]["skill"], q["item_id"]) else 0)

    # daily deck
    enable(monkeypatch, "P1_DAILY_CHALLENGE")
    from prototype.api.tests.test_rewards_api import SID

    deck = client.get(f"/api/students/{SID}/challenges/daily").json()
    card = deck["cards"][0]
    ans = {"day": deck["day"], **correct_answer(card), }
    ans.pop("sure", None)
    for _ in range(2):
        assert client.post(f"/api/students/{SID}/challenges/daily/answers", json=ans).status_code == 200
    assert _count("bridge:daily_deck:", SID) == (1 if _in_bank(card["topic"], card["question_id"]) else 0)
    assert kg_read.key_for(card["question_id"])


def _in_bank(topic: str, item_or_question: str) -> bool:
    from prototype.api import db, kg_read

    with db.cursor() as cur:
        cur.execute("SELECT 1 FROM cl_item WHERE active AND item_id=%s", (f"{topic}::{kg_read.question_id(item_or_question)}",))
        return cur.fetchone() is not None



def test_a_second_nightly_run_on_the_same_night_does_not_run_again(client):
    from prototype.api import core_loop_runtime as cl

    st = cl.status()
    assert "error" not in st and set(st["versions"]) == {"items", "fsrs"}, st
    cl.nightly("first", {})
    again = cl.nightly("second", {})
    assert again["action"] == "skipped" and "already ran" in again["reason"], again


def test_exam_routes_save_read_back_and_plan_a_revision(client):
    from datetime import date, timedelta

    from prototype.api import core_loop_runtime as cl

    sid = client.get("/api/students").json()[0]["id"]
    with cl._kg() as kg:
        course = next(c for (c,) in kg.conn.execute("SELECT id FROM kg_courses ORDER BY id").fetchall() if kg.course_skills(c))
    day = date.today() + timedelta(days=21)
    exams = {"exams": [{"id": "e1", "course_id": course, "starts_at": f"{day}T09:00:00", "ends_at": f"{day}T12:00:00"}],
             "target_grade": "B"}
    put = client.put(f"/api/students/{sid}/exams", json=exams)
    assert put.status_code == 200, put.text
    got = client.get(f"/api/students/{sid}/exams").json()
    assert got["target_grade"] == "B" and [e["id"] for e in got["exams"]] == ["e1"] and got == put.json()
    bad = client.put(f"/api/students/{sid}/exams", json={"exams": [{**exams["exams"][0], "course_id": "NOT_A_COURSE"}]})
    assert bad.status_code == 422
    free = {str(date.today() + timedelta(days=i)): 120 for i in range(0, 21)}
    plan = client.post(f"/api/students/{sid}/revision-plan", json={"available_minutes_by_date": free})
    assert plan.status_code == 200, plan.text
    assert plan.json()["target_grade_source"] == "saved"
    nothing = client.post("/api/students/S999/revision-plan", json={})
    assert nothing.status_code == 404


def test_the_plan_desk_asks_through_the_loop_on_the_plan_s_own_topics(client):
    client.post("/api/admin/reset")
    sid, topic = _student_with_bank(client)
    URL = f"/api/students/{sid}/arena"
    desk = client.get(f"{URL}/practice/plan/loop").json()
    assert desk["loop"] is True and desk["topics"], "the plan desk's topics are the student's plan"
    first = desk["next_topic"]
    assert first in {t["topic"] for t in desk["topics"]}, "the loop picks among the plan's topics"
    nx = _next(client, sid, first, room="plan")
    assert nx["question"] is not None
    out = client.post(f"/api/students/{sid}/attempts/{nx['attempt_id']}/answer",
                      json={"response": _right(nx["question"]["item_id"]), "seconds": 12}).json()
    assert out["recorded"]
    fin = client.post(f"{URL}/practice/plan/finish-loop", json={"attempts": [nx["attempt_id"]]})
    assert fin.status_code == 200 and fin.json()["tried"] == 1
    other = client.post(f"{URL}/practice/trees/finish-loop", json={"attempts": [nx["attempt_id"]]})
    assert other.status_code == 409, "an attempt belongs to the desk that asked it"
