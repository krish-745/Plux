import json
from collections import Counter
from decimal import Decimal
from fractions import Fraction
from pathlib import Path

from bank.common import check_item
from bank.families.quick_band3_c14.gen import FAMILY, generate


EXPECTED = {
    "programmable_logic_devices", "proof_by_contradiction", "protection_mechanisms", "pthreads",
    "query_optimization", "randomized_quicksort", "range_null_space", "register_allocation",
}


def test_three_medium_checks_cover_each_requested_leaf():
    items = generate(seed=0)
    assert Counter(item["tests"][0]["skill"] for item in items) == dict.fromkeys(EXPECTED, 3)
    assert len(items) == 24
    assert len({item["id"] for item in items}) == len(items)
    assert len({item["question_text"] for item in items}) == len(items)
    for item in items:
        assert not check_item(item)
        assert item["format"] == "numeric"
        assert item["difficulty_raw"] == 8
        assert item["difficulty_parts"] == {"concepts": 2, "length": 2, "insight": 2, "calculation": 2}
        assert item["answer"] == item["key_receipt"]["value"]
        assert item["checked_by"] != item["key_receipt"]["method"]
        assert item["key_receipt"]["method"].startswith("independent:")
        assert float(item["answer"]) == item["answer_value"]
        assert set(item["hint"]) == {"nudge", "step"}
        assert item["tests"] == [{"skill": item["id"].removeprefix(f"g_{FAMILY}_").rsplit("_", 1)[0], "w": 1.0}]


def test_generated_rows_match_stored_rows_and_tolerance_is_exact():
    items = generate(seed=0)
    output = Path(__file__).parent / "out" / f"{FAMILY}.jsonl"
    rows = [json.loads(line) for line in output.read_text(encoding="utf-8").splitlines()]
    assert rows == sorted(items, key=lambda item: item["id"])
    for item in items:
        answer = Decimal(item["answer"])
        tolerance = Decimal(str(item["tolerance"]))
        accepts = lambda candidate: abs(candidate - answer) <= tolerance
        assert accepts(answer)
        if tolerance:
            assert accepts(answer + tolerance)
            assert not accepts(answer + tolerance + Decimal("0.000000001"))
        else:
            assert not accepts(answer - 1)
            assert not accepts(answer + 1)
        if item["tests"][0]["skill"] == "randomized_quicksort":
            n = 3 + int(item["id"][-2:])
            exact = sum((Fraction(2, j - i + 1) for i in range(n) for j in range(i + 1, n)), Fraction())
            assert item["answer"].count(".") == 1
            assert len(item["answer"].split(".")[1]) == 2
            assert (exact * 100) % 1 != Fraction(1, 2)


def test_representative_concept_answers():
    answers = {item["id"]: item["answer"] for item in generate(seed=0)}
    assert answers["g_quick_band3_c14_query_optimization_01"] == "10411"
    assert answers["g_quick_band3_c14_randomized_quicksort_01"] == "4.83"
    assert answers["g_quick_band3_c14_range_null_space_02"] == "2"
