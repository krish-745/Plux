from collections import Counter
from decimal import Decimal
from bank.families.quick_v41_c24 import gen
from kg.gates.g1_shape import check as g1


def test_numeric_items_match_independent_checks_and_exact_tolerances():
    items = gen.generate()
    cases_by_answer = {
        (case.skill, gen._format(case.value, case.places)): case
        for group in (builder() for builder in gen.BUILDERS.values())
        for case in group
    }
    assert len(items) == 21
    assert Counter(item["tests"][0]["skill"] for item in items) == dict.fromkeys(gen.SKILLS, 3)
    assert len({item["question_text"] for item in items}) == len(items)

    for item in items:
        skill = item["tests"][0]["skill"]
        case = cases_by_answer[skill, item["answer"]]
        assert case.value == case.checked
        assert item["key_receipt"]["value"] == item["answer"]
        assert item["format"] == "numeric"
        assert item["source_kind"] == "generated"
        assert item["hint"]["nudge"] and item["hint"]["step"]
        assert item["solution"]
        assert not g1({**item, "kind": "question", "source": "generated"}, item)

        places = case.places
        tolerance = Decimal(str(item["tolerance"]))
        expected_tolerance = Decimal("0.5") * (Decimal(10) ** -places) if places else Decimal(0)
        assert tolerance == expected_tolerance
        key = Decimal(item["answer"])
        step = Decimal(10) ** -places if places else Decimal(1)
        for adjacent in (key - step, key + step):
            assert abs(adjacent - key) > tolerance


def test_prompt_injection_is_explicitly_outside_numeric_coverage():
    assert "x_prompt_injection" not in gen.BUILDERS
