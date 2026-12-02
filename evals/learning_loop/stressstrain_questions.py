"""Original, deterministic QB-01 questions for the MEX04 stress-strain skill."""

from __future__ import annotations

from fractions import Fraction
from hashlib import sha256

GENERATOR_VERSION = 1
SKILL = "stress_strain_relation"
FORMS = ("infer_modulus", "predict_extension", "geometry_scaling")
_PROVENANCE = {
    "kind": "original",
    "title": "MEX04 strength of materials syllabus",
    "url": "kg/common/common/courses/MEX04.json",
    "anchor": "stress_strain_relation",
    "reference": "PRD v2 04f §2 (QB-01)",
    "licence": "Original item; syllabus used for skill alignment only",
    "attribution": "Original stem authored for this evaluation family.",
    "quote": False,
}


def _draw(seed: int, slot: int, key: str, lo: int, hi: int) -> int:
    raw = f"stress-strain-v{GENERATOR_VERSION}:{seed}:{slot}:{key}".encode("ascii")
    return lo + int.from_bytes(sha256(raw).digest()[:8], "big") % (hi - lo + 1)


def _frac(value: Fraction) -> str:
    return str(value.numerator) if value.denominator == 1 else f"{value.numerator}/{value.denominator}"


def _solver(form: str, p: dict[str, int]) -> Fraction:
    """Forward equations, expressed with exact integers and rational results."""
    if form == "infer_modulus":
        # E[GPa] = stress[MPa] / (1000 * strain[dimensionless])
        return Fraction(p["stress_mpa"] * 1000, p["strain_micro"])
    if form == "predict_extension":
        # delta[mm] = P[kN] L[mm] / (A[mm^2] E[GPa])
        return Fraction(p["load_kn"] * p["length_mm"], p["area_mm2"] * p["modulus_gpa"])
    if form == "geometry_scaling":
        # Extension proportionality from delta=PL/(AE); factor is changed/original.
        return Fraction(p["length_factor"] * p["load_factor"], p["area_factor"] * p["modulus_factor"])
    raise ValueError(f"unknown reasoning form: {form}")


def _parameters(seed: int, slot: int, form: str) -> dict[str, int]:
    if form == "infer_modulus":
        strain = _draw(seed, slot, "strain_units", 1, 2) * 1000
        modulus = _draw(seed, slot, "modulus", 100, 240)
        return {"strain_micro": strain, "stress_mpa": modulus * strain // 1000, "target_gpa": modulus}
    if form == "predict_extension":
        return {
            "load_kn": _draw(seed, slot, "load", 8, 40),
            "area_mm2": _draw(seed, slot, "area", 40, 200),
            "modulus_gpa": _draw(seed, slot, "modulus", 100, 240),
            "length_mm": _draw(seed, slot, "length", 500, 2000),
        }
    # One variable changes at a time; indices select length, area, modulus, load.
    selected = (slot - 8) % 4
    factors = [1, 1, 1, 1]
    factors[selected] = 2
    return {
        "length_factor": factors[0],
        "area_factor": factors[1],
        "modulus_factor": factors[2],
        "load_factor": factors[3],
    }


def _stem_solution(form: str, p: dict[str, int], answer: Fraction) -> tuple[str, str]:
    if form == "infer_modulus":
        stem = (
            f"A straight prismatic bar remains in the small-strain linear-elastic range. "
            f"At one reading its engineering stress is {p['stress_mpa']} MPa and its engineering strain is "
            f"{p['strain_micro']} microstrain (dimensionless strain {p['strain_micro']}/1,000,000). "
            "What is Young's modulus in GPa?"
        )
        solution = (
            f"For engineering stress and strain, E=σ/ε. Thus E = {p['stress_mpa']} MPa / "
            f"({p['strain_micro']}/1,000,000) = {p['stress_mpa']}×1,000,000/{p['strain_micro']} MPa "
            f"= {_frac(answer * 1000)} MPa = {_frac(answer)} GPa. The stress/strain ratio has pressure units."
        )
        return stem, solution
    if form == "predict_extension":
        stem = (
            f"A straight bar is loaded axially in the small-strain linear-elastic range. Its tensile load is "
            f"{p['load_kn']} kN, original cross-sectional area {p['area_mm2']} mm², Young's modulus "
            f"{p['modulus_gpa']} GPa, and original length {p['length_mm']} mm. Assuming uniform axial stress "
            "and engineering dimensions, what is its extension in mm?"
        )
        solution = (
            "Use δ=PL/(AE). With P in kN, A in mm², E in GPa, and L in mm, the factors of 1000 "
            "in kN→N and GPa→N/mm² cancel: δ[mm]=P[kN]L[mm]/(A[mm²]E[GPa]). "
            f"Therefore δ = {p['load_kn']}×{p['length_mm']}/({p['area_mm2']}×{p['modulus_gpa']}) "
            f"= {_frac(answer)} mm."
        )
        return stem, solution
    changed = next(k for k in ("length_factor", "area_factor", "modulus_factor", "load_factor") if p[k] != 1)
    label = {
        "length_factor": "original length",
        "area_factor": "cross-sectional area",
        "modulus_factor": "Young's modulus",
        "load_factor": "axial load",
    }[changed]
    stem = (
        "A straight uniform bar has original length 1000 mm, area 100 mm², Young's modulus 200 GPa, "
        "and tensile load 20 kN. It remains in the small-strain linear-elastic range; use engineering "
        "stress and strain, so δ=PL/(AE). If only its "
        f"{label} is doubled and the other three quantities stay fixed, by what factor does its axial extension change?"
    )
    factor = _frac(answer)
    outcome = (
        "doubles" if answer == 2 else "is halved" if answer == Fraction(1, 2) else f"changes by a factor of {factor}"
    )
    solution = (
        f"From δ=PL/(AE), extension is proportional to load and length and inversely proportional to area "
        f"and modulus. Doubling {label} therefore gives δ₂/δ₁={factor}; the extension {outcome}."
    )
    return stem, solution


def _options(answer: Fraction, seed: int, slot: int) -> tuple[list[str], str]:
    # Nearby rational/integer distractors capture unit-conversion and proportionality errors.
    candidates = [
        answer * 1000,
        answer / 1000,
        answer * 2,
        answer / 2,
        answer + 1,
        answer - 1,
        Fraction(1, 2),
        Fraction(2),
        Fraction(1),
    ]
    wrong: list[Fraction] = []
    for candidate in candidates:
        if candidate != answer and candidate not in wrong:
            wrong.append(candidate)
        if len(wrong) == 3:
            break
    # Deterministic shuffle by a stable hash; all options remain distinct.
    correct = (slot + seed) % 4
    wrong_order = sorted(wrong, key=lambda value: sha256(f"{seed}:{slot}:{value}".encode("ascii")).digest())
    arranged = list(wrong_order)
    arranged.insert(correct, answer)
    return [_frac(v) for v in arranged], "ABCD"[correct]


def _build(seed: int, slot: int) -> dict:
    form = FORMS[slot // 4]
    p = _parameters(seed, slot, form)
    answer = _solver(form, p)
    # Check the independently parameterized target for modulus readings.
    if form == "infer_modulus" and answer != p["target_gpa"]:
        raise ArithmeticError("constructed stress-strain reading does not recover its modulus")
    stem, solution = _stem_solution(form, p, answer)
    options, key = _options(answer, seed, slot)
    token = f"m{abs(seed)}" if seed < 0 else f"p{seed}"
    return {
        "id": f"g_stress_strain_v{GENERATOR_VERSION}_s{token}_{slot + 1:02d}",
        "question_text": stem,
        "format": "mcq",
        "options": options,
        "answer": key,
        "worked_solution": solution,
        "reasoning_form": form,
        "tests": [{"skill": SKILL, "w": 1.0}],
        "provenance": dict(_PROVENANCE),
        "needs_figure": False,
    }


def generate(seed: int = 0) -> list[dict]:
    """Return twelve seed-stable, original stress-strain questions."""
    if not isinstance(seed, int):
        raise TypeError("seed must be an integer")
    return [_build(seed, slot) for slot in range(12)]
