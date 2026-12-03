"""Context layers (2026-11-30): every call sees who the student is and their plan (global), and what is on screen,
labelled as background (local: the topic's state, this block's results, the open question, never its answer)."""

from __future__ import annotations

import json

import pytest

from prototype.api import context as C
from prototype.api import kg_read

TOPIC_ROW = {"topic": "memory_hierarchy", "name": "Memory hierarchy and locality", "state": "practising",
             "for_goal": True, "goal_level": 3,
             "progress": {"checks": 3, "checks_needed": 5, "distinct_passes": 1, "passes_needed": 2,
                          "last_missed": True, "ability": 0.41, "ability_needed": 0.7, "belief": 0.38,
                          "next_review_day": 4.0}}
ITEM = {"item_id": "it1", "question_id": "q1", "format": "mcq", "text": "Which kinds of locality does this show?",
        "stem": "A loop reads a counter and walks an array.", "options": ["Temporal for both.", "Spatial for both."],
        "difficulty": 2, "source": "derived", "gradable": True, "sources": []}
ANSWER = "A. Temporal for the counter, spatial for the array."


@pytest.fixture
def records(monkeypatch):
    from prototype.api import views

    monkeypatch.setattr(views, "model", lambda w, sid: {"topics": [TOPIC_ROW]})
    monkeypatch.setattr(kg_read, "item_public", lambda item_id: ITEM if item_id == "it1" else None)
    monkeypatch.setattr(kg_read, "item_reveal", lambda item_id: {"answer": ANSWER, "solution": "because", "sources": []})
    monkeypatch.setattr(C, "_block_notes", lambda thread_id: ["Practice block started",
                                                               "Question 1: right on the first try",
                                                               "Question 2: not right on the first try"])


PAGE = {"screen": "practise", "topic": "memory_hierarchy", "item_id": "it1", "step": {"n": 3, "of": 3}}
BOARD = {"id": "th1", "kind": "board", "student_id": "S026"}


def test_focus_carries_the_topic_state_the_block_and_the_question(records):
    f = C.focus_of(None, "S026", PAGE, BOARD)
    assert f["topic"] == "memory_hierarchy" and f["name"] == "Memory hierarchy and locality"
    assert f["state"] == "practising" and f["for_goal"] is True
    assert f["checks"] == 3 and f["checks_needed"] == 5 and f["last_missed"] is True
    assert f["step"] == {"n": 3, "of": 3}
    assert f["this_block"] == ["Question 1: right on the first try", "Question 2: not right on the first try"]
    assert f["open_question"]["text"].startswith("A loop reads") and f["open_question"]["options"] == ITEM["options"]


def test_focus_never_carries_the_answer(records):
    blob = json.dumps(C.focus_of(None, "S026", PAGE, BOARD))
    assert ANSWER not in blob and "Temporal for the counter" not in blob and "solution" not in blob


def test_focus_is_empty_off_a_topic(records):
    assert C.focus_of(None, "S026", {"screen": "today"}, None) == {}


def test_no_block_lines_outside_a_board(records):
    f = C.focus_of(None, "S026", {"screen": "practise", "topic": "memory_hierarchy"}, {"id": "d", "kind": "dock"})
    assert "this_block" not in f


def _v(msgs: list[dict]) -> dict:
    return json.loads(msgs[-1]["content"].split("\n\n")[-1])


@pytest.mark.parametrize("mode", ["main", "aside"])
def test_on_screen_is_in_every_mode(mode, records):
    focus = C.focus_of(None, "S026", PAGE, BOARD)
    msgs, about = C.build(C.Inputs(plan={"plan_version": 1}, focus=focus, message="how am I doing?", mode=mode),
                          target=8000)
    v = _v(msgs)
    assert v["on_screen"]["topic"] == "memory_hierarchy" and "plan" in v
    assert about["mode"] == mode


def test_on_screen_is_capped(records):
    focus = {**C.focus_of(None, "S026", PAGE, BOARD), "this_block": ["Question 9: right on the first try"] * 200}
    msgs, _ = C.build(C.Inputs(focus=focus, message="hi"), target=8000)
    assert C.est(C._dumps(_v(msgs)["on_screen"])) <= C.CAPS["V_focus"]


def test_an_aside_carries_memory_bodies():
    msgs, _ = C.build(C.Inputs(memory_bodies=["preference: short answers"], message="what is a cache", mode="aside"),
                      target=8000)
    assert _v(msgs)["memory"] == ["preference: short answers"]


def test_the_stable_prefix_comes_first(records):
    msgs, _ = C.build(C.Inputs(tone="warm", card={"goal": "x"}, focus=C.focus_of(None, "S026", PAGE, BOARD),
                               message="hi"), target=8000)
    assert msgs[0]["role"] == "system" and [b["section"] for b in msgs[0]["content"]][0] == "S0"
    assert '"on_screen":' in msgs[-1]["content"] and "memory_hierarchy" not in json.dumps(msgs[0])


def test_s0_says_the_screen_is_background():
    assert "on_screen" in C.S0 and "background" in C.S0


def test_fit_json_shrinks_an_81_char_string_instead_of_looping():
    obj = {"s": "x" * 84, "l": ["y" * 30] * 50}
    out = C.fit_json(obj, 60)
    assert out and C.est(json.dumps(out)) <= 60
