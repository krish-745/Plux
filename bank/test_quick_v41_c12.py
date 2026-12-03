import json
from collections import Counter
from fractions import Fraction

from bank.families.quick_v41_c12 import gen
from kg.gates.g1_shape import check as g1


def _packaged_items():
    path = gen.__file__.replace("families/quick_v41_c12/gen.py", "out/quick_v41_c12.jsonl")
    with open(path, encoding="utf-8") as source:
        return [json.loads(line) for line in source if line.strip()]


def test_each_numeric_key_matches_its_independent_check():
    cases = gen.build_cases()
    items = {item["id"]: item for item in _packaged_items()}
    assert len(items) == len(cases)
    for index, case in enumerate(cases, start=1):
        item = items[f"g_{gen.FAMILY}_{case.skill}_{index:02d}"]
        assert case.answer == case.checked
        assert Fraction(item["answer"]) == case.checked
        assert item["key_receipt"]["value"] == str(case.checked)
        assert item["format"] == "numeric"
        assert item["tolerance"] == 0
        assert item["tests"][0]["skill"] == case.skill


def test_tolerance_rejects_one_unit_above_and_below_each_key():
    for item in _packaged_items():
        key = Fraction(item["answer"])
        tolerance = Fraction(str(item["tolerance"]))
        for candidate in (key - 1, key + 1):
            assert abs(candidate - key) > tolerance


def test_stems_are_unique_and_covered_units_have_three_items():
    items = _packaged_items()
    assert len({item["question_text"] for item in items}) == len(items)
    counts = Counter(item["tests"][0]["skill"] for item in items)
    assert set(counts.values()) == {3}
    assert set(counts) == {
        "x_ensemble_methods_stacking", "x_er_modelling", "x_event_loop",
        "x_exchange_argument", "x_experiment_tracking_reproducibility",
    }


def test_every_item_has_two_hint_rungs_and_a_solution():
    for item in _packaged_items():
        assert set(item["hint"]) == {"nudge", "step"}
        assert item["solution"]


def test_production_g1_accepts_every_packaged_item():
    for item in _packaged_items():
        assert not g1({**item, "kind": "question", "source": "generated"}, item)
