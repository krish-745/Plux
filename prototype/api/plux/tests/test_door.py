"""The live door with a stubbed LiteLLM completion: no network. A 429 retries inside the deadline; a hang falls back."""
from __future__ import annotations

from types import SimpleNamespace as NS

from prototype.api.plux.agent import TurnIn, run_turn
from prototype.api.plux.door import LiveModel
from prototype.api.plux.ledger import MemoryLedger


class RateLimitError(Exception):
    pass


class Timeout(Exception):
    pass


def _resp(text=None, tool=None):
    tcs = [NS(id="c1", function=NS(name=tool[0], arguments=tool[1]))] if tool else None
    return NS(choices=[NS(message=NS(content=text, tool_calls=tcs))])


def _env(monkeypatch):
    monkeypatch.setenv("LLM_MODEL", "provider/test-model")
    monkeypatch.delenv("LLM_FAKE", raising=False)


def test_tool_call_then_text(monkeypatch):
    _env(monkeypatch)
    seen = []
    script = [_resp(tool=("show_cards", '{"ids": null, "around": null}')), _resp(text="Here are your cards.")]

    def fake(**kw):
        seen.append(kw)
        return script.pop(0)
    out = run_turn(TurnIn("S001", "show my cards", {"page": {"screen": "today"}}),
                   model=LiveModel("turn", completion_fn=fake), ledger=MemoryLedger(), sleep=lambda s: None)
    assert [c["name"] for c in out.calls] == ["show_cards"] and out.sentences == ["Here are your cards."]
    assert seen[0]["num_retries"] == 0 and seen[0]["parallel_tool_calls"] is False
    assert {t["function"]["name"] for t in seen[0]["tools"]} == set(out.offered)
    assert seen[1]["messages"][-1]["role"] == "tool"


def test_429_once_then_fine(monkeypatch):
    _env(monkeypatch)
    calls = iter([RateLimitError("slow down"), _resp(text="Arrays store items side by side.")])

    def fake(**kw):
        x = next(calls)
        if isinstance(x, Exception):
            raise x
        return x
    out = run_turn(TurnIn("S001", "explain arrays"), model=LiveModel("turn", completion_fn=fake),
                   ledger=MemoryLedger(), sleep=lambda s: None)
    assert not out.fallback_used and out.sentences == ["Arrays store items side by side."]


def test_timeout_falls_back_without_error_text(monkeypatch):
    _env(monkeypatch)

    def fake(**kw):
        raise Timeout("first chunk missed")
    out = run_turn(TurnIn("S001", "what next"), model=LiveModel("turn", completion_fn=fake), ledger=MemoryLedger(),
                   sleep=lambda s: None)
    assert out.fallback_used and "Timeout" not in " ".join(out.sentences)


def test_no_model_set_falls_back(monkeypatch):
    monkeypatch.delenv("LLM_MODEL", raising=False)
    monkeypatch.delenv("LLM_FAKE", raising=False)
    out = run_turn(TurnIn("S001", "what next"), model=LiveModel("turn", completion_fn=lambda **k: 1 / 0),
                   ledger=MemoryLedger(), sleep=lambda s: None)
    assert out.fallback_used and out.sentences
