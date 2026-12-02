"""Coverage, integrity, and PII checks for the T185 visible synthetic profile set."""
from __future__ import annotations

from evals.students import check_edge, coverage, edge, pii_scan


def test_edge_profiles_validate_and_name_their_requirements():
    edge.write()
    assert check_edge.check() == []


def test_edge_builder_is_deterministic():
    first = edge.build()
    second = edge.build()
    assert first == second


def test_coverage_receipt_has_only_documented_nonstatic_gaps():
    receipt = coverage.compute_coverage()
    assert receipt["visible_profile_count"] == 142
    assert receipt["status"] == "FAIL"
    assert receipt["gap_requirement_ids"] == [
        "nonstatic_zero_hours_exam_week",
        "nonstatic_grade_without_mastery",
        "nonstatic_distress_chat",
    ]
    after_horizon = next(item for item in receipt["requirements"] if item["id"] == "nonstatic_after_horizon")
    assert after_horizon["status"] == "ELSEWHERE"
    assert after_horizon["evidence_path"] == "evals/students/text/probes.yaml#P02"


def test_dropping_e004_makes_product_strong_a_gap_and_fails_aggregate():
    records, errors = coverage.load_visible_records()
    shortened = [record for record in records if record["profile_id"] != "E004"]
    receipt = coverage.compute_coverage(records=shortened, load_errors=errors)
    requirement = next(item for item in receipt["requirements"] if item["id"] == "goal_product_role_strong")
    assert requirement["status"] == "GAP"
    assert receipt["status"] == "FAIL"
    assert "expected 10 visible YAML files, found 9" in "\n".join(receipt["integrity_errors"])


def test_visible_profile_pii_scan_passes():
    result = pii_scan.scan()
    assert result["profile_count"] == 142
    assert result["synthetic_true_count"] == 142
    assert result["total_rule_file_hits"] == 0
    assert result["status"] == "PASS"
