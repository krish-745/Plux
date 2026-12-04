"""Contract checks for the deterministic numeric checks in chunk C20."""
from collections import Counter
from decimal import Decimal
import re

from bank.families.quick_v41_c20.gen import CASES, FAMILY, generate
from kg.gates.g1_shape import check


EXPECTED = {
    "x_model_serving_torchserve": ["128.00", "37.50", "14.29"],
    "x_model_serving_triton": ["3.00", "3.00", "3.00"],
    "x_multi_agent_systems": ["2.500", "2.083", "1.818"],
    "x_multimodal_clip": ["0.596", "0.500", "0.548"],
    "x_multimodal_ocr": ["25.00", "12.50", "12.50"],
    "x_news_feed": ["0.73", "0.68", "0.66"],
    "x_nlp_tasks_classification": ["0.800", "0.800", "0.700"],
    "x_nlp_tasks_summarization": ["0.75", "0.50", "0.60"],
}


def test_each_key_matches_independent_unit_oracle_and_g1():
    items = generate()
    assert len(items) == 24
    assert set(EXPECTED) == set(CASES)
    counts = Counter(item["tests"][0]["skill"] for item in items)
    assert counts == {skill: 3 for skill in CASES}
    assert len({item["question_text"] for item in items}) == len(items)

    for skill, expected_keys in EXPECTED.items():
        rows = [item for item in items if item["tests"][0]["skill"] == skill]
        for item, expected in zip(rows, expected_keys, strict=True):
            assert item["answer"] == expected
            assert item["key_receipt"]["value"] == expected
            # Each question states the requested decimal precision, including
            # whole-number answers such as the Triton batch count.
            places = int(re.search(r"rounded to (\d+) decimal places", item["question_text"])[1])
            expected_tolerance = Decimal(5).scaleb(-(places + 1))
            assert Decimal(str(item["tolerance"])) == expected_tolerance
            assert Decimal(str(item["answer_value"])) == Decimal(expected)
            assert not check({**item, "kind": "question", "source": "generated"}, item)
            assert item["solution"] and len(item["hint"]["nudge"]) and len(item["hint"]["step"])


def test_numeric_tolerance_boundary_and_adjacent_unit_conventions():
    """The accepted interval is inclusive at ± tolerance; one full last-place unit fails."""
    for item in generate():
        places = int(re.search(r"rounded to (\d+) decimal places", item["question_text"])[1])
        key = Decimal(item["answer"])
        tolerance = Decimal(str(item["tolerance"]))
        unit = Decimal(1).scaleb(-places)
        assert tolerance == unit / 2
        assert abs((key + tolerance) - key) <= tolerance
        assert abs((key - tolerance) - key) <= tolerance
        assert abs((key + unit) - key) > tolerance
        assert abs((key - unit) - key) > tolerance


def test_family_is_numeric_only_and_unit_ids_are_preserved_as_skills():
    for item in generate():
        skill = item["tests"][0]["skill"]
        assert skill in CASES
        assert item["format"] == "numeric"
        assert item["family"] == FAMILY
        assert item["id"].startswith(f"g_{FAMILY}_{skill}_")
