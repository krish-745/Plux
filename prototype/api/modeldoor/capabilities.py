"""What the configured model can do (part 8 §8.2.3): tools, structured output, and its input window.

The app pins LITELLM_LOCAL_MODEL_COST_MAP=True, so LiteLLM never downloads its price map, and the bundled map has no
entries for some `openrouter/<vendor>/<name>` ids (GPT-5.x among them), while it knows `<vendor>/<name>` and the bare
`<name>`. As written, the tool loop would switch off and the context budget would fall back to 8,192 tokens with the
only models the team may use. So: try the configured id, then `<vendor>/<name>`, then `<name>`. LLM_SUPPORTS_TOOLS and
LLM_CONTEXT_WINDOW override. Computed once per model per process; shown in /api/admin/status.
"""

from __future__ import annotations

import os
from functools import lru_cache

os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")


def _candidates(model: str) -> list[str]:
    out = [model]
    parts = model.split("/")
    if parts[0] == "openrouter" and len(parts) >= 3:
        out += ["/".join(parts[1:]), parts[-1]]
    elif len(parts) == 2:
        out.append(parts[-1])
    return list(dict.fromkeys(out))


@lru_cache(maxsize=32)
def _lookup(model: str) -> dict:
    found = {"tools": False, "schema": False, "reasoning": False, "window": None, "matched": None}
    if not model:
        return found
    try:
        import litellm
    except Exception:  # noqa: BLE001
        return found
    for cand in _candidates(model):
        try:
            info = litellm.get_model_info(cand) or {}
        except Exception:  # noqa: BLE001 - an id the map doesn't know
            continue
        if not info or not info.get("max_input_tokens"):  # a stub entry: try the next spelling
            continue
        found.update(tools=bool(info.get("supports_function_calling")),
                     schema=bool(info.get("supports_response_schema")),
                     reasoning=bool(info.get("supports_reasoning")),
                     window=info.get("max_input_tokens"), matched=cand)
        break
    return found


_probed: dict[str, dict] = {}


def record_probe(model: str | None, found: dict) -> None:
    """What the start-up probe (llm.preflight) saw the model do. It can only take a capability away: the map may
    claim tools for a model that never calls them (PRD v2 MDL-01, K9), and then the tool loop stays off."""
    if model:
        _probed[model] = dict(found)


def probed_off(model: str | None, key: str) -> bool:
    """True when the start-up probe saw this model fail `key` (tools, schema). Only the probe, never the map: a model
    the map doesn't know keeps its normal path until it is seen to fail."""
    return (_probed.get(model or "") or {}).get(key) is False


def capabilities(model: str | None) -> dict:
    """{tools, schema, window, matched, overridden, probed}."""
    out = dict(_lookup(model or ""))
    seen = _probed.get(model or "")
    out["probed"] = seen
    for k in ("tools", "schema"):
        if seen and seen.get(k) is False:
            out[k] = False
    tools_env = (os.environ.get("LLM_SUPPORTS_TOOLS") or "").strip().lower()
    window_env = (os.environ.get("LLM_CONTEXT_WINDOW") or "").strip()
    out["overridden"] = []
    if tools_env in ("1", "true", "yes", "on", "0", "false", "no", "off"):
        out["tools"] = tools_env in ("1", "true", "yes", "on")
        out["overridden"].append("LLM_SUPPORTS_TOOLS")
    if window_env.isdigit() and int(window_env) > 0:
        out["window"] = int(window_env)
        out["overridden"].append("LLM_CONTEXT_WINDOW")
    return out
