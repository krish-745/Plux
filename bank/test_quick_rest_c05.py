import json
from collections import Counter
from decimal import Decimal
from pathlib import Path

from bank.common import check_item
from bank.families.quick_rest_c05.gen import BUILDERS, FAMILY, generate
from kg.gates.g1_shape import check


EXPECTED = {
    "des_conversation_design": [3, 1, 2],
    "des_decisions_and_trade_offs": [3, 2, 3],
    "des_design_critique_round_iterating": [2, 2, 2],
    "des_design_thinking": [3, 1, 4],
    "des_failure_and_hand_off": [3, 2, 2],
    "des_font_pairing": [1, 1, 0],
}


def test_exact_objective_leaf_set_and_independent_keys():
    items = generate()
    assert set(BUILDERS) == set(EXPECTED)
    assert Counter(item["tests"][0]["skill"] for item in items) == dict.fromkeys(EXPECTED, 3)
    assert len({item["question_text"] for item in items}) == len(items)
    assert len({item["id"] for item in items}) == len(items)

    for item in items:
        skill = item["tests"][0]["skill"]
        variant = int(item["id"][-2:]) - 1
        case = list(BUILDERS[skill]())[variant]
        answer = Decimal(item["answer"])
        expected = EXPECTED[skill][variant]
        assert case.result == case.checked == expected
        assert item["answer"] == item["key_receipt"]["value"] == str(expected)
        assert item["answer_value"] == float(answer)
        assert item["tolerance"] == 0
        assert abs((answer + 1) - answer) > Decimal(str(item["tolerance"]))
        assert abs((answer - 1) - answer) > Decimal(str(item["tolerance"]))
        assert not check_item(item)
        assert not check(dict(item, kind="question", source="generated"), item)
        assert set(item["hint"]) == {"nudge", "step"}
        assert item["solution"].endswith(f"The result is {expected}.")


def test_generated_output_has_deterministic_jsonl_parity():
    path = Path(__file__).with_name("out") / f"{FAMILY}.jsonl"
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    assert rows == sorted(generate(), key=lambda item: item["id"])
