import json
from collections import Counter
from decimal import Decimal
from pathlib import Path

from bank.common import check_item
from bank.families.quick_rest_c03.gen import BUILDERS, FAMILY, PINNED, generate
from kg.gates.g1_shape import check


def test_residual_leaves_have_independently_checked_numeric_items():
    items = generate()
    assert set(BUILDERS) == {"db_architecture", "dbms_vs_files", "denormalization", "denotational_axiomatic_intro", "diagonalization_halting", "direct_contrapositive_proof", "flynn_taxonomy", "grammar_transformations"} == set(PINNED)
    assert Counter(item["tests"][0]["skill"] for item in items) == dict.fromkeys(BUILDERS, 3)
    assert len(items) == 3 * len(BUILDERS)
    assert len({item["question_text"] for item in items}) == len(items)
    assert len({item["id"] for item in items}) == len(items)

    for item in items:
        skill = item["tests"][0]["skill"]
        variant = int(item["id"][-2:]) - 1
        case = list(BUILDERS[skill]())[variant]
        answer = Decimal(item["answer"])
        assert case.result == case.checked == PINNED[skill][variant]
        assert item["answer"] == item["key_receipt"]["value"] == str(case.checked)
        assert item["answer_value"] == float(answer)
        assert item["tolerance"] == 0
        assert abs(answer + 1 - answer) > Decimal(str(item["tolerance"]))
        assert abs(answer - 1 - answer) > Decimal(str(item["tolerance"]))
        assert not check_item(item)
        assert not check(dict(item, kind="question", source="generated"), item)
        assert set(item["hint"]) == {"nudge", "step"}
        assert len(item["hint"]["nudge"].split()) <= 35
        assert len(item["hint"]["step"].split()) <= 80
        assert item["solution"].endswith(f"The result is {item['answer']}.")


def test_output_is_deterministic_jsonl_and_unique_from_older_quick_stems():
    out = Path(__file__).with_name("out")
    path = out / f"{FAMILY}.jsonl"
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    assert rows == sorted(generate(), key=lambda item: item["id"])
    new_stems = {item["question_text"] for item in rows}
    for older in sorted(out.glob("quick_*.jsonl")):
        if older != path:
            old_stems = {json.loads(line)["question_text"] for line in older.read_text(encoding="utf-8").splitlines()}
            assert not new_stems.intersection(old_stems)
