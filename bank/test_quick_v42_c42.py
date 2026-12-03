import re
from collections import Counter

from bank.families.quick_v42_c42.gen import FAMILY, generate


def test_chunk_items_have_independent_keys_tight_tolerances_and_hint_rungs():
    items = generate()
    assert len(items) == len({item["question_text"] for item in items})
    counts = Counter(item["tests"][0]["skill"] for item in items)
    assert set(counts) == {
        "transforms_3d",
        "translation_schemes",
        "transmission_media",
        "turing_machine_basics",
        "type_checking",
        "unification",
        "uniform_cost_search",
        "universal_tm",
    }
    assert all(c >= 3 for c in counts.values())
    for item in items:
        assert item["family"] == FAMILY
        assert item["format"] == "numeric"
        assert float(item["answer"]) == item["answer_value"]
        assert item["key_receipt"]["value"] == item["answer"]
        assert set(item["hint"]) == {"nudge", "step"}
        assert item["solution"].endswith(f"The result is {item['answer']}.")
        assert not re.search(r"grading|grader|\bgrade\b", item["question_text"].lower())
        places = len(item["answer"].split(".")[1]) if "." in item["answer"] else 0
        unit = 10 ** -places
        expect = 0 if places == 0 else 0.5 * unit
        assert item["tolerance"] == expect
        if places:
            assert f"rounded to {places} decimal places" in item["question_text"]
        key = float(item["answer"])
        assert abs((key + unit) - key) > item["tolerance"]
        assert abs((key - unit) - key) > item["tolerance"]
