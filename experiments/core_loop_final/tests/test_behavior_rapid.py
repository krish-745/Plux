"""Rapid-guess rule: a fast first try (likely a guess) moves no learner model and no item calibration."""

from dataclasses import asdict
from datetime import UTC, datetime

from experiments.core_loop_final.behavior import rapid_guess
from experiments.core_loop_final.config import LoopConfig
from experiments.core_loop_final.core import AnswerEvent, Item
from experiments.core_loop_final.engine import CoreLoop
from experiments.core_loop_final.store import MemoryStore

T0 = datetime(2026, 12, 1, 9, tzinfo=UTC)
CFG = LoopConfig()
MCQ_C, OPEN_C = 0.25, 0.02


# ------------------------------------------------------------------------------------------------ rule
def test_fast_wrong_mcq_is_rapid():
    assert rapid_guess(500, 10000, False, MCQ_C, CFG)


def test_fast_right_mcq_is_rapid():
    assert rapid_guess(500, 10000, True, MCQ_C, CFG)


def test_fast_right_open_item_is_not_rapid():
    assert not rapid_guess(500, 10000, True, OPEN_C, CFG)


def test_fast_wrong_open_item_is_rapid():
    assert rapid_guess(500, 10000, False, OPEN_C, CFG)


def test_normal_speed_is_not_rapid():
    assert not rapid_guess(8000, 10000, False, MCQ_C, CFG)


def test_unknown_answer_time_or_answer_is_not_rapid():
    assert not rapid_guess(None, 10000, False, MCQ_C, CFG)
    assert not rapid_guess(500, 10000, None, MCQ_C, CFG)


def test_no_expected_time_falls_back_to_the_two_second_floor():
    assert rapid_guess(500, None, False, MCQ_C, CFG)
    assert not rapid_guess(2500, None, False, MCQ_C, CFG)


def test_two_second_floor_and_fifteen_percent_ratio():
    assert rapid_guess(1900, 4000, False, MCQ_C, CFG)  # below the 2 s floor (15% would be 600 ms)
    assert not rapid_guess(2100, 4000, False, MCQ_C, CFG)
    assert rapid_guess(2500, 20000, False, MCQ_C, CFG)  # 15% of 20 s is 3 s, so 2.5 s is rapid
    assert not rapid_guess(3500, 20000, False, MCQ_C, CFG)


# ------------------------------------------------------------------------------------------------ loop
def mcq_bank(skill="s", n=16):
    return [Item(f"{skill}p{i}", skill, f"{skill}f{i % 4}", "mcq", 4, 1 + i % 10, "practice", 10000.0)
            for i in range(n)]


def snapshot(loop, learner, skill):
    st = loop.store.load_skill(learner, skill)
    return asdict(loop.store.lock_learner(learner)), (asdict(st.model) if st else None)


def ask(loop, learner, skill, n, correct, active_ms):
    d = loop.next_question(learner, skill, T0)
    assert d.item_id is not None, d.reason
    before = snapshot(loop, learner, skill)  # taken after next_question, which may open the skill
    row = loop.record_answer(AnswerEvent(f"{learner}-{n}", learner, skill, d.item_id, T0, d.mode, correct, correct,
                                         active_ms=active_ms))
    return before, row


def test_rapid_wrong_answer_moves_nothing_but_normal_answer_does():
    loop = CoreLoop(MemoryStore())
    loop.register_items(mcq_bank())
    ask(loop, "A", "s", 0, correct=True, active_ms=9000)  # warm-up: opens the skill and saves its state

    before, _ = ask(loop, "A", "s", 1, correct=False, active_ms=800)  # fast wrong: a rapid guess
    row = loop.store.log[-1]
    assert snapshot(loop, "A", "s") == before
    assert row["rapid_guess"] is True and row["calib_ok"] is False

    before, _ = ask(loop, "A", "s", 2, correct=True, active_ms=9000)  # a normal, careful answer
    row = loop.store.log[-1]
    assert snapshot(loop, "A", "s") != before
    assert row["rapid_guess"] is False and row["calib_ok"] is True


def test_rapid_rows_are_excluded_from_calibration_reads():
    loop = CoreLoop(MemoryStore())
    loop.register_items(mcq_bank())
    ask(loop, "A", "s", 1, correct=True, active_ms=9000)
    ask(loop, "A", "s", 2, correct=False, active_ms=800)  # rapid
    ids = [r["event_id"] for r in loop.store.calib_rows({})]
    assert ids == ["A-1"]


def test_rapid_guesses_do_not_count_towards_stuck():
    loop = CoreLoop(MemoryStore())
    loop.register_items(mcq_bank())
    for n in range(8):
        ask(loop, "G", "s", n, correct=False, active_ms=800)  # a fast guesser, not a wheel-spinner
    st = loop.store.load_skill("G", "s")
    assert st.episode_attempts == 0 and st.recent == [] and not st.stuck
