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
- the reasoning effort can be set per request (`effort_override`, from the chat's low/medium/high switch). A per-call
  setting in LLM_EFFORT_BY_CALL still wins, so routing and summaries stay cheap;
- the model's thinking (LiteLLM's `reasoning_content`) and its reasoning-token count come back on every result;
- JSON schemas can be plain dicts (the prototype's REPLY_SCHEMA), sent as strict json_schema with a json_object
  fallback, as `app/llm/client.py` did;
- the model can be set per call type (LLM_MODEL_BY_CALL; it must be in the allowed list, else LLM_MODEL is used and the
  log row says why), so cheap work such as the console's summaries can run on a cheap model;
- each log row says which API request, route, student and session made the call (a contextvar set by perf.py);
- no `temperature` unless LLM_SEND_TEMPERATURE is set (GPT-6 Luna refuses it); token cap and timeout grow with effort.
The 6.1 tool-calling step (`complete_tools`) is not ported: the prototype has no agent loop.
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
from .store import Store, now_iso  # noqa: E402

RETRYABLE = ("RateLimitError", "Timeout", "ServiceUnavailableError", "InternalServerError", "APIConnectionError")
MAX_BACKOFF_S = 30.0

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

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class ModelDoor:
    def __init__(self, settings: DoorSettings, store: Store, completion_fn: Callable[..., Any] | None = None,
                 sleep_fn: Callable[[float], None] = time.sleep) -> None:
        self.s = settings
        self.store = store
        self._completion = completion_fn
        self._sleep = sleep_fn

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

    def effort_for(self, call_type: str) -> str:
        """LLM_EFFORT_BY_CALL for this call type, else the student's pick for this request, else LLM_REASONING_EFFORT."""
        return (self.s.llm_effort_by_call.get(call_type) or _effort_override.get()
                or self.s.llm_reasoning_effort or "")

    def allowed_models(self) -> list[str]:
        return self.s.models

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
                fake: bool | None, schema: dict | None, name: str | None) -> tuple[CallResult, Any]:
        """One Langfuse generation around the call (a no-op when tracing is off), nested under the request."""
        effort = self.effort_for(call_type)
        params: dict[str, Any] = {"reasoning_effort": effort} if effort else {}
        params["max_tokens"] = self.s.max_tokens_for(effort)
        meta = {"call_type": call_type, "schema": name, "effort": effort or "default"}
        with tracing.observe(f"llm.{call_type}", as_type="generation", model=self.model_for(call_type, model)[0] or None,
                             input=_messages_in(system, user), metadata=meta, model_parameters=params) as gen:
            result = self._call(call_type=call_type, system=system, user=user, model=model, effort=effort,
                                use_cache=self.s.llm_cache if use_cache is None else use_cache, fake=fake,
                                schema=schema, name=name)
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
              fake: bool | None, schema: dict | None, name: str | None) -> CallResult:
        use_fake = self.s.llm_fake if fake is None else fake
        chosen, note = self.model_for(call_type, model)
        if not use_fake:
            if not chosen:
                return self._fail(call_type, "(none)", effort, system, user, "No model set. Set LLM_MODEL.", note)
            if chosen not in self.s.models:
                return self._fail(call_type, chosen, effort, system, user,
                                  f"Model '{chosen}' isn't in the allowed list (LLM_MODEL / LLM_MODELS).", note)
        chosen = chosen or "fake"

        key = cache_key(chosen, system, user, name, use_fake, effort)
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

        if self.store.real_calls_today() >= self.s.llm_daily_cap:
            return self._fail(call_type, chosen, effort, system, user,
                              f"Daily cap of {self.s.llm_daily_cap} real calls reached (LLM_DAILY_CAP).", note)

        return self._real(call_type, chosen, effort, system, user, schema, name, key, use_cache, note)

    def _real(self, call_type: str, model: str, effort: str, system: str, user: str, schema: dict | None,
              name: str | None, key: str, use_cache: bool, note: str | None = None) -> CallResult:
        kwargs = self._kwargs(model, system, user, schema, name, effort)
        completion = self._completion or _litellm_completion()
        started = time.monotonic()
        attempts, retries, last_error = 0, 0, ""
        while True:
            attempts += 1
            try:
                resp = completion(**kwargs)
            except Exception as e:  # noqa: BLE001 - every provider failure becomes a logged result
                if schema is not None and type(e).__name__ == "BadRequestError" \
                        and kwargs["response_format"].get("type") == "json_schema":
                    # Some providers lack json_schema: JSON mode with the schema in the prompt instead (not a retry).
                    kwargs = self._kwargs(model, system, user, schema, name, effort, json_mode=True)
                    continue
                last_error = f"{type(e).__name__}: {str(e)[:300]}"
                if type(e).__name__ in RETRYABLE and retries < self.s.llm_max_retries:
                    self._sleep(retry_delay(e, retries))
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
                    self.store.cache_put(key, model, text, tin, tout, cost, thinking, rtok)
                return self._log(call_type, model, effort, system, user, text, thinking, True, None, ms, tin, tout,
                                 rtok, cost, False, False, attempts, finish, note)
        ms = int((time.monotonic() - started) * 1000)
        return self._log(call_type, model, effort, system, user, "", None, False, last_error, ms, None, None, None,
                         None, False, False, attempts, None, note)

    def _kwargs(self, model: str, system: str, user: str, schema: dict | None, name: str | None, effort: str,
                json_mode: bool = False) -> dict[str, Any]:
        sys_text = system
        if schema is not None and json_mode:
            sys_text += "\n\nReply with one JSON object only, matching this schema:\n" + json.dumps(schema)
        kw: dict[str, Any] = {
            "model": model,
            "timeout": self.s.timeout_for(effort),
            "max_tokens": self.s.max_tokens_for(effort),
            "messages": [{"role": "system", "content": sys_text}, {"role": "user", "content": user}],
        }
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
        return kw

    def _fail(self, call_type: str, model: str, effort: str, system: str, user: str, error: str,
              note: str | None = None) -> CallResult:
        return self._log(call_type, model, effort, system, user, "", None, False, error, 0, None, None, None, None,
                         False, False, 0, None, note)

    def _log(self, call_type: str, model: str, effort: str, system: str, user: str, text: str, thinking: str | None,
             ok: bool, error: str | None, latency_ms: int, tin: int | None, tout: int | None, rtok: int | None,
             cost: float | None, cached: bool, fake: bool, attempts: int, finish: str | None,
             note: str | None = None) -> CallResult:
        created = now_iso()
        req = _request.get()
        call_id = self.store.log_call({
            "created_at": created, "call_type": call_type, "model": model, "effort": effort or None,
            "system": system, "user": user, "text": text, "thinking": thinking, "ok": int(ok), "error": error,
            "latency_ms": latency_ms, "input_tokens": tin, "output_tokens": tout, "reasoning_tokens": rtok,
            "cost_usd": cost, "cached": int(cached), "fake": int(fake), "attempts": attempts,
            "request_id": req.request_id if req else None, "route": req.route if req else None,
            "student_id": req.student_id if req else None, "session_id": req.session_id if req else None,
            "model_note": note,
        })
        result = CallResult(call_id, call_type, model, effort, text, thinking, ok, error, latency_ms, tin, tout, rtok,
                            cost, cached, fake, attempts, finish, created)
        if req:
            req.add(result)
        return result


# -- helpers (pure, tested on their own) -----------------------------------------------------------
def _litellm_completion() -> Callable[..., Any]:
    import litellm

    return litellm.completion  # looked up per call, so tests can stub litellm.completion


def _messages_in(system: str, user: str) -> Any:
    """What a trace may hold of the prompt: the text only with FUNDA_TRACE_CONTENT=1 (D015), else sizes."""
    if tracing.content_on():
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
    content = tracing.content_on()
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
