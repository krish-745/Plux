"""The judge reset (T153, DECISIONS Reset-1): POST /api/admin/reset puts the whole system back to the initial seed, so
judges can run independent cases. Admin edits, course changes, uploads, user history, plans, chats and memory go;
the seed's students, plans, memories and catalogue come back.

Order matters:
1. Drop the engine2 shadow jobs still queued, so none writes p2_* rows after they are emptied.
2. admin_edit.sync: an Adminer edit still queued gets its audit row now, so step 5 can undo it.
3. One transaction undoes every applied course change and every applied course or question admin edit in kg_*,
   newest first by time, then the live uploads are removed. The catalogue is the seed again. After the
   planner is rebuilt, db.ADMIN_TABLES are emptied, including the course-change log and its related tables.
4. Only then, if the catalogue changed, rebuild the planner's world from Postgres: its seed snapshot (Buddy._seed)
   would otherwise keep the edit. Then the engine's own reset: the `engine` schema, db.P1_TABLES, a first plan per
   student.
6. Empty p2_*, the per-student bank history and retrieval log, and the model door's call log and cache.
7. Every in-memory reader of the catalogue reads again; in-memory student state goes; the memory seed comes back.

Not a replay: re-applying course changes after a graph reload is course_changes.replay, its own admin action.
"""

from __future__ import annotations

import queue
import time

SHADOW_WAIT_S = 10.0  # a shadow job in flight finishes in well under a second; never hang the reset on one


def run() -> dict:
    from prototype.api import (admin, admin_edit, course_changes, db, demo_history, engine, memory_store, offrecord,
                               timemachine, vectors)
    from prototype.api.engine2 import store as engine2_store
    from prototype.api.plux.ledger import DEFAULT as plux_ledger

    t0 = time.monotonic()
    dropped = _quiesce_shadow()
    admin_edit.sync(engine.world(), force=True)  # a viewer edit still queued gets its audit row, so it is undone below
    undone, uploads, restored = _undo_catalogue()
    if restored or uploads:
        with engine._world_lock:
            engine._world = None  # Buddy._seed copies the catalogue: build it only after kg_* is the seed again
    w = engine.world()
    w.reset()
    admin_edit._state["kg"] = None  # the rebuilt graph has every question back; nothing is retired now
    from prototype.api import core_loop_planner, core_loop_runtime

    core_loop_runtime.reset_learners()  # cl_* learner rows (also cleared by w.reset(); a no-op then)
    with db.cursor() as cur:
        cur.execute("SELECT to_regclass('cl_p2_student') AS t")
        if cur.fetchone()["t"]:  # the planner's tables exist once it has run
            cur.execute("DELETE FROM cl_p2_student")  # its per-student rows (profile, goals, grades) cascade
    core_loop_planner.forget()
    db.truncate(db.ADMIN_TABLES)
    db.truncate(db.P2_TABLES, restart=True)  # restart: the config, FSRS and item versions come back as version 1
    db.truncate(db.OTHER_TABLES)
    _wipe_model_log()
    course_changes.refresh_readers()
    with vectors._cache_lock:
        vectors._cache.clear()
    with offrecord._lock:
        offrecord._chats.clear()
    plux_ledger.clear()
    with timemachine._reg_lock:
        timemachine._RUN.clear()
    admin._PROOFS.clear()
    engine2_store._SHARED.clear()
    memory_store.load_seed()  # Part 3 §3.8: the demo's memories and earlier session notes come back
    history = None
    if demo_history.enabled():  # the walk-through students' last two weeks, through their own routes
        t1 = time.monotonic()
        history = {"students": demo_history.replay_demo_students(), "seconds": round(time.monotonic() - t1, 2)}
    return {"ok": True, "course_changes_undone": undone, "upload_notes_removed": uploads,
            "shadow_jobs_dropped": dropped, "seconds": round(time.monotonic() - t0, 2),
            **({"demo_history": history} if history else {})}


def _quiesce_shadow() -> int:
    """Drop the queued engine2 shadow submits (they belong to the run being reset), then wait, bounded, for the one in
    flight."""
    from prototype.api.engine2 import shadow

    n = 0
    while True:
        try:
            shadow._jobs.get_nowait()
        except queue.Empty:
            break
        shadow._jobs.task_done()
        n += 1
    deadline = time.monotonic() + SHADOW_WAIT_S
    while shadow._jobs.unfinished_tasks and time.monotonic() < deadline:
        time.sleep(0.02)
    return n


def _wipe_model_log() -> None:
    """The model door's call log, fallbacks and cache (schema `llm`, or the SQLite file with LLM_STORE=sqlite). The
    token ratio stays: it calibrates the size estimate and holds no student data."""
    from prototype.api import db, llm

    door = llm._llm.door if llm._llm is not None else None
    if door is not None:
        door.store.wipe_calls()
        door.store.wipe_cache()
    else:
        db.truncate(("llm_calls", "llm_fallbacks", "llm_cache"), schema="llm")


def _undo_catalogue() -> tuple[list[int], int, int]:
    """Undo, in one transaction, every applied course change and every applied course/question admin edit, newest
    first by time (an edit made after a change may touch what the change made). Then the live uploads go.
    Returns (ids of course changes undone, upload notes removed, catalogue undo steps run)."""
    from prototype.api import admin_edit, db
    from prototype.api import course_changes as cc

    with cc._lock, db.connect(autocommit=False) as conn:
        conn.execute("SELECT set_config('funda.api_edit', 'on', true)")
        events: list[tuple] = []
        for r in conn.execute("SELECT id, at, kind, target, before FROM p1_admin_edits WHERE status = 'applied' "
                              "AND source IN ('admin', 'database') AND kind IN ('course', 'question')").fetchall():
            events.append((r["at"], 0, r["id"], r))
        changes = conn.execute("SELECT id, graph, applied_at, undo FROM p1_course_changes WHERE status = 'applied'").fetchall()
        for r in changes:
            events.append((r["applied_at"], 1, r["id"], r))
        events.sort(key=lambda e: (e[0], e[2]), reverse=True)
        steps = 0
        for _, is_change, _, r in events:
            if is_change:
                cc._undo(conn, r["undo"], r["graph"])
                steps += len(r["undo"])
            else:
                for sql_text, args in admin_edit.catalogue_undo(dict(r)):
                    conn.execute(sql_text, args)
                    steps += 1
        conn.commit()
    uploads = db.reset_uploads()
    cc.refresh_readers()
    return sorted(r["id"] for r in changes), uploads, steps + len(changes)
