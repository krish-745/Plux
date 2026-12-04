"""When the app quietly does less than it should, it says so here (audit 1 Dec, §5 "Pipeline leaks").

Model-call fallbacks were already logged (llm_fallbacks). Search, embedding, memory, job and slot failures were not:
retrieval looked fine from the outside while every search ran without a floor. Each of those places now calls
`note(kind, reason)`.

- Off the hot path: notes are counted in memory and written as one row per (kind, reason) per FLUSH_S, so a failure
  that hits every turn costs one insert a minute, not one per turn.
- Reasons only, never student text, ids or prompts: this table is for operators.
- `summary()` merges the stored rows with the counts not yet written, so a failure while the database is down (the
  model-slot fallback) still shows on the status page.
- In db.P1_TABLES: a lab reset clears it.
"""

from __future__ import annotations

import logging
import threading
import time
from collections import Counter

log = logging.getLogger("funda.degraded")

SCHEMA = """
CREATE TABLE IF NOT EXISTS p1_degraded (
  id      bigserial PRIMARY KEY,
  kind    text NOT NULL,          -- retrieval | embedding | memory | job | slots | params | cost | redacted | model
  reason  text NOT NULL,          -- a short code, never student text
  n       int NOT NULL,
  since   timestamptz NOT NULL,
  until   timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS p1_degraded_until ON p1_degraded (until);
"""
TABLES = ("p1_degraded",)

FLUSH_S = 60.0
KINDS = ("retrieval", "embedding", "memory", "job", "slots", "params", "cost", "redacted", "model")
# "model": T156, a template or rule stood in because no model is set at all (no door to log it to); reason off:<call>

_lock = threading.Lock()
_counts: Counter = Counter()
_since: dict[tuple[str, str], float] = {}
_last_flush = time.monotonic()
_warned: set[tuple[str, str]] = set()


def note(kind: str, reason: str, n: int = 1) -> None:
    """Count `n` degraded events. Never raises; the first of each (kind, reason) in a process is also logged."""
    global _last_flush
    key = (kind, (reason or "unknown")[:120])
    try:
        with _lock:
            _counts[key] += n
            _since.setdefault(key, time.time())
            due = time.monotonic() - _last_flush >= FLUSH_S
        if key not in _warned:
            _warned.add(key)
            log.warning("degraded: %s: %s", *key)
        if due:
            flush()
    except Exception:  # noqa: BLE001 - recording a problem must never become one
        pass


def flush() -> int:
    """Write the counts kept in memory, one row each. Returns rows written; on a database error they stay counted."""
    global _last_flush
    with _lock:
        pending = dict(_counts)
        since = dict(_since)
        _counts.clear()
        _since.clear()
        _last_flush = time.monotonic()
    if not pending:
        return 0
    try:
        from prototype.api import db

        with db.cursor() as cur:
            for (kind, reason), n in pending.items():
                cur.execute("INSERT INTO p1_degraded (kind, reason, n, since) VALUES (%s, %s, %s, to_timestamp(%s))",
                            (kind, reason, n, since.get((kind, reason), time.time())))
        return len(pending)
    except Exception:  # noqa: BLE001 - database down: keep the counts for the next flush
        with _lock:
            for k, n in pending.items():
                _counts[k] += n
                _since.setdefault(k, since.get(k, time.time()))
        return 0


def summary(hours: int = 24) -> list[dict]:
    """[{kind, reason, n, last}] over the last `hours`, stored rows plus counts not yet written, most frequent first."""
    out: Counter = Counter()
    last: dict[tuple[str, str], str] = {}
    try:
        from prototype.api import db

        with db.cursor() as cur:
            cur.execute("""SELECT kind, reason, sum(n) AS n, max(until) AS last FROM p1_degraded
                           WHERE until > now() - make_interval(hours => %s) GROUP BY 1, 2""", (hours,))
            for r in cur.fetchall():
                out[(r["kind"], r["reason"])] += int(r["n"])
                last[(r["kind"], r["reason"])] = r["last"].isoformat(timespec="seconds")
    except Exception:  # noqa: BLE001 - the database being down is itself shown by the in-memory counts
        pass
    with _lock:
        for k, n in _counts.items():
            out[k] += n
            last[k] = "not yet written"
    return [{"kind": k, "reason": r, "n": n, "last": last.get((k, r))} for (k, r), n in out.most_common()]


def reset_memory() -> None:
    """Tests: forget the counts held in memory."""
    with _lock:
        _counts.clear()
        _since.clear()
    _warned.clear()
