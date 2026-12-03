"""PRD v2 MDL-01 / K9: the start-up probe checks structured output and tools, and a model that won't call tools
turns the tool loop off, whatever LiteLLM's map claims."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from prototype.api import llm as L
from prototype.api.modeldoor import capabilities as caps

MODEL = "openrouter/openai/gpt-5.4-mini"  # the map says tools (test_part4_rules)


class _Door:
    def __init__(self, tools: bool, schema: bool) -> None:
        self.tools, self.schema, self.tool_calls = tools, schema, 0

    def _r(self, text="ready"):
        return SimpleNamespace(ok=True, text=text, model=MODEL, finish_reason="stop", effort="low", fake=False,
                               error=None, reasoning_tokens=12)

    def complete_text(self, **k):
        return self._r()

    def complete_json(self, **k):
        return self._r(), ({"word": "ready"} if self.schema else None)

    def complete_tools(self, **k):
        self.tool_calls += 1
        return self._r(""), ([{"name": "ping", "arguments": {"word": "ready"}}] if self.tools else [])


@pytest.fixture(autouse=True)
def _clean():
    caps._probed.clear()
    yield
    caps._probed.clear()


def _probe(door):
    p = L.P1LLM.__new__(L.P1LLM)
    p.door = door
    return p.preflight()


def test_a_model_that_calls_tools_keeps_the_loop():
    out = _probe(_Door(tools=True, schema=True))
    assert out["ok"] and out["tools"]["ok"] and out["json"]["ok"]
    assert caps.capabilities(MODEL)["tools"] is True


def test_a_model_that_never_calls_tools_turns_the_loop_off():
    door = _Door(tools=False, schema=True)
    out = _probe(door)
    assert out["ok"] and not out["tools"]["ok"]
    assert door.tool_calls == 2  # one retry before giving up
    c = caps.capabilities(MODEL)
    assert c["tools"] is False and c["probed"] == {"schema": True, "tools": False}


def test_the_probe_only_takes_a_capability_away():
    caps.record_probe("openrouter/some/unknown-model", {"tools": True, "schema": True})
    assert caps.capabilities("openrouter/some/unknown-model")["tools"] is False  # the map doesn't know it
