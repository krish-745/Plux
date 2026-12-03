"""Check the cohort census and replay on disposable, visible development fixtures."""
import os

import pytest

from evals.learning_loop.cohort import (
    MINIMUM_POOL,
    _rank_targets,
    _stratified_scenarios,
    build_intake,
    build_stratified_replay,
)
from evals.metamorphic import run as meta


@pytest.fixture
def world(tmp_path, monkeypatch):
    if not os.environ.get("P1_TEST_DB_ADMIN") or not os.environ.get("P1_TEST_DB", "").startswith("funda_test_"):
        pytest.skip("Set disposable P1_TEST_DB_ADMIN and funda_test_ P1_TEST_DB to run the cohort eval")
    monkeypatch.setenv("P1_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("P1_STUDENTS_DIR", str(meta.ROOT / "evals" / "students"))
    assert meta._ensure_env_and_db(), "Disposable PostgreSQL server is unavailable"
    return meta.build_world()


def test_named_profiles_keep_original_scope_and_replay_receipts(world):
    named = ("N01", "N05", "N06")
    report = build_intake(world, students=named)
    discovered = dict(meta.discover_dev_students())
    rows = {row["student"]: row for row in report["profiles"]}
    assert list(rows) == list(discovered)
    assert report["population"]["selected"] == len(named)
    assert report["population"]["gold_records_included"] is False
    assert report["counts"]["status"] == {"ok": 3, "excluded": len(discovered) - 3}
    assert report["counts"]["with_first_week"] == 3
    assert sum(group["discovered"] for group in report["by_programme_and_goal"]) == len(discovered)
    assert sum(group["discovered"] for group in report["by_goal_mode"].values()) == len(discovered)
    assert all(rows[sid]["exclusion"] == "profile filter" for sid in rows.keys() - set(named))

    direct, guidance, fallback = (rows[sid] for sid in named)
    assert (direct["original_goal"], direct["effective_goal"], direct["goal_mapping"]) == (
        "sde", "GOAL_SDE", "direct",
    )
    assert direct["programme_key"] == "me"
    assert direct["programme_scope"] == "programme"
    assert guidance["original_goal"] == "civil_services"
    assert guidance["goal_scope"] == "guidance"
    assert guidance["replay_scope_reason"].startswith("guidance")
    assert fallback["original_goal"] == "undecided"
    assert fallback["effective_goal"] == "GOAL_DESIGNER"
    assert fallback["goal_mapping"] == "eval_mapping"
    assert fallback["goal_scope"] == "outside"
    assert fallback["programme_scope"] == "shared_btech"
    assert fallback["replay_scope_reason"].startswith("outside")

    for sid in named:
        row, week = rows[sid], rows[sid]["first_week"]
        assert week["planned_minutes"] <= week["budget_minutes"]
        assert week["recorded_evidence_events"] == 0
        assert not row["verifier_errors"]
        assert "planned_title_fallback" in row["course_display"]
        for skill in week["held_on_and_offered_skills"]:
            assert skill["offered_eligible"] <= min(skill["offered_quizzes"], skill["eligible_pool"])

    replay = build_stratified_replay(world, report, limit=3)
    assert replay["candidates"] == 1
    assert replay["skipped"]["out_of_scope"] == ["N05", "N06"]
    assert [row["student"] for row in replay["selected"]] == ["N01"]
    assert not any(row["stage"] == "replay_error" for row in replay["blockers"])
    journey, = replay["journeys"]
    snapshots = journey["snapshots"]
    assert snapshots["after_goal_change"]["goal"] == journey["scenario"]["next_goal"]
    assert snapshots["after_gap"]["day"] - snapshots["after_goal_change"]["day"] == pytest.approx(21)
    assert snapshots["after_budget_change"]["budget_minutes"] < snapshots["initial"]["budget_minutes"]
    assert world.profile("N01").goal_id == "GOAL_SDE"
    assert not world.store.events("N01")


def test_strata_selection_and_priority_are_deterministic(world):
    def row(sid, programme, goal, skills):
        return {
            "student": sid,
            "original_programme": programme,
            "original_goal": goal,
            "effective_goal": "GOAL_SDE",
            "replay_scope": "weekly_goal",
            "status": "ok",
            "first_week": {
                "held_on_and_offered_skills": [
                    {"skill": skill, "held_skills": ["A", "B"], "eligible_pool": MINIMUM_POOL - 1,
                     "offered_eligible": offered}
                    for skill, offered in skills
                ]
            },
        }

    rows = [
        row("X1", "A", "A", [("shared", 0), ("high_fanout", 2), ("shared", 0)]),
        row("X2", "A", "A", [("shared", 0)]),
        row("X3", "A", "B", [("low_fanout", 0)]),
        row("X4", "B", "B", [("shared", 0)]),
    ]
    selection, diagnostics = _stratified_scenarios(world, rows, 2)
    assert [(item.student, item.prerequisite) for item in selection] == [
        ("X1", "high_fanout"), ("X4", "shared"),
    ]
    assert diagnostics["candidates"] == 4
    assert diagnostics["candidate_intersections"] == 3
    assert diagnostics["skipped"]["limit"] == ["X2", "X3"]
    assert _stratified_scenarios(world, rows[::-1], 2) == (selection, diagnostics)
    coverage = {"generation_candidates": [
        {"skill": "low_fanout", "dependents": 1},
        {"skill": "high_fanout", "dependents": 9},
        {"skill": "shared", "dependents": 2},
    ]}
    ranked = _rank_targets(rows, coverage)
    assert [(item["skill"], item["distinct_learners_blocked"]) for item in ranked] == [
        ("shared", 3), ("high_fanout", 1), ("low_fanout", 1),
    ]
