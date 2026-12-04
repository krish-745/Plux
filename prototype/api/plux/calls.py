"""Plux's call types (04g §1, R-269). Each names a row in the base's registry (prototype/api/modeldoor/registry.py),
which owns the model, effort, output cap and retry wait; the door refuses any other name. Here: the prompt version, the
input ceiling the prompt is cut to, and the turn's deadlines.

04g names the side call `side`; the base registry names it `side_question`, so Plux uses the base's name (flagged to the
tech lead, who owns call types)."""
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
    output: str          # what comes back
    fallback: str        # what the student sees when it fails


# 04i §2 replaces 04c §5's 8,000-token main input with a 50K ceiling (CHAT_CONTEXT_TARGET); side keeps 04c's 5,000.
CALLS: dict[str, Call] = {
    "turn": Call("turn", "plux-turn-1", int(_f("CHAT_CONTEXT_TARGET", 50_000)), "tools+text", "code_led"),
    "side": Call("side_question", "plux-side-1", 5_000, "tools+text", "code_led"),
    # 04c §2: role play's input cap is 6,000. 04g names a `roleplay` call type, but the base registry has none yet (the
    # tech lead's path), so it runs as `turn` with its own prompt version until that row exists (T172 handoff).
    "roleplay": Call("turn", "plux-roleplay-1", 6_000, "text", "code_led"),
    # T201: the one agent (PLUX_AGENT_TOOLS), on the same registry row with its own prompt versions
    "agent": Call("turn", "plux-agent-1", int(_f("CHAT_CONTEXT_TARGET", 50_000)), "tools+text", "code_led"),
    "agent_roleplay": Call("turn", "plux-agent-roleplay-1", 6_000, "tools+text", "code_led"),
}

# P0 (4 Dec): the old 12 / 7 cut off the real model's 2nd tool round (the demo's turn 1 fell back). A real 2-round turn
# takes 5-13 s, so a 2nd round must be allowed to start after a slow 1st (up to ~10 s) and the retry budget must outlast
# the whole turn. 12 / 20 is the smallest pair that fits those times; the demo ran 20 / 30. Both are env vars.
TURN_DEADLINE_S = _f("TURN_DEADLINE_S", 20.0)         # 04g, llm_v2_a
ROUND_START_CUTOFF_S = _f("ROUND_START_CUTOFF_S", 12.0)
MAX_ROUNDS = int(_f("MAX_ROUNDS", 4))
MAX_RETRIES = 2                                       # 04i §4: two retries inside the turn deadline, then code-led


def for_lane(lane: str) -> Call:
    return CALLS[lane] if lane in ("side", "roleplay", "agent", "agent_roleplay") else CALLS["turn"]
