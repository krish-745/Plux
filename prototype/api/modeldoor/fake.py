"""A fake model: no network, no cost, same answer every time. Ported from 6.1-integration professor/llm/fake.py."""

from __future__ import annotations

import json
from typing import Any

from pydantic import BaseModel


def _words(text: str) -> int:
    return len(text.split())


def fake_text(model: str, system: str, user: str) -> tuple[str, int, int]:
    """Echo a short, stable reply. Returns (text, input_tokens, output_tokens), tokens counted as words."""
    snippet = " ".join(user.split()[:24])
    text = f"[fake reply from {model}] You asked: {snippet}"
    return text, _words(system) + _words(user), _words(text)


def _sample(schema: dict[str, Any], defs: dict[str, Any]) -> Any:
    if "$ref" in schema:
        return _sample(defs[schema["$ref"].split("/")[-1]], defs)
    if "enum" in schema:
        return schema["enum"][0]
    if "anyOf" in schema:
        return _sample(schema["anyOf"][0], defs)
    kind = schema.get("type")
    if kind == "object":
        return {k: _sample(v, defs) for k, v in schema.get("properties", {}).items()}
    if kind == "array":
        return [_sample(schema.get("items", {}), defs)]
    return {"string": "fake", "integer": 0, "number": 0.0, "boolean": False, "null": None}.get(kind, "fake")


def fake_json(schema: type[BaseModel]) -> str:
    """A JSON object that fits the schema, with placeholder values."""
    js = schema.model_json_schema()
    return json.dumps(_sample(js, js.get("$defs", {})))


def fake_json_dict(schema: dict[str, Any]) -> str:
    """Same as fake_json, for a plain JSON-schema dict (the prototype's REPLY_SCHEMA, ROUTE_SCHEMA)."""
    return json.dumps(_sample(schema, schema.get("$defs", {})))
