from collections import Counter
from fractions import Fraction
from unittest.mock import patch

from bank.families.quick_check import generate as generate_cases
from bank.families.quick_v41_c11 import gen


def test_all_keys_match_independent_checks_and_tolerances():
    cases = {}

    def record(skill, builder):
        def remember(rng, level):
            case = builder(rng, level)
            cases[skill, case.prompt] = case
            return case
        return remember

    with (
        patch.object(gen, "BUILDERS", {skill: record(skill, builder) for skill, builder in gen.BUILDERS.items()}),
        patch.object(gen, "ALTERNATES", {skill: record(skill, builder) for skill, builder in gen.ALTERNATES.items()}),
    ):
        items = generate_cases(gen.FAMILY, gen.BUILDERS, gen.ALTERNATES, 0)

    assert len({item["question_text"] for item in items}) == len(items)
    assert Counter(item["tests"][0]["skill"] for item in items) == dict.fromkeys(gen.BUILDERS, 6)
    for item in items:
        skill = item["tests"][0]["skill"]
        case = cases[skill, item["question_text"]]
        key = Fraction(item["answer"])
        assert item["format"] == "numeric"
        assert case.result == case.checked
        assert key == case.checked
        assert item["key_receipt"] == {"method": case.method, "value": str(case.checked)}
        assert Fraction(str(item["tolerance"])) == 0
        assert abs((key - 1) - key) > Fraction(str(item["tolerance"]))
        assert abs((key + 1) - key) > Fraction(str(item["tolerance"]))


def test_every_chunk_unit_has_six_numeric_items():
    items = gen.generate(0)
    counts = Counter(item["tests"][0]["skill"] for item in items)
    assert set(counts) == set(gen.BUILDERS)
    assert all(count >= 3 for count in counts.values())
