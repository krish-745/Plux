"""Deterministic T144 sprint comparison on the same mock students, seeds, and clock."""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import random
from typing import Any

from experiments.prototype_1_3.event_store import Store
from experiments.prototype_1_3.graph import KnowledgeGraph, mock_seed
from experiments.prototype_1_3.micro import course_topics, needed_micro
from experiments.prototype_1_3.orchestrator import Buddy
from experiments.prototype_1_3.schemas import Calibration, StudentProfile

SEEDS = (0, 1, 2)
ARMS = ("trigger_off", "weak_mock", "days_to_exam")
FIXED_DAY = 0.0
WEEK_DAYS = 7.0


def _focus(buddy: Buddy, profile: StudentProfile, plan: dict, trigger: str) -> set[str]:
    goal = buddy.kg.goals[profile.goal_id]
    current = plan["semesters"].get(str(profile.current_semester), [])
    top_weight = max((goal.weights.get(topic, 0) for topic in goal.targets), default=0)
    exam_targets = [topic for topic in goal.targets if goal.weights.get(topic, 0) == top_weight]
    targets = exam_targets if trigger == "days_to_exam" else [*profile.last_mock_misses, *exam_targets]
    core = {topic for course in current if buddy.kg.courses[course].course_type == "Core"
            for topic in buddy.kg.courses[course].teaches}
    return {parent for topic in (set(targets) | core) & buddy.kg.micro.keys()
            for parent in (*buddy.kg.prereqs(topic), topic)}


def _candidate_topics(buddy: Buddy, profile: StudentProfile) -> list[str]:
    states = buddy.store.planning_states(profile.student_id)
    goal = buddy.kg.goals[profile.goal_id]
    goal_needed = needed_micro(goal, buddy.kg, states, profile)
    current = buddy.store.latest_plan(profile.student_id)[1]["semesters"].get(str(profile.current_semester), [])
    by_course = course_topics(current, buddy.kg, states, profile) if current else {}
    return list(dict.fromkeys(goal_needed + [topic for topics in by_course.values() for topic in topics]))


def _run_one(seed: dict, student: dict, fixture_id: str, seed_id: int, arm: str, boundary: float) -> dict:
    graph = copy.deepcopy(seed)
    profile_data = copy.deepcopy(student)
    sid = f"{fixture_id}-seed-{seed_id}"
    profile_data["student_id"] = sid
    profile_data.update(last_mock_goal=None, last_mock_score=None, last_mock_misses=[], exam_date=boundary)
    rng = random.Random(f"t144:{fixture_id}:{seed_id}")
    if arm == "weak_mock":
        targets = sorted(next(g for g in graph["goals"] if g["id"] == student["goal_id"])["targets"])
        profile_data.update(last_mock_goal=student["goal_id"], last_mock_score=0.40,
                            last_mock_misses=[rng.choice(targets)] if targets else [])
        trigger = "weak_mock"
    elif arm == "days_to_exam":
        trigger = "days_to_exam"
    else:
        trigger = "weak_mock"  # valid policy with no qualifying mock: a no-sprint control

    kg = KnowledgeGraph(graph)
    store = Store(kg, Calibration())
    store.reset_all([profile_data])
    store.now_days = FIXED_DAY
    buddy = Buddy(store, rules={"sprint_trigger": trigger})
    try:
        initial = buddy.initial_plan(sid)
        if "error" in initial:
            raise RuntimeError(f"{sid}/{arm}: initial plan blocked: {initial}")
        plan = store.latest_plan(sid)[1]
        profile = store.profile(sid)
        week = plan["week"]
        sprint = week.get("sprint_reason")
        focus = _focus(buddy, profile, plan, sprint) if sprint else set()
        candidates = _candidate_topics(buddy, profile)
        sprint_deferred = [topic for topic in candidates if topic not in focus] if sprint else []
        exam_focus = _focus(buddy, profile, plan, "days_to_exam")
        scheduled = [
            {"skill": block["micro"], "item": item["id"], "minutes": int(item["minutes"])}
            for block in week["blocks"] for item in block["items"]
        ]
        hours = float(profile.weekly_hours_available)
        minutes = int(week["minutes"])
        week_finishes_before_exam = profile.exam_date - FIXED_DAY >= WEEK_DAYS
        relevant_items = [row for row in scheduled if row["skill"] in exam_focus]
        return {
            "arm": arm,
            "student": fixture_id,
            "seed": seed_id,
            "clock_day": FIXED_DAY,
            "exam_day": profile.exam_date,
            "sprint_reason": sprint,
            "exam_relevant_items_before_exam": len(relevant_items) if week_finishes_before_exam else None,
            "exam_relevant_items_in_week": len(relevant_items),
            "week_finishes_before_exam": week_finishes_before_exam,
            "exam_relevant_item_ids": [row["item"] for row in relevant_items],
            "weekly_load": {
                "planned_minutes": minutes,
                "planned_hours": round(minutes / 60, 4),
                "available_hours": hours,
                "load_fraction": round(minutes / (hours * 60), 6) if hours else None,
            },
            "sprint_deferred": sprint_deferred,
            "sprint_deferred_count": len(sprint_deferred),
            "scheduled_skills": [row["skill"] for row in scheduled],
        }
    finally:
        store.db.close()


def compare(boundary: float) -> dict[str, Any]:
    seed, students = mock_seed()
    results = [
        _run_one(seed, student, f"fixture-{student_index}", seed_id, arm, boundary)
        for student_index, student in enumerate(students, 1) for seed_id in SEEDS for arm in ARMS
    ]
    summaries = {}
    for arm in ARMS:
        rows = [row for row in results if row["arm"] == arm]
        before_exam = [row["exam_relevant_items_before_exam"] for row in rows]
        summaries[arm] = {
            "n": len(rows),
            "exam_relevant_items_before_exam_avg": (
                round(sum(before_exam) / len(before_exam), 4) if all(value is not None for value in before_exam) else None
            ),
            "weekly_minutes_avg": round(sum(row["weekly_load"]["planned_minutes"] for row in rows) / len(rows), 4),
            "weekly_hours_avg": round(sum(row["weekly_load"]["planned_hours"] for row in rows) / len(rows), 4),
            "available_hours_avg": round(sum(row["weekly_load"]["available_hours"] for row in rows) / len(rows), 4),
            "load_fraction_avg": round(sum(row["weekly_load"]["load_fraction"] for row in rows) / len(rows), 6),
            "sprint_deferred_avg": round(sum(row["sprint_deferred_count"] for row in rows) / len(rows), 4),
            "sprint_deferred_total": sum(row["sprint_deferred_count"] for row in rows),
        }
    return {
        "experiment": "T144 nearer-exam sprint adaptation",
        "fixture": "prototype_1_3 mock_seed; invented profiles, no hidden truth",
        "boundary_days": boundary,
        "clock_day": FIXED_DAY,
        "week_days": WEEK_DAYS,
        "seeds": list(SEEDS),
        "students": [f"fixture-{i}" for i in range(1, len(students) + 1)],
        "arms": list(ARMS),
        "definitions": {
            "trigger_off": "weak_mock policy with no qualifying mock; only supported no-trigger control",
            "exam_relevant": "highest-weight goal targets plus prerequisites and current Core course topics, matching orchestrator focus",
            "items_before_exam": "exam-relevant items in the weekly plan only when all seven planned days end by the exam; null for a closer boundary because items have no per-day dates",
            "load": "weekly plan minutes / (weekly_hours_available * 60)",
            "sprint_deferred": "candidate goal/current-course skills outside the exact sprint focus, matching micro.build_week's sprint_deferred definition",
        },
        "summary": summaries,
        "results": results,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--exam-window-days", type=float, default=10.0,
                        help="near-exam boundary selected by the tech lead; default is T060's proposed 10 days")
    args = parser.parse_args()
    if args.exam_window_days < 0:
        parser.error("--exam-window-days must be nonnegative")
    result = compare(args.exam_window_days)
    canonical = json.dumps(result, sort_keys=True, separators=(",", ":"))
    result["result_sha256"] = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    result.pop("results")
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
