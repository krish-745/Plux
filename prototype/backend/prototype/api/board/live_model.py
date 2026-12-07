"""The `turn` call, streamed with its tools (04g §1: "streamed text and tools"), through the shared model door.

The door (modeldoor/door.py) streams text (stream_messages) and runs tool rounds unstreamed (complete_tools), but has
no streamed tool round. This is that round, built only from the door's own parts: its model choice, kwargs, effort,
caps, breaker, slots and call log. The rules held (LLM-RULES, 5 Dec): no cache for `turn`; retries only before the
first chunk, honouring Retry-After; never mid-stream. It belongs in the door as `ModelDoor.stream_tools`; it lives here
until the tech lead moves it (noted in the live contract's changes).

`StreamingTurnModel.next()` keeps plux.door.DoorModel's contract ({"tool", "args", "id"} | {"text"}, ModelFailure on a
failed call), so plux.agent.run_turn runs it unchanged. Text pieces go to `on_text` as they arrive; the Board's channel
holds them back until a whole sentence has passed the agent's own checks.
"""
from __future__ import annotations

import time
from collections.abc import Callable
from typing import Any


def stream_tools(door: Any, *, call_type: str, messages: list[dict], tools: list[dict],
                 on_text: Callable[[str], None]) -> tuple[Any, list[dict]]:
    """One streamed tool round. Returns (CallResult, tool_calls) like door.complete_tools; never raises."""
    from prototype.api.modeldoor import door as d

    messages = d._redacted_messages(call_type, messages)
    effort = door.effort_for(call_type)
    chosen, note = door.model_for(call_type, None)
    system, user = d.flatten_for_log(messages)
    why = door.unregistered(call_type)
    if why:
        return door._fail(call_type, chosen or "(none)", effort, system, user, why, note), []
    if door.s.llm_fake:  # the door's fake round asks for no tool; its text arrives as one piece
        r, calls = door.complete_tools(call_type=call_type, messages=messages, tools=tools)
        if r.ok and r.text and not calls:
            on_text(r.text)
        return r, calls
    if not chosen:
        return door._fail(call_type, "(none)", effort, system, user, "No model set. Set LLM_MODEL.", note), []
    if chosen not in door.s.models:
        return door._fail(call_type, chosen, effort, system, user,
                          f"Model '{chosen}' isn't in the allowed list (LLM_MODEL / LLM_MODELS).", note), []
    capped = door.cap_error() or door.provider_gate(chosen)
    if capped:
        return door._fail(call_type, chosen, effort, system, user, capped, note), []
    kwargs = door._kwargs(chosen, system, user, None, None, effort, messages=messages, call_type=call_type)
    kwargs.update(tools=tools, tool_choice="auto", parallel_tool_calls=False, stream=True,
                  stream_options={"include_usage": True})
    completion = d.limited(door._completion or d._litellm_completion())
    started = time.monotonic()
    attempts, retries, last_error, waited = 0, 0, "", 0.0
    parts: list[str] = []
    chunks: list[Any] = []
    while True:
        attempts += 1
        try:
            for chunk in completion(**kwargs):
                chunks.append(chunk)
                piece = d._delta_text(chunk)
                if piece:
                    parts.append(piece)
                    on_text(piece)
        except Exception as e:  # noqa: BLE001
            last_error = f"{type(e).__name__}: {str(e)[:300]}"
            delay = d.retry_delay(e, retries)
            if not chunks and type(e).__name__ in d.RETRYABLE and retries < door.s.llm_max_retries \
                    and door.may_retry(call_type, started, waited, delay):
                door._sleep(delay)
                waited += delay
                retries += 1
                continue
            break
        else:
            ms = int((time.monotonic() - started) * 1000)
            full = d._rebuild(chunks, kwargs["messages"])
            calls = d.tool_calls_of(full.choices[0].message) if full is not None and full.choices else []
            text = "".join(parts)
            tin, tout = d.usage_of(full) if full is not None else (None, None)
            r = door._log(call_type, chosen, effort, system, user, text, None, True, None, ms, tin, tout,
                          d.reasoning_tokens_of(full) if full is not None else None,
                          d.cost_of(full) if full is not None else None, False, False, attempts,
                          d._finish_of(chunks), note, cache_read=d.cache_read_of(full) if full is not None else None)
            door.provider_result(chosen, True)
            d._trace_after(call_type, r)
            return r, calls
    door.provider_result(chosen, False, last_error)
    ms = int((time.monotonic() - started) * 1000)
    r = door._log(call_type, chosen, effort, system, user, "".join(parts), None, False, last_error, ms, None, None,
                  None, None, False, False, attempts, None, note)
    d._trace_after(call_type, r)
    return r, []


class StreamingTurnModel:
    """plux.door.DoorModel with the round streamed. `on_text(piece)` gets each text piece; `on_round()` is called as
    a round starts, so the listener can drop text a round ended up not using (text before a tool call)."""

    def __init__(self, call_type: str, on_text: Callable[[str], None], on_round: Callable[[], None] | None = None,
                 door: Any = None, extra_tools: list[dict] | Callable[[], list[dict]] | None = None) -> None:
        from prototype.api.plux import calls

        if call_type not in {c.type for c in calls.CALLS.values()}:
            raise ValueError(f"call type {call_type!r} is not one of Plux's (calls.py)")
        self.call_type, self.on_text, self.on_round, self._door = call_type, on_text, on_round, door
        self.extra = extra_tools or []  # the live Board commands (DECISIONS 3), answered by the caller; a callable
        # is asked each round, so the caller can stop offering them (a lesson is already on the Board)

    def next(self, offered: list[str], messages: list[dict] | None = None) -> dict:
        from prototype.api.plux import door as pd
        from prototype.api.plux import tools

        door = self._door or pd._shared_door()
        if self.on_round:
            self.on_round()
        extra = self.extra() if callable(self.extra) else self.extra
        # The Board never writes the student's memory on its own (remember/forget save at once): those stay in Talk.
        offered = [n for n in offered if n not in ("remember", "forget")]
        defs = [t for t in tools.ALL_TOOLS if t["function"]["name"] in offered] + list(extra)
        r, tcs = stream_tools(door, call_type=self.call_type, messages=messages or [], tools=defs,
                              on_text=self.on_text)
        if not r.ok:
            from prototype.api.modeldoor.door import error_kind_of

            kind = r.error_kind or error_kind_of(r.error) or "other"
            raise pd.ModelFailure(pd.KINDS.get(kind, "outage"), detail=r.error or "", final=True)
        if tcs:
            tc = tcs[0]
            if "_unparsed" in tc["arguments"]:
                raise pd.ModelFailure("bad_json", detail=str(tc["arguments"]["_unparsed"])[:100])
            return {"tool": tc["name"], "args": tc["arguments"], "id": tc["id"]}
        if r.text:
            self.on_text(" ")  # the stream ended: its last sentence is whole, so it can go out now
        return {"text": r.text or ""}
