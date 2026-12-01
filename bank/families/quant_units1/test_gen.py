import json
from pathlib import Path
import bank.common as common
from bank.common import check_item, check_spread
from bank.families.quant_units1.core import GROUPS
from .gen import build, generate

FAMILY = Path(__file__).parent.name

def test_generated_items_validate_and_cover_spread():
    items = generate(0)
    assert len(items) == len(GROUPS[FAMILY]) * 12
    assert all(not check_item(it) for it in items)
    assert check_spread(items) == []
    assert len({it["question_text"] for it in items}) == len(items)

def test_independent_checks_and_seed_determinism():
    rows = build(0)
    assert all(spec["check"]() for _, spec in rows)
    assert generate(4) == generate(4)

def test_pinned_output_matches_seed_zero():
    expected = b"".join(json.dumps(it, ensure_ascii=False, sort_keys=True).encode("utf-8") + b"\n" for it in sorted(generate(0), key=lambda x: x["id"]))
    assert expected == (common.OUT / f"{FAMILY}.jsonl").read_bytes()
