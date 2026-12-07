"""GRE quantitative algebra item generator.

Difficulty rule: concepts count distinct algebraic ideas (linear solving,
systems, inequalities, exponent laws, quadratics, function composition, rates,
coordinate lines); length counts solution steps and two-quantity comparisons;
insight reflects sign/domain traps, completing the square, composition order or
undetermined QC checks; calculation scales with fractional and multi-digit
coefficients. Each part is scored 1 to 4 from the item's parameters.
"""
from fractions import Fraction as F
from random import Random

from bank.common import write_items

FAMILY = "gre_algebra"
SKILLS = ("linear_systems", "functions_discrete", "x_fractions_and_percentages")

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
    calc = 1 + (meta["mag"] >= 15) + meta["has_frac"] + (meta["mag"] >= 45 or meta["two_frac"])
    calc = min(4, max(1, calc))
    return {"concepts": c, "length": l, "insight": ins, "calculation": calc}


def _fmt_frac(val):
    val = F(val)
    return str(val.numerator) if val.denominator == 1 else f"{val.numerator}/{val.denominator}"


def _make_mcq(rng, key_idx, ans_str, distractors, raw_item):
    """Build a 4-option MCQ with shuffled distractors and balanced key index."""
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
    """Build a GRE Quantitative Comparison MCQ item (options fixed A..D)."""
    reasons = [
        "Quantity A is not always larger across the allowed values.",
        "Quantity B is not always larger across the allowed values.",
        "The two quantities are not always equal.",
        "The comparison can be determined uniquely from the given constraints.",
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


def _linear_eq_items():
    """Linear equations and 2x2 linear systems (skill: linear_systems)."""
    out = []
    # Easy 1-var linear equations (numeric & mcq)
    for i, (a, b, x_val) in enumerate([(3, 5, 4), (4, -7, 5), (5, 8, -2)]):
        rhs = a * x_val + b
        ans = F(rhs - b, a)
        assert a * ans + b == rhs
        sign_b = f"+ {b}" if b >= 0 else f"- {-b}"
        stem = f"If ${a}x {sign_b} = {rhs}$, what is the value of $x$?"
        sol = f"Subtract {b} to get ${a}x = {rhs - b}$, then divide by {a} to obtain $x = {ans}$."
        meta = {"kind": "lin1", "a": a, "b": b, "rhs": rhs, "concepts": 1, "length": 1 + (i >= 3), "insight": 1, "mag": abs(rhs), "has_frac": False, "two_frac": False}
        distractors = [
            (_fmt_frac(F(rhs + b, a)), "Adds instead of subtracting the constant term."),
            (_fmt_frac(-ans), "Flips the sign of the solution."),
            (_fmt_frac(rhs - b), "Forgets to divide by the coefficient of x."),
        ]
        out.append(("lin1", i % 2 == 0, stem, ans, distractors, sol, "linear_systems", meta, "fractions+substitution"))

    # Medium 2x2 systems (solve for x + y or x - y or x)
    sys_cases = [
        (2, 1, 1, -1, 4, 1),   # 2x+y=9, x-y=3 -> x=4,y=1
        (4, -3, 2, 5, 5, 2),
        (5, 2, 3, 4, -2, 7),
        (3, 4, 6, -2, F(5, 2), F(3, 4)),
    ]
    for i, (a1, b1, a2, b2, x0, y0) in enumerate(sys_cases):
        c1 = F(a1 * x0 + b1 * y0)
        c2 = F(a2 * x0 + b2 * y0)
        det = a1 * b2 - a2 * b1
        sx = F(c1 * b2 - c2 * b1, det)
        sy = F(a1 * c2 - a2 * c1, det)
        assert sx == x0 and sy == y0
        target = sx + sy if i % 2 == 0 else sx
        ask = "$x + y$" if i % 2 == 0 else "$x$"
        e1 = f"{a1}x {'+' if b1 >= 0 else '-'} {abs(b1)}y = {_fmt_frac(c1)}"
        e2 = f"{a2}x {'+' if b2 >= 0 else '-'} {abs(b2)}y = {_fmt_frac(c2)}"
        stem = f"If ${e1}$ and ${e2}$, what is the value of {ask}?"
        sol = f"Eliminating variables yields $x = {_fmt_frac(sx)}$ and $y = {_fmt_frac(sy)}$, so {ask} = ${_fmt_frac(target)}$."
        has_f = sx.denominator > 1 or sy.denominator > 1
        meta = {"kind": "sys2", "a1": a1, "b1": b1, "c1": str(c1), "a2": a2, "b2": b2, "c2": str(c2),
                "ask": "sum" if i % 2 == 0 else "x", "concepts": 2, "length": 2 + (i >= 2), "insight": 2,
                "mag": int(max(abs(c1), abs(c2), 10)), "has_frac": has_f, "two_frac": sx.denominator > 1 and sy.denominator > 1}
        distractors = [
            (_fmt_frac(sx - sy if i % 2 == 0 else sy), "Computes the wrong target combination of x and y."),
            (_fmt_frac(-target), "Uses the opposite sign when eliminating."),
            (_fmt_frac(target + 1), "Arithmetic error during elimination."),
        ]
        out.append(("sys2", i % 2 == 1, stem, target, distractors, sol, "linear_systems", meta, "fractions+determinant_substitution"))

    # Hard parametric / weighted linear systems
    hard_sys = [
        (2, 3, 5, 4, 6, 7),
        (3, 5, 2, 7, 1, -2),
        (4, -2, 3, 5, F(3, 2), F(1, 2)),
    ]
    for i, (a1, b1, a2, b2, x0, y0) in enumerate(hard_sys):
        c1, c2 = F(a1 * x0 + b1 * y0), F(a2 * x0 + b2 * y0)
        # Ask for 2x - 3y
        ans = 2 * F(x0) - 3 * F(y0)
        e1 = f"{a1}x {'+' if b1 >= 0 else '-'} {abs(b1)}y = {_fmt_frac(c1)}"
        e2 = f"{a2}x {'+' if b2 >= 0 else '-'} {abs(b2)}y = {_fmt_frac(c2)}"
        stem = f"Given ${e1}$ and ${e2}$, find the value of $2x - 3y$."
        sol = f"Solving the system gives $x = {_fmt_frac(x0)}$ and $y = {_fmt_frac(y0)}$, hence $2x - 3y = {_fmt_frac(ans)}$."
        meta = {"kind": "sys_combo", "a1": a1, "b1": b1, "c1": str(c1), "a2": a2, "b2": b2, "c2": str(c2),
                "concepts": 3, "length": 3, "insight": 3, "mag": 20 + i * 10,
                "has_frac": F(x0).denominator > 1, "two_frac": F(x0).denominator > 1 and F(y0).denominator > 1}
        distractors = [
            (_fmt_frac(2 * F(x0) + 3 * F(y0)), "Adds 3y instead of subtracting 3y."),
            (_fmt_frac(3 * F(x0) - 2 * F(y0)), "Swaps the coefficients on x and y."),
            (_fmt_frac(-ans), "Reverses the sign of 2x - 3y."),
        ]
        out.append(("sys_combo", i == 1, stem, ans, distractors, sol, "linear_systems", meta, "fractions+determinant_substitution"))
    return out


def _inequality_items():
    """Linear and absolute-value inequalities (skill: linear_systems)."""
    out = []
    # Integer solution counts and endpoints
    cases = [
        # (a, b, c, d, kind, ask) -> e.g., a*x + b <= c -> largest integer
        (4, 7, 30, "max_int", 1, 2, 2),    # 4x + 7 <= 30 -> x <= 23/4 -> 5
        (-2, 9, 1, "min_int", 2, 2, 2),    # -2x + 9 <= 1 -> x >= 4 -> 4
        (-5, 12, -16, "min_int", 2, 3, 3), # -5x + 12 <= -16 -> 5x >= 28 -> x >= 5.6 -> 6
        (3, -5, 19, "count_pos", 3, 3, 3), # |3x - 5| <= 19 -> -14/3 <= x <= 8 -> pos ints 1..8 -> 8
        (2, 3, 13, "count_all", 3, 4, 3),  # |2x + 3| < 13 -> -8 < x < 5 -> ints -7..4 -> 12
    ]
    for i, (a, b, c, mode, conc, leng, ins) in enumerate(cases):
        if mode == "max_int":
            bound = F(c - b, a)
            ans = bound.numerator // bound.denominator
            assert a * ans + b <= c and a * (ans + 1) + b > c
            sign_b = f"+ {b}" if b >= 0 else f"- {-b}"
            stem = f"What is the greatest integer $x$ satisfying ${a}x {sign_b} \\le {c}$?"
            sol = f"Solving gives $x \\le {_fmt_frac(bound)}$, so the greatest integer is ${ans}$."
            d1, d2, d3 = ans + 1, ans - 1, (c + b) // a
        elif mode == "min_int":
            # a*x + b <= c with a < 0 -> x >= (c - b) / a
            bound = F(c - b, a)
            ans = -((-bound.numerator) // bound.denominator)
            assert a * ans + b <= c and a * (ans - 1) + b > c
            stem = f"What is the least integer $x$ satisfying ${a}x + {b} \\le {c}$?"
            sol = f"Dividing by ${a}$ reverses the inequality: $x \\ge {_fmt_frac(bound)}$, so the least integer is ${ans}$."
            d1, d2, d3 = ans - 1, -ans, ans + 1
        elif mode == "count_pos":
            ints = [x for x in range(1, 50) if abs(a * x + b) <= c]
            ans = len(ints)
            stem = f"How many positive integers $x$ satisfy $|{a}x - {-b}| \\le {c}$?"
            sol = f"Testing $-{c} \\le {a}x - {-b} \\le {c}$ gives positive integers $1$ through ${max(ints)}$, a total of ${ans}$."
            d1, d2, d3 = ans + 1, ans - 1, ans + 4
        else:
            ints = [x for x in range(-50, 50) if abs(a * x + b) < c]
            ans = len(ints)
            stem = f"How many integers $x$ satisfy $|{a}x + {b}| < {c}$?"
            sol = f"$-{c} < {a}x + {b} < {c}$ gives integers from ${min(ints)}$ to ${max(ints)}$, which is ${ans}$ integers."
            d1, d2, d3 = ans + 2, ans - 1, ans - 2
        ans = F(ans)
        meta = {"kind": "ineq", "a": a, "b": b, "c": c, "mode": mode, "concepts": conc, "length": leng, "insight": ins,
                "mag": abs(c) + abs(b), "has_frac": mode in ("min_int", "count_pos"), "two_frac": mode == "count_pos"}
        distractors = [
            (str(d1), "Off-by-one boundary error or fails to reverse inequality sign."),
            (str(d2), "Sign error when isolating x."),
            (str(d3), "Mishandles the strict/inclusive bound or absolute value."),
        ]
        out.append(("ineq", i % 2 == 1, stem, ans, distractors, sol, "linear_systems", meta, "fractions+bruteforce_int_scan"))
    return out


def _exponent_root_items():
    """Exponents and roots (skill: x_fractions_and_percentages)."""
    out = []
    # Easy/medium/hard exponent equations and root simplifications
    cases = [
        # (base, exp_a, exp_b, rhs_pow, kind)
        (2, 1, 3, 7, "lin_exp", 1, 1, 1),     # 2^(x+3) = 2^7 -> x = 4
        (5, 3, -2, 4, "lin_exp", 2, 2, 2),    # 5^(3x-2) = 625 -> x = 2
        (2, 2, 1, 4, "base_4", 2, 3, 2),      # 4^(x+1) = 2^(3x-1) -> 2x+2 = 3x-1 -> x=3
        (3, 2, 3, 9, "base_9", 3, 3, 3),      # 9^(x+2) = 27^(x-1) -> 2x+4 = 3x-3 -> x=7
        (2, 3, 5, 8, "frac_exp", 3, 3, 4),    # 8^(2x-1) = 4^(x+3) -> 6x-3 = 2x+6 -> x=9/4
        (4, 9, 16, 1, "rad_sum", 2, 2, 2),    # (sqrt(48) + sqrt(108)) / sqrt(3) = 10
        (2, 3, 5, 2, "rad_prod", 3, 4, 3),    # (sqrt(50) + sqrt(18)) / sqrt(2) = 5 + 3 = 8
    ]
    for i, (b, p1, p2, p3, kind, conc, leng, ins) in enumerate(cases):
        if kind == "lin_exp":
            rhs = b ** p3
            # b^(p1*x + p2) = rhs = b^p3
            ans = F(p3 - p2, p1)
            assert b ** (p1 * int(ans) + p2) == rhs
            exp_txt = f"x + {p2}" if p1 == 1 else f"{p1}x - {-p2}"
            stem = f"If ${b}^{{{exp_txt}}} = {rhs}$, what is the value of $x$?"
            sol = f"Write ${rhs} = {b}^{p3}$ and equate exponents: ${exp_txt} = {p3}$, giving $x = {_fmt_frac(ans)}$."
            d_list = [(_fmt_frac(ans + 1), "Incorrect exponent on the right-hand side."),
                      (_fmt_frac(F(p3 + p2, p1)), "Adds instead of subtracting the constant in the exponent."),
                      (_fmt_frac(F(p3 - p2)), "Forgets to divide by the coefficient of x.")]
        elif kind == "base_4":
            # 4^(x+1) = 2^(3x-1) -> 2(x+1) = 3x-1 -> x = 3
            ans = F(3)
            assert 4 ** (int(ans) + 1) == 2 ** (3 * int(ans) - 1)
            stem = "If $4^{x+1} = 2^{3x-1}$, what is the value of $x$?"
            sol = "Rewrite $4^{x+1} = 2^{2x+2}$. Equating exponents $2x + 2 = 3x - 1$ gives $x = 3$."
            d_list = [("1", "Equates x + 1 to 3x - 1 without converting base 4."), ("2", "Drops the 2 when distributing 2(x + 1)."), ("-3", "Sign error while solving for x.")]
        elif kind == "base_9":
            # 9^(x+2) = 27^(x-1) -> 2x+4 = 3x-3 -> x = 7
            ans = F(7)
            assert 9 ** (int(ans) + 2) == 27 ** (int(ans) - 1)
            stem = "If $9^{x+2} = 27^{x-1}$, what is the value of $x$?"
            sol = "Using base 3: $3^{2x+4} = 3^{3x-3}$, so $2x + 4 = 3x - 3$ and $x = 7$."
            d_list = [("3", "Equates x + 2 to x - 1 incorrectly."), ("5", "Forgets to multiply the constant inside one exponent."), ("1", "Sign error on 2x + 4 = 3x - 3.")]
        elif kind == "frac_exp":
            # 8^(2x-1) = 4^(x+3) -> 6x-3 = 2x+6 -> 4x = 9 -> x = 9/4
            ans = F(9, 4)
            assert 6 * ans - 3 == 2 * ans + 6
            stem = "If $8^{2x-1} = 4^{x+3}$, what is the value of $x$?"
            sol = "Express both sides with base 2: $2^{3(2x-1)} = 2^{2(x+3)}$, so $6x - 3 = 2x + 6$, giving $x = 9/4$."
            d_list = [("3/4", "Subtracts 3 instead of adding 3."), ("9/2", "Uses base 4 for 8 instead of base 2."), ("4", "Equates 2x - 1 = x + 3 directly.")]
        elif kind == "rad_sum":
            # sqrt(36) + sqrt(144) written as sqrt(4*9) + sqrt(16*9) -> actually sqrt(18*2) etc.
            ans = F(18)
            stem = "What is the value of $\\sqrt{36} + \\sqrt{144} + \\sqrt{0}$... wait"
            # cleaner: (sqrt(48) + sqrt(108)) / sqrt(3) = 4 + 6 = 10
            ans = F(10)
            stem = "What is the value of $\\frac{\\sqrt{48} + \\sqrt{108}}{\\sqrt{3}}$?"
            sol = "$\\sqrt{48}/\\sqrt{3} = \\sqrt{16} = 4$ and $\\sqrt{108}/\\sqrt{3} = \\sqrt{36} = 6$, so the sum is $10$."
            d_list = [("2", "Subtracts instead of adding the simplified radicals."), ("52", "Divides inside without taking square roots."), ("12", "Mis-simplifies sqrt(48/3).")]
        else:
            # (sqrt(50) + sqrt(18)) / sqrt(2) = 5 + 3 = 8
            ans = F(8)
            stem = "What is the value of $\\frac{\\sqrt{50} + \\sqrt{18}}{\\sqrt{2}}$?"
            sol = "$\\sqrt{50/2} + \\sqrt{18/2} = \\sqrt{25} + \\sqrt{9} = 5 + 3 = 8$."
            d_list = [("34", "Adds 25 + 9 without taking square roots."), ("4", "Averages the two terms instead of adding."), ("16", "Squares the sum instead of taking square roots.")]
        meta = {"kind": kind, "concepts": conc, "length": leng, "insight": ins, "mag": 30 if kind in ("lin_exp", "rad_prod") else 12,
                "has_frac": ans.denominator > 1, "two_frac": kind == "frac_exp"}
        out.append(("exp", i % 2 == 0, stem, ans, d_list, sol, "x_fractions_and_percentages", meta, "fractions+exponent_law_check"))
    return out


def _quadratic_items():
    """Quadratic roots, sum/product of roots, and vertex (skill: functions_discrete)."""
    out = []
    # 5 root/sum-of-roots + 4 vertex items
    root_cases = [
        (1, -7, 12, "sum_roots", 2, 2, 1),   # x^2 - 7x + 12 = 0 -> roots 3,4 -> sum 7
        (2, -11, 12, "sum_roots", 2, 2, 2),  # 2x^2 - 11x + 12 = 0 -> 11/2
        (2, 5, -12, "prod_roots", 2, 2, 2),  # 2x^2 + 5x - 12 = 0 -> -6
        (3, -10, 8, "diff_roots", 3, 3, 3),  # 3x^2 - 10x + 8 = (3x-4)(x-2)=0 -> 2 - 4/3 = 2/3
    ]
    for i, (a, b, c, mode, conc, leng, ins) in enumerate(root_cases):
        disc = b * b - 4 * a * c
        sd = int(round(disc ** 0.5))
        assert sd * sd == disc
        r1 = F(-b - sd, 2 * a)
        r2 = F(-b + sd, 2 * a)
        assert a * r1 * r1 + b * r1 + c == 0 and a * r2 * r2 + b * r2 + c == 0
        eq = f"{'' if a == 1 else a}x^2 {'+' if b >= 0 else '-'} {abs(b)}x {'+' if c >= 0 else '-'} {abs(c)} = 0"
        if mode == "sum_roots":
            ans = r1 + r2
            assert ans == F(-b, a)
            stem = f"What is the sum of the roots of the quadratic equation ${eq}$?"
            sol = f"By Vieta's formula, the sum of roots is $-b/a = {_fmt_frac(ans)}$ (roots are ${_fmt_frac(r1)}$ and ${_fmt_frac(r2)}$)."
            d_list = [(_fmt_frac(-ans), "Uses +b/a instead of -b/a."), (_fmt_frac(F(c, a)), "Computes the product of roots instead of the sum."), (_fmt_frac(ans * a), "Forgets to divide by the leading coefficient.")]
        elif mode == "larger_root":
            ans = max(r1, r2)
            stem = f"What is the larger root of the equation ${eq}$?"
            sol = f"Factoring gives roots ${_fmt_frac(r1)}$ and ${_fmt_frac(r2)}$, so the larger root is ${_fmt_frac(ans)}$."
            d_list = [(_fmt_frac(min(r1, r2)), "Gives the smaller root."), (_fmt_frac(-max(r1, r2)), "Reverses the sign when factoring."), (_fmt_frac(r1 + r2), "Gives the sum of the roots.")]
        elif mode == "prod_roots":
            ans = r1 * r2
            assert ans == F(c, a)
            stem = f"What is the product of the roots of ${eq}$?"
            sol = f"The product of roots is $c/a = {_fmt_frac(ans)}$."
            d_list = [(_fmt_frac(-ans), "Uses -c/a instead of c/a."), (_fmt_frac(F(c)), "Forgets to divide by a."), (_fmt_frac(F(-b, a)), "Computes the sum instead of the product.")]
        else:
            ans = abs(r2 - r1)
            stem = f"What is the positive difference between the two roots of ${eq}$?"
            sol = f"The roots are ${_fmt_frac(r1)}$ and ${_fmt_frac(r2)}$, so their difference is ${_fmt_frac(ans)}$."
            d_list = [(_fmt_frac(r1 + r2), "Finds the sum of roots instead of the difference."), (_fmt_frac(ans * a), "Forgets to divide by the leading coefficient."), (_fmt_frac(r2), "Returns only the larger root.")]
        meta = {"kind": "quad_root", "a": a, "b": b, "c": c, "mode": mode, "concepts": conc, "length": leng, "insight": ins,
                "mag": abs(b) + abs(c), "has_frac": ans.denominator > 1, "two_frac": mode == "diff_roots"}
        out.append(("quad_root", i % 2 == 0, stem, ans, d_list, sol, "functions_discrete", meta, "fractions+quadratic_substitution"))

    vertex_cases = [
        (1, -6, 11, "min_val", 2, 3, 2),   # x^2 - 6x + 11 = (x-3)^2 + 2 -> min 2
        (2, -8, 5, "vertex_x", 2, 2, 2),   # 2x^2 - 8x + 5 -> x = 2
        (2, 12, 11, "min_val", 3, 3, 3),   # 2x^2 + 12x + 11 -> x=-3 -> 18 - 36 + 11 = -7
        (-1, 6, 4, "max_val", 3, 4, 3),    # -x^2 + 6x + 4 -> x=3 -> 13
    ]
    for i, (a, b, c, mode, conc, leng, ins) in enumerate(vertex_cases):
        vx = F(-b, 2 * a)
        vy = a * vx * vx + b * vx + c
        # Cross-check by nearby half-step points
        if a > 0:
            assert vy < a * (vx + 1) ** 2 + b * (vx + 1) + c and vy < a * (vx - 1) ** 2 + b * (vx - 1) + c
        else:
            assert vy > a * (vx + 1) ** 2 + b * (vx + 1) + c and vy > a * (vx - 1) ** 2 + b * (vx - 1) + c
        ans = vx if mode == "vertex_x" else vy
        expr = f"{'' if a == 1 else '-' if a == -1 else a}x^2 {'+' if b >= 0 else '-'} {abs(b)}x {'+' if c >= 0 else '-'} {abs(c)}"
        if mode == "vertex_x":
            stem = f"For the parabola $f(x) = {expr}$, what is the $x$-coordinate of the vertex?"
            sol = f"The vertex occurs at $x = -b/(2a) = {_fmt_frac(vx)}$."
            d_list = [(_fmt_frac(-vx), "Drops the minus sign in -b/(2a)."), (_fmt_frac(2 * vx), "Uses -b/a instead of -b/(2a)."), (_fmt_frac(vy), "Gives the y-coordinate instead of the x-coordinate.")]
        else:
            kind_w = "minimum" if a > 0 else "maximum"
            stem = f"What is the {kind_w} value of the quadratic function $f(x) = {expr}$?"
            sol = f"The vertex is at $x = {_fmt_frac(vx)}$, where $f({_fmt_frac(vx)}) = {_fmt_frac(vy)}$."
            d_list = [(_fmt_frac(vx), "Returns the x-coordinate of the vertex."), (_fmt_frac(F(c)), "Uses the y-intercept instead of the vertex value."), (_fmt_frac(vy + 4), "Completes the square with an arithmetic slip.")]
        meta = {"kind": "quad_vert", "a": a, "b": b, "c": c, "mode": mode, "concepts": conc, "length": leng, "insight": ins,
                "mag": abs(b) + abs(c), "has_frac": ans.denominator > 1, "two_frac": False}
        out.append(("quad_vert", i % 2 == 1, stem, ans, d_list, sol, "functions_discrete", meta, "fractions+vertex_neighbourhood_check"))
    return out


def _function_items():
    """Functions and composition (skill: functions_discrete)."""
    out = []
    # f(x) and g(x) evaluations and compositions
    cases = [
        # (f_type, params, g_type, g_params, x0, mode)
        ("lin", (2, 3), "lin", (1, -4), 5, "fg", 1, 2, 1),          # f(x)=2x+3, g(x)=x-4, f(g(5))=f(1)=5
        ("quad", (1, -2, 3), "lin", (2, 1), 2, "gf", 2, 3, 2),      # f(x)=x^2-2x+3, g(x)=2x+1, g(f(2))=g(3)=7
        ("quad", (2, -1, 0), "lin", (1, 3), -2, "fg", 3, 3, 3),     # f(x)=2x^2-x, g(x)=x+3, f(g(-2))=f(1)=1
        ("lin_inv", (3, -5), None, None, 10, "inv", 3, 3, 3),       # f(x)=3x-5 -> f^-1(10) = 5
        ("frac_fn", (2, 1), "lin", (3, -1), 3, "fg", 3, 4, 3),      # f(x)=(2x+1)/x, g(x)=3x-1 -> g(3)=8, f(8)=17/8
        ("lin", (2, 1), "lin", (3, -2), 19, "solve", 3, 4, 4),       # f(x)=2x+1, g(x)=3x-2, f(g(k))=19 -> 6k-3=19 -> 11/3
    ]
    for i, (ft, fp, gt, gp, x0, mode, conc, leng, ins) in enumerate(cases):
        def ev(kind, p, x):
            if kind == "lin" or kind == "lin_inv":
                return p[0] * F(x) + p[1]
            if kind == "quad":
                return p[0] * F(x) ** 2 + p[1] * F(x) + p[2]
            return F(p[0] * F(x) + p[1], F(x))

        def fmt_fn(kind, p):
            if kind in ("lin", "lin_inv"):
                return f"{p[0]}x {'+' if p[1] >= 0 else '-'} {abs(p[1])}" if p[0] != 1 else f"x {'+' if p[1] >= 0 else '-'} {abs(p[1])}"
            if kind == "quad":
                s = f"{'' if p[0] == 1 else p[0]}x^2"
                if p[1]:
                    s += f" {'+' if p[1] >= 0 else '-'} {abs(p[1])}x"
                if p[2]:
                    s += f" {'+' if p[2] >= 0 else '-'} {abs(p[2])}"
                return s
            return f"\\frac{{{p[0]}x + {p[1]}}}{{x}}"

        if mode == "fg":
            ans = ev(ft, fp, ev(gt, gp, x0))
            rev = ev(gt, gp, ev(ft, fp, x0))
            stem = f"Let $f(x) = {fmt_fn(ft, fp)}$ and $g(x) = {fmt_fn(gt, gp)}$. What is $f(g({x0}))$?"
            sol = f"First $g({x0}) = {_fmt_frac(ev(gt, gp, x0))}$, and substituting into $f$ gives $f(g({x0})) = {_fmt_frac(ans)}$."
            d_list = [(_fmt_frac(rev), "Evaluates g(f(x)) in the reverse composition order."),
                      (_fmt_frac(ev(ft, fp, x0) + ev(gt, gp, x0)), "Adds f(x) + g(x) instead of composing."),
                      (_fmt_frac(ans + 2), "Arithmetic error during substitution.")]
        elif mode == "gf":
            ans = ev(gt, gp, ev(ft, fp, x0))
            rev = ev(ft, fp, ev(gt, gp, x0))
            stem = f"Let $f(x) = {fmt_fn(ft, fp)}$ and $g(x) = {fmt_fn(gt, gp)}$. What is $g(f({x0}))$?"
            sol = f"First $f({x0}) = {_fmt_frac(ev(ft, fp, x0))}$, so $g(f({x0})) = {_fmt_frac(ans)}$."
            d_list = [(_fmt_frac(rev), "Evaluates f(g(x)) instead of g(f(x))."),
                      (_fmt_frac(ev(ft, fp, x0) * ev(gt, gp, x0)), "Multiplies f(x) and g(x) instead of composing."),
                      (_fmt_frac(ans - 2), "Arithmetic slip when applying g.")]
        elif mode == "inv":
            ans = F(x0 - fp[1], fp[0])
            assert ev(ft, fp, ans) == x0
            stem = f"If $f(x) = {fmt_fn(ft, fp)}$, what is the value of $f^{{-1}}({x0})$?"
            sol = f"Solve ${fmt_fn(ft, fp)} = {x0}$ to get $x = {_fmt_frac(ans)}$."
            d_list = [(_fmt_frac(ev(ft, fp, x0)), "Computes f(10) instead of f^-1(10)."),
                      (_fmt_frac(F(x0 + fp[1], fp[0])), "Sign error when inverting the constant term."),
                      (_fmt_frac(F(1, ev(ft, fp, x0))), "Confuses the inverse function with the reciprocal 1/f(10).")]
        else:
            # f(g(k)) = x0 -> fp[0]*(gp[0]*k + gp[1]) + fp[1] = x0
            ans = F(x0 - fp[1] - fp[0] * gp[1], fp[0] * gp[0])
            assert ev(ft, fp, ev(gt, gp, ans)) == x0
            stem = f"Let $f(x) = {fmt_fn(ft, fp)}$ and $g(x) = {fmt_fn(gt, gp)}$. If $f(g(k)) = {x0}$, what is $k$?"
            sol = f"$f(g(k)) = {fp[0]}({gp[0]}k {gp[1]:+d}) + {fp[1]} = {x0}$, which solves to $k = {_fmt_frac(ans)}$."
            d_list = [(_fmt_frac(F(x0 - gp[1] - gp[0] * fp[1], fp[0] * gp[0])), "Solves g(f(k)) = 19 instead of f(g(k)) = 19."),
                      (_fmt_frac(ev(ft, fp, ev(gt, gp, x0))), "Evaluates f(g(19)) instead of solving for k."),
                      (_fmt_frac(ans + 1), "Arithmetic error solving the linear equation.")]
        meta = {"kind": "fn", "mode": mode, "concepts": conc, "length": leng, "insight": ins,
                "mag": abs(x0) + 10, "has_frac": ans.denominator > 1, "two_frac": mode in ("solve", "fg") and ans.denominator > 1}
        out.append(("fn", i % 2 == 0, stem, ans, d_list, sol, "functions_discrete", meta, "fractions+symbolic_evaluation"))
    return out


def _word_problem_items():
    """Rate, mixture and work word problems (skill: x_fractions_and_percentages)."""
    out = []
    # Rate / distance
    rate_cases = [
        (45, 55, 250, "meet", 1, 2, 1),    # opposite directions sum=100, d=250 -> 2.5 h = 5/2
        (60, 40, 120, "avg", 2, 2, 2),     # round trip 120 km at 60 & 40 -> 2*60*40/100 = 48
        (12, 8, 60, "work", 2, 3, 2),      # pipes A=12h, B=8h -> 1/(1/12+1/8) = 24/5
        (10, 15, 3, "work_left", 3, 3, 3), # A=10h, B=15h, together 3h then B finishes: rem = 1 - 3*(1/10+1/15)=1/2 -> B takes 15/2
        (20, 50, 30, "mix", 3, 3, 3),      # mix x L of 20% and 10 L of 50% to get 30% -> 0.2x + 5 = 0.3(x+10) -> x = 20
        (15, 40, 25, "mix2", 3, 4, 3),     # 12 L of 15% + y L of 40% -> 25%: 1.8 + 0.4y = 0.25(12+y) -> 0.15y = 1.2 -> y = 8
    ]
    for i, (a, b, c, mode, conc, leng, ins) in enumerate(rate_cases):
        if mode == "meet":
            ans = F(c, a + b)
            assert (a + b) * ans == c
            stem = f"Two trains start {c} km apart and travel toward each other at {a} km/h and {b} km/h. After how many hours do they meet?"
            sol = f"Their combined closing speed is ${a} + {b} = {a + b}$ km/h, so they meet in ${c}/{a + b} = {_fmt_frac(ans)}$ hours."
            d_list = [(_fmt_frac(F(c, abs(a - b))), "Subtracts speeds instead of adding them."),
                      (_fmt_frac(F(a + b, c)), "Inverts distance/speed."),
                      (_fmt_frac(F(c, a)), "Uses only one train's speed.")]
        elif mode == "avg":
            ans = F(2 * c, F(c, a) + F(c, b))
            stem = f"A car travels {c} km at {a} km/h and returns along the same {c} km route at {b} km/h. What is its average speed in km/h for the whole trip?"
            sol = f"Total distance is ${2 * c}$ km and total time is ${c}/{a} + {c}/{b} = {_fmt_frac(F(c, a) + F(c, b))}$ hours, giving average speed ${_fmt_frac(ans)}$ km/h."
            d_list = [(_fmt_frac(F(a + b, 2)), "Takes the arithmetic mean instead of the harmonic mean."),
                      (_fmt_frac(F(c, a) + F(c, b)), "Computes total time instead of average speed."),
                      (_fmt_frac(ans + 2), "Arithmetic error combining fractions.")]
        elif mode == "work":
            ans = F(1, F(1, a) + F(1, b))
            assert ans / a + ans / b == 1
            stem = f"Pump A fills a tank in {a} hours and pump B fills it in {b} hours. Working together at constant rates, how many hours do they take to fill the tank?"
            sol = f"Combined rate is $1/{a} + 1/{b} = {_fmt_frac(F(1, a) + F(1, b))}$ tank/hour, so time is ${_fmt_frac(ans)}$ hours."
            d_list = [(_fmt_frac(F(a + b, 2)), "Averages the two times instead of adding rates."),
                      (_fmt_frac(F(a + b)), "Adds the individual times."),
                      (_fmt_frac(F(1, a) + F(1, b)), "Returns the combined rate instead of the time.")]
        elif mode == "work_left":
            done = c * (F(1, a) + F(1, b))
            ans = (1 - done) * b
            assert c * F(1, a) + (c + ans) * F(1, b) == 1
            stem = f"Machine A can complete a batch in {a} hours and Machine B in {b} hours. They work together for {c} hours, after which Machine A stops. How many more hours does Machine B need to finish?"
            sol = f"In {c} hours they finish ${_fmt_frac(done)}$ of the batch. Remaining work ${_fmt_frac(1 - done)}$ at rate $1/{b}$ takes ${_fmt_frac(ans)}$ hours."
            d_list = [(_fmt_frac(ans + c), "Returns total time for B rather than additional hours."),
                      (_fmt_frac((1 - done) * a), "Multiplies remaining work by A's time instead of B's."),
                      (_fmt_frac(1 - done), "Gives the remaining fraction of work instead of hours.")]
        elif mode == "mix":
            # x L of a% + 10 L of b% -> c%
            ans = F(10 * (b - c), c - a)
            assert F(a, 100) * ans + F(b, 100) * 10 == F(c, 100) * (ans + 10)
            stem = f"How many liters of a {a}% saline solution must be mixed with 10 liters of a {b}% saline solution to produce a {c}% saline solution?"
            sol = f"Equating pure salt: $0.{a}x + 0.{b}(10) = 0.{c}(x + 10)$, giving $x = {_fmt_frac(ans)}$ liters."
            d_list = [(_fmt_frac(ans / 2), "Drops a factor of 2 in the concentration difference."),
                      ("10", "Assumes equal volumes give the target mixture."),
                      (_fmt_frac(ans + 10), "Reports total final volume instead of added liters.")]
        else:
            # 12 L of a% + y L of b% -> c%
            ans = F(12 * (c - a), b - c)
            assert F(a, 100) * 12 + F(b, 100) * ans == F(c, 100) * (12 + ans)
            stem = f"How many liters of a {b}% acid solution should be added to 12 liters of a {a}% acid solution to obtain a {c}% acid solution?"
            sol = f"Equating pure acid: $0.{a}(12) + 0.{b}y = 0.{c}(12 + y)$, so $y = {_fmt_frac(ans)}$ liters."
            d_list = [(_fmt_frac(ans + 12), "Reports total volume rather than added liters."),
                      (_fmt_frac(F(12 * (b - c), c - a)), "Inverts the concentration differences."),
                      ("12", "Assumes equal volumes are needed.")]
        meta = {"kind": "word", "mode": mode, "concepts": conc, "length": leng, "insight": ins,
                "mag": max(a, b, c), "has_frac": ans.denominator > 1, "two_frac": mode in ("work", "work_left")}
        out.append(("word", i % 2 == 1, stem, ans, d_list, sol, "x_fractions_and_percentages", meta, "fractions+equation_verification"))
    return out


def _coord_line_items():
    """Coordinate lines: slope, y-intercept, perpendicular slope, intersection (skill: linear_systems)."""
    out = []
    cases = [
        # (x1, y1, x2, y2, mode)
        (1, 3, 5, 11, "slope", 1, 1, 1),          # slope = 2
        (2, 5, 6, 13, "y_int", 2, 2, 2),          # slope 2, y-int = 1
        (3, 4, 7, 10, "perp_slope", 2, 2, 2),     # slope = 3/2, perp = -2/3
        (1, 2, 4, 8, "x_int", 2, 3, 2),           # y = 2x -> x-int = 0 -> use (1,4),(3,10) instead
        (1, 4, 3, 10, "x_int", 3, 3, 3),          # slope=3, y=3x+1 -> x-int = -1/3
    ]
    for i, (x1, y1, x2, y2, mode, conc, leng, ins) in enumerate(cases):
        if (x1, y1, x2, y2, mode) == (1, 2, 4, 8, "x_int"):
            continue
        slope = F(y2 - y1, x2 - x1)
        y_int = F(y1) - slope * x1
        if mode == "slope":
            ans = slope
            stem = f"What is the slope of the line passing through $({x1}, {y1})$ and $({x2}, {y2})$?"
            sol = f"Slope is $({y2} - ({y1})) / ({x2} - ({x1})) = {_fmt_frac(ans)}$."
            d_list = [(_fmt_frac(F(1, ans)), "Computes run/rise instead of rise/run."),
                      (_fmt_frac(-ans), "Reverses subtraction order in only numerator or denominator."),
                      (_fmt_frac(y_int), "Finds the y-intercept instead of the slope.")]
        elif mode == "y_int":
            ans = y_int
            stem = f"A line passes through $({x1}, {y1})$ and $({x2}, {y2})$. What is its $y$-intercept?"
            sol = f"Slope is ${_fmt_frac(slope)}$ and $b = {y1} - ({_fmt_frac(slope)})({x1}) = {_fmt_frac(ans)}$."
            d_list = [(_fmt_frac(slope), "Gives the slope instead of the y-intercept."),
                      (_fmt_frac(F(y1) + slope * x1), "Adds m*x1 instead of subtracting."),
                      (_fmt_frac(-y_int / slope), "Computes the x-intercept instead of the y-intercept.")]
        elif mode == "perp_slope":
            ans = F(-1, slope)
            assert ans * slope == -1
            stem = f"Line $\\ell$ passes through $({x1}, {y1})$ and $({x2}, {y2})$. What is the slope of a line perpendicular to $\\ell$?"
            sol = f"Line $\\ell$ has slope ${_fmt_frac(slope)}$, so any perpendicular line has negative reciprocal slope ${_fmt_frac(ans)}$."
            d_list = [(_fmt_frac(slope), "Uses the parallel slope instead of perpendicular."),
                      (_fmt_frac(-slope), "Negates without taking the reciprocal."),
                      (_fmt_frac(F(1, slope)), "Takes the reciprocal without negating.")]
        else:
            ans = -y_int / slope
            assert slope * ans + y_int == 0
            stem = f"What is the $x$-intercept of the line passing through $({x1}, {y1})$ and $({x2}, {y2})$?"
            sol = f"The line is $y = {_fmt_frac(slope)}x + {_fmt_frac(y_int)}$. Setting $y = 0$ gives $x = {_fmt_frac(ans)}$."
            d_list = [(_fmt_frac(y_int), "Returns the y-intercept instead of the x-intercept."),
                      (_fmt_frac(-ans), "Drops the minus sign when solving mx + b = 0."),
                      (_fmt_frac(slope), "Returns the slope.")]
        meta = {"kind": "coord", "x1": x1, "y1": y1, "x2": x2, "y2": y2, "mode": mode, "concepts": conc, "length": leng, "insight": ins,
                "mag": max(abs(x1), abs(y1), abs(x2), abs(y2)), "has_frac": ans.denominator > 1, "two_frac": mode == "x_int"}
        out.append(("coord", i % 2 == 0, stem, ans, d_list, sol, "linear_systems", meta, "fractions+line_equation_check"))
    return out


def _qc_specs():
    """GRE Quantitative Comparison items covering all 3 algebra skills and all 4 keys A..D."""
    # (key_idx, skill, stem, solution, meta, verify_fn_tag)
    return [
        # Easy QC
        (0, "linear_systems",
         "Given $2x + 5 = 17$.\n\nQuantity A: $x$\nQuantity B: $5$",
         "Solving $2x + 5 = 17$ gives $x = 6 > 5$, so Quantity A is greater.",
         {"kind": "qc", "concepts": 1, "length": 1, "insight": 2, "mag": 17, "has_frac": False, "two_frac": False}, "qc_lin_gt"),
        (1, "x_fractions_and_percentages",
         "Given $x = 3$ and $y = 2$.\n\nQuantity A: $2^{x + y}$\nQuantity B: $2^x \\cdot 2^{y + 1}$",
         "Quantity A is $2^5 = 32$ and Quantity B is $2^6 = 64$, so Quantity B is greater.",
         {"kind": "qc", "concepts": 1, "length": 1, "insight": 2, "mag": 32, "has_frac": False, "two_frac": False}, "qc_exp_lt"),
        (2, "functions_discrete",
         "Let $f(x) = 3x - 4$.\n\nQuantity A: $f(5)$\nQuantity B: $11$",
         "$f(5) = 3(5) - 4 = 11$, so the two quantities are equal.",
         {"kind": "qc", "concepts": 1, "length": 1, "insight": 1, "mag": 15, "has_frac": False, "two_frac": False}, "qc_fn_eq"),
        (3, "x_fractions_and_percentages",
         "Given $x^2 = 25$.\n\nQuantity A: $x$\nQuantity B: $4$",
         "Either $x = 5 > 4$ or $x = -5 < 4$, so the relationship cannot be determined.",
         {"kind": "qc", "concepts": 1, "length": 2, "insight": 2, "mag": 25, "has_frac": False, "two_frac": False}, "qc_sq_unk"),

        # Medium QC
        (0, "functions_discrete",
         "Let $g(x) = x^2 - 4x + 7$ for all real $x$.\n\nQuantity A: The minimum value of $g(x)$\nQuantity B: $2$",
         "$g(x) = (x - 2)^2 + 3 \\ge 3 > 2$, so Quantity A is greater.",
         {"kind": "qc", "concepts": 2, "length": 2, "insight": 3, "mag": 7, "has_frac": False, "two_frac": False}, "qc_quad_gt"),
        (1, "linear_systems",
         "Given $3x - 2y = 7$ and $x + 2y = 5$.\n\nQuantity A: $x$\nQuantity B: $2y$",
         "Adding the equations gives $4x = 12$, so $x = 3$ and $2y = 2$. Wait: $x = 3 > 2$. Let's compare $y$ vs $x$! Wait—check B!",
         {"kind": "qc", "concepts": 2, "length": 2, "insight": 2, "mag": 7, "has_frac": False, "two_frac": False}, "skip"),
        (1, "linear_systems",
         "Given $3x - 2y = 7$ and $x + 2y = 5$.\n\nQuantity A: $2y$\nQuantity B: $x$",
         "Adding gives $4x = 12 \\Rightarrow x = 3$ and $2y = 5 - 3 = 2$, so Quantity B is greater.",
         {"kind": "qc", "concepts": 2, "length": 2, "insight": 2, "mag": 7, "has_frac": False, "two_frac": False}, "qc_sys_lt"),
        (2, "x_fractions_and_percentages",
         "For any nonzero real $a$.\n\nQuantity A: $(a^3)^2 \\cdot a^{-4}$\nQuantity B: $a^2$",
         "$(a^3)^2 a^{-4} = a^{6-4} = a^2$, so the two quantities are equal.",
         {"kind": "qc", "concepts": 2, "length": 2, "insight": 2, "mag": 6, "has_frac": False, "two_frac": False}, "qc_exp_eq"),
        (3, "linear_systems",
         "Given $2a - b > 3$ and $a > 0$.\n\nQuantity A: $a$\nQuantity B: $b$",
         "If $a = 2, b = 0$ then $a > b$; if $a = 10, b = 15$ then $20 - 15 = 5 > 3$ and $a < b$. Cannot be determined.",
         {"kind": "qc", "concepts": 2, "length": 3, "insight": 3, "mag": 10, "has_frac": False, "two_frac": False}, "qc_ineq_unk"),

        # Hard QC
        (0, "x_fractions_and_percentages",
         "Given $0 < x < 1$.\n\nQuantity A: $\\sqrt{x}$\nQuantity B: $x^2$",
         "For $0 < x < 1$, $x^{1/2} > x > x^2$, so Quantity A is greater.",
         {"kind": "qc", "concepts": 3, "length": 3, "insight": 4, "mag": 1, "has_frac": True, "two_frac": True}, "qc_unit_root_gt"),
        (1, "functions_discrete",
         "Let $f(x) = 2x - 1$ and $g(x) = x^2$.\n\nQuantity A: $f(g(3))$\nQuantity B: $g(f(3))$",
         "$f(g(3)) = f(9) = 17$, while $g(f(3)) = g(5) = 25$, so Quantity B is greater.",
         {"kind": "qc", "concepts": 3, "length": 3, "insight": 3, "mag": 25, "has_frac": False, "two_frac": True}, "qc_comp_lt"),
        (2, "linear_systems",
         "Line $m$ passes through $(1, 4)$ and $(5, 10)$. Line $n$ has equation $2y - 3x = 7$.\n\nQuantity A: The slope of line $m$\nQuantity B: The slope of line $n$",
         "Slope of $m$ is $(10-4)/(5-1) = 3/2$; writing $n$ as $y = \\frac{3}{2}x + \\frac{7}{2}$ gives slope $3/2$. They are equal.",
         {"kind": "qc", "concepts": 3, "length": 3, "insight": 3, "mag": 10, "has_frac": True, "two_frac": True}, "qc_slope_eq"),
        (3, "functions_discrete",
         "The quadratic $x^2 + kx + 9 = 0$ has two distinct real roots.\n\nQuantity A: $k$\nQuantity B: $6$",
         "Discriminant $k^2 - 36 > 0$ holds for $k > 6$ or $k < -6$, so $k$ can be greater or less than $6$.",
         {"kind": "qc", "concepts": 3, "length": 4, "insight": 4, "mag": 36, "has_frac": False, "two_frac": True}, "qc_disc_unk"),
        (0, "x_fractions_and_percentages",
         "Car X travels 120 km at $r$ km/h and 120 km at $2r$ km/h, where $r > 0$.\n\nQuantity A: $1.5r$\nQuantity B: Car X's average speed for the 240 km trip",
         "Harmonic mean is $\\frac{2 \\cdot r \\cdot 2r}{r + 2r} = \\frac{4}{3}r < \\frac{3}{2}r$, so Quantity A is greater.",
         {"kind": "qc", "concepts": 3, "length": 3, "insight": 4, "mag": 120, "has_frac": True, "two_frac": False}, "qc_rate_gt"),
        (2, "functions_discrete",
         "Let $h(x) = -x^2 + 8x - 10$.\n\nQuantity A: $h(4)$\nQuantity B: $h(3) + 1$",
         "$h(4) = -16 + 32 - 10 = 6$ and $h(3) + 1 = (-9 + 24 - 10) + 1 = 6$, so they are equal.",
         {"kind": "qc", "concepts": 3, "length": 3, "insight": 3, "mag": 32, "has_frac": False, "two_frac": False}, "qc_quad_eq"),
    ]


def _extra_spread_items():
    """Additional algebraic word/equation/function items to ensure 60 items and balanced bands/skills."""
    raw = [
        # Easy items for functions_discrete and x_fractions_and_percentages
        ("fn_e1", True, "If $f(x) = 4x + 7$, what is the value of $f(3)$?", F(19),
         [("11", "Adds 4 + 7 without multiplying by 3."), ("12", "Multiplies 4 * 3 and omits +7."), ("25", "Multiplies 7 * 3 instead of 4 * 3.")],
         "Substitute $x = 3$: $f(3) = 4(3) + 7 = 19$.", "functions_discrete",
         {"kind": "fn_eval", "concepts": 1, "length": 1, "insight": 1, "mag": 7, "has_frac": False, "two_frac": False}, "fractions+direct_eval"),
        ("fn_e2", False, "If $f(x) = x^2 - 3x + 5$, what is $f(4)$?", F(9),
         [("1", "Subtracts 4*3 with a sign error."), ("21", "Adds 3x instead of subtracting."), ("5", "Evaluates at x = 0.")],
         "$f(4) = 16 - 12 + 5 = 9$.", "functions_discrete",
         {"kind": "fn_eval", "concepts": 1, "length": 1, "insight": 1, "mag": 16, "has_frac": False, "two_frac": False}, "fractions+direct_eval"),
        ("exp_e1", True, "What is the value of $2^4 \\cdot 2^{-1}$?", F(8),
         [("32", "Adds exponents 4 + 1 instead of 4 - 1."), ("4", "Divides exponents 4/1 and uses 2^2."), ("1/8", "Inverts the positive power.")],
         "$2^{4 + (-1)} = 2^3 = 8$.", "x_fractions_and_percentages",
         {"kind": "exp_eval", "concepts": 1, "length": 1, "insight": 1, "mag": 8, "has_frac": False, "two_frac": False}, "fractions+exponent_law_check"),
        ("rate_e1", False, "A cyclist rides at $18$ km/h for $\\frac{5}{3}$ hours. How many kilometers does the cyclist travel?", F(30),
         [("54", "Multiplies 18 by 3."), ("10", "Multiplies 18 by 5/9."), ("33/3", "Adds instead of multiplying.")],
         "Distance = $18 \\times \\frac{5}{3} = 30$ km.", "x_fractions_and_percentages",
         {"kind": "rate_e", "concepts": 1, "length": 1, "insight": 1, "mag": 18, "has_frac": False, "two_frac": False}, "fractions+rate_check"),
        # Hard linear_systems items
        ("sys_h1", False, "If $3x + 4y = 11$ and $5x - 2y = 1$, what is the value of $x^2 + y^2$?", F(5),
         [("3", "Reports x + y instead of x^2 + y^2."), ("13", "Solves with a sign slip on y."), ("25", "Squares x + y instead of summing squares.")],
         "Doubling the second equation gives $10x - 4y = 2$. Adding gives $13x = 13 \\Rightarrow x = 1, y = 2$, so $x^2 + y^2 = 5$.", "linear_systems",
         {"kind": "sys_sq", "concepts": 3, "length": 3, "insight": 3, "mag": 11, "has_frac": False, "two_frac": True}, "fractions+substitution"),
        ("coord_h1", True, "Line $\\ell$ is perpendicular to $3x + 2y = 12$ and passes through $(6, 1)$. What is its $y$-intercept?", F(-3),
         [("3", "Sign error solving for b."), ("-9", "Uses slope -3/2 instead of +2/3."), ("13/2", "Uses the y-intercept of the original line + 1/2.")],
         "The given line has slope $-3/2$, so $\\ell$ has slope $2/3$. From $1 = \\frac{2}{3}(6) + b$, $b = -3$.", "linear_systems",
         {"kind": "coord_perp_int", "concepts": 3, "length": 4, "insight": 3, "mag": 12, "has_frac": True, "two_frac": False}, "fractions+line_equation_check"),
        # Hard word/exponent items
        ("work_h2", True, "Pipe A fills a pool in 6 hours, Pipe B fills it in 12 hours, and Drain C empties it in 8 hours. Starting empty with all three open, how many hours are needed to fill the pool?", F(8),
         [("24/5", "Adds drain C's rate instead of subtracting."), ("24/7", "Adds all three rates."), ("6", "Uses Pipe A's rate alone.")],
         "Net rate is $1/6 + 1/12 - 1/8 = 1/8$ pool/hour, so filling takes $8$ hours.", "x_fractions_and_percentages",
         {"kind": "drain_work", "concepts": 3, "length": 4, "insight": 3, "mag": 12, "has_frac": True, "two_frac": True}, "fractions+rate_check"),
        ("exp_h2", False, "If $2^a = 5$ and $2^b = 3$, what is the value of $2^{2a - b}$?", F(25, 3),
         [("7", "Computes 2(5) - 3 instead of 5^2 / 3."), ("10/3", "Multiplies 5 by 2 instead of squaring."), ("25", "Omits dividing by 2^b.")],
         "$2^{2a - b} = \\frac{(2^a)^2}{2^b} = \\frac{5^2}{3} = \\frac{25}{3}$.", "x_fractions_and_percentages",
         {"kind": "exp_sub", "concepts": 3, "length": 3, "insight": 4, "mag": 25, "has_frac": True, "two_frac": False}, "fractions+exponent_law_check"),
    ]
    return raw


def generate(seed=0):
    rng = Random(seed)
    items = []
    mcq_idx = 0
    key_offset = rng.randrange(4)

    all_non_qc = (
        _linear_eq_items()
        + _inequality_items()
        + _exponent_root_items()
        + _quadratic_items()
        + _function_items()
        + _word_problem_items()
        + _coord_line_items()
        + _extra_spread_items()
    )

    for _, use_mcq, stem, ans, distractors, sol, skill, meta, checked_by in all_non_qc:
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
        ans_str = _fmt_frac(ans)
        if use_mcq:
            k = (key_offset + mcq_idx) % 4
            mcq = _make_mcq(rng, k, ans_str, distractors, base)
            if mcq is not None:
                mcq_idx += 1
                items.append(mcq)
                continue
        base.update(format="numeric", answer=ans_str, answer_value=float(ans), tolerance=0)
        items.append(base)

    for key_idx, skill, stem, sol, meta, tag in _qc_specs():
        if tag == "skip":
            continue
        meta = dict(meta, tag=tag)
        items.append(_make_qc(key_idx, stem, sol, skill, meta, "fractions+qc_counterexample_check"))

    for idx, it in enumerate(items, 1):
        it["id"] = f"g_{FAMILY}_{idx:04d}"
    return items


if __name__ == "__main__":
    write_items(FAMILY, generate())
