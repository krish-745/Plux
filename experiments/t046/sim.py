"""Core T046 review-timing simulator: named PCG64 streams, calibration, queue, and 8-core runner."""

from __future__ import annotations

import math
import os
import time
from collections.abc import Callable, Sequence
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass

import numpy as np

from experiments.t046.memory import (
    FAST_RATIO,
    FEEDBACK_X,
    FEEDBACK_Y_FAILED,
    FEEDBACK_Y_RETRIEVED,
    P_PASS_FAILED,
    P_PASS_RETRIEVED,
    TRACE_INIT_X,
    TRACE_INIT_Y,
    TwoTraceState,
    fit_personal_scale,
    trace_decay,
    trace_review,
)
from experiments.t046.policies import ARM_NAMES, make_policy
from experiments.t046.profiles import StudentProfile, compute_weekly_slots, daily_slot_schedule

FROZEN_SEEDS: tuple[int, ...] = (46, 146, 246)
N_CAL_CARDS = 24
N_EVAL_CARDS = 24
CAL_START_DAY = -180
EVAL_DAYS = 168
EVAL_WEEKS = 24.0
STUDENT_HL_LOG_SD = 0.20
CARD_HL_LOG_SD = 0.35
MISS_PROB = 0.15
HOLIDAY_START_MIN = 43
HOLIDAY_START_MAX = 99  # inclusive
HOLIDAY_LENGTH = 14
CAL_BINS: tuple[tuple[int, int], ...] = ((1, 7), (8, 21), (28, 56))
GAP_BIN_NAMES: tuple[str, ...] = ("1-7", "8-21", "22-27", ">=28")

# Named stream identifiers for SeedSequence
PHASE_STUDENT = 1
PHASE_CALIBRATION = 2
PHASE_EVAL = 3

DRAW_STUDENT_H = 1
DRAW_CARD_H = 2
DRAW_CAL_PERM = 3
DRAW_CAL_GAP = 4
DRAW_ANSWER = 5
DRAW_HOLIDAY = 6
DRAW_MISS = 7

DAY_OFFSET = 1000  # maps day >= -180 to strictly positive SeedSequence integer


def make_rng(seed: int, anon_idx: int, phase: int, draw_type: int, *extra: int) -> np.random.Generator:
    """Create a deterministic named NumPy PCG64 stream from SeedSequence."""
    entropy = [int(seed), int(anon_idx), int(phase), int(draw_type), *(int(e) for e in extra)]
    return np.random.Generator(np.random.PCG64(np.random.SeedSequence(entropy)))


def gap_bin(gap_days: int) -> str:
    if gap_days <= 7:
        return "1-7"
    if gap_days <= 21:
        return "8-21"
    if gap_days <= 27:
        return "22-27"
    return ">=28"


def empty_gap_bins() -> dict[str, int]:
    return {k: 0 for k in GAP_BIN_NAMES}


def draw_student_half_life(profile: StudentProfile, seed: int) -> float:
    rng = make_rng(seed, profile.anon_idx, PHASE_STUDENT, DRAW_STUDENT_H)
    return float(profile.half_life_days * math.exp(float(rng.normal(0.0, STUDENT_HL_LOG_SD))))


def draw_card_half_lives(anon_idx: int, seed: int, phase: int, student_h: float, n_cards: int) -> np.ndarray:
    hs = np.empty(n_cards, dtype=np.float64)
    for c in range(n_cards):
        rng = make_rng(seed, anon_idx, phase, DRAW_CARD_H, c)
        hs[c] = student_h * math.exp(float(rng.normal(0.0, CARD_HL_LOG_SD)))
    return hs


def build_calendar(
    profile: StudentProfile,
    seed: int,
    eval_days: int = EVAL_DAYS,
    revision_share: float = 0.10,
    unlimited: bool = False,
) -> tuple[int, dict[int, bool], dict[int, int], dict[int, int]]:
    """Build per-day attendance and slot schedule for days 1..eval_days.

    When `unlimited` is True, non-holiday/non-missed days use sentinel -1 (no capacity cap),
    while holiday and missed days still get 0 slots.
    """
    hol_rng = make_rng(seed, profile.anon_idx, PHASE_EVAL, DRAW_HOLIDAY)
    holiday_start = int(hol_rng.integers(HOLIDAY_START_MIN, HOLIDAY_START_MAX + 1))
    holiday_end = holiday_start + HOLIDAY_LENGTH - 1

    if math.isclose(revision_share, 0.10, rel_tol=0.0, abs_tol=1e-12):
        weekly_slots = profile.weekly_slots
    else:
        weekly_slots = compute_weekly_slots(profile.real_hours_per_week, profile.pace, revision_share)
    week_sched = daily_slot_schedule(weekly_slots)
    is_missed: dict[int, bool] = {}
    avail_slots: dict[int, int] = {}
    nominal_slots: dict[int, int] = {}

    for d in range(1, eval_days + 1):
        miss_rng = make_rng(seed, profile.anon_idx, PHASE_EVAL, DRAW_MISS, d)
        missed = bool(miss_rng.random() < MISS_PROB)
        is_missed[d] = missed
        nom = -1 if unlimited else week_sched[(d - 1) % 7]
        nominal_slots[d] = nom
        if (holiday_start <= d <= holiday_end) or missed:
            avail_slots[d] = 0
        else:
            avail_slots[d] = nom

    return holiday_start, is_missed, avail_slots, nominal_slots


@dataclass(frozen=True)
class CalibrationResult:
    anon_idx: int
    seed: int
    student_h: float
    best_j: int
    fitted_scale: float
    review_count: int
    gaps_by_bin: dict[str, int]
    histories: tuple[tuple[int, tuple[tuple[int, bool], ...]], ...]


def run_calibration(
    profile: StudentProfile, seed: int, student_h: float, grid_min: int = -6
) -> CalibrationResult:
    """Run the prescheduled 24-card x 3-review calibration protocol before day 0."""
    card_hs = draw_card_half_lives(profile.anon_idx, seed, PHASE_CALIBRATION, student_h, N_CAL_CARDS)
    perm_rng = make_rng(seed, profile.anon_idx, PHASE_CALIBRATION, DRAW_CAL_PERM)
    perm = perm_rng.permutation(N_CAL_CARDS)

    group_of = [0] * N_CAL_CARDS
    for pos, card_idx in enumerate(perm):
        group_of[int(card_idx)] = pos // (N_CAL_CARDS // 3)

    gaps_by_bin = empty_gap_bins()
    histories: list[tuple[int, tuple[tuple[int, bool], ...]]] = []
    total_reviews = 0

    for c in range(N_CAL_CARDS):
        g = group_of[c]
        state = TwoTraceState(TRACE_INIT_X, TRACE_INIT_Y)
        prev_day = CAL_START_DAY
        h_c = float(card_hs[c])
        events: list[tuple[int, bool]] = []

        for step in range(3):
            lo, hi = CAL_BINS[(g + step) % 3]
            gap_rng = make_rng(seed, profile.anon_idx, PHASE_CALIBRATION, DRAW_CAL_GAP, c, step)
            gap_days = int(gap_rng.integers(lo, hi + 1))
            day = prev_day + gap_days
            state = trace_decay(state, gap_days, h_c)
            ans_rng = make_rng(seed, profile.anon_idx, PHASE_CALIBRATION, DRAW_ANSWER, c, day + DAY_OFFSET)
            u_r = float(ans_rng.random())
            u_p = float(ans_rng.random())
            state, _p, _ret, passed = trace_review(state, u_r, u_p)
            events.append((day, passed))
            gaps_by_bin[gap_bin(gap_days)] += 1
            prev_day = day
            total_reviews += 1

        histories.append((CAL_START_DAY, tuple(events)))

    best_j, fitted_scale, _losses = fit_personal_scale(histories, grid_min=grid_min)
    return CalibrationResult(
        anon_idx=profile.anon_idx,
        seed=seed,
        student_h=student_h,
        best_j=best_j,
        fitted_scale=fitted_scale,
        review_count=total_reviews,
        gaps_by_bin=gaps_by_bin,
        histories=tuple(histories),
    )


@dataclass(frozen=True)
class ArmJobResult:
    anon_idx: int
    seed: int
    arm: str
    student_h: float
    card_days_total: int
    card_days_ge_85: int
    card_days_ge_70: int
    reviews_completed: int
    overdue_card_days: int
    available_slots_total: int
    nominal_slots_total: int
    actual_gap_bins: dict[str, int]
    proposed_gap_bins: dict[str, int]
    eval_days: int = EVAL_DAYS

    @property
    def recall_ge_85(self) -> float:
        return self.card_days_ge_85 / self.card_days_total

    @property
    def recall_ge_70(self) -> float:
        return self.card_days_ge_70 / self.card_days_total

    @property
    def reviews_per_week(self) -> float:
        return self.reviews_completed / (self.eval_days / 7.0)

    @property
    def capacity_utilization(self) -> float:
        return self.reviews_completed / self.available_slots_total if self.available_slots_total > 0 else 0.0


def simulate_arm(
    profile: StudentProfile,
    seed: int,
    arm_name: str,
    card_half_lives: np.ndarray,
    avail_slots: dict[int, int],
    nominal_slots: dict[int, int],
    fitted_scale: float,
    student_h: float = 0.0,
    eval_days: int = EVAL_DAYS,
    n_cards: int = N_EVAL_CARDS,
    initial_traces: Sequence[TwoTraceState] | None = None,
    answer_cache: dict[tuple[int, int], tuple[float, float]] | None = None,
    answer_override: Callable[[int, int], tuple[float, float]] | None = None,
    event_hook: Callable[[int, int, int, int], None] | None = None,
) -> ArmJobResult:
    """Run one arm for one (student, seed) over days 1..eval_days."""
    if initial_traces is not None:
        if len(initial_traces) != n_cards:
            raise ValueError("initial_traces length must equal n_cards")
        x = np.array([t.x for t in initial_traces], dtype=np.float64)
        y = np.array([t.y for t in initial_traces], dtype=np.float64)
    else:
        x = np.full(n_cards, TRACE_INIT_X, dtype=np.float64)
        y = np.full(n_cards, TRACE_INIT_Y, dtype=np.float64)

    # Precompute daily decay multipliers per card
    h_arr = np.asarray(card_half_lives[:n_cards], dtype=np.float64)
    dx = np.where(np.isinf(h_arr), 1.0, np.power(2.0, -FAST_RATIO / h_arr))
    dy = np.where(np.isinf(h_arr), 1.0, np.power(2.0, -1.0 / h_arr))

    policies = [make_policy(arm_name, fitted_scale=fitted_scale) for _ in range(n_cards)]
    due_days = [pol.start(0) for pol in policies]
    last_event_days = [0] * n_cards

    card_days_total = 0
    card_days_ge_85 = 0
    card_days_ge_70 = 0
    reviews_completed = 0
    overdue_card_days = 0
    available_slots_total = 0
    nominal_slots_total = 0
    actual_bins = empty_gap_bins()
    proposed_bins = empty_gap_bins()

    cache = answer_cache if answer_cache is not None else {}

    for day in range(1, eval_days + 1):
        # 1. Start-of-day decay & scoring BEFORE any answers or feedback
        x *= dx
        y *= dy
        p = 1.0 - np.exp(-(x + y))

        card_days_total += n_cards
        card_days_ge_85 += int(np.count_nonzero(p >= 0.85))
        card_days_ge_70 += int(np.count_nonzero(p >= 0.70))

        for d_due in due_days:
            if d_due < day:
                overdue_card_days += 1

        # 2. Capacity (avail == -1 means unlimited capacity on an active day)
        avail = avail_slots[day]
        nom = nominal_slots[day]
        if avail > 0:
            available_slots_total += avail
        if nom > 0:
            nominal_slots_total += nom
        if avail == 0:
            continue

        # 3. Due queue: oldest due date first, then card index
        eligible = [(due_days[c], c) for c in range(n_cards) if due_days[c] <= day]
        if not eligible:
            continue
        eligible.sort()

        to_serve = eligible if avail < 0 else eligible[:avail]
        for due_before, c in to_serve:
            actual_gap = day - last_event_days[c]
            proposed_gap = due_before - last_event_days[c]
            actual_bins[gap_bin(actual_gap)] += 1
            proposed_bins[gap_bin(proposed_gap)] += 1

            if answer_override is not None:
                u_r, u_p = answer_override(c, day)
            else:
                key = (c, day)
                pair = cache.get(key)
                if pair is None:
                    ans_rng = make_rng(seed, profile.anon_idx, PHASE_EVAL, DRAW_ANSWER, c, day + DAY_OFFSET)
                    pair = (float(ans_rng.random()), float(ans_rng.random()))
                    cache[key] = pair
                u_r, u_p = pair

            p_c = float(p[c])
            retrieved = u_r < p_c
            passed = u_p < (P_PASS_RETRIEVED if retrieved else P_PASS_FAILED)
            x[c] += FEEDBACK_X
            y[c] += FEEDBACK_Y_RETRIEVED if retrieved else FEEDBACK_Y_FAILED

            due_after = policies[c].review(day, passed)
            last_event_days[c] = day
            due_days[c] = due_after
            reviews_completed += 1

            if event_hook is not None:
                event_hook(day, c, due_before, due_after)

    return ArmJobResult(
        anon_idx=profile.anon_idx,
        seed=seed,
        arm=arm_name,
        student_h=student_h,
        card_days_total=card_days_total,
        card_days_ge_85=card_days_ge_85,
        card_days_ge_70=card_days_ge_70,
        reviews_completed=reviews_completed,
        overdue_card_days=overdue_card_days,
        available_slots_total=available_slots_total,
        nominal_slots_total=nominal_slots_total,
        actual_gap_bins=actual_bins,
        proposed_gap_bins=proposed_bins,
        eval_days=eval_days,
    )


@dataclass(frozen=True)
class StudentSeedResult:
    calibration: CalibrationResult
    arm_results: tuple[ArmJobResult, ...]


def run_student_seed_job(
    profile: StudentProfile,
    seed: int,
    arms: Sequence[str] = ARM_NAMES,
    revision_share: float = 0.10,
    unlimited: bool = False,
    grid_min: int = -6,
) -> StudentSeedResult:
    """Run one (student, seed) job: calibration fit once, then all requested arms."""
    student_h = draw_student_half_life(profile, seed)
    cal = run_calibration(profile, seed, student_h, grid_min=grid_min)
    eval_card_hs = draw_card_half_lives(profile.anon_idx, seed, PHASE_EVAL, student_h, N_EVAL_CARDS)
    _hol_start, _is_missed, avail_slots, nominal_slots = build_calendar(
        profile, seed, EVAL_DAYS, revision_share=revision_share, unlimited=unlimited
    )

    answer_cache: dict[tuple[int, int], tuple[float, float]] = {}
    arm_results = tuple(
        simulate_arm(
            profile=profile,
            seed=seed,
            arm_name=arm,
            card_half_lives=eval_card_hs,
            avail_slots=avail_slots,
            nominal_slots=nominal_slots,
            fitted_scale=cal.fitted_scale,
            student_h=student_h,
            eval_days=EVAL_DAYS,
            n_cards=N_EVAL_CARDS,
            answer_cache=answer_cache,
        )
        for arm in arms
    )
    return StudentSeedResult(calibration=cal, arm_results=arm_results)


def _worker_init() -> None:
    os.environ["OMP_NUM_THREADS"] = "1"
    os.environ["OPENBLAS_NUM_THREADS"] = "1"
    os.environ["MKL_NUM_THREADS"] = "1"
    os.environ["NUMEXPR_NUM_THREADS"] = "1"


def _worker_job(args: tuple[StudentProfile, int, tuple[str, ...], float, bool, int]) -> StudentSeedResult:
    profile, seed, arms, revision_share, unlimited, grid_min = args
    return run_student_seed_job(
        profile, seed, arms, revision_share=revision_share, unlimited=unlimited, grid_min=grid_min
    )


@dataclass(frozen=True)
class ExperimentResult:
    rows: tuple[ArmJobResult, ...]
    calibrations: tuple[CalibrationResult, ...]
    elapsed_seconds: float
    workers: int
    completed_jobs: int


def run_experiment(
    profiles: Sequence[StudentProfile],
    seeds: Sequence[int] = FROZEN_SEEDS,
    arms: Sequence[str] = ARM_NAMES,
    workers: int = 8,
    revision_share: float = 0.10,
    unlimited: bool = False,
    grid_min: int = -6,
) -> ExperimentResult:
    """Run all len(profiles) * len(seeds) jobs across `workers` processes."""
    t0 = time.perf_counter()
    arms_tuple = tuple(arms)
    jobs = [
        (p, int(s), arms_tuple, float(revision_share), bool(unlimited), int(grid_min))
        for s in seeds
        for p in profiles
    ]

    if workers <= 1 or len(jobs) <= 1:
        _worker_init()
        results = [_worker_job(j) for j in jobs]
    else:
        with ProcessPoolExecutor(max_workers=workers, initializer=_worker_init) as ex:
            results = list(ex.map(_worker_job, jobs, chunksize=max(1, len(jobs) // (workers * 4))))

    calibrations = tuple(r.calibration for r in results)
    rows = tuple(arm_res for r in results for arm_res in r.arm_results)
    elapsed = time.perf_counter() - t0
    return ExperimentResult(
        rows=rows,
        calibrations=calibrations,
        elapsed_seconds=elapsed,
        workers=workers,
        completed_jobs=len(results),
    )
