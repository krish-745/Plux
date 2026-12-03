import json
from collections import Counter
from decimal import Decimal
from pathlib import Path

from bank.common import check_item
from bank.families.quick_check import numeric_key
from bank.families.quick_rest_c02.gen import BUILDERS, FAMILY, generate
from kg.gates.g1_shape import check


def test_remaining_chunk_has_only_supported_leaves_and_independent_numeric_keys():
    items = generate()
    expected_leaves = set(BUILDERS)
    counts = Counter(item["tests"][0]["skill"] for item in items)
    assert set(counts) == expected_leaves
    assert all(count >= 3 for count in counts.values())
    assert len(items) == 24
    assert len({item["question_text"] for item in items}) == len(items)
    assert len({item["id"] for item in items}) == len(items)

    for item in items:
        skill = item["tests"][0]["skill"]
        variant = int(item["id"][-2:]) - 1
        case = list(BUILDERS[skill]())[variant]
        answer = Decimal(item["answer"])
        assert case.result == case.checked == int(answer)
        assert item["answer"] == item["key_receipt"]["value"] == numeric_key(case.checked)
        assert item["answer_value"] == float(answer)
        assert item["tolerance"] == 0
        assert abs(answer + 1 - answer) > Decimal(str(item["tolerance"]))
        assert abs(answer - 1 - answer) > Decimal(str(item["tolerance"]))
        assert not check_item(item)
        assert not check(dict(item, kind="question", source="generated"), item)
        assert set(item["hint"]) == {"nudge", "step"}
        assert item["solution"].endswith(f"The result is {item['answer']}.")


def test_output_is_deterministic_jsonl_with_unique_stems():
    path = Path(__file__).with_name("out") / f"{FAMILY}.jsonl"
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    assert rows == sorted(generate(), key=lambda item: item["id"])
    assert all(row["family"] == FAMILY and row["format"] == "numeric" for row in rows)
    assert len({row["question_text"] for row in rows}) == len(rows)
