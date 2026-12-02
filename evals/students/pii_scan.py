"""Scan the published visible synthetic profile set for personal identifiers."""
from __future__ import annotations

import re
import sys
from pathlib import Path
from typing import Any

import yaml

HERE = Path(__file__).resolve().parent
ROOT_PATH = HERE.parents[1]
sys.dont_write_bytecode = True
if str(ROOT_PATH) not in sys.path:
    sys.path.insert(0, str(ROOT_PATH))

from evals.students.coverage import ROOT, load_visible_records, profile_input_errors

EMAIL_RE = re.compile(r"(?i)\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b")
ROLL_RE = re.compile(r"(?i)\b(?:\d{2,4}[A-Z]{2,4}\d{2,4}|[A-Z]{2,4}\d{2,4}[A-Z]{2,4}\d{2,4})\b")
INSTITUTE_RE = re.compile(
    r"(?i)\b(?:Indian Institute of Technology|National Institute of Technology|"
    r"International Institute of Information Technology|Birla Institute of Technology and Science|"
    r"IIT\s+[A-Z][A-Za-z.-]+|NIT\s+[A-Z][A-Za-z.-]+|IIIT\s+[A-Z][A-Za-z.-]+|BITS\s+Pilani)\b"
)
PERSONAL_PATH_RE = re.compile(r"(?i)(?:/(?:Users|home|private/tmp|tmp)/[^\s\"'<>]+)")
REPO_PATH_RE = re.compile(r"(?i)\b(?:evals|docs|app|kb|experiments)/(?:[\w{}.-]+/)*[\w{}.-]+(?:\.[A-Za-z0-9]+)?\b")
NAME_KEYS = {"name", "full_name", "student_name", "first_name", "last_name", "email", "email_address"}
EMPTY_NAME_VALUES = {None, "", "unknown", "student", "synthetic"}


def _walk(value: Any, path: tuple[str, ...] = ()):
    if isinstance(value, dict):
        for key, child in value.items():
            child_path = path + (str(key),)
            yield child_path, child
            yield from _walk(child, child_path)
    elif isinstance(value, list):
        for index, child in enumerate(value):
            yield from _walk(child, path + (str(index),))


def scan(root: Path = ROOT) -> dict[str, Any]:
    records, errors = load_visible_records(root)
    errors = profile_input_errors(records, errors)
    counts = {
        "person_name_or_contact_field_files": 0,
        "email_regex_files": 0,
        "roll_number_regex_files": 0,
        "institute_name_regex_files": 0,
        "personal_file_path_regex_files": 0,
        "repository_path_regex_files": 0,
    }
    for record in records:
        profile = record["profile"]
        raw = record["raw"].decode("utf-8", errors="replace")
        name_hits = [
            value for path, value in _walk(profile)
            if path[-1].lower() in NAME_KEYS
            and not (len(path) >= 2 and path[-2].lower() == "programme" and path[-1].lower() == "name")
            and value not in EMPTY_NAME_VALUES
        ]
        if name_hits:
            counts["person_name_or_contact_field_files"] += 1
        if EMAIL_RE.search(raw):
            counts["email_regex_files"] += 1
        if ROLL_RE.search(raw):
            counts["roll_number_regex_files"] += 1
        if INSTITUTE_RE.search(raw):
            counts["institute_name_regex_files"] += 1

        # catalogue_ref is a deliberate synthetic data-source reference in the
        # existing schema, not student prose or a personal filesystem path.
        text_values = [str(value) for path, value in _walk(profile)
                       if isinstance(value, str) and path[-1] != "catalogue_ref"]
        joined = "\n".join(text_values)
        if PERSONAL_PATH_RE.search(joined):
            counts["personal_file_path_regex_files"] += 1
        if REPO_PATH_RE.search(joined):
            counts["repository_path_regex_files"] += 1

    total_hits = sum(counts.values())
    status = "PASS" if not errors and total_hits == 0 else "FAIL"
    return {
        "status": status,
        "profile_count": len(records),
        "synthetic_true_count": sum(record["profile"].get("synthetic") is True for record in records),
        "hits_by_rule": counts,
        "hit_file_count_by_rule": counts,
        "total_rule_file_hits": total_hits,
        "load_errors": errors,
        "patterns": {
            "email": EMAIL_RE.pattern,
            "roll_number": ROLL_RE.pattern,
            "institute_name": INSTITUTE_RE.pattern,
            "personal_file_path": PERSONAL_PATH_RE.pattern,
            "repository_path": REPO_PATH_RE.pattern,
            "person_contact_keys": sorted(NAME_KEYS),
        },
        "scope_note": "Visible profile YAMLs only; canonical catalogue_ref source locators are exempt from path scanning.",
    }


def run() -> dict[str, Any]:
    result = scan()
    return {
        "status": result["status"],
        "summary": (f"{result['profile_count']} visible profiles; "
                    f"{result['total_rule_file_hits']} rule/file hits"),
        "detail": result,
    }


def main() -> None:
    result = run()
    print(f"{result['status']}: {result['summary']}")
    for rule, count in result["detail"]["hits_by_rule"].items():
        if count:
            print(f"{rule}: {count}")
    if result["detail"]["load_errors"]:
        for error in result["detail"]["load_errors"]:
            print(f"ERROR: {error}")
    if result["status"] != "PASS":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
