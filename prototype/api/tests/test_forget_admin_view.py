"""T200: after Forget (one fact, or everything), the admin's conversation view holds none of the forgotten text.

tech-pm's e3_forget found the memory log's "add" row still held the fact, and the admin route returned it. The eval
checks the stores directly; this checks the route over HTTP, before and after the queued rebuilds run."""

from __future__ import annotations

import json

from prototype.api import db, jobs, memory_store


def _sid(i: int) -> str:
    from prototype.api.engine import world

    ids = list(world().student_ids)
    return ids[i % len(ids)]


def _clean(sid: str) -> None:
    import os

    with db.cursor() as cur:
        # never the shared database: every test here writes, so check where this thread's connection points first
        cur.execute("SELECT current_database() AS d")
        assert cur.fetchone()["d"] == os.environ.get("P1_TEST_DB", "funda_test")
        for t in ("p1_memory", "p1_memory_tombstones", "p1_memory_log", "p1_instructions"):
            cur.execute(f"DELETE FROM {t} WHERE student_id=%s", (sid,))


def _admin_text(client, sid: str) -> str:
    r = client.get(f"/api/admin/students/{sid}/conversation")
    assert r.status_code == 200, r.text
    return json.dumps(r.json(), default=str).lower()


def _save_both_ways(client, sid: str, said: str, typed: str) -> list[int]:
    """One fact from a chat turn (it has a source turn and a thread) and one typed on You (no turn)."""
    r = client.post("/api/professor/turn", json={"student_id": sid, "text": f"remember that I revise on the {said} line"})
    assert (r.json().get("memory_saved") or {}).get("action") == "add", r.json()
    p = client.post(f"/api/students/{sid}/memory",
                    json={"type": "about", "description": f"Revises in the {typed} reading room."})
    assert p.status_code == 200, p.text
    ids = [x["id"] for x in memory_store.rows(sid) if said in x["description"].lower()] + [p.json()["id"]]
    assert len(ids) == 2
    return ids


def test_forget_one_leaves_no_trace_in_the_admin_view(client):
    sid = _sid(61)
    _clean(sid)
    said, typed = "zorvexline", "quillferro"
    ids = _save_both_ways(client, sid, said, typed)
    before = _admin_text(client, sid)
    assert said in before and typed in before  # the check can see the fact while it is remembered
    for mid in ids:
        assert client.delete(f"/api/students/{sid}/memory/{mid}").status_code == 200
    after = _admin_text(client, sid)
    assert said not in after and typed not in after
    assert '"op": "forget"' in after  # the log keeps that the ops happened
    jobs.run_pending()  # the summary and note rebuilds must not write it back
    after = _admin_text(client, sid)
    assert said not in after and typed not in after


def test_forget_all_leaves_no_trace_in_the_admin_view(client):
    sid = _sid(62)
    _clean(sid)
    said, typed = "brimvaleway", "tessarundel"
    _save_both_ways(client, sid, said, typed)
    assert client.post(f"/api/students/{sid}/memory/forget-all").json()["forgotten"] == 2
    jobs.run_pending()
    after = _admin_text(client, sid)
    assert said not in after and typed not in after


def test_forget_resets_a_thread_title_taken_from_the_fact_even_when_its_words_are_not_distinctive(client):
    """The thread title is the first six words of the first message. When another student has used the fact's words,
    the word scrub skips them, so the title must go because the turn it came from was forgotten."""
    sid, other = _sid(63), _sid(64)
    _clean(sid)
    word = "marrowgate"
    client.post("/api/professor/turn", json={"student_id": other, "text": f"is the {word} reading room open late?"})
    r = client.post("/api/professor/turn", json={"student_id": sid, "text": f"remember {word} reading room is my spot"})
    assert (r.json().get("memory_saved") or {}).get("action") == "add", r.json()
    assert word in _admin_text(client, sid)
    mid = next(x["id"] for x in memory_store.rows(sid) if word in x["description"].lower())
    assert client.delete(f"/api/students/{sid}/memory/{mid}").status_code == 200
    jobs.run_pending()
    assert word not in _admin_text(client, sid)
