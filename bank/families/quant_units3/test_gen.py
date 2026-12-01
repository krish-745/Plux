import json
from collections import defaultdict
from pathlib import Path
import bank.common as common
from bank.common import band, check_item, check_spread
from bank.families.cs_automata.gen import hint_leaks
from bank.families.quant_units1.core import GROUPS
from .gen import build, generate

FAMILY = Path(__file__).parent.name

def test_generated_items_validate_and_cover_spread():
    items = generate(0)
    assert len(items) == len(GROUPS[FAMILY]) * 12
    assert all(not check_item(it) for it in items)
    assert check_spread(items) == []
    assert len({it["question_text"] for it in items}) == len(items)

def test_shapes_hints_and_difficulty_are_item_specific():
    rows = build(0)
    by_skill_shape = defaultdict(lambda: {"stems": set(), "nudges": set(), "steps": set()})
    band_level = {"easy": 0, "medium": 1, "hard": 2}
    for item, spec in rows:
        skill = item["tests"][0]["skill"]
        group = by_skill_shape[(skill, spec["shape"])]
        group["stems"].add(item["question_text"])
        group["nudges"].add(item["hint"]["nudge"])
        group["steps"].add(item["hint"]["step"])
        assert band(item["difficulty_raw"]) == {0: "easy", 1: "medium", 2: "hard"}[spec["level"]]
        assert not hint_leaks(item, item["hint"]["nudge"], item["hint"]["step"])
    for skill in GROUPS[FAMILY]:
        for shape in ("numeric", "mcq"):
            group = by_skill_shape[(skill, shape)]
            assert len(group["stems"]) >= 2
            assert len(group["nudges"]) >= 2
            assert len(group["steps"]) >= 2

def test_independent_checks_and_seed_determinism():
    rows = build(0)
    assert all(spec["check"]() for _, spec in rows)
    assert generate(4) == generate(4)

def test_pinned_output_matches_seed_zero():
    expected = b"".join(json.dumps(it, ensure_ascii=False, sort_keys=True).encode("utf-8") + b"\n" for it in sorted(generate(0), key=lambda x: x["id"]))
    assert expected == (common.OUT / f"{FAMILY}.jsonl").read_bytes()
