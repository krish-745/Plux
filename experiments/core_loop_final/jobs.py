"""Wiring for the unified backend's in-process job queue (prototype/api/jobs.py: `@jobs.handler(kind)`, handlers
take (key, payload)). Call `register(jobs)` once at start-up and enqueue `core_loop_nightly` with a daily key, e.g.
`jobs.enqueue("core_loop_nightly", date.today().isoformat())`; the key makes it run at most once a day.
"""

from __future__ import annotations

KIND = "core_loop_nightly"


def handle(key: str, payload: dict) -> dict:
    from . import nightly
    from .store import PgStore, connect

    with connect() as conn:
        store = PgStore(conn)
        store.migrate()
        out = nightly.run_if_due(store)  # shares the once-a-night marker with scheduler.py
        conn.commit()
        return out


def register(jobs_module) -> None:
    jobs_module.handler(KIND)(handle)
