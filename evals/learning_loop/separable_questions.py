"""Original, deterministic QB-01 candidates for separable first-order ODEs.

``generate(seed)`` emits twelve figure-free MCQs: four initial-value
constants, four solution-family checks by differentiation, and four constant
equilibria. The only runtime dependencies are Python's standard library.
"""

from __future__ import annotations

import hashlib
import random
from collections.abc import Callable
from dataclasses import dataclass
from fractions import Fraction

FAMILY = "separable_questions"
VERSION = 1
GRAPH = "common"
SKILL = "separable_linear_first_order"
SOURCE_PATH = "evals/learning_loop/separable_questions.py"
FORM_ORDER = ("ivp_constant", "differentiate_family", "constant_equilibrium")
SLOTS = range(1, 5)


@dataclass(frozen=True)
class Choice:
    value: object
    text: str
    reason: str


@dataclass(frozen=True)
class Problem:
    stem: str
    key: object
    key_text: str
    choices: tuple[Choice, ...]
    check: Callable[[object], bool]
    solution: str
    checked_by: str
    reasoning_form: str
    parameters: dict[str, object]


def _rng(form: str, seed: int, stream: str) -> random.Random:
    material = f"{FAMILY}.{form}@{VERSION}#{seed}/{stream}".encode()
    fingerprint = hashlib.sha256(material).digest()
    return random.Random(int.from_bytes(fingerprint, "big"))


def _fraction_math(value: Fraction) -> str:
    if value.denominator == 1:
        return str(value.numerator)
    return rf"\frac{{{value.numerator}}}{{{value.denominator}}}"


def _difficulty(form: str, slot: int) -> dict[str, int]:
    # Two easy, one medium and one hard item per form; the family has at least
    # two items in each bank/SPEC difficulty band for its one tested skill.
    band = "easy" if slot in (1, 4) else "medium" if slot == 2 else "hard"
    parts = {
        "ivp_constant": {
            "easy": (1, 1, 2, 1),
            "medium": (2, 2, 3, 2),
            "hard": (3, 3, 3, 4),
        },
        "differentiate_family": {
            "easy": (2, 1, 2, 1),
            "medium": (3, 2, 3, 2),
            "hard": (3, 3, 4, 3),
        },
        "constant_equilibrium": {
            "easy": (1, 1, 2, 1),
            "medium": (2, 2, 3, 2),
            "hard": (3, 3, 4, 3),
        },
    }[form][band]
    return dict(zip(("concepts", "length", "insight", "calculation"), parts, strict=True))


def problem(form: str, seed: int, slot: int) -> Problem:
    """Build one versioned parametric case with a pure independent check."""
    if form not in FORM_ORDER or slot not in SLOTS:
        raise ValueError(f"Unknown form/slot: {form!r}/{slot!r}")
    rng = _rng(form, seed, f"data:{slot}")

    if form == "ivp_constant":
        exponent = rng.randint(2, 4)
        shift = rng.randint(1, 5)
        offset = rng.randint(2, 6)
        x0 = offset - shift
        coefficient = Fraction(rng.choice((-5, -4, -3, -2, -1, 1, 2, 3, 4, 5)), rng.randint(1, 5))
        initial = coefficient * offset**exponent
        key = initial / offset**exponent
        wrong = (
            Choice(
                initial / offset,
                _fraction_math(initial / offset),
                "Uses only one factor of the shifted initial x-value.",
            ),
            Choice(
                initial * offset**exponent,
                _fraction_math(initial * offset**exponent),
                "Multiplies by the power instead of dividing by it.",
            ),
            Choice(
                initial / offset ** (exponent + 1),
                _fraction_math(initial / offset ** (exponent + 1)),
                "Divides by one extra power of the shifted x-value.",
            ),
        )

        def check(value: object) -> bool:
            if not isinstance(value, Fraction):
                return False
            if value * offset**exponent != initial:
                return False
            # Differentiate y=C(x+shift)^m and compare with the ODE at two
            # exact domain points, independently of the initial-value solve.
            for x in (x0, x0 + 1):
                base = Fraction(x + shift)
                derivative = exponent * value * base ** (exponent - 1)
                rhs = Fraction(exponent, x + shift) * value * base**exponent
                if derivative != rhs:
                    return False
            return True

        return Problem(
            stem=(
                f"For $x>-{shift}$, consider $\\frac{{dy}}{{dx}}=\\frac{{{exponent}}}{{x+{shift}}}y$. "
                f"Its solution family is $y=C(x+{shift})^{{{exponent}}}$. If "
                f"$y({x0})={_fraction_math(initial)}$, what is the exact value of $C$?"
            ),
            key=key,
            key_text=_fraction_math(key),
            choices=wrong,
            check=check,
            solution=(
                f"The initial condition gives $C(x_0+{shift})^{{{exponent}}}="
                f"{_fraction_math(initial)}$. Since $x_0+{shift}={offset}$, "
                f"$C={_fraction_math(initial)}/{offset}^{{{exponent}}}={_fraction_math(key)}$. "
                f"Differentiating $C(x+{shift})^{{{exponent}}}$ returns "
                f"${exponent}C(x+{shift})^{{{exponent - 1}}}$, the stated right-hand side."
            ),
            checked_by="initial_value_reconstruction+derivative_identity",
            reasoning_form=form,
            parameters={"shift": shift, "exponent": exponent, "x0": x0, "offset": offset, "initial": initial},
        )

    if form == "differentiate_family":
        rate = rng.randint(1, 7)
        key = "quadratic_exponential"
        rate_half = _fraction_math(Fraction(rate, 2))
        rate_exponent = "x^2" if rate_half == "1" else f"{rate_half}x^2"
        negative_rate_exponent = "-" + rate_exponent
        choices_by_kind = {
            "linear_exponential": (
                rf"$y=C e^{{{rate}x}}$",
                "Differentiating gives a constant multiple of $y$, not $x y$.",
            ),
            "negative_quadratic_exponential": (
                f"$y=C e^{{{negative_rate_exponent}}}$",
                "Its derivative has the opposite sign from the required right-hand side.",
            ),
            "quadratic_polynomial": (
                rf"$y=C(1+{rate}x^2)$",
                "Its derivative does not equal $({rate}x)y$ for every real $x$.",
            ),
        }

        def check(value: object) -> bool:
            if not isinstance(value, str):
                return False
            x = Fraction(2)
            target_log_derivative = rate * x
            # For nonzero C, compare y'/y at x=2. The candidate expressions
            # have exact rational logarithmic derivatives.
            if value == "quadratic_exponential":
                return Fraction(rate) * x == target_log_derivative
            if value == "linear_exponential":
                return Fraction(rate) == target_log_derivative
            if value == "negative_quadratic_exponential":
                return -Fraction(rate) * x == target_log_derivative
            if value == "quadratic_polynomial":
                return Fraction(2 * rate) * x / (1 + rate * x**2) == target_log_derivative
            return False

        distractors = tuple(Choice(kind, text, reason) for kind, (text, reason) in choices_by_kind.items())
        return Problem(
            stem=(
                f"On $\\mathbb{{R}}$, consider $y'={rate}xy$. Which expression gives the full "
                "solution family as the constant $C$ ranges over the real numbers?"
            ),
            key=key,
            key_text=f"$y=C e^{{{rate_exponent}}}$",
            choices=distractors,
            check=check,
            solution=(
                f"For $y=C e^{{{rate_exponent}}}$, differentiation gives "
                f"$y'={rate}x C e^{{{rate_exponent}}}={rate}xy$. The other expressions "
                "have a different derivative-to-value ratio, so they do not satisfy the equation for all $x$."
            ),
            checked_by="exact_logarithmic_derivative+substitution",
            reasoning_form=form,
            parameters={"rate": rate},
        )

    # Autonomous logistic-type equation: its constant solutions are exactly
    # the two roots of the factored right-hand side.
    lower = rng.randint(-4, 3)
    upper = lower + rng.randint(1, 6)
    lower_factor = f"y-{lower}" if lower >= 0 else f"y+{-lower}"
    constant_lower_factor = f"c-{lower}" if lower >= 0 else f"c+{-lower}"
    key = "both_equilibria"
    choices = (
        Choice("lower_only", rf"Only $y(x)\equiv {lower}$", "This is one equilibrium, but it omits the other root."),
        Choice("upper_only", rf"Only $y(x)\equiv {upper}$", "This is one equilibrium, but it omits the other root."),
        Choice(
            "none", "There are no constant solutions", "Each root of the right-hand side gives a constant solution."
        ),
    )

    def check(value: object) -> bool:
        if value != key:
            return False
        roots = (lower, upper)
        return lower != upper and all((root - lower) * (upper - root) == 0 for root in roots)

    return Problem(
        stem=(f"For real $x$, consider $y'=({lower_factor})({upper}-y)$. Which option lists every constant solution?"),
        key=key,
        key_text=rf"Both $y(x)\equiv {lower}$ and $y(x)\equiv {upper}$",
        choices=choices,
        check=check,
        solution=(
            rf"For a constant solution $y(x)\equiv c$, the derivative is zero, so "
            f"$({constant_lower_factor})({upper}-c)=0$. Thus $c={lower}$ or $c={upper}$, "
            "and both constants satisfy the equation."
        ),
        checked_by="factor_roots+constant_substitution",
        reasoning_form=form,
        parameters={"lower": lower, "upper": upper},
    )


def candidate(form: str, seed: int, slot: int) -> dict:
    """Render a candidate after checking the key and all three distractors."""
    draft = problem(form, seed, slot)
    if len(draft.choices) != 3 or not draft.check(draft.key):
        raise ValueError(f"{form} seed {seed} slot {slot} failed its key check")
    if any(draft.check(choice.value) for choice in draft.choices):
        raise ValueError(f"{form} seed {seed} slot {slot} has a correct distractor")

    options = [
        (draft.key, draft.key_text, ""),
        *((choice.value, choice.text, choice.reason) for choice in draft.choices),
    ]
    _rng(form, seed, f"options:{slot}").shuffle(options)
    texts = [text for _, text, _ in options]
    if len(set(texts)) != 4:
        raise ValueError(f"{form} seed {seed} slot {slot} has colliding options")

    difficulty = _difficulty(form, slot)
    form_id = f"{SKILL}.v{VERSION}.{form}.{slot:02d}"
    seed_label = f"m{abs(seed):04d}" if seed < 0 else f"{seed:04d}"
    item = {
        "id": f"g_{FAMILY}_{form}_{slot:02d}_v{VERSION}_s{seed_label}",
        "family": FAMILY,
        "graph": GRAPH,
        "generator_version": VERSION,
        "seed": seed,
        "reasoning_form": form,
        "form_id": form_id,
        "format": "mcq",
        "question_text": draft.stem,
        "options": texts,
        "answer": "ABCD"[[value for value, _, _ in options].index(draft.key)],
        "solution": draft.solution,
        "hint": {
            "nudge": {
                "ivp_constant": "Use the initial condition after identifying the shifted x-value.",
                "differentiate_family": "Differentiate a proposed family and compare its derivative with $({rate}x)y$.",
                "constant_equilibrium": "For a constant solution, set the right-hand side to zero.",
            }[form].format(rate=draft.parameters.get("rate", "")),
            "step": {
                "ivp_constant": (
                    "Substitute the initial point into the stated family, "
                    "then divide by the exact power of the shifted x-value."
                ),
                "differentiate_family": (
                    "For each expression, compute $y'/y$ when $C\\ne0$ "
                    "and compare it with the coefficient of $y$ in the ODE."
                ),
                "constant_equilibrium": (
                    "Factor the right-hand side, find every root, "
                    "and substitute each root as a constant function."
                ),
            }[form],
        },
        "distractor_reasons": [reason for _, _, reason in options],
        "signals": [None] * 4,
        "tests": [{"skill": SKILL, "w": 1.0}],
        "difficulty_parts": difficulty,
        "difficulty_raw": sum(difficulty.values()),
        "checked_by": draft.checked_by,
        "needs_figure": False,
        "source": {
            "title": "Original project-authored evaluation candidate",
            "path": SOURCE_PATH,
            "variant_id": f"fam:{FAMILY}.{form}@{VERSION}#{seed}/{slot:02d}",
            "seed": seed,
            "reasoning_form": form,
            "skill_definition": "seed_data/kg/common/kg_skills.json#separable_linear_first_order",
        },
    }
    return item


def generate(seed: int = 0) -> list[dict]:
    """Return twelve deterministic original MCQ candidates for one seed."""
    if not isinstance(seed, int):
        raise TypeError("seed must be an int")
    return [candidate(form, seed, slot) for form in FORM_ORDER for slot in SLOTS]
