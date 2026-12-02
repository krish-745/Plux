import json
from collections import Counter
from fractions import Fraction

from bank.common import check_item, check_spread
from evals.learning_loop.separable_questions import FORM_ORDER, SLOTS, generate, problem


def _encoded(items):
    return "".join(
        json.dumps(item, ensure_ascii=False, sort_keys=True) + "\n" for item in sorted(items, key=lambda row: row["id"])
    ).encode("utf-8")


def test_candidate_shape_forms_and_bank_contract():
    items = generate(0)
    assert len(items) == 12
    assert {item["reasoning_form"] for item in items} == set(FORM_ORDER)
    assert len({item["form_id"] for item in items}) == 12
    assert all(item["format"] == "mcq" and item["needs_figure"] is False for item in items)
    assert all(len(item["options"]) == 4 and len(set(item["options"])) == 4 for item in items)
    assert all(item["answer"] in "ABCD" for item in items)
    assert all(item["tests"] == [{"skill": "separable_linear_first_order", "w": 1.0}] for item in items)
    assert all(item["graph"] == "common" for item in items)
    assert all(item["source"]["seed"] == 0 for item in items)
    assert all(item["source"]["skill_definition"].endswith("#separable_linear_first_order") for item in items)
    assert all(not check_item(item) for item in items)
    assert not check_spread(items)


def test_same_seed_is_byte_deterministic_and_different_seeds_change_variants():
    first = generate(73)
    assert _encoded(first) == _encoded(generate(73))
    assert _encoded(first) != _encoded(generate(74))


def test_twenty_pinned_seed_keys():
    # Filled with the generated answer-letter strings for seeds 0 through 19.
    expected = (
        "ADABBACDBBCC",
        "BBDBBBBBADCD",
        "BDDCABDBCBBC",
        "AACDBCBDCCAD",
        "AADDCBCCAABA",
        "CAACADDDAACC",
        "DBCCBDDDBAAA",
        "CCDDCCAAADBD",
        "ACCCCBBCCADC",
        "BBBADCCBBBDA",
        "CABADBACCDCD",
        "BDAABCADCABB",
        "ABBDCBBACDBA",
        "ABDCBACABCBA",
        "DBDCCBCDDCCC",
        "BACDBABCCACD",
        "ADCCCBDABBAB",
        "AADBADDAACBB",
        "ABCDBBBBBBDC",
        "CBCACABAADBC",
    )
    assert len(expected) == 20
    assert tuple("".join(row["answer"] for row in generate(seed)) for seed in range(20)) == expected


def _independently_check(draft):
    params = draft.parameters
    assert draft.check(draft.key)
    assert all(not draft.check(choice.value) for choice in draft.choices)

    if draft.reasoning_form == "ivp_constant":
        shift, exponent = params["shift"], params["exponent"]
        x0, offset, initial = params["x0"], params["offset"], params["initial"]
        key = Fraction(draft.key)
        assert Fraction(x0 + shift) == offset
        assert key * offset**exponent == initial
        for x in (x0, x0 + 1, x0 + 3):
            base = Fraction(x + shift)
            y = key * base**exponent
            derivative = exponent * key * base ** (exponent - 1)
            ode_rhs = Fraction(exponent, x + shift) * y
            assert derivative == ode_rhs
    elif draft.reasoning_form == "differentiate_family":
        rate = params["rate"]
        x = Fraction(2)
        target = rate * x

        def logarithmic_derivative(kind):
            if kind == "quadratic_exponential":
                return Fraction(rate) * x
            if kind == "linear_exponential":
                return Fraction(rate)
            if kind == "negative_quadratic_exponential":
                return -Fraction(rate) * x
            if kind == "quadratic_polynomial":
                return Fraction(2 * rate) * x / (1 + rate * x**2)
            raise AssertionError(kind)

        assert draft.key == "quadratic_exponential"
        assert logarithmic_derivative(draft.key) == target
        assert all(logarithmic_derivative(choice.value) != target for choice in draft.choices)
    else:
        lower, upper = params["lower"], params["upper"]
        assert lower < upper

        def rhs(c):
            return (c - lower) * (upper - c)

        assert rhs(lower) == rhs(upper) == 0
        assert {c for c in (lower, upper) if rhs(c) == 0} == {lower, upper}
        assert draft.key == "both_equilibria"


def test_independent_solver_checks_for_1000_seeds_per_form():
    checked = Counter()
    for seed in range(1000):
        for form in FORM_ORDER:
            for slot in SLOTS:
                draft = problem(form, seed, slot)
                _independently_check(draft)
                checked[form] += 1
    assert checked == {form: 4000 for form in FORM_ORDER}
