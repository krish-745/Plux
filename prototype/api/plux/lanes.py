"""Lanes (04c §2). Code picks the lane from the request; the model never does."""
from __future__ import annotations

ALL = ("main", "side", "talk", "offrecord", "system", "roleplay")
ROLEPLAY_KINDS = {"M5", "M6", "M8"}

# tool -> (lanes that offer it, kept on an untrusted turn). 04c §3; roleplay and system offer none. E17: an untrusted
# turn loses every write tool, remember, start_check and start_modality included (unless a signed §6 row changes it).
TOOL_LANES: dict[str, tuple[set[str], bool]] = {
    "update_profile": ({"main", "talk", "offrecord"}, False),
    "propose_change": ({"main", "talk", "offrecord"}, False),
    "start_check":    ({"main", "offrecord"}, False),
    "search_notes":   ({"main", "side", "talk", "offrecord"}, True),
    "remember":       ({"main", "side", "talk", "offrecord"}, False),
    "recall":         ({"main", "side", "talk", "offrecord"}, True),
    "forget":         ({"main", "talk", "offrecord"}, False),
    "show_cards":     ({"main", "talk", "offrecord"}, True),
    "open_lesson":    ({"main", "talk", "offrecord"}, True),
    "ask_choice":     ({"main", "talk", "offrecord"}, True),
    "start_modality": ({"main", "talk", "offrecord"}, False),
    "explain_path":   ({"main", "talk", "offrecord"}, True),
}


def choose(context: dict, text: str = "", hint: str | None = None) -> str:
    """The lane for this turn. `hint` is TurnIn.lane from the dock: only main or side are accepted (04c §8 A7)."""
    page = context.get("page") or {}
    if context.get("event"):
        return "system"
    if page.get("modality_session") and page.get("kind") in ROLEPLAY_KINDS:
        return "roleplay"
    if context.get("btw") or hint == "side" or text.lstrip().lower().startswith("/btw"):
        return "side"
    if context.get("off_record"):
        return "offrecord"
    if page.get("screen") == "talk" or ("goal" in context and context["goal"] is None):
        return "talk"
    return "main"


def offered(lane: str, untrusted: bool = False) -> set[str]:
    return {n for n, (ls, keep) in TOOL_LANES.items() if lane in ls and (keep or not untrusted)}
