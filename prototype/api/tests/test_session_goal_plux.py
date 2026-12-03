"""B-2d.6: the session goal's check, end to end on the Plux agent path (POST /api/plux/turn, PLUX_AGENT_TOOLS on, fake
model). A proposed goal change is taken only when its skill is in this week's plan and its minutes are inside the
bound (session_goal.check); otherwise the code goal stands. The model is a script that records the messages it was
sent, so the test reads block 3b in the call itself.

The model has no tool for setting a goal (D1: 14 tools); the proposal enters through `page.session_goal_change`
(plux/agent_context.py), the hook a later validator call uses."""

from __future__ import annotations

import json

import pytest

from prototype.api import engine, session_goal
from prototype.api.plux import agent as plux_agent
from prototype.api.plux import agent_context, lanes
from prototype.api.plux.agent import TurnIn, run_turn
from prototype.api.plux.ledger import MemoryLedger


@pytest.fixture(autouse=True)
def _on(client, monkeypatch):
    monkeypatch.delenv(lanes.AGENT_FLAG, raising=False)  # unset = the one agent (D2)
    monkeypatch.delenv(lanes.FLAG, raising=False)
    yield


class Script:
    def __init__(self):
        self.seen: list = []

    def next(self, offered, messages=None):
        self.seen.append(messages)
        return {"text": "Let's start there."}

    def system(self) -> str:
        return self.seen[-1][0]["content"]


def _setup(client):
    w = engine.world()
    sid = client.get("/api/students").json()[0]["id"]
    goal = session_goal.propose(w, sid)
    if goal is None:
        pytest.skip("no next step for this student")
    return w, sid, goal


def _via_route(client, monkeypatch, sid, change) -> tuple[Script, list[dict]]:
    m = Script()
    monkeypatch.setattr(plux_agent, "_default_model", lambda lane: m)
    page = {"screen": "today", "goal": "GOAL_SDE"}
    if change is not None:
        page["session_goal_change"] = change
    r = client.post("/api/plux/turn", json={"student_id": sid, "text": "what should I do next", "page": page})
    assert r.status_code == 200
    events = [json.loads(x[6:]) for x in r.text.splitlines() if x.startswith("data: ")]
    assert events[-1]["type"] == "done" and events[-1]["fallback"] is False
    assert m.seen, "the agent never called the model"
    return m, events


def _goal_line(system: str) -> str:
    return next(x for x in system.splitlines() if x.startswith("Session goal:"))


def test_a_proposed_goal_outside_the_plan_is_refused_on_the_plux_route(client, monkeypatch):
    w, sid, goal = _setup(client)
    outside = next(t for t in w.kg.micro if t not in session_goal.plan_topics(w, sid))
    m, _ = _via_route(client, monkeypatch, sid, {"topic": outside, "minutes": 30})
    line = _goal_line(m.system())
    assert f"`{goal['topic']}`" in line and f"`{outside}`" not in line  # the code goal stands
    assert "session_goal_change" not in m.system()  # the proposal itself is not shown to the model


def test_a_proposed_goal_outside_the_time_bound_is_refused_on_the_plux_route(client, monkeypatch):
    _, sid, goal = _setup(client)
    for minutes in (session_goal.MAX_MINUTES + 1, session_goal.MIN_MINUTES - 1):
        m, _ = _via_route(client, monkeypatch, sid, {"topic": goal["topic"], "minutes": minutes})
        line = _goal_line(m.system())
        assert f"about {goal['minutes']} minutes" in line and f"about {minutes} minutes" not in line


def test_a_proposed_goal_inside_the_plan_and_bound_is_accepted_on_the_plux_route(client, monkeypatch):
    w, sid, goal = _setup(client)
    minutes = 20 if goal["minutes"] != 20 else 25
    m, _ = _via_route(client, monkeypatch, sid, {"topic": goal["topic"], "minutes": minutes})
    assert f"about {minutes} minutes" in _goal_line(m.system())
    others = sorted(session_goal.plan_topics(w, sid) - {goal["topic"]})
    if others:  # another skill that is in this week's plan
        m, _ = _via_route(client, monkeypatch, sid, {"topic": others[0], "minutes": 25})
        assert f"`{others[0]}`" in _goal_line(m.system())


def test_the_turn_reports_the_verdict(client):
    w, sid, goal = _setup(client)
    outside = next(t for t in w.kg.micro if t not in session_goal.plan_topics(w, sid))

    def run(change):
        out = run_turn(TurnIn(student_id=sid, text="what should I do next",
                              context={"page": {"screen": "today", "goal": "GOAL_SDE", "session_goal_change": change}}),
                       model=Script(), ledger=MemoryLedger())
        return out.context["goal_check"]

    bad = run({"topic": outside, "minutes": 30})
    assert bad["accepted"] is False and "not in this week's plan" in bad["why"] and bad["goal"]["topic"] == goal["topic"]
    late = run({"topic": goal["topic"], "minutes": 600})
    assert late["accepted"] is False and "outside" in late["why"]
    good = run({"topic": goal["topic"], "minutes": 20})
    assert good["accepted"] is True and good["why"] is None and good["goal"]["minutes"] == 20


def test_no_proposal_leaves_the_code_goal_and_no_verdict(client, monkeypatch):
    _, sid, goal = _setup(client)
    m, _ = _via_route(client, monkeypatch, sid, None)
    assert f"`{goal['topic']}`" in _goal_line(m.system())
    _, about = agent_context.messages(sid, "hi", {"screen": "today"}, [], [], "sys", [])
    assert "goal_check" not in about
