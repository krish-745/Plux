"""Small deterministic scalar-RNN learning-loop MCQs."""

from __future__ import annotations

from hashlib import sha256

VERSION = 1
SKILL = "rnn_intro"
FORMS = ("final_state", "missing_input", "reset_reorder")
_SOURCE = {
    "kind": "original",
    "title": "Original scalar recurrence exercise",
    "path": "evals/learning_loop/rnnintro_questions.py",
    "anchor": "rnn_intro / scalar hidden-state recurrence",
    "quote": False,
    "attribution": "Original toy examples authored for this evaluation family.",
}


def _draw(seed: int, slot: int, name: str, low: int, high: int) -> int:
    material = f"rnnintro-v{VERSION}:{seed}:{slot}:{name}".encode("ascii")
    value = int.from_bytes(sha256(material).digest()[:8], "big")
    return low + value % (high - low + 1)


def _case(seed: int, slot: int) -> dict[str, int | tuple[int, ...]]:
    return {
        "a": _draw(seed, slot, "a", 1, 3),
        "b": _draw(seed, slot, "b", 1, 3),
        "h0": _draw(seed, slot, "h0", 0, 3),
        "inputs": tuple(_draw(seed, slot, f"x{i}", 0, 4) for i in range(3)),
        "missing": _draw(seed, slot, "missing", 0, 4),
    }


def _unrolled(a: int, b: int, h0: int, inputs: tuple[int, ...]) -> int:
    """Closed-form expansion of h_t = a*h_(t-1) + b*x_t."""
    total = a ** len(inputs) * h0
    total += sum(b * (a ** (len(inputs) - i - 1)) * x for i, x in enumerate(inputs))
    return total


def _solve(form: str, p: dict[str, int | tuple[int, ...]]) -> int:
    a, b, h0 = int(p["a"]), int(p["b"]), int(p["h0"])
    inputs = p["inputs"]
    assert isinstance(inputs, tuple)
    if form == "final_state":
        return _unrolled(a, b, h0, inputs)
    if form == "missing_input":
        values = (inputs[0], int(p["missing"]), inputs[2])
        target = _unrolled(a, b, h0, values)
        numerator = target - a**3 * h0 - b * a**2 * inputs[0] - b * inputs[2]
        denominator = a * b
        if numerator % denominator:
            raise ArithmeticError("generated missing input is not integral")
        return numerator // denominator
    if form == "reset_reorder":
        reversed_inputs = tuple(reversed(inputs))
        return _unrolled(a, b, 0, inputs) - _unrolled(a, b, 0, reversed_inputs)
    raise ValueError(f"unknown reasoning form: {form}")


def _render(form: str, p: dict[str, int | tuple[int, ...]], answer: int) -> tuple[str, str]:
    a, b, h0 = int(p["a"]), int(p["b"]), int(p["h0"])
    inputs = p["inputs"]
    assert isinstance(inputs, tuple)
    recurrence = f"h_t = {a}h_(t-1) + {b}x_t"
    if form == "final_state":
        stem = (
            f"A toy scalar RNN starts at h_0={h0} and uses {recurrence}. "
            f"For inputs x_1,x_2,x_3={inputs}, what is h_3?"
        )
        solution = f"Unroll: h_3 = {a}^3({h0}) + {b}[{a}^2({inputs[0]}) + {a}({inputs[1]}) + {inputs[2]}] = {answer}."
    elif form == "missing_input":
        missing = int(p["missing"])
        target = _unrolled(a, b, h0, (inputs[0], missing, inputs[2]))
        stem = (
            f"A toy scalar RNN starts at h_0={h0} and uses {recurrence}. Its inputs are "
            f"x_1={inputs[0]}, x_2=?, x_3={inputs[2]}. If h_3={target}, what is x_2?"
        )
        solution = (
            f"Unrolling gives h_3 = {a}^3({h0}) + {b}[{a}^2({inputs[0]}) + "
            f"{a}x_2 + {inputs[2]}]. Set this to {target} and solve: x_2 = {answer}."
        )
    else:
        stem = (
            f"For a toy scalar RNN with {recurrence}, process x_1,x_2,x_3={inputs} "
            "from h_0=0. Compare the final state in listed order with the state for "
            "reversed input order, also from h_0=0. What is listed-order state minus "
            "reversed-order state?"
        )
        solution = (
            f"With reset h_0=0, listed order gives {a}^2*{b}*{inputs[0]} + "
            f"{a}*{b}*{inputs[1]} + {b}*{inputs[2]}; reversed order swaps the "
            f"inputs' positions. The difference is {answer}."
        )
    return stem, solution


def _build(seed: int, slot: int) -> dict:
    form = FORMS[slot // 4]
    p = _case(seed, slot)
    answer = _solve(form, p)
    # Distinct, bounded distractors keep every row a four-option MCQ.
    wrong = []
    offset = 1
    while len(wrong) < 3:
        candidate = answer + offset
        if candidate not in wrong:
            wrong.append(candidate)
        offset += 1
    correct = (slot + seed) % 4
    values, wrong_iter = [], iter(wrong)
    for index in range(4):
        values.append(answer if index == correct else next(wrong_iter))
    stem, solution = _render(form, p, answer)
    return {
        "id": f"g_rnnintro_v{VERSION}_s{seed}_n{slot + 1:02d}",
        "format": "mcq",
        "question_text": stem,
        "options": [str(value) for value in values],
        "answer": "ABCD"[correct],
        "solution": solution,
        "reasoning_form": form,
        "tests": [{"skill": SKILL, "w": 1.0}],
        "provenance": dict(_SOURCE),
        "needs_figure": False,
        "generator_version": VERSION,
        "seed": seed,
    }


def generate(seed: int = 0) -> list[dict]:
    """Return 12 reproducible, figure-free MCQs: four per scalar-RNN reasoning form."""
    if not isinstance(seed, int):
        raise TypeError("seed must be an integer")
    return [_build(seed, slot) for slot in range(12)]
