"""Stuck (wheel-spinning) detector: a learner keeps missing a skill and the mastery score does not move.

Why: a learner who is stuck usually lacks a prerequisite, so more questions on this skill just burn the bank.
The engine answers by sending them to an unproven prerequisite (engine.next_skill) or a worked example.
Pure function: the caller keeps the trailing window in SkillState.recent.
"""

from __future__ import annotations


def is_stuck(recent: list[tuple[bool, float]], attempts: int, cfg) -> bool:
    """recent: trailing (first_try_right, mastery_score_after) for practice answers this episode, oldest first.
    attempts: practice answers on the skill this episode. True when the window is full, at most stuck_max_right of
    it was right on the first try, and the mastery score rose by less than stuck_min_gain across it."""
    window = cfg.stuck_window
    if attempts < cfg.stuck_min_attempts or len(recent) < window:
        return False
    last = recent[-window:]
    share_right = sum(1 for right, _ in last if right) / window
    if share_right > cfg.stuck_max_right:
        return False
    before = recent[-window - 1][1] if len(recent) > window else last[0][1]
    return last[-1][1] - before < cfg.stuck_min_gain
