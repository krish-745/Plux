import json
from collections import Counter
from fractions import Fraction
from pathlib import Path

from bank.common import band, check_item
from bank.families.quick_probdist_c01.gen import FAMILY, generate


def test_easy_checked_items_for_each_distribution_unit():
    items = generate(0)
    assert Counter(i["tests"][0]["skill"] for i in items) == {
        "binomial_distribution": 3, "geometric_negative_binomial": 3,
        "x_random_variables": 3, "x_distributions_normal_bernoulli_poisson": 3}
    assert len({i["question_text"] for i in items}) == len(items)
    for item in items:
        assert not check_item(item)
        assert band(item["difficulty_raw"]) == "easy"
        assert item["answer"] == item["key_receipt"]["value"]
        assert item["checked_by"] != item["key_receipt"]["method"]
        assert item["tolerance"] == 0 and float(Fraction(item["answer"])) == item["answer_value"]
        assert set(item["hint"]) == {"nudge", "step"}


def test_known_answers():
    keys = {i["id"]: i["answer"] for i in generate(0)}
    assert keys[f"g_{FAMILY}_01"] == "5"        # 20 x 1/4
    assert keys[f"g_{FAMILY}_05"] == "4"        # 1/(1/4)
    assert keys[f"g_{FAMILY}_09"] == "3"        # 0.5 + 0.75 + 1.75
    assert keys[f"g_{FAMILY}_11"] == "12"       # 3 + 9


def test_stored_rows_match():
    rows = (Path(__file__).parent / "out" / f"{FAMILY}.jsonl").read_text(encoding="utf-8").splitlines()
    assert [json.loads(r) for r in rows] == sorted(generate(0), key=lambda i: i["id"])
