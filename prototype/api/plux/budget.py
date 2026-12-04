"""Token sizes for the budget checks (04c §5, R-258) and the evals' PLUX_BUDGETS port.

Counted offline as ceil(chars / 3.5): no tokenizer download (the only egress is the provider). That ratio overcounts
English prose against GPT tokenizers, so a pass here is a pass there."""
from __future__ import annotations

import json
import math
import re
from pathlib import Path

PLUX = Path(__file__).resolve().parent


def tokens(text: str) -> int:
    return math.ceil(len(text) / 3.5)


def calls_outside_registry() -> int:
    """LiteLLM imports anywhere in Plux, plus Plux call types the base registry doesn't know. Every model call goes
    through the base's door (prototype/api/modeldoor), which owns LiteLLM and refuses unregistered call types."""
    from prototype.api.modeldoor import registry

    from . import calls
    n = sum(registry.get(c.type) is None for c in calls.CALLS.values())
    for p in PLUX.rglob("*.py"):
        if "tests" in p.parts:
            continue
        n += len(re.findall(r"^\s*(?:import litellm|from litellm)", p.read_text(encoding="utf-8"), re.M))
    return n


def sizes() -> dict:
    from . import persona, prompt, tools
    return {"rules_tokens": tokens(prompt.RULES), "persona_tokens": tokens(persona.load().block),
            "tool_schema_tokens": tokens(json.dumps(tools.TOOLS, separators=(",", ":"))),
            "calls_outside_registry": calls_outside_registry()}
