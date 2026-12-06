"""The chat onboarding (onboarding_v4, frontend riff onboarding/v5): a strength and its test-out before the goal and
the degree, claims filled from the strength, the pass's lines, and a finish that writes the test-out as evidence."""

from __future__ import annotations

from prototype.api.tests.test_onboarding import ANSWER_FIELDS, PROGRAMME, _finish, _right, _run_check

O = "/api/onboarding"


def _patch(client, d, step, value):
    r = client.patch(f"{O}/{d}", json={"step": step, "value": value})
    assert r.status_code == 200, r.text


def _chat_start(client):
    """Riff v5's order: who, consent, then the strength."""
    d = client.post(O).json()["id"]
    _patch(client, d, "who", {"name": "Asha"})
    _patch(client, d, "consent", {"adult": True, "store_answers": True})
    return d


def _testout(client, d):
    asked = []
    for _ in range(10):
        n = client.post(f"{O}/{d}/testout/next").json()
        if n["done"]:
            return asked, n["summary"]
        q = n["question"]
        assert not (ANSWER_FIELDS & set(q)), "the key never reaches the browser before answering"
        assert q["format"] == "mcq" and 2 <= len(q["options"]) <= 4, "the chat shows test-out questions as tiles"
        r = client.post(f"{O}/{d}/testout/answer", json={"item_id": q["item_id"], "response": _right(q["item_id"]), "seconds": 9})
        assert r.status_code == 200, r.text
        asked.append(q["item_id"])
    raise AssertionError("the test-out never ended")


def test_chat_order_reaches_a_first_plan_with_the_test_out_as_evidence(client):
    d = _chat_start(client)
    subs = client.get(f"{O}/{d}/teachable").json()["subjects"]
    assert subs, "some subject has enough checked questions for a test-out"
    goal_subjects = {s["code"] for s in client.get(f"{O}/options", params={"goal_id": "GOAL_SDE"}).json()["subjects"]}
    code = next((s["code"] for s in subs if s["code"] in goal_subjects), subs[0]["code"])
    assert client.post(f"{O}/{d}/teach", json={"code": code}).status_code == 200
    asked, summary = _testout(client, d)
    assert len(asked) == 3 and summary["right"] == 3 and summary["code"] == code

    _patch(client, d, "goals", {"lead": "GOAL_SDE", "others": []})
    _patch(client, d, "background", {"programme": PROGRAMME, "semester": 3, "not_passed": [], "cgpa": 8.0})
    levels = client.post(f"{O}/{d}/claims/auto").json()["levels"]
    if code in goal_subjects:
        assert levels == {code: "comfortable"}, "three right on the strength keeps it as a comfortable claim"
    checked, _ = _run_check(client, d, "right")
    assert not {i for _, i, _ in checked} & set(asked), "the check never repeats a test-out question"

    assert client.post(f"{O}/{d}/about", json={"text": "night owl, runs on chai"}).status_code == 200
    pass_ = client.post(f"{O}/{d}/describe").json()
    assert pass_["by"] == "code" and pass_["intro"], "with the model off, the pass still has its lines"
    assert "8.0" not in pass_["intro"] + " ".join(pass_["tags"]), "never a grade on the pass"

    out = _finish(client, d)
    sid = out["student_id"]
    m = client.get(f"/api/students/{sid}/model").json()
    assert len(m["evidence"]) == len(asked) + len(checked), "test-out and check answers are both placement evidence"
    assert client.get(f"/api/students/{sid}/today").json()["student"]["cgpa"] == 8.0


def test_a_strength_outside_the_offer_is_refused_and_none_is_a_real_answer(client):
    d = _chat_start(client)
    assert client.post(f"{O}/{d}/teach", json={"code": "NOPE01"}).status_code == 422
    assert client.post(f"{O}/{d}/teach", json={"code": None}).status_code == 200
    assert client.post(f"{O}/{d}/testout/next").status_code == 409


def test_skipping_the_check_after_one_answer_still_finishes(client):
    """Skip after an answer counts: the answered question stays evidence, the rest of the check is skipped, and finish works."""
    d = _chat_start(client)
    assert client.post(f"{O}/{d}/teach", json={"code": None}).status_code == 200
    _patch(client, d, "goals", {"lead": "GOAL_SDE", "others": []})
    _patch(client, d, "background", {"programme": PROGRAMME, "semester": 3, "not_passed": [], "cgpa": 8.0})
    assert client.post(f"{O}/{d}/claims/auto").status_code == 200
    q = client.post(f"{O}/{d}/check/next").json()
    assert not q["done"]
    it = q["question"]
    assert client.post(f"{O}/{d}/check/answer", json={"item_id": it["item_id"], "response": _right(it["item_id"]), "seconds": 6}).status_code == 200
    assert client.post(f"{O}/{d}/check/skip").json()["done"] is True
    assert client.post(f"{O}/{d}/check/next").json()["done"] is True
    out = _finish(client, d)
    assert out["student_id"]


def test_a_walk_through_replay_asks_the_same_test_out_and_leaves_the_student_alone(client):
    """The onboarding replay of a walk-through student (frontend autopilot): two separate drafts with replay_of ask the
    same questions in the same order, so a presenter can rehearse them; an unknown student can't be replayed; and the
    draft is never finished, so the student's own evidence doesn't move."""
    from prototype.api import db
    from prototype.api.config import DEMO_STUDENTS

    sid = DEMO_STUDENTS[0]

    def evidence():
        with db.cursor() as cur:
            cur.execute("SELECT to_regclass('evidence_log') IS NOT NULL AS ok")
            if not cur.fetchone()["ok"]:
                return 0  # no evidence written yet in this database
            cur.execute("SELECT count(*) AS n FROM evidence_log WHERE student_id=%s", (sid,))
            return cur.fetchone()["n"]

    before = evidence()
    runs = []
    for _ in range(2):
        d = client.post(O).json()["id"]
        _patch(client, d, "background", {"programme": PROGRAMME, "semester": 3})
        code = client.get(f"{O}/{d}/teachable").json()["subjects"][0]["code"]
        assert client.post(f"{O}/{d}/teach", json={"code": code, "replay_of": "NOBODY9"}).status_code == 422
        assert client.post(f"{O}/{d}/teach", json={"code": code, "replay_of": sid}).status_code == 200
        asked, summary = _testout(client, d)
        assert summary["asked"] == 3 and summary["right"] == 3
        runs.append(asked)
    assert runs[0] == runs[1]
    assert evidence() == before


def test_a_replay_test_out_goes_on_the_replayed_students_record_once(client):
    """The replay's Prove it counts for the walk-through student: applied, its answers are check evidence on their
    record (the estimate for each topic moves and the plan is re-composed, with a log entry), once per course."""
    from prototype.api.config import DEMO_STUDENTS

    sid = DEMO_STUDENTS[0]
    d = client.post(O).json()["id"]
    _patch(client, d, "background", {"programme": PROGRAMME, "semester": 3})
    code = client.get(f"{O}/{d}/teachable").json()["subjects"][0]["code"]
    assert client.post(f"{O}/{d}/teach", json={"code": code}).status_code == 200
    _testout(client, d)
    assert client.post(f"{O}/{d}/testout/apply").status_code == 409, "a draft that isn't a replay goes on no record"

    d = client.post(O).json()["id"]
    _patch(client, d, "background", {"programme": PROGRAMME, "semester": 3})
    assert client.post(f"{O}/{d}/teach", json={"code": code, "replay_of": sid}).status_code == 200
    assert client.post(f"{O}/{d}/testout/apply").status_code == 409, "the test-out comes first"
    _testout(client, d)
    model_before = client.get(f"/api/students/{sid}/model").json()
    r = client.post(f"{O}/{d}/testout/apply")
    assert r.status_code == 200, r.text
    got = r.json()
    assert got["student_id"] == sid and got["asked"] == 3 and got["right"] == 3 and got["topics"]
    assert client.get(f"/api/students/{sid}/model").json() != model_before, "the answers move the student's estimates"
    again = client.post(f"{O}/{d}/testout/apply").json()
    assert again["already"] and again["version"] == got["version"], "once per course"
