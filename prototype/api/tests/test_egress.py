"""PS section 5: the only outbound call is the model provider. Real litellm is imported and called; its HTTP
transport is stubbed at litellm.completion, and every socket connection is recorded. The database is local.
A run of start -> answers -> re-plan -> explanation -> dock must connect to nothing else."""

from __future__ import annotations

import json
import socket
from types import SimpleNamespace

ALLOWED = {"127.0.0.1", "localhost", "::1", "db", "voice"}  # Part 5: the voice service on the compose network


def test_full_flow_makes_no_other_network_call(client, monkeypatch):
    import litellm

    from prototype.api import llm as L

    seen: list[str] = []
    real_cc = socket.create_connection
    real_connect = socket.socket.connect

    def cc(addr, *a, **k):
        seen.append(str(addr[0]))
        return real_cc(addr, *a, **k)

    def connect(self, addr):
        if isinstance(addr, tuple):
            seen.append(str(addr[0]))
        return real_connect(self, addr)

    monkeypatch.setattr(socket, "create_connection", cc)
    monkeypatch.setattr(socket.socket, "connect", connect)

    def fake_completion(**kw):
        assert "temperature" not in kw  # Luna doesn't take it (PrototypePlan_v1 4.4)
        assert kw["timeout"] and kw["max_tokens"]
        content = json.dumps({"text": "Keep going with your week.", "cites": []}) if kw.get("response_format") \
            else "Your plan changed after your recent answers."
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=content),
                                                        finish_reason="stop")])

    monkeypatch.setattr(litellm, "completion", fake_completion)
    monkeypatch.setenv("LLM_MODEL", "openrouter/openai/gpt-6-luna")
    monkeypatch.setenv("LLM_API_KEY", "test-key")  # T008: with no key the door sends nothing, so nothing to watch
    monkeypatch.setattr(L, "_llm", None)
    monkeypatch.setattr(L, "_preflight", None)
    assert L.preflight(force=True)["ok"]

    client.post("/api/admin/reset")
    t = client.get("/api/students/S028/today").json()
    b = client.get(f"/api/students/S028/blocks/{t['step']['topic']}").json()
    r = client.post(f"/api/students/S028/blocks/{b['topic']}/answers",
                    json={"answers": [{"item_id": q["item_id"], "response": 0} for q in b["questions"]]}).json()
    client.get(f"/api/students/S028/changes/{r['version']}/explanation")
    client.post("/api/professor/turn", json={"student_id": "S028", "text": "explain Kruskal's algorithm"})
    monkeypatch.setattr(L, "_llm", None)

    others = {h for h in seen if h not in ALLOWED}
    assert not others, f"unexpected outbound hosts: {others}"
