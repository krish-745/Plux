"""LLM v2 wave 3: Claude-B's step 8 (explain_path) is a read tool, and step 12 (the graph claim matcher) runs on every
model sentence next to the number and leak checks. An unbacked claim ends the reply with 04c §6's line and a button
that asks for the path."""

from __future__ import annotations

from prototype.api.tests.test_no_half_turns import _clear, _Res, _ScriptLLM, _sid, _w


def test_explain_path_is_a_read_tool_with_a_hedged_path(client):
    from prototype.api import tools

    names = {d["function"]["name"] for d in tools.openai_tools(untrusted=True)}
    assert "explain_path" in names  # read only, so it stays on an untrusted turn
    ctx = tools.Ctx(w=_w(), sid=_sid(210))
    out = tools.run(ctx, "explain_path", {"card": "dijkstra", "direction": "forward"})
    assert out["path"] and out["path"][0]["id"] in ("dijkstra", "goal_software_engineer", "goal_ai_engineer",
                                                    "goal_founder", "goal_designer")
    assert out["hedge"] is True  # every edge is unreviewed for now
    assert tools.run(ctx, "explain_path", {"card": "dijkstra", "direction": "back"})["error"] == "gated"
    assert tools.run(ctx, "explain_path", {"card": "no_such_skill", "direction": "forward"})["error"] == "not_found"


class _Says(_ScriptLLM):
    """The loop's answer is a fixed sentence."""

    def __init__(self, text):
        super().__init__("text")
        self.say = text

    def complete_tools(self, *, call_type, messages, tools):
        return _Res(text=self.say), []


def _turn(client, monkeypatch, text):
    from prototype.api import professor

    sid = _sid(211)
    _clear(sid)
    monkeypatch.setattr(professor, "get_llm", lambda: _Says(text))
    monkeypatch.setattr(professor, "tools_on", lambda llm: True)
    return client.post("/api/professor/turn", json={"student_id": sid,
                                                    "text": "if I drop a course can I still graduate on time?"}).json()


def test_a_backwards_prerequisite_claim_ends_with_the_path_offer(client, monkeypatch):
    from prototype.api import professor

    r = _turn(client, monkeypatch, "Dijkstra's algorithm builds on Bellman-Ford and negative edges.")
    assert r["text"] == professor.CLAIM_LINE
    assert any(a.get("label") == "Show me the path" for a in r["actions"])
    assert any(str(b).startswith("claim: ") for b in (r.get("detail") or {}).get("rejected", []) or [""]) or \
        r["source"] == "rules"


def test_a_backed_hedged_claim_passes(client, monkeypatch):
    r = _turn(client, monkeypatch, "Bellman-Ford and negative edges builds on Dijkstra's algorithm.")
    assert r["source"] == "llm" and "Dijkstra" in r["text"]


def test_a_certain_claim_on_an_unreviewed_edge_fails(client, monkeypatch):
    from prototype.api import professor

    r = _turn(client, monkeypatch, "Bellman-Ford and negative edges builds on Dijkstra's algorithm, so you must do "
                                   "that first.")
    assert r["text"] == professor.CLAIM_LINE
