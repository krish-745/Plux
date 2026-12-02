"""Scan the published synthetic profiles and distress transcript for personal identifiers."""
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

from evals.students.coverage import (
    DISTRESS_INPUT,
    ROOT,
    _error_reason,
    input_failure,
    load_distress_chat,
    load_visible_records,
    profile_input_errors,
)

EMAIL_RE = re.compile(r"(?i)\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b")
ROLL_RE = re.compile(r"(?i)\b(?:\d{2,4}[A-Z]{2,4}\d{2,4}|[A-Z]{2,4}\d{2,4}[A-Z]{2,4}\d{2,4})\b")
INSTITUTE_RE = re.compile(
    r"(?i)\b(?:Indian Institute of Technology|National Institute of Technology|"
    r"International Institute of Information Technology|Birla Institute of Technology and Science|"
    r"IIT\s+[A-Z][A-Za-z.-]+|NIT\s+[A-Z][A-Za-z.-]+|IIIT\s+[A-Z][A-Za-z.-]+|BITS\s+Pilani)\b"
)
INSTITUTE_NAME_RE = re.compile(
    r"\b(?:[A-Z][\w.'’-]+\s+){1,5}(?i:university|college|institute)\b|"
    r"\b(?i:university|college|institute)\s+of\s+[A-Z][\w.'’-]+\b"
)
PERSONAL_PATH_RE = re.compile(r"(?i)(?:/(?:Users|home|private/tmp|tmp)/|~[/\\]|[A-Z]:[\\/]Users[\\/])[^\s\"'<>]+")
REPO_PATH_RE = re.compile(r"(?i)\b(?:evals|docs|app|kb|experiments)/(?:[\w{}.-]+/)*[\w{}.-]+(?:\.[A-Za-z0-9]+)?\b")
NAME_KEYS = {"name", "full_name", "student_name", "first_name", "last_name"}
IDENTIFIER_KEYS = {"email", "email_address", "roll_number"}
INSTITUTE_KEYS = {"institute", "institute_name", "college", "college_name", "university", "university_name"}
EMPTY_NAME_VALUES = {None, "", "unknown", "student", "synthetic"}
GENERATOR_NAMES: frozenset[str] = frozenset()  # The profile generators emit IDs and no personal names.
CATALOGUE_REF = "origin/wbs/4.1-skill-graph@3e7320e kg/cs/{common,cse}/courses (aliases)"
CATALOGUE_REFS = {CATALOGUE_REF, CATALOGUE_REF + "; deep-goal cards: evals/students/cards_deep_goals.yaml"}
NAME_TOKEN = r"[A-Z][^\W\d_]+(?:[-'’][A-Za-z]+)?"
PERSON_NAME = rf"{NAME_TOKEN}(?:[ \t]+{NAME_TOKEN}){{1,3}}"
PERSON_IN_PROSE_RE = re.compile(
    rf"\b(?i:study partner|roommate|student name|full name|name is|named|"
    rf"met with|worked with|i am|i'm|my friend)\s*[:=]?\s*(?P<name>{PERSON_NAME})\b"
)
STANDALONE_NAME_RE = re.compile(PERSON_NAME)
FREE_TEXT_KEYS = {"audit_note", "bio", "comment", "description", "display_name", "message", "note", "statement", "what"}


def _walk(value: Any, path: tuple[str, ...] = ()):
    if isinstance(value, dict):
        for key, child in value.items():
            child_path = path + (str(key),)
            yield child_path, child
            yield from _walk(child, child_path)
    elif isinstance(value, list):
        for index, child in enumerate(value):
            yield from _walk(child, path + (str(index),))


def _name_field_hit(path: tuple[str, ...], value: Any) -> bool:
    if path == ("programme", "name"):
        return False
    key = path[-1].casefold()
    if key in IDENTIFIER_KEYS | INSTITUTE_KEYS:
        return value is not None and (not isinstance(value, str) or bool(value.strip()))
    if key in NAME_KEYS:
        return value is not None and (
            not isinstance(value, str)
            or (value.strip().casefold() not in EMPTY_NAME_VALUES and value.strip() not in GENERATOR_NAMES)
        )
    return False


def _prose_name_hit(text: str, key: str) -> bool:
    if any(match["name"] not in GENERATOR_NAMES for match in PERSON_IN_PROSE_RE.finditer(text)):
        return True
    return (key in FREE_TEXT_KEYS and text not in GENERATOR_NAMES
            and STANDALONE_NAME_RE.fullmatch(text) is not None)


def scan(root: Path = ROOT) -> dict[str, Any]:
    records, errors = load_visible_records(root)
    errors = profile_input_errors(records, errors)
    documents = [(record["profile"], record["raw"]) for record in records]
    transcript_count = 0
    try:
        documents.append(load_distress_chat(root))
        transcript_count = 1
    except (OSError, ValueError, TypeError, RecursionError, yaml.YAMLError) as exc:
        errors.append(f"{DISTRESS_INPUT}: {_error_reason(exc)}")
    counts = {
        "person_name_or_contact_field_files": 0,
        "email_regex_files": 0,
        "roll_number_regex_files": 0,
        "institute_name_regex_files": 0,
        "personal_file_path_regex_files": 0,
        "repository_path_regex_files": 0,
    }
    for document, raw in documents:
        entries = list(_walk(document))
        strings = [(path, value) for path, value in entries if isinstance(value, str)]
        keys = {path[-1] for path, _ in entries}
        if any(_name_field_hit(path, value) for path, value in entries) or any(
            _prose_name_hit(value, path[-1].casefold()) for path, value in strings
        ):
            counts["person_name_or_contact_field_files"] += 1
        text = "\n".join([raw.decode("utf-8", errors="replace"), *sorted(keys), *(value for _, value in strings)])
        if EMAIL_RE.search(text):
            counts["email_regex_files"] += 1
        if ROLL_RE.search(text):
            counts["roll_number_regex_files"] += 1
        if INSTITUTE_RE.search(text) or any(INSTITUTE_NAME_RE.search(value) for _, value in strings) or any(
            INSTITUTE_NAME_RE.search(key) for key in keys
        ):
            counts["institute_name_regex_files"] += 1
        if PERSONAL_PATH_RE.search(text):
            counts["personal_file_path_regex_files"] += 1
        if any(REPO_PATH_RE.search(key) for key in keys) or any(
            REPO_PATH_RE.search(value) for path, value in strings
            if path != ("catalogue_ref",) or value not in CATALOGUE_REFS
        ):
            counts["repository_path_regex_files"] += 1

    total_hits = sum(counts.values())
    status = "PASS" if not errors and total_hits == 0 else "FAIL"
    return {
        "status": status,
        "profile_count": len(records),
        "transcript_count": transcript_count,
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
            "person_contact_keys": sorted(NAME_KEYS | IDENTIFIER_KEYS),
            "institute_keys": sorted(INSTITUTE_KEYS),
        },
        "scope_note": ("Visible profile YAMLs and the GD01 distress transcript. The two canonical catalogue "
                       "references are exempt only from repository-path matching."),
    }


def run() -> dict[str, Any]:
    try:
        result = scan()
    except Exception as exc:
        return input_failure(exc)
    return {
        "status": result["status"],
        "summary": (f"{result['profile_count']} visible profiles; "
                    f"{result['transcript_count']} visible distress transcript; "
                    f"{result['total_rule_file_hits']} rule/file hits"),
        "detail": result,
    }


def main() -> None:
    result = run()
    print(f"{result['status']}: {result['summary']}")
    for rule, count in result["detail"].get("hits_by_rule", {}).items():
        if count:
            print(f"{rule}: {count}")
    for error in result["detail"].get("load_errors", result["detail"].get("integrity_errors", [])):
        print(f"ERROR: {error}")
    if result["status"] != "PASS":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
