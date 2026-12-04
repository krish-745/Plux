"""Lanes (04c §2). Code picks the lane from the request; the model never does."""
from __future__ import annotations

import os

from kb import figures

ALL = ("main", "side", "talk", "offrecord", "system", "roleplay")
ROLEPLAY_KINDS = {"M5", "M6", "M8"}

# Phase L (T172, PLAN L.3): the talk and role-play lanes are built but stay off until the tech lead turns them on.
FLAG = "PLUX_LANES_L"


def phase_l() -> bool:
    return os.environ.get(FLAG, "0").lower() in ("1", "true", "on")


# T201 (G-1): one agent for every typed message. Talk and role play stop being routes: talk is an add-on instruction,
# role play an add-on plus the end_roleplay tool (agent.py). On by default (D2, tech lead's decision, 3 Dec):
# unset or empty means on, and "0", "false" or "off" turns it off.
AGENT_FLAG = "PLUX_AGENT_TOOLS"


def agent_tools() -> bool:
    return os.environ.get(AGENT_FLAG, "1").strip().lower() not in ("0", "false", "off", "no")


def phase_l_tools() -> bool:
    """start_modality's rules and the switch's cost: phase L's lanes, or the one agent that replaces them."""
    return phase_l() or agent_tools()


# update_profile is offered in talk only while the student has no goal (04c §3: "main, talk (no goal)")
TALK_NEEDS_NO_GOAL = {"update_profile"}

# tool -> (lanes that offer it, kept on an untrusted turn). 04c §3; roleplay and system offer none.
TOOL_LANES: dict[str, tuple[set[str], bool]] = {
    "update_profile": ({"main", "talk", "offrecord"}, False),
    "propose_change": ({"main", "talk", "offrecord"}, False),
    "start_check":    ({"main", "offrecord"}, True),
    "search_notes":   ({"main", "side", "talk", "offrecord"}, True),
    "remember":       ({"main", "side", "talk", "offrecord"}, True),
    "recall":         ({"main", "side", "talk", "offrecord"}, True),
    "forget":         ({"main", "talk", "offrecord"}, False),
    "show_cards":     ({"main", "talk", "offrecord"}, True),
    "open_lesson":    ({"main", "talk", "offrecord"}, True),
    "ask_choice":     ({"main", "talk", "offrecord"}, True),
    "start_modality": ({"main", "talk", "offrecord"}, True),
    "explain_path":   ({"main", "talk", "offrecord"}, True),
}


def choose(context: dict, text: str = "", hint: str | None = None) -> str:
    """The lane for this turn. `hint` is TurnIn.lane from the dock: only main or side are accepted (04c §8 A7)."""
    page = context.get("page") or {}
    if context.get("off_record"):
        return "offrecord"
    if context.get("event"):
        return "system"
    if agent_tools():  # no talk or roleplay route: those are the agent's add-ons (agent.py)
        if page.get("modality_session") and page.get("kind") in ROLEPLAY_KINDS:
            return "main"
        if (context.get("btw") or hint == "side" or text.lstrip().lower().startswith("/btw")
                or (page.get("screen") == "practise" and page.get("item_id"))):
            return "side"
        return "main"
    if phase_l() and page.get("modality_session") and page.get("kind") in ROLEPLAY_KINDS:
        return "roleplay"
    if (context.get("btw") or hint == "side" or text.lstrip().lower().startswith("/btw")
            or (page.get("screen") == "practise" and page.get("item_id"))):
        return "side"
    if phase_l() and (page.get("screen") == "talk" or no_goal(context)):
        return "talk"
    return "main"


def no_goal(context: dict) -> bool:
    return "goal" in context and context["goal"] is None


def has_goal(context: dict) -> bool:
    """A goal id is known. Unknown is not a goal, so talk still offers update_profile then (04c §3)."""
    return bool(context.get("goal") or (context.get("page") or {}).get("goal"))


def offered(lane: str, untrusted: bool = False, has_goal: bool = True) -> set[str]:
    if lane == "offrecord":
        return set()
    out = {n for n, (ls, keep) in TOOL_LANES.items() if lane in ls and (keep or not untrusted)}
    if figures.enabled() and "search_notes" in out:
        out.add("attach_figure")
    return out - TALK_NEEDS_NO_GOAL if lane == "talk" and has_goal else out


# the one agent's extra tools (tools.AGENT_TOOLS): read-only, kept on an untrusted turn
AGENT_EXTRA = {"rehearse_switch": {"main"}}


def agent_offered(lane: str, untrusted: bool = False, roleplay: bool = False) -> set[str]:
    """The one agent's tools. In a role play only end_roleplay (no write tool); otherwise the lane's tools as before
    (an untrusted turn drops the writes), plus rehearse_switch. Talk is an instruction, so it takes main's set."""
    if roleplay:
        return {"end_roleplay"}
    return offered(lane, untrusted) | {n for n, ls in AGENT_EXTRA.items() if lane in ls}
