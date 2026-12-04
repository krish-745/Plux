"""WP 1 (Part 2 §2.2, §2.3): threads, page awareness, receipts and the turn lock. The nine checks from doc 07."""

from __future__ import annotations

import functools
import uuid

import pytest


def _students(n: int) -> list[str]:
    from prototype.api.engine import world

    return list(world().student_ids)[-n:]


def _turn(client, sid: str, text: str, **kw) -> dict:
    r = client.post("/api/professor/turn", json={"student_id": sid, "text": text, **kw})
    assert r.status_code == 200, r.text
    return r.json()


def _week_topic(sid: str) -> str:
    """A topic from this student's week, or from any student's week if theirs is empty."""
    from prototype.api.engine import world

    w = world()
    for s in [sid, *w.student_ids]:
        blocks = w.latest(s)[1].get("week", {}).get("blocks", [])
        if blocks:
            return blocks[0]["micro"]
    raise AssertionError("no student has a week")


def test_two_turns_without_a_thread_land_in_one_open_dock_thread(client):
    sid = _students(1)[0]
    a = _turn(client, sid, "hi")
    b = _turn(client, sid, "what should I do next?")
    assert a["thread_id"] and a["thread_id"] == b["thread_id"]
    open_docks = client.get(f"/api/students/{sid}/threads", params={"kind": "dock", "status": "open"}).json()
    assert [t["id"] for t in open_docks] == [a["thread_id"]]
    conv = client.get(f"/api/students/{sid}/conversation").json()  # what the dock shows after a reload
    assert [r["text"] for r in conv if r["role"] == "student"][-2:] == ["hi", "what should I do next?"]


def test_a_day_on_the_simulated_clock_opens_a_new_thread_and_closes_the_old(client):
    from prototype.api import threads

    sid = _students(2)[0]
    a = _turn(client, sid, "hi")
    assert client.post(f"/api/students/{sid}/clock/advance", json={"days": 1}).status_code == 200
    b = _turn(client, sid, "hi again")
    assert b["thread_id"] != a["thread_id"]
    old = threads.get(a["thread_id"])
    assert old["status"] == "closed" and old["closed_reason"] == "sim_jump"


def test_the_same_client_turn_id_writes_once_and_returns_the_same_reply(client):
    from prototype.api import db

    sid = _students(3)[0]
    ctid = uuid.uuid4().hex
    a = _turn(client, sid, "what should I do next?", client_turn_id=ctid)
    b = _turn(client, sid, "what should I do next?", client_turn_id=ctid)
    assert a["text"] == b["text"] and b.get("replayed")
    with db.cursor() as cur:
        cur.execute("SELECT count(*) AS n FROM p1_turns WHERE client_turn_id=%s AND role='professor'", (ctid,))
        assert cur.fetchone()["n"] == 1


def test_a_practise_turn_resolves_the_board_thread_for_its_topic(client):
    from prototype.api import threads

    sid = _students(4)[0]
    topic = _week_topic(sid)
    r = _turn(client, sid, "hi", screen="practise", topic=topic)
    th = threads.get(r["thread_id"])
    assert th["kind"] == "board" and th["surface_key"] == topic
    again = _turn(client, sid, "thanks", screen="practise", topic=topic)
    assert again["thread_id"] == r["thread_id"]


def test_old_session_rows_become_closed_threads_one_per_student(client):
    from prototype.api import db, threads

    s1, s2 = _students(6)[:2]
    with db.cursor() as cur:
        for s in (s1, s2):
            cur.execute("INSERT INTO p1_turns (student_id, session_id, role, text) VALUES (%s,'sideq','student','old')",
                        (s,))
        cur.execute(threads.SCHEMA)  # what db.migrate() runs at start
        cur.execute("SELECT student_id, thread_id FROM p1_turns WHERE session_id='sideq' AND text='old'")
        rows = cur.fetchall()
    assert all(r["thread_id"] for r in rows)
    tids = {r["student_id"]: r["thread_id"] for r in rows}
    assert tids[s1] != tids[s2]
    for tid in tids.values():
        th = threads.get(tid)
        assert th["status"] == "closed" and th["surface_key"] == "legacy:sideq"


def test_a_forged_page_topic_is_dropped(client):
    from prototype.api import db

    sid = _students(7)[0]
    ctid = uuid.uuid4().hex
    _turn(client, sid, "hi", client_turn_id=ctid,
          page={"screen": "plan", "topic": "not_a_real_topic_ever", "view": "week", "open_change": 9999})
    with db.cursor() as cur:
        cur.execute("SELECT page FROM p1_turns WHERE client_turn_id=%s AND role='student'", (ctid,))
        pg = cur.fetchone()["page"]
    assert pg == {"screen": "plan", "view": "week"}


def test_a_busy_thread_waits_then_says_so_and_a_stale_claim_expires(client, monkeypatch):
    from prototype.api import db, professor, threads

    sid = _students(8)[0]
    tid = _turn(client, sid, "hi")["thread_id"]
    monkeypatch.setattr(professor.threads, "claim", functools.partial(threads.claim, wait_s=0.3, step_s=0.1))
    with db.cursor() as cur:
        cur.execute("UPDATE p1_threads SET busy_until = now() + interval '60 seconds', busy_turn='x' WHERE id=%s",
                    (tid,))
    r = _turn(client, sid, "what should I do next?", thread_id=tid)
    assert r["intent"] == "busy" and "still answering" in r["text"]
    with db.cursor() as cur:
        cur.execute("UPDATE p1_threads SET busy_until = now() - interval '121 seconds' WHERE id=%s", (tid,))
    assert threads.claim(tid, "y", wait_s=0)
    with db.cursor() as cur:
        threads.release(cur, tid)


def test_a_practice_block_leaves_notes_on_its_board_without_the_answer(client):
    from prototype.api import behaviour, db, kg_read

    sid = _students(9)[0]
    topic = _week_topic(sid)
    session = "s" + uuid.uuid4().hex[:10]
    r = client.post(f"/api/students/{sid}/sessions", json={"session": session, "topic": topic})
    tid = r.json()["thread_id"]
    assert tid
    item = "q:any-item"
    behaviour.record(sid, "answer_given", session, item=item, correct=False, seconds=12.0, attempts=1, hints=0,
                     dont_know=False, shown=False)
    behaviour.record(sid, "hint_given", session, item=item, rung=1)
    with db.cursor() as cur:
        cur.execute("SELECT text FROM p1_turns WHERE thread_id=%s AND kind='note' ORDER BY id", (tid,))
        notes = [x["text"] for x in cur.fetchall()]
    assert len(notes) == 3, notes
    assert notes[1] == "Question 1: not right on the first try" and notes[2] == "Hint 1 shown"
    ans = (kg_read.item_reveal(item).get("answer") or "").strip().lower()
    assert not ans or all(ans not in n.lower() for n in notes)


def test_a_turn_with_only_a_session_id_lands_in_the_legacy_thread(client):
    from prototype.api import threads

    sid = _students(10)[0]
    dock = _turn(client, sid, "hi")["thread_id"]
    r = _turn(client, sid, "hi", session_id="evalrun")
    assert r["thread_id"] != dock
    assert threads.get(r["thread_id"])["surface_key"] == "legacy:evalrun"


@pytest.mark.parametrize("cmd", ["/new"])
def test_new_chat_closes_the_dock_thread_and_opens_another(client, cmd):
    from prototype.api import threads

    sid = _students(11)[0]
    a = _turn(client, sid, "hi")["thread_id"]
    b = _turn(client, sid, cmd)
    assert b["thread_id"] != a and threads.get(a)["closed_reason"] == "new_chat"
