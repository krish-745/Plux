"""Export original QB-01 bank-format candidates for disposable ME evaluations."""

from __future__ import annotations

import argparse
import hashlib
import json
import random
import sys
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from decimal import Decimal
from fractions import Fraction

FAMILY = "normal_shear"
VERSION = 1
GRAPH = "me"
SKILL = "normal_shear_stress"
SOURCE_PATH = "evals/learning_loop/question_families.py"
EXPORT_OFFSETS = (0, 1)
# In the default set the pin governs at seed 0 and the tension links govern at seed 8.
SERIES_CAPACITY_OFFSETS = (0, 8)

Value = tuple[Fraction, ...]
Distractor = tuple[Value, str]


@dataclass(frozen=True)
class Problem:
    stem: str
    key: Value
    check: Callable[[Value], bool]
    solution: str
    hint: tuple[str, str]
    checked_by: str
    unit: str
    difficulty: tuple[int, int, int, int]
    distractors: tuple[Distractor, ...]
    format: str = "mcq"


def _decimal(value: Fraction) -> str:
    result = Decimal(value.numerator) / Decimal(value.denominator)
    if Fraction(result) != value:
        raise ValueError(f"Cannot display {value} as an exact decimal")
    return format(result, "f")


def _display(value: Value, unit: str) -> str:
    return ", ".join(f"{_decimal(component)} {unit}" for component in value)


def _section_components(rng: random.Random) -> Problem:
    area = rng.choice((100, 125, 200, 250, 400, 500))
    inward, sideways = rng.randint(24, 90), rng.randint(3, 20)
    normal = Fraction(-1000 * inward, area)
    shear = Fraction(1000 * sideways, area)

    def check(value: Value) -> bool:
        # Reconstruct the vector resultant of uniform tractions on the cut, in N.
        signed_normal, tangential = value
        return (signed_normal * area, tangential * area) == (-1000 * inward, 1000 * sideways)

    return Problem(
        stem=(
            f"A cut through a test block has area {area} mm². On this cut the internal force has "
            f"a {inward} kN component pointing into the block perpendicular to the cut and a "
            f"{sideways} kN component parallel to the cut. What are the average normal stress "
            "(positive in tension) and the average shear stress magnitude, in that order, in MPa?"
        ),
        key=(normal, shear),
        check=check,
        solution=(
            f"The inward component compresses the face, so the normal stress is "
            f"−{inward} × 1000 / {area} = {_decimal(normal)} MPa. The parallel "
            f"component gives a shear magnitude of {sideways} × 1000 / {area} = {_decimal(shear)} MPa."
        ),
        hint=(
            "Separate the force perpendicular to the cut from the force along it.",
            "Convert each component to newtons, then divide by the cut area. An inward normal "
            "component is compressive.",
        ),
        checked_by="component_force_reconstruction",
        unit="MPa",
        difficulty=(2, 2, 1, 2),
        distractors=(
            ((-normal, shear), "The inward force produces compression, which has a negative normal stress."),
            ((-shear, -normal), "This interchanges the components perpendicular and parallel to the cut."),
            ((normal, -shear), "A shear stress magnitude is nonnegative."),
        ),
    )


def _pin_plane_comparison(rng: random.Random) -> Problem:
    area = rng.choice((100, 125, 200, 250, 400))
    load = rng.randint(6, 60)
    single = Fraction(1000 * load, area)
    double = single / 2

    def check(value: Value) -> bool:
        # Each plane contributes its own shear force to the force balance.
        one, two = value
        return one * area == 1000 * load and sum((two * area, two * area)) == 1000 * load

    return Problem(
        stem=(
            f"A pin transfers a transverse load of {load} kN. In a lap joint exactly one cross section "
            "of the pin carries the shear. In a symmetric clevis exactly two cross sections carry the "
            f"shear equally. Each cross section has area {area} mm². What is the average shear stress "
            "on one plane in the lap joint and on one plane in the clevis, in that order, in MPa?"
        ),
        key=(single, double),
        check=check,
        solution=(
            f"The lap joint puts all {load} kN through one plane, giving {load} × 1000 / {area} "
            f"= {_decimal(single)} MPa. Each clevis plane carries half the load and has the same area, "
            f"so the stress there is {_decimal(double)} MPa."
        ),
        hint=(
            "Count the cross sections that transmit the load in each joint.",
            "Balance the applied load with the sum of the plane forces, then use one plane's area "
            "with the force on that plane.",
        ),
        checked_by="pin_plane_force_balance",
        unit="MPa",
        difficulty=(1, 2, 2, 2),
        distractors=(
            ((single, single), "This assigns the full load to each clevis plane."),
            ((double, single), "The lap joint has one plane and the clevis has two, in that order."),
            ((single, single * 2), "Adding a plane divides the force per plane by two."),
        ),
    )


def _resized_axial_section(rng: random.Random) -> Problem:
    old_ratio, new_ratio = rng.choice(((2, 1), (3, 1), (3, 2), (4, 3), (5, 4)))
    scale, thickness = rng.randint(6, 18), rng.randint(3, 12)
    old_width, new_width = old_ratio * scale, new_ratio * scale
    measured = new_ratio * rng.randint(9, 39)
    stress = Fraction(measured * old_width, new_width)

    def check(value: Value) -> bool:
        # Infer the two forces separately using section areas in m² and stresses in Pa.
        (new_stress,) = value
        old_force = (measured * 10**6) * Fraction(old_width * thickness, 10**6)
        new_force = (new_stress * 10**6) * Fraction(new_width * thickness, 10**6)
        return old_force == new_force

    return Problem(
        stem=(
            f"A flat tensile coupon {old_width} mm wide and {thickness} mm thick carries an axial "
            f"load that gives an average normal stress of {measured} MPa. A replacement coupon of the "
            f"same thickness is {new_width} mm wide. It carries the same centered axial force. "
            "What is the average normal stress in the replacement coupon, in MPa?"
        ),
        key=(stress,),
        check=check,
        solution=(
            f"The force is unchanged, so stress scales inversely with area. Thickness cancels in "
            f"the area ratio. The replacement stress is {measured} × {old_width} / {new_width} "
            f"= {_decimal(stress)} MPa."
        ),
        hint=(
            "Identify the quantity held constant between the coupons.",
            "Recover the axial force using the original stress and area. Then distribute that force "
            "over the replacement section.",
        ),
        checked_by="independent_si_force_reconstruction",
        unit="MPa",
        difficulty=(2, 2, 2, 2),
        distractors=(
            ((Fraction(measured),), "This keeps the stress unchanged even though the area decreased."),
            ((Fraction(measured, 2),), "A smaller section increases stress at fixed force."),
            ((2 * stress,), "The area ratio already accounts for the entire change in cross section."),
        ),
        format="numeric",
    )


def _bonded_overlap(rng: random.Random) -> Problem:
    width = rng.choice((25, 40, 50, 60))
    overlap = rng.choice((40, 45, 50, 55, 60, 65))
    allowable, preload = rng.randint(12, 20), rng.randint(1, 3)
    capacity = Fraction(allowable * width * overlap, 1000)
    margin = capacity - preload

    def check(value: Value) -> bool:
        # Evaluate the interface stress at the proposed final force in SI units.
        (extra,) = value
        patch_m2 = Fraction(width, 1000) * Fraction(overlap, 1000)
        stress_pa = 1000 * (preload + extra) / patch_m2
        return extra >= 0 and stress_pa == allowable * 10**6

    return Problem(
        stem=(
            f"Two strips overlap over a single rectangular adhesive interface {width} mm wide by "
            f"{overlap} mm long. The existing {preload} kN force acts parallel to the interface. "
            f"Treat the shear stress as uniform and ignore peel. The allowable average shear stress "
            f"is {allowable} MPa. How much additional force can act in the same direction before "
            "this stress limit is reached? Give the force in kN."
        ),
        key=(margin,),
        check=check,
        solution=(
            f"The bonded area is {width} × {overlap} = {width * overlap} mm². Multiplying by the "
            f"allowable stress gives a total capacity of {_decimal(capacity)} kN. Subtract the "
            f"{preload} kN already applied to get {_decimal(margin)} kN."
        ),
        hint=(
            "Distinguish the total force at the stress limit from the force you can still add.",
            "Use the area of the bonded face to find the total force at the stress limit. Then "
            "account for the load already on that face.",
        ),
        checked_by="interface_stress_at_final_load",
        unit="kN",
        difficulty=(2, 2, 2, 3),
        distractors=(
            ((capacity,), "This is the total capacity and includes the force already applied."),
            ((capacity + preload,), "The existing force uses part of the capacity, so subtract it."),
            ((2 * capacity - preload,), "There is one bonded interface. The mating faces define the same plane."),
        ),
    )


def _eccentric_pin_pair(rng: random.Random) -> Problem:
    # 2a < b < 3a also keeps all of the misconception answers distinct.
    a = rng.randint(3, 7)
    b = 2 * a + rng.randint(1, a - 1)
    area = rng.choice((100, 125, 200, 250, 400))
    load = (a + b) * rng.randint(2, 8)
    right_reaction = Fraction(load * a, a + b)
    shear = 1000 * right_reaction / (2 * area)

    def check(value: Value) -> bool:
        # Recover the other reaction by vertical equilibrium, then take moments about the right pin.
        (trial_shear,) = value
        left_n = 1000 * load - trial_shear * area - trial_shear * area
        return left_n * (a + b) == 1000 * load * b

    return Problem(
        stem=(
            "A rigid horizontal mounting bar is supported at its left and right ends by pins. "
            "The supports supply only vertical reactions and no moments. A downward "
            f"{load} kN force acts between them, {100 * a} mm from the left pin and {100 * b} mm "
            f"from the right pin. The right pin has two equally loaded shear planes, each with "
            f"area {area} mm². What is its average shear stress on one plane, in MPa?"
        ),
        key=(shear,),
        check=check,
        solution=(
            f"Take moments about the left pin. The right reaction is {load} × {100 * a} / "
            f"{100 * (a + b)} = {_decimal(right_reaction)} kN. Half passes through each plane "
            f"of the right pin, so the shear stress is {_decimal(shear)} MPa."
        ),
        hint=(
            "Find the support reaction before treating the pin as a shear problem.",
            "Take moments about the left pin to eliminate its reaction. Apportion the right "
            "reaction between the two cross sections that carry shear there.",
        ),
        checked_by="opposite_support_moment_balance",
        unit="MPa",
        difficulty=(3, 3, 3, 3),
        distractors=(
            ((2 * shear,), "This uses the full right reaction on one plane instead of dividing it equally."),
            (
                (Fraction(1000 * load, 4 * area),),
                "This splits the external load equally between supports despite the unequal moment arms.",
            ),
            ((shear * b / a,), "This uses the left support reaction to compute stress at the right pin."),
        ),
    )


def _series_capacity(rng: random.Random) -> Problem:
    link_area = rng.choice((200, 250, 400, 500))
    pin_area = rng.choice((100, 125, 200, 250))
    normal_limit = rng.randint(22, 56)
    shear_limit = rng.randint(30, 74)
    while link_area * normal_limit == pin_area * shear_limit:
        shear_limit = rng.randint(30, 74)
    link_capacity = Fraction(2 * link_area * normal_limit, 1000)
    pin_capacity = Fraction(2 * pin_area * shear_limit, 1000)
    capacity = min(link_capacity, pin_capacity)

    def check(value: Value) -> bool:
        # Trial load is optimal when the local stresses are feasible and at least one is active.
        (trial_kn,) = value
        local_force_n = 500 * trial_kn
        normal_utilization = local_force_n / link_area / normal_limit
        shear_utilization = local_force_n / pin_area / shear_limit
        return trial_kn > 0 and max(normal_utilization, shear_utilization) == 1

    return Problem(
        stem=(
            "A pulling fixture passes its entire tensile load through two identical parallel links "
            f"that share the force equally. Each link has cross-sectional area {link_area} mm² "
            f"and allowable average normal stress {normal_limit} MPa. The forces recombine at a "
            "coupling that transmits the entire load through one transverse pin. The pin has two "
            f"equally loaded shear planes, each {pin_area} mm², with allowable average shear stress "
            f"{shear_limit} MPa. Considering these limits alone, what is the largest total fixture "
            "load in kN?"
        ),
        key=(capacity,),
        check=check,
        solution=(
            f"The two links can carry a total of 2 × {link_area} × {normal_limit} N "
            f"= {_decimal(link_capacity)} kN. The pin can carry 2 × {pin_area} × {shear_limit} N "
            f"= {_decimal(pin_capacity)} kN across its two planes. The full load passes through "
            f"each stage, so the smaller of the two capacities governs: {_decimal(capacity)} kN."
        ),
        hint=(
            "Trace the total force through the links and then through the pin.",
            "Find the total load permitted by each stress limit. Each local section carries half "
            "of the total, and the load must satisfy both limits at once.",
        ),
        checked_by="local_stress_feasibility_and_active_constraint",
        unit="kN",
        difficulty=(3, 3, 3, 3),
        distractors=(
            (
                (max(link_capacity, pin_capacity),),
                "The larger limit overloads the stage with the smaller capacity.",
            ),
            (
                (link_capacity + pin_capacity,),
                "The stages carry the same total load in series. Their capacities do not add.",
            ),
            (
                (capacity / 2,),
                "This reports the force on a single link or pin plane at the governing limit.",
            ),
        ),
    )


FORMS = {
    "section_components": _section_components,
    "pin_plane_comparison": _pin_plane_comparison,
    "resized_axial_section": _resized_axial_section,
    "bonded_overlap": _bonded_overlap,
    "eccentric_pin_pair": _eccentric_pin_pair,
    "series_capacity": _series_capacity,
}


def _rng(form: str, seed: int, stream: str) -> random.Random:
    fingerprint = hashlib.sha256(f"{FAMILY}.{form}@{VERSION}#{seed}/{stream}".encode()).digest()
    return random.Random(int.from_bytes(fingerprint, "big"))


def problem(form: str, seed: int) -> Problem:
    """Generate the problem and its independently checkable key for one variant."""
    return FORMS[form](_rng(form, seed, "data"))


def candidate(form: str, seed: int, *, quick_only: bool = False) -> dict:
    """Render one candidate and refuse a failed key or an accidentally correct distractor."""
    draft = problem(form, seed)
    if not draft.check(draft.key) or any(draft.check(value) for value, _ in draft.distractors):
        raise ValueError(f"{form} seed {seed} failed its key check")
    fmt = "mcq" if quick_only else draft.format
    variant = "_mcq" if fmt != draft.format else ""
    item = {
        "id": f"g_{FAMILY}_{form}{variant}_v{VERSION}_{seed:04d}",
        "family": FAMILY,
        "graph": GRAPH,
        "reasoning_form": form,
        "format": fmt,
        "question_text": draft.stem,
        "solution": draft.solution,
        "hint": dict(zip(("nudge", "step"), draft.hint, strict=True)),
        "tests": [{"skill": SKILL, "w": 1.0}],
        "difficulty_parts": dict(zip(("concepts", "length", "insight", "calculation"), draft.difficulty, strict=True)),
        "difficulty_raw": sum(draft.difficulty),
        "checked_by": draft.checked_by,
        "source": {
            "title": "Original project-authored evaluation candidate",
            "path": SOURCE_PATH,
            "variant_id": f"fam:{FAMILY}.{form}{variant}@{VERSION}#{seed}",
            "seed": seed,
            "reasoning_form": form,
        },
    }
    if fmt == "mcq":
        choices = [(draft.key, ""), *draft.distractors]
        _rng(form, seed, "options").shuffle(choices)
        options = [_display(value, draft.unit) for value, _ in choices]
        if len(set(options)) != 4:
            raise ValueError(f"{form} seed {seed} has colliding options")
        item.update(
            options=options,
            answer="ABCD"[[value for value, _ in choices].index(draft.key)],
            distractor_reasons=[reason for _, reason in choices],
            signals=[None] * 4,
        )
    else:
        (value,) = draft.key
        item.update(answer=_decimal(value), answer_value=float(value), tolerance=0, unit=draft.unit)
    return item


def generate(seed: int = 0, *, exclude_forms: Iterable[str] = (), quick_only: bool = False) -> list[dict]:
    """Return two variants per included form, starting at seed, sorted by ID."""
    excluded = set(exclude_forms)
    unknown = excluded - FORMS.keys()
    if unknown:
        raise ValueError(f"Unknown reasoning forms: {sorted(unknown)}")
    items = [
        candidate(form, seed + offset, quick_only=quick_only)
        for form in FORMS
        if form not in excluded
        for offset in (SERIES_CAPACITY_OFFSETS if form == "series_capacity" else EXPORT_OFFSETS)
    ]
    return sorted(items, key=lambda item: item["id"])


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--quick-only", action="store_true", help="export MCQs for prototype bridge rotation")
    parser.add_argument("--exclude-form", action="append", choices=sorted(FORMS), default=[])
    args = parser.parse_args()
    for item in generate(exclude_forms=args.exclude_form, quick_only=args.quick_only):
        sys.stdout.buffer.write((json.dumps(item, ensure_ascii=False, sort_keys=True) + "\n").encode("utf-8"))


if __name__ == "__main__":
    main()
