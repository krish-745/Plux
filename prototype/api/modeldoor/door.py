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
from dataclasses import asdict, dataclass, field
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


@dataclass
class Deadline:
    """One student turn's clock (LLM v2 step 2, llm_v2_a §2): the whole turn within `turn_s`, the first piece of any
    model call within `first_chunk_s`, and no new tool round once `round_cutoff_s` has passed."""
    turn_s: float
    first_chunk_s: float
    round_cutoff_s: float
    started: float = field(default_factory=time.monotonic)

    def elapsed(self) -> float:
        return time.monotonic() - self.started

    def remaining(self) -> float:
        return self.turn_s - self.elapsed()

    def expired(self) -> bool:
        return self.remaining() <= 0

    def may_start_round(self) -> bool:
        return self.elapsed() < self.round_cutoff_s


# The running turn's clock (None outside a student turn: background jobs keep their own timeouts).
_turn_deadline: contextvars.ContextVar[Deadline | None] = contextvars.ContextVar("turn_deadline", default=None)
MIN_CALL_S = 0.5  # never hand the provider a timeout below this, even with almost no time left


def current_deadline() -> Deadline | None:
    return _turn_deadline.get()


class DeadlineTimeout(Exception):
    """A call outlived its share of the turn's clock. LiteLLM's own timeout bounds each network step, not the whole
    call, so on a crawling link a call can run far past it (2026-12-01: an 18 s route call against an 8 s limit).
    Named with "Timeout" so the log's error_kind says timeout; not in RETRYABLE, so it is never retried."""


_SENTINEL = object()


def bounded_call(fn: Callable[..., Any], kwargs: dict, limit: float) -> Any:
    """Run one provider call in a daemon thread and wait at most `limit` seconds of wall clock. Past it the caller
    gets DeadlineTimeout and the thread's late result is dropped."""
    box: dict[str, Any] = {}

    def run() -> None:
        try:
            box["r"] = fn(**kwargs)
        except BaseException as e:  # noqa: BLE001 - handed back to the caller's thread
            box["e"] = e

    th = threading.Thread(target=run, daemon=True, name="door-call")
    th.start()
    th.join(limit)
    if th.is_alive():
        raise DeadlineTimeout(f"the call took more than {limit:.1f} s of the turn's clock")
    if "e" in box:
        raise box["e"]
    return box["r"]


class BoundedStream:
    """Chunks of a streamed provider call, read in a daemon thread. The first chunk must come within `first_s`; later
    chunks only while the turn has time. `stalled` is True when the turn's clock ended the stream early."""

    def __init__(self, fn: Callable[..., Any], kwargs: dict, dl: Deadline) -> None:
        import queue

        self.q: "queue.Queue[Any]" = queue.Queue()
        self.dl, self.stalled = dl, False
        self._empty = queue.Empty

        def run() -> None:
            try:
                for chunk in fn(**kwargs):
                    self.q.put(("chunk", chunk))
                self.q.put(("end", None))
            except BaseException as e:  # noqa: BLE001
                self.q.put(("error", e))

        threading.Thread(target=run, daemon=True, name="door-stream").start()

    def __iter__(self):
        first = True
        while True:
            wait = min(self.dl.first_chunk_s, self.dl.remaining()) if first else self.dl.remaining()
            try:
                kind, item = self.q.get(timeout=max(0.0, wait))
            except self._empty:
                if first:
                    raise DeadlineTimeout(f"no reply within {wait:.1f} s") from None
                self.stalled = True
                return
            if kind == "end":
                return
            if kind == "error":
                raise item
            first = False
            yield item


@contextmanager
def turn_deadline(settings: DoorSettings | None = None) -> Iterator[Deadline]:
    """Start the turn's clock at the effort this request runs at (the student's switch, else LLM_REASONING_EFFORT).
    Set it inside the thread that runs the turn, like `effort_override`."""
    if settings is None:
        from ..config import get_door_settings

        settings = get_door_settings()
    effort = _effort_override.get() or settings.llm_reasoning_effort or "low"

    def pick(table: dict) -> float:
        return float(table.get(effort) or table.get("low") or 12)

    dl = Deadline(turn_s=pick(settings.turn_deadline_by_effort), first_chunk_s=pick(settings.first_chunk_by_effort),
                  round_cutoff_s=pick(settings.round_cutoff_by_effort))
    token = _turn_deadline.set(dl)
    try:
        yield dl
    finally:
        _turn_deadline.reset(token)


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
    if "cap of" in error or error.startswith("Daily cap"):
        return "cap"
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
                       use_cache: bool | None = None, fake: bool | None = None) -> tuple[CallResult, list[dict]]:
        """One tool-calling round (Part 4 §4.2), ported from 6.1's `_call_tools` onto this door's kwargs, cache, cap
        and log. Sends tool_choice="auto" and parallel_tool_calls=False. Returns the call and the tool calls asked
        for, each {id, name, arguments: dict, raw}; arguments that aren't a JSON object come back as {"_unparsed"}.
        Never raises. Fake mode asks for no tool, so a fake loop ends at once."""
        effort = self.effort_for(call_type)
        use_cache = self.s.llm_cache if use_cache is None else use_cache
        use_fake = self.s.llm_fake if fake is None else fake
        chosen, note = self.model_for(call_type, model)
        system, user = flatten_for_log(messages)
        if not use_fake:
            if not chosen:
                return self._fail(call_type, "(none)", effort, system, user, "No model set. Set LLM_MODEL.", note), []
            if chosen not in self.s.models:
                return self._fail(call_type, chosen, effort, system, user,
                                  f"Model '{chosen}' isn't in the allowed list (LLM_MODEL / LLM_MODELS).", note), []
        chosen = chosen or "fake"
        tools_hash = hashlib.sha256(json.dumps(tools, sort_keys=True).encode("utf-8")).hexdigest()[:16]
        key = cache_key_messages(chosen, messages, "tools", use_fake, effort, tools_hash)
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
        capped = self.cap_error() or self.deadline_error()
        if capped:
            return self._fail(call_type, chosen, effort, system, user, capped, note), []
        kwargs = self._kwargs(chosen, system, user, None, None, effort, messages=messages)
        kwargs.update(tools=tools, tool_choice="auto", parallel_tool_calls=False)
        completion = self._completion or _litellm_completion()
        started = time.monotonic()
        attempts, retries, last_error = 0, 0, ""
        while True:
            attempts += 1
            try:
                resp = self._call_once(completion, kwargs)
            except Exception as e:  # noqa: BLE001
                last_error = f"{type(e).__name__}: {str(e)[:300]}"
                if type(e).__name__ in RETRYABLE and retries < self.s.llm_max_retries \
                        and self.retry_fits(retry_delay(e, retries)):
                    self._sleep(retry_delay(e, retries))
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
                return r, calls
        ms = int((time.monotonic() - started) * 1000)
        return self._log(call_type, chosen, effort, system, user, "", None, False, last_error, ms, None, None, None,
                         None, False, False, attempts, None, note), []

    def stream_messages(self, *, call_type: str, messages: list[dict], model: str | None = None,
                        use_cache: bool | None = None, fake: bool | None = None, schema: dict | None = None,
                        name: str | None = None) -> "StreamCall":
        """Text pieces as they arrive; `.result` holds the logged call once the iteration ends (also if the caller
        stops early). Retries only before the first piece. A cache hit yields the stored text once; fake mode yields
        a fixed reply in three pieces. With a schema the pieces are the raw JSON as the model writes it (LLM v2 step
        2b: side answers), sent as strict json_schema with a json_object fallback, as the non-streamed path does."""
        return StreamCall(self, call_type, messages, model, self.s.llm_cache if use_cache is None else use_cache, fake,
                          schema, name)

    def embed(self, texts: list[str], call_type: str = "embed_rows", student_id: str | None = None,
              timeout_s: float = 10.0) -> "EmbedResult | None":
        """One batched embedding call through LiteLLM (memory-architecture-v2 §3). None when EMBEDDING_MODEL is
        empty, over LLM_EMBED_DAILY_CAP, on timeout or on error: callers fall back to full text. The log keeps a hash
        of the input, never the text, so Forget has nothing to blank here."""
        from ..config import get_memory_settings

        ms = get_memory_settings()
        texts = [(t or "")[:2000] for t in texts]
        digest = "sha256:" + hashlib.sha256("\n".join(texts).encode("utf-8")).hexdigest()
        token = _call_meta.set({**(_call_meta.get() or {}), **({"student_id": student_id} if student_id else {})})
        try:
            started = time.monotonic()
            if self.s.llm_fake:
                vecs = [fake_vector(t) for t in texts]
                self._log(call_type, "fake@256", "", "", digest, "", None, True, None, 0,
                          sum(len(t.split()) for t in texts), 0, None, 0.0, False, True, 1, "stop")
                return EmbedResult(vecs, "fake@256")
            if not ms.embedding_model:
                return None
            if ms.embed_daily_cap and self.store.embed_calls_today() >= ms.embed_daily_cap:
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
                self._log(call_type, ms.embedding_model, "", "", digest, "", None, False,
                          f"{type(e).__name__}: {str(e)[:300]}", int((time.monotonic() - started) * 1000), None, None,
                          None, None, False, False, 1, None)
                return None
            if len(vecs) != len(texts) or not vecs or not vecs[0]:
                return None
            tin, _ = usage_of(resp)
            self._log(call_type, ms.embedding_model, "", "", digest, "", None, True, None,
                      int((time.monotonic() - started) * 1000), tin, 0, None, cost_of(resp), False, False, 1, "stop")
            return EmbedResult(vecs, f"{ms.embedding_model}@{len(vecs[0])}")
        finally:
            _call_meta.reset(token)

    def effort_for(self, call_type: str) -> str:
        """LLM_EFFORT_BY_CALL for this call type, else the student's pick for this request, else LLM_REASONING_EFFORT."""
        return (self.s.llm_effort_by_call.get(call_type) or _effort_override.get()
                or self.s.llm_reasoning_effort or "")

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
        effort = self.effort_for(call_type)
        params: dict[str, Any] = {"reasoning_effort": effort} if effort else {}
        params["max_tokens"] = self.s.max_tokens_for(effort)
        meta = {"call_type": call_type, "schema": name, "effort": effort or "default"}
        with tracing.observe(f"llm.{call_type}", as_type="generation", model=self.model_for(call_type, model)[0] or None,
                             input=_messages_in(system, user), metadata=meta, model_parameters=params) as gen:
            result = self._call(call_type=call_type, system=system, user=user, model=model, effort=effort,
                                use_cache=self.s.llm_cache if use_cache is None else use_cache, fake=fake,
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
        if not use_fake:
            if not chosen:
                return self._fail(call_type, "(none)", effort, system, user, "No model set. Set LLM_MODEL.", note)
            if chosen not in self.s.models:
                return self._fail(call_type, chosen, effort, system, user,
                                  f"Model '{chosen}' isn't in the allowed list (LLM_MODEL / LLM_MODELS).", note)
        chosen = chosen or "fake"

        key = (cache_key_messages(chosen, messages, name, use_fake, effort) if messages is not None
               else cache_key(chosen, system, user, name, use_fake, effort))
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

        capped = self.cap_error() or self.deadline_error()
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

    def deadline_error(self) -> str | None:
        """Inside a student turn whose clock has run out, no new call starts (the caller falls back)."""
        dl = _turn_deadline.get()
        if dl is not None and dl.expired():
            return f"Timeout: the turn's {dl.turn_s:g} s deadline passed before this call."
        return None

    def retry_fits(self, delay: float) -> bool:
        """A retry happens only when its wait leaves time for the call itself (one first-chunk window)."""
        dl = _turn_deadline.get()
        return dl is None or delay + MIN_CALL_S < dl.remaining()

    def _call_once(self, completion: Callable[..., Any], kwargs: dict) -> Any:
        """One provider call; inside a turn, held to the call's timeout on the wall clock (bounded_call)."""
        if _turn_deadline.get() is None:
            return completion(**kwargs)
        return bounded_call(completion, kwargs, float(kwargs.get("timeout") or MIN_CALL_S))

    def call_timeout(self, effort: str) -> float:
        """The provider timeout: the effort's, cut to the first-chunk limit and the turn's time left inside a turn.
        For a stream LiteLLM applies it to each read, so it bounds the wait for the first piece too."""
        t = float(self.s.timeout_for(effort))
        dl = _turn_deadline.get()
        if dl is not None:
            t = min(t, dl.first_chunk_s, max(MIN_CALL_S, dl.remaining()))
        return t

    def _real(self, call_type: str, model: str, effort: str, system: str, user: str, schema: dict | None,
              name: str | None, key: str, use_cache: bool, note: str | None = None,
              messages: list[dict] | None = None) -> CallResult:
        kwargs = self._kwargs(model, system, user, schema, name, effort, messages=messages)
        completion = self._completion or _litellm_completion()
        started = time.monotonic()
        attempts, retries, last_error = 0, 0, ""
        while True:
            attempts += 1
            try:
                resp = self._call_once(completion, kwargs)
            except Exception as e:  # noqa: BLE001 - every provider failure becomes a logged result
                if schema is not None and type(e).__name__ == "BadRequestError" \
                        and kwargs["response_format"].get("type") == "json_schema":
                    # Some providers lack json_schema: JSON mode with the schema in the prompt instead (not a retry).
                    kwargs = self._kwargs(model, system, user, schema, name, effort, json_mode=True, messages=messages)
                    continue
                last_error = f"{type(e).__name__}: {str(e)[:300]}"
                if type(e).__name__ in RETRYABLE and retries < self.s.llm_max_retries \
                        and self.retry_fits(retry_delay(e, retries)):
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
                    self.store.cache_put(key, model, text, tin, tout, cost, thinking, rtok, _student_of_call())
                return self._log(call_type, model, effort, system, user, text, thinking, True, None, ms, tin, tout,
                                 rtok, cost, False, False, attempts, finish, note, cache_read=cache_read_of(resp))
        ms = int((time.monotonic() - started) * 1000)
        return self._log(call_type, model, effort, system, user, "", None, False, last_error, ms, None, None, None,
                         None, False, False, attempts, None, note)

    def _kwargs(self, model: str, system: str, user: str, schema: dict | None, name: str | None, effort: str,
                json_mode: bool = False, messages: list[dict] | None = None) -> dict[str, Any]:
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
            "timeout": self.call_timeout(effort),
            "max_tokens": self.s.max_tokens_for(effort),
            "messages": msgs,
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
             note: str | None = None, cache_read: int | None = None) -> CallResult:
        created = now_iso()
        req = _request.get()
        meta = _call_meta.get() or {}
        kind = error_kind_of(error) if not ok else None
        est = meta.get("est_tokens")
        if ok and not cached and not fake and tin and est:
            try:
                self.store.update_ratio(model, tin / max(int(est), 1))
            except Exception:  # noqa: BLE001 - a ratio is a nicety; never fail a call over it
                pass
        call_id = self.store.log_call({
            "created_at": created, "call_type": call_type, "model": model, "effort": effort or None,
            "system": system, "user": user, "text": text, "thinking": thinking, "ok": int(ok), "error": error,
            "latency_ms": latency_ms, "input_tokens": tin, "output_tokens": tout, "reasoning_tokens": rtok,
            "cost_usd": cost, "cached": int(cached), "fake": int(fake), "attempts": attempts,
            "request_id": req.request_id if req else None, "route": req.route if req else None,
            "student_id": meta.get("student_id") or (req.student_id if req else None),
            "session_id": req.session_id if req else None,
            "model_note": note,
            "sections": json.dumps(meta["sections"], sort_keys=True) if meta.get("sections") else None,
            "cache_read_tokens": cache_read, "thread_id": meta.get("thread_id"), "turn_id": meta.get("turn_id"),
            "est_tokens": est, "error_kind": kind,
        })
        result = CallResult(call_id, call_type, model, effort, text, thinking, ok, error, latency_ms, tin, tout, rtok,
                            cost, cached, fake, attempts, finish, created, kind, cache_read)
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


@dataclass
class EmbedResult:
    vectors: list[list[float]]
    model_key: str  # "<EMBEDDING_MODEL>@<N>", the same format stream 4 stores in kg_vectors.model


def normalise(v: list[float]) -> list[float]:
    n = sum(x * x for x in v) ** 0.5
    return [x / n for x in v] if n else v


def fake_vector(text: str, dims: int = 256) -> list[float]:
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
        if isinstance(c, list):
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
                 fake: bool | None, schema: dict | None = None, name: str | None = None) -> None:
        self.door, self.call_type, self.messages, self.model = door, call_type, messages, model
        self.use_cache, self.fake = use_cache, fake
        self.schema, self.name = schema, name
        self.result: CallResult | None = None
        self._gen = self._run()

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
        if not use_fake:
            if not chosen:
                self.result = d._fail(self.call_type, "(none)", effort, system, user, "No model set. Set LLM_MODEL.", note)
                return
            if chosen not in s.models:
                self.result = d._fail(self.call_type, chosen, effort, system, user,
                                      f"Model '{chosen}' isn't in the allowed list (LLM_MODEL / LLM_MODELS).", note)
                return
        chosen = chosen or "fake"
        key = cache_key_messages(chosen, self.messages, self.name, use_fake, effort)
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
            fake_pieces = FAKE_STREAM
            if self.schema is not None:
                raw = fake_json_dict(self.schema)
                third = max(1, len(raw) // 3)
                fake_pieces = (raw[:third], raw[third:2 * third], raw[2 * third:])
            for piece in fake_pieces:
                yield ("text", piece)
            text = "".join(fake_pieces)
            if self.use_cache:
                d.store.cache_put(key, chosen, text, len((system + user).split()), len(text.split()), 0.0, thinking,
                                  None, _student_of_call())
            self.result = d._log(self.call_type, chosen, effort, system, user, text, thinking, True, None,
                                 int((time.monotonic() - started) * 1000), len((system + user).split()),
                                 len(text.split()), None, 0.0, False, True, 1, "stop", note)
            return
        capped = d.cap_error() or d.deadline_error()
        if capped:
            self.result = d._fail(self.call_type, chosen, effort, system, user, capped, note)
            return
        yield from self._real(chosen, effort, system, user, key, note)

    def _real(self, model: str, effort: str, system: str, user: str, key: str, note: str | None):
        d = self.door
        kwargs = d._kwargs(model, system, user, self.schema, self.name, effort, messages=self.messages)
        kwargs.update(stream=True, stream_options={"include_usage": True})
        completion = d._completion or _litellm_completion()
        started = time.monotonic()
        attempts, retries, last_error = 0, 0, ""
        parts: list[str] = []
        chunks: list[Any] = []
        dl = _turn_deadline.get()
        cut = False  # the turn's clock ran out mid-reply: stop reading and keep what arrived (llm_v2_a §2)
        try:
            while True:
                attempts += 1
                try:
                    source = BoundedStream(completion, kwargs, dl) if dl is not None else completion(**kwargs)
                    for chunk in source:
                        chunks.append(chunk)
                        think = _delta_thinking(chunk)
                        if think:
                            yield ("thinking", think)
                        piece = _delta_text(chunk)
                        if piece:
                            parts.append(piece)
                            yield ("text", piece)
                        if dl is not None and dl.expired():
                            cut = True
                            break
                except GeneratorExit:
                    raise
                except Exception as e:  # noqa: BLE001
                    if self.schema is not None and not parts and type(e).__name__ == "BadRequestError" \
                            and (kwargs.get("response_format") or {}).get("type") == "json_schema":
                        # no json_schema on this provider: JSON mode with the schema in the prompt (not a retry)
                        kwargs = d._kwargs(model, system, user, self.schema, self.name, effort, json_mode=True,
                                           messages=self.messages)
                        kwargs.update(stream=True, stream_options={"include_usage": True})
                        chunks = []
                        continue
                    last_error = f"{type(e).__name__}: {str(e)[:300]}"
                    if not parts and type(e).__name__ in RETRYABLE and retries < d.s.llm_max_retries \
                            and d.retry_fits(retry_delay(e, retries)):
                        d._sleep(retry_delay(e, retries))
                        retries += 1
                        chunks = []
                        continue
                    break
                else:
                    if getattr(source, "stalled", False):  # the clock ended a stream that went quiet mid-reply
                        cut = True
                    if cut and not parts:
                        last_error = f"Timeout: the turn's {dl.turn_s:g} s deadline passed before the reply started."
                        break
                    ms = int((time.monotonic() - started) * 1000)
                    full = _rebuild(chunks, kwargs["messages"])
                    text = "".join(parts)
                    finish = "deadline" if cut else _finish_of(chunks)
                    tin, tout = usage_of(full) if full is not None else (None, None)
                    rtok = reasoning_tokens_of(full) if full is not None else None
                    cost = cost_of(full) if full is not None else None
                    thinking = None
                    if full is not None and getattr(full, "choices", None):
                        thinking = thinking_of(full.choices[0].message)
                    if self.use_cache and text and finish not in ("length", "deadline"):
                        d.store.cache_put(key, model, text, tin, tout, cost, thinking, rtok, _student_of_call())
                    self.result = d._log(self.call_type, model, effort, system, user, text, thinking, True, None, ms,
                                         tin, tout, rtok, cost, False, False, attempts, finish, note,
                                         cache_read=cache_read_of(full) if full is not None else None)
                    return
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
