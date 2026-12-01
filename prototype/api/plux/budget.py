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
    """LiteLLM imports outside door.py. door.py itself refuses unregistered call types (door._call_spec)."""
    n = 0
    for p in PLUX.rglob("*.py"):
        if "tests" in p.parts or p.name == "door.py":
            continue
        n += len(re.findall(r"^\s*(?:import litellm|from litellm)", p.read_text(encoding="utf-8"), re.M))
    return n


def sizes() -> dict:
    from . import persona, prompt, tools
    return {"rules_tokens": tokens(prompt.RULES), "persona_tokens": tokens(persona.load().block),
            "tool_schema_tokens": tokens(json.dumps(tools.TOOLS, separators=(",", ":"))),
            "calls_outside_registry": calls_outside_registry()}
