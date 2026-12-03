"""A circuit breaker per model (T008, PRD v2 04g §1): after 5 failed calls in 60 s the model is treated as down for
30 s, and calls fail at once to the caller's code fallback instead of each waiting out its own timeout and retries.
After the 30 s one call is let through ("half open"): success closes the breaker, failure opens it again.

Per door instance (one per process in the app), so tests don't share state. Only provider failures count: the daily
cap, a busy slot or a refused call type never reach the provider and never trip it.
"""

from __future__ import annotations

import threading
import time
from collections import deque
from typing import Callable

FAILURES, WINDOW_S, COOL_S = 5, 60.0, 30.0


class Breaker:
    def __init__(self, clock: Callable[[], float] = time.monotonic) -> None:
        self._clock = clock
        self._lock = threading.Lock()
        self._fails: dict[str, deque] = {}
        self._open_until: dict[str, float] = {}
        self._probing: set[str] = set()

    def allow(self, model: str) -> bool:
        """May a call to this model go out now? While open: no. After the cool-down: one probe call at a time."""
        with self._lock:
            until = self._open_until.get(model)
            if until is None:
                return True
            if self._clock() < until or model in self._probing:
                return False
            self._probing.add(model)  # half open: this call is the probe
            return True

    def success(self, model: str) -> None:
        with self._lock:
            self._fails.pop(model, None)
            self._open_until.pop(model, None)
            self._probing.discard(model)

    def failure(self, model: str) -> bool:
        """Record a failed call. True if this failure opened (or re-opened) the breaker."""
        now = self._clock()
        with self._lock:
            if model in self._probing:  # the half-open probe failed: open again
                self._probing.discard(model)
                self._open_until[model] = now + COOL_S
                return True
            q = self._fails.setdefault(model, deque())
            q.append(now)
            while q and now - q[0] > WINDOW_S:
                q.popleft()
            if len(q) >= FAILURES:
                q.clear()
                self._open_until[model] = now + COOL_S
                return True
            return False

    def state(self, model: str) -> str:
        with self._lock:
            until = self._open_until.get(model)
            if until is None:
                return "closed"
            return "open" if self._clock() < until else "half_open"


def refusal(model: str) -> str:
    return (f"Circuit open for '{model}': {FAILURES} failed calls within {WINDOW_S:g} s; the next try is allowed after "
            f"{COOL_S:g} s. No call was made.")
