"""Tests for evals/invariants (R-013 determinism, R-008 style twins, R-051 held-out seal).

Runs in FAKE MODE ONLY (LLM_FAKE=1, P1_TEST_DB=funda_test_inv). Never prints held-out content or IDs.
"""
from __future__ import annotations

import json
import os
import re
import shutil

import pytest

from evals.invariants import run as inv_run
from evals.invariants import seal

HELDOUT_ID_RE = re.compile(r"\bH[0-9a-f]{7}\b")


@pytest.fixture(scope="module")
def suite_result():
    os.environ["LLM_FAKE"] = "1"
    os.environ.setdefault("P1_TEST_DB", "funda_test_inv")
    os.environ["FUNDA_TRACING"] = "off"
    return inv_run.run()


def test_heldout_seal_matches_committed_hash():
    res = seal.verify_seal()
    assert res["ok"] is True, res
    assert res["students"] == 30
    assert res["files"] == 60
    assert res["expected"] == res["actual"]
    assert len(res["actual"]) == 64


def test_heldout_seal_fails_when_file_modified(tmp_path):
    seal.ensure_heldout()
    copy_dir = tmp_path / "heldout"
    shutil.copytree(seal.HELDOUT_DIR, copy_dir)
    seal_copy = tmp_path / "HELDOUT.sha256"
    shutil.copy2(seal.SEAL_PATH, seal_copy)

    assert seal.verify_seal(copy_dir, seal_copy, generate_if_missing=False)["ok"] is True

    first_yaml = sorted(copy_dir.glob("*.yaml"))[0]
    first_yaml.write_bytes(first_yaml.read_bytes() + b"\n# tampered\n")

    res = seal.verify_seal(copy_dir, seal_copy, generate_if_missing=False)
    assert res["ok"] is False
    assert res["actual"] != res["expected"]


def test_heldout_seal_fails_when_file_added_or_removed(tmp_path):
    seal.ensure_heldout()
    copy_dir = tmp_path / "heldout"
    shutil.copytree(seal.HELDOUT_DIR, copy_dir)
    seal_copy = tmp_path / "HELDOUT.sha256"
    shutil.copy2(seal.SEAL_PATH, seal_copy)

    extra = copy_dir / "Z9999999.yaml"
    extra.write_text("synthetic: true\n", encoding="utf-8")
    assert seal.verify_seal(copy_dir, seal_copy, generate_if_missing=False)["ok"] is False

    extra.unlink()
    assert seal.verify_seal(copy_dir, seal_copy, generate_if_missing=False)["ok"] is True

    sorted(copy_dir.glob("*.yaml"))[0].unlink()
    assert seal.verify_seal(copy_dir, seal_copy, generate_if_missing=False)["ok"] is False


def test_heldout_seal_cli_prints_only_counts_and_hash(capsys):
    code = seal.main(["--check"])
    out = capsys.readouterr().out
    assert code == 0
    assert "PASS" in out
    assert "students=30" in out
    assert "files=60" in out
    assert not HELDOUT_ID_RE.search(out)
    assert "courses_completed" not in out


def test_run_contract_and_pass(suite_result):
    assert suite_result["status"] == "PASS", suite_result["summary"]
    assert isinstance(suite_result["summary"], str) and suite_result["summary"]
    serialized = json.dumps(suite_result)
    assert not HELDOUT_ID_RE.search(serialized), "held-out student ID leaked in suite output"


def test_r013_determinism_all_150(suite_result):
    det = suite_result["checks"]["determinism"]
    assert det["ok"] is True, det
    assert det["dev_total"] >= 120
    assert det["dev_passed"] == det["dev_total"]
    assert det["dev_failed"] == []
    assert det["heldout_total"] == 30
    assert det["heldout_passed"] == 30
    assert det["heldout_failed"] == 0
    assert det["total"] >= 150


def test_r008_style_twins_identical_plans(suite_result):
    twins = suite_result["checks"]["style_twins"]
    assert twins["ok"] is True, twins
    assert twins["cohort_twins"] >= 2
    assert twins["synthetic_twins"] >= 30
    assert twins["passed"] == twins["total"]
    assert twins["failed"] == []


def test_r051_seal_in_suite(suite_result):
    s = suite_result["checks"]["heldout_seal"]
    assert s["ok"] is True, s
    assert s["students"] == 30
    assert s["files"] == 60
