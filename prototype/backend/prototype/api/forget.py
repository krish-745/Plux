"""Forget (Part 3 §3.6, memory-architecture-v2 §7, T154): a correction removes the wrong claim from every store.

One Postgres transaction:
1. delete the row and every version of it (the chain of supersedes);
2. add a tombstone so the gate refuses the fact later. It holds a hash of the name, never the name;
3. blank the content of the memory log's snapshots of those rows (the log keeps that an op happened, not what);
4. blank the turns the fact came from (the student's message and the reply that repeated it), and every other turn of
   this student that names the fact's distinctive words: words of the fact that no other student's chat and no course
   or topic in the graph uses, such as the name of a place. Blanked text is FORGOTTEN, and the turn is redacted, so
   context, compaction and extraction skip it;
5. for each thread that held such a turn: a title naming the fact is reset, its session note and the note's vector
   are deleted, and a summary rebuild plus (for a closed thread) a new session note are queued, both written from
   what is left;
6. refresh the frozen memory index on every open thread, and delete the rows' vectors.
After the transaction: blank the student's logged call content and cached replies in the gateway's store.
Evidence and plan history are never touched (EXP-04).
"""

from __future__ import annotations

import hashlib
import re

from prototype.api import db, jobs

FORGOTTEN = "[forgotten]"
STOP = set("""about after again also always another because been before being both could does doing done each even
every from have having here into just like make many more most much must need never only other over same should some
such than that their them then there these they this those through very want were what when where which while with
would your yours you'll you're you've study studies studied revise revising lecture lectures weekday weekdays weekend
weekends evening evenings morning mornings night nights week weeks remember time times""".split())


def tomb(name: str) -> str:
    """The tombstone key for a memory name: a hash, so the tombstone holds no content."""
    return "sha256:" + hashlib.sha256((name or "").strip().lower().encode("utf-8")).hexdigest()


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


def distinctive(cur, sid: str, texts: list[str]) -> list[str]:
    """Words of the forgotten facts that point at them alone: 4+ letters, not common, used in no other student's chat
    and in no course or topic of the graph."""
    words = {w for t in texts for w in re.findall(r"[a-z][a-z'-]{3,}", (t or "").lower())} - STOP
    out = []
    for w in sorted(words):
        rx = rf"\m{re.escape(w)}\M"
        cur.execute("SELECT 1 FROM p1_turns WHERE student_id<>%s AND text ~* %s LIMIT 1", (sid, rx))
        if cur.fetchone():
            continue
        cur.execute("SELECT to_regclass('kg_search_rows') IS NOT NULL AS ok")
        if cur.fetchone()["ok"]:
            cur.execute("SELECT 1 FROM kg_search_rows WHERE row_text ~* %s LIMIT 1", (rx,))
            if cur.fetchone():
                continue
        out.append(w)
    return out


def _scrub(cur, sid: str, turn_ids: list[int], words: list[str]) -> set[str]:
    """Blank the linked turns, their replies, and every turn of the student naming a distinctive word. Returns the
    threads touched."""
    hit: set[str] = set()
    if turn_ids:  # the student's message, and the reply that repeated it back ("I'll remember that: …")
        cur.execute("UPDATE p1_turns SET redacted=true, text=%s, reply=NULL, page=NULL WHERE student_id=%s AND "
                    "(id = ANY(%s) OR (role='professor' AND (thread_id, client_turn_id) IN (SELECT thread_id, "
                    "client_turn_id FROM p1_turns WHERE id = ANY(%s) AND client_turn_id IS NOT NULL))) "
                    "RETURNING thread_id", (FORGOTTEN, sid, turn_ids, turn_ids))
        hit |= {r["thread_id"] for r in cur.fetchall() if r["thread_id"]}
        # T200: a title is the first words of a message, maybe the forgotten one, whose words need not be distinctive
        cur.execute("UPDATE p1_threads SET title=NULL WHERE student_id=%s AND id IN (SELECT thread_id FROM p1_turns "
                    "WHERE id = ANY(%s))", (sid, turn_ids))
    if words:
        rx = r"\m(" + "|".join(re.escape(w) for w in words) + r")\M"
        cur.execute("UPDATE p1_turns SET redacted=true, text=%s, reply=NULL, page=NULL WHERE student_id=%s AND "
                    "(text ~* %s OR reply::text ~* %s) RETURNING thread_id", (FORGOTTEN, sid, rx, rx))
        hit |= {r["thread_id"] for r in cur.fetchall() if r["thread_id"]}
        cur.execute("UPDATE p1_threads SET title=NULL WHERE student_id=%s AND title ~* %s", (sid, rx))
        cur.execute("SELECT thread_id FROM p1_session_notes WHERE student_id=%s AND note ~* %s", (sid, rx))
        hit |= {r["thread_id"] for r in cur.fetchall() if r["thread_id"]}
    return hit


def _rebuild(cur, sid: str, threads_hit: set[str]) -> None:
    """Each touched thread: drop its session note (and the note's vector) and its summary, then queue them again,
    written from the turns that are left."""
    if not threads_hit:
        return
    tids = sorted(threads_hit)
    cur.execute("SELECT id FROM p1_session_notes WHERE student_id=%s AND thread_id = ANY(%s)", (sid, tids))
    note_ids = [r["id"] for r in cur.fetchall()]
    if note_ids:
        cur.execute("DELETE FROM p1_session_notes WHERE id = ANY(%s)", (note_ids,))
        cur.execute("SELECT to_regclass('p1_vectors') IS NOT NULL AS ok")
        if cur.fetchone()["ok"]:
            cur.execute("DELETE FROM p1_vectors WHERE owner_kind='note' AND owner_id = ANY(%s)", (note_ids,))
    cur.execute("UPDATE p1_threads SET summary='', summary_upto=0, frozen=NULL WHERE id = ANY(%s) RETURNING id, status",
                (tids,))
    for r in cur.fetchall():
        jobs.enqueue("compact", r["id"], {"rebuild": True, "force": True}, cur=cur)
        if r["status"] == "closed":
            jobs.enqueue("thread_close", r["id"], {"reason": "forget"}, cur=cur)


def forget(sid: str, memory_id: int) -> bool:
    from prototype.api import memory_store, vectors

    with db.cursor() as cur:
        with cur.connection.transaction():
            cur.execute("SELECT id FROM p1_memory WHERE student_id=%s AND id=%s", (sid, memory_id))
            if cur.fetchone() is None:
                return False
            # every version of this fact goes: the row, what it superseded, and what superseded it
            cur.execute("WITH RECURSIVE chain(id) AS (SELECT %s::bigint UNION SELECT m.id FROM p1_memory m, chain c "
                        "WHERE m.superseded_by = c.id OR m.id = (SELECT superseded_by FROM p1_memory WHERE id=c.id)) "
                        "SELECT m.id, m.name, m.description, m.body, m.source_turn_id FROM p1_memory m "
                        "JOIN chain c ON c.id = m.id WHERE m.student_id=%s", (memory_id, sid))
            chain = [dict(r) for r in cur.fetchall()]
            ids = [r["id"] for r in chain]
            words = distinctive(cur, sid, [f"{r['name']} {r['description']} {r['body']}" for r in chain])
            turns = sorted({r["source_turn_id"] for r in chain if r["source_turn_id"]})
            cur.execute("DELETE FROM p1_memory WHERE id = ANY(%s)", (ids,))
            cur.execute("UPDATE p1_memory_log SET before=NULL, after=NULL WHERE student_id=%s AND memory_id = ANY(%s)",
                        (sid, ids))
            for r in chain:
                memory_store._log(cur, sid, r["id"], "forget", "student")
            for name in {r["name"] for r in chain if r["name"]}:
                cur.execute("INSERT INTO p1_memory_tombstones (student_id, name) VALUES (%s,%s) "
                            "ON CONFLICT DO NOTHING", (sid, tomb(name)))
            _rebuild(cur, sid, _scrub(cur, sid, turns, words))
            memory_store._refresh_frozen(cur, sid)
            vectors.forget(cur, sid, ids)
    _sqlite(sid)
    return True


def forget_all(sid: str, include_notebook: bool = False) -> int:
    """'Forget everything' on You: every memory (as above), session note and summary, open threads closed without a
    note, and any off-the-record chat still in memory. Keep the student's Notebook unless explicitly included."""
    from prototype.api import memory_store, notebook, offrecord, threads, vectors

    with db.cursor() as cur:
        with cur.connection.transaction():
            cur.execute("DELETE FROM p1_shares WHERE student_id=%s", (sid,))  # T178: Forget also revokes every share
            cur.execute("SELECT id, name, description, body, source_turn_id FROM p1_memory WHERE student_id=%s", (sid,))
            rows = [dict(r) for r in cur.fetchall()]
            words = distinctive(cur, sid, [f"{r['name']} {r['description']} {r['body']}" for r in rows])
            cur.execute("DELETE FROM p1_memory WHERE student_id=%s", (sid,))
            cur.execute("UPDATE p1_memory_log SET before=NULL, after=NULL WHERE student_id=%s", (sid,))
            for r in rows:
                memory_store._log(cur, sid, r["id"], "forget", "student")
                if r["name"]:
                    cur.execute("INSERT INTO p1_memory_tombstones (student_id, name) VALUES (%s,%s) "
                                "ON CONFLICT DO NOTHING", (sid, tomb(r["name"])))
            _scrub(cur, sid, [r["source_turn_id"] for r in rows if r["source_turn_id"]], words)
            cur.execute("DELETE FROM p1_session_notes WHERE student_id=%s", (sid,))
            # 6 Dec: Plux stores its chat in p1_turns, so "everything" blanks every stored turn and title, not only
            # the ones a memory came from. The rows stay (counts, order), redacted: context and recall skip them.
            cur.execute("UPDATE p1_turns SET redacted=true, text=%s, reply=NULL, page=NULL "
                        "WHERE student_id=%s AND NOT redacted", (FORGOTTEN, sid))
            cur.execute("UPDATE p1_threads SET title=NULL WHERE student_id=%s", (sid,))
            notebook.stop_agent_use(cur, sid)  # Plux stops reading the Notebook; the notes stay unless ticked
            if include_notebook:
                notebook.forget_all(cur, sid)
                forget_learning(sid)  # the whole-data delete takes the learning state too
            cur.execute("UPDATE p1_threads SET summary='', summary_upto=0, frozen=NULL WHERE student_id=%s", (sid,))
            vectors.forget(cur, sid, None)
            cur.execute("SELECT id FROM p1_threads WHERE student_id=%s AND status='open'", (sid,))
            open_ids = [r["id"] for r in cur.fetchall()]
    for tid in open_ids:
        threads.close(tid, "reset", write_note=False)
    offrecord.forget_student(sid)
    _sqlite(sid)
    return len(rows)


def forget_learning(sid: str) -> None:
    """Delete this student's core loop rows: learner state, answers, week plans, exams, and the planner's profile."""
    from prototype.api import core_loop_planner, core_loop_runtime

    core_loop_runtime.reset_learners([sid])
    with db.cursor() as cur:
        cur.execute("SELECT to_regclass('cl_p2_student') AS t")
        if cur.fetchone()["t"]:  # the planner's tables exist once it has run
            cur.execute("DELETE FROM cl_p2_student WHERE student_id=%s", (sid,))
    core_loop_planner.forget(sid)
