import json
from collections import Counter
from decimal import Decimal
from pathlib import Path

from bank.common import check_item
from bank.families.quick_band3_c04.gen import FAMILY, ROUND_SENTENCE, generate


EXPECTED = {
    "nonparametric_density_estimation", "orthogonal_subspaces_projection", "partial_derivatives",
    "pigeonhole_principle", "posterior_predictive", "probability_inequalities",
    "simple_partial_multiple_correlation", "span_linear_independence",
}


def test_three_medium_checks_per_requested_skill():
    items = generate(seed=0)
    assert Counter((item["tests"][0]["skill"], "medium") for item in items) == {
        (skill, "medium"): 3 for skill in EXPECTED
    }
    assert len(items) == 24
    assert len({item["id"] for item in items}) == len(items)
    assert len({item["question_text"] for item in items}) == len(items)
    for item in items:
        assert not check_item(item)
        assert item["difficulty_raw"] == 8
        assert item["difficulty_parts"] == {"concepts": 2, "length": 2, "insight": 2, "calculation": 2}
        assert item["answer"] == item["key_receipt"]["value"]
        assert item["checked_by"] != item["key_receipt"]["method"]
        assert len(item["tests"]) == 1 and item["tests"][0]["skill"] in EXPECTED
        assert set(item["hint"]) == {"nudge", "step"}
        assert item["tolerance"] == (0.005 if "." in item["answer"] else 0)
        assert float(item["answer"]) == item["answer_value"]
        if item["tolerance"]:
            assert item["question_text"].endswith(ROUND_SENTENCE)
            assert Decimal(item["answer"]).as_tuple().exponent == -2


def test_generated_rows_match_stored_rows_and_precision_tolerance():
    items = generate(seed=0)
    output = Path(__file__).parent / "out" / f"{FAMILY}.jsonl"
    rows = [json.loads(line) for line in output.read_text(encoding="utf-8").splitlines()]
    assert rows == sorted(items, key=lambda item: item["id"])
    for item in rows:
        answer = Decimal(item["answer"])
        tolerance = Decimal(str(item["tolerance"]))
        assert abs(Decimal(str(item["answer_value"])) - answer) <= tolerance
        assert abs((answer + tolerance) - answer) <= tolerance
        assert abs((answer - tolerance) - answer) <= tolerance
        assert not abs((answer + tolerance + Decimal("0.000001")) - answer) <= tolerance


def test_representative_hand_calculations():
    answers = {item["id"]: item["answer"] for item in generate(seed=0)}
    assert answers["g_quick_band3_c04_pigeonhole_principle_01"] == "9"
    assert answers["g_quick_band3_c04_pigeonhole_principle_03"] == "12"
    assert answers["g_quick_band3_c04_probability_inequalities_02"] == "25"
    assert answers["g_quick_band3_c04_simple_partial_multiple_correlation_01"] == "0.59"
