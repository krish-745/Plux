from __future__ import annotations

from types import SimpleNamespace

from pydantic import BaseModel

from professor.config import Settings
from professor.llm.door import ModelDoor, retry_delay

from .conftest import MODEL_A, MODEL_B, Recorder, fake_response


class RateLimitError(Exception):
    """Named like LiteLLM's, which is how the door recognises a retryable error."""

    def __init__(self, retry_after: str | None = None):
        super().__init__("rate limited")
        self.response = SimpleNamespace(headers={"retry-after": retry_after} if retry_after else {})


class AuthenticationError(Exception):
    pass


def door_with(settings, store, *replies):
    rec = Recorder(*replies)
    sleeps: list[float] = []
    return ModelDoor(settings, store, completion_fn=rec, sleep_fn=sleeps.append), rec, sleeps


def test_real_call_logs_tokens_cost_and_uses_default_model(settings, store):
    door, rec, _ = door_with(settings, store, fake_response("hi there", 12, 3, 0.002))
    r = door.complete_text(call_type="lab", system="s", user="u")
    assert r.ok and r.text == "hi there" and r.model == MODEL_A
    assert (r.input_tokens, r.output_tokens, r.cost_usd) == (12, 3, 0.002)
    assert not r.cached and not r.fake and r.attempts == 1
    assert rec.calls[0]["temperature"] == 0
    assert store.recent_calls()[0]["id"] == r.call_id


def test_openrouter_asks_for_cost_and_no_data_collection(settings, store):
    door, rec, _ = door_with(settings, store)
    door.complete_text(call_type="lab", system="s", user="u")
    extra = rec.calls[0]["extra_body"]
    assert extra["usage"] == {"include": True}
    assert extra["provider"] == {"data_collection": "deny"}


def test_same_question_twice_is_cached_and_free(settings, store):
    door, rec, _ = door_with(settings, store, fake_response("first"))
    a = door.complete_text(call_type="lab", system="s", user="u")
    b = door.complete_text(call_type="lab", system="s", user="u")
    assert len(rec.calls) == 1
    assert b.cached and b.text == "first" and b.cost_usd == 0.0
    c = door.complete_text(call_type="lab", system="s", user="u", use_cache=False)
    assert len(rec.calls) == 2 and not c.cached
    assert a.call_id != b.call_id


def test_cache_is_per_model(settings, store):
    door, rec, _ = door_with(settings, store)
    door.complete_text(call_type="lab", system="s", user="u", model=MODEL_A)
    door.complete_text(call_type="lab", system="s", user="u", model=MODEL_B)
    assert [c["model"] for c in rec.calls] == [MODEL_A, MODEL_B]


def test_model_outside_allowed_list_is_refused_without_a_call(settings, store):
    door, rec, _ = door_with(settings, store)
    r = door.complete_text(call_type="lab", system="s", user="u", model="openrouter/other/x")
    assert not r.ok and "allowed list" in r.error and rec.calls == []


def test_no_model_configured_is_a_clear_error(tmp_path, store):
    door, rec, _ = door_with(Settings(data_dir=tmp_path), store)
    r = door.complete_text(call_type="lab", system="s", user="u")
    assert not r.ok and "LLM_MODEL" in r.error and rec.calls == []


def test_fake_mode_never_calls_the_provider(settings, store):
    door, rec, _ = door_with(settings, store)
    r = door.complete_text(call_type="lab", system="s", user="what is recursion", fake=True)
    assert r.ok and r.fake and "what is recursion" in r.text and r.cost_usd == 0.0
    assert rec.calls == []
    again = door.complete_text(call_type="lab", system="s", user="what is recursion", fake=True)
    assert again.text == r.text


def test_retries_rate_limit_honouring_retry_after(settings, store):
    door, rec, sleeps = door_with(settings, store, RateLimitError("3"), fake_response("ok"))
    r = door.complete_text(call_type="lab", system="s", user="u")
    assert r.ok and r.attempts == 2 and sleeps == [3.0]


def test_gives_up_after_max_retries_and_returns_the_error(settings, store):
    door, rec, sleeps = door_with(settings, store, RateLimitError(), RateLimitError(), RateLimitError())
    r = door.complete_text(call_type="lab", system="s", user="u")
    assert not r.ok and "RateLimitError" in r.error and r.attempts == 3 and len(sleeps) == 2
    assert store.recent_calls()[0]["ok"] == 0


def test_non_retryable_error_fails_at_once(settings, store):
    door, rec, sleeps = door_with(settings, store, AuthenticationError("bad key"))
    r = door.complete_text(call_type="lab", system="s", user="u")
    assert not r.ok and r.attempts == 1 and sleeps == []


def test_daily_cap_stops_real_calls_but_not_cache_or_fake(settings, store):
    door, rec, _ = door_with(settings, store)
    for i in range(3):
        assert door.complete_text(call_type="lab", system="s", user=f"q{i}").ok
    blocked = door.complete_text(call_type="lab", system="s", user="q3")
    assert not blocked.ok and "Daily cap" in blocked.error and len(rec.calls) == 3
    assert door.complete_text(call_type="lab", system="s", user="q0").cached
    assert door.complete_text(call_type="lab", system="s", user="q9", fake=True).ok


class Goal(BaseModel):
    journey: str
    confident: bool


def test_json_parses_and_repairs_code_fences(settings, store):
    fenced = '```json\n{"journey": "sde", "confident": true}\n```'
    door, rec, _ = door_with(settings, store, fake_response(fenced))
    r, goal = door.complete_json(call_type="route", system="s", user="u", schema=Goal)
    assert r.ok and goal == Goal(journey="sde", confident=True)
    assert rec.calls[0]["response_format"] == {"type": "json_object"}


def test_json_that_does_not_fit_is_reported_not_raised(settings, store):
    door, rec, _ = door_with(settings, store, fake_response('{"journey": 3}'))
    r, goal = door.complete_json(call_type="route", system="s", user="u", schema=Goal)
    assert goal is None and not r.ok and "Goal" in r.error


def test_fake_json_fits_the_schema(settings, store):
    door, _, _ = door_with(settings, store)
    r, goal = door.complete_json(call_type="route", system="s", user="u", schema=Goal, fake=True)
    assert r.ok and isinstance(goal, Goal)


def test_retry_delay_defaults_and_caps():
    assert retry_delay(Exception(), 0) == 2.0
    assert retry_delay(Exception(), 1) == 4.0
    assert retry_delay(RateLimitError("999"), 0) == 30.0
    assert retry_delay(RateLimitError("soon"), 0) == 2.0


def test_cost_prefers_openrouters_billed_figure():
    from types import SimpleNamespace

    from professor.llm.door import cost_of

    billed = SimpleNamespace(usage=SimpleNamespace(prompt_tokens=1, completion_tokens=1, cost=0.0042),
                             _hidden_params={"response_cost": 0.9})
    assert cost_of(billed) == 0.0042
    as_dict = SimpleNamespace(usage={"prompt_tokens": 1, "completion_tokens": 1, "cost": 0.5}, _hidden_params={})
    assert cost_of(as_dict) == 0.5
    litellm_only = SimpleNamespace(usage=SimpleNamespace(prompt_tokens=1, completion_tokens=1),
                                   _hidden_params={"response_cost": 0.0012})
    assert cost_of(litellm_only) == 0.0012


def test_reasoning_effort_is_sent_without_temperature(settings, store):
    from dataclasses import replace

    from professor.llm import ModelDoor

    rec = Recorder()
    door = ModelDoor(replace(settings, llm_reasoning_effort="high"), store, completion_fn=rec, sleep_fn=lambda s: None)
    assert door.complete_text(call_type="t", system="s", user="u").ok
    assert rec.calls[0]["reasoning_effort"] == "high"
    assert "temperature" not in rec.calls[0]


def test_no_effort_means_temperature_zero(settings, store):
    from professor.llm import ModelDoor

    rec = Recorder()
    ModelDoor(settings, store, completion_fn=rec, sleep_fn=lambda s: None).complete_text(call_type="t", system="s", user="u")
    assert rec.calls[0]["temperature"] == 0
    assert "reasoning_effort" not in rec.calls[0]


def test_effort_is_part_of_the_cache_key():
    from professor.llm.door import cache_key

    assert cache_key("m", "s", "u", None, False, "high") != cache_key("m", "s", "u", None, False, "low")


def test_effort_per_call_type(settings, store):
    from dataclasses import replace
    rec = Recorder(fake_response('a'), fake_response('b'))
    door = ModelDoor(replace(settings, llm_reasoning_effort='high', llm_effort_by_call={'chat_understand': 'low'}),
                     store, completion_fn=rec, sleep_fn=lambda s: None)
    door.complete_text(call_type='chat_understand', system='s', user='u1', model=MODEL_A)
    door.complete_text(call_type='chat_plan', system='s', user='u2', model=MODEL_A)
    assert [c['reasoning_effort'] for c in rec.calls] == ['low', 'high']


def test_effort_map_from_env():
    from professor.config import _effort_map
    assert _effort_map('chat_understand=low, chat_plan = LOW, bad=turbo, =low') == {
        'chat_understand': 'low', 'chat_plan': 'low'}


def tool_response(name: str, args: str, text: str = '', call_id: str = 'c1'):
    call = SimpleNamespace(id=call_id, type='function', function=SimpleNamespace(name=name, arguments=args))
    return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=text or None, tool_calls=[call]))],
                           usage=SimpleNamespace(prompt_tokens=30, completion_tokens=8), _hidden_params={'response_cost': 0.001})


TOOLS = [{'type': 'function', 'function': {'name': 'make_plan', 'description': 'plan',
                                           'parameters': {'type': 'object', 'properties': {}}}}]
MSGS = [{'role': 'system', 'content': 'be the professor'}, {'role': 'user', 'content': 'plan please'}]


def test_tool_calls_come_back_parsed_cached_and_logged(settings, store):
    rec = Recorder(tool_response('make_plan', '{"steps": 3}'))
    door = ModelDoor(settings, store, completion_fn=rec, sleep_fn=lambda s: None)
    r, calls = door.complete_tools(call_type='turn', messages=MSGS, tools=TOOLS, model=MODEL_A)
    assert r.ok and calls == [{'id': 'c1', 'name': 'make_plan', 'arguments': {'steps': 3}, 'raw': '{"steps": 3}'}]
    assert rec.calls[0]['tools'] == TOOLS and rec.calls[0]['tool_choice'] == 'auto'
    again, calls2 = door.complete_tools(call_type='turn', messages=MSGS, tools=TOOLS, model=MODEL_A)
    assert again.cached and calls2 == calls and len(rec.calls) == 1
    assert store.recent_calls(5)[0]['call_type'] == 'turn'


def test_bad_tool_arguments_are_kept_raw(settings, store):
    door = ModelDoor(settings, store, completion_fn=Recorder(tool_response('make_plan', '{oops')), sleep_fn=lambda s: None)
    _, calls = door.complete_tools(call_type='turn', messages=MSGS, tools=TOOLS, model=MODEL_A)
    assert calls[0]['arguments'] == {'_unparsed': '{oops'}


def test_fake_and_failing_tool_steps_return_no_calls(settings, store):
    door = ModelDoor(settings, store, completion_fn=Recorder(ValueError('down')), sleep_fn=lambda s: None)
    r, calls = door.complete_tools(call_type='turn', messages=MSGS, tools=TOOLS, model=MODEL_A, fake=True)
    assert r.fake and calls == []
    r, calls = door.complete_tools(call_type='turn', messages=MSGS, tools=TOOLS, model=MODEL_A)
    assert not r.ok and 'down' in r.error and calls == []
