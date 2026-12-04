from collections import Counter
from fractions import Fraction
from unittest.mock import patch

from bank.common import check_item
from bank.families.quick_check import DECIMAL_INSTRUCTION, numeric_key
from bank.families.quick_noncs_c01 import gen as family
from kg.gates.g1_shape import check as g1


def test_numeric_items_match_independent_cases_and_g1():
    cases = {}

    def record(skill, builder):
        def remember(rng, level):
            case = builder(rng, level)
            cases[skill, case.prompt] = case
            return case
        return remember

    with (
        patch.object(family, "BUILDERS", {s: record(s, b) for s, b in family.BUILDERS.items()}),
        patch.object(family, "ALTERNATES", {s: record(s, b) for s, b in family.ALTERNATES.items()}),
    ):
        items = family.generate(0)

    assert len({item["question_text"] for item in items}) == len(items)
    counts = Counter(item["tests"][0]["skill"] for item in items)
    assert set(counts) == set(family.SKILLS)
    assert all(count >= 3 for count in counts.values())
    for item in items:
        skill = item["tests"][0]["skill"]
        prompt = item["question_text"].removesuffix(DECIMAL_INSTRUCTION)
        case = cases[skill, prompt]
        assert case.checked == case.result
        assert item["format"] == "numeric"
        assert item["answer"] == numeric_key(case.checked)
        expected_tolerance = 0.5 * 10 ** -4 if "." in item["answer"] else 0
        assert item["tolerance"] == expected_tolerance
        key = Fraction(item["answer"])
        step = Fraction(1, 10**4) if "." in item["answer"] else Fraction(1)
        tolerance = Fraction(str(item["tolerance"]))
        if "." in item["answer"]:
            scaled = case.checked / step
            assert scaled - scaled.numerator // scaled.denominator != Fraction(1, 2)
            assert abs(case.checked-key) <= tolerance
        for adjacent in (key-step, key+step):
            assert abs(adjacent-key) > tolerance
        assert not check_item(item)
        assert not g1({**item, "kind": "question", "source": "generated"}, item)
        assert item["hint"]["nudge"] and item["hint"]["step"]


def test_packaged_output_matches_deterministic_generation():
    from pathlib import Path
    from bank.common import OUT, write_items

    expected = (OUT / f"{family.FAMILY}.jsonl").read_bytes()
    first = write_items(family.FAMILY, family.generate(0)).read_bytes()
    second = write_items(family.FAMILY, family.generate(0)).read_bytes()
    assert first == second == expected
