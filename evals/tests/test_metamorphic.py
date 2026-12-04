"""Tiny tests for the R-050 metamorphic lever suite (evals/metamorphic)."""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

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



def test_proof_replay_reports_submissions_before_eligible_offers_run_out(monkeypatch):
    from prototype.api import grading, kg_read, views

    topic = "prerequisite"
    eligible = {f"quiz_{qid}__{topic}" for qid in ("q1", "q2")}
    item_ids = [*sorted(eligible), f"quiz_practice_only__{topic}"]
    plans = iter(
        {"week": {"blocks": [{"micro": topic, "items": [{"id": item_id, "minutes": 1}]}]}}
        for item_id in item_ids
    )
    submitted = []

    def submit_block(_cid, _topic, answers):
        submitted.extend(answer["item"]["id"] for answer in answers)
        return {}

    world = SimpleNamespace(
        latest=lambda _cid: (1, next(plans)),
        states=lambda _cid: {topic: SimpleNamespace(proficiency_demonstrated=False)},
        submit_block=submit_block,
    )
    key = grading.parse_key("mcq", "A", ["Correct", "Incorrect"])
    monkeypatch.setattr(meta, "_assessed_items", lambda _world, _topic: eligible)
    monkeypatch.setattr(kg_read, "key_for", lambda _question: (key, {}))
    monkeypatch.setattr(views, "answered_this_week", lambda _world, _cid: set())

    replay = meta._prove_topic(world, "student", topic, max_answers=24)

    assert not replay.demonstrated
    assert submitted == item_ids[:2]
    assert replay.submitted == len(submitted)
    assert replay.outcome == "no proof-eligible quiz offered in the current block"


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
    assert data["status"] in ("PASS", "FAIL", "INCOMPLETE") and data["summary"]
    assert data["dev_students_count"] == 1
    assert set(data["levers"]) == EXPECTED_LEVERS
    for lever in ("fewer_hours", "better_prerequisite_score", "removed_course", "goal_switch"):
        assert data["levers"][lever]["status"] == "PASS", data["levers"][lever]
    assert data["levers"]["nearer_exam"]["status"] in ("PASS", "FAIL", "NOT_IMPLEMENTED")


@pytest.mark.parametrize(("outcome", "expected"), [
    ("NOT_IMPLEMENTED", "INCOMPLETE"), ("SKIP", "INCOMPLETE"), ("FAIL", "FAIL"), ("PASS", "PASS"),
])
def test_metamorphic_requires_all_levers_to_pass(monkeypatch, tmp_path, outcome, expected):
    profile = tmp_path / "fixture.yaml"
    profile.write_text("{}")
    monkeypatch.setattr(meta, "discover_dev_students", lambda: [("fixture", profile)])
    monkeypatch.setattr(meta, "_ensure_student_loaded", lambda *_: None)
    monkeypatch.setattr(meta, "build_world", object)
    monkeypatch.setattr(meta, "_ensure_env_and_db", lambda: True)
    for lever in EXPECTED_LEVERS:
        result = outcome if lever == "nearer_exam" else "PASS"
        monkeypatch.setitem(meta.CHECKERS, lever, lambda *_, status=result: {"status": status})

    out_path = tmp_path / "metamorphic.json"
    exit_code = meta.main(["--out", str(out_path)])
    report = json.loads(out_path.read_text())
    assert report["status"] == expected
    assert exit_code == (0 if expected == "PASS" else 1)
    assert report["summary"].startswith(f"{expected}:")
    if outcome == "NOT_IMPLEMENTED":
        nearer = report["levers"]["nearer_exam"]
        keys = ("lever", "status", "n_applicable", "n_pass", "n_fail", "n_not_impl")
        assert tuple(nearer[key] for key in keys) == (nearer["lever"], "NOT_IMPLEMENTED", 0, 0, 0, 1)
        assert "nearer_exam=NOT_IMPLEMENTED(1)" in report["summary"]
        print(f"nearer-exam stub: {report['status']}, {nearer['status']}({nearer['n_not_impl']}), exit={exit_code}")


def test_metamorphic_not_implemented_is_visible_with_some_passes(monkeypatch, tmp_path):
    profile = tmp_path / "fixture.yaml"
    profile.write_text("{}")
    monkeypatch.setattr(meta, "discover_dev_students", lambda: [(sid, profile) for sid in ("a", "b")])
    monkeypatch.setattr(meta, "_ensure_student_loaded", lambda *_: None)
    for lever in EXPECTED_LEVERS:
        monkeypatch.setitem(meta.CHECKERS, lever, lambda *_: {"status": "PASS"})
    monkeypatch.setitem(meta.CHECKERS, "nearer_exam",
                        lambda _, sid, __: {"status": "PASS" if sid == "a" else "NOT_IMPLEMENTED"})

    report = meta.run(world_obj=object(), out_path=None)
    assert report["status"] == "INCOMPLETE"
    assert "nearer_exam=NOT_IMPLEMENTED(1), 1/1(100%) evaluated" in report["summary"]


def test_metamorphic_missing_required_relation_is_incomplete(monkeypatch):
    spec = meta.load_relations()
    spec["relations"] = [rel for rel in spec["relations"] if rel["id"] != "nearer_exam"]
    monkeypatch.setattr(meta, "load_relations", lambda _: spec)
    assert meta.run(world_obj=object(), out_path=None) == {
        "status": "INCOMPLETE",
        "summary": "INCOMPLETE: expected one relation for every required lever",
    }


@pytest.mark.parametrize(("twin", "expected"), [
    ({"status": "SKIP", "reason": "fixture missing"}, "INCOMPLETE"),
    ({"status": "INAPPLICABLE", "reason_code": "unknown"}, "INCOMPLETE"),
    ({"status": "INAPPLICABLE", "reason_code": "no_rejectable_course"}, "PASS"),
])
def test_metamorphic_pass_plus_skip_twin_and_declared_inapplicability(monkeypatch, tmp_path, twin, expected):
    profile = tmp_path / "fixture.yaml"
    profile.write_text("{}")
    monkeypatch.setattr(meta, "discover_dev_students", lambda: [(sid, profile) for sid in ("a", "b")])
    monkeypatch.setattr(meta, "_ensure_student_loaded", lambda *_: None)
    for lever in EXPECTED_LEVERS:
        monkeypatch.setitem(meta.CHECKERS, lever, lambda *_: {"status": "PASS"})
    monkeypatch.setitem(meta.CHECKERS, "removed_course",
                        lambda _, sid, __: {"status": "PASS"} if sid == "a" else twin)

    report = meta.run_suite(world_obj=object(), out_path=None)
    assert report["status"] == expected
    lever = report["levers"]["removed_course"]
    assert lever["attempted_students"] == ["a"]
    assert lever["eligible_students"] == (["a"] if expected == "PASS" else ["a", "b"])
    assert lever["n_inapplicable"] == (1 if expected == "PASS" else 0)
    assert lever["skipped"] == (0 if expected == "PASS" else 1)


def test_metamorphic_missing_visible_fixture_is_an_execution_skip(monkeypatch, tmp_path):
    profile = tmp_path / "fixture.yaml"
    profile.write_text("{}")
    monkeypatch.setattr(meta, "discover_dev_students", lambda: [("a", profile), ("b", tmp_path / "missing.yaml")])
    monkeypatch.setattr(meta, "_ensure_student_loaded", lambda *_: None)
    for lever in EXPECTED_LEVERS:
        monkeypatch.setitem(meta.CHECKERS, lever, lambda *_: {"status": "PASS"})
    report = meta.run_suite(world_obj=object(), out_path=None)
    assert report["status"] == "INCOMPLETE"
    for lever in report["levers"].values():
        assert lever["eligible_students"] == ["a", "b"]
        assert lever["attempted_students"] == ["a"]
        assert lever["students"]["b"]["reason_code"] == "missing_visible_fixture"


def test_committed_metamorphic_snapshot_is_marked_historical():
    report = json.loads(meta.OUT_PATH.read_bytes())
    assert report["historical"] is True
    assert report["superseded_by"] == "evals/metamorphic/run.py fail-closed (T144)"
