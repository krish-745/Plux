"""Starts the nightly batch from inside the server, so tuning happens without an outside cron or job queue.

The router calls `poke()` on every request. At most once per cfg.nightly_poll_minutes per process, poke starts a
background thread that opens its own connection and calls nightly.run_if_due: it runs the batch once per night, after
cfg.nightly_hour, whichever process gets there first (advisory lock + marker row). Requests never wait for it.
Set CORE_LOOP_AUTO_NIGHTLY=0 to switch this off (tests, or a deployment that runs the job from cron instead).
"""

from __future__ import annotations

import logging
import os
import threading
import time
from collections.abc import Callable

from .config import DEFAULT, LoopConfig

log = logging.getLogger(__name__)
_guard = threading.Lock()
_next_check = 0.0
_thread: threading.Thread | None = None


def enabled() -> bool:
    return os.environ.get("CORE_LOOP_AUTO_NIGHTLY", "1") != "0"


def _run(cfg: LoopConfig) -> None:
    from . import nightly
    from .store import PgStore, connect

    try:
        with connect() as conn:
            store = PgStore(conn)
            store.migrate()
            out = nightly.run_if_due(store, cfg=cfg)
            if out["action"] == "ran":
                log.info("core loop nightly batch ran: %s", {k: v for k, v in out.items() if k != "action"})
    except Exception:  # a failed check must never break a request; the next poke tries again
        log.exception("core loop nightly batch failed")


def poke(cfg: LoopConfig = DEFAULT, runner: Callable[[LoopConfig], None] | None = None) -> bool:
    """Start a background check if one is due. Returns True when a check was started."""
    global _next_check, _thread
    if not enabled():
        return False
    now = time.monotonic()
    with _guard:
        if now < _next_check or (_thread is not None and _thread.is_alive()):
            return False
        _next_check = now + cfg.nightly_poll_minutes * 60
        _thread = threading.Thread(target=runner or _run, args=(cfg,), daemon=True, name="core-loop-nightly")
        _thread.start()
    return True


def reset() -> None:
    """Tests only: forget the last check time."""
    global _next_check, _thread
    with _guard:
        _next_check, _thread = 0.0, None
