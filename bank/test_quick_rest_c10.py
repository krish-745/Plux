import json
from collections import Counter
from decimal import Decimal
from pathlib import Path

from bank.common import check_item
from bank.families.quick_rest_c10.gen import CASES, FAMILY, generate, independent_reference
from kg.gates.g1_shape import check


def test_covered_leaf_set_counts_keys_and_shape():
    items = generate()
    expected = {
        "fnd_problem_solution_traction_slides": 3,
        "fnd_recruiting_interviewees": 3,
        "fnd_saying_no": 3,
        "fnd_scoping_an_mvp": 3,
        "fnd_shipping_fast": 3,
        "fnd_synthesis_and_affinity_mapping": 3,
        "fnd_the_mom_test": 3,
    }
    assert Counter(item["tests"][0]["skill"] for item in items) == expected
    assert set(CASES) == set(expected)
    assert len(items) == 21
    assert len({item["id"] for item in items}) == len(items)
    assert len({item["question_text"] for item in items}) == len(items)

    for item in items:
        skill = item["tests"][0]["skill"]
        variant = int(item["id"][-2:]) - 1
        case = CASES[skill][variant]
        reference = independent_reference(skill, case)
        answer = Decimal(item["answer"])
        assert case.result == reference
        assert item["answer"] == item["key_receipt"]["value"] == str(reference)
        assert item["answer_value"] == float(answer)
        assert item["tolerance"] == 0
        assert abs((answer + 1) - answer) > Decimal(str(item["tolerance"]))
        assert abs((answer - 1) - answer) > Decimal(str(item["tolerance"]))
        assert not check_item(item)
        assert not check(dict(item, kind="question", source="generated"), item)
        assert set(item["hint"]) == {"nudge", "step"}
        assert item["solution"].endswith(f"The result is {item['answer']}.")


def test_jsonl_is_deterministic_and_matches_generation():
    path = Path(__file__).with_name("out") / f"{FAMILY}.jsonl"
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    expected = sorted(generate(), key=lambda item: item["id"])
    assert rows == expected
    serialized = "".join(json.dumps(item, ensure_ascii=False, sort_keys=True) + "\n" for item in expected)
    assert path.read_bytes() == serialized.encode("utf-8")
