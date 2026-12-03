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


CASES = [
    ("plain", {"text": "What is a derivative?"}),
    ("practice", {"text": "I don't get this step", "page": {"screen": "practice", "topic": "T1"}}),
    ("btw", {"text": "/btw what does that word mean?"}),
    ("roleplay_start", {"text": "let's role play an interview"}),
    ("roleplay_end", {"text": "/end"}),
    ("plan_change", {"text": "move my exam to next month and cut Sundays"}),
]


def _events(raw):
    out = []
    for block in raw.strip().split("\n\n"):
        event = next((l[7:] for l in block.splitlines() if l.startswith("event: ")), None)
        data = next((l[6:] for l in block.splitlines() if l.startswith("data: ")), None)
        if event:
            out.append((event, json.loads(data)))
    return out


def test_cutover_real_agent_shapes_match_the_professor(client, monkeypatch):
    sid = _sid(client)
    for name, extra in CASES:
        body = {"student_id": sid, **extra}
        monkeypatch.delenv("PLUX_CUTOVER", raising=False)
        old = client.post("/api/professor/turn", json=body)
        monkeypatch.setenv("PLUX_CUTOVER", "1")
        new = client.post("/api/professor/turn", json=body)
        assert new.status_code == 200, name
        reply = new.json()
        assert WEB_KEYS <= reply.keys(), name
        assert isinstance(reply["text"], str) and isinstance(reply["actions"], list), name
        if old.status_code == 200:
            assert set(old.json()) <= set(reply), name  # every key the Professor sends, the agent path sends too
        ev = _events(client.post("/api/professor/turn/stream", json=body).text)
        assert ev[0][0] == "ack" and ev[-1][0] == "final" and WEB_KEYS <= ev[-1][1].keys(), name


def test_cutover_off_the_record_still_works(client, monkeypatch):
    monkeypatch.setenv("PLUX_CUTOVER", "1")
    r = client.post("/api/professor/turn", json={"student_id": _sid(client), "text": "hi", "off_record": True})
    assert r.status_code == 200 and "off_record_id" in r.json()


def test_cutover_agent_failure_is_a_reply_not_an_error(client, monkeypatch):
    import prototype.api.main as main

    def boom(*a, **k):
        raise RuntimeError("x")

    monkeypatch.setenv("PLUX_CUTOVER", "1")
    monkeypatch.setattr(main, "run_turn", boom)
    r = client.post("/api/professor/turn", json={"student_id": _sid(client), "text": "hello"})
    assert r.status_code == 200 and r.json()["fallback"] is True and WEB_KEYS <= r.json().keys()
