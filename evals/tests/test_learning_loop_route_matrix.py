"""Check every selectable programme/goal pair against the live runtime graph."""
import os

import pytest

from evals.learning_loop.route_matrix import build_route_matrix
from evals.metamorphic import run as meta


def test_all_advertised_programme_goal_routes(tmp_path, monkeypatch):
    if not os.environ.get("P1_TEST_DB_ADMIN") or not os.environ.get("P1_TEST_DB"):
        pytest.skip("Set a disposable P1_TEST_DB_ADMIN and P1_TEST_DB to run the route matrix")
    monkeypatch.setenv("P1_DATA_DIR", str(tmp_path))
    assert meta._ensure_env_and_db(), "Disposable PostgreSQL server is unavailable"
    report = build_route_matrix(meta.build_world())

    assert report["counts"]["programmes"] == 7
    assert report["counts"]["goals"] == 9
    assert report["counts"]["pairs"] == 63
    assert len(report["pairs"]) == report["counts"]["programmes"] * report["counts"]["goals"]

    pairs_by_goal = {}
    for pair in report["pairs"]:
        pairs_by_goal.setdefault(pair["goal_id"], set()).add(pair["plan_mode"])
        assert pair["no_checkable_subject_count"] == (
            pair["subjects_total"] - pair["checkable_subject_count"]
        )
        assert pair["checkable_subject_count"] == len(pair["checkable_subject_codes"])
        assert pair["target_material_count"] <= pair["target_material_considered"]
        assert pair["target_note_rows"] >= 0 and pair["target_resource_rows"] >= 0
    assert all(len(modes) == 1 for modes in pairs_by_goal.values())
    assert {goal for goal, modes in pairs_by_goal.items() if modes == {"weekly"}} == {
        "GOAL_AI", "GOAL_GATE_CS", "GOAL_QUANT", "GOAL_SDE",
    }
    assert {goal for goal, modes in pairs_by_goal.items() if modes == {"guidance"}} == {
        "GOAL_CIVIL_SERVICES", "GOAL_FINANCE", "GOAL_HIGHER_STUDIES",
    }
    assert {goal for goal, modes in pairs_by_goal.items() if modes == {"outside"}} == {
        "GOAL_DESIGNER", "GOAL_FOUNDER",
    }
    assert set(report["counts"]["unsupported_zero_target_goals"]) == {
        "GOAL_CIVIL_SERVICES", "GOAL_FINANCE", "GOAL_HIGHER_STUDIES",
    }
    assert report["counts"]["zero_checkable_pairs"] == sum(
        pair["checkable_subject_count"] == 0 for pair in report["pairs"]
    )
