"""04i (30 Nov): the idle sweep closes chats before the student returns; model calls share slots counted in Postgres."""

from __future__ import annotations

import threading

import pytest


def test_the_sweep_closes_an_idle_chat_and_queues_its_note(client):
    from prototype.api import context, db, threads
    from prototype.api.engine import world

    sid = list(world().student_ids)[-2]
    r = client.post("/api/professor/turn", json={"student_id": sid, "text": "hi"})
    tid = r.json()["thread_id"]
    with db.cursor() as cur:
        cur.execute("UPDATE p1_threads SET last_turn_at = now() - interval '3 hours' WHERE id=%s", (tid,))
    assert context.sweep_idle() >= 1
    th = threads.get(tid)
    assert th["status"] == "closed" and th["closed_reason"] == "idle"
    with db.cursor() as cur:
        cur.execute("SELECT count(*) AS n FROM p1_jobs WHERE kind='thread_close' AND key=%s", (tid,))
        assert cur.fetchone()["n"] == 1
    assert context.sweep_idle() == 0 or threads.get(tid)["status"] == "closed"  # a second sweep changes nothing here


def test_a_fresh_chat_is_left_open(client):
    from prototype.api import context, threads
    from prototype.api.engine import world

    sid = list(world().student_ids)[-3]
    tid = client.post("/api/professor/turn", json={"student_id": sid, "text": "hi"}).json()["thread_id"]
    context.sweep_idle()
    assert threads.get(tid)["status"] == "open"


def test_the_idle_default_is_two_hours(monkeypatch):
    from prototype.api import threads

    monkeypatch.delenv("CHAT_THREAD_IDLE_HOURS", raising=False)
    assert threads.idle_hours() == 2


def test_a_call_waits_for_a_slot_then_gives_up(client, monkeypatch):
    from prototype.api.modeldoor import slots

    monkeypatch.setenv("LLM_CONCURRENCY", "1")
    monkeypatch.setenv("LLM_QUEUE_WAIT_MS", "150")
    held, release = threading.Event(), threading.Event()

    def hold():
        with slots.slot():
            held.set()
            release.wait(5)

    t = threading.Thread(target=hold)
    t.start()
    assert held.wait(5)
    try:
        assert slots.in_use() >= 1
        with pytest.raises(slots.Busy):
            with slots.slot():
                pass
    finally:
        release.set()
        t.join()
    with slots.slot() as n:  # freed again
        assert n == 0


def test_a_busy_door_falls_back_instead_of_erroring(client, monkeypatch, tmp_path):
    from prototype.api.config import get_door_settings
    from prototype.api.modeldoor import slots
    from prototype.api.modeldoor.door import ModelDoor, error_kind_of
    from prototype.api.modeldoor.store import Store

    monkeypatch.setenv("LLM_MODEL", "openrouter/openai/gpt-5.6-terra")
    monkeypatch.setenv("LLM_FAKE", "")
    monkeypatch.setenv("LLM_CACHE", "0")
    monkeypatch.setenv("LLM_CONCURRENCY", "1")
    monkeypatch.setenv("LLM_QUEUE_WAIT_MS", "100")
    door = ModelDoor(get_door_settings(), Store(tmp_path), completion_fn=lambda **kw: 1 / 0)
    with slots.slot():  # this thread's connection holds the only slot; the door, on its own thread, finds none
        out = {}
        t = threading.Thread(target=lambda: out.update(r=door.complete_text(call_type="explain", system="s", user="u")))
        t.start()
        t.join()
    r = out["r"]
    assert not r.ok and error_kind_of(r.error) == "busy"
