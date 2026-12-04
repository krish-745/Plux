import json
import re
from collections import Counter
from fractions import Fraction
from unittest.mock import patch

import pytest

from bank.common import check_item, check_spread, write_items
from bank.families.quick_algorithms import gen as algorithms
from bank.families.quick_check import DECIMAL_INSTRUCTION, numeric_key
from bank.families.quick_graph_terminology import gen as graph_terminology
from bank.families.quick_ml import gen as ml
from bank.families.quick_model_ops import gen as model_ops
from bank.families.quick_systems import gen as systems
from kg.gates.g1_shape import check as g1
from kg.hint_check import leaks
from kg.release import read
from prototype.api.grading import grade, parse_key

FAMILIES = [algorithms, graph_terminology, ml, model_ops, systems]


@pytest.mark.parametrize("family", FAMILIES, ids=lambda module: module.FAMILY)
@pytest.mark.parametrize("seed", [0, 37, 192])
def test_all_items_agree_with_independent_solver(family, seed):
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
        items = family.generate(seed)

    assert not check_spread(items)
    assert Counter(item["tests"][0]["skill"] for item in items) == dict.fromkeys(family.BUILDERS, 6)
    assert len({item["question_text"] for item in items}) == len(items)
    for item in items:
        case = cases[item["tests"][0]["skill"], item["question_text"].removesuffix(DECIMAL_INSTRUCTION)]
        key = item["answer"] if item["format"] == "numeric" else item["options"]["ABCD".index(item["answer"])]
        assert case.checked == case.result
        if item["format"] == "numeric":
            assert key == numeric_key(case.checked)
        else:
            assert Fraction(key) == case.checked
            assert all(Fraction(option) in case.domain for option in item["options"])
            expected = {str(value): reason for value, reason in case.distractors}
            assert all(reason == ("" if option == key else expected[option])
                       for option, reason in zip(item["options"], item["distractor_reasons"], strict=True))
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


def options_only_guess(options):
    """D-S2's fingerprint of the retired arithmetic distractor fallback."""
    choices = {Fraction(option) for option in options}
    matches = []
    for value in choices:
        old_options = dict.fromkeys([value, value + 1, value - 1, value * 2, value + 2])
        if set(list(old_options)[:4]) == choices:
            matches.append(value)
    return matches[0] if len(matches) == 1 else None


def test_each_skill_has_two_stem_shapes_per_difficulty():
    shapes = {}
    for family in FAMILIES:
        for item in family.generate():
            text = item["question_text"].removesuffix(DECIMAL_INSTRUCTION)
            text = re.sub(r"\[[^\[\]]*\]", "@", text)
            while re.search(r"\[\s*@\s*(,\s*@\s*)*\]", text):
                text = re.sub(r"\[\s*@\s*(,\s*@\s*)*\]", "@", text)
            shape = re.sub(r"(?<!\w)[+-]?\d+(?:/\d+)?", "#", text)
            group = item["tests"][0]["skill"], item["difficulty_raw"]
            shapes.setdefault(group, set()).add(shape)
    assert all(len(group) == 2 for group in shapes.values())


@pytest.mark.parametrize("seed", [0, 37, 192])
def test_graph_terminology_has_bridge_compatible_checks_in_each_band(seed):
    # Prerequisite bridge checks prefer their configured quick formats.
    items = graph_terminology.generate(seed)
    assert all(item["format"] == "mcq" for item in items)
    assert Counter(item["difficulty_raw"] for item in items) == {6: 2, 9: 2, 12: 2}


@pytest.mark.parametrize("seed", [0, 37, 192])
def test_options_only_predictor_cannot_recover_keys_above_chance_plus_ten_points(seed):
    mcqs = [item for family in FAMILIES for item in family.generate(seed) if item["format"] == "mcq"]
    assert mcqs
    credit = 0
    for item in mcqs:
        guess = options_only_guess(item["options"])
        key = Fraction(item["options"]["ABCD".index(item["answer"])])
        # A uniform guess earns a quarter-point on cases where the predictor abstains.
        credit += Fraction(1, 4) if guess is None else int(guess == key)
    assert credit / len(mcqs) <= Fraction(35, 100)


@pytest.mark.parametrize("seed", [0, 37, 192])
def test_fixed_value_ranks_and_answer_positions_stay_below_35_percent(seed):
    ranks, positions = Counter(), Counter()
    for family in FAMILIES:
        for item in family.generate(seed):
            if item["format"] != "mcq":
                continue
            options = list(map(Fraction, item["options"]))
            position = "ABCD".index(item["answer"])
            ranks[sorted(options).index(options[position])] += 1
            positions[position] += 1
    for attacker in (ranks, positions):
        scores = [attacker[i] for i in range(4)]
        total = sum(scores)
        assert total > 0
        assert max(scores) - min(scores) <= 1
        assert max(scores) / total < 0.35


def test_published_numeric_tolerances_reject_both_adjacent_responses():
    answers = {row["question_id"]: row["answer"] for row in read("cs", "kg_answers")}
    grading = {row["question_id"]: row for row in read("cs", "kg_answer_grading")}
    checked = Counter()
    for row in read("cs", "kg_questions"):
        qid = row["id"]
        if not qid.startswith("g_quick_") or row["format"] != "numeric":
            continue
        # any "round(ed) to N (decimal) places" wording; the last one in the stem wins
        precision = re.findall(r"to (\d+) (?:decimal )?places?\b", row["question_text"])
        places = int(precision[-1]) if precision else 0
        step = Fraction(1, 10 ** places)
        key = Fraction(answers[qid])
        tolerance = Fraction(str(grading[qid]["tolerance"]))
        assert tolerance == (step / 2 if places else 0), qid
        assert grading[qid]["log_tolerance"] is None, qid
        assert (key / step).denominator == 1, qid
        for response in (key - step, key + step):
            assert abs(response - key) > tolerance, qid
        checked[places] += 1
    assert checked[0] and checked[4]
