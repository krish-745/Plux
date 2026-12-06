"""start_modality's rules (04c §3 tool 11; PRD 03 MOD-10 to MOD-12, 03g §4). Code decides what is offered; the model
only asks. Behind PLUX_LANES_L with the rest of phase L.

MOD-11's defaults per goal. For Quant, Designer, Founder and civil services, 03g §4 replaces 03's rows.
MOD-12: a student who asks for a modality by name gets it, whatever the table says.
"""
from __future__ import annotations

import re

from prototype.api.assessment_formats import assessment_formats, quant_formats

from . import roleplay

# goal -> (offered first, also offered). Anything else is "not offered by default".
OFFERS: dict[str, tuple[tuple[str, ...], tuple[str, ...]]] = {
    "GOAL_SDE": (("M3", "M4", "M5", "M8"), ("M9", "M11")),
    "GOAL_AI": (("M3", "M5", "M8", "M11"), ("M4",)),
    "GOAL_HIGHER_STUDIES": (("M4", "M6", "M7", "M9"), ("M5",)),
    "GOAL_GATE_CS": (("M3", "M4"), ()),                 # 03g §4 Higher studies: "GATE: M3 and M4"
    "GOAL_CIVIL_SERVICES": (("M4",), ("M5", "M9")),     # 03g: M21 and M23 lead, not tool kinds yet
    "GOAL_FOUNDER": (("M8",), ("M6",)),                 # 03g: M16, M17 lead; M18, M19 also
    "GOAL_DESIGNER": (("M8",), ("M9",)),                # 03g: M12, M13, M15 lead; M14 also
    "GOAL_FINANCE": (("M5",), ("M6",)),                 # no MOD-11 row yet: the case interview and a role play
}
# 6 Dec (audit): GATE and Finance students were offered nothing by default; GOAL_SWE and GOAL_UPSC were never goal
# ids (the app's are GOAL_SDE and GOAL_CIVIL_SERVICES). GOAL_QUANT's offers come from quant_formats() in offered().
ROLEPLAY_KINDS = {"M5", "M6", "M8"}

# what a student says when they ask for one by name (MOD-12)
NAMES: dict[str, re.Pattern] = {
    "M3": re.compile(r"\btimed (set|practice|questions)\b", re.I),
    "M4": re.compile(r"\bmock (test|exam|paper)\b|\bfull (test|paper)\b", re.I),
    "M5": re.compile(r"\b(mock|practice) interview\b|\binterview (me|practice)\b", re.I),
    "M6": re.compile(r"\brole[- ]?play\b|\bmeet (a|the) professor\b|\bpitch to\b", re.I),
    "M7": re.compile(r"\banswer writing\b|\bsop\b", re.I),
    "M8": re.compile(r"\b(project )?viva\b", re.I),
    "M9": re.compile(r"\bteach (it )?back\b", re.I),
    "M11": re.compile(r"\bspot the (ai'?s? )?mistake\b", re.I),
    "M20": re.compile(r"\bmarket[- ]making\b", re.I),
    "M21": re.compile(r"\bmental maths? sprint\b|\b80 in 8\b", re.I),
    "M22": re.compile(r"\b(?:proof problem|written proof)\b", re.I),
}


def offered(goal: str | None) -> list[str]:
    if goal == "GOAL_QUANT":
        policy = quant_formats()
        return [*policy["first"], *policy["also"]]
    first, also = OFFERS.get(goal or "", ((), ()))
    return [*first, *also]


def asked_for(text: str) -> set[str]:
    return {k for k, p in NAMES.items() if p.search(text or "")}


def start(student_id: str, goal: str | None, kind: str, card: str | None, text: str,
          store: roleplay.Store | None = None) -> dict:
    """{session_id, kind, brief_id} as a card to tap; {not_offered, offered} when the table and the student both say
    no; an `unsupported` error when a role-play kind has no seeded brief."""
    store = store or roleplay.STORE
    if kind not in offered(goal) and kind not in asked_for(text):
        return {"not_offered": kind, "offered": offered(goal)}
    if kind in {"M20", "M21", "M22"}:
        offer = next(row for row in assessment_formats("GOAL_QUANT", student_id) if row["modality"] == kind)
        if not offer["available"]:
            return {"error": "unsupported", "detail": {"kind": kind, "rule_text": "Studio is disabled"}}
        return {**offer, "kind": kind}
    brief = None
    if kind in ROLEPLAY_KINDS:
        brief = roleplay.pick_brief(student_id, kind, store)
        if brief is None:
            return {"error": "unsupported", "detail": {"kind": kind, "rule_text": "no seeded brief for this kind yet",
                                                       "nearest": [k for k in ROLEPLAY_KINDS
                                                                   if roleplay.briefs_for(k)]}}
    s = store.create(student_id, kind, brief, card)
    return {"session_id": s.id, "kind": kind, "brief_id": brief}
