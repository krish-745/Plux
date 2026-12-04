"""Pinned, exact checks for multivariable chain-rule candidates."""

import json
from collections import Counter

from evals.learning_loop.chainrule_questions import FORM_IDS, GENERATOR_VERSION, _parameters, generate

PINNED_SEED_KEYS = (
    (0, 0, 118), (1, 7, -47), (2, 2, -84), (3, 9, 4), (4, 4, 198),
    (5, 11, -3), (6, 6, -2), (7, 1, 23), (8, 8, 20), (9, 3, -9),
    (10, 10, -5), (11, 5, 29), (12, 0, 50), (13, 7, 67), (14, 2, 18),
    (15, 9, -34), (16, 4, -129), (17, 11, -69), (18, 6, -63), (19, 1, 60),
)


def _outer(p, u, v):
    return p["A"] * u**2 + p["B"] * u * v + p["C"] * v**2 + p["D"] * u + p["E"] * v + p["F"]


def _composed_oracle(p, x, y):
    u = p["a"] * x + p["b"] * y + p["c"]
    v = p["d"] * x + p["e"] * y + p["f"]
    return _outer(p, u, v)


def _oracle(p, x, y, axis):
    if axis == "x":
        return (_composed_oracle(p, x + 1, y) - _composed_oracle(p, x - 1, y)) // 2
    return (_composed_oracle(p, x, y + 1) - _composed_oracle(p, x, y - 1)) // 2


def _answer_value(row):
    return int(row["options"]["ABCD".index(row["answer"])])


def test_shape_forms_and_provenance():
    rows = generate(seed=0)
    assert len(rows) == 12
    assert Counter(row["reasoning_form"] for row in rows) == Counter({form: 4 for form in FORM_IDS})
    assert len({row["id"] for row in rows}) == 12
    for row in rows:
        assert row["id"].startswith("g_")
        assert row["format"] == "mcq" and row["needs_figure"] is False
        assert row["question_text"] and row["solution"]
        assert len(row["options"]) == 4 and len(set(row["options"])) == 4
        assert row["answer"] in "ABCD"
        assert row["tests"] == [{"skill": "multivariable_chain_rule", "w": 1.0}]
        assert row["source"]["kind"] == "original" and row["source"]["quote"] is False
        assert row["provenance"] == row["source"]
        assert row["generator_version"] == GENERATOR_VERSION


def test_determinism_and_twenty_pinned_keys():
    def encode(rows):
        return json.dumps(rows, sort_keys=True, separators=(",", ":"))

    assert encode(generate(23)) == encode(generate(23))
    assert encode(generate(23)) != encode(generate(24))
    actual = []
    for seed in range(20):
        slot = (seed * 7) % 12
        row = generate(seed)[slot]
        actual.append((seed, slot, _answer_value(row)))
    assert tuple(actual) == PINNED_SEED_KEYS


def test_twelve_thousand_exact_composition_checks_across_varied_seeds():
    checked = Counter()
    for seed in range(1000):
        rows = generate(seed)
        for slot, row in enumerate(rows):
            params = _parameters(seed, slot)
            x, y = params["x"], params["y"]
            if row["reasoning_form"] == "sum_both_paths":
                expected = _oracle(params, x, y, "x")
            elif row["reasoning_form"] == "changed_partial":
                expected = _oracle(params, x, y, "y")
            else:
                u = params["a"] * x + params["b"] * y + params["c"]
                v = params["d"] * x + params["e"] * y + params["f"]
                zu = 2 * params["A"] * u + params["B"] * v + params["D"]
                zv = params["B"] * u + 2 * params["C"] * v + params["E"]
                expected = zv * params["d"]
                assert zu * params["a"] + zv * params["d"] == _oracle(params, x, y, "x")
            assert _answer_value(row) == expected
            checked[row["reasoning_form"]] += 1
    assert checked == Counter({form: 4000 for form in FORM_IDS})
