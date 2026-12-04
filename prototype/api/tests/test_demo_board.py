"""DEMO-BOARD: the one-page Board demo. Off by default; on, a turn runs the real agent loop, ground() and the Board
runtime, and returns {reply, tools, steps, scene, sources}. Grading stays on the server."""
from __future__ import annotations

import json
import re
import subprocess

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient


class Script:
    """Plays back agent steps, then a closing line. Keeps every call's messages."""

    def __init__(self, *steps):
        self.steps = list(steps)
        self.seen = []

    def next(self, offered, messages=None):
        self.seen.append(messages or [])
        return self.steps.pop(0) if self.steps else {"text": "Here is how a search tree places a new key."}


def test_demo_routes_are_off_by_default(monkeypatch):
    from prototype.api import demo_board
    from prototype.api.main import app

    monkeypatch.delenv("FUNDA_DEMO_BOARD", raising=False)
    assert not demo_board.enabled()
    assert not any(p.startswith("/demo") for p in app.openapi()["paths"])
    assert TestClient(app).get("/demo/board").status_code == 404


@pytest.fixture
def demo(client, monkeypatch):
    from prototype.api.demo_board import mount_demo

    monkeypatch.setenv("LLM_FAKE", "1")
    app = FastAPI()
    mount_demo(app)
    return TestClient(app)


def test_page_is_one_file_with_no_network_loads(demo):
    r = demo.get("/demo/board")
    assert r.status_code == 200 and "text/html" in r.headers["content-type"]
    html = r.text
    assert "<script>" in html and "/demo/board/turn" in html
    # the bundled demo-only toolbar (Agentation) is inline code; their strings are not loads
    html = re.sub(r'<!-- AGENTATION:start.*?AGENTATION:end -->', "", html, flags=re.S)
    # nothing fetched from anywhere else: no external src, href, @import or url()
    assert not re.search(r"""(?:src|href)\s*=\s*["']?https?://|@import|url\(\s*["']?https?://""", html)
    assert demo.get("/demo/board/config").json()["student_id"] == "S028"


def test_turn_runs_the_agent_and_draws_a_validated_scene(demo, monkeypatch):
    from prototype.api.plux import agent

    monkeypatch.setattr(agent, "_default_model", lambda lane: Script(
        {"tool": "open_lesson", "args": {"card": "bst_search_insert", "level": None}, "id": "c1"}))
    r = demo.post("/demo/board/turn", json={"student_id": "S028", "text": "Teach me binary search trees"})
    assert r.status_code == 200
    out = r.json()
    assert set(out) >= {"reply", "tools", "steps", "scene", "sources", "cites"}
    assert out["reply"] and not out["fallback"]
    assert [t["name"] for t in out["tools"]] == ["open_lesson"]
    assert out["tools"][0]["result"] == {"preparing": True, "card": "bst_search_insert"}
    steps = {s["name"]: s for s in out["steps"]}
    assert steps["board_scene"]["result"]["picked_by"] == "agent_show"
    assert steps["board_scene"]["result"]["source"] == "stock"  # the fake model never writes a scene
    scene = out["scene"]
    assert scene["skill_id"] == "bst_search_insert"
    names = [b["name"] for b in scene["beats"]]
    assert names[0] == "placement" and names[-1] == "transfer"
    draw = scene["beats"][0]["commands"][1]
    assert draw["command"] == "board_draw" and draw["data"]["component"] == "tree"
    ask = scene["beats"][0]["commands"][-1]
    assert ask["command"] == "board_ask" and "right of 6" in [o["label"] for o in ask["options"]]
    wire = json.dumps(scene)
    assert not re.search(r'"(?:answer(?:_key)?|correct|value|solution)"\s*:', wire)
    for src in out["sources"]:
        assert src["id"] and src["title"]

    # grading is code on the server, and every answer is recorded on the session
    sid = scene["session_id"]
    pick = next(o["id"] for o in ask["options"] if o["label"] == "left of 1")
    wrong = demo.post("/demo/board/answer", json={"session_id": sid, "beat": 0, "response": pick}).json()
    assert wrong["correct"] is False and wrong["answer_label"] == "right of 6"
    right = demo.post("/demo/board/answer", json={"session_id": sid, "beat": 0, "response": wrong["answer"]}).json()
    assert right["correct"] is True and [a["correct"] for a in right["record"]] == [False, True]
    assert demo.post("/demo/board/answer", json={"session_id": sid, "beat": 1, "response": "x"}).status_code == 409
    assert demo.post("/demo/board/answer", json={"session_id": "0" * 32, "beat": 0, "response": "x"}).status_code == 404


def test_a_voice_call_turn_asks_for_a_short_spoken_reply_and_skips_the_scene(demo, monkeypatch):
    from prototype.api.plux import agent

    monkeypatch.setattr(agent, "_default_model", lambda lane: Script())
    seen, real = {}, agent.run_turn

    def spy(inp, **kw):
        seen["ask"] = inp.context["page"]["ask"]
        return real(inp, **kw)

    monkeypatch.setattr(agent, "run_turn", spy)
    out = demo.post("/demo/board/turn", json={"student_id": "S028", "text": "Teach me binary search trees",
                                              "voice": True}).json()
    assert out["reply"] and out["scene"] is None
    assert "live voice call" in seen["ask"]
    steps = {s["name"]: s for s in out["steps"]}
    assert steps["board_scene"]["result"]["picked_by"] is None


def test_without_a_tool_call_ground_picks_the_scene(demo, monkeypatch):
    from prototype.api.plux import agent

    monkeypatch.setattr(agent, "_default_model", lambda lane: Script())
    out = demo.post("/demo/board/turn", json={"student_id": "S028", "text": "Teach me BST search and insert"}).json()
    assert out["tools"] == []
    steps = {s["name"]: s for s in out["steps"]}
    assert "ground" in steps
    if out["scene"]:  # ground resolved a skill with a Board scene
        assert steps["board_scene"]["result"]["picked_by"] in ("ground", "ground_near")
        assert out["scene"]["beats"][0]["name"] == "placement"


def test_a_failing_agent_still_answers(demo, monkeypatch):
    from prototype.api.plux import agent

    def boom(lane):
        raise RuntimeError("no model")

    monkeypatch.setattr(agent, "_default_model", boom)
    r = demo.post("/demo/board/turn", json={"student_id": "S028", "text": "Teach me binary search trees"})
    assert r.status_code == 200 and r.json()["reply"]


def test_no_notes_turn_teaches_with_a_clear_disclaimer(demo, monkeypatch):
    from prototype.api import demo_board
    from prototype.api.plux import agent

    monkeypatch.setattr(demo_board, "_ground", lambda student_id, text: {
        "text": text, "skills": [], "near": [], "rows": [], "fallback": "no_scope", "ms": 0,
    })
    monkeypatch.setattr(agent, "_default_model", lambda lane: Script(
        {"text": "A graph is a set of things and the connections between them. Vertices represent the things, and edges represent their connections."}))
    out = demo.post("/demo/board/turn", json={"student_id": "S028", "text": "Teach me graph theory"}).json()
    assert out["reply"] and out["reply"].endswith(demo_board.NO_NOTES_DISCLAIMER)
    assert "A graph is a set of things and the connections between them." in out["reply"]
    assert "Vertices represent the things, and edges represent their connections." in out["reply"]
    assert out["grounded"] is False
    assert out["scene"] is None or out["scene"]
    assert "no_scope" in json.dumps(out["steps"])


def test_no_notes_and_no_skill_match_asks_the_scene_writer_for_the_raw_concept(demo, monkeypatch):
    from prototype.api import demo_board
    from prototype.api.board.stock import stock_scenes
    from prototype.api.plux import agent

    monkeypatch.setattr(demo_board, "_ground", lambda student_id, text: {
        "text": text, "skills": [], "near": [], "rows": [], "fallback": "no_scope", "ms": 0,
    })
    monkeypatch.setattr(agent, "_default_model", lambda lane: Script({"text": "Zorblax is an invented idea."}))
    monkeypatch.setattr(demo_board, "_candidates", lambda *a, **k: [])
    monkeypatch.setattr(demo_board, "_by_name", lambda *a, **k: [])
    seen = []
    stock = next(sc for sc in stock_scenes().values() if any(b.check is not None for b in sc.beats))

    def fake_write(skill, rows, text, relation=None, raw=None, reply=""):
        seen.append((skill, rows, raw))
        return stock, {"skill": raw, "name": raw, "tries": [], "model_calls": 0, "source": "model"}

    monkeypatch.setattr(demo_board, "_write_scene", fake_write)
    out = demo.post("/demo/board/turn", json={"student_id": "S028", "text": "Teach me zorblax quibbling"}).json()
    assert len(seen) == 1 and seen[0][1] == [] and seen[0][2] == "Teach me zorblax quibbling", seen
    assert out["scene"] is not None and out["grounded"] is False
    assert out["board"] is None  # the carrier skill is never the Board's topic
    # nothing is recorded against the carrier skill, and its id never reaches the reply or the trace
    from prototype.api.board.runtime import base_skill_ids
    carrier = sorted(base_skill_ids())[0]
    assert carrier not in json.dumps(out) and out["scene"]["skill_id"] == "Teach me zorblax quibbling"
    i = next(n for n, b in enumerate(out["scene"]["beats"]) if b["graded"])
    ans = demo.post("/demo/board/answer", json={"session_id": out["scene"]["session_id"], "beat": i,
                                                "response": "x"}).json()
    assert ans["record"] == []


def test_raw_concept_scene_is_validated_and_never_a_stock_lesson(demo, monkeypatch):
    from prototype.api import demo_board
    from prototype.api.board.runtime import base_skill_ids

    carrier = sorted(base_skill_ids())[0]
    monkeypatch.setattr(demo_board, "scene_writer", lambda *a, **k: (lambda skill, repair: {"skill_id": "nope"}))
    monkeypatch.setattr(demo_board, "get_door_settings", lambda: type("S", (), {"models": ["m"], "llm_fake": False})(),
                        raising=False)
    import prototype.api.config as config
    monkeypatch.setattr(config, "get_door_settings", lambda: type("S", (), {"models": ["m"], "llm_fake": False})())
    scene, info = demo_board._write_scene(carrier, [], "Teach me zorblax", raw="zorblax")
    assert scene is None and info["source"] == "none"
    assert [t["result"] for t in info["tries"]] == ["rejected", "rejected"]


def test_demo_page_inline_script_parses(demo):
    html = demo.get("/demo/board").text
    script = re.search(r"<script>(.*?)</script>", html, re.S).group(1)
    try:
        subprocess.run(["node", "--check", "-"], input=script, text=True, check=True,
                       capture_output=True, encoding="utf-8")
    except FileNotFoundError:
        # Keep this check useful on environments without Node.
        assert script.count("`") % 2 == 0


def test_the_conversation_reaches_the_agent_and_the_panel_explains_the_turn(demo, monkeypatch):
    from prototype.api.plux import agent

    first = Script({"tool": "open_lesson", "args": {"card": "fcfs_sjf_srtf", "level": None}, "id": "c1"})
    monkeypatch.setattr(agent, "_default_model", lambda lane: first)
    one = demo.post("/demo/board/turn", json={"text": "What is a CPU job scheduling problem?"}).json()
    conv = one["conversation_id"]
    assert one["scene"]["skill_id"] == "fcfs_sjf_srtf" and one["board"]["skill"] == "fcfs_sjf_srtf"
    titles = [m["title"] for m in one["made"]]
    assert titles[0] == "What Plux was given" and "Which topic the Board drew" in titles and "The scene" in titles
    assert "first turn" in one["made"][0]["text"]

    second = Script()
    monkeypatch.setattr(agent, "_default_model", lambda lane: second)
    two = demo.post("/demo/board/turn", json={"text": "Show me another example", "conversation_id": conv}).json()
    assert two["conversation_id"] == conv
    sent = json.dumps(second.seen[0])
    assert "What is a CPU job scheduling problem?" in sent  # the earlier turn went in as history
    assert "last 2 messages" in two["made"][0]["text"]

    # a fresh conversation id starts with no history
    third = Script()
    monkeypatch.setattr(agent, "_default_model", lambda lane: third)
    demo.post("/demo/board/turn", json={"text": "Show me another example", "conversation_id": "a" * 32})
    assert "What is a CPU job scheduling problem?" not in json.dumps(third.seen[0])


def test_a_relation_question_checks_the_link_instead_of_reteaching(demo, monkeypatch):
    from prototype.api import demo_board
    from prototype.api.plux import agent

    monkeypatch.setattr(agent, "_default_model", lambda lane: Script(
        {"tool": "open_lesson", "args": {"card": "fcfs_sjf_srtf", "level": None}, "id": "c1"}))
    conv = demo.post("/demo/board/turn", json={"text": "What is a CPU job scheduling problem?"}).json()["conversation_id"]

    asked = Script({"tool": "open_lesson", "args": {"card": "bst_search_insert", "level": None}, "id": "c2"},
                   {"text": "Your notes don't link scheduling and search trees."})
    monkeypatch.setattr(agent, "_default_model", lambda lane: asked)
    monkeypatch.setattr(demo_board, "_link", lambda a, b: {"linked": False, "kind": "none", "path": [],
                                                            "notes": [], "path_names": []})
    out = demo.post("/demo/board/turn", json={"text": "How is the job linked to the binary search tree?",
                                              "conversation_id": conv}).json()
    rel = out["relation"]
    assert rel["a"] == "fcfs_sjf_srtf" and rel["b"] and rel["b"] != "fcfs_sjf_srtf" and rel["linked"] is False
    assert "has no link between them" in json.dumps(asked.seen[0])  # code told Plux before it answered
    assert out["scene"] is None  # no fresh BST lesson
    assert out["board"]["skill"] == "fcfs_sjf_srtf"  # the Board's topic stays
    assert any(m["title"] == "Is there a real link?" and "no link" in m["text"] for m in out["made"])


def test_link_check_finds_a_prerequisite_path(client):
    from prototype.api.demo_board import _link

    r = _link("bst_delete", "bst_search_insert")  # bst_delete requires bst_search_insert in the seed graph
    assert r["linked"] and r["path"][0] == "bst_delete" and r["path"][-1] == "bst_search_insert"


def test_second_topic_drops_relation_words_and_stopwords_only():
    from prototype.api.demo_board import STOP, _stems

    words = _stems("How is the job linked to the binary search tree?")
    assert "bst" in words and not {"link", "linked", "how", "the"} & words
    assert not {"job", "jobs", "tree", "stack", "call"} & STOP  # no topic words in the stopword list


def test_topic_a_ranks_the_skills_behind_a_searched_note_by_the_question(demo, monkeypatch):
    """A note covers several skills in an order that doesn't know the question (live: circular_linked_list, then
    scheduling_criteria, which also matches "scheduling" and "cpu"). 'Teach me SJF CPU scheduling' must still draw
    fcfs_sjf_srtf, and the scene's skill_id must be the topic it teaches."""
    from types import SimpleNamespace

    from prototype.api import demo_board
    from prototype.api.plux import agent

    note = "note_course_os_scheduling"
    monkeypatch.setattr(demo_board, "_covers", lambda ids: {note: ["circular_linked_list", "scheduling_criteria",
                                                                   "fcfs_sjf_srtf", "priority_round_robin"]} if note in ids else {})
    searched = SimpleNamespace(shows=[], cites=[], calls=[
        {"name": "search_notes", "args": {"query": "SJF CPU scheduling"}, "result": {"notes": [{"id": note}]}}])
    for grounded in ({"skills": ["fcfs_sjf_srtf"], "near": []},   # ground() agrees
                     {"skills": ["primal_dual"], "near": []},     # ground() went elsewhere: the question's words decide
                     {"skills": [], "near": []}):                  # ground() found nothing
        cands = demo_board._candidates(searched, grounded, text="Teach me SJF CPU scheduling")
        assert demo_board._choose(cands)["skill"] == "fcfs_sjf_srtf", grounded
    # a covered skill that neither ground() nor the question names falls below ground()'s own pick
    cands = demo_board._candidates(searched, {"skills": ["fcfs_sjf_srtf"], "near": []}, text="what is this about?")
    assert [c["skill"] for c in cands][0] == "fcfs_sjf_srtf"

    # the whole turn, with the agent's search returning that note
    monkeypatch.setattr(demo_board, "_searched_notes", lambda out: [note])
    monkeypatch.setattr(agent, "_default_model", lambda lane: Script())
    out = demo.post("/demo/board/turn", json={"text": "Teach me SJF CPU scheduling"}).json()
    assert out["scene"]["skill_id"] == "fcfs_sjf_srtf" == out["board"]["skill"]


def test_topic_b_is_the_skill_named_in_the_question():
    """Topic B is the skill whose name best matches what the student typed, whatever source offered it; topic A's
    words alone never pick it. Three pairs, so the rule isn't fitted to one sentence."""
    from prototype.api.demo_board import _second_topic, _topic_words

    def b_for(a, drew, asked, grounded):
        b = _second_topic(asked, grounded, a, set(_topic_words(a, drew, [])))
        return b and b["skill"]

    # ground() and the agent's search offered AVL and binary-tree skills; the student typed "binary search tree"
    tree_cands = {"skills": ["avl_rotations", "binary_tree_representation"], "near": ["doubly_linked_list"]}
    b = b_for("fcfs_sjf_srtf", "Teach me SJF CPU scheduling", "how is the job linked to the binary search tree?",
              tree_cands)
    assert b and b.startswith("bst_"), b
    # Board on removing recursion with a stack; "call" is the only word that isn't topic A's
    assert b_for("recursion_with_explicit_stack", "Teach me how to remove recursion with an explicit stack",
                 "how does recursion connect to the call stack?",
                 {"skills": ["stack_operations"], "near": ["stack_implementations"]}) == "recursion_call_stack"
    # every word the student typed is topic A's own: no guess, Plux asks which topic they mean
    assert b_for("recursion_call_stack", "How does recursion use the call stack?",
                 "how does recursion connect to the call stack?", {"skills": ["stack_operations"], "near": []}) is None


def test_the_trace_shows_every_model_call_and_tool_in_full_and_no_keys(demo, monkeypatch):
    from prototype.api.plux import agent

    secret = "sk-demo-test-0123456789abcdef"
    monkeypatch.setenv("LLM_API_KEY", secret)
    # the real (fake-mode) door: the agent's call is logged with its system prompt, messages and text
    out = demo.post("/demo/board/turn", json={"text": f"Teach me BST search and insert {secret}"}).json()
    tr = out["trace"]
    assert set(tr) >= {"model_calls", "tools", "ground", "scene"}
    call = next(c for c in tr["model_calls"] if c["type"] == "turn")
    assert call["system"] and (call["messages"] or call["user"]) and call["text"]
    assert tr["ground"]["query"] and "passages" in tr["ground"] and "skills" in tr["ground"]
    assert secret not in json.dumps(tr)

    # the agent's search: exact args and the full result, each passage with its note id and text
    monkeypatch.setattr(agent, "_default_model", lambda lane: Script(
        {"tool": "search_notes", "args": {"query": "binary search tree insert"}, "id": "c1"}))
    out = demo.post("/demo/board/turn", json={"text": "Teach me binary search trees"}).json()
    t = out["trace"]["tools"][0]
    assert t["name"] == "search_notes" and t["args"]["query"] == "binary search tree insert"
    notes = t["result"].get("notes")
    assert notes is not None and all(n.get("id") for n in notes)
    if notes:
        assert all("text" in n for n in notes)
        # the scene writer got the notes the agent read, not ground()'s, and the trace says so
        given = out["trace"]["scene"]["notes_given"]
        assert given and {g["id"] for g in given} <= {n["id"] for n in notes}
        assert all(g["from"].startswith("agent") for g in given)
    page = demo.get("/demo/board").text
    assert "Under the hood" in page and "innerHTML" not in page


def test_multi_slide_scene_passes_validation_and_reaches_the_page_with_several_draws(demo):
    from prototype.api import demo_board
    from prototype.api.board.runtime import validate_scene
    from prototype.api.board.stock import stock_scenes

    # the stock lesson: clear + new draw inside placement, ask last on a component still on the board
    payload = demo_board._scene_payload(stock_scenes()["fcfs_sjf_srtf"], "0" * 32)
    cmds = payload["beats"][0]["commands"]
    names = [c["command"] for c in cmds]
    assert names.count("board_clear") >= 3 and names.count("board_draw") >= 2 and names[-1] == "board_ask"
    assert payload["beats"][0]["graded"]
    # the model-written shape
    draft = {"v": 1, "skill_id": "bst_search_insert", "title": "t", "beats": [
        {"name": "placement", "commands": [
            {"command": "board_layout", "template": "single"},
            {"command": "board_draw", "id": "worked", "slot": "main",
             "data": {"component": "tree", "keys": [8, 3, 10, 1, 6], "insert": 7}},
            {"command": "board_clear", "region": "all", "keep": []},
            {"command": "board_write", "id": "steps", "slot": "main", "style": "plain", "content": "7 goes left of 8."},
            {"command": "board_clear", "region": "all", "keep": []},
            {"command": "board_draw", "id": "example", "slot": "main",
             "data": {"component": "tree", "keys": [50, 30, 70, 20, 40], "insert": 45}},
            {"command": "board_ask", "component_id": "example", "ask": "choose"}]},
        {"name": "build", "commands": [{"command": "board_say", "text": "Smaller goes left."}]},
        {"name": "transfer", "commands": [
            {"command": "board_variant", "component_id": "example",
             "data": {"component": "tree", "keys": [20, 12, 30, 25, 40], "insert": 27}},
            {"command": "board_ask", "component_id": "example", "ask": "choose"}]}]}
    compiled = validate_scene(draft, expected_skill="bst_search_insert")
    out = demo_board._scene_payload(compiled, "0" * 32)
    assert sum(c["command"] == "board_draw" for c in out["beats"][0]["commands"]) == 2
    validate_scene(demo_board.EXAMPLE, expected_skill="bst_search_insert")
