import json
import os

import pytest

from evals.ps_bundle.run import _once, load_cases


@pytest.mark.parametrize("case_id", ["journey-software-switcher", "journey-quant", "journey-founder"])
def test_saved_journey_is_stable(case_id):
    if not os.environ.get("P1_TEST_DB"):
        pytest.skip("Set P1_TEST_DB to an isolated T188 database to run the student routes")

    case = next(row for row in load_cases() if row["id"] == case_id)
    first, second = _once(case), _once(case)
    assert json.dumps(first, sort_keys=True) == json.dumps(second, sort_keys=True)
    observed = first["observed"]
    assert observed["plan_before"] and observed["proof_before"]
    assert observed["fork_quiz"]["same_snapshot"] and observed["fork_quiz"]["same_quiz"]
    assert observed["fork_quiz"]["plans_differ"]
    assert observed["fork_quiz"]["mastered_topics_repeated"] == []
    for twin in ("strong", "weak"):
        assert observed["stages"][twin]["plan_after"]
        assert observed["stages"][twin]["demonstrate_mastery"]["graded_evidence_persisted"]
    if case_id == "journey-founder":
        assert first["status"] == "FAIL" and not observed["founder_day_available"]
    else:
        assert first["status"] == "PASS", observed
        if case_id == "journey-quant":
            assert observed["quant_mock"]["completed"]
