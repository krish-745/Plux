"""Export held prerequisites whose proof pool is empty, ranked by learners blocked (ask from DATA)."""

from __future__ import annotations

import argparse
import json
import os
import sys
from collections import defaultdict
from pathlib import Path


def _empty_held(week: dict) -> list[dict]:
    return [s for s in week["held_on_and_offered_skills"] if s["held_skills"] and s["eligible_pool"] == 0]


def aggregate(rows: list[dict], name=lambda skill: None) -> list[dict]:
    """One entry per (topic, programme, goal) with a held prerequisite and zero proof-eligible questions."""
    groups = defaultdict(lambda: {"learners": set(), "held_dependents": 0})
    for row in rows:
        if "first_week" not in row:
            continue
        for skill in _empty_held(row["first_week"]):
            group = groups[skill["skill"], row.get("effective_programme"), row.get("effective_goal")]
            group["learners"].add(row["student"])
            group["held_dependents"] += len(skill["held_skills"])
    pairs = [
        {"topic_id": topic, "topic_name": name(topic), "programme": programme, "goal": goal,
         "learners_blocked": len(group["learners"]), "held_dependents": group["held_dependents"],
         "eligible_questions": 0}
        for (topic, programme, goal), group in groups.items()
    ]
    return sorted(pairs, key=lambda p: (-p["learners_blocked"], p["topic_id"], str(p["programme"]), str(p["goal"])))


def build_header(rows: list[dict], pairs: list[dict], **fields) -> dict:
    weeks = [row["first_week"] for row in rows if "first_week" in row]
    return {**fields, "profiles": len(rows), "first_weeks": len(weeks),
            "first_weeks_with_empty_held_prereq": sum(bool(_empty_held(week)) for week in weeks),
            "held_topic_empty_pool_pairs": sum(len(s["held_skills"]) for week in weeks for s in _empty_held(week)),
            "ranked_entries": len(pairs)}


def export(release_path: Path, seed_dir: Path, release_sha: str | None) -> dict:
    from evals.learning_loop.__main__ import _fixtures, _replay_revision
    from evals.learning_loop.adapters import load_release, offline_world
    from evals.learning_loop.cohort import build_intake
    from prototype.api import kg_read

    if not release_sha:
        raise ValueError("--release-sha is required")
    release = load_release(release_path, seed_dir)
    if release_sha.lower() not in (release.bank_sha, release.sha256):  # DATA quotes the bank SHA
        raise ValueError("neither the bank SHA nor the manifest SHA-256 matches --release-sha")
    fixtures, _ = _fixtures()
    with offline_world(release) as world:
        world.fixtures = fixtures
        rows = build_intake(world)["profiles"]
        if not any("first_week" in row for row in rows):
            raise ValueError("replay produced no first weeks")
        pairs = aggregate(rows, name=kg_read.skill_name)
    header = build_header(
        rows, pairs, release_manifest=str(release_path), release_sha256=release.sha256,
        bank_sha=release.bank_sha, version=release.version, replay_revision=_replay_revision())
    return {"header": header, "pairs": pairs}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="held-prereqs")
    parser.add_argument("--release", type=Path, required=True)
    parser.add_argument("--release-sha", required=True)
    parser.add_argument("--seed-dir", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    os.environ.update(LLM_FAKE="1", FUNDA_TRACING="off", LITELLM_LOCAL_MODEL_COST_MAP="True")
    try:
        result = export(args.release, args.seed_dir, args.release_sha)
    except Exception as exc:
        print(f"FAIL held-prereqs: {type(exc).__name__}: {' '.join(str(exc).split())}", file=sys.stderr)
        return 1
    args.out.parent.mkdir(parents=True, exist_ok=True)
    tmp = args.out.with_name(f".{args.out.name}.tmp")
    tmp.write_text(json.dumps(result, indent=1, sort_keys=True) + "\n")
    tmp.replace(args.out)
    print(f"PASS held-prereqs: {result['header']}")
    return 0
