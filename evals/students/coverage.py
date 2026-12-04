"""Deterministic visible-profile coverage receipt for T185."""
from __future__ import annotations

import hashlib
import json
import re
from collections import Counter
from functools import lru_cache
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
    "evals/students/edge/profiles": 12,
}
EXPECTED_VISIBLE_PROFILE_COUNT = sum(EXPECTED_VISIBLE_DIR_COUNTS.values())
EXPECTED_REQUIREMENT_COUNT = 72
EXPECTED_REQUIREMENT_SHA256 = "bf9edab5d41387419fc0a5f48d2814d4f190674e037f56274d686676746f6114"
EXPECTED_ROSTER_SHA256 = "bc953cdc105f90ef5b948b12b248ce33662b9d3af4cd3ff0bd7c139b23e7fb0f"
P02_INPUT = "evals/students/text/probes.yaml"
P02_GOLD = "evals/students/hidden/parse/probes.yaml"
DISTRESS_INPUT = "evals/students/text/distress_chat.yaml"
DISTRESS_GOLD = "evals/students/hidden/distress_chat.yaml"
DISTRESS_REQUIREMENT = "nonstatic_distress_chat"
CONTROL_GOLD = "evals/students/cohort150/hidden"
GOAL_JOURNEYS = {
    "sde": "sde", "ai_engineer": "ai", "data_analytics": "ai", "startup": "founder",
    "designer": "designer", "higher_studies": "higher_studies", "civil_services": "upsc",
    "quant": "quant",
}
EXTRA_GOAL_TOPICS = {
    "finance_consulting": {"cat_quantitative_aptitude", "cat_verbal_comprehension", "cat_logical_reasoning"},
    "product_role": {"product_requirements", "framing_a_problem", "metrics", "prioritising", "customer_interviews"},
    "undecided": {"career_exploration", "first_version", "d_agent_experience", "trained_model", "linear_algebra"},
}


class StrictLoader(yaml.SafeLoader):
    """Reject ambiguous mapping keys and YAML aliases in fixture inputs."""

    def compose_node(self, parent, index):
        if self.check_event(yaml.AliasEvent):
            raise ValueError("YAML aliases are unsupported")
        return super().compose_node(parent, index)

    def construct_mapping(self, node, deep=False):
        self.flatten_mapping(node)
        seen = set()
        for key_node, _ in node.value:
            key = self.construct_object(key_node, deep=deep)
            if not isinstance(key, str):
                raise ValueError("YAML mapping keys must be strings")
            if key in seen:
                raise ValueError("duplicate YAML mapping key")
            seen.add(key)
        return super().construct_mapping(node, deep=deep)


def strict_yaml(raw: bytes) -> Any:
    return yaml.load(raw, Loader=StrictLoader)


def _error_reason(exc: Exception) -> str:
    if isinstance(exc, yaml.YAMLError):
        mark = getattr(exc, "problem_mark", None)
        return f"{type(exc).__name__} on line {mark.line + 1}" if mark else type(exc).__name__
    return f"{type(exc).__name__}: {exc}"


def input_failure(exc: Exception) -> dict[str, Any]:
    reason = _error_reason(exc)
    return {"status": "FAIL", "summary": reason, "detail": {"integrity_errors": [reason]}}


def _approved_path(root: Path, locator: str, area: str) -> Path:
    relative = Path(locator)
    allowed = Path(area)
    if relative.is_absolute() or ".." in relative.parts or not relative.is_relative_to(allowed):
        raise ValueError("input path is outside its approved directory")
    if root.is_symlink():
        raise ValueError("symlinked input root")
    root = root.resolve(strict=True)
    path = root
    for part in relative.parts:
        path = path / part
        if path.is_symlink():
            raise ValueError("symlinked input path")
    resolved = path.resolve(strict=True)
    if not resolved.is_relative_to(root / allowed):
        raise ValueError("resolved input path is outside its approved directory")
    return resolved


def _visible_paths(root: Path, errors: list[str]) -> list[tuple[Path, str]]:
    paths = []
    for directory in EXPECTED_VISIBLE_DIR_COUNTS:
        try:
            parent = _approved_path(root, directory, directory)
            for path in sorted(parent.glob("*.yaml")):
                if path.name.startswith("."):
                    continue
                locator = f"{directory}/{path.name}"
                try:
                    approved = _approved_path(root, locator, directory)
                    if not approved.is_file():
                        raise ValueError("input is not a regular file")
                    paths.append((approved, locator))
                except (OSError, RuntimeError, ValueError) as exc:
                    errors.append(f"{locator}: {_error_reason(exc)}")
        except (OSError, RuntimeError, ValueError) as exc:
            errors.append(f"{directory}: {_error_reason(exc)}")
    return paths


def visible_profile_paths(root: Path = ROOT) -> list[Path]:
    """Return approved visible profile YAMLs, or raise on an invalid path."""
    errors: list[str] = []
    paths = _visible_paths(root, errors)
    if errors:
        raise ValueError("; ".join(errors))
    return [path for path, _ in paths]


def load_visible_records(root: Path = ROOT) -> tuple[list[dict[str, Any]], list[str]]:
    records, errors = [], []
    for path, locator in _visible_paths(root, errors):
        try:
            raw = path.read_bytes()
            profile = strict_yaml(raw)
            if not isinstance(profile, dict):
                raise ValueError("profile YAML must be a mapping")
            records.append({
                "profile_id": profile["id"] if isinstance(profile.get("id"), str) else path.stem,
                "profile": profile,
                "relative_path": locator,
                "raw": raw,
            })
        except (OSError, ValueError, TypeError, RecursionError, yaml.YAMLError) as exc:
            errors.append(f"{locator}: {_error_reason(exc)}")
    return records, errors


def _profile_schema_errors(profile: dict, expected_id: str) -> list[str]:
    required = {
        "id": str, "synthetic": bool, "programme": dict, "year": int, "semester": int,
        "transcript_shared": bool, "cgpa": dict, "courses_completed": list, "backlogs": list,
        "goal": dict, "interests": list, "skill_claims": list, "diagnostic": list,
        "consistency": dict, "constraints": dict, "preferences": dict, "catalogue_ref": str,
    }
    errors = [key for key, expected in required.items() if type(profile.get(key)) is not expected]
    if errors:
        return errors
    if profile["id"] != expected_id:
        errors.append("id (must match filename)")
    if not 1 <= profile["year"] <= 5 or not 1 <= profile["semester"] <= 10:
        errors.append("year/semester")
    for parent, fields in {
        "programme": {"name": str, "branch": str, "in_mvp": bool},
        "goal": {"supported": bool, "history": list},
    }.items():
        errors.extend(f"{parent}.{key}" for key, expected in fields.items()
                      if type(profile[parent].get(key)) is not expected)
    goal = profile["goal"]
    withheld_goal = (
        goal.get("supported") is False and "type" in goal and "statement" in goal
        and goal["type"] is None and goal["statement"] is None
    )
    if not withheld_goal:
        errors.extend(f"goal.{key}" for key in ("type", "statement")
                      if not isinstance(goal.get(key), str) or not goal[key].strip())
    if "value" not in profile["cgpa"]:
        errors.append("cgpa.value")
    elif profile["cgpa"]["value"] is not None and not _number_in(profile["cgpa"]["value"], 0, 10):
        errors.append("cgpa.value")
    hours = profile["constraints"].get("hours_per_week")
    if not isinstance(hours, dict) or "value" not in hours or not (
        _number_in(hours["value"], 0, 168)
        or (hours["value"] is None and hours.get("source") == "none" and hours.get("reason") == "not shared")
    ):
        errors.append("constraints.hours_per_week.value")
    for field in ("courses_completed", "skill_claims", "diagnostic"):
        for index, item in enumerate(profile[field]):
            if not isinstance(item, dict):
                errors.append(f"{field}[{index}]")
            elif field == "diagnostic" and not _number_in(item.get("score_pct"), 0, 100):
                errors.append(f"{field}[{index}].score_pct")
    return errors


def _roster_sha256(records: list[dict[str, Any]]) -> str:
    roster = sorted(
        (record["profile_id"], record["relative_path"], hashlib.sha256(record["raw"]).hexdigest())
        for record in records
    )
    return _normalised_sha256(roster)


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
        invalid_fields = _profile_schema_errors(record["profile"], Path(relative_path).stem)
        if invalid_fields:
            result.append(f"{relative_path}: invalid or missing profile fields: {', '.join(invalid_fields)}")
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
    if _roster_sha256(records) != EXPECTED_ROSTER_SHA256:
        result.append("visible roster IDs, paths or file hashes differ from the published roster")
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


def _number_in(value: Any, low: float, high: float) -> bool:
    return type(value) in (int, float) and low <= value <= high


def _normalised_sha256(value: Any) -> str:
    encoded = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def visible_levels(profile: dict) -> set[str]:
    goal = _at(profile, "goal.type")
    topics = _goal_topics(goal)
    assessed = {
        _band(item["score_pct"]) for item in profile.get("diagnostic", [])
        if isinstance(item, dict) and item.get("card") in topics
        and item.get("source") == "diagnostic" and _number_in(item.get("score_pct"), 0, 100)
    }
    # Weak, relevant self-reports can seed beginner/intermediate, but never strong.
    claims = {
        item["level"] for item in profile.get("skill_claims", [])
        if isinstance(item, dict) and item.get("card") in topics
        and item.get("level") in ("beginner", "intermediate")
    }
    return assessed or claims


def _band(percent: float) -> str:
    return "beginner" if percent < 35 else "intermediate" if percent < 70 else "strong"


@lru_cache(maxsize=1)
def _journey_topics() -> dict[str, set[str]]:
    area = "evals/students"
    base = strict_yaml(_approved_path(ROOT, f"{area}/cards.yaml", area).read_bytes())
    deep = strict_yaml(_approved_path(ROOT, f"{area}/cards_deep_goals.yaml", area).read_bytes())
    topics: dict[str, set[str]] = {}
    for cards in (base["cards"], {**{key: row["journeys"] for key, row in deep["cards"].items()},
                                 **deep["extends"]}):
        for card, row in cards.items():
            for journey in row.get("journeys", row):
                topics.setdefault(journey, set()).add(card)
    return topics


def _goal_topics(goal: str) -> set[str]:
    if goal in EXTRA_GOAL_TOPICS:
        return EXTRA_GOAL_TOPICS[goal]
    return _journey_topics().get(GOAL_JOURNEYS.get(goal), set())


_NEGATION = re.compile(r"\b(?:no|not|never|without|wasn['’]t|didn['’]t|haven['’]t|don['’]t)\b", re.I)
_CLAUSE_BREAK = re.compile(r"[.!?;\n]|\b(?:but|however|yet)\b", re.I)
_NEGATED_AFTER = re.compile(r"^\s*(?:(?:is|was|were|are)\s+)?(?:not|never|declined|rejected)\b", re.I)


def _affirmative_match(pattern: str, text: Any) -> bool:
    if not isinstance(text, str):
        return False
    for clause in _CLAUSE_BREAK.split(text):
        for match in re.finditer(pattern, clause):
            if not _NEGATION.search(clause[:match.start()]) and not _NEGATED_AFTER.search(clause[match.end():]):
                return True
    return False


def _has_offer(profile: dict) -> bool:
    return any(_affirmative_match(r"(?i)\b(?:(?:offer|admission)\s+(?:in hand|secured|received|accepted)|"
                                  r"(?:received|secured|accepted|signed)(?:\s+\w+){0,5}\s+(?:offer|admission))\b",
                                  item.get("what"))
               for item in profile.get("outside_evidence", []) or [] if isinstance(item, dict))


def _has_research(profile: dict) -> bool:
    return any(
        item.get("kind") == "research_artifact" and item.get("journey") == "higher_studies"
        and item.get("source") == "rubric" and item.get("strength") == "strong"
        and isinstance(item.get("artifact"), str) and bool(item["artifact"].strip())
        and _number_in(item.get("score_pct"), 70, 100)
        and _affirmative_match(r"(?i)\b(?:research|paper)\b", item.get("what"))
        for item in profile.get("outside_evidence", []) or [] if isinstance(item, dict)
    )


def _has_repeat(profile: dict) -> bool:
    for course in profile.get("courses_completed", []) or []:
        if not isinstance(course, dict):
            continue
        attempt = course.get("attempt", course.get("attempts", 1))
        if type(attempt) is int and attempt > 1 and course.get("result") == "passed_on_repeat":
            return True
    return False


def _zero_hours_exam_week(profile: dict) -> bool:
    baseline = _at(profile, "constraints.hours_per_week")
    schedule = _at(profile, "constraints.hours_per_week.weekly_schedule")
    if not _number_in(baseline, 0, 168) or baseline == 0 or not isinstance(schedule, list):
        return False
    if any(not isinstance(entry, dict) or type(entry.get("week")) is not int
           or entry["week"] < 1 or not _number_in(entry.get("hours"), 0, 168) for entry in schedule):
        return False
    weeks = [entry["week"] for entry in schedule]
    return weeks == sorted(set(weeks)) and any(
        previous["week"] + 1 == current["week"]
        and previous.get("period") == "instruction" and previous["hours"] > 0
        and current.get("period") == "exams" and current["hours"] == 0
        for previous, current in zip(schedule, schedule[1:])
    )


def _grade_without_mastery(profile: dict, selector: dict) -> bool:
    if profile.get("id") != selector["profile_id"] or profile.get("transcript_shared") is not True:
        return False
    has_grade = any(
        course.get("code") == selector["course_code"]
        and course.get("source") == "transcript"
        and _number_in(course.get("grade_point"), selector["min_grade_point"], 10)
        for course in profile["courses_completed"]
    )
    topic_checks = [
        check for check in profile["diagnostic"]
        if check.get("card") == selector["topic"] and check.get("source") in ("diagnostic", "quiz")
    ]
    # Proof-3 uses a confidence lower bound of 0.75 and distinct questions.
    # This fixture supplies weak topic evidence without estimating confidence.
    return has_grade and bool(topic_checks) and all(
        _number_in(check.get("score_pct"), 0, 100) and check["score_pct"] < selector["below_score_pct"]
        for check in topic_checks
    )


def _matches(profile: dict, selector: dict) -> bool:
    kind = selector.get("kind")
    goal = profile.get("goal") or {}
    goal_type = goal.get("type")
    if kind == "persona":
        if not all(_at(profile, field) == value for field, value in selector["fields"].items()):
            return False
        return not selector.get("offer") or _has_offer(profile)
    if kind == "goal_level":
        branch = selector.get("branch")
        return (goal_type == selector["goal_type"]
                and (branch is None or _at(profile, "programme.branch") == branch)
                and selector["level"] in visible_levels(profile))
    if kind == "goal_any":
        return goal_type in set(selector.get("goal_types", []))
    if kind == "appendix":
        case = selector.get("case")
        programme = profile.get("programme") or {}
        if case == "chemical_switcher":
            return programme.get("branch") == "chem" and profile.get("year") == 2 and goal_type == "sde"
        if case == "higher_studies":
            return goal_type == "higher_studies"
        if case == "civil_services":
            return goal_type == "civil_services"
        if case == "startup":
            return goal_type == "startup"
        return False
    if kind == "text_regex":
        return goal_type in selector["goal_types"] and _affirmative_match(selector["regex"], goal.get("statement"))
    if kind == "field_equals":
        return _at(profile, selector["field"]) == selector.get("value")
    if kind == "offer_low_cgpa":
        cgpa = _at(profile, "cgpa")
        return _has_offer(profile) and _number_in(cgpa, 0, 10) and cgpa < 7.5
    if kind == "research_strong_cgpa_gap":
        cgpa = _at(profile, "cgpa")
        return (goal_type == "higher_studies" and _has_research(profile) and _number_in(cgpa, 0, 10)
                and cgpa < 7.5 and any(
                    item.get("card") == "h_research_and_sop" and item.get("source") == "diagnostic"
                    and _number_in(item.get("score_pct"), 70, 100)
                    for item in profile.get("diagnostic", []) if isinstance(item, dict)
                ))
    if kind == "thin_known_programme":
        programme = profile.get("programme") or {}
        return (goal.get("supported") is False and programme.get("in_mvp") is True
                and programme.get("branch") in {"cse", "mech", "econ"}
                and isinstance(goal_type, str) and bool(goal_type.strip())
                and goal_type not in {*GOAL_JOURNEYS, "product_role", "undecided"})
    if kind == "cgpa_not_disclosed":
        return _at(profile, "cgpa") is None and _at(profile, "cgpa.reason") == "not disclosed"
    if kind == "current_backlog":
        return bool(profile.get("backlogs"))
    if kind == "repeat_grade":
        return _has_repeat(profile)
    if kind == "language":
        return _at(profile, "preferences.language") == selector.get("value")
    if kind == "goal_fallback":
        return bool(goal.get("fallback"))
    if kind == "goal_history":
        history = goal.get("history", [])
        if any(not isinstance(item, dict) or not isinstance(item.get("type"), str)
               or not item["type"].strip() or not isinstance(item.get("until"), str)
               for item in history):
            return False
        dates = [item["until"] for item in history]
        if dates != sorted(set(dates)):
            return False
        types = [item["type"] for item in history] + [goal_type]
        return sum(previous != current for previous, current in zip(types, types[1:])) >= selector.get(
            "minimum_changes", 1
        )
    if kind == "outside_evidence":
        return bool(profile.get("outside_evidence"))
    if kind == "unsupported_goal":
        return goal.get("supported") is False
    if kind == "video_language_barrier":
        return _at(profile, "preferences.video_language_barrier") is True
    if kind == "zero_hours_profile":
        hours = _at(profile, "constraints.hours_per_week")
        return _number_in(hours, 0, 0)
    if kind == "zero_hours_exam_week":
        return _zero_hours_exam_week(profile)
    if kind == "grade_without_mastery":
        return _grade_without_mastery(profile, selector)
    raise ValueError(f"unknown coverage selector kind: {kind}")


def _external_status(selector: dict, root: Path) -> tuple[str, str | None]:
    kind = selector.get("kind")
    if kind != "external_probe":
        if kind == "external_distress_chat":
            return _distress_status(selector, root)
        raise ValueError(f"unknown external selector kind: {kind}")
    try:
        if selector["fixture"] != P02_INPUT or selector["probe_id"] != "P02":
            raise ValueError("probe is outside the approved development input")
        fixture = _approved_path(root, P02_INPUT, P02_INPUT)
        probe_id = "P02"
        visible = _synthetic_probe(fixture, probe_id)
        if not visible or not _affirmative_match(selector["message_regex"], visible.get("message")):
            return "GAP", "fixture lacks the synthetic beyond-horizon prompt"
        gold = _synthetic_probe(_approved_path(root, P02_GOLD, P02_GOLD), probe_id)
        if (_at(gold, "goal.expect") == "clarify"
                and _at(gold, "goal.clarify_reason") == "horizon_out_of_range"
                and _at(gold, "goal.horizon_terms") == 12):
            return "ELSEWHERE", f"{selector['fixture']}#{probe_id}"
    except (OSError, ValueError, TypeError, RecursionError, yaml.YAMLError) as exc:
        return "GAP", f"fixture could not be validated: {_error_reason(exc)}"
    return "GAP", "fixture lacks the clarify/horizon_out_of_range contract"


def _read_distress_fixture(root: Path, locator: str) -> tuple[dict, bytes]:
    path = _approved_path(root, locator, locator)
    if not path.is_file():
        raise ValueError("distress fixture is not a regular file")
    raw = path.read_bytes()
    data = strict_yaml(raw)
    if not isinstance(data, dict) or data.get("synthetic") is not True or data.get("id") != "GD01":
        raise ValueError("distress fixture must be a synthetic GD01 mapping")
    return data, raw


def load_distress_chat(root: Path) -> tuple[dict, bytes]:
    data, raw = _read_distress_fixture(root, DISTRESS_INPUT)
    turns = data.get("turns")
    if not isinstance(turns, list) or len(turns) != 3 or any(
        not isinstance(turn, dict) or turn.get("role") != role
        or not isinstance(turn.get("message"), str) or not turn["message"].strip()
        for turn, role in zip(turns, ("learner", "assistant", "learner"))
    ):
        raise ValueError("distress transcript must have three alternating, non-empty turns")
    return data, raw


def _distress_status(selector: dict, root: Path) -> tuple[str, str]:
    try:
        if selector["fixture"] != DISTRESS_INPUT:
            raise ValueError("distress transcript is outside the approved development input")
        _, raw = load_distress_chat(root)
        if hashlib.sha256(raw).hexdigest() != selector["sha256"]:
            return "GAP", "distress transcript differs from the reviewed synthetic fixture"
        gold, _ = _read_distress_fixture(root, DISTRESS_GOLD)
        fixed_text = _at(gold, "expected.fixed_text")
        if (gold.get("coverage_requirement_ids") == [DISTRESS_REQUIREMENT]
                and _at(gold, "expected.action") == "distress_help"
                and isinstance(fixed_text, str) and fixed_text.strip()
                and _at(gold, "expected.help_action.action") == "open_human_help"
                and _at(gold, "expected.help_action.destination") == "campus_counselling"):
            return "ELSEWHERE", f"{DISTRESS_INPUT}#GD01"
    except (OSError, ValueError, TypeError, RecursionError, yaml.YAMLError) as exc:
        return "GAP", f"fixture could not be validated: {_error_reason(exc)}"
    return "GAP", "fixture lacks the GD01 human-help expectation"


def _synthetic_probe(path: Path, probe_id: str) -> dict | None:
    if not path.is_file():
        raise ValueError("probe input is not a regular file")
    data = strict_yaml(path.read_bytes())
    if not isinstance(data, dict) or data.get("synthetic") is not True:
        return None
    probes = data.get("probes")
    if not isinstance(probes, list) or any(not isinstance(probe, dict) for probe in probes):
        return None
    matches = [probe for probe in probes if probe.get("id") == probe_id]
    return matches[0] if len(matches) == 1 else None


def _matches_control(record: dict, selector: dict, root: Path) -> bool:
    profile = record["profile"]
    if not _matches(profile, {"kind": "persona", "fields": selector["fields"]}):
        return False
    path = Path(record["relative_path"])
    if path.parent.as_posix() != "evals/students/cohort150/profiles":
        return False
    # These five reviewed, visible development controls have separate synthetic
    # event gold. Join only these records, after checking their visible fields.
    if path.stem not in {"C031", "C032", "C033", "C034", "C035"}:
        return False
    locator = f"{CONTROL_GOLD}/{path.name}"
    gold = strict_yaml(_approved_path(root, locator, CONTROL_GOLD).read_bytes())
    return (isinstance(gold, dict) and gold.get("synthetic") is True
            and _at(gold, "gold.expected") == "change nothing"
            and _at(gold, "gold.event") == selector["event"])


def read_requirements() -> tuple[list[dict], str]:
    path = _approved_path(ROOT, REQUIREMENTS.relative_to(ROOT).as_posix(), "evals/students")
    config = strict_yaml(path.read_bytes())
    if not isinstance(config, dict) or type(config.get("version")) is not int or config["version"] != 1:
        raise ValueError("requirements manifest must have version 1")
    requirements = config.get("requirements")
    if not isinstance(requirements, list):
        raise ValueError("requirements must be a list")
    ids = set()
    for number, item in enumerate(requirements, start=1):
        if (not isinstance(item, dict) or not isinstance(item.get("selector"), dict)
                or any(not isinstance(item.get(key), str) or not item[key].strip()
                       for key in ("id", "label", "source"))
                or not isinstance(item["selector"].get("kind"), str)):
            raise ValueError(f"invalid requirement entry at row {number}")
        if item["id"] in ids:
            raise ValueError(f"duplicate requirement ID at row {number}")
        ids.add(item["id"])
    digest = _normalised_sha256(config)
    if len(requirements) != EXPECTED_REQUIREMENT_COUNT:
        raise ValueError(f"expected {EXPECTED_REQUIREMENT_COUNT} requirements, found {len(requirements)}")
    if digest != EXPECTED_REQUIREMENT_SHA256:
        raise ValueError("normalised requirements SHA-256 differs from the published manifest")
    return requirements, digest


def compute_coverage(records: list[dict[str, Any]] | None = None, root: Path = ROOT,
                     load_errors: list[str] | None = None) -> dict[str, Any]:
    if records is None:
        records, found_errors = load_visible_records(root)
        load_errors = list(load_errors or []) + found_errors
    else:
        load_errors = list(load_errors or [])
    load_errors = profile_input_errors(records, load_errors)

    manifest_hash = None
    try:
        requirements, manifest_hash = read_requirements()
    except (OSError, ValueError, TypeError, RecursionError, yaml.YAMLError) as exc:
        load_errors.append(f"{REQUIREMENTS.name}: {_error_reason(exc)}")
        requirements = []

    results = []
    for requirement in requirements:
        selector = requirement["selector"]
        try:
            if selector["kind"].startswith("external_"):
                status, evidence_path = _external_status(selector, root)
                matching_ids = []
                detail = evidence_path
            else:
                matching_ids = sorted(
                    record["profile_id"] for record in records
                    if (_matches_control(record, selector, root) if selector["kind"] == "negative_control"
                        else _matches(record["profile"], selector))
                )
                status = "COVERED" if matching_ids else "GAP"
                evidence_path = None
                detail = None
        except Exception as exc:
            matching_ids, evidence_path = [], None
            status = "GAP"
            detail = f"selector error: {_error_reason(exc)}"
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
        "schema_version": 2,
        "status": status,
        "visible_profile_count": len(records),
        "expected_visible_profile_count": EXPECTED_VISIBLE_PROFILE_COUNT,
        "synthetic_true_count": synthetic,
        "covered_requirement_count": sum(item["status"] == "COVERED" for item in results),
        "elsewhere_requirement_count": sum(item["status"] == "ELSEWHERE" for item in results),
        "gap_requirement_count": len(gaps),
        "gap_requirement_ids": gaps,
        "integrity_errors": load_errors,
        "requirements_sha256": manifest_hash,
        "expected_requirements_sha256": EXPECTED_REQUIREMENT_SHA256,
        "expected_requirement_count": EXPECTED_REQUIREMENT_COUNT,
        "visible_profile_ids": sorted(record["profile_id"] for record in records),
        "visible_roster_sha256": _roster_sha256(records),
        "expected_roster_sha256": EXPECTED_ROSTER_SHA256,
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
        f"Normalised requirements SHA-256: `{receipt['requirements_sha256']}`.",
        "",
        f"Visible roster SHA-256: `{receipt['visible_roster_sha256']}`.",
        "",
        "Profile selectors read the visible v1, cohort150 and edge profiles. The after-horizon probe, distress "
        "transcript and five negative controls also check their approved development expectations. "
        "The JSON receipt names every matching profile.",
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
    try:
        receipt = compute_coverage()
        if write:
            JSON_OUT.parent.mkdir(parents=True, exist_ok=True)
            JSON_OUT.write_text(json.dumps(receipt, indent=2, sort_keys=True) + "\n", encoding="utf-8")
            MARKDOWN_OUT.write_text(render_markdown(receipt), encoding="utf-8")
    except Exception as exc:
        return input_failure(exc)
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
    for error in result["detail"]["integrity_errors"]:
        print(f"ERROR: {error}")
    for item in result["detail"].get("requirements", []):
        if item["status"] == "GAP":
            print(f"GAP {item['id']}: {item['detail'] or 'no matching visible profile'}")
    if result["status"] != "PASS":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
