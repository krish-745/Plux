import json
from collections import Counter
from decimal import Decimal
from pathlib import Path

from bank.common import check_item
from bank.families.quick_rest_c04.gen import BUILDERS, FAMILY, generate
from kg.gates.g1_shape import check


def test_chunk_has_independently_checked_numeric_items():
    items = generate()
    expected = {
        "graph_minors_wqo": [3, 2, 5],
        "des_a_case_study_outcome": [7, -5, 6],
        "des_a_case_study_problem": [3, 3, 3],
        "des_a_case_study_process": [3, 4, 4],
        "des_assumption_mapping": [2, 3, 2],
        "rice_theorem": [3, 3, 2],
        "nia_motivation": [2, 2, 3],
    }
    assert Counter(item["tests"][0]["skill"] for item in items) == dict.fromkeys(expected, 3)
    assert set(BUILDERS) == set(expected)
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


def test_generated_output_is_committed_and_has_no_older_quick_stems():
    out = Path(__file__).with_name("out")
    path = out / f"{FAMILY}.jsonl"
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    assert rows == sorted(generate(), key=lambda item: item["id"])
    new_stems = {item["question_text"] for item in rows}
    for older in sorted(out.glob("quick_*.jsonl")):
        if older != path:
            assert not new_stems.intersection(json.loads(line)["question_text"] for line in older.read_text().splitlines())
