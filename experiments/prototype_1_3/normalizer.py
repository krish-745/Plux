"""Module 6: turn one evidence event into (y_eff, w, is_completion_only).

Follows the notes' normalize_signal, minus self_declared and prior_course_grade (change 3:
those seed priors in kt_engine.init_skill and never arrive as events).
"""

from __future__ import annotations

import math

from experiments.prototype_1_3.schemas import EvidenceEvent
from experiments.prototype_1_3.stats import clip

BASE_WEIGHTS = {
    "diagnostic_quiz": 1.2,
    "active_exercise": 1.8,
    "tma_project": 3.3,
    "final_exam": 5.0,
    "board_practice": 0.3,  # X5: a correct tap on a Board question; the lightest signal, never proof
}
GAMMA_ATTEMPTS = 0.15
GAMMA_TIME = 0.10
SLOW_RATIO = 1.5
RAPID_RATIO = 0.15
RAPID_GUESS_FACTOR = 0.30


def normalize_signal(event: EvidenceEvent) -> tuple[float | None, float, bool]:
    if event.signal_type == "module_completion":
        return None, 0.0, True  # marks completion; never grants mastery

    w = BASE_WEIGHTS[event.signal_type] * (1.0 + event.assessment_weight / 100.0)
    y_raw = clip(event.raw_score / 100.0)
    attempt_penalty = math.exp(-GAMMA_ATTEMPTS * max(0, event.attempts - 1))
    time_ratio = event.time_spent_mins / max(1.0, event.expected_time_mins)
    time_penalty = math.exp(-GAMMA_TIME * max(0.0, time_ratio - SLOW_RATIO))
    if time_ratio < RAPID_RATIO and y_raw < 0.50:  # fast and wrong: probably a guess
        w *= RAPID_GUESS_FACTOR
    return clip(y_raw * attempt_penalty * time_penalty), w, False


def is_rapid_guess(event: EvidenceEvent) -> bool:
    if event.signal_type == "module_completion":
        return False
    ratio = event.time_spent_mins / max(1.0, event.expected_time_mins)
    return ratio < RAPID_RATIO and event.raw_score < 50
