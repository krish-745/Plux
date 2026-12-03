"""Compare proof banks on the same visible development learners."""

from __future__ import annotations

import argparse
import json
import os
import sys
from collections import Counter, defaultdict
from contextlib import ExitStack, contextmanager
from dataclasses import asdict
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from evals.learning_loop.candidate_bank import staged_generated_questions
from evals.learning_loop.cohort import _stratified_scenarios, build_intake
from evals.learning_loop.question_wave import WAVES, generate_wave
from evals.learning_loop.run import Scenario, build_report
from evals.metamorphic import run as meta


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


@contextmanager
def _new_world():
    with TemporaryDirectory(prefix="funda-bank-arm-") as data_dir, patch.dict(os.environ, {"P1_DATA_DIR": data_dir}):
        world = meta.build_world()
        try:
            yield world
        finally:
            world.store.db.close()


def _replays(world, cases: list[Scenario], *, progress: bool) -> dict[str, dict]:
    results = {}
    for scenario in cases:
        if progress:
            print(f"Replay: {scenario.student} / {scenario.prerequisite}", file=sys.stderr, flush=True)
        try:
            report = build_report(world, scenarios=(scenario,), prerequisite_policy=True, fresh_review=True)
        except Exception as exc:
            results[scenario.student] = {"error": {"type": type(exc).__name__, "reason": str(exc)}}
        else:
            results[scenario.student] = report["journeys"][0]
        finally:
            world.store.forget_cached(scenario.student)
    return results


def _replay_summary(results: dict[str, dict]) -> dict:
    counts = Counter(dict.fromkeys((
        "attempted", "error", "proof", "cleared_any_initial_hold", "initial_holds_cleared",
        "cleared_topics_scheduled_after_proof", "fresh_return_review_passed", "lost_proof_on_goal_switch",
        "journeys_with_verifier_violations",
    ), 0))
    dependent_outcomes = Counter()
    for row in results.values():
        counts["attempted"] += 1
        if "error" in row:
            counts["error"] += 1
            continue
        snapshots = row["snapshots"]
        counts["proof"] += row["proof"]["demonstrated"]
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
        counts["journeys_with_verifier_violations"] += any(snap["violations"] for snap in snapshots.values())
    return {**counts, "cleared_dependent_outcomes": dict(sorted(dependent_outcomes.items()))}


def _staged_arm(groups, students, cases, *, include_transcripts, progress):
    with ExitStack() as stack:
        for graph, items in sorted(groups.items()):
            stack.enter_context(staged_generated_questions(items, graph=graph))
        world = stack.enter_context(_new_world())
        if include_transcripts:
            from evals.learning_loop.transcripts import build_intake as transcript_intake

            transcripts = transcript_intake(world, progress=progress)
        else:
            transcripts = None
        intake = build_intake(world, students=students, progress=progress)
        return intake, _replays(world, cases, progress=progress), transcripts


def compare_banks(
    groups: dict[str, list[dict]],
    *,
    students: tuple[str, ...] = (),
    reference_groups: dict[str, list[dict]] | None = None,
    replay_limit: int = 0,
    include_transcripts: bool = False,
    shard: tuple[int, int] = (0, 1),
    progress: bool = False,
) -> dict:
    """Stage candidates in development and use the same learner/skill/goal cases in each arm."""
    index, shards = shard
    if not 0 <= index < shards:
        raise ValueError("shard index must be in [0, shard count)")
    all_items = [item for rows in groups.values() for item in rows]
    if not all_items:
        raise ValueError("at least one draft question is required")
    targets = {tag["skill"] for item in all_items for tag in item["tests"]}
    if include_transcripts:
        from evals.learning_loop.transcripts import build_intake as transcript_intake

    with _new_world() as shipped:
        transcript_before = transcript_intake(shipped, progress=progress) if include_transcripts else None
        source = build_intake(shipped, students=students, progress=progress)
        cases, eligibility = _fixed_scenarios(shipped, source["profiles"], targets)
        run = cases if replay_limit < 0 else cases[:replay_limit]
        run = run[index::shards]
        before = _replays(shipped, run, progress=progress)
    outcomes = {"shipped": (source, before, transcript_before)}
    if reference_groups:
        outcomes["reference_drafts"] = _staged_arm(
            reference_groups, students, run, include_transcripts=include_transcripts, progress=progress,
        )
    outcomes["with_drafts"] = _staged_arm(
        groups, students, run, include_transcripts=include_transcripts, progress=progress,
    )
    arms = tuple(outcomes)
    by_stratum = defaultdict(list)
    details = {}
    all_rows = {
        name: {row["student"]: row for row in outcome[0]["profiles"]}
        for name, outcome in outcomes.items()
    }
    for row in source["profiles"]:
        sid = row["student"]
        if students and sid not in students:
            continue
        by_stratum[row.get("original_programme"), row.get("original_goal")].append(sid)
        details[sid] = {arm: all_rows[arm][sid] for arm in arms}

    def compare_intake(ids):
        return {arm: _intake_summary([details[sid][arm] for sid in ids]) for arm in arms}

    def compare_replays(ids):
        return {
            arm: _replay_summary({sid: results[sid] for sid in ids if sid in results})
            for arm, (_, results, _) in outcomes.items()
        }

    return {
        "assumed_admission_draft_questions": len(all_items),
        "targeted_skills": sorted(targets),
        "reference_draft_questions": sum(map(len, reference_groups.values())) if reference_groups else 0,
        "scope": (
            "Visible development profiles; candidate prerequisite and fresh-review selection fixed across arms. "
            "Perfect answers test reachability. Pool counts assume admission; no release or learning inference."
        ),
        "selection": {
            "built_from": "shipped-bank intake",
            "target_rule": "Prefer a wave skill with the smallest initial pool and then the most dependent holds.",
            **eligibility,
            "shard": [index, shards],
            "selected": [asdict(case) for case in run],
        },
        "intake": compare_intake(details),
        "replay": compare_replays(details),
        "by_programme_and_goal": [
            {"programme": programme, "goal": goal, "intake": compare_intake(ids), "replay": compare_replays(ids)}
            for (programme, goal), ids in sorted(by_stratum.items(), key=lambda pair: str(pair[0]))
        ],
        "profiles": details,
        "transcripts": (
            {arm: outcome[2] for arm, outcome in outcomes.items()} if include_transcripts else None
        ),
        "journeys": {sid: {arm: outcome[1][sid] for arm, outcome in outcomes.items()} for sid in before},
    }


def _waves(names: list[str], seed: int) -> dict[str, list[dict]]:
    groups = defaultdict(list)
    for name in dict.fromkeys(names):
        for graph, items in generate_wave(seed, wave=name).items():
            groups[graph].extend(items)
    return groups


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--wave", choices=WAVES, action="append", required=True)
    parser.add_argument("--reference-wave", choices=WAVES, action="append", default=[])
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--student", action="append", default=[])
    parser.add_argument("--transcripts", action="store_true", help="Compare first weeks for all 31 transcript records")
    parser.add_argument("--out", type=Path, required=True)
    replay = parser.add_mutually_exclusive_group()
    replay.add_argument("--replay-limit", type=int, default=0)
    replay.add_argument("--replay-all", action="store_true")
    parser.add_argument("--shard", nargs=2, type=int, metavar=("INDEX", "COUNT"), default=(0, 1))
    args = parser.parse_args()
    if not os.environ.get("P1_TEST_DB", "").startswith("funda_test_") or not os.environ.get("P1_TEST_DB_ADMIN"):
        parser.error("set the disposable PostgreSQL admin DSN and a funda_test_ database name")
    if args.replay_limit < 0:
        parser.error("--replay-limit must be nonnegative")
    groups = _waves(args.wave, args.seed)
    reference_groups = _waves(args.reference_wave, args.seed)
    with TemporaryDirectory(prefix="funda-bank-comparison-") as data_dir:
        os.environ["P1_DATA_DIR"] = data_dir
        if not meta._ensure_env_and_db():
            parser.error("could not connect to the disposable PostgreSQL server")
        report = compare_banks(
            groups, students=tuple(args.student), reference_groups=reference_groups,
            replay_limit=-1 if args.replay_all else args.replay_limit,
            shard=tuple(args.shard), include_transcripts=args.transcripts, progress=True,
        )
    args.out.write_text(json.dumps(report, sort_keys=True, separators=(",", ":")) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
