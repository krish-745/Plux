"""T090's six call types against PRD section 6.4's seven (docs/prd_v2/06-measures-and-evals.md line 82).

The grid is covered only for a PRD type that some T090 call type stands in for. Every other PRD type is named as
uncovered, so no report can claim "the grid is covered" while it is not. Edit this when a call type is added.
"""
from evals.compare.cells import CALL_TYPES

PRD_CALL_TYPES = ("plux_turn", "onboarding_parse", "scene_writing", "question_generation", "open_answer_grading",
                  "red_team", "judge")

# T090 call type -> the PRD 6.4 type it stands in for (None: it has no PRD 6.4 type; 04g section 1 names it a lane).
T090_TO_PRD = {
    "reply": "plux_turn",
    "side_question": "plux_turn",  # 04g section 1: the `side` lane is a Plux turn lane; PRD 6.4 lists one "Plux turn"
    "explain": None,
    "hint": None,
    "route": None,
    "admin_digest": None,
}


def covered() -> set[str]:
    return {p for p in T090_TO_PRD.values() if p}


def uncovered() -> list[str]:
    return [p for p in PRD_CALL_TYPES if p not in covered()]


def unmapped_t090() -> list[str]:
    return [c for c in CALL_TYPES if c not in T090_TO_PRD]
