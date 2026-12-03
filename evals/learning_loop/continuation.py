"""Paired weekly builds immediately after real prerequisite answers."""
from __future__ import annotations

from collections import Counter
from unittest.mock import patch

from evals.learning_loop.proof import replay_prerequisite
from experiments.prototype_1_3 import divergence, micro, verify


def _waiting(week: dict) -> dict:
    return {hold["micro"]: hold["waiting_on"] for hold in week["held"]}


def _blocks(week: dict) -> dict:
    return {block["micro"]: block for block in week["blocks"]}


def _open(state, mode: str) -> bool:
    return state.proficiency_demonstrated or (micro.flagged(state) and micro.gate_open(state, mode))


def _pending(kg, states, topic: str, mode: str) -> set[str]:
    """Unmet ancestors, stopping at evidence that the planner's gate accepts."""
    pending = set()
    frontier = list(kg.direct_prereqs(topic))
    while frontier:
        skill = frontier.pop()
        if skill in pending or _open(states[skill], mode):
            continue
        pending.add(skill)
        frontier.extend(kg.direct_prereqs(skill))
    return pending


def _protected_blocks(week: dict, course: str) -> dict:
    return {
        skill: block for skill, block in _blocks(week).items()
        if block.get("course") != course or block["reason"] != "COURSE_PATH"
    }


def _trial(stock: dict, candidate: dict, course: str, topic: str, pending: set[str], violations: list[str]) -> dict:
    before, after = stock["week"], candidate["week"]
    old_blocks, new_blocks = _blocks(before), _blocks(after)
    positions = {skill: i for i, skill in enumerate(new_blocks)}
    old_protected, new_protected = _protected_blocks(before, course), _protected_blocks(after, course)
    changed = sorted(
        skill for skill in old_protected.keys() | new_protected.keys()
        if old_protected.get(skill) != new_protected.get(skill)
    )
    if violations:
        outcome = "invalid"
    elif topic not in new_blocks:
        outcome = "no_room" if topic in after["deferred"] else "not_selected"
    elif new_blocks[topic].get("course") != course or new_blocks[topic]["reason"] != "COURSE_PATH":
        outcome = "outside_course_lesson"
    elif any(positions.get(skill, positions[topic]) >= positions[topic] for skill in pending):
        outcome = "prerequisite_displaced"
    elif (
        changed
        or before.get("reviews_due", []) != after.get("reviews_due", [])
        or before["self_study"] != after["self_study"]
        or before["budget_minutes"] != after["budget_minutes"]
        or after["minutes"] > after["budget_minutes"]
    ):
        outcome = "allocation_changed"
    else:
        outcome = "scheduled"
    return {
        "outcome": outcome,
        "violations": violations,
        "minutes": after["minutes"],
        "budget_minutes": after["budget_minutes"],
        "stock_minutes": before["minutes"],
        "added": sorted(new_blocks.keys() - old_blocks.keys()),
        "displaced": sorted(old_blocks.keys() - new_blocks.keys()),
        "changed_protected_blocks": changed,
    }


def _try_priority(world, sid, stock, rebuild, *, course, topic, queue, pending):
    kg = world.kg
    profile = world.profile(sid)
    states = world.store.planning_states(sid)
    course_topics = micro.course_topics
    index = queue.index(topic)
    ancestors = set(kg.prereqs(topic))
    start = max((i + 1 for i, skill in enumerate(queue[:index]) if skill in ancestors), default=0)
    trials = []
    # Move the minimum distance first. Each trial starts from the same planning inputs.
    for slot in range(index - 1, start - 1, -1):
        reordered = [*queue[:slot], topic, *queue[slot:index], *queue[index + 1:]]

        def prioritize(current_courses, graph, current_states, current_profile, *, reordered=reordered):
            current = course_topics(current_courses, graph, current_states, current_profile)
            if graph is kg and current_profile.student_id == sid:
                current = {**current, course: reordered}
            return current

        with patch.object(micro, "course_topics", prioritize):
            candidate = rebuild()
        violations = verify.verify_plan(candidate, profile, kg, states, world.buddy.rules)
        trial = _trial(stock, candidate, course, topic, pending, violations)
        trials.append({"moved_up": index - slot, **trial})
        if trial["outcome"] == "scheduled":
            return "scheduled", trials

    if trials:
        # Keep a failed scheduling attempt visible when other queue slots could not fit it.
        meaningful = next((trial for trial in trials if trial["outcome"] != "no_room"), trials[0])
        return meaningful["outcome"], trials
    return ("no_room" if topic in stock["week"]["deferred"] else "not_selected"), trials


def _compare_builds(world, sid, prerequisite, before, stock, rebuild):
    kg = world.kg
    states = world.store.planning_states(sid)
    mode = world.buddy.rules["t3_unlock"]
    if not _open(states[prerequisite], mode):
        return {}
    previous, week = _waiting(before["week"]), stock["week"]
    released = [topic for topic, blockers in previous.items() if prerequisite in blockers]
    if not released:
        return {}

    profile = world.profile(sid)
    goal = kg.goals[profile.goal_id]
    courses = [
        course for course in stock["semesters"].get(str(profile.current_semester), ())
        if kg.courses[course].semester is not None
    ]
    queues = micro.course_topics(courses, kg, states, profile)
    owners = {topic: course for course, queue in queues.items() for topic in queue}
    needed = set(owners) | set(micro.needed_micro(goal, kg, states, profile))
    waiting = micro.t3_holds(kg, states, [k for k in kg.topo_micro() if k in needed], mode)
    repairs = set(stock["remediation"]) | set(divergence.gap_paths(stock["decisions"], goal, kg, states))
    blocks = _blocks(week)
    records = {}
    for topic in released:
        blockers = waiting.get(topic, [])
        if prerequisite in blockers:
            continue
        course = owners.get(topic)
        pending = _pending(kg, states, topic, mode)
        record = {
            "course": course,
            "remaining_prerequisites": blockers,
            "prerequisite_demonstrated_at_clearance": states[prerequisite].proficiency_demonstrated,
            "stock_scheduled": topic in blocks,
        }
        records[topic] = record
        if blockers:
            outcome = "remaining_prerequisite"
        elif topic in blocks:
            outcome = "already_scheduled"
        elif topic in week["no_material"] or topic in week["no_check_material"]:
            outcome = "no_material"
        elif course is None:
            outcome = "outside_current_course"
        elif any(topic in kg.descendants(fix) for fix in repairs):
            outcome = "behind_repair"
        elif not pending <= blocks.keys():
            outcome = "prerequisite_not_in_week"
            record["unscheduled_prerequisites"] = sorted(pending - blocks.keys())
        else:
            outcome, record["trials"] = _try_priority(
                world, sid, stock, rebuild, course=course, topic=topic, queue=queues[course], pending=pending,
            )
        record["outcome"] = outcome
        record["candidate_scheduled"] = record["stock_scheduled"] or outcome == "scheduled"
    return records


def replay_continuation(world, sid: str, prerequisite: str, *, max_answers: int = 24) -> dict:
    """Replay proof in a disposable World and pair each dependent's first clearance.

    The ordinary plan continues the journey. The paired build uses exactly the same
    compose inputs and changes only the order of one existing course queue at a time.
    Clearance follows the configured production gate, which can open before full proof.
    """
    with world.lock:
        compose = world.buddy._compose
        submit = world.submit_block
        observations = {}

        def observe(student, macro, remediation, decisions):
            def build():
                return compose(student, macro, remediation, decisions)

            stock = build()
            for topic, record in _compare_builds(
                world, sid, prerequisite, world.latest(sid)[1], stock, build,
            ).items():
                observations.setdefault(topic, record)
            return stock

        def observe_answer(student, topic, graded):
            with patch.object(world.buddy, "_compose", observe):
                return submit(student, topic, graded)

        with patch.object(world, "submit_block", observe_answer):
            proof = replay_prerequisite(world, sid, prerequisite, candidate=True, max_answers=max_answers)

    return {
        "student": sid,
        "prerequisite": prerequisite,
        "proof_outcome": proof["outcome"],
        "error": proof["error"],
        "outcomes": dict(Counter(record["outcome"] for record in observations.values())),
        "dependents": observations,
    }
