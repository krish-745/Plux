"""Sprint 1: maths and state core (docs/reading/adaptation_implementation.md, sprint table)."""

import math
import random

import pytest

from experiments.prototype_1_3 import kt_engine as kt
from experiments.prototype_1_3.normalizer import normalize_signal
from experiments.prototype_1_3.schemas import Calibration, EvidenceEvent, StudentProfile
from experiments.prototype_1_3.stats import beta_pdf, beta_ppf, betainc, logit, sigmoid

CAL = Calibration()


def ev(score, signal="diagnostic_quiz", attempts=1, spent=10, expected=10, weight=0, t=0, item=None, eid=1):
    return EvidenceEvent(
        event_id=eid,
        student_id="s",
        node_id="micro_recursion",
        item_id=item,
        signal_type=signal,
        raw_score=score,
        attempts=attempts,
        time_spent_mins=spent,
        expected_time_mins=expected,
        assessment_weight=weight,
        timestamp_days=t,
    )


def apply(state, e):
    y, w, done = normalize_signal(e)
    return (
        kt.mark_completed(state, e.timestamp_days)
        if done
        else kt.update_skill(state, y, w, e.item_id, e.timestamp_days, CAL)
    )


# ---- stats ----


@pytest.mark.parametrize("a,b", [(2, 3), (0.5, 0.5), (8, 1.8), (30, 4), (1.7, 0.3)])
def test_betainc_matches_numeric_integral(a, b):
    for x in (0.1, 0.37, 0.5, 0.8, 0.95):
        n = 20000
        h = x / n
        # midpoint rule on the pdf
        approx = sum(beta_pdf((k + 0.5) * h, a, b) for k in range(n)) * h
        assert betainc(x, a, b) == pytest.approx(approx, abs=2e-3)


def test_betainc_closed_forms():
    assert betainc(0.3, 1, 1) == pytest.approx(0.3, abs=1e-10)  # uniform
    assert betainc(0.3, 2, 1) == pytest.approx(0.09, abs=1e-10)  # x^2
    assert betainc(0.5, 4, 4) == pytest.approx(0.5, abs=1e-10)  # symmetric


def test_beta_ppf_inverts_betainc():
    for a, b in [(2, 3), (8, 1.8), (1.7, 0.3), (12, 5)]:
        for q in (0.1, 0.25, 0.5, 0.9):
            assert betainc(beta_ppf(q, a, b), a, b) == pytest.approx(q, abs=1e-6)


def test_logit_sigmoid_round_trip():
    for p in (0.01, 0.3, 0.5, 0.99):
        assert sigmoid(logit(p)) == pytest.approx(p)


# ---- normaliser ----


def test_completion_only_never_scores():
    assert normalize_signal(ev(0, signal="module_completion")) == (None, 0.0, True)


def test_multi_attempt_slow_solve_is_penalised():
    clean, w1, _ = normalize_signal(ev(90))
    slow, w2, _ = normalize_signal(ev(90, attempts=4, spent=30, expected=10))
    assert slow < clean and w1 == w2
    assert slow == pytest.approx(0.9 * math.exp(-0.45) * math.exp(-0.15))


def test_rapid_wrong_guess_is_downweighted():
    _, w_normal, _ = normalize_signal(ev(20, spent=5))
    _, w_guess, _ = normalize_signal(ev(20, spent=1))
    assert w_guess == pytest.approx(0.3 * w_normal)
    _, w_fast_right, _ = normalize_signal(ev(90, spent=1))
    assert w_fast_right == pytest.approx(w_normal)


def test_assessment_weight_scales_w():
    _, w0, _ = normalize_signal(ev(80))
    _, w50, _ = normalize_signal(ev(80, weight=50))
    assert w50 == pytest.approx(1.5 * w0)


# ---- engine ----


def test_inflated_self_declaration_drops_below_60_after_two_failed_quizzes():
    prof = StudentProfile(
        student_id="s", programme="cse", year=2, cgpa=7, goal_id="g", self_declared_skills={"micro_recursion": 0.85}
    )
    s = kt.init_skill("micro_recursion", CAL, prof)
    assert s.predicted_mean == pytest.approx(0.85)
    s = apply(s, ev(20, t=1))
    s = apply(s, ev(25, t=2))
    assert s.predicted_mean < 0.60
    assert s.p_mastery < 0.60
    assert s.consecutive_misses == 2


def test_course_grade_prior_beats_self_declaration():
    prof = StudentProfile(student_id="s", programme="cse", year=2, cgpa=7, goal_id="g", self_declared_skills={"k": 0.9})
    s = kt.init_skill("k", CAL, prof, course_grade=0.4)
    assert s.alpha + s.beta == pytest.approx(3.0)
    assert s.p_mastery == pytest.approx(0.4)


def test_gates_need_three_strong_assessments():
    s = kt.init_skill("k", CAL)
    for i in range(2):
        s = apply(s, ev(95, t=i))
        assert not s.routine_unlocked, "N < 3 must never unlock"
    s = apply(s, ev(95, t=2))
    assert s.p_mastery >= 0.85 and s.assessments_taken == 3
    assert s.routine_unlocked


def test_proficiency_needs_lcb_too():
    # three moderate passes: P(L) may unlock routine progress but the lower bound stays under 0.70
    s = kt.init_skill("k", CAL)
    for i in range(3):
        s = apply(s, ev(78, t=i))
    assert s.lcb_25 < 0.70
    assert not s.proficiency_demonstrated
    for i in range(3, 8):
        s = apply(s, ev(95, t=i))
    assert s.proficiency_demonstrated and s.lcb_25 >= 0.70


def test_completion_does_not_grant_mastery():
    s = kt.init_skill("k", CAL)
    s2 = apply(s, ev(0, signal="module_completion", t=1))
    assert s2.module_completed and not s2.proficiency_demonstrated
    assert (s2.alpha, s2.beta, s2.p_mastery, s2.assessments_taken) == (s.alpha, s.beta, s.p_mastery, 0)


def test_miss_streak_resets_only_on_a_clear_pass():
    s = kt.init_skill("k", CAL)
    s = apply(s, ev(30))
    s = apply(s, ev(60))  # between 0.5 and 0.7: streak holds
    assert s.consecutive_misses == 1
    s = apply(s, ev(80))
    assert s.consecutive_misses == 0


def test_forgetting_lowers_mastery_over_a_long_gap():
    s = kt.init_skill("k", CAL)
    for i in range(3):
        s = apply(s, ev(95, t=i))
    soon = apply(s, ev(70, t=3))
    late = apply(s, ev(70, t=300))
    assert late.p_mastery < soon.p_mastery


def test_easy_item_counts_for_less():
    cal = kt.calibrate([("easy", 0.95)] * 30 + [("hard", 0.4)] * 30)
    assert cal.item_difficulty["easy"] > 0 > cal.item_difficulty["hard"]
    s = kt.init_skill("k", cal)
    y, w, _ = normalize_signal(ev(80))
    easy = kt.update_skill(s, y, w, "easy", 0, cal)
    hard = kt.update_skill(s, y, w, "hard", 0, cal)
    assert easy.predicted_mean < hard.predicted_mean


def test_same_events_same_state():
    rng = random.Random(0)
    events = [ev(rng.randint(0, 100), attempts=rng.randint(1, 4), spent=rng.randint(1, 40), t=i) for i in range(40)]
    runs = []
    for _ in range(3):
        s = kt.init_skill("k", CAL)
        for e in events:
            s = apply(s, e)
        runs.append(s.model_dump_json())
    assert runs[0] == runs[1] == runs[2]


def test_state_stays_in_bounds_under_random_events():
    rng = random.Random(1)
    s = kt.init_skill("k", CAL)
    for i in range(500):
        s = apply(s, ev(rng.uniform(0, 100), attempts=rng.randint(1, 6), spent=rng.uniform(0, 60), t=i * 0.5))
        assert 0 <= s.p_mastery <= 1 and 0 <= s.lcb_25 <= s.predicted_mean <= 1
        lo, hi = s.conformal_ci_90
        assert 0 <= lo <= s.predicted_mean <= hi <= 1
