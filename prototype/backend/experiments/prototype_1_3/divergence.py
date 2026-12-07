"""T4: stated goal and evidence disagree. Offers, the evidence behind them, and what a choice does.

Everything here is derived from the current state, so a live event, an admin edit and a replay all
give the same offers. The only thing stored is the student's decision.

- An **offer** exists for each goal topic where, after at least 4 assessed results, the chance of
  reaching the goal's required level is under 20% (triggers.diverging), unless the student has
  already chosen option A for it and that work is still running.
- **Option A** (close the gap): the unproven weak prerequisites, then the topic, until the estimate
  reaches 0.75. It has its own exit, separate from T2's remediation, which ends on the first pass.
  If the target has no check or lesson material, the choice reopens so the student can pivot.
- **Option B** (pivot): the other goal the evidence fits best. Fit is the mean lower bound (lcb_25)
  over the goal's topics, so a goal with no assessed results does not look strong on priors alone.
  A goal that also needs the diverging topic is ranked last and says so.

The offer kept in the plan holds only its stable shape (path, goal). The numbers drift with every
result, so they go in the PlanDelta when an offer appears or changes, and in Buddy.options().
"""

from __future__ import annotations

from collections.abc import Collection

from experiments.prototype_1_3 import coverage, macro, micro, triggers
from experiments.prototype_1_3 import kt_engine as kt
from experiments.prototype_1_3.graph import Goal, KnowledgeGraph
from experiments.prototype_1_3.normalizer import BASE_WEIGHTS
from experiments.prototype_1_3.schemas import Calibration, SkillKTState, StudentProfile

GAP_TARGET = 0.75  # the notes: "bring k to >= 0.75"
ASSUMED_SCORE = 0.90  # for the cost estimate: results this strong
MAX_RESULTS = 30
A, A_DONE, A_REOPENED, B = "A", "A_DONE", "A_REOPENED", "B"
NO_GAP_MATERIAL = "NO_GAP_MATERIAL"


def key(goal_id: str, topic: str) -> str:
    return f"{goal_id}:{topic}"


def gap_closed(s: SkillKTState) -> bool:
    return s.proficiency_demonstrated or (s.assessments_taken > 0 and s.predicted_mean >= GAP_TARGET)


def unavailable_targets(
    decisions: dict[str, str], goal: Goal, kg: KnowledgeGraph, states: dict[str, SkillKTState],
    profile: StudentProfile,
) -> set[str]:
    """Active or reopened targets with no material the repair packer can use."""
    return {
        topic for topic in goal.targets
        if decisions.get(key(goal.id, topic)) in (A, A_REOPENED)
        and not micro.repair_block(topic, kg, profile, states[topic], f"CLOSE_GAP:{topic}")["items"]
    }


def settle(
    decisions: dict[str, str], goal: Goal, states: dict[str, SkillKTState], unavailable: Collection[str] = (),
) -> dict[str, str]:
    """Finish closed gaps and reopen choices that cannot schedule work on the target."""
    out = {}
    for k, choice in sorted(decisions.items()):
        goal_id, topic = k.split(":", 1)
        if choice == A and goal_id == goal.id and topic in states:
            if gap_closed(states[topic]):
                choice = A_DONE
            elif topic in unavailable:
                choice = A_REOPENED
        out[k] = choice
    return out


def gap_paths(decisions: dict[str, str], goal: Goal, kg: KnowledgeGraph, states: dict[str, SkillKTState]) -> dict:
    """The path for each running option-A decision under this goal, recomputed from the current state."""
    out = {}
    for k, choice in sorted(decisions.items()):
        goal_id, topic = k.split(":", 1)
        if choice == A and goal_id == goal.id and topic in goal.targets and not gap_closed(states[topic]):
            out[topic] = micro.baseline_path(topic, kg, states)
    return out


def evidence_fit(goal: Goal, states: dict[str, SkillKTState]) -> dict:
    ts = sorted(goal.targets)
    fit = sum(states[k].lcb_25 for k in ts) / len(ts) if ts else 0.0
    return {"fit": round(fit, 4), "assessed": sum(states[k].assessments_taken > 0 for k in ts), "topics": len(ts)}


def pivot(goal: Goal, kg: KnowledgeGraph, states: dict[str, SkillKTState], topic: str) -> dict | None:
    """The best other goal: one that does not need the topic first, then by evidence fit, then by id."""
    others = [g for g in sorted(kg.goals) if g != goal.id and kg.goals[g].targets]
    if not others:
        return None
    best = min(others, key=lambda g: (topic in kg.goals[g].targets, -evidence_fit(kg.goals[g], states)["fit"], g))
    return {"goal": best, "still_needs_topic": topic in kg.goals[best].targets}


def offers(
    goal: Goal, kg: KnowledgeGraph, states: dict[str, SkillKTState], decisions: dict[str, str],
    unavailable: Collection[str] = (),
) -> dict:
    out = {}
    for topic in sorted(goal.targets):
        choice = decisions.get(key(goal.id, topic))
        if choice == A:
            continue  # already working on it
        state = states[topic]
        reopened = choice == A_REOPENED and not gap_closed(state)
        if not reopened and not triggers.diverging(state, goal.targets[topic]):
            continue
        close_gap = {"path": micro.baseline_path(topic, kg, states), "target_level": GAP_TARGET}
        if reopened and topic in unavailable:
            close_gap["unavailable_reason"] = NO_GAP_MATERIAL
        out[topic] = {"A_close_gap": close_gap, "B_pivot": pivot(goal, kg, states, topic)}
    return out


def est_strong_results(s: SkillKTState, calib: Calibration) -> int | None:
    """How many more results at ASSUMED_SCORE the engine needs before the estimate reaches GAP_TARGET."""
    w = BASE_WEIGHTS["active_exercise"]
    for n in range(1, MAX_RESULTS + 1):
        s = kt.update_skill(s, ASSUMED_SCORE, w, None, s.last_timestamp_days + 1, calib)
        if s.predicted_mean >= GAP_TARGET:
            return n
    return None


def details(
    topic: str,
    offer: dict,
    profile: StudentProfile,
    goal: Goal,
    kg: KnowledgeGraph,
    states: dict[str, SkillKTState],
    calib: Calibration,
    rules: dict,
    semesters: dict,
) -> dict:
    """An offer with the evidence and the cost of each option, for the delta, the narration and the UI."""
    s = states[topic]
    planned = sorted({c for cs in semesters.values() for c in cs})
    close_gap = offer["A_close_gap"]
    path = close_gap["path"]
    unavailable = "unavailable_reason" in close_gap
    downstream = {topic} | kg.descendants(topic)
    out = {
        "goal": goal.id,
        "required": goal.targets[topic],
        "n": s.assessments_taken,
        "mean": round(s.predicted_mean, 4),
        "ci_90": [round(x, 4) for x in s.conformal_ci_90],
        "p_reach": round(kt.p_grade_at_least(s, goal.targets[topic]), 4),
        "A_close_gap": {
            **close_gap,
            "path_minutes": 0 if unavailable else sum(
                i["minutes"] for k in path for i in micro.repair_block(k, kg, profile, states[k], "CLOSE_GAP")["items"]
            ),
            "est_strong_results": None if unavailable else est_strong_results(s, calib),
            "assumed_score": ASSUMED_SCORE,
            "before_courses": [c for c in planned if downstream & set(kg.courses[c].teaches)],
        },
        "B_pivot": None,
    }
    b = offer.get("B_pivot")
    if b and b.get("goal"):
        other = kg.goals[b["goal"]]
        p2 = profile.model_copy(update={"goal_id": other.id})
        m = macro.solve_semester(p2, other, kg, states, rules=rules)
        would = {c for cs in m.semesters.values() for c in cs}
        out["B_pivot"] = {
            "goal": other.id,
            "still_needs_topic": b["still_needs_topic"],
            "fit": evidence_fit(other, states),
            "current_fit": evidence_fit(goal, states),
            "courses_added": sorted(would - set(planned)),
            "courses_removed": sorted(set(planned) - would),
            "coverage_level": coverage.coverage(other, kg, p2, m.semesters, m.excluded)["level"],
        }
    return out
