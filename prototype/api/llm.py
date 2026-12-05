"""The prototype's door to the model: a thin shim over the 6.1 model door (`prototype/api/modeldoor`).

Callers (explain, professor, the hint route) keep the interface they had: `text()` and `json()` return the reply text
and raise when there is none, so their template fallbacks still fire. Everything else lives in the door, all from env
vars (PS section 5; PrototypePlan_v1 section 4.4):
- cache, daily cap, retries that honour Retry-After, a call log with tokens, reasoning tokens and cost;
- a reasoning effort per request (the chat's low/medium/high switch), per call type (LLM_EFFORT_BY_CALL) or default;
- the model's thinking on every result (`last()`), for the chat to show on medium and high;
- no `temperature` unless LLM_SEND_TEMPERATURE is set (GPT-6 Luna doesn't accept it);
- a preflight that asserts a non-empty, uncut reply, so a wrong key or slug shows at once.
"""

from __future__ import annotations

import threading
import time
from collections import Counter
from typing import Any

from prototype.api.config import get_door_settings, get_p1_settings  # sets LITELLM_LOCAL_MODEL_COST_MAP first
from prototype.api.modeldoor import CallResult, ModelDoor, registry
from prototype.api.modeldoor.door import current_request, off_record
from prototype.api.modeldoor.store import make_store, now_iso


class LLMUnavailable(RuntimeError):
    """The door returned no usable reply (provider down, cap, cut off, not JSON). Callers fall back."""


class P1LLM:
    def __init__(self, completion_fn: Any = None) -> None:
        import litellm

        litellm.drop_params = True  # backstop: a provider that refuses a parameter drops it instead of failing
        litellm.num_retries = 0  # the door retries, honouring Retry-After; no second layer
        self.ds = get_door_settings()
        self.door = ModelDoor(self.ds, make_store(self.ds.data_dir), completion_fn=completion_fn)
        self.counts: Counter = Counter()
        self.fallbacks: Counter = Counter()
        self.latency_ms: list[int] = []
        self._lock = threading.Lock()
        self.last_finish: str | None = None

    @property
    def s(self) -> Any:
        return self.ds

    def _count(self, kind: str, r: CallResult) -> None:
        with self._lock:
            self.counts[kind] += 1
            if not r.cached:
                self.latency_ms.append(r.latency_ms)
                self.latency_ms = self.latency_ms[-200:]
            self.last_finish = r.finish_reason

    def allowed_models(self) -> list[str]:
        """The models a caller may pass as `model=` (built from LLM_MODEL and LLM_MODELS). Feeds the model dropdown."""
        return self.door.allowed_models()

    def call_text(self, kind: str, *, system: str, user: str, model: str | None = None) -> CallResult:
        r = self.door.complete_text(call_type=kind, system=system, user=user, model=model)
        self._count(kind, r)
        return r

    def text(self, kind: str, *, system: str, user: str, model: str | None = None) -> str:
        """`model` overrides LLM_MODEL for this call only; it must be in the allowed list or the call fails (falls back)."""
        r = self.call_text(kind, system=system, user=user, model=model)
        if not r.ok:
            raise LLMUnavailable(r.error or "no reply")
        if r.finish_reason == "length":
            raise LLMUnavailable("cut off by the token cap")
        return r.text

    def json(self, kind: str, *, system: str, user: str, schema: dict, name: str, model: str | None = None) -> str:
        r, parsed = self.door.complete_json(call_type=kind, system=system, user=user, schema=schema, name=name,
                                            model=model)
        self._count(kind, r)
        if not r.ok or parsed is None:
            raise LLMUnavailable(r.error or "no reply")
        return r.text

    def messages(self, kind: str, messages: list[dict], *, schema: dict | None = None, name: str | None = None,
                 model: str | None = None) -> tuple[CallResult, dict | None]:
        """A message-list call (Part 2 §2.8). Returns the call and, with a schema, the parsed object. Never raises:
        callers read `ok` and `error_kind` (a context-window error gets one tighter retry from the caller)."""
        r, parsed = self.door.complete_messages(call_type=kind, messages=messages, schema=schema, name=name,
                                                model=model)
        self._count(kind, r)
        return r, parsed

    def stream(self, kind: str, messages: list[dict], *, model: str | None = None):
        """A streamed message-list call: iterate it for text pieces (or `.events()` for thinking too), then read
        `.result`."""
        return _CountedStream(self, kind, self.door.stream_messages(call_type=kind, messages=messages, model=model))

    def note_fallback(self, kind: str, why: str) -> None:
        with self._lock:
            self.fallbacks[f"{kind}:{why}"] += 1
        req = current_request()
        if req:
            req.fallback()
        ids = req if req and not off_record() else None  # T154/T156: an off-the-record fallback keeps no ids
        try:  # kept in SQLite too, so a restart doesn't lose the count (V8); never lets the caller's fallback fail
            self.door.store.log_fallback({
                "created_at": now_iso(), "call_type": kind, "reason": why[:120],
                "request_id": ids.request_id if ids else None, "route": req.route if req else None,
                "student_id": ids.student_id if ids else None, "session_id": ids.session_id if ids else None})
        except Exception:  # noqa: BLE001
            pass

    def preflight(self) -> dict:
        """One short call, never cached. ok only if text came back and wasn't cut off by the token cap."""
        t = time.time()
        r = self.door.complete_text(call_type="preflight", system="",
                                    user="Reply with the single word: ready", use_cache=False)
        ok = r.ok and bool(r.text.strip()) and r.finish_reason != "length"
        out = {"ok": ok, "model": r.model, "reply": r.text.strip()[:40], "finish_reason": r.finish_reason,
               "effort": r.effort or "default", "fake": r.fake, "ms": int((time.time() - t) * 1000)}
        if not r.ok:
            out.update(error=(r.error or "").split(":")[0], detail=(r.error or "")[:300])
        if ok and not r.fake:  # PRD v2 MDL-01 / K9: probe what the turn needs, not only that text comes back
            out["json"] = self._probe_json()
            out["tools"] = self._probe_tools()
            from prototype.api.modeldoor import capabilities

            capabilities.record_probe(r.model, {"schema": out["json"]["ok"], "tools": out["tools"]["ok"]})
        return out

    PROBE_SCHEMA = {"type": "object", "properties": {"word": {"type": "string"}}, "required": ["word"],
                    "additionalProperties": False}
    PROBE_TOOL = [{"type": "function", "function": {
        "name": "ping", "description": "Answer a ping with one word.",
        "parameters": {"type": "object", "properties": {"word": {"type": "string"}}, "required": ["word"]}}}]

    def _probe_json(self) -> dict:
        """Structured output: the reply fits a one-field schema."""
        r, parsed = self.door.complete_json(call_type="preflight", system="", user='Reply with {"word": "ready"}.',
                                            schema=self.PROBE_SCHEMA, name="probe", use_cache=False)
        return {"ok": bool(r.ok and isinstance(parsed, dict) and parsed.get("word")), "effort": r.effort or "default"}

    def _probe_tools(self) -> dict:
        """Tools: the model asks for the one tool it is told to call. Two tries, since a model may answer in words
        once; the reasoning tokens show whether the effort survived alongside tools (K9)."""
        msgs = [{"role": "system", "content": "You answer only by calling tools."},
                {"role": "user", "content": "Call the ping tool with the word ready."}]
        out = {"ok": False}
        for _ in range(2):
            r, calls = self.door.complete_tools(call_type="preflight", messages=msgs, tools=self.PROBE_TOOL,
                                                use_cache=False)
            out = {"ok": bool(r.ok and any(c.get("name") == "ping" for c in calls)), "effort": r.effort or "default",
                   "reasoning_tokens": getattr(r, "reasoning_tokens", None)}
            if out["ok"] or not r.ok:
                break
        return out

    def status(self) -> dict:
        lat = sorted(self.latency_ms)
        p50 = lat[len(lat) // 2] if lat else None
        return {"model": self.ds.llm_model or ("fake" if self.ds.llm_fake else None), "calls": dict(self.counts),
                "fallbacks": dict(self.fallbacks), "latency_p50_ms": p50,
                "door": {"default_effort": self.ds.llm_reasoning_effort or "model default",
                         "effort_by_call": self.ds.llm_effort_by_call, "model_by_call": self.ds.llm_model_by_call,
                         "cache": self.ds.llm_cache,
                         "fake": self.ds.llm_fake, "daily_cap": self.ds.llm_daily_cap,
                         "data_collection": self.ds.openrouter_data_collection,
                         "today": self.door.store.summary_today(),
                         "real_calls_today": self.door.store.real_calls_today(),
                         # T008: one gateway. Each model's breaker, whether a key is there, the registered call types
                         "breaker": {m: self.door.breaker.state(m) for m in self.door.allowed_models()},
                         "key_missing": self.door.needs_key(self.ds.llm_model) if self.ds.llm_model else None,
                         "call_types": sorted(registry.CALLS)}}


class _CountedStream:
    def __init__(self, llm: "P1LLM", kind: str, sc: Any) -> None:
        self.llm, self.kind, self.sc = llm, kind, sc

    def __iter__(self):
        return (piece for kind, piece in self.events() if kind == "text")

    def events(self):
        """("thinking"|"text", piece) in the order they arrive (the model's reasoning first, when it shows any)."""
        try:
            yield from self.sc.events()
        finally:
            if self.sc.result is not None:
                self.llm._count(self.kind, self.sc.result)

    def close(self) -> None:
        self.sc.close()

    @property
    def result(self) -> CallResult | None:
        return self.sc.result


class NarrateAdapter:
    """narrate() calls llm.complete_text(system, user); route it through P1LLM's counted, guarded path."""

    def __init__(self, llm: P1LLM) -> None:
        self.llm = llm

    def complete_text(self, *, system: str, user: str) -> str:
        return self.llm.text("explain", system=system, user=user)


_llm: P1LLM | None = None
_llm_lock = threading.Lock()
_preflight: dict | None = None


def get_llm() -> P1LLM | None:
    """The configured door, or None when there is no model and no fake (template fallbacks apply)."""
    global _llm
    if _llm is None:
        with _llm_lock:  # two first calls at once (a turn and a retrieval embed) both built it and raced on the DDL
            if _llm is None:
                ds = get_door_settings()
                if ds.llm_model or ds.llm_fake:
                    _llm = P1LLM()
    return _llm


def note_off(call_type: str) -> None:
    """T156 (E7): no model is set (get_llm() is None), so a caller's template, rule or word match stood in. There is
    no door to log it to, so it is counted in `degraded`: kind "model" for a chat call, "embedding" for an embedding."""
    from prototype.api import degraded

    spec = registry.get(call_type)
    degraded.note("embedding" if spec and spec.kind == "embed" else "model", f"off:{call_type}")


_budget_store = None


def budget(top: int = 5) -> dict:
    """T156 (F2): today's model use against the caps, for the admin status. Read from the door's own call log, so it
    shows even with no model set (the log of earlier calls is still there). Days are UTC, as the caps count them."""
    from prototype.api.config import get_chat_settings, get_memory_settings

    global _budget_store
    llm = get_llm()
    if llm is not None:
        store = llm.door.store
    else:
        if _budget_store is None:
            _budget_store = make_store(get_door_settings().data_dir)
        store = _budget_store
    ds, cap_s = get_door_settings(), get_chat_settings().student_daily_cap
    embed_cap = get_memory_settings().embed_daily_cap
    real, emb = store.real_calls_today(), store.embed_calls_today()
    spend = store.spend_today()

    def left(n: int, cap: int) -> int | None:
        return max(cap - n, 0) if cap else None

    return {
        "day": now_iso()[:10],
        "calls": {"today": real, "cap": ds.llm_daily_cap, "left": max(ds.llm_daily_cap - real, 0),
                  "env": "LLM_DAILY_CAP"},
        "embeddings": {"today": emb, "cap": embed_cap or None, "left": left(emb, embed_cap),
                       "env": "LLM_EMBED_DAILY_CAP"},
        "per_student": {"cap": cap_s or None, "env": "LLM_STUDENT_DAILY_CAP",
                        "nearest": [{**r, "left": left(r["calls"], cap_s)} for r in store.students_today(top)]},
        "spend_usd": {"today": round(spend["chat"] + spend["embed"], 6), "chat": round(spend["chat"], 6),
                      "embed": round(spend["embed"], 6),
                      "unpriced_calls": int(store.summary_today().get("unpriced_calls") or 0)},
    }


def preflight(force: bool = False) -> dict:
    global _preflight
    if _preflight is None or force:
        llm = get_llm()
        if llm is None:
            note_off("preflight")
        _preflight = llm.preflight() if llm else {"ok": False, "error": "LLM_MODEL is not set"}
    return _preflight


__all__ = ["LLMUnavailable", "NarrateAdapter", "P1LLM", "budget", "get_llm", "get_p1_settings", "note_off",
           "preflight"]
