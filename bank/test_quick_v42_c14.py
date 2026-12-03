from collections import Counter

from bank.families.quick_v42_c14.gen import FAMILY, generate


def test_chunk_items_have_independent_keys_tight_tolerances_and_hint_rungs():
    items = generate()
    assert len(items) == len({item["question_text"] for item in items})
    assert Counter(item["tests"][0]["skill"] for item in items) == {
        "file_operations_access": 3,
        "first_follow_sets": 3,
        "floating_point_ieee754": 3,
        "fol_inference": 3,
        "fol_representation": 3,
        "forward_backward_chaining": 3,
        "frame_allocation_thrashing": 3,
    }
    for item in items:
        assert item["family"] == FAMILY
        assert item["format"] == "numeric"
        assert item["tolerance"] == 0
        assert float(item["answer"]) == item["answer_value"]
        assert item["key_receipt"]["value"] == item["answer"]
        assert set(item["hint"]) == {"nudge", "step"}
        assert item["solution"].endswith(f"The result is {item['answer']}.")
        key = int(item["answer"])
        assert abs((key + 1) - key) > item["tolerance"]
        assert abs((key - 1) - key) > item["tolerance"]
