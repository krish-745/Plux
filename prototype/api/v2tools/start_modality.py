"""Tool 11, start_modality(kind, card, instructions) (04c §3; schema 04h §3 plus `instructions`; 03 MOD-10 to MOD-12).

Decided 2026-12-02: a black box for now. Code decides whether the modality is offered: MOD-11's table, matched on the
goal's name (offered = "offered first" plus "also offered"; a goal with no row is offered everything), and MOD-12, the
student asked for it by name this turn. An offered modality goes to handoff.deliver as a `modality` card the student
taps to start, carrying Plux's own instructions for the session: the setup (who Plux plays, or what the set covers),
what to ask or test, the rubric's criteria and the length. Nothing is written: the runner owns the session.

TODO(start_modality-run): the runner. Backend: the modality_sessions row and roleplay_briefs pick (04h §5; 04c §2's
role play lane for M5, M6 and M8), the timed set and mock test (M3, M4), grading (04e §9). Frontend: render the
`modality` card and the session. Until then session_id and brief_id are null. 03g §4's Quant, Designer, Founder and
civil services defaults replace MOD-11's rows when they are coded."""

from __future__ import annotations

import re
from typing import Any

from prototype.api.v2tools import handoff
from prototype.api.v2tools._common import err, gate, strict
from prototype.api.v2tools.open_lesson import context_of

KINDS = ("M3", "M4", "M5", "M6", "M7", "M8", "M9", "M11")
NAMES = {"M3": "Timed set", "M4": "Mock test", "M5": "Voice mock interview", "M6": "Role play",
         "M7": "Answer writing", "M8": "Project viva", "M9": "Teach it back", "M11": "Spot the AI's mistake"}
ASKED = {"M3": r"timed set|timed (quiz|test)|against the clock", "M4": r"mock (test|exam|paper)",
         "M5": r"(mock )?interview", "M6": r"role ?play", "M7": r"answer writing|write an? (answer|sop)|\bsop\b",
         "M8": r"\bviva\b|my project", "M9": r"teach (it )?back|explain it to a junior",
         "M11": r"spot the (ai'?s )?mistake|find the bug"}
# MOD-11 (03 §3.3): goal row -> (offered first + also offered), in the table's order
MOD11 = {"software": ("M3", "M4", "M5", "M8", "M9", "M11"), "ai": ("M3", "M5", "M8", "M11", "M4"),
         "higher": ("M4", "M6", "M7", "M9", "M5"), "civil": ("M4", "M7", "M5", "M9"),
         "founder": ("M6", "M8", "M9"), "designer": ("M2", "M6", "M8", "M9")}
ROWS = (("ai", r"\bai\b|machine learning|\bml\b"), ("software", r"software|\bsde\b|developer"),
        ("higher", r"higher stud|\bphd\b|\bms\b|masters|research"), ("civil", r"civil serv|\bupsc\b|\bias\b"),
        ("founder", r"founder|startup"), ("designer", r"design"))
NOTE = "The card is on screen, but this way of proving it isn't built yet; say so and offer a quick check instead."
INSTRUCTIONS = {"setup": (str, 300), "focus": (list, 6), "rubric": (list, 6), "minutes": (int, 60)}

TOOL = strict("start_modality", "Offer a way to prove a skill (M3 timed set, M4 mock test, M5 interview, M6 role play, "
              "M7 answer writing, M8 project viva, M9 teach it back, M11 spot the AI's mistake) as a card the student "
              "taps. Give the session's instructions: the setup, what to ask or test, the rubric, the minutes.",
              {"kind": {"type": "string", "enum": list(KINDS)},
               "card": {"type": ["string", "null"]},
               "instructions": {"type": "object", "additionalProperties": False,
                                "required": ["setup", "focus", "rubric", "minutes"],
                                "properties": {"setup": {"type": "string", "maxLength": 300},
                                               "focus": {"type": "array", "items": {"type": "string"},
                                                         "minItems": 1, "maxItems": 6},
                                               "rubric": {"type": ["array", "null"], "items": {"type": "string"},
                                                          "maxItems": 6},
                                               "minutes": {"type": ["integer", "null"], "minimum": 1,
                                                           "maximum": 60}}}})
LANES = ("main", "talk")
ON_UNTRUSTED = True  # it only offers
STATUS = "Setting it up"


# ---- seams (tests replace these) ----

def _kinds() -> dict[str, str]:
    from prototype.api import explain_path

    return explain_path.graph().kinds


def _goal_name(ctx: Any) -> str | None:
    from prototype.api.explain import goal_name

    return goal_name(ctx.w.profile(ctx.sid).goal_id)


# ---- the tool ----

def row_for(goal: str | None) -> str | None:
    g = (goal or "").lower()
    return next((row for row, rx in ROWS if re.search(rx, g)), None)


def offered(goal: str | None) -> tuple[str, ...]:
    row = row_for(goal)
    return tuple(k for k in MOD11[row] if k in KINDS) if row else KINDS


def asked_by_name(kind: str, text: str) -> bool:
    return bool(re.search(ASKED[kind], (text or "").lower()))


def run(ctx: Any, args: dict) -> dict:
    no = gate(ctx, "start_modality", LANES, ON_UNTRUSTED)
    if no:
        return no
    a = args or {}
    kind, card = a.get("kind"), a.get("card")
    if kind not in KINDS:
        return err("unsupported", supported=list(KINDS))
    ins, _ = handoff.instructions(a.get("instructions"), INSTRUCTIONS)
    if ins is None or not ins["setup"] or not ins["focus"]:
        return err("unsupported", need="instructions with a setup and at least one focus")
    if card is not None:
        try:
            if _kinds().get(card) != "skill":
                return err("not_found", card=card)
        except Exception:  # noqa: BLE001
            return err("timeout", what="graph")
    try:
        goal = _goal_name(ctx)
    except Exception:  # noqa: BLE001 - no profile yet (talk lane): everything is offered
        goal = None
    allowed = offered(goal)
    if kind not in allowed and not asked_by_name(kind, getattr(ctx, "request_text", "")):
        return {"not_offered": kind, "offered": list(allowed)}
    ran = handoff.deliver(ctx, "start_modality", "modality", {
        "tool": "start_modality", "kind": kind, "name": NAMES[kind], "card": card, "context": context_of(ctx),
        "instructions": ins, "state": "offered",
        "todo": None if "start_modality" in handoff.RUNNERS else "start_modality-run: the runner is not built yet"})
    out = {"session_id": (ran or {}).get("session_id"), "kind": kind, "brief_id": (ran or {}).get("brief_id"),
           "card": card}
    if ran is None:
        out["note"] = NOTE
    return out
