"""Deterministic, original partial-derivative candidate questions.

Examples:
    first = generate(seed=7)[0]
    print(first["question_text"], first["options"]["ABCD".index(first["answer"])])

The exact cross-check uses centered finite differences. For a polynomial of
degree at most two in each variable, (f(x+1)-f(x-1))/2 equals f_x, and
the four-corner difference divided by four equals f_xy.
"""
from __future__ import annotations

from fractions import Fraction
from hashlib import sha256


GENERATOR_VERSION = 1
FAMILY = "partials_questions"
SKILL = "partial_derivatives"

FORM_IDS = (
    "hold_fixed_point",
    "marginal_change",
    "mixed_interaction",
)
_SOURCE = {
    "kind": "original",
    "title": "MAX01 Calculus and Linear Algebra skill map",
    "url": "kg/common/common/courses/MAX01.json",
    "anchor": "two_variable_functions / partial_derivatives",
    "reference": "PRD v2 04f §2 (QB-01)",
    "licence": "Original item; syllabus used for skill alignment only",
    "attribution": "Original stem authored for this family; no source wording copied.",
    "quote": False,
}


def _seed_token(seed: int) -> str:
    return f"m{abs(seed)}" if seed < 0 else f"p{seed}"


def _draw(seed: int, slot: int, name: str, low: int, high: int) -> int:
    """Map a versioned seed tuple to an integer, independent of Python RNG versions."""
    payload = f"partials-questions-v{GENERATOR_VERSION}:{seed}:{slot}:{name}".encode("ascii")
    value = int.from_bytes(sha256(payload).digest()[:8], "big")
    return low + value % (high - low + 1)


def _signed_nonzero(seed: int, slot: int, name: str, magnitude: int = 4) -> int:
    digit = _draw(seed, slot, name, 0, 2 * magnitude - 1)
    return digit - magnitude if digit < magnitude else digit - magnitude + 1


def _case_parameters(seed: int, slot: int) -> dict[str, int]:
    """The auditable quadratic coefficients and evaluation point for one row."""
    return {
        "a": _draw(seed, slot, "a", 1, 4),
        "b": _signed_nonzero(seed, slot, "b"),
        "c": _draw(seed, slot, "c", 1, 3),
        "d": _signed_nonzero(seed, slot, "d"),
        "e": _signed_nonzero(seed, slot, "e"),
        "k": _draw(seed, slot, "k", -5, 5),
        "x0": _draw(seed, slot, "x0", 1, 5),
        "y0": _draw(seed, slot, "y0", 1, 5),
    }


def _poly_value(p: dict[str, int], x: int, y: int) -> int:
    return (
        p["a"] * x * x
        + p["b"] * x * y
        + p["c"] * y * y
        + p["d"] * x
        + p["e"] * y
        + p["k"]
    )


def _solve(form: str, p: dict[str, int]) -> Fraction:
    """Closed-form solver used to produce the answer key."""
    if form in ("hold_fixed_point", "marginal_change"):
        return Fraction(2 * p["a"] * p["x0"] + p["b"] * p["y0"] + p["d"])
    if form == "mixed_interaction":
        return Fraction(p["b"])
    raise ValueError(f"unknown reasoning form: {form}")


def _independent_check(form: str, p: dict[str, int]) -> Fraction:
    """Independent exact check by centered finite differences of the polynomial."""
    x, y = p["x0"], p["y0"]
    if form in ("hold_fixed_point", "marginal_change"):
        return Fraction(_poly_value(p, x + 1, y) - _poly_value(p, x - 1, y), 2)
    if form == "mixed_interaction":
        corners = (
            _poly_value(p, x + 1, y + 1)
            - _poly_value(p, x + 1, y - 1)
            - _poly_value(p, x - 1, y + 1)
            + _poly_value(p, x - 1, y - 1)
        )
        return Fraction(corners, 4)
    raise ValueError(f"unknown reasoning form: {form}")


def _term(coefficient: int, monomial: str, *, first: bool = False) -> str:
    if coefficient == 0:
        return ""
    magnitude = abs(coefficient)
    body = ("" if magnitude == 1 and monomial else str(magnitude)) + monomial
    if first:
        return ("-" if coefficient < 0 else "") + body
    return (" - " if coefficient < 0 else " + ") + body


def _polynomial(p: dict[str, int], x_name: str = "x", y_name: str = "y") -> str:
    terms = [
        _term(p["a"], f"{x_name}^2", first=True),
        _term(p["b"], f"{x_name}{y_name}"),
        _term(p["c"], f"{y_name}^2"),
        _term(p["d"], x_name),
        _term(p["e"], y_name),
        _term(p["k"], ""),
    ]
    return "".join(term for term in terms if term)


def _distractors(form: str, p: dict[str, int], answer: int) -> list[tuple[int, str]]:
    x, y = p["x0"], p["y0"]
    if form in ("hold_fixed_point", "marginal_change"):
        candidates = [
            (p["b"] * x + 2 * p["c"] * y + p["e"], "Differentiates with respect to the other variable."),
            (2 * p["a"] * x + p["d"], "Drops the interaction term before differentiating."),
            (2 * p["a"] * x + p["b"] * x + p["d"], "Uses x in place of the held-fixed y in the interaction term."),
        ]
    else:
        candidates = [
            (0, "Overlooks the interaction term and reports no cross-effect."),
            (p["b"] * y, "Stops after differentiating the interaction term with respect to x."),
            (2 * p["a"], "Differentiates the pure x-squared term instead of taking the mixed partial."),
        ]

    chosen: list[tuple[int, str]] = []
    used = {answer}
    for value, reason in candidates:
        if value not in used:
            chosen.append((value, reason))
            used.add(value)

    offset = 1
    while len(chosen) < 3:
        value = answer + offset
        if value not in used:
            chosen.append((value, f"Adds an extra {offset} after computing the derivative."))
            used.add(value)
        offset += 1
    return chosen


def _stem_and_solution(form: str, p: dict[str, int], answer: int) -> tuple[str, str]:
    x, y = p["x0"], p["y0"]
    fx = f"2({p['a']})x + ({p['b']})y + ({p['d']})"
    if form == "hold_fixed_point":
        expression = _polynomial(p)
        stem = (
            f"Let $f(x,y) = {expression}$. Compute $f_x({x},{y})$ by differentiating "
            "with respect to $x$ while holding $y$ fixed."
        )
        solution = (
            f"Holding $y$ fixed gives $f_x = {fx}$. At $({x},{y})$, "
            f"$f_x = 2({p['a']})({x}) + ({p['b']})({y}) + ({p['d']}) = {answer}$."
        )
        return stem, solution

    if form == "marginal_change":
        expression = _polynomial(p, "q", "r")
        stem = (
            f"A shop models weekly profit (in thousands of dollars) by "
            f"$P(q,r) = {expression}$, where $q$ is orders produced and $r$ is ad spend. "
            f"At $(q,r)=({x},{y})$, what is the instantaneous marginal change in profit "
            "per extra order when ad spend $r$ is held fixed?"
        )
        solution = (
            f"With $r$ fixed, $P_q = 2({p['a']})q + ({p['b']})r + ({p['d']})$. "
            f"At $({x},{y})$ this is $2({p['a']})({x}) + ({p['b']})({y}) + "
            f"({p['d']}) = {answer}$ thousand dollars per order."
        )
        return stem, solution

    expression = _polynomial(p)
    stem = (
        f"Let $f(x,y) = {expression}$. At $({x},{y})$, find "
        "$\\frac{\\partial}{\\partial y}\\left(\\frac{\\partial f}{\\partial x}\\right)$. "
        "This mixed partial measures how the marginal effect of $x$ changes as $y$ increases."
    )
    solution = (
        f"First $f_x = {fx}$. Differentiating this with respect to $y$ gives "
        f"$f_{{xy}} = {p['b']}$. Thus the x-marginal changes by {answer} per unit increase in y."
    )
    return stem, solution


def _format_integer(value: int) -> str:
    return str(value)


def _build_row(seed: int, slot: int) -> dict:
    form = FORM_IDS[slot // 4]
    p = _case_parameters(seed, slot)
    answer = _solve(form, p)
    check = _independent_check(form, p)
    if answer != check:
        raise ArithmeticError(f"finite-difference check failed for seed={seed}, slot={slot}: {answer} != {check}")
    key_value = answer.numerator
    stem, solution = _stem_and_solution(form, p, key_value)
    distractors = _distractors(form, p, key_value)

    # Three occurrences of each answer position across the 12 rows for any seed.
    correct_index = (slot + seed) % 4
    options: list[str] = []
    reasons: list[str] = []
    wrong_iter = iter(distractors)
    for index in range(4):
        if index == correct_index:
            options.append(_format_integer(key_value))
            reasons.append("")
        else:
            wrong_value, why = next(wrong_iter)
            options.append(_format_integer(wrong_value))
            reasons.append(why)

    seed_token = _seed_token(seed)
    form_id = f"partial_derivatives_v{GENERATOR_VERSION}_{form}_s{seed_token}_{slot + 1:02d}"
    return {
        "id": f"g_eval_partials_v{GENERATOR_VERSION}_s{seed_token}_{slot + 1:02d}",
        "format": "mcq",
        "question_text": stem,
        "options": options,
        "answer": "ABCD"[correct_index],
        "distractor_reasons": reasons,
        "solution": solution,
        "tests": [{"skill": SKILL, "w": 1.0}],
        "form_id": form_id,
        "reasoning_form": form,
        "needs_figure": False,
        "source": dict(_SOURCE),
        "checked_by": "exact_centered_finite_difference",
        "generator_version": GENERATOR_VERSION,
        "seed": seed,
    }


def generate(seed: int = 0) -> list[dict]:
    """Return 12 deterministic candidates: four rows in each of three reasoning forms."""
    if not isinstance(seed, int):
        raise TypeError("seed must be an integer")
    return [_build_row(seed, slot) for slot in range(12)]
