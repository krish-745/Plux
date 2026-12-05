"""Run the eight Adobe backend cases against the prototype's persisted state."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
from contextlib import redirect_stdout
from pathlib import Path

API = "prototype/api/tests/"
SCORE_REPLAY = API + "test_assessment_score_replay.py"
SCORE_CHECKS = (
    SCORE_REPLAY + "::test_score_correction_crosses_proof_and_moves_a_dependent_from_the_same_snapshot",
    SCORE_REPLAY + "::test_lower_and_stronger_score_corrections_from_one_snapshot",
)
LEVERS = API + "test_levers_router.py"
# Each tuple names the case, the assertions to run, and any remaining acceptance dependency.
CASES = {
    1: (
        "Reduce study time",
        (API + "test_study_hours_edit.py::test_study_hours_only_admin_edit_is_visible_in_the_plan_and_change_card",),
        "Mandatory and exam load and residual shortfall still need a persisted fixture.",
    ),
    2: (
        "Reduce credits or elective slots",
        (LEVERS + "::test_credits_lever_replans_within_the_rules_or_refuses_with_the_best_option",),
        None,
    ),
    3: (
        "Change CGPA eligibility",
        (LEVERS + "::test_cgpa_lever_probe",),
        None,
    ),
    4: (
        "Change a course offering",
        (LEVERS + "::test_offering_lever_valid_and_blocked",),
        "Needs cited offerings and a persisted offering edit replayed across all affected learners.",
    ),
    5: (
        "Enter a low assessment score",
        SCORE_CHECKS,
        None,
    ),
    6: (
        "Enter stronger assessment evidence",
        SCORE_CHECKS + (LEVERS + "::test_stronger_evidence_differs_from_single_score_edit",),
        None,
    ),
    7: (
        "Change the goal",
        (API + "test_goal_graphs_progress.py::test_goal_round_trip_preserves_the_learner_record",),
        None,
    ),
    8: (
        "Build a first plan or report infeasibility",
        (LEVERS + "::test_first_plan_and_an_infeasible_move_have_distinct_outcomes",),
        None,
    ),
}


def digest(value):
    """Hash a receipt value with stable JSON encoding."""
    def encode(model):
        return model.model_dump(mode="json")

    canonical = json.dumps(value, default=encode, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode()).hexdigest()


def receipt(snapshot, result, reason, **observations):
    """Hash persisted inputs and outputs separately so matched arms can be compared."""
    return {
        "snapshot_sha256": digest(snapshot),
        "result_sha256": digest(result),
        "reason": reason,
        **observations,
    }


class Reports:
    def __init__(self):
        self.tests = {}

    def pytest_runtest_logreport(self, report):
        self.tests.setdefault(report.nodeid, []).append(report)

    def case(self, number, title, nodes, dependency):
        reports = [report for node in nodes for report in self.tests.get(node, ())]
        evidence = [
            value
            for report in reports
            if report.when == "call" and report.passed
            for key, value in report.user_properties
            if key == f"adobe_{number}"
        ]
        failures = [node for node in nodes if any(report.failed for report in self.tests.get(node, ()))]
        missing = [node for node in nodes if node not in self.tests]
        skips = [report.longrepr[-1] for report in reports if report.skipped]
        blocked_probes = [item["reason"] for item in evidence if item.get("blocked_by")]
        if failures or missing:
            status, reason = "fail", "Assertions failed or did not run. See pytest output."
        elif skips:
            status, reason = "blocked", " ".join(dict.fromkeys(skips))
        elif blocked_probes:
            status, reason = "blocked", " ".join(dict.fromkeys(blocked_probes))
        elif dependency:
            status, reason = "blocked", dependency
        elif not evidence:
            status, reason = "fail", "The case did not report persisted evidence."
        else:
            status, reason = "pass", evidence[0]["reason"]
        return {
            "case": number,
            "title": title,
            "status": status,
            "reason": reason,
            "evidence": evidence,
            "tests": list(nodes),
            "failed_or_missing_tests": failures + missing,
        }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true", help="Write results as JSON to stdout.")
    parser.add_argument("--require-all", action="store_true", help="Exit nonzero for blocked cases as well as failures.")
    args = parser.parse_args(argv)
    test_db = os.environ.get("P1_TEST_DB", "funda_test_adobe")
    if not re.fullmatch(r"funda_test(?:_[a-z0-9_]+)?", test_db):
        parser.error("P1_TEST_DB must name a disposable funda_test database (for example, funda_test_adobe).")

    os.environ.update(
        P1_TEST_DB=test_db,
        P1_STUDENTS="S014,S026",
        P1_KG_FROM_PG="1",
        ENGINE2_SHADOW="0",
        LLM_FAKE="1",
        LLM_MODEL="",
        LLM_MODELS="",
        EMBEDDING_MODEL="",
        FUNDA_TRACING="off",
        LITELLM_LOCAL_MODEL_COST_MAP="True",
        PYTEST_ADDOPTS="",
        PYTEST_DISABLE_PLUGIN_AUTOLOAD="1",
    )
    os.chdir(Path(__file__).resolve().parents[1])
    from prototype.api.config import get_p1_settings

    os.environ["P1_PRESET"] = get_p1_settings().preset
    import pytest

    reports = Reports()
    nodes = dict.fromkeys(node for _, case_nodes, _ in CASES.values() for node in case_nodes)
    with redirect_stdout(sys.stderr):
        code = pytest.main(["-q", "-rs", "--disable-warnings", "-p", "no:cacheprovider", *nodes], plugins=[reports])
    rows = [reports.case(number, *case) for number, case in CASES.items()]
    if args.json:
        print(json.dumps({"mode": "fake", "cases": rows}, indent=2))
    else:
        for row in rows:
            print(f"{row['case']} {row['status'].upper():7} {row['title']}. {row['reason']}")
    if code or any(row["status"] == "fail" for row in rows):
        return 1
    return 2 if args.require_all and any(row["status"] == "blocked" for row in rows) else 0


if __name__ == "__main__":
    sys.exit(main())
