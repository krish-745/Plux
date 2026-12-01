import pytest

from kg.audit.bank_sample import IDENTITY, LABELS, score


def records(count=100):
    expected = [
        dict.fromkeys(IDENTITY, "pin") | {
            "question_id": str(i), "trust": "machine-checked", "department": "cs", "format": "mcq",
        }
        for i in range(count)
    ]
    labelled = [row | dict.fromkeys(LABELS, "no") | {"reviewer": "reviewer-1"} for row in expected]
    return expected, labelled


def test_release_score_requires_complete_review_and_accepts_exact_threshold():
    expected, labelled = records()
    for row in labelled[:3]:
        row["wrong_key"] = "yes"
    passed = score(1000, expected, list(reversed(labelled)))
    assert passed["status"] == "pass"
    assert passed["live_wrong_key"]["rate"] == 0.03
    labelled[3]["wrong_key"] = "yes"
    assert score(1000, expected, labelled)["status"] == "fail"
    labelled[3]["wrong_key"] = ""
    labelled[4]["missing_context"] = "unsure"
    result = score(1000, expected, labelled)
    assert result["status"] == "incomplete"
    assert result["live_wrong_key"]["unlabelled"] == 1
    assert result["strata"][0]["missing_context"]["unsure"] == 1


@pytest.mark.parametrize(("field", "value", "error"), [
    ("bank_sha", "stale", "identity"),
    ("question_id", "1", "exact release sample"),
    ("wrong_key", "pass", "verdict"),
    ("reviewer", "  ", "reviewer ID"),
])
def test_release_score_rejects_corrupted_review(field, value, error):
    expected, labelled = records(2)
    labelled[0][field] = value
    with pytest.raises(ValueError, match=error):
        score(20, expected, labelled)


def test_proposed_items_report_errors_without_affecting_the_live_key_gate():
    expected, labelled = records(2)
    expected[0]["trust"] = labelled[0]["trust"] = "proposed"
    labelled[0]["wrong_key"] = "yes"
    result = score(20, expected, labelled)
    assert result["status"] == "pass"
    assert result["totals"]["wrong_key"]["yes"] == 1
    assert result["live_wrong_key"]["yes"] == 0
