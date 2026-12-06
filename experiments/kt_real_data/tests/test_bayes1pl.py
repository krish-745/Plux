"""B1PL: each answer signal moves the credit the documented way (bayes1pl.py docstring table)."""

from datetime import UTC, datetime, timedelta

from experiments.kt_real_data.bayes1pl import PARAMS, Answer, Bayes1PL, credit

T = datetime(2026, 1, 1, tzinfo=UTC)


def ans(**k):
    base = {"at": T, "item_id": "q", "b": 0.0, "c": 0.25, "first_correct": True, "final_correct": True}
    return Answer(**{**base, **k})


def y(a, first=True, streak=0, **p):
    return credit(a, first, streak, {**PARAMS, **p})


def test_clean_right_is_full_credit():
    assert y(ans()) == (1.0, 1.0)


def test_hint_count_matters_and_step_counts_double():
    one, two = y(ans(n_hints=1))[0], y(ans(n_hints=2))[0]
    assert one == 0.7 and abs(two - 0.49) < 1e-9
    assert abs(y(ans(n_hints=1, step_hints=1))[0] - 0.49) < 1e-9


def test_attempts_halve_credit_per_extra_try():
    assert y(ans(first_correct=False, attempts=2))[0] == 0.5
    assert y(ans(first_correct=False, attempts=3))[0] == 0.25


def test_reveal_is_wrong_with_half_weight():
    assert y(ans(revealed=True)) == (0.0, 0.5)


def test_resource_before_answer_counts_as_help_not_credit():
    assert y(ans(resources_since_last=2))[0] == 0.8
    m = Bayes1PL(0.0)
    m.update(ans(final_correct=False, first_correct=False, resources_since_last=3))
    assert m.p_mastered() < Bayes1PL(0.0).p_mastered()  # reading never raises mastery on its own


def test_time_ignored_until_the_question_has_a_learned_time():
    assert y(ans(seconds=500.0, expected_seconds=None))[0] == 1.0
    assert y(ans(seconds=500.0, expected_seconds=60.0))[0] == 0.85
    assert y(ans(seconds=3.0, expected_seconds=60.0)) == (1.0, 0.5)


def test_switches_turn_signals_off():
    assert y(ans(n_hints=2), use_hints=False)[0] == 1.0
    assert y(ans(first_correct=False, attempts=3), use_attempts=False)[0] == 1.0
    assert y(ans(resources_since_last=1), use_resources=False)[0] == 1.0


def test_proof_needs_evidence_then_an_unaided_confirm():
    m = Bayes1PL(0.0, {"tau": 0.8})
    for i in range(10):
        m.update(ans(item_id=f"q{i}", at=T + timedelta(minutes=i)))
    assert m.wants_confirm()
    assert not m.on_confirm(ans(item_id="qc", n_hints=1, at=T + timedelta(minutes=9)))
    assert m.on_confirm(ans(item_id="qd", at=T + timedelta(minutes=10)))


def test_aided_rights_prove_more_slowly_than_clean_rights():
    clean, hinted = Bayes1PL(0.0), Bayes1PL(0.0)
    for i in range(5):
        clean.update(ans(item_id=f"q{i}"))
        hinted.update(ans(item_id=f"q{i}", n_hints=2))
    assert clean.p_mastered() > hinted.p_mastered()


def test_forgetting_pulls_back_to_the_prior():
    m = Bayes1PL(0.0)
    for i in range(6):
        m.update(ans(item_id=f"q{i}"))
    before = m.p_mastered()
    m.update(ans(item_id="late", at=T + timedelta(days=120), final_correct=False, first_correct=False))
    assert m.p_mastered() < before


def test_advanced_needs_hard_rights_confidence_and_a_timed_one():
    m = Bayes1PL(0.0, {"tau": 0.8}, b_hard=1.0)
    for i in range(10):
        m.update(ans(item_id=f"e{i}", b=-0.5))
    assert not m.advanced_ready()  # easy rights alone never make Advanced
    for i in range(3):
        m.update(ans(item_id=f"h{i}", b=1.5))
    assert not m.advanced_ready(need_timed=False)  # Advanced asks tau_adv 0.90 at the hard band, above Proven's 0.80
    for i in range(3, 10):
        m.update(ans(item_id=f"h{i}", b=1.5))
    assert not m.advanced_ready()  # hard rights, but none timed
    assert m.advanced_ready(need_timed=False)
    m.update(ans(item_id="ht", b=1.5, timed=True))
    assert m.advanced_ready()


def test_long_answers_get_a_softer_retry_discount_and_no_time_signal():
    p = Bayes1PL(0.0).p
    short = ans(first_correct=False, attempts=3)
    long_ = ans(first_correct=False, attempts=3, long_answer=True)
    assert credit(short, True, 0, p)[0] == 0.5 ** 2
    assert credit(long_, True, 0, p)[0] == p["retry_factor_long"] ** 2
    slow = ans(seconds=100.0, expected_seconds=10.0, long_answer=True)
    assert credit(slow, True, 0, p)[0] == 1.0
