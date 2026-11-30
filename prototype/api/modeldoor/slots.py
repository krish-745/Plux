"""How many model calls may run at once, counted in Postgres so the limit holds across server processes (04i §4).

A slot is a Postgres advisory lock, (SLOT_SPACE, i) for i in 0..LLM_CONCURRENCY-1, held on this thread's own
connection for as long as the call runs (for a streamed reply, until the stream ends). A call that finds every slot
taken waits in a short queue (LLM_QUEUE_WAIT_MS); past it the call fails with Busy, and the caller's fallback reply
is used, so the student never sees an error. A crashed process loses its connection and with it its slots.

LLM_CONCURRENCY=0 turns the limit off. If the database can't be reached, the limit is skipped (logged once): a
database hiccup must not stop the model either. The size is [untested]: measure it in the LiteLLM test plan (04i §8).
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
_local = threading.local()
_warned = False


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
    """Hold one slot for the body. Yields the slot number, or None when the limit is off or unreachable."""
    global _warned
    n = limit()
    if n == 0:
        yield None
        return
    try:
        c = _conn()
    except Exception as e:  # noqa: BLE001
        if not _warned:
            _warned = True
            log.warning("model slots skipped, database unreachable: %s", type(e).__name__)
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
