"""Page awareness (Part 2 §2.3, decision PC-03): the page is data sent with each turn, placed in V.

The page object is client input and untrusted: every field is checked against records and unknown values are dropped,
never passed to the model. What the screen shows ("showing") comes from the server's own records, not the client.
The page also gives a side question its way back (`resume`).
"""

from __future__ import annotations

import re
from typing import Any

SCREENS = ("today", "plan", "practise", "you", "start", "board", "mock")
VIEWS = ("path", "semester", "week", "history")
_ITEM = re.compile(r"^[\w:.\-]{1,120}$")


def _known_item(item_id: str) -> bool:
    from prototype.api import kg_read

    try:
        return kg_read.item_public(item_id) is not None
    except Exception:  # noqa: BLE001 - an id the graph can't parse is unknown
        return False


def validate(w, sid: str, raw: dict | None) -> dict:
    """Keep only what checks out: a known screen, a known topic, a real question, a real plan version."""
    raw = raw or {}
    out: dict[str, Any] = {}
    if raw.get("screen") in SCREENS:
        out["screen"] = raw["screen"]
    topic = raw.get("topic")
    if isinstance(topic, str) and topic in w.kg.micro:
        out["topic"] = topic
    item = raw.get("item_id")
    if isinstance(item, str) and _ITEM.match(item) and _known_item(item):
        out["item_id"] = item
    if raw.get("view") in VIEWS:
        out["view"] = raw["view"]
    step = raw.get("step")
    if isinstance(step, dict):
        try:
            n, of = int(step.get("n")), int(step.get("of"))
            if 1 <= n <= of <= 200:
                out["step"] = {"n": n, "of": of}
        except (TypeError, ValueError):
            pass
    oc = raw.get("open_change")
    if isinstance(oc, int) and not isinstance(oc, bool) and 1 <= oc <= w.latest(sid)[0]:
        out["open_change"] = oc
    mins = raw.get("minutes")
    if isinstance(mins, int) and not isinstance(mins, bool) and 1 <= mins <= 600:
        out["minutes"] = mins
    from prototype.api import copilot  # Part 9 §9.3: the moves this screen declares, checked

    av = copilot.validate_available(raw.get("available"), out.get("screen"))
    if av:
        out["available"] = av
    return out


def showing(w, sid: str, pg: dict) -> list[str]:
    """Up to 8 ids the screen is showing, from the server's records."""
    v, plan = w.latest(sid)
    screen = pg.get("screen")
    week = [b["micro"] for b in plan.get("week", {}).get("blocks", [])]
    sem = plan.get("semesters", {}).get(str(w.profile(sid).current_semester), [])
    if screen in ("practise", "board"):
        ids = [pg["topic"]] if pg.get("topic") else []
    elif screen == "plan":
        view = pg.get("view") or "week"
        if view == "week":
            ids = week
        elif view == "history":
            ids = [f"v{n}" for n in range(v, max(0, v - 8), -1)]
        else:
            ids = sem
        if pg.get("open_change"):
            ids = [f"v{pg['open_change']}"] + ids
    elif screen == "today":
        ids = week
    else:
        ids = []
    return list(dict.fromkeys(ids))[:8]


def for_model(w, sid: str, pg: dict) -> dict:
    """What V carries about the page: at most 150 tokens."""
    if not pg:
        return {}
    out = {k: pg[k] for k in ("screen", "view", "topic", "step", "open_change", "minutes") if k in pg}
    if pg.get("item_id"):
        out["question_open"] = True  # the id itself stays out of the prompt
    out["showing"] = showing(w, sid, pg)
    if pg.get("available"):
        from prototype.api import copilot

        out["can_show"] = copilot.for_model(pg["available"])
    return out


def resume(pg: dict, thread: dict | None = None) -> dict:
    """Where a side question returns to, built by code from the page or the board's state (PROF-04)."""
    pg = pg or {}
    state = (thread or {}).get("state") or {}
    if pg.get("screen") == "practise" or (thread or {}).get("kind") == "board":
        step = pg.get("step") or state.get("step")
        topic = pg.get("topic") or (thread or {}).get("surface_key")
        if step and step.get("of"):
            label = f"Back to question {step['n']} of {step['of']}"
        elif step:
            label = f"Back to question {step['n']}"
        else:
            label = "Back to the question"
        return {"label": label, "target": {"screen": "practise", "topic": topic, "item_id": pg.get("item_id")}}
    if pg.get("screen") == "plan":
        return {"label": "Back to your plan", "target": {"screen": "plan", "view": pg.get("view") or "week"}}
    if pg.get("screen") == "you":
        return {"label": "Back to You", "target": {"screen": "you"}}
    return {"label": "Back to my plan", "target": {"screen": "today"}}
