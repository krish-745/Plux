"""Plux's model step, through the base's model door (prototype/api/modeldoor, N2). No LiteLLM here: the door owns the
model choice, key, fake mode (LLM_FAKE=1), cache, caps, breaker, retries and the call log. It refuses any call type
not in modeldoor/registry.py.

A step returns {"tool", "args", "id"} or {"text"}; a failure raises ModelFailure(kind) and the agent falls back. The
door has already retried inside its own wait (registry retry_s), so a door failure is `final` and the agent doesn't
retry it again; only bad tool arguments (a fresh call may fix them) are left to the agent's retry."""
from __future__ import annotations

from typing import Any

from . import calls, tools

# modeldoor.door.error_kind_of -> the kinds the agent knows
KINDS = {"rate_limit": "rate_limit", "timeout": "timeout", "context_window": "context", "cap": "cap",
         "student_cap": "cap", "busy": "outage", "other": "outage"}


class ModelFailure(Exception):
    def __init__(self, kind: str, retry_after: float | None = None, detail: str = "", final: bool = False):
        super().__init__(f"{kind}: {detail}"[:200])
        self.kind, self.retry_after, self.final = kind, retry_after, final


def _shared_door():
    from prototype.api.llm import get_llm
    llm = get_llm()
    if llm is None:
        raise ModelFailure("outage", detail="no model set (LLM_MODEL)", final=True)
    return llm.door


class DoorModel:
    """One tool-calling round per next(). `door` is a ModelDoor; None takes the app's shared one (llm.get_llm)."""

    def __init__(self, call_type: str, door: Any = None):
        if call_type not in {c.type for c in calls.CALLS.values()}:
            raise ValueError(f"call type {call_type!r} is not one of Plux's (calls.py)")
        self.call_type, self._door = call_type, door

    def next(self, offered: list[str], messages: list[dict] | None = None, force: str | None = None) -> dict:
        """`force` names a tool the model must call this round (the deeper pass's search_notes)."""
        door = self._door or _shared_door()
        defs = [t for t in tools.ALL_TOOLS if t["function"]["name"] in offered]
        if defs:
            choice = {"type": "function", "function": {"name": force}} if force and force in offered else "auto"
            r, tcs = door.complete_tools(call_type=self.call_type, messages=messages or [], tools=defs,
                                         **({"tool_choice": choice} if choice != "auto" else {}))
        else:
            r, _ = door.complete_messages(call_type=self.call_type, messages=messages or [])
            tcs = []
        if not r.ok:
            from prototype.api.modeldoor.door import error_kind_of
            kind = r.error_kind or error_kind_of(r.error) or "other"
            raise ModelFailure(KINDS.get(kind, "outage"), detail=r.error or "", final=True)
        if tcs:
            tc = tcs[0]
            if "_unparsed" in tc["arguments"]:
                raise ModelFailure("bad_json", detail=str(tc["arguments"]["_unparsed"])[:100])
            return {"tool": tc["name"], "args": tc["arguments"], "id": tc["id"]}
        return {"text": r.text or ""}


def model_for(lane: str, door: Any = None) -> DoorModel:
    return DoorModel(calls.for_lane(lane).type, door)
