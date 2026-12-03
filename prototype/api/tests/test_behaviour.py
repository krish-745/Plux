"""Part 4 P0 check: behaviour is captured as a log, and replaying the log twice gives the same values."""

from __future__ import annotations

import json

from prototype.api import behaviour, db

SID = "S026"


def _first_block(client, sid):
    t = client.get(f"/api/students/{sid}/today").json()
    return client.get(f"/api/students/{sid}/blocks/{t['step']['topic']}").json(), t["step"]["topic"]


def test_pure_fold_is_deterministic():
    evs = [
        {"id": 1, "session_id": "s1", "kind": "session_started", "data": {}},
        {"id": 2, "session_id": "s1", "kind": "answer_given",
         "data": {"item": "a", "seconds": 20, "attempts": 1, "hints": 2, "dont_know": False}},
        {"id": 3, "session_id": "s1", "kind": "answer_given",
         "data": {"item": "b", "seconds": 40, "attempts": 1, "hints": 0, "dont_know": True}},
    ]
    a, b = behaviour.fold(evs), behaviour.fold(json.loads(json.dumps(evs)))
    assert a == b
    assert (a["answers"], a["hints"], a["dont_know"], a["sessions"], a["seconds_median"]) == (2, 2, 1, 1, 30.0)


def test_answers_hints_show_me_and_sessions_are_logged_and_replay_the_same(client):
    block, topic = _first_block(client, SID)
    qs = [q for q in block["questions"] if q["gradable"] and not q["done"]]
    assert len(qs) >= 2
    with db.cursor() as cur:
        cur.execute("DELETE FROM p1_events WHERE student_id=%s", (SID,))
        cur.execute("DELETE FROM p1_sessions WHERE student_id=%s", (SID,))
    sess = "sess-test-0001"
    r = client.post(f"/api/students/{SID}/sessions", json={"session": sess, "planned_minutes": 30,
                                                          "test_tag": "Asha (sitting in)"})
    assert r.status_code == 200
    client.post(f"/api/items/{qs[0]['item_id']}/hint", json={"rung": 1, "student_id": SID, "session": sess})
    client.post(f"/api/students/{SID}/blocks/{topic}/answers",
                json={"answers": [{"item_id": qs[1]["item_id"], "shown": True, "session": sess}]})
    r = client.post(f"/api/students/{SID}/blocks/{topic}/answers",
                    json={"answers": [{"item_id": qs[0]["item_id"], "response": 0 if qs[0]["format"] != "msq" else [0],
                                       "seconds": 42, "hints": 1, "session": sess}]})
    assert r.status_code == 200

    first, second = behaviour.replay(SID), behaviour.replay(SID)
    assert first == second
    assert first["answers"] == 2 and first["sessions"] == 1
    assert first["hints"] == 1 and first["shown"] == 1
    assert first["seconds_total"] == 42
    kinds = [e["kind"] for e in behaviour.events(SID)]
    assert kinds == ["session_started", "hint_given", "answer_given", "answer_given"]

    # test-session tag: Postgres only, and never in an event (events are what any export or trace could carry)
    with db.cursor() as cur:
        cur.execute("SELECT test_tag FROM p1_sessions WHERE id=%s", (sess,))
        assert cur.fetchone()["test_tag"] == "Asha (sitting in)"
    assert "Asha" not in json.dumps([e["data"] for e in behaviour.events(SID)])


def test_record_never_raises_and_ignores_unknown_kinds():
    assert behaviour.record(None, "answer_given") is None
    assert behaviour.record("S026", "not_a_kind") is None
