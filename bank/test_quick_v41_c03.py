from collections import Counter
from unittest.mock import patch

from bank.common import check_item
from bank.families.quick_check import DECIMAL_INSTRUCTION, numeric_key
from bank.families.quick_v41_c03 import gen as family


def test_numeric_items_have_independent_keys_and_exact_adjacent_tolerance():
    cases = {}

    def record(skill, builder):
        def remember(rng, level):
            case = builder(rng, level)
            cases[skill, case.prompt] = case
            return case
        return remember

    with (
        patch.object(family, "BUILDERS", {skill: record(skill, builder) for skill, builder in family.BUILDERS.items()}),
        patch.object(family, "ALTERNATES", {skill: record(skill, builder) for skill, builder in family.ALTERNATES.items()}),
    ):
        items = family.generate(0)

    assert all(item["format"] == "numeric" for item in items)
    assert len({item["question_text"] for item in items}) == len(items)
    counts = Counter(item["tests"][0]["skill"] for item in items)
    assert counts == {skill: 6 for skill in family.BUILDERS}
    assert all(count >= 3 for count in counts.values())

    for item in items:
        skill = item["tests"][0]["skill"]
        prompt = item["question_text"].removesuffix(DECIMAL_INSTRUCTION)
        case = cases[skill, prompt]
        assert case.result == case.checked
        assert item["answer"] == numeric_key(case.checked)
        step = 1 if "." not in item["answer"] else 10 ** -len(item["answer"].split(".", 1)[1])
        assert item["tolerance"] == (0 if step == 1 else step / 2)
        key = float(item["answer"])
        assert abs((key + step) - key) > item["tolerance"]
        assert abs((key - step) - key) > item["tolerance"]
        assert not check_item(item)
        assert item["hint"]["nudge"] and item["hint"]["step"]
        assert item["tests"][0]["skill"] == skill


def test_every_generated_skill_is_a_unit_id_and_has_six_items():
    items = family.generate(37)
    expected = set(family.BUILDERS)
    assert {item["tests"][0]["skill"] for item in items} == expected
    assert Counter(item["tests"][0]["skill"] for item in items) == {skill: 6 for skill in expected}
