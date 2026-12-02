"""The call registry (04g §1, R-269). Every model call Plux makes names one of these types, and door.py refuses any
other. No model name lives here: the model for a call type comes from env (LLM_MODEL, LLM_MODEL_BY_CALL)."""
from __future__ import annotations

import os
from dataclasses import dataclass


def _f(name: str, default: float) -> float:
    try:
        return float(os.environ.get(name, default))
    except ValueError:
        return default


@dataclass(frozen=True)
class Call:
    type: str
    prompt_version: str
    in_cap: int          # input tokens
    out_cap: int         # output tokens
    timeout_s: float     # first chunk
    output: str          # what comes back
    fallback: str        # what the student sees when it fails


# 04i §2 replaces 04c §5's 8,000-token main input with a 50K ceiling (CHAT_CONTEXT_TARGET); side keeps 04c's 5,000.
CALLS: dict[str, Call] = {
    "turn": Call("turn", "plux-turn-1", int(_f("CHAT_CONTEXT_TARGET", 50_000)), 1200, 8.0, "tools+text", "code_led"),
    "side": Call("side", "plux-side-1", 5_000, 600, 8.0, "tools+text", "code_led"),
}

TURN_DEADLINE_S = _f("TURN_DEADLINE_S", 12.0)         # 04g, llm_v2_a
ROUND_START_CUTOFF_S = _f("ROUND_START_CUTOFF_S", 7.0)
MAX_ROUNDS = int(_f("MAX_ROUNDS", 4))
MAX_RETRIES = 2                                       # 04i §4: two retries inside the turn deadline, then code-led


def for_lane(lane: str) -> Call:
    return CALLS["side"] if lane == "side" else CALLS["turn"]
