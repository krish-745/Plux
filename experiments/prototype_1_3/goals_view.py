"""T165: a student's ordered goals, a goal's neighbourhood and the next horizon (PRD v2 OUT-15, R-204, DSY-03).

Pure functions over the graph, a profile and skill states. The planner still plans for the primary goal only."""

from __future__ import annotations

from experiments.prototype_1_3.graph import KnowledgeGraph
from experiments.prototype_1_3.macro import unmet_targets
from experiments.prototype_1_3.schemas import SkillKTState, StudentProfile


def goal_order(profile: StudentProfile) -> list[str]:
    """The student's goals, primary (`goal_id`) first, then `goal_ids` in the order given, no repeats."""
    out = [profile.goal_id]
    for g in profile.goal_ids:
        if g not in out:
            out.append(g)
    return out


def neighbourhood(kg: KnowledgeGraph, goal_id: str) -> list[dict]:
    """Other goals ranked by the courses and target topics they share with `goal_id`. Ties break by goal id.
    `counts_for` is how many goals the shared items count for (this one and that neighbour)."""
    goal = kg.goals[goal_id]
    out = []
    for gid in sorted(kg.goals):
        if gid == goal_id:
            continue
        other = kg.goals[gid]
        courses = sorted(set(goal.courses) & set(other.courses))
        topics = sorted(set(goal.targets) & set(other.targets))
        out.append(
            {
                "goal_id": gid,
                "name": other.name,
                "shared_courses": courses,
                "shared_topics": topics,
                "score": len(courses) + len(topics),
                "counts_for": 2,
            }
        )
    out.sort(key=lambda x: (-x["score"], x["goal_id"]))
    return out


def next_horizon(kg: KnowledgeGraph, profile: StudentProfile, states: dict[str, SkillKTState]) -> dict | None:
    """An offer in place of an empty end: when the primary goal's targets are all proven, or the plan is in its
    last semester. The offer is the next goal in order, else the top neighbour; None otherwise."""
    goal = kg.goals[profile.goal_id]
    covered = bool(goal.targets) and not unmet_targets(goal, states, profile)
    if covered:
        reason = "goal_covered"
    elif profile.current_semester >= profile.last_semester:
        reason = "last_semester"
    else:
        return None
    order = goal_order(profile)
    if len(order) > 1:
        return {"goal_id": order[1], "name": kg.goals[order[1]].name, "reason": reason, "source": "ordered"}
    near = neighbourhood(kg, profile.goal_id)
    if not near:
        return None
    top = near[0]
    return {"goal_id": top["goal_id"], "name": top["name"], "reason": reason, "source": "neighbour"}
