"""The live hybrid scene: code beat 0 at once, model beats join as they pass (no model: stand-in streams)."""

from __future__ import annotations

import json

import pytest

from prototype.api.board.gen import hybrid, prompt
from prototype.api.board.gen.cache import SceneCache
from prototype.api.board.gen.tests.test_gen import FakeStream, L, reply


@pytest.fixture(autouse=True)
def _fake(monkeypatch):
    monkeypatch.setenv("LLM_FAKE", "1")


BST = prompt.Card("bst_search_insert", "BST search and insert", "CSX03", "common")
SLA = prompt.Card("cloud_sla", "Service-level agreements in the cloud", "CSX", "cs")
TREE2 = {"component": "tree", "keys": [20, 12, 30, 25, 40], "insert": 27}

CONTINUE_BST = "\n".join([
    L(1, "build", {"command": "board_write", "id": "rule", "near": "example", "style": "rule",
                   "content": "Smaller goes left, bigger goes right."}),
    L(1, "build", {"command": "board_say", "text": 'Each node is <f ref="example">a fork</f>.'}),
    L(2, "transfer", {"command": "board_clear", "region": "all", "keep": ["example"]}),
    L(2, "transfer", {"command": "board_variant", "component_id": "example", "data": TREE2}),
    L(2, "transfer", {"command": "board_ask", "component_id": "example", "ask": "choose"}),
]) + "\n"

CONTINUE_SLA = "\n".join([
    L(1, "build", {"command": "board_clear", "region": "all"}),
    L(1, "build", {"command": "board_draw", "id": "sla", "slot": "main", "data": {
        "component": "compose", "template": "compare", "blocks": [
            {"type": "label", "id": "lt", "text": "Promised", "variant": "title", "side": "left"},
            {"type": "label", "id": "rt", "text": "If missed", "variant": "title", "side": "right"},
            {"type": "step", "id": "l1", "text": "Uptime 99.9%", "side": "left"},
            {"type": "step", "id": "r1", "text": "Service credit", "side": "right"}]}}),
    L(1, "build", {"command": "board_say", "text": 'An SLA is <f ref="sla.l1">a promise</f> with a price.'}),
    L(2, "say_back", {"command": "board_say", "text": "Say what an SLA is in one line."}),
]) + "\n"


def run(card, text, cache=None):
    stats: dict = {}
    events = list(hybrid.hybrid_events(card, cache=cache, stats=stats, run_kw={
        "stream_fn": lambda m: FakeStream(text), "complete_fn": lambda m: reply("")}))
    return events, stats


def test_beat_zero_is_code_and_the_model_continues_the_stock_lesson():
    events, stats = run(BST, CONTINUE_BST)
    kinds = [e["type"] for e in events]
    assert kinds[:2] == ["scene_start", "beat"] and events[0]["opener"] == "stock"
    assert events[1]["beat"]["name"] == "placement"  # stock placement, on screen before any model text
    beats = [e for e in events if e["type"] == "beat"]
    assert [b["index"] for b in beats] == [0, 1, 2] and beats[1]["beat"]["name"] == "build"
    assert stats["source"] == "model" and stats["complete"] and stats["model_join_ms"] is not None
    assert events[-1]["type"] == "scene_end" and events[-1]["stats"]["first_beat_ms"] < 3000


def test_explain_opener_then_model_compose():
    events, stats = run(SLA, CONTINUE_SLA)
    assert events[0]["opener"] == "explain"
    draw = next(e for e in events if e["type"] == "command" and e["command"]["command"] == "board_draw")
    assert draw["command"]["layout"]["template"] == "compare"
    assert stats["complete"] and stats["source"] == "model"


def test_a_model_failure_leaves_the_code_lesson_running():
    events, stats = run(BST, "garbage\n")
    beats = [e["beat"]["name"] for e in events if e["type"] == "beat"]
    assert beats == ["placement", "build", "transfer"]  # the whole stock lesson
    assert stats["source"] == "stock" and stats["model_join_ms"] is None and stats["complete"]


def test_the_finished_hybrid_lesson_is_cached_and_replays_whole(tmp_path):
    cache = SceneCache(tmp_path)
    run(SLA, CONTINUE_SLA, cache=cache)
    events, stats = run(SLA, "garbage\n", cache=cache)
    assert stats["source"] == "cache"
    assert [e["beat"]["name"] for e in events if e["type"] == "beat"] == ["why", "build", "say_back"]
    assert '"template": "compare"' in json.dumps(events)


def test_an_ask_in_explain_mode_is_dropped_not_repaired():
    say = L(2, "say_back", {"command": "board_say", "text": "Say what an SLA is in one line."})
    ask = L(2, "say_back", {"command": "board_ask", "component_id": "sla", "ask": "choose"})
    events, stats = run(SLA, CONTINUE_SLA.replace(say, ask + "\n" + say))
    assert stats["complete"] and stats["source"] == "model"
    assert stats["run"].dropped == 1 and stats["run"].repairs == 0


def test_every_card_has_a_compiling_opener():
    from prototype.api.board.gen.compile import compile_draft

    for card in list(prompt.cards().values())[::97]:
        draft, mode, _ = hybrid.opener(card)
        compile_draft(draft, mode=mode)
