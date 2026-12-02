"""Focused tests for deterministic partial-derivative candidate rows."""
from collections import Counter
from fractions import Fraction
import json

from evals.learning_loop.partials_questions import (
    FORM_IDS,
    GENERATOR_VERSION,
    _case_parameters,
    generate,
)


# Twenty seed/slot/key triples pin every row slot at least once.
PINNED_SEED_KEYS: tuple[tuple[int, int, int], ...] = (
    (0, 0, 23),
    (1, 7, 22),
    (2, 2, 6),
    (3, 9, -4),
    (4, 4, 16),
    (5, 11, 3),
    (6, 6, 42),
    (7, 1, 30),
    (8, 8, -3),
    (9, 3, 14),
    (10, 10, 3),
    (11, 5, 18),
    (12, 0, 3),
    (13, 7, 10),
    (14, 2, 6),
    (15, 9, -1),
    (16, 4, 17),
    (17, 11, 4),
    (18, 6, 15),
    (19, 1, 2),
)


def _bytes(rows: list[dict]) -> bytes:
    return b"".join(
        json.dumps(row, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8") + b"\n"
        for row in rows
    )


def _independent_polynomial_value(p: dict[str, int], x: int, y: int) -> int:
    # Evaluate monomials directly; this does not call the generator's evaluator or solver.
    monomials = (
        p["a"] * (x**2),
        p["b"] * (x * y),
        p["c"] * (y**2),
        p["d"] * x,
        p["e"] * y,
        p["k"],
    )
    return sum(monomials)


def _finite_difference_key(form: str, p: dict[str, int]) -> Fraction:
    """Exact centered differences; expansion makes these identities exact at degree <= 2."""
    x, y = p["x0"], p["y0"]
    if form in ("hold_fixed_point", "marginal_change"):
        return Fraction(
            _independent_polynomial_value(p, x + 1, y)
            - _independent_polynomial_value(p, x - 1, y),
            2,
        )
    return Fraction(
        _independent_polynomial_value(p, x + 1, y + 1)
        - _independent_polynomial_value(p, x + 1, y - 1)
        - _independent_polynomial_value(p, x - 1, y + 1)
        + _independent_polynomial_value(p, x - 1, y - 1),
        4,
    )


def _key_value(row: dict) -> int:
    return int(row["options"]["ABCD".index(row["answer"])])


def test_candidate_shape_forms_tags_and_source_metadata():
    rows = generate(seed=0)

    assert len(rows) == 12
    assert len({row["id"] for row in rows}) == 12
    assert len({row["form_id"] for row in rows}) == 12
    assert Counter(row["reasoning_form"] for row in rows) == Counter(
        {form: 4 for form in FORM_IDS}
    )
    assert all(row["generator_version"] == GENERATOR_VERSION for row in rows)

    for row in rows:
        assert row["format"] == "mcq"
        assert row["needs_figure"] is False
        assert row["question_text"]
        assert row["solution"]
        assert row["tests"] == [{"skill": "partial_derivatives", "w": 1.0}]
        assert row["source"]["kind"] == "original"
        assert row["source"]["anchor"].endswith("partial_derivatives")
        assert row["source"]["url"] == "kg/common/common/courses/MAX01.json"
        assert row["source"]["quote"] is False
        assert len(row["options"]) == 4
        assert len(set(row["options"])) == 4
        assert row["answer"] in "ABCD"
        assert len(row["distractor_reasons"]) == 4
        answer_index = "ABCD".index(row["answer"])
        assert row["distractor_reasons"][answer_index] == ""
        assert all(
            reason
            for index, reason in enumerate(row["distractor_reasons"])
            if index != answer_index
        )
        assert row["checked_by"] == "exact_centered_finite_difference"

    assert all("holding $y$ fixed" in row["question_text"] for row in rows[:4])
    assert all("marginal change" in row["question_text"] for row in rows[4:8])
    assert all("mixed partial" in row["question_text"] for row in rows[8:])


def test_seeded_rows_are_byte_deterministic_and_seed_sensitive():
    assert _bytes(generate(seed=0)) == _bytes(generate(seed=0))
    assert _bytes(generate(seed=0)) != _bytes(generate(seed=1))


def test_twenty_pinned_seed_keys():
    actual = []
    for seed in range(20):
        slot = (seed * 7) % 12
        row = generate(seed=seed)[slot]
        actual.append((seed, slot, _key_value(row)))

    assert actual == list(PINNED_SEED_KEYS)


def test_four_thousand_independent_checks_per_reasoning_form():
    """1,000 seeds x four rows gives 4,000 exact checks for each solver path.

    For quadratics, centered first differences cancel the even terms exactly;
    the four-corner mixed difference cancels pure x/y terms and returns the
    xy coefficient exactly. No floating-point approximation is used.
    """
    checked = Counter()
    for seed in range(1000):
        rows = generate(seed=seed)
        assert len(rows) == 12
        for slot, row in enumerate(rows):
            form = row["reasoning_form"]
            params = _case_parameters(seed, slot)
            assert _key_value(row) == _finite_difference_key(form, params)
            checked[form] += 1

    assert checked == Counter({form: 4000 for form in FORM_IDS})
