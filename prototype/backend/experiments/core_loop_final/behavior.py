"""Rapid-guess rule for one answer: pure, no I/O.

Rapid guesses sit near chance, so they would pollute ability and item difficulty if the models learned from them.
A fluent, fast right answer on an open item (low guess floor) is a sign of knowing, so it is protected.
"""

from __future__ import annotations

from .config import LoopConfig


def rapid_guess(active_ms: float | None, expected_ms: float | None, first_correct: bool | None, c: float,
                cfg: LoopConfig) -> bool:
    """True when a first try is too fast to be a real attempt: faster than max(2 s, 15% of expected time), and
    either wrong, or right on an item where a guess is plausible (c >= rapid_guess_floor). No expected time for the
    item -> the 2 s floor alone. No answer time -> False."""
    if active_ms is None or first_correct is None:
        return False
    limit = cfg.rapid_min_ms if expected_ms is None else max(cfg.rapid_min_ms, cfg.rapid_ratio * expected_ms)
    fast = active_ms < limit
    return fast and (not first_correct or c >= cfg.rapid_guess_floor)
