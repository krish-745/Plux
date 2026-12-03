"""The model door (ported from 6.1-integration professor/tests/test_door.py), plus the prototype's additions:
per-request effort, thinking capture, dict schemas and no temperature for Luna. Never calls a real model: a stand-in
replaces litellm.completion. No database needed."""

from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import pytest

from prototype.api.config import DoorSettings, _effort_map
from prototype.api.modeldoor.door import (ModelDoor, cache_key, collect, cost_of, effort_override, retry_delay,
                                          thinking_of)
from prototype.api.modeldoor.store import Store

MODEL_A = "openrouter/test/model-a"
MODEL_B = "openrouter/test/model-b"
SCHEMA = {"type": "object", "properties": {"text": {"type": "string"}, "cites": {"type": "array",
          "items": {"type": "string"}}}, "required": ["text", "cites"], "additionalProperties": False}


@pytest.fixture
def settings(tmp_path: Path) -> DoorSettings:
    return DoorSettings(
        llm_model=MODEL_A, llm_models=(MODEL_B,), llm_api_key="", llm_api_base="", llm_fake=False, llm_cache=True,
        llm_timeout=20, llm_max_tokens=700, llm_max_retries=2, llm_daily_cap=3, llm_reasoning_effort="low",
        llm_effort_by_call={"route": "low"}, llm_send_temperature=False, openrouter_data_collection="deny",
        max_tokens_by_effort={"low": 1200, "medium": 4000, "high": 8000},
        timeout_by_effort={"low": 20, "medium": 45, "high": 90}, data_dir=tmp_path)


@pytest.fixture
def store(settings):
    s = Store(settings.data_dir)
    yield s
    s.close()


def response(text="hello", tin=10, tout=5, cost=0.0012, reasoning=None, rtok=None, finish="stop"):
    """Shaped like a LiteLLM ModelResponse, as far as the door reads it."""
    details = SimpleNamespace(reasoning_tokens=rtok) if rtok is not None else None
    return SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content=text, reasoning_content=reasoning),
                                 finish_reason=finish)],
        usage=SimpleNamespace(prompt_tokens=tin, completion_tokens=tout, completion_tokens_details=details),
        _hidden_params={"response_cost": cost})


class Recorder:
    """A stand-in for litellm.completion: replays scripted replies or exceptions and records each call."""

    def __init__(self, *replies):
        self.replies = list(replies)
        self.calls: list[dict] = []

    def __call__(self, **kwargs):
        self.calls.append(kwargs)
        reply = self.replies.pop(0) if self.replies else response()
        if isinstance(reply, Exception):
            raise reply
        return reply


class RateLimitError(Exception):
    """Named like LiteLLM's, which is how the door recognises a retryable error."""

    def __init__(self, retry_after=None):
        super().__init__("rate limited")
        self.response = SimpleNamespace(headers={"retry-after": retry_after} if retry_after else {})


class AuthenticationError(Exception):
    pass


class BadRequestError(Exception):
    pass


def door_with(settings, store, *replies):
    rec, sleeps = Recorder(*replies), []
    return ModelDoor(settings, store, completion_fn=rec, sleep_fn=sleeps.append), rec, sleeps


# ---- ported from 6.1 ----

def test_real_call_logs_tokens_cost_and_uses_default_model(settings, store):
    door, rec, _ = door_with(settings, store, response("hi there", 12, 3, 0.002))
    r = door.complete_text(call_type="explain", system="s", user="u")
    assert r.ok and r.text == "hi there" and r.model == MODEL_A
    assert (r.input_tokens, r.output_tokens, r.cost_usd) == (12, 3, 0.002)
    assert not r.cached and not r.fake and r.attempts == 1
    assert store.recent_calls()[0]["id"] == r.call_id


def test_openrouter_asks_for_cost_and_no_data_collection(settings, store):
    door, rec, _ = door_with(settings, store)
    door.complete_text(call_type="explain", system="s", user="u")
    assert rec.calls[0]["extra_body"] == {"usage": {"include": True}, "provider": {"data_collection": "deny"}}


def test_same_question_twice_is_cached_and_free(settings, store):
    door, rec, _ = door_with(settings, store, response("first"))
    a = door.complete_text(call_type="explain", system="s", user="u")
    b = door.complete_text(call_type="explain", system="s", user="u")
    assert len(rec.calls) == 1 and b.cached and b.text == "first" and b.cost_usd == 0.0
    c = door.complete_text(call_type="explain", system="s", user="u", use_cache=False)
    assert len(rec.calls) == 2 and not c.cached and a.call_id != b.call_id


def test_cache_off_by_setting(settings, store):
    door, rec, _ = door_with(replace(settings, llm_cache=False), store)
    door.complete_text(call_type="explain", system="s", user="u")
    door.complete_text(call_type="explain", system="s", user="u")
    assert len(rec.calls) == 2


def test_model_outside_allowed_list_is_refused_without_a_call(settings, store):
    door, rec, _ = door_with(settings, store)
    r = door.complete_text(call_type="explain", system="s", user="u", model="openrouter/other/x")
    assert not r.ok and "allowed list" in r.error and rec.calls == []


def test_fake_mode_never_calls_the_provider(settings, store):
    door, rec, _ = door_with(replace(settings, llm_fake=True), store)
    r = door.complete_text(call_type="explain", system="s", user="u")
    assert r.ok and r.fake and rec.calls == []
    r2, parsed = door.complete_json(call_type="reply", system="s", user="u", schema=SCHEMA, name="prof_reply")
    assert r2.fake and set(parsed) == {"text", "cites"}


def test_retries_rate_limit_honouring_retry_after(settings, store):
    door, rec, sleeps = door_with(settings, store, RateLimitError("3"), response("ok"))
    r = door.complete_text(call_type="explain", system="s", user="u")
    assert r.ok and r.attempts == 2 and sleeps == [3.0]


def test_gives_up_after_max_retries_and_returns_the_error(settings, store):
    door, rec, sleeps = door_with(settings, store, *[RateLimitError() for _ in range(5)])
    r = door.complete_text(call_type="explain", system="s", user="u")
    assert not r.ok and "RateLimitError" in r.error and len(rec.calls) == 3 and len(sleeps) == 2


def test_non_retryable_error_fails_at_once(settings, store):
    door, rec, sleeps = door_with(settings, store, AuthenticationError("bad key"))
    r = door.complete_text(call_type="explain", system="s", user="u")
    assert not r.ok and len(rec.calls) == 1 and sleeps == []


def test_daily_cap_stops_real_calls_but_not_cache_or_fake(settings, store):
    door, rec, _ = door_with(settings, store)
    for i in range(3):
        assert door.complete_text(call_type="explain", system="s", user=f"u{i}").ok
    capped = door.complete_text(call_type="explain", system="s", user="new")
    assert not capped.ok and "Daily cap" in capped.error and len(rec.calls) == 3
    assert door.complete_text(call_type="explain", system="s", user="u0").cached
    assert door.complete_text(call_type="explain", system="s", user="new", fake=True).ok


def test_refused_calls_do_not_count_toward_the_cap(settings, store):
    door, rec, _ = door_with(settings, store)
    for _ in range(5):
        door.complete_text(call_type="explain", system="s", user="u", model="openrouter/other/x")
    assert store.real_calls_today() == 0


def test_json_parses_and_repairs_code_fences(settings, store):
    door, _, _ = door_with(settings, store, response('```json\n{"text": "hi", "cites": []}\n```'))
    r, parsed = door.complete_json(call_type="reply", system="s", user="u", schema=SCHEMA, name="prof_reply")
    assert r.ok and parsed == {"text": "hi", "cites": []}


def test_json_that_is_not_json_is_reported_not_raised(settings, store):
    door, _, _ = door_with(settings, store, response("sorry, no"))
    r, parsed = door.complete_json(call_type="reply", system="s", user="u", schema=SCHEMA, name="prof_reply")
    assert not r.ok and parsed is None and "JSON" in r.error


def test_retry_delay_defaults_and_caps():
    assert retry_delay(Exception(), 0) == 2.0 and retry_delay(Exception(), 10) == 30.0
    assert retry_delay(RateLimitError("5"), 0) == 5.0


def test_cost_prefers_openrouters_billed_figure():
    r = SimpleNamespace(usage=SimpleNamespace(cost=0.5), _hidden_params={"response_cost": 0.1})
    assert cost_of(r) == 0.5


def test_effort_is_part_of_the_cache_key():
    assert cache_key("m", "s", "u", None, False, "low") != cache_key("m", "s", "u", None, False, "high")


def test_effort_map_from_env():
    assert _effort_map("route=low, reply=HIGH, bad=extreme, =low") == {"route": "low", "reply": "high"}


# ---- prototype additions ----

def test_dict_schema_goes_as_strict_json_schema(settings, store):
    door, rec, _ = door_with(settings, store, response('{"text": "hi", "cites": []}'))
    door.complete_json(call_type="reply", system="s", user="u", schema=SCHEMA, name="prof_reply")
    fmt = rec.calls[0]["response_format"]
    assert fmt["type"] == "json_schema" and fmt["json_schema"]["schema"] == SCHEMA and fmt["json_schema"]["strict"]


def test_json_schema_refused_falls_back_to_json_mode_without_using_a_retry(settings, store):
    door, rec, sleeps = door_with(replace(settings, llm_max_retries=0), store,
                                  BadRequestError("no json_schema"), response('{"text": "hi", "cites": []}'))
    r, parsed = door.complete_json(call_type="reply", system="s", user="u", schema=SCHEMA, name="prof_reply")
    assert r.ok and parsed["text"] == "hi"
    assert rec.calls[1]["response_format"] == {"type": "json_object"}
    assert "matching this schema" in rec.calls[1]["messages"][0]["content"]


def test_no_temperature_for_luna_and_effort_sent(settings, store):
    door, rec, _ = door_with(settings, store)
    door.complete_text(call_type="explain", system="s", user="u")
    assert "temperature" not in rec.calls[0] and rec.calls[0]["reasoning_effort"] == "low"
    no_effort = replace(settings, llm_reasoning_effort="", llm_send_temperature=True)
    door2, rec2, _ = door_with(no_effort, store)
    door2.complete_text(call_type="explain", system="s", user="other")
    assert rec2.calls[0]["temperature"] == 0 and "reasoning_effort" not in rec2.calls[0]


def test_effort_override_per_request_and_per_call_type_wins(settings, store):
    door, rec, _ = door_with(settings, store)
    with effort_override("high"):
        reply = door.complete_text(call_type="reply", system="s", user="u")
        route = door.complete_text(call_type="route", system="s", user="u")
    after = door.complete_text(call_type="reply", system="s", user="u2")
    assert (reply.effort, route.effort, after.effort) == ("high", "low", "low")
    assert rec.calls[0]["reasoning_effort"] == "high" and rec.calls[1]["reasoning_effort"] == "low"


def test_unknown_override_is_ignored(settings, store):
    door, _, _ = door_with(settings, store)
    with effort_override("extreme"):
        assert door.complete_text(call_type="reply", system="s", user="u").effort == "low"


def test_token_cap_and_timeout_grow_with_effort(settings, store):
    door, rec, _ = door_with(settings, store)
    with effort_override("high"):
        door.complete_text(call_type="reply", system="s", user="u")
    assert rec.calls[0]["max_tokens"] == 8000 and rec.calls[0]["timeout"] == 90


def test_thinking_and_reasoning_tokens_come_back_logged_and_cached(settings, store):
    door, rec, _ = door_with(settings, store, response("80 km/h", reasoning="**Speed** 60 / 0.75 = 80", rtok=24))
    with effort_override("medium"):
        a = door.complete_text(call_type="reply", system="s", user="u")
        b = door.complete_text(call_type="reply", system="s", user="u")
    assert a.thinking == "**Speed** 60 / 0.75 = 80" and a.reasoning_tokens == 24
    assert b.cached and b.thinking == a.thinking and len(rec.calls) == 1
    assert store.recent_calls()[1]["thinking"] == a.thinking


def test_no_reasoning_means_no_thinking_never_invented():
    assert thinking_of(SimpleNamespace(content="x", reasoning_content=None)) is None
    assert thinking_of(SimpleNamespace(content="x", reasoning_content="  ")) is None
    blocks = SimpleNamespace(content="x", reasoning_content=None, thinking_blocks=[{"thinking": "step one"}])
    assert thinking_of(blocks) == "step one"


def test_cut_off_reply_is_not_cached(settings, store):
    door, rec, _ = door_with(settings, store, response("half a sent", finish="length"), response("whole"))
    a = door.complete_text(call_type="explain", system="s", user="u")
    b = door.complete_text(call_type="explain", system="s", user="u")
    assert a.finish_reason == "length" and not b.cached and b.text == "whole"


def test_collect_gathers_the_calls_of_a_block(settings, store):
    door, _, _ = door_with(settings, store)
    with collect() as calls:
        door.complete_text(call_type="route", system="s", user="u")
        door.complete_json(call_type="reply", system="s", user="u", schema=SCHEMA, name="r")
    assert [c.call_type for c in calls] == ["route", "reply"]


def test_shim_raises_so_template_fallbacks_fire(settings, store, monkeypatch):
    from prototype.api import llm as L

    monkeypatch.setenv("LLM_MODEL", MODEL_A)
    monkeypatch.delenv("LLM_FAKE", raising=False)  # a suite run with LLM_FAKE=1 must not turn this real-path test fake
    monkeypatch.setenv("P1_DATA_DIR", str(settings.data_dir))
    shim = L.P1LLM(completion_fn=Recorder(AuthenticationError("bad key")))
    with pytest.raises(L.LLMUnavailable):
        shim.text("explain", system="s", user="u")
    shim2 = L.P1LLM(completion_fn=Recorder(response("cut", finish="length")))
    with pytest.raises(L.LLMUnavailable):
        shim2.text("explain", system="s", user="u2")
    shim3 = L.P1LLM(completion_fn=Recorder(response(json.dumps({"text": "ok", "cites": []}))))
    assert json.loads(shim3.json("reply", system="s", user="u3", schema=SCHEMA, name="r"))["text"] == "ok"

# ---- L1 (prototype 1.1 Part 6): a model per call, from an allowed list built from LLM_MODEL and LLM_MODELS ----

def _shim(monkeypatch, tmp_path, completion, model=MODEL_A, models=MODEL_B):
    from prototype.api import llm as L

    monkeypatch.setenv("LLM_MODEL", model)
    monkeypatch.setenv("LLM_MODELS", models)
    monkeypatch.delenv("LLM_FAKE", raising=False)
    monkeypatch.setenv("P1_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("LLM_CACHE", "0")
    return L.P1LLM(completion_fn=completion), L


def test_allowed_list_is_built_from_the_two_env_vars(monkeypatch, tmp_path):
    shim, _ = _shim(monkeypatch, tmp_path, Recorder(response("x")), model=MODEL_A, models=f"{MODEL_B}, {MODEL_A}")
    assert shim.allowed_models() == [MODEL_A, MODEL_B]  # LLM_MODEL first, no duplicates, nothing hard-coded
    shim2, _ = _shim(monkeypatch, tmp_path, Recorder(response("x")), model=MODEL_A, models="")
    assert shim2.allowed_models() == [MODEL_A]


def test_shim_model_override_picks_a_listed_model_for_that_call_only(monkeypatch, tmp_path):
    rec = Recorder(response("hi"), response("hi"))
    shim, _ = _shim(monkeypatch, tmp_path, rec)
    assert shim.text("explain", system="s", user="u", model=MODEL_B) == "hi"
    assert shim.text("explain", system="s", user="u") == "hi"
    assert [c["model"] for c in rec.calls] == [MODEL_B, MODEL_A]


def test_shim_model_outside_the_list_fails_and_makes_no_call(monkeypatch, tmp_path):
    rec = Recorder(response("hi"))
    shim, L = _shim(monkeypatch, tmp_path, rec)
    with pytest.raises(L.LLMUnavailable, match="allowed list"):
        shim.text("explain", system="s", user="u", model="openrouter/other/unlisted")
    assert rec.calls == []


def test_drop_params_is_on(monkeypatch, tmp_path):
    import litellm

    litellm.drop_params = False
    _shim(monkeypatch, tmp_path, Recorder(response("x")))
    assert litellm.drop_params is True


def test_every_chat_call_type_is_low_by_default_and_the_pick_wins_on_the_reply(settings, store, monkeypatch):
    """D3 (I-606): every chat call type defaults to low; the student's pick still changes the reply they read."""
    from prototype.api.config import get_door_settings
    from prototype.api.modeldoor import registry
    for k in ("LLM_EFFORT_BY_CALL", "LLM_REASONING_EFFORT"):
        monkeypatch.delenv(k, raising=False)
    ds = replace(settings, llm_effort_by_call=get_door_settings().llm_effort_by_call)
    door, _, _ = door_with(ds, store)
    chat = [n for n, c in registry.CALLS.items() if c.kind == "chat"]
    assert chat and all(door.effort_for(n) == "low" for n in chat)
    with effort_override("high"):
        for n in chat:
            expect = "high" if registry.CALLS[n].student_effort else "low"
            assert door.effort_for(n) == expect, n
        assert door.effort_for("turn") == "high"
