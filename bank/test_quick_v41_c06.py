import json
from collections import Counter
from fractions import Fraction
from unittest.mock import patch

import bank.common
from bank.families.quick_v41_c06 import gen as family


def test_numeric_items_match_independent_checks_and_have_coverage():
    for seed in (0, 37, 192):
        cases = {}

        def record(skill, builder):
            def remember(rng, level):
                case = builder(rng, level)
                cases[skill, case.prompt] = case
                return case

            return remember

        with (
            patch.object(family, "BUILDERS", {
                skill: record(skill, builder) for skill, builder in family.BUILDERS.items()
            }),
            patch.object(family, "ALTERNATES", {
                skill: record(skill, builder) for skill, builder in family.ALTERNATES.items()
            }),
        ):
            items = family.generate(seed)

        assert len({item["question_text"] for item in items}) == len(items)
        assert all(item["format"] == "numeric" for item in items)
        counts = Counter(item["tests"][0]["skill"] for item in items)
        assert set(counts) == set(family.BUILDERS)
        assert all(count >= 3 for count in counts.values())

        for item in items:
            skill = item["tests"][0]["skill"]
            case = cases[skill, item["question_text"]]
            key = Fraction(item["answer"])
            assert case.result == case.checked
            assert key == case.checked
            assert item["tolerance"] == 0
            assert item["answer_value"] == int(key)
            assert abs((key - 1) - key) > item["tolerance"]
            assert abs((key + 1) - key) > item["tolerance"]
            assert item["key_receipt"] == {
                "method": case.method,
                "value": str(case.checked),
            }
            assert item["source_kind"] == "generated"
            assert not item["needs_figure"]
            assert set(item["hint"]) == {"nudge", "step"}
            assert item["solution"]


def test_generated_output_is_deterministic_and_matches_packaged_file(tmp_path):
    first = family.generate(0)
    second = family.generate(0)
    assert first == second

    with patch.object(bank.common, "OUT", tmp_path):
        generated = bank.common.write_items(family.FAMILY, first).read_bytes()
    packaged = (bank.common.ROOT / "bank" / "out" / f"{family.FAMILY}.jsonl").read_bytes()
    assert generated == packaged
    assert all(json.loads(line)["format"] == "numeric" for line in packaged.splitlines())
