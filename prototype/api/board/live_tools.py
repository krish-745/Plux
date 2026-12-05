"""Two model-facing parts of the live Board, both through the door and both checked by board/runtime.py.

1. Live single commands while Plux talks (DECISIONS 3; 04b:99): board_write, board_draw, board_mark, board_point and
   board_zoom are tool calls inside the `turn` call. Each is linted on arrival against what is on this conversation's
   Board (the chat drawings and the open lesson beat), then sent as one `board_command` event. A refused command goes
   back to the model as a tool error, like any other tool.
2. The scene warm (DECISIONS 9): after a skill is first asked for, a model scene is written in the background on the
   `scene` call type, as NDJSON (DECISIONS 2: one `{"beat", "name", "cmd"}` object per line), validated by
   select_scene (one repair, then the stock lesson), and served from the cache next time. Never on the turn's path.
"""
from __future__ import annotations

import json
import logging
import re
import threading

from pydantic import TypeAdapter, ValidationError

from .runtime import Compiler, SceneRejected
from .schema import Draw, Mark, Point, Write, Zoom

log = logging.getLogger("funda.board.live")

UNSAFE_LABEL = re.compile(r"[<>\[\]]|(?:https?://|www\.|javascript:|data:)\S*", re.I)
LIVE_TOOLS = ("board_write", "board_draw", "board_mark", "board_point", "board_zoom")
MAX_LIVE_COMMANDS = 2  # per turn: each costs a model round (about 2 s on the real model)
_LIVE = TypeAdapter(Write | Draw | Mark | Point | Zoom)

_S, _T = "string", "Board target: an element id, or id.part (node:<key>, stage:<i>, row:<i>, job:<i>, frame:<i>)"
TOOL_DEFS = [
    {"type": "function", "function": {"name": "board_write", "description": (
        "Write a short line on the Board while you talk (at most 120 characters; a rule at most 9 words). "
        "No links or markup."), "parameters": {"type": "object", "properties": {
            "id": {"type": _S, "pattern": "^[a-z][a-z0-9_-]{0,63}$"},
            "content": {"type": _S, "maxLength": 250},
            "kind": {"type": _S, "enum": ["text", "math", "code", "list", "callout", "quote"]},
            "style": {"type": _S, "enum": ["plain", "rule", "muted"]}}, "required": ["id", "content"]}}},
    {"type": "function", "function": {"name": "board_draw", "description": (
        "Draw one checked component on the Board: tree {keys, insert}, funnel {stages:[{label,count}]}, stack "
        "{function: factorial|sum, n}, schedule {processes:[{label,arrive,burst}]}, table {columns, rows:[{label,"
        "values}], op, threshold}, equation {formula: precision|ltv_cac, values}, matrix {a, b, row, column}, "
        "contrast {foreground, background, size}. Code computes every answer."),
        "parameters": {"type": "object", "properties": {
            "id": {"type": _S, "pattern": "^[a-z][a-z0-9_-]{0,63}$"},
            "data": {"type": "object", "description": "the component, with a 'component' key"}},
            "required": ["id", "data"]}}},
    {"type": "function", "function": {"name": "board_mark", "description": "Circle, underline or highlight a target.",
        "parameters": {"type": "object", "properties": {
            "target": {"type": _S, "description": _T},
            "style": {"type": _S, "enum": ["circle", "underline", "highlight"]}}, "required": ["target", "style"]}}},
    {"type": "function", "function": {"name": "board_point", "description": "Point at a target as you say it.",
        "parameters": {"type": "object", "properties": {"target": {"type": _S, "description": _T}},
                       "required": ["target"]}}},
    {"type": "function", "function": {"name": "board_zoom", "description": "Zoom to a target, or reset.",
        "parameters": {"type": "object", "properties": {"target": {"type": _S, "description": _T},
                                                        "reset": {"type": "boolean"}}}}},
]


class LiveBoard:
    """What Plux has drawn in this conversation outside a lesson, as the runtime's own compiler sees it."""

    def __init__(self) -> None:
        self.compiler = Compiler(frozenset(), frozenset())
        self.lock = threading.Lock()

    def lint(self, name: str, args: dict, lesson_targets: frozenset[str] = frozenset()) -> dict:
        """The public command, or SceneRejected / ValidationError. Writes and draws go to the main slot."""
        cmd = {"command": name, **{k: v for k, v in (args or {}).items() if v is not None}}
        if name in ("board_write", "board_draw"):
            cmd["slot"] = "main"
            cmd.pop("near", None)
        if name == "board_draw" and isinstance(cmd.get("data"), str):
            cmd["data"] = json.loads(cmd["data"])
        parsed = _LIVE.validate_python(cmd)
        with self.lock:
            target = getattr(parsed, "target", None)
            if isinstance(parsed, (Mark, Point, Zoom)) and target in lesson_targets:
                return parsed.model_dump(mode="json", exclude_none=True, by_alias=True)
            public, _ = self.compiler.command(parsed)
            return public


def run_live_tool(board: LiveBoard, name: str, args: dict, lesson_targets: frozenset[str]) -> tuple[dict | None, dict]:
    """(the command to send, the tool result for the model)."""
    try:
        public = board.lint(name, args, lesson_targets)
    except (SceneRejected, ValidationError, ValueError, TypeError) as e:
        why = str(e).splitlines()[0][:160] if isinstance(e, SceneRejected) else "invalid command or component data"
        return None, {"error": "refused", "detail": why}
    return public, {"drawn": True, "id": public.get("id") or public.get("target")}


# -- the code-built explain lesson ---------------------------------------------------------------------------------

def explain_draft(skill_id: str) -> dict:
    """A lesson code writes at once for a card with no stock or cached scene (DECISIONS: never chat only): where the
    card sits in the course graph (what it needs, what it opens), drawn with lane D's explain primitives. No answers,
    no numbers in narration; Plux's chat reply carries the teaching until the model scene is cached."""
    from prototype.api.plux import kgdata

    names = kgdata.graph().names

    def label(i: str) -> str:
        text = re.sub(r"\s+", " ", UNSAFE_LABEL.sub(" ", names.get(i) or i.replace("_", " "))).strip()
        return text if len(text) <= 48 else text[:47].rsplit(" ", 1)[0] + "…"

    pre, post = kgdata.prereqs(skill_id)[:3], kgdata.dependents(skill_id)[:3]
    if pre or post:
        nodes = [{"id": "this", "label": label(skill_id)}]
        nodes += [{"id": f"p{i}", "label": label(x)} for i, x in enumerate(pre)]
        nodes += [{"id": f"n{i}", "label": label(x)} for i, x in enumerate(post)]
        edges = [[f"p{i}", "this", "needed for"] for i in range(len(pre))]
        edges += [["this", f"n{i}", "leads to"] for i in range(len(post))]
        data = {"component": "diagram", "nodes": nodes, "edges": edges}
        target, why = "map.node:this", "Here is where this topic sits: what it builds on, and what it opens."
    else:
        data = {"component": "steps", "items": [f"Name it: {label(skill_id)}"[:72], "See one small example",
                                                 "Say what it is for, in one line"]}
        target, why = "map.step:0", "Three steps for this one: name it, see an example, then say what it is for."
    return {"v": 1, "skill_id": skill_id, "title": label(skill_id), "beats": [
        {"name": "why", "commands": [
            {"command": "board_layout", "template": "single"},
            {"command": "board_draw", "id": "map", "slot": "main", "data": data},
            {"command": "board_say", "text": why}]},
        {"name": "build", "commands": [
            {"command": "board_point", "target": target},
            {"command": "board_say", "text": "Start here. The chat walks you through it."}]},
        {"name": "say_back", "commands": [
            {"command": "board_say", "text": "Now say it back in one line: what is it for?"}]},
    ]}


def explain_lesson(skill_id: str):
    """The compiled explain lesson, or None when the card is unknown or its labels don't pass the lints."""
    from .gen.compile import compile_draft
    from .runtime import base_skill_ids

    if skill_id not in base_skill_ids():
        return None
    try:
        return compile_draft(explain_draft(skill_id), mode="explain")
    except (SceneRejected, ValidationError, ValueError, TypeError):
        log.warning("explain lesson for %s did not compile", skill_id, exc_info=True)
        return None
