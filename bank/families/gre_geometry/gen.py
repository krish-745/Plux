"""GRE quantitative geometry item generator (no figures; described in words).

Difficulty rule: concepts count distinct geometric ideas (angle rules,
Pythagoras/special triangles, similarity, polygon sums, circle arcs/sectors,
3D solids, coordinate distance); length counts reasoning steps and multi-step
conversions; insight reflects triangle inequality, scale-squared ratios,
inscribed/tangent geometry or undetermined QC bounds; calculation scales with
multi-digit inputs, pi/radical expressions and fractions. Each part is 1 to 4.
"""
from fractions import Fraction as F
from math import pi, sqrt
from random import Random

from bank.common import write_items

FAMILY = "gre_geometry"
SKILLS = ("geometric_constructions", "area_volume_applications", "distance_metrics")

QC_OPTIONS = [
    "Quantity A is greater",
    "Quantity B is greater",
    "The two quantities are equal",
    "The relationship cannot be determined from the information given",
]


def difficulty(meta):
    """Score (concepts, length, insight, calculation) in 1..4 from item metadata."""
    c = min(4, max(1, meta["concepts"]))
    l = min(4, max(1, meta["length"]))
    ins = min(4, max(1, meta["insight"]))
    calc = 1 + (meta["mag"] >= 25) + meta["has_irr"] + (meta["mag"] >= 120 or meta["two_step_calc"])
    calc = min(4, max(1, calc))
    return {"concepts": c, "length": l, "insight": ins, "calculation": calc}


def _fmt_frac(val):
    val = F(val)
    return str(val.numerator) if val.denominator == 1 else f"{val.numerator}/{val.denominator}"


def _fmt_pi(coeff):
    coeff = F(coeff)
    if coeff == 1:
        return "pi"
    return f"{_fmt_frac(coeff)}*pi"


def _fmt_sqrt(k, n):
    if k == 1:
        return f"sqrt({n})"
    return f"{k}*sqrt({n})"


def _make_mcq(rng, key_idx, ans_str, distractors, raw_item):
    seen = {ans_str}
    wrong = []
    for opt, reason in distractors:
        s = str(opt)
        if s not in seen:
            seen.add(s)
            wrong.append((s, reason))
    if len(wrong) < 3:
        return None
    wrong = wrong[:3]
    rng.shuffle(wrong)
    choices = list(wrong)
    choices.insert(key_idx, (ans_str, ""))
    item = dict(raw_item)
    item.update(
        format="mcq",
        options=[c[0] for c in choices],
        answer="ABCD"[key_idx],
        distractor_reasons=[c[1] for c in choices],
    )
    return item


def _make_qc(key_idx, stem, solution, skill, meta, checked_by):
    reasons = [
        "Quantity A is not always larger across the valid geometric configurations.",
        "Quantity B is not always larger across the valid geometric configurations.",
        "The two quantities are not always equal.",
        "The relationship can be determined uniquely from the given geometric facts.",
    ]
    reasons[key_idx] = ""
    parts = difficulty(meta)
    return {
        "family": FAMILY,
        "format": "mcq",
        "question_text": stem,
        "options": list(QC_OPTIONS),
        "answer": "ABCD"[key_idx],
        "distractor_reasons": reasons,
        "solution": solution,
        "tests": [{"skill": skill, "w": 1.0}],
        "difficulty_parts": parts,
        "difficulty_raw": sum(parts.values()),
        "checked_by": checked_by,
        "meta": meta,
    }


def _angle_polygon_items():
    """Angles, parallel lines, and polygon interior angles (skill: geometric_constructions)."""
    out = []
    # Triangle & parallel line angles (easy)
    for i, (a, b) in enumerate([(42, 68), (35, 75)]):
        ans = F(180 - a - b)
        assert a + b + ans == 180
        stem = f"In triangle $ABC$, angle $A$ measures ${a}^\\circ$ and angle $B$ measures ${b}^\\circ$. What is the degree measure of angle $C$?"
        sol = f"Angles in a triangle sum to $180^\\circ$: $180 - {a} - {b} = {ans}^\\circ$."
        d_list = [(str(a + b), "Computes the exterior angle instead of angle C."),
                  (str(90 - a), "Uses complementary 90 degrees instead of 180."),
                  (str(ans + 10), "Arithmetic error subtracting from 180.")]
        meta = {"kind": "tri_ang", "a": a, "b": b, "concepts": 1, "length": 1, "insight": 1,
                "mag": max(a, b), "has_irr": False, "two_step_calc": False}
        out.append((i % 2 == 1, stem, str(ans), float(ans), 0, d_list, sol, "geometric_constructions", meta, "angle_sum_180"))

    # Parallel lines cut by transversal (easy/medium)
    for i, (x_coeff, const_val, target_mode) in enumerate([(2, 20, "acute"), (3, -15, "obtuse")]):
        # Two supplementary interior angles: (x_coeff*x + const_val) + x = 180
        x = F(180 - const_val, x_coeff + 1)
        big = x_coeff * x + const_val
        assert x + big == 180
        ans = min(x, big) if target_mode == "acute" else max(x, big)
        sign_c = f"+ {const_val}" if const_val >= 0 else f"- {-const_val}"
        stem = (f"Two parallel lines are cut by a transversal. Two consecutive interior angles measure "
                f"$x^\\circ$ and $({x_coeff}x {sign_c})^\\circ$. What is the degree measure of the "
                f"{'smaller' if target_mode == 'acute' else 'larger'} angle?")
        sol = f"Consecutive interior angles are supplementary: $x + {x_coeff}x {sign_c} = 180 \\Rightarrow x = {x}$, giving angles ${x}^\\circ$ and ${big}^\\circ$."
        other = max(x, big) if target_mode == "acute" else min(x, big)
        d_list = [(str(other), "Gives the other angle in the supplementary pair."),
                  (str(F(90 - const_val, x_coeff + 1)), "Assumes the angles sum to 90 instead of 180."),
                  (str(ans + 5), "Arithmetic error solving for x.")]
        meta = {"kind": "par_ang", "x_coeff": x_coeff, "const_val": const_val, "target_mode": target_mode,
                "concepts": 2, "length": 2, "insight": 2, "mag": 90, "has_irr": False, "two_step_calc": False}
        out.append((i == 1, stem, str(ans), float(ans), 0, d_list, sol, "geometric_constructions", meta, "parallel_supplementary_check"))

    # Polygon interior angles (medium & hard)
    poly_cases = [
        (6, "sum", 2, 1, 2),       # hexagon sum = 720
        (8, "each", 2, 2, 2),      # regular octagon single interior = 135
        (156, "sides", 3, 3, 3),   # regular polygon interior 156 -> exterior 24 -> 360/24 = 15 sides
    ]
    for i, (val, mode, conc, leng, ins) in enumerate(poly_cases):
        if mode == "sum":
            ans = F((val - 2) * 180)
            assert ans // 180 + 2 == val
            stem = f"What is the sum, in degrees, of the interior angles of a convex {val}-sided polygon?"
            sol = f"The interior angle sum is $(n - 2) \\times 180^\\circ = ({val} - 2) \\times 180^\\circ = {ans}^\\circ$."
            d_list = [(str(val * 180), "Uses n * 180 instead of (n - 2) * 180."),
                      (str((val - 1) * 180), "Uses (n - 1) instead of (n - 2)."),
                      ("360", "Gives the sum of exterior angles instead of interior angles.")]
        elif mode == "each":
            ans = F((val - 2) * 180, val)
            ext = F(360, val)
            assert ans + ext == 180
            stem = f"What is the degree measure of each interior angle of a regular {val}-sided polygon?"
            sol = f"Each exterior angle is $360^\\circ / {val} = {ext}^\\circ$, so each interior angle is $180^\\circ - {ext}^\\circ = {ans}^\\circ$."
            d_list = [(str(ext), "Gives the exterior angle instead of the interior angle."),
                      (str((val - 2) * 180), "Gives the sum of all interior angles."),
                      (str(ans - 10), "Arithmetic error dividing by n.")]
        else:
            ext = 180 - val
            ans = F(360, ext)
            assert (int(ans) - 2) * 180 == int(ans) * val
            stem = f"Each interior angle of a regular polygon measures ${val}^\\circ$. How many sides does the polygon have?"
            sol = f"Each exterior angle is $180^\\circ - {val}^\\circ = {ext}^\\circ$. Since exterior angles sum to $360^\\circ$, $n = 360 / {ext} = {ans}$."
            d_list = [(str(ans - 2), "Subtracts 2 from the number of sides."),
                      (str(ans + 2), "Adds 2 from the (n - 2) formula incorrectly."),
                      (str(360 // (180 - val + 6)), "Miscomputes the exterior angle.")]
        meta = {"kind": "poly", "val": val, "mode": mode, "concepts": conc, "length": leng, "insight": ins,
                "mag": 360 if mode == "sides" else int(ans), "has_irr": False, "two_step_calc": mode == "sides"}
        out.append((i % 2 == 0, stem, str(ans), float(ans), 0, d_list, sol, "geometric_constructions", meta, "interior_exterior_sum_check"))
    return out


def _triangle_items():
    """Pythagoras, 30-60-90, 45-45-90, and similar triangles."""
    out = []
    # Pythagorean triples (easy)
    for i, (a, b, c, ask) in enumerate([(3, 4, 5, "hyp"), (5, 12, 13, "hyp")]):
        assert a * a + b * b == c * c
        if ask == "hyp":
            ans = F(c)
            stem = f"A right triangle has legs of lengths ${a}$ and ${b}$. What is the length of its hypotenuse?"
            sol = f"By the Pythagorean theorem, $\\sqrt{{{a}^2 + {b}^2}} = \\sqrt{{{a*a + b*b}}} = {c}$."
            d_list = [(str(a + b), "Adds the two legs without squaring."),
                      (str(c + 2), "Arithmetic error in the square root."),
                      (str(a * b // 2), "Computes the area instead of the hypotenuse.")]
        else:
            ans = F(b)
            stem = f"A right triangle has hypotenuse ${c}$ and one leg of length ${a}$. What is the length of the other leg?"
            sol = f"$\\sqrt{{{c}^2 - {a}^2}} = \\sqrt{{{c*c - a*a}}} = {b}$."
            d_list = [(str(c - a), "Subtracts lengths without squaring."),
                      (str(c + a), "Adds instead of subtracting squares."),
                      (str(b - 2), "Miscomputes c^2 - a^2.")]
        meta = {"kind": "pyth", "a": a, "b": b, "c": c, "ask": ask, "concepts": 1, "length": 1 + (i == 2), "insight": 1,
                "mag": c, "has_irr": False, "two_step_calc": False}
        out.append((i == 1, stem, str(ans), float(ans), 0, d_list, sol, "geometric_constructions", meta, "pythagorean_identity"))

    # Special right triangles 30-60-90 & 45-45-90 (medium/hard, exact k*sqrt(n) MCQ and numeric)
    spec_cases = [
        # (kind, input_val, ask, ans_str, ans_val, tol, skill, conc, leng, ins, mag)
        ("45_45_90", 6, "hyp_mcq", "6*sqrt(2)", 6 * sqrt(2), 0, "geometric_constructions", 2, 2, 2, 6,
         "An isosceles right triangle has legs of length $6$. What is the length of its hypotenuse?",
         [("6*sqrt(3)", "Confuses 45-45-90 with 30-60-90 ratios."), ("12", "Doubles the leg length."), ("3*sqrt(2)", "Divides by 2 instead of multiplying by sqrt(2).")],
         "In a 45-45-90 triangle, the hypotenuse is $\\text{leg} \\times \\sqrt{2} = 6\\sqrt{2}$."),
        ("30_60_90", 10, "long_leg_mcq", "5*sqrt(3)", 5 * sqrt(3), 0, "geometric_constructions", 2, 2, 2, 10,
         "A 30-60-90 right triangle has hypotenuse $10$. What is the length of the leg opposite the $60^\\circ$ angle?",
         [("5*sqrt(2)", "Uses sqrt(2) from a 45-45-90 triangle."), ("10*sqrt(3)", "Multiplies the hypotenuse by sqrt(3) instead of the short leg."), ("5", "Gives the side opposite 30 degrees.")],
         "The short leg opposite $30^\\circ$ is $10/2 = 5$, so the leg opposite $60^\\circ$ is $5\\sqrt{3}$."),
        ("30_60_90_area", 8, "eq_tri_area", "16*sqrt(3)", 16 * sqrt(3), 0, "area_volume_applications", 3, 3, 3, 16,
         "What is the area of an equilateral triangle with side length $8$?",
         [("32*sqrt(3)", "Forgets the 1/2 in base * height / 2."), ("16*sqrt(2)", "Uses sqrt(2) instead of sqrt(3)."), ("64", "Squares the side length without the equilateral factor.")],
         "Height is $4\\sqrt{3}$, so area is $\\frac{1}{2}(8)(4\\sqrt{3}) = 16\\sqrt{3}$."),
    ]
    for kind, iv, ask, a_str, a_val, tol, skill, conc, leng, ins, mag, stem, d_list, sol in spec_cases:
        meta = {"kind": kind, "iv": iv, "ask": ask, "concepts": conc, "length": leng, "insight": ins,
                "mag": mag, "has_irr": True, "two_step_calc": "area" in kind}
        out.append((True, stem, a_str, a_val, tol, d_list, sol, skill, meta, "special_triangle_pythagoras_check"))

    # Similar triangles (medium & hard)
    sim_cases = [
        # (s1, s2, k_num, k_den, mode)
        (6, 8, 3, 2, "side", 2, 2, 2),      # side 6 scaled by 3/2 -> 9
        (4, 10, 5, 2, "area_ratio", 3, 3, 3), # sides 4 and 10 -> ratio 5/2 -> area ratio 25/4
        (5, 12, 2, 1, "scaled_area", 3, 3, 3), # right tri 5-12-13 (area 30) scaled by 2 -> area 120
    ]
    for i, (s1, s2, kn, kd, mode, conc, leng, ins) in enumerate(sim_cases):
        if mode == "side":
            ans = F(s1 * kn, kd)
            stem = f"Triangle $ABC$ is similar to triangle $DEF$, with $AB = {s1}$ corresponding to $DE = {s1 * kn // kd}$ and $BC = {s2}$ corresponding to $EF$. What is the length of $EF$?"
            ans = F(s2 * kn, kd)
            stem = f"Triangles $ABC$ and $DEF$ are similar. Side $AB = {s1}$ corresponds to $DE = {s1 * kn // kd}$, and side $BC = {s2}$ corresponds to $EF$. What is $EF$?"
            sol = f"The scale factor is $({s1 * kn // kd})/{s1} = {kn}/{kd}$, so $EF = {s2} \\times \\frac{{{kn}}}{{{kd}}} = {ans}$."
            d_list = [(str(s2 + (s1 * kn // kd - s1)), "Adds the difference of sides instead of scaling."),
                      (str(F(s2 * kd, kn)), "Inverts the scale factor."),
                      (str(ans + 2), "Arithmetic error scaling.")]
            skill = "geometric_constructions"
        elif mode == "area_ratio":
            ratio = F(s2, s1)
            ans = ratio * ratio
            stem = f"Two similar triangles have corresponding sides of lengths ${s1}$ and ${s2}$. What is the ratio of the area of the larger triangle to the area of the smaller triangle?"
            sol = f"The side ratio is ${s2}/{s1} = {_fmt_frac(ratio)}$, so the area ratio is $({_fmt_frac(ratio)})^2 = {_fmt_frac(ans)}$."
            d_list = [(_fmt_frac(ratio), "Gives the linear side ratio instead of squaring it."),
                      (_fmt_frac(ratio * 2), "Doubles the ratio instead of squaring."),
                      (_fmt_frac(1 / ans), "Inverts the ratio (smaller to larger).")]
            skill = "area_volume_applications"
        else:
            base_area = F(s1 * s2, 2)
            ans = base_area * kn * kn
            stem = f"A right triangle has legs ${s1}$ and ${s2}$. A second, similar triangle has each side ${kn}$ times as long. What is the area of the larger triangle?"
            sol = f"The smaller triangle has area $\\frac{{1}}{{2}}({s1})({s2}) = {base_area}$. Scaling sides by ${kn}$ scales area by ${kn}^2 = {kn * kn}$, giving ${ans}$."
            d_list = [(str(base_area * kn), "Scales area by k instead of k^2."),
                      (str(base_area), "Gives the area of the smaller triangle."),
                      (str(s1 * s2 * kn * kn), "Forgets the 1/2 in triangle area.")]
            skill = "area_volume_applications"
        meta = {"kind": "sim", "s1": s1, "s2": s2, "mode": mode, "concepts": conc, "length": leng, "insight": ins,
                "mag": int(float(ans)), "has_irr": False, "two_step_calc": mode != "side"}
        out.append((i == 1, stem, _fmt_frac(ans), float(ans), 0, d_list, sol, skill, meta, "similarity_scale_check"))
    return out


def _circle_items():
    """Circles: inscribed angle, arc length, sector area, tangent/chord."""
    out = []
    # Inscribed angle (easy & medium)
    for i, (inscr, mode) in enumerate([(34, "central"), (116, "inscribed")]):
        if mode == "central":
            ans = F(2 * inscr)
            stem = f"In a circle, an inscribed angle subtending minor arc $AB$ measures ${inscr}^\\circ$. What is the degree measure of the central angle subtending minor arc $AB$?"
            sol = f"The central angle is twice the inscribed angle: $2 \\times {inscr}^\\circ = {ans}^\\circ$."
            d_list = [(str(inscr), "Confuses inscribed angle with central angle."),
                      (str(F(inscr, 2)), "Halves instead of doubling."),
                      (str(180 - inscr), "Uses supplementary angle.")]
        else:
            ans = F(inscr, 2)
            stem = f"In a circle with center $O$, central angle $\\angle AOB$ measures ${inscr}^\\circ$. What is the degree measure of an inscribed angle $\\angle ACB$ subtending the same minor arc $AB$?"
            sol = f"An inscribed angle is half the central angle: ${inscr}^\\circ / 2 = {ans}^\\circ$."
            d_list = [(str(inscr), "Equates inscribed angle to central angle."),
                      (str(2 * inscr), "Doubles instead of halving."),
                      (str(180 - inscr), "Takes 180 minus the central angle.")]
        meta = {"kind": "inscr", "val": inscr, "mode": mode, "concepts": 1 + (i == 1), "length": 1, "insight": 2,
                "mag": inscr, "has_irr": False, "two_step_calc": False}
        out.append((i == 0, stem, str(ans), float(ans), 0, d_list, sol, "geometric_constructions", meta, "inscribed_central_theorem"))

    # Arc length & sector area (medium/hard, exact k*pi MCQ & rounded 2dp numeric)
    arc_cases = [
        (6, 60, "arc_mcq", 2, 2, 2),       # (60/360)*2*pi*6 = 2*pi
        (9, 80, "arc_num", 3, 3, 3),       # (80/360)*2*pi*9 = 4*pi = 12.57
        (6, 120, "sector_mcq", 2, 3, 3),   # (120/360)*pi*36 = 12*pi
        (10, 72, "sector_num", 3, 3, 3),   # (72/360)*pi*100 = 20*pi = 62.83
    ]
    for r, deg, mode, conc, leng, ins in arc_cases:
        frac_deg = F(deg, 360)
        if "arc" in mode:
            k = frac_deg * 2 * r
            exact = k * pi
            if mode == "arc_mcq":
                stem = f"A circle has radius $r = {r}$. What is the length of an arc subtended by a central angle of ${deg}^\\circ$?"
                sol = f"Arc length is $\\frac{{{deg}}}{{360}} \\cdot 2\\pi({r}) = {_fmt_pi(k)}$."
                d_list = [(_fmt_pi(frac_deg * r * r), "Computes sector area instead of arc length."),
                          (_fmt_pi(2 * r), "Computes the full circumference."),
                          (_fmt_pi(k / 2), "Uses pi*r instead of 2*pi*r.")]
                out.append((True, stem, _fmt_pi(k), exact, 0, d_list, sol, "geometric_constructions",
                            {"kind": mode, "r": r, "deg": deg, "concepts": conc, "length": leng, "insight": ins,
                             "mag": int(k) + r, "has_irr": True, "two_step_calc": True}, "arc_fraction_circumference"))
            else:
                rounded = round(exact, 2)
                stem = f"A circle has radius ${r}$. What is the length of an arc of central angle ${deg}^\\circ$, rounded to two decimal places?"
                sol = f"Arc length is $\\frac{{{deg}}}{{360}} \\cdot 2\\pi({r}) = {_fmt_pi(k)} \\approx {rounded:.2f}$."
                out.append((False, stem, f"{rounded:.2f}", rounded, 0.005, [], sol, "geometric_constructions",
                            {"kind": mode, "r": r, "deg": deg, "concepts": conc, "length": leng, "insight": ins,
                             "mag": int(exact), "has_irr": True, "two_step_calc": True}, "arc_fraction_circumference"))
        else:
            k = frac_deg * r * r
            exact = k * pi
            if mode == "sector_mcq":
                stem = f"What is the area of a circular sector of radius ${r}$ and central angle ${deg}^\\circ$?"
                sol = f"Sector area is $\\frac{{{deg}}}{{360}} \\cdot \\pi({r})^2 = {_fmt_pi(k)}$."
                d_list = [(_fmt_pi(frac_deg * 2 * r), "Computes arc length instead of sector area."),
                          (_fmt_pi(r * r), "Computes the full circle area."),
                          (_fmt_pi(k / 2), "Halves the sector area.")]
                out.append((True, stem, _fmt_pi(k), exact, 0, d_list, sol, "area_volume_applications",
                            {"kind": mode, "r": r, "deg": deg, "concepts": conc, "length": leng, "insight": ins,
                             "mag": int(k), "has_irr": True, "two_step_calc": True}, "sector_fraction_area"))
            else:
                rounded = round(exact, 2)
                stem = f"Find the area of a sector of a circle of radius ${r}$ with central angle ${deg}^\\circ$, rounded to two decimal places."
                sol = f"Sector area is $\\frac{{{deg}}}{{360}} \\cdot \\pi({r})^2 = {_fmt_pi(k)} \\approx {rounded:.2f}$."
                out.append((False, stem, f"{rounded:.2f}", rounded, 0.005, [], sol, "area_volume_applications",
                            {"kind": mode, "r": r, "deg": deg, "concepts": conc, "length": leng, "insight": ins,
                             "mag": int(exact), "has_irr": True, "two_step_calc": True}, "sector_fraction_area"))

    # Tangent & chord geometry (hard)
    # Tangent from P at distance 13 from center O, radius 5 -> tangent segment = 12
    ans_t = F(12)
    assert 5 * 5 + 12 * 12 == 13 * 13
    out.append((True,
                "From point $P$ outside a circle of radius $5$ centered at $O$, a tangent segment $PT$ touches the circle at $T$. If $OP = 13$, what is the length of $PT$?",
                "12", 12.0, 0,
                [("8", "Subtracts 13 - 5 instead of using Pythagoras."),
                 ("18", "Adds 13 + 5."),
                 ("sqrt(194)", "Computes sqrt(13^2 + 5^2) instead of 13^2 - 5^2.")],
                "Radius $OT \\perp PT$, so $\\triangle OTP$ is right-angled at $T$ and $PT = \\sqrt{13^2 - 5^2} = 12$.",
                "geometric_constructions",
                {"kind": "tangent", "r": 5, "d": 13, "concepts": 3, "length": 3, "insight": 3, "mag": 169, "has_irr": False, "two_step_calc": True},
                "tangent_perpendicular_pythagoras"))
    # Chord of length 16 in circle of radius 10 -> distance from center = sqrt(10^2 - 8^2) = 6
    out.append((False,
                "A chord of length $16$ lies in a circle of radius $10$. What is the perpendicular distance from the center of the circle to the chord?",
                "6", 6.0, 0, [],
                "The perpendicular from the center bisects the chord into halves of length $8$. By Pythagoras, distance $= \\sqrt{10^2 - 8^2} = 6$.",
                "geometric_constructions",
                {"kind": "chord", "r": 10, "chord": 16, "concepts": 3, "length": 3, "insight": 4, "mag": 100, "has_irr": False, "two_step_calc": True},
                "chord_bisector_pythagoras"))
    return out


def _area_perimeter_volume_items():
    """Area, perimeter, volume and surface area (skill: area_volume_applications)."""
    out = []
    # Easy area/perimeter
    easy_ap = [
        (7, 4, 0, "rect_perim", 1, 1, 1),   # 2*(7+4) = 22
        (9, 5, 0, "rect_area", 1, 1, 1),    # 9*5 = 45
        (6, 10, 5, "trap_area", 2, 1, 1),   # (6+10)/2 * 5 = 40
    ]
    for i, (p1, p2, p3, kind_ap, conc, leng, ins) in enumerate(easy_ap):
        if kind_ap == "rect_perim":
            ans = F(2 * (p1 + p2))
            stem = f"A rectangle has length ${p1}$ and width ${p2}$. What is its perimeter?"
            sol = f"Perimeter $= 2({p1} + {p2}) = {ans}$."
            d_list = [(str(p1 * p2), "Computes area instead of perimeter."), (str(p1 + p2), "Forgets to multiply by 2."), (str(2 * p1 + p2), "Doubles only the length.")]
        elif kind_ap == "rect_area":
            ans = F(p1 * p2)
            stem = f"A rectangle has length ${p1}$ and width ${p2}$. What is its area?"
            sol = f"Area $= {p1} \\times {p2} = {ans}$."
            d_list = [(str(2 * (p1 + p2)), "Computes perimeter instead of area."), (str(p1 + p2), "Adds sides instead of multiplying."), (str(ans - p2), "Arithmetic slip.")]
        else:
            ans = F((p1 + p2) * p3, 2)
            stem = f"A trapezoid has parallel bases of lengths ${p1}$ and ${p2}$ and height ${p3}$. What is its area?"
            sol = f"Area $= \\frac{{{p1} + {p2}}}{{2}} \\times {p3} = {ans}$."
            d_list = [(str((p1 + p2) * p3), "Forgets to divide by 2."), (str(p1 * p3), "Uses only the shorter base."), (str(p2 * p3), "Uses only the longer base.")]
        meta = {"kind": kind_ap, "concepts": conc, "length": leng, "insight": ins, "mag": int(ans), "has_irr": False, "two_step_calc": False}
        out.append((i == 0, stem, str(ans), float(ans), 0, d_list, sol, "area_volume_applications", meta, "polygon_area_perimeter_formula"))

    # Easy/medium box volume & surface area
    out.append((False,
                "A rectangular box has dimensions $3$, $4$, and $5$. What is its volume?",
                "60", 60.0, 0, [],
                "Volume $= 3 \\times 4 \\times 5 = 60$.",
                "area_volume_applications",
                {"kind": "box_vol", "concepts": 1, "length": 1, "insight": 1, "mag": 60, "has_irr": False, "two_step_calc": False},
                "prism_volume_formula"))
    out.append((True,
                "A rectangular solid has edge lengths $3$, $4$, and $6$. What is its total surface area?",
                "108", 108.0, 0,
                [("72", "Computes volume instead of surface area."), ("54", "Forgets to double the three face areas."), ("96", "Miscomputes one pair of faces.")],
                "Surface area $= 2(3\\cdot 4 + 3\\cdot 6 + 4\\cdot 6) = 2(12 + 18 + 24) = 108$.",
                "area_volume_applications",
                {"kind": "box_sa", "concepts": 2, "length": 2, "insight": 2, "mag": 108, "has_irr": False, "two_step_calc": True},
                "prism_surface_area_formula"))

    # Cylinder, cone, sphere & shaded region (medium/hard)
    # Cylinder volume: r=4, h=7 -> 112*pi (MCQ)
    out.append((True,
                "A right circular cylinder has base radius $4$ and height $7$. What is its volume?",
                "112*pi", 112 * pi, 0,
                [("56*pi", "Uses 2*r*h instead of r^2*h."), ("28*pi", "Uses r*h instead of r^2*h."), ("196*pi", "Swaps radius and height in r^2*h.")],
                "Volume $= \\pi r^2 h = \\pi (4^2)(7) = 112\\pi$.",
                "area_volume_applications",
                {"kind": "cyl_vol", "r": 4, "h": 7, "concepts": 2, "length": 2, "insight": 2, "mag": 112, "has_irr": True, "two_step_calc": False},
                "cylinder_volume_formula"))
    # Cylinder total surface area: r=3, h=5 -> 2*pi*3*(3+5) = 48*pi -> numeric 2 dp = 150.80
    cyl_sa = round(48 * pi, 2)
    out.append((False,
                "A closed right circular cylinder has radius $3$ and height $5$. What is its total surface area, rounded to two decimal places?",
                f"{cyl_sa:.2f}", cyl_sa, 0.005, [],
                f"Total surface area $= 2\\pi r h + 2\\pi r^2 = 30\\pi + 18\\pi = 48\\pi \\approx {cyl_sa:.2f}$.",
                "area_volume_applications",
                {"kind": "cyl_sa", "r": 3, "h": 5, "concepts": 3, "length": 3, "insight": 3, "mag": 150, "has_irr": True, "two_step_calc": True},
                "cylinder_surface_area_formula"))
    # Cone volume: r=6, h=10 -> (1/3)*pi*36*10 = 120*pi (MCQ)
    out.append((True,
                "A right circular cone has base radius $6$ and height $10$. What is its volume?",
                "120*pi", 120 * pi, 0,
                [("360*pi", "Omits the 1/3 factor (gives cylinder volume)."), ("60*pi", "Divides by 6 instead of 3."), ("200*pi", "Swaps radius and height.")],
                "Volume $= \\frac{1}{3}\\pi r^2 h = \\frac{1}{3}\\pi (36)(10) = 120\\pi$.",
                "area_volume_applications",
                {"kind": "cone_vol", "r": 6, "h": 10, "concepts": 3, "length": 3, "insight": 2, "mag": 120, "has_irr": True, "two_step_calc": True},
                "cone_volume_formula"))
    # Sphere surface area & volume: r=3 -> SA = 36*pi (numeric 2 dp = 113.10)
    sph_sa = round(36 * pi, 2)
    out.append((False,
                "A solid sphere has radius $3$. What is its surface area, rounded to two decimal places?",
                f"{sph_sa:.2f}", sph_sa, 0.005, [],
                f"Surface area $= 4\\pi r^2 = 4\\pi(9) = 36\\pi \\approx {sph_sa:.2f}$.",
                "area_volume_applications",
                {"kind": "sph_sa", "r": 3, "concepts": 2, "length": 2, "insight": 2, "mag": 113, "has_irr": True, "two_step_calc": False},
                "sphere_surface_area_formula"))
    # Composite shaded region: circle inscribed in square of side 10 -> square minus circle = 100 - 25*pi (numeric 2 dp = 21.46)
    shaded = round(100 - 25 * pi, 2)
    out.append((False,
                "A circle is inscribed inside a square of side length $10$, touching all four sides. What is the area inside the square but outside the circle, rounded to two decimal places?",
                f"{shaded:.2f}", shaded, 0.005, [],
                f"The circle has diameter $10$ and radius $5$, so shaded area $= 10^2 - \\pi(5^2) = 100 - 25\\pi \\approx {shaded:.2f}$.",
                "area_volume_applications",
                {"kind": "shaded_sq_circ", "side": 10, "concepts": 3, "length": 3, "insight": 4, "mag": 100, "has_irr": True, "two_step_calc": True},
                "inscribed_circle_subtraction"))
    return out


def _coord_geom_items():
    """Coordinate geometry (skill: distance_metrics)."""
    out = []
    # Integer Pythagorean distances (easy)
    dist_cases = [
        (1, 2, 4, 6, 5, 1, 1, 1),       # 3-4-5 -> 5
        (-2, 1, 3, 13, 13, 1, 2, 1),    # 5-12-13 -> 13
        (2, -3, 10, 12, 17, 2, 2, 2),   # 8-15-17 -> 17
    ]
    for i, (x1, y1, x2, y2, d, conc, leng, ins) in enumerate(dist_cases):
        assert (x2 - x1) ** 2 + (y2 - y1) ** 2 == d * d
        stem = f"In the $xy$-plane, what is the distance between $({x1}, {y1})$ and $({x2}, {y2})$?"
        sol = f"$\\sqrt{{({x2} - ({x1}))^2 + ({y2} - ({y1}))^2}} = \\sqrt{{{x2 - x1}^2 + {y2 - y1}^2}} = {d}$."
        d_list = [(str(abs(x2 - x1) + abs(y2 - y1)), "Computes Manhattan distance instead of Euclidean distance."),
                  (str(d * d), "Forgets to take the square root."),
                  (str(d + 2), "Arithmetic slip in coordinate differences.")]
        meta = {"kind": "dist_int", "x1": x1, "y1": y1, "x2": x2, "y2": y2, "concepts": conc, "length": leng, "insight": ins,
                "mag": d, "has_irr": False, "two_step_calc": False}
        out.append((i == 1, stem, str(d), float(d), 0, d_list, sol, "distance_metrics", meta, "euclidean_distance_formula"))

    # Radical distance & circle diameter -> radius (medium)
    # (1, 1) to (5, 3) -> dx=4, dy=2 -> sqrt(20) = 2*sqrt(5)
    out.append((True,
                "In the $xy$-plane, what is the exact distance between $(1, 1)$ and $(5, 3)$?",
                "2*sqrt(5)", sqrt(20), 0,
                [("6", "Adds |dx| + |dy| instead of using distance formula."),
                 ("20", "Gives distance squared."),
                 ("5*sqrt(2)", "Reverses the factor and radicand when simplifying sqrt(20).")],
                "Distance $= \\sqrt{(5-1)^2 + (3-1)^2} = \\sqrt{16 + 4} = \\sqrt{20} = 2\\sqrt{5}$.",
                "distance_metrics",
                {"kind": "dist_rad", "concepts": 2, "length": 2, "insight": 2, "mag": 20, "has_irr": True, "two_step_calc": False},
                "euclidean_distance_formula"))
    # Circle with diameter endpoints (-1, 2) and (5, 10) -> diameter = sqrt(6^2 + 8^2) = 10 -> radius = 5
    out.append((False,
                "A circle in the $xy$-plane has a diameter with endpoints $(-1, 2)$ and $(5, 10)$. What is the radius of the circle?",
                "5", 5.0, 0, [],
                "Diameter $= \\sqrt{(5 - (-1))^2 + (10 - 2)^2} = \\sqrt{36 + 64} = 10$, so radius $= 10 / 2 = 5$.",
                "distance_metrics",
                {"kind": "diam_rad", "concepts": 2, "length": 3, "insight": 2, "mag": 10, "has_irr": False, "two_step_calc": True},
                "diameter_midpoint_distance"))
    # Midpoint of (2, 7) and (8, 1) is (5, 4); distance from origin is sqrt(25+16)=sqrt(41) ~ 6.40
    # Better: midpoint of (1, 5) and (5, 11) is (3, 8); wait let's pick (2, 3) and (10, 9) -> midpoint (6, 6) -> dist = 6*sqrt(2)
    # Or midpoint of (-2, 1) and (8, 15) is (3, 8); or midpoint of (1, 2) and (5, 10) is (3, 6).
    # Let's use (1, 2) and (7, 10) -> midpoint (4, 6), sum of coordinates = 10; or distance from (0, 3) -> sqrt(4^2+3^2) = 5!
    out.append((True,
                "Point $M$ is the midpoint of the segment connecting $(1, 2)$ and $(7, 10)$. What is the distance from $M$ to $(0, 3)$?",
                "5", 5.0, 0,
                [("10", "Computes the distance between the two endpoints instead."),
                 ("7", "Uses Manhattan distance from M to (0, 3)."),
                 ("sqrt(34)", "Computes distance from M to the origin (0, 0) instead of (0, 3).")],
                "Midpoint $M = (\\frac{1+7}{2}, \\frac{2+10}{2}) = (4, 6)$. Distance to $(0, 3)$ is $\\sqrt{(4-0)^2 + (6-3)^2} = 5$.",
                "distance_metrics",
                {"kind": "mid_dist", "concepts": 3, "length": 3, "insight": 3, "mag": 10, "has_irr": False, "two_step_calc": True},
                "midpoint_and_distance"))

    # Hard coordinate geometry: area of triangle with vertices (1, 2), (7, 2), (4, 9) -> base 6, height 7 -> area 21
    # And perimeter of triangle with vertices (0, 0), (3, 4), (6, 0) -> sides 5 + 5 + 6 = 16
    out.append((False,
                "In the $xy$-plane, triangle $PQR$ has vertices $P(0, 0)$, $Q(3, 4)$, and $R(6, 0)$. What is the perimeter of triangle $PQR$?",
                "16", 16.0, 0, [],
                "$PQ = \\sqrt{3^2 + 4^2} = 5$, $QR = \\sqrt{(6-3)^2 + (0-4)^2} = 5$, and $PR = 6$, so perimeter $= 5 + 5 + 6 = 16$.",
                "distance_metrics",
                {"kind": "coord_perim", "concepts": 3, "length": 4, "insight": 3, "mag": 16, "has_irr": False, "two_step_calc": True},
                "sum_of_euclidean_edges"))
    # Distance from (2, -1) to (8, 3) rounded to 2 dp: sqrt(36 + 16) = sqrt(52) = 7.21
    d52 = round(sqrt(52), 2)
    out.append((False,
                "In the $xy$-plane, what is the distance between $(2, -1)$ and $(8, 3)$, rounded to two decimal places?",
                f"{d52:.2f}", d52, 0.005, [],
                f"Distance $= \\sqrt{{(8-2)^2 + (3 - (-1))^2}} = \\sqrt{{36 + 16}} = \\sqrt{{52}} \\approx {d52:.2f}$.",
                "distance_metrics",
                {"kind": "dist_round", "concepts": 2, "length": 2, "insight": 2, "mag": 52, "has_irr": True, "two_step_calc": False},
                "euclidean_distance_formula"))
    # Circle centered at (2, -3) passes through (7, 9) -> radius = 13 -> circumference = 26*pi (MCQ)
    out.append((True,
                "A circle in the $xy$-plane has center $(2, -3)$ and passes through $(7, 9)$. What is the circumference of the circle?",
                "26*pi", 26 * pi, 0,
                [("13*pi", "Uses pi*r instead of 2*pi*r."),
                 ("169*pi", "Computes the area pi*r^2 instead of circumference."),
                 ("24*pi", "Miscomputes the radius as 12.")],
                "Radius $= \\sqrt{(7-2)^2 + (9 - (-3))^2} = \\sqrt{25 + 144} = 13$, so circumference $= 2\\pi(13) = 26\\pi$.",
                "distance_metrics",
                {"kind": "coord_circ", "concepts": 3, "length": 4, "insight": 3, "mag": 169, "has_irr": True, "two_step_calc": True},
                "distance_plus_circumference"))
    # Diagonal of rectangle with vertices (-2, -1), (-2, 4), (10, 4), (10, -1) -> dx=12, dy=5 -> 13
    out.append((False,
                "A rectangle in the $xy$-plane has vertices $(-2, -1)$, $(-2, 4)$, $(10, 4)$, and $(10, -1)$. What is the length of one of its diagonals?",
                "13", 13.0, 0, [],
                "Width is $10 - (-2) = 12$ and height is $4 - (-1) = 5$, so diagonal $= \\sqrt{12^2 + 5^2} = 13$.",
                "distance_metrics",
                {"kind": "coord_diag", "concepts": 3, "length": 3, "insight": 3, "mag": 25, "has_irr": False, "two_step_calc": True},
                "rectangle_diagonal_distance"))
    # Easy distance_metrics item 4: distance between (0, 0) and (6, 8)
    out.append((True,
                "What is the distance in the $xy$-plane between the origin $(0, 0)$ and the point $(6, 8)$?",
                "10", 10.0, 0,
                [("14", "Uses Manhattan distance 6 + 8."), ("100", "Forgets the square root."), ("48", "Multiplies 6 and 8.")],
                "$\\sqrt{6^2 + 8^2} = \\sqrt{36 + 64} = 10$.",
                "distance_metrics",
                {"kind": "dist_orig", "concepts": 1, "length": 1, "insight": 1, "mag": 10, "has_irr": False, "two_step_calc": False},
                "euclidean_distance_formula"))
    return out


def _qc_specs():
    """15 GRE Quantitative Comparison items across all 3 skills, all 4 keys, and all 3 bands."""
    return [
        # Easy QC
        (0, "geometric_constructions",
         "In a triangle, two angles measure $50^\\circ$ and $60^\\circ$.\n\nQuantity A: Measure of the third angle\nQuantity B: $65^\\circ$",
         "Third angle is $180^\\circ - 50^\\circ - 60^\\circ = 70^\\circ > 65^\\circ$, so Quantity A is greater.",
         {"kind": "qc", "concepts": 1, "length": 1, "insight": 1, "mag": 70, "has_irr": False, "two_step_calc": False}, "qc_tri_ang_gt"),
        (1, "area_volume_applications",
         "A square has side length $6$.\n\nQuantity A: Perimeter of the square\nQuantity B: Area of the square",
         "Perimeter is $4(6) = 24$ and area is $6^2 = 36$, so Quantity B is greater.",
         {"kind": "qc", "concepts": 1, "length": 1, "insight": 1, "mag": 36, "has_irr": False, "two_step_calc": False}, "qc_sq_lt"),
        (2, "distance_metrics",
         "Point $A$ is at $(0, 0)$, point $B$ is at $(3, 4)$, and point $C$ is at $(-4, 3)$.\n\nQuantity A: Distance $AB$\nQuantity B: Distance $AC$",
         "Both distances equal $\\sqrt{3^2 + 4^2} = 5$, so the two quantities are equal.",
         {"kind": "qc", "concepts": 1, "length": 2, "insight": 2, "mag": 5, "has_irr": False, "two_step_calc": False}, "qc_dist_eq"),
        (3, "area_volume_applications",
         "A rectangle has perimeter $20$.\n\nQuantity A: Area of the rectangle\nQuantity B: $21$",
         "A $5 \\times 5$ rectangle has area $25 > 21$, while a $1 \\times 9$ rectangle has area $9 < 21$. Cannot be determined.",
         {"kind": "qc", "concepts": 1, "length": 2, "insight": 2, "mag": 21, "has_irr": False, "two_step_calc": False}, "qc_rect_unk"),
        (0, "distance_metrics",
         "Point $P$ is at $(1, 2)$ and point $Q$ is at $(5, 5)$.\n\nQuantity A: Distance $PQ$\nQuantity B: $4$",
         "$PQ = \\sqrt{4^2 + 3^2} = 5 > 4$, so Quantity A is greater.",
         {"kind": "qc", "concepts": 1, "length": 1, "insight": 1, "mag": 5, "has_irr": False, "two_step_calc": False}, "qc_dist_gt"),

        # Medium QC
        (1, "geometric_constructions",
         "A regular pentagon and a regular hexagon are given.\n\nQuantity A: One interior angle of the regular pentagon\nQuantity B: One interior angle of the regular hexagon",
         "Regular pentagon interior angle is $108^\\circ$; regular hexagon interior angle is $120^\\circ$, so Quantity B is greater.",
         {"kind": "qc", "concepts": 2, "length": 2, "insight": 2, "mag": 120, "has_irr": False, "two_step_calc": False}, "qc_poly_lt"),
        (2, "area_volume_applications",
         "A right circular cylinder and a right circular cone have equal base radii $r = 3$, and the cone's height is three times the cylinder's height ($h_{\\text{cone}} = 3h_{\\text{cyl}}$).\n\nQuantity A: Volume of the cylinder\nQuantity B: Volume of the cone",
         "Cylinder volume is $\\pi r^2 h_{\\text{cyl}}$; cone volume is $\\frac{1}{3}\\pi r^2 (3 h_{\\text{cyl}}) = \\pi r^2 h_{\\text{cyl}}$, so they are equal.",
         {"kind": "qc", "concepts": 2, "length": 2, "insight": 3, "mag": 9, "has_irr": False, "two_step_calc": True}, "qc_cyl_cone_eq"),
        (3, "geometric_constructions",
         "Triangle $XYZ$ has $XY = 5$ and $YZ = 8$.\n\nQuantity A: $XZ$\nQuantity B: $7$",
         "By the triangle inequality, $3 < XZ < 13$, so $XZ$ can be greater or less than $7$.",
         {"kind": "qc", "concepts": 2, "length": 2, "insight": 3, "mag": 13, "has_irr": False, "two_step_calc": False}, "qc_tri_ineq_unk"),
        (0, "distance_metrics",
         "In the $xy$-plane, point $P(4, y)$ is at distance $5$ from $(0, 0)$, with $y > 0$.\n\nQuantity A: $y$\nQuantity B: $2$",
         "$4^2 + y^2 = 25$ and $y > 0$ gives $y = 3 > 2$, so Quantity A is greater.",
         {"kind": "qc", "concepts": 2, "length": 2, "insight": 2, "mag": 25, "has_irr": False, "two_step_calc": False}, "qc_coord_y_gt"),
        (2, "geometric_constructions",
         "In a 30-60-90 triangle, the shorter leg has length $4$.\n\nQuantity A: Length of the hypotenuse\nQuantity B: $8$",
         "The hypotenuse of a 30-60-90 triangle is twice the shorter leg, which is $2(4) = 8$. Equal.",
         {"kind": "qc", "concepts": 2, "length": 1, "insight": 2, "mag": 8, "has_irr": False, "two_step_calc": False}, "qc_306090_eq"),

        # Hard QC
        (1, "area_volume_applications",
         "A square of side length $4$ is inscribed inside a circle.\n\nQuantity A: Area of the square\nQuantity B: Area of the circle",
         "Diagonal of the square is $4\\sqrt{2}$, so radius $r = 2\\sqrt{2}$ and circle area $= 8\\pi \\approx 25.13 > 16$. Quantity B is greater.",
         {"kind": "qc", "concepts": 3, "length": 3, "insight": 4, "mag": 25, "has_irr": True, "two_step_calc": True}, "qc_inscr_sq_lt"),
        (3, "distance_metrics",
         "Points $A(0, 0)$ and $B(a, b)$ satisfy $a + b = 6$.\n\nQuantity A: Distance $AB$\nQuantity B: $5$",
         "If $(a, b) = (3, 3)$, $AB = 3\\sqrt{2} \\approx 4.24 < 5$; if $(a, b) = (6, 0)$, $AB = 6 > 5$. Cannot be determined.",
         {"kind": "qc", "concepts": 3, "length": 3, "insight": 4, "mag": 6, "has_irr": True, "two_step_calc": True}, "qc_coord_line_unk"),
        (0, "distance_metrics",
         "Circle $C_1$ has center $(0, 0)$ and passes through $(3, 4)$. Circle $C_2$ has center $(1, 1)$ and passes through $(4, 4)$.\n\nQuantity A: Radius of $C_1$\nQuantity B: Radius of $C_2$",
         "Radius of $C_1$ is $\\sqrt{3^2 + 4^2} = 5$; radius of $C_2$ is $\\sqrt{3^2 + 3^2} = 3\\sqrt{2} \\approx 4.24$. Quantity A is greater.",
         {"kind": "qc", "concepts": 3, "length": 3, "insight": 3, "mag": 25, "has_irr": True, "two_step_calc": True}, "qc_two_circles_gt"),
        (1, "distance_metrics",
         "In the $xy$-plane, triangle $ABC$ has vertices $(0, 0)$, $(6, 0)$, and $(2, 5)$.\n\nQuantity A: Area of triangle $ABC$\nQuantity B: $18$",
         "Base on the $x$-axis is $6$ and height is $5$, so area is $\\frac{1}{2}(6)(5) = 15 < 18$. Quantity B is greater.",
         {"kind": "qc", "concepts": 3, "length": 3, "insight": 3, "mag": 18, "has_irr": False, "two_step_calc": True}, "qc_coord_area_lt"),
        (2, "geometric_constructions",
         "In a circle of radius $10$, chord $AB$ is at distance $6$ from the center and chord $CD$ has length $16$.\n\nQuantity A: Length of chord $AB$\nQuantity B: Length of chord $CD$",
         "Half of $AB$ is $\\sqrt{10^2 - 6^2} = 8$, so $AB = 16 = CD$. The two quantities are equal.",
         {"kind": "qc", "concepts": 3, "length": 3, "insight": 4, "mag": 100, "has_irr": False, "two_step_calc": True}, "qc_chords_eq"),
    ]


def generate(seed=0):
    rng = Random(seed)
    items = []
    mcq_idx = 0
    key_offset = rng.randrange(4)

    all_non_qc = (
        _angle_polygon_items()
        + _triangle_items()
        + _circle_items()
        + _area_perimeter_volume_items()
        + _coord_geom_items()
    )

    for use_mcq, stem, ans_str, ans_val, tol, distractors, sol, skill, meta, checked_by in all_non_qc:
        parts = difficulty(meta)
        base = {
            "family": FAMILY,
            "question_text": stem,
            "solution": sol,
            "tests": [{"skill": skill, "w": 1.0}],
            "difficulty_parts": parts,
            "difficulty_raw": sum(parts.values()),
            "checked_by": checked_by,
            "meta": meta,
        }
        if use_mcq:
            k = (key_offset + mcq_idx) % 4
            mcq = _make_mcq(rng, k, ans_str, distractors, base)
            if mcq is not None:
                mcq_idx += 1
                items.append(mcq)
                continue
        base.update(format="numeric", answer=ans_str, answer_value=float(ans_val), tolerance=tol)
        items.append(base)

    for key_idx, skill, stem, sol, meta, tag in _qc_specs():
        meta = dict(meta, tag=tag)
        items.append(_make_qc(key_idx, stem, sol, skill, meta, "geometry_identity_check"))

    for idx, it in enumerate(items, 1):
        it["id"] = f"g_{FAMILY}_{idx:04d}"
    return items


if __name__ == "__main__":
    write_items(FAMILY, generate())
