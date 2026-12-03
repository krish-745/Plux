import json
from collections import Counter
from pathlib import Path

from bank.families.quick_v41_c30 import gen
from kg.gates.g1_shape import check as g1


def test_chunk_items_are_independently_checkable_and_pass_g1():
    cases = gen.cases()
    items = gen.generate()
    assert len(items) == len(cases) == 24
    assert len({item["question_text"] for item in items}) == len(items)
    assert set(Counter(case["skill"] for case in cases).values()) == {3}
    for case, item in zip(cases, items, strict=True):
        key = float(item["answer"])
        assert case["result"] == case["checked"]
        assert abs(key - float(case["checked"])) <= item["tolerance"]
        places = case["places"]
        unit = 10 ** -places if places else 1
        assert abs((key - unit) - float(case["checked"])) > item["tolerance"]
        assert abs((key + unit) - float(case["checked"])) > item["tolerance"]
        assert item["tests"][0]["skill"] == case["skill"]
        assert item["tests"][0]["skill"] in {
            "x_tf_idf", "x_time_series_prophet", "x_timed_dsa", "x_token_security",
            "x_tool_function_calling", "x_transfer_learning", "x_transformers_vit", "x_two_tower_models"
        }
        assert not g1({**item, "kind": "question", "source": "generated"}, item)


def test_packaged_jsonl_matches_generation():
    items = gen.generate()
    path = Path(__file__).parent / "out" / "quick_v41_c30.jsonl"
    rows = [json.loads(line) for line in path.read_text().splitlines()]
    assert rows == items
