"""Deterministic numerical quick checks for selected non-CS units."""

from decimal import Decimal, ROUND_HALF_UP
from fractions import Fraction
from pathlib import Path

from bank.common import write_items

FAMILY = "quick_noncs_c02"
OUT = Path(__file__).resolve().parents[2] / "out" / f"{FAMILY}.jsonl"
METHOD = "independent second computation"


def _item(skill, number, stem, answer, work, nudge, step, *, tolerance=0):
    key = str(answer)
    return {
        "id": f"g_{FAMILY}_{skill}_{number:02d}", "family": FAMILY,
        "question_text": stem, "source_kind": "generated", "needs_figure": False,
        "checked_by": METHOD, "key_receipt": {"method": METHOD, "value": key},
        "solution": f"{work} The result is {key}.",
        "hint": {"nudge": nudge, "step": step},
        "tests": [{"skill": skill, "w": 1.0}],
        "difficulty_parts": {"calculation": 2, "concepts": 2, "insight": 1, "length": 1},
        "difficulty_raw": 6, "format": "numeric", "answer": key,
        "answer_value": float(answer), "tolerance": tolerance,
    }


def generate():
    items = []
    jacobians = (
        ("F(x,y) = (3x^2 + 2y, xy + y^2)", (2, 1)),
        ("F(x,y) = (xy + x^2, 4y - x)", (1, 3)),
        ("F(x,y) = (2x + y^2, x^2y)", (2, 2)),
    )
    for k, (formula, (x, y)) in enumerate(jacobians, 1):
        if k == 1:
            a, b, c, d = 6*x, 2, y, x + 2*y
        elif k == 2:
            a, b, c, d = y + 2*x, x, -1, 4
        else:
            a, b, c, d = 2, 2*y, 2*x*y, x*x
        value = a*d - b*c
        items.append(_item("jacobians", k,
            f"Let {formula}, with dimensionless inputs and outputs. Find the determinant of the Jacobian at ({x}, {y}).",
            value, f"The Jacobian entries at the point are [[{a}, {b}], [{c}, {d}]], so its determinant is ad - bc = {a}*{d} - {b}*{c}.",
            "Rows correspond to the two output functions; columns correspond to x and y.",
            "Evaluate the four partial derivatives, then use ad - bc."))

    # The belt friction relation is Ttight/Tslack = exp(mu*theta), with theta in radians.
    # Decimal exp provides a distinct implementation from the float calculation in the test.
    for k, (mu, theta) in enumerate(((0.2, 1.0), (0.25, 2.0), (0.3, 1.5)), 1):
        exponent = Decimal(str(mu)) * Decimal(str(theta))
        rounded = exponent.exp().quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        items.append(_item("belt_friction", k,
            f"A flat belt has coefficient of friction {mu} and wrap angle {theta} radians. Using the belt-friction relation T_tight/T_slack = exp(mu*theta), what is the tension ratio? Round to 2 decimal places.",
            rounded, f"The exponent is {mu}*{theta} = {exponent}; evaluating the exponential gives {exponent.exp()}, which rounds to {rounded}.",
            "Use the wrap angle in radians in the exponential relation.",
            "Multiply the coefficient by the angle, take exp of the product, then round.", tolerance=0.005))

    # Use exact slopes for the tangent addition formula.
    for k, (weight, rise, run, mu_num, mu_den) in enumerate(((300, 3, 4, 1, 4), (500, 5, 12, 1, 3), (800, 8, 15, 1, 5)), 1):
        tan_alpha = Fraction(rise, run)
        tan_phi = Fraction(mu_num, mu_den)
        tan_sum = (tan_alpha + tan_phi) / (1 - tan_alpha * tan_phi)
        exact = weight * tan_sum
        assert (exact * 100).denominator != 2
        value = (Decimal(exact.numerator) / exact.denominator).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        items.append(_item("wedge_screw_friction", k,
            f"A {weight} N load is raised by a wedge whose face has rise/run = {rise}/{run}. The coefficient of friction at the contact is {mu_num}/{mu_den}. At impending upward motion use P/W = tan(alpha + phi), where tan(alpha) = rise/run and tan(phi) = mu. Find the required horizontal force P in newtons, rounded to 2 decimal places.",
            value, f"The tangent addition formula gives tan(alpha+phi) = ({rise}/{run} + {mu_num}/{mu_den})/(1 - ({rise}/{run})({mu_num}/{mu_den})) = {tan_sum}; multiplying by {weight} N gives {exact} N, or {value} N to two decimals.",
            "At impending motion, friction adds the angle of friction to the wedge angle.",
            "Use tan(A+B) = (tan A + tan B)/(1 - tan A tan B), then multiply by the load.", tolerance=0.005))

    # Isometric edge lengths are the true length times the stated drawing scale.
    for k, (length, scale) in enumerate(((40, "0.82"), (75, "0.82"), (125, "0.82")), 1):
        value = (Decimal(length) * Decimal(scale)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        items.append(_item("isometric_scale_views", k,
            f"An isometric drawing uses a scale of {scale} drawing units per true millimetre. What is the projected length, in drawing units, of an axis-aligned edge whose true length is {length} mm? Round to 2 decimal places.",
            value, f"Multiply the true length by the stated isometric scale: {length}*{scale} = {value} drawing units.",
            "The isometric scale shortens every true edge by the same factor.",
            "Multiply the true edge length by the drawing scale and round to two decimals.", tolerance=0.005))
    assert len(items) == len({item["question_text"] for item in items})
    return items


if __name__ == "__main__":
    write_items(FAMILY, generate())
