"""The judge reset (T153, DECISIONS Reset-1): POST /api/admin/reset puts the whole system back to the initial seed, so
judges can run independent cases. Admin edits, course changes, uploads, user history, plans, chats and memory go;
the seed's students, plans, memories and catalogue come back.

Order matters:
1. Drop the engine2 shadow jobs still queued, so none writes p2_* rows after they are emptied.
2. admin_edit.sync: an Adminer edit still queued gets its audit row now, so step 5 can undo it.
3. Undo every course change (newest first) and every live upload in kg_*. The catalogue is the seed again.
4. If the catalogue changed, rebuild the planner's world from Postgres: its seed snapshot (Buddy._seed) holds the
   changed catalogue. Then the engine's own reset: the `engine` schema, db.P1_TABLES, a first plan per student.
5. admin_edit.sync again: the engine's admin_log is empty now, so every course or question edit is undone in kg_*.
   Then its log goes (db.ADMIN_TABLES).
6. Empty p2_*, the per-student bank history and retrieval log, and the model door's call log and cache.
7. Every in-memory reader of the catalogue reads again; in-memory student state goes; the memory seed comes back.

Not a replay: re-applying course changes after a graph reload is course_changes.replay, its own admin action.
"""

from __future__ import annotations

import queue
import time

SHADOW_WAIT_S = 10.0  # a shadow job in flight finishes in well under a second; never hang the reset on one


def run() -> dict:
    from prototype.api import admin, admin_edit, course_changes, db, engine, memory_store, offrecord, timemachine, vectors
    from prototype.api.engine2 import store as engine2_store

    t0 = time.monotonic()
    dropped = _quiesce_shadow()
    admin_edit.sync(engine.world(), force=True)
    undone = course_changes.undo_all()
    uploads = db.reset_uploads()
    if undone or uploads:
        with engine._world_lock:
            engine._world = None
    w = engine.world()
    w.reset()
    admin_edit.sync(w, force=True)  # C1: a reset undoes catalogue edits in kg_* too
    db.truncate(db.ADMIN_TABLES)
    db.truncate(db.P2_TABLES, restart=True)  # restart: the config, FSRS and item versions come back as version 1
    db.truncate(db.OTHER_TABLES)
    _wipe_model_log()
    course_changes.refresh_readers()
    with vectors._cache_lock:
        vectors._cache.clear()
    with offrecord._lock:
        offrecord._chats.clear()
    with timemachine._reg_lock:
        timemachine._RUN.clear()
    admin._PROOFS.clear()
    engine2_store._SHARED.clear()
    memory_store.load_seed()  # Part 3 §3.8: the demo's memories and earlier session notes come back
    return {"ok": True, "course_changes_undone": undone, "upload_notes_removed": uploads,
            "shadow_jobs_dropped": dropped, "seconds": round(time.monotonic() - t0, 2)}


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
