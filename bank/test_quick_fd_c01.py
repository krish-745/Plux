import json
from collections import Counter
from pathlib import Path

from bank.common import check_item
from bank.families.quick_fd_c01.gen import FAMILY, generate


OUT = Path(__file__).parent / "out" / f"{FAMILY}.jsonl"
EXPECTED = {
    ("fnd_a_first_version_iterating", "medium"): 3,
    ("fnd_a_first_version_iterating", "hard"): 3,
    ("fnd_early_adopters", "medium"): 3,
    ("fnd_getting_users_communities", "medium"): 3,
    ("fnd_market_segmentation", "medium"): 3,
    ("fnd_prioritising_roadmaps", "medium"): 3,
    ("fnd_saying_no", "medium"): 3,
}


def _encoded(items):
    return "".join(json.dumps(item, ensure_ascii=False, sort_keys=True) + "\n"
                   for item in sorted(items, key=lambda item: item["id"])).encode("utf-8")


def test_seed_zero_is_positional_and_deterministic():
    first = generate(0)
    second = generate(seed=0)
    assert first == second
    assert _encoded(first) == _encoded(second)
    assert OUT.read_bytes() == _encoded(first)


def test_all_requested_bands_have_three_native_questions():
    items = generate(seed=0)
    bands = Counter((item["tests"][0]["skill"], item["difficulty_raw"] and
                     ("medium" if item["difficulty_raw"] == 8 else "hard")) for item in items)
    assert bands == EXPECTED
    assert len(items) == 21
    assert len({item["question_text"] for item in items}) == len(items)


def test_items_have_exact_leaf_receipts_hints_and_valid_shape():
    items = generate(seed=0)
    assert all(not errors for item in items for errors in [check_item(item)])
    for item in items:
        skill = item["tests"][0]["skill"]
        assert item["tests"] == [{"skill": skill, "w": 1.0}]
        assert item["key_receipt"]["value"] == item["answer"]
        assert item["key_receipt"]["method"].startswith("independent:")
        assert item["hint"]["nudge"].strip()
        assert item["hint"]["step"].strip()
        assert item["hint"]["nudge"] != item["hint"]["step"]
        assert item["format"] == "numeric"
        assert item["answer"] == str(int(item["answer"]))
        assert item["tolerance"] == 0
