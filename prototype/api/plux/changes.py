"""The agent's staged plan changes, as the plan engine's change kinds, and the proposal each one becomes.

Both turn paths use this: POST /api/turn (main) and POST /api/plux/turn (router). A committed `change` write goes
through professor.change_reply -> proposals.create, so it becomes a p1_proposals row with a Change card the student
approves at /api/students/{sid}/proposals/{id}/approve. Nothing is applied from chat.

The other agent kinds (add_review, pin_first, defer, set_minutes, set_steps_done, notebook_*) have no engine change
yet: they stay in the turn's detail, with no card.
"""
from __future__ import annotations

import logging
from types import SimpleNamespace

log = logging.getLogger(__name__)


def staged(writes: list[dict]) -> tuple[list[tuple[str, dict, str]], list[str]]:
    """(kind, payload, reason) for each committed write the engine can propose, and the change kinds it can't."""
    mapped, unmapped = [], []
    for wr in writes:
        if wr.get("kind") == "change":
            args = wr.get("args") or {}
            if wr.get("change") == "change_goal" and args.get("goal"):
                mapped.append(("change_goal", {"goal_id": str(args["goal"])}, wr.get("why") or "a goal change"))
            elif wr.get("change") == "busy_day" and args.get("date"):  # a calendar change: calendar_busy
                free = max(0, min(600, int(args.get("minutes") or 0)))  # the agent's args.minutes: study time kept
                mapped.append(("busy_day", {"date": str(args["date"]), "minutes_free": free,
                                            "label": str(args.get("label") or "busy")[:60]}, wr.get("why") or "a busy day"))
            else:
                unmapped.append(str(wr.get("change")))
        elif wr.get("kind") == "profile" and (wr.get("fields") or {}).get("hours_per_week") is not None:
            h = float(wr["fields"]["hours_per_week"])
            mapped.append(("set_hours", {"hours_per_week": h}, f"plan for {h:g} hours a week"))
    return mapped, unmapped


def cards(sid: str, thread_id: str | None, text: str, writes: list[dict], limit: int | None = None) -> list[dict]:
    """professor.change_reply for each change the turn proposed (at most `limit`): the Professor's reply dicts, each
    with `proposal` (a card to approve, or applied when the tier allows) or, when the engine refuses, words saying
    why and no proposal. A change that fails stays out; the turn's words still stand."""
    from prototype.api import professor
    from prototype.api.engine import world

    mapped, _ = staged(writes)
    out = []
    for kind, payload, reason in mapped[:limit]:
        t = SimpleNamespace(sid=sid, thread={"id": thread_id} if thread_id else None, text=text, untrusted=False,
                            modality="text", intent="plan_request")
        try:
            out.append(professor.change_reply(world(), t, kind, payload, reason))
        except Exception:  # noqa: BLE001 - the reply still stands without its card
            log.exception("plux change %s failed", kind)
    return out
