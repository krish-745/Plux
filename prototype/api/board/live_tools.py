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
import threading

from pydantic import TypeAdapter, ValidationError

from .runtime import Compiler, SceneRejected
from .schema import Draw, Mark, Point, Write, Zoom

log = logging.getLogger("funda.board.live")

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


# -- the scene warm -------------------------------------------------------------------------------------------------

SCENE_PROMPT_VERSION = "board-scene-ndjson-1"
SCENE_SYSTEM = """You write one Board lesson as NDJSON: one JSON object per line, nothing else, no code fence.
Each line: {"beat":<0-based beat index>,"name":<beat name>,"cmd":<one Board command>}
Beats, 3 to 6, in order: "placement" first, "transfer" last; others from why, build, rule, your_turn, feedback,
say_back.
placement, your_turn and transfer each END with a board_ask; no other beat asks. transfer first board_variant's the
asked component (new numbers, a different answer), then asks again. Draw a component before any board_say about it.
Commands (exact keys only):
 {"command":"board_layout","template":"single"}
 {"command":"board_draw","id":"example","slot":"main","data":<component>}
 {"command":"board_say","text":<at most 2 short sentences, 24 words>}
 {"command":"board_write","id":<new id>,"near":"example","style":"rule"|"plain","content":<text>}  (a rule: 9 words)
 {"command":"board_point","target":"example"}  {"command":"board_mark","target":"example","style":"circle"}
 {"command":"board_clear","region":"all","keep":["example"]}
 {"command":"board_variant","component_id":"example","data":<same kind, new numbers>}
 {"command":"board_ask","component_id":"example","ask":"choose"|"fill"}
Components: tree {"component":"tree","keys":[3-7 ints],"insert":int} (choose); funnel {"component":"funnel",
"stages":[{"label","count"} x3-6, never rising]} (choose); stack {"component":"stack","function":"factorial"|"sum",
"n":2-6}; schedule {"component":"schedule","processes":[{"label","arrive","burst"} x2-6]}; table {"component":"table",
"columns":[..],"rows":[{"label","values":[..]}],"op":"at_least"|"greater_than","threshold":int}; equation
{"component":"equation","formula":"precision"|"ltv_cac","values":[..]}; matrix {"component":"matrix","a":[[..],[..]],
"b":[[..],[..]],"row":0|1,"column":0|1}; contrast {"component":"contrast","foreground":"#rrggbb","background":"#rrggbb",
"size":"body"|"large"} (choose). Code computes every answer: never state one, never write "the answer is". Every
number in a board_say must appear in the drawn data. No links, no < or >. Plain words; numerals always."""


def parse_ndjson(text: str, skill_id: str, title: str) -> dict:
    """NDJSON lines -> the scene dict validate_scene takes. A line that isn't an object is dropped (DECISIONS 2)."""
    beats: list[dict] = []
    for raw in (text or "").splitlines():
        raw = raw.strip().strip(",")
        if not raw.startswith("{"):
            continue
        try:
            line = json.loads(raw)
        except ValueError:
            continue
        if not isinstance(line, dict) or not isinstance(line.get("cmd"), dict) or not isinstance(line.get("beat"), int):
            continue
        while len(beats) <= line["beat"] and len(beats) < 8:
            beats.append({"name": line.get("name"), "commands": []})
        if line["beat"] < len(beats):
            beats[line["beat"]]["commands"].append(line["cmd"])
            beats[line["beat"]]["name"] = beats[line["beat"]]["name"] or line.get("name")
    if not beats:
        raise SceneRejected("L1: no NDJSON command lines")
    return {"v": 1, "skill_id": skill_id, "title": title[:80], "beats": [b for b in beats if b["commands"]]}


def scene_proposer(skill_name: str, student_text: str = "", reply: str = ""):
    """A trusted proposer for runtime.select_scene: one `scene` call per try, through the door."""

    def propose(skill_id: str, repair: str | None) -> dict | None:
        from prototype.api.llm import get_llm

        llm = get_llm()
        if llm is None:
            return None
        user = {"prompt_version": SCENE_PROMPT_VERSION, "skill_id": skill_id, "skill": skill_name,
                "student_message": student_text[:300], "chat_reply": reply[:1200]}
        if repair:
            user["previous_attempt_rejected_because"] = repair
        r = llm.door.complete_text(call_type="scene", system=SCENE_SYSTEM, user=json.dumps(user, ensure_ascii=False))
        if not r.ok:
            return None
        return parse_ndjson(r.text, skill_id, skill_name)

    return propose
