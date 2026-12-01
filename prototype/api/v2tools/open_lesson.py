"""Tool 9, open_lesson(card, level) (04c §3; schema 04h §3; 04b A.5). Read only.

Decided 2026-12-02: the tool opens the lesson screen and hands it the context Plux will teach from (the skill, the
level, the page and the question in focus), then stops. The teaching is not built yet.

TODO(open_lesson-teach): Plux teaches on the lesson screen by typing on the board from this context. Backend: build
the scene (04b A.5: the command list, lints, one repair, cache by card, level, language, scene_version and seed) and
fill `scene`; then the {preparing} branch from 04c §3 when a scene isn't cached. Frontend: render the `lesson` show
event and play the scene. Until then `scene` is null, TEACHING_BUILT is False, and the result tells the model to
teach in chat."""

from __future__ import annotations

from typing import Any

from prototype.api.v2tools._common import err, gate, strict

TEACHING_BUILT = False
TODO = "open_lesson-teach: Plux typing on the board from this context is not built yet"
NOTE = "The lesson screen opens without a lesson yet; teach this card in the chat."
LEVELS = ("beginner", "intermediate", "advanced")
PAGE_KEYS = ("screen", "topic", "card", "item_id", "question_id")

TOOL = strict("open_lesson", "Open the lesson screen for one skill card at a level (null: the student's own level).",
              {"card": {"type": "string"},
               "level": {"type": ["string", "null"], "enum": [*LEVELS, None]}})
LANES = ("main", "talk")
ON_UNTRUSTED = True
STATUS = "Opening the lesson"


def _graph() -> tuple[dict[str, str], dict[str, str]]:
    from prototype.api import explain_path

    g = explain_path.graph()
    return g.kinds, g.names


def run(ctx: Any, args: dict) -> dict:
    no = gate(ctx, "open_lesson", LANES, ON_UNTRUSTED)
    if no:
        return no
    card, level = (args or {}).get("card"), (args or {}).get("level")
    if level is not None and level not in LEVELS:
        return err("unsupported", supported=list(LEVELS))
    try:
        kinds, names = _graph()
    except Exception:  # noqa: BLE001
        return err("timeout", what="graph")
    if kinds.get(card) != "skill":
        return err("not_found", card=card)
    page = getattr(ctx, "page", None) or {}
    focused = getattr(ctx, "focused", None)
    context = {"page": {k: page[k] for k in PAGE_KEYS if k in page},
               "focused": {"kind": focused.get("kind"), "id": focused.get("id")} if isinstance(focused, dict) else None}
    ctx.actions.append({"type": "show", "kind": "lesson", "data": {
        "card": card, "name": names.get(card) or card, "level": level, "context": context,
        "scene": None, "todo": TODO}})  # TODO(open_lesson-teach): fill scene once the board lesson exists
    return {"shown": "lesson", "card": card, "level": level, "scene": None, "note": NOTE}
