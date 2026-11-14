"""The prototype's door to the model: a subclass of the app's LiteLLM wrapper (app/llm/client.py, stream 6, unchanged).

What it adds, all from env vars (PS section 5; PrototypePlan_v1 section 4.4):
- no `temperature` unless LLM_SEND_TEMPERATURE is set (GPT-6 Luna doesn't accept it), with litellm.drop_params on
  as a backstop;
- a timeout, a token cap and a reasoning effort on every call; retries that honour Retry-After;
- a preflight that asserts a non-empty, uncut reply, so a wrong key or slug shows at once instead of hiding behind
  template fallbacks;
- counts per call kind and of fallbacks, for the admin page.
"""

from __future__ import annotations

import threading
import time
from collections import Counter
from typing import Any

from prototype.api.config import get_p1_settings  # sets LITELLM_LOCAL_MODEL_COST_MAP before litellm loads

from app.config import get_settings
from app.llm.client import LiteLLMClient


class P1LLM(LiteLLMClient):
    def __init__(self) -> None:
        super().__init__(get_settings())
        import litellm

        litellm.drop_params = True
        litellm.num_retries = 2
        self.p1 = get_p1_settings()
        self.counts: Counter = Counter()
        self.fallbacks: Counter = Counter()
        self.latency_ms: list[int] = []
        self._lock = threading.Lock()
        self.last_finish: str | None = None

    def _kw(self) -> dict[str, Any]:
        kw = super()._kw()
        if not self.p1.llm_send_temperature:
            kw.pop("temperature", None)
        kw["timeout"] = self.p1.llm_timeout_s
        kw["max_tokens"] = self.p1.llm_max_tokens
        if self.p1.llm_reasoning_effort:
            kw["reasoning_effort"] = self.p1.llm_reasoning_effort
        return kw

    def _timed(self, kind: str, fn, **kw) -> str:
        t = time.time()
        try:
            out = fn(**kw)
        finally:
            with self._lock:
                self.counts[kind] += 1
                self.latency_ms.append(int((time.time() - t) * 1000))
                self.latency_ms = self.latency_ms[-200:]
        return out

    def text(self, kind: str, *, system: str, user: str) -> str:
        return self._timed(kind, super().complete_text, system=system, user=user)

    def json(self, kind: str, *, system: str, user: str, schema: dict, name: str) -> str:
        return self._timed(kind, super().complete_json, system=system, user=user, schema=schema, name=name)

    def note_fallback(self, kind: str, why: str) -> None:
        with self._lock:
            self.fallbacks[f"{kind}:{why}"] += 1

    def preflight(self) -> dict:
        """One short call. ok only if text came back and wasn't cut off by the token cap."""
        import litellm

        t = time.time()
        try:
            resp = litellm.completion(
                messages=[{"role": "user", "content": "Reply with the single word: ready"}], **self._kw()
            )
            choice = resp.choices[0]
            text = (choice.message.content or "").strip()
            finish = getattr(choice, "finish_reason", None)
            ok = bool(text) and finish != "length"
            return {"ok": ok, "model": self.s.llm_model, "reply": text[:40], "finish_reason": finish,
                    "ms": int((time.time() - t) * 1000)}
        except Exception as e:  # noqa: BLE001 - reported, never raised: the app runs on templates without a model
            return {"ok": False, "model": self.s.llm_model, "error": type(e).__name__, "detail": str(e)[:300],
                    "ms": int((time.time() - t) * 1000)}

    def status(self) -> dict:
        lat = sorted(self.latency_ms)
        p50 = lat[len(lat) // 2] if lat else None
        return {"model": self.s.llm_model, "calls": dict(self.counts), "fallbacks": dict(self.fallbacks),
                "latency_p50_ms": p50}


class NarrateAdapter:
    """narrate() calls llm.complete_text(system, user); route it through P1LLM's counted, guarded path."""

    def __init__(self, llm: P1LLM) -> None:
        self.llm = llm

    def complete_text(self, *, system: str, user: str) -> str:
        return self.llm.text("explain", system=system, user=user)


_llm: P1LLM | None = None
_preflight: dict | None = None


def get_llm() -> P1LLM | None:
    global _llm
    if _llm is None and get_p1_settings().llm_model:
        _llm = P1LLM()
    return _llm


def preflight(force: bool = False) -> dict:
    global _preflight
    if _preflight is None or force:
        llm = get_llm()
        _preflight = llm.preflight() if llm else {"ok": False, "error": "LLM_MODEL is not set"}
    return _preflight
