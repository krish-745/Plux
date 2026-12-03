"""The Professor routes can hand the web contract to Plux behind PLUX_CUTOVER."""

from __future__ import annotations

import json

from prototype.api.plux.agent import TurnOut


WEB_KEYS = {"thread_id", "turn_id", "kind", "intent", "text", "actions", "cites", "sources", "resume", "done"}


def _sid(client):
    return client.get("/api/students").json()[0]["id"]


def _fake(*args, **kwargs):
    return TurnOut(turn_id="agent-turn", lane="side" if kwargs.get("lane") == "side" else "main",
                   offered=[], sentences=["Agent reply."], cites=["N1"], resume_beat="Back to your lesson."
                   if kwargs.get("lane") == "side" else None)


def test_cutover_json_and_stream_keep_the_web_shape(client, monkeypatch):
    import prototype.api.main as main

    monkeypatch.setenv("PLUX_CUTOVER", "1")
    monkeypatch.setattr(main, "run_turn", _fake)
    sid = _sid(client)
    body = {"student_id": sid, "text": "/btw explain this", "client_turn_id": "c1", "thread_id": "thread-1"}
    reply = client.post("/api/professor/turn", json=body).json()
    assert WEB_KEYS <= reply.keys() and reply["done"] is True and reply["source"] == "agent"

    raw = client.post("/api/professor/turn/stream", json=body).text
    events = []
    for block in raw.strip().split("\n\n"):
        event = next((line[7:] for line in block.splitlines() if line.startswith("event: ")), None)
        data = next((line[6:] for line in block.splitlines() if line.startswith("data: ")), None)
        if event:
            events.append((event, json.loads(data)))
    assert [name for name, _ in events][:2] == ["ack", "status"]
    assert events[-1][0] == "final" and WEB_KEYS <= events[-1][1].keys()


def test_cutover_off_uses_professor(client, monkeypatch):
    import prototype.api.main as main

    monkeypatch.delenv("PLUX_CUTOVER", raising=False)
    called = {}

    def professor(*args, **kwargs):
        called["yes"] = True
        return {"kind": "words", "text": "Professor reply.", "intent": "smalltalk", "source": "rules",
                "actions": [], "cites": [], "detail": None}

    monkeypatch.setattr(main.professor, "turn", professor)
    sid = _sid(client)
    reply = client.post("/api/professor/turn", json={"student_id": sid, "text": "hello"}).json()
    assert called["yes"] and reply["source"] == "rules"
