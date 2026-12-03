from collections import Counter
from decimal import Decimal
from unittest.mock import patch

from bank.families.quick_check import DECIMAL_PLACES, numeric_key
from bank.families.quick_v41_c02 import gen


def test_generated_items_have_independently_checked_numeric_keys_and_tight_tolerance():
    cases = {}

    def record(skill, builder):
        def remember(rng, level):
            case = builder(rng, level)
            cases[skill, case.prompt] = case
            return case
        return remember

    builders = {skill: record(skill, builder) for skill, builder in gen.BUILDERS.items()}
    alternates = {skill: record(skill, builder) for skill, builder in gen.ALTERNATES.items()}
    with patch.object(gen, "BUILDERS", builders), patch.object(gen, "ALTERNATES", alternates):
        items = gen.generate(0)

    assert len(items) == 30
    assert Counter(item["tests"][0]["skill"] for item in items) == dict.fromkeys(gen.BUILDERS, 6)
    assert len({item["question_text"] for item in items}) == len(items)
    for item in items:
        case = cases[item["tests"][0]["skill"], item["question_text"].removesuffix(
            f" Enter the answer as a decimal rounded to {DECIMAL_PLACES} places."
        )]
        expected = numeric_key(case.checked)
        assert case.result == case.checked
        assert item["format"] == "numeric"
        assert item["answer"] == expected
        assert item["key_receipt"] == {"method": case.method, "value": str(case.checked)}
        assert item["hint"]["nudge"] and item["hint"]["step"]
        step = Decimal(1).scaleb(-DECIMAL_PLACES) if "." in expected else Decimal(1)
        tolerance = Decimal(str(item["tolerance"]))
        assert tolerance == (step / 2 if "." in expected else 0)
        key = Decimal(expected)
        assert abs((key - step) - key) > tolerance
        assert abs((key + step) - key) > tolerance
