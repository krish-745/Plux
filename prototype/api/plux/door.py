"""Plux's one model caller: a tool-calling step through LiteLLM, lifted from 6.1's door (`complete_tools`,
`tool_calls_of`, the retry delay). Settings are the base's (prototype/api/config.py get_door_settings): model from
LLM_MODEL / LLM_MODEL_BY_CALL, key and base from env, LLM_FAKE=1 for no network. Only registered call types run.

A step returns {"tool", "args", "id"} or {"text"}; a failure raises ModelFailure(kind) and the agent decides whether
to retry or fall back. Retries live in the agent, inside the turn deadline (04i §4), so LiteLLM's own are off."""
from __future__ import annotations

import json
import os
from typing import Any

os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")  # no price-map download: the only egress is the provider

from . import calls, tools  # noqa: E402

KINDS = {"RateLimitError": "rate_limit", "Timeout": "timeout", "APITimeoutError": "timeout",
         "ServiceUnavailableError": "outage", "InternalServerError": "outage", "APIConnectionError": "outage",
         "ContextWindowExceededError": "context", "JSONDecodeError": "bad_json"}


class ModelFailure(Exception):
    def __init__(self, kind: str, retry_after: float | None = None, detail: str = ""):
        super().__init__(f"{kind}: {detail}"[:200])
        self.kind, self.retry_after = kind, retry_after


def _call_spec(call_type: str) -> calls.Call:
    if call_type not in calls.CALLS:
        raise ValueError(f"call type {call_type!r} is not in the registry (calls.py)")
    return calls.CALLS[call_type]


def _retry_after(e: Exception) -> float | None:
    headers = getattr(getattr(e, "response", None), "headers", None) or {}
    try:
        return float(headers.get("retry-after")) if hasattr(headers, "get") and headers.get("retry-after") else None
    except (TypeError, ValueError):
        return None


def tool_calls_of(msg: Any) -> list[dict]:
    out = []
    for tc in getattr(msg, "tool_calls", None) or []:
        fn = tc["function"] if isinstance(tc, dict) else tc.function
        name = fn["name"] if isinstance(fn, dict) else fn.name
        raw = (fn["arguments"] if isinstance(fn, dict) else fn.arguments) or "{}"
        try:
            args = json.loads(raw) if isinstance(raw, str) else dict(raw)
        except (TypeError, ValueError) as e:
            raise ModelFailure("bad_json", detail=str(e)) from e
        out.append({"id": (tc["id"] if isinstance(tc, dict) else tc.id) or f"call_{len(out)}", "name": name,
                    "args": args if isinstance(args, dict) else {}})
    return out


class FakeModel:
    """LLM_FAKE=1: no key, no network, same answer every time."""

    def next(self, offered: list[str], messages: list[dict] | None = None) -> dict:
        said = next((m["content"] for m in reversed(messages or []) if m["role"] == "user"), "")
        said = said.rsplit("# Student says\n", 1)[-1]
        return {"text": f"Fake mode is on, so no model is connected. You said: {' '.join(said.split()[:20])}."}


class LiveModel:
    def __init__(self, call_type: str, completion_fn=None):
        self.call = _call_spec(call_type)
        self._completion = completion_fn

    def next(self, offered: list[str], messages: list[dict] | None = None) -> dict:
        from prototype.api.config import get_door_settings
        s = get_door_settings()
        model = s.llm_model_by_call.get(self.call.type) or s.llm_model
        if not model:
            raise ModelFailure("outage", detail="no model set (LLM_MODEL)")
        kw: dict[str, Any] = {"model": model, "messages": messages, "timeout": self.call.timeout_s,
                              "max_tokens": self.call.out_cap, "num_retries": 0}
        if offered:
            kw["tools"] = [t for t in tools.TOOLS if t["function"]["name"] in offered]
            kw["tool_choice"], kw["parallel_tool_calls"] = "auto", False
        if s.llm_api_key:
            kw["api_key"] = s.llm_api_key
        if s.llm_api_base:
            kw["api_base"] = s.llm_api_base
        effort = s.llm_effort_by_call.get(self.call.type) or s.llm_reasoning_effort
        if effort:
            kw["reasoning_effort"] = effort
        if self._completion is None:
            import litellm
            litellm.drop_params = True
            self._completion = litellm.completion
        try:
            resp = self._completion(**kw)
        except Exception as e:  # noqa: BLE001 - every provider failure becomes a kind the agent handles
            raise ModelFailure(KINDS.get(type(e).__name__, "outage"), _retry_after(e), type(e).__name__) from e
        msg = resp.choices[0].message
        tcs = tool_calls_of(msg)
        if tcs:
            return {"tool": tcs[0]["name"], "args": tcs[0]["args"], "id": tcs[0]["id"]}
        return {"text": getattr(msg, "content", None) or ""}


def model_for(lane: str):
    if os.environ.get("LLM_FAKE", "").strip().lower() in ("1", "true", "yes"):
        return FakeModel()
    return LiveModel(calls.for_lane(lane).type)
