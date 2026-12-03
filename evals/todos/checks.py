"""Sampling and checks independent of the ENGINE producer."""

from __future__ import annotations

import csv
import hashlib
import json
import math
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

import yaml

SEED = "T194-v1"
STUDENTS = 10
PER_STUDENT = 5
CHECK_AGE_DAYS = 120  # T171's dated catalogue policy, inclusive
RATING_FIELDS = ("case_id", "student_context", "title", "action", "minutes", "due", "rating")
PROFILE_DIRS = ("profiles", "named", "cohort150/profiles", "cohort150/named")
MASKED_KINDS = {"faculty", "mentor", "club", "place"}


def digest(*values):
    return hashlib.sha256(json.dumps(values, sort_keys=True, default=str).encode()).hexdigest()


def public_source_id(row):
    source_id = row["id"]
    if row.get("kind") in MASKED_KINDS:
        return "role-" + hashlib.sha256(source_id.encode()).hexdigest()[:16]
    return source_id


def sample(root: Path, goal_map: dict) -> tuple[int, list[Path]]:
    strata = defaultdict(list)
    seen = set()
    for directory in PROFILE_DIRS:
        for path in sorted((root / directory).glob("*.yaml")):
            profile = yaml.safe_load(path.read_text())
            sid = profile["id"]
            if profile.get("synthetic") is not True or sid != path.stem or sid in seen:
                raise ValueError(f"Invalid or duplicate visible synthetic profile: {path.name}")
            seen.add(sid)
            goal = profile["goal"]
            if goal.get("supported") is True and goal["type"] in goal_map:
                strata[goal_map[goal["type"]]].append(path)
    if len(seen) != 132:
        raise ValueError(f"Expected 132 visible profiles, found {len(seen)}")
    if sum(map(len, strata.values())) < STUDENTS:
        raise ValueError("Fewer than ten supported profiles")
    ranked = [sorted(strata[key], key=lambda p: digest(SEED, p.stem)) for key in sorted(strata)]
    picks = [group[i] for i in range(max(map(len, ranked))) for group in ranked if i < len(group)]
    return len(seen), picks[:STUDENTS]


def iso(value):
    try:
        return value if type(value) is date else date.fromisoformat(value)
    except (TypeError, ValueError):
        return None


def eligible(row, student, skill):
    rules = row.get("eligibility")
    if not isinstance(rules, dict) or rules.keys() - {"years", "programmes", "goals", "min_cgpa"}:
        return False
    for rule, field in (("years", "year"), ("programmes", "programme"), ("goals", "goal_id")):
        if rule in rules and (not isinstance(rules[rule], list) or student[field] not in rules[rule]):
            return False
    if "min_cgpa" in rules:
        minimum = rules["min_cgpa"]
        if type(minimum) not in (int, float) or not 0 <= minimum <= 10:
            return False
        if not student["cgpa_known"] or student["cgpa"] < minimum:
            return False
    minutes = row.get("minutes")
    return (
        isinstance(row.get("skill_tags"), list)
        and skill in row["skill_tags"]
        and type(minutes) is int
        and 0 < minutes <= student["weekly_hours_available"] * 60
    )


def check(card, row, student, today: date, mode):
    source = card.get("source") or {}
    row = row or {}
    demo = row.get("demo") is True or source.get("demo") is True
    opened, expires, checked = (iso(row.get(field)) for field in ("valid_from", "valid_to", "last_checked"))
    stale = None if not (opened and expires and checked) else not (
        opened <= today <= expires and today - timedelta(days=CHECK_AGE_DAYS) <= checked <= today
    )
    citation = row.get("source")
    grounded = bool(
        row.get("id") and public_source_id(row) == source.get("id")
        and isinstance(citation, str) and citation.strip()
        and opened and expires and checked and iso(card.get("by")) == expires
        and row.get("verified") is True and type(row.get("demo")) is bool
        and source.get("demo") is row["demo"]
    )
    why = card.get("why") or {}
    qualifies = (
        why.get("goal_id") == student["goal_id"] and card.get("minutes") == row.get("minutes")
        and eligible(row, student, why.get("skill"))
    )
    return {
        "grounded": "BLOCKED" if demo else "PASS" if grounded else "FAIL",
        "eligible": "BLOCKED" if demo else "PASS" if qualifies else "FAIL",
        "fresh": "BLOCKED" if demo else "PASS" if stale is False else "FAIL",
        "observed_stale": stale,
        "demo_only": demo,
        "release_leak": demo and mode == "release",
    }


def rating_sheet(cases, path):
    with path.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=RATING_FIELDS)
        writer.writeheader()
        # The hash orders cases without exposing student IDs, source identifiers or mode.
        for case in sorted(cases, key=lambda case: case["case_id"]):
            writer.writerow({
                key: "'" + value if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@"))
                else value for key, value in case["rating_row"].items()
            })


def relevance(cases, ratings):
    waiting = {"status": "BLOCKED: awaiting human ratings", "rated": 0, "mean": None}
    if ratings is None:
        return waiting
    expected = {case["case_id"] for case in cases}
    scored = {}
    with ratings.open(newline="") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames != list(RATING_FIELDS):
            raise ValueError("Ratings must use the exported sheet header")
        for row in reader:
            key, score = row["case_id"], row["rating"]
            if key not in expected or key in scored or score not in {"", "1", "2", "3", "4", "5"}:
                raise ValueError("Unknown/duplicate case or rating outside 1–5")
            scored[key] = int(score) if score else None
    values = [score for score in scored.values() if score is not None]
    if len(values) < STUDENTS * PER_STUDENT:
        return {**waiting, "rated": len(values)}
    mean = math.fsum(values) / len(values)
    return {"status": "PASS" if mean >= 4 else "FAIL", "rated": len(values), "mean": mean}


def summarize(cases, release, isolation, rating, samples):
    counts = {key: sum(c[key] == "PASS" for c in cases) for key in ("grounded", "eligible", "fresh")}
    leaks = sum(c["release_leak"] for c in release)
    coverage = len(samples) == STUDENTS and all(sample["selected"] == PER_STUDENT for sample in samples)
    quality = coverage and all(value == STUDENTS * PER_STUDENT for value in counts.values())
    status = "FAIL" if leaks or isolation == "FAIL" or not quality or rating["status"] == "FAIL" else (
        "PASS" if isolation == rating["status"] == "PASS" else "BLOCKED"
    )
    return {
        "status": status, "target": STUDENTS * PER_STUDENT, "selected": len(cases),
        "students": len(samples), "coverage": "PASS" if coverage else "FAIL",
        **counts, "observed_stale": sum(c["observed_stale"] is True for c in cases),
        "unknown_freshness": sum(c["observed_stale"] is None for c in cases),
        "demo_only": sum(c["demo_only"] for c in cases),
        "release_observed": len(release), "release_leaks": leaks, "release_isolation": isolation,
        "relevance": rating,
    }
