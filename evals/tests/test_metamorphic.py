"""Tiny tests for the R-050 metamorphic lever suite (evals/metamorphic)."""
from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

from evals.metamorphic import run as meta

EXPECTED_LEVERS = {
    "fewer_hours",
    "better_prerequisite_score",
    "removed_course",
    "goal_switch",
    "nearer_exam",
}


def test_relations_yaml_and_dev_discovery():
    spec = meta.load_relations()
    ids = {r["id"] for r in spec["relations"]}
    assert ids == EXPECTED_LEVERS
    assert set(meta.CHECKERS) >= EXPECTED_LEVERS

    dev = meta.discover_dev_students()
    assert len(dev) >= 120
    for sid, path in dev:
        assert ".heldout" not in path.parts
        assert "hidden" not in path.parts
        assert sid == path.stem


def test_metamorphic_suite_on_one_dev_student(tmp_path: Path):
    os.environ["LLM_FAKE"] = "1"
    os.environ["FUNDA_TRACING"] = "off"
    out_file = tmp_path / "metamorphic.json"
    rep = meta.run_suite(sids=["S026"], out_path=out_file)
    if rep["status"] == "SKIP":
        pytest.skip(rep["summary"])

    assert rep["status"] in ("PASS", "FAIL")
    assert isinstance(rep["summary"], str) and rep["summary"]
    assert out_file.exists()
    data = json.loads(out_file.read_text(encoding="utf-8"))
    assert data["dev_students_count"] == 1
    assert set(data["levers"]) == EXPECTED_LEVERS
    for lever in ("fewer_hours", "better_prerequisite_score", "removed_course", "goal_switch"):
        assert data["levers"][lever]["status"] == "PASS", data["levers"][lever]
    assert data["levers"]["nearer_exam"]["status"] in ("PASS", "FAIL", "NOT_IMPLEMENTED")
