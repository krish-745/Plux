from copy import deepcopy

import pytest

from evals import data_quality


@pytest.fixture(scope="module")
def baseline():
    return data_quality.collect()


def test_seed_inventory_and_release_identity(baseline):
    assert baseline["bank"]["release_sha_matches"]
    assert sum(baseline["bank"]["questions_by_source"].values()) == 11129
    assert baseline["bank"]["machine_checked_by_source"]["pyq"] == 278
    goals = baseline["bank"]["by_goal"]
    assert (len(goals["goal_software_engineer"]["priority_units"]),
            goals["goal_software_engineer"]["priority_with_three"]) == (61, 61)
    assert (len(goals["goal_ai_engineer"]["priority_units"]),
            goals["goal_ai_engineer"]["priority_with_three"]) == (58, 58)
    assert baseline["generated_keys"] == {"recorded_code_keys": 4496, "mismatch_ids": []}
    assert baseline["provenance"]["notes_with_text"] == 4970
    locations = baseline["note_citations"]["locations"]
    assert locations["within_source_page_count"] == 4908
    assert locations["outside_source_page_count"] == 1
    assert len(baseline["question_followup"]["pyq_review_ids"]["key_only"]) == 418
    courses = {row["code"]: row for row in baseline["programme_coverage"]["CSE"]["courses"]}
    assert courses["CSX19"]["notes"] == 2
    assert courses["CSX20"]["notes"] == 2
    assert courses["CSX16"]["notes"] == 2
    assert courses["CSX19"]["pyqs"] == 57
    result = data_quality.checks(baseline)
    assert result["DQ-11"]["status"] == "PASS"
    assert result["DQ-06"]["status"] == "BLOCKED"
    assert result["DQ-10"]["status"] == "FAIL"


@pytest.mark.parametrize("corruption", ["missing_goal", "empty_goal", "stale_hash"])
def test_dq11_rejects_incomplete_or_stale_evidence(baseline, corruption):
    changed = deepcopy(baseline)
    bank = changed["bank"]
    if corruption == "missing_goal":
        del bank["by_goal"]["goal_ai_engineer"]
    elif corruption == "empty_goal":
        bank["by_goal"]["goal_software_engineer"]["units"] = 0
    else:
        bank["release_sha_matches"] = False
    assert data_quality.checks(changed)["DQ-11"]["status"] == "FAIL"


def test_cycle_detector_distinguishes_loop_from_dag():
    assert data_quality.cyclic_nodes([("a", "b"), ("b", "c"), ("a", "b")]) == 0
    assert data_quality.cyclic_nodes([("a", "b"), ("b", "a"), ("q", "r")]) == 2
