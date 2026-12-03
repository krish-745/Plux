"""Student-facing planning refusals use the PRD 04h §2 envelope."""

from experiments.prototype_1_3 import macro


def blocked_answer(blocked_by: str, rule_text: str, nearest: str | None = None) -> dict:
    return {"error": "blocked", "detail": {"blocked_by": blocked_by, "rule_text": rule_text, "nearest": nearest}}


def planning_answer(error: macro.RulesInfeasible | macro.PlanningTimeout, nearest: str | None = None) -> dict:
    if isinstance(error, macro.PlanningTimeout):
        return blocked_answer("solver_unknown", "The planner ran out of time. Try again.")
    text = "The academic rules conflict for this request."
    if error.references:
        text += " " + "; ".join(error.references)
    return blocked_answer(", ".join(error.rules) or "academic_rules", text, nearest)


def missing_rule(rule: str) -> dict:
    return blocked_answer("missing_source", _unpublished_text(rule))


def unpublished_note(rule: str, subject: str) -> dict:
    return {"type": "not_published", "rule": rule, "rule_text": _unpublished_text(subject)}


def _unpublished_text(subject: str) -> str:
    return f"The planning rules for {subject} are not published."
