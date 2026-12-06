"""B1PL mastery engine (mastery_b1pl.py) and its two levels in the core loop (in-memory store)."""

import json
from dataclasses import replace
from datetime import UTC, datetime, timedelta

import pytest

from experiments.core_loop_final.config import LoopConfig
from experiments.core_loop_final.core import AnswerEvent, Item
from experiments.core_loop_final.engine import CoreLoop
from experiments.core_loop_final.mastery import MasteryScore, Signal
from experiments.core_loop_final.mastery_b1pl import B1PLMastery, credit
from experiments.core_loop_final.resources import ResourceEvent
from experiments.core_loop_final.store import MemoryStore

T0 = datetime(2026, 12, 1, 9, tzinfo=UTC)


def sig(item_id="x", correct=True, **kw):
    base = dict(at=T0, kind="practice", item_id=item_id, family=item_id, fmt="mcq", n_options=4, difficulty=5.5,
                first_correct=correct, final_correct=correct, attempts=1, hints_before_first=0, hint_kinds=(),
                revealed=False, active_ms=None, expected_ms=None, first_exposure=True, quiz_score=None, b=0.0,
                c=0.25, b_ref=0.0, b_hard=1.0)
    return Signal(**{**base, **kw})


P = B1PLMastery().p


# ---------------------------------------------------------------- credit
def test_clean_right_is_full_credit():
    assert credit(sig(), True, 0, P) == (1.0, 1.0)


def test_hints_steps_retries_reveal_resources_changes():
    assert credit(sig(hints_before_first=1, hint_kinds=("nudge",)), True, 0, P)[0] == pytest.approx(0.7)
    assert credit(sig(hints_before_first=1, hint_kinds=("step",)), True, 0, P)[0] == pytest.approx(0.49)
    assert credit(sig(first_correct=False, final_correct=True, attempts=3), True, 0, P)[0] == pytest.approx(0.25)
    assert credit(sig(revealed=True), True, 0, P) == (0.0, 0.5)
    assert credit(sig(resources_before=2), True, 0, P)[0] == pytest.approx(0.8)
    assert credit(sig(answer_changed=True), True, 0, P)[0] == pytest.approx(0.85)


def test_long_answers_soft_retries_and_no_time():
    long_retry = sig(first_correct=False, final_correct=True, attempts=3, long_answer=True, n_options=None)
    assert credit(long_retry, True, 0, P)[0] == pytest.approx(0.85 ** 2)
    slow = dict(active_ms=100_000, expected_ms=10_000)
    assert credit(sig(**slow), True, 0, P)[0] == pytest.approx(0.85)
    assert credit(sig(long_answer=True, n_options=None, **slow), True, 0, P)[0] == 1.0


def test_repeat_and_repeat_miss_weights():
    assert credit(sig(), False, 0, P)[1] == 0.5
    assert credit(sig(correct=False), True, 1, P)[1] == 1.25


# ---------------------------------------------------------------- score
def test_rights_raise_misses_lower_and_gate_needs_two_families():
    m = B1PLMastery()
    start = m.score()
    for i in range(8):
        m.update(sig(f"i{i}", family="same", at=T0 + timedelta(minutes=i)))
    assert m.score() > start and m.ready()
    assert not m.wants_confirm()  # all clean answers on one family
    m.update(sig("j", family="other", at=T0 + timedelta(minutes=9)))
    assert m.wants_confirm()
    before = m.score()
    m.update(sig("k", correct=False, at=T0 + timedelta(minutes=10)))
    assert m.score() < before


def test_confirm_must_be_unaided():
    m = B1PLMastery()
    for i in range(8):
        m.update(sig(f"i{i}", at=T0 + timedelta(minutes=i)))
    assert m.wants_confirm()
    assert not m.on_confirm(sig("c1", kind="confirm", hints_before_first=1, hint_kinds=("nudge",)))
    assert m.on_confirm(sig("c2", kind="confirm"))


def test_forgetting_pulls_back_to_the_prior():
    m = B1PLMastery()
    for i in range(8):
        m.update(sig(f"i{i}", at=T0 + timedelta(minutes=i)))
    s = m.score()
    m.update(sig("late", correct=None, final_correct=None, at=T0 + timedelta(days=120)))
    assert m.score() < s


def test_round_trip_is_exact_and_json_safe():
    m = B1PLMastery()
    for i in range(5):
        m.update(sig(f"i{i}", b=1.5, at=T0 + timedelta(minutes=i), timed=i == 3))
    d = json.loads(json.dumps(m.to_dict()))
    m2 = B1PLMastery.from_dict(d)
    assert m2.score() == pytest.approx(m.score(), abs=1e-9)
    assert m2.to_dict() == m.to_dict()
    assert d["engine"] == "b1pl" and d["params"]["bar"] == 0.80


def test_advanced_needs_hard_confidence_two_hard_unaided_and_one_timed():
    m = B1PLMastery()
    for i in range(10):
        m.update(sig(f"e{i}", b=-0.5, at=T0 + timedelta(minutes=i)))
    assert not m.advanced_ready()  # easy rights never make Advanced
    for i in range(12):
        m.update(sig(f"h{i}", b=1.5, at=T0 + timedelta(minutes=20 + i)))
    assert not m.advanced_ready()  # hard rights, none timed
    m.update(sig("ht", b=1.5, timed=True, at=T0 + timedelta(minutes=40)))
    assert m.advanced_ready()


# ---------------------------------------------------------------- in the core loop
def bank(skill="s"):
    out = [Item(f"{skill}p{i}", skill, f"{skill}f{i % 4}", "mcq", 4, 1 + i % 10) for i in range(20)]
    out += [Item(f"{skill}h{i}", skill, f"{skill}hf{i}", "mcq", 4, 5, "holdout") for i in range(6)]
    return out


@pytest.fixture
def loop():
    lp = CoreLoop(MemoryStore())
    lp.register_items(bank())
    return lp


def _answer(loop, n, at, correct=True, **kw):
    d = loop.next_question("A", "s", at)
    return d, loop.record_answer(AnswerEvent(f"A-{n}", "A", "s", d.item_id, at, d.mode, correct, correct,
                                             active_ms=20000, **kw))


def test_core_uses_b1pl_and_proves_then_reaches_advanced(loop):
    at, out = T0, None
    for n in range(40):
        at += timedelta(minutes=3)
        _, out = _answer(loop, n, at)
        if out["status"] == "proven":
            break
    assert out["mastery_engine"] == "b1pl" and out["status"] == "proven" and out["level"] == "proven"
    # after the proof: hard review answers, one of them timed
    hard = [it for it in loop.store.items_for_skill("s") if it.difficulty >= 8 and it.split == "practice"]
    for k, it in enumerate(hard * 3):
        at += timedelta(hours=1)
        out = loop.record_answer(AnswerEvent(f"R-{k}", "A", "s", it.id, at, "review", True, True, active_ms=20000,
                                             timed=k == 0))
        if out["level"] == "advanced":
            break
    assert out["level"] == "advanced" and out["advanced_at"]
    row = loop.store.log[-1]
    assert row["level_after"] == "advanced" and row["mastery_engine"] == "b1pl"


def test_lessons_opened_before_an_answer_count_as_resources(loop):
    _answer(loop, 0, T0)
    loop.store.log_resource_event(ResourceEvent(event_id="r1", learner_id="A", skill_id="s", resource_id="lesson1",
                                                trigger="primer", action="opened", at=T0 + timedelta(minutes=1)))
    d = loop.next_question("A", "s", T0 + timedelta(minutes=2))
    loop.record_answer(AnswerEvent("A-1", "A", "s", d.item_id, T0 + timedelta(minutes=2), d.mode, True, True))
    st = loop.store.load_skill("A", "s")
    assert st.mastery["clean"] == 1  # the second answer was aided by the lesson: not clean


def test_old_s2_state_keeps_working_and_s2_engine_is_still_selectable():
    lp = CoreLoop(MemoryStore(), replace(LoopConfig(), mastery_engine="s2"))
    lp.register_items(bank())
    d = lp.next_question("A", "s", T0)
    out = lp.record_answer(AnswerEvent("x", "A", "s", d.item_id, T0, d.mode, True, True))
    assert out["mastery_engine"] == "s2" and out["level"] is None
    st = lp.store.load_skill("A", "s")
    assert isinstance(st.score(), MasteryScore)
