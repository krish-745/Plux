"""Validate T185's generated gap-fill profiles against their hidden build metadata."""
from __future__ import annotations

import sys
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE.parents[1]))
sys.path.insert(0, str(HERE))

from evals.students import coverage, edge  # noqa: E402
from check_cohort150 import VISIBLE_KEYS  # noqa: E402


def check() -> list[str]:
    failures = []
    expected = edge.build()
    profile_dir, hidden_dir = edge.OUT / "profiles", edge.OUT / "hidden"
    visible_files = {path.stem for path in profile_dir.glob("*.yaml")}
    hidden_files = {path.stem for path in hidden_dir.glob("*.yaml")}
    expected_ids = set(expected)
    if visible_files != expected_ids:
        failures.append(f"visible IDs differ: expected {sorted(expected_ids)}, found {sorted(visible_files)}")
    if hidden_files != expected_ids:
        failures.append(f"hidden IDs differ: expected {sorted(expected_ids)}, found {sorted(hidden_files)}")

    requirements, _ = coverage.read_requirements()
    by_id = {item["id"]: item["selector"] for item in requirements}
    for sid in sorted(expected_ids & visible_files & hidden_files):
        profile = yaml.safe_load((profile_dir / f"{sid}.yaml").read_text(encoding="utf-8")) or {}
        answer = yaml.safe_load((hidden_dir / f"{sid}.yaml").read_text(encoding="utf-8")) or {}
        if profile.get("synthetic") is not True or answer.get("synthetic") is not True:
            failures.append(f"{sid}: visible profile and answer key must be marked synthetic=true")
        unexpected = set(profile) - VISIBLE_KEYS
        if unexpected:
            failures.append(f"{sid}: visible profile has non-app fields: {sorted(unexpected)}")
        requirement_ids = answer.get("meta", {}).get("coverage_requirement_ids", [])
        if not requirement_ids:
            failures.append(f"{sid}: answer key has no coverage requirement IDs")
        for requirement_id in requirement_ids:
            selector = by_id.get(requirement_id)
            if selector is None:
                failures.append(f"{sid}: unknown requirement ID {requirement_id}")
            elif not coverage._matches(profile, selector):
                failures.append(f"{sid}: does not visibly satisfy {requirement_id}")

    e006 = yaml.safe_load((hidden_dir / "E006.yaml").read_text(encoding="utf-8"))
    profile_e006 = yaml.safe_load((profile_dir / "E006.yaml").read_text(encoding="utf-8"))
    if not any(course.get("result") == "passed_on_repeat" and course.get("attempts", 1) > 1
               for course in profile_e006.get("courses_completed", [])):
        failures.append("E006: missing attempts/result repeat-grade fields")
    if e006.get("meta", {}).get("coverage_requirement_ids", []).count("static_repeat_grade") != 1:
        failures.append("E006: repeat-grade requirement is not recorded exactly once")
    return failures


def main() -> None:
    failures = check()
    if failures:
        print(f"FAIL ({len(failures)})")
        for failure in failures:
            print(f" - {failure}")
        raise SystemExit(1)
    print(f"PASS: {len(edge.build())} edge profiles and answer keys match their named visible requirements")


if __name__ == "__main__":
    main()
