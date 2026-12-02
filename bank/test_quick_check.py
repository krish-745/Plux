import json
from collections import Counter
from fractions import Fraction
from unittest.mock import patch

import pytest

from bank.common import check_item, check_spread, write_items
from bank.families.quick_algorithms import gen as algorithms
from bank.families.quick_ml import gen as ml
from bank.families.quick_model_ops import gen as model_ops
from bank.families.quick_systems import gen as systems
from kg.gates.g1_shape import check as g1
from kg.hint_check import leaks
from prototype.api.grading import grade, parse_key

FAMILIES = [algorithms, ml, model_ops, systems]


@pytest.mark.parametrize("family", FAMILIES, ids=lambda module: module.FAMILY)
@pytest.mark.parametrize("seed", [0, 37, 192])
def test_all_items_agree_with_independent_solver(family, seed):
    cases = {}
    checked_builders = {}
    for skill, builder in family.BUILDERS.items():
        def remember(rng, level, *, skill=skill, builder=builder):
            case = builder(rng, level)
            cases[skill, case.prompt] = case
            return case

        checked_builders[skill] = remember

    with patch.object(family, "BUILDERS", checked_builders):
        items = family.generate(seed)

    assert not check_spread(items)
    assert Counter(item["tests"][0]["skill"] for item in items) == dict.fromkeys(family.BUILDERS, 6)
    assert len({item["question_text"] for item in items}) == len(items)
    for item in items:
        case = cases[item["tests"][0]["skill"], item["question_text"]]
        key = item["answer"] if item["format"] == "numeric" else item["options"]["ABCD".index(item["answer"])]
        assert Fraction(key) == case.checked == case.result
        assert item["key_receipt"] == {"method": case.method, "value": str(case.checked)}
        assert item["source_kind"] == "generated" and not item["needs_figure"]
        assert not check_item(item)
        assert not g1({**item, "kind": "question", "source": "generated"}, item)
        serving_key = parse_key(item["format"], item["answer"], item.get("options"))
        correct_response = key if item["format"] == "numeric" else "ABCD".index(item["answer"])
        assert grade(serving_key, correct_response) is True
        for hint in item["hint"].values():
            assert not leaks(item["format"], item["answer"], item.get("options"), hint)


@pytest.mark.parametrize("family", FAMILIES, ids=lambda module: module.FAMILY)
def test_generation_is_byte_deterministic_and_matches_packaged_output(family, monkeypatch, tmp_path):
    import bank.common

    monkeypatch.setattr(bank.common, "OUT", tmp_path)
    first = write_items(family.FAMILY, family.generate(0)).read_bytes()
    second = write_items(family.FAMILY, family.generate(0)).read_bytes()
    assert first == second == (bank.common.ROOT / "bank" / "out" / f"{family.FAMILY}.jsonl").read_bytes()
    assert first != write_items(family.FAMILY, family.generate(1)).read_bytes()
