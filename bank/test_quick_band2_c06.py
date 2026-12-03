import json
from collections import Counter
from pathlib import Path

import pytest

from bank.common import check_item
from bank.families.quick_band2_c06.gen import FAMILY, generate

EXPECTED = ['x_html_semantics', 'x_javascript_and_dom_events', 'x_monitoring_prometheus_grafana', 'x_node_js_express', 'x_normalization_1nf_bcnf', 'x_oop_principles_encapsulation', 'x_oop_principles_inheritance', 'x_pattern_recognition']
RAWS = [9]


def test_three_checks_cover_each_requested_unit():
    items = generate(seed=0)
    assert Counter(item["tests"][0]["skill"] for item in items) == dict.fromkeys(EXPECTED, 3)
    assert len({item["id"] for item in items}) == len(items)
    assert len({item["question_text"] for item in items}) == len(items)
    for item in items:
        assert not check_item(item)
        assert item["format"] == "numeric"
        assert item["difficulty_raw"] in RAWS and item["difficulty_raw"] == sum(item["difficulty_parts"].values())
        assert item["tolerance"] == 0
        assert item["answer"] == item["key_receipt"]["value"]
        assert item["checked_by"] != item["key_receipt"]["method"]
        assert float(item["answer"]) == item["answer_value"]
        assert set(item["hint"]) == {"nudge", "step"}
        assert item["answer"] not in item["hint"]["nudge"].split()


def test_generated_rows_match_stored_rows_and_are_deterministic():
    items = generate(seed=0)
    assert items == generate(seed=0)
    with pytest.raises(ValueError):
        generate(seed=1)
    output = Path(__file__).parent / "out" / f"{FAMILY}.jsonl"
    rows = [json.loads(line) for line in output.read_text(encoding="utf-8").splitlines()]
    assert rows == sorted(items, key=lambda item: item["id"])


def test_hand_checked_keys():
    answers = {item["id"]: item["answer"] for item in generate(seed=0)}
    assert answers["g_quick_band2_c06_x_oop_principles_inheritance_02"] == "4"
    assert answers["g_quick_band2_c06_x_html_semantics_02"] == "1"
    assert answers["g_quick_band2_c06_x_monitoring_prometheus_grafana_01"] == "183"
