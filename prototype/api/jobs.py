"""Background jobs (Part 2 §2.9, decision PC-08): compaction, thread close, and later memory work, run after the reply.

A lost job means a lost session note, so jobs are rows in Postgres, not fire-and-forget tasks:
- `enqueue()` inserts one pending row per (kind, key); pass the caller's cursor to insert it in the same transaction
  as the turn that caused it, so the turn and its follow-up work commit (or roll back) together;
- one worker thread, started in the app's lifespan, claims rows with FOR UPDATE SKIP LOCKED and retries a failure
  three times, after 30 s, 2 min and 10 min;
- every handler is idempotent (compare-and-set on summary_upto, a unique thread_id on session notes).
Tests call `run_pending()` directly; P1_JOBS_WORKER=0 (set by conftest) keeps the thread off.
"""

from __future__ import annotations

import logging
import os
import threading
from collections.abc import Callable
from typing import Any

import psycopg
from psycopg.types.json import Jsonb

from prototype.api import db

log = logging.getLogger("funda.jobs")

SCHEMA = """
CREATE TABLE IF NOT EXISTS p1_jobs (
  id         bigserial PRIMARY KEY,
  kind       text NOT NULL,
  key        text NOT NULL,
  payload    jsonb NOT NULL DEFAULT '{}',
  status     text NOT NULL DEFAULT 'pending',
  attempts   int NOT NULL DEFAULT 0,
  run_after  timestamptz NOT NULL DEFAULT now(),
  error      text,
  created_at timestamptz NOT NULL DEFAULT now()
);
CREATE UNIQUE INDEX IF NOT EXISTS p1_jobs_one_pending ON p1_jobs (kind, key) WHERE status = 'pending';
CREATE INDEX IF NOT EXISTS p1_jobs_due ON p1_jobs (status, run_after);
"""
TABLES = ("p1_jobs",)

RETRY_DELAYS_S = (30, 120, 600)
HANDLERS: dict[str, Callable[[str, dict], Any]] = {}


def handler(kind: str):
    def wrap(fn):
        HANDLERS[kind] = fn
        return fn
    return wrap


def enqueue(kind: str, key: str, payload: dict | None = None, cur=None, delay_s: float = 0) -> bool:
    """Queue one job; a second pending job for the same (kind, key) is not inserted. True if inserted."""
    sql = ("INSERT INTO p1_jobs (kind, key, payload, run_after) VALUES (%s,%s,%s, now() + make_interval(secs => %s)) "
           "ON CONFLICT (kind, key) WHERE status = 'pending' DO NOTHING RETURNING id")
    args = (kind, key, Jsonb(payload or {}), delay_s)
    if cur is not None:
        cur.execute(sql, args)
        return cur.fetchone() is not None
    with db.cursor() as c:
        c.execute(sql, args)
        return c.fetchone() is not None


def _claim() -> dict | None:
    with db.cursor() as cur:
        cur.execute(
            "UPDATE p1_jobs SET status='running', attempts=attempts+1 WHERE id = ("
            "  SELECT id FROM p1_jobs WHERE status='pending' AND run_after <= now() "
            "  ORDER BY id FOR UPDATE SKIP LOCKED LIMIT 1) RETURNING id, kind, key, payload, attempts")
        r = cur.fetchone()
    return dict(r) if r else None


def _finish(job: dict, error: str | None) -> None:
    with db.cursor() as cur:
        if error is None:
            cur.execute("UPDATE p1_jobs SET status='done', error=NULL WHERE id=%s", (job["id"],))
            return
        if job["attempts"] <= len(RETRY_DELAYS_S):
            try:
                cur.execute("UPDATE p1_jobs SET status='pending', error=%s, "
                            "run_after = now() + make_interval(secs => %s) WHERE id=%s",
                            (error[:500], RETRY_DELAYS_S[job["attempts"] - 1], job["id"]))
                return
            except psycopg.errors.UniqueViolation:  # a newer pending job for the same key covers it
                pass
        cur.execute("UPDATE p1_jobs SET status='failed', error=%s WHERE id=%s", (error[:500], job["id"]))
    from prototype.api import degraded

    degraded.note("job", f"failed:{job['kind']}")  # audit P5: a job that gave up shows on the status page


def failed(limit: int = 50) -> list[dict]:
    """Jobs that gave up after their retries, newest first (the admin status shows them)."""
    with db.cursor() as cur:
        cur.execute("SELECT id, kind, key, attempts, error, created_at FROM p1_jobs WHERE status='failed' "
                    "ORDER BY id DESC LIMIT %s", (limit,))
        return [{**dict(r), "created_at": r["created_at"].isoformat(timespec="seconds")} for r in cur.fetchall()]


def run_one() -> dict | None:
    job = _claim()
    if job is None:
        return None
    fn = HANDLERS.get(job["kind"])
    try:
        if fn is None:
            raise RuntimeError(f"no handler for {job['kind']}")
        fn(job["key"], job["payload"] or {})
    except Exception as e:  # noqa: BLE001 - a failed job is retried, never raised into the worker
        log.warning("job %s %s failed: %s", job["kind"], job["key"], e)
        _finish(job, f"{type(e).__name__}: {e}")
        job["error"] = str(e)
        return job
    _finish(job, None)
    return job


def run_pending(limit: int = 1000, ignore_delay: bool = False) -> int:
    """Run due jobs now (tests and admin). With ignore_delay, retries waiting on their back-off run too."""
    if ignore_delay:
        with db.cursor() as cur:
            cur.execute("UPDATE p1_jobs SET run_after=now() WHERE status='pending' AND run_after > now()")
    n = 0
    while n < limit and run_one() is not None:
        n += 1
    return n


def recover() -> None:
    """At start: a job left 'running' by a process that died goes back to pending."""
    try:
        with db.cursor() as cur:
            cur.execute("UPDATE p1_jobs SET status='pending' WHERE status='running'")
    except psycopg.errors.UniqueViolation:
        with db.cursor() as cur:
            cur.execute("UPDATE p1_jobs SET status='failed', error='superseded at restart' WHERE status='running'")


_stop = threading.Event()
_thread: threading.Thread | None = None


def worker_enabled() -> bool:
    return os.environ.get("P1_JOBS_WORKER", "1") not in ("0", "false", "off", "")


def start() -> None:
    global _thread
    if not worker_enabled() or (_thread and _thread.is_alive()):
        return
    recover()
    _stop.clear()
    _thread = threading.Thread(target=_loop, name="p1-jobs", daemon=True)
    _thread.start()


def stop() -> None:
    _stop.set()


def _loop() -> None:
    while not _stop.is_set():
        try:
            did = run_one()
        except Exception as e:  # noqa: BLE001 - the database restarting must not kill the worker
            log.warning("jobs worker: %s", type(e).__name__)
            did = None
        if did is None:
            _stop.wait(1.0)
