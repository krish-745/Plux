from collections import Counter

from bank.families.quick_v41_c01 import gen


def test_every_key_matches_independent_check_and_adjacent_values_fail():
    items = gen.generate()
    assert len(items) == 24
    assert Counter(item["tests"][0]["skill"] for item in items) == {skill: 3 for skill in gen.BUILDERS}
    assert len({item["question_text"] for item in items}) == len(items)
    for item in items:
        skill = item["tests"][0]["skill"]
        variant = int(item["id"][-2:]) - 1
        _, result, checked, *_ = gen.BUILDERS[skill](variant)
        key = int(item["answer"])
        assert key == result == checked
        assert item["tolerance"] == 0
        assert abs((key - 1) - key) > item["tolerance"]
        assert abs((key + 1) - key) > item["tolerance"]
        assert set(item["hint"]) == {"nudge", "step"}
        assert item["source_kind"] == "generated" and not item["needs_figure"]
