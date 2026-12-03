"""Development replay of plan, practice/proof, adaptation and return on one learner state."""
from __future__ import annotations

import argparse
import json
import os
from contextlib import contextmanager, nullcontext
from dataclasses import asdict, dataclass
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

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
    from experiments.prototype_1_3.verify import verify_plan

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


def _fresh_review_pool(world, student: str, topic: str) -> set[str]:
    from evals.learning_loop.proof import _exposures, _inventory
    from prototype.api import kg_read

    _, inventory = _inventory(world, topic)
    exposed, _ = _exposures(world, student)
    return {
        item for item, row in inventory.items()
        if not row["rejections"] and kg_read.question_id(item) not in exposed
    }


@contextmanager
def _prefer_fresh_review(world, student: str, topic: str):
    """Filter only the target's due review before the real planner applies time and review caps."""
    from experiments.prototype_1_3 import micro

    with world.lock:
        now = world.clock(student)
        eligible = _fresh_review_pool(world, student, topic)
        bridge = micro.bridge

        def choose(skill, kg, state, fresh=False):
            due = state.next_review_day
            if kg is not world.kg or skill != topic or not state.proficiency_demonstrated or due is None or now < due:
                return bridge(skill, kg, state, fresh)
            resources = kg.resources_for

            def filtered(skill_id):
                return [resource for resource in resources(skill_id) if resource.id in eligible]

            with patch.object(kg, "resources_for", filtered):
                return bridge(skill, kg, state, fresh=True)

        with patch.object(micro, "bridge", choose):
            yield


def _return_review(world, student: str, topic: str, snapshot: dict) -> dict:
    from prototype.api import kg_read

    if not snapshot["proven"]:
        return {"outcome": "target has no proof to review"}
    due = snapshot["next_review_day"]
    if due is None or world.clock(student) < due:
        return {"outcome": "target review is not due"}
    eligible = _fresh_review_pool(world, student, topic)
    stats = {"fresh_eligible_pool": len(eligible)}
    if not eligible:
        return {"outcome": "due target review has exhausted its fresh eligible pool", **stats}
    if not snapshot["target_review_due_in_plan"]:
        return {"outcome": "due target review is missing from the return plan", **stats}

    _, plan = world.latest(student)
    block = next((block for block in plan["week"]["blocks"] if block["micro"] == topic), None)
    item = next((item for item in (block["items"] if block else ()) if item["id"] in eligible), None)
    if item is None:
        return {"outcome": "due target review offered no fresh eligible quiz", **stats}

    from evals.learning_loop.proof import _perfect_answer

    correct = _perfect_answer(kg_read.question_id(item["id"]))
    result = world.submit_block(student, topic, [
        {"item": item, "correct": correct, "attempts": 1, "minutes": item["minutes"]},
    ])
    events = world.store.events(student)
    event = events[-1] if len(events) == snapshot["evidence"] + 1 and events[-1].item_id == item["id"] else None
    evidence = event.proof if event else None
    after = _snapshot(world, student, topic)
    survived = bool(not result.get("invalid") and correct and evidence and evidence.eligible
                    and evidence.unseen and after["proven"] and after["next_review_day"] is not None
                    and after["next_review_day"] > after["day"])
    return {
        "outcome": "submitted" if event and not result.get("invalid") else "review did not complete",
        "item": item["id"],
        **stats,
        "evidence_eligible": bool(evidence and evidence.eligible),
        "evidence_unseen": bool(evidence and evidence.unseen),
        "retained_proof_in_perfect_answer_replay": survived,
        "after": after,
    }


def replay(
    world, scenario: Scenario, *, prerequisite_policy: bool | None = None, fresh_review: bool = False,
) -> dict:
    """Run the stock journey and preserve failed proof paths in the report."""
    from prototype.api import views

    student, topic = scenario.student, scenario.prerequisite
    initial = _snapshot(world, student, topic)
    pool = meta._assessed_items(world, topic)
    if prerequisite_policy is None:
        proof = asdict(meta._prove_topic(world, student, topic))
        policy_receipt = None
    else:
        from evals.learning_loop.proof import replay_prerequisite

        policy_receipt = replay_prerequisite(world, student, topic, candidate=prerequisite_policy)
        proof = {
            "demonstrated": policy_receipt["final"]["proven"],
            "submitted": policy_receipt["submitted"],
            "outcome": policy_receipt["outcome"],
        }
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
    review_policy = _prefer_fresh_review(world, student, topic) if fresh_review else nullcontext()
    with review_policy:
        world.admin_set_profile(student, {"weekly_hours_available": reduced_hours})
    after_hours_change = _snapshot(world, student, topic)

    return {
        "scenario": asdict(scenario),
        "eligible_quiz_items": len(pool),
        "proof": proof,
        "prerequisite_policy": policy_receipt,
        "first_return_review": _return_review(world, student, topic, after_hours_change),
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


def build_report(
    world, *, include_coverage: bool = False, scenarios: tuple[Scenario, ...] = SCENARIOS,
    prerequisite_policy: bool | None = None, include_ranking: bool = False, fresh_review: bool = False,
) -> dict:
    profiles = dict(meta.discover_dev_students())
    journeys = []
    for scenario in scenarios:
        raw = yaml.safe_load(profiles[scenario.student].read_text(encoding="utf-8"))
        meta._ensure_student_loaded(world, scenario.student, raw)
        clone = meta._clone_student(world, scenario.student, "learning_loop")
        try:
            if include_ranking:
                from evals.learning_loop.ranking import evaluate_journey

                ranking = evaluate_journey(
                    world.kg, world.profile(clone), world.states(clone), scenario.next_goal,
                    rules=world.buddy.rules,
                )
            result = replay(
                world, Scenario(clone, scenario.prerequisite, scenario.next_goal),
                prerequisite_policy=prerequisite_policy, fresh_review=fresh_review,
            )
            result["scenario"] = asdict(scenario)
            if include_ranking:
                result["ranking_perturbation"] = ranking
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
    blockers += [
        {"student": row["scenario"]["student"], "stage": "review",
         "reason": row["first_return_review"]["outcome"]}
        for row in journeys
        if row["proof"]["demonstrated"]
        and (not row["first_return_review"].get("retained_proof_in_perfect_answer_replay")
             or row["first_return_review"].get("after", {}).get("violations"))
    ]
    report = {
        "status": "BLOCKED" if blockers else "COMPLETE",
        "fresh_return_review_picker": fresh_review,
        "journeys": journeys,
        "blockers": blockers,
        "scope": "Deterministic, perfect-answer development replay; proof accuracy and retention need distinct evals.",
    }
    if include_coverage:
        from evals.learning_loop.coverage import audit_coverage

        report["coverage"] = audit_coverage(world)
    return report


def evaluate_bank_and_policy(items: list[dict], *, graph: str, scenario: Scenario) -> dict:
    """Compare all four bank/policy combinations in a dedicated seeded development DB."""
    from evals.learning_loop.candidate_bank import staged_generated_questions

    world = meta.build_world()
    arms = {
        "stock": build_report(world, scenarios=(scenario,), prerequisite_policy=False)["journeys"][0],
        "policy_only": build_report(world, scenarios=(scenario,), prerequisite_policy=True)["journeys"][0],
    }
    with staged_generated_questions(items, graph=graph) as staged:
        with_bank = meta.build_world()
        arms["bank_only"] = build_report(
            with_bank, scenarios=(scenario,), prerequisite_policy=False,
        )["journeys"][0]
        arms["bank_and_policy"] = build_report(
            with_bank, scenarios=(scenario,), prerequisite_policy=True,
        )["journeys"][0]
    return {
        "scenario": asdict(scenario),
        "assumed_admission_draft_questions": staged,
        "arms": arms,
        "scope": "Hypothetical admission and perfect-answer reachability; no release decision.",
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="Write the JSON receipt here")
    parser.add_argument("--prerequisite-policy", choices=("stock", "candidate"),
                        help="Compare the focused prerequisite policies using fresh eligible answers")
    parser.add_argument("--draft-bank", type=Path,
                        help="Stage authored JSONL question rows in the disposable database")
    parser.add_argument("--draft-graph", default="me", choices=("cs", "me", "econ", "common"),
                        help="Graph owning the draft question rows")
    parser.add_argument("--factorial", action="store_true", help="Compare all four bank and policy combinations")
    parser.add_argument("--ranking", action="store_true", help="Include goal-weight perturbations at intake")
    parser.add_argument("--scenario", choices=("default", "normal-stress"), default="default",
                        help="Use the named shared journeys or the Mechanical normal-stress pilot")
    parser.add_argument("--coverage", action="store_true", help="Include all loaded skill pools")
    parser.add_argument("--fresh-review", action="store_true", help="Prefer fresh eligible items for due reviews")
    args = parser.parse_args()
    if args.factorial and (not args.draft_bank or args.scenario != "normal-stress"):
        parser.error("--factorial requires --draft-bank and --scenario normal-stress")
    if args.factorial and (args.coverage or args.ranking or args.prerequisite_policy or args.fresh_review):
        parser.error("--factorial runs only the four bank and prerequisite policy arms")
    if not os.environ.get("P1_TEST_DB", "").startswith("funda_test_"):
        parser.error("set P1_TEST_DB to a dedicated database whose name starts with funda_test_")
    if not os.environ.get("P1_TEST_DB_ADMIN"):
        parser.error("set P1_TEST_DB_ADMIN to the disposable PostgreSQL admin DSN")
    with TemporaryDirectory(prefix="funda-learning-loop-state-") as data_dir:
        os.environ["P1_DATA_DIR"] = data_dir
        if not meta._ensure_env_and_db():
            parser.error("could not connect to the disposable PostgreSQL server")
        scenarios = SCENARIOS if args.scenario == "default" else (
            Scenario("C001", "normal_shear_stress", "GOAL_AI"),
        )
        items = []
        if args.draft_bank:
            lines = args.draft_bank.read_text(encoding="utf-8").splitlines()
            items = [json.loads(line) for line in lines if line.strip()]
        if args.factorial:
            report = evaluate_bank_and_policy(items, graph=args.draft_graph, scenario=scenarios[0])
        else:
            draft = nullcontext(0)
            if args.draft_bank:
                from evals.learning_loop.candidate_bank import staged_generated_questions
                from prototype.api import db

                db.ensure_ready()
                draft = staged_generated_questions(items, graph=args.draft_graph)
            policy = None if args.prerequisite_policy is None else args.prerequisite_policy == "candidate"
            with draft as staged:
                report = build_report(
                    meta.build_world(), include_coverage=args.coverage, scenarios=scenarios,
                    include_ranking=args.ranking, prerequisite_policy=policy, fresh_review=args.fresh_review,
                )
            report["assumed_admission_draft_questions"] = staged
    args.out.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
