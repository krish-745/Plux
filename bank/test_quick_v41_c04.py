from collections import Counter
from fractions import Fraction

from bank.families.quick_check import DECIMAL_INSTRUCTION, DECIMAL_PLACES, numeric_key
from bank.families.quick_v41_c04 import gen


def test_each_generated_answer_matches_independent_check_and_tolerance():
    items = gen.generate()
    assert len(items) == 42
    assert Counter(item["tests"][0]["skill"] for item in items) == dict.fromkeys(gen.SKILLS, 6)
    assert len({item["question_text"] for item in items}) == len(items)

    for item in items:
        skill = item["tests"][0]["skill"]
        variant = 1 if ("In a " in item["question_text"] or
                        "For a Memcached trace" in item["question_text"]) else 0
        case = gen._build(skill, variant, int(item["difficulty_raw"] == 9) + 2 * int(item["difficulty_raw"] == 12))
        key = Fraction(item["answer"])
        assert item["format"] == "numeric"
        assert case.result == case.checked
        assert item["answer"] == numeric_key(case.checked)
        assert item["key_receipt"]["value"] == str(case.checked)
        assert item["tolerance"] == (0.5 * 10 ** -DECIMAL_PLACES if "." in item["answer"] else 0)
        step = Fraction(1, 10 ** DECIMAL_PLACES) if "." in item["answer"] else Fraction(1)
        tolerance = Fraction(str(item["tolerance"]))
        assert abs(key - case.checked) <= tolerance
        assert abs((key - step) - key) > tolerance
        assert abs((key + step) - key) > tolerance
        assert set(item["hint"]) == {"nudge", "step"}
        assert item["source_kind"] == "generated"
        assert not item["needs_figure"]
        assert item["solution"].count("The result is") == 1
        if skill == "x_caching_and_cdn_memcached":
            assert "." in item["answer"]
            assert DECIMAL_INSTRUCTION in item["question_text"]


def test_all_skipped_unit_requires_human_judgment():
    assert "x_behavioural_collaboration" not in gen.SKILLS
