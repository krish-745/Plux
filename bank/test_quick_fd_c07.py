import json
from collections import Counter
from pathlib import Path

import pytest

from bank.common import band, check_item, item_graph
from bank.families.quick_fd_c07.gen import FAMILY, generate


EXPECTED = {
    "des_keyboard_navigation": {"medium": 3},
    "des_screen_readers": {"medium": 3},
    "des_prototyping_transitions": {"medium": 3, "hard": 3},
    "des_interactive_prototypes": {"medium": 3, "hard": 3},
    "des_visual_hierarchy_proximity": {"medium": 3, "hard": 3},
}


def test_generation_coverage_shape_receipts_and_determinism():
    items = generate(0)
    assert items == generate(seed=0)
    assert len(items) == 24
    assert len({item["id"] for item in items}) == len(items)
    assert len({item["question_text"] for item in items}) == len(items)
    counts = Counter((item["tests"][0]["skill"], band(item["difficulty_raw"])) for item in items)
    assert counts == Counter({(skill, level): n for skill, bands in EXPECTED.items() for level, n in bands.items()})
    for item in items:
        assert not check_item(item)
        assert item_graph(item) == "design"
        skill = item["tests"][0]["skill"]
        assert item["id"].startswith(f"g_{FAMILY}_{skill}_")
        assert item["checked_by"] != item["key_receipt"]["method"]
        assert item["key_receipt"]["method"] == f"independent: {item['checked_by']}"
        assert item["answer"] == item["key_receipt"]["value"]
        assert item["tolerance"] == 0
        assert float(item["answer"]) == item["answer_value"]
        assert set(item["hint"]) == {"nudge", "step"}
        assert item["hint"]["nudge"] != item["hint"]["step"]
        assert "options" not in item  # numeric items have no positional key balance.
        assert item["solution"].strip() and "result is" in item["solution"]
    with pytest.raises(ValueError):
        generate(1)


def test_stored_rows_are_exactly_deterministic_output():
    items = generate(seed=0)
    path = Path(__file__).parent / "out" / f"{FAMILY}.jsonl"
    stored = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    assert stored == sorted(items, key=lambda item: item["id"])
    expected_bytes = "".join(json.dumps(item, ensure_ascii=False, sort_keys=True) + "\n" for item in stored).encode("utf-8")
    assert path.read_bytes() == expected_bytes


def test_band_parts_and_numeric_tolerance_are_exact():
    for item in generate(seed=0):
        raw = item["difficulty_raw"]
        assert (raw, item["difficulty_parts"]) in (
            (8, {"concepts": 2, "length": 2, "insight": 2, "calculation": 2}),
            (12, {"concepts": 3, "length": 3, "insight": 3, "calculation": 3}),
        )
        answer = float(item["answer"])
        assert abs(answer - answer) <= item["tolerance"]
        assert abs((answer + 1) - answer) > item["tolerance"]
        assert abs((answer - 1) - answer) > item["tolerance"]
