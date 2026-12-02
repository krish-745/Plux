"""Compare proof banks on the same visible development learners."""

from __future__ import annotations

import random
import sys
from collections import Counter

from evals.learning_loop import REPLAY_LABEL
from evals.learning_loop.adapters import offline_world, sha256
from evals.learning_loop.candidate_bank import BankArm, changed_test_skills
from evals.learning_loop.cohort import _stratified_scenarios, build_intake
from evals.learning_loop.receipt import COMPARISON_MODE, DETERMINISM_MODE, MEMBERSHIP_MODE
from evals.learning_loop.run import Scenario, build_report


def _held_pools(row: dict) -> list[dict]:
    return [skill for skill in row.get("first_week", {}).get("held_on_and_offered_skills", ()) if skill["held_skills"]]


def _intake_summary(rows: list[dict]) -> dict:
    weeks = [row["first_week"] for row in rows if "first_week" in row]
    return {
        "profiles": len(rows),
        "first_weeks": len(weeks),
        "intake_errors": sum(row["status"] == "error" for row in rows),
        "learners_with_empty_held_pool": sum(
            any(skill["eligible_pool"] == 0 for skill in _held_pools(row)) for row in rows
        ),
        "held_on_empty_pool_pairs": sum(
            len(skill["held_skills"]) for row in rows for skill in _held_pools(row) if skill["eligible_pool"] == 0
        ),
        "held_topics": sum(week["held_skills"] for week in weeks),
        "eligible_quiz_offers": sum(
            skill["offered_eligible"] for week in weeks for skill in week["held_on_and_offered_skills"]
        ),
        "budget_overruns": sum(week["budget_overrun_minutes"] > 0 for week in weeks),
    }


def _fixed_scenarios(world, rows: list[dict], targets: set[str]) -> tuple[list[Scenario], dict]:
    stock, eligibility = _stratified_scenarios(world, rows, len(rows))
    held = {row["student"]: _held_pools(row) for row in rows}
    scenarios = []
    for scenario in stock:
        tested = [skill for skill in held[scenario.student] if skill["skill"] in targets]
        if tested:
            selected = min(
                tested, key=lambda skill: (skill["eligible_pool"], -len(skill["held_skills"]), skill["skill"]),
            )
            scenario = Scenario(scenario.student, selected["skill"], scenario.next_goal)
        scenarios.append(scenario)
    return scenarios, eligibility


def _replays(world, cases: list[Scenario], *, policy: str, progress: bool = False) -> dict[str, dict]:
    results = {}
    for index, scenario in enumerate(cases, start=1):
        try:
            candidate = policy == "candidate"
            report = build_report(world, scenarios=(scenario,), prerequisite_policy=candidate, fresh_review=candidate)
        except Exception as exc:
            results[scenario.student] = {"error": type(exc).__name__}
        else:
            results[scenario.student] = report["journeys"][0]
        finally:
            world.store.forget_cached(scenario.student)
            if progress and (index % 10 == 0 or index == len(cases)):
                print(f"Paired journeys ({REPLAY_LABEL}): {index}/{len(cases)}", file=sys.stderr, flush=True)
    return results


def _replay_summary(results: dict[str, dict]) -> dict:
    counts = Counter(dict.fromkeys((
        "attempted", "error", "proof", "cleared_any_initial_hold", "initial_holds_cleared",
        "cleared_topics_scheduled_after_proof", "fresh_return_review_passed", "lost_proof_on_goal_switch",
        "journeys_with_verifier_violations",
        "stale_saved_plans_after_gap",
        "journeys_with_budget_overruns",
    ), 0))
    dependent_outcomes, outcomes, errors = Counter(), Counter(), Counter()
    for row in results.values():
        counts["attempted"] += 1
        if "error" in row:
            counts["error"] += 1
            errors[row["error"]] += 1
            continue
        snapshots = row["snapshots"]
        counts["proof"] += row["proof"]["demonstrated"]
        outcomes[row["proof"]["outcome"]] += 1
        if row["proof"]["outcome"] == "plan_invalid":
            counts["error"] += 1
            errors["PlanInvalid"] += 1
        cleared = set(snapshots["initial"]["held_on_topic"]) - set(snapshots["after_proof"]["held_on_topic"])
        counts["cleared_any_initial_hold"] += bool(cleared)
        counts["initial_holds_cleared"] += len(cleared)
        dependent_outcomes.update(
            entry["status"] for entry in row["prerequisite_policy"]["cleared_dependent_outcomes"]
        )
        scheduled = set(row["prerequisite_policy"]["original_dependents_scheduled"])
        counts["cleared_topics_scheduled_after_proof"] += len(cleared & scheduled)
        counts["fresh_return_review_passed"] += bool(
            row["first_return_review"].get("retained_proof_in_perfect_answer_replay")
        )
        counts["lost_proof_on_goal_switch"] += bool(row["lost_proven_on_goal_change"])
        saved = [snap for phase, snap in snapshots.items() if phase != "after_gap"]
        if after_review := row["first_return_review"].get("after"):
            saved.append(after_review)
        counts["stale_saved_plans_after_gap"] += bool(snapshots["after_gap"]["violations"])
        counts["journeys_with_verifier_violations"] += any(snap["violations"] for snap in saved)
        counts["journeys_with_budget_overruns"] += any(snap["planned_minutes"] > snap["budget_minutes"] for snap in saved)
    return {**counts, "cleared_dependent_outcomes": dict(dependent_outcomes),
            "proof_outcomes": dict(outcomes), "errors_by_type": dict(errors)}



def _finish_arm(intake, outcomes) -> dict:
    summary = _intake_summary(intake["profiles"])
    summary["intake_errors_by_type"] = dict(Counter(row["error"]["type"] for row in intake["profiles"] if "error" in row))
    summary["empty_held_pool_rate"] = {
        "numerator": summary["learners_with_empty_held_pool"], "denominator": summary["first_weeks"],
    }
    return {"intake": summary, "longitudinal": _replay_summary(outcomes)}


def compare_banks(shipped: BankArm, reference: BankArm, fixtures, *, seed: int, policy: str,
                  progress: bool = False) -> dict:
    """Run fixed learner, prerequisite and goal-switch cases in independent stores."""
    from evals.learning_loop.route_matrix import build_route_matrix

    targets = changed_test_skills(shipped, reference)
    with offline_world(shipped.release, excluded=shipped.excluded) as world:
        world.fixtures = fixtures
        intake = build_intake(world, progress=progress)
        route = build_route_matrix(world)
        if progress:
            print(f"Route matrix complete ({REPLAY_LABEL})", file=sys.stderr, flush=True)
        cases, selection = _fixed_scenarios(world, intake["profiles"], targets)
        random.Random(seed).shuffle(cases)
        shipped_summary = _finish_arm(intake, _replays(world, cases, policy=policy, progress=progress))
        coverage = intake["catalogue_coverage"]
        cohort_counts = intake["counts"]
    with offline_world(reference.release, excluded=reference.excluded) as world:
        world.fixtures = fixtures
        other_intake = build_intake(world, progress=progress)
        reference_summary = _finish_arm(other_intake, _replays(world, cases, policy=policy, progress=progress))

    return {
        "cohort": {**cohort_counts, **shipped_summary, "coverage": coverage},
        "route_matrix": route["counts"],
        "bank_comparison": {
            "shipped": {"release": shipped.metadata, **shipped_summary},
            "reference": {"release": reference.metadata, **reference_summary},
            "mode": (MEMBERSHIP_MODE if reference.membership_pin else DETERMINISM_MODE
                     if shipped.release.sha256 == reference.release.sha256 else COMPARISON_MODE),
            "paired_cases": len(cases),
            "targeted_skills": len(targets),
            "cohort_exclusions": {reason: len(ids) for reason, ids in selection["skipped"].items()},
            "case_order_sha256": sha256("\n".join(
                f"{case.student}\t{case.prerequisite}\t{case.next_goal}" for case in cases
            ).encode()),
        },
    }
