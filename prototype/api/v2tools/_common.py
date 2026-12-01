"""Shared bits of the v2 tool modules: the strict schema builder, the error shape and the lane and trust check."""

from __future__ import annotations

from typing import Any


def strict(name: str, description: str, properties: dict[str, dict]) -> dict:
    """04c §3: strict, no extra properties, every field required (optional ones allow null)."""
    return {"name": name, "description": description, "strict": True,
            "parameters": {"type": "object", "properties": properties, "required": list(properties),
                           "additionalProperties": False}}


def err(code: str, **detail: Any) -> dict:
    return {"error": code, "detail": detail}


def gate(ctx: Any, name: str, lanes: tuple[str, ...], on_untrusted: bool) -> dict | None:
    """04c §9: a tool outside the turn's lane is not_found; §7: a write tool on an untrusted turn is refused."""
    if (getattr(ctx, "lane", None) or "main") not in lanes:
        return err("not_found", tool=name)
    if getattr(ctx, "untrusted", False) and not on_untrusted:
        return err("refused", reason="untrusted turn")
    return None
