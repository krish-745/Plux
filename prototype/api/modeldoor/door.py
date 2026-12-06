"""The model door. Every model call in the prototype goes through `ModelDoor`, and through LiteLLM only (PS section 5).

Ported from 6.1-integration `professor/src/professor/llm/door.py` (T008). What it guarantees, so callers never have to:
- the model comes from settings (env vars), from an allowed list, never a hard-coded name;
- a fake model when LLM_FAKE=1: no network, no cost;
- a cache, so the same question to the same model at the same effort costs once (LLM_CACHE=0 turns it off);
- a daily cap on real calls (LLM_DAILY_CAP);
- retries on rate limits, timeouts and provider outages, honouring Retry-After;
- one log row per call: model, effort, time taken, tokens, reasoning tokens, cost, cached or fake, error;
- one Langfuse generation per call when tracing is on (D015), with no prompt, reply or thinking text unless
  FUNDA_TRACE_CONTENT=1. Off without keys: nothing is imported and nothing leaves the machine;
- it never raises on a provider failure. It returns `ok=False` with the error, so callers fall back.

Added for the prototype:
- the reasoning effort can be set per request (`effort_override`, from the chat's low/medium/high switch). On the reply call types the pick
  wins over LLM_EFFORT_BY_CALL; every other call type keeps its per-call setting, so routing and summaries stay cheap;
- the model's thinking (LiteLLM's `reasoning_content`) and its reasoning-token count come back on every result;
- JSON schemas can be plain dicts (the prototype's REPLY_SCHEMA), sent as strict json_schema with a json_object
  fallback, as `app/llm/client.py` did;
- the model can be set per call type (LLM_MODEL_BY_CALL; it must be in the allowed list, else LLM_MODEL is used and the
  log row says why), so cheap work such as the console's summaries can run on a cheap model;
- each log row says which API request, route, student and session made the call (a contextvar set by perf.py);
- no `temperature` unless LLM_SEND_TEMPERATURE is set (some reasoning models refuse it); token cap and timeout grow
  with effort.
Added in 6.4 (audit 1 Dec, §5 leaks):
- contact details, roll numbers, a stated name and pasted keys are removed at the entry of every call (`redact`),
  before the cache key and the log, so the lab shows what was sent;
- a parameter LiteLLM says the model doesn't take (and so drops, drop_params) and a reply with no known cost are
  counted in `degraded`, never silent.
Added for T008 (1 Dec, one gateway):
- every call names a call type from the registry (`registry.py`); an unregistered one is refused with no provider
  call. The registry also says which call types may be cached (never a chat turn or an aside);
- a cached answer is private to its student: the same prompt for another student is a miss;
- a breaker per model (`breaker.py`): 5 failed calls in 60 s and calls fail at once for 30 s, then one probe call;
- no key, no call: with no API key for the model's provider, nothing is sent (no failed request at boot, PS egress);
  every caller falls back to its code path;
- embeddings have no listed price on OpenRouter, so their missing cost is not counted as degraded.
"""

from __future__ import annotations

import contextvars
import hashlib
import json
import os
import re
import threading
import time
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import asdict, dataclass
from typing import Any

os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")  # no price-map download: the only egress is the provider

from app import tracing  # noqa: E402

from ..config import EFFORTS, DoorSettings  # noqa: E402
from .fake import fake_json_dict, fake_text  # noqa: E402
from . import capabilities, redact, registry  # noqa: E402
from .breaker import Breaker  # noqa: E402
from .breaker import refusal as breaker_refusal  # noqa: E402
from .slots import limited  # noqa: E402
from .store import Store, now_iso  # noqa: E402

RETRYABLE = ("RateLimitError", "Timeout", "ServiceUnavailableError", "InternalServerError", "APIConnectionError")
MAX_BACKOFF_S = 30.0
# The env var LiteLLM reads a provider's key from, by the model's first path part. A provider not listed here (a local
# server, or one set through LLM_API_BASE) is never blocked for want of a key.
PROVIDER_KEYS = {"openrouter": ("OPENROUTER_API_KEY",), "openai": ("OPENAI_API_KEY",),
                 "anthropic": ("ANTHROPIC_API_KEY",), "azure": ("AZURE_API_KEY",), "gemini": ("GEMINI_API_KEY",)}
NO_KEY = "No API key for this model's provider (set LLM_API_KEY); no call was made."

# The effort the student picked for this request (None = the server default). Set by the chat route.
_effort_override: contextvars.ContextVar[str | None] = contextvars.ContextVar("effort_override", default=None)
# Every call made inside a `collect()` block, so a caller can show the thinking of the call that produced its reply.
_collected: contextvars.ContextVar[list | None] = contextvars.ContextVar("door_calls", default=None)


class RequestCtx:
    """What the door knows about the API request a call belongs to: ids for the log, and running totals for the
    request's timing row (perf.py). One per request, shared by every thread the request uses."""

    def __init__(self, request_id: str = "", route: str | None = None, student_id: str | None = None,
                 session_id: str | None = None) -> None:
        self.request_id, self.route, self.student_id, self.session_id = request_id, route, student_id, session_id
        self.calls = self.real = self.cached = self.fallbacks = self.model_ms = 0
        self._lock = threading.Lock()

    def add(self, r: "CallResult") -> None:
        with self._lock:
            self.calls += 1
            self.cached += int(r.cached)
            self.real += int(not r.cached and not r.fake)
            self.model_ms += 0 if r.cached else int(r.latency_ms or 0)

    def fallback(self) -> None:
        with self._lock:
            self.fallbacks += 1


# The request this call belongs to. Set by perf.py's middleware; None outside a request (evals, scripts, tests).
_request: contextvars.ContextVar[RequestCtx | None] = contextvars.ContextVar("door_request", default=None)


def current_request() -> RequestCtx | None:
    return _request.get()


@contextmanager
def request_scope(ctx: RequestCtx | None) -> Iterator[RequestCtx | None]:
    token = _request.set(ctx)
    try:
        yield ctx
    finally:
        _request.reset(token)


@contextmanager
def effort_override(effort: str | None) -> Iterator[None]:
    token = _effort_override.set(effort if effort in EFFORTS else None)
    try:
        yield
    finally:
        _effort_override.reset(token)


# What the conversation layer knows about the call it is making: the sections' token counts, the thread and turn,
# the estimate the token ratio is corrected from, and the student (for the per-student cap and Forget). Part 2 §2.8.
_call_meta: contextvars.ContextVar[dict | None] = contextvars.ContextVar("door_call_meta", default=None)


def off_record() -> bool:
    """True inside an off-the-record turn (T154): no cache, and the call log keeps counts and cost only."""
    return bool((_call_meta.get() or {}).get("off_record"))


@contextmanager
def call_meta(**meta: Any) -> Iterator[None]:
    token = _call_meta.set({k: v for k, v in meta.items() if v is not None})
    try:
        yield
    finally:
        _call_meta.reset(token)


def error_kind_of(error: str | None) -> str | None:
    if not error:
        return None
    if "ContextWindowExceeded" in error or "context length" in error.lower() or "maximum context" in error.lower():
        return "context_window"
    if "RateLimit" in error:
        return "rate_limit"
    if "Timeout" in error:
        return "timeout"
    if "LLM_STUDENT_DAILY_CAP" in error:
        return "student_cap"  # R-271: the reply says "Out of words for today" (professor.out_of_words)
    if "cap of" in error or error.startswith("Daily cap"):
        return "cap"
    if error.startswith("Busy"):
        return "busy"  # every model slot was taken (04i §4, LLM_CONCURRENCY)
    return "other"


@contextmanager
def collect() -> Iterator[list]:
    calls: list = []
    token = _collected.set(calls)
    try:
        yield calls
    finally:
        _collected.reset(token)


@dataclass
class CallResult:
    call_id: int
    call_type: str
    model: str
    effort: str
    text: str
    thinking: str | None
    ok: bool
    error: str | None
    latency_ms: int
    input_tokens: int | None
    output_tokens: int | None
    reasoning_tokens: int | None
    cost_usd: float | None
    cached: bool
    fake: bool
    attempts: int
    finish_reason: str | None
    created_at: str
    error_kind: str | None = None  # context_window | rate_limit | timeout | cap | other (Part 2 §2.8)
    cache_read_tokens: int | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class ModelDoor:
    def __init__(self, settings: DoorSettings, store: Store, completion_fn: Callable[..., Any] | None = None,
                 sleep_fn: Callable[[float], None] = time.sleep) -> None:
        self.s = settings
        self.store = store
        self._completion = completion_fn
        self._sleep = sleep_fn
        self.breaker = Breaker()

    # -- T008 gates -------------------------------------------------------------------------------
    def cache_ok(self, call_type: str, use_cache: bool | None) -> bool:
        """The caller's explicit choice, else LLM_CACHE and the registry's rule for this call type. Never inside an
        off-the-record turn (T154): its prompt and reply are kept nowhere."""
        if off_record():
            return False
        if use_cache is not None:
            return use_cache
        spec = registry.get(call_type)
        return bool(self.s.llm_cache and spec is not None and spec.cache)

    def unregistered(self, call_type: str) -> str | None:
        if registry.get(call_type) is not None:
            return None
        _degraded("door", f"unregistered:{call_type}")
        return registry.refusal(call_type)

    def needs_key(self, model: str) -> bool:
        """True when a real provider call would go out with no key. A stand-in completion (tests) or an explicit
        LLM_API_BASE (a local server) never needs one."""
        if self._completion is not None or self.s.llm_api_key or self.s.llm_api_base or not model:
            return False
        envs = PROVIDER_KEYS.get(model.split("/", 1)[0])
        return bool(envs) and not any(os.environ.get(e) for e in envs)

    def provider_gate(self, model: str) -> str | None:
        """Checked just before a real provider call: a key, and a closed (or half-open) breaker."""
        if self.needs_key(model):
            _degraded("door", "no_key")
            return NO_KEY
        if not self.breaker.allow(model):
            _degraded("door", f"breaker_open:{model}")
            return breaker_refusal(model)
        return None

    def provider_result(self, model: str, ok: bool, error: str | None = None) -> None:
        """Feed the breaker. A busy slot is ours, not the provider's, so it never counts."""
        if ok:
            self.breaker.success(model)
        elif (error or "").startswith("Busy"):
            return
        elif self.breaker.failure(model):
            _degraded("door", f"breaker_opened:{model}")

    # -- public --------------------------------------------------------------------------------
    def complete_text(self, *, call_type: str, system: str, user: str, model: str | None = None,
                      use_cache: bool | None = None, fake: bool | None = None) -> CallResult:
        return self._traced(call_type=call_type, system=system, user=user, model=model, use_cache=use_cache,
                            fake=fake, schema=None, name=None)[0]

    def complete_json(self, *, call_type: str, system: str, user: str, schema: dict[str, Any], name: str,
                      model: str | None = None, use_cache: bool | None = None,
                      fake: bool | None = None) -> tuple[CallResult, dict | None]:
        """Structured output. Returns the call and the parsed object, or None (with ok=False) if it didn't fit."""
        return self._traced(call_type=call_type, system=system, user=user, model=model, use_cache=use_cache,
                            fake=fake, schema=schema, name=name)

    def complete_messages(self, *, call_type: str, messages: list[dict], schema: dict[str, Any] | None = None,
                          name: str | None = None, model: str | None = None, use_cache: bool | None = None,
                          fake: bool | None = None) -> tuple[CallResult, dict | None]:
        """The general path (Part 2 §2.8): a full message list, as the context assembler builds it. System content
        may be a list of section blocks; cache markers go on the blocks that end the stable prefix when the model
        caches prompts. Returns the call and, with a schema, the parsed object."""
        system, user = flatten_for_log(messages)
        return self._traced(call_type=call_type, system=system, user=user, model=model, use_cache=use_cache,
                            fake=fake, schema=schema, name=name, messages=messages)

    def complete_tools(self, *, call_type: str, messages: list[dict], tools: list[dict], model: str | None = None,
                       use_cache: bool | None = None, fake: bool | None = None,
                       tool_choice: str | dict = "auto") -> tuple[CallResult, list[dict]]:
        """One tool-calling round, traced (T152, old T016); see _complete_tools. `tool_choice` stays "auto" except
        when a caller must have one tool called (Plux's deeper pass forces search_notes, 6 Dec)."""
        r, calls = self._complete_tools(call_type=call_type, messages=messages, tools=tools, model=model,
                                        use_cache=use_cache, fake=fake, tool_choice=tool_choice)
        _trace_after(call_type, r)
        return r, calls

    def _complete_tools(self, *, call_type: str, messages: list[dict], tools: list[dict], model: str | None = None,
                        use_cache: bool | None = None, fake: bool | None = None,
                        tool_choice: str | dict = "auto") -> tuple[CallResult, list[dict]]:
        """One tool-calling round (Part 4 §4.2), ported from 6.1's `_call_tools` onto this door's kwargs, cache, cap
        and log. Sends tool_choice="auto" and parallel_tool_calls=False. Returns the call and the tool calls asked
        for, each {id, name, arguments: dict, raw}; arguments that aren't a JSON object come back as {"_unparsed"}.
        Never raises. Fake mode asks for no tool, so a fake loop ends at once."""
        messages = _redacted_messages(call_type, messages)
        effort = self.effort_for(call_type)
        use_cache = self.cache_ok(call_type, use_cache)
        use_fake = self.s.llm_fake if fake is None else fake
        chosen, note = self.model_for(call_type, model)
        system, user = flatten_for_log(messages)
        why = self.unregistered(call_type)
        if why:
            return self._fail(call_type, chosen or "(none)", effort, system, user, why, note), []
        if not use_fake:
            if not chosen:
                return self._fail(call_type, "(none)", effort, system, user, "No model set. Set LLM_MODEL.", note), []
            if chosen not in self.s.models:
                return self._fail(call_type, chosen, effort, system, user,
                                  f"Model '{chosen}' isn't in the allowed list (LLM_MODEL / LLM_MODELS).", note), []
        chosen = chosen or "fake"
        tools_hash = hashlib.sha256(json.dumps([tools, tool_choice] if tool_choice != "auto" else tools,
                                               sort_keys=True).encode("utf-8")).hexdigest()[:16]
        key = _scoped(cache_key_messages(chosen, messages, "tools", use_fake, effort, tools_hash), call_type)
        if use_cache:
            hit = self.store.cache_get(key)
            if hit:
                try:
                    got = json.loads(hit["text"])
                except ValueError:
                    got = {"text": hit["text"], "tool_calls": []}
                r = self._log(call_type, chosen, effort, system, user, got.get("text", ""), hit.get("thinking"), True,
                              None, 0, hit["input_tokens"], hit["output_tokens"], hit.get("reasoning_tokens"), 0.0,
                              True, use_fake, 0, "cached", note)
                return r, list(got.get("tool_calls") or [])
        if use_fake:
            text, tin, tout = fake_text(chosen, system, user)
            return self._log(call_type, chosen, effort, system, user, text, None, True, None, 0, tin, tout, None, 0.0,
                             False, True, 1, "stop", note), []
        capped = self.cap_error() or self.provider_gate(chosen)
        if capped:
            return self._fail(call_type, chosen, effort, system, user, capped, note), []
        kwargs = self._kwargs(chosen, system, user, None, None, effort, messages=messages, call_type=call_type)
        kwargs.update(tools=tools, tool_choice=tool_choice, parallel_tool_calls=False)
        completion = limited(self._completion or _litellm_completion())  # 04i §4: slots counted in Postgres
        started = time.monotonic()
        attempts, retries, last_error, waited = 0, 0, "", 0.0
        while True:
            attempts += 1
            try:
                resp = completion(**kwargs)
            except Exception as e:  # noqa: BLE001
                last_error = f"{type(e).__name__}: {str(e)[:300]}"
                delay = retry_delay(e, retries)
                if type(e).__name__ in RETRYABLE and retries < self.s.llm_max_retries \
                        and self.may_retry(call_type, started, waited, delay):
                    self._sleep(delay)
                    waited += delay
                    retries += 1
                    continue
                break
            else:
                ms = int((time.monotonic() - started) * 1000)
                choice = resp.choices[0]
                text = getattr(choice.message, "content", None) or ""
                calls = tool_calls_of(choice.message)
                finish = getattr(choice, "finish_reason", None)
                tin, tout = usage_of(resp)
                cost = cost_of(resp)
                if use_cache:
                    self.store.cache_put(key, chosen, json.dumps({"text": text, "tool_calls": calls}), tin, tout, cost,
                                         thinking_of(choice.message), reasoning_tokens_of(resp), _student_of_call())
                r = self._log(call_type, chosen, effort, system, user, text, thinking_of(choice.message), True, None,
                              ms, tin, tout, reasoning_tokens_of(resp), cost, False, False, attempts, finish, note,
                              cache_read=cache_read_of(resp))
                self.provider_result(chosen, True)
                return r, calls
        self.provider_result(chosen, False, last_error)
        ms = int((time.monotonic() - started) * 1000)
        return self._log(call_type, chosen, effort, system, user, "", None, False, last_error, ms, None, None, None,
                         None, False, False, attempts, None, note), []

    def stream_messages(self, *, call_type: str, messages: list[dict], model: str | None = None,
                        use_cache: bool | None = None, fake: bool | None = None) -> "StreamCall":
        """Text pieces as they arrive; `.result` holds the logged call once the iteration ends (also if the caller
        stops early). Retries only before the first piece. A cache hit yields the stored text once; fake mode yields
        a fixed reply in three pieces."""
        return StreamCall(self, call_type, _redacted_messages(call_type, messages), model,
                          self.cache_ok(call_type, use_cache), fake)

    def embed(self, texts: list[str], call_type: str = "embed_rows", student_id: str | None = None,
              timeout_s: float = 10.0, max_chars: int = 2000) -> "EmbedResult | None":
        """One batched embedding call through LiteLLM (memory-architecture-v2 §3). None when EMBEDDING_MODEL is
        empty, over LLM_EMBED_DAILY_CAP, on timeout or on error: callers fall back to full text. The log keeps a hash
        of the input, never the text, so Forget has nothing to blank here."""
        from ..config import get_memory_settings

        ms = get_memory_settings()
        texts, hits = redact.strings([(t or "")[:max_chars] for t in texts])
        _note_redactions(hits)
        digest = "sha256:" + hashlib.sha256("\n".join(texts).encode("utf-8")).hexdigest()
        token = _call_meta.set({**(_call_meta.get() or {}), **({"student_id": student_id} if student_id else {})})
        try:
            started = time.monotonic()
            why = self.unregistered(call_type)
            if why:
                self._log(call_type, ms.embedding_model or "(none)", "", "", digest, "", None, False, why, 0, None,
                          None, None, None, False, bool(self.s.llm_fake), 0, None)
                return None
            if self.s.llm_fake:
                vecs = [fake_vector(t) for t in texts]
                self._log(call_type, "fake@768", "", "", digest, "", None, True, None, 0,
                          sum(len(t.split()) for t in texts), 0, None, 0.0, False, True, 1, "stop")
                return EmbedResult(vecs, "fake@768")
            # T156 (E7): every None below is a fallback (the caller searches on word match, or a job retries), so each
            # is counted; the gate counts its own (no_key, breaker_open)
            if not ms.embedding_model:
                _degraded("embedding", f"off:{call_type}")
                return None
            if ms.embed_daily_cap and self.store.embed_calls_today() >= ms.embed_daily_cap:
                _degraded("embedding", f"daily_cap:{call_type}")
                return None
            gate = self.provider_gate(ms.embedding_model)
            if gate:
                self._log(call_type, ms.embedding_model, "", "", digest, "", None, False, gate, 0, None, None, None,
                          None, False, False, 0, None)
                return None
            kw: dict[str, Any] = {"model": ms.embedding_model, "input": texts, "timeout": timeout_s,
                                  "dimensions": ms.embedding_dim}
            if self.s.llm_api_key:
                kw["api_key"] = self.s.llm_api_key
            if self.s.llm_api_base:
                kw["api_base"] = self.s.llm_api_base
            try:
                import litellm

                resp = litellm.embedding(**kw)
                vecs = [normalise(list(_get(d, "embedding"))) for d in (_get(resp, "data") or [])]
            except Exception as e:  # noqa: BLE001
                err = f"{type(e).__name__}: {str(e)[:300]}"
                _degraded("embedding", f"error:{call_type}:{type(e).__name__}")
                self.provider_result(ms.embedding_model, False, err)
                self._log(call_type, ms.embedding_model, "", "", digest, "", None, False,
                          err, int((time.monotonic() - started) * 1000), None, None,
                          None, None, False, False, 1, None)
                return None
            self.provider_result(ms.embedding_model, True)
            if len(vecs) != len(texts) or not vecs or not vecs[0]:
                _degraded("embedding", f"short_reply:{call_type}")
                return None
            if ms.embedding_dim and any(len(v) != ms.embedding_dim for v in vecs):
                # audit L3: a vector of the wrong size would be stored under @<dims> and compared with the seed's
                _degraded("embedding", f"wrong_size:{len(vecs[0])}!={ms.embedding_dim}")
                self._log(call_type, ms.embedding_model, "", "", digest, "", None, False,
                          f"embedding size {len(vecs[0])}, expected {ms.embedding_dim} (EMBEDDING_DIMENSIONS)",
                          int((time.monotonic() - started) * 1000), None, None, None, None, False, False, 1, None)
                return None
            tin, _ = usage_of(resp)
            logged = self._log(call_type, ms.embedding_model, "", "", digest, "", None, True, None,
                               int((time.monotonic() - started) * 1000), tin, 0, None, cost_of(resp), False, False, 1,
                               "stop")
            _trace_after(call_type, logged)  # T152 (old T016): embeddings are traced too; no text, ever
            return EmbedResult(vecs, f"{ms.embedding_model}@{len(vecs[0])}")
        finally:
            _call_meta.reset(token)

    def effort_for(self, call_type: str) -> str:
        """The student's pick for this request on the call types the registry marks (the reply the student reads,
        R-046: it beats LLM_EFFORT_BY_CALL, so a per-call low never overrides the picker), else LLM_EFFORT_BY_CALL for
        this call type, else LLM_REASONING_EFFORT. A pick never changes routing, the guard, memory or summaries."""
        spec = registry.get(call_type)
        pick = _effort_override.get() if (spec is None or spec.student_effort) else None
        return pick or self.s.llm_effort_by_call.get(call_type) or self.s.llm_reasoning_effort or ""

    def may_retry(self, call_type: str, started: float, waited: float, delay: float) -> bool:
        """R-176: a retry may not push the call past its call type's time (a chat reply answers within 12 s); past it
        the caller's code fallback answers instead."""
        spec = registry.get(call_type)
        limit = spec.retry_s if spec else registry.BACKGROUND_S
        return (time.monotonic() - started) + waited + delay <= limit

    def allowed_models(self) -> list[str]:
        return self.s.models

    def markers_for(self, model: str) -> bool:
        """Cache markers only where they help: an Anthropic-family model that LiteLLM says caches prompts. Other
        providers cache prefixes on their own, so nothing is sent (LLM_CACHE_MARKERS=auto|off)."""
        from ..config import get_chat_settings

        if get_chat_settings().cache_markers == "off" or not model:
            return False
        if "anthropic" not in model and "claude" not in model:
            return False
        try:
            import litellm

            return bool(litellm.supports_prompt_caching(model=model))
        except Exception:  # noqa: BLE001
            return False

    def model_for(self, call_type: str, explicit: str | None = None) -> tuple[str, str | None]:
        """The model for a call: the caller's own pick, else LLM_MODEL_BY_CALL for this call type, else LLM_MODEL.
        A by-call model that isn't in the allowed list is ignored, and the second value says why (it is logged)."""
        if explicit:
            return explicit, None
        routed = self.s.llm_model_by_call.get(call_type)
        if routed and routed in self.s.models:
            return routed, None
        note = (f"LLM_MODEL_BY_CALL names '{routed}' for '{call_type}', which isn't in the allowed list "
                "(LLM_MODEL / LLM_MODELS); LLM_MODEL was used.") if routed else None
        return self.s.llm_model, note

    # -- internals -----------------------------------------------------------------------------
    def _traced(self, *, call_type: str, system: str, user: str, model: str | None, use_cache: bool | None,
                fake: bool | None, schema: dict | None, name: str | None,
                messages: list[dict] | None = None) -> tuple[CallResult, Any]:
        """One Langfuse generation around the call (a no-op when tracing is off), nested under the request."""
        system, h1 = redact.text(system)
        user, h2 = redact.text(user)
        _note_redactions({**h1, **{k: h1.get(k, 0) + v for k, v in h2.items()}})
        messages = _redacted_messages(call_type, messages)
        effort = self.effort_for(call_type)
        params: dict[str, Any] = {"reasoning_effort": effort} if effort else {}
        params["max_tokens"] = self.s.max_tokens_for(effort)
        meta = {"call_type": call_type, "schema": name, "effort": effort or "default"}
        with tracing.observe(f"llm.{call_type}", as_type="generation", model=self.model_for(call_type, model)[0] or None,
                             input=_messages_in(system, user), metadata=meta, model_parameters=params) as gen:
            result = self._call(call_type=call_type, system=system, user=user, model=model, effort=effort,
                                use_cache=self.cache_ok(call_type, use_cache), fake=fake,
                                schema=schema, name=name, messages=messages)
            parsed = None
            if schema is not None and result.ok:
                try:
                    parsed = parse_json(result.text)
                except ValueError as e:
                    result.ok, result.error = False, str(e)
            _trace_result(gen, result, schema is not None)
        bucket = _collected.get()
        if bucket is not None:
            bucket.append(result)
        return result, parsed

    def _call(self, *, call_type: str, system: str, user: str, model: str | None, effort: str, use_cache: bool,
              fake: bool | None, schema: dict | None, name: str | None,
              messages: list[dict] | None = None) -> CallResult:
        use_fake = self.s.llm_fake if fake is None else fake
        chosen, note = self.model_for(call_type, model)
        why = self.unregistered(call_type)
        if why:
            return self._fail(call_type, chosen or "(none)", effort, system, user, why, note)
        if not use_fake:
            if not chosen:
                return self._fail(call_type, "(none)", effort, system, user, "No model set. Set LLM_MODEL.", note)
            if chosen not in self.s.models:
                return self._fail(call_type, chosen, effort, system, user,
                                  f"Model '{chosen}' isn't in the allowed list (LLM_MODEL / LLM_MODELS).", note)
        chosen = chosen or "fake"

        key = _scoped(cache_key_messages(chosen, messages, name, use_fake, effort) if messages is not None
                      else cache_key(chosen, system, user, name, use_fake, effort), call_type)
        if use_cache:
            hit = self.store.cache_get(key)
            if hit:
                return self._log(call_type, chosen, effort, system, user, hit["text"], hit.get("thinking"), True,
                                 None, 0, hit["input_tokens"], hit["output_tokens"], hit.get("reasoning_tokens"),
                                 0.0, True, use_fake, 0, "cached", note)

        if use_fake:
            started = time.monotonic()
            if schema is not None:
                text = fake_json_dict(schema)
                tin, tout = len((system + user).split()), len(text.split())
            else:
                text, tin, tout = fake_text(chosen, system, user)
            ms = int((time.monotonic() - started) * 1000)
            if use_cache:
                self.store.cache_put(key, chosen, text, tin, tout, 0.0)
            return self._log(call_type, chosen, effort, system, user, text, None, True, None, ms, tin, tout, None,
                             0.0, False, True, 1, "stop", note)

        capped = self.cap_error() or self.provider_gate(chosen)
        if capped:
            return self._fail(call_type, chosen, effort, system, user, capped, note)

        return self._real(call_type, chosen, effort, system, user, schema, name, key, use_cache, note, messages)

    def cap_error(self) -> str | None:
        """The daily caps: all real calls (LLM_DAILY_CAP), and per student when LLM_STUDENT_DAILY_CAP is set."""
        if self.store.real_calls_today() >= self.s.llm_daily_cap:
            return f"Daily cap of {self.s.llm_daily_cap} real calls reached (LLM_DAILY_CAP)."
        from ..config import get_chat_settings

        cap = get_chat_settings().student_daily_cap
        sid = _student_of_call()
        if cap and sid and self.store.real_calls_today(sid) >= cap:
            return f"Daily cap of {cap} real calls for this student reached (LLM_STUDENT_DAILY_CAP)."
        return None

    def _real(self, call_type: str, model: str, effort: str, system: str, user: str, schema: dict | None,
              name: str | None, key: str, use_cache: bool, note: str | None = None,
              messages: list[dict] | None = None) -> CallResult:
        # R-177: a model the start-up probe saw fail strict JSON schema goes straight to JSON mode, instead of a
        # refused first try on every call
        kwargs = self._kwargs(model, system, user, schema, name, effort, messages=messages, call_type=call_type,
                              json_mode=schema is not None and capabilities.probed_off(model, "schema"))
        completion = limited(self._completion or _litellm_completion())  # 04i §4: slots counted in Postgres
        started = time.monotonic()
        attempts, retries, last_error, waited = 0, 0, "", 0.0
        while True:
            attempts += 1
            try:
                resp = completion(**kwargs)
            except Exception as e:  # noqa: BLE001 - every provider failure becomes a logged result
                if schema is not None and type(e).__name__ == "BadRequestError" \
                        and kwargs["response_format"].get("type") == "json_schema":
                    # Some providers lack json_schema: JSON mode with the schema in the prompt instead (not a retry).
                    kwargs = self._kwargs(model, system, user, schema, name, effort, json_mode=True, messages=messages,
                                          call_type=call_type)
                    continue
                last_error = f"{type(e).__name__}: {str(e)[:300]}"
                delay = retry_delay(e, retries)
                if type(e).__name__ in RETRYABLE and retries < self.s.llm_max_retries \
                        and self.may_retry(call_type, started, waited, delay):
                    self._sleep(delay)
                    waited += delay
                    retries += 1
                    continue
                break
            else:
                ms = int((time.monotonic() - started) * 1000)
                choice = resp.choices[0]
                text = getattr(choice.message, "content", None) or ""
                thinking = thinking_of(choice.message)
                finish = getattr(choice, "finish_reason", None)
                tin, tout = usage_of(resp)
                rtok = reasoning_tokens_of(resp)
                cost = cost_of(resp)
                if use_cache and text and finish != "length":
                    self.store.cache_put(key, model, text, tin, tout, cost, thinking, rtok, _student_of_call())
                self.provider_result(model, True)
                return self._log(call_type, model, effort, system, user, text, thinking, True, None, ms, tin, tout,
                                 rtok, cost, False, False, attempts, finish, note, cache_read=cache_read_of(resp))
        self.provider_result(model, False, last_error)
        ms = int((time.monotonic() - started) * 1000)
        return self._log(call_type, model, effort, system, user, "", None, False, last_error, ms, None, None, None,
                         None, False, False, attempts, None, note)

    def _kwargs(self, model: str, system: str, user: str, schema: dict | None, name: str | None, effort: str,
                json_mode: bool = False, messages: list[dict] | None = None,
                call_type: str | None = None) -> dict[str, Any]:
        if messages is not None:
            msgs = prepare_messages(model, messages, self.markers_for(model))
            if schema is not None and json_mode:
                msgs = _append_to_system(msgs, "\n\nReply with one JSON object only, matching this schema:\n"
                                         + json.dumps(schema))
        else:
            sys_text = system
            if schema is not None and json_mode:
                sys_text += "\n\nReply with one JSON object only, matching this schema:\n" + json.dumps(schema)
            msgs = [{"role": "system", "content": sys_text}, {"role": "user", "content": user}]
        kw: dict[str, Any] = {
            "model": model,
            "timeout": self.s.timeout_for(effort),
            "max_tokens": self.s.max_tokens_for(effort),
            "messages": msgs,
        }
        spec = registry.get(call_type or "")
        if spec is not None and spec.max_tokens:  # the call type's own cap (set by the tune plan), R-269
            kw["max_tokens"] = spec.max_tokens
        if effort:
            kw["reasoning_effort"] = effort  # reasoning models take only their default temperature
        elif self.s.llm_send_temperature:
            kw["temperature"] = 0
        if schema is not None:
            kw["response_format"] = {"type": "json_object"} if json_mode else {
                "type": "json_schema", "json_schema": {"name": name or "reply", "schema": schema, "strict": True}}
        if self.s.llm_api_key:
            kw["api_key"] = self.s.llm_api_key
        if self.s.llm_api_base:
            kw["api_base"] = self.s.llm_api_base
        if model.startswith("openrouter/"):
            extra: dict[str, Any] = {"usage": {"include": True}}  # OpenRouter reports the call's real cost
            if self.s.openrouter_data_collection:
                extra["provider"] = {"data_collection": self.s.openrouter_data_collection}
            kw["extra_body"] = extra
        _check_params(model, kw)
        return kw

    def _fail(self, call_type: str, model: str, effort: str, system: str, user: str, error: str,
              note: str | None = None) -> CallResult:
        return self._log(call_type, model, effort, system, user, "", None, False, error, 0, None, None, None, None,
                         False, False, 0, None, note)

    def _log(self, call_type: str, model: str, effort: str, system: str, user: str, text: str, thinking: str | None,
             ok: bool, error: str | None, latency_ms: int, tin: int | None, tout: int | None, rtok: int | None,
             cost: float | None, cached: bool, fake: bool, attempts: int, finish: str | None,
             note: str | None = None, cache_read: int | None = None) -> CallResult:
        created = now_iso()
        req = _request.get()
        meta = _call_meta.get() or {}
        kind = error_kind_of(error) if not ok else None
        hidden = bool(meta.get("off_record"))  # T154: the row keeps type, model, tokens and cost for the caps; no text,
        if hidden:                             # no student, no thread
            system, user, log_text, log_thinking = "", "", "", None
        else:
            log_text, log_thinking = text, thinking
        spec = registry.get(call_type)
        if ok and not cached and not fake and cost is None and model != "fake" and not (spec and spec.kind == "embed"):
            _degraded("cost", f"unknown:{model}")  # kept as None (no made-up price), but counted (audit P8)
        est = meta.get("est_tokens")
        if ok and not cached and not fake and tin and est:
            try:
                self.store.update_ratio(model, tin / max(int(est), 1))
            except Exception:  # noqa: BLE001 - a ratio is a nicety; never fail a call over it
                pass
        call_id = self.store.log_call({
            "created_at": created, "call_type": call_type, "model": model, "effort": effort or None,
            "system": system, "user": user, "text": log_text, "thinking": log_thinking, "ok": int(ok),
            "error": None if hidden else error,
            "latency_ms": latency_ms, "input_tokens": tin, "output_tokens": tout, "reasoning_tokens": rtok,
            "cost_usd": cost, "cached": int(cached), "fake": int(fake), "attempts": attempts,
            "request_id": None if hidden else (req.request_id if req else None), "route": req.route if req else None,
            "student_id": None if hidden else (meta.get("student_id") or (req.student_id if req else None)),
            "session_id": None if hidden else (req.session_id if req else None),
            "model_note": note,
            "sections": json.dumps(meta["sections"], sort_keys=True) if meta.get("sections") and not hidden else None,
            "cache_read_tokens": cache_read, "thread_id": None if hidden else meta.get("thread_id"),
            "turn_id": None if hidden else meta.get("turn_id"),
            "est_tokens": est, "error_kind": kind,
        })
        result = CallResult(call_id, call_type, model, effort, text, thinking, ok, error, latency_ms, tin, tout, rtok,
                            cost, cached, fake, attempts, finish, created, kind, cache_read)
        if req:
            req.add(result)
        return result


# -- leaks (audit 1 Dec, §5) --------------------------------------------------------------------------
def _degraded(kind: str, reason: str, n: int = 1) -> None:
    try:
        from prototype.api import degraded

        degraded.note(kind, reason, n)
    except Exception:  # noqa: BLE001 - the door also runs outside the app (tests, tools)
        pass


def _note_redactions(hits: dict[str, int]) -> None:
    for label, n in hits.items():
        _degraded("redacted", label, n)


def _redacted_messages(call_type: str, messages: list[dict] | None) -> list[dict] | None:
    out, hits = redact.messages(messages)
    _note_redactions(hits)
    return out


# Parameters the door sends that a provider may refuse. drop_params (llm.py) drops a refused one instead of failing
# the call; this makes the drop visible, once per model and parameter.
_WATCHED = ("reasoning_effort", "response_format", "temperature", "tools", "tool_choice", "parallel_tool_calls")
_checked: set[tuple[str, str]] = set()


def _check_params(model: str, kw: dict[str, Any]) -> None:
    todo = [p for p in _WATCHED if p in kw and (model, p) not in _checked]
    if not todo or model == "fake":
        return
    try:
        import litellm

        supported = litellm.get_supported_openai_params(model=model)
    except Exception:  # noqa: BLE001 - an id LiteLLM doesn't know: nothing to compare against
        supported = None
    for p in todo:
        _checked.add((model, p))
        if supported is not None and p not in supported:
            _degraded("params", f"dropped:{p}:{model}")


# -- helpers (pure, tested on their own) -----------------------------------------------------------
def _litellm_completion() -> Callable[..., Any]:
    import litellm

    return litellm.completion  # looked up per call, so tests can stub litellm.completion


def _content_ok() -> bool:
    """Prompt, reply and thinking text may go to a trace only with FUNDA_TRACE_CONTENT=1 (D015), and never from an
    off-the-record turn (T154)."""
    return tracing.content_on() and not off_record()


def _trace_after(call_type: str, r: "CallResult | None", structured: bool = False) -> None:
    """A generation for a call that was not wrapped while it ran (tool rounds, streamed replies, embeddings): model,
    tokens, cost, latency and outcome, recorded when it ends. No prompt (it isn't kept here). Never raises."""
    if r is None:
        return
    try:
        with tracing.observe(f"llm.{call_type}", as_type="generation", model=r.model or None, input=None,
                             metadata={"call_type": call_type, "traced": "after"}) as gen:
            _trace_result(gen, r, structured)
    except Exception:  # noqa: BLE001 - tracing must never break a call
        pass


def _messages_in(system: str, user: str) -> Any:
    """What a trace may hold of the prompt: the text only with FUNDA_TRACE_CONTENT=1 (D015), else sizes."""
    if _content_ok():
        return [{"role": "system", "content": system}, {"role": "user", "content": user}]
    return [{"role": "system", "chars": len(system)}, {"role": "user", "chars": len(user)}]


def _trace_result(gen: Any, r: CallResult, structured: bool) -> None:
    """Model, tokens, billed cost, time and thinking on the generation; retries, cache hits, the cap and failures
    as levels. Thinking text goes only with FUNDA_TRACE_CONTENT=1, like prompts and replies."""
    if gen is None:
        return
    level, message = None, None
    if not r.ok:
        level, message = ("WARNING" if r.error and r.error.startswith("Daily cap") else "ERROR"), r.error
    elif r.attempts > 1:
        level, message = "WARNING", f"succeeded after {r.attempts} attempts"
    usage = {k: v for k, v in (("input", r.input_tokens), ("output", r.output_tokens),
                                ("reasoning", r.reasoning_tokens)) if v is not None}
    content = _content_ok()
    fields: dict[str, Any] = {
        "model": r.model,
        "output": (r.text if content else {"chars": len(r.text)}) if r.ok else None,
        "usage_details": usage or None,
        "metadata": {"call_id": r.call_id, "cached": r.cached, "fake": r.fake, "attempts": r.attempts,
                     "latency_ms": r.latency_ms, "ok": r.ok, "effort": r.effort or "default",
                     "finish_reason": r.finish_reason,
                     "thinking": (r.thinking if content else {"chars": len(r.thinking or "")})},
    }
    if r.cost_usd is not None:
        fields["cost_details"] = {"total": r.cost_usd}
    if level:
        fields.update(level=level, status_message=(message or "")[:300])
    tracing.update(gen, **fields)
    if r.cached:
        tracing.score(gen, "cache_hit", True)
    if structured:
        tracing.score(gen, "schema_ok", r.ok)


@dataclass
class EmbedResult:
    vectors: list[list[float]]
    model_key: str  # "<EMBEDDING_MODEL>@<N>", the same format stream 4 stores in kg_vectors.model


def normalise(v: list[float]) -> list[float]:
    n = sum(x * x for x in v) ** 0.5
    return [x / n for x in v] if n else v


def fake_vector(text: str, dims: int = 768) -> list[float]:
    """LLM_FAKE: a deterministic hashed bag of words. Tests the plumbing, never quality."""
    v = [0.0] * dims
    for w in re.findall(r"[a-z0-9]+", (text or "").lower()):
        if len(w) >= 3:
            h = int(hashlib.md5(w.encode()).hexdigest(), 16)
            v[h % dims] += 1.0 if (h >> 8) % 2 else -1.0
    return normalise(v)


def _student_of_call() -> str | None:
    meta = _call_meta.get() or {}
    req = _request.get()
    return meta.get("student_id") or (req.student_id if req else None)


def _scoped(key: str, call_type: str) -> str:
    """A cache key private to the student the call is for, when the call type is student-scoped (registry): the same
    prompt for another student is a miss. Calls with no student (admin, the probe) keep the shared key."""
    spec = registry.get(call_type)
    sid = _student_of_call()
    if spec is not None and spec.scope == "student" and sid:
        return hashlib.sha256(f"{key}|student:{sid}".encode("utf-8")).hexdigest()
    return key


def flatten_for_log(messages: list[dict]) -> tuple[str, str]:
    """(system text, the rest as JSON) for the call log and the trace, from a message list."""
    sys_parts, rest = [], []
    for m in messages:
        c = m.get("content")
        text = c if isinstance(c, str) else "\n\n".join(b.get("text", "") for b in c or [])
        if m.get("role") == "system":
            sys_parts.append(text)
        else:
            rest.append({"role": m.get("role"), "content": text})
    return "\n\n".join(sys_parts), json.dumps(rest, ensure_ascii=False)


CACHE_SECTIONS = ("S2", "S4")  # the blocks that end the stable prefix (§2.8)


def prepare_messages(model: str, messages: list[dict], markers: bool) -> list[dict]:
    """What the provider gets: section tags removed; system blocks kept as blocks with cache_control on the last
    stable ones when the model caches prompts, else joined into one string."""
    out = []
    for m in messages:
        c = m.get("content")
        if isinstance(c, list) and any(b.get("type") == "image_url" for b in c):
            pass  # a photo goes to the provider as it is; joining the text parts would drop it (transcript_read)
        elif isinstance(c, list):
            blocks = [b for b in c if b.get("text")]
            if markers:
                stable = [i for i, b in enumerate(blocks) if b.get("section") in CACHE_SECTIONS]
                c = [{"type": "text", "text": b["text"],
                      **({"cache_control": {"type": "ephemeral"}} if i in stable else {})}
                     for i, b in enumerate(blocks)]
            else:
                c = "\n\n".join(b["text"] for b in blocks)
        extra = {k: v for k, v in m.items() if k not in ("role", "content", "section")}  # tool_calls, tool_call_id
        out.append({"role": m["role"], "content": c, **extra})
    return out


def _append_to_system(msgs: list[dict], extra: str) -> list[dict]:
    msgs = [dict(m) for m in msgs]
    s = msgs[0]
    if s["role"] != "system":
        return [{"role": "system", "content": extra.strip()}] + msgs
    if isinstance(s["content"], list):
        s["content"] = s["content"] + [{"type": "text", "text": extra.strip()}]
    else:
        s["content"] = s["content"] + extra
    return msgs


def cache_key_messages(model: str, messages: list[dict] | None, schema_name: str | None, fake: bool,
                       effort: str = "", tools_hash: str = "") -> str:
    """Same state in, same reply out (the rubric's re-run consistency): the key covers the whole message list."""
    raw = json.dumps([model, messages, schema_name, tools_hash, fake, effort], sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def cache_read_of(resp: Any) -> int | None:
    """Prompt tokens served from the provider's cache, under either name LiteLLM uses."""
    usage = getattr(resp, "usage", None)
    if usage is None:
        return None
    details = _get(usage, "prompt_tokens_details")
    n = _get(details, "cached_tokens") if details is not None else None
    if n is None:
        n = _get(usage, "cache_read_input_tokens")
    return int(n) if isinstance(n, (int, float)) else None


FAKE_STREAM = ("This is a fake reply from the test model. ", "It arrives in three pieces. ",
               "Nothing in it is real.")
# The fake model "thinks" only above low effort, so tests can see the thinking events without a provider.
FAKE_THINKING = "The fake model is thinking about the question before it answers."


class StreamCall:
    """One streamed call. Iterate for text pieces, or `events()` for ("thinking"|"text", piece) in the order they
    arrive; `result` is the logged CallResult afterwards. Use one or the other, once."""

    def __init__(self, door: "ModelDoor", call_type: str, messages: list[dict], model: str | None, use_cache: bool,
                 fake: bool | None) -> None:
        self.door, self.call_type, self.messages, self.model = door, call_type, messages, model
        self.use_cache, self.fake = use_cache, fake
        self.result: CallResult | None = None
        self._gen = self._traced_run()

    def _traced_run(self):
        """T152 (old T016): a streamed reply is traced too, once it ends, or is stopped early."""
        try:
            yield from self._run()
        finally:
            _trace_after(self.call_type, self.result)

    def __iter__(self):
        return (piece for kind, piece in self._gen if kind == "text")

    def events(self):
        return self._gen

    def close(self) -> None:
        self._gen.close()

    def _run(self):
        d, s = self.door, self.door.s
        effort = d.effort_for(self.call_type)
        use_fake = s.llm_fake if self.fake is None else self.fake
        chosen, note = d.model_for(self.call_type, self.model)
        system, user = flatten_for_log(self.messages)
        why = d.unregistered(self.call_type)
        if why:
            self.result = d._fail(self.call_type, chosen or "(none)", effort, system, user, why, note)
            return
        if not use_fake:
            if not chosen:
                self.result = d._fail(self.call_type, "(none)", effort, system, user, "No model set. Set LLM_MODEL.", note)
                return
            if chosen not in s.models:
                self.result = d._fail(self.call_type, chosen, effort, system, user,
                                      f"Model '{chosen}' isn't in the allowed list (LLM_MODEL / LLM_MODELS).", note)
                return
        chosen = chosen or "fake"
        key = _scoped(cache_key_messages(chosen, self.messages, None, use_fake, effort), self.call_type)
        if self.use_cache:
            hit = d.store.cache_get(key)
            if hit:
                self.result = d._log(self.call_type, chosen, effort, system, user, hit["text"], hit.get("thinking"),
                                     True, None, 0, hit["input_tokens"], hit["output_tokens"],
                                     hit.get("reasoning_tokens"), 0.0, True, use_fake, 0, "cached", note)
                if hit.get("thinking"):
                    yield ("thinking", hit["thinking"])
                yield ("text", hit["text"])
                return
        if use_fake:
            started = time.monotonic()
            thinking = FAKE_THINKING if effort in ("medium", "high") else None
            if thinking:
                yield ("thinking", thinking)
            for piece in FAKE_STREAM:
                yield ("text", piece)
            text = "".join(FAKE_STREAM)
            if self.use_cache:
                d.store.cache_put(key, chosen, text, len((system + user).split()), len(text.split()), 0.0, thinking,
                                  None, _student_of_call())
            self.result = d._log(self.call_type, chosen, effort, system, user, text, thinking, True, None,
                                 int((time.monotonic() - started) * 1000), len((system + user).split()),
                                 len(text.split()), None, 0.0, False, True, 1, "stop", note)
            return
        capped = d.cap_error() or d.provider_gate(chosen)
        if capped:
            self.result = d._fail(self.call_type, chosen, effort, system, user, capped, note)
            return
        yield from self._real(chosen, effort, system, user, key, note)

    def _real(self, model: str, effort: str, system: str, user: str, key: str, note: str | None):
        d = self.door
        kwargs = d._kwargs(model, system, user, None, None, effort, messages=self.messages, call_type=self.call_type)
        kwargs.update(stream=True, stream_options={"include_usage": True})
        completion = limited(d._completion or _litellm_completion())  # 04i §4
        started = time.monotonic()
        attempts, retries, last_error, waited = 0, 0, "", 0.0
        parts: list[str] = []
        chunks: list[Any] = []
        try:
            while True:
                attempts += 1
                try:
                    for chunk in completion(**kwargs):
                        chunks.append(chunk)
                        think = _delta_thinking(chunk)
                        if think:
                            yield ("thinking", think)
                        piece = _delta_text(chunk)
                        if piece:
                            parts.append(piece)
                            yield ("text", piece)
                except GeneratorExit:
                    raise
                except Exception as e:  # noqa: BLE001
                    last_error = f"{type(e).__name__}: {str(e)[:300]}"
                    delay = retry_delay(e, retries)
                    if not parts and type(e).__name__ in RETRYABLE and retries < d.s.llm_max_retries \
                            and d.may_retry(self.call_type, started, waited, delay):
                        d._sleep(delay)
                        waited += delay
                        retries += 1
                        chunks = []
                        continue
                    break
                else:
                    ms = int((time.monotonic() - started) * 1000)
                    full = _rebuild(chunks, kwargs["messages"])
                    text = "".join(parts)
                    finish = _finish_of(chunks)
                    tin, tout = usage_of(full) if full is not None else (None, None)
                    rtok = reasoning_tokens_of(full) if full is not None else None
                    cost = cost_of(full) if full is not None else None
                    thinking = None
                    if full is not None and getattr(full, "choices", None):
                        thinking = thinking_of(full.choices[0].message)
                    if self.use_cache and text and finish != "length":
                        d.store.cache_put(key, model, text, tin, tout, cost, thinking, rtok, _student_of_call())
                    self.result = d._log(self.call_type, model, effort, system, user, text, thinking, True, None, ms,
                                         tin, tout, rtok, cost, False, False, attempts, finish, note,
                                         cache_read=cache_read_of(full) if full is not None else None)
                    d.provider_result(model, True)
                    return
            d.provider_result(model, False, last_error)
            ms = int((time.monotonic() - started) * 1000)
            self.result = d._log(self.call_type, model, effort, system, user, "".join(parts), None, False, last_error,
                                 ms, None, None, None, None, False, False, attempts, None, note)
        except GeneratorExit:  # the caller stopped reading (a sentence failed a check): log what was read
            ms = int((time.monotonic() - started) * 1000)
            full = _rebuild(chunks, kwargs["messages"]) if chunks else None
            tin, tout = usage_of(full) if full is not None else (None, None)
            self.result = d._log(self.call_type, model, effort, system, user, "".join(parts), None, True, None, ms,
                                 tin, tout, None, cost_of(full) if full is not None else None, False, False, attempts,
                                 "aborted", note)
            raise


def tool_calls_of(msg: Any) -> list[dict[str, Any]]:
    """The tool calls on a reply message, dict or object form. Arguments that aren't a JSON object come back as
    {"_unparsed": raw}, so the executor can answer with an error the model can act on."""
    raw_calls = _get(msg, "tool_calls") or []
    out = []
    for n, c in enumerate(raw_calls):
        fn = _get(c, "function") or {}
        raw = _get(fn, "arguments") or "{}"
        try:
            args = json.loads(raw) if isinstance(raw, str) else dict(raw)
            if not isinstance(args, dict):
                args = {"_unparsed": raw}
        except (ValueError, TypeError):
            args = {"_unparsed": raw}
        out.append({"id": _get(c, "id") or f"call_{n}", "name": _get(fn, "name") or "", "arguments": args,
                    "raw": raw if isinstance(raw, str) else json.dumps(raw)})
    return out


def _delta_text(chunk: Any) -> str:
    choices = _get(chunk, "choices") or []
    if not choices:
        return ""
    delta = _get(choices[0], "delta")
    c = _get(delta, "content") if delta is not None else None
    return c if isinstance(c, str) else ""


def _delta_thinking(chunk: Any) -> str:
    """A piece of the model's reasoning, as LiteLLM streams it (`reasoning_content`), else a thinking block's text."""
    choices = _get(chunk, "choices") or []
    if not choices:
        return ""
    delta = _get(choices[0], "delta")
    if delta is None:
        return ""
    c = _get(delta, "reasoning_content")
    if not c:
        blocks = _get(delta, "thinking_blocks") or []
        c = "".join(b.get("thinking", "") for b in blocks if isinstance(b, dict))
    return c if isinstance(c, str) else ""


def _finish_of(chunks: list[Any]) -> str | None:
    for ch in reversed(chunks):
        choices = _get(ch, "choices") or []
        if choices and _get(choices[0], "finish_reason"):
            return _get(choices[0], "finish_reason")
    return None


def _rebuild(chunks: list[Any], messages: list[dict]) -> Any:
    """The whole response from the chunks (usage, cost, thinking). None if LiteLLM can't rebuild it."""
    if not chunks:
        return None
    try:
        import litellm

        return litellm.stream_chunk_builder(chunks, messages=messages)
    except Exception:  # noqa: BLE001 - a test stub's chunks, or a provider LiteLLM can't rebuild
        return None


def cache_key(model: str, system: str, user: str, schema_name: str | None, fake: bool, effort: str = "") -> str:
    """A different effort can give a different answer, so it is part of the key."""
    raw = json.dumps([model, system, user, schema_name, fake, effort], sort_keys=True)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def retry_delay(error: Exception, attempt: int) -> float:
    """Retry-After from the provider when it gives one, else 2, 4, 8… seconds. Capped."""
    headers = getattr(getattr(error, "response", None), "headers", None) or {}
    raw = headers.get("retry-after") if hasattr(headers, "get") else None
    try:
        delay = float(raw) if raw is not None else 2.0 ** (attempt + 1)
    except (TypeError, ValueError):
        delay = 2.0 ** (attempt + 1)
    return min(max(delay, 0.0), MAX_BACKOFF_S)


def _get(obj: Any, key: str) -> Any:
    return obj.get(key) if isinstance(obj, dict) else getattr(obj, key, None)


def usage_of(resp: Any) -> tuple[int | None, int | None]:
    usage = getattr(resp, "usage", None)
    if usage is None:
        return None, None
    return _get(usage, "prompt_tokens"), _get(usage, "completion_tokens")


def reasoning_tokens_of(resp: Any) -> int | None:
    usage = getattr(resp, "usage", None)
    details = _get(usage, "completion_tokens_details") if usage is not None else None
    n = _get(details, "reasoning_tokens") if details is not None else None
    return int(n) if isinstance(n, (int, float)) else None


def thinking_of(msg: Any) -> str | None:
    """The model's readable reasoning, as LiteLLM normalises it (`reasoning_content`), else Anthropic-style
    thinking blocks. Providers that keep reasoning hidden give None: never invented."""
    text = _get(msg, "reasoning_content")
    if not text:
        blocks = _get(msg, "thinking_blocks") or []
        text = "\n\n".join(b.get("thinking", "") for b in blocks if isinstance(b, dict) and b.get("thinking"))
    return text.strip() if isinstance(text, str) and text.strip() else None


def cost_of(resp: Any) -> float | None:
    """The call's cost in USD: OpenRouter's billed figure first, then LiteLLM's own, then its price-list estimate."""
    usage = getattr(resp, "usage", None)
    cost = _get(usage, "cost") if usage is not None else None
    if cost is None:
        hidden = getattr(resp, "_hidden_params", None) or {}
        cost = hidden.get("response_cost") if isinstance(hidden, dict) else None
    if cost is None:
        try:
            import litellm

            cost = litellm.completion_cost(completion_response=resp)
        except Exception:  # noqa: BLE001 - unknown price for this model is fine
            return None
    try:
        return float(cost)
    except (TypeError, ValueError):
        return None


def parse_json(text: str) -> dict:
    """One repair only: strip prose or code fences around the object. Never re-prompts."""
    m = re.search(r"\{.*\}", text, re.S)
    try:
        out = json.loads(m.group(0) if m else text)
    except ValueError as e:
        raise ValueError(f"Reply wasn't JSON: {str(e)[:200]}") from e
    if not isinstance(out, dict):
        raise ValueError("Reply wasn't a JSON object")
    return out
