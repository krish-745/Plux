"""Deterministic visible-profile coverage receipt for T185."""
from __future__ import annotations

import hashlib
import json
import re
from collections import Counter
from pathlib import Path
from typing import Any

import yaml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
REQUIREMENTS = HERE / "coverage_requirements.yaml"
MARKDOWN_OUT = HERE / "COVERAGE.md"
JSON_OUT = ROOT / "evals" / "out" / "coverage_receipt.json"
LEVELS = ("beginner", "intermediate", "strong")
EXPECTED_VISIBLE_DIR_COUNTS = {
    "evals/students/profiles": 60,
    "evals/students/named": 3,
    "evals/students/cohort150/profiles": 64,
    "evals/students/cohort150/named": 5,
    "evals/students/edge/profiles": 10,
}
EXPECTED_VISIBLE_PROFILE_COUNT = sum(EXPECTED_VISIBLE_DIR_COUNTS.values())


def visible_profile_paths(root: Path = ROOT) -> list[Path]:
    """Return only visible profile YAMLs; hidden and held-out paths are never enumerated."""
    relative_dirs = (
        "evals/students/profiles",
        "evals/students/named",
        "evals/students/cohort150/profiles",
        "evals/students/cohort150/named",
        "evals/students/edge/profiles",
    )
    return [path for rel in relative_dirs
            for path in sorted((root / rel).glob("*.yaml"))]


def load_visible_records(root: Path = ROOT) -> tuple[list[dict[str, Any]], list[str]]:
    records, errors = [], []
    for path in visible_profile_paths(root):
        try:
            raw = path.read_bytes()
            profile = yaml.safe_load(raw) or {}
            if not isinstance(profile, dict):
                raise ValueError("profile YAML must be a mapping")
            records.append({
                "profile_id": str(profile.get("id") or path.stem),
                "profile": profile,
                "relative_path": path.relative_to(root).as_posix(),
                "raw": raw,
            })
        except Exception as exc:  # broken visible input is a failure, never a skip
            errors.append(f"{path.relative_to(root).as_posix()}: {type(exc).__name__}: {exc}")
    return records, errors


def profile_input_errors(records: list[dict[str, Any]], errors: list[str] | None = None) -> list[str]:
    """Validate the frozen published roster and reject malformed or non-synthetic inputs."""
    result = list(errors or [])
    counts = Counter()
    for record in records:
        relative_path = record.get("relative_path")
        if not relative_path:
            result.append(f"profile {record.get('profile_id', '<unknown>')}: missing relative path")
            continue
        parent = Path(relative_path).parent.as_posix()
        counts[parent] += 1
        if parent not in EXPECTED_VISIBLE_DIR_COUNTS:
            result.append(f"unexpected visible profile directory: {parent}")
    for directory, expected in EXPECTED_VISIBLE_DIR_COUNTS.items():
        actual = counts[directory]
        if actual != expected:
            result.append(f"{directory}: expected {expected} visible YAML files, found {actual}")

    ids = [record.get("profile_id") for record in records]
    duplicates = sorted({pid for pid in ids if pid is not None and ids.count(pid) > 1})
    if duplicates:
        result.append(f"duplicate profile IDs: {', '.join(duplicates)}")
    non_synthetic = sorted(str(record.get("profile_id", "<unknown>")) for record in records
                           if record.get("profile", {}).get("synthetic") is not True)
    if non_synthetic:
        result.append(f"profiles not marked synthetic=true: {', '.join(non_synthetic)}")
    return result


def _value(obj: Any) -> Any:
    return obj.get("value") if isinstance(obj, dict) and "value" in obj else obj


def _at(obj: Any, path: str) -> Any:
    cur = obj
    for key in path.split("."):
        if not isinstance(cur, dict):
            return None
        cur = cur.get(key)
    return _value(cur)


def visible_levels(profile: dict) -> set[str]:
    result = set()
    for claim in profile.get("skill_claims", []) or []:
        level = claim.get("level") if isinstance(claim, dict) else None
        if level in {"beginner", "intermediate"}:
            result.add(level)
        elif level == "advanced":
            result.add("strong")
    for diagnostic in profile.get("diagnostic", []) or []:
        if not isinstance(diagnostic, dict) or diagnostic.get("score_pct") is None:
            continue
        level = float(diagnostic["score_pct"]) / 100
        result.add("beginner" if level < 0.35 else "intermediate" if level < 0.70 else "strong")
    return result


def _all_visible_text(profile: dict) -> str:
    pieces = []

    def walk(value: Any, path: tuple[str, ...] = ()) -> None:
        if isinstance(value, dict):
            for key, child in value.items():
                walk(child, path + (str(key),))
        elif isinstance(value, list):
            for child in value:
                walk(child, path)
        elif isinstance(value, str):
            pieces.append(value)

    walk(profile)
    return "\n".join(pieces)


def _has_offer(profile: dict) -> bool:
    return any(re.search(r"(?i)\b(?:offer|admit|internship)\b", str(item.get("what", "")))
               for item in profile.get("outside_evidence", []) or [] if isinstance(item, dict))


def _has_research(profile: dict) -> bool:
    return any(re.search(r"(?i)\b(?:research|paper)\b", str(item.get("what", "")))
               for item in profile.get("outside_evidence", []) or [] if isinstance(item, dict))


def _has_repeat(profile: dict) -> bool:
    for course in profile.get("courses_completed", []) or []:
        if not isinstance(course, dict):
            continue
        attempt = course.get("attempt", course.get("attempts", 1))
        note = str(course.get("note", "")).lower()
        if int(attempt or 1) > 1 or course.get("result") == "passed_on_repeat":
            return True
        if "repeat" in note or "replaces" in note:
            return True
    return False


def _matches(profile: dict, profile_id: str, selector: dict) -> bool:
    kind = selector.get("kind")
    goal = profile.get("goal") or {}
    goal_type = goal.get("type")
    if kind == "profile_id":
        return profile_id == selector.get("profile_id")
    if kind == "persona_anchor":
        return profile_id == selector.get("profile_id")
    if kind == "goal_level":
        return goal_type == selector.get("goal_type") and selector.get("level") in visible_levels(profile)
    if kind == "goal_any":
        return goal_type in set(selector.get("goal_types", []))
    if kind == "appendix":
        case = selector.get("case")
        programme = profile.get("programme") or {}
        if case == "chemical_switcher":
            return "chemical" in str(programme.get("name", "")).lower() and goal_type == "sde"
        if case == "higher_studies":
            return goal_type == "higher_studies"
        if case == "civil_services":
            return goal_type == "civil_services"
        if case == "startup":
            return goal_type == "startup"
        return False
    if kind == "text_regex":
        return bool(re.search(selector["regex"], _all_visible_text(profile)))
    if kind == "field_equals":
        return _at(profile, selector["field"]) == selector.get("value")
    if kind == "offer_low_cgpa":
        cgpa = _at(profile, "cgpa")
        return _has_offer(profile) and isinstance(cgpa, (int, float)) and cgpa < 7.5
    if kind == "research_strong_cgpa_gap":
        cgpa = _at(profile, "cgpa")
        diagnostic_levels = set()
        for item in profile.get("diagnostic", []) or []:
            score = item.get("score_pct") if isinstance(item, dict) else None
            if score is not None:
                value = float(score) / 100
                diagnostic_levels.add("beginner" if value < 0.35 else "intermediate" if value < 0.70 else "strong")
        return (goal_type == "higher_studies" and _has_research(profile)
                and isinstance(cgpa, (int, float)) and cgpa < 7.5 and "strong" in diagnostic_levels)
    if kind == "thin_known_programme":
        programme = profile.get("programme") or {}
        return goal.get("supported") is False and programme.get("in_mvp") is True
    if kind == "cgpa_not_disclosed":
        return _at(profile, "cgpa") is None
    if kind == "current_backlog":
        return bool(profile.get("backlogs"))
    if kind == "repeat_grade":
        return _has_repeat(profile)
    if kind == "language":
        return _at(profile, "preferences.language") == selector.get("value")
    if kind == "goal_fallback":
        return bool(goal.get("fallback"))
    if kind == "goal_history":
        return bool(goal.get("history"))
    if kind == "outside_evidence":
        return bool(profile.get("outside_evidence"))
    if kind == "unsupported_goal":
        return goal.get("supported") is False
    if kind == "video_language_barrier":
        return _at(profile, "preferences.video_language_barrier") is True
    if kind == "zero_hours_profile":
        return _at(profile, "constraints.hours_per_week") == 0
    raise ValueError(f"unknown coverage selector kind: {kind}")


def _external_status(selector: dict, root: Path) -> tuple[str, str | None]:
    kind = selector.get("kind")
    if kind == "external_missing":
        return "GAP", selector.get("note")
    if kind != "external_probe":
        raise ValueError(f"unknown external selector kind: {kind}")
    fixture = root / selector["fixture"]
    if not fixture.is_file():
        return "GAP", f"fixture missing: {selector['fixture']}"
    try:
        data = yaml.safe_load(fixture.read_text(encoding="utf-8")) or {}
        probes = data.get("probes", []) if isinstance(data, dict) else []
        match = next((probe for probe in probes if probe.get("id") == selector.get("probe_id")), None)
        if match and re.search(selector["message_regex"], str(match.get("message", ""))):
            return "ELSEWHERE", f"{selector['fixture']}#{selector['probe_id']}"
    except Exception as exc:
        return "GAP", f"fixture could not be read: {type(exc).__name__}: {exc}"
    return "GAP", f"fixture lacks expected probe {selector.get('probe_id')}"


def compute_coverage(records: list[dict[str, Any]] | None = None, root: Path = ROOT,
                     load_errors: list[str] | None = None) -> dict[str, Any]:
    if records is None:
        records, found_errors = load_visible_records(root)
        load_errors = list(load_errors or []) + found_errors
    else:
        load_errors = list(load_errors or [])
    load_errors = profile_input_errors(records, load_errors)

    try:
        config = yaml.safe_load(REQUIREMENTS.read_text(encoding="utf-8"))
        requirements = config.get("requirements") if isinstance(config, dict) else None
        if not isinstance(requirements, list) or not requirements:
            raise ValueError("requirements must be a non-empty list")
    except Exception as exc:
        load_errors.append(f"{REQUIREMENTS.name}: {type(exc).__name__}: {exc}")
        requirements = []
    requirement_ids = [item.get("id") for item in requirements if isinstance(item, dict)]
    duplicate_requirements = sorted({rid for rid in requirement_ids if requirement_ids.count(rid) > 1})
    if duplicate_requirements:
        load_errors.append(f"duplicate requirement IDs: {', '.join(duplicate_requirements)}")

    results = []
    for requirement in requirements:
        if not isinstance(requirement, dict) or not isinstance(requirement.get("selector"), dict):
            load_errors.append(f"invalid requirement entry: {requirement!r}")
            continue
        selector = requirement["selector"]
        try:
            if selector["kind"].startswith("external_"):
                status, evidence_path = _external_status(selector, root)
                matching_ids = []
                detail = evidence_path
            else:
                matching_ids = sorted(record["profile_id"] for record in records
                                      if _matches(record["profile"], record["profile_id"], selector))
                status = "COVERED" if matching_ids else "GAP"
                evidence_path = None
                detail = None
        except Exception as exc:
            matching_ids, evidence_path = [], None
            status = "GAP"
            detail = f"selector error: {type(exc).__name__}: {exc}"
            load_errors.append(f"requirement {requirement.get('id', '<unknown>')}: {detail}")
        results.append({
            "id": requirement["id"],
            "label": requirement["label"],
            "source": requirement["source"],
            "status": status,
            "count": len(matching_ids),
            "profile_ids": matching_ids,
            "evidence_path": evidence_path,
            "detail": detail,
        })

    file_hashes = []
    combined = hashlib.sha256()
    for record in sorted(records, key=lambda item: item["relative_path"]):
        sha = hashlib.sha256(record["raw"]).hexdigest()
        file_hashes.append({"path": record["relative_path"], "sha256": sha})
        combined.update(f"{record['relative_path']}\t{sha}\n".encode("utf-8"))

    gaps = [item["id"] for item in results if item["status"] == "GAP"]
    status = "PASS" if not gaps and not load_errors else "FAIL"
    synthetic = sum(record["profile"].get("synthetic") is True for record in records)
    return {
        "schema_version": 1,
        "status": status,
        "visible_profile_count": len(records),
        "expected_visible_profile_count": EXPECTED_VISIBLE_PROFILE_COUNT,
        "synthetic_true_count": synthetic,
        "covered_requirement_count": sum(item["status"] == "COVERED" for item in results),
        "elsewhere_requirement_count": sum(item["status"] == "ELSEWHERE" for item in results),
        "gap_requirement_count": len(gaps),
        "gap_requirement_ids": gaps,
        "integrity_errors": load_errors,
        "profile_file_sha256": file_hashes,
        "combined_profile_sha256": combined.hexdigest(),
        "requirements": results,
    }


def render_markdown(receipt: dict[str, Any]) -> str:
    lines = [
        "# Synthetic profile coverage receipt",
        "",
        f"**Status: {receipt['status']}** — {receipt['visible_profile_count']} visible profiles, "
        f"{receipt['synthetic_true_count']} marked synthetic; {receipt['covered_requirement_count']} "
        f"profile-covered requirements, {receipt['elsewhere_requirement_count']} elsewhere, "
        f"{receipt['gap_requirement_count']} GAP.",
        "",
        f"Combined profile-file SHA-256: `{receipt['combined_profile_sha256']}`.",
        "",
        "Coverage uses visible fields only. It reads the four visible v1/cohort150 directories and `edge/profiles/`; it "
        "does not read hidden answer keys or held-out paths. `COVERED` rows list every matching profile ID in the JSON receipt.",
        "",
        "| Requirement | Status | Count | Sample profile IDs / evidence | Source |",
        "| --- | --- | ---: | --- | --- |",
    ]
    for item in receipt["requirements"]:
        refs = item["profile_ids"][:5]
        sample = ", ".join(refs)
        if len(item["profile_ids"]) > 5:
            sample += f", … (+{len(item['profile_ids']) - 5})"
        if item["evidence_path"]:
            sample = item["evidence_path"]
        if item["detail"] and item["status"] == "GAP":
            sample = item["detail"]
        lines.append(f"| {item['label']} (`{item['id']}`) | {item['status']} | {item['count']} | {sample or '—'} | `{item['source']}` |")
    if receipt["integrity_errors"]:
        lines.extend(["", "## Input errors", ""])
        lines.extend(f"- {error}" for error in receipt["integrity_errors"])
    lines.extend([
        "",
        "## Profile file hashes",
        "",
        "The complete path-to-SHA-256 list is in `evals/out/coverage_receipt.json`.",
        "",
    ])
    return "\n".join(lines)


def run(write: bool = True) -> dict[str, Any]:
    receipt = compute_coverage()
    if write:
        JSON_OUT.parent.mkdir(parents=True, exist_ok=True)
        JSON_OUT.write_text(json.dumps(receipt, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        MARKDOWN_OUT.write_text(render_markdown(receipt), encoding="utf-8")
    return {
        "status": receipt["status"],
        "summary": (f"{receipt['visible_profile_count']} visible profiles; "
                    f"{receipt['covered_requirement_count']} covered, "
                    f"{receipt['elsewhere_requirement_count']} elsewhere, "
                    f"{receipt['gap_requirement_count']} GAP"),
        "detail": receipt,
    }


def main() -> None:
    result = run()
    print(f"{result['status']}: {result['summary']}")
    for item in result["detail"]["requirements"]:
        if item["status"] == "GAP":
            print(f"GAP {item['id']}: {item['detail'] or 'no matching visible profile'}")
    if result["status"] != "PASS":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
