"""T008: one model gateway. The registry refuses unknown call types, the breaker stops hammering a failing provider,
a cached answer stays with its student, chat turns are never cached, and with no key nothing is sent. Never calls a
real model; no database needed."""

from __future__ import annotations

from dataclasses import replace

import pytest

from types import SimpleNamespace

from prototype.api.modeldoor import capabilities, registry
from prototype.api.modeldoor.breaker import COOL_S, FAILURES, Breaker
from prototype.api.modeldoor.door import NO_KEY, ModelDoor, call_meta, effort_override, error_kind_of
from prototype.api.tests.test_door import (MODEL_A, SCHEMA, AuthenticationError, RateLimitError,  # noqa: F401
                                           Recorder, door_with, response, settings, store)


# ---- 2 Dec: the rest of T008 ----

def test_the_students_effort_pick_changes_only_the_reply(settings, store):
    """R-046: Quick or Deep moves the reply the student reads; routing, memory and summaries keep their own effort."""
    door, rec, _ = door_with(settings, store)
    with effort_override("high"):
        reply = door.complete_text(call_type="reply", system="s", user="u", use_cache=False)
        memory = door.complete_text(call_type="memory_extract", system="s", user="u", use_cache=False)
        explain = door.complete_text(call_type="explain", system="s", user="u", use_cache=False)
    assert (reply.effort, memory.effort, explain.effort) == ("high", "low", "low")


def test_retries_never_push_a_chat_reply_past_its_time(settings, store):
    """R-176: a rate limit asking for a 30 s wait: a chat reply gives up at once (code reply instead); a background
    summary may wait it out."""
    door, rec, sleeps = door_with(settings, store, RateLimitError(retry_after="30"), response("late"))
    r = door.complete_text(call_type="reply", system="s", user="u", use_cache=False)
    assert not r.ok and r.error_kind == "rate_limit" and sleeps == [] and len(rec.calls) == 1
    door, rec, sleeps = door_with(settings, store, RateLimitError(retry_after="30"), response("done"))
    r = door.complete_text(call_type="chat_summarize", system="s", user="u", use_cache=False)
    assert r.ok and sleeps == [30.0]


def test_a_short_wait_is_still_retried_on_a_chat_reply(settings, store):
    door, rec, sleeps = door_with(settings, store, RateLimitError(retry_after="2"), response("ok"))
    r = door.complete_text(call_type="reply", system="s", user="u", use_cache=False)
    assert r.ok and sleeps == [2.0]


def test_a_model_seen_failing_json_schema_goes_straight_to_json_mode(settings, store):
    """R-177: after the start-up probe saw strict JSON fail, no call is wasted on it."""
    capabilities.record_probe(MODEL_A, {"schema": False, "tools": True})
    try:
        door, rec, _ = door_with(settings, store, response('{"text": "hi", "cites": []}'))
        r, parsed = door.complete_json(call_type="reply", system="s", user="u", schema=SCHEMA, name="x",
                                       use_cache=False)
        assert r.ok and parsed["text"] == "hi" and len(rec.calls) == 1
        assert rec.calls[0]["response_format"] == {"type": "json_object"}
    finally:
        capabilities._probed.clear()


def test_a_call_types_own_token_cap_wins(settings, store, monkeypatch):
    door, rec, _ = door_with(settings, store)
    monkeypatch.setitem(registry.CALLS, "explain", replace(registry.CALLS["explain"], max_tokens=321))
    door.complete_text(call_type="explain", system="s", user="u", use_cache=False)
    assert rec.calls[0]["max_tokens"] == 321


def test_only_the_gateway_talks_to_litellm():
    """R-269: no app code calls LiteLLM around the door. Offline tools are exempt and listed: kb's ingest (building
    the graph) and kb.vectors' loader fallback (the app sets vectors.door_embed at start, so the door embeds)."""
    import re
    from pathlib import Path

    root = Path(__file__).resolve().parents[3]
    allowed = {"prototype/api/llm.py", "prototype/api/modeldoor/door.py", "prototype/api/modeldoor/capabilities.py"}
    offline = ("kb/src/kb/ingest/", "kb/src/kb/vectors.py")
    found = set()
    for base in ("prototype", "kb/src"):
        for p in (root / base).rglob("*.py"):
            rel = p.relative_to(root).as_posix()
            if "/tests/" in rel or rel.startswith(offline):
                continue
            if re.search(r"^\s*(import litellm|from litellm)", p.read_text(encoding="utf-8"), re.M):
                found.add(rel)
    assert found <= allowed, found - allowed


def test_the_students_own_daily_limit_says_out_of_words():
    """R-271: the per-student cap (off by default) gives the kind line and a way to the plan."""
    from prototype.api.professor import OUT_OF_WORDS, out_of_words

    assert error_kind_of("Daily cap of 30 real calls for this student reached (LLM_STUDENT_DAILY_CAP).") \
        == "student_cap"
    assert error_kind_of("Daily cap of 500 real calls reached (LLM_DAILY_CAP).") == "cap"
    t = {"text": "Here is your plan.", "actions": []}
    out = out_of_words(t, SimpleNamespace(error_kind="student_cap"))
    assert out["text"] == OUT_OF_WORDS and out["actions"][0]["target"] == "plan"
    assert out_of_words(t, SimpleNamespace(error_kind="timeout")) is t


def test_the_student_cap_refuses_with_no_call(settings, store, monkeypatch):
    monkeypatch.setenv("LLM_STUDENT_DAILY_CAP", "1")
    door, rec, _ = door_with(replace(settings, llm_daily_cap=100), store)
    with call_meta(student_id="S001"):
        assert door.complete_text(call_type="reply", system="s", user="u1", use_cache=False).ok
        r = door.complete_text(call_type="reply", system="s", user="u2", use_cache=False)
    assert not r.ok and r.error_kind == "student_cap" and len(rec.calls) == 1


def test_the_models_endpoint_hides_the_picker_with_one_model(monkeypatch):
    from prototype.api import main

    one = SimpleNamespace(allowed_models=lambda: [MODEL_A], ds=SimpleNamespace(llm_model=MODEL_A, llm_fake=False))
    monkeypatch.setattr(main, "get_llm", lambda: one)
    out = main.models()
    assert out["show_picker"] is False and out["default"] == MODEL_A and [m["id"] for m in out["models"]] == [MODEL_A]
    assert set(out["effort_applies_to"]) == {"turn", "side_question", "reply"}
    two = SimpleNamespace(allowed_models=lambda: [MODEL_A, "openrouter/test/model-b"],
                          ds=SimpleNamespace(llm_model=MODEL_A, llm_fake=False))
    monkeypatch.setattr(main, "get_llm", lambda: two)
    assert main.models()["show_picker"] is True
    monkeypatch.setattr(main, "get_llm", lambda: None)
    assert main.models() == {"models": [], "default": None, "show_picker": False, "effort_applies_to": []}


class Busy(Exception):
    """Named like slots.Busy: our own queue, never the provider's fault."""


def test_an_unregistered_call_type_is_refused_with_no_call(settings, store):
    door, rec, _ = door_with(settings, store)
    r = door.complete_text(call_type="made_up", system="s", user="u")
    assert not r.ok and "call registry" in r.error
    r2, calls = door.complete_tools(call_type="made_up", messages=[{"role": "user", "content": "hi"}], tools=[])
    assert not r2.ok and calls == []
    sc = door.stream_messages(call_type="made_up", messages=[{"role": "user", "content": "hi"}])
    assert list(sc) == [] and not sc.result.ok
    assert rec.calls == []


def test_every_registered_chat_call_type_runs_in_fake_mode(settings, store):
    door, rec, _ = door_with(replace(settings, llm_fake=True), store)
    for c in registry.CALLS.values():
        if c.kind == "chat":
            assert door.complete_text(call_type=c.name, system="s", user="u").ok, c.name
    assert rec.calls == []


def test_the_code_only_uses_registered_call_types():
    """A literal call type anywhere in the app must be in the registry (else that feature would silently fall back)."""
    import re
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    used = set()
    for p in root.rglob("*.py"):
        if "tests" in p.parts:
            continue
        text = p.read_text(encoding="utf-8")
        used |= set(re.findall(r'call_type="([a-z_]+)"', text))
        used |= set(re.findall(r'\b(?:llm|door)\.(?:json|text|messages|stream)\(\s*"([a-z_]+)"', text))
        used |= set(re.findall(r'door_embedder\(\s*"([a-z_]+)"', text))
        used |= set(re.findall(r'\.embed\([^()\n]*?,\s*"([a-z_]+)"', text))
    assert used and used <= set(registry.CALLS), used - set(registry.CALLS)


def test_breaker_opens_after_failures_then_lets_one_probe_through(settings, store):
    now = [0.0]
    door, rec, _ = door_with(replace(settings, llm_daily_cap=100), store, *[AuthenticationError("bad key")] * FAILURES)
    door.breaker = Breaker(clock=lambda: now[0])
    for _ in range(FAILURES):
        assert not door.complete_text(call_type="explain", system="s", user="u", use_cache=False).ok
    assert len(rec.calls) == FAILURES and door.breaker.state(MODEL_A) == "open"
    r = door.complete_text(call_type="explain", system="s", user="u", use_cache=False)
    assert not r.ok and "Circuit open" in r.error and len(rec.calls) == FAILURES  # no call while open
    now[0] += COOL_S + 1
    r = door.complete_text(call_type="explain", system="s", user="u", use_cache=False)  # the probe, which works
    assert r.ok and len(rec.calls) == FAILURES + 1 and door.breaker.state(MODEL_A) == "closed"


def test_a_failed_probe_opens_the_breaker_again(settings, store):
    now = [0.0]
    door, rec, _ = door_with(replace(settings, llm_daily_cap=100), store, *[AuthenticationError("down")] * (FAILURES + 1))
    door.breaker = Breaker(clock=lambda: now[0])
    for _ in range(FAILURES):
        door.complete_text(call_type="explain", system="s", user="u", use_cache=False)
    now[0] += COOL_S + 1
    assert not door.complete_text(call_type="explain", system="s", user="u", use_cache=False).ok
    assert door.breaker.state(MODEL_A) == "open"


def test_a_busy_slot_never_trips_the_breaker(settings, store):
    door, _, _ = door_with(replace(settings, llm_daily_cap=100), store, *[Busy("all slots busy")] * (FAILURES + 2))
    for _ in range(FAILURES + 2):
        door.complete_text(call_type="explain", system="s", user="u", use_cache=False)
    assert door.breaker.state(MODEL_A) == "closed"


def test_a_cached_answer_stays_with_its_student(settings, store):
    door, rec, _ = door_with(settings, store, response("for A"), response("for B"))
    with call_meta(student_id="S001"):
        a1 = door.complete_text(call_type="explain", system="s", user="same words")
        a2 = door.complete_text(call_type="explain", system="s", user="same words")
    with call_meta(student_id="S002"):
        b = door.complete_text(call_type="explain", system="s", user="same words")
    assert a2.cached and a2.text == "for A"
    assert not b.cached and b.text == "for B" and len(rec.calls) == 2


def test_a_shared_call_type_is_cached_across_students(settings, store):
    door, rec, _ = door_with(settings, store, response("digest"))
    with call_meta(student_id="S001"):
        door.complete_text(call_type="admin_digest", system="s", user="cohort")
    with call_meta(student_id="S002"):
        r = door.complete_text(call_type="admin_digest", system="s", user="cohort")
    assert r.cached and len(rec.calls) == 1


def test_chat_turns_are_never_cached(settings, store):
    door, rec, _ = door_with(settings, store)
    msgs = [{"role": "user", "content": "what's next?"}]
    door.complete_tools(call_type="turn", messages=msgs, tools=[])
    door.complete_tools(call_type="turn", messages=msgs, tools=[])
    assert len(rec.calls) == 2


def test_no_key_means_no_call(settings, store, monkeypatch):
    import litellm

    sent = []
    monkeypatch.setattr(litellm, "completion", lambda **kw: sent.append(kw))
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    door = ModelDoor(settings, store)  # the real path: no stand-in completion, MODEL_A is an openrouter/ model
    r = door.complete_text(call_type="explain", system="s", user="u")
    assert not r.ok and r.error == NO_KEY and sent == []
    assert door.needs_key(MODEL_A)
    assert not ModelDoor(replace(settings, llm_api_key="k"), store).needs_key(MODEL_A)
    monkeypatch.setenv("OPENROUTER_API_KEY", "k")
    assert not door.needs_key(MODEL_A)
    assert not door.needs_key("ollama/llama3")  # a provider with no key to look for is never blocked


def test_preflight_with_no_key_makes_no_call(settings, store, monkeypatch):
    import litellm

    from prototype.api import llm as L

    sent = []
    monkeypatch.setattr(litellm, "completion", lambda **kw: sent.append(kw))
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    p = L.P1LLM.__new__(L.P1LLM)
    p.door = ModelDoor(settings, store)
    out = p.preflight()
    assert not out["ok"] and sent == [] and "json" not in out  # no probes after a failed first call


@pytest.mark.parametrize("name", sorted(registry.CALLS))
def test_registry_rows_are_complete(name):
    c = registry.CALLS[name]
    assert c.kind in ("chat", "embed") and c.scope in ("student", "shared") and c.purpose
    if name in ("turn", "side_question"):
        assert not c.cache
