import json
from collections import Counter
from decimal import Decimal
from pathlib import Path

from bank.common import check_item
from bank.families.quick_rest_c07.gen import BUILDERS, FAMILY, generate
from kg.gates.g1_shape import check


def test_leaf_set_keys_shape_and_numeric_tolerance():
    expected = {
        "des_showing_uncertainty": [2, 2, 2],
        "des_size_and_weight": [1, 1, 1],
        "des_the_mom_test": [2, 2, 2],
        "des_tool_and_capability_descriptions": [2, 2, 2],
        "fnd_a_first_version_iterating": [2, 2, 1],
        "fnd_clickable_mockups_figma": [1, 2, 2],
        "fnd_collecting_feedback": [2, 1, 3],
        "fnd_common_investor_questions": [1, 2, 2],
    }
    items = generate()
    assert Counter(item["tests"][0]["skill"] for item in items) == dict.fromkeys(expected, 3)
    assert len({item["question_text"] for item in items}) == len(items)
    assert len({item["id"] for item in items}) == len(items)
    for item in items:
        skill = item["tests"][0]["skill"]
        variant = int(item["id"][-2:]) - 1
        case = list(BUILDERS[skill]())[variant]
        answer = Decimal(item["answer"])
        assert case.result == case.checked == expected[skill][variant]
        assert item["answer"] == item["key_receipt"]["value"] == str(case.checked)
        assert item["answer_value"] == float(answer)
        assert item["tolerance"] == 0
        assert abs((answer + 1) - answer) > Decimal(str(item["tolerance"]))
        assert abs((answer - 1) - answer) > Decimal(str(item["tolerance"]))
        assert not check_item(item)
        assert not check(dict(item, kind="question", source="generated"), item)
        assert set(item["hint"]) == {"nudge", "step"}
        assert item["solution"].endswith(f"The result is {item['answer']}.")


def test_generated_output_is_deterministic_jsonl():
    path = Path(__file__).with_name("out") / f"{FAMILY}.jsonl"
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    assert rows == sorted(generate(), key=lambda item: item["id"])
