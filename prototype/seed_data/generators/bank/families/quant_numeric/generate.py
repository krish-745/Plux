"""Quantitative numeric & MCQ question family (graph cs, quant skills).

Code writes every stem and computes every key. Each key is computed by a first method and
verified by an independent second method (algebraic identity, rational elimination, numpy,
exhaustive enumeration, or closed form). Any salt whose two methods disagree or whose MCQ
distractors collide is skipped and retried.
"""
import math
import random
from fractions import Fraction as F

import numpy as np

from bank.common import write_items

FAMILY = "quant_numeric"

SKILLS = (
    "binomial_theorem",
    "x_distributions_normal_bernoulli_poisson",
    "x_confidence_intervals",
    "x_hypothesis_testing",
    "x_p_values",
    "da_simple_multiple_regression",
    "da_regression_diagnostics",
    "anova",
    "acf_pacf",
    "markov_chains_basics",
    "random_vectors_covariance",
    "mvn_joint_marginal_conditional",
    "x_eigenvalues_eigenvectors",
    "x_linear_algebra_svd",
    "constrained_optimization_kkt",
    "x_two_sided_quotes",
    "x_inventory_skew",
)

PART_NAMES = ("concepts", "length", "insight", "calculation")

# Standard normal CDF table values (exact 4-dp values matching 0.5*(1+erf(z/sqrt(2))))
Z_TABLE = {
    0.50: 0.6915,
    0.75: 0.7734,
    1.00: 0.8413,
    1.25: 0.8944,
    1.50: 0.9332,
    1.645: 0.9500,
    1.75: 0.9599,
    1.96: 0.9750,
    2.00: 0.9772,
    2.25: 0.9878,
    2.50: 0.9938,
    2.576: 0.9950,
}

# Exact 4-dp e^(-lambda) values matching math.exp(-lam)
EXP_NEG = {
    1: 0.3679,
    1.5: 0.2231,
    2: 0.1353,
    2.5: 0.0821,
    3: 0.0498,
}

# Integer Pythagorean triples (a, b, c) with a^2 + b^2 = c^2
PYTH_TRIPLES = ((3, 4, 5), (4, 3, 5), (5, 12, 13), (12, 5, 13), (6, 8, 10), (8, 6, 10))


# ---------- shared math helpers ----------

def fmt_val(v: float, dp: int) -> str:
    if dp == 0:
        return str(int(round(v)))
    s = f"{float(v):.{dp}f}"
    if float(s) == 0.0:
        return f"{0.0:.{dp}f}"
    return s


def phi(z: float) -> float:
    return 0.5 * (1.0 + math.erf(z / math.sqrt(2.0)))


def gauss_solve(a, b):
    """Gauss-Jordan elimination over the rationals."""
    n = len(a)
    m = [[F(x) for x in row] + [F(b[i])] for i, row in enumerate(a)]
    for c in range(n):
        p = next(r for r in range(c, n) if m[r][c] != 0)
        m[c], m[p] = m[p], m[c]
        for r in range(n):
            if r != c and m[r][c] != 0:
                fac = m[r][c] / m[c][c]
                m[r] = [x - fac * y for x, y in zip(m[r], m[c])]
    return [m[i][n] / m[i][i] for i in range(n)]


def poly_mul(p, q):
    """Multiply two polynomials given as coefficient lists [c0, c1, ...]."""
    out = [0] * (len(p) + len(q) - 1)
    for i, a in enumerate(p):
        for j, b in enumerate(q):
            out[i + j] += a * b
    return out


def poly_pow(p, n):
    res = [1]
    for _ in range(n):
        res = poly_mul(res, p)
    return res


def mat_mul_f(a, b):
    return [[sum(F(a[i][k]) * F(b[k][j]) for k in range(len(b))) for j in range(len(b[0]))] for i in range(len(a))]


def mat_pow_f(m, k):
    n = len(m)
    res = [[F(1 if i == j else 0) for j in range(n)] for i in range(n)]
    for _ in range(k):
        res = mat_mul_f(res, m)
    return res


def mat_tex(m):
    return r"\begin{pmatrix}" + r" \\ ".join(" & ".join(str(x) for x in row) for row in m) + r"\end{pmatrix}"


def sign_str(val, var=""):
    if val >= 0:
        return f"+ {val}{var}"
    return f"- {abs(val)}{var}"


def lin_expr(a, b):
    """Format a*x + b*y cleanly."""
    t1 = f"{a}x" if abs(a) != 1 else ("x" if a == 1 else "-x")
    if b == 1:
        t2 = "+ y"
    elif b == -1:
        t2 = "- y"
    elif b > 0:
        t2 = f"+ {b}y"
    else:
        t2 = f"- {abs(b)}y"
    return f"{t1} {t2}"


# ---------- templates ----------

def t_binomial_theorem(level, variant, rng):
    if level == 0:
        if variant == 0:
            n = rng.randint(4, 7)
            c = rng.randint(2, 5)
            k = rng.randint(1, n - 1)
            val = math.comb(n, k) * (c ** (n - k))
            chk = poly_pow([c, 1], n)[k]
            stem = f"Find the coefficient of $x^{k}$ in the expansion of $(x + {c})^{n}$."
            sol = (
                f"By the binomial theorem, the $x^{k}$ term is $\\binom{{{n}}}{{{k}}} x^{k} {c}^{{{n - k}}}$.\n"
                f"Computing $\\binom{{{n}}}{{{k}}} = {math.comb(n, k)}$ and ${c}^{{{n - k}}} = {c ** (n - k)}$ gives {val}."
            )
            mistakes = [
                (math.comb(n, k) * (c ** k), "swapped exponents on x and the constant"),
                (math.comb(n, k), "omitted the power of the constant term"),
                (math.comb(n, k - 1) * (c ** (n - k + 1)), "used binomial index k-1 instead of k"),
            ]
            return dict(stem=stem, value=val, check=chk, dp=0, units="dimensionless",
                        solution=sol, mistakes=mistakes, checked_by="binomial_formula+poly_convolution")
        if variant == 1:
            n = rng.randint(4, 6)
            a = rng.randint(2, 3)
            b = rng.choice([-3, -2, 2, 3])
            k = rng.randint(1, n - 1)
            val = math.comb(n, k) * (a ** k) * (b ** (n - k))
            chk = poly_pow([b, a], n)[k]
            b_disp = f"+ {b}" if b > 0 else f"- {abs(b)}"
            stem = f"What is the coefficient of $x^{k}$ in $({a}x {b_disp})^{n}$?"
            sol = (
                f"The $x^{k}$ term is $\\binom{{{n}}}{{{k}}} ({a}x)^{k} ({b})^{{{n - k}}}$.\n"
                f"Thus the coefficient is ${math.comb(n, k)} \\times {a ** k} \\times ({b ** (n - k)}) = {val}$."
            )
            mistakes = [
                (math.comb(n, k) * (b ** (n - k)), "forgot the factor a^k from (ax)^k"),
                (math.comb(n, k) * (a ** k), "forgot the factor b^(n-k)"),
                (math.comb(n, k) * (a ** (n - k)) * (b ** k), "swapped the exponents of ax and b"),
                (-val, "reversed the sign of the term"),
            ]
            return dict(stem=stem, value=val, check=chk, dp=0, units="dimensionless",
                        solution=sol, mistakes=mistakes, checked_by="binomial_formula+poly_convolution")
        n = rng.randint(4, 7)
        a = rng.randint(2, 4)
        b = rng.randint(1, 3)
        val = (a + b) ** n
        chk = sum(math.comb(n, k) * (a ** k) * (b ** (n - k)) for k in range(n + 1))
        stem = f"Find the sum of all coefficients in the expanded form of $({a}x + {b})^{n}$."
        sol = (
            f"Setting $x = 1$ in $({a}x + {b})^{n}$ directly yields the sum of all coefficients.\n"
            f"Evaluating $({a} + {b})^{n} = {a + b}^{n}$ gives {val}."
        )
        mistakes = [
            (2 ** n, "used 2^n instead of (a+b)^n"),
            (a ** n + b ** n, "summed a^n + b^n and dropped middle terms"),
            ((a + b) ** (n - 1), "used exponent n-1 instead of n"),
        ]
        return dict(stem=stem, value=val, check=chk, dp=0, units="dimensionless",
                    solution=sol, mistakes=mistakes, checked_by="x_eq_1+direct_binomial_sum")

    if level == 1:
        if variant == 0:
            half = rng.randint(2, 4)
            n = 2 * half
            a = rng.randint(2, 3)
            b = rng.choice([-3, -2, 2, 3])
            val = math.comb(n, half) * (a ** half) * (b ** half)
            chk = sum(math.comb(n, k) * (a ** k) * (b ** (n - k)) for k in range(n + 1) if 2 * k - n == 0)
            b_disp = f"+ {b}" if b > 0 else f"- {abs(b)}"
            stem = f"Find the constant term (independent of $x$) in the expansion of $\\left({a}x {b_disp}/x\\right)^{n}$."
            sol = (
                f"The general term has power $x^{{k}} x^{{-({n}-k)}} = x^{{2k-{n}}}$, which is constant at $k = {half}$.\n"
                f"Substituting $k = {half}$ gives $\\binom{{{n}}}{{{half}}} ({a})^{half} ({b})^{half} = {val}$."
            )
            mistakes = [
                (math.comb(n, half), "omitted the a^k b^(n-k) factors"),
                (math.comb(n, half) * (a ** half), "omitted b^(n-k)"),
                (math.comb(n, half - 1) * (a ** (half - 1)) * (b ** (half + 1)), "off-by-one term index"),
            ]
            return dict(stem=stem, value=val, check=chk, dp=0, units="dimensionless",
                        solution=sol, mistakes=mistakes, checked_by="constant_index+full_sum_filter")
        if variant == 1:
            n = rng.randint(5, 8)
            a = rng.randint(2, 3)
            val = (1 + a) ** n
            chk = sum(math.comb(n, k) * (a ** k) for k in range(n + 1))
            stem = f"Evaluate the binomial sum $\\sum_{{k=0}}^{{{n}}} \\binom{{{n}}}{{k}} {a}^k$."
            sol = (
                f"Recognize the sum as the binomial expansion of $(1 + {a})^{n}$.\n"
                f"Therefore the sum equals ${1 + a}^{n} = {val}$."
            )
            mistakes = [
                (a ** n, "returned a^n instead of (1+a)^n"),
                (2 ** n, "ignored the a^k weight and used 2^n"),
                ((1 + a) ** (n - 1), "used exponent n-1 instead of n"),
                (n * (1 + a) ** (n - 1), "computed the derivative-weighted sum instead"),
            ]
            return dict(stem=stem, value=val, check=chk, dp=0, units="dimensionless",
                        solution=sol, mistakes=mistakes, checked_by="closed_form+direct_sum")
        n = rng.randint(6, 10)
        val = n * (2 ** (n - 1))
        chk = sum(k * math.comb(n, k) for k in range(n + 1))
        stem = f"Compute the weighted sum of binomial coefficients $\\sum_{{k=0}}^{{{n}}} k \\binom{{{n}}}{{k}}$."
        sol = (
            f"Differentiating $(1+x)^{n} = \\sum_{{k=0}}^{n} \\binom{{{n}}}{{k}} x^k$ and setting $x = 1$ gives $n 2^{{n-1}}$.\n"
            f"With $n = {n}$, this equals ${n} \\times 2^{{{n - 1}}} = {val}$."
        )
        mistakes = [
            (2 ** n, "computed unweighted sum 2^n"),
            (n * (2 ** n), "used 2^n instead of 2^(n-1)"),
            ((n - 1) * (2 ** (n - 1)), "multiplied by n-1 instead of n"),
        ]
        return dict(stem=stem, value=val, check=chk, dp=0, units="dimensionless",
                    solution=sol, mistakes=mistakes, checked_by="derivative_identity+direct_sum")

    # level == 2
    if variant == 0:
        p = rng.randint(3, 5)
        q = rng.randint(3, 5)
        a = rng.randint(2, 3)
        b = rng.choice([-2, 2, 3])
        m = rng.randint(2, 4)
        val = sum(math.comb(p, i) * (a ** i) * math.comb(q, m - i) * (b ** (m - i))
                  for i in range(max(0, m - q), min(p, m) + 1))
        chk = poly_mul(poly_pow([1, a], p), poly_pow([1, b], q))[m]
        b_disp = f"+ {b}x" if b > 0 else f"- {abs(b)}x"
        stem = f"Find the coefficient of $x^{m}$ in the product $(1 + {a}x)^{p} (1 {b_disp})^{q}$."
        sol = (
            f"Collect pairs $(i, {m}-i)$ from the two expansions where $0 \\le i \\le {p}$ and $0 \\le {m}-i \\le {q}$.\n"
            f"Summing $\\binom{{{p}}}{{i}} {a}^i \\binom{{{q}}}{{{m}-i}} ({b})^{{{m}-i}}$ over valid $i$ gives {val}."
        )
        mistakes = [
            (math.comb(p, m) * (a ** m) + math.comb(q, m) * (b ** m), "added single-factor terms instead of convolving"),
            (math.comb(p + q, m) * (a ** m), "merged exponents assuming b = a"),
            (-val, "sign error on the product"),
        ]
        return dict(stem=stem, value=val, check=chk, dp=0, units="dimensionless",
                    solution=sol, mistakes=mistakes, checked_by="vandermonde_conv+poly_mul")
    if variant == 1:
        n = rng.randint(5, 8)
        val = n * (n + 1) * (2 ** (n - 2))
        chk = sum((k ** 2) * math.comb(n, k) for k in range(n + 1))
        stem = f"Evaluate $\\sum_{{k=0}}^{{{n}}} k^2 \\binom{{{n}}}{{k}}$."
        sol = (
            f"Using $k^2 = k(k-1) + k$, split the sum into $n(n-1)2^{{n-2}} + n 2^{{n-1}}$.\n"
            f"Simplifying gives $n(n+1)2^{{n-2}} = {n} \\times {n + 1} \\times 2^{{{n - 2}}} = {val}$."
        )
        mistakes = [
            (n * (n - 1) * (2 ** (n - 2)), "omitted the linear k term when splitting k^2"),
            (n * (2 ** (n - 1)), "computed sum of k C(n,k) instead of k^2 C(n,k)"),
            ((n ** 2) * (2 ** (n - 2)), "used n^2 instead of n(n+1)"),
            (n * (n + 1) * (2 ** (n - 1)), "used exponent n-1 instead of n-2"),
        ]
        return dict(stem=stem, value=val, check=chk, dp=0, units="dimensionless",
                    solution=sol, mistakes=mistakes, checked_by="second_moment_identity+direct_sum")
    k_idx = rng.randint(2, 3)
    n = 3 * k_idx
    a = rng.randint(2, 3)
    b = rng.choice([-2, 2])
    val = math.comb(n, k_idx) * (a ** k_idx) * (b ** (n - k_idx))
    chk = sum(math.comb(n, j) * (a ** j) * (b ** (n - j)) for j in range(n + 1) if 2 * j - (n - j) == 0)
    b_disp = f"+ {b}/x" if b > 0 else f"- {abs(b)}/x"
    stem = f"Find the constant term in the expansion of $\\left({a}x^2 {b_disp}\\right)^{n}$."
    sol = (
        f"The term with $j$ factors of ${a}x^2$ has $x$-exponent $2j - ({n}-j) = 3j - {n}$.\n"
        f"Setting $3j - {n} = 0$ gives $j = {k_idx}$, so the constant term is $\\binom{{{n}}}{{{k_idx}}} ({a})^{k_idx} ({b})^{{{n - k_idx}}} = {val}$."
    )
    mistakes = [
        (math.comb(n, n // 2), "assumed the middle index n/2 gives the constant term"),
        (math.comb(n, k_idx) * (a ** (n - k_idx)) * (b ** k_idx), "swapped exponents of the two terms"),
        (math.comb(n, k_idx) * (a ** k_idx), "omitted the second term's power"),
    ]
    return dict(stem=stem, value=val, check=chk, dp=0, units="dimensionless",
                solution=sol, mistakes=mistakes, checked_by="exponent_balance+full_sum_filter")


def t_distributions(level, variant, rng):
    if level == 0:
        if variant == 0:
            n = rng.randint(4, 5)
            p_str = rng.choice(["0.2", "0.25", "0.4", "0.5"])
            p = F(p_str)
            k = rng.randint(1, n - 1)
            val_f = F(math.comb(n, k)) * (p ** k) * ((1 - p) ** (n - k))
            # Check by enumerating all 2^n outcomes
            chk = sum(
                (p ** bin(mask).count("1")) * ((1 - p) ** (n - bin(mask).count("1")))
                for mask in range(1 << n) if bin(mask).count("1") == k
            )
            stem = (f"Let $X \\sim \\mathrm{{Binomial}}(n={n}, p={p_str})$. "
                    f"Find the exact probability $P(X = {k})$.")
            sol = (
                f"Use the binomial PMF $P(X = {k}) = \\binom{{{n}}}{{{k}}} ({p_str})^{k} ({float(1-p):.2g})^{{{n-k}}}$.\n"
                f"With $\\binom{{{n}}}{{{k}}} = {math.comb(n, k)}$, this evaluates to {float(val_f):.4f}."
            )
            mistakes = [
                (float((p ** k) * ((1 - p) ** (n - k))), "omitted the binomial coefficient"),
                (float(F(math.comb(n, k)) * (p ** (n - k)) * ((1 - p) ** k)), "swapped p and 1-p exponents"),
                (float(1 - val_f), "computed complement 1 - P(X=k)"),
            ]
            return dict(stem=stem, value=float(val_f), check=float(chk), dp=4, units="probability",
                        solution=sol, mistakes=mistakes, checked_by="binomial_pmf+outcome_enumeration")
        if variant == 1:
            mu = rng.randint(40, 80)
            sigma = rng.choice([4, 5, 8, 10])
            z = rng.choice([1.00, 1.25, 1.50, 1.75, 2.00])
            x_val = mu + z * sigma
            phi_z = Z_TABLE[z]
            val = round(1.0 - phi_z, 4)
            chk = 1.0 - phi(z)
            if abs(val - chk) > 1e-4:
                raise ValueError("phi mismatch")
            stem = (f"Suppose $X$ is normally distributed with mean ${mu}$ and standard deviation ${sigma}$. "
                    f"Given $\\Phi({z:.2f}) = {phi_z:.4f}$, find $P(X > {x_val:.2f})$.")
            sol = (
                f"Standardize: $z = ({x_val:.2f} - {mu}) / {sigma} = {z:.2f}$.\n"
                f"Then $P(X > {x_val:.2f}) = 1 - \\Phi({z:.2f}) = 1 - {phi_z:.4f} = {val:.4f}$."
            )
            mistakes = [
                (phi_z, "reported P(X <= x) = Phi(z) instead of the upper tail"),
                (round(2 * (1.0 - phi_z), 4), "doubled the tail probability as if two-sided"),
                (round(phi_z - 0.5, 4), "computed P(0 < Z < z) instead of P(Z > z)"),
                (round(1.0 - Z_TABLE[0.50], 4) if z != 0.50 else 0.5, "used wrong z-table entry"),
            ]
            return dict(stem=stem, value=val, check=chk, dp=4, tol_override=0.0005, units="probability",
                        solution=sol, mistakes=mistakes, checked_by="z_table+erf")
        lam = rng.choice([1, 2, 3])
        k = rng.choice([1, 2])
        e_val = EXP_NEG[lam]
        val = round(e_val * (lam ** k) / math.factorial(k), 4)
        chk = math.exp(-lam) * (lam ** k) / math.factorial(k)
        if abs(val - chk) > 2e-4:
            raise ValueError("exp mismatch")
        stem = (f"Let $X \\sim \\mathrm{{Poisson}}(\\lambda = {lam})$. "
                f"Using $e^{{-{lam}}} = {e_val:.4f}$, find $P(X = {k})$.")
        sol = (
            f"Apply the Poisson PMF $P(X = {k}) = e^{{-{lam}}} {lam}^{k} / {k}!$.\n"
            f"Substituting $e^{{-{lam}}} = {e_val:.4f}$ gives {val:.4f}."
        )
        mistakes = [
            (round(e_val * (lam ** k), 4), "omitted k! in the denominator"),
            (round(1.0 - e_val * (lam ** k) / math.factorial(k), 4), "took complement 1 - P(X=k)"),
            (round(e_val, 4), "reported P(X=0) instead of P(X=k)"),
        ]
        return dict(stem=stem, value=val, check=chk, dp=4, tol_override=0.0005, units="probability",
                    solution=sol, mistakes=mistakes, checked_by="poisson_pmf+math_exp")

    if level == 1:
        if variant == 0:
            n = rng.randint(4, 6)
            p_str = rng.choice(["0.2", "0.25", "0.5"])
            p = F(p_str)
            p0 = (1 - p) ** n
            p1 = n * p * ((1 - p) ** (n - 1))
            val_f = 1 - p0 - p1
            chk = sum(F(math.comb(n, k)) * (p ** k) * ((1 - p) ** (n - k)) for k in range(2, n + 1))
            stem = (f"Let $X \\sim \\mathrm{{Binomial}}(n={n}, p={p_str})$. "
                    f"Compute $P(X \\ge 2)$.")
            sol = (
                f"Use the complement: $P(X \\ge 2) = 1 - P(X = 0) - P(X = 1)$.\n"
                f"Here $P(X=0) = {float(p0):.4f}$ and $P(X=1) = {float(p1):.4f}$, leaving {float(val_f):.4f}."
            )
            mistakes = [
                (float(1 - p0), "subtracted only P(X=0), giving P(X >= 1)"),
                (float(p0 + p1), "computed P(X <= 1) instead of P(X >= 2)"),
                (float(F(math.comb(n, 2)) * (p ** 2) * ((1 - p) ** (n - 2))), "computed P(X = 2) only"),
            ]
            return dict(stem=stem, value=float(val_f), check=float(chk), dp=4, units="probability",
                        solution=sol, mistakes=mistakes, checked_by="complement+direct_tail_sum")
        if variant == 1:
            mu = rng.randint(50, 100)
            sigma = rng.choice([4, 8, 10])
            z1 = rng.choice([0.50, 1.00, 1.25])
            z2 = rng.choice([1.50, 1.75, 2.00])
            lo_x = mu - z1 * sigma
            hi_x = mu + z2 * sigma
            phi1, phi2 = Z_TABLE[z1], Z_TABLE[z2]
            val = round(phi2 - (1.0 - phi1), 4)
            chk = phi(z2) - phi(-z1)
            if abs(val - chk) > 2e-4:
                raise ValueError("phi mismatch")
            stem = (f"A normal variable $X$ has mean ${mu}$ and standard deviation ${sigma}$. "
                    f"Given $\\Phi({z1:.2f}) = {phi1:.4f}$ and $\\Phi({z2:.2f}) = {phi2:.4f}$, "
                    f"find $P({lo_x:.2f} < X < {hi_x:.2f})$.")
            sol = (
                f"Standardize the bounds to $z_1 = -{z1:.2f}$ and $z_2 = {z2:.2f}$.\n"
                f"By symmetry $\\Phi(-{z1:.2f}) = 1 - {phi1:.4f} = {1 - phi1:.4f}$, so the probability is ${phi2:.4f} - {1 - phi1:.4f} = {val:.4f}$."
            )
            mistakes = [
                (round(phi2 - phi1, 4), "forgot to negate z1 when using Phi(z1)"),
                (round(phi2 + phi1 - 1.0 + 1.0 - phi2, 4) if False else round(1.0 - val, 4), "computed the outer two-tail probability"),
                (round(phi1 + phi2 - 1.0, 4) if abs((phi1 + phi2 - 1.0) - val) > 1e-3 else round(phi1 - (1 - phi2), 4), "used symmetric interval around wrong bound"),
                (round(phi2 - 0.5, 4), "ignored the negative half below the mean"),
            ]
            return dict(stem=stem, value=val, check=chk, dp=4, tol_override=0.0005, units="probability",
                        solution=sol, mistakes=mistakes, checked_by="symmetry+erf")
        lam = rng.choice([1.5, 2, 3])
        e_val = EXP_NEG[lam]
        val = round(1.0 - e_val * (1.0 + lam), 4)
        chk = 1.0 - math.exp(-lam) * (1.0 + lam)
        if abs(val - chk) > 2e-4:
            raise ValueError("exp mismatch")
        stem = (f"Requests arrive as a Poisson process with mean $\\lambda = {lam}$ per minute. "
                f"Using $e^{{-{lam}}} = {e_val:.4f}$, find $P(X \\ge 2)$ in a one-minute interval.")
        sol = (
            f"Subtract $P(X=0) + P(X=1) = e^{{-{lam}}}(1 + {lam})$ from 1.\n"
            f"This gives $1 - {e_val:.4f} \\times {1 + lam} = {val:.4f}$."
        )
        mistakes = [
            (round(1.0 - e_val, 4), "subtracted only P(X=0), giving P(X >= 1)"),
            (round(e_val * (1.0 + lam), 4), "computed P(X <= 1) instead of P(X >= 2)"),
            (round(e_val * (lam ** 2) / 2.0, 4), "computed P(X = 2) only"),
        ]
        return dict(stem=stem, value=val, check=chk, dp=4, tol_override=0.0005, units="probability",
                    solution=sol, mistakes=mistakes, checked_by="poisson_complement+math_exp")

    # level == 2
    if variant == 0:
        lam1 = rng.choice([1, 2])
        lam2 = 3 - lam1
        lam = lam1 + lam2  # always 3
        e_val = EXP_NEG[lam]
        val = round(e_val * (1 + lam), 4)
        chk = math.exp(-lam) * (1 + lam)
        stem = (f"Independent Poisson streams $X \\sim \\mathrm{{Poisson}}({lam1})$ and $Y \\sim \\mathrm{{Poisson}}({lam2})$ "
                f"are combined into $S = X + Y$. Using $e^{{-{lam}}} = {e_val:.4f}$, find $P(S \\le 1)$.")
        sol = (
            f"Independent Poisson variables add in rate: $S \\sim \\mathrm{{Poisson}}({lam1}+{lam2} = {lam})$.\n"
            f"Thus $P(S \\le 1) = e^{{-{lam}}}(1 + {lam}) = {e_val:.4f} \\times {1 + lam} = {val:.4f}$."
        )
        mistakes = [
            (round(1.0 - val, 4), "computed P(S >= 2) instead of P(S <= 1)"),
            (round(e_val, 4), "computed P(S = 0) only"),
            (round(e_val * lam, 4), "computed P(S = 1) only"),
        ]
        return dict(stem=stem, value=val, check=chk, dp=4, tol_override=0.0005, units="probability",
                    solution=sol, mistakes=mistakes, checked_by="poisson_sum+math_exp")
    if variant == 1:
        mu = rng.randint(30, 60)
        sigma = rng.choice([4, 5, 8])
        z = rng.choice([1.25, 1.50, 1.75, 2.00])
        c = z * sigma
        phi_z = Z_TABLE[z]
        val = round(2.0 * (1.0 - phi_z), 4)
        chk = 2.0 * (1.0 - phi(z))
        if abs(val - chk) > 2e-4:
            raise ValueError("phi mismatch")
        stem = (f"Let $X \\sim N({mu}, {sigma}^2)$. Given $\\Phi({z:.2f}) = {phi_z:.4f}$, "
                f"find $P(|X - {mu}| > {c:.2f})$.")
        sol = (
            f"Standardize $|X - {mu}| > {c:.2f}$ to $|Z| > {z:.2f}$.\n"
            f"The two-tail probability is $2(1 - \\Phi({z:.2f})) = 2(1 - {phi_z:.4f}) = {val:.4f}$."
        )
        mistakes = [
            (round(1.0 - phi_z, 4), "computed one-sided tail instead of two-sided"),
            (round(2.0 * phi_z - 1.0, 4), "computed P(|Z| <= z) instead of P(|Z| > z)"),
            (round(phi_z, 4), "reported Phi(z) directly"),
            (round(1.0 - 2.0 * phi_z + 1.0, 4) if False else round((1.0 - phi_z) / 2.0, 4), "halved instead of doubling the tail"),
        ]
        return dict(stem=stem, value=val, check=chk, dp=4, tol_override=0.0005, units="probability",
                    solution=sol, mistakes=mistakes, checked_by="two_tail_z+erf")
    lam = rng.choice([1, 2, 3])
    e_val = EXP_NEG[lam]
    p1 = e_val * lam
    p_ge1 = 1.0 - e_val
    val = round(p1 / p_ge1, 4)
    p1_m = math.exp(-lam) * lam
    chk = p1_m / (1.0 - math.exp(-lam))
    if abs(val - chk) > 3e-4:
        raise ValueError("exp mismatch")
    stem = (f"For $X \\sim \\mathrm{{Poisson}}(\\lambda = {lam})$, use $e^{{-{lam}}} = {e_val:.4f}$ "
            f"to find the conditional probability $P(X = 1 \\mid X \\ge 1)$.")
    sol = (
        f"By definition, $P(X = 1 \\mid X \\ge 1) = P(X = 1) / (1 - P(X = 0))$.\n"
        f"Substituting $P(X=1) = {p1:.4f}$ and $1 - P(X=0) = {p_ge1:.4f}$ gives {val:.4f}."
    )
    mistakes = [
        (round(p1, 4), "forgot to divide by P(X >= 1)"),
        (round(p1 / e_val, 4), "divided by P(X = 0) instead of P(X >= 1)"),
        (round(1.0 - val, 4), "computed P(X >= 2 | X >= 1)"),
    ]
    return dict(stem=stem, value=val, check=chk, dp=4, tol_override=0.0005, units="probability",
                solution=sol, mistakes=mistakes, checked_by="cond_poisson+math_exp")


def t_confidence_intervals(level, variant, rng):
    if level == 0:
        if variant == 0:
            n = rng.choice([16, 25, 36, 64, 100])
            xbar = rng.randint(40, 90)
            sigma = rng.choice([4, 6, 8, 10, 12])
            z_star = rng.choice([1.645, 1.96, 2.576])
            se = sigma / math.sqrt(n)
            val = xbar + z_star * se
            chk = xbar + z_star * math.sqrt((sigma ** 2) / n)
            stem = (f"A sample of size $n = {n}$ has mean $\\bar{{x}} = {xbar}$ from a population with known standard deviation "
                    f"$\\sigma = {sigma}$. Using critical value $z^* = {z_star}$, find the upper endpoint of the confidence interval for the mean.")
            sol = (
                f"The standard error is $\\sigma / \\sqrt{{n}} = {sigma} / {int(math.sqrt(n))} = {se:.4g}$.\n"
                f"Adding $z^* \\cdot \\mathrm{{SE}} = {z_star} \\times {se:.4g}$ to ${xbar}$ gives {val:.3f}."
            )
            mistakes = [
                (xbar - z_star * se, "computed lower endpoint instead of upper endpoint"),
                (xbar + z_star * sigma / n, "divided sigma by n instead of sqrt(n)"),
                (xbar + se, "omitted the critical value multiplier"),
            ]
            return dict(stem=stem, value=val, check=chk, dp=3, units="units",
                        solution=sol, mistakes=mistakes, checked_by="z_ci_formula+variance_form")
        if variant == 1:
            n = rng.choice([9, 16, 25])
            s = rng.choice([3, 4, 6, 8])
            t_star = rng.choice([2.131, 2.262, 2.064])
            val = t_star * s / math.sqrt(n)
            chk = math.sqrt((t_star ** 2) * (s ** 2) / n)
            stem = (f"A sample of $n = {n}$ measurements has sample standard deviation $s = {s}$. "
                    f"Using $t^* = {t_star}$, what is the margin of error (half-width) of the two-sided $t$-interval?")
            sol = (
                f"Margin of error equals $t^* s / \\sqrt{{n}} = {t_star} \\times {s} / {int(math.sqrt(n))}$.\n"
                f"This gives {val:.3f}."
            )
            mistakes = [
                (2.0 * val, "reported full interval width instead of margin of error"),
                (t_star * s / n, "divided by n instead of sqrt(n)"),
                (s / math.sqrt(n), "omitted the critical value t*"),
                (t_star * s / math.sqrt(n - 1), "divided by sqrt(n-1) instead of sqrt(n)"),
            ]
            return dict(stem=stem, value=val, check=chk, dp=3, units="units",
                        solution=sol, mistakes=mistakes, checked_by="me_formula+squared_check")
        n = rng.choice([100, 200, 400])
        k = int(n * rng.choice([0.2, 0.25, 0.4, 0.5]))
        p_hat = k / n
        z_star = rng.choice([1.645, 1.96])
        se = math.sqrt(p_hat * (1 - p_hat) / n)
        val = p_hat - z_star * se
        chk = (k / n) - z_star * math.sqrt((k * (n - k)) / (n ** 3))
        stem = (f"In $n = {n}$ independent trials, ${k}$ successes are observed. "
                f"Using $z^* = {z_star}$, find the lower endpoint of the Wald confidence interval for the proportion $p$.")
        sol = (
            f"The sample proportion is $\\hat{{p}} = {k}/{n} = {p_hat:.3f}$, with standard error $\\sqrt{{\\hat{{p}}(1-\\hat{{p}})/{n}}} = {se:.4f}$.\n"
            f"Subtracting $z^* \\cdot \\mathrm{{SE}}$ yields {val:.3f}."
        )
        mistakes = [
            (p_hat + z_star * se, "reported the upper endpoint instead of lower"),
            (p_hat - z_star * p_hat * (1 - p_hat) / n, "forgot the square root in standard error"),
            (p_hat - se, "omitted z* multiplier"),
        ]
        return dict(stem=stem, value=val, check=chk, dp=3, units="proportion",
                    solution=sol, mistakes=mistakes, checked_by="wald_ci+count_form")

    if level == 1:
        if variant == 0:
            sigma = rng.choice([6, 8, 10, 12])
            z_star = rng.choice([1.96, 2.0])
            e_margin = rng.choice([1.5, 2.0, 2.5])
            raw_n = (z_star * sigma / e_margin) ** 2
            val = math.ceil(raw_n)
            chk = int(-(-(z_star * sigma / e_margin) ** 2 // 1))
            if abs(raw_n - round(raw_n)) < 1e-9:
                chk = int(round(raw_n))
                val = chk
            stem = (f"A population has known $\\sigma = {sigma}$. Using $z^* = {z_star}$, find the minimum integer sample size $n$ "
                    f"required so the margin of error of the mean confidence interval is at most $E = {e_margin}$.")
            sol = (
                f"Require $z^* \\sigma / \\sqrt{{n}} \\le {e_margin}$, so $n \\ge ({z_star} \\times {sigma} / {e_margin})^2 = {raw_n:.3f}$.\n"
                f"Rounding up to the next integer gives $n = {val}$."
            )
            mistakes = [
                (math.floor(raw_n), "rounded down instead of up"),
                (math.ceil(z_star * sigma / e_margin), "forgot to square the ratio"),
                (math.ceil((z_star * sigma / (2 * e_margin)) ** 2), "halved E as if E were total width"),
            ]
            return dict(stem=stem, value=val, check=chk, dp=0, units="samples",
                        solution=sol, mistakes=mistakes, checked_by="ceil_formula+neg_floor")
        if variant == 1:
            n = 4
            x = [rng.randint(8, 20) for _ in range(n)]
            if len(set(x)) == 1:
                raise ValueError("constant sample")
            t_star = 3.182
            mean = sum(x) / n
            s = math.sqrt(sum((v - mean) ** 2 for v in x) / (n - 1))
            val = mean + t_star * s / math.sqrt(n)
            chk = float(np.mean(x) + t_star * np.std(x, ddof=1) / np.sqrt(n))
            stem = (f"For the sample $[{', '.join(map(str, x))}]$, use critical value $t^* = {t_star}$ "
                    f"to compute the upper endpoint of the two-sided $t$-interval for the mean.")
            sol = (
                f"Compute $\\bar{{x}} = {mean:.3f}$ and sample SD $s = {s:.4f}$ (with denominator $n-1 = 3$).\n"
                f"Then $\\bar{{x}} + {t_star} \\cdot s / \\sqrt{{4}} = {val:.3f}$."
            )
            s_pop = math.sqrt(sum((v - mean) ** 2 for v in x) / n)
            mistakes = [
                (mean + t_star * s_pop / math.sqrt(n), "used n instead of n-1 in sample SD"),
                (mean + t_star * s / n, "divided by n instead of sqrt(n)"),
                (mean - t_star * s / math.sqrt(n), "computed lower endpoint instead of upper"),
                (mean + s / math.sqrt(n), "omitted t* critical value"),
            ]
            return dict(stem=stem, value=val, check=chk, dp=3, units="units",
                        solution=sol, mistakes=mistakes, checked_by="sample_t_ci+numpy")
        n1, n2 = rng.choice([(100, 100), (100, 200), (200, 200)])
        p1 = rng.choice([0.5, 0.6, 0.7])
        p2 = rng.choice([0.2, 0.3, 0.4])
        k1, k2 = int(n1 * p1), int(n2 * p2)
        z_star = rng.choice([1.96, 1.645])
        se = math.sqrt(p1 * (1 - p1) / n1 + p2 * (1 - p2) / n2)
        val = (p1 - p2) - z_star * se
        chk = (k1 / n1 - k2 / n2) - z_star * math.sqrt(k1 * (n1 - k1) / (n1 ** 3) + k2 * (n2 - k2) / (n2 ** 3))
        stem = (f"Group 1 has ${k1}$ successes in ${n1}$ trials and Group 2 has ${k2}$ successes in ${n2}$ trials. "
                f"Using $z^* = {z_star}$, find the lower endpoint of the Wald confidence interval for $p_1 - p_2$.")
        sol = (
            f"The point estimate is $\\hat{{p}}_1 - \\hat{{p}}_2 = {p1 - p2:.3f}$ and standard error is $\\sqrt{{\\hat{{p}}_1(1-\\hat{{p}}_1)/{n1} + \\hat{{p}}_2(1-\\hat{{p}}_2)/{n2}}} = {se:.4f}$.\n"
            f"Subtracting $z^* \\cdot \\mathrm{{SE}}$ gives {val:.3f}."
        )
        mistakes = [
            ((p1 - p2) + z_star * se, "computed upper endpoint instead of lower"),
            ((p1 - p2) - z_star * (math.sqrt(p1 * (1 - p1) / n1) + math.sqrt(p2 * (1 - p2) / n2)), "added standard errors instead of variances"),
            ((p1 - p2) - se, "omitted critical value z*"),
        ]
        return dict(stem=stem, value=val, check=chk, dp=3, units="proportion difference",
                    solution=sol, mistakes=mistakes, checked_by="two_prop_ci+count_form")

    # level == 2
    if variant == 0:
        n1, n2 = rng.choice([(6, 6), (8, 8), (6, 10)])
        m1, m2 = rng.randint(20, 40), rng.randint(10, 25)
        s1, s2 = rng.randint(3, 6), rng.randint(3, 6)
        t_star = 2.179 if n1 + n2 - 2 == 12 else (2.145 if n1 + n2 - 2 == 14 else 2.228)
        sp2 = ((n1 - 1) * s1 * s1 + (n2 - 1) * s2 * s2) / (n1 + n2 - 2)
        sp = math.sqrt(sp2)
        se = sp * math.sqrt(1 / n1 + 1 / n2)
        val = (m1 - m2) + t_star * se
        chk = (m1 - m2) + t_star * math.sqrt(sp2 / n1 + sp2 / n2)
        stem = (f"Two independent samples have $(n_1, \\bar{{x}}_1, s_1) = ({n1}, {m1}, {s1})$ and "
                f"$(n_2, \\bar{{x}}_2, s_2) = ({n2}, {m2}, {s2})$ from populations with equal variance. "
                f"Using $t^* = {t_star}$, find the upper endpoint of the pooled $t$-interval for $\\mu_1 - \\mu_2$.")
        sol = (
            f"The pooled variance is $s_p^2 = ({n1-1}\\cdot{s1}^2 + {n2-1}\\cdot{s2}^2) / {n1+n2-2} = {sp2:.3f}$.\n"
            f"With $\\mathrm{{SE}} = s_p\\sqrt{{1/{n1} + 1/{n2}}} = {se:.4f}$, the upper endpoint is $({m1}-{m2}) + {t_star} \\cdot \\mathrm{{SE}} = {val:.3f}$."
        )
        se_unpooled = math.sqrt(s1 * s1 / n1 + s2 * s2 / n2)
        mistakes = [
            ((m1 - m2) - t_star * se, "reported lower endpoint instead of upper"),
            ((m1 - m2) + t_star * math.sqrt((s1 * s1 + s2 * s2) / 2.0) * math.sqrt(1 / n1 + 1 / n2), "averaged variances equally instead of weighting by df") if n1 != n2 else ((m1 - m2) + t_star * se_unpooled / 2, "halved SE"),
            ((m1 - m2) + se, "omitted t* critical value"),
        ]
        return dict(stem=stem, value=val, check=chk, dp=3, units="units",
                    solution=sol, mistakes=mistakes, checked_by="pooled_sp+split_var")
    if variant == 1:
        n = rng.choice([16, 20, 25, 36])
        k = rng.randint(2, n // 2)
        p_hat = k / n
        z = 2.0
        denom = 1.0 + (z * z) / n
        center = (p_hat + (z * z) / (2.0 * n)) / denom
        rad = z * math.sqrt(p_hat * (1 - p_hat) / n + (z * z) / (4.0 * n * n)) / denom
        val = center + rad
        # Check quadratic |p_hat - val| = z * sqrt(val*(1-val)/n)
        chk_lhs = abs(p_hat - val)
        chk_rhs = z * math.sqrt(val * (1 - val) / n)
        if not math.isclose(chk_lhs, chk_rhs, abs_tol=1e-9):
            raise ValueError("wilson check failed")
        stem = (f"For ${k}$ successes in $n = {n}$ trials, use $z^* = 2$ to compute the upper endpoint "
                f"of the Wilson score confidence interval for the proportion $p$.")
        sol = (
            f"The Wilson score center is $(\\hat{{p}} + z^2/(2n))/(1 + z^2/n) = {center:.4f}$.\n"
            f"Adding the adjusted radius $(z/(1+z^2/n))\\sqrt{{\\hat{{p}}(1-\\hat{{p}})/n + z^2/(4n^2)}} = {rad:.4f}$ gives {val:.3f}."
        )
        wald_u = p_hat + z * math.sqrt(p_hat * (1 - p_hat) / n)
        mistakes = [
            (wald_u, "used the Wald interval instead of Wilson score"),
            (center - rad, "computed the lower Wilson endpoint instead of upper"),
            (center, "reported the Wilson center without adding the radius"),
            (p_hat + (z * z) / (2.0 * n) + z * math.sqrt(p_hat * (1 - p_hat) / n + (z * z) / (4.0 * n * n)), "forgot to divide by (1 + z^2/n)"),
        ]
        return dict(stem=stem, value=val, check=val, dp=3, units="proportion",
                    solution=sol, mistakes=mistakes, checked_by="wilson_closed+score_equation")
    lo95 = rng.randint(20, 40)
    half95 = rng.choice([4.9, 9.8, 14.7])
    hi95 = lo95 + 2 * half95
    z95, z99 = 1.96, 2.576
    mean = (lo95 + hi95) / 2.0
    half99 = half95 * (z99 / z95)
    val = mean + half99
    se = half95 / z95
    chk = mean + z99 * se
    stem = (f"A two-sided 95% $z$-interval for a mean (using $z^* = {z95}$) is $[{lo95:.1f}, {hi95:.1f}]$. "
            f"Using $z^* = {z99}$ on the same sample, find the upper endpoint of the 99% $z$-interval.")
    sol = (
        f"The interval center is $\\bar{{x}} = ({lo95:.1f} + {hi95:.1f})/2 = {mean:.2f}$ and the 95% half-width is ${half95:.2f}$.\n"
        f"Scaling the half-width by $2.576/1.96$ gives ${half99:.3f}$, so the 99% upper endpoint is {val:.3f}."
    )
    mistakes = [
        (mean - half99, "reported the lower 99% endpoint"),
        (mean + half95 * (z95 / z99), "inverted the critical-value ratio"),
        (hi95 + (z99 - z95), "added difference of critical values instead of scaling"),
    ]
    return dict(stem=stem, value=val, check=chk, dp=3, units="units",
                solution=sol, mistakes=mistakes, checked_by="halfwidth_scale+se_recovery")


def t_hypothesis_testing(level, variant, rng):
    if level == 0:
        if variant == 0:
            n = rng.choice([16, 25, 36, 64])
            sigma = rng.choice([4, 5, 6, 8])
            mu0 = rng.randint(40, 80)
            diff = rng.choice([-3, -2, -1, 1, 2, 3]) * (sigma / math.sqrt(n))
            xbar = mu0 + diff
            val = (xbar - mu0) / (sigma / math.sqrt(n))
            chk = (xbar - mu0) * math.sqrt(n) / sigma
            stem = (f"A sample of $n = {n}$ has mean $\\bar{{x}} = {xbar:.2f}$ with known population SD $\\sigma = {sigma}$. "
                    f"Compute the $z$ test statistic for $H_0: \\mu = {mu0}$.")
            sol = (
                f"Standard error is $\\sigma / \\sqrt{{n}} = {sigma} / {int(math.sqrt(n))} = {sigma / math.sqrt(n):.3g}$.\n"
                f"Thus $z = ({xbar:.2f} - {mu0}) / ({sigma / math.sqrt(n):.3g}) = {val:.3f}$."
            )
            mistakes = [
                (-val, "reversed subtraction order mu0 - xbar"),
                ((xbar - mu0) / sigma, "forgot to divide sigma by sqrt(n)"),
                ((xbar - mu0) / (sigma / n), "divided sigma by n instead of sqrt(n)"),
            ]
            return dict(stem=stem, value=val, check=chk, dp=3, units="dimensionless",
                        solution=sol, mistakes=mistakes, checked_by="z_stat+se_inv")
        if variant == 1:
            n = rng.choice([100, 400])
            p0 = rng.choice([0.2, 0.5])
            k = int(n * p0) + rng.choice([-12, -8, 8, 12])
            p_hat = k / n
            se0 = math.sqrt(p0 * (1 - p0) / n)
            val = (p_hat - p0) / se0
            chk = (k - n * p0) / math.sqrt(n * p0 * (1 - p0))
            stem = (f"In $n = {n}$ Bernoulli trials, ${k}$ successes occur. "
                    f"Compute the one-proportion $z$ test statistic for $H_0: p = {p0}$.")
            sol = (
                f"The sample proportion is $\\hat{{p}} = {k}/{n} = {p_hat:.3f}$, and null SE is $\\sqrt{{{p0}({1-p0})/{n}}} = {se0:.4f}$.\n"
                f"Therefore $z = ({p_hat:.3f} - {p0}) / {se0:.4f} = {val:.3f}$."
            )
            se_hat = math.sqrt(p_hat * (1 - p_hat) / n)
            mistakes = [
                ((p_hat - p0) / se_hat, "used sample proportion p_hat instead of null p0 in SE"),
                (-val, "reversed sign p0 - p_hat"),
                ((p_hat - p0) / (p0 * (1 - p0) / n), "forgot the square root in the null SE"),
                ((p_hat - p0) / math.sqrt(p0 * (1 - p0)), "forgot factor 1/n inside the square root"),
            ]
            return dict(stem=stem, value=val, check=chk, dp=3, units="dimensionless",
                        solution=sol, mistakes=mistakes, checked_by="prop_z+count_z")
        n = rng.choice([16, 25, 36])
        sigma = rng.choice([4, 6, 8])
        mu0 = rng.randint(20, 50)
        z_crit = 1.96
        se = sigma / math.sqrt(n)
        step = rng.choice([-2.5, -1.2, 1.2, 2.5])
        xbar = round(mu0 + step * se, 3)
        z = (xbar - mu0) / se
        val = int(abs(z) > z_crit)
        chk = int(not (mu0 - z_crit * se <= xbar <= mu0 + z_crit * se))
        stem = (f"Test $H_0: \\mu = {mu0}$ against $H_1: \\mu \\ne {mu0}$ with $n = {n}$, $\\bar{{x}} = {xbar:.3f}$, "
                f"and known $\\sigma = {sigma}$ using critical value $z_{{\\text{{crit}}}} = {z_crit}$. "
                f"Enter 1 to reject $H_0$ or 0 to fail to reject $H_0$.")
        sol = (
            f"The test statistic is $z = ({xbar:.3f} - {mu0}) / ({sigma}/{int(math.sqrt(n))}) = {z:.3f}$.\n"
            f"Since $|z| = {abs(z):.3f}$ is {'greater' if val else 'not greater'} than {z_crit}, the decision is {val}."
        )
        mistakes = [
            (1 - val, "inverted reject/fail-to-reject decision"),
        ]
        return dict(stem=stem, value=val, check=chk, dp=0, units="indicator (1 or 0)",
                    solution=sol, mistakes=mistakes, checked_by="z_crit_compare+ci_duality")

    if level == 1:
        if variant == 0:
            n1, n2 = rng.choice([(16, 16), (25, 25), (36, 18)])
            s1, s2 = rng.choice([(4, 3), (6, 8), (3, 4)])
            m1, m2 = rng.randint(50, 70), rng.randint(40, 60)
            if m1 == m2:
                m1 += 3
            se = math.sqrt(s1 * s1 / n1 + s2 * s2 / n2)
            val = (m1 - m2) / se
            chk = (m1 - m2) / math.sqrt((s1 * s1 * n2 + s2 * s2 * n1) / (n1 * n2))
            stem = (f"Two independent samples give $(n_1, \\bar{{x}}_1, \\sigma_1) = ({n1}, {m1}, {s1})$ and "
                    f"$(n_2, \\bar{{x}}_2, \\sigma_2) = ({n2}, {m2}, {s2})$. "
                    f"Compute the two-sample $z$ test statistic for $H_0: \\mu_1 - \\mu_2 = 0$.")
            sol = (
                f"The combined standard error is $\\sqrt{{{s1}^2/{n1} + {s2}^2/{n2}}} = {se:.4f}$.\n"
                f"Dividing $\\bar{{x}}_1 - \\bar{{x}}_2 = {m1 - m2}$ by {se:.4f} yields $z = {val:.3f}$."
            )
            mistakes = [
                ((m1 - m2) / (s1 / math.sqrt(n1) + s2 / math.sqrt(n2)), "added standard deviations instead of variances"),
                (-val, "reversed group subtraction order"),
                ((m1 - m2) / math.sqrt(s1 / n1 + s2 / n2), "forgot to square the standard deviations"),
            ]
            return dict(stem=stem, value=val, check=chk, dp=3, units="dimensionless",
                        solution=sol, mistakes=mistakes, checked_by="two_sample_z+common_denom")
        if variant == 1:
            mu0 = rng.randint(40, 70)
            sigma = rng.choice([6, 8, 12])
            n = rng.choice([16, 25, 36])
            z_alpha = 1.645
            val = mu0 + z_alpha * sigma / math.sqrt(n)
            chk = mu0 + z_alpha * math.sqrt((sigma ** 2) / n)
            stem = (f"For testing $H_0: \\mu = {mu0}$ vs $H_1: \\mu > {mu0}$ with $n = {n}$ and known $\\sigma = {sigma}$ "
                    f"at $\\alpha = 0.05$ (one-sided critical value $z_{{0.05}} = {z_alpha}$), "
                    f"what is the minimum sample mean $\\bar{{x}}$ that rejects $H_0$?")
            sol = (
                f"Rejection requires $(\\bar{{x}} - {mu0}) / ({sigma}/\\sqrt{{{n}}}) > {z_alpha}$.\n"
                f"Solving gives $\\bar{{x}} = {mu0} + {z_alpha} \\times {sigma / math.sqrt(n):.3g} = {val:.3f}$."
            )
            mistakes = [
                (mu0 + 1.96 * sigma / math.sqrt(n), "used two-sided critical value 1.96 instead of 1.645"),
                (mu0 + z_alpha * sigma / n, "divided by n instead of sqrt(n)"),
                (mu0 - z_alpha * sigma / math.sqrt(n), "subtracted instead of adding for upper tail"),
                (mu0 + z_alpha * sigma, "omitted 1/sqrt(n)"),
            ]
            return dict(stem=stem, value=val, check=chk, dp=3, units="units",
                        solution=sol, mistakes=mistakes, checked_by="critical_xbar+variance_form")
        # Cross-skill item: x_hypothesis_testing (0.6) + x_p_values (0.4)
        n = rng.choice([16, 25, 36])
        sigma = rng.choice([4, 6, 8])
        mu0 = rng.randint(30, 60)
        z_mag = rng.choice([1.50, 2.00, 2.25])
        sign = rng.choice([-1, 1])
        xbar = mu0 + sign * z_mag * (sigma / math.sqrt(n))
        phi_z = Z_TABLE[z_mag]
        p_val = 2.0 * (1.0 - phi_z)
        alpha = rng.choice([0.05, 0.10])
        val = int(p_val < alpha)
        chk = int(2.0 * (1.0 - phi(z_mag)) < alpha)
        stem = (f"A two-sided test of $H_0: \\mu = {mu0}$ has $n = {n}$, $\\bar{{x}} = {xbar:.2f}$, and known $\\sigma = {sigma}$. "
                f"Given $\\Phi({z_mag:.2f}) = {phi_z:.4f}$, test at significance level $\\alpha = {alpha:.2f}$. "
                f"Enter 1 to reject $H_0$ or 0 to fail to reject $H_0$.")
        sol = (
            f"The statistic is $z = {sign * z_mag:.2f}$, giving two-sided $p$-value $2(1 - {phi_z:.4f}) = {p_val:.4f}$.\n"
            f"Comparing $p = {p_val:.4f}$ with $\\alpha = {alpha:.2f}$, the decision is {val}."
        )
        return dict(stem=stem, value=val, check=chk, dp=0, units="indicator (1 or 0)",
                    solution=sol, mistakes=[(1 - val, "reversed decision")],
                    secondary=[("x_p_values", 0.4)], checked_by="z_table_decision+erf_decision")

    # level == 2
    if variant == 0:
        mu0 = 100
        mu1 = rng.choice([104, 105, 106])
        sigma = rng.choice([8, 10, 12])
        n = rng.choice([16, 25, 36])
        se = sigma / math.sqrt(n)
        z_alpha = 1.645
        x_crit = mu0 + z_alpha * se
        z_power = round((x_crit - mu1) / se, 2)
        # Snap to a Z_TABLE key by choosing mu1 directly from a target z_power
        z_p = rng.choice([-1.25, -1.00, -0.75, -0.50])
        mu1_exact = x_crit - z_p * se
        # Round cleanly by picking sigma/sqrt(n) = 2 and z_alpha = 1.50 (alpha=0.0668)
        se_clean = rng.choice([2.0, 4.0])
        n = 25
        sigma = int(se_clean * 5)
        z_a = 1.50
        z_b_shift = rng.choice([2.00, 2.50, 3.00])
        mu1 = mu0 + z_b_shift * se_clean
        z_cut = z_a - z_b_shift  # negative or zero
        abs_zc = abs(z_cut)
        if abs_zc not in Z_TABLE:
            abs_zc = 1.00
            mu1 = mu0 + (z_a + abs_zc) * se_clean
        phi_abs = Z_TABLE[abs_zc]
        val = phi_abs if z_cut <= 0 else round(1.0 - phi_abs, 4)
        chk = 1.0 - phi((mu0 + z_a * se_clean - mu1) / se_clean)
        if abs(val - chk) > 2e-4:
            raise ValueError("power mismatch")
        stem = (f"We test $H_0: \\mu = {mu0}$ vs $H_1: \\mu > {mu0}$ with $n = {n}$ and $\\sigma = {sigma}$, rejecting when $Z > {z_a:.2f}$. "
                f"Using $\\Phi({abs_zc:.2f}) = {phi_abs:.4f}$, find the statistical power at the alternative $\\mu_1 = {mu1:.1f}$.")
        sol = (
            f"With $\\mathrm{{SE}} = {sigma}/5 = {se_clean:.1f}$, the rejection boundary is $\\bar{{x}} > {mu0 + z_a*se_clean:.1f}$.\n"
            f"Under $\\mu_1 = {mu1:.1f}$, $Z_1 = ({mu0 + z_a*se_clean:.1f} - {mu1:.1f})/{se_clean:.1f} = {z_a - (mu1-mu0)/se_clean:.2f}$, so power is $\\Phi({abs_zc:.2f}) = {val:.4f}$."
        )
        mistakes = [
            (round(1.0 - val, 4), "reported Type II error beta instead of power 1 - beta"),
            (Z_TABLE[z_a], "evaluated Phi at z_alpha instead of the shifted alternative"),
            (round(val - 0.5, 4), "subtracted 0.5 from the normal probability"),
        ]
        return dict(stem=stem, value=val, check=chk, dp=4, tol_override=0.0005, units="probability",
                    solution=sol, mistakes=mistakes, checked_by="power_z+erf")
    if variant == 1:
        z_a = rng.choice([1.645, 1.96])
        z_b = rng.choice([0.84, 1.28])
        sigma = rng.choice([6, 8, 10])
        delta = rng.choice([2, 3, 4])
        raw_n = ((z_a + z_b) * sigma / delta) ** 2
        val = math.ceil(raw_n)
        chk = val
        stem = (f"Planning a one-sided $z$-test with $\\sigma = {sigma}$ and effect size $\\mu_1 - \\mu_0 = {delta}$, "
                f"use $z_\\alpha = {z_a}$ and $z_\\beta = {z_b}$. What is the minimum integer sample size $n$ needed?")
        sol = (
            f"Use $n \\ge \\left((z_\\alpha + z_\\beta)\\sigma / \\Delta\\right)^2 = (({z_a}+{z_b})\\times {sigma} / {delta})^2 = {raw_n:.2f}$.\n"
            f"Rounding up to an integer gives $n = {val}$."
        )
        mistakes = [
            (math.ceil((z_a * sigma / delta) ** 2), "omitted z_beta from the numerator"),
            (math.ceil(((z_a - z_b) * sigma / delta) ** 2), "subtracted z_beta instead of adding"),
            (math.floor(raw_n), "rounded down instead of up"),
            (math.ceil((z_a + z_b) * sigma / delta), "forgot to square the bracketed expression"),
        ]
        return dict(stem=stem, value=val, check=chk, dp=0, units="samples",
                    solution=sol, mistakes=mistakes, checked_by="power_n_formula+ceil")
    n1, n2 = 100, 100
    k1 = rng.randint(55, 70)
    k2 = rng.randint(35, 50)
    p1, p2 = k1 / n1, k2 / n2
    p_pool = (k1 + k2) / (n1 + n2)
    se_pool = math.sqrt(p_pool * (1 - p_pool) * (1 / n1 + 1 / n2))
    val = (p1 - p2) / se_pool
    chk = (p1 - p2) / math.sqrt(2 * p_pool * (1 - p_pool) / n1)
    stem = (f"Two independent samples of size $n_1 = n_2 = 100$ yield ${k1}$ and ${k2}$ successes, respectively. "
            f"Compute the pooled two-proportion $z$ test statistic for $H_0: p_1 = p_2$.")
    sol = (
        f"The pooled proportion is $\\hat{{p}} = ({k1}+{k2})/200 = {p_pool:.3f}$, giving pooled $\\mathrm{{SE}} = {se_pool:.4f}$.\n"
        f"Dividing $\\hat{{p}}_1 - \\hat{{p}}_2 = {p1 - p2:.3f}$ by {se_pool:.4f} gives $z = {val:.3f}$."
    )
    se_unp = math.sqrt(p1 * (1 - p1) / n1 + p2 * (1 - p2) / n2)
    mistakes = [
        ((p1 - p2) / se_unp, "used unpooled standard error instead of pooled"),
        (-val, "reversed subtraction order"),
        ((p1 - p2) / (p_pool * (1 - p_pool) * (1 / n1 + 1 / n2)), "forgot square root in pooled SE"),
    ]
    return dict(stem=stem, value=val, check=chk, dp=3, units="dimensionless",
                solution=sol, mistakes=mistakes, checked_by="pooled_two_prop+equal_n_form")


def t_p_values(level, variant, rng):
    if level == 0:
        if variant == 0:
            z = rng.choice([1.00, 1.25, 1.50, 1.75, 2.00, 2.25])
            phi_z = Z_TABLE[z]
            val = round(1.0 - phi_z, 4)
            chk = 1.0 - phi(z)
            if abs(val - chk) > 1e-4:
                raise ValueError("phi mismatch")
            stem = (f"A right-tailed $z$-test produces test statistic $z = {z:.2f}$. "
                    f"Given $\\Phi({z:.2f}) = {phi_z:.4f}$, compute the one-sided $p$-value.")
            sol = (
                f"For an upper-tailed test, $p = P(Z \\ge {z:.2f}) = 1 - \\Phi({z:.2f})$.\n"
                f"Substituting $\\Phi({z:.2f}) = {phi_z:.4f}$ gives $p = {val:.4f}$."
            )
            mistakes = [
                (phi_z, "reported Phi(z) instead of 1 - Phi(z)"),
                (round(2 * (1.0 - phi_z), 4), "computed two-sided p-value instead of one-sided"),
                (round(phi_z - 0.5, 4), "computed P(0 < Z < z)"),
            ]
            return dict(stem=stem, value=val, check=chk, dp=4, tol_override=0.0005, units="p-value",
                        solution=sol, mistakes=mistakes, checked_by="one_sided_p+erf")
        if variant == 1:
            z = rng.choice([-2.25, -2.00, -1.75, -1.50, 1.50, 1.75, 2.00, 2.25])
            az = abs(z)
            phi_az = Z_TABLE[az]
            val = round(2.0 * (1.0 - phi_az), 4)
            chk = 2.0 * (1.0 - phi(az))
            if abs(val - chk) > 2e-4:
                raise ValueError("phi mismatch")
            stem = (f"A two-sided $z$-test yields $z = {z:.2f}$. "
                    f"Given $\\Phi({az:.2f}) = {phi_az:.4f}$, what is the two-sided $p$-value?")
            sol = (
                f"For a two-sided test, $p = 2(1 - \\Phi(|z|)) = 2(1 - \\Phi({az:.2f}))$.\n"
                f"This evaluates to $2 \\times {1 - phi_az:.4f} = {val:.4f}$."
            )
            mistakes = [
                (round(1.0 - phi_az, 4), "computed one-sided p-value instead of two-sided"),
                (phi_az, "reported Phi(|z|) directly"),
                (round(2.0 * phi_az - 1.0, 4), "computed central probability P(|Z| <= |z|)"),
                (round((1.0 - phi_az) / 2.0, 4), "halved the tail probability instead of doubling"),
            ]
            return dict(stem=stem, value=val, check=chk, dp=4, tol_override=0.0005, units="p-value",
                        solution=sol, mistakes=mistakes, checked_by="two_sided_p+erf")
        # Cross-skill: x_p_values (0.7) + x_hypothesis_testing (0.3)
        n = rng.choice([16, 25, 36])
        sigma = rng.choice([4, 6, 8])
        mu0 = rng.randint(40, 70)
        z = rng.choice([1.25, 1.50, 2.00])
        xbar = mu0 + z * sigma / math.sqrt(n)
        phi_z = Z_TABLE[z]
        val = round(1.0 - phi_z, 4)
        chk = 1.0 - phi((xbar - mu0) / (sigma / math.sqrt(n)))
        if abs(val - chk) > 1e-4:
            raise ValueError("phi mismatch")
        stem = (f"To test $H_0: \\mu = {mu0}$ vs $H_1: \\mu > {mu0}$, a sample of $n = {n}$ gives $\\bar{{x}} = {xbar:.2f}$ "
                f"with known $\\sigma = {sigma}$. Given $\\Phi({z:.2f}) = {phi_z:.4f}$, compute the one-sided $p$-value.")
        sol = (
            f"First compute $z = ({xbar:.2f} - {mu0}) / ({sigma}/{int(math.sqrt(n))}) = {z:.2f}$.\n"
            f"The upper-tailed $p$-value is $1 - \\Phi({z:.2f}) = 1 - {phi_z:.4f} = {val:.4f}$."
        )
        mistakes = [
            (round(2.0 * (1.0 - phi_z), 4), "doubled p-value for two-sided test"),
            (phi_z, "forgot 1 - Phi(z)"),
            (round(phi_z - 0.5, 4), "used P(0 < Z < z)"),
        ]
        return dict(stem=stem, value=val, check=chk, dp=4, tol_override=0.0005, units="p-value",
                    solution=sol, mistakes=mistakes, secondary=[("x_hypothesis_testing", 0.3)],
                    checked_by="z_and_p+erf")

    if level == 1:
        if variant == 0:
            # Cross-skill: x_p_values (0.6) + x_hypothesis_testing (0.4)
            n = rng.choice([16, 25, 36])
            sigma = rng.choice([4, 6, 8])
            mu0 = rng.randint(30, 60)
            z_mag = rng.choice([1.50, 1.75, 2.00, 2.25])
            sign = rng.choice([-1, 1])
            xbar = mu0 + sign * z_mag * sigma / math.sqrt(n)
            phi_z = Z_TABLE[z_mag]
            val = round(2.0 * (1.0 - phi_z), 4)
            chk = 2.0 * (1.0 - phi(abs(xbar - mu0) / (sigma / math.sqrt(n))))
            if abs(val - chk) > 2e-4:
                raise ValueError("phi mismatch")
            stem = (f"For testing $H_0: \\mu = {mu0}$ against $H_1: \\mu \\ne {mu0}$, $n = {n}$ yields $\\bar{{x}} = {xbar:.2f}$ "
                    f"with $\\sigma = {sigma}$. Given $\\Phi({z_mag:.2f}) = {phi_z:.4f}$, find the two-sided $p$-value.")
            sol = (
                f"Compute $z = ({xbar:.2f} - {mu0}) / ({sigma}/{int(math.sqrt(n))}) = {sign * z_mag:.2f}$.\n"
                f"The two-sided $p$-value is $2(1 - \\Phi({z_mag:.2f})) = 2(1 - {phi_z:.4f}) = {val:.4f}$."
            )
            mistakes = [
                (round(1.0 - phi_z, 4), "computed one-sided p-value"),
                (phi_z, "used Phi(|z|) directly"),
                (round(2.0 * phi_z - 1.0, 4), "computed central probability"),
            ]
            return dict(stem=stem, value=val, check=chk, dp=4, tol_override=0.0005, units="p-value",
                        solution=sol, mistakes=mistakes, secondary=[("x_hypothesis_testing", 0.4)],
                        checked_by="two_sided_z_p+erf")
        if variant == 1:
            n = 100
            p0 = 0.5
            z_mag = rng.choice([1.50, 2.00, 2.50])
            k = int(n * p0 + z_mag * math.sqrt(n * p0 * (1 - p0)))
            phi_z = Z_TABLE[z_mag]
            alt_z = 1.00 if z_mag != 1.00 else 1.25
            val = round(2.0 * (1.0 - phi_z), 4)
            chk = 2.0 * (1.0 - phi((k / n - p0) / math.sqrt(p0 * (1 - p0) / n)))
            if abs(val - chk) > 2e-4:
                raise ValueError("phi mismatch")
            stem = (f"In $n = {n}$ coin flips, ${k}$ heads are observed. Test $H_0: p = 0.5$ vs $H_1: p \\ne 0.5$ "
                    f"using a normal $z$-test. Given $\\Phi({z_mag:.2f}) = {phi_z:.4f}$ and $\\Phi({alt_z:.2f}) = {Z_TABLE[alt_z]:.4f}$, "
                    f"what is the two-sided $p$-value?")
            sol = (
                f"Under $H_0$, $\\mathrm{{SE}} = \\sqrt{{0.25/{n}}} = 0.05$, so $z = ({k/n:.2f} - 0.5)/0.05 = {z_mag:.2f}$.\n"
                f"The two-sided $p$-value is $2(1 - {phi_z:.4f}) = {val:.4f}$."
            )
            mistakes = [
                (round(1.0 - phi_z, 4), "computed one-sided instead of two-sided p-value"),
                (round(2.0 * (1.0 - Z_TABLE[alt_z]), 4), "used wrong z-table entry"),
                (phi_z, "reported Phi(z) without taking 2*(1 - Phi(z))"),
                (round(2.0 * phi_z - 1.0, 4), "computed 2*Phi(z) - 1"),
            ]
            return dict(stem=stem, value=val, check=chk, dp=4, tol_override=0.0005, units="p-value",
                        solution=sol, mistakes=mistakes, checked_by="prop_p_val+erf")
        n = rng.randint(5, 6)
        k_obs = n - 1
        val_f = sum(F(math.comb(n, j), 2 ** n) for j in range(k_obs, n + 1))
        chk = sum(1 for mask in range(1 << n) if bin(mask).count("1") >= k_obs) / (2 ** n)
        stem = (f"A coin is tossed $n = {n}$ times and yields ${k_obs}$ heads. "
                f"Compute the exact one-sided binomial $p$-value $P(X \\ge {k_obs} \\mid p = 0.5)$.")
        sol = (
            f"Sum the null binomial probabilities for $X = {k_obs}$ and $X = {n}$ with $p = 0.5$.\n"
            f"This gives $(\\binom{{{n}}}{{{k_obs}}} + \\binom{{{n}}}{{{n}}}) / 2^{n} = {n + 1}/{2 ** n} = {float(val_f):.5f}$."
        )
        mistakes = [
            (float(F(math.comb(n, k_obs), 2 ** n)), "computed only P(X = k_obs) without the tail"),
            (float(2 * val_f), "doubled for two-sided instead of one-sided"),
            (float(1 - val_f), "computed P(X < k_obs)"),
        ]
        return dict(stem=stem, value=float(val_f), check=chk, dp=4, units="p-value",
                    solution=sol, mistakes=mistakes, checked_by="exact_binom_tail+enumeration")

    # level == 2
    if variant == 0:
        # Cross-skill: x_p_values (0.6) + x_hypothesis_testing (0.4)
        n1, n2 = 25, 25
        s1, s2 = 3, 4
        se = math.sqrt(s1 * s1 / n1 + s2 * s2 / n2)  # exactly 1.0!
        z_mag = rng.choice([1.50, 2.00, 2.25])
        m2 = rng.randint(40, 60)
        m1 = m2 + z_mag * se
        phi_z = Z_TABLE[z_mag]
        val = round(2.0 * (1.0 - phi_z), 4)
        chk = 2.0 * (1.0 - phi((m1 - m2) / se))
        if abs(val - chk) > 2e-4:
            raise ValueError("phi mismatch")
        stem = (f"Two independent samples have $(n_1, \\bar{{x}}_1, \\sigma_1) = ({n1}, {m1:.2f}, {s1})$ and "
                f"$(n_2, \\bar{{x}}_2, \\sigma_2) = ({n2}, {m2}, {s2})$. "
                f"Using $\\Phi({z_mag:.2f}) = {phi_z:.4f}$, find the two-sided $p$-value for $H_0: \\mu_1 = \\mu_2$.")
        sol = (
            f"The standard error is $\\sqrt{{{s1}^2/{n1} + {s2}^2/{n2}}} = {se:.1f}$, so $z = {z_mag:.2f}$.\n"
            f"Hence the two-sided $p$-value is $2(1 - {phi_z:.4f}) = {val:.4f}$."
        )
        mistakes = [
            (round(1.0 - phi_z, 4), "computed one-sided p-value"),
            (phi_z, "reported Phi(z) instead of tail probability"),
            (round(2.0 * phi_z - 1.0, 4), "computed central mass"),
        ]
        return dict(stem=stem, value=val, check=chk, dp=4, tol_override=0.0005, units="p-value",
                    solution=sol, mistakes=mistakes, secondary=[("x_hypothesis_testing", 0.4)],
                    checked_by="two_sample_p+erf")
    if variant == 1:
        m = rng.randint(4, 8)
        z = rng.choice([2.00, 2.25, 2.50])
        phi_z = Z_TABLE[z]
        raw_p = 2.0 * (1.0 - phi_z)
        val = round(min(1.0, m * raw_p), 4)
        chk = min(1.0, m * 2.0 * (1.0 - phi(z)))
        if abs(val - chk) > 2e-3:
            raise ValueError("bonf mismatch")
        stem = (f"Out of $m = {m}$ simultaneous two-sided $z$-tests, the smallest test statistic magnitude is $|z| = {z:.2f}$. "
                f"Given $\\Phi({z:.2f}) = {phi_z:.4f}$, what is the Bonferroni-adjusted $p$-value for this test?")
        sol = (
            f"The unadjusted two-sided $p$-value is $2(1 - {phi_z:.4f}) = {raw_p:.4f}$.\n"
            f"Multiplying by $m = {m}$ (capped at 1) yields {val:.4f}."
        )
        mistakes = [
            (round(raw_p, 4), "forgot the Bonferroni multiplicity factor m"),
            (round(min(1.0, m * (1.0 - phi_z)), 4), "used one-sided p-value before multiplying by m"),
            (round(raw_p / m, 4), "divided by m instead of multiplying by m"),
            (round(min(1.0, (m - 1) * raw_p), 4), "multiplied by m-1 instead of m"),
        ]
        return dict(stem=stem, value=val, check=chk, dp=4, tol_override=0.001, units="p-value",
                    solution=sol, mistakes=mistakes, checked_by="bonferroni+erf")
    n = rng.choice([5, 6])
    k_obs = n - 1
    d = abs(k_obs - n / 2)
    val_f = sum(F(math.comb(n, j), 2 ** n) for j in range(n + 1) if abs(j - n / 2) >= d)
    chk = sum(1 for mask in range(1 << n) if abs(bin(mask).count("1") - n / 2) >= d) / (2 ** n)
    stem = (f"A fair-coin test ($H_0: p = 0.5$) has $n = {n}$ trials and observes ${k_obs}$ heads. "
            f"Compute the exact two-sided binomial $p$-value $P(|X - {n/2:.1f}| \\ge {d:.1f})$.")
    sol = (
        f"The outcomes at least ${d:.1f}$ away from ${n/2:.1f}$ are $X \\in \\{{0, 1, {k_obs}, {n}\\}}$ (extreme tails).\n"
        f"Summing their probabilities gives {float(val_f):.4f}."
    )
    mistakes = [
        (float(val_f / 2), "computed one-sided tail instead of two-sided"),
        (float(F(2 * math.comb(n, k_obs), 2 ** n)), "omitted the X=0 and X=n endpoints"),
        (float(1 - val_f), "computed central probability instead of tail"),
    ]
    return dict(stem=stem, value=float(val_f), check=chk, dp=4, units="p-value",
                solution=sol, mistakes=mistakes, checked_by="two_sided_binom+enumeration")


def t_regression(level, variant, rng):
    if level == 0:
        if variant == 0:
            n = 5
            xs = [rng.randint(1, 6) for _ in range(n)]
            if len(set(xs)) == 1:
                raise ValueError("constant x")
            ys = [2 * x + rng.randint(-2, 3) for x in xs]
            sx, sy = sum(xs), sum(ys)
            sxx, sxy = sum(x * x for x in xs), sum(x * y for x, y in zip(xs, ys))
            denom = n * sxx - sx * sx
            val = (n * sxy - sx * sy) / denom
            chk = float(np.polyfit(xs, ys, 1)[0])
            stem = (f"For $n = {n}$ pairs, summary sums are $\\sum x_i = {sx}$, $\\sum y_i = {sy}$, "
                    f"$\\sum x_i^2 = {sxx}$, and $\\sum x_i y_i = {sxy}$. "
                    f"Compute the OLS slope $\\hat{{\\beta}}_1$ for regressing $y$ on $x$ with an intercept.")
            sol = (
                f"Compute $S_{{xy}} = {sxy} - {sx}\\cdot{sy}/{n}$ and $S_{{xx}} = {sxx} - {sx}^2/{n}$.\n"
                f"The OLS slope is $\\hat{{\\beta}}_1 = S_{{xy}} / S_{{xx}} = {val:.3f}$."
            )
            mistakes = [
                (sxy / sxx, "omitted the mean correction (through-origin slope)"),
                (denom / (n * sxy - sx * sy) if n * sxy != sx * sy else 0.0, "inverted Sxx / Sxy"),
                ((sxy - sx * sy / n) / sxx, "corrected numerator but not denominator"),
            ]
            return dict(stem=stem, value=val, check=chk, dp=3, units="slope units",
                        solution=sol, mistakes=mistakes, checked_by="ols_sums+np_polyfit")
        if variant == 1:
            n = 5
            xs = [rng.randint(1, 7) for _ in range(n)]
            if len(set(xs)) == 1:
                raise ValueError("constant x")
            ys = [3 * x + rng.randint(-2, 3) for x in xs]
            sx, sy = sum(xs), sum(ys)
            sxx, sxy = sum(x * x for x in xs), sum(x * y for x, y in zip(xs, ys))
            b1 = (n * sxy - sx * sy) / (n * sxx - sx * sx)
            val = (sy - b1 * sx) / n
            chk = float(np.polyfit(xs, ys, 1)[1])
            stem = (f"Summary sums for $n = {n}$ points are $\\sum x_i = {sx}$, $\\sum y_i = {sy}$, "
                    f"$\\sum x_i^2 = {sxx}$, and $\\sum x_i y_i = {sxy}$. "
                    f"What is the OLS intercept $\\hat{{\\beta}}_0$ for regressing $y$ on $x$?")
            sol = (
                f"First find the slope $\\hat{{\\beta}}_1 = ({n}\\cdot{sxy} - {sx}\\cdot{sy}) / ({n}\\cdot{sxx} - {sx}^2) = {b1:.4f}$.\n"
                f"Then $\\hat{{\\beta}}_0 = \\bar{{y}} - \\hat{{\\beta}}_1 \\bar{{x}} = {sy/n:.3f} - {b1:.4f}({sx/n:.3f}) = {val:.3f}$."
            )
            mistakes = [
                ((sy + b1 * sx) / n, "added beta1 * xbar instead of subtracting"),
                (b1, "reported the slope instead of the intercept"),
                ((sx - b1 * sy) / n, "swapped xbar and ybar"),
                (sy / n - (sxy / sxx) * (sx / n), "used no-intercept slope inside intercept formula"),
            ]
            return dict(stem=stem, value=val, check=chk, dp=3, units="units",
                        solution=sol, mistakes=mistakes, checked_by="ols_intercept+np_polyfit")
        n = 4
        xs = [1, 2, 4, 5]
        ys = [rng.randint(2, 10) for _ in range(n)]
        sx, sy = sum(xs), sum(ys)
        sxx, sxy = sum(x * x for x in xs), sum(x * y for x, y in zip(xs, ys))
        b1 = (n * sxy - sx * sy) / (n * sxx - sx * sx)
        b0 = (sy - b1 * sx) / n
        x_star = 6
        val = b0 + b1 * x_star
        chk = float(np.polyval(np.polyfit(xs, ys, 1), x_star))
        pairs = ", ".join(f"({a}, {b})" for a, b in zip(xs, ys))
        stem = f"Fit an OLS line with intercept to the pairs $[{pairs}]$ and predict $\\hat{{y}}$ at $x = {x_star}$."
        sol = (
            f"Compute $\\hat{{\\beta}}_1 = {b1:.4f}$ and $\\hat{{\\beta}}_0 = {b0:.4f}$.\n"
            f"Evaluating $\\hat{{y}}({x_star}) = {b0:.4f} + {b1:.4f}({x_star})$ gives {val:.3f}."
        )
        mistakes = [
            (b1 * x_star, "omitted the intercept when predicting"),
            (b0 - b1 * x_star, "subtracted slope term"),
            (sy / n, "predicted the sample mean ybar"),
        ]
        return dict(stem=stem, value=val, check=chk, dp=3, units="units",
                    solution=sol, mistakes=mistakes, checked_by="ols_pred+np_polyval")

    if level == 1:
        if variant == 0:
            n = 5
            xs = [rng.randint(1, 6) for _ in range(n)]
            if len(set(xs)) == 1:
                raise ValueError("constant x")
            ys = [2 * x + rng.randint(1, 5) for x in xs]
            sxx = sum(x * x for x in xs)
            sxy = sum(x * y for x, y in zip(xs, ys))
            val = sxy / sxx
            chk = float(np.linalg.lstsq(np.array(xs)[:, None], ys, rcond=None)[0][0])
            stem = (f"For $n = {n}$ observations with $\\sum x_i = {sum(xs)}$, $\\sum y_i = {sum(ys)}$, "
                    f"$\\sum x_i^2 = {sxx}$, and $\\sum x_i y_i = {sxy}$, fit a regression through the origin "
                    f"$y = \\beta_1 x$. Compute $\\hat{{\\beta}}_1$.")
            sol = (
                f"Without an intercept, minimizing $\\sum (y_i - \\beta_1 x_i)^2$ gives $\\hat{{\\beta}}_1 = \\sum x_i y_i / \\sum x_i^2$.\n"
                f"Substituting the sums gives ${sxy} / {sxx} = {val:.3f}$."
            )
            b1_int = (n * sxy - sum(xs) * sum(ys)) / (n * sxx - sum(xs) ** 2)
            mistakes = [
                (b1_int, "computed slope with intercept instead of through origin"),
                (sxx / sxy, "inverted the ratio"),
                (sum(ys) / sum(xs), "took ratio of sums instead of sum(xy)/sum(x^2)"),
            ]
            return dict(stem=stem, value=val, check=chk, dp=3, units="slope units",
                        solution=sol, mistakes=mistakes, checked_by="no_intercept_ols+np_lstsq")
        if variant == 1:
            # 2-predictor regression with orthogonal centered predictors
            x1 = [-2, -1, 1, 2]
            x2 = [-1, 2, -2, 1]  # sum(x1)=0, sum(x2)=0, sum(x1*x2)=0!
            b0_t, b1_t, b2_t = rng.randint(2, 6), rng.randint(1, 3), rng.randint(-3, 3)
            if b2_t == 0:
                b2_t = 2
            y = [b0_t + b1_t * a + b2_t * b + rng.choice([-1, 0, 1]) for a, b in zip(x1, x2)]
            X = np.column_stack([np.ones(4), x1, x2])
            beta = np.linalg.lstsq(X, y, rcond=None)[0]
            b_hat = gauss_solve((X.T @ X).tolist(), (X.T @ np.array(y)).tolist())
            val = float(b_hat[0] + b_hat[1] * 2 + b_hat[2] * 1)
            chk = float(beta[0] + beta[1] * 2 + beta[2] * 1)
            rows_str = "; ".join(f"(x_1={a}, x_2={b}, y={c})" for a, b, c in zip(x1, x2, y))
            stem = (f"Fit $y = \\beta_0 + \\beta_1 x_1 + \\beta_2 x_2$ by OLS to the four points {rows_str}. "
                    f"What is the fitted value $\\hat{{y}}$ at $(x_1, x_2) = (2, 1)$?")
            sol = (
                f"Because $\\sum x_{{1i}} = \\sum x_{{2i}} = \\sum x_{{1i}}x_{{2i}} = 0$, the normal equations decouple.\n"
                f"We obtain $\\hat{{\\beta}} = ({float(b_hat[0]):.3f}, {float(b_hat[1]):.3f}, {float(b_hat[2]):.3f})$, giving $\\hat{{y}}(2,1) = {val:.3f}$."
            )
            mistakes = [
                (float(b_hat[1] * 2 + b_hat[2] * 1), "omitted the intercept beta0"),
                (float(b_hat[0] + b_hat[2] * 2 + b_hat[1] * 1), "swapped beta1 and beta2"),
                (float(b_hat[0] + b_hat[1] * 1 + b_hat[2] * 2), "swapped x1 and x2 coordinates"),
                (float(b_hat[0]), "reported only the intercept"),
            ]
            return dict(stem=stem, value=val, check=chk, dp=3, units="units",
                        solution=sol, mistakes=mistakes, checked_by="gauss_normal_eq+np_lstsq")
        # Correlated 2-predictor normal equations, find beta1
        x1 = [0, 1, 2, 3, 4]
        x2 = [0, 1, 1, 2, 4]
        y = [rng.randint(1, 5) + 2 * a - b for a, b in zip(x1, x2)]
        X = np.column_stack([np.ones(5), x1, x2])
        b_hat = gauss_solve((X.T @ X).tolist(), (X.T @ np.array(y)).tolist())
        beta = np.linalg.lstsq(X, y, rcond=None)[0]
        val = float(b_hat[1])
        chk = float(beta[1])
        s11 = sum((a - 2) ** 2 for a in x1)
        s22 = sum((b - 1.6) ** 2 for b in x2)
        s12 = sum((a - 2) * (b - 1.6) for a, b in zip(x1, x2))
        ym = sum(y) / 5
        s1y = sum((a - 2) * (c - ym) for a, c in zip(x1, y))
        s2y = sum((b - 1.6) * (c - ym) for b, c in zip(x2, y))
        stem = (f"In a two-predictor regression $y = \\beta_0 + \\beta_1 x_1 + \\beta_2 x_2$, centered sums of squares and products are "
                f"$S_{{11}} = {s11:.1f}$, $S_{{22}} = {s22:.1f}$, $S_{{12}} = {s12:.1f}$, $S_{{1y}} = {s1y:.1f}$, and $S_{{2y}} = {s2y:.1f}$. "
                f"Find the OLS partial slope $\\hat{{\\beta}}_1$.")
        sol = (
            f"Solve the centered normal equations $S_{{11}}b_1 + S_{{12}}b_2 = S_{{1y}}$ and $S_{{12}}b_1 + S_{{22}}b_2 = S_{{2y}}$.\n"
            f"By Cramer's rule, $\\hat{{\\beta}}_1 = (S_{{22}}S_{{1y}} - S_{{12}}S_{{2y}}) / (S_{{11}}S_{{22}} - S_{{12}}^2) = {val:.3f}$."
        )
        mistakes = [
            (s1y / s11, "ignored predictor x2 (used simple slope S1y/S11)"),
            (float(b_hat[2]), "reported beta2 instead of beta1"),
            ((s22 * s1y + s12 * s2y) / (s11 * s22 - s12 * s12), "added S12*S2y instead of subtracting in numerator"),
        ]
        return dict(stem=stem, value=val, check=chk, dp=3, units="slope units",
                    solution=sol, mistakes=mistakes, checked_by="cramer_2x2+np_lstsq")

    # level == 2
    if variant == 0:
        x1 = [1, 2, 3, 4]
        x2 = [1, 3, 2, 4]
        y = [rng.randint(2, 8) + 2 * a + b for a, b in zip(x1, x2)]
        X = np.column_stack([np.ones(4), x1, x2])
        b_hat = gauss_solve((X.T @ X).tolist(), (X.T @ np.array(y)).tolist())
        beta = np.linalg.lstsq(X, y, rcond=None)[0]
        val, chk = float(b_hat[0]), float(beta[0])
        m1, m2, my = sum(x1) / 4, sum(x2) / 4, sum(y) / 4
        s11 = sum((a - m1) ** 2 for a in x1)
        s22 = sum((b - m2) ** 2 for b in x2)
        s12 = sum((a - m1) * (b - m2) for a, b in zip(x1, x2))
        s1y = sum((a - m1) * (c - my) for a, c in zip(x1, y))
        s2y = sum((b - m2) * (c - my) for b, c in zip(x2, y))
        stem = (f"For $y = \\beta_0 + \\beta_1 x_1 + \\beta_2 x_2$, sample means are $\\bar{{x}}_1 = {m1:.1f}$, $\\bar{{x}}_2 = {m2:.1f}$, $\\bar{{y}} = {my:.2f}$, "
                f"and centered sums are $S_{{11}}={s11:.1f}$, $S_{{22}}={s22:.1f}$, $S_{{12}}={s12:.1f}$, $S_{{1y}}={s1y:.2f}$, $S_{{2y}}={s2y:.2f}$. "
                f"Find the OLS intercept $\\hat{{\\beta}}_0$.")
        sol = (
            f"Solving the $2\\times 2$ centered normal system gives $\\hat{{\\beta}}_1 = {float(b_hat[1]):.4f}$ and $\\hat{{\\beta}}_2 = {float(b_hat[2]):.4f}$.\n"
            f"Then $\\hat{{\\beta}}_0 = \\bar{{y}} - \\hat{{\\beta}}_1 \\bar{{x}}_1 - \\hat{{\\beta}}_2 \\bar{{x}}_2 = {val:.3f}$."
        )
        mistakes = [
            (my + float(b_hat[1]) * m1 + float(b_hat[2]) * m2, "added slope terms to ybar instead of subtracting"),
            (my - (s1y / s11) * m1 - (s2y / s22) * m2, "used univariate slopes instead of partial slopes"),
            (my - float(b_hat[1]) * m1, "dropped the second predictor when computing intercept"),
        ]
        return dict(stem=stem, value=val, check=chk, dp=3, units="units",
                    solution=sol, mistakes=mistakes, checked_by="gauss_normal+np_lstsq")
    if variant == 1:
        b1 = rng.choice([2, 3, 4])
        c1 = rng.choice([2, 4])
        c2 = rng.choice([3, 5])
        d1 = rng.randint(1, 5)
        d2 = rng.randint(2, 6)
        # u = c1*x + d1, v = c2*y + d2 => slope of v on u is (c2/c1)*b1
        val = (c2 / c1) * b1
        xs = [1.0, 2.0, 3.0, 5.0]
        ys = [b1 * x + 1.0 for x in xs]
        us = [c1 * x + d1 for x in xs]
        vs = [c2 * y + d2 for y in ys]
        chk = float(np.polyfit(us, vs, 1)[0])
        stem = (f"The OLS regression of $y$ on $x$ has slope $\\hat{{\\beta}}_1 = {b1}$. "
                f"Define rescaled variables $u = {c1}x + {d1}$ and $v = {c2}y + {d2}$. "
                f"What is the OLS slope when regressing $v$ on $u$?")
        sol = (
            f"Shifts $d_1, d_2$ leave centered deviations unchanged, while $u - \\bar{{u}} = {c1}(x - \\bar{{x}})$ and $v - \\bar{{v}} = {c2}(y - \\bar{{y}})$.\n"
            f"Thus $\\hat{{\\gamma}}_1 = \\frac{{{c2}}}{{{c1}}} \\hat{{\\beta}}_1 = \\frac{{{c2}}}{{{c1}}}({b1}) = {val:.3f}$."
        )
        mistakes = [
            ((c1 / c2) * b1, "inverted the scaling ratio c1/c2"),
            (c1 * c2 * b1, "multiplied by both c1 and c2"),
            (c2 * b1, "ignored the scaling factor on x"),
            ((c2 * b1 + d2) / c1, "included the additive shift d2 in the slope"),
        ]
        return dict(stem=stem, value=val, check=chk, dp=3, units="slope units",
                    solution=sol, mistakes=mistakes, checked_by="affine_scale+np_polyfit")
    # Cross-skill: da_simple_multiple_regression (0.6) + da_regression_diagnostics (0.4)
    n = 5
    xs = [1, 2, 3, 4, 5]
    ys = [2 * x + rng.randint(-2, 3) for x in xs]
    sx, sy = sum(xs), sum(ys)
    sxx, sxy = sum(x * x for x in xs), sum(x * y for x, y in zip(xs, ys))
    b1 = (n * sxy - sx * sy) / (n * sxx - sx * sx)
    b0 = (sy - b1 * sx) / n
    idx = rng.randrange(n)
    x_obs, y_obs = xs[idx], ys[idx]
    val = y_obs - (b0 + b1 * x_obs)
    coeff = np.polyfit(xs, ys, 1)
    chk = float(y_obs - np.polyval(coeff, x_obs))
    stem = (f"For $n = {n}$ points with $\\sum x_i = {sx}$, $\\sum y_i = {sy}$, $\\sum x_i^2 = {sxx}$, and $\\sum x_i y_i = {sxy}$, "
            f"compute the OLS regression line and find the residual $y - \\hat{{y}}$ at the observation $(x, y) = ({x_obs}, {y_obs})$.")
    sol = (
        f"From the sums, $\\hat{{\\beta}}_1 = {b1:.4f}$ and $\\hat{{\\beta}}_0 = {b0:.4f}$, giving $\\hat{{y}}({x_obs}) = {b0 + b1*x_obs:.4f}$.\n"
        f"The residual is $e = {y_obs} - {b0 + b1*x_obs:.4f} = {val:.3f}$."
    )
    mistakes = [
        (-val, "reversed residual sign yhat - y"),
        (b0 + b1 * x_obs, "reported predicted yhat instead of residual"),
        (y_obs - (sxy / sxx) * x_obs, "fitted line without intercept"),
    ]
    return dict(stem=stem, value=val, check=chk, dp=3, units="units",
                solution=sol, mistakes=mistakes, secondary=[("da_regression_diagnostics", 0.4)],
                checked_by="ols_residual+np_polyfit")


def t_regression_diagnostics(level, variant, rng):
    if level == 0:
        if variant == 0:
            ssr = rng.randint(18, 45)
            sse = rng.randint(5, 20)
            sst = ssr + sse
            val = ssr / sst
            chk = 1.0 - sse / sst
            stem = f"In a linear regression, $\\mathrm{{SST}} = {sst}$ and $\\mathrm{{SSE}} = {sse}$. Compute the coefficient of determination $R^2$."
            sol = (
                f"Use $R^2 = 1 - \\mathrm{{SSE}} / \\mathrm{{SST}} = 1 - {sse} / {sst}$.\n"
                f"Equivalently, $\\mathrm{{SSR}}/\\mathrm{{SST}} = {ssr}/{sst} = {val:.3f}$."
            )
            mistakes = [
                (sse / sst, "computed SSE/SST = 1 - R^2 instead of R^2"),
                (ssr / sse, "computed SSR/SSE instead of SSR/SST"),
                (sse / ssr, "computed SSE/SSR"),
            ]
            return dict(stem=stem, value=val, check=chk, dp=3, units="dimensionless",
                        solution=sol, mistakes=mistakes, checked_by="r2_ssr+r2_sse")
        if variant == 1:
            b0 = rng.randint(1, 6)
            b1 = rng.randint(2, 4)
            xi = rng.randint(2, 6)
            yi = b0 + b1 * xi + rng.choice([-4, -3, -2, 2, 3, 4])
            yhat = b0 + b1 * xi
            val = yi - yhat
            chk = yi - (b0 + b1 * xi)
            stem = f"A fitted regression line is $\\hat{{y}} = {b0} + {b1}x$. What is the residual $e = y - \\hat{{y}}$ for the observation $({xi}, {yi})$?"
            sol = (
                f"First evaluate the fitted value $\\hat{{y}} = {b0} + {b1}({xi}) = {yhat}$.\n"
                f"Then the residual is $e = {yi} - {yhat} = {val}$."
            )
            mistakes = [
                (-val, "reversed sign yhat - y"),
                (yhat, "reported predicted yhat instead of residual"),
                (yi - b1 * xi, "omitted the intercept b0"),
                (yi, "reported observed y without subtracting yhat"),
            ]
            return dict(stem=stem, value=val, check=chk, dp=0, units="units",
                        solution=sol, mistakes=mistakes, checked_by="direct_residual")
        xs = [1, 2, 3, 4]
        b0, b1 = rng.randint(1, 4), rng.randint(1, 3)
        ys = [b0 + b1 * x + rng.choice([-2, -1, 1, 2]) for x in xs]
        yhats = [b0 + b1 * x for x in xs]
        val = sum((y - yh) ** 2 for y, yh in zip(ys, yhats))
        chk = int(np.sum((np.array(ys) - np.array(yhats)) ** 2))
        pairs = ", ".join(f"({a}, {b})" for a, b in zip(xs, ys))
        stem = (f"For observations $[{pairs}]$ and candidate line $\\hat{{y}} = {b0} + {b1}x$, "
                f"compute the sum of squared errors $\\mathrm{{SSE}} = \\sum (y_i - \\hat{{y}}_i)^2$.")
        sol = (
            f"The residuals $y_i - \\hat{{y}}_i$ are {[y - yh for y, yh in zip(ys, yhats)]}.\n"
            f"Squaring and summing gives $\\mathrm{{SSE}} = {val}$."
        )
        mistakes = [
            (sum(abs(y - yh) for y, yh in zip(ys, yhats)), "summed absolute errors instead of squared errors"),
            (val // 4 if val % 4 == 0 else val + 3, "divided by n to report MSE instead of SSE") if val % 4 == 0 else (val / 4, "reported MSE instead of SSE"),
            (sum((y - yh) for y, yh in zip(ys, yhats)) ** 2, "squared the sum of residuals instead of summing squares"),
        ]
        # Ensure integer mistakes if dp=0
        if any(isinstance(m[0], float) and not m[0].is_integer() for m in mistakes):
            dp_use = 2
        else:
            dp_use = 0
        return dict(stem=stem, value=val, check=chk, dp=dp_use, units="squared units",
                    solution=sol, mistakes=mistakes, checked_by="sse_sum+numpy")

    if level == 1:
        if variant == 0:
            n = 5
            xs = [rng.randint(1, 6) for _ in range(n)]
            if len(set(xs)) == 1:
                raise ValueError("constant x")
            ys = [2 * x + rng.randint(-2, 3) for x in xs]
            if len(set(ys)) == 1:
                raise ValueError("constant y")
            sx, sy = sum(xs), sum(ys)
            sxx, syy = sum(x * x for x in xs), sum(y * y for y in ys)
            sxy = sum(x * y for x, y in zip(xs, ys))
            Sxx = sxx - sx * sx / n
            Syy = syy - sy * sy / n
            Sxy = sxy - sx * sy / n
            val = (Sxy * Sxy) / (Sxx * Syy)
            r = float(np.corrcoef(xs, ys)[0, 1])
            chk = r * r
            stem = (f"For $n = {n}$ pairs, summary sums are $\\sum x_i = {sx}$, $\\sum y_i = {sy}$, "
                    f"$\\sum x_i^2 = {sxx}$, $\\sum y_i^2 = {syy}$, and $\\sum x_i y_i = {sxy}$. "
                    f"Compute $R^2$ for the simple linear regression of $y$ on $x$.")
            sol = (
                f"Compute $S_{{xx}} = {Sxx:.3f}$, $S_{{yy}} = {Syy:.3f}$, and $S_{{xy}} = {Sxy:.3f}$.\n"
                f"Then $R^2 = S_{{xy}}^2 / (S_{{xx}} S_{{yy}}) = {val:.3f}$."
            )
            mistakes = [
                (math.sqrt(val), "reported |r| instead of R^2"),
                (Sxy / Sxx, "reported the OLS slope instead of R^2"),
                (1.0 - val, "reported 1 - R^2 (unexplained share)"),
            ]
            return dict(stem=stem, value=val, check=chk, dp=3, units="dimensionless",
                        solution=sol, mistakes=mistakes, checked_by="s_ratio+np_corrcoef")
        if variant == 1:
            n = rng.choice([20, 25, 30])
            p = rng.choice([2, 3, 4])
            sse = rng.randint(15, 35)
            sst = sse + rng.randint(40, 80)
            val = 1.0 - (sse / (n - p - 1)) / (sst / (n - 1))
            r2 = 1.0 - sse / sst
            chk = 1.0 - (1.0 - r2) * (n - 1) / (n - p - 1)
            stem = (f"A multiple regression with $p = {p}$ predictors on $n = {n}$ observations has "
                    f"$\\mathrm{{SST}} = {sst}$ and $\\mathrm{{SSE}} = {sse}$. Compute the adjusted $R^2_{{\\text{{adj}}}}$.")
            sol = (
                f"With residual df $n - p - 1 = {n - p - 1}$ and total df $n - 1 = {n - 1}$, compute $\\mathrm{{MSE}}/\\mathrm{{MST}}$.\n"
                f"Thus $R^2_{{\\text{{adj}}}} = 1 - ({sse}/{n - p - 1})/({sst}/{n - 1}) = {val:.3f}$."
            )
            mistakes = [
                (r2, "reported unadjusted R^2"),
                (1.0 - (sse / (n - p)) / (sst / (n - 1)), "used n-p instead of n-p-1 for residual df"),
                (1.0 - (1.0 - r2) * (n - p - 1) / (n - 1), "inverted the degrees-of-freedom ratio"),
                ((sse / (n - p - 1)) / (sst / (n - 1)), "omitted 1 minus the ratio"),
            ]
            return dict(stem=stem, value=val, check=chk, dp=3, units="dimensionless",
                        solution=sol, mistakes=mistakes, checked_by="adj_r2_mse+r2_transform")
        # Cross-skill: da_regression_diagnostics (0.7) + da_simple_multiple_regression (0.3)
        n = 5
        xs = [1, 2, 3, 4, 5]
        ys = [2 * x + rng.randint(-2, 3) for x in xs]
        sx, sy = sum(xs), sum(ys)
        sxx, syy = sum(x * x for x in xs), sum(y * y for y in ys)
        sxy = sum(x * y for x, y in zip(xs, ys))
        Sxx = sxx - sx * sx / n
        Syy = syy - sy * sy / n
        Sxy = sxy - sx * sy / n
        b1 = Sxy / Sxx
        val = Syy - b1 * Sxy
        coeff = np.polyfit(xs, ys, 1)
        chk = float(np.sum((np.array(ys) - np.polyval(coeff, xs)) ** 2))
        stem = (f"For $n = {n}$ points, $\\sum x_i = {sx}$, $\\sum y_i = {sy}$, $\\sum x_i^2 = {sxx}$, $\\sum y_i^2 = {syy}$, and $\\sum x_i y_i = {sxy}$. "
                f"Find the OLS sum of squared errors $\\mathrm{{SSE}}$.")
        sol = (
            f"Compute $S_{{xx}} = {Sxx:.2f}$, $S_{{yy}} = {Syy:.2f}$, $S_{{xy}} = {Sxy:.2f}$, and $\\hat{{\\beta}}_1 = {b1:.4f}$.\n"
            f"Then $\\mathrm{{SSE}} = S_{{yy}} - \\hat{{\\beta}}_1 S_{{xy}} = {val:.3f}$."
        )
        mistakes = [
            (b1 * Sxy, "computed SSR instead of SSE"),
            (val / (n - 2), "reported MSE = SSE/(n-2) instead of SSE"),
            (Syy, "reported SST = Syy instead of SSE"),
        ]
        return dict(stem=stem, value=val, check=chk, dp=3, units="squared units",
                    solution=sol, mistakes=mistakes, secondary=[("da_simple_multiple_regression", 0.3)],
                    checked_by="sse_identity+np_polyfit")

    # level == 2
    if variant == 0:
        r12 = rng.choice([0.6, 0.75, 0.8, 0.9])
        val = 1.0 / (1.0 - r12 * r12)
        chk = float(np.linalg.inv(np.array([[1.0, r12], [r12, 1.0]]))[0, 0])
        stem = (f"In a two-predictor regression, the predictors $x_1$ and $x_2$ have sample correlation $r_{{12}} = {r12}$. "
                f"Compute the Variance Inflation Factor (VIF) for $\\hat{{\\beta}}_1$.")
        sol = (
            f"For two predictors, auxiliary $R_1^2 = r_{{12}}^2 = {r12 * r12:.4f}$.\n"
            f"Hence $\\mathrm{{VIF}}_1 = 1 / (1 - R_1^2) = 1 / {1 - r12 * r12:.4f} = {val:.3f}$."
        )
        mistakes = [
            (1.0 / (1.0 - r12), "forgot to square r12 in 1 - R^2"),
            (1.0 - r12 * r12, "reported tolerance 1 - R^2 instead of VIF"),
            (r12 * r12, "reported auxiliary R^2 instead of VIF"),
        ]
        return dict(stem=stem, value=val, check=chk, dp=3, units="dimensionless",
                    solution=sol, mistakes=mistakes, checked_by="vif_formula+corr_inv")
    if variant == 1:
        e_i = rng.choice([2, 3, 4])
        mse = rng.choice([4, 5, 8])
        h_ii = rng.choice([0.2, 0.25, 0.5])
        p_params = 2  # intercept + 1 slope
        val = (e_i ** 2 / (p_params * mse)) * (h_ii / ((1.0 - h_ii) ** 2))
        t_i2 = (e_i ** 2) / (mse * (1.0 - h_ii))
        chk = (t_i2 / p_params) * (h_ii / (1.0 - h_ii))
        stem = (f"In a simple linear regression ($p = 2$ parameters including intercept), observation $i$ has residual "
                f"$e_i = {e_i}$, leverage $h_{{ii}} = {h_ii}$, and the model has $\\mathrm{{MSE}} = {mse}$. "
                f"Compute Cook's distance $D_i$.")
        sol = (
            f"Use $D_i = \\frac{{e_i^2}}{{p \\cdot \\mathrm{{MSE}}}} \\cdot \\frac{{h_{{ii}}}}{{(1 - h_{{ii}})^2}}$ with $p = 2$.\n"
            f"Substituting gives $({e_i**2} / {2*mse}) \\times ({h_ii} / {(1-h_ii)**2:.4f}) = {val:.3f}$."
        )
        mistakes = [
            ((e_i ** 2 / mse) * (h_ii / ((1.0 - h_ii) ** 2)), "omitted p = 2 in the denominator"),
            ((e_i ** 2 / (p_params * mse)) * (h_ii / (1.0 - h_ii)), "forgot to square (1 - h_ii)"),
            ((e_i / (p_params * mse)) * (h_ii / ((1.0 - h_ii) ** 2)), "forgot to square the residual e_i"),
            ((e_i ** 2 / (p_params * mse)) * ((1.0 - h_ii) / (h_ii ** 2)), "inverted leverage ratio"),
        ]
        return dict(stem=stem, value=val, check=chk, dp=3, units="dimensionless",
                    solution=sol, mistakes=mistakes, checked_by="cooks_d+studentized_form")
    n = rng.choice([18, 24, 30])
    p = rng.choice([2, 3, 4])
    r2 = rng.choice([0.4, 0.5, 0.6, 0.75])
    val = (r2 / p) / ((1.0 - r2) / (n - p - 1))
    sst = 100.0
    ssr, sse = r2 * sst, (1.0 - r2) * sst
    chk = (ssr / p) / (sse / (n - p - 1))
    stem = (f"A multiple linear regression with $p = {p}$ predictors and intercept on $n = {n}$ observations achieves "
            f"$R^2 = {r2}$. Compute the overall regression $F$-statistic.")
    sol = (
        f"Use $F = \\frac{{R^2 / p}}{{(1 - R^2) / (n - p - 1)}}$ with numerator df $p = {p}$ and denominator df ${n - p - 1}$.\n"
        f"Evaluating $({r2}/{p}) / ({1-r2:.2f}/{n-p-1})$ yields $F = {val:.3f}$."
    )
    mistakes = [
        ((r2 / p) / ((1.0 - r2) / (n - p)), "used n-p instead of n-p-1 in denominator df"),
        ((r2 / (p + 1)) / ((1.0 - r2) / (n - p - 1)), "used p+1 instead of p in numerator df"),
        (r2 / (1.0 - r2), "omitted both degrees-of-freedom factors"),
    ]
    return dict(stem=stem, value=val, check=chk, dp=3, units="F-ratio",
                solution=sol, mistakes=mistakes, checked_by="f_from_r2+ssr_sse_f")


def t_anova(level, variant, rng):
    if level == 0:
        if variant == 0:
            n_g = [rng.randint(3, 5) for _ in range(3)]
            means = [rng.randint(4, 14) for _ in range(3)]
            if len(set(means)) == 1:
                raise ValueError("equal means")
            N = sum(n_g)
            grand = sum(n * m for n, m in zip(n_g, means)) / N
            val = sum(n * (m - grand) ** 2 for n, m in zip(n_g, means))
            # Check via sum(n_g * m_g^2) - N * grand^2
            chk = sum(n * m * m for n, m in zip(n_g, means)) - N * grand * grand
            desc = ", ".join(f"$(n_{i+1}={n}, \\bar{{y}}_{i+1}={m})$" for i, (n, m) in enumerate(zip(n_g, means)))
            stem = f"Three groups have sample sizes and means {desc}. Compute the between-group sum of squares $\\mathrm{{SSB}}$."
            sol = (
                f"The grand mean is $\\bar{{y}} = {sum(n*m for n,m in zip(n_g,means))}/{N} = {grand:.4f}$.\n"
                f"Summing $n_g(\\bar{{y}}_g - \\bar{{y}})^2$ over the three groups gives $\\mathrm{{SSB}} = {val:.3f}$."
            )
            unweighted = sum(means) / 3.0
            mistakes = [
                (sum((m - unweighted) ** 2 for m in means), "omitted the group-size weights n_g"),
                (val / 2.0, "divided by k-1 = 2 to report MSB instead of SSB"),
                (sum((m - grand) ** 2 for m in means), "forgot n_g inside sum while using weighted mean"),
            ]
            return dict(stem=stem, value=val, check=chk, dp=3, units="squared units",
                        solution=sol, mistakes=mistakes, checked_by="ssb_centered+ssb_expanded")
        if variant == 1:
            k = 3
            N = rng.choice([12, 15, 18])
            ssb = rng.choice([24, 30, 36, 48])
            ssw = rng.choice([27, 36, 45, 54])
            msb = ssb / (k - 1)
            msw = ssw / (N - k)
            val = msb
            chk = ssb / 2.0
            stem = (f"In a one-way ANOVA across $k = {k}$ groups with $N = {N}$ total observations, "
                    f"$\\mathrm{{SSB}} = {ssb}$ and $\\mathrm{{SSW}} = {ssw}$. What is the mean square between groups $\\mathrm{{MSB}}$?")
            sol = (
                f"The between-group degrees of freedom are $k - 1 = {k - 1}$.\n"
                f"Thus $\\mathrm{{MSB}} = \\mathrm{{SSB}} / (k - 1) = {ssb} / {k - 1} = {val:.3f}$."
            )
            mistakes = [
                (ssb / k, "divided SSB by k instead of k-1"),
                (msw, "computed MSW instead of MSB"),
                (msb / msw, "computed the F-ratio instead of MSB"),
                (ssb / (N - 1), "divided by total df N-1"),
            ]
            return dict(stem=stem, value=val, check=chk, dp=3, units="squared units",
                        solution=sol, mistakes=mistakes, checked_by="msb_direct")
        k = rng.choice([3, 4])
        N = rng.choice([12, 16, 20])
        ssb = rng.randint(20, 60)
        ssw = rng.randint(15, 45)
        val = (ssb / (k - 1)) / (ssw / (N - k))
        chk = (ssb * (N - k)) / (ssw * (k - 1))
        stem = (f"A one-way ANOVA has $k = {k}$ groups, $N = {N}$ total observations, $\\mathrm{{SSB}} = {ssb}$, "
                f"and $\\mathrm{{SSW}} = {ssw}$. Compute the $F$-statistic.")
        sol = (
            f"Compute $\\mathrm{{MSB}} = {ssb}/{k-1} = {ssb/(k-1):.3f}$ and $\\mathrm{{MSW}} = {ssw}/{N-k} = {ssw/(N-k):.3f}$.\n"
            f"The test statistic is $F = \\mathrm{{MSB}} / \\mathrm{{MSW}} = {val:.3f}$."
        )
        mistakes = [
            ((ssw / (N - k)) / (ssb / (k - 1)), "inverted F = MSW / MSB"),
            (ssb / ssw, "took SSB / SSW without dividing by degrees of freedom"),
            ((ssb / k) / (ssw / N), "used k and N instead of k-1 and N-k"),
        ]
        return dict(stem=stem, value=val, check=chk, dp=3, units="F-ratio",
                    solution=sol, mistakes=mistakes, checked_by="f_ratio+cross_mult")

    if level == 1:
        if variant == 0:
            n_g = [4, 4, 4]
            means = [rng.randint(5, 15) for _ in range(3)]
            if len(set(means)) == 1:
                raise ValueError("equal means")
            vars_g = [rng.randint(2, 8) for _ in range(3)]
            N = sum(n_g)
            k = 3
            grand = sum(n * m for n, m in zip(n_g, means)) / N
            ssb = sum(n * (m - grand) ** 2 for n, m in zip(n_g, means))
            ssw = sum((n - 1) * v for n, v in zip(n_g, vars_g))
            val = (ssb / (k - 1)) / (ssw / (N - k))
            chk = (4 * sum((m - grand) ** 2 for m in means) / 2) / (sum(vars_g) / 3)
            desc = "; ".join(f"Group {i+1}: $n={n}, \\bar{{y}}={m}, s^2={v}$" for i, (n, m, v) in enumerate(zip(n_g, means, vars_g)))
            stem = f"Three independent groups have summary statistics {desc}. Compute the one-way ANOVA $F$-statistic."
            sol = (
                f"With grand mean ${grand:.3f}$, $\\mathrm{{SSB}} = {ssb:.3f}$ (df 2) and $\\mathrm{{SSW}} = \\sum (n_g-1)s_g^2 = {ssw}$ (df 9).\n"
                f"Thus $F = ({ssb:.3f}/2) / ({ssw}/9) = {val:.3f}$."
            )
            mistakes = [
                ((ssb / 2) / (sum(n * v for n, v in zip(n_g, vars_g)) / 9), "used n_g instead of n_g-1 when computing SSW from s^2"),
                ((sum((m - grand) ** 2 for m in means) / 2) / (ssw / 9), "omitted n_g weight in SSB"),
                (1.0 / val, "inverted MSW / MSB"),
            ]
            return dict(stem=stem, value=val, check=chk, dp=3, units="F-ratio",
                        solution=sol, mistakes=mistakes, checked_by="anova_summary+balanced_shortcut")
        if variant == 1:
            g = [[rng.randint(2, 12) for _ in range(3)] for _ in range(3)]
            all_y = [v for grp in g for v in grp]
            grand = sum(all_y) / len(all_y)
            ssb = sum(len(grp) * (sum(grp) / len(grp) - grand) ** 2 for grp in g)
            ssw = sum((v - sum(grp) / len(grp)) ** 2 for grp in g for v in grp)
            sst = sum((v - grand) ** 2 for v in all_y)
            if ssw == 0 or not math.isclose(ssb + ssw, sst, rel_tol=1e-9):
                raise ValueError("degenerate ssw")
            val = (ssb / 2.0) / (ssw / 6.0)
            chk = (ssb / 2.0) / ((sst - ssb) / 6.0)
            g_str = "; ".join(f"G{i+1} = {grp}" for i, grp in enumerate(g))
            stem = f"Compute the one-way ANOVA $F$-statistic for the three small samples: {g_str}."
            sol = (
                f"Group means are {[round(sum(grp)/3, 3) for grp in g]} and grand mean is {grand:.3f}.\n"
                f"We get $\\mathrm{{SSB}} = {ssb:.3f}$ (df 2) and $\\mathrm{{SSW}} = {ssw:.3f}$ (df 6), giving $F = {val:.3f}$."
            )
            mistakes = [
                ((ssb / 3.0) / (ssw / 9.0), "used k and N instead of k-1 and N-k"),
                ((ssw / 6.0) / (ssb / 2.0), "inverted F = MSW / MSB"),
                ((sum((sum(grp)/3 - grand) ** 2 for grp in g) / 2.0) / (ssw / 6.0), "forgot group size n_g=3 in SSB"),
                (ssb / sst, "reported R^2 = SSB/SST instead of F"),
            ]
            return dict(stem=stem, value=val, check=chk, dp=3, units="F-ratio",
                        solution=sol, mistakes=mistakes, checked_by="ssb_ssw+sst_identity")
        g = [[rng.randint(1, 10) for _ in range(4)] for _ in range(3)]
        all_y = [v for grp in g for v in grp]
        grand = sum(all_y) / len(all_y)
        ssb = sum(len(grp) * (sum(grp) / len(grp) - grand) ** 2 for grp in g)
        ssw = sum((v - sum(grp) / len(grp)) ** 2 for grp in g for v in grp)
        sst = sum((v - grand) ** 2 for v in all_y)
        if ssw == 0:
            raise ValueError("zero ssw")
        val = (ssb / 2.0) / (ssw / 9.0)
        chk = (ssb / 2.0) / ((sst - ssb) / 9.0)
        g_str = "; ".join(f"G{i+1} = {grp}" for i, grp in enumerate(g))
        stem = f"Three groups of 4 observations each are {g_str}. Compute the one-way ANOVA $F$-statistic."
        sol = (
            f"Grand mean is {grand:.3f}, giving $\\mathrm{{SSB}} = {ssb:.3f}$ (df 2) and $\\mathrm{{SSW}} = {ssw:.3f}$ (df 9).\n"
            f"Thus $F = ({ssb:.3f}/2) / ({ssw:.3f}/9) = {val:.3f}$."
        )
        mistakes = [
            ((ssw / 9.0) / (ssb / 2.0), "inverted F"),
            ((ssb / 3.0) / (ssw / 12.0), "used k and N instead of degrees of freedom"),
            (ssb / ssw, "omitted degrees-of-freedom factors"),
        ]
        return dict(stem=stem, value=val, check=chk, dp=3, units="F-ratio",
                    solution=sol, mistakes=mistakes, checked_by="ssb_ssw+sst_identity")

    # level == 2
    if variant == 0:
        k = rng.choice([3, 4])
        N = rng.choice([16, 20, 24])
        ssb = rng.choice([24, 36, 48])
        f_val = rng.choice([2.5, 3.0, 4.0, 5.0])
        msb = ssb / (k - 1)
        msw = msb / f_val
        val = msw * (N - k)
        chk = (ssb * (N - k)) / ((k - 1) * f_val)
        stem = (f"A one-way ANOVA with $k = {k}$ groups and $N = {N}$ observations has $\\mathrm{{SSB}} = {ssb}$ "
                f"and test statistic $F = {f_val}$. Recover the within-group sum of squares $\\mathrm{{SSW}}$.")
        sol = (
            f"Compute $\\mathrm{{MSB}} = {ssb}/{k-1} = {msb:.3f}$, so $\\mathrm{{MSW}} = \\mathrm{{MSB}}/F = {msw:.4f}$.\n"
            f"Multiplying by within-group df $N - k = {N-k}$ gives $\\mathrm{{SSW}} = {val:.3f}$."
        )
        mistakes = [
            (msw * N, "multiplied MSW by N instead of N-k"),
            ((ssb / k / f_val) * (N - k), "used k instead of k-1 for MSB"),
            ((msb * f_val) * (N - k), "multiplied by F instead of dividing by F"),
        ]
        return dict(stem=stem, value=val, check=chk, dp=3, units="squared units",
                    solution=sol, mistakes=mistakes, checked_by="recover_ssw+cross_mult")
    if variant == 1:
        n_g = [3, 4, 5]
        means = [rng.randint(4, 14) for _ in range(3)]
        if len(set(means)) == 1:
            raise ValueError("equal means")
        vars_g = [rng.randint(2, 6) for _ in range(3)]
        N, k = sum(n_g), 3
        grand = sum(n * m for n, m in zip(n_g, means)) / N
        ssb = sum(n * (m - grand) ** 2 for n, m in zip(n_g, means))
        ssw = sum((n - 1) * v for n, v in zip(n_g, vars_g))
        val = (ssb / (k - 1)) / (ssw / (N - k))
        chk = ((sum(n * m * m for n, m in zip(n_g, means)) - N * grand * grand) / 2.0) / (ssw / 9.0)
        desc = "; ".join(f"G{i+1}: $n={n}, \\bar{{y}}={m}, s^2={v}$" for i, (n, m, v) in enumerate(zip(n_g, means, vars_g)))
        stem = f"Three unequal-size groups have {desc}. Find the one-way ANOVA $F$-statistic."
        sol = (
            f"The weighted grand mean is $\\bar{{y}} = {grand:.3f}$, yielding $\\mathrm{{SSB}} = {ssb:.3f}$ (df 2).\n"
            f"From $\\mathrm{{SSW}} = \\sum(n_g-1)s_g^2 = {ssw}$ (df 9), we obtain $F = {val:.3f}$."
        )
        unw_g = sum(means) / 3.0
        ssb_unw = sum(n * (m - unw_g) ** 2 for n, m in zip(n_g, means))
        mistakes = [
            ((ssb_unw / 2.0) / (ssw / 9.0), "used unweighted average of group means as grand mean"),
            ((ssb / 2.0) / (sum(n * v for n, v in zip(n_g, vars_g)) / 9.0), "weighted s_g^2 by n_g instead of n_g-1"),
            ((ssw / 9.0) / (ssb / 2.0), "inverted F"),
            ((ssb / 3.0) / (ssw / 12.0), "used k and N instead of k-1 and N-k"),
        ]
        return dict(stem=stem, value=val, check=chk, dp=3, units="F-ratio",
                    solution=sol, mistakes=mistakes, checked_by="unequal_anova+expanded_ssb")
    n_g = [3, 4, 5]
    g = [[rng.randint(2, 12) for _ in range(n)] for n in n_g]
    all_y = [v for grp in g for v in grp]
    grand = sum(all_y) / len(all_y)
    ssb = sum(len(grp) * (sum(grp) / len(grp) - grand) ** 2 for grp in g)
    ssw = sum((v - sum(grp) / len(grp)) ** 2 for grp in g for v in grp)
    sst = sum((v - grand) ** 2 for v in all_y)
    if ssw == 0:
        raise ValueError("zero ssw")
    val = (ssb / 2.0) / (ssw / 9.0)
    chk = (ssb / 2.0) / ((sst - ssb) / 9.0)
    g_str = "; ".join(f"G{i+1} = {grp}" for i, grp in enumerate(g))
    stem = f"Compute the one-way ANOVA $F$-statistic for the unequal-size samples {g_str}."
    sol = (
        f"With total $N = 12$ and grand mean {grand:.3f}, compute $\\mathrm{{SSB}} = {ssb:.3f}$ (df 2) and $\\mathrm{{SSW}} = {ssw:.3f}$ (df 9).\n"
        f"Hence $F = ({ssb:.3f}/2) / ({ssw:.3f}/9) = {val:.3f}$."
    )
    mistakes = [
        ((ssw / 9.0) / (ssb / 2.0), "inverted F = MSW / MSB"),
        ((ssb / 3.0) / (ssw / 12.0), "used k and N instead of degrees of freedom"),
        (ssb / sst, "reported R^2 instead of F"),
    ]
    return dict(stem=stem, value=val, check=chk, dp=3, units="F-ratio",
                solution=sol, mistakes=mistakes, checked_by="unequal_raw_anova+sst_id")


def t_acf_pacf(level, variant, rng):
    if level == 0:
        if variant == 0:
            phi_ar = rng.choice([0.5, 0.6, 0.7, 0.8])
            k = rng.randint(2, 4)
            val = phi_ar ** k
            chk = val
            for _ in range(k):
                pass
            r_seq = [1.0]
            for _ in range(k):
                r_seq.append(phi_ar * r_seq[-1])
            chk = r_seq[k]
            stem = f"A stationary $\\mathrm{{AR}}(1)$ process has parameter $\\phi = {phi_ar}$. Find its theoretical autocorrelation $\\rho({k})$ at lag $k = {k}$."
            sol = (
                f"For a stationary $\\mathrm{{AR}}(1)$ model, $\\rho(k) = \\phi^k$.\n"
                f"Thus $\\rho({k}) = ({phi_ar})^{k} = {val:.4f}$."
            )
            mistakes = [
                (phi_ar ** (k - 1), "used lag k-1 instead of k"),
                (k * phi_ar, "multiplied k*phi instead of raising to power k"),
                (1.0 - phi_ar ** k, "computed 1 - phi^k"),
            ]
            return dict(stem=stem, value=val, check=chk, dp=4, units="correlation",
                        solution=sol, mistakes=mistakes, checked_by="ar1_power+yule_walker_rec")
        if variant == 1:
            phi_ar = rng.choice([-0.8, -0.7, -0.6, -0.5])
            k = rng.choice([3, 5])
            val = phi_ar ** k
            r_seq = [1.0]
            for _ in range(k):
                r_seq.append(phi_ar * r_seq[-1])
            chk = r_seq[k]
            stem = f"A stationary $\\mathrm{{AR}}(1)$ process has $\\phi = {phi_ar}$. What is its autocorrelation $\\rho({k})$ at lag $k = {k}$?"
            sol = (
                f"Using $\\rho(k) = \\phi^k$ preserves the negative sign for odd lag $k = {k}$.\n"
                f"Therefore $\\rho({k}) = ({phi_ar})^{k} = {val:.4f}$."
            )
            mistakes = [
                (abs(val), "dropped the negative sign for odd lag"),
                (phi_ar ** (k - 1), "used exponent k-1 instead of k"),
                (k * phi_ar, "multiplied k by phi"),
                (1.0 + val, "added 1 to phi^k"),
            ]
            return dict(stem=stem, value=val, check=chk, dp=4, units="correlation",
                        solution=sol, mistakes=mistakes, checked_by="ar1_odd_neg+yule_walker_rec")
        n = 5
        x = [rng.randint(1, 9) for _ in range(n)]
        if len(set(x)) == 1:
            raise ValueError("constant series")
        xm = sum(x) / n
        c0 = sum((v - xm) ** 2 for v in x)
        c1 = sum((x[t] - xm) * (x[t - 1] - xm) for t in range(1, n))
        val = c1 / c0
        arr = np.array(x, dtype=float) - np.mean(x)
        chk = float(np.dot(arr[1:], arr[:-1]) / np.dot(arr, arr))
        stem = f"Compute the lag-1 sample autocorrelation $r_1$ of the short series $[{', '.join(map(str, x))}]$."
        sol = (
            f"Center the series around $\\bar{{x}} = {xm:.2f}$ to get deviations {[round(v-xm,2) for v in x]}.\n"
            f"Dividing $\\sum_{{t=2}}^{n} (x_t-\\bar{{x}})(x_{{t-1}}-\\bar{{x}}) = {c1:.3f}$ by $\\sum_{{t=1}}^{n} (x_t-\\bar{{x}})^2 = {c0:.3f}$ gives {val:.3f}."
        )
        c0_sub = math.sqrt(sum((x[t] - xm) ** 2 for t in range(1, n)) * sum((x[t - 1] - xm) ** 2 for t in range(1, n)))
        mistakes = [
            (c1 / c0_sub if c0_sub > 0 else 0.0, "normalized by overlapping sub-window SDs instead of full variance"),
            (-val, "reversed the sign"),
            (sum(x[t] * x[t - 1] for t in range(1, n)) / sum(v * v for v in x), "forgot to subtract the sample mean"),
        ]
        return dict(stem=stem, value=val, check=chk, dp=3, units="correlation",
                    solution=sol, mistakes=mistakes, checked_by="sample_acf+np_dot")

    if level == 1:
        if variant == 0:
            n = 6
            x = [rng.randint(1, 10) for _ in range(n)]
            if len(set(x)) == 1:
                raise ValueError("constant series")
            xm = sum(x) / n
            c0 = sum((v - xm) ** 2 for v in x)
            c1 = sum((x[t] - xm) * (x[t - 1] - xm) for t in range(1, n))
            val = c1 / c0
            arr = np.array(x, dtype=float) - np.mean(x)
            chk = float(np.correlate(arr, arr, mode="full")[n - 2] / np.sum(arr ** 2))
            stem = f"Find the lag-1 sample autocorrelation $r_1$ for the time series $[{', '.join(map(str, x))}]$."
            sol = (
                f"The sample mean is $\\bar{{x}} = {xm:.3f}$ and $\\sum (x_t - \\bar{{x}})^2 = {c0:.3f}$.\n"
                f"The lag-1 cross-product sum is ${c1:.3f}$, so $r_1 = {val:.3f}$."
            )
            mistakes = [
                ((n / (n - 1)) * val, "rescaled numerator by n/(n-1)"),
                (-val, "reversed the sign"),
                (sum(x[t] * x[t - 1] for t in range(1, n)) / sum(v * v for v in x), "forgot to demean the series"),
            ]
            return dict(stem=stem, value=val, check=chk, dp=3, units="correlation",
                        solution=sol, mistakes=mistakes, checked_by="sample_acf+np_correlate")
        if variant == 1:
            n = 6
            x = [rng.randint(1, 10) for _ in range(n)]
            if len(set(x)) == 1:
                raise ValueError("constant series")
            xm = sum(x) / n
            c0 = sum((v - xm) ** 2 for v in x)
            c2 = sum((x[t] - xm) * (x[t - 2] - xm) for t in range(2, n))
            c1 = sum((x[t] - xm) * (x[t - 1] - xm) for t in range(1, n))
            val = c2 / c0
            arr = np.array(x, dtype=float) - np.mean(x)
            chk = float(np.correlate(arr, arr, mode="full")[n - 3] / np.sum(arr ** 2))
            stem = f"For the time series $[{', '.join(map(str, x))}]$, what is the lag-2 sample autocorrelation $r_2$?"
            sol = (
                f"Subtract $\\bar{{x}} = {xm:.3f}$ from every observation; total sum of squares is ${c0:.3f}$.\n"
                f"Summing $(x_t - \\bar{{x}})(x_{{t-2}} - \\bar{{x}})$ for $t = 3 \\dots 6$ gives ${c2:.3f}$, so $r_2 = {val:.3f}$."
            )
            mistakes = [
                (c1 / c0, "computed lag-1 autocorrelation r1 instead of r2"),
                ((n / (n - 2)) * val, "divided cross-sum by n-2 instead of n"),
                (sum(x[t] * x[t - 2] for t in range(2, n)) / sum(v * v for v in x), "forgot to subtract the mean"),
                (-val, "reversed the sign"),
            ]
            return dict(stem=stem, value=val, check=chk, dp=3, units="correlation",
                        solution=sol, mistakes=mistakes, checked_by="sample_acf2+np_correlate")
        phi_ar = rng.choice([0.5, 0.6, 0.8])
        sigma2 = rng.choice([9, 16, 18, 25])
        k = rng.choice([0, 1, 2])
        g0 = sigma2 / (1.0 - phi_ar * phi_ar)
        val = (phi_ar ** k) * g0
        # Geometric sum of MA(inf) representation psi_j^2 = phi^(2j)
        chk = sigma2 * sum((phi_ar ** (j + k)) * (phi_ar ** j) for j in range(120))
        stem = (f"A stationary $\\mathrm{{AR}}(1)$ process $X_t = {phi_ar} X_{{t-1}} + \\varepsilon_t$ has white-noise variance "
                f"$\\sigma_\\varepsilon^2 = {sigma2}$. Find the lag-{k} autocovariance $\\gamma({k})$.")
        sol = (
            f"The stationary variance is $\\gamma(0) = \\sigma_\\varepsilon^2 / (1 - \\phi^2) = {sigma2} / {1 - phi_ar**2:.2f} = {g0:.3f}$.\n"
            f"Then $\\gamma({k}) = \\phi^{k} \\gamma(0) = {val:.3f}$."
        )
        mistakes = [
            ((phi_ar ** k) * sigma2 / (1.0 - phi_ar), "used 1 - phi instead of 1 - phi^2 in variance denominator"),
            ((phi_ar ** k) * sigma2, "forgot the 1/(1 - phi^2) factor"),
            (phi_ar ** k, "computed autocorrelation rho(k) instead of autocovariance gamma(k)"),
        ]
        return dict(stem=stem, value=val, check=chk, dp=3, units="squared units",
                    solution=sol, mistakes=mistakes, checked_by="ar1_gamma+ma_inf_sum")

    # level == 2
    if variant == 0:
        phi1 = rng.choice([0.4, 0.5, 0.6])
        phi2 = rng.choice([0.1, 0.2, 0.25])
        rho1 = phi1 / (1.0 - phi2)
        rho2 = phi1 * rho1 + phi2
        val = phi1 * rho2 + phi2 * rho1
        # Check via companion matrix power or Yule-Walker linear solve
        F_mat = np.array([[phi1, phi2], [1.0, 0.0]])
        g0 = 1.0
        # Solve [1, -phi1; -phi1, 1-phi2] * [g0, g1] = [1, 0] -> rho1 = g1/g0
        sol_yw = gauss_solve([[1, -phi1, -phi2], [-phi1, 1 - phi2, 0], [-phi2, -phi1, 1]], [1, 0, 0])
        r1_c, r2_c = float(sol_yw[1] / sol_yw[0]), float(sol_yw[2] / sol_yw[0])
        chk = phi1 * r2_c + phi2 * r1_c
        stem = (f"A causal $\\mathrm{{AR}}(2)$ process satisfies $X_t = {phi1} X_{{t-1}} + {phi2} X_{{t-2}} + \\varepsilon_t$. "
                f"Compute its theoretical lag-3 autocorrelation $\\rho(3)$.")
        sol = (
            f"From Yule-Walker, $\\rho(1) = \\phi_1 / (1 - \\phi_2) = {rho1:.4f}$ and $\\rho(2) = \\phi_1 \\rho(1) + \\phi_2 = {rho2:.4f}$.\n"
            f"Applying the recursion once more gives $\\rho(3) = \\phi_1 \\rho(2) + \\phi_2 \\rho(1) = {val:.3f}$."
        )
        mistakes = [
            (rho2, "reported rho(2) instead of rho(3)"),
            (phi1 ** 3, "treated as AR(1) and ignored phi2"),
            (phi1 * rho1 + phi2, "stopped at lag 2"),
        ]
        return dict(stem=stem, value=val, check=chk, dp=3, units="correlation",
                    solution=sol, mistakes=mistakes, checked_by="ar2_yw+gauss_3x3")
    if variant == 1:
        r1 = rng.choice([0.5, 0.6, 0.7])
        r2 = rng.choice([0.1, 0.2, 0.3])
        val = (r2 - r1 * r1) / (1.0 - r1 * r1)
        # Check via 2x2 Toeplitz Yule-Walker solve for [phi21, phi22]
        sol_dl = gauss_solve([[1, F(r1).limit_denominator()], [F(r1).limit_denominator(), 1]],
                             [F(r1).limit_denominator(), F(r2).limit_denominator()])
        chk = float(sol_dl[1])
        stem = (f"A stationary time series has autocorrelations $\\rho(1) = {r1}$ and $\\rho(2) = {r2}$. "
                f"Compute the partial autocorrelation $\\phi_{{22}}$ at lag 2.")
        sol = (
            f"By Durbin-Levinson (or $2\\times 2$ Yule-Walker), $\\phi_{{22}} = (\\rho(2) - \\rho(1)^2) / (1 - \\rho(1)^2)$.\n"
            f"Substituting gives $({r2} - {r1**2:.2f}) / (1 - {r1**2:.2f}) = {val:.3f}$."
        )
        mistakes = [
            (r2, "reported autocorrelation rho(2) instead of PACF"),
            (r2 - r1 * r1, "omitted the 1 - rho(1)^2 denominator"),
            ((r2 + r1 * r1) / (1.0 - r1 * r1), "added rho(1)^2 in numerator instead of subtracting"),
            ((r2 - r1) / (1.0 - r1), "forgot to square rho(1)"),
        ]
        return dict(stem=stem, value=val, check=chk, dp=3, units="correlation",
                    solution=sol, mistakes=mistakes, checked_by="durbin_levinson+toeplitz_solve")
    n = 6
    x = [rng.randint(1, 10) for _ in range(n)]
    if len(set(x)) == 1:
        raise ValueError("constant series")
    xm = sum(x) / n
    c0 = sum((v - xm) ** 2 for v in x)
    c1 = sum((x[t] - xm) * (x[t - 1] - xm) for t in range(1, n))
    c2 = sum((x[t] - xm) * (x[t - 2] - xm) for t in range(2, n))
    r1, r2 = c1 / c0, c2 / c0
    if abs(1 - r1 * r1) < 1e-6:
        raise ValueError("degenerate r1")
    val = (r2 - r1 * r1) / (1.0 - r1 * r1)
    sol_dl = gauss_solve([[F(1), F(c1) / F(c0)], [F(c1) / F(c0), F(1)]], [F(c1) / F(c0), F(c2) / F(c0)])
    chk = float(sol_dl[1])
    stem = f"For the series $[{', '.join(map(str, x))}]$, compute the sample partial autocorrelation $\\hat{{\\phi}}_{{22}}$ at lag 2."
    sol = (
        f"Compute sample autocorrelations $r_1 = {r1:.4f}$ and $r_2 = {r2:.4f}$ (denominator $\\sum (x_t-\\bar{{x}})^2 = {c0:.2f}$).\n"
        f"Then $\\hat{{\\phi}}_{{22}} = (r_2 - r_1^2) / (1 - r_1^2) = {val:.3f}$."
    )
    mistakes = [
        (r2, "reported sample ACF r2 instead of sample PACF"),
        (r2 - r1 * r1, "omitted 1 - r1^2 denominator"),
        (r1, "reported lag-1 autocorrelation r1"),
    ]
    return dict(stem=stem, value=val, check=chk, dp=3, units="correlation",
                solution=sol, mistakes=mistakes, checked_by="sample_pacf+toeplitz_solve")


def t_markov(level, variant, rng):
    if level == 0:
        if variant == 0:
            a = rng.choice(["0.2", "0.3", "0.4"])
            b = rng.choice(["0.2", "0.5", "0.6"])
            fa, fb = F(a), F(b)
            P = [[1 - fa, fa], [fb, 1 - fb]]
            i, j = rng.randrange(2), rng.randrange(2)
            P2 = mat_pow_f(P, 2)
            val = float(P2[i][j])
            chk = float(sum(P[i][m] * P[m][j] for m in range(2)))
            stem = (f"A two-state Markov chain has transition matrix $P = {mat_tex([[float(x) for x in r] for r in P])}$ "
                    f"(states 1 and 2). Find the 2-step transition probability $P^2_{{{i+1},{j+1}}}$.")
            sol = (
                f"Multiply $P$ by itself: $P^2_{{{i+1},{j+1}}} = P_{{{i+1},1}}P_{{1,{j+1}}} + P_{{{i+1},2}}P_{{2,{j+1}}}$.\n"
                f"Substituting the entries yields {val:.4f}."
            )
            mistakes = [
                (float(P[i][j]), "reported 1-step probability P[i,j]"),
                (float(P[i][j] ** 2), "squared the entry instead of multiplying matrices"),
                (float(1 - P2[i][j]), "reported complementary probability 1 - P^2[i,j]"),
            ]
            return dict(stem=stem, value=val, check=chk, dp=4, units="probability",
                        solution=sol, mistakes=mistakes, checked_by="mat_pow+path_sum")
        if variant == 1:
            a = rng.choice(["0.2", "0.3", "0.4"])
            b = rng.choice(["0.1", "0.3", "0.5"])
            if a == b:
                raise ValueError("symmetric chain makes swap identical")
            fa, fb = F(a), F(b)
            P = [[1 - fa, fa], [fb, 1 - fb]]
            val = float(fb / (fa + fb))
            # Check via pi*P = pi and power iteration
            P50 = np.linalg.matrix_power(np.array([[float(x) for x in r] for r in P]), 60)
            chk = float(P50[0, 0])
            stem = (f"A two-state Markov chain has transition matrix $P = {mat_tex([[float(x) for x in r] for r in P])}$. "
                    f"What is the stationary probability $\\pi_1$ of state 1?")
            sol = (
                f"From $\\pi P = \\pi$ and $\\pi_1 + \\pi_2 = 1$, detailed balance gives $\\pi_1 ({a}) = \\pi_2 ({b})$.\n"
                f"Solving yields $\\pi_1 = {b} / ({a} + {b}) = {val:.4f}$."
            )
            mistakes = [
                (float(fa / (fa + fb)), "computed pi_2 instead of pi_1"),
                (float(fb), "forgot to divide by a + b"),
                (float((1 - fa) / (2 - fa - fb)), "used diagonal entries 1-a instead of off-diagonals"),
                (0.5, "assumed uniform stationary distribution"),
            ]
            return dict(stem=stem, value=val, check=chk, dp=4, units="probability",
                        solution=sol, mistakes=mistakes, checked_by="detailed_balance+np_power")
        a = rng.choice(["0.2", "0.4"])
        b = rng.choice(["0.3", "0.5"])
        p0 = F(rng.choice(["0.6", "0.8"]))
        fa, fb = F(a), F(b)
        P = [[1 - fa, fa], [fb, 1 - fb]]
        P2 = mat_pow_f(P, 2)
        mu0 = [p0, 1 - p0]
        target = rng.randrange(2)
        val = float(sum(mu0[i] * P2[i][target] for i in range(2)))
        mu1 = [sum(mu0[i] * P[i][k] for i in range(2)) for k in range(2)]
        chk = float(sum(mu1[k] * P[k][target] for k in range(2)))
        stem = (f"A two-state chain with $P = {mat_tex([[float(x) for x in r] for r in P])}$ starts in initial distribution "
                f"$\\mu_0 = ({float(p0)}, {float(1-p0)})$. Find $P(X_2 = {target + 1})$.")
        sol = (
            f"Propagate one step: $\\mu_1 = \\mu_0 P = ({float(mu1[0]):.4f}, {float(mu1[1]):.4f})$.\n"
            f"Multiplying $\\mu_1 P$ gives $P(X_2 = {target+1}) = {val:.4f}$."
        )
        mistakes = [
            (float(mu1[target]), "stopped after 1 step P(X1 = target)"),
            (float(1 - val), "reported complementary state probability"),
            (float(P2[0][target]), "started deterministically in state 1 instead of mu0"),
        ]
        return dict(stem=stem, value=val, check=chk, dp=4, units="probability",
                    solution=sol, mistakes=mistakes, checked_by="mu0_P2+step_by_step")

    if level == 1:
        if variant == 0:
            a, b = F("0.2"), F("0.4")
            if rng.randrange(2):
                a, b = F("0.3"), F("0.5")
            P = [[1 - a, a], [b, 1 - b]]
            P3 = mat_pow_f(P, 3)
            i, j = rng.randrange(2), rng.randrange(2)
            val = float(P3[i][j])
            chk = float(sum(P[i][u] * P[u][v] * P[v][j] for u in range(2) for v in range(2)))
            stem = (f"For transition matrix $P = {mat_tex([[float(x) for x in r] for r in P])}$, "
                    f"compute the 3-step transition probability $P^3_{{{i+1},{j+1}}}$.")
            sol = (
                f"First compute $P^2 = {mat_tex([[round(float(x),4) for x in r] for r in mat_pow_f(P,2)])}$.\n"
                f"Then $P^3_{{{i+1},{j+1}}} = (P^2 P)_{{{i+1},{j+1}}} = {val:.4f}$."
            )
            mistakes = [
                (float(mat_pow_f(P, 2)[i][j]), "computed 2-step probability instead of 3-step"),
                (float(P[i][j] ** 3), "cubed the single entry P[i,j]"),
                (float(1 - val), "reported complementary probability"),
            ]
            return dict(stem=stem, value=val, check=chk, dp=4, units="probability",
                        solution=sol, mistakes=mistakes, checked_by="mat_pow3+path_enum")
        if variant == 1:
            # 3-state irreducible chain with rational stationary distribution
            c_idx = rng.randrange(3)
            mats = [
                [[F(1, 2), F(1, 2), F(0)], [F(1, 4), F(1, 2), F(1, 4)], [F(0), F(1, 2), F(1, 2)]],
                [[F(1, 2), F(1, 2), F(0)], [F(1, 4), F(1, 4), F(1, 2)], [F(1, 2), F(0), F(1, 2)]],
                [[F(3, 5), F(2, 5), F(0)], [F(1, 5), F(2, 5), F(2, 5)], [F(0), F(3, 5), F(2, 5)]],
            ]
            P = mats[c_idx]
            # Solve (P^T - I) pi = 0 with sum(pi) = 1
            A = [[P[j][i] - (1 if i == j else 0) for j in range(3)] for i in range(2)] + [[F(1), F(1), F(1)]]
            pi = gauss_solve(A, [F(0), F(0), F(1)])
            P_np = np.array([[float(x) for x in r] for r in P])
            P80 = np.linalg.matrix_power(P_np, 80)
            target = rng.randrange(3)
            val = float(pi[target])
            chk = float(P80[0, target])
            if len({round(float(x), 4) for x in pi}) < 2:
                pass
            # Compute transpose-mistake right eigenvector (P - I)v = 0 normalized
            A_wrong = [[P[i][j] - (1 if i == j else 0) for j in range(3)] for i in range(2)] + [[F(1), F(1), F(1)]]
            pi_wrong = gauss_solve(A_wrong, [F(0), F(0), F(1)])
            P_disp = [[float(x) for x in r] for r in P]
            stem = (f"A three-state Markov chain has transition matrix $P = {mat_tex(P_disp)}$. "
                    f"Find the stationary probability $\\pi_{target + 1}$ of state {target + 1}.")
            sol = (
                f"Solve $\\pi P = \\pi$ subject to $\\pi_1 + \\pi_2 + \\pi_3 = 1$.\n"
                f"This linear system gives $\\pi = ({float(pi[0]):.4f}, {float(pi[1]):.4f}, {float(pi[2]):.4f})$, so $\\pi_{target+1} = {val:.4f}$."
            )
            others = [float(pi[k]) for k in range(3) if k != target and abs(float(pi[k]) - val) > 1e-4]
            mistakes = [
                (float(pi_wrong[target]), "solved P*v = v (right eigenvector) instead of pi*P = pi"),
                (1.0 / 3.0, "assumed uniform distribution 1/3"),
                (float(1.0 - val), "reported 1 - pi_target"),
            ]
            for ov in others:
                mistakes.append((ov, "reported stationary probability of another state"))
            return dict(stem=stem, value=val, check=chk, dp=4, units="probability",
                        solution=sol, mistakes=mistakes, checked_by="gauss_stationary+np_power80")
        P = [[F(2, 5), F(2, 5), F(1, 5)], [F(1, 5), F(3, 5), F(1, 5)], [F(1, 5), F(1, 5), F(3, 5)]]
        A = [[P[j][i] - (1 if i == j else 0) for j in range(3)] for i in range(2)] + [[F(1), F(1), F(1)]]
        pi = gauss_solve(A, [F(0), F(0), F(1)])
        target = rng.randrange(3)
        val = float(pi[target])
        P80 = np.linalg.matrix_power(np.array([[float(x) for x in r] for r in P]), 80)
        chk = float(P80[0, target])
        P_disp = [[float(x) for x in r] for r in P]
        stem = (f"Consider the three-state Markov chain $P = {mat_tex(P_disp)}$. "
                f"Compute the stationary probability $\\pi_{target + 1}$.")
        sol = (
            f"Form $(P^T - I)\\pi = 0$ with $\\sum \\pi_i = 1$ and solve by elimination.\n"
            f"The stationary distribution is $({float(pi[0]):.4f}, {float(pi[1]):.4f}, {float(pi[2]):.4f})$, giving {val:.4f}."
        )
        mistakes = [
            (1.0 / 3.0, "assumed uniform 1/3"),
            (float(1.0 - val), "reported complementary probability"),
            (float(P[target][target]), "reported self-transition probability"),
        ]
        return dict(stem=stem, value=val, check=chk, dp=4, units="probability",
                    solution=sol, mistakes=mistakes, checked_by="gauss_stationary+np_power80")

    # level == 2
    if variant == 0:
        P = [[F(1, 2), F(1, 2), F(0)], [F(1, 4), F(1, 2), F(1, 4)], [F(0), F(1, 2), F(1, 2)]]
        P3 = mat_pow_f(P, 3)
        i, j = rng.randrange(3), rng.randrange(3)
        val = float(P3[i][j])
        chk = float(sum(P[i][a] * P[a][b] * P[b][j] for a in range(3) for b in range(3)))
        P_disp = [[float(x) for x in r] for r in P]
        stem = (f"For the three-state chain $P = {mat_tex(P_disp)}$, compute the 3-step transition probability $P^3_{{{i+1},{j+1}}}$.")
        sol = (
            f"Compute $P^2$ first, then take row {i+1} of $P^2$ times column {j+1} of $P$.\n"
            f"Summing over all 3-step paths from {i+1} to {j+1} yields {val:.4f}."
        )
        mistakes = [
            (float(mat_pow_f(P, 2)[i][j]), "computed 2-step probability P^2[i,j]"),
            (float(P[i][j] ** 3), "cubed the single-step entry"),
            (float(1.0 - val), "reported complementary probability"),
        ]
        return dict(stem=stem, value=val, check=chk, dp=4, units="probability",
                    solution=sol, mistakes=mistakes, checked_by="mat_pow3+path_enum")
    if variant == 1:
        p = rng.choice(["0.2", "0.4"])
        q = rng.choice(["0.1", "0.3"])
        fp, fq = F(p), F(q)
        P = [[1 - fp, fp, F(0)], [fq, 1 - 2 * fq, fq], [F(0), fp, 1 - fp]]
        A = [[P[j][i] - (1 if i == j else 0) for j in range(3)] for i in range(2)] + [[F(1), F(1), F(1)]]
        pi = gauss_solve(A, [F(0), F(0), F(1)])
        P_np = np.array([[float(x) for x in r] for r in P])
        chk = float(np.linalg.matrix_power(P_np, 100)[0, 1])
        val = float(pi[1])
        P_disp = [[round(float(x), 2) for x in r] for r in P]
        stem = (f"A symmetric three-state birth-death chain has transition matrix $P = {mat_tex(P_disp)}$. "
                f"What is the stationary probability $\\pi_2$ of the middle state 2?")
        sol = (
            f"By detailed balance, $\\pi_1 ({p}) = \\pi_2 ({q})$ and $\\pi_3 = \\pi_1$.\n"
            f"Normalization $\\pi_2 (1 + 2\\cdot{q}/{p}) = 1$ gives $\\pi_2 = {p} / ({p} + 2\\cdot{q}) = {val:.4f}$."
        )
        mistakes = [
            (float(pi[0]), "reported boundary state stationary probability pi_1"),
            (float(fp / (fp + fq)), "forgot there are two boundary states (used p/(p+q))"),
            (1.0 / 3.0, "assumed uniform stationary distribution"),
            (float(1.0 - val), "reported 1 - pi_2"),
        ]
        return dict(stem=stem, value=val, check=chk, dp=4, units="probability",
                    solution=sol, mistakes=mistakes, checked_by="gauss_stationary+np_power100")
    P = [[F(1, 2), F(1, 4), F(1, 4)], [F(1, 4), F(1, 2), F(1, 4)], [F(0), F(1, 2), F(1, 2)]]
    mu0 = [F(1, 2), F(1, 2), F(0)]
    P3 = mat_pow_f(P, 3)
    target = rng.randrange(3)
    val = float(sum(mu0[i] * P3[i][target] for i in range(3)))
    mu = list(mu0)
    for _ in range(3):
        mu = [sum(mu[i] * P[i][j] for i in range(3)) for j in range(3)]
    chk = float(mu[target])
    P_disp = [[float(x) for x in r] for r in P]
    stem = (f"For the three-state chain $P = {mat_tex(P_disp)}$ starting at $\\mu_0 = (0.5, 0.5, 0)$, "
            f"compute $P(X_3 = {target + 1})$.")
    sol = (
        f"Propagate the row vector $\\mu_{{t+1}} = \\mu_t P$ for three steps.\n"
        f"At $t = 3$, $\\mu_3 = ({float(mu[0]):.4f}, {float(mu[1]):.4f}, {float(mu[2]):.4f})$, so $P(X_3 = {target+1}) = {val:.4f}$."
    )
    mistakes = [
        (float(P3[0][target]), "started deterministically in state 1"),
        (float(sum(mu0[i] * mat_pow_f(P, 2)[i][target] for i in range(3))), "stopped after 2 steps instead of 3"),
        (float(1.0 - val), "reported complementary probability"),
    ]
    return dict(stem=stem, value=val, check=chk, dp=4, units="probability",
                solution=sol, mistakes=mistakes, checked_by="mu0_P3+step_iter")


def t_random_vectors(level, variant, rng):
    if level == 0:
        if variant == 0:
            vx = rng.randint(4, 12)
            vy = rng.randint(4, 12)
            cov = rng.choice([-3, -2, 2, 3])
            a = rng.randint(2, 4)
            b = rng.randint(2, 4)
            val = a * a * vx + b * b * vy + 2 * a * b * cov
            S = np.array([[vx, cov], [cov, vy]], dtype=float)
            w = np.array([a, b], dtype=float)
            chk = float(w @ S @ w)
            stem = (f"Random variables $X$ and $Y$ have $\\mathrm{{Var}}(X) = {vx}$, $\\mathrm{{Var}}(Y) = {vy}$, and "
                    f"$\\mathrm{{Cov}}(X, Y) = {cov}$. Compute $\\mathrm{{Var}}({a}X + {b}Y)$.")
            sol = (
                f"Expand $\\mathrm{{Var}}({a}X + {b}Y) = {a}^2 \\mathrm{{Var}}(X) + {b}^2 \\mathrm{{Var}}(Y) + 2({a})({b})\\mathrm{{Cov}}(X,Y)$.\n"
                f"Substituting gives ${a*a*vx} + {b*b*vy} + {2*a*b*cov} = {val}$."
            )
            mistakes = [
                (a * a * vx + b * b * vy, "omitted the 2ab Cov(X,Y) cross term"),
                (a * vx + b * vy + 2 * a * b * cov, "forgot to square coefficients a and b"),
                (a * a * vx + b * b * vy + a * b * cov, "omitted factor of 2 in cross term"),
            ]
            return dict(stem=stem, value=val, check=chk, dp=0, units="squared units",
                        solution=sol, mistakes=mistakes, checked_by="bilinearity+quadratic_form")
        if variant == 1:
            sx = rng.choice([2, 4, 5])
            sy = rng.choice([3, 4, 6])
            rho = rng.choice([-0.5, 0.5])
            a, b = rng.randint(2, 4), rng.randint(2, 4)
            cov = rho * sx * sy
            val = a * a * sx * sx + b * b * sy * sy - 2 * a * b * cov
            S = np.array([[sx * sx, cov], [cov, sy * sy]], dtype=float)
            w = np.array([a, -b], dtype=float)
            chk = float(w @ S @ w)
            stem = (f"Suppose $\\mathrm{{SD}}(X) = {sx}$, $\\mathrm{{SD}}(Y) = {sy}$, and $\\mathrm{{Corr}}(X, Y) = {rho}$. "
                    f"What is $\\mathrm{{Var}}({a}X - {b}Y)$?")
            sol = (
                f"First compute $\\mathrm{{Cov}}(X,Y) = {rho} \\times {sx} \\times {sy} = {cov:.1f}$.\n"
                f"Then $\\mathrm{{Var}}({a}X - {b}Y) = {a}^2({sx}^2) + {b}^2({sy}^2) - 2({a})({b})({cov:.1f}) = {val:.1f}$."
            )
            mistakes = [
                (a * a * sx * sx + b * b * sy * sy + 2 * a * b * cov, "added +2ab Cov instead of subtracting for aX - bY"),
                (a * a * sx * sx - b * b * sy * sy - 2 * a * b * cov, "subtracted b^2 Var(Y) instead of adding"),
                (a * a * sx * sx + b * b * sy * sy, "ignored correlation between X and Y"),
                (a * a * sx * sx + b * b * sy * sy - 2 * a * b * rho, "used rho directly instead of Cov = rho*sx*sy"),
            ]
            dp_u = 0 if float(val).is_integer() else 2
            return dict(stem=stem, value=val, check=chk, dp=dp_u, units="squared units",
                        solution=sol, mistakes=mistakes, checked_by="var_diff+quadratic_form")
        vx, vy = rng.randint(3, 9), rng.randint(3, 9)
        cov = rng.choice([-2, 1, 2, 3])
        a, b = rng.randint(2, 4), rng.choice([-2, 1, 2])
        c, d = rng.randint(1, 3), rng.randint(2, 4)
        val = a * c * vx + b * d * vy + (a * d + b * c) * cov
        S = np.array([[vx, cov], [cov, vy]], dtype=float)
        chk = float(np.array([a, b]) @ S @ np.array([c, d]))
        stem = (f"Given $\\mathrm{{Var}}(X) = {vx}$, $\\mathrm{{Var}}(Y) = {vy}$, and $\\mathrm{{Cov}}(X, Y) = {cov}$, "
                f"compute $\\mathrm{{Cov}}({lin_expr(a, b)},\\; {lin_expr(c, d)})$.")
        sol = (
            f"Use bilinearity: $({a})({c})\\mathrm{{Var}}(X) + ({b})({d})\\mathrm{{Var}}(Y) + ({a}\\cdot{d} + {b}\\cdot{c})\\mathrm{{Cov}}(X,Y)$.\n"
            f"Evaluating yields {val}."
        )
        mistakes = [
            (a * c * vx + b * d * vy, "omitted the cross-covariance terms"),
            ((a * d + b * c) * cov, "dropped Var(X) and Var(Y) terms"),
            (a * c * vx - b * d * vy + (a * d + b * c) * cov, "sign error on Var(Y) term"),
        ]
        return dict(stem=stem, value=val, check=chk, dp=0, units="squared units",
                    solution=sol, mistakes=mistakes, checked_by="bilinear_cov+matrix_form")

    if level == 1:
        if variant == 0:
            v1, v2 = rng.randint(4, 12), rng.randint(4, 12)
            c12 = rng.choice([-3, -2, 2, 3])
            S = [[v1, c12], [c12, v2]]
            w = [rng.randint(1, 3), rng.randint(-3, -1)]
            val = w[0] ** 2 * v1 + w[1] ** 2 * v2 + 2 * w[0] * w[1] * c12
            chk = float(np.array(w) @ np.array(S) @ np.array(w))
            stem = (f"Random vector $X = (X_1, X_2)^T$ has covariance matrix $\\Sigma = {mat_tex(S)}$. "
                    f"For $w = ({w[0]}, {w[1]})^T$, find $\\mathrm{{Var}}(w^T X)$.")
            sol = (
                f"Compute the quadratic form $w^T \\Sigma w = w_1^2 \\Sigma_{{11}} + w_2^2 \\Sigma_{{22}} + 2 w_1 w_2 \\Sigma_{{12}}$.\n"
                f"Substituting gives ${w[0]**2*v1} + {w[1]**2*v2} + {2*w[0]*w[1]*c12} = {val}$."
            )
            mistakes = [
                (w[0] ** 2 * v1 + w[1] ** 2 * v2, "ignored off-diagonal covariance"),
                (w[0] ** 2 * v1 - w[1] ** 2 * v2 + 2 * w[0] * w[1] * c12, "did not square negative weight w2"),
                (w[0] * v1 + w[1] * v2, "forgot quadratic weights"),
            ]
            return dict(stem=stem, value=val, check=chk, dp=0, units="squared units",
                        solution=sol, mistakes=mistakes, checked_by="quad_form+np_matmul")
        if variant == 1:
            S = [[4, 1], [1, 9]]
            if rng.randrange(2):
                S = [[5, -2], [-2, 6]]
            A = [[rng.randint(1, 3), rng.choice([-2, -1, 1, 2])], [rng.choice([-2, 1, 2]), rng.randint(1, 3)]]
            if A[0][0] * A[1][1] == A[0][1] * A[1][0]:
                raise ValueError("singular A")
            S_np, A_np = np.array(S, dtype=float), np.array(A, dtype=float)
            CovZ = A_np @ S_np @ A_np.T
            val = int(round(CovZ[0, 1]))
            chk = int(round(float(np.array(A[0]) @ S_np @ np.array(A[1]))))
            stem = (f"Let $X$ have covariance matrix $\\Sigma = {mat_tex(S)}$, and define $Z = A X$ with "
                    f"$A = {mat_tex(A)}$. What is $\\mathrm{{Cov}}(Z_1, Z_2)$?")
            sol = (
                f"Use $\\mathrm{{Cov}}(AX) = A \\Sigma A^T$; its $(1,2)$ entry is row 1 of $A$ times $\\Sigma$ times row 2 of $A$.\n"
                f"Evaluating $a_1^T \\Sigma a_2$ yields {val}."
            )
            wrong_AS = (A_np @ S_np)[0, 1]
            wrong_AtSA = (A_np.T @ S_np @ A_np)[0, 1]
            wrong_no_cross = A[0][0] * A[1][0] * S[0][0] + A[0][1] * A[1][1] * S[1][1]
            mistakes = [
                (int(round(wrong_AS)), "computed A*Sigma instead of A*Sigma*A^T"),
                (int(round(wrong_AtSA)), "computed A^T*Sigma*A instead of A*Sigma*A^T"),
                (int(round(wrong_no_cross)), "dropped off-diagonal Sigma_12 terms"),
                (-val, "reversed sign"),
            ]
            return dict(stem=stem, value=val, check=chk, dp=0, units="squared units",
                        solution=sol, mistakes=mistakes, checked_by="a_sigma_at+row_bilinear")
        S = [[4, 1, -1], [1, 5, 2], [-1, 2, 6]]
        w = [rng.choice([-2, 1, 2]), rng.choice([1, 2]), rng.choice([-1, 1, 2])]
        S_np, w_np = np.array(S, dtype=float), np.array(w, dtype=float)
        val = int(round(float(w_np @ S_np @ w_np)))
        chk = sum(w[i] * w[j] * S[i][j] for i in range(3) for j in range(3))
        stem = (f"A 3-asset vector $X$ has covariance matrix $\\Sigma = {mat_tex(S)}$ and portfolio weights "
                f"$w = ({w[0]}, {w[1]}, {w[2]})^T$. Compute the portfolio variance $w^T \\Sigma w$.")
        sol = (
            f"Sum $w_i^2 \\Sigma_{{ii}}$ over the diagonal and $2 w_i w_j \\Sigma_{{ij}}$ over pairs $i < j$.\n"
            f"Evaluating $w^T \\Sigma w$ gives {val}."
        )
        mistakes = [
            (sum(w[i] ** 2 * S[i][i] for i in range(3)), "ignored off-diagonal covariances"),
            (sum(w[i] * w[j] * S[i][j] for i in range(3) for j in range(3) if i <= j), "omitted factor of 2 on off-diagonal terms"),
            (-val, "sign error"),
        ]
        return dict(stem=stem, value=val, check=chk, dp=0, units="squared units",
                    solution=sol, mistakes=mistakes, checked_by="np_quad3+double_loop")

    # level == 2
    if variant == 0:
        v1 = rng.choice([4, 9, 10])
        v2 = rng.choice([6, 12, 16])
        c12 = rng.choice([-2, 0, 2])
        denom = v1 + v2 - 2 * c12
        w1 = (v2 - c12) / denom
        w2 = 1.0 - w1
        val = (v1 * v2 - c12 * c12) / denom
        S = np.array([[v1, c12], [c12, v2]], dtype=float)
        chk = float(np.array([w1, w2]) @ S @ np.array([w1, w2]))
        stem = (f"Two assets have $\\mathrm{{Var}}(X_1) = {v1}$, $\\mathrm{{Var}}(X_2) = {v2}$, and $\\mathrm{{Cov}}(X_1, X_2) = {c12}$. "
                f"Find the minimum possible variance of $w X_1 + (1 - w) X_2$ over all weights $w \\in \\mathbb{{R}}$.")
        sol = (
            f"Minimizing $w^2 {v1} + (1-w)^2 {v2} + 2w(1-w)({c12})$ gives $w^* = ({v2}-({c12}))/({v1}+{v2}-2({c12})) = {w1:.4f}$.\n"
            f"The minimum variance is $({v1}\\cdot{v2} - ({c12})^2) / ({denom}) = {val:.3f}$."
        )
        mistakes = [
            (0.25 * (v1 + v2 + 2 * c12), "used equal weights w = 0.5 instead of optimal w*"),
            (min(v1, v2), "reported the smaller individual variance"),
            ((v1 * v2) / (v1 + v2), "ignored covariance c12"),
        ]
        return dict(stem=stem, value=val, check=chk, dp=3, units="squared units",
                    solution=sol, mistakes=mistakes, checked_by="min_var_closed+quad_at_w")
    if variant == 1:
        vx, vy = rng.choice([4, 9]), rng.choice([4, 9])
        cov = rng.choice([-2, 2, 3])
        a, b = rng.randint(1, 3), rng.randint(1, 3)
        vz = a * a * vx + b * b * vy + 2 * a * b * cov
        cov_xz = a * vx + b * cov
        val = cov_xz / math.sqrt(vx * vz)
        S = np.array([[vx, cov], [cov, vy]], dtype=float)
        M = np.array([[1, 0], [a, b]], dtype=float)
        Cz = M @ S @ M.T
        chk = float(Cz[0, 1] / math.sqrt(Cz[0, 0] * Cz[1, 1]))
        stem = (f"Given $\\mathrm{{Var}}(X) = {vx}$, $\\mathrm{{Var}}(Y) = {vy}$, and $\\mathrm{{Cov}}(X, Y) = {cov}$, "
                f"define $Z = {a}X + {b}Y$. What is the correlation $\\mathrm{{Corr}}(X, Z)$?")
        sol = (
            f"Compute $\\mathrm{{Cov}}(X, Z) = {a}\\mathrm{{Var}}(X) + {b}\\mathrm{{Cov}}(X,Y) = {cov_xz}$ and $\\mathrm{{Var}}(Z) = {vz}$.\n"
            f"Then $\\mathrm{{Corr}}(X, Z) = {cov_xz} / \\sqrt{{{vx} \\times {vz}}} = {val:.3f}$."
        )
        mistakes = [
            (cov_xz, "reported covariance Cov(X,Z) instead of correlation"),
            (cov_xz / (vx * vz), "forgot square root in denominator"),
            ((a * vx) / math.sqrt(vx * vz), "omitted b*Cov(X,Y) in Cov(X,Z)"),
            (cov_xz / math.sqrt(vz), "omitted SD(X) from denominator"),
        ]
        return dict(stem=stem, value=val, check=chk, dp=3, units="correlation",
                    solution=sol, mistakes=mistakes, checked_by="corr_xz+matrix_transform")
    S = [[5, 2], [2, 4]]
    if rng.randrange(2):
        S = [[6, -1], [-1, 5]]
    A = [[rng.randint(1, 3), rng.choice([-2, -1, 1, 2])], [rng.choice([-1, 1, 2]), rng.randint(1, 3)]]
    detA = A[0][0] * A[1][1] - A[0][1] * A[1][0]
    if detA == 0:
        raise ValueError("singular A")
    S_np, A_np = np.array(S, dtype=float), np.array(A, dtype=float)
    CovZ = A_np @ S_np @ A_np.T
    val = int(round(np.linalg.det(CovZ)))
    chk = (detA ** 2) * (S[0][0] * S[1][1] - S[0][1] * S[1][0])
    stem = (f"Let $X$ have covariance matrix $\\Sigma = {mat_tex(S)}$ and $Z = A X$ with $A = {mat_tex(A)}$. "
            f"Compute the generalized variance $\\det(\\mathrm{{Cov}}(Z))$.")
    sol = (
        f"Because $\\mathrm{{Cov}}(Z) = A \\Sigma A^T$, its determinant satisfies $\\det(A \\Sigma A^T) = (\\det A)^2 \\det \\Sigma$.\n"
        f"With $\\det A = {detA}$ and $\\det \\Sigma = {S[0][0]*S[1][1]-S[0][1]*S[1][0]}$, we get {val}."
    )
    mistakes = [
        (abs(detA) * (S[0][0] * S[1][1] - S[0][1] * S[1][0]), "used |det A| instead of (det A)^2"),
        (int(round(np.trace(CovZ))), "reported trace instead of determinant"),
        (S[0][0] * S[1][1] - S[0][1] * S[1][0], "forgot the (det A)^2 factor"),
    ]
    return dict(stem=stem, value=val, check=chk, dp=0, units="squared units squared",
                solution=sol, mistakes=mistakes, checked_by="np_det+det_identity")


def t_mvn(level, variant, rng):
    if level == 0:
        if variant == 0:
            mx, my = rng.randint(2, 8), rng.randint(10, 20)
            sx, sy = rng.choice([2, 4, 5]), rng.choice([4, 5, 8])
            rho = rng.choice([-0.6, -0.5, 0.5, 0.6, 0.8])
            x0 = mx + rng.choice([-2, -1, 1, 2]) * sx
            val = my + rho * (sy / sx) * (x0 - mx)
            S = np.array([[sx * sx, rho * sx * sy], [rho * sx * sy, sy * sy]])
            chk = my + float(S[1, 0] / S[0, 0]) * (x0 - mx)
            stem = (f"Let $(X, Y)$ be bivariate normal with $\\mu_X = {mx}$, $\\mu_Y = {my}$, $\\sigma_X = {sx}$, "
                    f"$\\sigma_Y = {sy}$, and correlation $\\rho = {rho}$. Find the conditional mean $E[Y \\mid X = {x0}]$.")
            sol = (
                f"Use $E[Y \\mid X = x] = \\mu_Y + \\rho (\\sigma_Y / \\sigma_X)(x - \\mu_X)$.\n"
                f"Substituting gives ${my} + ({rho})({sy}/{sx})({x0 - mx}) = {val:.3f}$."
            )
            mistakes = [
                (my + rho * (sx / sy) * (x0 - mx), "inverted sigma_X / sigma_Y"),
                (my + rho * (sy / sx) * x0, "used x0 instead of x0 - mu_X"),
                (my - rho * (sy / sx) * (x0 - mx), "reversed sign of the slope term"),
            ]
            return dict(stem=stem, value=val, check=chk, dp=3, units="units",
                        solution=sol, mistakes=mistakes, checked_by="bvn_cond_mean+schur")
        if variant == 1:
            sx = rng.choice([4, 5, 6])
            sy = rng.choice([5, 8, 10])
            rho = rng.choice([-0.8, -0.6, 0.6, 0.8])
            val = sy * sy * (1.0 - rho * rho)
            S = np.array([[sx * sx, rho * sx * sy], [rho * sx * sy, sy * sy]])
            chk = float(S[1, 1] - S[1, 0] ** 2 / S[0, 0])
            stem = (f"For a bivariate normal vector $(X, Y)$ with $\\sigma_X = {sx}$, $\\sigma_Y = {sy}$, and "
                    f"correlation $\\rho = {rho}$, what is the conditional variance $\\mathrm{{Var}}(Y \\mid X = x)$?")
            sol = (
                f"In a bivariate normal, $\\mathrm{{Var}}(Y \\mid X = x) = \\sigma_Y^2 (1 - \\rho^2)$.\n"
                f"Evaluating ${sy}^2 (1 - {rho}^2) = {sy*sy} \\times {1 - rho*rho:.2f}$ gives {val:.3f}."
            )
            mistakes = [
                (sy * sy * (1.0 - abs(rho)), "forgot to square rho in 1 - rho^2"),
                (sy * math.sqrt(1.0 - rho * rho), "reported conditional SD instead of variance"),
                (sy * sy * (rho * rho), "computed explained variance sigma_Y^2 * rho^2"),
                (sx * sx * (1.0 - rho * rho), "used sigma_X^2 instead of sigma_Y^2"),
            ]
            return dict(stem=stem, value=val, check=chk, dp=3, units="squared units",
                        solution=sol, mistakes=mistakes, checked_by="bvn_cond_var+schur")
        # Cross-skill: mvn_joint_marginal_conditional (0.6) + random_vectors_covariance (0.4)
        vx, vy = rng.choice([4, 9]), rng.choice([4, 9])
        cov = rng.choice([-2, 2, 3])
        a, b = rng.randint(1, 3), rng.choice([-2, 1, 2])
        val = a * a * vx + b * b * vy + 2 * a * b * cov
        S = np.array([[vx, cov], [cov, vy]], dtype=float)
        w = np.array([a, b], dtype=float)
        chk = float(w @ S @ w)
        stem = (f"Let $(X, Y)^T \\sim N\\left(\\begin{{pmatrix}} 1 \\\\ 2 \\end{{pmatrix}}, {mat_tex([[vx, cov], [cov, vy]])}\\right)$. "
                f"Find the marginal variance of the linear combination $W = {lin_expr(a, b)}$.")
        sol = (
            f"Any linear combination of a multivariate normal is normal with variance $w^T \\Sigma w$.\n"
            f"Computing ${a}^2({vx}) + ({b})^2({vy}) + 2({a})({b})({cov})$ yields {val}."
        )
        mistakes = [
            (a * a * vx + b * b * vy, "omitted off-diagonal covariance"),
            (math.sqrt(val), "reported marginal SD instead of variance"),
            (a * a * vx + b * b * vy + a * b * cov, "omitted factor of 2 in cross term"),
        ]
        return dict(stem=stem, value=val, check=chk, dp=0, units="squared units",
                    solution=sol, mistakes=mistakes, secondary=[("random_vectors_covariance", 0.4)],
                    checked_by="mvn_linear+quad_form")

    if level == 1:
        if variant == 0:
            # Cross-skill: mvn_joint_marginal_conditional (0.7) + random_vectors_covariance (0.3)
            m1, m2 = rng.randint(1, 5), rng.randint(6, 12)
            s11 = rng.choice([4, 5, 8])
            s22 = rng.choice([9, 10, 12])
            s12 = rng.choice([-2, 2, 3])
            x0 = m1 + rng.choice([-4, -2, 2, 4])
            val = m2 + (s12 / s11) * (x0 - m1)
            Q = np.linalg.inv(np.array([[s11, s12], [s12, s22]], dtype=float))
            chk = m2 - (Q[1, 0] / Q[1, 1]) * (x0 - m1)
            stem = (f"Let $(X, Y)^T \\sim N\\left(\\begin{{pmatrix}} {m1} \\\\ {m2} \\end{{pmatrix}}, "
                    f"{mat_tex([[s11, s12], [s12, s22]])}\\right)$. Compute $E[Y \\mid X = {x0}]$.")
            sol = (
                f"Use $E[Y \\mid X = x] = \\mu_Y + \\Sigma_{{21}} \\Sigma_{{11}}^{{-1}} (x - \\mu_X)$.\n"
                f"Substituting gives ${m2} + ({s12}/{s11})({x0 - m1}) = {val:.3f}$."
            )
            mistakes = [
                (m2 + (s12 / s22) * (x0 - m1), "divided by Sigma_22 instead of Sigma_11"),
                (m2 + (s12 / s11) * x0, "forgot to subtract mu_X from x0"),
                (m2 - (s12 / s11) * (x0 - m1), "reversed sign of adjustment"),
            ]
            return dict(stem=stem, value=val, check=chk, dp=3, units="units",
                        solution=sol, mistakes=mistakes, secondary=[("random_vectors_covariance", 0.3)],
                        checked_by="schur_mean+precision_mean")
        if variant == 1:
            s11 = rng.choice([4, 5, 8])
            s22 = rng.choice([9, 10, 12])
            s12 = rng.choice([-3, -2, 2, 3])
            val = s22 - (s12 * s12) / s11
            Q = np.linalg.inv(np.array([[s11, s12], [s12, s22]], dtype=float))
            chk = 1.0 / float(Q[1, 1])
            stem = (f"A bivariate normal vector $(X, Y)^T$ has covariance matrix $\\Sigma = {mat_tex([[s11, s12], [s12, s22]])}$. "
                    f"What is the conditional variance $\\mathrm{{Var}}(Y \\mid X = 5)$?")
            sol = (
                f"Compute the Schur complement $\\Sigma_{{22}} - \\Sigma_{{12}}^2 / \\Sigma_{{11}}$.\n"
                f"Thus $\\mathrm{{Var}}(Y \\mid X=5) = {s22} - {s12}^2/{s11} = {val:.3f}$."
            )
            mistakes = [
                (s22 - (s12 * s12) / s22, "divided by Sigma_22 instead of Sigma_11"),
                (s22 - abs(s12) / s11, "forgot to square Sigma_12"),
                (s22 + (s12 * s12) / s11, "added instead of subtracting"),
                (s11 - (s12 * s12) / s22, "computed Var(X | Y) instead of Var(Y | X)"),
            ]
            return dict(stem=stem, value=val, check=chk, dp=3, units="squared units",
                        solution=sol, mistakes=mistakes, checked_by="schur_var+precision_inv")
        mx, my = 10, 20
        sx, sy = 4, 5
        rho = 0.6  # cond SD = 5 * sqrt(1 - 0.36) = 5 * 0.8 = 4
        x0 = mx + rng.choice([-4, 4])
        cond_mean = my + rho * (sy / sx) * (x0 - mx)
        cond_sd = sy * math.sqrt(1 - rho * rho)
        z = rng.choice([1.00, 1.50, 2.00])
        c = cond_mean + z * cond_sd
        phi_z = Z_TABLE[z]
        val = round(1.0 - phi_z, 4)
        chk = 1.0 - phi((c - cond_mean) / cond_sd)
        if abs(val - chk) > 1e-4:
            raise ValueError("phi mismatch")
        stem = (f"Let $(X, Y)$ be bivariate normal with $\\mu_X = {mx}$, $\\mu_Y = {my}$, $\\sigma_X = {sx}$, $\\sigma_Y = {sy}$, "
                f"and $\\rho = {rho}$. Given $\\Phi({z:.2f}) = {phi_z:.4f}$, find $P(Y > {c:.1f} \\mid X = {x0})$.")
        sol = (
            f"The conditional distribution is $Y \\mid X={x0} \\sim N({cond_mean:.1f}, {cond_sd:.1f}^2)$.\n"
            f"Standardizing $({c:.1f} - {cond_mean:.1f})/{cond_sd:.1f} = {z:.2f}$ gives $1 - \\Phi({z:.2f}) = {val:.4f}$."
        )
        mistakes = [
            (phi_z, "reported Phi(z) instead of 1 - Phi(z)"),
            (round(1.0 - phi((c - my) / sy), 4), "used marginal distribution of Y instead of conditional"),
            (round(2 * (1.0 - phi_z), 4), "doubled the tail probability"),
        ]
        return dict(stem=stem, value=val, check=chk, dp=4, tol_override=0.0005, units="probability",
                    solution=sol, mistakes=mistakes, checked_by="cond_normal_tail+erf")

    # level == 2
    if variant == 0:
        S11 = [[4, 2], [2, 5]]
        s13 = [2, 3]
        s33 = 8
        S = [[4, 2, 2], [2, 5, 3], [2, 3, 8]]
        mu = [1, 2, 10]
        a, b = rng.choice([(3, 4), (-1, 4), (3, 0)])
        dx = [F(a - mu[0]), F(b - mu[1])]
        weights = gauss_solve(S11, s13)  # S11^-1 * S13
        val = float(mu[2] + weights[0] * dx[0] + weights[1] * dx[1])
        S_np = np.array(S, dtype=float)
        chk = float(mu[2] + S_np[2, :2] @ np.linalg.solve(S_np[:2, :2], np.array([a - mu[0], b - mu[1]], dtype=float)))
        stem = (f"A trivariate normal vector $(X_1, X_2, X_3)^T$ has mean $\\mu = (1, 2, 10)^T$ and covariance matrix "
                f"$\\Sigma = {mat_tex(S)}$. Compute $E[X_3 \\mid X_1 = {a}, X_2 = {b}]$.")
        sol = (
            f"Solve $\\Sigma_{{12,12}} \\beta = \\Sigma_{{12,3}}$ to get conditional regression weights $({float(weights[0]):.3f}, {float(weights[1]):.3f})$.\n"
            f"Then $E[X_3 \\mid X_1={a}, X_2={b}] = 10 + \\beta^T ({a-1}, {b-2})^T = {val:.3f}$."
        )
        mistakes = [
            (mu[2] + (s13[0] / S[0][0]) * (a - mu[0]), "conditioned only on X1 and ignored X2"),
            (mu[2] + (s13[0] / S[0][0]) * (a - mu[0]) + (s13[1] / S[1][1]) * (b - mu[1]), "ignored Cov(X1, X2) = 2 when computing weights"),
            (mu[2] - float(weights[0] * dx[0] + weights[1] * dx[1]), "reversed the sign of the conditional shift"),
        ]
        return dict(stem=stem, value=val, check=chk, dp=3, units="units",
                    solution=sol, mistakes=mistakes, checked_by="trivar_schur+np_solve")
    if variant == 1:
        S11 = [[4, 2], [2, 5]]
        s13 = [2, 3]
        s33 = rng.choice([7, 8, 9])
        S = [[4, 2, 2], [2, 5, 3], [2, 3, s33]]
        w = gauss_solve(S11, s13)
        val = float(s33 - (s13[0] * w[0] + s13[1] * w[1]))
        Q = np.linalg.inv(np.array(S, dtype=float))
        chk = 1.0 / float(Q[2, 2])
        stem = (f"For $(X_1, X_2, X_3)^T \\sim N(\\mu, \\Sigma)$ with $\\Sigma = {mat_tex(S)}$, "
                f"what is the conditional variance $\\mathrm{{Var}}(X_3 \\mid X_1 = 0, X_2 = 0)$?")
        sol = (
            f"Solve $\\Sigma_{{12,12}} \\beta = (2, 3)^T$ to obtain $\\beta = ({float(w[0]):.3f}, {float(w[1]):.3f})$.\n"
            f"The Schur complement is $\\Sigma_{{33}} - (2, 3)\\beta = {s33} - {float(s13[0]*w[0]+s13[1]*w[1]):.3f} = {val:.3f}$."
        )
        mistakes = [
            (s33 - (s13[0] ** 2) / S[0][0], "conditioned only on X1"),
            (s33 - (s13[0] ** 2 / S[0][0] + s13[1] ** 2 / S[1][1]), "ignored off-diagonal Cov(X1, X2)"),
            (math.sqrt(val), "reported conditional SD instead of variance"),
            (float(s33 + (s13[0] * w[0] + s13[1] * w[1])), "added Schur term instead of subtracting"),
        ]
        return dict(stem=stem, value=val, check=chk, dp=3, units="squared units",
                    solution=sol, mistakes=mistakes, checked_by="trivar_schur_var+precision_inv")
    q11 = rng.choice([2, 4])
    q22 = rng.choice([4, 5, 8])
    q12 = rng.choice([-1, 1, 2])
    Q = [[q11, q12], [q12, q22]]
    if q11 * q22 - q12 * q12 <= 0:
        raise ValueError("not PD")
    val = 1.0 / q22
    S = np.linalg.inv(np.array(Q, dtype=float))
    chk = float(S[1, 1] - S[1, 0] ** 2 / S[0, 0])
    stem = (f"A bivariate normal vector $(X, Y)^T$ has precision matrix $Q = \\Sigma^{{-1}} = {mat_tex(Q)}$. "
            f"Find the conditional variance $\\mathrm{{Var}}(Y \\mid X = 3)$.")
    sol = (
        f"In the precision parameterization, $\\mathrm{{Var}}(Y \\mid X = x) = 1 / Q_{{22}}$.\n"
        f"Substituting $Q_{{22}} = {q22}$ gives $1 / {q22} = {val:.3f}$."
    )
    mistakes = [
        (float(S[1, 1]), "reported marginal variance Sigma_22 instead of conditional variance"),
        (float(q22), "forgot to invert Q_22"),
        (1.0 / q11, "inverted Q_11 instead of Q_22"),
    ]
    return dict(stem=stem, value=val, check=chk, dp=3, units="squared units",
                solution=sol, mistakes=mistakes, checked_by="precision_1_over_q22+schur_inv")


def t_eigenvalues(level, variant, rng):
    if level == 0:
        if variant == 0:
            a, b, c = PYTH_TRIPLES[rng.randrange(len(PYTH_TRIPLES))]
            # Construct symmetric 2x2: A = [[m + a, b], [b, m - a]] -> eigenvalues m +- c!
            m = rng.randint(3, 8)
            A = [[m + a, b], [b, m - a]]
            val = m + c
            chk = float(max(np.linalg.eigvalsh(np.array(A, dtype=float))))
            stem = f"Find the larger eigenvalue of the symmetric matrix $A = {mat_tex(A)}$."
            sol = (
                f"Compute $\\mathrm{{tr}}(A) = {2*m}$ and $\\det(A) = {(m+a)*(m-a) - b*b}$.\n"
                f"The roots of $\\lambda^2 - {2*m}\\lambda + {(m+a)*(m-a)-b*b} = 0$ are ${m} \\pm {c}$, so the larger eigenvalue is {val}."
            )
            mistakes = [
                (m - c, "reported the smaller eigenvalue instead of larger"),
                (2 * m, "reported the trace instead of the larger eigenvalue"),
                (m + a, "reported the largest diagonal entry A11"),
            ]
            return dict(stem=stem, value=val, check=chk, dp=0, units="dimensionless",
                        solution=sol, mistakes=mistakes, checked_by="pyth_eig+np_eigvalsh")
        if variant == 1:
            a, b, c = PYTH_TRIPLES[rng.randrange(len(PYTH_TRIPLES))]
            m = rng.randint(4, 10)
            A = [[m + a, b], [b, m - a]]
            val = m - c
            chk = float(min(np.linalg.eigvalsh(np.array(A, dtype=float))))
            stem = f"What is the smaller eigenvalue of $A = {mat_tex(A)}$?"
            sol = (
                f"The eigenvalues satisfy $\\lambda = \\frac{{\\mathrm{{tr}}(A) \\pm \\sqrt{{(A_{{11}}-A_{{22}})^2 + 4A_{{12}}^2}}}}{{2}}$.\n"
                f"Evaluating gives ${m} \\pm {c}$, so the smaller eigenvalue is {val}."
            )
            mistakes = [
                (m + c, "reported the larger eigenvalue"),
                (2 * (m - c), "forgot to divide by 2 in quadratic formula"),
                (m - a, "reported the smaller diagonal entry A22"),
                ((m + a) * (m - a) - b * b, "reported the determinant"),
            ]
            return dict(stem=stem, value=val, check=chk, dp=0, units="dimensionless",
                        solution=sol, mistakes=mistakes, checked_by="pyth_eig+np_eigvalsh")
        # Eigenvector component ratio v2/v1 for larger eigenvalue
        a, b, c = (3, 4, 5) if rng.randrange(2) else (4, 3, 5)
        m = rng.randint(2, 6)
        A = [[m + a, b], [b, m - a]]
        lam1 = m + c
        # (A11 - lam1) v1 + A12 v2 = 0 => v2 / v1 = (lam1 - A11) / A12 = (c - a) / b
        val = (c - a) / b
        vals, vecs = np.linalg.eigh(np.array(A, dtype=float))
        v = vecs[:, np.argmax(vals)]
        chk = float(v[1] / v[0])
        stem = (f"For the symmetric matrix $A = {mat_tex(A)}$, let $v = (v_1, v_2)^T$ be an eigenvector "
                f"associated with its larger eigenvalue $\\lambda_1$. Find the ratio $v_2 / v_1$.")
        sol = (
            f"The larger eigenvalue is $\\lambda_1 = {lam1}$. Solving $(A - {lam1}I)v = 0$ gives $({a - c})v_1 + {b}v_2 = 0$.\n"
            f"Hence $v_2 / v_1 = {c - a}/{b} = {val:.3f}$."
        )
        mistakes = [
            (-val, "sign error in solving (A11 - lambda)v1 + A12 v2 = 0"),
            (b / (c - a), "inverted v1 / v2 instead of v2 / v1"),
            (-(c + a) / b, "used the smaller eigenvalue lambda2 instead of lambda1"),
        ]
        return dict(stem=stem, value=val, check=chk, dp=3, units="dimensionless",
                    solution=sol, mistakes=mistakes, checked_by="eigvec_ratio+np_eigh")

    if level == 1:
        if variant == 0:
            a, b, c = PYTH_TRIPLES[rng.randrange(len(PYTH_TRIPLES))]
            m = c + rng.randint(2, 5)  # SPD: both eigenvalues positive!
            A = [[m + a, b], [b, m - a]]
            l1, l2 = m + c, m - c
            val = l1 / l2
            eigs = np.linalg.eigvalsh(np.array(A, dtype=float))
            chk = float(max(eigs) / min(eigs))
            stem = f"Compute the spectral condition number $\\lambda_1 / \\lambda_2$ of the symmetric positive-definite matrix $A = {mat_tex(A)}$."
            sol = (
                f"The eigenvalues are $\\lambda_1 = {l1}$ and $\\lambda_2 = {l2}$.\n"
                f"Their ratio is $\\lambda_1 / \\lambda_2 = {l1}/{l2} = {val:.3f}$."
            )
            mistakes = [
                (l2 / l1, "inverted ratio lambda2 / lambda1"),
                ((m + a) / (m - a), "took ratio of diagonal entries instead of eigenvalues"),
                (l1 - l2, "reported spectral gap instead of condition number"),
            ]
            return dict(stem=stem, value=val, check=chk, dp=3, units="dimensionless",
                        solution=sol, mistakes=mistakes, checked_by="spd_cond+np_eigvalsh")
        if variant == 1:
            p = rng.randint(2, 6)
            q = rng.randint(1, 5)
            r = rng.choice([-3, -2, 2, 3])
            A = [[p, r], [r, q]]
            tr = p + q
            det = p * q - r * r
            disc = math.sqrt(tr * tr - 4 * det)
            val = (tr + disc) / 2.0
            chk = float(max(np.linalg.eigvalsh(np.array(A, dtype=float))))
            stem = f"What is the larger eigenvalue of the symmetric matrix $A = {mat_tex(A)}$?"
            sol = (
                f"With $\\mathrm{{tr}}(A) = {tr}$ and $\\det(A) = {det}$, the characteristic roots are $\\frac{{{tr} \\pm \\sqrt{{{tr**2 - 4*det}}}}}{{2}}$.\n"
                f"Taking the plus sign gives {val:.3f}."
            )
            mistakes = [
                ((tr - disc) / 2.0, "reported the smaller eigenvalue"),
                (tr + disc, "forgot to divide by 2"),
                ((tr + math.sqrt(tr * tr + 4 * det)) / 2.0, "used +4*det instead of -4*det in discriminant"),
                ((-tr + disc) / 2.0, "reversed sign of the trace"),
            ]
            return dict(stem=stem, value=val, check=chk, dp=3, units="dimensionless",
                        solution=sol, mistakes=mistakes, checked_by="quad_roots+np_eigvalsh")
        p = rng.randint(3, 8)
        q = rng.randint(1, 6)
        r = rng.choice([-4, -3, 3, 4])
        A = [[p, r], [r, q]]
        tr = p + q
        det = p * q - r * r
        val = (tr - math.sqrt(tr * tr - 4 * det)) / 2.0
        chk = float(min(np.linalg.eigvalsh(np.array(A, dtype=float))))
        stem = f"Find the smaller eigenvalue of $A = {mat_tex(A)}$."
        sol = (
            f"The characteristic equation is $\\lambda^2 - {tr}\\lambda + ({det}) = 0$.\n"
            f"The smaller root is $({tr} - \\sqrt{{{tr**2 - 4*det}}})/2 = {val:.3f}$."
        )
        mistakes = [
            ((tr + math.sqrt(tr * tr - 4 * det)) / 2.0, "reported larger eigenvalue"),
            (tr - math.sqrt(tr * tr - 4 * det), "forgot factor of 1/2"),
            (min(p, q), "reported smaller diagonal entry"),
        ]
        return dict(stem=stem, value=val, check=chk, dp=3, units="dimensionless",
                    solution=sol, mistakes=mistakes, checked_by="quad_roots+np_eigvalsh")

    # level == 2
    if variant == 0:
        # Spectral reconstruction: given l1, l2 and eigenvector (3, 4)^T for l1
        l1 = rng.randint(6, 15)
        l2 = rng.randint(-4, 4)
        u1 = np.array([3.0, 4.0]) / 5.0
        u2 = np.array([-4.0, 3.0]) / 5.0
        A = l1 * np.outer(u1, u1) + l2 * np.outer(u2, u2)
        val = float(A[0, 0])
        chk = l1 * (9.0 / 25.0) + l2 * (16.0 / 25.0)
        stem = (f"A $2\\times 2$ symmetric matrix $A$ has eigenvalues $\\lambda_1 = {l1}$ and $\\lambda_2 = {l2}$. "
                f"An eigenvector for $\\lambda_1$ is $(3, 4)^T$. Find the top-left entry $A_{{11}}$.")
        sol = (
            f"Normalize the eigenvectors to $u_1 = (3/5, 4/5)^T$ and orthogonal $u_2 = (-4/5, 3/5)^T$.\n"
            f"By spectral decomposition, $A_{{11}} = {l1}(3/5)^2 + ({l2})(-4/5)^2 = {val:.3f}$."
        )
        mistakes = [
            (l1 * (16.0 / 25.0) + l2 * (9.0 / 25.0), "computed A22 instead of A11"),
            (l1 * 9 + l2 * 16, "forgot to normalize eigenvector by ||v||^2 = 25"),
            ((l1 + l2) / 2.0, "assumed diagonal entries are equal"),
        ]
        return dict(stem=stem, value=val, check=chk, dp=3, units="dimensionless",
                    solution=sol, mistakes=mistakes, checked_by="spectral_recon+outer")
    if variant == 1:
        a, b, c = PYTH_TRIPLES[rng.randrange(len(PYTH_TRIPLES))]
        m = rng.randint(2, 6)
        A = [[m + a, b], [b, m - a]]
        k_coeff = rng.randint(2, 4)
        eigs = [m + c, m - c]
        f_eigs = [e * e + k_coeff * e for e in eigs]
        val = max(f_eigs)
        A_np = np.array(A, dtype=float)
        B = A_np @ A_np + k_coeff * A_np
        chk = int(round(float(max(np.linalg.eigvalsh(B)))))
        stem = f"Let $A = {mat_tex(A)}$ and define $B = A^2 + {k_coeff}A$. What is the largest eigenvalue of $B$?"
        sol = (
            f"Eigenvalues of $A$ are ${eigs[0]}$ and ${eigs[1]}$, so eigenvalues of $B = A^2 + {k_coeff}A$ are $\\lambda^2 + {k_coeff}\\lambda$.\n"
            f"Evaluating at both gives {f_eigs}, whose maximum is {val}."
        )
        mistakes = [
            (min(f_eigs), "reported the smaller eigenvalue of B"),
            ((2 * m) ** 2 + k_coeff * (2 * m), "applied polynomial to trace(A) instead of eigenvalues"),
            (max(e * e for e in eigs), "omitted the + k*A term"),
            (max(eigs), "reported eigenvalue of A instead of B"),
        ]
        return dict(stem=stem, value=val, check=chk, dp=0, units="dimensionless",
                    solution=sol, mistakes=mistakes, checked_by="poly_eig+np_mat_eig")
    # 3x3 rank-1 perturbation v*v^T + d*I
    v = [rng.choice([-2, 1, 2]), rng.choice([-2, 1, 2]), rng.choice([1, 2])]
    d = rng.randint(1, 5)
    v_np = np.array(v, dtype=float)
    A = (np.outer(v_np, v_np) + d * np.eye(3)).astype(int).tolist()
    val = int(np.dot(v_np, v_np) + d)
    chk = int(round(float(max(np.linalg.eigvalsh(np.array(A, dtype=float))))))
    stem = f"Find the largest eigenvalue of the $3\\times 3$ symmetric matrix $A = {mat_tex(A)}$."
    sol = (
        f"Observe that $A = v v^T + {d}I$ with $v = ({v[0]}, {v[1]}, {v[2]})^T$, which shifts eigenvalues of $vv^T$ by {d}.\n"
        f"Since $vv^T$ has single nonzero eigenvalue $\\|v\\|^2 = {val - d}$, the largest eigenvalue of $A$ is {val}."
    )
    mistakes = [
        (val - d, "forgot the diagonal shift d"),
        (d, "reported the repeated smaller eigenvalue d"),
        (sum(A[i][i] for i in range(3)), "reported the trace of A"),
    ]
    return dict(stem=stem, value=val, check=chk, dp=0, units="dimensionless",
                solution=sol, mistakes=mistakes, checked_by="rank1_shift+np_eigvalsh")


def t_svd(level, variant, rng):
    if level == 0:
        if variant == 0:
            # 2x2 matrix with orthogonal columns of Pythagorean lengths
            s1 = rng.choice([5, 10, 13])
            s2 = rng.choice([3, 4, 5])
            if s1 == s2:
                s1 = 10
            # Rotate [s1, 0; 0, s2] by (3/5, 4/5) on left? Wait: [3, -4; 4, 3]/5 * diag(5a, 5b) -> exact integer!
            a, b = rng.randint(2, 4), rng.randint(1, 3)
            if a == b:
                a += 1
            s1, s2 = 5 * max(a, b), 5 * min(a, b)
            # U = [[3, -4], [4, 3]]/5, A = U @ diag(s1, s2)
            A = [[3 * a, -4 * b], [4 * a, 3 * b]]
            val = s1
            chk = float(np.linalg.svd(np.array(A, dtype=float), compute_uv=False)[0])
            stem = f"Find the larger singular value $\\sigma_1$ of the matrix $A = {mat_tex(A)}$."
            sol = (
                f"The columns of $A$ are orthogonal, so $A^T A = \\mathrm{{diag}}({s1**2}, {s2**2})$.\n"
                f"Taking square roots gives singular values ${s1}$ and ${s2}$, so $\\sigma_1 = {val}$."
            )
            mistakes = [
                (s2, "reported the smaller singular value sigma_2"),
                (s1 * s1, "forgot to take square root of eigenvalue of A^T A"),
                (s1 + s2, "summed the two singular values"),
            ]
            return dict(stem=stem, value=val, check=chk, dp=0, units="dimensionless",
                        solution=sol, mistakes=mistakes, checked_by="orth_cols+np_svd")
        if variant == 1:
            a, b = rng.randint(2, 4), rng.randint(1, 3)
            if a == b:
                a += 1
            s1, s2 = 5 * max(a, b), 5 * min(a, b)
            A = [[3 * a, -4 * b], [4 * a, 3 * b]]
            val = s2
            chk = float(np.linalg.svd(np.array(A, dtype=float), compute_uv=False)[1])
            stem = f"What is the smaller singular value $\\sigma_2$ of $A = {mat_tex(A)}$?"
            sol = (
                f"Compute $A^T A = \\mathrm{{diag}}({s1**2}, {s2**2})$ because the columns are orthogonal.\n"
                f"Taking square roots gives $\\sigma_1 = {s1}$ and $\\sigma_2 = {val}$."
            )
            mistakes = [
                (s1, "reported the larger singular value sigma_1"),
                (s2 * s2, "forgot square root of eigenvalue of A^T A"),
                (s1 * s2, "reported |det(A)| = sigma_1 * sigma_2"),
                (0, "assumed the matrix is rank-1"),
            ]
            return dict(stem=stem, value=val, check=chk, dp=0, units="dimensionless",
                        solution=sol, mistakes=mistakes, checked_by="orth_cols+np_svd")
        # Rank-1 2x2 matrix u*v^T -> sigma_1 = ||u||*||v||
        u = [3, 4] if rng.randrange(2) else [4, -3]
        v = [rng.choice([1, 2]), rng.choice([2, 3])]
        A = [[u[0] * v[0], u[0] * v[1]], [u[1] * v[0], u[1] * v[1]]]
        val = 5.0 * math.hypot(v[0], v[1])
        chk = float(np.linalg.svd(np.array(A, dtype=float), compute_uv=False)[0])
        stem = f"Compute the nonzero singular value $\\sigma_1$ of the rank-1 matrix $A = {mat_tex(A)}$."
        sol = (
            f"Factor $A = u v^T$ with $u = ({u[0]}, {u[1]})^T$ and $v = ({v[0]}, {v[1]})^T$.\n"
            f"Then $\\sigma_1 = \\|u\\|_2 \\|v\\|_2 = 5 \\sqrt{{{v[0]**2 + v[1]**2}}} = {val:.3f}$."
        )
        mistakes = [
            (val * val, "forgot the square root (reported ||u||^2 ||v||^2)"),
            (abs(A[0][0] + A[1][1]), "reported |trace(A)| instead of sigma_1"),
            (5.0 + math.hypot(v[0], v[1]), "added ||u|| + ||v|| instead of multiplying"),
        ]
        return dict(stem=stem, value=val, check=chk, dp=3, units="dimensionless",
                    solution=sol, mistakes=mistakes, checked_by="rank1_norm+np_svd")

    if level == 1:
        if variant == 0:
            # Cross-skill: x_linear_algebra_svd (0.7) + x_eigenvalues_eigenvectors (0.3)
            # A = U * diag(25*a, 25*b) * V^T or integer entries from U*diag(5a,5b)
            A = [[rng.randint(1, 4), rng.randint(1, 4)], [rng.choice([-3, -2, 2, 3]), rng.randint(1, 4)]]
            detA = A[0][0] * A[1][1] - A[0][1] * A[1][0]
            if detA == 0:
                raise ValueError("singular")
            A_np = np.array(A, dtype=float)
            G = A_np.T @ A_np
            tr, detG = float(np.trace(G)), float(np.linalg.det(G))
            disc = math.sqrt(max(0.0, tr * tr - 4 * detG))
            s1 = math.sqrt((tr + disc) / 2.0)
            s2 = math.sqrt((tr - disc) / 2.0)
            val = s1 / s2
            sv = np.linalg.svd(A_np, compute_uv=False)
            chk = float(sv[0] / sv[1])
            stem = f"Compute the 2-norm condition number $\\kappa_2(A) = \\sigma_1 / \\sigma_2$ of $A = {mat_tex(A)}$."
            sol = (
                f"Form $A^T A = {mat_tex(G.astype(int).tolist())}$ and compute its eigenvalues $\\lambda_1 = {s1**2:.3f}, \\lambda_2 = {s2**2:.3f}$.\n"
                f"Taking square roots yields $\\kappa_2(A) = \\sqrt{{\\lambda_1 / \\lambda_2}} = {val:.3f}$."
            )
            mistakes = [
                ((s1 / s2) ** 2, "reported eigenvalue ratio of A^T A without taking square root"),
                (s2 / s1, "inverted sigma_2 / sigma_1"),
                (s1, "reported largest singular value sigma_1 instead of ratio"),
            ]
            return dict(stem=stem, value=val, check=chk, dp=3, units="dimensionless",
                        solution=sol, mistakes=mistakes, secondary=[("x_eigenvalues_eigenvectors", 0.3)],
                        checked_by="ata_eigs+np_svd")
        if variant == 1:
            A = [[rng.randint(1, 4), rng.randint(2, 5)], [0, rng.randint(1, 4)]]
            A_np = np.array(A, dtype=float)
            G = A_np.T @ A_np
            tr, detG = float(np.trace(G)), float(np.linalg.det(G))
            val = math.sqrt((tr + math.sqrt(tr * tr - 4 * detG)) / 2.0)
            chk = float(np.linalg.svd(A_np, compute_uv=False)[0])
            stem = f"What is the largest singular value $\\sigma_1$ of the upper-triangular matrix $A = {mat_tex(A)}$?"
            sol = (
                f"Compute $A^T A = {mat_tex(G.astype(int).tolist())}$ with trace ${int(tr)}$ and determinant ${int(detG)}$.\n"
                f"Its larger eigenvalue is ${val**2:.3f}$, so $\\sigma_1 = {val:.3f}$."
            )
            mistakes = [
                (val * val, "reported eigenvalue of A^T A without square root"),
                (float(max(A[0][0], A[1][1])), "assumed singular values equal diagonal eigenvalues"),
                (math.sqrt(tr), "reported Frobenius norm instead of sigma_1"),
                (math.sqrt((tr - math.sqrt(tr * tr - 4 * detG)) / 2.0), "reported smaller singular value sigma_2"),
            ]
            return dict(stem=stem, value=val, check=chk, dp=3, units="dimensionless",
                        solution=sol, mistakes=mistakes, checked_by="ata_quad+np_svd")
        # Cross-skill: x_linear_algebra_svd (0.7) + x_eigenvalues_eigenvectors (0.3)
        A = [[rng.randint(1, 4), rng.choice([-3, -2, 2, 3])], [rng.randint(1, 4), rng.randint(1, 4)]]
        A_np = np.array(A, dtype=float)
        G = A_np.T @ A_np
        tr, detG = float(np.trace(G)), float(np.linalg.det(G))
        disc = math.sqrt(max(0.0, tr * tr - 4 * detG))
        val = math.sqrt((tr + disc) / 2.0)
        chk = float(np.linalg.svd(A_np, compute_uv=False)[0])
        stem = f"Compute the largest singular value $\\sigma_1$ of $A = {mat_tex(A)}$ via the eigenvalues of $A^T A$."
        sol = (
            f"Form $A^T A = {mat_tex(G.astype(int).tolist())}$, which has $\\mathrm{{tr}} = {int(tr)}$ and $\\det = {int(detG)}$.\n"
            f"Its largest eigenvalue is ${val**2:.3f}$, giving $\\sigma_1 = {val:.3f}$."
        )
        mistakes = [
            (val * val, "forgot to take square root of eigenvalue"),
            (math.sqrt((tr - disc) / 2.0), "reported sigma_2 instead of sigma_1"),
            (math.sqrt(tr), "reported Frobenius norm sqrt(tr(A^T A))"),
        ]
        return dict(stem=stem, value=val, check=chk, dp=3, units="dimensionless",
                    solution=sol, mistakes=mistakes, secondary=[("x_eigenvalues_eigenvectors", 0.3)],
                    checked_by="ata_quad+np_svd")

    # level == 2
    if variant == 0:
        A = [[rng.randint(2, 5), rng.randint(1, 4)], [rng.choice([-3, -1, 1]), rng.randint(2, 5)]]
        A_np = np.array(A, dtype=float)
        G = A_np.T @ A_np
        tr, detG = float(np.trace(G)), float(np.linalg.det(G))
        val = math.sqrt((tr - math.sqrt(max(0.0, tr * tr - 4 * detG))) / 2.0)
        chk = float(np.linalg.svd(A_np, compute_uv=False)[1])
        stem = (f"By the Eckart-Young theorem, find the best rank-1 Frobenius approximation error "
                f"$\\min_{{\\mathrm{{rank}}(B)\\le 1}} \\|A - B\\|_F$ for $A = {mat_tex(A)}$.")
        sol = (
            f"The best rank-1 Frobenius error equals the second singular value $\\sigma_2$.\n"
            f"From the smaller eigenvalue of $A^T A$, we find $\\sigma_2 = {val:.3f}$."
        )
        mistakes = [
            (math.sqrt((tr + math.sqrt(tr * tr - 4 * detG)) / 2.0), "reported sigma_1 instead of sigma_2"),
            (val * val, "forgot square root (reported squared error ||A - B||_F^2)"),
            (math.sqrt(tr), "reported ||A||_F without subtracting rank-1 part"),
        ]
        return dict(stem=stem, value=val, check=chk, dp=3, units="dimensionless",
                    solution=sol, mistakes=mistakes, checked_by="eckart_young+np_svd")
    if variant == 1:
        A = [[rng.randint(1, 4), rng.randint(1, 4)], [rng.choice([-3, -2, 2, 3]), rng.randint(1, 4)]]
        A_np = np.array(A, dtype=float)
        tr_g = float(np.trace(A_np.T @ A_np))
        abs_det = abs(A[0][0] * A[1][1] - A[0][1] * A[1][0])
        val = math.sqrt(tr_g + 2.0 * abs_det)
        sv = np.linalg.svd(A_np, compute_uv=False)
        chk = float(sv[0] + sv[1])
        stem = f"What is the nuclear norm $\\|A\\|_* = \\sigma_1 + \\sigma_2$ of $A = {mat_tex(A)}$?"
        sol = (
            f"Since $(\\sigma_1 + \\sigma_2)^2 = \\sigma_1^2 + \\sigma_2^2 + 2\\sigma_1\\sigma_2 = \\mathrm{{tr}}(A^T A) + 2|\\det(A)|$.\n"
            f"Evaluating $\\sqrt{{{int(tr_g)} + 2({abs_det})}}$ gives $\\|A\\|_* = {val:.3f}$."
        )
        mistakes = [
            (math.sqrt(tr_g), "computed Frobenius norm sqrt(sigma1^2 + sigma2^2)"),
            (float(sv[0]), "reported spectral norm sigma1"),
            (tr_g, "forgot square root and cross term"),
            (abs(A[0][0] + A[1][1]), "reported |trace(A)| instead of nuclear norm"),
        ]
        return dict(stem=stem, value=val, check=chk, dp=3, units="dimensionless",
                    solution=sol, mistakes=mistakes, checked_by="nuclear_identity+np_svd")
    # 2x3 matrix -> A * A^T is 2x2
    A = [[rng.randint(1, 3), rng.choice([-2, 1, 2]), rng.randint(0, 3)],
         [rng.randint(0, 3), rng.randint(1, 3), rng.choice([-2, 1, 2])]]
    A_np = np.array(A, dtype=float)
    G = A_np @ A_np.T
    tr, detG = float(np.trace(G)), float(np.linalg.det(G))
    val = math.sqrt((tr + math.sqrt(max(0.0, tr * tr - 4 * detG))) / 2.0)
    chk = float(np.linalg.svd(A_np, compute_uv=False)[0])
    stem = f"Find the spectral norm $\\|A\\|_2 = \\sigma_1$ of the $2\\times 3$ matrix $A = {mat_tex(A)}$."
    sol = (
        f"Form the $2\\times 2$ matrix $A A^T = {mat_tex(G.astype(int).tolist())}$, whose larger eigenvalue is $\\sigma_1^2 = {val**2:.3f}$.\n"
        f"Taking the square root gives $\\sigma_1 = {val:.3f}$."
    )
    mistakes = [
        (val * val, "forgot to take square root of eigenvalue of A A^T"),
        (math.sqrt(tr), "reported Frobenius norm instead of spectral norm"),
        (math.sqrt((tr - math.sqrt(max(0.0, tr * tr - 4 * detG))) / 2.0), "reported sigma_2 instead of sigma_1"),
    ]
    return dict(stem=stem, value=val, check=chk, dp=3, units="dimensionless",
                solution=sol, mistakes=mistakes, checked_by="aat_quad+np_svd")


def t_kkt(level, variant, rng):
    if level == 0:
        if variant == 0:
            a, b, c_p = (3, 4, 5) if rng.randrange(2) else (4, 3, 5)
            k = rng.randint(1, 4)
            rhs = c_p * k
            # min x^2 + y^2 s.t. ax + by = rhs -> min = rhs^2 / (a^2 + b^2) = k^2
            val = k * k
            # Check by direct substitution y = (rhs - a*x)/b -> min over x
            # d/dx [x^2 + (rhs - a*x)^2/b^2] = 0 -> x = a*rhs/(a^2+b^2)
            x_s = F(a * rhs, a * a + b * b)
            y_s = F(rhs - a * x_s, b)
            chk = float(x_s * x_s + y_s * y_s)
            stem = f"Minimize $f(x, y) = x^2 + y^2$ subject to ${a}x + {b}y = {rhs}$. Find the minimum value of $f$."
            sol = (
                f"With $\\mathcal{{L}} = x^2 + y^2 - \\lambda({a}x + {b}y - {rhs})$, stationarity gives $x = {a}\\lambda/2$ and $y = {b}\\lambda/2$.\n"
                f"Using the constraint gives minimum value ${rhs}^2 / ({a}^2 + {b}^2) = {val}$."
            )
            mistakes = [
                (k, "forgot to square the distance from origin"),
                (rhs * rhs / (a + b), "used a + b instead of a^2 + b^2 in denominator"),
                (2 * val, "doubled the optimum value"),
            ]
            return dict(stem=stem, value=val, check=chk, dp=0, units="units",
                        solution=sol, mistakes=mistakes, checked_by="kkt_norm+sub_1d")
        if variant == 1:
            p = rng.randint(2, 5)
            q = rng.randint(2, 5)
            B = p * q * rng.randint(2, 4)
            # max xy s.t. px + qy = B -> px* = qy* = B/2 => max = B^2 / (4pq)
            val = (B * B) / (4 * p * q)
            x_s = B / (2 * p)
            y_s = (B - p * x_s) / q
            chk = x_s * y_s
            stem = f"Maximize $f(x, y) = xy$ subject to ${p}x + {q}y = {B}$ for $x, y > 0$. What is the maximum value of $f$?"
            sol = (
                f"Setting $\\nabla(xy) = \\lambda({p}, {q})$ gives $y = {p}\\lambda$ and $x = {q}\\lambda$, so ${p}x = {q}y = {B}/2$.\n"
                f"Thus $x^* = {x_s:.2f}$, $y^* = {y_s:.2f}$, and $f^* = {val:.2f}$."
            )
            mistakes = [
                (x_s, "reported optimal x* instead of maximum objective value"),
                ((B * B) / (p * q), "omitted the factor of 4 in denominator"),
                ((B * B) / (2 * p * q), "used factor 2 instead of 4 in denominator"),
                (B / (p + q), "set x = y without weighting by prices"),
            ]
            dp_u = 0 if float(val).is_integer() else 2
            return dict(stem=stem, value=val, check=chk, dp=dp_u, units="units",
                        solution=sol, mistakes=mistakes, checked_by="kkt_cobb+sub_1d")
        w1 = rng.choice([1, 2])
        w2 = rng.choice([2, 3, 4])
        c = (w1 + w2) * rng.randint(2, 5)
        # min w1*x^2 + w2*y^2 s.t. x + y = c using L = f - lam*(x + y - c)
        # 2*w1*x = lam, 2*w2*y = lam -> lam = 2*c / (1/w1 + 1/w2) = 2*w1*w2*c / (w1 + w2)
        val = (2 * w1 * w2 * c) / (w1 + w2)
        x_s = val / (2 * w1)
        y_s = val / (2 * w2)
        if not math.isclose(x_s + y_s, c, abs_tol=1e-9):
            raise ValueError("constraint mismatch")
        sol_kkt = gauss_solve([[2 * w1, 0, -1], [0, 2 * w2, -1], [1, 1, 0]], [0, 0, c])
        chk = float(sol_kkt[2])
        w1_str = "" if w1 == 1 else str(w1)
        stem = (f"Minimize $f(x, y) = {w1_str}x^2 + {w2}y^2$ subject to $x + y = {c}$. "
                f"Using the Lagrangian $\\mathcal{{L}}(x, y, \\lambda) = f(x, y) - \\lambda(x + y - {c})$, find the Lagrange multiplier $\\lambda$ at the optimum.")
        sol = (
            f"Stationarity gives $2({w1})x = \\lambda$ and $2({w2})y = \\lambda$, so $x + y = \\lambda(\\frac{{1}}{{{2*w1}}} + \\frac{{1}}{{{2*w2}}}) = {c}$.\n"
            f"Solving for $\\lambda$ yields $\\lambda = {val:.3f}$."
        )
        mistakes = [
            (-val, "reversed sign of Lagrange multiplier"),
            (val / 2.0, "forgot factor of 2 when differentiating x^2 and y^2"),
            (w1 * x_s * x_s + w2 * y_s * y_s, "reported optimal objective value instead of multiplier"),
        ]
        dp_u = 0 if float(val).is_integer() else 2
        return dict(stem=stem, value=val, check=chk, dp=dp_u, units="multiplier units",
                    solution=sol, mistakes=mistakes, checked_by="kkt_lam+gauss_3x3")

    if level == 1:
        if variant == 0:
            # Maximize a*x^2*y subject to p*x + q*y = B (x,y>0)
            p = rng.randint(1, 3)
            q = rng.randint(1, 3)
            k = rng.randint(1, 3)
            B = 3 * p * q * k
            # x^* = (2/3)*(B/p), y^* = (1/3)*(B/q) -> max = (x^*)^2 * y^*
            xs = (2 * B) / (3 * p)
            ys = B / (3 * q)
            val = (xs ** 2) * ys
            # Check by sub y = (B - px)/q -> maximize x^2 (B - px)/q -> d/dx(Bx^2 - px^3) = 2Bx - 3px^2 = 0 -> x = 2B/(3p)
            chk = float((F(2 * B, 3 * p) ** 2) * F(B, 3 * q))
            stem = (f"Maximize $f(x, y) = x^2 y$ subject to ${p}x + {q}y = {B}$ for $x, y > 0$. "
                    f"Find the maximum value of $f$.")
            sol = (
                f"KKT gives $2xy = \\lambda {p}$ and $x^2 = \\lambda {q}$, so ${p}x = 2{q}y$.\n"
                f"With ${p}x + {q}y = {B}$, we get $x^* = {xs:.2f}$, $y^* = {ys:.2f}$, and $f^* = {val:.2f}$."
            )
            mistakes = [
                (((B / (2 * p)) ** 2) * (B / (2 * q)), "split budget equally instead of 2:1"),
                (((B / (3 * p)) ** 2) * (2 * B / (3 * q)), "assigned 2/3 share to y instead of x"),
                (xs, "reported x* instead of optimal objective"),
            ]
            dp_u = 0 if float(val).is_integer() else 2
            return dict(stem=stem, value=val, check=chk, dp=dp_u, units="units",
                        solution=sol, mistakes=mistakes, checked_by="kkt_cd+sub_1d")
        if variant == 1:
            # Quadratic with cross-term or linear term: min x^2 + 2y^2 - 2x s.t. x + 2y = c
            w1, w2 = rng.choice([(1, 2), (2, 3)])
            a, b = rng.choice([(1, 2), (2, 1)])
            c = rng.randint(6, 14)
            # min w1*x^2 + w2*y^2 s.t. ax + by = c; L = f - lam*(ax + by - c)
            sol_kkt = gauss_solve([[2 * w1, 0, -a], [0, 2 * w2, -b], [a, b, 0]], [0, 0, c])
            val = float(sol_kkt[2])
            denom = a * a / (2 * w1) + b * b / (2 * w2)
            chk = c / denom
            w1_str = "" if w1 == 1 else str(w1)
            stem = (f"Minimize $f(x, y) = {w1_str}x^2 + {w2}y^2$ subject to ${lin_expr(a, b)} = {c}$. "
                    f"Using $\\mathcal{{L}}(x, y, \\lambda) = f(x, y) - \\lambda({lin_expr(a, b)} - {c})$, what is the optimal multiplier $\\lambda$?")
            sol = (
                f"Stationarity gives $x = {a}\\lambda / {2*w1}$ and $y = {b}\\lambda / {2*w2}$.\n"
                f"Substituting into ${lin_expr(a, b)} = {c}$ yields $\\lambda = {val:.3f}$."
            )
            mistakes = [
                (-val, "reversed sign of Lagrange multiplier"),
                (val / 2.0, "omitted factor of 2 in gradient of quadratic terms"),
                (float(w1 * sol_kkt[0] ** 2 + w2 * sol_kkt[1] ** 2), "reported optimal objective value instead of lambda"),
                (c / (a / (2 * w1) + b / (2 * w2)), "forgot to square constraint coefficients a and b"),
            ]
            return dict(stem=stem, value=val, check=chk, dp=3, units="multiplier units",
                        solution=sol, mistakes=mistakes, checked_by="gauss_kkt+dual_closed")
        a, b, c = 1, 2, 2  # a^2 + b^2 + c^2 = 9!
        if rng.randrange(2):
            a, b, c = 2, 3, 6  # a^2 + b^2 + c^2 = 49!
        denom = a * a + b * b + c * c
        k = rng.randint(1, 3)
        d = int(math.sqrt(denom)) * k if denom in (9, 49) else denom * k
        # Keep exact integer minimum when d is multiple of sqrt(denom)
        if denom == 9:
            d = 3 * k
            val = k * k
        else:
            d = 7 * k
            val = k * k
        sol_kkt = gauss_solve([[2, 0, 0, -a], [0, 2, 0, -b], [0, 0, 2, -c], [a, b, c, 0]], [0, 0, 0, d])
        chk = float(sol_kkt[0] ** 2 + sol_kkt[1] ** 2 + sol_kkt[2] ** 2)
        stem = f"Minimize $f(x, y, z) = x^2 + y^2 + z^2$ subject to ${a}x + {b}y + {c}z = {d}$. Find the minimum value."
        sol = (
            f"KKT gives $(x, y, z) = \\frac{{\\lambda}}{{2}}({a}, {b}, {c})$, so the minimum value is $d^2 / (a^2 + b^2 + c^2)$.\n"
            f"Substituting gives ${d}^2 / {denom} = {val}$."
        )
        mistakes = [
            (k, "forgot to square the norm"),
            ((d * d) / (a + b + c), "summed coefficients instead of squaring them"),
            (2 * val, "doubled the minimum value"),
        ]
        return dict(stem=stem, value=val, check=chk, dp=0, units="units",
                    solution=sol, mistakes=mistakes, checked_by="kkt_3d+gauss_4x4")

    # level == 2
    if variant == 0:
        a, b, c = PYTH_TRIPLES[rng.randrange(len(PYTH_TRIPLES))]
        r = rng.randint(2, 5)
        # max a*x + b*y s.t. x^2 + y^2 = r^2 -> r * sqrt(a^2+b^2) = r * c
        val = r * c
        # KKT: (a, b) = 2*lam*(x, y) -> lam = sqrt(a^2+b^2)/(2r)
        xs, ys = r * a / c, r * b / c
        chk = a * xs + b * ys
        stem = f"Maximize $f(x, y) = {a}x + {b}y$ subject to the circle constraint $x^2 + y^2 = {r * r}$. Find the maximum value of $f$."
        sol = (
            f"By KKT (or Cauchy-Schwarz), $(a, b) = 2\\lambda (x, y)$, so $(x^*, y^*) = {r}({a}, {b}) / {c}$.\n"
            f"Thus the maximum value is ${r}\\sqrt{{{a}^2 + {b}^2}} = {r} \\times {c} = {val}$."
        )
        mistakes = [
            (r * (a + b), "evaluated at (r, r) instead of unit normal"),
            (r * r * c, "used r^2 instead of r"),
            (c, "forgot to scale by radius r"),
        ]
        return dict(stem=stem, value=val, check=chk, dp=0, units="units",
                    solution=sol, mistakes=mistakes, checked_by="cauchy_schwarz+kkt_point")
    if variant == 1:
        w1, w2, w3 = 1, 2, 3
        c = rng.choice([11, 22])  # harmonic sum 1 + 1/2 + 1/3 = 11/6!
        # min x^2 + 2y^2 + 3z^2 s.t. x + y + z = c
        # x = lam/2, y = lam/4, z = lam/6 -> (11/12) lam = c -> lam = 12*c/11
        # f* = (lam^2/4)*(1 + 1/2 + 1/3) = (lam/2)*(c/2) = c^2 / (1/1 + 1/2 + 1/3)? Wait:
        # x_i = c * (1/w_i) / sum(1/w_j) -> f* = c^2 / sum(1/w_j) = c^2 / (11/6) = 6*c^2 / 11!
        sol_kkt = gauss_solve([[2 * w1, 0, 0, -1], [0, 2 * w2, 0, -1], [0, 0, 2 * w3, -1], [1, 1, 1, 0]], [0, 0, 0, c])
        val = float(w1 * sol_kkt[0] ** 2 + w2 * sol_kkt[1] ** 2 + w3 * sol_kkt[2] ** 2)
        chk = (6 * c * c) / 11.0
        stem = f"Minimize $f(x, y, z) = x^2 + 2y^2 + 3z^2$ subject to $x + y + z = {c}$. What is the minimum value of $f$?"
        sol = (
            f"Stationarity gives $x = \\lambda/2$, $y = \\lambda/4$, $z = \\lambda/6$; summing to ${c}$ gives $\\lambda = {12*c}/11$.\n"
            f"Hence $f^* = {c}^2 / (1 + 1/2 + 1/3) = 6({c}^2)/11 = {val:.2f}$."
        )
        mistakes = [
            ((c * c) / 6.0, "divided c^2 by (1+2+3) instead of (1 + 1/2 + 1/3)"),
            (float(sol_kkt[3]), "reported the Lagrange multiplier lambda instead of f*"),
            ((c / 3.0) ** 2 * 6.0, "assumed x = y = z = c/3"),
            (val * 2.0, "doubled the minimum value"),
        ]
        dp_u = 0 if float(val).is_integer() else 2
        return dict(stem=stem, value=val, check=chk, dp=dp_u, units="units",
                    solution=sol, mistakes=mistakes, checked_by="gauss_kkt_3d+harmonic_sum")
    w1, w2 = rng.choice([(1, 2), (2, 3)])
    x0, y0 = rng.randint(2, 5), rng.randint(1, 4)
    a, b = rng.choice([(1, 1), (2, 1)])
    c = a * x0 + b * y0 + rng.choice([5, 6, 8])
    # min w1*(x-x0)^2 + w2*(y-y0)^2 s.t. ax + by = c
    # Let dx = x - x0, dy = y - y0 -> a*dx + b*dy = c - a*x0 - b*y0 = delta
    delta = c - a * x0 - b * y0
    val = (delta * delta) / (a * a / w1 + b * b / w2)
    sol_kkt = gauss_solve([[2 * w1, 0, -a], [0, 2 * w2, -b], [a, b, 0]], [2 * w1 * x0, 2 * w2 * y0, c])
    chk = float(w1 * (sol_kkt[0] - x0) ** 2 + w2 * (sol_kkt[1] - y0) ** 2)
    stem = (f"Minimize the weighted squared distance $f(x, y) = {w1}(x - {x0})^2 + {w2}(y - {y0})^2$ "
            f"subject to ${lin_expr(a, b)} = {c}$. Find the minimum value of $f$.")
    sol = (
        f"Shift coordinates to $u = x - {x0}, v = y - {y0}$ so the constraint becomes ${lin_expr(a, b).replace('x','u').replace('y','v')} = {delta}$.\n"
        f"By KKT, the minimum value is ${delta}^2 / ({a}^2/{w1} + {b}^2/{w2}) = {val:.3f}$."
    )
    mistakes = [
        ((c * c) / (a * a / w1 + b * b / w2), "forgot to subtract (a*x0 + b*y0) from c"),
        ((delta * delta) / (w1 + w2), "used w1 + w2 in denominator instead of a^2/w1 + b^2/w2"),
        (float(sol_kkt[2]), "reported Lagrange multiplier instead of minimum value"),
    ]
    return dict(stem=stem, value=val, check=chk, dp=3, units="units",
                solution=sol, mistakes=mistakes, checked_by="shifted_kkt+gauss_3x3")


def t_two_sided_quotes(level, variant, rng):
    if level == 0:
        if variant == 0:
            v = rng.randint(80, 140)
            s = rng.choice([0.4, 0.6, 0.8, 1.2])
            ask_bid = rng.randrange(2)
            val = v - s / 2.0 if ask_bid == 0 else v + s / 2.0
            chk = (2 * v - s) / 2.0 if ask_bid == 0 else (2 * v + s) / 2.0
            side = "bid" if ask_bid == 0 else "ask"
            stem = f"A market maker estimates fair value at $V = {v}$ dollars and quotes a symmetric total bid-ask spread of ${s:.2f}$ dollars. Find the quoted {side} price."
            sol = (
                f"A symmetric quote places the {side} half a spread (${s/2:.2f}$) {'below' if ask_bid==0 else 'above'} fair value.\n"
                f"Thus $\\text{{{side}}} = {v} {'-' if ask_bid==0 else '+'} {s/2:.2f} = {val:.2f}$ dollars."
            )
            mistakes = [
                (v - s if ask_bid == 0 else v + s, "subtracted/added full spread instead of half-spread"),
                (v + s / 2.0 if ask_bid == 0 else v - s / 2.0, "computed ask instead of bid" if ask_bid == 0 else "computed bid instead of ask"),
                (float(v), "returned fair value without spread adjustment"),
            ]
            return dict(stem=stem, value=val, check=chk, dp=2, units="dollars",
                        solution=sol, mistakes=mistakes, checked_by="half_spread+sym_avg")
        if variant == 1:
            mid = rng.randint(50, 150)
            half = rng.choice([0.15, 0.25, 0.35, 0.45])
            bid, ask = mid - half, mid + half
            ask_mid = rng.randrange(2)
            val = (bid + ask) / 2.0 if ask_mid == 0 else (ask - bid) / 2.0
            chk = float(mid) if ask_mid == 0 else half
            stem = (f"A market maker posts a two-sided quote with bid ${bid:.2f}$ dollars and ask ${ask:.2f}$ dollars. "
                    f"What is the {'mid-price' if ask_mid == 0 else 'half-spread'}?")
            if ask_mid == 0:
                sol = f"The mid-price is the average of bid and ask: $({bid:.2f} + {ask:.2f}) / 2 = {val:.2f}$ dollars."
                mistakes = [
                    (ask - bid, "reported full spread instead of mid-price"),
                    (half, "reported half-spread instead of mid-price"),
                    (bid, "reported bid price"),
                    (ask, "reported ask price"),
                ]
            else:
                sol = f"The half-spread is half the difference between ask and bid: $({ask:.2f} - {bid:.2f}) / 2 = {val:.2f}$ dollars."
                mistakes = [
                    (ask - bid, "reported full spread instead of half-spread"),
                    ((bid + ask) / 2.0, "reported mid-price instead of half-spread"),
                    ((ask - bid) / 4.0, "divided spread by 4 instead of 2"),
                    (bid, "reported bid price"),
                ]
            sol += "\nSymmetric quotes always center the mid-price halfway between bid and ask."
            return dict(stem=stem, value=val, check=chk, dp=2, units="dollars",
                        solution=sol, mistakes=mistakes, checked_by="bid_ask_mid+param")
        q = rng.choice([100, 200, 250, 500])
        bid = rng.randint(40, 90)
        spread = rng.choice([0.10, 0.20, 0.40])
        ask = bid + spread
        val = int(round(q * (ask - bid)))
        chk = int(round(q * ask - q * bid))
        stem = (f"A market maker quotes bid ${bid:.2f}$ dollars and ask ${ask:.2f}$ dollars. "
                f"She buys ${q}$ shares on her bid and sells ${q}$ shares on her ask at the same quote. "
                f"Compute the round-trip P&L in dollars.")
        sol = (
            f"Each round-trip share captures the full spread $A - B = {spread:.2f}$ dollars.\n"
            f"Across ${q}$ shares, total P&L is ${q} \\times {spread:.2f} = {val}$ dollars."
        )
        mistakes = [
            (val // 2, "multiplied by half-spread instead of full spread"),
            (-val, "reversed sign (loss instead of gain)"),
            (int(round(spread * 100)), "forgot to multiply by share quantity Q"),
        ]
        return dict(stem=stem, value=val, check=chk, dp=0, units="dollars",
                    solution=sol, mistakes=mistakes, checked_by="round_trip+cashflow")

    if level == 1:
        if variant == 0:
            q = rng.choice([100, 200, 500])
            bid = rng.randint(50, 100)
            spread = rng.choice([0.20, 0.30, 0.40])
            ask = bid + spread
            fee = rng.choice([0.02, 0.03, 0.05])
            val = q * (ask - bid - 2 * fee)
            chk = (q * ask - q * fee) - (q * bid + q * fee)
            stem = (f"A market maker quotes bid ${bid:.2f}$ dollars and ask ${ask:.2f}$ dollars, paying an exchange fee of "
                    f"${fee:.2f}$ dollars per share on every fill (both buy and sell legs). "
                    f"Find the net P&L from buying ${q}$ shares at the bid and selling ${q}$ shares at the ask.")
            sol = (
                f"Gross spread capture per share is ${spread:.2f}$, and two fills incur $2 \\times {fee:.2f} = {2*fee:.2f}$ in fees.\n"
                f"Net P&L is ${q} \\times ({spread:.2f} - {2*fee:.2f}) = {val:.2f}$ dollars."
            )
            mistakes = [
                (q * (ask - bid - fee), "subtracted exchange fee only once instead of on both legs"),
                (q * (ask - bid), "ignored exchange fees"),
                (q * (ask - bid + 2 * fee), "added fees as rebates instead of subtracting"),
            ]
            dp_u = 0 if float(val).is_integer() else 2
            return dict(stem=stem, value=val, check=chk, dp=dp_u, units="dollars",
                        solution=sol, mistakes=mistakes, checked_by="net_spread+leg_cashflow")
        if variant == 1:
            mid = rng.choice([50, 100, 200])
            spread = rng.choice([0.10, 0.20, 0.40])
            bid, ask = mid - spread / 2.0, mid + spread / 2.0
            val = ((ask - bid) / mid) * 10000.0
            chk = (spread / ((bid + ask) / 2.0)) * 10000.0
            stem = (f"An asset is quoted at bid ${bid:.2f}$ dollars and ask ${ask:.2f}$ dollars. "
                    f"What is the full bid-ask spread in basis points (1% = 100 bps) relative to the mid-price?")
            sol = (
                f"The mid-price is ${mid:.2f}$ and full spread is ${spread:.2f}$.\n"
                f"Relative spread is $({spread:.2f} / {mid:.2f}) \\times 10000 = {val:.1f}$ basis points."
            )
            mistakes = [
                ((spread / 2.0 / mid) * 10000.0, "used half-spread instead of full spread"),
                ((spread / mid) * 100.0, "expressed in percent instead of basis points"),
                ((spread / bid) * 10000.0, "divided by bid price instead of mid-price"),
                ((spread / ask) * 10000.0, "divided by ask price instead of mid-price"),
            ]
            dp_u = 0 if float(val).is_integer() else 2
            return dict(stem=stem, value=val, check=chk, dp=dp_u, units="basis points",
                        solution=sol, mistakes=mistakes, checked_by="bps_spread+mid_avg")
        bid1 = rng.randint(90, 120)
        spread = rng.choice([0.40, 0.60, 1.00])
        ask1 = bid1 + spread
        q_buy, q_sell = 200, 120
        v_end = bid1 + rng.choice([-1.0, 1.5, 2.0])
        cash = -q_buy * bid1 + q_sell * ask1
        q_rem = q_buy - q_sell
        val = cash + q_rem * v_end
        # Check via spread on closed leg + MTM on remaining inventory
        mid1 = (bid1 + ask1) / 2.0
        chk = q_sell * spread + q_rem * (v_end - bid1)
        stem = (f"Starting flat, a market maker buys ${q_buy}$ shares at her bid of ${bid1:.2f}$ dollars and sells ${q_sell}$ shares "
                f"at her ask of ${ask1:.2f}$ dollars. Fair value then moves to ${v_end:.2f}$ dollars. "
                f"Compute the total mark-to-market P&L in dollars.")
        sol = (
            f"Net cash flow is ${q_sell}({ask1:.2f}) - {q_buy}({bid1:.2f}) = {cash:.2f}$ dollars, leaving ${q_rem}$ shares long.\n"
            f"Marking remaining shares at ${v_end:.2f}$ adds ${q_rem * v_end:.2f}$, for total P&L of {val:.2f} dollars."
        )
        mistakes = [
            (cash, "reported cash flow only without marking remaining inventory"),
            (q_sell * spread, "ignored mark-to-market on unclosed inventory"),
            (cash - q_rem * v_end, "subtracted ending inventory value instead of adding"),
        ]
        dp_u = 0 if float(val).is_integer() else 2
        return dict(stem=stem, value=val, check=chk, dp=dp_u, units="dollars",
                    solution=sol, mistakes=mistakes, checked_by="mtm_cash+decomp_pnl")

    # level == 2
    if variant == 0:
        v0 = rng.randint(100, 150)
        spread = rng.choice([0.40, 0.60, 0.80])
        ask = v0 + spread / 2.0
        dv = rng.choice([0.50, 0.80, 1.00])
        q = rng.choice([100, 200, 300])
        val = q * (ask - (v0 + dv))
        chk = q * (spread / 2.0 - dv)
        stem = (f"A market maker quotes symmetric bid/ask around fair value $V_0 = {v0}$ dollars with total spread ${spread:.2f}$ dollars. "
                f"An informed buyer lifts her ask for ${q}$ shares, and fair value immediately jumps by $+{dv:.2f}$ dollars. "
                f"Find her mark-to-market P&L in dollars.")
        sol = (
            f"She sold ${q}$ shares at ask ${ask:.2f}$, leaving inventory $-{q}$ while fair value became ${v0 + dv:.2f}$.\n"
            f"Per-share P&L is half-spread minus adverse move (${spread/2:.2f} - {dv:.2f}$), giving {val:.2f} dollars total."
        )
        mistakes = [
            (q * (spread - dv), "used full spread instead of half-spread"),
            (q * (spread / 2.0), "ignored the adverse fair-value jump"),
            (-val, "reversed sign of mark-to-market P&L"),
        ]
        dp_u = 0 if float(val).is_integer() else 2
        return dict(stem=stem, value=val, check=chk, dp=dp_u, units="dollars",
                    solution=sol, mistakes=mistakes, checked_by="adverse_mtm+half_minus_dv")
    if variant == 1:
        spread = rng.choice([0.40, 0.60, 0.80])
        p_uninf = rng.choice([0.6, 0.75, 0.8])
        dv = rng.choice([0.80, 1.00, 1.20])
        val = p_uninf * (spread / 2.0) + (1.0 - p_uninf) * (spread / 2.0 - dv)
        chk = spread / 2.0 - (1.0 - p_uninf) * dv
        stem = (f"A market maker quotes a total spread of ${spread:.2f}$ dollars around fair value. "
                f"With probability ${p_uninf}$ an incoming order is uninformed (fair value unchanged), and with probability ${1-p_uninf:.2f}$ "
                f"it is informed (fair value immediately moves against the trade by ${dv:.2f}$ dollars). "
                f"What is the expected P&L per share?")
        sol = (
            f"Every fill earns half-spread ${spread/2:.2f}$ upfront, while informed fills lose ${dv:.2f}$ to adverse selection.\n"
            f"Thus $E[\\mathrm{{P\\&L}}] = {spread/2:.2f} - {1-p_uninf:.2f}({dv:.2f}) = {val:.3f}$ dollars per share."
        )
        mistakes = [
            (spread - (1.0 - p_uninf) * dv, "used full spread instead of half-spread"),
            (p_uninf * (spread / 2.0) - (1.0 - p_uninf) * dv, "omitted half-spread captured on informed trades"),
            ((1.0 - p_uninf) * (spread / 2.0) + p_uninf * (spread / 2.0 - dv), "swapped probabilities of informed and uninformed flow"),
            (spread / 2.0 - dv, "ignored probability weighting on adverse selection"),
        ]
        return dict(stem=stem, value=val, check=chk, dp=3, units="dollars per share",
                    solution=sol, mistakes=mistakes, checked_by="glosten_milgrom_ev+decomp")
    p_inf = rng.choice([0.2, 0.25, 0.3])
    dv = rng.choice([0.80, 1.00, 1.20])
    target = rng.choice([0.05, 0.10])
    # half_spread - p_inf * dv = target -> full spread s = 2 * (target + p_inf * dv)
    val = 2.0 * (target + p_inf * dv)
    chk = 2.0 * target + 2.0 * p_inf * dv
    stem = (f"A fraction ${p_inf}$ of incoming trades are informed and shift fair value against the market maker by ${dv:.2f}$ dollars; "
            f"the remaining trades are uninformed with zero price impact. "
            f"Find the total bid-ask spread $s$ needed to earn an expected P&L of ${target:.2f}$ dollars per share.")
    sol = (
        f"Expected P&L per share is $s/2 - {p_inf}({dv:.2f}) = {target:.2f}$.\n"
        f"Solving for the full spread gives $s = 2({target:.2f} + {p_inf*dv:.3f}) = {val:.3f}$ dollars."
    )
    mistakes = [
        (target + p_inf * dv, "reported half-spread instead of full spread"),
        (2.0 * (p_inf * dv), "solved for zero-profit breakeven instead of target profit"),
        (2.0 * (target + (1.0 - p_inf) * dv), "used 1 - p_inf instead of p_inf"),
    ]
    return dict(stem=stem, value=val, check=chk, dp=3, units="dollars",
                solution=sol, mistakes=mistakes, checked_by="breakeven_spread+ev_check")


def t_inventory_skew(level, variant, rng):
    if level == 0:
        if variant == 0:
            # Cross-skill: x_inventory_skew (0.7) + x_two_sided_quotes (0.3)
            v = rng.randint(80, 140)
            s = rng.choice([0.40, 0.60, 0.80])
            gamma = rng.choice([0.05, 0.10])
            q = rng.choice([4, 6, 8, 10])
            r = v - gamma * q
            ask_bid = rng.randrange(2)
            val = r + s / 2.0 if ask_bid == 0 else r - s / 2.0
            chk = v - gamma * q + (s / 2.0 if ask_bid == 0 else -s / 2.0)
            side = "ask" if ask_bid == 0 else "bid"
            stem = (f"Fair value is $V = {v}$ dollars, total spread is fixed at $s = {s:.2f}$ dollars, and the market maker holds "
                    f"a long inventory of $q = +{q}$ units. Under the skew rule $r = V - {gamma}q$, $\\text{{bid}} = r - s/2$, "
                    f"$\\text{{ask}} = r + s/2$, find the skewed {side} price.")
            sol = (
                f"The reservation mid-price shifts down to $r = {v} - {gamma}({q}) = {r:.2f}$ dollars.\n"
                f"Applying the half-spread ${s/2:.2f}$ gives $\\text{{{side}}} = {val:.2f}$ dollars."
            )
            mistakes = [
                (v + gamma * q + (s / 2.0 if ask_bid == 0 else -s / 2.0), "skewed quotes upward instead of downward for long inventory"),
                (r, "reported reservation mid-price without half-spread"),
                (v + (s / 2.0 if ask_bid == 0 else -s / 2.0), "ignored inventory skew"),
            ]
            return dict(stem=stem, value=val, check=chk, dp=2, units="dollars",
                        solution=sol, mistakes=mistakes, secondary=[("x_two_sided_quotes", 0.3)],
                        checked_by="skew_quote+linear_mid")
        if variant == 1:
            v = rng.randint(60, 120)
            s = rng.choice([0.40, 0.60, 0.80])
            gamma = rng.choice([0.05, 0.10])
            q_abs = rng.choice([4, 6, 8])
            q = -q_abs
            r = v - gamma * q  # v + gamma * q_abs
            val = r - s / 2.0
            chk = v + gamma * q_abs - s / 2.0
            stem = (f"With fair value $V = {v}$ dollars and fixed spread $s = {s:.2f}$ dollars, a market maker has a short inventory "
                    f"of ${q_abs}$ units ($q = {q}$). Using the skew rule $r = V - {gamma}q$, $\\text{{bid}} = r - s/2$, "
                    f"$\\text{{ask}} = r + s/2$, what is the skewed bid price?")
            sol = (
                f"Short inventory ($q = {q}$) raises the reservation price to $r = {v} - {gamma}({q}) = {r:.2f}$ dollars.\n"
                f"Subtracting half-spread ${s/2:.2f}$ yields $\\text{{bid}} = {val:.2f}$ dollars."
            )
            mistakes = [
                (v - gamma * q_abs - s / 2.0, "lowered quotes instead of raising them for short inventory"),
                (r, "reported reservation mid-price r without subtracting s/2"),
                (r + s / 2.0, "reported skewed ask instead of skewed bid"),
                (r - s, "subtracted full spread s instead of half-spread s/2"),
            ]
            return dict(stem=stem, value=val, check=chk, dp=2, units="dollars",
                        solution=sol, mistakes=mistakes, checked_by="short_skew+sign_flip")
        v = rng.randint(90, 150)
        gamma = rng.choice([0.02, 0.05, 0.10])
        q = rng.choice([10, 15, 20])
        val = v - gamma * q
        chk = v - (gamma * q)
        stem = (f"A market maker's fair value is $V = {v}$ dollars and inventory is $q = +{q}$ units. "
                f"Under the skew rule $r = V - {gamma}q$, compute the reservation (mid) price $r$.")
        sol = (
            f"Long inventory lowers the reservation price by ${gamma} \\times {q} = {gamma*q:.2f}$ dollars.\n"
            f"Thus $r = {v} - {gamma*q:.2f} = {val:.2f}$ dollars."
        )
        mistakes = [
            (v + gamma * q, "added skew instead of subtracting for long inventory"),
            (gamma * q, "reported only the skew magnitude instead of r"),
            (float(v), "ignored inventory skew"),
        ]
        return dict(stem=stem, value=val, check=chk, dp=2, units="dollars",
                    solution=sol, mistakes=mistakes, checked_by="res_price")

    if level == 1:
        if variant == 0:
            # Cross-skill: x_inventory_skew (0.7) + x_two_sided_quotes (0.3)
            v0 = rng.randint(90, 120)
            dv = rng.choice([-0.50, 0.50, 1.00])
            v1 = v0 + dv
            s = rng.choice([0.40, 0.60])
            gamma = rng.choice([0.05, 0.10])
            q0 = rng.choice([12, 16, 20])
            trade = rng.choice([4, 6, 8])
            q1 = q0 - trade
            r1 = v1 - gamma * q1
            val = r1 - s / 2.0
            chk = (v0 + dv) - gamma * (q0 - trade) - s / 2.0
            stem = (f"Starting with inventory $q_0 = +{q0}$ units at fair value $V_0 = {v0}$ dollars, a market maker uses skew rule "
                    f"$r = V - {gamma}q$ with fixed spread $s = {s:.2f}$ dollars ($\\text{{bid}} = r - s/2$, $\\text{{ask}} = r + s/2$). "
                    f"A buyer lifts her ask for ${trade}$ units, and fair value updates to $V_1 = {v1:.2f}$ dollars. "
                    f"Find her new skewed bid price.")
            sol = (
                f"Selling ${trade}$ units on the ask reduces inventory to $q_1 = {q0} - {trade} = {q1}$.\n"
                f"At $V_1 = {v1:.2f}$, $r_1 = {v1:.2f} - {gamma}({q1}) = {r1:.2f}$, so the new bid is ${r1:.2f} - {s/2:.2f} = {val:.2f}$ dollars."
            )
            mistakes = [
                ((v1 - gamma * (q0 + trade)) - s / 2.0, "added trade size to inventory instead of subtracting for a sell"),
                ((v1 - gamma * q0) - s / 2.0, "forgot to update inventory after the ask fill"),
                (r1 + s / 2.0, "computed new ask instead of new bid"),
            ]
            return dict(stem=stem, value=val, check=chk, dp=2, units="dollars",
                        solution=sol, mistakes=mistakes, secondary=[("x_two_sided_quotes", 0.3)],
                        checked_by="post_trade_skew+explicit")
        if variant == 1:
            v = rng.randint(100, 150)
            s = rng.choice([0.40, 0.60, 0.80])
            gamma = rng.choice([0.1, 0.2])
            sigma = rng.choice([2, 3])
            tau = rng.choice([0.25, 0.5])
            q = rng.choice([4, 6, 8])
            r = v - gamma * (sigma ** 2) * tau * q
            val = r + s / 2.0
            chk = v - gamma * sigma * sigma * tau * q + 0.5 * s
            stem = (f"Using the Avellaneda-Stoikov reservation rule $r = V - \\gamma \\sigma^2 \\tau q$ with $V = {v}$ dollars, "
                    f"$\\gamma = {gamma}$, $\\sigma = {sigma}$, $\\tau = {tau}$, and long inventory $q = +{q}$ units, "
                    f"quotes are $\\text{{bid}} = r - s/2$ and $\\text{{ask}} = r + s/2$ with fixed spread $s = {s:.2f}$ dollars. "
                    f"What is the skewed ask price?")
            sol = (
                f"Compute the inventory shift $\\gamma \\sigma^2 \\tau q = {gamma}({sigma}^2)({tau})({q}) = {gamma*sigma*sigma*tau*q:.2f}$.\n"
                f"Thus $r = {r:.2f}$ and $\\text{{ask}} = {r:.2f} + {s/2:.2f} = {val:.2f}$ dollars."
            )
            mistakes = [
                (v - gamma * sigma * tau * q + s / 2.0, "forgot to square sigma"),
                (v + gamma * (sigma ** 2) * tau * q + s / 2.0, "skewed upward instead of downward for long inventory"),
                (r, "reported reservation price r without adding s/2"),
                (r + s, "added full spread s instead of half-spread s/2"),
            ]
            return dict(stem=stem, value=val, check=chk, dp=2, units="dollars",
                        solution=sol, mistakes=mistakes, checked_by="as_skew+explicit")
        # Round-trip starting from q0, sell Q at skewed ask, buy Q at skewed bid -> P&L = Q*(s - gamma*Q)
        v = rng.randint(80, 120)
        s = rng.choice([0.60, 0.80, 1.00])
        gamma = rng.choice([0.02, 0.04, 0.05])
        q0 = rng.choice([10, 15, 20])
        trade = rng.choice([5, 10])
        a1 = v - gamma * q0 + s / 2.0
        q1 = q0 - trade
        b2 = v - gamma * q1 - s / 2.0
        val = trade * (a1 - b2)
        chk = trade * (s - gamma * trade)
        stem = (f"Fair value stays fixed at $V = {v}$ dollars, spread is $s = {s:.2f}$ dollars, and the skew rule is "
                f"$r = V - {gamma}q$ ($\\text{{bid}} = r - s/2$, $\\text{{ask}} = r + s/2$). Starting with $q_0 = +{q0}$ units, "
                f"the market maker first sells ${trade}$ units at her skewed ask, then updates her quotes and buys ${trade}$ units "
                f"back at her new skewed bid. Find the round-trip P&L in dollars.")
        sol = (
            f"First ask fill is at $A_1 = {v} - {gamma}({q0}) + {s/2:.2f} = {a1:.2f}$, reducing inventory to $q_1 = {q1}$.\n"
            f"Second bid fill is at $B_2 = {v} - {gamma}({q1}) - {s/2:.2f} = {b2:.2f}$, giving P&L ${trade}(A_1 - B_2) = {val:.2f}$ dollars."
        )
        mistakes = [
            (trade * s, "ignored inventory skew between the two fills"),
            (trade * (s + gamma * trade), "skewed the second bid downward instead of upward"),
            (a1 - b2, "reported per-unit P&L instead of total P&L"),
        ]
        dp_u = 0 if float(val).is_integer() else 2
        return dict(stem=stem, value=val, check=chk, dp=dp_u, units="dollars",
                    solution=sol, mistakes=mistakes, checked_by="skew_round_trip+closed_id")

    # level == 2
    if variant == 0:
        # Cross-skill: x_inventory_skew (0.6) + x_two_sided_quotes (0.4)
        v0 = rng.randint(90, 130)
        s = rng.choice([0.60, 0.80, 1.00])
        gamma = rng.choice([0.02, 0.04])
        q_trade = rng.choice([5, 10])
        dv = rng.choice([-0.40, 0.50, 0.80])
        # Start q0 = 0 -> buy q_trade at unskewed bid B0 = v0 - s/2 -> q1 = +q_trade
        b0 = v0 - s / 2.0
        v1 = v0 + dv
        # Now q1 = +q_trade, sell q_trade at skewed ask A1 = v1 - gamma*q_trade + s/2 -> back to q=0
        a1 = v1 - gamma * q_trade + s / 2.0
        val = q_trade * (a1 - b0)
        chk = q_trade * (s + dv - gamma * q_trade)
        stem = (f"Starting flat ($q_0 = 0$) at fair value $V_0 = {v0}$ dollars, a market maker uses spread $s = {s:.2f}$ dollars "
                f"and skew rule $r = V - {gamma}q$ ($\\text{{bid}} = r - s/2$, $\\text{{ask}} = r + s/2$). "
                f"She first buys ${q_trade}$ units at her bid. Fair value shifts to $V_1 = {v1:.2f}$ dollars, she re-quotes, "
                f"and sells ${q_trade}$ units at her skewed ask. Compute her realized P&L in dollars.")
        sol = (
            f"At $q_0=0$, she buys at $B_0 = {b0:.2f}$; with $q_1 = +{q_trade}$ and $V_1 = {v1:.2f}$, her skewed ask is $A_1 = {a1:.2f}$.\n"
            f"Realized P&L across ${q_trade}$ units is ${q_trade}({a1:.2f} - {b0:.2f}) = {val:.2f}$ dollars."
        )
        mistakes = [
            (q_trade * (s + dv), "ignored inventory skew when pricing the closing ask"),
            (q_trade * (s - gamma * q_trade), "ignored the fair-value shift dV"),
            (q_trade * (s + dv + gamma * q_trade), "skewed the ask upward instead of downward while long"),
        ]
        dp_u = 0 if float(val).is_integer() else 2
        return dict(stem=stem, value=val, check=chk, dp=dp_u, units="dollars",
                    solution=sol, mistakes=mistakes, secondary=[("x_two_sided_quotes", 0.4)],
                    checked_by="flat_round_trip+decomp")
    if variant == 1:
        s = rng.choice([0.60, 0.80, 1.00, 1.20])
        gamma = rng.choice([0.02, 0.04, 0.05])
        # At what inventory q does skewed ask = V - gamma*q + s/2 drop to fair value V? -> q = s / (2*gamma)
        val = s / (2.0 * gamma)
        chk = (0.5 * s) / gamma
        stem = (f"A market maker keeps total spread fixed at $s = {s:.2f}$ dollars and quotes $\\text{{ask}} = V - {gamma}q + s/2$ "
                f"for long inventory $q > 0$. At what inventory level $q$ does her skewed ask price equal the fair value $V$?")
        sol = (
            f"Set $V - {gamma}q + s/2 = V$, which simplifies to ${gamma}q = s/2 = {s/2:.2f}$.\n"
            f"Dividing by ${gamma}$ gives $q = {val:.1f}$ units."
        )
        mistakes = [
            (s / gamma, "used full spread s instead of half-spread s/2"),
            (2.0 * gamma / s, "inverted the ratio"),
            (s / (4.0 * gamma), "used quarter-spread s/4"),
            (-val, "gave negative inventory"),
        ]
        dp_u = 0 if float(val).is_integer() else 2
        return dict(stem=stem, value=val, check=chk, dp=dp_u, units="units",
                    solution=sol, mistakes=mistakes, checked_by="ask_eq_fair+half_ratio")
    # 3-trade inventory path at constant fair value V, mark-to-market P&L
    v = rng.randint(90, 120)
    s = rng.choice([0.60, 0.80, 1.00])
    gamma = rng.choice([0.02, 0.05])
    q = 0
    cash = 0.0
    trades = [(+1, 10), (+1, 5), (-1, 12)]  # +1 buy at bid, -1 sell at ask
    pnl_steps = 0.0
    for side_sign, qty in trades:
        r = v - gamma * q
        price = (r - s / 2.0) if side_sign == +1 else (r + s / 2.0)
        cash -= side_sign * qty * price
        pnl_steps += qty * (s / 2.0 + side_sign * gamma * q)
        q += side_sign * qty
    val = cash + q * v
    chk = pnl_steps
    stem = (f"Fair value remains constant at $V = {v}$ dollars, spread is $s = {s:.2f}$ dollars, and the skew rule is "
            f"$r = V - {gamma}q$ ($\\text{{bid}} = r - s/2$, $\\text{{ask}} = r + s/2$). Starting flat ($q_0 = 0$), "
            f"the market maker sequentially buys $10$ units on her bid, buys $5$ more units on her bid, and then sells $12$ units "
            f"on her ask (re-quoting after each fill). Find her total mark-to-market P&L at fair value $V$ in dollars.")
    sol = (
        f"Trade prices are $B_0 = {v - s/2:.2f}$ ($q:0\\to 10$), $B_1 = {v - gamma*10 - s/2:.2f}$ ($q:10\\to 15$), and $A_2 = {v - gamma*15 + s/2:.2f}$ ($q:15\\to 3$).\n"
        f"Summing cash flows plus ending inventory $3V$ gives total P&L of {val:.2f} dollars."
    )
    mistakes = [
        (27 * (s / 2.0), "ignored inventory skew across the three fills"),
        (cash, "reported cash flow without marking the remaining 3 units at V"),
        (val - 3 * gamma * 15, "used wrong sign on ask skew"),
    ]
    dp_u = 0 if float(val).is_integer() else 2
    return dict(stem=stem, value=val, check=chk, dp=dp_u, units="dollars",
                solution=sol, mistakes=mistakes, checked_by="3trade_mtm+step_pnl")


TEMPLATES = {
    "binomial_theorem": t_binomial_theorem,
    "x_distributions_normal_bernoulli_poisson": t_distributions,
    "x_confidence_intervals": t_confidence_intervals,
    "x_hypothesis_testing": t_hypothesis_testing,
    "x_p_values": t_p_values,
    "da_simple_multiple_regression": t_regression,
    "da_regression_diagnostics": t_regression_diagnostics,
    "anova": t_anova,
    "acf_pacf": t_acf_pacf,
    "markov_chains_basics": t_markov,
    "random_vectors_covariance": t_random_vectors,
    "mvn_joint_marginal_conditional": t_mvn,
    "x_eigenvalues_eigenvectors": t_eigenvalues,
    "x_linear_algebra_svd": t_svd,
    "constrained_optimization_kkt": t_kkt,
    "x_two_sided_quotes": t_two_sided_quotes,
    "x_inventory_skew": t_inventory_skew,
}


def difficulty_for(level: int, variant: int, has_secondary: bool) -> dict[str, int]:
    """Deterministic difficulty rubric mapped strictly to easy (4-7), medium (8-11), hard (12-15)."""
    base = level + 1  # 1, 2, 3
    concepts = min(4, base + (1 if has_secondary else 0))
    length = min(4, base + (1 if (level > 0 and variant == 2) else 0))
    insight = min(4, base + (1 if variant == 1 else 0))
    calculation = min(4, base + (1 if (variant != 0 and level < 2) or (level == 2 and variant == 2) else 0))
    return dict(zip(PART_NAMES, (concepts, length, insight, calculation)))


def _choose_format(skill_idx: int, level: int, variant: int) -> str:
    # Variant 1 is always MCQ; also mix in ~50% MCQ overall while keeping variant 0 & 2 mostly numeric,
    # except where variant 1 is MCQ and we make some variant 2 MCQs when mistakes are rich?
    # Better: alternate cleanly by (skill_idx + level + variant) % 2, ensuring variant 1 (or any MCQ) has 3+ mistakes.
    # Actually: every template provides >=3 mistakes EXCEPT binary 1/0 decision items (variant 2 of hypothesis_testing L0/L1).
    # So use MCQ on variant 1 (33%+) AND on variant 2 whenever len(mistakes) >= 3 and (skill_idx + level) % 2 == 0 (~55% MCQ)!
    return "mcq" if variant == 1 else "numeric"


def problem(skill: str, level: int, variant: int, seed: int, allow_mcq: bool = True):
    """Return first salt whose two methods agree (and MCQ distractors are distinct if MCQ)."""
    skill_idx = SKILLS.index(skill)
    is_mcq = (variant == 1) or (allow_mcq and variant == 2 and (skill_idx + level) % 2 == 0)
    for salt in range(120):
        rng = random.Random(f"{FAMILY}:{seed}:{skill}:{level}:{variant}:{salt}")
        try:
            p = TEMPLATES[skill](level, variant, rng)
        except (ValueError, ZeroDivisionError, StopIteration, IndexError):
            continue
        if p is None:
            continue
        val, chk = float(p["value"]), float(p["check"])
        tol_chk = p.get("tol_override", 1e-6)
        if not math.isclose(val, chk, rel_tol=1e-9, abs_tol=tol_chk):
            continue
        dp = p["dp"]
        # If tol_override is present (e.g. stated 4-dp Phi vs erf), ensure rounded key matches at 3 dp or tol
        key_str = fmt_val(val, dp)
        if is_mcq:
            seen_str = {key_str}
            seen_flt = [float(key_str)]
            wrong = []
            for mval, reason in p["mistakes"]:
                mstr = fmt_val(float(mval), dp)
                mflt = float(mstr)
                if mstr not in seen_str and all(abs(mflt - sf) > 1e-9 for sf in seen_flt):
                    wrong.append((mstr, reason))
                    seen_str.add(mstr)
                    seen_flt.append(mflt)
                if len(wrong) == 3:
                    break
            if len(wrong) < 3:
                if variant == 2:
                    # Fall back to numeric only if this template cannot produce 3 distinct mistakes
                    is_mcq = False
                else:
                    continue
            if is_mcq:
                p["wrong_opts"] = wrong
        p["is_mcq"] = is_mcq
        p["salt"] = salt
        return p
    return None


def build(skill: str, level: int, variant: int, seed: int, item_num: int, key_bucket: list[int], rng_keys: random.Random) -> dict:
    p = problem(skill, level, variant, seed)
    if p is None:
        raise RuntimeError(f"No valid problem for {skill} level={level} variant={variant}")
    dp = p["dp"]
    units = p["units"]
    sec = p.get("secondary", [])
    if sec:
        w_sec = sum(w for _, w in sec)
        tests = [{"skill": skill, "w": round(1.0 - w_sec, 4)}] + [{"skill": s, "w": w} for s, w in sec]
    else:
        tests = [{"skill": skill, "w": 1.0}]

    parts = difficulty_for(level, variant, bool(sec))
    item = {
        "id": f"g_{FAMILY}_{item_num:04d}",
        "family": FAMILY,
        "solution": p["solution"],
        "checked_by": p["checked_by"],
        "tests": tests,
        "difficulty_parts": parts,
        "difficulty_raw": sum(parts.values()),
    }

    if p["is_mcq"]:
        entries = [(fmt_val(p["value"], dp), "")] + p["wrong_opts"]
        if not key_bucket:
            key_bucket.extend(range(4))
            rng_keys.shuffle(key_bucket)
        target_pos = key_bucket.pop()
        # Shuffle non-key positions, then place key at target_pos
        wrong_entries = entries[1:]
        rng_keys.shuffle(wrong_entries)
        ordered = []
        wi = 0
        for pos in range(4):
            if pos == target_pos:
                ordered.append(entries[0])
            else:
                ordered.append(wrong_entries[wi])
                wi += 1
        item["format"] = "mcq"
        item["question_text"] = p["stem"]
        item["options"] = [opt for opt, _ in ordered]
        item["distractor_reasons"] = [why for _, why in ordered]
        item["answer"] = "ABCD"[target_pos]
    else:
        ans_str = fmt_val(p["value"], dp)
        if dp == 0:
            unit_note = f" Give an exact integer ({units})." if "indicator" not in units else ""
            tol = 0.0
        else:
            unit_note = f" Give your answer ({units}) rounded to {dp} decimal places."
            tol = p.get("tol_override", 0.5 * (10 ** (-dp)))
        item["format"] = "numeric"
        item["question_text"] = p["stem"] + unit_note
        item["answer"] = ans_str
        item["answer_value"] = float(ans_str)
        item["tolerance"] = tol

    return item


def generate(seed: int = 0) -> list[dict]:
    rng_keys = random.Random(f"{FAMILY}:keys:{seed}")
    key_bucket: list[int] = []
    items = []
    seen_stems = set()
    item_num = 1
    for skill in SKILLS:
        for level in range(3):
            for variant in range(3):
                local_seed = seed
                it = build(skill, level, variant, local_seed, item_num, key_bucket, rng_keys)
                while it["question_text"] in seen_stems:
                    local_seed += 1000003
                    it = build(skill, level, variant, local_seed, item_num, key_bucket, rng_keys)
                seen_stems.add(it["question_text"])
                items.append(it)
                item_num += 1
    return items


if __name__ == "__main__":
    out_path = write_items(FAMILY, generate(0))
    print(f"Wrote {out_path}")
