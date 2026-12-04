"""T201, G-3, on the test database: Plux's one agent reads the base's context blocks through the real
`context.gather`, on a stand-in thread that opens no `p1_threads` row, and stays inside E4's 50K."""

from __future__ import annotations

import json

import pytest

from prototype.api import context, db
from prototype.api.plux import agent_context, lanes, prompt


@pytest.fixture(autouse=True)
def _db(client):
    yield


def _threads() -> int:
    with db.cursor() as cur:
        cur.execute("SELECT count(*) AS n FROM p1_threads")
        return cur.fetchone()["n"]


def test_the_real_gather_feeds_the_agent_call(client, monkeypatch):
    monkeypatch.setenv(lanes.AGENT_FLAG, "1")
    sid = client.get("/api/students").json()[0]["id"]
    before = _threads()
    inp = agent_context.gather(sid, "what should I do next", {"screen": "today"}, ["- goal: be an SDE"], "")
    assert inp.card and inp.plan, "gather read no card or plan"
    assert inp.memory_lines == ["- goal: be an SDE"]  # Plux's ledger index, not the base's frozen one
    system = prompt.system_prompt("main", agent=True)
    offered = sorted(lanes.agent_offered("main"))
    msgs, about = agent_context.messages(sid, "what should I do next", {"screen": "today"},
                                         ["Student: hi", "You: Hello."], ["- goal: be an SDE"], system, offered)
    assert about["gathered"] is True and about["total_tokens"] <= about["cap"] == 50_000
    assert about["sections"]["S2"] > 0 and about["sections"]["V"] > 0
    assert (about["blocks"]["3b"] > 0) == bool(inp.session_goal)
    assert msgs[0]["content"].startswith(prompt.AGENT_RULES) and context.S0 not in msgs[0]["content"]
    assert json.loads(msgs[-1]["content"])["plan"]
    assert _threads() == before  # the stand-in thread wrote no row


def test_a_refer_back_reaches_block_6_through_the_agent(client, monkeypatch):
    sid = client.get("/api/students").json()[0]["id"]
    monkeypatch.setattr(context, "recall", lambda s, t, m, k=4: [{"day": "day 2", "who": "you", "text": "graphs"}]
                        if s == sid else [])
    inp = agent_context.gather(sid, "what did you say earlier about graphs", {"screen": "today"}, [], "")
    assert inp.recalled and inp.recalled[0]["text"] == "graphs"
