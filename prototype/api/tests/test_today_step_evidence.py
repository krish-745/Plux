"""Today's step carries checks_needed (least right answers that prove the topic) and last_answer. No database."""

from __future__ import annotations

from types import SimpleNamespace

from prototype.api import core_loop_runtime, step_evidence as S


def _state(proven=False, passed=()):
    return SimpleNamespace(proficiency_demonstrated=proven, passed_items=list(passed))


def test_checks_needed_follows_the_live_engine(monkeypatch):
    monkeypatch.setattr(core_loop_runtime, "enabled", lambda: True)
    views = {}
    monkeypatch.setattr(core_loop_runtime, "views_for", lambda w, sid: views)
    monkeypatch.setattr(S, "_clean_passes", lambda sid, t: 1)
    assert S.checks_needed(None, "X", "t", _state(proven=True)) == 0
    assert S.checks_needed(None, "X", "t", _state()) == 3  # unseen: two clean passes and a confirm
    views["t"] = {"status": "practising", "pending": None, "wants_confirm": False}
    assert S.checks_needed(None, "X", "t", _state()) == 2  # one clean pass banked
    views["t"] = {"status": "practising", "pending": "confirm", "wants_confirm": True}
    assert S.checks_needed(None, "X", "t", _state()) == 1
    views["t"] = {"status": "proven", "pending": None, "wants_confirm": False}
    assert S.checks_needed(None, "X", "t", _state()) == 0


def test_checks_needed_on_the_host_rule(monkeypatch):
    monkeypatch.setattr(core_loop_runtime, "enabled", lambda: False)
    assert S.checks_needed(None, "X", "t", _state(passed=["a"])) == 1
    assert S.checks_needed(None, "X", "t", None) == 2


def test_what_the_last_answer_showed_is_one_plain_clause():
    assert S._showed(True, 0, False, 1) == "right first time, unaided, 1 more right answer to prove it"
    assert S._showed(True, 1, False, 2) == "right with help, so it counts for less, at least 2 more right answers to prove it"
    assert S._showed(False, 0, True, 3).startswith("missed, and the answer was shown")
    assert S._showed(False, 0, False, 0) == "missed, so this topic needs another go"
