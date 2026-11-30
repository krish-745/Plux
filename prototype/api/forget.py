"""Forget (Part 3 §3.6, memory-architecture-v2 §7): a correction removes the wrong claim from every store.

Steps 1 to 4 run in one Postgres transaction: delete the row (the log keeps no content), add a tombstone so the gate
refuses the name later, mark the source turn redacted (the student still sees their own message; context, compaction
and extraction skip it), refresh the frozen memory index on every open thread, and delete the row's vectors.
Step 5 queues a summary rebuild for every thread that held the redacted turn. Step 6 blanks the student's logged
call content and cached replies in the door's SQLite file. Evidence and plan history are never touched (EXP-04).
"""

from __future__ import annotations

from prototype.api import db, jobs


def _sqlite(sid: str) -> dict:
    from prototype.api.llm import get_llm

    llm = get_llm()
    if llm is None:
        from prototype.api.config import get_door_settings
        from prototype.api.modeldoor.store import make_store

        store = make_store(get_door_settings().data_dir)
        try:
            return store.forget_student(sid)
        finally:
            store.close()
    return llm.door.store.forget_student(sid)


def forget(sid: str, memory_id: int) -> bool:
    from prototype.api import memory_store, vectors

    with db.cursor() as cur:
        with cur.connection.transaction():
            cur.execute("SELECT id, name, source_turn_id FROM p1_memory WHERE student_id=%s AND id=%s",
                        (sid, memory_id))
            row = cur.fetchone()
            if row is None:
                return False
            # every version of this fact goes: the row, what it superseded, and what superseded it
            cur.execute("WITH RECURSIVE chain(id) AS (SELECT %s::bigint UNION SELECT m.id FROM p1_memory m, chain c "
                        "WHERE m.superseded_by = c.id OR m.id = (SELECT superseded_by FROM p1_memory WHERE id=c.id)) "
                        "SELECT m.id, m.name, m.source_turn_id FROM p1_memory m JOIN chain c ON c.id = m.id "
                        "WHERE m.student_id=%s", (memory_id, sid))
            chain = [dict(r) for r in cur.fetchall()]
            ids = [r["id"] for r in chain]
            turns = sorted({r["source_turn_id"] for r in chain if r["source_turn_id"]})
            cur.execute("DELETE FROM p1_memory WHERE id = ANY(%s)", (ids,))
            for r in chain:
                memory_store._log(cur, sid, r["id"], "forget", "student")
            for name in {r["name"] for r in chain if r["name"]}:
                cur.execute("INSERT INTO p1_memory_tombstones (student_id, name) VALUES (%s,%s) "
                            "ON CONFLICT DO NOTHING", (sid, name))
            if turns:  # the student's message, and the reply that repeated it back ("I'll remember that: …")
                cur.execute("UPDATE p1_turns SET redacted=true WHERE student_id=%s AND (id = ANY(%s) OR (role='professor' "
                            "AND (thread_id, client_turn_id) IN (SELECT thread_id, client_turn_id FROM p1_turns "
                            "WHERE id = ANY(%s) AND client_turn_id IS NOT NULL))) RETURNING thread_id",
                            (sid, turns, turns))
                threads_hit = {r["thread_id"] for r in cur.fetchall() if r["thread_id"]}
            else:
                threads_hit = set()
            memory_store._refresh_frozen(cur, sid)
            vectors.forget(cur, sid, ids)
            for tid in threads_hit:
                jobs.enqueue("compact", tid, {"rebuild": True, "force": True}, cur=cur)
    _sqlite(sid)
    return True


def forget_all(sid: str) -> int:
    """'Forget everything' on You: every memory, every session note, open threads closed without a note."""
    from prototype.api import memory_store, threads, vectors

    with db.cursor() as cur:
        with cur.connection.transaction():
            cur.execute("SELECT id, name, source_turn_id FROM p1_memory WHERE student_id=%s", (sid,))
            rows = [dict(r) for r in cur.fetchall()]
            cur.execute("DELETE FROM p1_memory WHERE student_id=%s", (sid,))
            for r in rows:
                memory_store._log(cur, sid, r["id"], "forget", "student")
                if r["name"]:
                    cur.execute("INSERT INTO p1_memory_tombstones (student_id, name) VALUES (%s,%s) "
                                "ON CONFLICT DO NOTHING", (sid, r["name"]))
            turns = [r["source_turn_id"] for r in rows if r["source_turn_id"]]
            if turns:
                cur.execute("UPDATE p1_turns SET redacted=true WHERE student_id=%s AND (id = ANY(%s) OR (role='professor' "
                            "AND (thread_id, client_turn_id) IN (SELECT thread_id, client_turn_id FROM p1_turns "
                            "WHERE id = ANY(%s) AND client_turn_id IS NOT NULL)))", (sid, turns, turns))
            cur.execute("DELETE FROM p1_session_notes WHERE student_id=%s", (sid,))
            cur.execute("UPDATE p1_threads SET summary='', summary_upto=0, frozen=NULL WHERE student_id=%s", (sid,))
            vectors.forget(cur, sid, None)
            cur.execute("SELECT id FROM p1_threads WHERE student_id=%s AND status='open'", (sid,))
            open_ids = [r["id"] for r in cur.fetchall()]
    for tid in open_ids:
        threads.close(tid, "reset", write_note=False)
    _sqlite(sid)
    return len(rows)
