import json
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator

from bank.scripts.design_ranges.check import REUSE_RULES, RULES, SCHEMA, evaluate

HERE = Path(__file__).parent
FIXTURES = HERE / "fixtures"
CASES = json.loads((FIXTURES / "cases.json").read_text())


def fixture(name):
    return json.loads((FIXTURES / f"{name}.json").read_text())


def test_export_contract_is_valid_json_schema():
    Draft202012Validator.check_schema(SCHEMA)


@pytest.mark.parametrize("case", CASES, ids=[item["id"] for item in CASES])
def test_reference_design(case):
    document = fixture(case["base"])
    if "at" in case:
        node = document
        for key in case["at"][:-1]:
            node = node[key]
        key = case["at"][-1]
        if "value" in case:
            node[key] = case["value"]
        else:
            del node[key]
    reusable = case["base"] == "component"
    result = evaluate(document, reusable=reusable)
    expected = set(case.get("fails", ()))
    actual = {key for key, check in result["checks"].items() if not check["passed"]}
    assert result["errors"] == []
    assert actual == expected
    assert result["passed"] is (not expected)
    assert (result["score"] == 100) is (not expected)
    assert result["checks"].keys() == (RULES | REUSE_RULES if reusable else RULES).keys()
    assert all(check["range"] and check["source"] for check in result["checks"].values())
    if case["id"] == "disabled-contrast":
        assert result["checks"]["variant_ranges"]["measured"]["failures"] == {"disabled": ["contrast"]}


@pytest.mark.parametrize("document", [
    {},
    {"version": 1, "tokens": {}, "frames": [], "components": []},
    {"version": 1, "tokens": {"paper": "#FFFFFF"}, "components": [],
     "frames": [{"id": "empty", "fill": "paper", "spacing": [], "layers": []}]},
])
def test_blank_scores_zero(document):
    result = evaluate(document, reusable=True)
    assert not result["passed"]
    assert result["score"] == 0
    assert result["errors"]


def test_duplicate_frame_does_not_count_as_another_screen():
    document = fixture("component")
    document["frames"][1]["id"] = document["frames"][0]["id"]
    result = evaluate(document, reusable=True)
    assert not result["passed"]
    assert result["score"] == 0
    assert result["errors"][0]["path"] == "/frames"


def test_dangling_instance_cannot_count_toward_reuse():
    document = fixture("component")
    document["frames"][0]["layers"][0]["component_ref"] = "missing"
    result = evaluate(document, reusable=True)
    assert not result["passed"]
    assert result["score"] == 0
    assert result["errors"][0]["path"] == "/frames/0/layers/0"


def test_body_required_for_reading_task():
    document = fixture("card")
    document["frames"][0]["layers"][1]["role"] = "label"
    result = evaluate(document, required=["line_length"], require_body=True)
    assert result["checks"]["line_length"]["measured"] == []
    assert result["score"] == 0


def test_type_scale_limits_size_count_even_with_valid_ratios():
    document = fixture("card")
    paragraph = document["frames"][0]["layers"][1]
    for size in (32, 48, 64):
        document["frames"][0]["layers"].append({**paragraph, "id": f"large-{size}", "size": size})
    result = evaluate(document, required=["type_scale"])
    assert not result["passed"]
    assert result["checks"]["type_scale"]["measured"][0]["value"]["sizes"] == [16, 20, 24, 32, 48, 64]


def test_nonfinite_coordinates_fail_validation():
    document = fixture("card")
    document["frames"][0]["layers"][0]["x"] = float("nan")
    assert evaluate(document)["score"] == 0
