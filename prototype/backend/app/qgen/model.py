"""The one door qgen uses to reach a model. Always LLM_MODEL: no role picks its own model (plan §2.4, decision 2).

`DoorModel` goes through the prototype's model door (prototype/api/modeldoor): per-call effort, a cache keyed on
model + effort + input, Retry-After retries, a daily cap and a call log with tokens and reasoning tokens. It never
raises; a failed call comes back with ok=False and the pipeline rejects or falls back.
`ScriptedModel` is the offline stand-in for tests and evals.
"""

from __future__ import annotations

import threading
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any, Protocol


@dataclass
class Reply:
    role: str
    parsed: dict | None
    ok: bool
    error: str | None = None
    effort: str = ""
    ms: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    reasoning_tokens: int = 0
    cost_usd: float = 0.0
    cached: bool = False


class Model(Protocol):
    def ask(self, role: str, *, system: str, user: str, schema: dict[str, Any], name: str, effort: str) -> Reply: ...


@dataclass
class Ledger:
    """Every reply of one candidate's run, for the cost and latency report."""
    replies: list[Reply] = field(default_factory=list)
    _lock: threading.Lock = field(default_factory=threading.Lock, repr=False)

    def add(self, r: Reply) -> Reply:
        with self._lock:
            self.replies.append(r)
        return r

    def totals(self) -> dict[str, Any]:
        rs = self.replies
        return {"calls": len(rs), "cached": sum(r.cached for r in rs),
                "input_tokens": sum(r.input_tokens for r in rs), "output_tokens": sum(r.output_tokens for r in rs),
                "reasoning_tokens": sum(r.reasoning_tokens for r in rs),
                "cost_usd": round(sum(r.cost_usd for r in rs), 6), "ms_sum": sum(r.ms for r in rs),
                "by_role": {k: sum(1 for r in rs if r.role == k) for k in sorted({r.role for r in rs})}}


class DoorModel:
    """Through the prototype door, on LLM_MODEL. The effort is set per call with the door's effort override."""

    # Three items plus reasoning don't fit the chat's caps (low=1200 tokens), so qgen's own door instance gets its
    # own caps and timeouts. Same model, same key, same cache and log: only the ceilings differ. Not env vars.
    MAX_TOKENS = {"low": 8000, "medium": 12000, "high": 24000}
    TIMEOUT_S = {"low": 90, "medium": 150, "high": 300}

    def __init__(self, llm: Any | None = None) -> None:
        from dataclasses import replace

        if llm is None:
            from prototype.api.llm import P1LLM

            llm = P1LLM()
        self.door = llm.door
        s = self.door.s
        self.door.s = replace(s, max_tokens_by_effort={**s.max_tokens_by_effort, **self.MAX_TOKENS},
                              timeout_by_effort={**s.timeout_by_effort, **self.TIMEOUT_S})

    def ask(self, role: str, *, system: str, user: str, schema: dict[str, Any], name: str, effort: str) -> Reply:
        from prototype.api.modeldoor import effort_override

        with effort_override(effort):
            res, parsed = self.door.complete_json(call_type=f"qgen_{role}", system=system, user=user,
                                                  schema=schema, name=name)
        return Reply(role=role, parsed=parsed if isinstance(parsed, dict) else None, ok=bool(res.ok and parsed),
                     error=res.error, effort=res.effort, ms=res.latency_ms, input_tokens=res.input_tokens or 0,
                     output_tokens=res.output_tokens or 0, reasoning_tokens=res.reasoning_tokens or 0,
                     cost_usd=res.cost_usd or 0.0, cached=res.cached)


class ScriptedModel:
    """Replies from a function of (role, user prompt). Records every call so tests can count them."""

    def __init__(self, fn: Callable[[str, str, str], dict | None]) -> None:
        self.fn = fn
        self.calls: list[tuple[str, str]] = []
        self._lock = threading.Lock()

    def ask(self, role: str, *, system: str, user: str, schema: dict[str, Any], name: str, effort: str) -> Reply:
        with self._lock:
            self.calls.append((role, effort))
        out = self.fn(role, system, user)
        return Reply(role=role, parsed=out, ok=out is not None, error=None if out else "scripted: no reply",
                     effort=effort)
