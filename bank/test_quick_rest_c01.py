import json
from collections import Counter
from decimal import Decimal
from pathlib import Path

from bank.common import check_item
from bank.families.quick_rest_c01.gen import FAMILY, cases, generate
from kg.gates.g1_shape import check


def test_exact_leaves_independent_keys_and_numeric_contract():
    items = generate()
    expected = {
        "adt_interface_vs_implementation": 3,
        "c_file_binary_io": 3,
        "bigdata_applications": 3,
        "cfl_closure_properties": 3,
        "chomsky_hierarchy": 3,
        "chart_choice_principles": 3,
        "church_turing_thesis": 3,
    }
    by_prompt = {(skill, case.prompt): case for skill, case in cases()}
    assert Counter(item["tests"][0]["skill"] for item in items) == expected
    assert len(items) == 21
    assert len({item["id"] for item in items}) == len(items)
    assert len({item["question_text"] for item in items}) == len(items)

    for item in items:
        skill = item["tests"][0]["skill"]
        case = by_prompt[skill, item["question_text"]]
        answer = Decimal(item["answer"])
        assert case.result == case.checked
        assert item["answer"] == item["key_receipt"]["value"] == str(case.checked)
        assert item["answer_value"] == float(answer)
        assert item["tolerance"] == 0
        assert abs(answer - (answer + 1)) > Decimal(str(item["tolerance"]))
        assert abs(answer - (answer - 1)) > Decimal(str(item["tolerance"]))
        assert not check_item(item)
        assert not check(dict(item, kind="question", source="generated"), item)
        assert set(item["hint"]) == {"nudge", "step"}
        assert item["hint"]["nudge"] and item["hint"]["step"]
        assert item["solution"].endswith(f"The result is {item['answer']}.")


def test_generated_output_is_deterministic_jsonl():
    path = Path(__file__).with_name("out") / f"{FAMILY}.jsonl"
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    assert rows == sorted(generate(), key=lambda item: item["id"])
