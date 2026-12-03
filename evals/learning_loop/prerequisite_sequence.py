"""Measure a second prerequisite check from the same saved first-proof plan."""

from __future__ import annotations

import sqlite3
from contextlib import ExitStack, closing
from copy import deepcopy

import yaml

from evals.learning_loop.bank_comparison import _new_world, _waves
from evals.learning_loop.candidate_bank import staged_generated_questions
from evals.learning_loop.proof import _fork, _holds, _inventory, replay_prerequisite
from evals.metamorphic import run as meta
from experiments.prototype_1_3 import micro, orchestrator

FIRST = "programming_paradigms_overview"
SECOND = "c_struct_basics"
STUDENTS = ("C005", "C031", "N08")
ALLOCATION_FIELDS = ("semesters", "excluded", "self_paced", "programme")
SCOPE = (
    "Perfect answers to fresh eligible items in saved plans. Each answer triggers a replan that can "
    "reuse the full weekly budget. Event minutes are item estimates and the clock advances synthetically. "
    "This measures reachability, with no cumulative effort or elapsed study time charged against the week."
)


def _block_receipt(block):
    return {
        "reason": block["reason"],
        "course": block.get("course"),
        "minutes": sum(item["minutes"] for item in block["items"]),
    }


def _snapshot(world, sid, dependents, eligible, baseline_profile, allocation):
    version, plan = world.latest(sid)
    profile = world.profile(sid)
    states = world.states(sid)
    week = plan["week"]
    rules = world.buddy.rules
    day = world.clock(sid)
    blocked = {hold["micro"]: hold["waiting_on"] for hold in week["held"]}
    gates = micro.t3_holds(world.kg, states, world.kg.topo_micro(), rules["t3_unlock"])
    blocks = {block["micro"]: block for block in week["blocks"]}
    dispositions = {
        **dict.fromkeys(week["deferred"], "deferred"),
        **dict.fromkeys(week["no_material"], "no_material"),
        **dict.fromkeys(blocked, "held"),
        **dict.fromkeys(blocks, "scheduled"),
    }
    reviews = {skill: _block_receipt(blocks[skill]) for skill in week.get("reviews_due", ())}
    due = {
        skill for skill, state in states.items()
        if state.proficiency_demonstrated and state.next_review_day is not None and state.next_review_day <= day
    }
    return {
        "plan_version": version,
        "day": round(day, 6),
        "event_count": len(world.store.events(sid)),
        "goal": profile.goal_id,
        "fixed_inputs": (
            profile == baseline_profile and all(plan[key] == value for key, value in allocation.items())
        ),
        "proven": {skill: states[skill].proficiency_demonstrated for skill in (FIRST, SECOND)},
        "next_review_day": {skill: states[skill].next_review_day for skill in (FIRST, SECOND)},
        "offered_second_quizzes": [
            item["id"] for item in blocks.get(SECOND, {}).get("items", ()) if item["id"] in eligible
        ],
        "second_disposition": dispositions.get(SECOND, "absent"),
        "second_block": _block_receipt(blocks[SECOND]) if SECOND in blocks else None,
        "second_no_check_material": SECOND in week["no_check_material"],
        "budget_minutes": week["budget_minutes"],
        "planned_minutes": week["minutes"],
        "budget_headroom": week["budget_minutes"] - week["minutes"],
        "scheduled_reviews": reviews,
        "due_reviews_not_scheduled": sorted(due - reviews.keys()),
        "violations": orchestrator.verify_plan(plan, profile, world.kg, states, rules),
        "scheduled_dependents": {
            skill: _block_receipt(blocks[skill]) for skill in sorted(dependents & blocks.keys())
        },
        "dependents": {
            skill: {
                "disposition": dispositions.get(skill, "absent"),
                "waiting_on": blocked.get(skill, []),
                # Include gates for tracked topics that fell out of the saved week's queue.
                "t3_gates": gates.get(skill, []),
                "unproven_prerequisites": [
                    ancestor for ancestor in world.kg.prereqs(skill) if not states[ancestor].proficiency_demonstrated
                ],
            }
            for skill in sorted(dependents)
        },
    }


def _check(world, sid, topic, *, candidate):
    before = len(world.store.events(sid))
    result = replay_prerequisite(world, sid, topic, candidate=candidate)
    events = [
        {
            "event_id": event.event_id,
            "item_id": event.item_id,
            "topic": event.node_id,
            "attempts": event.attempts,
            "score": event.raw_score,
            "estimated_minutes": event.time_spent_mins,
            "proof": event.proof.model_dump() if event.proof else None,
        }
        for event in world.store.events(sid)[before:]
    ]
    return {
        "result": result,
        "events": events,
        "attempts": sum(event["attempts"] for event in events),
        "estimated_answer_minutes": sum(event["estimated_minutes"] for event in events),
    }


def _case(world, sid, eligible):
    _, plan = world.latest(sid)
    dependents = _holds(plan["week"], FIRST)
    profile = world.profile(sid).model_copy(deep=True)
    allocation = {key: deepcopy(plan[key]) for key in ALLOCATION_FIELDS}

    def snapshot(arm):
        return _snapshot(arm, sid, dependents, eligible, profile, allocation)

    report = {"intake": snapshot(world)}
    report["first_check"] = _check(world, sid, FIRST, candidate=True)
    first_only = snapshot(world)
    report["first_only"] = first_only
    if not first_only["proven"][FIRST] or report["first_check"]["result"]["error"]:
        return report

    with closing(sqlite3.connect(":memory:")) as checkpoint:
        world.store.db.backup(checkpoint)
        for name, candidate in (("stock_second", False), ("targeted_second", True)):
            with _fork(world, checkpoint, world.clock(sid)) as arm:
                report[name] = {
                    "before": snapshot(arm),
                    "check": _check(arm, sid, SECOND, candidate=candidate),
                    "after": snapshot(arm),
                }
    return report


def compare_sequence() -> dict:
    """Run the three fixed profiles serially in a seeded, disposable Postgres database."""
    groups = _waves(["first", "priority", "scale"], seed=0)
    profiles = dict(meta.discover_dev_students())
    with ExitStack() as stack:
        staged = sum(
            stack.enter_context(staged_generated_questions(items, graph=graph))
            for graph, items in sorted(groups.items())
        )
        world = stack.enter_context(_new_world())
        stack.callback(world._stack.close)
        _, inventory = _inventory(world, SECOND)
        eligible = {item for item, row in inventory.items() if not row["rejections"]}
        cases = {}
        for sid in STUDENTS:
            raw = yaml.safe_load(profiles[sid].read_text(encoding="utf-8"))
            meta._ensure_student_loaded(world, sid, raw)
            clone = meta._clone_student(world, sid, "learning_loop")
            try:
                cases[sid] = _case(world, clone, eligible)
            finally:
                meta._drop_student(world, clone)
                world.store.forget_cached(sid)
        return {
            "scope": SCOPE,
            "t3_unlock": world.buddy.rules["t3_unlock"],
            "staged_questions": staged,
            "eligible_second_quizzes": len(eligible),
            "cases": cases,
        }
