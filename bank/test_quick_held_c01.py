from collections import Counter
import json

from bank.families.quick_held_c01 import gen


def test_held_chunk_has_independent_keys_distinct_stems_and_tight_integer_keys():
    items = gen.generate()
    assert items == gen.generate()
    assert len(items) == 21
    assert len({item["question_text"] for item in items}) == len(items)
    counts = Counter(item["tests"][0]["skill"] for item in items)
    expected = {
        "programming_paradigms_overview", "c_error_handling", "c_file_open_close",
        "knn_classifier", "rnn_intro", "attention_intro", "virtualization_basics",
    }
    assert set(counts) == expected
    assert all(counts[skill] == 3 for skill in expected)
    for item in items:
        assert item["format"] == "numeric"
        assert item["tolerance"] == 0
        assert float(item["answer"]) == item["answer_value"]
        assert item["key_receipt"]["value"] == item["answer"]
        key = float(item["answer"])
        tolerance = item["tolerance"]
        assert abs(key - float(item["answer"])) <= tolerance
        assert abs((key + 1) - float(item["answer"])) > tolerance
        assert abs((key - 1) - float(item["answer"])) > tolerance
        assert set(item["hint"]) == {"nudge", "step"}
        assert item["solution"].endswith(f"The result is {item['answer']}.")


def test_generated_jsonl_is_deterministic_and_matches_generator():
    first = sorted(gen.generate(), key=lambda item: item["id"])
    rendered = "".join(json.dumps(item, ensure_ascii=False, sort_keys=True) + "\n" for item in first)
    second = sorted(gen.generate(), key=lambda item: item["id"])
    rendered_again = "".join(json.dumps(item, ensure_ascii=False, sort_keys=True) + "\n" for item in second)
    assert rendered == rendered_again
    assert gen.OUT.read_text(encoding="utf-8") == rendered
