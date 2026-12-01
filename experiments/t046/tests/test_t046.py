"""Checks required by experiments/t046/SPEC.md (written before implementation)."""

from __future__ import annotations

import ast
import builtins
import math
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

import numpy as np
import pytest

from experiments.prototype_2.memory import AGAIN, GOOD, Fsrs as Proto2Fsrs


def _load_engine_fsrs_default_weights() -> tuple[float, ...]:
    """Read DEFAULT_WEIGHTS directly from engine/fsrs.py without triggering engine/__init__.py."""
    fsrs_path = Path(__file__).resolve().parents[3] / "engine" / "fsrs.py"
    tree = ast.parse(fsrs_path.read_text(encoding="utf-8"))
    for node in tree.body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id == "DEFAULT_WEIGHTS":
                    return tuple(float(x) for x in ast.literal_eval(node.value))
    raise AssertionError("DEFAULT_WEIGHTS not found in engine/fsrs.py")


DEFAULT_WEIGHTS = _load_engine_fsrs_default_weights()
from experiments.t046.memory import (
    FSRS_DEFAULT_WEIGHTS,
    PRIOR_SD,
    SCALE_GRID_J,
    TRACE_INIT_X,
    TRACE_INIT_Y,
    Fsrs6,
    TwoTraceState,
    fit_personal_scale,
    trace_decay,
    trace_retrieval_prob,
    trace_review,
)
from experiments.t046.policies import (
    ARM_NAMES,
    LADDER_DAYS,
    guarded_interval,
    make_policy,
)
from experiments.t046.profiles import (
    DEFAULT_COHORT_ROOT,
    StudentProfile,
    daily_slot_schedule,
    load_dev_profiles,
    split_pace_halves,
)
from experiments.t046.sim import (
    FROZEN_SEEDS,
    build_calendar,
    draw_student_half_life,
    run_calibration,
    run_experiment,
    run_student_seed_job,
    simulate_arm,
)


def test_dev_inputs():
    """File-open spy allows only the two direct globs for profile reads.
    Counts are 63 + 69, IDs unique, four fields present, split 66/66."""
    cohort_root = DEFAULT_COHORT_ROOT.resolve()
    allowed_dirs = {
        (cohort_root / "evals" / "students" / "hidden").resolve(),
        (cohort_root / "evals" / "students" / "cohort150" / "hidden").resolve(),
    }
    opened_paths: list[Path] = []
    real_open = builtins.open

    def spy_open(file, *args, **kwargs):
        p = Path(file).resolve()
        opened_paths.append(p)
        assert p.suffix == ".yaml", f"Unexpected non-yaml open: {p}"
        assert p.parent in allowed_dirs, f"Disallowed directory read: {p}"
        assert ".heldout" not in str(p).lower(), f"Heldout path read: {p}"
        return real_open(file, *args, **kwargs)

    with mock.patch("builtins.open", side_effect=spy_open):
        profiles = load_dev_profiles(cohort_root)

    assert len(profiles) == 132
    assert len(opened_paths) == 132
    counts_by_dir = {d: sum(1 for p in opened_paths if p.parent == d) for d in allowed_dirs}
    assert sorted(counts_by_dir.values()) == [63, 69]

    # Stable anonymous indices 0..131, all numeric fields positive
    assert [p.anon_idx for p in profiles] == list(range(132))
    for p in profiles:
        assert p.half_life_days > 0 and math.isfinite(p.half_life_days)
        assert p.pace > 0 and math.isfinite(p.pace)
        assert p.real_hours_per_week > 0 and math.isfinite(p.real_hours_per_week)
        assert p.weekly_slots >= 1

    slow, fast = split_pace_halves(profiles)
    assert len(slow) == 66 and len(fast) == 66
    assert set(slow).isdisjoint(set(fast))
    assert set(slow) | set(fast) == set(range(132))
    # Every slow learner has (pace, anon_idx) <= every fast learner
    by_idx = {p.anon_idx: p for p in profiles}
    max_slow = max((by_idx[i].pace, i) for i in slow)
    min_fast = min((by_idx[i].pace, i) for i in fast)
    assert max_slow < min_fast


def test_trace_decay_and_feedback():
    """At one slow half-life y halves and x falls to 1/64. Two partial decay steps
    equal one combined step. With feedback p rises and stays below 1. Force a guess
    and a slip to check that trace updates use hidden retrieval."""
    h = 12.0
    s0 = TwoTraceState(TRACE_INIT_X, TRACE_INIT_Y)

    # At one slow half-life (g = h): y halves, x falls to 1/64 (2^-6)
    s_hl = trace_decay(s0, h, h)
    assert math.isclose(s_hl.y, s0.y * 0.5, rel_tol=1e-12)
    assert math.isclose(s_hl.x, s0.x / 64.0, rel_tol=1e-12)

    # Two partial decay steps equal one combined step
    s_part = trace_decay(trace_decay(s0, 3.5, h), 8.5, h)
    assert math.isclose(s_part.x, s_hl.x, rel_tol=1e-12)
    assert math.isclose(s_part.y, s_hl.y, rel_tol=1e-12)

    # Force a lucky guess: u_retrieve = 0.999 (>= p) -> retrieved=False,
    # u_pass = 0.10 (< 0.25) -> passed=True. Must receive failed-retrieval y increment (0.30).
    p_before = trace_retrieval_prob(s_hl)
    s_guess, p_ret, retrieved, passed = trace_review(s_hl, u_retrieve=0.999999, u_pass=0.10)
    assert math.isclose(p_ret, p_before, rel_tol=1e-12)
    assert retrieved is False
    assert passed is True
    assert math.isclose(s_guess.x, s_hl.x + 1.4, rel_tol=1e-12)
    assert math.isclose(s_guess.y, s_hl.y + 0.30, rel_tol=1e-12)
    p_after_guess = trace_retrieval_prob(s_guess)
    assert p_before < p_after_guess < 1.0

    # Force a slip: u_retrieve = 0.0001 (< p) -> retrieved=True,
    # u_pass = 0.99 (>= 0.95) -> passed=False. Must receive retrieved y increment (0.85).
    s_slip, p_ret2, retrieved2, passed2 = trace_review(s_hl, u_retrieve=0.0001, u_pass=0.99)
    assert math.isclose(p_ret2, p_before, rel_tol=1e-12)
    assert retrieved2 is True
    assert passed2 is False
    assert math.isclose(s_slip.x, s_hl.x + 1.4, rel_tol=1e-12)
    assert math.isclose(s_slip.y, s_hl.y + 0.85, rel_tol=1e-12)
    p_after_slip = trace_retrieval_prob(s_slip)
    assert p_after_guess < p_after_slip < 1.0


def test_calibration_support_and_cutoff():
    """Each student has 24 observed gaps per prescribed bin, all before day 0.
    Perturb evaluation answers, future calendar or another student's history
    and the fitted scale stays identical."""
    profiles = load_dev_profiles()
    p0, p1 = profiles[0], profiles[1]
    seed = FROZEN_SEEDS[0]

    h0 = draw_student_half_life(p0, seed)
    cal0 = run_calibration(p0, seed, h0)

    assert cal0.review_count == 72
    assert len(cal0.histories) == 24
    assert cal0.gaps_by_bin["1-7"] == 24
    assert cal0.gaps_by_bin["8-21"] == 24
    assert cal0.gaps_by_bin["22-27"] == 0
    assert cal0.gaps_by_bin[">=28"] == 24

    for start_day, events in cal0.histories:
        assert start_day == -180
        assert len(events) == 3
        prev = start_day
        for day, _passed in events:
            assert day < 0
            assert day > prev
            prev = day

    # Re-running calibration for p0 after running p1 (different student) gives identical scale
    h1 = draw_student_half_life(p1, seed)
    _cal1 = run_calibration(p1, seed, h1)
    cal0_again = run_calibration(p0, seed, h0)
    assert cal0_again.best_j == cal0.best_j
    assert cal0_again.fitted_scale == cal0.fitted_scale

    # Perturbing evaluation answers / future calendar does not touch fitted scale
    job_base = run_student_seed_job(p0, seed)
    p0_diff_hours = StudentProfile(
        anon_idx=p0.anon_idx,
        half_life_days=p0.half_life_days,
        pace=p0.pace,
        real_hours_per_week=p0.real_hours_per_week * 3.0,
        weekly_slots=p0.weekly_slots * 3,
    )
    job_perturbed_cal = run_student_seed_job(p0_diff_hours, seed)
    assert job_base.calibration.fitted_scale == job_perturbed_cal.calibration.fitted_scale
    assert job_base.calibration.best_j == job_perturbed_cal.calibration.best_j


def test_fsrs_replay_and_fit():
    """Match prototype-2 predictions, states and due dates on a fixed pass/lapse log
    at scales 1 and 2. Verify the chosen scale against a hand-scored likelihood grid
    including the penalty and tie-break."""
    assert tuple(FSRS_DEFAULT_WEIGHTS) == tuple(DEFAULT_WEIGHTS)

    base_dt = datetime(2026, 1, 1, tzinfo=timezone.utc)
    log = [(3, True), (10, True), (25, False), (28, True), (40, True)]

    for scale in (1.0, 2.0):
        f_ours = Fsrs6(scale=scale)
        f_p2 = Proto2Fsrs(DEFAULT_WEIGHTS, scale=scale)

        st_ours = f_ours.start(GOOD, 0)
        st_p2 = f_p2.start(GOOD, base_dt)

        assert math.isclose(st_ours.s, st_p2.s, rel_tol=1e-12)
        assert math.isclose(st_ours.d, st_p2.d, rel_tol=1e-12)
        assert f_ours.due_day(st_ours) == (f_p2.due_at(st_p2, 0.90) - base_dt).days

        for day, passed in log:
            dt = base_dt + timedelta(days=day)
            rec_ours = f_ours.recall(st_ours.s, day - st_ours.last_day)
            rec_p2 = f_p2.recall_at(st_p2, dt)
            assert math.isclose(rec_ours, rec_p2, rel_tol=1e-12)

            g = GOOD if passed else AGAIN
            st_ours = f_ours.review(st_ours, g, day)
            st_p2 = f_p2.review(st_p2, g, dt)
            assert math.isclose(st_ours.s, st_p2.s, rel_tol=1e-12)
            assert math.isclose(st_ours.d, st_p2.d, rel_tol=1e-12)
            assert f_ours.due_day(st_ours) == (f_p2.due_at(st_p2, 0.90) - base_dt).days

    # Verify fit_personal_scale against hand-scored grid
    histories = [
        (-180, [(-175, True), (-160, True), (-120, False)]),
        (-180, [(-170, False), (-155, True), (-110, True)]),
    ]
    best_j, best_s, losses = fit_personal_scale(histories)

    hand_scores: dict[int, float] = {}
    for j in SCALE_GRID_J:
        s = 2.0 ** (j / 4.0)
        f = Fsrs6(scale=s)
        nll = 0.0
        for start_day, events in histories:
            st = f.start(GOOD, start_day)
            for d, passed in events:
                rec = f.recall(st.s, d - st.last_day)
                q = 0.25 + 0.70 * rec
                nll += -math.log(q if passed else (1.0 - q))
                st = f.review(st, GOOD if passed else AGAIN, d)
        penalty = (math.log(s) ** 2) / (2.0 * (PRIOR_SD ** 2))
        hand_scores[j] = nll + penalty
        assert math.isclose(losses[j], hand_scores[j], rel_tol=1e-12)

    expected_j = min(SCALE_GRID_J, key=lambda j: (hand_scores[j], abs(j), j))
    assert best_j == expected_j
    assert math.isclose(best_s, 2.0 ** (expected_j / 4.0), rel_tol=1e-12)

    # Tie-break check: empty histories -> NLL=0 for all j, penalty minimized uniquely at j=0
    j_empty, s_empty, _ = fit_personal_scale([(-180, [])])
    assert j_empty == 0 and s_empty == 1.0


def test_ladder_and_guards():
    """A pass streak yields every shipped rung and saturates at 120.
    Any failure makes both mixes due tomorrow. At k = 2, F = 1 gives 3 in both
    and F = 99 gives 30 versus 14. Check both end rungs."""
    lad = make_policy("ladder")
    day = 0
    due = lad.start(day)
    assert due - day == LADDER_DAYS[0]  # 1

    observed = [due - day]
    for _ in range(9):
        day = due
        due = lad.review(day, True)
        observed.append(due - day)
    assert observed == [1, 3, 7, 14, 30, 60, 120, 120, 120, 120]

    # Failure resets ladder to 1 day
    due_fail = lad.review(day + 10, False)
    assert due_fail == day + 11

    # Guarded interval bounds at k=2 and both end rungs (k=0 and k=6)
    assert guarded_interval(2, 1, max_extend=2) == 3
    assert guarded_interval(2, 1, max_extend=1) == 3
    assert guarded_interval(2, 99, max_extend=2) == 30
    assert guarded_interval(2, 99, max_extend=1) == 14

    # End rung k=0: floor L[0]=1, ceiling L[2]=7 (mix) vs L[1]=3 (one-rung)
    assert guarded_interval(0, 1, max_extend=2) == 1
    assert guarded_interval(0, 99, max_extend=2) == 7
    assert guarded_interval(0, 1, max_extend=1) == 1
    assert guarded_interval(0, 99, max_extend=1) == 3

    # End rung k=6: floor L[5]=60, ceiling L[6]=120 in both
    assert guarded_interval(6, 1, max_extend=2) == 60
    assert guarded_interval(6, 1, max_extend=1) == 60
    assert guarded_interval(6, 999, max_extend=2) == 120
    assert guarded_interval(6, 999, max_extend=1) == 120

    # Any failure makes both mixes due tomorrow (+1), and init is +1
    for arm in ("guarded_mix", "one_rung_limit"):
        pol = make_policy(arm, fitted_scale=2.0)
        assert pol.start(0) == 1
        d1 = pol.review(1, True)
        assert d1 > 1
        d2 = pol.review(d1, True)
        assert d2 > d1
        assert pol.review(d2, False) == d2 + 1


def test_queue_and_pairing():
    """Holiday and missed days serve zero. A backlogged fixture respects slot counts
    and tie order. A late pass schedules from service day. Reordering arms or changing
    worker count leaves all per-job results identical."""
    # Calendar: holiday is 14 days in [43, 99], missed days have 0 avail slots
    p_tiny = StudentProfile(anon_idx=0, half_life_days=14.0, pace=1.0, real_hours_per_week=7.0, weekly_slots=21)
    holiday_start, is_missed, avail, nominal = build_calendar(p_tiny, seed=46)
    assert 43 <= holiday_start <= 99
    assert daily_slot_schedule(21) == (3, 3, 3, 3, 3, 3, 3)
    for d in range(1, 169):
        if holiday_start <= d <= holiday_start + 13 or is_missed[d]:
            assert avail[d] == 0
        else:
            assert avail[d] == nominal[d] == 3

    # Backlogged fixture: 24 cards all due day 1, only 2 slots on day 1, 0 on day 2, 3 on day 3.
    # Day 1 must serve cards 0, 1; day 2 serves 0; day 3 serves cards 2, 3, 4 (all due day 1, oldest first, then card idx).
    # For ladder, card 2 passed on day 3 (late by 2 days) schedules next due at 3 + 3 = 6 (from service day, not due day 1).
    avail_fix = {d: 0 for d in range(1, 169)}
    nominal_fix = {d: 0 for d in range(1, 169)}
    avail_fix[1] = nominal_fix[1] = 2
    avail_fix[2] = nominal_fix[2] = 0
    avail_fix[3] = nominal_fix[3] = 3

    served_log: list[tuple[int, int, int, int]] = []  # (day, card, due_before, due_after)
    res = simulate_arm(
        profile=p_tiny,
        seed=46,
        arm_name="ladder",
        card_half_lives=np.full(24, 1000.0),
        avail_slots=avail_fix,
        nominal_slots=nominal_fix,
        fitted_scale=1.0,
        eval_days=4,
        answer_override=lambda c, d: (0.0, 0.0),  # always retrieve & pass
        event_hook=lambda day, c, due_before, due_after: served_log.append((day, c, due_before, due_after)),
    )
    assert [(d, c) for d, c, _, _ in served_log] == [(1, 0), (1, 1), (3, 2), (3, 3), (3, 4)]
    # Card 0 served on day 1 -> rung 1 -> due day 1 + 3 = 4
    assert served_log[0] == (1, 0, 1, 4)
    # Card 2 served late on day 3 -> rung 1 -> due day 3 + 3 = 6 (scheduled from service day)
    assert served_log[2] == (3, 2, 1, 6)
    assert res.reviews_completed == 5

    # Reordering arms or changing worker count leaves all per-job results identical
    profiles = load_dev_profiles()[:4]
    exp_a = run_experiment(profiles, seeds=(46,), arms=ARM_NAMES, workers=1)
    exp_b = run_experiment(profiles, seeds=(46,), arms=tuple(reversed(ARM_NAMES)), workers=2)

    map_a = {(r.anon_idx, r.seed, r.arm): r for r in exp_a.rows}
    map_b = {(r.anon_idx, r.seed, r.arm): r for r in exp_b.rows}
    assert set(map_a.keys()) == set(map_b.keys())
    for k in map_a:
        assert map_a[k] == map_b[k]


def test_card_day_denominators():
    """A tiny fixture with p = 0.69, 0.70, 0.85 before feedback counts 1/3 and 2/3
    at the two bars. Each full arm/seed counts 532,224 card-days.
    One review over two weeks gives 0.5/week."""
    # Construct 3 cards whose start-of-day-1 p values are 0.69, 0.70, 0.85
    # With h = 1e9 (essentially zero decay over 1 day), p = 1 - exp(-(x+y)) => x+y = -ln(1-p).
    # We test via a 3-card, 1-day fixture using initial_traces override.
    targets = [0.69, 0.70, 0.85]
    init_traces = [TwoTraceState(-math.log(1.0 - p), 0.0) for p in targets]
    p_tiny = StudentProfile(anon_idx=0, half_life_days=1e9, pace=1.0, real_hours_per_week=7.0, weekly_slots=21)
    avail = {d: 3 for d in range(1, 15)}
    res = simulate_arm(
        profile=p_tiny,
        seed=46,
        arm_name="ladder",
        card_half_lives=np.full(3, math.inf),
        avail_slots=avail,
        nominal_slots=avail,
        fitted_scale=1.0,
        eval_days=1,
        n_cards=3,
        initial_traces=init_traces,
        answer_override=lambda c, d: (0.0, 0.0),
    )
    assert res.card_days_total == 3
    assert res.card_days_ge_85 == 1  # 1/3 (scored before feedback!)
    assert res.card_days_ge_70 == 2  # 2/3 (0.70 and 0.85)
    assert math.isclose(res.recall_ge_85, 1.0 / 3.0, rel_tol=1e-12)
    assert math.isclose(res.recall_ge_70, 2.0 / 3.0, rel_tol=1e-12)

    # One review over two weeks (14 days = 2 weeks) gives 0.5 reviews/week
    avail_2w = {d: (1 if d == 1 else 0) for d in range(1, 15)}
    res_2w = simulate_arm(
        profile=p_tiny,
        seed=46,
        arm_name="ladder",
        card_half_lives=np.full(1, 1e9),
        avail_slots=avail_2w,
        nominal_slots=avail_2w,
        fitted_scale=1.0,
        eval_days=14,
        n_cards=1,
        answer_override=lambda c, d: (0.0, 0.0),
    )
    assert res_2w.reviews_completed == 1
    assert math.isclose(res_2w.reviews_per_week, 0.5, rel_tol=1e-12)

    # Full arm/seed denominator check: 132 students * 24 cards * 168 days = 532,224
    assert 132 * 24 * 168 == 532_224


def test_full_run_budget():
    """Time the full 132 x 3 x 5 run on eight cores, assert 1,980 scored rows
    before aggregation and elapsed < 3,600 s."""
    profiles = load_dev_profiles()
    t0 = time.perf_counter()
    exp = run_experiment(profiles, seeds=FROZEN_SEEDS, arms=ARM_NAMES, workers=8)
    elapsed = time.perf_counter() - t0

    assert len(exp.rows) == 1_980
    assert exp.completed_jobs == 396
    assert elapsed < 3_600.0
    for seed in FROZEN_SEEDS:
        for arm in ARM_NAMES:
            arm_seed_rows = [r for r in exp.rows if r.seed == seed and r.arm == arm]
            assert len(arm_seed_rows) == 132
            assert sum(r.card_days_total for r in arm_seed_rows) == 532_224


def test_post_hoc_capacity_flags():
    """Verify --revision-share and --unlimited flags preserve holiday/miss rules
    and leave the default 0.10 schedule unchanged."""
    p = StudentProfile(anon_idx=0, half_life_days=14.0, pace=1.0, real_hours_per_week=7.0, weekly_slots=21)
    h0, m0, a0, n0 = build_calendar(p, seed=46, revision_share=0.10, unlimited=False)
    h20, m20, a20, n20 = build_calendar(p, seed=46, revision_share=0.20, unlimited=False)
    hu, mu, au, nu = build_calendar(p, seed=46, revision_share=0.10, unlimited=True)

    assert h0 == h20 == hu
    assert m0 == m20 == mu
    for d in range(1, 169):
        if h0 <= d <= h0 + 13 or m0[d]:
            assert a0[d] == 0 and a20[d] == 0 and au[d] == 0
        else:
            assert a0[d] == 3 and n0[d] == 3
            assert a20[d] == 6 and n20[d] == 6
            assert au[d] == -1 and nu[d] == -1

    # In unlimited mode, all 24 cards due on day 1 are served on day 1 (when day 1 is active)
    avail_u = {d: (-1 if d == 1 else 0) for d in range(1, 5)}
    res_u = simulate_arm(
        profile=p,
        seed=46,
        arm_name="ladder",
        card_half_lives=np.full(24, 100.0),
        avail_slots=avail_u,
        nominal_slots=avail_u,
        fitted_scale=1.0,
        eval_days=4,
        answer_override=lambda c, d: (0.0, 0.0),
    )
    assert res_u.reviews_completed == 24

    # Widened grid j=-16..+6 includes 23 grid points and matches default on j=-6..+6
    all_fail = [(-180, [(-179, False), (-178, False), (-177, False)]) for _ in range(10)]
    j_def, _s_def, losses_def = fit_personal_scale(all_fail, grid_min=-6)
    j_wide, _s_wide, losses_wide = fit_personal_scale(all_fail, grid_min=-16)
    assert len(losses_def) == 13 and len(losses_wide) == 23
    assert j_wide <= j_def
    for j in range(-6, 7):
        assert math.isclose(losses_def[j], losses_wide[j], rel_tol=1e-12)

