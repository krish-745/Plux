"""Paired production prerequisite replay on one persisted prototype World checkpoint."""

from __future__ import annotations

import sqlite3
from collections import Counter
from contextlib import ExitStack, closing, contextmanager, nullcontext
from copy import copy
from unittest.mock import patch

from experiments.prototype_1_3 import micro, settings, triggers
from experiments.prototype_1_3.orchestrator import PlanInvalid
from experiments.prototype_1_3.stats import sigmoid
from prototype.api import db, flags, grading, kg_read
from prototype.api.engine import PROOF_TRUST, World


@contextmanager
def _fork(world: World, checkpoint: sqlite3.Connection, day: float):
    # Keep the learner ID, event IDs, cached state and saved plans identical to the input.
    # The scorer reads the learner's existing PG exposures and flags. Only its clock writes
    # and SQLite writes are redirected, so the two replays cannot influence the source.
    with closing(sqlite3.connect(":memory:")) as connection:
        checkpoint.backup(connection)
        arm = copy(world)
        arm.store = copy(world.store)
        arm.store.db = connection
        arm.store._gen = {}
        arm.store._raw_cache = {}
        arm.store._plan_cache = {}
        arm.buddy = copy(world.buddy)
        arm.buddy.store = arm.store
        arm.buddy.explanations = []
        arm.buddy.narration = Counter()

        def clock(_sid):
            return day

        def set_clock(_sid, days):
            nonlocal day
            day = days

        arm.clock = clock
        arm.set_clock = set_clock
        yield arm


def _inventory(world, topic):
    """Inspect the mapped runtime pool before any attempt or candidate filtering."""
    quiz_ids = {r.id for r in world.kg.resources_for(topic) if r.activity == "quiz_item"}
    question_ids = sorted({kg_read.question_id(item) for item in quiz_ids})
    with db.cursor() as cur:
        cur.execute("SELECT max(version) AS version FROM bank_releases")
        version = cur.fetchone()["version"]
        cur.execute(
            "SELECT id, trust, needs_figure, bank_version FROM kg_questions WHERE id = ANY(%s)",
            (question_ids,),
        )
        rows = {row["id"]: row for row in cur.fetchall()}
    inventory = {}
    for item in sorted(quiz_ids):
        qid = kg_read.question_id(item)
        row = rows.get(qid, {})
        key = kg_read.key_for(qid)
        gradable = bool(key and key[0].gradable)
        reasons = []
        if version is None or row.get("bank_version") != version:
            reasons.append("inactive_bank")
        if row.get("trust") not in PROOF_TRUST:
            reasons.append("untrusted")
        if row.get("needs_figure"):
            reasons.append("needs_figure")
        if not gradable:
            reasons.append("ungradable")
        inventory[item] = {"question_id": qid, "trust": row.get("trust"), "rejections": reasons}
    return version, inventory


def _exposures(world, sid):
    with db.cursor() as cur:
        cur.execute("SELECT question_id FROM p1_shown WHERE student_id = %s", (sid,))
        shown = {row["question_id"] for row in cur.fetchall()}
        cur.execute(
            "SELECT data->>'item' AS item FROM p1_events WHERE student_id = %s AND kind = 'hint_given'",
            (sid,),
        )
        hinted = {kg_read.question_id(row["item"]) for row in cur.fetchall() if row["item"]}
    events = world.store.events(sid)
    answered = {kg_read.question_id(e.item_id) for e in events if e.item_id}
    return shown | hinted | answered | flags.held_questions(sid), len(events)


@contextmanager
def _candidate(world, sid, topic, eligible, blocking, priority_moves):
    bridge = micro.bridge
    course_topics = micro.course_topics

    def proof_bridge(skill, kg, state, fresh=False):
        if kg is not world.kg or skill != topic or not micro.bridge_due(state):
            return bridge(skill, kg, state, fresh)
        resources = kg.resources_for
        seen, _ = _exposures(world, sid)

        def filtered(skill):
            return [r for r in resources(skill) if r.id in eligible and kg_read.question_id(r.id) not in seen]

        with patch.object(kg, "resources_for", filtered):
            return bridge(skill, kg, state, fresh)

    def prioritize(courses, kg, states, profile):
        topics = course_topics(courses, kg, states, profile)
        if kg is world.kg and profile.student_id == sid and blocking and eligible and micro.bridge_due(states[topic]):
            seen, _ = _exposures(world, sid)
            if all(kg_read.question_id(item) in seen for item in eligible):
                return topics
            for skills in topics.values():
                if topic in skills and skills[0] != topic:
                    skills.remove(topic)
                    skills.insert(0, topic)
                    priority_moves.append(topic)
        return topics

    with ExitStack() as stack:
        stack.enter_context(patch.object(micro, "bridge", proof_bridge))
        stack.enter_context(patch.object(micro, "course_topics", prioritize))
        yield


@contextmanager
def prerequisite_policy(world: World, sid: str, topic: str):
    """Scope the candidate to one learner's serial evaluation on this World.

    The next ordinary replan applies the policy. Leave the context before operating
    this World for any other learner. Dynamic freshness follows persisted evidence
    and exposures while the catalogue and blocking checkpoint are fixed at entry.
    """
    _validate(world)
    with world.lock:
        _, inventory = _inventory(world, topic)
        eligible = {item for item, record in inventory.items() if not record["rejections"]}
        blocking = _holds(world.latest(sid)[1]["week"], topic)
        with _candidate(world, sid, topic, eligible, blocking, []):
            yield


def _holds(week, topic):
    return {hold["micro"] for hold in week["held"] if topic in hold["waiting_on"]}


def _released_dependents(week, topic, original_holds):
    scheduled = {block["micro"] for block in week["blocks"]}
    still_held = {hold["micro"]: hold["waiting_on"] for hold in week["held"]}
    statuses = {
        **dict.fromkeys(week["deferred"], "deferred"),
        **dict.fromkeys(week["no_material"], "no_material"),
        **dict.fromkeys(still_held, "held_by_other_prerequisite"),
        **dict.fromkeys(scheduled, "scheduled"),
    }
    return [
        {"skill": skill, "status": statuses.get(skill, "absent"), "waiting_on": still_held.get(skill, [])}
        for skill in sorted(original_holds - _holds(week, topic))
    ]


def _plan_receipt(week, topic):
    minutes = Counter()
    scheduled = {}
    for block in week["blocks"]:
        lane = "course" if block.get("course") else ("goal" if block["reason"] == "GOAL_PATH" else "other")
        block_minutes = sum(item["minutes"] for item in block["items"])
        minutes[lane] += block_minutes
        scheduled[block["micro"]] = block_minutes
    return {
        "planned_minutes": week["minutes"],
        "budget_minutes": week["budget_minutes"],
        "minutes_by_lane": dict(minutes),
        "held_dependents": sorted(_holds(week, topic)),
        "target_planned_minutes": scheduled.get(topic, 0),
        "deferred": topic in week["deferred"],
        "no_check_material": topic in week["no_check_material"],
    }


def _state_receipt(world, sid, topic):
    state = world.states(sid)[topic]
    return {
        "proven": state.proficiency_demonstrated,
        "routine_unlocked": state.routine_unlocked,
        "proof_checks": state.proof_checks,
        "distinct_passes": len(state.proof_passed_questions),
        "unseen_pass": state.proof_unseen_pass,
        "latest_pass": state.proof_latest_pass,
        "elo_probability": sigmoid(state.elo_theta),
    }


def _perfect_answer(question):
    key, _ = kg_read.key_for(question)
    if key.format == "mcq":
        response = min(key.correct)
    elif key.format == "msq":
        response = sorted(key.correct)
    else:
        response = f"{key.correct:.{key.decimals}f}"
    return grading.grade(key, response)


def _replay(world, sid, topic, inventory, seen, baseline_holds, max_answers, *, candidate):
    eligible = {item for item, record in inventory.items() if not record["rejections"]}
    fresh_count = sum(kg_read.question_id(item) not in seen for item in eligible)
    priority_moves = []
    policy = _candidate(world, sid, topic, eligible, bool(baseline_holds), priority_moves)
    rounds = []
    answers = []
    error = None
    cleared_before_proof = set()
    initial_state = _state_receipt(world, sid, topic)
    world._at(sid)
    _, persisted = world.latest(sid)
    with policy if candidate else nullcontext():
        # Recompose both arms at the same time, keeping the persisted semester allocation and decisions.
        try:
            plan = world.buddy._compose(
                sid, world.buddy._kept_macro(persisted), persisted["remediation"], persisted["decisions"],
            )
            world.buddy._finish(sid, plan, triggers.T7, "prerequisite eval checkpoint", None, {}, [])
        except PlanInvalid as exc:
            error = str(exc)
        initial_plan = _plan_receipt(world.latest(sid)[1]["week"], topic)
        while True:
            _, plan = world.latest(sid)
            week = plan["week"]
            state = _state_receipt(world, sid, topic)
            if not state["proven"]:
                cleared_before_proof.update(baseline_holds - _holds(week, topic))
            block = next((block for block in week["blocks"] if block["micro"] == topic), None)
            offered = []
            picked = None
            for item in block["items"] if block else ():
                item_id = item["id"]
                qid = kg_read.question_id(item_id)
                record = inventory.get(item_id)
                reasons = list(record["rejections"]) if record else ["not_mapped_quiz"]
                if qid in seen:
                    reasons.append("previously_exposed")
                offered.append({"item_id": item_id, "question_id": qid, "rejections": reasons})
                if not reasons and picked is None:
                    picked = item
            rounds.append({"state": state, "offered": offered, "held_dependents": sorted(_holds(week, topic))})
            if error:
                outcome = "plan_invalid"
                break
            if state["proven"]:
                outcome = "already_proven" if initial_state["proven"] else "proof_demonstrated"
                break
            if not eligible:
                outcome = "no_proof_eligible_quiz"
                break
            if all(kg_read.question_id(item) in seen for item in eligible):
                outcome = "no_fresh_proof_eligible_quiz"
                break
            if not block:
                outcome = "topic_absent_from_week"
                break
            if picked is None:
                outcome = "no_fresh_proof_eligible_quiz_offered"
                break
            if len(answers) >= max_answers:
                outcome = "answer_cap_reached"
                break
            qid = kg_read.question_id(picked["id"])
            seen.add(qid)  # The next plan is composed inside submit_block, after persisting this answer.
            result = world.submit_block(sid, topic, [
                {"item": picked, "correct": _perfect_answer(qid), "attempts": 1, "minutes": picked["minutes"]},
            ])
            event = world.store.events(sid)[-1]
            answers.append({
                "item_id": picked["id"], "question_id": qid, "triggers": result["triggers"],
                "proof": event.proof.model_dump() if event.proof else None,
            })
            if result.get("invalid"):
                error = result["invalid"]
                outcome = "plan_invalid"
                break
    _, plan = world.latest(sid)
    final = _state_receipt(world, sid, topic)
    final_plan = _plan_receipt(plan["week"], topic)
    return {
        "outcome": outcome,
        "error": error,
        "initial": initial_state,
        "final": final,
        "initial_plan": initial_plan,
        "final_plan": final_plan,
        "offered_fresh_initially": any(not offer["rejections"] for offer in rounds[0]["offered"]),
        "fresh_item_ids_at_checkpoint": fresh_count,
        "submitted": len(answers),
        "answers": answers,
        "rounds": rounds,
        "original_holds_cleared": sorted(baseline_holds - _holds(plan["week"], topic)),
        "original_holds_cleared_before_proof": sorted(cleared_before_proof),
        "cleared_dependent_outcomes": _released_dependents(plan["week"], topic, baseline_holds),
        "original_dependents_scheduled": sorted(baseline_holds & {b["micro"] for b in plan["week"]["blocks"]}),
        "course_priority_moves": len(priority_moves),
    }


def _validate(world, max_answers=24):
    if world.preset != "d019" or settings.ACTIVE["proof_rule"] != "trusted_fast_elo":
        raise ValueError("the prerequisite comparison requires the active D019 World")
    if max_answers < 1:
        raise ValueError("max_answers must be positive")


def replay_prerequisite(world: World, sid: str, topic: str, *, candidate: bool, max_answers: int = 24) -> dict:
    """Run one arm in place on the caller's disposable longitudinal journey."""
    _validate(world, max_answers)
    with world.lock:
        _, inventory = _inventory(world, topic)
        seen, _ = _exposures(world, sid)
        baseline_holds = _holds(world.latest(sid)[1]["week"], topic)
        return _replay(world, sid, topic, inventory, seen, baseline_holds, max_answers, candidate=candidate)


def compare_prerequisite(world: World, sid: str, topic: str, *, max_answers: int = 24) -> dict:
    """Run the two policies serially without changing the caller's persisted journey.

    Requires a disposable PG-backed D019 World, with a saved plan for this learner.
    Each arm answers only fresh eligible quizzes actually offered by its planner, using
    perfect simulated responses and the same production scorer. The candidate filters the
    target bridge before rotation and prioritizes it within its course when it blocks a
    persisted dependent and fresh checked material exists. This is a reachability probe.
    """
    _validate(world, max_answers)
    with world.lock, closing(sqlite3.connect(":memory:")) as checkpoint:
        version, persisted = world.latest(sid)
        baseline_holds = _holds(persisted["week"], topic)
        day = world.clock(sid)
        bank_version, inventory = _inventory(world, topic)
        seen, prior_answers = _exposures(world, sid)
        world.store.db.backup(checkpoint)
        arms = {}
        for name in ("stock", "candidate"):
            with _fork(world, checkpoint, day) as arm:
                arms[name] = _replay(
                    arm, sid, topic, inventory, seen.copy(), baseline_holds, max_answers,
                    candidate=name == "candidate",
                )

    candidate = arms["candidate"]
    misses = []
    if not baseline_holds or candidate["initial"]["proven"]:
        misses.append("no_unproven_prerequisite_hold_at_checkpoint")
    if not candidate["final"]["proven"]:
        misses.append(candidate["outcome"])
    if len(candidate["original_holds_cleared"]) != len(baseline_holds):
        misses.append("original_holds_remain")
    if candidate["error"] and "plan_invalid" not in misses:
        misses.append("plan_invalid")
    if candidate["original_holds_cleared_before_proof"]:
        misses.append("holds_cleared_before_proof")
    return {
        "student": sid,
        "topic": topic,
        "goal_id": persisted["goal_id"],
        "checkpoint_version": version,
        "checkpoint_day": day,
        "prior_events": prior_answers,
        "bank_version": bank_version,
        "t3_unlock": world.buddy.rules["t3_unlock"],
        "elo_threshold": settings.ELO_PROVEN,
        "max_answers": max_answers,
        "mapped_quiz_count": len(inventory),
        "eligible_quiz_count": sum(not item["rejections"] for item in inventory.values()),
        "quiz_inventory": inventory,
        "original_hold_count": len(baseline_holds),
        "original_held_dependents": sorted(baseline_holds),
        "release_gate": "NO_GO" if misses else "REACHABILITY_ONLY",
        "release_gate_misses": misses,
        **arms,
    }
