from collections import Counter
from fractions import Fraction

import pytest

from bank.families.quick_v41_c14 import gen
from kg.gates.g1_shape import check


@pytest.fixture(scope="module")
def items():
    return gen.generate()


def test_every_key_matches_an_independent_computation(items):
    for item in items:
        skill = item["tests"][0]["skill"]
        nums = [int(x) for x in __import__("re").findall(r"\d+", item["question_text"])]
        if skill == "x_gcp_vertex_ai":
            replicas, hours, rate = nums[:3]
            expected = sum(rate for _ in range(replicas) for _ in range(hours))
        elif skill == "x_generative_models_gans":
            expected = nums[0] + nums[1]
        elif skill == "x_generative_models_vaes":
            means = item["question_text"].split("means (", 1)[1].split(")", 1)[0]
            mu = int(means.split(",")[0])
            expected = Fraction(mu * mu, 2) + Fraction(mu * mu, 2)
        elif skill == "x_git_branching":
            topic_after_base = nums[0]
            expected = len(set(range(1, topic_after_base + 1)))
        elif skill == "x_go_goroutines":
            capacity, sent = nums[:2]
            expected = sum(1 for used in range(sent, capacity))
        elif skill == "x_go_interfaces":
            required = item["question_text"].split("requires methods ", 1)[1].split(".", 1)[0]
            # Every listed required name is stipulated to exist on the concrete type.
            expected = required.count("'") // 2 if "'" in required else required.count('"') // 2
        elif skill == "x_gpt_series":
            tokens, seconds = nums[:2]
            expected = float(Fraction(tokens, seconds))
        elif skill == "x_hallucination_detection":
            tp, fp = nums[:2]
            expected = float(Fraction(tp, tp + fp) * 100)
        else:
            pytest.fail(f"unhandled skill {skill}")
        key = float(item["answer"])
        assert key == pytest.approx(float(expected), abs=1e-9), item["id"]
        assert item["key_receipt"]["value"] == item["answer"]


def test_explicit_decimal_precision_controls_tolerance_and_neighbors_fail(items):
    for item in items:
        text = item["question_text"]
        places = 2 if "rounded to 2 decimal places" in text else 0
        expected_tolerance = 0.5 * (10 ** -places) if places else 0
        assert item["tolerance"] == expected_tolerance
        key = float(item["answer"])
        step = 10 ** -places
        assert abs((key + step) - key) > item["tolerance"]
        assert abs((key - step) - key) > item["tolerance"]


def test_unique_stems_and_three_items_per_unit(items):
    assert len({item["question_text"] for item in items}) == len(items)
    assert Counter(item["tests"][0]["skill"] for item in items) == {
        skill: 3 for skill in gen.SKILLS
    }


def test_production_g1_accepts_every_item(items):
    for item in items:
        assert not check({**item, "kind": "question", "source": "generated"}, item), item["id"]
