"""Hidden two-trace memory generator, FSRS-6 stepwise scheduler, and personal scale fit."""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass

# Two-trace hidden memory constants (SPEC.md)
TRACE_INIT_X = 2.4
TRACE_INIT_Y = 0.8
FAST_RATIO = 6.0  # fast trace half-life is h / 6
FEEDBACK_X = 1.4
FEEDBACK_Y_RETRIEVED = 0.85
FEEDBACK_Y_FAILED = 0.30
P_PASS_RETRIEVED = 0.95
P_PASS_FAILED = 0.25

# FSRS-6 stock weights (engine/fsrs.py:22-23, transcribed from py-fsrs)
FSRS_DEFAULT_WEIGHTS: tuple[float, ...] = (
    0.212, 1.2931, 2.3065, 8.2956, 6.4133, 0.8334, 3.0194, 0.001,
    1.8722, 0.1666, 0.796, 1.4835, 0.0614, 0.2629, 1.6483, 0.6014,
    1.8729, 0.5425, 0.0912, 0.0658, 0.1542,
)
FSRS_RETENTION = 0.90
AGAIN, HARD, GOOD, EASY = 1, 2, 3, 4

# Personal stability scale grid and Gaussian log-prior (SPEC.md)
SCALE_GRID_J: tuple[int, ...] = tuple(range(-6, 7))
SCALE_GRID_S: tuple[float, ...] = tuple(2.0 ** (j / 4.0) for j in SCALE_GRID_J)
PRIOR_SD = 0.5


@dataclass(frozen=True)
class TwoTraceState:
    """Two independently decaying memory traces (fast x, slow y)."""

    x: float
    y: float


def trace_decay(state: TwoTraceState, elapsed_days: float, half_life_days: float) -> TwoTraceState:
    """Decay x with half-life h/6 and y with half-life h over elapsed_days."""
    if elapsed_days <= 0.0 or math.isinf(half_life_days):
        return state
    g = float(elapsed_days)
    h = float(half_life_days)
    return TwoTraceState(
        x=state.x * (2.0 ** (-FAST_RATIO * g / h)),
        y=state.y * (2.0 ** (-g / h)),
    )


def trace_retrieval_prob(state: TwoTraceState) -> float:
    """Hidden retrieval probability p = 1 - exp(-(x + y))."""
    return 1.0 - math.exp(-(state.x + state.y))


def trace_review(
    state: TwoTraceState, u_retrieve: float, u_pass: float
) -> tuple[TwoTraceState, float, bool, bool]:
    """Execute one review with pre-review state and two uniform draws.

    Returns (post_feedback_state, pre_review_p, retrieved, passed).
    Corrective feedback uses actual hidden retrieval (not lucky-guess pass).
    """
    p = trace_retrieval_prob(state)
    retrieved = u_retrieve < p
    passed = u_pass < (P_PASS_RETRIEVED if retrieved else P_PASS_FAILED)
    new_x = state.x + FEEDBACK_X
    new_y = state.y + (FEEDBACK_Y_RETRIEVED if retrieved else FEEDBACK_Y_FAILED)
    return TwoTraceState(new_x, new_y), p, retrieved, passed


@dataclass(frozen=True)
class FsrsState:
    """Stepwise FSRS-6 state for integer-day simulations."""

    s: float
    d: float
    last_day: int


class Fsrs6:
    """Stepwise FSRS-6 matching experiments/prototype_2/memory.py:46-77."""

    def __init__(
        self,
        weights: Sequence[float] = FSRS_DEFAULT_WEIGHTS,
        retention: float = FSRS_RETENTION,
        scale: float = 1.0,
    ):
        if len(weights) != 21:
            raise ValueError(f"FSRS-6 needs 21 weights, got {len(weights)}")
        self.w = tuple(float(x) for x in weights)
        self.retention = float(retention)
        self.scale = float(scale)
        self.decay = -self.w[20]
        self.factor = 0.9 ** (1.0 / self.decay) - 1.0
        self._d0_easy = self._d0(EASY)
        self._ret_mult = (self.retention ** (1.0 / self.decay) - 1.0) / self.factor
        self._lapse_cap_div = math.exp(self.w[17] * self.w[18])
        self._exp_w8 = math.exp(self.w[8])

    def _d0(self, g: int) -> float:
        return min(10.0, max(1.0, self.w[4] - math.exp(self.w[5] * (g - 1)) + 1.0))

    def recall(self, s: float, elapsed_days: float) -> float:
        t = elapsed_days if elapsed_days > 0.0 else 0.0
        return (1.0 + self.factor * t / (s * self.scale)) ** self.decay

    def start(self, grade: int, day: int) -> FsrsState:
        return FsrsState(max(0.01, self.w[grade - 1]), self._d0(grade), day)

    def review(self, state: FsrsState, grade: int, day: int) -> FsrsState:
        w = self.w
        s, d = state.s, state.d
        rec = self.recall(s, day - state.last_day)
        if grade >= HARD:
            hard = w[15] if grade == HARD else 1.0
            easy = w[16] if grade == EASY else 1.0
            s = s * (
                1.0
                + self._exp_w8
                * (11.0 - d)
                * (s ** (-w[9]))
                * (math.exp((1.0 - rec) * w[10]) - 1.0)
                * hard
                * easy
            )
        else:
            lapse = (
                w[11]
                * (d ** (-w[12]))
                * (((s + 1.0) ** w[13]) - 1.0)
                * math.exp((1.0 - rec) * w[14])
            )
            s = min(lapse, s / self._lapse_cap_div)
        d = d + (-w[6] * (grade - 3)) * (10.0 - d) / 9.0
        d = min(10.0, max(1.0, w[7] * self._d0_easy + (1.0 - w[7]) * d))
        return FsrsState(max(0.01, s), d, day)

    def interval_days(self, state: FsrsState) -> int:
        days = self.scale * state.s * self._ret_mult
        return max(1, round(days))

    def due_day(self, state: FsrsState) -> int:
        return state.last_day + self.interval_days(state)


def fit_personal_scale(
    card_histories: Sequence[tuple[int, Sequence[tuple[int, bool]]]],
    weights: Sequence[float] = FSRS_DEFAULT_WEIGHTS,
    grid_min: int = -6,
    grid_max: int = 6,
) -> tuple[int, float, dict[int, float]]:
    """Fit personal stability scale s = 2^(j/4) for j in grid_min..grid_max on one student's calibration log.

    Minimizes summed Bernoulli NLL with pass probability 0.25 + 0.70 * FSRS recall
    before each observed answer (excluding day -180 initial assessments), plus
    (ln s)^2 / (2 * 0.5^2). Breaks ties by smallest abs(j), then lowest j.
    """
    losses_by_j: dict[int, float] = {}
    best_key: tuple[float, int, int] | None = None
    best_j = 0
    best_s = 1.0
    inv_2var = 1.0 / (2.0 * PRIOR_SD * PRIOR_SD)

    for j in range(grid_min, grid_max + 1):
        s = 2.0 ** (j / 4.0)
        fsrs = Fsrs6(weights=weights, retention=FSRS_RETENTION, scale=s)
        nll = 0.0
        for start_day, events in card_histories:
            st = fsrs.start(GOOD, start_day)
            for day, passed in events:
                rec = fsrs.recall(st.s, day - st.last_day)
                q = 0.25 + 0.70 * rec
                nll += -math.log(q if passed else (1.0 - q))
                st = fsrs.review(st, GOOD if passed else AGAIN, day)
        ln_s = math.log(s)
        obj = nll + (ln_s * ln_s) * inv_2var
        losses_by_j[j] = obj
        key = (obj, abs(j), j)
        if best_key is None or key < best_key:
            best_key = key
            best_j = j
            best_s = s

    return best_j, best_s, losses_by_j
