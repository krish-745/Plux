"""Fixture schema and human review export shared by the seven T197 suites."""
from __future__ import annotations

import csv
import hashlib
import io
import json
from collections import Counter
from pathlib import Path
from typing import Any, TypedDict

ROOT = Path(__file__).resolve().parent
BASE_REV = "a25d2c3f53f5b73e2b8be684c9fd482cf0d7a693"
DONOR_REV = "6d03528b72ae9f4821ff1db2c1d7a55684b5f19e"
SEED = 15
COUNTS = {"claims": 300, "why": 20, "tools": 48, "paths": 20, "side": 20, "guard": 25, "memory": 12}
DONOR_SETS = {"claims", "tools", "side"}
BLIND_FIELDS = {"claims": "decision", "guard": "action"}
REVIEW_FIELDS = ("id", "case_sha256", "input", "draft_expected", "label", "reviewer")


class Case(TypedDict):
    id: str
    input: dict[str, Any]
    expected: dict[str, Any]
    review_state: str
    generator: str
    seed: int
    source_rev: str


def case(suite: str, case_id: str, inputs: dict, expected: dict) -> Case:
    return Case(id=case_id, input=inputs, expected=expected, review_state="unreviewed",
                generator=f"evals.plux.build:{suite}", seed=SEED,
                source_rev=DONOR_REV if suite in DONOR_SETS else BASE_REV)


def encode(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False)


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def validate_schema(suite: str, rows: list[Case]) -> None:
    if len(rows) != COUNTS[suite]:
        raise ValueError(f"{suite}: expected {COUNTS[suite]} rows, got {len(rows)}")
    ids: set[str] = set()
    for row in rows:
        if not isinstance(row, dict) or set(row) != Case.__required_keys__:
            raise ValueError(f"{suite}: invalid case fields")
        case_id = row["id"]
        if not isinstance(case_id, str) or not case_id or case_id in ids:
            raise ValueError(f"{suite}: missing or duplicate id {case_id!r}")
        ids.add(case_id)
        if not all(isinstance(row[key], dict) and row[key] for key in ("input", "expected")):
            raise ValueError(f"{suite}/{case_id}: missing input or expected object")
        if row != case(suite, case_id, row["input"], row["expected"]) or type(row["seed"]) is not int:
            raise ValueError(f"{suite}/{case_id}: invalid fixture provenance or review state")


def require_counts(suite: str, actual: Counter, expected: dict[str, int]) -> None:
    if actual != expected:
        raise ValueError(f"{suite}: expected groups {expected}, got {dict(actual)}")


def read_cases(root: Path, suite: str) -> tuple[list[Case], str]:
    data = (root / "cases" / f"{suite}.jsonl").read_bytes()
    rows = [json.loads(line) for line in data.splitlines()]
    validate_schema(suite, rows)
    return rows, sha256(data)


def review_identity(suite: str, row: Case) -> str:
    # Blind IDs do not reveal the donor P/G class or the guard's row ordering.
    return sha256(f"T197:{suite}:{row['id']}".encode())[:16] if suite in BLIND_FIELDS else row["id"]


def review_rows(suite: str, rows: list[Case]) -> list[dict[str, str]]:
    return sorted([
        {"id": review_identity(suite, row), "case_sha256": sha256(encode(row).encode()),
         "input": encode(row["input"]),
         "draft_expected": "" if suite in BLIND_FIELDS else encode(row["expected"]),
         "label": "", "reviewer": ""}
        for row in rows
    ], key=lambda row: row["id"])


def review_csv(suite: str, rows: list[Case]) -> str:
    dest = io.StringIO(newline="")
    writer = csv.DictWriter(dest, fieldnames=REVIEW_FIELDS, lineterminator="\n")
    writer.writeheader()
    writer.writerows(review_rows(suite, rows))
    return dest.getvalue()


def approved_count(root: Path, suite: str, rows: list[Case]) -> int:
    path = root / "review" / f"{suite}.csv"
    try:
        with path.open(encoding="utf-8", newline="") as file:
            reader = csv.DictReader(file)
            recorded = list(reader)
    except FileNotFoundError:
        return 0
    if (tuple(reader.fieldnames or ()) != REVIEW_FIELDS or len(recorded) != len(rows)
            or any(set(raw) != set(REVIEW_FIELDS) or None in raw.values() for raw in recorded)):
        raise ValueError(f"{suite}: wrong review columns or row count")
    by_id = {row["id"]: row for row in recorded}
    expected = {review_identity(suite, row): row["expected"] for row in rows}
    field = BLIND_FIELDS.get(suite)
    approved = 0
    for template in review_rows(suite, rows):
        raw = by_id.get(template["id"])
        if raw is None or any(raw[key] != template[key] for key in REVIEW_FIELDS[:-2]):
            raise ValueError(f"{suite}: review export does not match the fixture")
        gold = expected[raw["id"]]
        label = gold[field] if field else "approve"
        if "companion_action" in gold:
            label = f"{label}+{gold['companion_action']}"
        approved += bool((raw["reviewer"] or "").strip()) and raw["label"] == label
    return approved
