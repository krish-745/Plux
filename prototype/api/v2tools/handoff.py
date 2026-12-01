"""The black box behind open_lesson and start_modality (decided 2026-12-02).

Neither the board lesson nor any modality runs yet. Both tools hand Plux's instructions to one place, a Handoff:
the tool, what to run, the card, the page context and the instructions the model wrote in the tool call. The show
event carries it to the screen now; whatever runs lessons and modalities later registers itself in RUNNERS and gets
the same Handoff, so the model's side of the contract doesn't change when the runner lands.

TODO(handoff-runner): register a runner per tool ("open_lesson", "start_modality") from the backend, and render the
`lesson` and `modality` show events in the frontend."""

from __future__ import annotations

import logging
from typing import Any, Callable

log = logging.getLogger(__name__)

RUNNERS: dict[str, Callable[[dict], dict | None]] = {}  # tool name -> runner(handoff) -> {scene | session...}


def register(tool: str, runner: Callable[[dict], dict | None]) -> None:
    RUNNERS[tool] = runner


def deliver(ctx: Any, tool: str, kind: str, handoff: dict) -> dict | None:
    """Put the handoff on screen as a `show` event of `kind`, and pass it to the tool's runner if one exists.
    Returns what the runner returned (None while nothing is built). A runner failure never breaks the turn."""
    ran = None
    runner = RUNNERS.get(tool)
    if runner is not None:
        try:
            ran = runner(handoff)
        except Exception:  # noqa: BLE001
            log.warning("%s runner failed", tool, exc_info=True)
    ctx.actions.append({"type": "show", "kind": kind, "data": {**handoff, "run": ran}})
    return ran


def instructions(raw: Any, fields: dict[str, tuple[type, int]]) -> tuple[dict | None, str | None]:
    """Trim the model's instructions to the declared fields: str fields to their length, list fields to their count
    of strings. Returns (clean, None) or (None, why)."""
    if not isinstance(raw, dict):
        return None, "instructions must be an object"
    out: dict = {}
    for name, (typ, cap) in fields.items():
        v = raw.get(name)
        if v is None:
            out[name] = None
        elif typ is str:
            out[name] = str(v).strip()[:cap] or None
        elif typ is list:
            out[name] = [str(x).strip()[:200] for x in v if str(x).strip()][:cap] if isinstance(v, list) else None
        elif typ is int:
            out[name] = int(v) if isinstance(v, int) and not isinstance(v, bool) and 0 < v <= cap else None
    return out, None
