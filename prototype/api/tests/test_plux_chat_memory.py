"""6 Dec: Plux remembers the conversation. A finished turn is stored on the student's thread (p1_turns), the next
turn's context reads it back, off-the-record turns are never stored, and Forget everything blanks the stored chat.
No real model: a recording stand-in answers."""
from __future__ import annotations

import json

import pytest

from prototype.api import db, forget, threads
from prototype.api.plux import agent, lanes


class Rec:
    """A model that records what it was sent and answers in words."""
    def __init__(self):
        self.seen = []

    def next(self, offered, messages=None):
        self.seen.append(messages)
        return {"text": "Noted, we were on bonds."}


@pytest.fixture
def rec(monkeypatch):
    monkeypatch.setenv(lanes.AGENT_FLAG, "1")
    r = Rec()
    monkeypatch.setattr(agent, "_default_model", lambda lane: r)
    return r


def _sid(client) -> str:
    return client.get("/api/students").json()[5]["id"]


def _turn(client, sid, text, **kw):
    r = client.post("/api/plux/turn", json={"student_id": sid, "text": text, "page": {"screen": "talk"}, **kw})
    assert r.status_code == 200, r.text
    ev = [json.loads(l[6:]) for l in r.text.splitlines() if l.startswith("data: ")]
    assert ev[-1]["type"] == "done" and not ev[-1]["fallback"], ev
    return ev


def _rows(tid):
    with db.cursor() as cur:
        cur.execute("SELECT role, text, redacted FROM p1_turns WHERE thread_id=%s ORDER BY id", (tid,))
        return [dict(r) for r in cur.fetchall()]


def _prompt(model, i=-1) -> str:
    return "\n".join(str(m.get("content")) for m in model.seen[i])


def test_turn_two_sees_turn_one(client, rec):
    sid = _sid(client)
    tid = client.post(f"/api/students/{sid}/threads", json={"kind": "dock"}).json()["id"]
    _turn(client, sid, "Please explain zorblax bonds briefly", thread_id=tid)
    rows = _rows(tid)
    assert [r["role"] for r in rows if r["text"]][-2:] == ["student", "professor"]
    assert rows[-2]["text"] == "Please explain zorblax bonds briefly" and "bonds" in rows[-1]["text"]
    _turn(client, sid, "what did I just ask you about", thread_id=tid)
    sent = _prompt(rec)
    assert "zorblax" in sent and "Noted, we were on bonds." in sent  # the earlier turn, both sides, in the call
    assert len(_rows(tid)) == len(rows) + 2


def test_no_thread_id_joins_the_open_dock_thread(client, rec):
    sid = _sid(client)
    tid = threads.open_or_resume(sid, "dock", None)["id"]
    before = len(_rows(tid))
    _turn(client, sid, "quibblemark one")
    _turn(client, sid, "and then")
    assert len(_rows(tid)) == before + 4 and "quibblemark" in _prompt(rec)


def test_off_the_record_turns_are_not_stored(client, rec):
    sid = _sid(client)
    tid = threads.open_or_resume(sid, "dock", None)["id"]
    n = len(_rows(tid))
    _turn(client, sid, "snarfwidget secret chat", thread_id=tid, off_record=True)
    _turn(client, sid, "and what did I say", thread_id=tid, off_record=True)
    assert len(_rows(tid)) == n and "snarfwidget" not in _prompt(rec, 1)
    with db.cursor() as cur:
        cur.execute("SELECT count(*) AS n FROM p1_turns WHERE student_id=%s AND text ILIKE '%%snarfwidget%%'", (sid,))
        assert cur.fetchone()["n"] == 0


def test_forget_everything_blanks_the_stored_chat(client, rec):
    sid = _sid(client)
    tid = threads.open_or_resume(sid, "dock", None)["id"]
    _turn(client, sid, "plonkberry is my favourite topic", thread_id=tid)
    assert any("plonkberry" in r["text"] for r in _rows(tid))
    forget.forget_all(sid)
    rows = _rows(tid)
    assert rows and all(r["redacted"] and "plonkberry" not in r["text"] for r in rows)
    _turn(client, sid, "what did I say before")
    assert "plonkberry" not in _prompt(rec)
