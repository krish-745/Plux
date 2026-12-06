"""Stuck (wheel-spinning) detector: the pure rule, the loop around it, and persistence."""

from datetime import UTC, datetime, timedelta

import pytest

from experiments.core_loop_final.config import LoopConfig
from experiments.core_loop_final.core import AnswerEvent, Item
from experiments.core_loop_final.engine import CoreLoop
from experiments.core_loop_final.store import MemoryStore
from experiments.core_loop_final.stuck import is_stuck
from experiments.core_loop_final.tests.test_pg import store  # noqa: F401  (Postgres fixture; skips without a DB)

CFG = LoopConfig()
T0 = datetime(2026, 12, 1, 9, tzinfo=UTC)


def bank(skill, n_practice=16, n_holdout=6):
    out = [Item(f"{skill}p{i}", skill, f"{skill}f{i % 4}", "numeric", None, 1 + i % 10) for i in range(n_practice)]
    out += [Item(f"{skill}h{i}", skill, f"{skill}hf{i}", "numeric", None, 5, "holdout") for i in range(n_holdout)]
    return out


@pytest.fixture
def loop():
    lp = CoreLoop(MemoryStore())
    lp.register_items(bank("s") + bank("t"))
    return lp


@pytest.fixture
def redirect_loop():
    lp = CoreLoop(MemoryStore(), LoopConfig(stuck_redirect=True))
    lp.register_items(bank("s") + bank("t"))
    return lp


def wrong_until_stuck(loop, learner, skill, at, limit=12):
    """Answer the question the engine picks, wrong on the first try, until the skill is flagged stuck."""
    for n in range(limit):
        d = loop.next_question(learner, skill, at)
        loop.record_answer(AnswerEvent(f"{learner}{skill}w{n}", learner, skill, d.item_id, at, d.mode,
                                       False, False, active_ms=20000))
        at += timedelta(minutes=2)
        if loop.state(learner, skill, at)["stuck"]:
            return at, n + 1
    raise AssertionError("never flagged stuck")


def prove(loop, learner, skill, at):
    n = 0
    while loop.state(learner, skill, at)["status"] != "proven":
        d = loop.next_question(learner, skill, at)
        loop.record_answer(AnswerEvent(f"{learner}{skill}p{n}", learner, skill, d.item_id, at, d.mode,
                                       True, True, active_ms=20000))
        n += 1
        at += timedelta(minutes=2)
        assert n < 40, "never proven"
    return at


# ------------------------------------------------------------------------------------------------ the rule
def test_five_wrong_with_flat_score_is_stuck():
    assert is_stuck([(False, 0.30)] * 4, attempts=5, cfg=CFG)


def test_four_attempts_is_not_enough():
    assert not is_stuck([(False, 0.30)] * 4, attempts=4, cfg=CFG)


def test_two_of_four_right_is_not_stuck():
    recent = [(True, 0.30), (False, 0.30), (True, 0.30), (False, 0.30)]
    assert not is_stuck(recent, attempts=5, cfg=CFG)


def test_rising_score_is_not_stuck():
    recent = [(False, 0.20), (False, 0.30), (False, 0.40), (False, 0.50)]
    assert not is_stuck(recent, attempts=5, cfg=CFG)


def test_gain_is_measured_from_the_score_before_the_window():
    # window is the last 4; the score before it was 0.50, so a flat 0.52 end is a gain of 0.02 (stuck)
    recent = [(False, 0.50), (False, 0.51), (False, 0.52), (False, 0.52), (False, 0.52)]
    assert is_stuck(recent, attempts=5, cfg=CFG)


# ------------------------------------------------------------------------------------------------ the loop
def test_wrong_answers_flag_the_skill(loop):
    at, n = wrong_until_stuck(loop, "A", "s", T0)
    assert n == 5  # the attempt floor, nothing earlier
    assert loop.state("A", "s", at)["stuck"] is True
    assert loop.stuck_skills("A", at) == ["s"]
    st = loop.store.load_skill("A", "s")
    assert st.stuck and st.episode_attempts == 5 and len(st.recent) == 5


def test_stuck_skill_sends_learner_to_unproven_prerequisite(redirect_loop):
    at, _ = wrong_until_stuck(redirect_loop, "A", "t", T0)
    # prereq_bar 0.0 lets t be chosen while its prerequisite s is unproven (the bar would otherwise block t)
    assert redirect_loop.next_skill("A", ["t", "s"], {"t": ["s"]}, at, prereq_bar=0.0) == "s"
    assert redirect_loop.next_skill("A", ["t"], {"t": ["s"]}, at, prereq_bar=0.0) == "s"


def test_stuck_skill_is_returned_by_default_even_with_unproven_prerequisite(loop):
    at, _ = wrong_until_stuck(loop, "A", "t", T0)
    # default config (stuck_redirect off): no redirect, the stuck skill comes back like any other
    assert loop.next_skill("A", ["t", "s"], {"t": ["s"]}, at, prereq_bar=0.0) == "t"


def stuck_today_with_proven_prereq(lp):
    """s proven, then t stuck on wrong answers the same day; u (no prerequisites) is still untouched."""
    lp.register_items(bank("u"))
    at = prove(lp, "A", "s", T0)
    at, _ = wrong_until_stuck(lp, "A", "t", at)
    return at


def test_stuck_skill_answered_today_is_set_aside_for_the_next_skill(redirect_loop):
    at = stuck_today_with_proven_prereq(redirect_loop)
    assert redirect_loop.state("A", "t", at)["stuck"] is True
    assert redirect_loop.next_skill("A", ["t", "u"], {"t": ["s"]}, at) == "u"


def test_stuck_skill_is_offered_again_on_a_later_day(redirect_loop):
    stuck_today_with_proven_prereq(redirect_loop)
    tomorrow = datetime(2026, 12, 2, 9, tzinfo=UTC)
    assert redirect_loop.next_skill("A", ["t", "u"], {"t": ["s"]}, tomorrow) == "t"


def test_stuck_skill_is_returned_when_nothing_else_is_left(loop):
    at, _ = wrong_until_stuck(loop, "A", "t", T0)
    assert loop.next_skill("A", ["t"], {}, at) == "t"


def test_unstuck_skill_is_still_chosen_directly(loop):
    at = T0
    assert loop.next_skill("A", ["t", "s"], {"t": ["s"]}, at, prereq_bar=0.0) == "t"


def test_proof_clears_stuck(loop):
    at, _ = wrong_until_stuck(loop, "A", "t", T0)
    at = prove(loop, "A", "t", at)
    view = loop.state("A", "t", at)
    assert view["status"] == "proven" and view["stuck"] is False
    st = loop.store.load_skill("A", "t")
    assert st.recent == [] and st.episode_attempts == 0 and st.stuck is False
    assert loop.stuck_skills("A", at) == []


def test_practice_reason_mentions_stuck(loop):
    at, _ = wrong_until_stuck(loop, "A", "s", T0)
    d = loop.next_question("A", "s", at)
    assert d.mode == "practice" and "stuck" in d.reason


# ------------------------------------------------------------------------------------------------ persistence
def test_stuck_state_round_trips_in_postgres(store):  # noqa: F811
    lp = CoreLoop(store)
    lp.register_items(bank("t"))
    at, _ = wrong_until_stuck(lp, "A", "t", T0)
    st = store.load_skill("A", "t")
    assert st.stuck is True and st.episode_attempts == 5 and len(st.recent) == 5
    assert st.recent[-1] == (False, pytest.approx(st.recent[-1][1]))
    assert lp.stuck_skills("A", at) == ["t"]
