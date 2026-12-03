import json
from pathlib import Path

from bank.families.quick_v42_c09 import gen


def test_generated_items_have_independent_keys_and_exact_numeric_contract():
    items = gen.generate()
    assert len(items) == 15
    assert len({item["question_text"] for item in items}) == len(items)
    assert {item["tests"][0]["skill"] for item in items} == {
        "csg", "cyk_parsing", "data_communication_basics", "dataflow_framework", "db_security_users"
    }
    for item in items:
        assert item["format"] == "numeric"
        assert item["id"].startswith("g_quick_v42_c09_")
        assert set(item["hint"]) == {"nudge", "step"}
        assert item["key_receipt"]["value"] == item["answer"]
        assert item["answer_value"] == float(item["answer"])
        assert item["tolerance"] == (0.005 if "." in item["answer"] else 0)
        unit = 0.01 if "." in item["answer"] else 1
        key = float(item["answer"])
        assert abs((key - unit) - key) > item["tolerance"]
        assert abs((key + unit) - key) > item["tolerance"]
        # Independent family-specific recomputation from the explicit stem parameters.
        skill = item["tests"][0]["skill"]
        if skill == "csg":
            n = int(item["question_text"].split("length at most ")[1].split()[0]) // 2
            expected = n
        elif skill == "cyk_parsing":
            n = int(item["question_text"].split("length ")[1].split()[0])
            expected = n * (n + 1) // 2
        elif skill == "data_communication_basics":
            words = item["question_text"].split()
            bandwidth, snr = int(words[5]), int(words[11].split(":")[0])
            from math import log2
            expected = round(bandwidth * log2(1 + snr), 2)
        elif skill == "dataflow_framework":
            n = int(item["question_text"].split("chain of ")[1].split()[0])
            expected = n + 1
        else:
            nums = [int(word) for word in item["question_text"].split() if word.isdigit()]
            initial, granted, revoked = nums[0], nums[1], nums[2]
            expected = initial + granted - revoked
        assert float(item["answer"]) == expected
        assert item["solution"] and item["checked_by"] and not item["needs_figure"]


def test_packaged_lines_match_generated_items():
    path = Path(__file__).parent / "out" / "quick_v42_c09.jsonl"
    rows = [json.loads(line) for line in path.read_text().splitlines()]
    assert rows == gen.generate()
