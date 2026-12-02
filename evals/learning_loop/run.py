"""Development replay of plan, practice/proof, adaptation and return on one learner state."""
from __future__ import annotations

import argparse
import json
import os
from dataclasses import asdict, dataclass
from pathlib import Path
from tempfile import TemporaryDirectory

import yaml

from evals.metamorphic import run as meta


@dataclass(frozen=True)
class Scenario:
    student: str
    prerequisite: str
    next_goal: str


SCENARIOS = (
    Scenario("S026", "graph_terminology", "GOAL_SDE"),
    Scenario("C001", "area_moment_of_inertia", "GOAL_AI"),
)
STUDY_GAP_DAYS = 21


def _snapshot(world, student: str, topic: str) -> dict:
    from experiments.prototype_1.verify import verify_plan

    version, plan = world.latest(student)
    week = plan["week"]
    profile = world.profile(student)
    states = world.states(student)
    state = states[topic]
    offered = next((block["items"] for block in week["blocks"] if block["micro"] == topic), [])
    budget = week["budget_minutes"]
    return {
        "day": round(world.clock(student), 6),
        "plan_version": version,
        "programme": profile.programme,
        "goal": profile.goal_id,
        "budget_minutes": budget,
        "planned_minutes": week["minutes"],
        "held_on_topic": sorted(
            hold["micro"] for hold in week["held"] if topic in hold["waiting_on"]
        ),
        "offered_target_items": [item["id"] for item in offered if item["activity"] == "quiz_item"],
        "proven": state.proficiency_demonstrated,
        "next_review_day": state.next_review_day,
        "target_review_due_in_plan": topic in week.get("reviews_due", []),
        "evidence": len(world.store.events(student)),
        "violations": verify_plan(plan, profile, world.kg, states, world.buddy.rules),
    }


def replay(world, scenario: Scenario) -> dict:
    """Run the stock journey and preserve failed proof paths in the report."""
    from prototype.api import views

    student, topic = scenario.student, scenario.prerequisite
    initial = _snapshot(world, student, topic)
    pool = meta._assessed_items(world, topic)
    proof = meta._prove_topic(world, student, topic)
    after_proof = _snapshot(world, student, topic)
    proven_before_switch = views.proven_set(world, student)
    switch = world.command(student, "change_goal", scenario.next_goal)
    after_switch = _snapshot(world, student, topic)
    lost_on_switch = sorted(proven_before_switch - views.proven_set(world, student))

    initial_hours = world.profile(student).weekly_hours_available
    world.advance(student, STUDY_GAP_DAYS)
    after_gap = _snapshot(world, student, topic)
    # In the scripted return the learner reports a smaller study budget, triggering a real replan.
    reduced_hours = initial_hours * 0.75
    world.admin_set_profile(student, {"weekly_hours_available": reduced_hours})
    after_hours_change = _snapshot(world, student, topic)

    return {
        "scenario": asdict(scenario),
        "eligible_quiz_items": len(pool),
        "proof": asdict(proof),
        "goal_change_triggers": switch["triggers"],
        "lost_proven_on_goal_change": lost_on_switch,
        "gap_days": STUDY_GAP_DAYS,
        "return_reduced_hours": reduced_hours,
        "snapshots": {
            "initial": initial,
            "after_proof": after_proof,
            "after_goal_change": after_switch,
            "after_gap": after_gap,
            "after_budget_change": after_hours_change,
        },
    }


def build_report(world, *, include_coverage: bool = False) -> dict:
    profiles = dict(meta.discover_dev_students())
    journeys = []
    for scenario in SCENARIOS:
        raw = yaml.safe_load(profiles[scenario.student].read_text(encoding="utf-8"))
        meta._ensure_student_loaded(world, scenario.student, raw)
        clone = meta._clone_student(world, scenario.student, "learning_loop")
        try:
            result = replay(world, Scenario(clone, scenario.prerequisite, scenario.next_goal))
            result["scenario"] = asdict(scenario)
            journeys.append(result)
        finally:
            meta._drop_student(world, clone)
    blockers = [
        {"student": row["scenario"]["student"], "stage": "proof", "reason": row["proof"]["outcome"]}
        for row in journeys if not row["proof"]["demonstrated"]
    ]
    blockers += [
        {"student": row["scenario"]["student"], "stage": stage, "reason": "plan failed verification"}
        for row in journeys for stage, snapshot in row["snapshots"].items() if snapshot["violations"]
    ]
    report = {
        "status": "BLOCKED" if blockers else "COMPLETE",
        "journeys": journeys,
        "blockers": blockers,
        "scope": "Deterministic, perfect-answer development replay; proof accuracy and retention need distinct evals.",
    }
    if include_coverage:
        from evals.learning_loop.coverage import audit_coverage

        report["coverage"] = audit_coverage(world)
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="Write the JSON receipt here")
    parser.add_argument("--coverage", action="store_true", help="Include all loaded skill pools")
    args = parser.parse_args()
    if not os.environ.get("P1_TEST_DB", "").startswith("funda_test_"):
        parser.error("set P1_TEST_DB to a dedicated database whose name starts with funda_test_")
    if not os.environ.get("P1_TEST_DB_ADMIN"):
        parser.error("set P1_TEST_DB_ADMIN to the disposable PostgreSQL admin DSN")
    with TemporaryDirectory(prefix="funda-learning-loop-state-") as data_dir:
        os.environ["P1_DATA_DIR"] = data_dir
        if not meta._ensure_env_and_db():
            parser.error("could not connect to the disposable PostgreSQL server")
        report = build_report(meta.build_world(), include_coverage=args.coverage)
    args.out.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
