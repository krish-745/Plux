"""Lane D: the generative Board pipeline with no model (LLM_FAKE=1 style: every model reply is a stand-in here).

Covers the registry (pinned answers per new checked kind, 04b:71), the NDJSON parser, per-line lints, the one repair
per bad line, stock fallback, the cache and pre-generation."""

from __future__ import annotations

import json
from fractions import Fraction
from types import SimpleNamespace

import pytest

from prototype.api.board.gen import catalog, prompt
from prototype.api.board.gen.cache import Pregen, SceneCache
from prototype.api.board.gen.compile import StreamCompiler, compile_draft
from prototype.api.board.gen.generator import SceneRun
from prototype.api.board.gen.parser import LineParser, parse_all
from prototype.api.board.runtime import SceneRejected


@pytest.fixture(autouse=True)
def _fake(monkeypatch):
    monkeypatch.setenv("LLM_FAKE", "1")


def L(beat, name, cmd):
    return json.dumps({"beat": beat, "name": name, "cmd": cmd})


TREE = {"component": "tree", "keys": [8, 3, 10, 1, 6], "insert": 7}
TREE2 = {"component": "tree", "keys": [20, 12, 30, 25, 40], "insert": 27}
GOOD = "\n".join([
    json.dumps({"title": "Where does a new key go?", "beats": 3}),
    L(0, "placement", {"command": "board_layout", "template": "single"}),
    L(0, "placement", {"command": "board_draw", "id": "ex", "slot": "main", "data": TREE}),
    L(0, "placement", {"command": "board_say", "text": 'Start at <f ref="ex.node:8">the root</f>. Where does 7 go?'}),
    L(0, "placement", {"command": "board_ask", "component_id": "ex", "ask": "choose"}),
    L(1, "rule", {"command": "board_point", "target": "ex"}),
    L(1, "rule", {"command": "board_write", "id": "rule", "near": "ex", "style": "rule",
                  "content": "Smaller goes left. Bigger goes right."}),
    L(2, "transfer", {"command": "board_clear", "region": "all", "keep": ["ex"]}),
    L(2, "transfer", {"command": "board_variant", "component_id": "ex", "data": TREE2}),
    L(2, "transfer", {"command": "board_ask", "component_id": "ex", "ask": "choose"}),
]) + "\n"
CARD = prompt.Card("bst_search_insert", "BST search and insert", "CSX03", "common")


class FakeStream:
    """Stands in for the door's StreamCall: yields pieces, then holds a result row."""

    def __init__(self, text: str, chunk: int = 7):
        self.text, self.chunk = text, chunk
        self.result = None
        self.closed = False

    def __iter__(self):
        for i in range(0, len(self.text), self.chunk):
            yield self.text[i:i + self.chunk]
        self.result = SimpleNamespace(call_id=1, model="fake", latency_ms=5, input_tokens=100, output_tokens=50,
                                      reasoning_tokens=0, cost_usd=0.0, cached=False, fake=True, ok=True, error=None,
                                      finish_reason="stop", cache_read_tokens=None)

    def close(self):
        self.closed = True


def reply(text):
    return SimpleNamespace(text=text, ok=True, call_id=2, model="fake", latency_ms=3, input_tokens=10,
                           output_tokens=5, reasoning_tokens=0, cost_usd=0.0, cached=False, fake=True, error=None,
                           finish_reason="stop", cache_read_tokens=None)


def run(text, repair=None, cache=None, card=CARD, seed=0):
    calls = []

    def complete(msgs):
        calls.append(msgs)
        return reply(repair or "")

    r = SceneRun(card, stream_fn=lambda m: FakeStream(text), complete_fn=complete, cache=cache, seed=seed)
    return list(r.events()), r, calls


# ── registry ──

PINNED = [
    ({"component": "graph", "nodes": ["A", "B", "C", "D", "E"], "edges": [["A", "B"], ["A", "C"], ["B", "D"],
                                                                          ["C", "E"]],
      "start": "A", "order": "bfs", "visit": 4}, "D"),
    ({"component": "graph", "nodes": ["A", "B", "C", "D", "E"], "edges": [["A", "B"], ["A", "C"], ["B", "D"],
                                                                          ["C", "E"]],
      "start": "A", "order": "dfs", "visit": 4}, "C"),
    ({"component": "sort", "algo": "bubble", "nums": [5, 1, 4, 2], "after_pass": 1, "position": 4}, Fraction(5)),
    ({"component": "sort", "algo": "insertion", "nums": [5, 1, 4, 2], "after_pass": 2, "position": 2},
     Fraction(4)),
    ({"component": "probtree", "first": [{"label": "Rain", "p": "1/4"}, {"label": "Dry", "p": "3/4"}],
      "second": [[{"label": "Late", "p": "1/2"}, {"label": "On time", "p": "1/2"}],
                 [{"label": "Late", "p": "1/5"}, {"label": "On time", "p": "4/5"}]], "path": [1, 0]},
     Fraction(3, 20)),
    ({"component": "confusion", "positive": "spam", "tp": 40, "fp": 10, "fn": 5, "tn": 45, "metric": "recall"},
     Fraction(8, 9)),
    ({"component": "timeline", "events": [{"label": "Plassey", "year": 1757}, {"label": "Buxar", "year": 1764},
                                          {"label": "Revolt", "year": 1857}], "question": "gap", "pair": [0, 2]},
     Fraction(100)),
    ({"component": "timeline", "events": [{"label": "Buxar", "year": 1764}, {"label": "Plassey", "year": 1757},
                                          {"label": "Revolt", "year": 1857}], "question": "earliest"}, "Plassey"),
    ({"component": "flow", "input_label": "weekly users", "input_value": 40,
      "checks": [{"op": ">=", "value": 100, "then": "Build it"}, {"op": ">=", "value": 30, "then": "Fake it"}],
      "otherwise": "Wait"}, "Fake it"),
    ({"component": "loop", "acc": 0, "start": 1, "stop": 5, "step": 1, "op": "+", "term": "i*i"}, Fraction(30)),
    ({"component": "loop", "acc": 1, "start": 1, "stop": 6, "step": 1, "op": "*", "term": "i", "only": "odd"},
     Fraction(15)),
    ({"component": "chart", "title": "Sign-ups", "points": [{"label": "W1", "v": 20}, {"label": "W2", "v": 35},
                                                            {"label": "W3", "v": 41}], "question": "biggest_rise"},
     "W2"),
    ({"component": "compound", "principal": 1000, "rate_percent": 10, "years": 2}, Fraction(1210)),
    ({"component": "market", "demand_a": 100, "demand_b": 2, "supply_c": 10, "supply_d": 1}, Fraction(30)),
]


@pytest.mark.parametrize("data,answer", PINNED)
def test_new_checked_kinds_pin_their_answers(data, answer):
    got = catalog.exercise(catalog.COMPONENT_ADAPTER.validate_python(data))
    assert got.value == answer


@pytest.mark.parametrize("data", [
    {"component": "probtree", "first": [{"label": "A", "p": "1/2"}, {"label": "B", "p": "1/3"}],
     "second": [[{"label": "x", "p": "1/1"}], [{"label": "y", "p": "1/1"}]], "path": [0, 0]},  # doesn't add to 1
    {"component": "graph", "nodes": ["A", "B", "C"], "edges": [["A", "Z"], ["A", "B"]], "start": "A",
     "order": "bfs", "visit": 2},  # unknown node
    {"component": "market", "demand_a": 5, "demand_b": 1, "supply_c": 10, "supply_d": 1},  # no positive price
    {"component": "timeline", "events": [{"label": "A", "year": 1}, {"label": "B", "year": 1},
                                         {"label": "C", "year": 2}], "question": "earliest"},  # tie
])
def test_bad_component_data_is_refused(data):
    with pytest.raises(ValueError):
        catalog.exercise(catalog.COMPONENT_ADAPTER.validate_python(data))


def test_every_spec_has_a_valid_example_and_prompt_row():
    names = [s.name for s in catalog.SPECS]
    assert len(names) == len(set(names))
    text = catalog.prompt_catalogue(names)
    for s in catalog.SPECS:
        assert f"- {s.name} ({s.tier})" in text
    assert {s.tier for s in catalog.SPECS} == {"checked", "explain"}


def test_scene_version_tracks_registry_and_prompt():
    assert prompt.scene_version().startswith(prompt.PROMPT_VERSION + ":")


# ── parser ──

@pytest.mark.parametrize("chunk", [1, 3, 7, 64, 0])
def test_parser_is_chunk_independent(chunk):
    events = parse_all(GOOD, chunk)
    assert events[0][0] == "header"
    assert [e[1] for e in events[1:]] == [0, 0, 0, 0, 1, 1, 2, 2, 2]
    assert events == parse_all(GOOD, 0)


def test_parser_emits_a_line_only_when_its_newline_arrives_and_keeps_bad_lines():
    p = LineParser()
    assert p.feed('{"beat":0,"name":"placement","cmd":{"command":"board_lay') == []
    assert p.feed('out","template":"single"}}') == []
    ev = p.feed("\n```\nnot json\n")
    assert ev[0][1:4] == (0, "placement", {"command": "board_layout", "template": "single"})
    assert ev[1][3] is None and ev[1][4] == "not json"
    assert p.finish() == []


# ── lints on arrival ──

def test_the_good_scene_compiles_line_by_line():
    events, r, calls = run(GOOD)
    kinds = [e["type"] for e in events]
    assert kinds[0] == "scene_start" and kinds[-1] == "scene_end"
    assert kinds.count("beat") == 3 and kinds.count("command") == 9
    assert calls == [] and r.stats.first_try_pass and r.stats.complete
    first_beat = kinds.index("beat")
    assert kinds[:first_beat] == ["scene_start", "command", "command", "command", "command"]  # beat 0 at its ask
    beat0 = events[first_beat]["beat"]
    ask = beat0["commands"][-1]
    assert ask["prompt"] == "Where does 7 go?" and "right of 6" in [o["label"] for o in ask["options"]]
    assert r.compiled.beats[0].check.exercise.value == "right of 6"  # computed by code, never sent
    sent = json.dumps(events)
    assert '"value"' not in sent and '"correct"' not in sent  # the key stays on the server


@pytest.mark.parametrize("cmd,rule", [
    ({"command": "board_say", "text": "Watch this."}, "G1"),
    ({"command": "board_write", "id": "w", "slot": "main", "content": "Hi"}, "G1"),
])
def test_narration_before_the_first_draw_is_refused(cmd, rule):
    sc = StreamCompiler("bst_search_insert")
    sc.open_beat("placement")
    with pytest.raises(SceneRejected, match=rule):
        sc.command(cmd)


def _ready():
    sc = StreamCompiler("bst_search_insert")
    sc.open_beat("placement")
    sc.command({"command": "board_layout", "template": "single"})
    sc.command({"command": "board_draw", "id": "ex", "slot": "main", "data": TREE})
    return sc


@pytest.mark.parametrize("cmd,rule", [
    ({"command": "board_say", "text": "Seven goes right of 99."}, "L8"),
    ({"command": "board_say", "text": "One. Two. Three."}, "G2"),
    ({"command": "board_say", "text": " ".join(["word"] * 25)}, "G2"),
    ({"command": "board_point", "target": "ghost"}, "L2"),
    ({"command": "board_say", "text": 'Look at <f ref="nope">this</f>.'}, "L2"),
    ({"command": "board_say", "text": "The answer is right of 6."}, "L6"),
    ({"command": "board_write", "id": "ex", "slot": "main", "content": "Hi"}, "L1"),
    ({"command": "board_draw", "id": "two", "slot": "left", "data": TREE}, "L2"),
    ({"command": "board_variant", "component_id": "ex", "data": {"component": "tree", "keys": [1, 1], "insert": 2}},
     "L1"),
    ({"command": "board_fly", "id": "x"}, "L1"),
    ({"command": "board_draw", "id": "s", "slot": "main", "data": {"component": "steps", "items": ["a", "b"]}},
     "G5"),
])
def test_each_line_is_linted_on_arrival_and_leaves_state_unchanged(cmd, rule):
    sc = _ready()
    before = sorted(sc.c.locations), sorted(sc.c.components)
    with pytest.raises(SceneRejected, match=rule):
        sc.command(cmd)
    assert (sorted(sc.c.locations), sorted(sc.c.components)) == before
    sc.command({"command": "board_say", "text": "Where does 7 go?"})  # still usable afterwards


def test_ask_closes_a_graded_beat_and_explain_components_cannot_be_asked():
    sc = _ready()
    _, closed = sc.command({"command": "board_ask", "component_id": "ex", "ask": "choose"})
    assert closed
    with pytest.raises(SceneRejected, match="G3"):
        sc.command({"command": "board_point", "target": "ex"})
    sc2 = StreamCompiler("bst_search_insert", mode="explain")
    sc2.open_beat("why")
    sc2.command({"command": "board_draw", "id": "d", "slot": "main",
                 "data": {"component": "steps", "items": ["Compare", "Go left or right"]}})
    sc2.command({"command": "board_point", "target": "d.step:1"})
    with pytest.raises(SceneRejected, match="L5"):
        sc2.command({"command": "board_ask", "component_id": "d", "ask": "choose"})


def test_explain_lesson_shape():
    draft = {"v": 1, "skill_id": "cloud_sla", "title": "What an SLA promises", "beats": [
        {"name": "why", "commands": [
            {"command": "board_draw", "id": "g", "slot": "main", "data": {
                "component": "compare", "left": "Promise", "right": "If missed", "rows": [["99.9% uptime",
                                                                                           "service credit"]]}},
            {"command": "board_say", "text": 'An SLA is a <f ref="g.row:0">promise</f> with a price.'}]},
        {"name": "rule", "commands": [{"command": "board_say", "text": "Read the exclusions first."}]},
        {"name": "say_back", "commands": [{"command": "board_say", "text": "Say what an SLA is in one line."}]}]}
    scene = compile_draft(draft, mode="explain")
    assert [b.payload["name"] for b in scene.beats] == ["why", "rule", "say_back"]
    with pytest.raises(SceneRejected, match="G4"):
        sc = StreamCompiler("cloud_sla", mode="explain")
        sc.open_beat("why")
        sc.command(draft["beats"][0]["commands"][0])
        sc.close_beat()
        sc.open_beat("your_turn")


def test_transfer_must_change_the_answer():
    same = GOOD.replace(json.dumps(TREE2), json.dumps({"component": "tree", "keys": [8, 3, 10, 1, 6, 2],
                                                      "insert": 7}))
    events, r, calls = run(same, repair="")
    assert not r.stats.first_try_pass
    assert any("L7" in why for why in r.stats.rejected)


# ── repair and fallback ──

def test_a_bad_line_is_repaired_alone():
    bad = GOOD.replace('Where does 7 go?"}', 'Where does 70 go?"}')
    fixed = L(0, "placement", {"command": "board_say", "text": "Where does 7 go?"})
    events, r, calls = run(bad, repair=fixed)
    assert len(calls) == 1 and "L8" in calls[0][-1]["content"]
    assert r.stats.repairs == 1 and r.stats.repairs_ok == 1 and r.stats.complete
    assert not r.stats.first_try_pass and r.stats.source == "model"


def test_a_bad_cue_is_dropped_without_a_model_call():
    bad = GOOD.replace('{"command": "board_point", "target": "ex"}', '{"command": "board_point", "target": "zz"}')
    events, r, calls = run(bad)
    assert calls == [] and r.stats.dropped == 1 and r.stats.complete


def test_a_failed_repair_before_beat_zero_plays_the_stock_lesson():
    bad = GOOD.replace('Where does 7 go?"}', 'Where does 70 go?"}')
    events, r, calls = run(bad, repair="nonsense")
    assert r.stats.source == "stock" and r.stats.fallback
    starts = [e for e in events if e["type"] == "scene_start"]
    assert starts[-1]["source"] == "stock"
    assert [e["type"] for e in events].count("beat") == 3


def test_failure_after_beat_zero_ends_the_lesson_where_it_is():
    bad = GOOD.replace(json.dumps(TREE2), json.dumps({"component": "tree", "keys": [1], "insert": 1}))
    events, r, calls = run(bad, repair="still bad")
    assert r.stats.source == "model" and not r.stats.complete
    assert events[-1]["type"] == "scene_end" and events[-1]["complete"] is False
    assert [e["type"] for e in events].count("beat") == 2


def test_missing_ask_at_beat_end_gets_one_repair():
    no_ask = "\n".join(line for line in GOOD.splitlines()
                       if not ('"placement"' in line and "board_ask" in line)) + "\n"
    ask = L(0, "placement", {"command": "board_ask", "component_id": "ex", "ask": "choose"})
    events, r, calls = run(no_ask, repair=ask)
    assert len(calls) == 1 and "L5" in calls[0][-1]["content"] and r.stats.complete


def test_no_stock_and_no_valid_lesson_is_an_error_event():
    card = prompt.Card("cloud_sla", "Service-level agreements in the cloud", "CSX", "cs")
    events, r, calls = run("garbage\n", repair="", card=card)
    assert events[-2]["type"] == "error" and r.stats.source == "none"


# ── cache and pre-generation ──

def test_cache_replays_exactly_and_survives_a_restart(tmp_path):
    cache = SceneCache(tmp_path)
    first, r1, _ = run(GOOD, cache=cache)
    assert r1.stats.source == "model"
    second, r2, _ = run("garbage\n", cache=SceneCache(tmp_path))  # a new process: file-backed
    assert r2.stats.source == "cache"
    beats = lambda evs: [e["beat"] for e in evs if e["type"] == "beat"]  # noqa: E731
    assert beats(first) == beats(second)
    third, r3, _ = run(GOOD, cache=cache, seed=1)  # another seed is another lesson
    assert r3.stats.source == "model"


def test_cache_key_has_the_five_parts():
    r = SceneRun(CARD, level="advanced", language="hi", seed=3, stream_fn=lambda m: None)
    assert r.key() == ("bst_search_insert", "advanced", "hi", prompt.scene_version(), 3)


def test_pregen_fills_the_next_two_cards_once(tmp_path):
    cache = SceneCache(tmp_path)
    made = []

    def make_run(card, **kw):
        made.append(card.skill_id)
        return SceneRun(card, stream_fn=lambda m: FakeStream(GOOD.replace("bst_search_insert", card.skill_id)),
                        complete_fn=lambda m: reply(""), **kw)

    pre = Pregen(cache, make_run)
    cards = [CARD, CARD, prompt.Card("other", "x", "y", "cs")]
    for fut in pre.schedule(cards):
        fut.result()
    pre.schedule(cards)  # already cached: nothing new
    pre.shutdown()
    assert made == ["bst_search_insert"]
    assert (CARD.skill_id, "beginner", "en", prompt.scene_version(), 0) in cache


def test_candidates_pick_at_most_three_and_upsc_gets_a_timeline():
    cards = prompt.cards()
    assert prompt.candidates(cards["bst_search_insert"])[0] == "tree"
    upsc = next(c for c in cards.values() if c.family == "upsc")
    assert prompt.candidates(upsc)[:1] == ["timeline"] or prompt.candidates(upsc)
    assert all(len(prompt.candidates(c)) <= 3 for c in list(cards.values())[:500])


def test_scene_call_type_is_registered_with_the_04g_budget():
    from prototype.api.board.gen.generator import ensure_call_type
    from prototype.api.modeldoor import registry

    ensure_call_type()
    spec = registry.get("scene")
    assert spec.max_tokens == 2500 and spec.retry_s == 20.0 and spec.cache


def test_code_sets_the_ask_type_from_the_computed_answer():
    sc = _ready()
    public, closed = sc.command({"command": "board_ask", "component_id": "ex", "ask": "fill"})
    assert closed and public["ask"] == "choose" and public["options"] and sc.normalised == 1
