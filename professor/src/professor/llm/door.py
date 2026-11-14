"""The model door. Every model call in Funda goes through `ModelDoor`, and through LiteLLM only (PS section 5).

What it guarantees, so callers never have to:
- the model comes from settings (env vars), from an allowed list, never a hard-coded name;
- a fake model when LLM_FAKE=1 or the caller asks: no network, no cost;
- a cache, so the same question to the same model costs once;
- a daily cap on real calls;
- retries on rate limits, timeouts and provider outages, honouring Retry-After;
- one log row per call: model, time taken, tokens, cost, cached or fake, error;
- one Langfuse generation per call when tracing is on (D015, T016), with no prompt text unless
  FUNDA_TRACE_CONTENT=1. Off without keys: nothing is imported and nothing leaves the machine;
- it never raises on a provider failure. It returns `ok=False` with the error, so callers fall back.

Merges the two earlier wrappers (`kb/src/kb/llm.py`: cache, cap, Retry-After; `app/llm/client.py`:
text/JSON split and the fake model), per T008.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import time
from collections.abc import Callable
from dataclasses import asdict, dataclass
from typing import Any, TypeVar

os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")  # no price-map download: the only egress is the provider

from pydantic import BaseModel, ValidationError  # noqa: E402

from .. import tracing  # noqa: E402
from ..config import Settings  # noqa: E402
from ..store import Store, now_iso  # noqa: E402
from .fake import fake_json, fake_text  # noqa: E402

T = TypeVar("T", bound=BaseModel)

RETRYABLE = ("RateLimitError", "Timeout", "ServiceUnavailableError", "InternalServerError", "APIConnectionError")
MAX_BACKOFF_S = 30.0


@dataclass
class CallResult:
    call_id: int
    call_type: str
    model: str
    text: str
    ok: bool
    error: str | None
    latency_ms: int
    input_tokens: int | None
    output_tokens: int | None
    cost_usd: float | None
    cached: bool
    fake: bool
    attempts: int
    created_at: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class ModelDoor:
    def __init__(
        self,
        settings: Settings,
        store: Store,
        completion_fn: Callable[..., Any] | None = None,
        sleep_fn: Callable[[float], None] = time.sleep,
    ) -> None:
        self.s = settings
        self.store = store
        self._completion = completion_fn
        self._sleep = sleep_fn

    # -- public --------------------------------------------------------------------------------
    def complete_text(self, *, call_type: str, system: str, user: str, model: str | None = None,
                      use_cache: bool = True, fake: bool | None = None) -> CallResult:
        return self._traced(call_type=call_type, system=system, user=user, model=model,
                            use_cache=use_cache, fake=fake, schema=None)[0]

    def complete_json(self, *, call_type: str, system: str, user: str, schema: type[T],
                      model: str | None = None, use_cache: bool = True,
                      fake: bool | None = None) -> tuple[CallResult, T | None]:
        """Structured output. Returns the call and the parsed object, or None (with ok=False) if it didn't fit."""
        return self._traced(call_type=call_type, system=system, user=user, model=model,
                            use_cache=use_cache, fake=fake, schema=schema)

    def complete_tools(self, *, call_type: str, messages: list[dict[str, Any]], tools: list[dict[str, Any]],
                       model: str | None = None, use_cache: bool = True,
                       fake: bool | None = None) -> tuple[CallResult, list[dict[str, Any]]]:
        """One step of a tool loop (LiteLLM tool calling): the model either answers in text or asks for tools.
        Returns the call and its tool calls as [{id, name, arguments (dict), raw}]. Same cap, cache, retries, log
        and trace as every other call. The fake model never asks for tools: callers use their code path instead."""
        effort = self.effort_for(call_type)
        params = {"reasoning_effort": effort} if effort else {"temperature": 0}
        meta = {"call_type": call_type, "tools": [t["function"]["name"] for t in tools], "use_cache": use_cache}
        system = messages[0]["content"] if messages and messages[0].get("role") == "system" else ""
        rest = json.dumps(messages[1:] if system else messages, ensure_ascii=False)
        with tracing.observe(f"llm.{call_type}", as_type="generation", model=model or self.s.llm_model or None,
                             input=_messages_in(system, rest), metadata=meta, model_parameters=params) as gen:
            result, calls = self._call_tools(call_type, system, rest, messages, tools, model, use_cache, fake, effort)
            _trace_result(gen, result, False)
        return result, calls

    def _call_tools(self, call_type: str, system: str, rest: str, messages: list[dict[str, Any]],
                    tools: list[dict[str, Any]], model: str | None, use_cache: bool, fake: bool | None,
                    effort: str) -> tuple[CallResult, list[dict[str, Any]]]:
        use_fake = self.s.llm_fake if fake is None else fake
        chosen = model or self.s.llm_model
        if use_fake:
            return self._log(call_type, chosen or "fake", system, rest, "", True, None, 0, 0, 0, 0.0, False, True, 1), []
        if not chosen:
            return self._fail(call_type, "(none)", system, rest, "No model set. Set LLM_MODEL in professor/.env."), []
        if chosen not in self.s.models:
            return self._fail(call_type, chosen, system, rest,
                              f"Model '{chosen}' isn't in the allowed list (LLM_MODEL / LLM_MODELS)."), []
        key = cache_key(chosen, json.dumps(messages, sort_keys=True, ensure_ascii=False),
                        json.dumps(tools, sort_keys=True), "tools", False, effort)
        if use_cache:
            hit = self.store.cache_get(key)
            if hit:
                saved = json.loads(hit["text"])
                r = self._log(call_type, chosen, system, rest, hit["text"], True, None, 0, hit["input_tokens"],
                              hit["output_tokens"], 0.0, True, False, 0)
                r.text = saved["text"]
                return r, saved["tool_calls"]
        if self.store.real_calls_today() >= self.s.llm_daily_cap:
            return self._fail(call_type, chosen, system, rest,
                              f"Daily cap of {self.s.llm_daily_cap} real calls reached (LLM_DAILY_CAP)."), []
        kwargs = self._kwargs(chosen, "", "", None, effort)
        kwargs["messages"] = messages
        kwargs["tools"] = tools
        kwargs["tool_choice"] = "auto"
        completion = self._completion or _litellm_completion()
        started = time.monotonic()
        last_error, attempts = "", 0
        for attempt in range(self.s.llm_max_retries + 1):
            attempts = attempt + 1
            try:
                resp = completion(**kwargs)
            except Exception as e:  # noqa: BLE001 - every provider failure becomes a logged result
                last_error = f"{type(e).__name__}: {str(e)[:300]}"
                if type(e).__name__ in RETRYABLE and attempt < self.s.llm_max_retries:
                    self._sleep(retry_delay(e, attempt))
                    continue
                break
            else:
                ms = int((time.monotonic() - started) * 1000)
                msg = resp.choices[0].message
                text = getattr(msg, "content", None) or ""
                calls = tool_calls_of(msg)
                tin, tout = usage_of(resp)
                cost = cost_of(resp)
                logged = json.dumps({"text": text, "tool_calls": calls}, ensure_ascii=False)
                if use_cache and (text or calls):
                    self.store.cache_put(key, chosen, logged, tin, tout, cost)
                r = self._log(call_type, chosen, system, rest, logged, True, None, ms, tin, tout, cost, False, False,
                              attempts)
                r.text = text
                return r, calls
        ms = int((time.monotonic() - started) * 1000)
        return self._log(call_type, chosen, system, rest, "", False, last_error, ms, None, None, None, False, False,
                         attempts), []

    def allowed_models(self) -> list[str]:
        return self.s.models

    # -- internals -----------------------------------------------------------------------------
    def _traced(self, *, call_type: str, system: str, user: str, model: str | None, use_cache: bool,
                fake: bool | None, schema: type[BaseModel] | None) -> tuple[CallResult, Any]:
        """One Langfuse generation around the call (a no-op when tracing is off), nested under the request."""
        effort = self.effort_for(call_type)
        params = {"reasoning_effort": effort} if effort else {"temperature": 0}
        meta = {"call_type": call_type, "schema": schema.__name__ if schema else None, "use_cache": use_cache}
        with tracing.observe(f"llm.{call_type}", as_type="generation", model=model or self.s.llm_model or None,
                             input=_messages_in(system, user), metadata=meta, model_parameters=params) as gen:
            result = self._call(call_type=call_type, system=system, user=user, model=model,
                                use_cache=use_cache, fake=fake, schema=schema)
            parsed = None
            if schema is not None and result.ok:
                try:
                    parsed = parse_json(result.text, schema)
                except ValueError as e:
                    result.ok, result.error = False, str(e)
            _trace_result(gen, result, schema is not None)
        return result, parsed

    def _call(self, *, call_type: str, system: str, user: str, model: str | None, use_cache: bool,
              fake: bool | None, schema: type[BaseModel] | None) -> CallResult:
        use_fake = self.s.llm_fake if fake is None else fake
        chosen = model or self.s.llm_model
        if not use_fake:
            if not chosen:
                return self._fail(call_type, "(none)", system, user, "No model set. Set LLM_MODEL in professor/.env.")
            if chosen not in self.s.models:
                return self._fail(call_type, chosen, system, user,
                                  f"Model '{chosen}' isn't in the allowed list (LLM_MODEL / LLM_MODELS).")
        chosen = chosen or "fake"

        key = cache_key(chosen, system, user, schema.__name__ if schema else None, use_fake,
                        self.effort_for(call_type))
        if use_cache:
            hit = self.store.cache_get(key)
            if hit:
                return self._log(call_type, chosen, system, user, hit["text"], True, None, 0,
                                 hit["input_tokens"], hit["output_tokens"], 0.0, True, use_fake, 0)

        if use_fake:
            started = time.monotonic()
            if schema is not None:
                text = fake_json(schema)
                tin, tout = len((system + user).split()), len(text.split())
            else:
                text, tin, tout = fake_text(chosen, system, user)
            ms = int((time.monotonic() - started) * 1000)
            if use_cache:
                self.store.cache_put(key, chosen, text, tin, tout, 0.0)
            return self._log(call_type, chosen, system, user, text, True, None, ms, tin, tout, 0.0, False, True, 1)

        if self.store.real_calls_today() >= self.s.llm_daily_cap:
            return self._fail(call_type, chosen, system, user,
                              f"Daily cap of {self.s.llm_daily_cap} real calls reached (LLM_DAILY_CAP).")

        return self._real(call_type, chosen, system, user, schema, key, use_cache)

    def _real(self, call_type: str, model: str, system: str, user: str, schema: type[BaseModel] | None,
              key: str, use_cache: bool) -> CallResult:
        kwargs = self._kwargs(model, system, user, schema, self.effort_for(call_type))
        completion = self._completion or _litellm_completion()
        started = time.monotonic()
        attempts = 0
        last_error = ""
        for attempt in range(self.s.llm_max_retries + 1):
            attempts = attempt + 1
            try:
                resp = completion(**kwargs)
            except Exception as e:  # noqa: BLE001 - every provider failure becomes a logged result
                last_error = f"{type(e).__name__}: {str(e)[:300]}"
                if type(e).__name__ in RETRYABLE and attempt < self.s.llm_max_retries:
                    self._sleep(retry_delay(e, attempt))
                    continue
                ms = int((time.monotonic() - started) * 1000)
                return self._log(call_type, model, system, user, "", False, last_error, ms,
                                 None, None, None, False, False, attempts)
            ms = int((time.monotonic() - started) * 1000)
            text = resp.choices[0].message.content or ""
            tin, tout = usage_of(resp)
            cost = cost_of(resp)
            if use_cache and text:
                self.store.cache_put(key, model, text, tin, tout, cost)
            return self._log(call_type, model, system, user, text, True, None, ms, tin, tout, cost,
                             False, False, attempts)
        ms = int((time.monotonic() - started) * 1000)  # pragma: no cover - loop always returns
        return self._log(call_type, model, system, user, "", False, last_error, ms, None, None, None,
                         False, False, attempts)

    def effort_for(self, call_type: str) -> str:
        """The reasoning effort for this call type: LLM_EFFORT_BY_CALL, else LLM_REASONING_EFFORT."""
        return self.s.llm_effort_by_call.get(call_type, self.s.llm_reasoning_effort)

    def _kwargs(self, model: str, system: str, user: str, schema: type[BaseModel] | None,
                effort: str | None = None) -> dict[str, Any]:
        effort = self.s.llm_reasoning_effort if effort is None else effort
        sys_text = system
        if schema is not None:
            sys_text += "\n\nReply with one JSON object only, matching this schema:\n" + json.dumps(
                schema.model_json_schema())
        kw: dict[str, Any] = {
            "model": model,
            "timeout": self.s.llm_timeout,
            "messages": [{"role": "system", "content": sys_text}, {"role": "user", "content": user}],
        }
        if effort:
            # Reasoning models take only their default temperature, so none is sent with an effort.
            kw["reasoning_effort"] = effort
        else:
            kw["temperature"] = 0
        if schema is not None:
            kw["response_format"] = {"type": "json_object"}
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

    def _fail(self, call_type: str, model: str, system: str, user: str, error: str) -> CallResult:
        return self._log(call_type, model, system, user, "", False, error, 0, None, None, None, False, False, 0)

    def _log(self, call_type: str, model: str, system: str, user: str, text: str, ok: bool, error: str | None,
             latency_ms: int, tin: int | None, tout: int | None, cost: float | None, cached: bool, fake: bool,
             attempts: int) -> CallResult:
        created = now_iso()
        call_id = self.store.log_call({
            "created_at": created, "call_type": call_type, "model": model, "system": system, "user": user,
            "text": text, "ok": int(ok), "error": error, "latency_ms": latency_ms, "input_tokens": tin,
            "output_tokens": tout, "cost_usd": cost, "cached": int(cached), "fake": int(fake),
            "attempts": attempts,
        })
        return CallResult(call_id, call_type, model, text, ok, error, latency_ms, tin, tout, cost,
                          cached, fake, attempts, created)


# -- helpers (pure, tested on their own) -----------------------------------------------------------
def _litellm_completion() -> Callable[..., Any]:
    import litellm

    return litellm.completion


def _messages_in(system: str, user: str) -> Any:
    """What a trace may hold of the prompt: the text only with FUNDA_TRACE_CONTENT=1 (D015), else sizes."""
    if tracing.content_on():
        return [{"role": "system", "content": system}, {"role": "user", "content": user}]
    return [{"role": "system", "chars": len(system)}, {"role": "user", "chars": len(user)}]


def _trace_result(gen: Any, r: CallResult, structured: bool) -> None:
    """Model, tokens, billed cost and time on the generation; retries, cache hits, the cap and failures as levels."""
    if gen is None:
        return
    level, message = None, None
    if not r.ok:
        level, message = ("WARNING" if r.error and r.error.startswith("Daily cap") else "ERROR"), r.error
    elif r.attempts > 1:
        level, message = "WARNING", f"succeeded after {r.attempts} attempts"
    usage = {k: v for k, v in (("input", r.input_tokens), ("output", r.output_tokens)) if v is not None}
    fields: dict[str, Any] = {
        "model": r.model,
        "output": (r.text if tracing.content_on() else {"chars": len(r.text)}) if r.ok else None,
        "usage_details": usage or None,
        "metadata": {"call_id": r.call_id, "cached": r.cached, "fake": r.fake, "attempts": r.attempts,
                     "latency_ms": r.latency_ms, "ok": r.ok},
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


def usage_of(resp: Any) -> tuple[int | None, int | None]:
    usage = getattr(resp, "usage", None)
    if usage is None:
        return None, None
    get = usage.get if isinstance(usage, dict) else lambda k: getattr(usage, k, None)
    return get("prompt_tokens"), get("completion_tokens")


def cost_of(resp: Any) -> float | None:
    """The call's cost in USD. First OpenRouter's billed figure (`usage.cost`, sent because we ask for
    `usage.include`), then LiteLLM's own figure, then LiteLLM's estimate from its price list, which may not know a
    new model."""
    usage = getattr(resp, "usage", None)
    cost = (usage.get("cost") if isinstance(usage, dict) else getattr(usage, "cost", None)) if usage is not None else None
    if cost is None:
        hidden = getattr(resp, "_hidden_params", None) or {}
        cost = hidden.get("response_cost") if isinstance(hidden, dict) else None
    if cost is None:
        try:
            import litellm

            cost = litellm.completion_cost(completion_response=resp)
        except Exception:  # noqa: BLE001 - unknown price for this model is fine; show "—"
            return None
    try:
        return float(cost)
    except (TypeError, ValueError):
        return None


def tool_calls_of(msg: Any) -> list[dict[str, Any]]:
    """The tool calls on a LiteLLM message as plain dicts. Arguments that aren't JSON are kept raw, unparsed."""
    out = []
    for tc in getattr(msg, "tool_calls", None) or []:
        fn = tc["function"] if isinstance(tc, dict) else tc.function
        name = fn["name"] if isinstance(fn, dict) else fn.name
        raw = (fn["arguments"] if isinstance(fn, dict) else fn.arguments) or "{}"
        try:
            args = json.loads(raw) if isinstance(raw, str) else dict(raw)
            if not isinstance(args, dict):
                args = {"_unparsed": raw}
        except (TypeError, ValueError):
            args = {"_unparsed": raw}
        out.append({"id": (tc["id"] if isinstance(tc, dict) else tc.id) or f"call_{len(out)}", "name": name,
                    "arguments": args, "raw": raw if isinstance(raw, str) else json.dumps(raw)})
    return out


def parse_json(text: str, schema: type[T]) -> T:
    """One repair only: strip prose or code fences around the object. Never re-prompts."""
    m = re.search(r"\{.*\}", text, re.S)
    try:
        return schema.model_validate_json(m.group(0) if m else text)
    except ValidationError as e:
        raise ValueError(f"Reply didn't fit {schema.__name__}: {str(e)[:200]}") from e
