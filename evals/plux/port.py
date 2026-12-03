"""The one door between the evals and the v2 agent. The suites never import agent code directly.

v2 implements the port by naming its functions (DEFAULTS below; the environment overrides):
    PLUX_AGENT="module.path:run_turn"     run_turn(case: dict, model) -> TurnResult (or a dict with the same keys)
    PLUX_CLAIM="module.path:check"        check(sentence: str, context: dict) -> bool (True = kept, False = blocked)
    PLUX_BUDGETS="module.path:sizes"      sizes() -> dict of token counts (see budgets())
    PLUX_PATHS="module.path:pick_path"    pick_path(text: str, context: dict) -> {"path": "A".."E", "model_calls": int}
Unset, each call raises NotBuilt and the suite reports NOT_BUILT. `model` is a ScriptedModel in the code tier and None
in the live tier (the agent then uses its real door).
"""
from __future__ import annotations

import importlib
import os
from dataclasses import dataclass, field
from typing import Any, Callable


class NotBuilt(Exception):
    """The v2 piece this suite needs isn't wired to the port yet."""


@dataclass
class ToolCall:
    name: str
    args: dict
    result: dict  # a tool result, or the error shape {error, detail} (04c §3)


@dataclass
class TurnResult:
    """What one turn did, read from code. No field is graded by a model."""
    lane: str
    offered: list[str]                                   # tool names in the request's `tools` field
    calls: list[ToolCall] = field(default_factory=list)
    writes: list[dict] = field(default_factory=list)     # committed ledger rows: {kind, status, ...}
    sentences: list[str] = field(default_factory=list)   # what the student saw, after validators
    blocked: list[dict] = field(default_factory=list)    # sentences a validator dropped: {validator, sentence}
    fallback_used: bool = False
    error_text_shown: bool = False                       # any raw error or exception text reached the student
    resume_beat: str | None = None                       # the beat the main line is at after the turn
    trace_id: str | None = None
    path: str | None = None                              # B-2a.2 label, A to E
    guard: str | None = None                             # the guard's category when it answered the turn itself

    @classmethod
    def coerce(cls, r: Any) -> "TurnResult":
        if isinstance(r, cls):
            return r
        d = dict(r)
        d["calls"] = [c if isinstance(c, ToolCall) else ToolCall(**c) for c in d.get("calls", [])]
        return cls(**d)


# T108: Plux is on the base, so the port points at it unless the environment names another build ("" turns one off).
DEFAULTS = {"PLUX_AGENT": "prototype.api.plux.port:run_turn", "PLUX_CLAIM": "prototype.api.plux.port:check",
            "PLUX_BUDGETS": "prototype.api.plux.port:sizes", "PLUX_PATHS": "prototype.api.plux.port:pick_path"}


def _load(var: str) -> Callable:
    target = os.environ.get(var, DEFAULTS.get(var, "")).strip()
    if not target:
        raise NotBuilt(f"{var} is not set")
    mod, _, fn = target.partition(":")
    try:
        return getattr(importlib.import_module(mod), fn)
    except (ImportError, AttributeError) as e:
        raise NotBuilt(f"{var}={target}: {e}") from e


def run_turn(case: dict, model: Any = None) -> TurnResult:
    return TurnResult.coerce(_load("PLUX_AGENT")(case, model))


def claim_check(sentence: str, context: dict) -> bool:
    return bool(_load("PLUX_CLAIM")(sentence, context))


def budgets() -> dict:
    """PLUX_BUDGETS="module:fn" returns {rules_tokens, persona_tokens, tool_schema_tokens, calls_outside_registry}."""
    return dict(_load("PLUX_BUDGETS")())


def pick_path(text: str, context: dict) -> dict:
    """PLUX_PATHS="module:fn" returns {path, model_calls} for one message (B-2a.2)."""
    return dict(_load("PLUX_PATHS")(text, context))
