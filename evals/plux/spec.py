"""Fixture schema and human review export shared by the seven T197 suites."""
from __future__ import annotations

import hashlib
import json
from collections import Counter
from pathlib import Path
from typing import Any, TypedDict

ROOT = Path(__file__).resolve().parent
BASE_REV = "a25d2c3f53f5b73e2b8be684c9fd482cf0d7a693"
DONOR_REV = "6d03528b72ae9f4821ff1db2c1d7a55684b5f19e"
SEED = 15
COUNTS = {"claims": 300, "why": 20, "tools": 48, "paths": 22, "side": 20, "guard": 31, "memory": 13}
CASE_COUNTS = {**COUNTS, "claims_hard": 8}
DONOR_SETS = {"claims", "tools", "side"}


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
    if len(rows) != CASE_COUNTS[suite]:
        raise ValueError(f"{suite}: expected {CASE_COUNTS[suite]} rows, got {len(rows)}")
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
