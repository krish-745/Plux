"""Plux through the base's model door, with a stubbed completion: no network. The door retries a 429 itself; a
failure the door gives up on falls back with no error text, and the agent doesn't retry it a second time."""
from __future__ import annotations

from types import SimpleNamespace as NS

import pytest

from prototype.api.config import get_door_settings
from prototype.api.modeldoor import ModelDoor
from prototype.api.modeldoor import door as door_module
from prototype.api.modeldoor.store import Store
from prototype.api.plux.agent import TurnIn, run_turn
from prototype.api.plux.door import DoorModel
from prototype.api.plux.ledger import MemoryLedger


class RateLimitError(Exception):
    pass


class Timeout(Exception):
    pass


def _resp(text=None, tool=None):
    tcs = [NS(id="c1", function=NS(name=tool[0], arguments=tool[1]))] if tool else None
    return NS(choices=[NS(message=NS(content=text, tool_calls=tcs), finish_reason="stop")],
              usage=NS(prompt_tokens=10, completion_tokens=5, completion_tokens_details=None),
              _hidden_params={"response_cost": 0.0})


@pytest.fixture
def door(monkeypatch, tmp_path):
    monkeypatch.setenv("LLM_MODEL", "provider/test-model")
    monkeypatch.setenv("LLM_API_KEY", "test")
    monkeypatch.delenv("LLM_FAKE", raising=False)
    # The scripted completion has no provider capabilities or shared database slots.
    monkeypatch.setattr(door_module, "_check_params", lambda model, kwargs: None)
    monkeypatch.setenv("LLM_CONCURRENCY", "0")
    stores = []

    def make(fake_completion):
        s = Store(tmp_path / "door")
        stores.append(s)
        return ModelDoor(get_door_settings(), s, completion_fn=fake_completion, sleep_fn=lambda s: None)
    yield make
    for s in stores:
        s.close()


def _turn(text, model, ctx=None):
    return run_turn(TurnIn("S001", text, ctx or {}), model=model, ledger=MemoryLedger(), sleep=lambda s: None)


def test_tool_call_then_text(door):
    seen = []
    script = [_resp(tool=("show_cards", '{"ids": null, "around": null}')), _resp(text="Here are your cards.")]

    def fake(**kw):
        seen.append(kw)
        return script.pop(0)
    out = _turn("show my cards", DoorModel("turn", door(fake)), {"page": {"screen": "today"}})
    assert not out.fallback_used
    assert [c["name"] for c in out.calls] == ["show_cards"] and out.sentences == ["Here are your cards."]
    assert seen[0]["parallel_tool_calls"] is False and seen[0]["tool_choice"] == "auto"
    assert {t["function"]["name"] for t in seen[0]["tools"]} == set(out.offered)
    assert seen[1]["messages"][-1]["role"] == "tool"


def test_429_once_then_fine(door):
    calls = iter([RateLimitError("slow down"), _resp(text="Arrays store items side by side.")])

    def fake(**kw):
        x = next(calls)
        if isinstance(x, Exception):
            raise x
        return x
    out = _turn("explain arrays", DoorModel("turn", door(fake)))
    assert not out.fallback_used and out.sentences == ["Arrays store items side by side."]


def test_door_failure_falls_back_once_without_error_text(door):
    n = []

    def fake(**kw):
        n.append(1)
        raise Timeout("first chunk missed")
    out = _turn("what next", DoorModel("turn", door(fake)))
    assert out.fallback_used and "Timeout" not in " ".join(out.sentences)
    assert len(n) <= 1 + get_door_settings().llm_max_retries  # the door's retries only, none stacked by the agent


def test_unregistered_call_type_is_refused():
    with pytest.raises(ValueError):
        DoorModel("not_a_call")


def test_no_model_set_falls_back(monkeypatch):
    for k in ("LLM_MODEL", "LLM_FAKE"):
        monkeypatch.delenv(k, raising=False)
    out = _turn("what next", None)
    assert out.fallback_used and out.sentences
