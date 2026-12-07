"""6 Dec: the main chat searches the notes before the model (the fast pass, 04c §1 / 04h §4), and a reply that cites no
note gets a deeper pass that must search first (forced), runs read-only, and replaces the stored reply only when it
cites a note.

No model, key, network or database: a scripted model stands in, the embedding and the notes search are stubbed, and
agent_context.gather is stubbed so no turn reads a record.

    LLM_STORE=sqlite LLM_FAKE=1 LLM_API_KEY= DATABASE_URL= PYTHONPATH=. python -m pytest prototype/api/plux/tests/test_presearch.py -q
"""
from __future__ import annotations

import json
import time

import pytest

from prototype.api import context, retrieval_port, vectors
from prototype.api.plux import agent, agent_context, chat_store, door, roleplay, router, tools
from prototype.api.plux.agent import TurnIn, run_turn
from prototype.api.plux.ledger import MemoryLedger

NOTE = {"id": "n_rec", "text": "Recursion: a function that calls itself on a smaller input, with a base case.",
        "sources": [{"label": "DSA notes p.12"}]}


@pytest.fixture
def agent_on(monkeypatch):
    monkeypatch.setenv("PLUX_AGENT_TOOLS", "1")
    monkeypatch.setattr(roleplay, "STORE", roleplay.Store())
    monkeypatch.setattr(agent_context, "gather", lambda sid, text, page, mem, instr, **k: context.Inputs(
        memory_lines=list(mem), page=page, message=text, instruction=instr))
    monkeypatch.setattr(tools, "_profile", lambda sid: {})


def stub_search(monkeypatch, notes=(NOTE,), vector=True, delay=0.0):
    seen = {"embeds": [], "searches": []}

    def embed(sid, text):
        seen["embeds"].append(text)
        return ([0.1, 0.2], "hybrid") if vector else (None, "fts_off")

    def passages(student, text, k, *, qvec=None, off_record=False, **kw):
        time.sleep(delay)
        seen["searches"].append((text, qvec))
        return [dict(n) for n in notes]

    monkeypatch.setattr(vectors, "message_vector", embed)
    monkeypatch.setattr(retrieval_port, "passages", passages)
    return seen


class Script:
    """Returns its steps in order; records what it was shown and any forced tool."""

    def __init__(self, *steps):
        self.steps, self.seen, self.forced = list(steps), [], []

    def next(self, offered, messages=None, force=None):
        self.seen.append((sorted(offered), json.loads(json.dumps(messages))))
        self.forced.append(force)
        return self.steps.pop(0)


def turn(text="explain recursion", **kw):
    return TurnIn(student_id="U9", text=text, context={"page": {"screen": "today"}}, **kw)


# -- the fast pass ---------------------------------------------------------------------------------------------------
def test_notes_reach_the_model_before_round_one_and_cites_flow(agent_on, monkeypatch):
    stub_search(monkeypatch)
    m = Script({"text": "Recursion is a function calling itself on a smaller input [n_rec]."})
    out = run_turn(turn(), model=m, ledger=MemoryLedger())
    assert len(m.seen) == 1  # one model call: no extra round for the search
    msgs = m.seen[0][1]
    assert msgs[-2]["tool_calls"][0]["function"]["name"] == "search_notes"
    assert "n_rec" in msgs[-1]["content"] and msgs[-1]["role"] == "tool"
    assert out.cites == ["n_rec"] and out.sources == NOTE["sources"]
    assert not out.deeper and not out.fallback_used


def test_an_uncited_reply_is_kept_and_asks_for_a_deeper_pass(agent_on, monkeypatch):
    stub_search(monkeypatch)
    out = run_turn(turn(), model=Script({"text": "Recursion is when a function calls itself."}),
                   ledger=MemoryLedger())
    assert out.sentences == ["Recursion is when a function calls itself."]  # never a canned line
    assert out.deeper and {"validator": "citation_main", "sentence": "main answer cited no note"} in out.blocked


def test_a_talk_turn_asks_for_a_deeper_pass_too_but_a_role_play_never_does(agent_on, monkeypatch):
    from prototype.api.plux import agent as agent_mod

    stub_search(monkeypatch)
    talk = TurnIn(student_id="U9", text="explain recursion", context={"page": {"screen": "talk"}})
    out = run_turn(talk, model=Script({"text": "Recursion is when a function calls itself."}), ledger=MemoryLedger())
    assert out.deeper  # voice on the Talk screen searches deeper too (6 Dec)
    tc = type("TC", (), {"staged": []})()
    assert not agent_mod._wants_deeper(out, tc, "roleplay", "explain recursion")


def test_word_match_notes_are_withheld_but_still_ask_for_a_deeper_pass(agent_on, monkeypatch):
    seen = stub_search(monkeypatch, vector=False)
    m = Script({"text": "Recursion is when a function calls itself."})
    out = run_turn(turn(), model=m, ledger=MemoryLedger())
    assert seen["searches"][0][1] is False  # words only
    assert all(msg.get("role") != "tool" for msg in m.seen[0][1])  # no floor, so not handed over
    assert out.deeper


def test_a_record_question_with_no_notes_gets_nothing_and_no_deeper_pass(agent_on, monkeypatch):
    stub_search(monkeypatch, notes=())
    m = Script({"text": "That isn't on your record yet."})
    out = run_turn(turn("what's my CGPA?"), model=m, ledger=MemoryLedger())
    assert all(msg.get("role") != "tool" for msg in m.seen[0][1])
    assert not out.deeper and not out.blocked


def test_a_slow_search_is_left_behind(agent_on, monkeypatch):
    stub_search(monkeypatch, delay=0.5)
    monkeypatch.setenv("PRESEARCH_WAIT_S", "0.05")
    m = Script({"text": "Recursion is when a function calls itself."})
    started = time.monotonic()
    out = run_turn(turn(), model=m, ledger=MemoryLedger())
    assert time.monotonic() - started < 0.45
    assert all(msg.get("role") != "tool" for msg in m.seen[0][1])
    assert not out.fallback_used and out.deeper  # an uncited teaching answer: the deeper pass may still help


def test_an_acknowledgement_or_the_flag_off_skips_the_search(agent_on, monkeypatch):
    seen = stub_search(monkeypatch)
    run_turn(turn("thanks!"), model=Script({"text": "Any time."}), ledger=MemoryLedger())
    monkeypatch.setenv("PLUX_PRESEARCH", "0")
    run_turn(turn(), model=Script({"text": "Recursion is a function calling itself."}), ledger=MemoryLedger())
    assert seen["searches"] == []


def test_a_follow_up_searches_with_the_last_reply(monkeypatch):
    monkeypatch.setattr(chat_store, "last_reply", lambda tid: "A binary search tree keeps smaller keys on the left.")
    seen = stub_search(monkeypatch)
    agent._presearch("U9", "explain that again", "t1")
    assert seen["searches"][0][0].startswith("explain that again A binary search tree")
    agent._presearch("U9", "what is a heap", "t1")
    assert seen["searches"][1][0] == "what is a heap"
    agent._presearch("U9", "explain recursion", "t1")  # a topic of its own: not a follow-up
    assert seen["searches"][2][0] == "explain recursion"


def test_only_a_topic_free_follow_up_refers_back():
    for t in ("explain that again", "why?", "give me another example", "can you explain it simpler"):
        assert agent._refers_back(t), t
    for t in ("explain recursion", "why is quicksort fast", "another example of a heap", "what is a heap"):
        assert not agent._refers_back(t), t


@pytest.mark.parametrize("text", ["what's my CGPA?", "what's my plan on Tuesday", "when is my exam"])
def test_a_record_question_never_asks_for_a_deeper_pass(agent_on, monkeypatch, text):
    stub_search(monkeypatch)  # notes pass the floor anyway: the gate, not retrieval, must stop it
    out = run_turn(turn(text), model=Script({"text": "That's on your Plan page."}), ledger=MemoryLedger())
    assert not out.deeper


def test_a_turn_that_ran_another_tool_never_asks_for_a_deeper_pass(agent_on, monkeypatch):
    stub_search(monkeypatch)
    m = Script({"tool": "show_cards", "args": {"ids": None, "around": None}, "id": "c1"},
               {"text": "Recursion is up next."})
    monkeypatch.setattr(tools, "_RUN", {**tools._RUN, "show_cards": lambda a, c: {"cards": []}})
    out = run_turn(turn("explain recursion"), model=m, ledger=MemoryLedger())
    assert not out.deeper


# -- the deeper pass -------------------------------------------------------------------------------------------------
def test_the_deeper_pass_searches_first_read_only_and_improves(agent_on, monkeypatch):
    seen = stub_search(monkeypatch)
    m = Script({"tool": "search_notes", "args": {"query": "recursion base case", "card": None, "where": None},
                "id": "c1"},
               {"text": "Recursion solves a problem by solving a smaller copy of it [n_rec]."})
    out = run_turn(turn(deep=True), model=m, ledger=MemoryLedger())
    assert m.forced == ["search_notes", None]
    assert set(m.seen[0][0]) <= agent.DEEP_TOOLS and "remember" not in m.seen[0][0]
    assert seen["searches"][0][0] == "recursion base case"  # the model's own words; no fast pass on a deep turn
    assert out.improved and out.cites == ["n_rec"] and not out.deeper


def test_a_deeper_pass_that_cites_nothing_does_not_improve(agent_on, monkeypatch):
    stub_search(monkeypatch)
    m = Script({"tool": "search_notes", "args": {"query": "recursion", "card": None, "where": None}, "id": "c1"},
               {"text": "The notes don't cover it."})
    out = run_turn(turn(deep=True), model=m, ledger=MemoryLedger())
    assert not out.improved and not out.deeper


def test_the_door_forces_the_tool_only_when_asked():
    class Door:
        def __init__(self):
            self.kw = []

        def complete_tools(self, **kw):
            self.kw.append(kw)
            return type("R", (), {"ok": True, "text": "hi"})(), []

    d = Door()
    m = door.DoorModel("turn", d)
    m.next(["search_notes", "recall"], [])
    m.next(["search_notes", "recall"], [], force="search_notes")
    assert "tool_choice" not in d.kw[0]
    assert d.kw[1]["tool_choice"] == {"type": "function", "function": {"name": "search_notes"}}


# -- the route -------------------------------------------------------------------------------------------------------
def _run_route(monkeypatch, out, *, stop_early=False):
    revised = []
    monkeypatch.setattr(router, "run_turn", lambda inp: out)
    monkeypatch.setattr(chat_store, "thread_for", lambda sid, tid: {"id": "t1"})
    monkeypatch.setattr(chat_store, "record", lambda *a, **k: None)
    monkeypatch.setattr(chat_store, "revise", lambda tid, turn_id, reply, **k: revised.append((tid, turn_id, reply)))
    gen = router.events(router.TurnBody(student_id="U9", text="explain recursion", deeper_of="first1"))
    events = []
    for line in gen:
        events.append(json.loads(line[len("data: "):]))
        if stop_early and events[-1]["type"] == "done":
            gen.close()  # the student tapped Stop: the stream closes before the generator resumes
            break
    return events, revised


def test_the_route_replaces_the_stored_reply_only_after_the_student_has_it(monkeypatch):
    out = agent.TurnOut(turn_id="deep1", lane="main", offered=[], sentences=["Better [n_rec]."], cites=["n_rec"],
                        sources=NOTE["sources"], improved=True)
    events, revised = _run_route(monkeypatch, out)
    assert events[0]["line"] == "Searching your notes"
    assert events[-1]["type"] == "done" and events[-1]["improved"] is True
    assert revised == [("t1", "first1", "Better [n_rec].")]
    events, revised = _run_route(monkeypatch, out, stop_early=True)
    assert revised == []


def test_the_route_sends_no_words_when_the_deeper_pass_did_not_improve(monkeypatch):
    out = agent.TurnOut(turn_id="deep1", lane="main", offered=[], sentences=["Nothing new."])
    events, revised = _run_route(monkeypatch, out)
    assert [e["type"] for e in events] == ["status", "done"] and events[-1]["improved"] is False
    assert revised == []


def test_a_spoken_deeper_pass_speaks_only_its_better_answer(monkeypatch):
    from prototype.api.speech import spoken

    store = {}
    monkeypatch.setattr(spoken, "put", lambda ref, sid, say, lang=None: store.setdefault(ref, (sid, say)) and ref)
    monkeypatch.setattr(router, "run_turn", lambda inp: out)
    monkeypatch.setattr(chat_store, "thread_for", lambda sid, tid: {"id": "t1"})
    monkeypatch.setattr(chat_store, "revise", lambda *a, **k: None)

    def run():
        body = router.TurnBody(student_id="U9", text="explain recursion", deeper_of="first1", voice=True, mode="ptt")
        return [json.loads(l[len("data: "):]) for l in router.events(body)]

    out = agent.TurnOut(turn_id="deep1", lane="main", offered=[], sentences=["Better [n_rec]."], cites=["n_rec"],
                        sources=NOTE["sources"], improved=True)
    ev = run()
    says = [e for e in ev if e["type"] == "say"]
    assert "reflex" not in [e["type"] for e in ev]  # Plux already spoke the first answer
    assert says and all(s["ref"].startswith("turn:pfirst1d:") and store[s["ref"]][0] == "U9" for s in says)
    out = agent.TurnOut(turn_id="deep1", lane="main", offered=[], sentences=["Nothing new."])
    assert [e["type"] for e in run()] == ["status", "done"]
