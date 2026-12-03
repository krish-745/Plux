"""Deterministic goal-switch and weight-sensitivity replay on planner inputs.

The seeded journeys use visible profile YAML and planner priors. A native goal
switch changes both targets and weights. The weight sweep uses the union of
targets and redistributes a fixed total weight, so eligibility can be compared
independently of a change in goal scope.
"""

from dataclasses import replace
from math import fsum
from pathlib import Path

from experiments.prototype_1_3 import macro, micro, realdata, transcript_rules, verify
from experiments.prototype_1_3.event_store import Store
from experiments.prototype_1_3.graph import Goal, KnowledgeGraph
from experiments.prototype_1_3.rules import DEFAULT_RULES, REAL_RULES
from experiments.prototype_1_3.schemas import Calibration, SkillKTState, StudentProfile
from prototype.api import programmes
from prototype.api.engine2 import fit_band

ALTERNATE_SHARES = (0.0, 0.1, 0.25, 0.5, 0.75, 0.9, 0.95, 0.99, 1.0)
STUDENTS = Path(__file__).resolve().parents[1] / "students"
JOURNEYS = (
    ("profiles/S026.yaml", "GOAL_SDE"),
    ("cohort150/profiles/C001.yaml", "GOAL_AI"),
)


def _weights(goal: Goal) -> dict[str, float]:
    return {topic: goal.weights.get(topic, 1.0) for topic in sorted(goal.targets)}


def _evaluate_arm(kg, profile, goal, states, rules):
    scoped = programmes.registered_view(kg, profile)

    def run():
        pool, excluded = macro.candidates(profile, goal, scoped, states, [])
        plan = macro.solve_macro(profile, goal, scoped, states, rules=rules)
        week = programmes.keep_active(
            micro.build_week(
                profile,
                goal,
                kg,
                states,
                {},
                t3_unlock=rules["t3_unlock"],
                current_courses=plan.semesters[profile.current_semester],
                academic_share=rules["academic_share"],
            )
        )
        return pool, excluded, plan, week

    pool, excluded, plan, week = outcome = run()
    selected = {code for courses in plan.semesters.values() for code in courses}
    degree_courses = macro.requirements(profile, scoped).courses
    open_electives = sorted(
        code for code in selected - degree_courses if scoped.courses[code].course_type == "Open_Elective"
    )
    limit = transcript_rules.open_elective_limit(profile)
    errors = verify.verify_plan(
        {"semesters": plan.semesters, "programme": plan.programme, "week": week},
        profile,
        scoped,
        states,
        rules,
    )
    if selected - set(pool) or excluded != plan.excluded:
        errors.append("the solver and candidate filter disagree on eligibility")
    if len(open_electives) > limit:
        errors.append(f"{len(open_electives)} extra open electives exceed the effective limit of {limit}")
    membership = kg.seed.get("course_programmes")
    own = programmes.key(profile.programme)
    if (
        membership
        and own in kg.seed.get("programmes_loaded", ())
        and any(own not in membership.get(code, ()) and code not in profile.registered_courses for code in pool)
    ):
        errors.append("a candidate is outside the student's programme and registration")

    return {
        "goal_id": goal.id,
        "eligible_courses": pool,
        "excluded": excluded,
        "semesters": plan.semesters,
        "extra_open_electives": open_electives,
        "open_elective_limit": limit,
        "status": plan.status,
        "conflicts": plan.mus,
        "unplaced_requirements": plan.programme.get("not_placed", {}),
        "week_topics": [b["micro"] for b in week["blocks"]],
        "week_minutes": sum(i["minutes"] for b in week["blocks"] for i in b["items"]),
        "budget_minutes": week["budget_minutes"],
        "violations": sorted(errors),
        "repeat_equal": run() == outcome,
    }


def _scheduled(arm: dict) -> set[tuple[int, str]]:
    return {(term, code) for term, courses in arm["semesters"].items() for code in courses}


def _delta(before: dict, after: dict) -> dict:
    left, right = _scheduled(before), _scheduled(after)
    return {
        "removed": [list(row) for row in sorted(left - right)],
        "added": [list(row) for row in sorted(right - left)],
        "same_eligible_pool": before["eligible_courses"] == after["eligible_courses"],
    }


def _planned_fit(kg, arm, objectives):
    """Weight share of distinct targets taught by future picks at depth >= 0.5."""
    taught = {
        topic
        for _, code in _scheduled(arm)
        for topic, depth in kg.courses[code].teaches.items()
        if depth >= fit_band.TAUGHT_AT
    }
    return {
        gid: round(fsum(w for t, w in weights.items() if t in taught) / fsum(weights.values()), 4)
        for gid, weights in objectives.items()
    }


def evaluate_journey(
    kg: KnowledgeGraph,
    profile: StudentProfile,
    states: dict[str, SkillKTState],
    alternate_goal_id: str,
    *,
    rules: dict | None = None,
) -> dict:
    """Run two native goals, a fixed-pool sweep and switched-goal constraint probes.

    Each arm is planned twice with the same profile, states and hours. The
    reported terminal plateau applies only to the sampled weight shares.
    """
    baseline, alternate = kg.goals[profile.goal_id], kg.goals[alternate_goal_id]
    source, destination = _weights(baseline), _weights(alternate)
    total, alternate_total = fsum(source.values()), fsum(destination.values())
    if baseline.id == alternate.id or total <= 0 or alternate_total <= 0:
        raise ValueError("ranking needs two distinct goals with positive mapped target weights")

    rules = {**DEFAULT_RULES, **REAL_RULES, **(rules or {})}
    objectives = {baseline.id: source, alternate.id: destination}

    def replay(p, goal):
        arm = _evaluate_arm(kg, p, goal, states, rules)
        arm["planned_fit"] = _planned_fit(kg, arm, objectives)
        return arm

    switched_profile = profile.model_copy(update={"goal_id": alternate.id})
    native, switched = replay(profile, baseline), replay(switched_profile, alternate)
    switched["change_from_native"] = _delta(native, switched)

    targets = dict(sorted({**alternate.targets, **baseline.targets}.items()))
    sweep, plateaus = [], []
    for share in ALTERNATE_SHARES:
        weights = {
            key: (1 - share) * source.get(key, 0.0) + share * destination.get(key, 0.0) * total / alternate_total
            for key in targets
        }
        arm = replay(profile, replace(baseline, targets=targets, weights=weights))
        arm["alternate_weight_share"] = share
        if sweep:
            arm["change_from_previous"] = _delta(sweep[-1], arm)
        if sweep and arm["semesters"] == sweep[-1]["semesters"]:
            plateaus[-1]["through"] = share
        else:
            plateaus.append({"from": share, "through": share})
        sweep.append(arm)

    probes, skipped = {}, {}
    if set(switched["extra_open_electives"]).intersection(profile.registered_courses):
        skipped["no_open_slots"] = "an extra open elective is locked by current registration"
    else:
        no_slots = replay(switched_profile.model_copy(update={"remaining_open_electives": 0}), alternate)
        no_slots["change_from_switched"] = _delta(switched, no_slots)
        probes["no_open_slots"] = no_slots
    # Prefer an extra open elective, then a goal-teaching elective in a programme slot.
    elective_picks = [
        code
        for _, code in sorted(_scheduled(switched))
        if kg.courses[code].elective_slot and set(kg.courses[code].teaches) & set(alternate.targets)
    ]
    rejectable = [
        code for code in switched["extra_open_electives"] + elective_picks if code not in profile.registered_courses
    ]
    if rejectable:
        code = rejectable[0]
        rejected = switched_profile.model_copy(update={"locked_out_nodes": profile.locked_out_nodes | {code}})
        arm = replay(rejected, alternate)
        arm["rejected_course"] = code
        arm["change_from_switched"] = _delta(switched, arm)
        probes["course_rejected"] = arm
    else:
        skipped["course_rejected"] = "no eligible goal elective was selected outside the current registration"

    return {
        "student_id": profile.student_id,
        "programme": profile.programme,
        "native": native,
        "switched": switched,
        "sweep": sweep,
        "sweep_target_count": len(targets),
        "sweep_total_weight": total,
        "selection_plateaus": plateaus,
        "sweep_eligibility_stable": all(
            (arm["eligible_courses"], arm["excluded"]) == (sweep[0]["eligible_courses"], sweep[0]["excluded"])
            for arm in sweep
        ),
        "constraint_probes": probes,
        "skipped_constraint_probes": skipped,
    }


def evaluate_ranking(kg: KnowledgeGraph, card_leaves: dict[str, list[str]]) -> dict:
    """Replay S026 and C001 from the seeded planner graph, with no app writes."""
    store = Store(kg, Calibration())
    try:
        results = {}
        for path, alternate in JOURNEYS:
            raw = realdata.load_yaml(STUDENTS / path)
            # The packaged profiles and graph use canonical course codes.
            profile = StudentProfile(**realdata.profile_dict(raw, kg, card_leaves, aliases={}))
            results[profile.student_id] = evaluate_journey(kg, profile, store.priors(profile), alternate)
        return results
    finally:
        store.db.close()
