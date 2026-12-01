"""How many model calls may run at once, counted in Postgres so the limit holds across server processes (04i §4).

A slot is a Postgres advisory lock, (SLOT_SPACE, i) for i in 0..LLM_CONCURRENCY-1, held on this thread's own
connection for as long as the call runs (for a streamed reply, until the stream ends). A call that finds every slot
taken waits in a short queue (LLM_QUEUE_WAIT_MS); past it the call fails with Busy, and the caller's fallback reply
is used, so the student never sees an error. A crashed process loses its connection and with it its slots.

LLM_CONCURRENCY=0 turns the limit off. If the database can't be reached, the same limit holds per process instead (a
local semaphore, same queue wait), and the database is tried again only after RETRY_DB_S, so a database that is down
costs one 3 s connect, not one per call (audit 1 Dec, P7: before, the limit was simply skipped). Each fallback is
counted in `degraded`. The size is [untested]: measure it in the LiteLLM test plan (04i §8).
"""

from __future__ import annotations

import logging
import os
import threading
import time
from contextlib import contextmanager
from typing import Any, Callable, Iterator

log = logging.getLogger("funda.door.slots")
SLOT_SPACE = 640_401  # first key of the advisory-lock pair: "llm slots"
RETRY_DB_S = 30.0
_local = threading.local()
_warned = False
_db_down_until = 0.0
_sem: threading.BoundedSemaphore | None = None
_sem_size = 0
_sem_lock = threading.Lock()


def _local_sem(n: int) -> threading.BoundedSemaphore:
    """The per-process stand-in for the Postgres slots, sized like them."""
    global _sem, _sem_size
    with _sem_lock:
        if _sem is None or _sem_size != n:
            _sem, _sem_size = threading.BoundedSemaphore(n), n
        return _sem


def _reset_local() -> None:
    """Tests: forget the down-database window and the local semaphore."""
    global _db_down_until, _sem, _sem_size
    _db_down_until, _sem, _sem_size = 0.0, None, 0


def _note(reason: str) -> None:
    try:
        from prototype.api import degraded

        degraded.note("slots", reason)
    except Exception:  # noqa: BLE001
        pass


@contextmanager
def _local_slot(n: int) -> Iterator[None]:
    sem = _local_sem(n)
    if not sem.acquire(timeout=queue_wait_s()):
        raise Busy(f"all {n} model slots busy for {queue_wait_s():.1f}s (LLM_CONCURRENCY, local while the database "
                   "is down)")
    try:
        yield None
    finally:
        sem.release()


class Busy(RuntimeError):
    """Every model slot stayed taken for the whole queue wait."""


def limit() -> int:
    try:
        return max(0, int(os.environ.get("LLM_CONCURRENCY") or 8))
    except ValueError:
        return 8


def queue_wait_s() -> float:
    try:
        return max(0, int(os.environ.get("LLM_QUEUE_WAIT_MS") or 1500)) / 1000.0
    except ValueError:
        return 1.5


def _conn():
    import psycopg

    from prototype.api.config import get_p1_settings

    c = getattr(_local, "c", None)
    if c is None or c.closed:
        c = psycopg.connect(get_p1_settings().database_url, autocommit=True, connect_timeout=3)
        _local.c = c
    return c


@contextmanager
def slot() -> Iterator[int | None]:
    """Hold one slot for the body. Yields the slot number, or None when the limit is off or held per process."""
    global _warned, _db_down_until
    n = limit()
    if n == 0:
        yield None
        return
    if time.monotonic() < _db_down_until:
        _note("local_limit:db_down")
        with _local_slot(n):
            yield None
        return
    try:
        c = _conn()
    except Exception as e:  # noqa: BLE001
        _db_down_until = time.monotonic() + RETRY_DB_S
        if not _warned:
            _warned = True
            log.warning("model slots held per process, database unreachable: %s", type(e).__name__)
        _note(f"local_limit:{type(e).__name__}")
        with _local_slot(n):
            yield None
        return
    got = None
    deadline = time.monotonic() + queue_wait_s()
    while got is None:
        for i in range(n):
            if c.execute("SELECT pg_try_advisory_lock(%s, %s)", (SLOT_SPACE, i)).fetchone()[0]:
                got = i
                break
        if got is None:
            if time.monotonic() >= deadline:
                raise Busy(f"all {n} model slots busy for {queue_wait_s():.1f}s (LLM_CONCURRENCY)")
            time.sleep(0.05)
    try:
        yield got
    finally:
        try:
            c.execute("SELECT pg_advisory_unlock(%s, %s)", (SLOT_SPACE, got))
        except Exception:  # noqa: BLE001 - a lost connection already released the lock
            _local.c = None


def in_use() -> int:
    """Slots taken right now, across every process (for the admin status)."""
    try:
        c = _conn()
        return int(c.execute("SELECT count(*) FROM pg_locks WHERE locktype='advisory' AND classid=%s AND granted",
                             (SLOT_SPACE,)).fetchone()[0])
    except Exception:  # noqa: BLE001
        return -1


def limited(completion: Callable[..., Any]) -> Callable[..., Any]:
    """Wrap a completion function so each call (and each stream, until it ends) holds a slot."""

    def call(**kw: Any) -> Any:
        if kw.get("stream"):
            def gen():
                with slot():
                    yield from completion(**kw)
            return gen()
        with slot():
            return completion(**kw)

    return call
