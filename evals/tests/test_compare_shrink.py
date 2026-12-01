"""Tests for evals.compare.shrink and evals.compare.shrink_replay (T090).

Purely deterministic, zero network, zero live model calls, zero real student data.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

from evals.compare import shrink, shrink_replay


def test_planted_violation_still_fails_after_shrinking():
    """A planted violation shrinks dramatically and still fails the verifier."""
    case = shrink.generate_planted_case("budget_within_limit", seed=42)
    res = shrink.shrink_case(case, rule_id="budget_within_limit", seed=42)

    assert res.violated is True
    assert res.shrunk is True
    assert res.shrunk_size < res.original_size
    assert res.shrunk_size <= res.original_size

    # Re-run verifier directly on the shrunk input: must still fail.
    outcome = shrink.evaluate_rule(shrink.rule_budget_within_limit, res.shrunk_input)
    assert outcome.violated is True
    assert res.shrunk_input == {"budget": 0, "steps": [{"cost": 1}]}


def test_shrink_drops_list_items_shortens_strings_and_simplifies_numbers():
    """Delta-debugging drops list items, drops unused keys, shortens strings, and simplifies numbers."""

    def planted_rule(inp: dict) -> bool:
        # Fails whenever any entry has score >= 10 and text containing "BAD".
        if not isinstance(inp, dict) or "entries" not in inp:
            raise KeyError("entries required")
        for entry in inp["entries"]:
            if entry["score"] >= 10 and "BAD" in entry["text"]:
                return False
        return True

    noisy_case = {
        "unused_a": [1, 2, 3, 4, 5, 6],
        "unused_b": "long irrelevant string " * 5,
        "entries": [
            {"score": 1, "text": "good_0", "meta": "x" * 20},
            {"score": 2, "text": "good_1", "meta": "y" * 20},
            {"score": 9999, "text": "prefix noise BAD suffix noise", "meta": "z" * 30},
            {"score": 3, "text": "good_3", "meta": "w" * 20},
        ],
    }

    res = shrink.shrink_case(noisy_case, rule=planted_rule, rule_id="planted_combo", seed=11)
    assert res.violated is True
    assert res.shrunk is True
    assert res.shrunk_size < res.original_size
    assert planted_rule(res.shrunk_input) is False

    # Unused keys and non-failing list items dropped; text shortened to "BAD"; score simplified to 10.
    assert res.shrunk_input == {"entries": [{"score": 10, "text": "BAD"}]}


def test_shrink_simplifies_floats_and_negative_ints():
    def float_rule(inp: dict) -> bool:
        return inp["x"] <= 2.5

    res_f = shrink.shrink_case({"x": 1234.5678, "pad": "abc"}, rule=float_rule, rule_id="f_rule", seed=1)
    assert res_f.violated is True
    assert float_rule(res_f.shrunk_input) is False
    assert res_f.shrunk_size <= res_f.original_size
    assert "pad" not in res_f.shrunk_input
    assert res_f.shrunk_input["x"] <= 3.0

    def neg_rule(inp: dict) -> bool:
        return inp["n"] > -5

    res_n = shrink.shrink_case({"n": -5000, "extra": [1, 2, 3]}, rule=neg_rule, rule_id="n_rule", seed=2)
    assert res_n.violated is True
    assert neg_rule(res_n.shrunk_input) is False
    assert res_n.shrunk_input == {"n": -5}


def test_non_failing_case_is_not_shrunk(tmp_path):
    """A passing case must not be shrunk and must not be saved as a fixture."""
    passing_case = {
        "budget": 100,
        "steps": [
            {"name": "step_a", "cost": 10},
            {"name": "step_b", "cost": 20},
        ],
        "extra": "keep_me_untouched",
    }

    res, saved_path = shrink.record_and_shrink(
        passing_case,
        rule_id="budget_within_limit",
        seed=99,
        fixtures_dir=tmp_path,
    )
    assert res.violated is False
    assert res.shrunk is False
    assert res.shrink_steps == 0
    assert res.shrunk_input == passing_case
    assert res.shrunk_size == res.original_size
    assert saved_path is None
    assert list(tmp_path.glob("*.json")) == []

    with pytest.raises(ValueError):
        shrink.save_fixture(res, fixtures_dir=tmp_path)


def test_shrinking_is_deterministic(tmp_path):
    """Running the shrinker twice on the same input yields identical results and fixture bytes."""
    case = shrink.generate_planted_case("no_forbidden_substring", seed=7)

    r1, p1 = shrink.record_and_shrink(
        case,
        rule_id="no_forbidden_substring",
        seed=7,
        fixtures_dir=tmp_path / "run1",
    )
    r2, p2 = shrink.record_and_shrink(
        case,
        rule_id="no_forbidden_substring",
        seed=7,
        fixtures_dir=tmp_path / "run2",
    )

    assert p1 is not None and p2 is not None
    assert r1.shrunk_input == r2.shrunk_input
    assert r1.shrunk_size == r2.shrunk_size
    assert r1.shrink_steps == r2.shrink_steps
    assert r1.failure_reason == r2.failure_reason
    assert p1.read_bytes() == p2.read_bytes()


def test_fixture_file_replay_fails_identically(tmp_path):
    """Saving a shrunk fixture and replaying it reproduces the exact failure."""
    case = shrink.generate_planted_case("unique_non_empty_ids", seed=13)
    res, fixture_path = shrink.record_and_shrink(
        case,
        rule_id="unique_non_empty_ids",
        seed=13,
        fixtures_dir=tmp_path,
    )
    assert res.violated is True
    assert fixture_path is not None and fixture_path.exists()

    # Check required JSON fields: seed, input, violated_rule_id.
    raw = json.loads(fixture_path.read_text(encoding="utf-8"))
    assert raw["seed"] == 13
    assert raw["violated_rule_id"] == "unique_non_empty_ids"
    assert raw["input"] == res.shrunk_input
    assert raw["shrunk_size"] <= raw["original_size"]

    replay = shrink.replay_fixture(fixture_path)
    assert replay.violated is True
    assert replay.passed is False
    assert replay.seed == 13
    assert replay.rule_id == "unique_non_empty_ids"
    assert replay.reason == res.failure_reason
    assert replay.error_type == res.error_type
    assert replay.matches_recorded_failure is True


def test_committed_fixture_replays_and_fails_identically():
    """The committed fixture under evals/compare/fixtures/ reproduces its planted violation."""
    fixtures = sorted(shrink.DEFAULT_FIXTURES_DIR.glob("*.json"))
    assert fixtures, "Expected at least one committed fixture in evals/compare/fixtures/"

    summary = shrink_replay.replay_all(shrink.DEFAULT_FIXTURES_DIR)
    assert summary["total"] == len(fixtures)
    assert summary["all_reproduced"] is True
    for item in summary["results"]:
        assert item["violated"] is True
        assert item["matches_recorded_failure"] is True


def test_shrunk_fixture_never_larger_than_original():
    """Even on an already-minimal failing case, shrunk_size <= original_size."""

    def minimal_rule(inp: dict) -> bool:
        return inp != {"a": 1}

    already_minimal = {"a": 1}
    res = shrink.shrink_case(already_minimal, rule=minimal_rule, rule_id="min_rule", seed=0)
    assert res.violated is True
    assert res.shrunk_size <= res.original_size
    assert res.shrunk_input == already_minimal


def test_rule_conventions_and_no_schema_crash_degeneration(tmp_path):
    """Supports AssertionError, dict {'ok': bool}, and custom RuleRegistry without schema-crash shrinking."""
    reg = shrink.RuleRegistry()

    def assertion_rule(inp: dict) -> bool:
        # Requires 'items' key; if shrinker drops 'items' it raises KeyError,
        # which must NOT be accepted as matching the AssertionError violation.
        items = inp["items"]
        assert len(items) < 2, "too many items"
        return True

    def dict_rule(inp: dict) -> dict:
        if inp["flag"]:
            return {"ok": False, "reason": "flag was true"}
        return {"ok": True}

    reg.register("max_one_item", assertion_rule)
    reg.register("flag_must_be_false", dict_rule)

    res1, path1 = shrink.record_and_shrink(
        {"items": ["alpha", "beta", "gamma", "delta"], "noise": 123},
        rule_id="max_one_item",
        seed=5,
        fixtures_dir=tmp_path,
        registry=reg,
    )
    assert res1.violated is True
    assert res1.error_type == "AssertionError"
    assert res1.shrunk_input == {"items": ["", ""]}
    assert path1 is not None

    rep1 = shrink.replay_fixture(path1, registry=reg)
    assert rep1.violated is True
    assert rep1.matches_recorded_failure is True

    res2 = shrink.shrink_case(
        {"flag": True, "unused": "zzz"},
        rule_id="flag_must_be_false",
        seed=6,
        registry=reg,
    )
    assert res2.violated is True
    assert res2.failure_reason == "flag was true"
    assert res2.shrunk_input == {"flag": True}


def test_cli_entrypoints_work_as_modules(tmp_path):
    """Both python -m evals.compare.shrink and evals.compare.shrink_replay run cleanly."""
    repo_root = Path(__file__).resolve().parents[2]
    out_file = tmp_path / "cli_fixture.json"

    proc_shrink = subprocess.run(
        [
            sys.executable,
            "-m",
            "evals.compare.shrink",
            "--shrink-demo",
            "--rule",
            "budget_within_limit",
            "--seed",
            "21",
            "--save",
            str(out_file),
            "--json",
        ],
        cwd=str(repo_root),
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc_shrink.returncode == 0, proc_shrink.stderr
    data = json.loads(proc_shrink.stdout)
    assert data["violated"] is True
    assert data["shrunk_size"] <= data["original_size"]
    assert out_file.exists()

    proc_replay = subprocess.run(
        [
            sys.executable,
            "-m",
            "evals.compare.shrink_replay",
            str(out_file),
            "--mode",
            "verify-planted",
            "--json",
        ],
        cwd=str(repo_root),
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc_replay.returncode == 0, proc_replay.stderr
    replay_data = json.loads(proc_replay.stdout)
    assert replay_data["ok"] is True
    assert replay_data["total"] == 1
    assert replay_data["results"][0]["violated"] is True
    assert replay_data["results"][0]["matches_recorded_failure"] is True

    # Regression mode must fail (exit 1) because the planted violation still fails.
    proc_reg = subprocess.run(
        [
            sys.executable,
            "-m",
            "evals.compare.shrink_replay",
            str(out_file),
            "--mode",
            "regression",
            "--json",
        ],
        cwd=str(repo_root),
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc_reg.returncode == 1


def test_shrink_rejects_step_that_changes_failure_reason():
    """Shrinking must preserve the exact failure signature and reject steps that change it.

    Specifically, unique_non_empty_ids with seed=13 fails with 'duplicate item id'
    and must NOT degenerate into 'empty item id' when strings are shrunk.
    """
    case = shrink.generate_planted_case("unique_non_empty_ids", seed=13)
    initial = shrink.evaluate_rule(shrink.rule_unique_non_empty_ids, case)
    assert initial.violated is True
    assert initial.reason == "duplicate item id"

    res = shrink.shrink_case(case, rule_id="unique_non_empty_ids", seed=13)
    assert res.violated is True
    assert res.failure_reason == "duplicate item id"
    assert res.shrunk_size < res.original_size

    # Shrunk input must still have 2 items with identical non-empty IDs.
    items = res.shrunk_input["items"]
    assert len(items) == 2
    assert items[0]["id"] == items[1]["id"]
    assert items[0]["id"].strip() != ""

    # Also verify with a custom multi-branch AssertionError rule.
    def two_failure_rule(inp: dict) -> bool:
        val = inp["n"]
        if val == 0:
            raise AssertionError("zero is forbidden")
        if val > 5:
            raise AssertionError("too large")
        return True

    r_custom = shrink.shrink_case({"n": 100, "extra": "drop"}, rule=two_failure_rule, rule_id="two_fail", seed=3)
    assert r_custom.violated is True
    assert r_custom.error_type == "AssertionError"
    assert r_custom.failure_reason == "too large"
    # Must shrink to 6 (smallest > 5), NOT 0 ('zero is forbidden').
    assert r_custom.shrunk_input == {"n": 6}


def test_replay_exits_nonzero_when_failure_signature_mismatches(tmp_path):
    """Both shrink --replay and shrink_replay must exit nonzero when matches_recorded_failure=False."""
    repo_root = Path(__file__).resolve().parents[2]
    mismatched_fixture = tmp_path / "mismatch.json"
    # Input fails unique_non_empty_ids with 'empty item id', while recorded reason says 'duplicate item id'.
    mismatched_fixture.write_text(
        json.dumps(
            {
                "schema_version": 1,
                "fixture_id": "mismatch_seed_13",
                "seed": 13,
                "rule_id": "unique_non_empty_ids",
                "violated_rule_id": "unique_non_empty_ids",
                "input": {"items": [{"id": ""}]},
                "original_size": 100,
                "shrunk_size": 24,
                "shrink_steps": 5,
                "failure_reason": "duplicate item id",
                "error_type": None,
            },
            indent=2,
            sort_keys=True,
        )
        + "\n",
        encoding="utf-8",
    )

    rep = shrink.replay_fixture(mismatched_fixture)
    assert rep.violated is True
    assert rep.reason == "empty item id"
    assert rep.matches_recorded_failure is False

    summary = shrink_replay.replay_all(tmp_path)
    assert summary["violated_count"] == 1
    assert summary["matched_count"] == 0
    assert summary["all_reproduced"] is False

    proc_shrink = subprocess.run(
        [
            sys.executable,
            "-m",
            "evals.compare.shrink",
            "--replay",
            str(mismatched_fixture),
            "--json",
        ],
        cwd=str(repo_root),
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc_shrink.returncode != 0
    shrink_payload = json.loads(proc_shrink.stdout)
    assert shrink_payload["ok"] is False
    assert shrink_payload["results"][0]["matches_recorded_failure"] is False

    proc_replay = subprocess.run(
        [
            sys.executable,
            "-m",
            "evals.compare.shrink_replay",
            str(mismatched_fixture),
            "--mode",
            "verify-planted",
            "--json",
        ],
        cwd=str(repo_root),
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc_replay.returncode != 0
    replay_payload = json.loads(proc_replay.stdout)
    assert replay_payload["ok"] is False
    assert replay_payload["results"][0]["matches_recorded_failure"] is False

