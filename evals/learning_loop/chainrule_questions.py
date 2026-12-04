"""Deterministic, original multivariable chain-rule eval questions."""

from __future__ import annotations

from hashlib import sha256

GENERATOR_VERSION = 1
FAMILY = "chainrule_questions"
SKILL = "multivariable_chain_rule"
FORM_IDS = ("sum_both_paths", "changed_partial", "identify_missing_path")
_SOURCE = {
    "kind": "original",
    "title": "MAX01 Calculus and Linear Algebra skill map",
    "url": "kg/common/common/courses/MAX01.json",
    "anchor": "multivariable_chain_rule",
    "quote": False,
    "attribution": "Original item authored for this family; syllabus used for skill alignment only.",
}


def _number(seed: int, slot: int, name: str, low: int, high: int) -> int:
    digest = sha256(f"chainrule-v{GENERATOR_VERSION}:{seed}:{slot}:{name}".encode()).digest()
    return low + int.from_bytes(digest[:4], "big") % (high - low + 1)


def _parameters(seed: int, slot: int) -> dict[str, int]:
    # Keep both inner maps nondegenerate while allowing readable, signed values.
    return {
        "a": _number(seed, slot, "a", 1, 3), "b": _number(seed, slot, "b", 1, 3),
        "c": _number(seed, slot, "c", -2, 2), "d": _number(seed, slot, "d", 1, 3),
        "e": _number(seed, slot, "e", 1, 3), "f": _number(seed, slot, "f", -2, 2),
        "A": _number(seed, slot, "A", 1, 3), "B": _number(seed, slot, "B", -2, 2),
        "C": _number(seed, slot, "C", 1, 3), "D": _number(seed, slot, "D", -3, 3),
        "E": _number(seed, slot, "E", -3, 3), "F": _number(seed, slot, "F", -2, 2),
        "x": _number(seed, slot, "x", -2, 2), "y": _number(seed, slot, "y", -2, 2),
    }


def _uv(p: dict[str, int], x: int, y: int) -> tuple[int, int]:
    return p["a"] * x + p["b"] * y + p["c"], p["d"] * x + p["e"] * y + p["f"]


def _z_derivatives(p: dict[str, int], x: int, y: int) -> tuple[int, int, int, int]:
    u, v = _uv(p, x, y)
    zu = 2 * p["A"] * u + p["B"] * v + p["D"]
    zv = p["B"] * u + 2 * p["C"] * v + p["E"]
    return zu * p["a"] + zv * p["d"], zu * p["b"] + zv * p["e"], zu * p["a"], zv * p["d"]


def _outer(p: dict[str, int], u: int, v: int) -> int:
    return p["A"] * u * u + p["B"] * u * v + p["C"] * v * v + p["D"] * u + p["E"] * v + p["F"]


def _composed(p: dict[str, int], x: int, y: int) -> int:
    return _outer(p, *_uv(p, x, y))


def _independent_composed_derivatives(p: dict[str, int], x: int, y: int) -> tuple[int, int]:
    """Exact centered differences of the expanded composition (degree at most two)."""
    zx = (_composed(p, x + 1, y) - _composed(p, x - 1, y)) // 2
    zy = (_composed(p, x, y + 1) - _composed(p, x, y - 1)) // 2
    return zx, zy


def _term(coefficient: int, variable: str) -> str:
    return (f"{coefficient}{variable}" if coefficient != 1 else variable) if coefficient else "0"


def _expressions(p: dict[str, int]) -> tuple[str, str, str]:
    u = f"{_term(p['a'], 'x')} + {_term(p['b'], 'y')} + ({p['c']})"
    v = f"{_term(p['d'], 'x')} + {_term(p['e'], 'y')} + ({p['f']})"
    z = f"{p['A']}u^2 + ({p['B']})uv + {p['C']}v^2 + ({p['D']})u + ({p['E']})v + ({p['F']})"
    return z, u, v


def _build(seed: int, slot: int) -> dict:
    p = _parameters(seed, slot)
    form = FORM_IDS[slot // 4]
    x, y = p["x"], p["y"]
    zx, zy, path_u, path_v = _z_derivatives(p, x, y)
    checked_zx, checked_zy = _independent_composed_derivatives(p, x, y)
    if (zx, zy) != (checked_zx, checked_zy):
        raise ArithmeticError(f"composed finite-difference check failed for seed={seed}, slot={slot}")
    answer = (zx, zy, path_v)[slot // 4]
    z, u, v = _expressions(p)
    if form == "sum_both_paths":
        stem = (
            f"Let $z(u,v)={z}$, $u(x,y)={u}$, and $v(x,y)={v}$. "
            f"Find $\\partial z/\\partial x$ at $(x,y)=({x},{y})$, "
            "including both chain-rule paths."
        )
        solution = (
            f"$z_u={2*p['A']}u+({p['B']})v+({p['D']})$ and "
            f"$z_v=({p['B']})u+{2*p['C']}v+({p['E']})$. "
            f"Thus $z_x=z_u u_x+z_v v_x={path_u}+{path_v}={answer}$."
        )
    elif form == "changed_partial":
        stem = (
            f"For $z(u,v)={z}$, $u(x,y)={u}$, and $v(x,y)={v}$, "
            f"compute $\\partial z/\\partial y$ at $(x,y)=({x},{y})$."
        )
        solution = (
            "The y derivative follows both paths: $z_y=z_u u_y+z_v v_y$. "
            f"At the given point the two terms sum to {answer}."
        )
    else:
        stem = (
            f"For $z(u,v)={z}$, $u(x,y)={u}$, and $v(x,y)={v}$, "
            "the chain rule gives $z_x=z_u u_x+z_v v_x$. "
            f"At $(x,y)=({x},{y})$, what is the missing second-path "
            "contribution $z_v v_x$?"
        )
        solution = f"At the point, $z_v v_x={path_v}$, so the missing contribution is {answer}."

    # Standard chain-rule errors, evaluated from the same point, with a
    # deterministic fallback only when a particular case makes errors coincide.
    if form == "sum_both_paths":
        candidates = [path_u, path_v, zx + path_v]
    elif form == "changed_partial":
        candidates = [path_u, path_v, zy + path_u]
    else:
        candidates = [path_u, path_u + path_u, path_v]
    wrong = []
    for value in candidates:
        if value != answer and value not in wrong:
            wrong.append(value)
    delta = 1
    while len(wrong) < 3:
        value = answer + delta * (-1 if delta % 2 else 1)
        if value != answer and value not in wrong:
            wrong.append(value)
        delta += 1
    key_index = (seed + slot) % 4
    choices = iter(wrong)
    options = [str(answer if i == key_index else next(choices)) for i in range(4)]
    token = sha256(str(seed).encode()).hexdigest()[:10]
    return {
        "id": f"g_eval_chainrule_v{GENERATOR_VERSION}_s{token}_{slot + 1:02d}",
        "format": "mcq", "question_text": stem, "options": options,
        "answer": "ABCD"[key_index],
        "distractor_reasons": [
            "" if i == key_index else "Omits or miscomputes a chain-rule contribution."
            for i in range(4)
        ],
        "solution": solution, "tests": [{"skill": SKILL, "w": 1.0}],
        "form_id": f"{SKILL}_v{GENERATOR_VERSION}_{form}_s{token}_{slot + 1:02d}",
        "reasoning_form": form, "needs_figure": False, "source": dict(_SOURCE),
        "provenance": dict(_SOURCE),
        "checked_by": "exact_centered_finite_difference_of_composition",
        "generator_version": GENERATOR_VERSION,
        "seed": seed,
    }


def generate(seed: int = 0) -> list[dict]:
    """Return twelve reproducible candidates, four for each reasoning form."""
    if not isinstance(seed, int):
        raise TypeError("seed must be an integer")
    return [_build(seed, slot) for slot in range(12)]
