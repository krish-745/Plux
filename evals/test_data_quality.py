import json
from copy import deepcopy

import pytest

from evals import data_quality


RELEASE_EXPECTATIONS = {
    "bank v37": {
        "questions_by_source": {"assignment": 756, "derived": 1635, "generated": 4963, "pyq": 3268, "tutorial": 507},
        "recorded_code_keys": 4496,
        "machine_checked_pyqs": 278,
        "notes_with_text": 4978,
        "pyq_review": {"key_only": 418, "missing_context": 688, "objective_with_stored_key": 43},
    },
    "bank v51": {
        "questions_by_source": {"assignment": 756, "derived": 1635, "generated": 10017, "pyq": 3268, "tutorial": 507},
        "recorded_code_keys": 9550,
        "machine_checked_pyqs": 278,
        "notes_with_text": 4987,
        "pyq_review": {"key_only": 393, "missing_context": 680, "objective_with_stored_key": 58},
    },
    "bank v52": {
        "questions_by_source": {"assignment": 756, "derived": 1635, "generated": 10017, "pyq": 3268, "tutorial": 507},
        "recorded_code_keys": 9550,
        "machine_checked_pyqs": 278,
        "notes_with_text": 4987,
        "pyq_review": {"key_only": 376, "missing_context": 677, "objective_with_stored_key": 61},
    },
    "bank v53": {
        # Recounted after revising the quick-check choices. Inventory and trust counts are unchanged.
        "questions_by_source": {"assignment": 756, "derived": 1635, "generated": 10224, "pyq": 3268, "tutorial": 507},
        "recorded_code_keys": 9757,
        "machine_checked_pyqs": 306,
        "notes_with_text": 4987,
        "pyq_review": {"key_only": 304, "missing_context": 670, "objective_with_stored_key": 39},
    },
    "bank v54": {
        "questions_by_source": {"assignment": 756, "derived": 1635, "generated": 10224, "pyq": 3268, "tutorial": 507},
        "recorded_code_keys": 9757,
        "machine_checked_pyqs": 306,
        "notes_with_text": 4987,
        "pyq_review": {"key_only": 304, "missing_context": 670, "objective_with_stored_key": 39},
    },
    "bank v55": {
        "questions_by_source": {"assignment": 756, "derived": 1635, "generated": 10224, "pyq": 3268, "tutorial": 507},
        "recorded_code_keys": 9757,
        "machine_checked_pyqs": 306,
        "notes_with_text": 4987,
        "pyq_review": {"key_only": 304, "missing_context": 670, "objective_with_stored_key": 39},
    },
    "bank v56": {
        "questions_by_source": {"assignment": 756, "derived": 1635, "generated": 10224, "pyq": 3268, "tutorial": 507},
        "recorded_code_keys": 9757,
        "machine_checked_pyqs": 306,
        "notes_with_text": 4987,
        "pyq_review": {"key_only": 304, "missing_context": 670, "objective_with_stored_key": 39},
    },
}


@pytest.fixture(scope="module")
def baseline():
    return data_quality.collect()


def test_seed_inventory_and_release_identity(baseline):
    release = baseline["bank"]["release"]
    assert release in RELEASE_EXPECTATIONS, (
        f"Unknown packaged bank release {release!r}; add that release's row to RELEASE_EXPECTATIONS."
    )
    expected = RELEASE_EXPECTATIONS[release]
    assert baseline["bank"]["release_sha_matches"]
    assert baseline["bank"]["questions_by_source"] == expected["questions_by_source"]
    assert baseline["bank"]["machine_checked_by_source"]["pyq"] == expected["machine_checked_pyqs"]
    goals = baseline["bank"]["by_goal"]
    assert (len(goals["goal_software_engineer"]["priority_units"]),
            goals["goal_software_engineer"]["priority_with_three"]) == (61, 61)
    assert (len(goals["goal_ai_engineer"]["priority_units"]),
            goals["goal_ai_engineer"]["priority_with_three"]) == (58, 58)
    assert baseline["generated_keys"]["recorded_code_keys"] == expected["recorded_code_keys"]
    assert baseline["generated_keys"]["mismatch_ids"] == []
    assert baseline["provenance"]["notes_with_text"] == expected["notes_with_text"]
    locations = baseline["note_citations"]["locations"]
    assert locations["within_source_page_count"] == 4908
    assert locations["outside_source_page_count"] == 1
    pyq_queues = baseline["question_followup"]["pyq_review_ids"]
    assert {reason: len(ids) for reason, ids in pyq_queues.items()} == expected["pyq_review"]
    courses = {row["code"]: row for row in baseline["programme_coverage"]["CSE"]["courses"]}
    assert courses["CSX19"]["notes"] == 2
    assert courses["CSX20"]["notes"] == 2
    assert courses["CSX16"]["notes"] == 2
    assert courses["CSX19"]["pyqs"] == 57
    for programme, (total, codes) in {
        "CSE": (129, ("CSX10", "CSX11", "CSX14", "CSX21", "CSX22", "CSX25", "CSX27")),
        "AI & DS": (126, ("CSX10", "CSX11", "CSX14", "CSX21", "CSX25", "CSX28")),
    }.items():
        programme_courses = baseline["programme_coverage"][programme]["courses"]
        with_notes = {row["code"] for row in programme_courses if row["notes"]}
        assert (len(with_notes), len(programme_courses)) == (30, total)
        assert set(codes) <= with_notes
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


def test_question_evidence_uses_requested_release_manifest(tmp_path, monkeypatch):
    manifest_path = tmp_path / "bank_v56.json"
    manifest_path.write_text(json.dumps({
        "version": "bank v56",
        "bank_sha": "test-sha",
        "go_no_go": {"goals": [{"goal": "goal_test", "units": 2}]},
        "gates": {},
    }), encoding="utf-8")
    seed = {
        graph: {"kg_questions": [], "kg_edges": [], "kg_goals": []}
        for graph in data_quality.GRAPHS
    }
    monkeypatch.setattr(data_quality.release, "bank_sha", lambda _graphs: "test-sha")

    evidence = data_quality.question_evidence(seed, {}, str(manifest_path))

    assert evidence["release"] == "bank v56"
    assert evidence["release_goal_units"] == {"goal_test": 2}
