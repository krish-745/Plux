"""Tool 9, open_lesson(card, level, instructions) (04c §3; schema 04h §3 plus `instructions`; 04b A.5). Read only.

Decided 2026-12-02: a black box for now. The tool checks the card, gathers the context Plux teaches from (the page and
the question in focus) and takes Plux's own teaching instructions: what the student should get, the steps to put on
the board in order, and one question to end on. All of it goes to handoff.deliver as a `lesson` show event and to the
lesson runner once one is registered. The runner's result is the scene; until it exists, `scene` is null and the
model is told to teach in chat.

TODO(open_lesson-teach): the runner. Backend: turn the handoff into a scene (04b A.5: command list, lints, one repair,
cache by card, level, language, scene_version and seed), with 04c §3's {preparing} branch for an uncached scene.
Frontend: render the `lesson` event and play the scene, Plux typing on the board."""

from __future__ import annotations

from typing import Any

from prototype.api.v2tools import handoff
from prototype.api.v2tools._common import err, gate, strict

TODO = "open_lesson-teach: the board lesson runner is not built yet"
NOTE = "The lesson screen opens without a lesson yet; teach this card in the chat."
LEVELS = ("beginner", "intermediate", "advanced")
PAGE_KEYS = ("screen", "topic", "card", "item_id", "question_id")
MAX_STEPS = 8
INSTRUCTIONS = {"goal": (str, 200), "steps": (list, MAX_STEPS), "check": (str, 200)}

TOOL = strict("open_lesson", "Open a lesson on one skill card at a level (null: the student's own level). Give the "
              "lesson's instructions: what the student should get, the steps to show in order, one question to end on.",
              {"card": {"type": "string"},
               "level": {"type": ["string", "null"], "enum": [*LEVELS, None]},
               "instructions": {"type": "object", "additionalProperties": False,
                                "required": ["goal", "steps", "check"],
                                "properties": {"goal": {"type": "string", "maxLength": 200},
                                               "steps": {"type": "array", "items": {"type": "string"},
                                                         "minItems": 1, "maxItems": MAX_STEPS},
                                               "check": {"type": ["string", "null"], "maxLength": 200}}}})
LANES = ("main", "talk")
ON_UNTRUSTED = True
STATUS = "Opening the lesson"


def _graph() -> tuple[dict[str, str], dict[str, str]]:
    from prototype.api import explain_path

    g = explain_path.graph()
    return g.kinds, g.names


def context_of(ctx: Any) -> dict:
    """The page and the question in focus, as far as the turn knows them (shared with start_modality)."""
    page = getattr(ctx, "page", None) or {}
    focused = getattr(ctx, "focused", None)
    return {"page": {k: page[k] for k in PAGE_KEYS if k in page},
            "focused": {"kind": focused.get("kind"), "id": focused.get("id")} if isinstance(focused, dict) else None}


def run(ctx: Any, args: dict) -> dict:
    no = gate(ctx, "open_lesson", LANES, ON_UNTRUSTED)
    if no:
        return no
    a = args or {}
    card, level = a.get("card"), a.get("level")
    if level is not None and level not in LEVELS:
        return err("unsupported", supported=list(LEVELS))
    ins, why = handoff.instructions(a.get("instructions"), INSTRUCTIONS)
    if ins is None or not ins["goal"] or not ins["steps"]:
        return err("unsupported", need="instructions with a goal and at least one step")
    try:
        kinds, names = _graph()
    except Exception:  # noqa: BLE001
        return err("timeout", what="graph")
    if kinds.get(card) != "skill":
        return err("not_found", card=card)
    scene = handoff.deliver(ctx, "open_lesson", "lesson", {
        "tool": "open_lesson", "card": card, "name": names.get(card) or card, "level": level,
        "context": context_of(ctx), "instructions": ins, "todo": None if "open_lesson" in handoff.RUNNERS else TODO})
    out = {"shown": "lesson", "card": card, "level": level, "scene": scene}
    if scene is None:
        out["note"] = NOTE
    return out
