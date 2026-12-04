import json
from collections import Counter
from decimal import Decimal
from pathlib import Path

from bank.common import check_item
from bank.families.quick_check import DECIMAL_INSTRUCTION, numeric_key
from bank.families.quick_held_c03.gen import BUILDERS, FAMILY, generate
from kg.gates.g1_shape import check


def test_held_prerequisites_have_three_checked_numeric_items_each():
    items = generate()
    expected = {
        "access_control_models": ["2", "1", "3"],
        "buffer_overflow": ["2", "3", "3"],
        "countability": ["18", "22", "34"],
        "decision_tree_id3": ["0.2500", "0.5000", "0.7500"],
        "dimensionality_reduction_intro": ["70", "80", "62.5000"],
        "hill_climbing": ["4", "1", "2"],
        "ip_formulation": ["16", "14", "15"],
        "ml_definition_tasks": ["3", "2", "1"],
        "primal_dual": ["24", "44", "47"],
    }
    assert Counter(item["tests"][0]["skill"] for item in items) == dict.fromkeys(expected, 3)
    assert len({item["question_text"] for item in items}) == len(items)
    assert len({item["id"] for item in items}) == len(items)

    for item in items:
        skill = item["tests"][0]["skill"]
        variant = int(item["id"][-2:]) - 1
        case = list(BUILDERS[skill]())[variant]
        assert not check_item(item)
        assert not check(dict(item, kind="question", source="generated"), item)
        assert item["format"] == "numeric"
        assert case.result == case.checked
        assert item["answer"] == item["key_receipt"]["value"] == numeric_key(case.checked) == expected[skill][variant]
        assert item["answer_value"] == float(item["answer"])
        assert set(item["hint"]) == {"nudge", "step"}
        assert item["solution"].endswith(f'The result is {item["answer"]}.')
        answer = Decimal(item["answer"])
        tolerance = Decimal(str(item["tolerance"]))
        places = max(0, -answer.as_tuple().exponent)
        unit = Decimal(1).scaleb(-places)
        assert tolerance == (unit / 2 if places else 0)
        assert item["question_text"].count(DECIMAL_INSTRUCTION) == bool(places)
        assert all(abs(candidate - answer) > tolerance for candidate in (answer - unit, answer + unit))


def test_generated_output_is_committed_and_has_no_older_quick_stems():
    out = Path(__file__).with_name("out")
    path = out / f"{FAMILY}.jsonl"
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    assert rows == sorted(generate(), key=lambda item: item["id"])
    new_stems = {item["question_text"] for item in rows}
    for older in sorted(out.glob("quick_*.jsonl")):
        if older != path:
            assert not new_stems.intersection(json.loads(line)["question_text"] for line in older.read_text().splitlines())
