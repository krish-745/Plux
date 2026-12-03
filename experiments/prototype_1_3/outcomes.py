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


def target_passed_note() -> dict:
    return {
        "type": "target_passed",
        "rule": "target_passed",
        "rule_text": "The goal target date has passed. This plan continues your programme path.",
        "nearest": "Continue the programme path and choose a new target date.",
        "ask": "Please set a new target date.",
    }


def empty_plan_note() -> dict:
    return {
        "type": "no_plan_items",
        "rule": "no_plan_items",
        "rule_text": "No programme or study steps are available in this plan yet.",
        "ask": "Please confirm your goal and target date so the plan can be updated.",
    }


def no_goal_note() -> dict:
    return {
        "type": "no_goal",
        "rule": "goal_not_declared",
        "rule_text": "No goal has been declared; this plan follows programme and catalogue requirements.",
    }


def _unpublished_text(subject: str) -> str:
    return f"The planning rules for {subject} are not published."
