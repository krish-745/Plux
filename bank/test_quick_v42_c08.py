import json
from pathlib import Path

from bank.common import check_item
from kg.gates.g1_shape import check as g1
from bank.families.quick_v42_c08 import gen


def test_generated_items_have_independent_keys_and_exact_tolerances():
    items = gen.generate()
    assert len(items) == 18
    assert len({item["question_text"] for item in items}) == len(items)
    for item, row in zip(items, gen.DATA, strict=True):
        skill, stem, key, solution, h1, h2, method, builder, checker = row
        expected = checker()
        assert builder() == expected == key
        assert item["answer"] == (str(key) if isinstance(key, int) else f"{key:.4f}")
        assert item["key_receipt"] == {"method": method, "value": str(key)}
        assert item["tests"] == [{"skill": skill, "w": 1.0}]
        assert set(item["hint"]) == {"nudge", "step"}
        assert item["hint"]["nudge"] and item["hint"]["step"]
        assert solution in item["solution"]
        assert item["format"] == "numeric"
        assert item["tolerance"] == (0 if isinstance(key, int) else 0.00005)
        delta = 1 if isinstance(key, int) else 0.0001
        assert abs((float(item["answer"]) + delta) - float(item["answer"])) > item["tolerance"]
        assert abs((float(item["answer"]) - delta) - float(item["answer"])) > item["tolerance"]
        assert not check_item(item)
        assert not g1({**item, "kind": "question", "source": "generated"}, item)


def test_packaged_jsonl_matches_generation_and_has_three_per_skill():
    items = gen.generate()
    path = Path("bank/out/quick_v42_c08.jsonl")
    packaged = [json.loads(line) for line in path.read_text().splitlines()]
    assert packaged == sorted(items, key=lambda item: item["id"])
    from collections import Counter
    assert Counter(item["tests"][0]["skill"] for item in packaged) == {
        "complex_networks": 3,
        "computer_registers": 3,
        "concurrency_control_locking": 3,
        "constituency_parsing": 3,
        "continuity_one_var": 3,
        "control_hazards_branch_prediction": 3,
    }
