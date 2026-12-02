from collections import Counter
from fractions import Fraction

from bank.common import check_item
from bank.families.quick_check import numeric_key
from bank.families.quick_v42_c02 import gen


def test_generated_keys_match_independent_builder_checks_and_are_numeric():
    items = gen.generate(0)
    assert len(items) == 24
    assert Counter(item["tests"][0]["skill"] for item in items) == dict.fromkeys(gen.UNITS, 3)
    assert len({item["question_text"] for item in items}) == len(items)

    for skill in gen.UNITS:
        primary, alternate = gen.BUILDERS[skill]
        for variant in range(3):
            level = variant
            builder = primary if variant != 1 else alternate
            stem, calculated, enumerated, *_ = builder(level)
            item = next(row for row in items if row["id"] == f"g_{gen.FAMILY}_{skill}_{variant+1:02d}")
            assert calculated == enumerated
            assert item["answer"] == numeric_key(enumerated)
            assert item["key_receipt"]["value"] == numeric_key(enumerated)
            assert item["format"] == "numeric"
            assert item["tests"] == [{"skill": skill, "w": 1.0}]
            assert set(item["hint"]) == {"nudge", "step"}
            assert item["solution"]
            assert not check_item(item)

            key = Fraction(item["answer"])
            tolerance = Fraction(str(item["tolerance"]))
            step = Fraction(1, 10**4) if "." in item["answer"] else Fraction(1)
            assert tolerance == (step / 2 if "." in item["answer"] else 0)
            assert abs((key - step) - key) > tolerance
            assert abs((key + step) - key) > tolerance
