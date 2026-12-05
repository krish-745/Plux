"""6 Dec: Plux reads the student's own Notebook (recall where=notebook + a small context layer), in code."""

import json

import pytest

from prototype.api import context, notebook
from prototype.api.plux import notebook_port, tools


@pytest.fixture
def two(client):
    from prototype.api.engine import world

    a, b = world().student_ids[:2]
    return a, b


def _save(client, sid, text, skill="heapify", **kw):
    r = client.post(f"/api/students/{sid}/notebook",
                    json={"kind": "own words", "author": "student", "skill_id": skill,
                          "content": {"text": text}, **kw})
    assert r.status_code == 200, r.text
    return r.json()


@pytest.fixture(autouse=True)
def _wired():
    notebook_port.register(notebook.agent_search, notebook.agent_context)


def _recall(sid, query, page=None, card=None, lane="main"):
    ctx = tools.Ctx(sid, lane, False, page or {}, [])
    return tools.run("search_notes", {"query": query, "card": card, "where": "notebook"}, ctx)


def test_recall_returns_only_this_students_latest_blocks_and_not_deleted(client, two):
    a, b = two
    first = _save(client, a, "heapify goes bottom-up in a binary heap")
    _save(client, a, "heapify goes bottom-up, O(n) overall", block_id=first["block_id"])
    gone = _save(client, a, "heapify deleted scratch")
    _save(client, b, "heapify secret note of another student")
    assert client.delete(f"/api/students/{a}/notebook/{gone['block_id']}").status_code == 200

    out = _recall(a, "heapify")
    texts = [f["text"] for f in out["found"]]
    assert texts == ["heapify goes bottom-up, O(n) overall"]  # latest version only; no deleted, no other student
    f = out["found"][0]
    assert f["block_id"] == first["block_id"] and f["cite"] == "your notebook" and f["skill_id"] == "heapify"
    assert "never evidence" in out["note"]
    assert [x["text"] for x in _recall(b, "heapify")["found"]] == ["heapify secret note of another student"]


def test_recall_stays_out_of_mocks_and_open_questions(client, two):
    a, _ = two
    _save(client, a, "heapify trick")
    for page in ({"screen": "mock"}, {"screen": "arena"}, {"screen": "practise", "item_id": "q1"},
                 {"screen": "talk", "modality_session": "abc", "kind": "M3"}):
        out = _recall(a, "heapify", page=page)
        assert out["found"] == [] and "not available" in out["note"]
    assert notebook.agent_context(a, {"screen": "mock"}) == {}
    assert notebook.agent_context(a, {"screen": "practise", "question_open": True}) == {}
    assert _recall(a, "heapify", page={"screen": "today"})["found"]
    assert _recall(a, "heapify", card="other_skill")["found"] == []
    assert _recall(a, "heapify", card="heapify")["found"]


def test_context_layer_is_small_and_lands_in_the_turn_under_budget(client, two):
    a, _ = two
    for i in range(30):
        _save(client, a, f"note {i} " + "word " * 80, skill=f"skill{i % 9}")
    layer = notebook.agent_context(a, {"screen": "today", "topic": "skill3"})
    assert layer["blocks_total"] >= 30 and len(layer["for_this_page"]) <= notebook.AGENT_CONTEXT_BLOCKS
    assert all(b["skill_id"] == "skill3" for b in layer["for_this_page"])
    assert len(json.dumps(layer)) < 2500
    from prototype.api.plux import agent_context

    live, about = agent_context.messages(a, "hi", {"screen": "talk"}, [], [], "sys", [])  # the live path
    assert about["gathered"] and "your_notebook" in live[-1]["content"]
    quiet, _ = agent_context.messages(a, "hi", {"screen": "arena"}, [], [], "sys", [])
    assert "your_notebook" not in quiet[-1]["content"]
    msgs, about = context.build(context.Inputs(message="hi", notebook=layer), target=8000)
    v = json.loads(msgs[-1]["content"].split("\n\n")[-1])
    assert "your_notebook" in v
    assert context.est(context._dumps(v["your_notebook"])) <= context.CAPS["notebook"] + 20
    msgs, _ = context.build(context.Inputs(message="hi", notebook=layer), target=8000, min_level=3)
    assert "your_notebook" not in json.loads(msgs[-1]["content"].split("\n\n")[-1])  # shed first under pressure


def test_forget_everything_stops_plux_reading_but_keeps_the_notes(client, two):
    a, _ = two
    _save(client, a, "heapify old note")
    assert client.post(f"/api/students/{a}/memory/forget-all").status_code == 200
    assert len(client.get(f"/api/students/{a}/notebook").json()) >= 1  # kept
    assert _recall(a, "heapify")["found"] == []
    assert notebook.agent_context(a, {"screen": "today"}) == {}
    _save(client, a, "heapify new note after forgetting")
    assert [f["text"] for f in _recall(a, "heapify")["found"]] == ["heapify new note after forgetting"]


def test_no_new_tool_and_the_search_route_still_works(client, two):
    a, _ = two
    assert "search_notebook" not in tools.NAMES  # shares search_notes: no 15th tool
    assert _recall(a, "x", lane="offrecord")["error"] == "refused"
    _save(client, a, "hash tables resize on load factor")
    r = client.get(f"/api/students/{a}/notebook/search", params={"q": "load factor"}).json()["results"]
    assert len(r) == 1 and r[0]["snippet"].startswith("hash tables")
