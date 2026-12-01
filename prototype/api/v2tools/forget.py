"""Tool 7, forget(id) (04c §3). Decided 2026-12-01: only the student forgets (03f §6.2), so this tool deletes nothing.
It puts a "Forget this?" card on screen; the student's tap runs the You page's forget (forget.forget through
DELETE /api/students/{sid}/memory/{id}), which reaches every copy (KNW-34). The frontend maps the new action type
`forget_memory` to that route."""

from __future__ import annotations

from typing import Any

from prototype.api.v2tools._common import err, gate, strict

TOOL = strict("forget", "Offer to forget one memory by id. The student confirms with a tap; nothing is deleted until then.",
              {"id": {"type": "integer"}})
LANES = ("main", "talk")
ON_UNTRUSTED = False
STATUS = "Forgetting that"
LIVE = ("active", "proposed")


def run(ctx: Any, args: dict) -> dict:
    from prototype.api import memory_store

    no = gate(ctx, "forget", LANES, ON_UNTRUSTED)
    if no:
        return no
    mid = (args or {}).get("id")
    if not isinstance(mid, int) or isinstance(mid, bool):
        return err("not_found", id=mid)
    try:
        row = memory_store.get(ctx.sid, mid)
    except Exception:  # noqa: BLE001 - a tool failure is a result
        row = None
    if not row or row.get("status") not in LIVE:
        return err("not_found", id=mid)
    ctx.actions.append({"type": "forget_memory", "label": "Forget it", "payload": {"id": mid},
                        "confirm": f"Forget this? {row.get('description') or row.get('name')}"})
    return {"forgotten": False, "asked": True, "id": mid}
