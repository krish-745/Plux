import json
import os
import socket
from pathlib import Path
from types import SimpleNamespace

import pytest

from experiments.t045 import sweep
from experiments.t045.cohort import Cohort, adapt_profile, dev_path
from experiments.t045.offline import API_KEYS, OfflineViolation, clear_credentials, offline
from experiments.t045.watchers import Crossing, ProofDWatcher, Prototype2, advanced, summarise


def test_real_manifest():
    root = os.environ.get("E12_STUDENTS_ROOT")
    assert root, "set E12_STUDENTS_ROOT to the read-only checkout's evals/students"
    cohort = Cohort(Path(root))
    assert list(cohort.ids) == sorted(set(cohort.ids))
    assert len(cohort.ids) == 132
    assert cohort.select(None) == cohort.ids
    assert len(cohort.select(2)) == 2
    for bad in (cohort.ids[:-1], (*cohort.ids[:-1], "outside-dev"), (*cohort.ids, cohort.ids[0])):
        with pytest.raises(ValueError):
            cohort.validate(bad)
    with pytest.raises(ValueError):
        cohort.read("../.heldout/outside-dev")


def test_all_dev_profiles_adapt():
    from experiments.t020.e12_proof import make_world
    from experiments.prototype_1.realdata import leaf_truth

    cohort = Cohort(Path(os.environ["E12_STUDENTS_ROOT"]))
    kg, card_leaves = make_world(0, graph_ref=os.environ.get("E12_GRAPH_REF", sweep.GRAPH_REF))
    leaves = sorted(kg.micro)
    failures = 0
    for sid in cohort.ids:
        try:
            profile, hidden = cohort.read(sid)
            assert adapt_profile(profile, kg, card_leaves)["goal_id"] in kg.goals
            assert len(leaf_truth(hidden, card_leaves, leaves)) == len(leaves)
        except (KeyError, AssertionError, TypeError, ValueError):
            failures += 1
    assert failures == 0


def test_rejects_heldout_roots_and_links(tmp_path):
    with pytest.raises(ValueError, match="heldout"):
        Cohort(tmp_path / ".heldout" / "students")
    with pytest.raises(ValueError, match="heldout"):
        dev_path(tmp_path / "data.heldout.yaml")


def test_live_calls_fail_with_credentials_removed(monkeypatch):
    for name in (*API_KEYS, "LITELLM_TEST"):
        monkeypatch.setenv(name, "test-placeholder")
    clear_credentials()
    assert all(name not in os.environ for name in (*API_KEYS, "LITELLM_TEST"))
    with offline():
        with pytest.raises(OfflineViolation):
            import litellm  # noqa: F401
        with socket.socket() as sock, pytest.raises(OfflineViolation):
            sock.connect(("127.0.0.1", 9))


def test_freezes_definitions_before_dispatch(tmp_path):
    path = tmp_path / "results.json"
    results = sweep.freeze(path, "smoke", 2, [0], 8, {}, {})
    assert json.loads(path.read_text()) == results
    assert results["status"] == "running"
    assert results["population"] == "simulated students"
    assert len(results["settings"]) == 36
    assert {"false_proven", "false_advanced", "checks_to_level", "topics_reaching_level"} <= results["definitions"].keys()


def test_advanced_variants_require_distinct_evidence_in_window():
    passes = {"hard": (0, 14, False), "timed_easy": (1, 7, True)}
    assert advanced(passes, "03", 1, 12, 7)
    assert not advanced(passes, "04e", 2, 12, 7)
    assert not advanced(passes, "03", 1, 12, 20)
    assert not advanced({"hard": (0, 14, True)}, "03", 1, 12, 0)
    assert advanced({"h1": (0, 14, False), "h2": (1, 13, True)}, "04e", 2, 12, 3)


def test_false_rates_and_check_counts_use_first_crossing():
    summary = summarise([Crossing(4, 0.79), Crossing(9, 0.80)], 0.80)
    assert summary == {"topics": 2, "false": 1, "false_rate": 0.5, "mean_checks": 6.5}
    assert summarise([], 0.8)["false_rate"] is None


def test_arm_d_carries_paired_difficulty_timing_and_tag_weight(monkeypatch):
    from experiments.t020.common import harness

    harness(include_hidden=False)  # Load the pure engine modules without app database dependencies.
    from experiments.prototype_2 import evidence, mastery
    from experiments.prototype_2.config import Config

    watcher = Prototype2.__new__(Prototype2)
    watcher.cfg = Config()
    watcher.states = {"leaf": mastery.SkillState("sim", "leaf", 0, 1, 0)}
    watcher.tag_weights = {("kg:q", "leaf"): 0.4}
    watcher.fsrs = None
    captured = []
    original = evidence.from_answer

    def normalise(event, item, tags, config):
        captured.append(event)
        return original(event, item, tags, config)

    def step(state, observation, at, single, fsrs):
        captured.append(observation)
        assert single
        return state, {}

    watcher.core = SimpleNamespace(step=step)
    monkeypatch.setattr(evidence, "from_answer", normalise)
    resource = SimpleNamespace(source="kg:q", format="mcq")
    event = SimpleNamespace(event_id=7, time_spent_mins=2, expected_time_mins=2)
    for unseen in (True, False):
        obs = SimpleNamespace(day=2, b=-0.42, correct=True, unseen=unseen)
        watcher.observe("leaf", resource, obs, event)
    first, observation, retry, ignored = captured
    assert (first.event_id, first.question_id, first.hints, first.correct) == ("7", "kg:q", 0, True)
    assert (first.time_spent_s, first.expected_time_s) == (120, 120)
    assert (observation.b, observation.w, observation.passed) == (-0.42, 0.4, True)
    assert (retry.attempt, ignored.w, ignored.passed) == (2, 0, False)


def test_arm_d_only_dispatch(monkeypatch):
    from experiments.t020 import e12_proof

    def run_job(job, **kwargs):
        assert kwargs["extra_watcher"] is ProofDWatcher
        assert kwargs["watch_proof"] is False
        return {"seed": 0, "watcher": ({}, {"leaf": Crossing(4, 0.79)}), "arms": [], "events": 10, "invalid": 0}

    monkeypatch.setattr(sweep, "_cohort", SimpleNamespace(read=None))
    monkeypatch.setattr(e12_proof, "run_job", run_job)
    row = sweep._run_one(("sim", 0, 0, "open", 8), "d")
    summary = sweep.aggregate([row], "d")
    assert set(summary["proof"]) == {"d"}
    assert summary["proof"]["d"]["false"] == 1
    assert "levels" not in summary
