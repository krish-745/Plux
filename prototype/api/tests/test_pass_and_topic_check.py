"""The pass facts saved at onboarding's finish (GET /pass) and the per-topic check (GET/POST .../topics/{topic}/check)."""

from __future__ import annotations

from prototype.api.tests.test_onboarding import _finish, _right, _run_check, _start

O = "/api/onboarding"


def test_finish_saves_the_pass_and_a_route_reads_it_back(client):
    d = _start(client, claims={})
    assert client.post(f"{O}/{d}/about", json={"text": "night owl, runs on chai"}).status_code == 200
    shown = client.post(f"{O}/{d}/describe").json()
    _run_check(client, d)
    sid = _finish(client, d)["student_id"]
    got = client.get(f"/api/students/{sid}/pass")
    assert got.status_code == 200, got.text
    p = got.json()
    assert p["intro"] == shown["intro"] and p["tags"] == shown["tags"]  # the lines the student was shown
    assert p["teach"] is None or {"code", "topic"} <= set(p["teach"])


def test_an_unknown_student_has_no_pass(client):
    assert client.get("/api/students/nobody/pass").status_code == 404


def _topic_with_a_check(client, sid):
    from prototype.api.engine import world
    from prototype.api import onboarding

    return next(m for m, items in onboarding.trusted_items_by_micro(world()).items() if items)


def test_topic_check_serves_questions_without_answers_and_grades_on_the_server(client):
    sid = client.get("/api/students").json()[0]["id"]
    topic = _topic_with_a_check(client, sid)
    r = client.get(f"/api/students/{sid}/topics/{topic}/check")
    assert r.status_code == 200, r.text
    qs = r.json()["questions"]
    assert 1 <= len(qs) <= 3
    for q in qs:
        assert q["gradable"] and q["format"] == "mcq"
        assert not ({"answer", "solution", "correct", "key"} & set(q))
    ans = [{"item_id": q["item_id"], "response": _right(q["item_id"])} for q in qs]
    out = client.post(f"/api/students/{sid}/topics/{topic}/check/answers", json={"answers": ans})
    assert out.status_code == 200, out.text
    body = out.json()
    assert body["right"] == body["of"] == len(qs) and all(x["correct"] for x in body["results"])
    stray = client.post(f"/api/students/{sid}/topics/{topic}/check/answers",
                        json={"answers": [{"item_id": "quiz_nope__x", "response": 0}]})
    assert stray.status_code == 400
    assert client.get(f"/api/students/{sid}/topics/no_such_topic/check").status_code == 404
