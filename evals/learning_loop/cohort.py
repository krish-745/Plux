"""Inventory visible development profiles and optionally replay a stratified subset."""

from __future__ import annotations

import argparse
import json
import os
import sys
from collections import Counter, defaultdict, deque
from dataclasses import asdict
from functools import cache
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import yaml

from evals.learning_loop.coverage import audit_coverage
from evals.learning_loop.run import Scenario, build_report
from evals.metamorphic import run as meta

MINIMUM_POOL = 3
MAX_REPLAYS = 24


def _profile_metadata(world, raw: dict, row: dict) -> None:
    from experiments.prototype_1_3 import realdata
    from prototype.api import goal_graphs, programmes

    programme = raw["programme"]
    row["original_programme"] = programme["name"]
    row["fixture_branch"] = programme.get("branch")
    row["fixture_in_mvp"] = programme.get("in_mvp")
    row["original_goal"] = raw["goal"].get("type")
    row["fallback_goal"] = (raw["goal"].get("fallback") or {}).get("type")
    row["original_hours"] = raw["constraints"]["hours_per_week"]["value"]
    profile = meta._profile_dict_from_raw(raw, world)
    row["effective_goal"] = profile["goal_id"]
    row["effective_programme"] = profile["programme"]
    row["effective_hours"] = profile["weekly_hours_available"]
    row["programme_key"] = programmes.key(profile["programme"])
    row["programme_scope"] = programmes.scope(world.kg, profile["programme"])
    original, fallback = row["original_goal"], row["fallback_goal"]
    if original in realdata.TYPE_GOAL:
        row["goal_mapping"] = "direct"
    elif fallback in realdata.TYPE_GOAL:
        row["goal_mapping"] = "fixture_fallback"
    elif original in meta.EXTRA_GOAL_MAP:
        row["goal_mapping"] = "eval_mapping"
    else:
        row["goal_mapping"] = "eval_placeholder"
    row["goal_scope"] = goal_graphs.plan_scope(world.kg, profile["goal_id"])["plan_mode"]
    if row["goal_mapping"] == "eval_placeholder":
        row["replay_scope"] = "out_of_scope"
        row["replay_scope_reason"] = "original goal has no supported mapping"
    elif row["goal_scope"] != "weekly":
        row["replay_scope"] = "out_of_scope"
        row["replay_scope_reason"] = f"{row['goal_scope']} route has no weekly goal targets"
    else:
        row["replay_scope"] = "weekly_goal"


def _course_display(world, raw, plan, profile, names, aliases) -> dict:
    planned = {code for codes in plan["semesters"].values() for code in codes}
    completed = set(profile.completed_courses)
    raw_codes = {item["code"]: aliases.get(item["code"], item["code"]) for item in raw["courses_completed"]}
    return {
        "planned_count": len(planned),
        "completed_count": len(completed),
        "planned_title_fallback": sorted(
            code
            for code in planned
            if not (names.get(code) or {}).get("name") and code in world.kg.courses and world.kg.courses[code].title
        ),
        "planned_code_or_blank": sorted(
            code
            for code in planned
            if not (names.get(code) or {}).get("name")
            and (code not in world.kg.courses or not world.kg.courses[code].title)
        ),
        "completed_code_fallback": sorted(code for code in completed if not (names.get(code) or {}).get("name")),
        "transcript_outside_catalogue": sorted(
            code for code, resolved in raw_codes.items() if resolved not in world.kg.courses
        ),
    }


def _first_week(week, pool) -> dict:
    from prototype.api import kg_read

    blocks, held = week["blocks"], week["held"]
    waiting = defaultdict(set)
    for hold in held:
        for skill in hold["waiting_on"]:
            waiting[skill].add(hold["micro"])
    offered = defaultdict(set)
    for block in blocks:
        offered[block["micro"]].update(
            kg_read.question_id(item["id"]) for item in block["items"] if item["activity"] == "quiz_item"
        )
    skills = [
        {
            "skill": skill,
            "held_skills": sorted(waiting[skill]),
            "eligible_pool": len(pool(skill)),
            "offered_quizzes": len(offered[skill]),
            "offered_eligible": len(offered[skill] & pool(skill)),
        }
        for skill in sorted(waiting.keys() | offered.keys())
    ]
    items = [item for block in blocks for item in block["items"]]
    minutes = week["minutes"]
    budget = week["budget_minutes"]
    return {
        "budget_minutes": budget,
        "planned_minutes": minutes,
        "budget_overrun_minutes": max(0, minutes - budget),
        "blocks": len(blocks),
        "offered_item_slots": len(items),
        "offered_quiz_slots": sum(item["activity"] == "quiz_item" for item in items),
        "unique_offered_quizzes": len(set().union(*offered.values())),
        "held_skills": len({hold["micro"] for hold in held}),
        "held_on_and_offered_skills": skills,
        "no_material": len(week.get("no_material", [])),
        "deferred": len(week.get("deferred", [])),
    }


def _counts(rows: list[dict]) -> dict:
    return {
        "discovered": len(rows),
        "status": dict(Counter(row["status"] for row in rows)),
        "programme_scope": dict(Counter(row.get("programme_scope", "unknown") for row in rows)),
        "goal_scope": dict(Counter(row.get("goal_scope", "unknown") for row in rows)),
        "replay_scope": dict(Counter(row.get("replay_scope", "unknown") for row in rows)),
        "with_first_week": sum("first_week" in row for row in rows),
        "with_held_skills": sum(row.get("first_week", {}).get("held_skills", 0) > 0 for row in rows),
        "with_shallow_held_on_pool": sum(
            any(
                skill["held_skills"] and skill["eligible_pool"] < MINIMUM_POOL
                for skill in row.get("first_week", {}).get("held_on_and_offered_skills", [])
            )
            for row in rows
        ),
        "with_verifier_errors": sum(bool(row.get("verifier_errors")) for row in rows),
        "with_budget_overrun": sum(row.get("first_week", {}).get("budget_overrun_minutes", 0) > 0 for row in rows),
        "with_missing_or_fallback_course_display": sum(
            any(value for value in row.get("course_display", {}).values() if isinstance(value, list)) for row in rows
        ),
    }


def _rank_targets(rows: list[dict], coverage: dict) -> list[dict]:
    targets = defaultdict(dict)
    for row in rows:
        for skill in row.get("first_week", {}).get("held_on_and_offered_skills", []):
            if skill["held_skills"] and skill["eligible_pool"] < MINIMUM_POOL:
                targets[skill["skill"]][row["student"]] = skill
    fanout = {row["skill"]: row["dependents"] for row in coverage["generation_candidates"]}
    ranked = [
        {
            "skill": skill,
            "distinct_learners_blocked": len(learners),
            "fanout": fanout.get(skill, 0),
            "eligible_pool": next(iter(learners.values()))["eligible_pool"],
            "learner_ids": sorted(learners),
        }
        for skill, learners in targets.items()
    ]
    return sorted(ranked, key=lambda row: (-row["distinct_learners_blocked"], -row["fanout"], row["skill"]))


def _intake_profile(world, sid, raw, row, pool, names, aliases) -> None:
    from evals.learning_loop.proof import _exposures
    from experiments.prototype_1_3 import orchestrator

    # Capture rejected plans too, while preserving the planner's verifier and rejection.
    verify = orchestrator.verify_plan
    rejected_plan = None

    def capture(plan, profile, graph, states, rules):
        nonlocal rejected_plan
        violations = verify(plan, profile, graph, states, rules)
        if violations:
            rejected_plan = (plan, violations)
        return violations

    row["stage"] = "initial_plan"
    try:
        with patch.object(orchestrator, "verify_plan", capture):
            meta._ensure_student_loaded(world, sid, raw)
    except orchestrator.PlanInvalid as exc:
        if rejected_plan is None:
            raise
        plan, row["verifier_errors"] = rejected_plan
        row["error"] = {"stage": "initial_plan", "type": type(exc).__name__, "message": str(exc)}
    else:
        _, plan = world.latest(sid)
        row["verifier_errors"] = verify(
            plan,
            world.profile(sid),
            world.kg,
            world.states(sid),
            world.buddy.rules,
        )
    row["stage"] = "snapshot"
    row["first_week"] = _first_week(plan["week"], pool)
    exposed, evidence = _exposures(world, sid)
    row["first_week"]["recorded_question_exposures"] = len(exposed)
    row["first_week"]["recorded_evidence_events"] = evidence
    row["excluded_courses"] = plan["excluded"]
    row["course_display"] = _course_display(world, raw, plan, world.profile(sid), names, aliases)
    row["status"] = "error" if row["verifier_errors"] else "ok"


def build_intake(world, *, students: tuple[str, ...] = (), progress: bool = False) -> dict:
    from experiments.prototype_1_3 import realdata
    from prototype.api import kg_read

    discovered = dict(meta.discover_dev_students())
    if unknown := sorted(set(students) - discovered.keys()):
        raise ValueError(f"unknown visible development profile IDs: {', '.join(unknown)}")
    selected = set(students) if students else discovered.keys()
    names = kg_read.course_names()
    aliases = realdata.load_aliases()
    coverage = audit_coverage(world, minimum_quiz_pool=MINIMUM_POOL)

    @cache
    def pool(skill):
        return {kg_read.question_id(item) for item in meta._assessed_items(world, skill)}

    rows = []
    for index, (sid, path) in enumerate(discovered.items(), start=1):
        row = {
            "student": sid,
            "source": path.relative_to(meta.ROOT).as_posix(),
            "status": "excluded",
            "stage": "profile",
        }
        rows.append(row)
        try:
            if path.resolve() != path:
                row["exclusion"] = "discovery path resolves outside the listed fixture path"
                continue
            raw = yaml.safe_load(path.read_text(encoding="utf-8"))
            if raw["id"] != sid:
                raise ValueError("fixture ID differs from discovery ID")
            _profile_metadata(world, raw, row)
            if sid in selected:
                _intake_profile(world, sid, raw, row, pool, names, aliases)
            else:
                row["exclusion"] = "profile filter"
        except Exception as exc:
            row["status"] = "error"
            row["error"] = {"stage": row["stage"], "type": type(exc).__name__, "message": str(exc)}
        finally:
            row.pop("stage")
            world.store.forget_cached(sid)
            if progress and (index % 25 == 0 or index == len(discovered)):
                print(f"Intake: {index}/{len(discovered)} profiles", file=sys.stderr, flush=True)

    by_programme, by_goal, by_both, by_mode = (defaultdict(list) for _ in range(4))
    for row in rows:
        programme = row.get("original_programme") or "(unknown)"
        goal = row.get("original_goal") or "(unknown)"
        by_programme[programme].append(row)
        by_goal[goal].append(row)
        by_both[programme, goal].append(row)
        by_mode[row.get("goal_scope", "(unknown)")].append(row)
    return {
        "population": {
            "source": "discover_dev_students() visible development profiles and named fixtures (v1 and cohort150)",
            "gold_records_included": False,
            "discovered": len(discovered),
            "selected": len(selected),
            "profile_filter": sorted(students),
        },
        "counts": _counts(rows),
        "by_programme": {key: _counts(group) for key, group in sorted(by_programme.items())},
        "by_goal": {key: _counts(group) for key, group in sorted(by_goal.items())},
        "by_goal_mode": {key: _counts(group) for key, group in sorted(by_mode.items())},
        "by_programme_and_goal": [
            {"programme": programme, "goal": goal, **_counts(group)}
            for (programme, goal), group in sorted(by_both.items())
        ],
        "minimum_eligible_pool": MINIMUM_POOL,
        "pool_definition": "Distinct stock-replay proof-eligible question IDs per skill.",
        "exposure_definition": (
            "Offered slots come from the first-week plan; recorded exposures "
            "include shown, hinted, answered or held question IDs."
        ),
        "catalogue_coverage": {
            "loaded_programmes": coverage["loaded_programmes"],
            "all": coverage["all"],
        },
        "target_priority": _rank_targets(rows, coverage),
        "profiles": rows,
    }


def _stratified_scenarios(world, rows: list[dict], limit: int) -> tuple[list[Scenario], dict]:
    """Spread picks across original programme and goal labels, then fill intersections."""
    queues = defaultdict(deque)
    skipped = defaultdict(list)
    alternatives = [goal for goal in ("GOAL_SDE", "GOAL_AI") if goal in world.kg.goals and world.kg.goals[goal].targets]
    for row in sorted(rows, key=lambda row: row["student"]):
        sid = row["student"]
        if row["status"] != "ok":
            skipped[row["status"]].append(sid)
        elif row["replay_scope"] != "weekly_goal":
            skipped["out_of_scope"].append(sid)
        else:
            topics = [skill for skill in row["first_week"]["held_on_and_offered_skills"] if skill["held_skills"]]
            next_goal = next((goal for goal in alternatives if goal != row["effective_goal"]), None)
            if not topics or next_goal is None:
                skipped["no_held_prerequisite" if not topics else "no_alternate_weekly_goal"].append(sid)
                continue
            topic = min(
                topics,
                key=lambda skill: (
                    skill["offered_eligible"] < 2,
                    -len(skill["held_skills"]),
                    -skill["offered_eligible"],
                    skill["skill"],
                ),
            )
            queues[row["original_programme"], row["original_goal"] or "(unknown)"].append(
                Scenario(sid, topic["skill"], next_goal)
            )

    candidates = sum(map(len, queues.values()))
    programme_counts, goal_counts, intersection_counts = Counter(), Counter(), Counter()
    selected = []
    while queues and len(selected) < limit:
        key = min(
            queues,
            key=lambda pair: (
                intersection_counts[pair],
                programme_counts[pair[0]] + goal_counts[pair[1]],
                pair,
            ),
        )
        selected.append(queues[key].popleft())
        programme_counts[key[0]] += 1
        goal_counts[key[1]] += 1
        intersection_counts[key] += 1
        if not queues[key]:
            del queues[key]
    skipped["limit"] = sorted(scenario.student for queue in queues.values() for scenario in queue)
    return selected, {
        "candidates": candidates,
        "candidate_intersections": len(queues.keys() | intersection_counts.keys()),
        "selected_by_intersection": [
            {"programme": programme, "goal": goal, "selected": count}
            for (programme, goal), count in sorted(intersection_counts.items())
        ],
        "skipped": dict(skipped),
    }


def build_stratified_replay(
    world,
    intake: dict,
    *,
    limit: int | None,
    progress: bool = False,
    fresh_review: bool = False,
) -> dict:
    if limit is not None and not 1 <= limit <= MAX_REPLAYS:
        raise ValueError(f"replay limit must be between 1 and {MAX_REPLAYS}")
    rows = intake["profiles"]
    scenarios, selection = _stratified_scenarios(world, rows, len(rows) if limit is None else limit)
    journeys, blockers = [], []
    for scenario in scenarios:
        if progress:
            print(f"Replay: {scenario.student}", file=sys.stderr, flush=True)
        try:
            result = build_report(world, scenarios=(scenario,), fresh_review=fresh_review)
        except Exception as exc:
            blockers.append(
                {"student": scenario.student, "stage": "replay_error", "reason": f"{type(exc).__name__}: {exc}"}
            )
        else:
            journeys.extend(result["journeys"])
            blockers.extend(result["blockers"])
        finally:
            world.store.forget_cached(scenario.student)
    return {
        "scope": "Stock perfect-answer development replay from a first-week held prerequisite.",
        "topic_selection": (
            "Prefer at least two eligible offers, then most held skills, most eligible offers, and skill ID."
        ),
        "limit": limit,
        "fresh_return_review_picker": fresh_review,
        **selection,
        "selected": [asdict(scenario) for scenario in scenarios],
        "status": "BLOCKED" if blockers else "COMPLETE" if journeys else "NO_CANDIDATES",
        "journeys": journeys,
        "blockers": blockers,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="Write the JSON receipt")
    parser.add_argument("--student", action="append", default=[], help="Plan only this visible ID (repeatable)")
    replay = parser.add_mutually_exclusive_group()
    replay.add_argument(
        "--replay-limit",
        type=int,
        choices=range(1, MAX_REPLAYS + 1),
        metavar="N",
        help=f"Replay up to N stratified profiles (1–{MAX_REPLAYS}) after intake",
    )
    replay.add_argument(
        "--replay-all", action="store_true", help="Replay every weekly profile with a held prerequisite"
    )
    parser.add_argument("--fresh-review", action="store_true", help="Prefer fresh eligible items during return replan")
    args = parser.parse_args()
    if args.fresh_review and not (args.replay_all or args.replay_limit):
        parser.error("--fresh-review requires --replay-all or --replay-limit")
    if not os.environ.get("P1_TEST_DB", "").startswith("funda_test_"):
        parser.error("set P1_TEST_DB to a dedicated database whose name starts with funda_test_")
    if not os.environ.get("P1_TEST_DB_ADMIN"):
        parser.error("set P1_TEST_DB_ADMIN to the disposable PostgreSQL admin DSN")
    with TemporaryDirectory(prefix="funda-cohort-state-") as data_dir:
        os.environ["P1_DATA_DIR"] = data_dir
        os.environ["P1_STUDENTS_DIR"] = str(meta.ROOT / "evals" / "students")
        if not meta._ensure_env_and_db():
            parser.error("could not connect to the disposable PostgreSQL server")
        world = meta.build_world()
        try:
            report = build_intake(world, students=tuple(args.student), progress=True)
        except ValueError as exc:
            parser.error(str(exc))
        if args.replay_all or args.replay_limit:
            report["replay"] = build_stratified_replay(
                world,
                report,
                limit=args.replay_limit,
                progress=True,
                fresh_review=args.fresh_review,
            )
    args.out.write_text(json.dumps(report, separators=(",", ":"), sort_keys=True) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
