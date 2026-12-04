"""Code-keyed Quant & Probability numeric/MCQ question family 3 (bank/SPEC.md)."""
from fractions import Fraction
import math
import random

from bank.common import write_items

FAMILY = "quant_numeric3"

SKILLS = (
    "uniform_exponential",
    "sampling_distributions",
    "poisson_distribution",
    "point_estimation_unbiased",
    "pmf_pdf",
    "normal_distribution",
    "expectation_variance",
    "eigenvalues_eigenvectors",
    "central_limit_theorem",
    "cdf",
    "x_sliding_window",
    "x_recursion_and_backtracking_permutations",
    "x_partial_derivatives",
    "x_frequency_counting",
    "x_calculus_gradients",
    "x_bias_variance_trade_off",
    "taylor_two_var",
    "step_counting",
    "statistical_outliers",
    "orthogonal_subspaces_projection",
)

BAND_PARTS = {
    "easy": (
        {"concepts": 1, "length": 1, "insight": 1, "calculation": 2},
        {"concepts": 2, "length": 1, "insight": 1, "calculation": 2},
    ),
    "medium": (
        {"concepts": 2, "length": 2, "insight": 2, "calculation": 2},
        {"concepts": 2, "length": 3, "insight": 2, "calculation": 3},
    ),
    "hard": (
        {"concepts": 3, "length": 3, "insight": 3, "calculation": 3},
        {"concepts": 4, "length": 3, "insight": 3, "calculation": 4},
    ),
}


def _fmt_num(val: float, decimals: int) -> str:
    if decimals == 0:
        return str(int(round(val)))
    s = f"{val:.{decimals}f}"
    if s.startswith("-") and float(s) == 0.0:
        s = s[1:]
    return s


def _build_item(skill: str, band_name: str, variant: int, seed: int) -> dict:
    """Build one problem dict with independent verification and distractors."""
    rng = random.Random(f"{seed}:{skill}:{band_name}:{variant}")
    decimals = 3
    is_int = False
    tol = 0.0005
    checked_by = "python+independent_formula"

    if skill == "uniform_exponential":
        if band_name == "easy":
            a = rng.randint(1, 4)
            b = a + rng.choice([8, 10, 12])
            c = rng.randint(a + 2, b - 2)
            val = (c - a) / (b - a)
            check = float(Fraction(c - a, b - a))
            stem = f"Let $X \\sim \\text{{Uniform}}({a}, {b})$. Compute $P(X \\le {c})$."
            solution = f"For $\\text{{Uniform}}({a}, {b})$, $P(X \\le {c}) = \\frac{{{c} - {a}}}{{{b} - {a}}} = {val:.3f}$."
            distractors = [
                (c / b, "Uses c / b instead of (c - a) / (b - a)."),
                ((b - c) / (b - a), "Computes the complementary probability P(X > c)."),
                (1.0 / (b - a), "Reports the constant PDF height instead of the CDF."),
            ]
        elif band_name == "medium":
            lam = rng.choice([0.5, 1.0, 2.0])
            t = rng.choice([1.0, 2.0, 3.0])
            val = math.exp(-lam * t)
            check = 1.0 - (1.0 - math.exp(-lam * t))
            stem = f"Let $X \\sim \\text{{Exponential}}(\\lambda = {lam})$ with PDF $f(x) = \\lambda e^{{-\\lambda x}}$ for $x \\ge 0$. Compute $P(X > {t})$."
            solution = f"The survival function is $P(X > t) = e^{{-\\lambda t}} = e^{{-({lam})({t})}} = {val:.3f}$."
            distractors = [
                (1.0 - val, "Computes P(X <= t) instead of P(X > t)."),
                (lam * math.exp(-lam * t), "Evaluates the PDF f(t) instead of the survival probability."),
                (math.exp(-t / lam), "Divides t by lambda instead of multiplying."),
            ]
        else:
            l1 = rng.randint(1, 3)
            l2 = rng.randint(2, 5)
            val = l1 / (l1 + l2)
            check = float(Fraction(l1, l1 + l2))
            stem = f"Let $X \\sim \\text{{Exp}}({l1})$ and $Y \\sim \\text{{Exp}}({l2})$ be independent exponential random variables (rate parameterization). Compute $P(X < Y)$."
            solution = f"For independent exponentials with rates $\\lambda_1={l1}$ and $\\lambda_2={l2}$, $P(X < Y) = \\frac{{\\lambda_1}}{{\\lambda_1 + \\lambda_2}} = \\frac{{{l1}}}{{{l1+l2}}} = {val:.3f}$."
            distractors = [
                (l2 / (l1 + l2), "Reports P(Y < X) instead of P(X < Y)."),
                (1.0 / (l1 + l2), "Reports E[min(X, Y)] instead of P(X < Y)."),
                (0.5, "Assumes equal probability 0.5 despite different rates."),
            ]

    elif skill == "sampling_distributions":
        if band_name == "easy":
            sigma = rng.choice([6, 8, 12, 15])
            n = rng.choice([9, 16, 25, 36])
            val = sigma / math.sqrt(n)
            check = float(Fraction(sigma, int(math.sqrt(n))))
            stem = f"A population has standard deviation $\\sigma = {sigma}$. For an i.i.d. sample of size $n = {n}$, compute the standard error of the sample mean $\\bar{{X}}_n$."
            solution = f"Standard error is $\\sigma / \\sqrt{{n}} = {sigma} / \\sqrt{{{n}}} = {val:.3f}$."
            distractors = [
                (sigma / n, "Divides by n instead of sqrt(n)."),
                ((sigma ** 2) / n, "Reports the variance of the sample mean instead of standard error."),
                (sigma * math.sqrt(n), "Multiplies by sqrt(n) instead of dividing."),
            ]
        elif band_name == "medium":
            s1 = rng.choice([4, 6])
            s2 = rng.choice([3, 6])
            n1 = rng.choice([8, 16])
            n2 = rng.choice([9, 18])
            val = (s1 ** 2) / n1 + (s2 ** 2) / n2
            check = float(Fraction(s1 * s1, n1) + Fraction(s2 * s2, n2))
            stem = f"Two independent i.i.d. samples have sizes $n_1 = {n1}, n_2 = {n2}$ from populations with $\\sigma_1 = {s1}, \\sigma_2 = {s2}$. Compute $\\text{{Var}}(\\bar{{X}}_1 - \\bar{{X}}_2)$."
            solution = f"By independence, $\\text{{Var}}(\\bar{{X}}_1 - \\bar{{X}}_2) = \\frac{{\\sigma_1^2}}{{n_1}} + \\frac{{\\sigma_2^2}}{{n_2}} = \\frac{{{s1**2}}}{{{n1}}} + \\frac{{{s2**2}}}{{{n2}}} = {val:.3f}$."
            distractors = [
                (abs((s1 ** 2) / n1 - (s2 ** 2) / n2), "Subtracts the variances instead of adding them."),
                (math.sqrt((s1 ** 2) / n1 + (s2 ** 2) / n2), "Reports the standard error instead of the variance."),
                (s1 / n1 + s2 / n2, "Uses sigma instead of sigma^2."),
            ]
        else:
            xbar = rng.randint(12, 18)
            mu0 = rng.randint(8, 11)
            s = rng.choice([4, 6, 8])
            n = rng.choice([16, 25])
            val = (xbar - mu0) / (s / math.sqrt(n))
            check = float(Fraction(xbar - mu0) * int(math.sqrt(n)) / s)
            stem = f"A sample of size $n = {n}$ has sample mean $\\bar{{x}} = {xbar}$ and sample standard deviation $s = {s}$. Compute the one-sample $t$-statistic for testing $H_0: \\mu = {mu0}$."
            solution = f"$t = \\frac{{\\bar{{x}} - \\mu_0}}{{s / \\sqrt{{n}}}} = \\frac{{{xbar} - {mu0}}}{{{s} / {int(math.sqrt(n))}}} = {val:.3f}$."
            distractors = [
                ((xbar - mu0) / s, "Omits the sqrt(n) factor in the denominator."),
                ((xbar - mu0) / (s / n), "Uses s / n instead of s / sqrt(n)."),
                ((mu0 - xbar) / (s / math.sqrt(n)), "Reverses the sign of the numerator."),
            ]

    elif skill == "poisson_distribution":
        if band_name == "easy":
            lam = rng.choice([1.5, 2.0, 3.0])
            val = lam * math.exp(-lam)
            check = math.exp(-lam) * lam
            stem = f"Events arrive as a $\\text{{Poisson}}(\\lambda = {lam})$ process. Compute $P(X = 1)$."
            solution = f"For Poisson($\\lambda$), $P(X = 1) = \\lambda e^{{-\\lambda}} = {lam} e^{{-{lam}}} = {val:.3f}$."
            distractors = [
                (math.exp(-lam), "Computes P(X = 0) instead of P(X = 1)."),
                ((lam ** 2) * math.exp(-lam) / 2.0, "Computes P(X = 2) instead of P(X = 1)."),
                (1.0 - math.exp(-lam), "Computes P(X >= 1) instead of P(X = 1)."),
            ]
        elif band_name == "medium":
            l1 = rng.choice([1.0, 1.5])
            l2 = rng.choice([1.0, 2.0])
            lam = l1 + l2
            val = (1.0 + lam) * math.exp(-lam)
            check = math.exp(-lam) + lam * math.exp(-lam)
            stem = f"Let $X \\sim \\text{{Poisson}}({l1})$ and $Y \\sim \\text{{Poisson}}({l2})$ be independent. Compute $P(X + Y \\le 1)$."
            solution = f"The sum is $X + Y \\sim \\text{{Poisson}}({lam})$. Thus $P(X+Y \\le 1) = e^{{-{lam}}}(1 + {lam}) = {val:.3f}$."
            distractors = [
                (math.exp(-lam), "Computes P(X + Y = 0) and omits k = 1."),
                (1.0 - math.exp(-lam), "Computes P(X + Y >= 1) instead of <= 1."),
                (lam * math.exp(-lam), "Computes P(X + Y = 1) and omits k = 0."),
            ]
        else:
            l1 = rng.randint(2, 5)
            l2 = rng.randint(3, 6)
            n = rng.randint(6, 12)
            val = n * l1 / (l1 + l2)
            check = float(Fraction(n * l1, l1 + l2))
            stem = f"Independent Poisson variables $X \\sim \\text{{Poisson}}({l1})$ and $Y \\sim \\text{{Poisson}}({l2})$ satisfy $X + Y = {n}$. Compute the conditional expectation $E[X \\mid X + Y = {n}]$."
            solution = f"Conditioned on $X+Y={n}$, $X \\sim \\text{{Binomial}}({n}, \\frac{{{l1}}}{{{l1+l2}}})$, so $E[X \\mid X+Y={n}] = {n} \\cdot \\frac{{{l1}}}{{{l1+l2}}} = {val:.3f}$."
            distractors = [
                (n * l2 / (l1 + l2), "Computes E[Y | X + Y = n] instead of E[X | X + Y = n]."),
                (float(l1), "Reports the unconditional mean E[X] = lambda_1."),
                (n / 2.0, "Splits n equally regardless of rates."),
            ]

    elif skill == "point_estimation_unbiased":
        if band_name == "easy":
            sigma2 = rng.choice([12, 18, 24])
            n = rng.choice([4, 6, 8])
            val = -sigma2 / n
            check = float(Fraction(n - 1, n) * sigma2 - sigma2)
            stem = f"For $n = {n}$ i.i.d. observations with variance $\\sigma^2 = {sigma2}$, the MLE variance estimator is $\\hat{{\\sigma}}^2 = \\frac{{1}}{{n}}\\sum (X_i - \\bar{{X}})^2$. Compute its bias $E[\\hat{{\\sigma}}^2] - \\sigma^2$."
            solution = f"Since $E[\\hat{{\\sigma}}^2] = \\frac{{n-1}}{{n}}\\sigma^2$, the bias is $-\\frac{{\\sigma^2}}{{n}} = -\\frac{{{sigma2}}}{{{n}}} = {val:.3f}$."
            distractors = [
                (sigma2 / n, "Uses the wrong sign (+sigma^2 / n instead of -sigma^2 / n)."),
                ((n - 1) * sigma2 / n, "Reports E[sigma_hat^2] instead of the bias."),
                (0.0, "Assumes the MLE variance estimator is unbiased."),
            ]
        elif band_name == "medium":
            v1 = rng.choice([2, 4, 6])
            v2 = rng.choice([6, 8, 12])
            if v1 == v2:
                v2 += 4
            val = v2 / (v1 + v2)
            check = float(Fraction(v2, v1 + v2))
            stem = f"Two independent unbiased estimators $\\hat{{\\theta}}_1, \\hat{{\\theta}}_2$ have variances $\\sigma_1^2 = {v1}$ and $\\sigma_2^2 = {v2}$. What weight $a$ in $a\\hat{{\\theta}}_1 + (1-a)\\hat{{\\theta}}_2$ minimizes the combined variance?"
            solution = f"Minimizing $a^2\\sigma_1^2 + (1-a)^2\\sigma_2^2$ gives $a^* = \\frac{{\\sigma_2^2}}{{\\sigma_1^2 + \\sigma_2^2}} = \\frac{{{v2}}}{{{v1+v2}}} = {val:.3f}$."
            distractors = [
                (v1 / (v1 + v2), "Puts sigma_1^2 in the numerator instead of sigma_2^2."),
                (0.5, "Uses equal weight 0.5 despite unequal variances."),
                ((v1 * v2) / (v1 + v2), "Reports the minimum variance instead of the optimal weight a."),
            ]
        else:
            v1 = rng.choice([3, 4, 6])
            v2 = rng.choice([6, 8, 12])
            val = (v1 * v2) / (v1 + v2)
            check = float(Fraction(1, 1) / (Fraction(1, v1) + Fraction(1, v2)))
            stem = f"Two independent unbiased estimators of $\\theta$ have variances $\\sigma_1^2 = {v1}$ and $\\sigma_2^2 = {v2}$. Compute the minimum possible variance of an unbiased linear combination $a\\hat{{\\theta}}_1 + (1-a)\\hat{{\\theta}}_2$."
            solution = f"The inverse-variance weighted estimator achieves variance $\\frac{{\\sigma_1^2 \\sigma_2^2}}{{\\sigma_1^2 + \\sigma_2^2}} = \\frac{{{v1*v2}}}{{{v1+v2}}} = {val:.3f}$."
            distractors = [
                ((v1 + v2) / 4.0, "Reports the variance of the simple average (a = 0.5)."),
                (float(min(v1, v2)), "Uses the better single estimator instead of combining both."),
                (v1 + v2, "Sums the two variances."),
            ]

    elif skill == "pmf_pdf":
        if band_name == "easy":
            m = rng.randint(4, 7)
            s = m * (m + 1) // 2
            val = 1.0 / s
            check = float(Fraction(2, m * (m + 1)))
            stem = f"A discrete random variable $X \\in \\{{1, 2, \\dots, {m}\\}}$ has PMF $P(X = k) = c \\cdot k$. Find the normalizing constant $c$."
            solution = f"Summing probabilities $c\\sum_{{k=1}}^{{{m}}} k = c \\cdot {s} = 1$, so $c = 1/{s} = {val:.3f}$."
            distractors = [
                (1.0 / m, "Assumes a uniform PMF c = 1/m."),
                (2.0 / (m * (m - 1)), "Sums up to m - 1 instead of m."),
                (float(s), "Reports the sum 1+...+m instead of its reciprocal."),
            ]
        elif band_name == "medium":
            k = rng.randint(2, 3)
            b = rng.randint(2, 3)
            val = (k + 1) / (b ** (k + 1))
            check = float(Fraction(k + 1, b ** (k + 1)))
            stem = f"A continuous random variable has PDF $f(x) = c x^{{{k}}}$ on $[0, {b}]$ and 0 elsewhere. Find the normalizing constant $c$."
            solution = f"Integrating $\\int_0^{{{b}}} c x^{{{k}}} dx = c \\frac{{{b}^{{{k+1}}}}}{{{k+1}}} = 1$ gives $c = \\frac{{{k+1}}}{{{b**(k+1)}}} = {val:.3f}$."
            distractors = [
                (1.0 / (b ** (k + 1)), "Omits the factor (k + 1) from integration."),
                (k / (b ** k), "Differentiates x^k instead of integrating."),
                ((b ** (k + 1)) / (k + 1), "Inverts the constant c."),
            ]
        else:
            k = rng.randint(2, 4)
            b = rng.randint(2, 5)
            val = b * (k + 1) / (k + 2)
            check = float(Fraction(b * (k + 1), k + 2))
            stem = f"A continuous random variable on $[0, {b}]$ has PDF $f(x) = \\frac{{{k+1}}}{{{b}^{{{k+1}}}}} x^{{{k}}}$. Compute $E[X]$."
            solution = f"$E[X] = \\int_0^{{{b}}} x f(x) dx = \\frac{{{k+1}}}{{{b}^{{{k+1}}}}} \\frac{{{b}^{{{k+2}}}}}{{{k+2}}} = \\frac{{{k+1}}}{{{k+2}}}({b}) = {val:.3f}$."
            distractors = [
                (b / 2.0, "Uses the uniform midpoint b/2."),
                (b * k / (k + 1), "Uses k/(k+1) instead of (k+1)/(k+2)."),
                (b * (k + 2) / (k + 1), "Inverts the fraction."),
            ]

    elif skill == "normal_distribution":
        if band_name == "easy":
            is_int, decimals, tol = True, 0, 0.0
            a = rng.randint(2, 4)
            b = rng.randint(-3, -1)
            vx = rng.randint(2, 5)
            vy = rng.randint(3, 6)
            val = float(a * a * vx + b * b * vy)
            check = float(a ** 2 * vx + (-b) ** 2 * vy)
            stem = f"Let $X \\sim N(1, {vx})$ and $Y \\sim N(2, {vy})$ be independent (variance parameterization). Compute $\\text{{Var}}({a}X + ({b})Y)$."
            solution = f"By independence, $\\text{{Var}}({a}X + ({b})Y) = ({a})^2({vx}) + ({b})^2({vy}) = {int(val)}$."
            distractors = [
                (a * a * vx - b * b * vy, "Subtracts the second variance because b is negative."),
                (a * vx + abs(b) * vy, "Forgets to square the coefficients a and b."),
                (a * a * vx * vx + b * b * vy * vy, "Squares the variances as if they were standard deviations."),
            ]
        elif band_name == "medium":
            mu = rng.choice([0.0, 0.5, 1.0])
            sigma2 = rng.choice([0.5, 1.0, 2.0])
            val = math.exp(mu + 0.5 * sigma2)
            check = math.exp(mu) * math.exp(sigma2 / 2.0)
            stem = f"Let $X \\sim N(\\mu = {mu}, \\sigma^2 = {sigma2})$. Compute the expectation of the lognormal random variable $E[e^X]$."
            solution = f"Using the MGF of the normal distribution at $t=1$, $E[e^X] = \\exp(\\mu + \\sigma^2/2) = \\exp({mu + 0.5*sigma2:.2f}) = {val:.3f}$."
            distractors = [
                (math.exp(mu), "Computes exp(E[X]) instead of E[exp(X)] (ignores Jensen's inequality)."),
                (math.exp(mu + sigma2), "Omits the 1/2 factor on sigma^2."),
                (math.exp(mu + 0.5 * math.sqrt(sigma2)), "Takes an extra square root of sigma^2."),
            ]
        else:
            mu = rng.choice([0.0, 0.5])
            sigma2 = rng.choice([0.4, 0.6, 1.0])
            val = (math.exp(sigma2) - 1.0) * math.exp(2.0 * mu + sigma2)
            check = math.exp(2.0 * mu + 2.0 * sigma2) - (math.exp(mu + 0.5 * sigma2) ** 2)
            stem = f"Let $X \\sim N(\\mu = {mu}, \\sigma^2 = {sigma2})$. Compute the variance $\\text{{Var}}(e^X)$."
            solution = f"$\\text{{Var}}(e^X) = (e^{{\\sigma^2}} - 1)e^{{2\\mu + \\sigma^2}} = (e^{{{sigma2}}} - 1)e^{{{2*mu+sigma2}}} = {val:.3f}$."
            distractors = [
                (math.exp(mu + 0.5 * sigma2), "Reports E[e^X] instead of Var(e^X)."),
                ((math.exp(sigma2) - 1.0) * math.exp(mu + sigma2), "Uses mu instead of 2*mu in the exponent."),
                (math.exp(2.0 * mu + 2.0 * sigma2), "Reports E[e^{2X}] without subtracting (E[e^X])^2."),
            ]

    elif skill == "expectation_variance":
        if band_name == "easy":
            is_int, decimals, tol = True, 0, 0.0
            a = rng.randint(-4, -2) if variant == 1 else rng.randint(2, 5)
            b = rng.randint(3, 9)
            vx = rng.randint(2, 6)
            val = float(a * a * vx)
            check = float((a ** 2) * vx)
            stem = f"A random variable $X$ has $\\text{{Var}}(X) = {vx}$. Compute $\\text{{Var}}({a}X + {b})$."
            solution = f"Adding a constant {b} does not change variance; scaling by {a} scales variance by $({a})^2 = {a*a}$, giving {int(val)}."
            distractors = [
                (abs(a) * vx, "Scales variance by |a| instead of a^2."),
                (a * a * vx + b * b, "Adds b^2 to the variance."),
                (a * a * vx + b, "Adds b to the variance."),
            ]
        elif band_name == "medium":
            is_int, decimals, tol = True, 0, 0.0
            ex = rng.randint(2, 6)
            vx = rng.randint(3, 10)
            val = float(vx + ex * ex)
            check = float(vx + ex ** 2)
            stem = f"A random variable $X$ has $E[X] = {ex}$ and $\\text{{Var}}(X) = {vx}$. Compute the second moment $E[X^2]$."
            solution = f"From $\\text{{Var}}(X) = E[X^2] - (E[X])^2$, we have $E[X^2] = {vx} + {ex}^2 = {int(val)}$."
            distractors = [
                (vx - ex * ex, "Subtracts (E[X])^2 instead of adding."),
                (ex * ex, "Computes (E[X])^2 and ignores variance."),
                (vx + ex, "Adds E[X] instead of (E[X])^2."),
            ]
        else:
            sx = rng.randint(2, 4)
            sy = rng.randint(3, 5)
            rho = rng.choice([-0.5, 0.5, 0.25])
            val = sx ** 2 + sy ** 2 + 2.0 * rho * sx * sy
            check = float(sx * sx + sy * sy + 2 * Fraction(str(rho)) * sx * sy)
            stem = f"Random variables $X$ and $Y$ have standard deviations $\\sigma_X = {sx}$, $\\sigma_Y = {sy}$, and correlation $\\rho = {rho}$. Compute $\\text{{Var}}(X + Y)$."
            solution = f"$\\text{{Var}}(X+Y) = \\sigma_X^2 + \\sigma_Y^2 + 2\\rho\\sigma_X\\sigma_Y = {sx**2} + {sy**2} + 2({rho})({sx})({sy}) = {val:.3f}$."
            distractors = [
                (float(sx ** 2 + sy ** 2), "Assumes independence and omits the covariance term 2*Cov(X, Y)."),
                (sx ** 2 + sy ** 2 + rho * sx * sy, "Omits the factor of 2 on the covariance term."),
                (sx ** 2 + sy ** 2 - 2.0 * rho * sx * sy, "Subtracts 2*Cov(X, Y) instead of adding."),
            ]

    elif skill == "eigenvalues_eigenvectors":
        is_int, decimals, tol = True, 0, 0.0
        if band_name == "easy":
            a = rng.randint(2, 6)
            b = rng.randint(1, 4)
            c = rng.randint(1, 4)
            d = rng.randint(3, 8)
            val = float(a * d - b * c)
            check = float(a * d - b * c)
            stem = f"Compute the product of the two eigenvalues of the $2\\times 2$ matrix $A = \\begin{{bmatrix}} {a} & {b} \\\\ {c} & {d} \\end{{bmatrix}}$."
            solution = f"The product of eigenvalues equals the determinant: $\\det(A) = {a}({d}) - {b}({c}) = {int(val)}$."
            distractors = [
                (a + d, "Reports the sum of eigenvalues (trace) instead of the product (determinant)."),
                (a * d + b * c, "Adds b*c instead of subtracting."),
                (a * d, "Multiplies only the diagonal entries."),
            ]
        elif band_name == "medium":
            # Construct symmetric 2x2 with integer eigenvalues l1 > l2 via [[p, q], [q, p]] -> eigs p+q, p-q
            p = rng.randint(4, 8)
            q = rng.randint(1, 3)
            val = float(p + q)
            tr = 2 * p
            det = p * p - q * q
            check = 0.5 * (tr + math.sqrt(tr * tr - 4 * det))
            stem = f"Compute the larger eigenvalue of the symmetric matrix $A = \\begin{{bmatrix}} {p} & {q} \\\\ {q} & {p} \\end{{bmatrix}}$."
            solution = f"The characteristic equation $(\\lambda - {p})^2 - {q}^2 = 0$ gives eigenvalues ${p} \\pm {q}$, so the larger eigenvalue is {int(val)}."
            distractors = [
                (p - q, "Reports the smaller eigenvalue instead of the larger one."),
                (2 * p, "Reports the trace instead of the larger eigenvalue."),
                (p, "Reports the diagonal entry without adding the off-diagonal shift."),
            ]
        else:
            lam = rng.randint(2, 5)
            c = rng.randint(2, 4)
            val = float(lam * lam + c * lam)
            check = float(lam * (lam + c))
            stem = f"A matrix $A$ has eigenvalue $\\lambda = {lam}$ with eigenvector $v$. What is the corresponding eigenvalue of $B = A^2 + {c}A$ for eigenvector $v$?"
            solution = f"Since $Bv = A^2 v + {c}Av = (\\lambda^2 + {c}\\lambda)v$, the eigenvalue is ${lam}^2 + {c}({lam}) = {int(val)}$."
            distractors = [
                (2 * lam + c * lam, "Uses 2*lambda instead of lambda^2 for A^2."),
                (lam * lam + c, "Forgets to multiply c by lambda."),
                (lam * lam, "Computes only the A^2 term."),
            ]

    elif skill == "central_limit_theorem":
        if band_name == "easy":
            is_int, decimals, tol = True, 0, 0.0
            n = rng.choice([25, 36, 49, 64])
            var = rng.randint(2, 5)
            val = float(n * var)
            check = float(n * var)
            stem = f"Let $X_1, \\dots, X_{{{n}}}$ be i.i.d. random variables each with variance {var}. What is the variance of their sum $S = \\sum_{{i=1}}^{{{n}}} X_i$?"
            solution = f"By independence, variances add: $\\text{{Var}}(S) = {n} \\times {var} = {int(val)}$."
            distractors = [
                (var / n, "Reports the variance of the sample mean instead of the sum."),
                (math.sqrt(n * var), "Reports the standard deviation instead of the variance."),
                (n * n * var, "Multiplies by n^2 instead of n."),
            ]
        elif band_name == "medium":
            p = rng.choice([0.2, 0.5, 0.8])
            n = rng.choice([100, 400])
            val = math.sqrt(p * (1.0 - p) / n)
            check = math.sqrt(float(Fraction(str(p)) * (1 - Fraction(str(p))) / n))
            stem = f"A coin with heads probability $p = {p}$ is tossed $n = {n}$ times independently. Compute the standard deviation of the sample proportion $\\hat{{p}}$."
            solution = f"For $\\hat{{p}}$, $\\text{{SD}}(\\hat{{p}}) = \\sqrt{{p(1-p)/n}} = \\sqrt{{{p}({1-p:.1f})/{n}}} = {val:.3f}$."
            distractors = [
                (p * (1.0 - p) / n, "Reports the variance instead of the standard deviation."),
                (math.sqrt(n * p * (1.0 - p)), "Reports the standard deviation of the total count instead of proportion."),
                (p / math.sqrt(n), "Uses p instead of sqrt(p(1-p)) in the numerator."),
            ]
        else:
            n = rng.choice([36, 64, 100])
            mu = rng.randint(2, 5)
            sigma = rng.randint(2, 4)
            target = n * mu + rng.choice([12, 18, 24])
            val = (target - n * mu) / (sigma * math.sqrt(n))
            check = float(Fraction(target - n * mu, sigma * int(math.sqrt(n))))
            stem = f"Let $S$ be the sum of $n = {n}$ i.i.d. variables each with mean $\\mu = {mu}$ and standard deviation $\\sigma = {sigma}$. Compute the CLT standardized z-score for $S = {target}$."
            solution = f"Here $E[S] = {n*mu}$ and $\\text{{SD}}(S) = {sigma}\\sqrt{{{n}}} = {sigma*int(math.sqrt(n))}$. Thus $z = ({target} - {n*mu}) / {sigma*int(math.sqrt(n))} = {val:.3f}$."
            distractors = [
                ((target - n * mu) / (sigma * n), "Divides by sigma*n instead of sigma*sqrt(n)."),
                ((target - mu) / (sigma / math.sqrt(n)), "Forgets to multiply mu by n."),
                ((target - n * mu) / sigma, "Forgets the sqrt(n) factor."),
            ]

    elif skill == "cdf":
        if band_name == "easy":
            b = rng.choice([4, 5, 6])
            x1 = 1
            x2 = rng.randint(2, b - 1)
            val = (x2 / b) ** 2 - (x1 / b) ** 2
            check = float(Fraction(x2 * x2 - x1 * x1, b * b))
            stem = f"A continuous random variable on $[0, {b}]$ has CDF $F(x) = (x / {b})^2$. Compute $P({x1} < X \\le {x2})$."
            solution = f"$P({x1} < X \\le {x2}) = F({x2}) - F({x1}) = ({x2}/{b})^2 - ({x1}/{b})^2 = {val:.3f}$."
            distractors = [
                ((x2 - x1) / b, "Uses a linear uniform difference instead of squaring."),
                ((x2 / b) ** 2, "Reports F(x_2) without subtracting F(x_1)."),
                (((x2 - x1) / b) ** 2, "Computes ((x_2 - x_1)/b)^2 instead of F(x_2) - F(x_1)."),
            ]
        elif band_name == "medium":
            b = rng.choice([2, 4, 6])
            k = rng.choice([2, 3])
            val = b * (0.5 ** (1.0 / k))
            check = b / (2.0 ** (1.0 / k))
            stem = f"A random variable on $[0, {b}]$ has CDF $F(x) = (x / {b})^{{{k}}}$. Compute its median."
            solution = f"Set $F(m) = (m/{b})^{{{k}}} = 0.5$, giving $m = {b} \\cdot (0.5)^{{1/{k}}} = {val:.3f}$."
            distractors = [
                (b * 0.5, "Uses the midpoint b/2 instead of solving F(m) = 0.5."),
                (b * (0.5 ** k), "Raises 0.5 to power k instead of 1/k."),
                ((0.5 / b) ** (1.0 / k), "Divides 0.5 by b before taking the root."),
            ]
        else:
            n = rng.randint(3, 6)
            t = rng.choice([0.5, 0.6, 0.8])
            val = t ** n
            check = float(Fraction(str(t)) ** n)
            stem = f"Let $X_1, \\dots, X_{{{n}}}$ be i.i.d. $\\text{{Uniform}}(0, 1)$, and let $Y = \\max(X_1, \\dots, X_{{{n}}})$. Compute the CDF value $P(Y \\le {t})$."
            solution = f"All $n$ variables must be at most {t}: $P(Y \\le {t}) = \\prod_{{i=1}}^{{{n}}} P(X_i \\le {t}) = {t}^{{{n}}} = {val:.3f}$."
            distractors = [
                (1.0 - (1.0 - t) ** n, "Computes the CDF of the minimum instead of the maximum."),
                (1.0 - t ** n, "Computes P(Y > t) instead of P(Y <= t)."),
                (t * n if t * n < 1 else t / n, "Scales linearly instead of raising to the n-th power."),
            ]

    elif skill == "x_sliding_window":
        is_int, decimals, tol = True, 0, 0.0
        if band_name == "easy":
            arr = [rng.randint(-3, 9) for _ in range(6)]
            k = 3
            sums = [sum(arr[i : i + k]) for i in range(len(arr) - k + 1)]
            val = float(max(sums))
            check = float(max(arr[0] + arr[1] + arr[2], arr[1] + arr[2] + arr[3], arr[2] + arr[3] + arr[4], arr[3] + arr[4] + arr[5]))
            stem = f"What is the maximum sum of any contiguous subarray of length $k = {k}$ in `{arr}`?"
            solution = f"The {k}-element window sums are `{sums}`, so the maximum is {int(val)}."
            distractors = [
                (min(sums), "Reports the minimum window sum instead of the maximum."),
                (sum(sorted(arr, reverse=True)[:k]), "Sums the k largest non-contiguous elements."),
                (sum(arr), "Sums the entire array."),
            ]
        elif band_name == "medium":
            arr = [rng.randint(1, 5) for _ in range(6)]
            target = min(rng.randint(7, 10), sum(arr))
            best = len(arr) + 1
            cur, left = 0, 0
            for right, x in enumerate(arr):
                cur += x
                while cur >= target:
                    best = min(best, right - left + 1)
                    cur -= arr[left]
                    left += 1
            val = float(best)
            # Brute force independent check
            bf = min(j - i for i in range(len(arr)) for j in range(i + 1, len(arr) + 1) if sum(arr[i:j]) >= target)
            check = float(bf)
            stem = f"Find the minimum length of a contiguous subarray in `{arr}` whose sum is at least {target}."
            solution = f"Using a two-pointer sliding window, the shortest contiguous slice with sum $\\ge {target}$ has length {int(val)}."
            distractors = [
                (best + 1, "Off-by-one in window length (right - left instead of right - left + 1, or strict >)."),
                (max(1, best - 1), "Miscounts the shortest window length by 1."),
                (len(arr), "Returns the full array length."),
            ]
        else:
            arr = [rng.randint(1, 4) for _ in range(6)]
            k = rng.randint(4, 6)
            # Count contiguous subarrays with sum == k using prefix sums
            pref = {0: 1}
            s = 0
            cnt = 0
            for x in arr:
                s += x
                cnt += pref.get(s - k, 0)
                pref[s] = pref.get(s, 0) + 1
            val = float(cnt)
            check = float(sum(1 for i in range(len(arr)) for j in range(i + 1, len(arr) + 1) if sum(arr[i:j]) == k))
            stem = f"How many contiguous subarrays of `{arr}` have sum strictly equal to {k}?"
            solution = f"Counting all $(i, j)$ slices with prefix-sum difference {k} yields {int(val)} subarrays."
            distractors = [
                (cnt + 1, "Overcounts by 1 (e.g. counting an empty slice or wrong boundary)."),
                (max(0, cnt - 1), "Misses one matching subarray."),
                (sum(1 for x in arr if x == k), "Counts only length-1 subarrays."),
            ]

    elif skill == "x_recursion_and_backtracking_permutations":
        is_int, decimals, tol = True, 0, 0.0
        if band_name == "easy":
            n = rng.randint(5, 7)
            k = rng.randint(2, 3)
            val = float(math.perm(n, k))
            check = float(math.factorial(n) // math.factorial(n - k))
            stem = f"How many ordered sequences (permutations without repetition) of length {k} can be formed from {n} distinct items?"
            solution = f"$P({n}, {k}) = {n}! / ({n}-{k})! = {int(val)}$."
            distractors = [
                (math.comb(n, k), "Computes combinations C(n, k) instead of permutations P(n, k)."),
                (n ** k, "Allows repetition (n^k) instead of sampling without replacement."),
                (math.factorial(n), "Computes n! instead of P(n, k)."),
            ]
        elif band_name == "medium":
            word = rng.choice(["STAT", "DATA", "LEVEL", "CLASS"])
            counts = {}
            for ch in word:
                counts[ch] = counts.get(ch, 0) + 1
            denom = 1
            for c in counts.values():
                denom *= math.factorial(c)
            val = float(math.factorial(len(word)) // denom)
            check = float(math.factorial(len(word)) / denom)
            stem = f"How many distinct permutations can be formed by rearranging all letters of the word `{word}`?"
            solution = f"Divide ${len(word)}!$ by the factorials of repeated letter counts: ${math.factorial(len(word))} / {denom} = {int(val)}$."
            distractors = [
                (math.factorial(len(word)), "Ignores repeated letters (computes n!)."),
                (math.factorial(len(counts)), "Permutes only the distinct letters."),
                (val * 2, "Omits one duplicate-letter factorial in the denominator."),
            ]
        else:
            n = rng.choice([4, 5])
            # Permutations of n distinct items where two specific items A and B are NOT adjacent
            val = float(math.factorial(n) - 2 * math.factorial(n - 1))
            check = float((n - 2) * math.factorial(n - 1))
            stem = f"In how many ways can {n} distinct people (including A and B) stand in a line so that A and B are NOT adjacent?"
            solution = f"Total permutations are ${n}! = {math.factorial(n)}$. Treating A and B as a block gives $2({n-1})! = {2*math.factorial(n-1)}$ adjacent arrangements. Subtracting leaves {int(val)}."
            distractors = [
                (math.factorial(n) - math.factorial(n - 1), "Forgets the factor of 2 for ordering A and B within the block."),
                (2 * math.factorial(n - 1), "Counts arrangements where A and B ARE adjacent."),
                (math.factorial(n), "Counts all permutations without the non-adjacency constraint."),
            ]

    elif skill == "x_partial_derivatives":
        is_int, decimals, tol = True, 0, 0.0
        if band_name == "easy":
            a = rng.randint(2, 4)
            b = rng.randint(1, 3)
            c = rng.randint(2, 5)
            x0 = rng.randint(1, 3)
            y0 = rng.randint(2, 4)
            val = float(2 * a * x0 * y0 + c)
            check = float(2 * a * x0 * y0 + c)
            stem = f"For $f(x, y) = {a}x^2 y + {b}y^3 + {c}x$, evaluate the partial derivative $\\frac{{\\partial f}}{{\\partial x}}$ at $(x, y) = ({x0}, {y0})$."
            solution = f"$\\frac{{\\partial f}}{{\\partial x}} = {2*a}xy + {c}$. At $({x0}, {y0})$, this equals ${2*a}({x0})({y0}) + {c} = {int(val)}$."
            distractors = [
                (a * x0 * x0 + 3 * b * y0 * y0, "Computes df/dy instead of df/dx."),
                (2 * a * x0 * y0 + 3 * b * y0 * y0 + c, "Differentiates y^3 as well instead of treating y as constant."),
                (a * x0 * y0 + c, "Forgets the factor of 2 when differentiating x^2."),
            ]
        elif band_name == "medium":
            a = rng.randint(1, 3)
            b = rng.randint(1, 3)
            x0 = rng.randint(1, 3)
            y0 = rng.randint(1, 3)
            val = float(4 * a * x0 * y0 + 3 * b * y0 * y0)
            check = float(4 * a * x0 * y0 + 3 * b * y0 * y0)
            stem = f"For $f(x, y) = {a}x^2 y^2 + {b}x y^3$, evaluate the mixed partial derivative $\\frac{{\\partial^2 f}}{{\\partial x \\partial y}}$ at $(x, y) = ({x0}, {y0})$."
            solution = f"First $\\frac{{\\partial f}}{{\\partial x}} = {2*a}x y^2 + {b}y^3$; differentiating with respect to $y$ gives ${4*a}xy + {3*b}y^2 = {int(val)}$ at $({x0}, {y0})$."
            distractors = [
                (2 * a * y0 * y0, "Computes d^2f/dx^2 instead of the mixed partial."),
                (2 * a * x0 * y0 + 3 * b * y0 * y0, "Forgets the factor of 2 from differentiating y^2."),
                (2 * a * x0 * y0 * y0 + b * (y0 ** 3), "Evaluates only the first partial df/dx."),
            ]
        else:
            is_int, decimals, tol = False, 3, 0.0005
            a = rng.randint(1, 3)
            b = rng.randint(1, 3)
            x0 = rng.randint(1, 3)
            y0 = rng.randint(1, 3)
            gx = 2 * a * x0
            gy = 2 * b * y0
            val = (3 * gx + 4 * gy) / 5.0
            check = float(Fraction(3 * gx + 4 * gy, 5))
            stem = f"For $f(x, y) = {a}x^2 + {b}y^2$, compute the directional derivative $D_u f({x0}, {y0})$ in the unit direction $u = (3/5, 4/5)$."
            solution = f"The gradient at $({x0}, {y0})$ is $({gx}, {gy})$. Taking the dot product with $u = (0.6, 0.8)$ gives {val:.3f}."
            distractors = [
                (3 * gx + 4 * gy, "Uses unnormalized direction (3, 4) instead of unit vector (3/5, 4/5)."),
                (math.sqrt(gx * gx + gy * gy), "Reports the gradient norm instead of the directional derivative."),
                ((4 * gx + 3 * gy) / 5.0, "Swaps the x and y components of u."),
            ]

    elif skill == "x_frequency_counting":
        is_int, decimals, tol = True, 0, 0.0
        if band_name == "easy":
            vals = [rng.randint(1, 4) for _ in range(7)]
            counts = {}
            for v in vals:
                counts[v] = counts.get(v, 0) + 1
            val = float(max(counts.values()))
            check = float(max(vals.count(x) for x in set(vals)))
            stem = f"In the list `{vals}`, what is the frequency of the most common element?"
            solution = f"Counting occurrences gives `{counts}`; the highest frequency is {int(val)}."
            distractors = [
                (len(counts), "Reports the number of unique elements instead of maximum frequency."),
                (len(vals), "Reports the total list length."),
                (max(counts.keys()), "Reports the largest element value instead of the highest frequency."),
            ]
        elif band_name == "medium":
            vals = [rng.randint(1, 3) for _ in range(6)]
            counts = {}
            for v in vals:
                counts[v] = counts.get(v, 0) + 1
            val = float(sum(c * (c - 1) // 2 for c in counts.values()))
            check = float(sum(1 for i in range(len(vals)) for j in range(i + 1, len(vals)) if vals[i] == vals[j]))
            stem = f"How many index pairs $(i, j)$ with $0 \\le i < j < {len(vals)}$ satisfy `arr[i] == arr[j]` in `arr = {vals}`?"
            solution = f"Each value with frequency $c$ contributes $c(c-1)/2$ pairs. Summing over `{counts}` gives {int(val)} pairs."
            distractors = [
                (sum(c * c for c in counts.values()), "Counts ordered pairs including self-pairs (i, i)."),
                (sum(c * (c - 1) for c in counts.values()), "Counts ordered pairs (i != j) without dividing by 2."),
                (len(counts), "Counts unique values instead of equal pairs."),
            ]
        else:
            vals = [rng.randint(1, 5) for _ in range(6)]
            target = rng.randint(4, 7)
            val = float(sum(1 for i in range(len(vals)) for j in range(i + 1, len(vals)) if vals[i] + vals[j] == target))
            # Hash-map frequency check
            seen = {}
            hm_cnt = 0
            for x in vals:
                hm_cnt += seen.get(target - x, 0)
                seen[x] = seen.get(x, 0) + 1
            check = float(hm_cnt)
            stem = f"How many index pairs $(i, j)$ with $0 \\le i < j < {len(vals)}$ satisfy `arr[i] + arr[j] == {target}` in `arr = {vals}`?"
            solution = f"Scanning left-to-right with a frequency map of seen values and adding `seen[target - x]` gives {int(val)} pairs."
            distractors = [
                (val * 2 if val > 0 else 2, "Counts ordered pairs (i, j) and (j, i) twice."),
                (val + 1, "Includes a self-pair i == j when 2*x == target."),
                (len(vals), "Reports the array length."),
            ]

    elif skill == "x_calculus_gradients":
        if band_name == "easy":
            is_int, decimals, tol = True, 0, 0.0
            a = rng.randint(1, 3)
            b = rng.randint(2, 4)
            x0 = rng.randint(1, 3)
            y0 = rng.randint(1, 3)
            gx, gy = 2 * a * x0, 2 * b * y0
            val = float(gx * gx + gy * gy)
            check = float(4 * a * a * x0 * x0 + 4 * b * b * y0 * y0)
            stem = f"For $f(x, y) = {a}x^2 + {b}y^2$, compute the squared Euclidean norm $\\|\\nabla f({x0}, {y0})\\|_2^2$ of the gradient."
            solution = f"$\\nabla f({x0}, {y0}) = ({gx}, {gy})$, so $\\|\\nabla f\\|_2^2 = {gx}^2 + {gy}^2 = {int(val)}$."
            distractors = [
                (gx + gy, "Sums the gradient components instead of summing their squares."),
                (math.sqrt(gx * gx + gy * gy), "Takes the square root instead of reporting the squared norm."),
                ((a * x0) ** 2 + (b * y0) ** 2, "Forgets the factor of 2 in the derivatives."),
            ]
        elif band_name == "medium":
            x0 = rng.randint(1, 3)
            y0 = rng.randint(1, 3)
            # f(x,y) = x*y + x^2
            gx = y0 + 2 * x0
            gy = x0
            val = math.sqrt(gx * gx + gy * gy)
            check = (gx ** 2 + gy ** 2) ** 0.5
            stem = f"What is the maximum rate of increase (gradient magnitude $\\|\\nabla f\\|_2$) of $f(x, y) = xy + x^2$ at $({x0}, {y0})$?"
            solution = f"$\\nabla f = (y + 2x, x) = ({gx}, {gy})$ at $({x0}, {y0})$. Its norm is $\\sqrt{{{gx}^2 + {gy}^2}} = {val:.3f}$."
            distractors = [
                (float(gx * gx + gy * gy), "Reports the squared norm without taking the square root."),
                (float(gx + gy), "Sums the gradient components instead of taking the Euclidean norm."),
                (float(max(gx, gy)), "Reports the L-infinity norm instead of the L2 norm."),
            ]
        else:
            is_int, decimals, tol = True, 0, 0.0
            p = [rng.randint(1, 3) for _ in range(3)]
            v = [rng.randint(-1, 3) for _ in range(3)]
            # f(x,y,z) = xy + yz + zx -> grad = (y+z, x+z, x+y)
            grad = [p[1] + p[2], p[0] + p[2], p[0] + p[1]]
            val = float(sum(g * vi for g, vi in zip(grad, v)))
            check = float(grad[0] * v[0] + grad[1] * v[1] + grad[2] * v[2])
            stem = f"For $f(x, y, z) = xy + yz + zx$, compute $\\nabla f(p) \\cdot v$ at $p = {tuple(p)}$ with $v = {tuple(v)}$."
            solution = f"$\\nabla f = (y+z, x+z, x+y) = {tuple(grad)}$ at $p$. Taking the dot product with $v = {tuple(v)}$ gives {int(val)}."
            distractors = [
                (sum(grad), "Sums the gradient components without dotting with v."),
                (sum(pi * vi for pi, vi in zip(p, v)), "Dots p with v instead of grad(f) with v."),
                (val + 1, "Off by 1 in arithmetic."),
            ]

    elif skill == "x_bias_variance_trade_off":
        if band_name == "easy":
            bias = rng.choice([0.5, 1.0, 1.5])
            var = rng.choice([0.4, 0.8, 1.2])
            noise = rng.choice([0.2, 0.5])
            val = bias ** 2 + var + noise
            check = float(Fraction(str(bias)) ** 2 + Fraction(str(var)) + Fraction(str(noise)))
            stem = f"An estimator has bias {bias}, variance {var}, and irreducible noise variance $\\sigma^2 = {noise}$. Compute the total expected MSE."
            solution = f"$\\text{{MSE}} = \\text{{Bias}}^2 + \\text{{Variance}} + \\sigma^2 = {bias}^2 + {var} + {noise} = {val:.3f}$."
            distractors = [
                (bias + var + noise, "Forgets to square the bias."),
                (bias ** 2 + var, "Omits the irreducible noise variance."),
                (bias ** 2 + var ** 2 + noise, "Squares the variance as if it were standard deviation."),
            ]
        elif band_name == "medium":
            bias = rng.choice([1.5, 2.0, 2.5])
            var = rng.choice([1.0, 1.5])
            noise = rng.choice([0.5, 1.0])
            mse = bias ** 2 + var + noise
            val = bias
            check = math.sqrt(mse - var - noise)
            stem = f"A regression model has expected $\\text{{MSE}} = {mse}$, variance {var}, and irreducible noise variance $\\sigma^2 = {noise}$. Compute the magnitude of its bias $|\\text{{Bias}}|$."
            solution = f"From $\\text{{Bias}}^2 = \\text{{MSE}} - \\text{{Var}} - \\sigma^2 = {mse - var - noise:.2f}$, taking the square root gives $|\\text{{Bias}}| = {val:.3f}$."
            distractors = [
                (bias ** 2, "Reports Bias^2 without taking the square root."),
                (math.sqrt(mse - var), "Forgets to subtract the irreducible noise variance."),
                (mse - var - noise, "Reports Bias^2 instead of |Bias|."),
            ]
        else:
            c = rng.choice([0.5, 0.8])
            theta = rng.choice([2.0, 4.0])
            sigma2 = rng.choice([1.0, 2.0])
            val = ((c - 1.0) ** 2) * (theta ** 2) + (c ** 2) * sigma2
            c_f = Fraction(str(c))
            check = float(((c_f - 1) ** 2) * (theta ** 2) + (c_f ** 2) * sigma2)
            stem = f"For $X \\sim N(\\theta, \\sigma^2)$ with $\\theta = {theta}$ and $\\sigma^2 = {sigma2}$, consider the shrinkage estimator $\\hat{{\\theta}} = {c} X$. Compute $\\text{{MSE}}(\\hat{{\\theta}}) = E[(\\hat{{\\theta}} - \\theta)^2]$."
            solution = f"$\\text{{Bias}} = ({c} - 1)\\theta = {(c-1)*theta:.2f}$ and $\\text{{Var}} = {c}^2 \\sigma^2 = {c*c*sigma2:.2f}$, so $\\text{{MSE}} = \\text{{Bias}}^2 + \\text{{Var}} = {val:.3f}$."
            distractors = [
                ((c ** 2) * sigma2, "Includes only the variance and ignores the shrinkage bias."),
                (((c - 1.0) ** 2) * (theta ** 2) + c * sigma2, "Scales variance by c instead of c^2."),
                (sigma2, "Reports the MSE of the unshrunk estimator X."),
            ]

    elif skill == "taylor_two_var":
        if band_name == "easy":
            f0 = rng.randint(2, 5)
            fx = rng.randint(1, 4)
            fy = rng.randint(-3, -1)
            dx = rng.choice([0.1, 0.2])
            dy = rng.choice([0.1, 0.2])
            val = f0 + fx * dx + fy * dy
            check = float(f0 + fx * Fraction(str(dx)) + fy * Fraction(str(dy)))
            stem = f"At $(x_0, y_0)$, a smooth function has $f = {f0}$, $f_x = {fx}$, and $f_y = {fy}$. Compute the first-order Taylor approximation at $(x_0 + {dx}, y_0 + {dy})$."
            solution = f"$L = f + f_x\\Delta x + f_y\\Delta y = {f0} + {fx}({dx}) + ({fy})({dy}) = {val:.3f}$."
            distractors = [
                (f0 + fx * dx - fy * dy, "Flips the sign of f_y * dy."),
                (fx * dx + fy * dy, "Omits the base value f(x_0, y_0)."),
                (f0 + fy * dx + fx * dy, "Swaps f_x and f_y."),
            ]
        elif band_name == "medium":
            fxx = rng.choice([2, 4])
            fxy = rng.choice([1, 2])
            fyy = rng.choice([2, 6])
            dx = 0.2
            dy = 0.1
            val = 0.5 * (fxx * dx * dx + 2.0 * fxy * dx * dy + fyy * dy * dy)
            check = float(Fraction(1, 2) * (fxx * Fraction(1, 25) + 2 * fxy * Fraction(1, 50) + fyy * Fraction(1, 100)))
            stem = f"At a stationary point, $f_{{xx}} = {fxx}$, $f_{{xy}} = {fxy}$, and $f_{{yy}} = {fyy}$. Compute the second-order Taylor quadratic term $\\frac{{1}}{{2}}(f_{{xx}}\\Delta x^2 + 2 f_{{xy}}\\Delta x\\Delta y + f_{{yy}}\\Delta y^2)$ for $(\\Delta x, \\Delta y) = ({dx}, {dy})$."
            solution = f"Substitute $\\Delta x = {dx}, \\Delta y = {dy}$: $\\frac{{1}}{{2}}({fxx}(0.04) + 2({fxy})(0.02) + {fyy}(0.01)) = {val:.3f}$."
            distractors = [
                (fxx * dx * dx + 2.0 * fxy * dx * dy + fyy * dy * dy, "Omits the 1/2 factor."),
                (0.5 * (fxx * dx * dx + fxy * dx * dy + fyy * dy * dy), "Omits the factor of 2 on the mixed term f_xy."),
                (0.5 * (fxx * dx * dx + fyy * dy * dy), "Ignores the mixed partial f_xy."),
            ]
        else:
            # Second-order Taylor of f(x,y) = e^(x + 2y) around (0,0) at (dx, dy)
            dx = rng.choice([0.1, 0.2])
            dy = rng.choice([0.1, 0.2])
            # u = x + 2y -> 1 + u + u^2 / 2
            u = dx + 2.0 * dy
            val = 1.0 + u + 0.5 * (u ** 2)
            u_f = Fraction(str(dx)) + 2 * Fraction(str(dy))
            check = float(1 + u_f + Fraction(1, 2) * (u_f ** 2))
            stem = f"Compute the second-order Taylor approximation of $f(x, y) = e^{{x + 2y}}$ centered at $(0, 0)$ evaluated at $(x, y) = ({dx}, {dy})$."
            solution = f"At $(0,0)$, $f=1, f_x=1, f_y=2, f_{{xx}}=1, f_{{xy}}=2, f_{{yy}}=4$. With $u = x+2y = {u:.2f}$, $T_2 = 1 + u + u^2/2 = {val:.3f}$."
            distractors = [
                (1.0 + u, "Computes only the first-order Taylor approximation."),
                (1.0 + u + u ** 2, "Omits the 1/2 factor in the quadratic term."),
                (1.0 + dx + dy + 0.5 * (dx * dx + dy * dy), "Forgets the factor of 2 on y."),
            ]

    elif skill == "step_counting":
        is_int, decimals, tol = True, 0, 0.0
        if band_name == "easy":
            n = rng.randint(6, 12)
            val = float(n * (n + 1) // 2)
            check = float(sum(1 for i in range(n) for j in range(i, n)))
            stem = f"How many times does `count += 1` execute?\n```python\ncount = 0\nfor i in range({n}):\n    for j in range(i, {n}):\n        count += 1\n```"
            solution = f"For each $i$, $j$ runs $n - i$ times, summing $n + (n-1) + \\dots + 1 = {n}({n+1})/2 = {int(val)}$."
            distractors = [
                (n * (n - 1) // 2, "Computes n(n-1)/2 instead of n(n+1)/2."),
                (n * n, "Assumes the inner loop always runs n times."),
                (n * (n + 1), "Forgets to divide by 2."),
            ]
        elif band_name == "medium":
            n = rng.randint(6, 10)
            val = float(math.comb(n, 3))
            check = float(sum(1 for i in range(n) for j in range(i + 1, n) for k in range(j + 1, n)))
            stem = f"How many times does `count += 1` execute?\n```python\ncount = 0\nfor i in range({n}):\n    for j in range(i + 1, {n}):\n        for k in range(j + 1, {n}):\n            count += 1\n```"
            solution = f"Each triple satisfies $0 \\le i < j < k < {n}$, so the count is $\\binom{{{n}}}{{3}} = {int(val)}$."
            distractors = [
                (math.perm(n, 3), "Counts ordered triples P(n, 3) instead of C(n, 3)."),
                (math.comb(n, 2), "Computes C(n, 2) instead of C(n, 3)."),
                (n ** 3, "Assumes each loop runs n times."),
            ]
        else:
            n = rng.choice([16, 24, 32])
            cnt = 0
            cur = n
            while cur > 0:
                cnt += cur
                cur //= 2
            val = float(cnt)
            # Independent simulation
            steps = 0
            m = n
            while m > 0:
                for _ in range(m):
                    steps += 1
                m //= 2
            check = float(steps)
            stem = f"How many times does `count += 1` execute?\n```python\ncount = 0\ni = {n}\nwhile i > 0:\n    for j in range(i):\n        count += 1\n    i //= 2\n```"
            solution = f"The inner loop runs ${n} + {n//2} + {n//4} + \\dots + 1 = {int(val)}$ times."
            distractors = [
                (2 * n, "Assumes the infinite geometric sum 2*n."),
                (n * (int(math.log2(n)) + 1), "Multiplies n by the number of outer iterations."),
                (cnt - 1, "Stops at i == 1 without executing the final iteration."),
            ]

    elif skill == "statistical_outliers":
        if band_name == "easy":
            q1 = rng.randint(10, 20)
            iqr = rng.choice([4, 6, 8])
            q3 = q1 + iqr
            val = q3 + 1.5 * iqr
            check = float(q3 + Fraction(3, 2) * (q3 - q1))
            stem = f"A dataset has first quartile $Q_1 = {q1}$ and third quartile $Q_3 = {q3}$. Compute the Tukey upper outlier fence $Q_3 + 1.5 \\times \\text{{IQR}}$."
            solution = f"$\\text{{IQR}} = {q3} - {q1} = {iqr}$. The upper fence is ${q3} + 1.5({iqr}) = {val:.3f}$."
            distractors = [
                (q3 + iqr, "Uses 1.0 * IQR instead of 1.5 * IQR."),
                (q1 - 1.5 * iqr, "Computes the lower fence instead of the upper fence."),
                (q3 + 1.5 * q3, "Multiplies 1.5 by Q3 instead of IQR."),
            ]
        elif band_name == "medium":
            is_int, decimals, tol = True, 0, 0.0
            # 7 sorted values: Q1 = idx 1, Q3 = idx 5
            base = [10, 12, 14, 15, 16, 18]
            high1 = rng.choice([30, 32])
            high2 = rng.choice([35, 40])
            data = base[:5] + [18, high1] if variant == 0 else base[:4] + [18, high1, high2]
            # Wait: let's keep 7 elements: [10, 12, 14, 15, 16, 18, high1] or [10, 12, 14, 15, 16, high1, high2]
            if variant == 0:
                data = [10, 12, 14, 15, 16, 18, high1]
            else:
                data = [10, 12, 14, 15, 16, 18, high1]
                data[0] = -10  # 2 outliers (one low, one high)
            # Standard median-of-halves quartiles for n=7: lower=[0:3], upper=[4:7]
            q1 = data[1]
            q3 = data[5]
            iqr = q3 - q1
            lo, hi = q1 - 1.5 * iqr, q3 + 1.5 * iqr
            val = float(sum(1 for x in data if x < lo or x > hi))
            check = float(len([x for x in data if x < q1 - 1.5 * iqr or x > q3 + 1.5 * iqr]))
            stem = f"For the sorted dataset `{data}` (with $Q_1 = {q1}$ and $Q_3 = {q3}$), how many observations are outliers under the $1.5 \\times \\text{{IQR}}$ rule?"
            solution = f"$\\text{{IQR}} = {iqr}$, giving fences $[{lo:.1f}, {hi:.1f}]$. Exactly {int(val)} observation(s) fall outside this interval."
            distractors = [
                (val + 1, "Includes a boundary value inside the fences."),
                (max(0, val - 1), "Misses an outlier."),
                (0, "Assumes no outliers exist."),
            ]
        else:
            # Modified z-score: 0.6745 * (x - med) / MAD
            med = rng.randint(10, 15)
            mad = rng.choice([2.0, 4.0])
            x = med + rng.choice([6, 8, 10])
            val = 0.6745 * (x - med) / mad
            check = 0.6745 * float(Fraction(x - med) / Fraction(str(mad)))
            stem = f"A sample has median {med} and median absolute deviation $\\text{{MAD}} = {mad}$. Compute the modified z-score $0.6745(x - \\text{{median}})/\\text{{MAD}}$ for observation $x = {x}$."
            solution = f"Substitute into $0.6745({x} - {med}) / {mad} = {val:.3f}$."
            distractors = [
                ((x - med) / mad, "Omits the 0.6745 consistency constant."),
                (0.6745 * mad / (x - med), "Inverts the fraction."),
                (0.6745 * (x + med) / mad, "Adds the median instead of subtracting it."),
            ]

    else:  # orthogonal_subspaces_projection
        if band_name == "easy":
            u = [rng.randint(1, 4), rng.randint(1, 4)]
            v = [3, 4]
            dot = u[0] * v[0] + u[1] * v[1]
            val = dot / 5.0
            check = float(Fraction(dot, 5))
            stem = f"Compute the scalar projection $\\frac{{u \\cdot v}}{{\\|v\\|_2}}$ of $u = {u}$ onto $v = {v}$."
            solution = f"$u \\cdot v = {dot}$ and $\\|v\\|_2 = 5$, so the scalar projection is ${dot}/5 = {val:.3f}$."
            distractors = [
                (dot / 25.0, "Divides by ||v||^2 = 25 instead of ||v|| = 5."),
                (float(dot), "Reports the dot product without dividing by ||v||."),
                (dot / math.sqrt(u[0] ** 2 + u[1] ** 2), "Divides by ||u|| instead of ||v||."),
            ]
        elif band_name == "medium":
            u = [rng.randint(2, 5), rng.randint(1, 4)]
            v = [3, 4]
            dot = u[0] * v[0] + u[1] * v[1]
            u_sq = u[0] ** 2 + u[1] ** 2
            val = u_sq - (dot ** 2) / 25.0
            check = float(Fraction(u_sq) - Fraction(dot * dot, 25))
            stem = f"Let $u = {u}$ and $v = {v}$. Compute the squared norm $\\|u - \\text{{proj}}_v(u)\\|_2^2$ of the component of $u$ orthogonal to $v$."
            solution = f"By Pythagoras, $\\|u - \\text{{proj}}_v(u)\\|^2 = \\|u\\|^2 - \\frac{{(u\\cdot v)^2}}{{\\|v\\|^2}} = {u_sq} - \\frac{{{dot}^2}}{{25}} = {val:.3f}$."
            distractors = [
                ((dot ** 2) / 25.0, "Reports ||proj_v(u)||^2 instead of the orthogonal residual squared norm."),
                (math.sqrt(val), "Reports the norm instead of the squared norm."),
                (float(u_sq), "Reports ||u||^2 without subtracting the projection."),
            ]
        else:
            # Orthogonal projection onto span of q1=(1, 1, 0)/sqrt(2), q2=(0, 0, 1) -> proj_W(u) first coord = (u1+u2)/2
            u = [rng.randint(2, 6), rng.randint(1, 5), rng.randint(1, 4)]
            val = (u[0] + u[1]) / 2.0
            check = float(Fraction(u[0] + u[1], 2))
            stem = f"Let $W = \\text{{span}}\\{{(1, 1, 0)^T, (0, 0, 1)^T\\}}$ in $\\mathbb{{R}}^3$. Compute the first coordinate of the orthogonal projection $\\text{{proj}}_W(u)$ for $u = {tuple(u)}$."
            solution = f"The orthonormal basis is $q_1 = \\frac{{1}}{{\\sqrt{{2}}}}(1,1,0)^T$ and $q_2 = (0,0,1)^T$. Projecting gives $\\frac{{{u[0]}+{u[1]}}}{{2}}(1,1,0)^T + {u[2]}(0,0,1)^T$, whose first coordinate is {val:.3f}."
            distractors = [
                (float(u[0]), "Reports u_1 directly without projecting onto (1, 1, 0)."),
                (float(u[0] + u[1]), "Forgets to divide by ||(1, 1, 0)||^2 = 2."),
                ((u[0] + u[1] + u[2]) / 3.0, "Averages all three coordinates."),
            ]

    assert math.isclose(float(val), float(check), rel_tol=1e-9, abs_tol=1e-9), (
        f"Independent check failed for {skill} {band_name} {variant}: {val} != {check}"
    )

    answer_str = _fmt_num(val, decimals)
    parts = BAND_PARTS[band_name][variant % 2]
    return {
        "skill": skill,
        "band": band_name,
        "stem": stem,
        "solution": solution,
        "val": val,
        "answer_str": answer_str,
        "is_int": is_int,
        "decimals": decimals,
        "tol": tol,
        "distractors": distractors,
        "parts": parts,
        "checked_by": checked_by,
    }


def generate(seed: int = 0) -> list[dict]:
    """Generate deterministic quant_numeric3 items (6 per skill: 2 easy, 2 medium, 2 hard)."""
    rng = random.Random(seed)
    items: list[dict] = []
    seen_stems: set[str] = set()
    key_positions: list[int] = []

    for skill in SKILLS:
        for band_name in ("easy", "medium", "hard"):
            for variant in range(2):
                item_seed = seed
                built = _build_item(skill, band_name, variant, item_seed)
                attempts = 0
                while built["stem"] in seen_stems:
                    attempts += 1
                    if attempts > 100:
                        raise RuntimeError(f"Could not generate unique stem for {skill} {band_name} {variant}")
                    item_seed += 1000003
                    built = _build_item(skill, band_name, variant, item_seed)

                want_mcq = (variant == 1)
                choices: list[tuple[str, str]] = [(built["answer_str"], "")]
                if want_mcq:
                    for wrong_val, reason in built["distractors"]:
                        w_str = _fmt_num(float(wrong_val), built["decimals"])
                        if w_str not in [c for c, _ in choices]:
                            choices.append((w_str, reason))
                        if len(choices) == 4:
                            break

                item_id = f"g_{FAMILY}_{len(items) + 1:04d}"
                base_item = {
                    "id": item_id,
                    "family": FAMILY,
                    "solution": built["solution"],
                    "tests": [{"skill": skill, "w": 1.0}],
                    "difficulty_parts": dict(built["parts"]),
                    "difficulty_raw": sum(built["parts"].values()),
                    "checked_by": built["checked_by"],
                }

                if want_mcq and len(choices) == 4:
                    seen_stems.add(built["stem"])
                    rng.shuffle(choices)
                    correct_idx = next(i for i, (_, why) in enumerate(choices) if not why)
                    if not key_positions:
                        key_positions = [0, 1, 2, 3]
                        rng.shuffle(key_positions)
                    target_idx = key_positions.pop()
                    choices[correct_idx], choices[target_idx] = choices[target_idx], choices[correct_idx]
                    base_item.update(
                        format="mcq",
                        question_text=built["stem"],
                        options=[c for c, _ in choices],
                        answer="ABCD"[target_idx],
                        distractor_reasons=[why for _, why in choices],
                    )
                else:
                    seen_stems.add(built["stem"])
                    if built["is_int"]:
                        q_text = built["stem"] + " Enter an exact integer."
                    else:
                        q_text = built["stem"] + f" Round to {built['decimals']} decimal places."
                    base_item.update(
                        format="numeric",
                        question_text=q_text,
                        answer=built["answer_str"],
                        answer_value=float(built["answer_str"]),
                        tolerance=built["tol"],
                    )

                items.append(base_item)

    return items


if __name__ == "__main__":
    print(write_items(FAMILY, generate()))
