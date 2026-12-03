from collections import Counter
from decimal import Decimal

from bank.common import check_item
from bank.families.quick_t192_c02.gen import BUILDERS, FAMILY, generate
from kg.gates.g1_shape import check


def test_chunk_has_three_distinct_checked_numeric_items_per_unit():
    items = generate()
    assert set(BUILDERS) == {
        "x_pr_workflow", "x_prompt_injection", "x_reading_arxiv_papers", "x_solid_dip",
        "x_solid_isp", "x_solid_lsp", "x_solid_ocp", "x_star_method",
    }
    assert Counter(item["tests"][0]["skill"] for item in items) == dict.fromkeys(BUILDERS, 3)
    assert len(items) == 24
    assert len({item["question_text"] for item in items}) == len(items)
    assert len({item["id"] for item in items}) == len(items)

    for item in items:
        assert not check_item(item)
        assert not check(dict(item, kind="question", source="generated"), item)
        assert item["format"] == "numeric"
        assert item["tolerance"] == 0
        assert item["answer"] == item["key_receipt"]["value"]
        assert item["answer_value"] == float(item["answer"])
        assert set(item["hint"]) == {"nudge", "step"}
        assert item["hint"]["nudge"] and item["hint"]["step"]
        assert item["solution"].endswith(f"The result is {item['answer']}.")
        key = Decimal(item["answer"])
        assert abs((key - 1) - key) > Decimal(str(item["tolerance"]))
        assert abs((key + 1) - key) > Decimal(str(item["tolerance"]))


def test_keys_match_independent_builder_checks_and_stems_are_distinct():
    items = generate()
    for item in items:
        skill = item["tests"][0]["skill"]
        variant = int(item["id"][-2:]) - 1
        case = list(BUILDERS[skill]())[variant]
        assert case.result == case.checked
        assert item["answer"] == str(case.checked)
