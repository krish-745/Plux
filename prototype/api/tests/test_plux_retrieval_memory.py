"""T228 on the Plux HTTP route, with scripted tools and the fake model door."""
from __future__ import annotations

import json

import pytest

from evals.privacy.run import COUNTERS, _named, row_counts, scan
from prototype.api import engine, jobs, memory_store, retrieval_port, retrieve, vectors
from prototype.api.plux import agent, lanes, roleplay
from prototype.api.plux.ledger import DEFAULT


@pytest.fixture(autouse=True)
def agent_on(monkeypatch):
    monkeypatch.setenv(lanes.AGENT_FLAG, "1")


def _student():
    return next(iter(engine.world().student_ids))


def _turn(client, sid, text, **body):
    response = client.post("/api/plux/turn", json={"student_id": sid, "text": text, **body})
    assert response.status_code == 200
    return [json.loads(line[6:]) for line in response.text.splitlines() if line.startswith("data: ")]


def _script(monkeypatch, *steps, reply="Here's what I found."):
    calls = iter([*({"tool": name, "args": args} for name, args in steps), {"text": reply}])

    class Model:
        def next(self, offered, messages):
            return next(calls)

    monkeypatch.setattr(agent, "_default_model", lambda lane: Model())


def _result(events):
    assert not events[-1]["fallback"], events
    return next(e["result"] for e in events if e["type"] == "tool")


@pytest.mark.parametrize("qvec", [None, [0.5]])
def test_plux_cites_the_scoped_port_result(client, monkeypatch, qvec):
    sid = _student()
    profile = {"programme": "me", "goal_id": "GOAL_SDE"}
    monkeypatch.setattr(engine.world(), "profile", lambda who: profile if who == sid else None)
    query = "How does a heap work?"
    source = {"kind": "note", "label": "Course notes p. 7", "pages": [7], "url": None, "recorded": True}
    passage = {"id": "n_heap", "note_id": "n_heap", "text": "The root is the smallest element in a min-heap.",
               "pages": [7], "rank": 1.0, "graph": "cs", "sources": [source]}
    unused = {**passage, "id": "n_unused", "sources": [{**source, "label": "Course notes p. 8", "pages": [8]}]}
    embedded, searched = [], []

    def embed(who, text):
        embedded.append((who, text))
        return qvec, "hybrid" if qvec else "fts_off"

    def passages(student, text, k, *, qvec=None, off_record=False):
        assert not off_record
        searched.append((retrieve.graphs_for(student), text, qvec))
        return [passage, unused]

    monkeypatch.setattr(vectors, "message_vector", embed)
    monkeypatch.setattr(retrieval_port, "passages", passages)
    args = {"query": query, "card": None}
    _script(monkeypatch, ("search_notes", args), ("search_notes", args), reply="The root is smallest [n_heap].")
    events = _turn(client, sid, f"/btw {query}")
    assert _result(events)["notes"] == [passage, unused]
    assert searched == [(["me", "cs"], query, qvec)] * 2
    assert embedded == [(sid, query)]
    assert events[-1]["cites"] == ["n_heap"] and events[-1]["sources"] == [source]


def _remember(client, monkeypatch, sid, word, body):
    fact = {"type": "about", "name": f"{word}-library", "description": body, "body": body}
    _script(monkeypatch, ("remember", fact))
    return _result(_turn(client, sid, f"Remember that {body}"))


def test_plux_forget_removes_all_stored_copies(client, monkeypatch):
    sid = _student()
    word = "penthrowick"
    old = _remember(client, monkeypatch, sid, word, f"I revise at {word} library on Mondays.")
    new = _remember(client, monkeypatch, sid, word, f"I revise at {word} library on Tuesdays.")
    assert old["id"] != new["id"]
    assert scan(word)["public.p1_memory"] == 2
    assert word not in json.dumps(DEFAULT.rows).lower()

    _script(monkeypatch, ("recall", {"ids": None, "query": word}))
    assert word in _result(_turn(client, sid, "Where do I revise?"))["memories"][0]["body"]

    _script(monkeypatch, ("forget", {"id": new["id"]}))
    assert _result(_turn(client, sid, "Forget my library memory."))["forgotten"] == new["id"]
    jobs.run_pending()
    assert scan(word) == {}
    assert word not in json.dumps(DEFAULT.rows).lower()

    _script(monkeypatch, ("recall", {"ids": [old["id"], new["id"]]}))
    assert _result(_turn(client, sid, "Where do I revise?"))["memories"] == []
    assert _remember(client, monkeypatch, sid, word, f"I revise at {word} library.")["error"] == "refused"
    assert scan(word) == {}


def test_plux_remember_uses_the_shared_health_gate(client, monkeypatch):
    sid = _student()
    got = _remember(client, monkeypatch, sid, "sleepcanary", "I only sleep three hours a night.")
    assert got["error"] == "refused"
    assert not any(r["name"] == "sleepcanary-library" for r in memory_store.rows(sid))


def test_plux_off_record_writes_only_anonymous_counters(client, monkeypatch):
    sid = _student()
    word = "murkwarren"
    monkeypatch.setattr(roleplay, "STORE", roleplay.Store())
    jobs.run_pending()
    named, rows, ledger_rows = _named(sid), row_counts(), len(DEFAULT.rows)
    with monkeypatch.context() as patch:
        _script(patch, ("remember", {"type": "about", "name": word, "description": word}))
        refused = _turn(client, sid, f"Remember {word}", off_record=True, lane="side")
        assert _result(refused)["error"] == "not_found"
        assert refused[-1]["lane"] == "offrecord"
    # Exercise the real fake-model door too, so the scan covers its call log and cache.
    reply = _turn(client, sid, f"Explain {word}.", off_record=True, lane="side")
    assert reply[-1]["lane"] == "offrecord" and not reply[-1]["fallback"]
    assert any(e["type"] == "text" for e in reply)
    assert not any(e["type"] == "tool" for e in reply)
    assert _named(sid) == named
    after = row_counts()
    assert after["llm.llm_calls"] > rows["llm.llm_calls"]
    assert {k: v for k, v in after.items() if k not in COUNTERS} == {
        k: v for k, v in rows.items() if k not in COUNTERS}
    assert len(DEFAULT.rows) == ledger_rows and scan(word) == {}


def test_plux_off_record_note_search_embeds_and_records_nothing(client, monkeypatch):
    """T120-ALIGN: the agent offers no tool off the record (lanes), so this is the second guard: an off-the-record
    search_notes runs the real ground() path with no embedding of the student's words and no retrieval event (a
    word-only search records a "no_vector" fallback event whenever it may record)."""
    from prototype.api.plux import tools

    sid = _student()
    monkeypatch.setattr(vectors, "message_vector",
                        lambda *a: (_ for _ in ()).throw(AssertionError("off the record embeds nothing")))
    query = "How does a heap work?"
    jobs.run_pending()
    rows = row_counts()
    got = tools.run("search_notes", {"query": query, "card": None}, tools.Ctx(sid, "offrecord", False, {}, [], text=query))
    assert "notes" in got
    after = row_counts()
    counters = (*COUNTERS, "public.p1_degraded")  # degraded: reason codes only, never student text (degraded.py)
    assert {k: v for k, v in after.items() if k not in counters} == {
        k: v for k, v in rows.items() if k not in counters}

    tools.run("search_notes", {"query": query, "card": None}, tools.Ctx(sid, "main", False, {}, [], text="other words"))
    assert any(row_counts()[k] > after[k] for k in after if "retrieval_events" in k)  # the check can fail
