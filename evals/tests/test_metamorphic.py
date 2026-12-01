"""Tiny tests for the R-050 metamorphic lever suite (evals/metamorphic)."""
from __future__ import annotations

import json
import os
import subprocess
import sys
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
    out_file = tmp_path / "metamorphic.json"
    result = subprocess.run(
        [sys.executable, "-m", "evals.metamorphic", "--sids", "S026", "--out", str(out_file)],
        env={**os.environ, "LLM_FAKE": "1", "FUNDA_TRACING": "off", "P1_DATA_DIR": str(tmp_path)},
        capture_output=True, text=True, timeout=120,
    )
    if result.stdout.startswith("SKIP:"):
        pytest.skip(result.stdout.strip())

    assert out_file.exists(), result.stderr or result.stdout
    data = json.loads(out_file.read_text(encoding="utf-8"))
    assert data["status"] in ("PASS", "FAIL") and data["summary"]
    assert data["dev_students_count"] == 1
    assert set(data["levers"]) == EXPECTED_LEVERS
    for lever in ("fewer_hours", "better_prerequisite_score", "removed_course", "goal_switch"):
        assert data["levers"][lever]["status"] == "PASS", data["levers"][lever]
    assert data["levers"]["nearer_exam"]["status"] in ("PASS", "FAIL", "NOT_IMPLEMENTED")
