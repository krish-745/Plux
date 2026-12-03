"""T155 (phase L, flag CONTINUITY_L): the pure parts. No database, no model."""

from __future__ import annotations

import pytest

from prototype.api import continuity as c
from prototype.api import memory as mem
from prototype.api.forget import tomb


def test_the_flag_is_off_unless_set(monkeypatch):
    monkeypatch.delenv("CONTINUITY_L", raising=False)
    assert c.enabled() is False
    monkeypatch.setenv("CONTINUITY_L", "0")
    assert c.enabled() is False
    monkeypatch.setenv("CONTINUITY_L", "1")
    assert c.enabled() is True


@pytest.mark.parametrize("text", ["yes", "Yes please", "sure, go ahead", "ok", "haan", "yeah that works", "go ahead"])
def test_a_plain_yes_is_consent(text):
    assert c.is_consent(text)


@pytest.mark.parametrize("text", ["", "no", "no thanks", "yes but don't remind me", "maybe later", "not now",
                                  "what is a graph?", "sure " + "x" * 100, "yes, cancel that"])
def test_anything_else_is_not_consent(text):
    assert not c.is_consent(text)


def test_horizon_to_end_day():
    assert c.resolve_horizon("14d", None, 10.0) == ("14d", 24.0)
    assert c.resolve_horizon("long", None, 10.0) == ("long", None)
    assert c.resolve_horizon("session", None, 10.0) == ("session", None)
    # a date the gate found wins when it is sooner than the horizon
    assert c.resolve_horizon("14d", 12.0, 10.0) == ("14d", 12.0)
    # no horizon asked: dated within 14 days is 14d, dated further out or undated is long
    assert c.resolve_horizon(None, 20.0, 10.0) == ("14d", 20.0)
    assert c.resolve_horizon(None, 90.0, 10.0) == ("long", 90.0)
    assert c.resolve_horizon(None, None, 10.0) == ("long", None)
    assert c.resolve_horizon("nonsense", None, 10.0) == ("long", None)


def test_alive_by_horizon():
    assert c.alive("14d", 24.0, None, 24.0, set())          # its last day still counts (tidy expires on < today)
    assert not c.alive("14d", 24.0, None, 24.5, set())
    assert c.alive("long", None, None, 999.0, set())
    assert c.alive(None, None, None, 999.0, set())           # a row from before the flag
    assert c.alive("session", None, "t1", 50.0, {"t1"})
    assert not c.alive("session", None, "t1", 50.0, {"t2"})  # its conversation closed


def test_an_in_turn_memory_is_never_stored_and_a_bad_horizon_is_refused():
    assert c.before_save({"horizon": "turn"})
    assert c.before_save({"horizon": "forever"})
    assert c.before_save({"horizon": "14d"}) is None
    assert c.before_save({}) is None


def test_student_text_never_mentions_health_and_passes_the_nudge_word_check():
    from prototype.api.strength import GUILT_WORDS

    for v in c.TEXT.values():
        low = v.lower()
        assert not any(g in low for g in GUILT_WORDS)
        for pattern, _ in mem.SENSITIVE:
            assert not pattern.search(v.format(topic="graphs") if "{topic}" in v else v)


def _mem(i, name, desc, learned, type_="about"):
    return {"id": i, "type": type_, "name": name, "description": desc, "body": desc, "learned_day": learned}


def test_arc_counts_the_last_seven_days_only():
    events = [{"kind": "answer_given", "t_days": 9.5, "data": {"correct": True}},
              {"kind": "answer_given", "t_days": 9.6, "data": {"correct": False}},
              {"kind": "hint_given", "t_days": 9.6, "data": {}},
              {"kind": "session_started", "t_days": 8.0, "data": {}},
              {"kind": "answer_given", "t_days": 2.0, "data": {"correct": True}}]  # older than a week
    arc = c.build_arc(events, [], [], 10.0, set())
    assert (arc["answers"], arc["answers_right"], arc["hints"], arc["sessions"], arc["days_active"]) == (2, 1, 1, 1, 2)
    assert arc["empty"] is False


def test_arc_lists_only_recent_memories_and_drops_forgotten_ones():
    keep = _mem(1, "likes-evening-revision", "You revise best in the evening.", 9.0)
    old = _mem(2, "uses-notes", "You use the department notes.", 1.0)
    gone = _mem(3, "cousin-wedding-jaipur", "Your cousin's wedding is in Jaipur.", 9.0)
    arc = c.build_arc([], [keep, old, gone], [], 10.0, {tomb("cousin-wedding-jaipur")})
    assert [m["id"] for m in arc["new_memories"]] == [1]


def test_arc_drops_what_the_gate_would_refuse_today():
    sleep = _mem(4, "sleeps-late", "You only sleep 4 hours before exams.", 9.0)  # health: never in a summary
    arc = c.build_arc([], [sleep], [], 10.0, set())
    assert arc["new_memories"] == [] and arc["empty"] is True


def test_arc_counts_checkins():
    f = [{"status": "fired", "created_day": 8.0}, {"status": "pending", "created_day": 9.0},
         {"status": "fired", "created_day": 1.0}]
    arc = c.build_arc([], [], f, 10.0, set())
    assert (arc["checkins_made"], arc["checkins_picked_up"]) == (2, 1)
