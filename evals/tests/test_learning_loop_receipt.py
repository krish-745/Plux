"""Check that the CLI and the suite fail closed on invalid replay inputs or receipts."""

import copy
import hashlib
import json
import subprocess
import sys
from pathlib import Path

import pytest

from evals import suites
from evals.learning_loop import REPLAY_LABEL, bank_comparison
from evals.learning_loop import __main__ as replay
from evals.learning_loop.__main__ import DEFAULT_RELEASE, DEFAULT_SEED, ROOT
from evals.learning_loop.receipt import MEMBERSHIP_MODE, V37_RELEASE_SHA, canonical_bytes
from kg import release as releases


@pytest.mark.parametrize("planted", ["missing", "empty", "hash-mismatch"])
def test_cli_fails_closed(tmp_path, planted):
    manifest = tmp_path / "bank.json"
    output = tmp_path / "receipt.json"
    seed = DEFAULT_SEED
    if planted == "empty":
        seed = tmp_path / "seed"
        graphs = sorted(json.loads(DEFAULT_RELEASE.read_bytes())["counts"])
        for graph in graphs:
            folder = seed / graph
            folder.mkdir(parents=True)
            for table in releases.BANK_FILES:
                (folder / f"{table}.json").write_text("[]\n", encoding="utf-8")
        manifest.write_text(json.dumps({
            "version": "bank v99", "bank_sha": releases.bank_sha(graphs, seed), "counts": {g: [] for g in graphs},
        }), encoding="utf-8")
    elif planted == "hash-mismatch":
        manifest.write_text(json.dumps({"version": "bank v99", "bank_sha": "0" * 64}), encoding="utf-8")

    output.write_text('{"status":"PASS"}', encoding="utf-8")
    cmd = [sys.executable, "-m", "evals.learning_loop", "replay", "--release", str(manifest),
           "--seed-dir", str(seed), "--seed", "0", "--policy", "candidate", "--out", str(output)]
    result = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    assert result.returncode == 1
    receipt = json.loads(output.read_bytes())
    assert receipt["status"] == ("BLOCKED" if planted == "missing" else "FAIL")
    assert "cohort" not in receipt
    assert REPLAY_LABEL in result.stdout
    if planted == "empty":
        assert "bank is empty" in receipt["error"]
    elif planted == "hash-mismatch":
        assert "bank SHA mismatch" in receipt["error"]


@pytest.fixture(scope="module")
def valid_receipt():
    """Use the real input pins and simulate metrics at the planner boundary."""
    def compare(shipped, reference, fixtures, **_):
        n = len(fixtures)
        intake = {
            "profiles": n, "first_weeks": n, "intake_errors": 0, "intake_errors_by_type": {},
            "learners_with_empty_held_pool": 1, "held_on_empty_pool_pairs": 1,
            "held_topics": 1, "eligible_quiz_offers": 0, "budget_overruns": 0,
            "empty_held_pool_rate": {"numerator": 1, "denominator": n},
        }
        journey = {
            "attempted": 1, "error": 0, "errors_by_type": {}, "proof": 0, "proof_outcomes": {"no_fresh_quiz": 1},
            "cleared_any_initial_hold": 0, "initial_holds_cleared": 0, "cleared_topics_scheduled_after_proof": 0,
            "cleared_dependent_outcomes": {}, "fresh_return_review_passed": 0, "lost_proof_on_goal_switch": 0,
            "journeys_with_verifier_violations": 0, "stale_saved_plans_after_gap": 0, "journeys_with_budget_overruns": 0,
        }
        coverage = {"loaded_programmes": ["cse"], "all": {
            "skills": 1, "zero_mapped": 1, "zero_eligible": 1, "mapped_but_zero_eligible": 0, "below_minimum": 1,
            "mapped_skill_question_pairs": 0, "eligible_skill_question_pairs": 0,
            "eligible_generated_skill_question_pairs": 0, "skill_question_pairs_needed_for_minimum": 3,
        }}
        outcomes = {"intake": intake, "longitudinal": journey}
        return {
            "cohort": {**outcomes, "coverage": coverage, "discovered": n, "with_first_week": n,
                       "with_held_skills": 1, "with_shallow_held_on_pool": 1, "with_verifier_errors": 0,
                       "with_budget_overrun": 0, "with_missing_or_fallback_course_display": 0,
                       "status": {"ok": n}, "goal_scope": {"weekly": n}, "programme_scope": {"programme": n},
                       "replay_scope": {"weekly_goal": n}},
            "route_matrix": {"programmes": 1, "goals": 1, "pairs": 1, "by_plan_mode": {"weekly": 1},
                             "zero_checkable_pairs": 1, "zero_subject_pairs": 1, "zero_target_material_pairs": 1,
                             "unsupported_zero_target_goals": []},
            "bank_comparison": {"shipped": {"release": shipped.metadata, **outcomes},
                                "reference": {"release": reference.metadata, **copy.deepcopy(outcomes)},
                                "mode": MEMBERSHIP_MODE, "paired_cases": 1, "targeted_skills": 1,
                                "cohort_exclusions": {"no_held_prerequisite": n - 1}, "case_order_sha256": "0" * 64},
        }

    with pytest.MonkeyPatch.context() as monkeypatch:
        monkeypatch.setattr(bank_comparison, "compare_banks", compare)
        receipt = replay.replay_receipt(DEFAULT_RELEASE, seed=0, policy="candidate", expected_release_sha=V37_RELEASE_SHA)
    assert receipt["status"] == "PASS", receipt.get("error")
    return receipt


def _child_receipts(monkeypatch, *payloads):
    receipts = iter(payloads)

    def launch(args, **_):
        output = Path(args[args.index("--out") + 1])
        output.write_bytes(next(receipts))
        return subprocess.CompletedProcess(args, 0, "synthetic exit-zero subprocess boundary\n", "")

    monkeypatch.setattr(suites.subprocess, "run", launch)


@pytest.mark.parametrize("fault", ["missing_policy_id", "blocked", "bad_schema", "missing_release", "missing_metrics"])
def test_suite_rejects_identical_invalid_receipts(monkeypatch, valid_receipt, fault):
    receipt = copy.deepcopy(valid_receipt)
    if fault == "missing_policy_id":
        del receipt["policy_id"]
    elif fault == "blocked":
        receipt["status"] = "BLOCKED"
    elif fault == "bad_schema":
        receipt["schema_version"] = 1
    elif fault == "missing_release":
        del receipt["release"]["sha256"]
    else:
        del receipt["bank_comparison"]["reference"]["longitudinal"]["attempted"]
    payload = canonical_bytes(receipt)
    _child_receipts(monkeypatch, payload, payload)
    outcome = suites.learner_replay()
    assert (outcome["status"], outcome["error_type"]) == ("FAIL", "InvalidReceipt")
    assert REPLAY_LABEL in outcome["summary"]


def test_suite_validates_second_receipt_before_comparing(monkeypatch, valid_receipt):
    _child_receipts(monkeypatch, canonical_bytes(valid_receipt), b"not JSON")
    outcome = suites.learner_replay()
    assert (outcome["status"], outcome["error_type"]) == ("FAIL", "InvalidReceipt")
    assert "run 2" in outcome["summary"]


@pytest.mark.parametrize("fault", ["spawn", "read"])
def test_suite_returns_typed_failure_on_oserror(monkeypatch, fault):
    def fail(*_, **__):
        raise OSError(f"planted {fault} failure")

    if fault == "spawn":
        monkeypatch.setattr(suites.subprocess, "run", fail)
    else:
        def launch(args, **_):
            return subprocess.CompletedProcess(args, 0, "", "")

        monkeypatch.setattr(suites.subprocess, "run", launch)
        monkeypatch.setattr(Path, "read_bytes", fail)
    outcome = suites.learner_replay()
    assert (outcome["status"], outcome["error_type"]) == ("FAIL", "OSError")
    assert f"planted {fault} failure" in outcome["summary"]


def test_suite_requires_byte_identical_valid_receipts(monkeypatch, valid_receipt):
    payload = canonical_bytes(valid_receipt)
    _child_receipts(monkeypatch, payload, payload)
    assert suites.learner_replay()["status"] == "PASS"
    _child_receipts(monkeypatch, payload, payload + b"\n")
    outcome = suites.learner_replay()
    assert (outcome["status"], outcome["error_type"]) == ("FAIL", "ReceiptMismatch")


def test_receipt_hashes_inputs_without_fixture_paths(valid_receipt):
    metadata = valid_receipt["fixtures"]
    fixtures, _ = replay._fixtures()
    assert set(metadata) == {"count", "directory_counts", "content_sha256", "sha256"}
    assert metadata["content_sha256"] == sorted(hashlib.sha256(path.read_bytes()).hexdigest() for _, path in fixtures)
    assert metadata["directory_counts"] == {"profiles": 60, "named": 3, "cohort150/profiles": 64, "cohort150/named": 5}
    assert valid_receipt["replay_revision"] == subprocess.check_output(
        ["git", "rev-parse", "--verify", "HEAD"], cwd=ROOT, text=True,
    ).strip()


def test_ancillary_inputs_record_optional_alias_presence(monkeypatch, tmp_path):
    from experiments.prototype_1_3 import realdata
    from prototype.api import goal_graphs

    aliases = tmp_path / "course_alias.json"
    monkeypatch.setattr(realdata, "ALIAS_FILE", aliases)
    absent = replay._ancillary_inputs()
    assert absent["course_aliases"] == "absent"
    assert absent["cards"] == hashlib.sha256(realdata.CARDS_SAMPLE.read_bytes()).hexdigest()
    for graph in ("cs", "founder", "design"):
        goals = goal_graphs.ROOT / graph / "goals.json"
        assert absent["goals"][graph]["goals"] == hashlib.sha256(goals.read_bytes()).hexdigest()
    aliases.write_bytes(b"{}\n")
    assert replay._ancillary_inputs() == {**absent, "course_aliases": hashlib.sha256(b"{}\n").hexdigest()}


@pytest.mark.parametrize("missing", ["expected_release_sha", "reference_release", "expected_reference_sha"])
def test_comparison_requires_all_manifest_pins(missing):
    pins = {"expected_release_sha": V37_RELEASE_SHA, "reference_release": DEFAULT_RELEASE,
            "expected_reference_sha": V37_RELEASE_SHA}
    del pins[missing]
    receipt = replay.replay_receipt(DEFAULT_RELEASE, seed=0, policy="candidate", mode="comparison", **pins)
    assert receipt["status"] == "FAIL"
    assert "comparison requires --release-sha, --reference-release and --reference-release-sha" in receipt["error"]


def test_comparison_checks_reference_digest_and_requires_distinct_manifests():
    opts = {"seed": 0, "policy": "candidate", "expected_release_sha": V37_RELEASE_SHA,
            "reference_release": DEFAULT_RELEASE}
    mismatch = replay.replay_receipt(DEFAULT_RELEASE, expected_reference_sha="0" * 64, **opts)
    same = replay.replay_receipt(DEFAULT_RELEASE, expected_reference_sha=V37_RELEASE_SHA, **opts)
    assert mismatch["status"] == same["status"] == "FAIL"
    assert "does not match --reference-release-sha" in mismatch["error"]
    assert "requires distinct manifests" in same["error"]


def test_determinism_uses_one_release(monkeypatch):
    def compare(shipped, reference, *_, **__):
        assert shipped is reference
        raise RuntimeError("stop at the replay boundary")

    monkeypatch.setattr(bank_comparison, "compare_banks", compare)
    receipt = replay.replay_receipt(DEFAULT_RELEASE, seed=0, policy="candidate", mode="determinism")
    assert receipt["error"] == "RuntimeError: stop at the replay boundary"
