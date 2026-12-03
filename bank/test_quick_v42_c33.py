from collections import Counter

from bank.families.quick_v42_c33.gen import FAMILY, generate


def test_chunk_items_have_independent_keys_tight_tolerances_and_hint_rungs():
    items = generate()
    assert len(items) == len({item["question_text"] for item in items})
    counts = Counter(item["tests"][0]["skill"] for item in items)
    assert set(counts) == {
        "range_null_space",
        "reaching_definitions",
        "recognizable_decidable",
        "recursion_call_stack",
        "recursion_with_explicit_stack",
        "recursive_descent",
        "red_black_trees",
        "regex_automata_equivalence",
    }
    assert all(c >= 3 for c in counts.values())
    for item in items:
        assert item["family"] == FAMILY
        assert item["format"] == "numeric"
        assert item["tolerance"] == 0
        assert float(item["answer"]) == item["answer_value"]
        assert item["key_receipt"]["value"] == item["answer"]
        assert set(item["hint"]) == {"nudge", "step"}
        assert item["solution"].endswith(f"The result is {item['answer']}.")
        assert "grad" not in item["question_text"].lower()
        key = int(item["answer"])
        assert abs((key + 1) - key) > item["tolerance"]
        assert abs((key - 1) - key) > item["tolerance"]
