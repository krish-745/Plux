"""CARD-09 on top of prototype 2's evidence (mastery_p2.card09): hinted passes never prove, repeats add nothing."""

from __future__ import annotations

from experiments.prototype_2.evidence import Observation
from experiments.prototype_2.mastery import SkillState
from prototype.api.mastery_p2 import card09
import pytest


def _obs(q: str = "q1", passed: bool = True) -> Observation:
    return Observation("s", 1.0 if passed else 0.0, 0.7, 1.0, 0.0, 0.02, q, memory_event=True, passed=passed,
                       hinted_or_slow=False, fast=False)


def _state(passed=()) -> SkillState:
    return SkillState("st", "s", 0.0, 1.0, 0.0, passed_items=tuple(passed))


def test_a_hinted_pass_moves_ability_but_is_not_a_proof_pass():
    o = card09(_obs(), _state(), hints=1)
    assert o.w == 0.7 and not o.passed and o.memory_event


def test_an_unhinted_new_pass_is_unchanged():
    o = _obs()
    assert card09(o, _state(), hints=0) == o


def test_a_repeat_moves_ability_softly_by_default_but_never_proves(monkeypatch):
    o = _obs("q1")
    soft = card09(o, _state(["q1"]), hints=0)
    assert soft.w == pytest.approx(0.14) and soft.passed and soft.memory_event  # distinct ids in passed_items keep it from adding proof
    monkeypatch.setenv("P2_CARD09", "hints,repeats")
    o = card09(_obs("q1"), _state(["q1"]), hints=0)
    assert o.w == 0.0 and not o.passed and not o.memory_event


def test_a_miss_after_a_hint_is_still_a_miss():
    o = card09(_obs(passed=False), _state(), hints=2)
    assert o.y == 0.0 and o.w == 0.7
