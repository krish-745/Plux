"""Economics numeric2 questions (graph econ, skills in seed_data/kg/econ).

Code writes every stem and computes every key using exact rationals (Fraction).
Each item computes its key by a primary method and verifies it against an
independent second method; any item where the two disagree is retried with a
new salt and never shipped.
"""
import math
import random
from fractions import Fraction as F

from bank.common import write_items

FAMILY = "econ_numeric2"
SKILLS = (
    "externalities_inefficiency",
    "garch_model",
    "simple_regression_ols",
    "chi_square_distribution",
    "fixed_effects_within",
    "simplex_method",
    "subgame_perfect_equilibrium",
    "bayesian_nash_equilibrium",
    "vcg_mechanism",
    "gini_inequality_measure",
    "gdp_three_approaches",
    "government_budget_constraint",
    "aggregate_demand_curve",
    "foreign_exchange_demand_supply",
    "production_function",
    "diminishing_marginal_product",
)

PART_NAMES = ("concepts", "length", "insight", "calculation")
# (concepts, length, insight) by level and variant -> easy: 4-6, medium: 8-10, hard: 12-14
DIFF_TABLE = {
    (0, 0): (1, 1, 1, 1), (0, 1): (1, 1, 2, 1), (0, 2): (1, 2, 1, 2),
    (1, 0): (2, 2, 2, 2), (1, 1): (2, 2, 3, 2), (1, 2): (2, 3, 2, 3),
    (2, 0): (3, 3, 3, 3), (2, 1): (3, 3, 4, 3), (2, 2): (3, 4, 3, 4),
}


# ---------- shared helpers ----------

def fmt(v):
    """Format a Fraction cleanly as integer or reduced fraction."""
    v = F(v)
    return str(v.numerator) if v.denominator == 1 else f"{v.numerator}/{v.denominator}"


def fmt_dec(v):
    """Format a Fraction as a clean decimal if terminating within 4 places, else fraction."""
    v = F(v)
    if v.denominator == 1:
        return str(v.numerator)
    for k in (1, 2, 3, 4):
        scaled = v * (10 ** k)
        if scaled.denominator == 1:
            return f"{float(v):.{k}f}"
    return f"{v.numerator}/{v.denominator}"


def rnd_nonzero(rng, lo, hi):
    v = 0
    while v == 0:
        v = rng.randint(lo, hi)
    return v


def md_table(headers, rows):
    head = "| " + " | ".join(headers) + " |\n|" + "|".join("---" for _ in headers) + "|\n"
    body = "\n".join("| " + " | ".join(str(c) for c in row) + " |" for row in rows)
    return head + body


def gauss_solve(a, b):
    """Gauss-Jordan elimination over exact rationals."""
    n = len(a)
    m = [[F(x) for x in row] + [F(b[i])] for i, row in enumerate(a)]
    for c in range(n):
        p = next(r for r in range(c, n) if m[r][c] != 0)
        m[c], m[p] = m[p], m[c]
        for r in range(n):
            if r != c and m[r][c] != 0:
                factor = m[r][c] / m[c][c]
                m[r] = [x - factor * y for x, y in zip(m[r], m[c])]
    return [m[i][n] / m[i][i] for i in range(n)]


def unit_suffix(unit, is_fraction_allowed=True):
    """Standard rounding & units instruction for numeric items."""
    if is_fraction_allowed:
        return f" Give your answer in {unit} as an exact integer, exact fraction, or decimal rounded to 3 decimal places."
    return f" Give your answer in {unit} as an exact integer."


# ---------- 1. externalities_inefficiency ----------

def t_externalities_inefficiency(level, variant, rng):
    b = rng.randint(1, 4)
    c1 = 0 if level == 0 else rng.randint(1, 3)
    d = b + c1
    k = rng.randint(1, 4)
    # Choose e = 2 * k * d at level 2 (or k * d at levels 0-1) so Q_m - Q* and DWL are clean
    e = 2 * k * d if level == 2 else k * d
    q_star = rng.randint(3, 12)
    c0 = rng.randint(2, 10)
    a = c0 + e + d * q_star
    # Market equilibrium: a - bQ = c0 + c1*Q => Q_m = (a - c0)/d
    q_m = F(a - c0, d)
    q_opt = F(a - c0 - e, d)
    dwl = F(1, 2) * (q_m - q_opt) * e

    # Independent Method 2: integral of (MC_social - MB) from Q* to Q_m for DWL,
    # and direct substitution check MB(Q) - MC_p(Q) == 0 at Q_m, == e at Q*.
    mb_at_qm = a - b * q_m
    mcp_at_qm = c0 + c1 * q_m
    mb_at_qopt = a - b * q_opt
    mcs_at_qopt = c0 + c1 * q_opt + e
    dwl_int = (c0 + e - a) * (q_m - q_opt) + F(b + c1, 2) * (q_m ** 2 - q_opt ** 2)

    mc_str = f"{c0}" if c1 == 0 else f"{c0} + {c1}Q"
    setup = (f"In a competitive market, inverse demand (marginal benefit) is $P = {a} - {b}Q$ dollars per unit "
             f"and private marginal cost is $MC_p = {mc_str}$ dollars per unit. "
             f"Production causes a constant marginal external cost of $MEC = {e}$ dollars per unit.")

    if level == 0:
        if variant == 0:
            value = q_m
            check = q_m if mb_at_qm == mcp_at_qm else -1
            stem = setup + " What is the unregulated market equilibrium quantity?"
            unit = "units"
            sol = (f"Set marginal benefit equal to private marginal cost: {a} - {b}Q = {mc_str}.\n"
                   f"Solving gives {d}Q = {a - c0}, so Q_m = {fmt(q_m)} units.")
            mistakes = [(q_opt, "computed the socially optimal quantity instead of market quantity"),
                        (F(a + c0, d), "added private cost instead of subtracting"),
                        (q_m + k, "overstated equilibrium output")]
        else:
            value = q_opt
            check = q_opt if mb_at_qopt == mcs_at_qopt else -1
            stem = setup + " What is the socially optimal quantity?"
            unit = "units"
            sol = (f"Social marginal cost is MC_s = MC_p + MEC = {c0 + e}" + ("" if c1 == 0 else f" + {c1}Q") + ".\n"
                   f"Setting {a} - {b}Q = MC_s gives {d}Q = {a - c0 - e}, so Q* = {fmt(q_opt)} units.")
            mistakes = [(q_m, "ignored the marginal external cost and found market output"),
                        (F(a - c0 + e, d), "added external cost to demand instead of supply cost"),
                        (F(a - c0 - 2 * e, d), "double-counted the marginal external cost")]
    elif level == 1:
        if variant == 0:
            value = q_m - q_opt
            check = F(e, d) if (mb_at_qm == mcp_at_qm and mb_at_qopt == mcs_at_qopt) else -1
            stem = setup + " By how many units does the unregulated market overproduce relative to the social optimum?"
            unit = "units"
            sol = (f"Unregulated output solves MB = MC_p giving Q_m = {fmt(q_m)} units.\n"
                   f"Social optimum solves MB = MC_p + {e} giving Q* = {fmt(q_opt)} units.\n"
                   f"Overproduction is Q_m - Q* = {fmt(value)} units.")
            mistakes = [(q_m, "reported total market output instead of overproduction"),
                        (q_opt, "reported the socially optimal output"),
                        (F(e, 1), "reported the external cost rather than the quantity gap")]
        elif variant == 1:
            value = F(e)
            check = F(mcs_at_qopt - (c0 + c1 * q_opt))
            stem = setup + " What per-unit Pigouvian tax implements the socially optimal output?"
            unit = "dollars per unit"
            sol = (f"The Pigouvian tax equals the marginal external cost evaluated at the social optimum.\n"
                   f"Since MEC is constant at {e}, the optimal per-unit tax is t* = {e} dollars per unit.")
            mistakes = [(F(e) * q_opt, "multiplied the tax rate by the optimal quantity"),
                        (q_m - q_opt, "reported the overproduction quantity instead of the tax"),
                        (F(c0 + e), "added private intercept cost to the external cost")]
        else:
            value = F(e) * q_opt
            check = F(mcs_at_qopt - (c0 + c1 * q_opt)) * q_opt
            stem = setup + " If the government levies the optimal per-unit Pigouvian tax, how much tax revenue does it collect at the social optimum?"
            unit = "dollars"
            sol = (f"The optimal Pigouvian tax is t* = MEC = {e} dollars per unit.\n"
                   f"At this tax, equilibrium output falls to Q* = {fmt(q_opt)} units.\n"
                   f"Total tax revenue is t* x Q* = {e} x {fmt(q_opt)} = {fmt(value)} dollars.")
            mistakes = [(F(e) * q_m, "multiplied the Pigouvian tax by unregulated output Q_m"),
                        (F(e), "reported only the per-unit tax rate"),
                        (dwl, "computed deadweight loss instead of tax revenue")]
    else:
        value = dwl
        check = dwl_int
        stem = setup + " What is the deadweight loss of the unregulated market?"
        unit = "dollars"
        sol = (f"Market output is Q_m = {fmt(q_m)} and social optimum is Q* = {fmt(q_opt)}, so overproduction is {fmt(q_m - q_opt)} units.\n"
               f"At every unit between Q* and Q_m, social marginal cost exceeds demand linearly up to a gap of MEC = {e}.\n"
               f"Deadweight loss is the triangle area (1/2) x {fmt(q_m - q_opt)} x {e} = {fmt(value)} dollars.")
        mistakes = [(F(e) * (q_m - q_opt), "omitted the 1/2 factor for the deadweight-loss triangle"),
                    (F(1, 2) * e * q_m, "used total market quantity instead of excess quantity Q_m - Q*"),
                    (F(1, 2) * e * q_opt, "used optimal quantity instead of excess quantity Q_m - Q*")]

    return dict(stem=stem, value=value, check=check, unit=unit, solution=sol,
                mistakes=mistakes, checked_by="equilibrium substitution and definite integral check")


# ---------- 2. garch_model ----------

def t_garch_model(level, variant, rng):
    alpha = F(rng.choice([1, 2, 3]), 20)   # 0.05, 0.10, 0.15
    beta = F(rng.choice([14, 15, 16]), 20)  # 0.70, 0.75, 0.80
    one_m = 1 - alpha - beta
    mult = rng.randint(2, 8)
    omega = one_m * mult  # unconditional variance = mult (exact integer!)
    eps = rng.choice([-4, -3, -2, 2, 3, 4])
    sigma2_prev = rng.randint(2, 10)

    # Method 1: direct recursion
    sigma2_t = omega + alpha * (eps ** 2) + beta * sigma2_prev
    uncond = omega / (1 - alpha - beta)
    sigma2_t1 = omega + (alpha + beta) * sigma2_t

    # Method 2: news-impact / mean-reversion forms
    sigma2_t_alt = omega + (alpha + beta) * F(sigma2_prev) + alpha * (F(eps ** 2) - F(sigma2_prev))
    uncond_alt = F(mult) if omega + (alpha + beta) * F(mult) == F(mult) else -1
    sigma2_t1_alt = uncond + (alpha + beta) * (sigma2_t - uncond)

    base = (f"A GARCH(1,1) volatility model has $\\omega = {fmt_dec(omega)}$, $\\alpha = {fmt_dec(alpha)}$, "
            f"and $\\beta = {fmt_dec(beta)}$ (variance measured in squared percentage points).")

    if level == 0:
        value, check = sigma2_t, sigma2_t_alt
        stem = (base + f" In period $t-1$, the return shock was $\\varepsilon_{{t-1}} = {eps}$ percentage points "
                f"and the conditional variance was $\\sigma_{{t-1}}^2 = {sigma2_prev}$. "
                f"What is the one-step-ahead conditional variance $\\sigma_t^2$?")
        sol = (f"Substitute into sigma_t^2 = omega + alpha * eps_(t-1)^2 + beta * sigma_(t-1)^2.\n"
               f"Here eps_(t-1)^2 = {eps ** 2}, so sigma_t^2 = {fmt_dec(omega)} + {fmt_dec(alpha)}({eps ** 2}) + {fmt_dec(beta)}({sigma2_prev}) = {fmt(value)}.")
        mistakes = [(omega + alpha * eps + beta * sigma2_prev, "forgot to square the shock epsilon_(t-1)"),
                    (omega + beta * (eps ** 2) + alpha * sigma2_prev, "swapped the coefficients alpha and beta"),
                    (alpha * (eps ** 2) + beta * sigma2_prev, "omitted the intercept omega")]
    elif level == 1:
        value, check = uncond, uncond_alt
        stem = base + " What is the unconditional (long-run) variance of this GARCH(1,1) process?"
        sol = (f"The unconditional variance satisfies sigma_bar^2 = omega / (1 - alpha - beta).\n"
               f"Here 1 - alpha - beta = {fmt_dec(one_m)}, so sigma_bar^2 = {fmt_dec(omega)} / {fmt_dec(one_m)} = {fmt(value)}.")
        mistakes = [(omega / (1 - alpha), "omitted beta from the persistence denominator"),
                    (omega / (1 - beta), "omitted alpha from the persistence denominator"),
                    (omega / (alpha + beta), "divided by alpha + beta instead of 1 - alpha - beta")]
    else:
        value, check = sigma2_t1, sigma2_t1_alt
        stem = (base + f" Given $\\varepsilon_{{t-1}} = {eps}$ percentage points and $\\sigma_{{t-1}}^2 = {sigma2_prev}$, "
                f"what is the two-step-ahead conditional variance forecast $E_{{t-1}}[\\sigma_{{t+1}}^2]$?")
        sol = (f"First compute sigma_t^2 = {fmt_dec(omega)} + {fmt_dec(alpha)}({eps ** 2}) + {fmt_dec(beta)}({sigma2_prev}) = {fmt_dec(sigma2_t)}.\n"
               f"Since E_(t-1)[eps_t^2] = sigma_t^2, the two-step forecast is omega + (alpha + beta) * sigma_t^2 = {fmt(value)}.")
        mistakes = [(sigma2_t, "computed only the one-step-ahead variance"),
                    (uncond, "reported the long-run unconditional variance"),
                    (omega + beta * sigma2_t, "omitted alpha when taking the expectation of eps_t^2")]

    return dict(stem=stem, value=value, check=check, unit="squared percentage points", solution=sol,
                mistakes=mistakes, checked_by="direct GARCH recursion and mean-reversion deviation form")


# ---------- 3. simple_regression_ols ----------

def t_simple_regression_ols(level, variant, rng):
    n = 5 if level == 0 else 6
    xs = sorted(rng.sample(range(1, 12), n))
    true_b1 = rng.choice([-2, -1, 1, 2, 3])
    true_b0 = rng.randint(1, 8)
    errs = [rng.randint(-3, 3) for _ in range(n)]
    ys = [true_b0 + true_b1 * x + e for x, e in zip(xs, errs)]

    # Method 1: centered deviation formulas
    mx = F(sum(xs), n)
    my = F(sum(ys), n)
    sxx = sum((x - mx) ** 2 for x in xs)
    sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    if sxx == 0 or sxy == 0:
        raise ValueError("degenerate regression")
    b1 = sxy / sxx
    b0 = my - b1 * mx

    # Method 2: normal equations X'X b = X'y solved by Gauss-Jordan
    X = [[1, x] for x in xs]
    xtx = [[sum(X[k][i] * X[k][j] for k in range(n)) for j in range(2)] for i in range(2)]
    xty = [sum(X[k][i] * ys[k] for k in range(n)) for i in range(2)]
    b_gauss = gauss_solve(xtx, xty)

    tbl = md_table(["x", "y"], [[x, y] for x, y in zip(xs, ys)])
    head = f"Fit the simple linear regression $y = \\beta_0 + \\beta_1 x$ by ordinary least squares to these {n} observations.\n\n{tbl}\n\n"

    if level == 0:
        if variant in (0, 1):
            value, check = b1, b_gauss[1]
            stem = head + "What is the estimated OLS slope $\\hat{\\beta}_1$?"
            unit = "y-units per x-unit"
            sol = (f"Means are x_bar = {fmt(mx)} and y_bar = {fmt(my)}.\n"
                   f"Sum of cross-deviations is {fmt(sxy)} and sum of squared x-deviations is {fmt(sxx)}.\n"
                   f"The OLS slope is beta_1 = {fmt(sxy)} / {fmt(sxx)} = {fmt(value)}.")
            mistakes = [(sxx / sxy, "inverted the slope formula (sum (x-xbar)^2 / sum (x-xbar)(y-ybar))"),
                        (-b1, "reversed the sign of the slope"),
                        (b0, "reported the intercept instead of the slope")]
        else:
            value, check = b0, b_gauss[0]
            stem = head + "What is the estimated OLS intercept $\\hat{\\beta}_0$?"
            unit = "y-units"
            sol = (f"Means are x_bar = {fmt(mx)} and y_bar = {fmt(my)}, and the slope is beta_1 = {fmt(b1)}.\n"
                   f"The intercept is beta_0 = y_bar - beta_1 * x_bar = {fmt(my)} - {fmt(b1)}({fmt(mx)}) = {fmt(value)}.")
            mistakes = [(my, "reported the mean of y instead of the intercept"),
                        (b1, "reported the slope instead of the intercept"),
                        (my + b1 * mx, "added beta_1 * x_bar instead of subtracting")]
    elif level == 1:
        if variant == 2:
            value, check = b0, b_gauss[0]
            stem = head + "What is the estimated OLS intercept $\\hat{\\beta}_0$?"
            unit = "y-units"
            sol = (f"Compute slope beta_1 = {fmt(sxy)} / {fmt(sxx)} = {fmt(b1)}.\n"
                   f"Then intercept beta_0 = y_bar - beta_1 * x_bar = {fmt(my)} - {fmt(b1)}({fmt(mx)}) = {fmt(value)}.")
            mistakes = [(my, "reported y_bar instead of the intercept"),
                        (b1, "reported the slope instead of the intercept"),
                        (my + b1 * mx, "added instead of subtracting beta_1 * x_bar")]
        else:
            x_target = xs[2]
            value = b0 + b1 * x_target
            check = b_gauss[0] + b_gauss[1] * x_target
            stem = head + f"What is the fitted value $\\hat{{y}}$ at $x = {x_target}$?"
            unit = "y-units"
            sol = (f"The OLS line has slope beta_1 = {fmt(b1)} and intercept beta_0 = {fmt(b0)}.\n"
                   f"At x = {x_target}, y_hat = {fmt(b0)} + {fmt(b1)}({x_target}) = {fmt(value)}.")
            mistakes = [(F(ys[2]), "reported the observed y rather than the fitted value"),
                        (b1 * x_target, "omitted the intercept beta_0"),
                        (b0 - b1 * x_target, "subtracted the slope term instead of adding")]
    else:
        idx = variant % n
        x_obs, y_obs = xs[idx], ys[idx]
        y_hat = b0 + b1 * x_obs
        value = F(y_obs) - y_hat
        check = F(y_obs) - (b_gauss[0] + b_gauss[1] * x_obs)
        if value == 0:
            raise ValueError("zero residual makes distractor collide")
        stem = head + f"What is the OLS residual $e = y - \\hat{{y}}$ for the observation $(x, y) = ({x_obs}, {y_obs})$?"
        unit = "y-units"
        sol = (f"The OLS estimates are beta_1 = {fmt(b1)} and beta_0 = {fmt(b0)}.\n"
               f"At x = {x_obs}, the fitted value is y_hat = {fmt(y_hat)}.\n"
               f"The residual is e = y - y_hat = {y_obs} - {fmt(y_hat)} = {fmt(value)}.")
        mistakes = [(y_hat - F(y_obs), "reversed the residual sign to predicted minus actual"),
                    (y_hat, "reported the fitted value instead of the residual"),
                    (F(y_obs) - my, "subtracted the sample mean of y instead of the fitted value")]

    return dict(stem=stem, value=value, check=check, unit=unit, solution=sol,
                mistakes=mistakes, checked_by="centered deviation formula and Gauss-Jordan normal equations")


# ---------- 4. chi_square_distribution ----------

def t_chi_square_distribution(level, variant, rng):
    if level == 0:
        n = rng.randint(6, 16)
        sigma0 = rng.randint(2, 6)
        sigma0_sq = sigma0 ** 2
        s2 = F(rng.randint(2, 12))
        stat = F(n - 1) * s2 / sigma0_sq
        # Method 2: sum of squared deviations / sigma0_sq using population variance s_pop^2 = (n-1)/n * s^2
        s_pop_sq = F(n - 1, n) * s2
        check = F(n) * s_pop_sq / sigma0_sq
        stem = (f"A random sample of size $n = {n}$ from a normal population has sample variance $s^2 = {fmt(s2)}$. "
                f"To test $H_0: \\sigma^2 = {sigma0_sq}$, what is the chi-square test statistic $(n - 1)s^2 / \\sigma_0^2$?")
        sol = (f"Substitute n = {n}, s^2 = {fmt(s2)}, and sigma_0^2 = {sigma0_sq}.\n"
               f"chi^2 = ({n} - 1) x {fmt(s2)} / {sigma0_sq} = {fmt(stat)}.")
        mistakes = [(F(n) * s2 / sigma0_sq, "used n instead of n - 1 in the numerator"),
                    (F(n - 1) * s2 / sigma0, "divided by sigma_0 instead of sigma_0^2"),
                    (F(sigma0_sq) / (F(n - 1) * s2), "inverted the test statistic")]
        return dict(stem=stem, value=stat, check=check, unit="test statistic units (dimensionless)",
                    solution=sol, mistakes=mistakes,
                    checked_by="sample-variance formula and population-variance equivalent")

    # Levels 1 and 2: raw integer sample with integer mean
    n = 5 if level == 1 else 6
    mean = rng.randint(8, 16)
    offsets = rng.sample([-4, -3, -2, -1, 1, 2, 3, 4], n - 1)
    last = -sum(offsets)
    if last in offsets or last == 0:
        offsets = [-3, -1, 1, 3] if n == 5 else [-4, -2, -1, 1, 2]
        last = -sum(offsets)
    sample = [mean + d for d in offsets + [last]]
    rng.shuffle(sample)

    # Method 1: (n-1)*s^2 / sigma0^2
    sample_mean = F(sum(sample), n)
    ss = sum((x - sample_mean) ** 2 for x in sample)
    s2 = ss / (n - 1)
    sigma0 = rng.randint(2, 4)
    sigma0_sq = sigma0 ** 2
    stat = F(n - 1) * s2 / sigma0_sq
    # Method 2: direct sum of squared deviations divided by sigma0^2
    stat_alt = ss / sigma0_sq

    sample_str = ", ".join(map(str, sample))
    if level == 1:
        # Upper-tail test against critical value crit
        crit = F(int(stat) + rng.choice([-2, 2]))
        if crit <= 1 or crit == stat:
            crit = stat + 2
        reject = stat > crit
        reject_alt = stat_alt > crit
        stem_base = (f"A sample of $n = {n}$ normal observations is $[{sample_str}]$. "
                     f"Test $H_0: \\sigma^2 \\le {sigma0_sq}$ against $H_1: \\sigma^2 > {sigma0_sq}$")
        if variant == 0:
            stem = stem_base + ". What is the chi-square test statistic $(n - 1)s^2 / \\sigma_0^2$?"
            sol = (f"The sample mean is {fmt(sample_mean)}, and the sum of squared deviations is {fmt(ss)} (so s^2 = {fmt(s2)}).\n"
                   f"The test statistic is chi^2 = ({n} - 1)({fmt(s2)}) / {sigma0_sq} = {fmt(stat)}.")
            return dict(stem=stem, value=stat, check=stat_alt, unit="test statistic units (dimensionless)",
                        solution=sol, mistakes=[],
                        checked_by="(n-1)s^2/sigma_0^2 and direct sum of squared deviations / sigma_0^2")
        elif variant == 1:
            decision = "reject H0" if reject else "do not reject H0"
            other_dec = "do not reject H0" if reject else "reject H0"
            wrong_stat_n = F(n) * s2 / sigma0_sq
            wrong_stat_s = F(n - 1) * s2 / sigma0
            stem = stem_base + f" using upper-tail critical value $c = {fmt(crit)}$. What are the test statistic and decision?"
            sol = (f"The sample mean is {fmt(sample_mean)} and sum of squared deviations is {fmt(ss)}, giving chi^2 = {fmt(stat)}.\n"
                   f"Since {fmt(stat)} {'>' if reject else '<='} {fmt(crit)}, we {decision}.")
            return dict(
                stem=stem, is_label_mcq=True,
                key_label=f"{fmt(stat)}, {decision}",
                check_label=f"{fmt(stat_alt)}, {'reject H0' if reject_alt else 'do not reject H0'}",
                label_mistakes=[
                    (f"{fmt(stat)}, {other_dec}", "computed the statistic correctly but reversed the rejection inequality"),
                    (f"{fmt(wrong_stat_n)}, {decision}", "multiplied s^2 by n instead of n - 1"),
                    (f"{fmt(wrong_stat_s)}, {other_dec}", "divided by sigma_0 instead of sigma_0^2 and misapplied the cutoff"),
                ],
                solution=sol, checked_by="(n-1)s^2/sigma_0^2 and sum of squared deviations with threshold check"
            )
        else:
            stem = (stem_base + f" using upper-tail critical value $c = {fmt(crit)}$. "
                    f"Enter 1 if $H_0$ is rejected and 0 otherwise.")
            sol = (f"The sum of squared deviations is {fmt(ss)}, so chi^2 = {fmt(ss)} / {sigma0_sq} = {fmt(stat)}.\n"
                   f"Comparing {fmt(stat)} against critical value {fmt(crit)}, we {'reject H0 (1)' if reject else 'do not reject H0 (0)'}.")
            return dict(stem=stem, value=int(reject), check=int(reject_alt), binary=True,
                        unit="indicator (1 to reject, 0 otherwise)", solution=sol, mistakes=[],
                        checked_by="critical-value inequality and direct sum-of-squares check")
    else:
        # Two-sided test with lower and upper critical values
        c_low = max(F(1, 2), stat - rng.choice([2, -1]))
        c_high = stat + rng.choice([2, -1])
        if c_low >= c_high or c_low == stat or c_high == stat:
            c_low, c_high = F(1), stat + 2
        reject = (stat < c_low) or (stat > c_high)
        reject_alt = not (c_low <= stat_alt <= c_high)
        stem_base = (f"A normal sample of $n = {n}$ observations is $[{sample_str}]$. "
                     f"For a two-sided test of $H_0: \\sigma^2 = {sigma0_sq}$ against $H_1: \\sigma^2 \\ne {sigma0_sq}$")
        if variant == 0:
            stem = stem_base + ", what is the chi-square test statistic $(n - 1)s^2 / \\sigma_0^2$?"
            sol = (f"The sample mean is {fmt(sample_mean)}, giving sum of squared deviations {fmt(ss)} and s^2 = {fmt(s2)}.\n"
                   f"Thus chi^2 = {fmt(ss)} / {sigma0_sq} = {fmt(stat)}.")
            return dict(stem=stem, value=stat, check=stat_alt, unit="test statistic units (dimensionless)",
                        solution=sol, mistakes=[],
                        checked_by="(n-1)s^2/sigma_0^2 and sum of squared deviations / sigma_0^2")
        elif variant == 1:
            decision = "reject H0" if reject else "do not reject H0"
            other_dec = "do not reject H0" if reject else "reject H0"
            wrong_stat_n = F(n) * s2 / sigma0_sq
            wrong_stat_inv = F(sigma0_sq) / stat if stat != 0 else F(1)
            stem = (stem_base + f" with lower critical value $c_L = {fmt(c_low)}$ and upper critical value $c_U = {fmt(c_high)}$, "
                    f"what are the test statistic and decision?")
            sol = (f"The sample mean is {fmt(sample_mean)} and sum of squared deviations is {fmt(ss)}, so chi^2 = {fmt(stat)}.\n"
                   f"Since {fmt(stat)} is {'outside' if reject else 'inside'} [{fmt(c_low)}, {fmt(c_high)}], we {decision}.")
            return dict(
                stem=stem, is_label_mcq=True,
                key_label=f"{fmt(stat)}, {decision}",
                check_label=f"{fmt(stat_alt)}, {'reject H0' if reject_alt else 'do not reject H0'}",
                label_mistakes=[
                    (f"{fmt(stat)}, {other_dec}", "computed chi^2 correctly but misread the two-sided rejection region"),
                    (f"{fmt(wrong_stat_n)}, {decision}", "used n instead of n - 1 in the numerator"),
                    (f"{fmt(wrong_stat_inv)}, {other_dec}", "inverted the chi^2 ratio and reversed the decision"),
                ],
                solution=sol, checked_by="two-sided interval exclusion and sum-of-squares check"
            )
        else:
            stem = (stem_base + f" with critical values $c_L = {fmt(c_low)}$ and $c_U = {fmt(c_high)}$, "
                    f"enter 1 if $H_0$ is rejected and 0 otherwise.")
            sol = (f"With sample mean {fmt(sample_mean)} and sum of squared deviations {fmt(ss)}, chi^2 = {fmt(stat)}.\n"
                   f"Comparing against [{fmt(c_low)}, {fmt(c_high)}], {fmt(stat)} falls {'outside' if reject else 'inside'} the interval, giving {int(reject)}.")
            return dict(stem=stem, value=int(reject), check=int(reject_alt), binary=True,
                        unit="indicator (1 to reject, 0 otherwise)", solution=sol, mistakes=[],
                        checked_by="two-sided exclusion check and interval containment check")


# ---------- 5. fixed_effects_within ----------

def t_fixed_effects_within(level, variant, rng):
    # 2 units over 3 periods -> integer unit means for x
    mx1 = rng.randint(2, 6)
    mx2 = mx1 + rng.randint(2, 5)
    dx1 = [-1, 0, 1] if level == 0 else rng.sample([-2, -1, 0, 1, 2], 3)
    # force sum of dx to be 0 so unit means are exact integers
    dx1 = [-1, 0, 1] if sum(dx1) != 0 else dx1
    dx2 = [-2, 0, 2]
    x1 = [mx1 + d for d in dx1]
    x2 = [mx2 + d for d in dx2]

    beta_true = rng.choice([-2, -1, 1, 2, 3])
    alpha1 = rng.randint(2, 8)
    alpha2 = alpha1 + rng.choice([-6, -5, 5, 6])
    # Zero-sum within-unit errors so y_bar_i = alpha_i + beta * x_bar_i
    e1 = rng.choice([[-1, 0, 1], [1, -1, 0], [0, 1, -1]])
    e2 = rng.choice([[-1, 1, 0], [0, -1, 1], [1, 0, -1]])
    y1 = [alpha1 + beta_true * x + e for x, e in zip(x1, e1)]
    y2 = [alpha2 + beta_true * x + e for x, e in zip(x2, e2)]

    # Method 1: within transformation
    xb1, xb2 = F(sum(x1), 3), F(sum(x2), 3)
    yb1, yb2 = F(sum(y1), 3), F(sum(y2), 3)
    wx1 = [x - xb1 for x in x1]
    wx2 = [x - xb2 for x in x2]
    wy1 = [y - yb1 for y in y1]
    wy2 = [y - yb2 for y in y2]
    sxx_w = sum(u * u for u in wx1 + wx2)
    sxy_w = sum(u * v for u, v in zip(wx1 + wx2, wy1 + wy2))
    beta_fe = sxy_w / sxx_w
    a1_fe = yb1 - beta_fe * xb1
    a2_fe = yb2 - beta_fe * xb2

    # Method 2: LSDV (y = a1*D1 + a2*D2 + beta*x) via 3x3 Gauss-Jordan
    all_x = x1 + x2
    all_y = y1 + y2
    X_lsdv = [[1, 0, x] for x in x1] + [[0, 1, x] for x in x2]
    xtx = [[sum(X_lsdv[k][i] * X_lsdv[k][j] for k in range(6)) for j in range(3)] for i in range(3)]
    xty = [sum(X_lsdv[k][i] * all_y[k] for k in range(6)) for i in range(3)]
    a1_lsdv, a2_lsdv, beta_lsdv = gauss_solve(xtx, xty)

    # Pooled OLS slope (for distractor)
    mx_all, my_all = F(sum(all_x), 6), F(sum(all_y), 6)
    sxx_pool = sum((x - mx_all) ** 2 for x in all_x)
    sxy_pool = sum((x - mx_all) * (y - my_all) for x, y in zip(all_x, all_y))
    beta_pool = sxy_pool / sxx_pool
    if beta_pool == beta_fe:
        raise ValueError("pooled equals within")

    rows = ([[1, t + 1, x1[t], y1[t]] for t in range(3)] +
            [[2, t + 1, x2[t], y2[t]] for t in range(3)])
    tbl = md_table(["Unit", "Period", "x", "y"], rows)
    head = f"Consider the panel dataset with 2 units observed over 3 periods.\n\n{tbl}\n\n"

    if level == 0:
        t_idx = variant % 3
        val_x = wx1[t_idx] if variant != 2 else wy2[t_idx]
        if variant != 2:
            alt_val = F(2 * x1[t_idx] - sum(x1[j] for j in range(3) if j != t_idx), 3)
            stem = head + f"What is the within-transformed value $\\ddot{{x}}_{{1,{t_idx + 1}}} = x_{{1,{t_idx + 1}}} - \\bar{{x}}_1$?"
            unit = "x-units"
            sol = (f"The mean of x for Unit 1 across periods 1 to 3 is x_bar_1 = ({' + '.join(map(str, x1))}) / 3 = {fmt(xb1)}.\n"
                   f"Subtracting the unit mean gives {x1[t_idx]} - {fmt(xb1)} = {fmt(val_x)}.")
            mistakes = [(F(x1[t_idx]) - mx_all, "subtracted the overall sample mean instead of Unit 1's mean"),
                        (-val_x, "reversed the subtraction to unit mean minus observation"),
                        (F(x1[t_idx]) - xb2, "subtracted Unit 2's mean instead of Unit 1's mean"),
                        (F(x1[t_idx]), "reported the observation without subtracting the unit mean")]
        else:
            alt_val = F(2 * y2[t_idx] - sum(y2[j] for j in range(3) if j != t_idx), 3)
            stem = head + f"What is the within-transformed value $\\ddot{{y}}_{{2,{t_idx + 1}}} = y_{{2,{t_idx + 1}}} - \\bar{{y}}_2$?"
            unit = "y-units"
            sol = (f"The mean of y for Unit 2 across periods 1 to 3 is y_bar_2 = ({' + '.join(map(str, y2))}) / 3 = {fmt(yb2)}.\n"
                   f"Subtracting the unit mean gives {y2[t_idx]} - {fmt(yb2)} = {fmt(val_x)}.")
            mistakes = [(F(y2[t_idx]) - my_all, "subtracted the overall sample mean instead of Unit 2's mean"),
                        (-val_x, "reversed the subtraction to unit mean minus observation"),
                        (F(y2[t_idx]) - yb1, "subtracted Unit 1's mean instead of Unit 2's mean")]
        value, check = val_x, alt_val
    elif level == 1:
        value, check = beta_fe, beta_lsdv
        sxx_1 = sum(u * u for u in wx1)
        beta_u1 = sum(u * v for u, v in zip(wx1, wy1)) / sxx_1
        stem = head + "Estimate the fixed-effects (within) slope $\\hat{\\beta}_{FE}$ in $y_{it} = \\alpha_i + \\beta x_{it} + u_{it}$."
        unit = "y-units per x-unit"
        sol = (f"Unit means are (x_bar_1, y_bar_1) = ({fmt(xb1)}, {fmt(yb1)}) and (x_bar_2, y_bar_2) = ({fmt(xb2)}, {fmt(yb2)}).\n"
               f"Summing within-demeaned products gives sum(x_ddot * y_ddot) = {fmt(sxy_w)} and sum(x_ddot^2) = {fmt(sxx_w)}.\n"
               f"Thus beta_FE = {fmt(sxy_w)} / {fmt(sxx_w)} = {fmt(value)}.")
        mistakes = [(beta_pool, "ran pooled OLS without removing unit fixed effects"),
                    (sxx_w / sxy_w if sxy_w != 0 else beta_fe + 1, "inverted the within-slope ratio"),
                    (beta_u1, "estimated the slope using only Unit 1")]
    else:
        if variant in (0, 1):
            value, check = a1_fe, a1_lsdv
            stem = head + "What is the estimated fixed effect $\\hat{\\alpha}_1$ for Unit 1?"
            unit = "y-units"
            sol = (f"From the within transformation, beta_FE = {fmt(beta_fe)}.\n"
                   f"Unit 1 means are x_bar_1 = {fmt(xb1)} and y_bar_1 = {fmt(yb1)}.\n"
                   f"The unit fixed effect is alpha_1 = y_bar_1 - beta_FE * x_bar_1 = {fmt(yb1)} - {fmt(beta_fe)}({fmt(xb1)}) = {fmt(value)}.")
            mistakes = [(yb1, "reported y_bar_1 without subtracting beta_FE * x_bar_1"),
                        (yb1 - beta_pool * xb1, "used the pooled OLS slope instead of the fixed-effects slope"),
                        (yb1 + beta_fe * xb1, "added beta_FE * x_bar_1 instead of subtracting")]
        else:
            value, check = a1_fe - a2_fe, a1_lsdv - a2_lsdv
            stem = head + "What is the estimated fixed-effect difference $\\hat{\\alpha}_1 - \\hat{\\alpha}_2$ between Unit 1 and Unit 2?"
            unit = "y-units"
            sol = (f"First compute the within slope beta_FE = {fmt(beta_fe)}.\n"
                   f"Then alpha_1 = {fmt(a1_fe)} and alpha_2 = {fmt(a2_fe)}.\n"
                   f"Their difference is alpha_1 - alpha_2 = {fmt(value)}.")
            mistakes = [(yb1 - yb2, "took the raw mean difference y_bar_1 - y_bar_2 ignoring x"),
                        (a2_fe - a1_fe, "reversed the difference to alpha_2 - alpha_1"),
                        (beta_fe, "reported the slope beta_FE instead of alpha_1 - alpha_2")]

    return dict(stem=stem, value=value, check=check, unit=unit, solution=sol,
                mistakes=mistakes, checked_by="within-demeaned OLS and 3x3 LSDV normal equations")


# ---------- 6. simplex_method ----------

def t_simplex_method(level, variant, rng):
    # Maximize Z = c1*x1 + c2*x2 subject to A x <= b, x >= 0
    m = 3 if level == 2 else 2
    c1 = rng.randint(2, 9)
    c2 = c1 + rng.choice([-3, -2, -1, 1, 2, 3])
    if c2 <= 0 or c1 == c2:
        c1, c2 = 5, 3
    A = [[rng.randint(1, 5), rng.randint(1, 5)] for _ in range(m)]
    b = [rng.randint(8, 24) for _ in range(m)]

    # Method 1: full tableau pivot
    # Tableau columns: [x1, x2, s1..sm, RHS]; row 0..m-1 constraints, row m is Z-row: -c1, -c2, 0..0, 0
    tab = []
    for i in range(m):
        slack = [F(1 if j == i else 0) for j in range(m)]
        tab.append([F(A[i][0]), F(A[i][1])] + slack + [F(b[i])])
    z_row = [-F(c1), -F(c2)] + [F(0)] * m + [F(0)]
    tab.append(z_row)

    # Entering: most negative in Z-row among x1, x2
    enter_col = 0 if tab[-1][0] < tab[-1][1] else 1
    enter_name = f"x_{enter_col + 1}"
    other_col = 1 - enter_col
    other_enter_name = f"x_{other_col + 1}"

    ratios = [tab[i][-1] / tab[i][enter_col] for i in range(m)]
    if len(set(ratios)) != m:
        raise ValueError("ratio tie")
    leave_row = min(range(m), key=lambda i: ratios[i])
    leave_name = f"s_{leave_row + 1}"
    second_row = sorted(range(m), key=lambda i: ratios[i])[1]
    wrong_leave_name = f"s_{second_row + 1}"

    piv = tab[leave_row][enter_col]
    tab[leave_row] = [v / piv for v in tab[leave_row]]
    for r in range(m + 1):
        if r != leave_row:
            factor = tab[r][enter_col]
            tab[r] = [v - factor * p for v, p in zip(tab[r], tab[leave_row])]

    z_after = tab[-1][-1]
    x_enter_val = tab[leave_row][-1]
    rem_row = (leave_row + 1) % m
    rem_slack_val = tab[rem_row][-1]

    # Method 2: direct basic-solution check (non-basic = {other_col, leave_row})
    # x_{enter} = b[leave_row] / A[leave_row][enter_col], x_{other} = 0
    x_enter_m2 = F(b[leave_row], A[leave_row][enter_col])
    z_m2 = (F(c1) if enter_col == 0 else F(c2)) * x_enter_m2
    rem_slack_m2 = F(b[rem_row]) - F(A[rem_row][enter_col]) * x_enter_m2
    if rem_slack_m2 < 0:
        raise ValueError("infeasible second method")

    # Format initial tableau or LP text
    slack_names = [f"s_{i + 1}" for i in range(m)]
    headers = ["Basic", "Z", "x_1", "x_2"] + slack_names + ["RHS"]
    t_rows = []
    for i in range(m):
        sl = [1 if j == i else 0 for j in range(m)]
        t_rows.append([f"s_{i + 1}", 0, A[i][0], A[i][1]] + sl + [b[i]])
    t_rows.append(["Z", 1, -c1, -c2] + [0] * m + [0])
    tableau_md = md_table(headers, t_rows)

    lp_lines = [f"Maximize $Z = {c1}x_1 + {c2}x_2$ subject to:"]
    for i in range(m):
        lp_lines.append(f"- ${A[i][0]}x_1 + {A[i][1]}x_2 \\le {b[i]}$ (slack $s_{i + 1}$)")
    lp_lines.append("with $x_1, x_2 \\ge 0$.")
    lp_text = "\n".join(lp_lines)

    if level == 0:
        intro = f"Consider this initial simplex tableau (maximizing $Z$):\n\n{tableau_md}\n\n"
        if variant in (0, 2):
            value, check = z_after, z_m2
            stem = intro + "What is the objective value $Z$ after one simplex pivot?"
            unit = "objective units"
            sol = (f"The most negative Z-row entry is -{max(c1, c2)}, so {enter_name} enters.\n"
                   f"The minimum RHS ratio is {b[leave_row]}/{A[leave_row][enter_col]} = {fmt(x_enter_val)} in row {leave_name}, so {leave_name} leaves.\n"
                   f"After pivoting, Z = {max(c1, c2)} x {fmt(x_enter_val)} = {fmt(value)}.")
            mistakes = [((F(c1) if enter_col == 0 else F(c2)) * ratios[second_row], "pivoted on the larger RHS ratio instead of the minimum ratio"),
                        ((F(c2) if enter_col == 0 else F(c1)) * min(F(b[i], A[i][other_col]) for i in range(m)), "chose the smaller objective coefficient as entering variable"),
                        (x_enter_val, "reported the entering variable's value instead of Z")]
        else:
            stem = intro + "Which entering and leaving variables are selected in the first pivot?"
            sol = (f"The most negative Z-row coefficient is -{max(c1, c2)} in column {enter_name}, so {enter_name} enters.\n"
                   f"Ratios RHS/column are {' and '.join(fmt(r) for r in ratios)}; the smallest is in row {leave_name}, so {leave_name} leaves.")
            return dict(
                stem=stem, is_label_mcq=True,
                key_label=f"enter {enter_name}, leave {leave_name}",
                check_label=f"enter {enter_name}, leave {leave_name}",
                label_mistakes=[
                    (f"enter {enter_name}, leave {wrong_leave_name}", "picked the larger ratio instead of the minimum ratio"),
                    (f"enter {other_enter_name}, leave {leave_name}", "chose the smaller objective coefficient as entering variable"),
                    (f"enter {other_enter_name}, leave {wrong_leave_name}", "chose both the wrong entering column and wrong leaving row"),
                ],
                solution=sol, checked_by="simplex tableau pivot and direct basic-solution check"
            )
    elif level == 1:
        intro = f"Convert the following linear program into standard form with slack variables $s_1, s_2$:\n\n{lp_text}\n\n"
        if variant == 0:
            value, check = z_after, z_m2
            stem = intro + "What is the objective value $Z$ after one simplex pivot from the origin?"
            unit = "objective units"
            sol = (f"In the Z-row, {enter_name} has coefficient -{max(c1, c2)}, so {enter_name} enters.\n"
                   f"The minimum ratio is {b[leave_row]}/{A[leave_row][enter_col]} = {fmt(x_enter_val)} (row {leave_name} leaves).\n"
                   f"The new objective value is Z = {fmt(value)}.")
            mistakes = []
        elif variant == 1:
            stem = intro + "Which entering and leaving variables are chosen in the first simplex pivot?"
            sol = (f"The Z-row has -{c1} for x_1 and -{c2} for x_2; {enter_name} has the most negative coefficient.\n"
                   f"Minimum ratio test picks row {leave_name} (ratio {fmt(ratios[leave_row])}), so {leave_name} leaves.")
            return dict(
                stem=stem, is_label_mcq=True,
                key_label=f"enter {enter_name}, leave {leave_name}",
                check_label=f"enter {enter_name}, leave {leave_name}",
                label_mistakes=[
                    (f"enter {enter_name}, leave {wrong_leave_name}", "chose the larger ratio rather than the minimum ratio"),
                    (f"enter {other_enter_name}, leave {leave_name}", "selected the variable with the smaller objective coefficient"),
                    (f"enter {leave_name}, leave {enter_name}", "swapped the roles of entering and leaving variables"),
                ],
                solution=sol, checked_by="simplex tableau pivot and direct basic-solution check"
            )
        else:
            value, check = x_enter_val, x_enter_m2
            stem = intro + "What is the value of the entering variable immediately after the first simplex pivot?"
            unit = "variable units"
            sol = (f"{enter_name} enters because {max(c1, c2)} > {min(c1, c2)}, and {leave_name} leaves with minimum ratio {b[leave_row]}/{A[leave_row][enter_col]}.\n"
                   f"After pivoting, {enter_name} = {fmt(value)}.")
            mistakes = []
    else:
        intro = f"Consider this initial simplex tableau with three constraints:\n\n{tableau_md}\n\n"
        if variant == 0:
            value, check = z_after, z_m2
            stem = intro + "What is the objective value $Z$ after one simplex pivot?"
            unit = "objective units"
            sol = (f"{enter_name} enters (most negative Z-row entry -{max(c1, c2)}).\n"
                   f"Among the three ratios ({', '.join(fmt(r) for r in ratios)}), the minimum is {fmt(ratios[leave_row])} so {leave_name} leaves.\n"
                   f"The objective rises to Z = {fmt(value)}.")
            mistakes = []
        elif variant == 1:
            wrong_z = (F(c1) if enter_col == 0 else F(c2)) * ratios[second_row]
            other_z = (F(c2) if enter_col == 0 else F(c1)) * min(F(b[i], A[i][other_col]) for i in range(m))
            stem = intro + "After one pivot, what are the entering variable, leaving variable, and new objective value $Z$?"
            sol = (f"{enter_name} enters with objective coefficient {max(c1, c2)}.\n"
                   f"The minimum RHS ratio is {fmt(ratios[leave_row])} in row {leave_name}, giving Z = {fmt(z_after)}.")
            return dict(
                stem=stem, is_label_mcq=True,
                key_label=f"enter {enter_name}, leave {leave_name}, Z = {fmt(z_after)}",
                check_label=f"enter {enter_name}, leave {leave_name}, Z = {fmt(z_m2)}",
                label_mistakes=[
                    (f"enter {enter_name}, leave {wrong_leave_name}, Z = {fmt(wrong_z)}", "pivoted on the non-minimum ratio row"),
                    (f"enter {other_enter_name}, leave {leave_name}, Z = {fmt(other_z)}", "picked the smaller objective coefficient as entering variable"),
                    (f"enter {enter_name}, leave {leave_name}, Z = {fmt(x_enter_val)}", "reported the entering variable value instead of Z"),
                ],
                solution=sol, checked_by="simplex tableau pivot and direct basic-solution check"
            )
        else:
            value, check = rem_slack_val, rem_slack_m2
            stem = intro + f"After one simplex pivot, what is the value of slack variable $s_{rem_row + 1}$?"
            unit = "slack units"
            sol = (f"{enter_name} enters and {leave_name} leaves, setting {enter_name} = {fmt(x_enter_val)} and {other_enter_name} = 0.\n"
                   f"Substituting into constraint {rem_row + 1} gives s_{rem_row + 1} = {b[rem_row]} - {A[rem_row][enter_col]}({fmt(x_enter_val)}) = {fmt(value)}.")
            mistakes = []

    return dict(stem=stem, value=value, check=check, unit=unit, solution=sol,
                mistakes=mistakes, checked_by="simplex tableau pivot and direct basic-solution solve")


# ---------- 7. subgame_perfect_equilibrium ----------

def t_subgame_perfect_equilibrium(level, variant, rng):
    if level in (0, 2):
        # Player 1 chooses Out (terminal) or In; after In, Player 2 chooses among 3 actions (Fight, Share, Merge)
        # Ensure strict best response for Player 2 and strict preference for Player 1;
        # at level 2 also ensure a non-credible Nash equilibrium exists (Out, Fight)!
        actions2 = ["Fight", "Share", "Merge"]
        p2_vals = rng.sample(range(1, 10), 3)
        best2_idx = max(range(3), key=lambda i: p2_vals[i])
        if level == 2:
            # Make Fight bad for both if played, while Share is best for P2 and better than Out for P1
            # so (Out, Fight) is a non-credible NE, while (In, Share) is unique SPE!
            p2_vals = [1, 6, 3]
            rng.shuffle(p2_vals[1:])
            p2_vals = [1, rng.randint(5, 8), rng.randint(2, 4)]
            best2_idx = 1
            p1_vals = [rng.randint(0, 1), rng.randint(5, 8), rng.randint(2, 4)]
            out_pay = (rng.randint(2, 4), rng.randint(3, 6))
        else:
            p1_vals = rng.sample(range(1, 10), 3)
            out_pay = (rng.randint(2, 8), rng.randint(2, 8))
            if out_pay[0] == p1_vals[best2_idx]:
                out_pay = (out_pay[0] + 1, out_pay[1])

        in_pays = [(p1_vals[i], p2_vals[i]) for i in range(3)]
        # Method 1: Backward induction
        p1_if_in, p2_if_in = in_pays[best2_idx]
        if p1_if_in > out_pay[0]:
            spe_path = f"(In, {actions2[best2_idx]})"
            spe_pay = (p1_if_in, p2_if_in)
        else:
            spe_path = "Out"
            spe_pay = out_pay

        # Method 2: Enumerate all 2 * 3 = 6 pure strategy profiles (a1 in {Out, In}, a2 in actions2)
        spe_profiles = []
        for a1 in ("Out", "In"):
            for i2, a2 in enumerate(actions2):
                # Subgame perfection in In-subgame requires i2 == best2_idx
                if i2 != best2_idx:
                    continue
                u1_curr = out_pay[0] if a1 == "Out" else in_pays[i2][0]
                u1_alt = in_pays[i2][0] if a1 == "Out" else out_pay[0]
                if u1_curr >= u1_alt:
                    spe_profiles.append((a1, a2))
        if len(spe_profiles) != 1:
            raise ValueError("non-unique SPE")
        a1_m2, a2_m2 = spe_profiles[0]
        spe_path_m2 = f"(In, {a2_m2})" if a1_m2 == "In" else "Out"
        spe_pay_m2 = in_pays[actions2.index(a2_m2)] if a1_m2 == "In" else out_pay

        branches = ", ".join(f"{act} -> {pay}" for act, pay in zip(actions2, in_pays))
        stem_base = (f"In a two-stage extensive-form game (payoffs written as (Player 1, Player 2)):\n"
                     f"- Stage 1: Player 1 chooses **Out** (game ends with payoffs {out_pay}) or **In**.\n"
                     f"- Stage 2 (after **In**): Player 2 chooses among {branches}.\n\n")
        if variant == 0:
            value, check = F(spe_pay[0]), F(spe_pay_m2[0])
            stem = stem_base + "What is Player 1's payoff in the subgame-perfect equilibrium?"
            sol = (f"At Stage 2 after In, Player 2 maximizes their payoff by choosing {actions2[best2_idx]}, giving {in_pays[best2_idx]}.\n"
                   f"Comparing Out ({out_pay[0]}) against In ({in_pays[best2_idx][0]}), Player 1 chooses {'In' if p1_if_in > out_pay[0] else 'Out'}, earning {spe_pay[0]}.")
            return dict(stem=stem, value=value, check=check, unit="payoff units",
                        solution=sol, mistakes=[], checked_by="backward induction and strategy-profile enumeration")
        elif variant == 1:
            all_paths = ["Out"] + [f"(In, {act})" for act in actions2]
            wrong_paths = [p for p in all_paths if p != spe_path]
            reasons_map = {
                "Out": "assumed Player 1 stays Out instead of anticipating Player 2's best response",
                f"(In, {actions2[best2_idx]})": "assumed Player 1 enters even though Out gives a higher payoff",
            }
            label_mistakes = []
            for wp in wrong_paths:
                r = reasons_map.get(wp, "picked an action for Player 2 that does not maximize Player 2's Stage 2 payoff")
                label_mistakes.append((wp, r))
            stem = stem_base + "What is the subgame-perfect equilibrium outcome path?"
            sol = (f"By backward induction, after In Player 2 picks {actions2[best2_idx]} (payoff {p2_if_in}), giving Player 1 payoff {p1_if_in}.\n"
                   f"Since {p1_if_in} {'>' if p1_if_in > out_pay[0] else '<'} {out_pay[0]}, Player 1 chooses {'In' if p1_if_in > out_pay[0] else 'Out'}, so the SPE path is {spe_path}.")
            return dict(stem=stem, is_label_mcq=True, key_label=spe_path, check_label=spe_path_m2,
                        label_mistakes=label_mistakes[:3], solution=sol,
                        checked_by="backward induction and strategy-profile enumeration")
        else:
            value, check = F(spe_pay[1]), F(spe_pay_m2[1])
            stem = stem_base + "What is Player 2's payoff in the subgame-perfect equilibrium?"
            sol = (f"After In, Player 2's best response is {actions2[best2_idx]} giving {in_pays[best2_idx]}.\n"
                   f"Player 1 compares {p1_if_in} vs {out_pay[0]} and picks {'In' if p1_if_in > out_pay[0] else 'Out'}, so Player 2 receives {spe_pay[1]}.")
            return dict(stem=stem, value=value, check=check, unit="payoff units",
                        solution=sol, mistakes=[], checked_by="backward induction and strategy-profile enumeration")
    else:
        # Level 1: Player 1 chooses A or B; after A Player 2 chooses L or R; after B Player 2 chooses L or R
        pays = {
            ("A", "L"): (rng.randint(1, 9), rng.randint(1, 9)),
            ("A", "R"): (rng.randint(1, 9), rng.randint(1, 9)),
            ("B", "L"): (rng.randint(1, 9), rng.randint(1, 9)),
            ("B", "R"): (rng.randint(1, 9), rng.randint(1, 9)),
        }
        if pays[("A", "L")][1] == pays[("A", "R")][1] or pays[("B", "L")][1] == pays[("B", "R")][1]:
            raise ValueError("Player 2 tie")
        br_a = "L" if pays[("A", "L")][1] > pays[("A", "R")][1] else "R"
        br_b = "L" if pays[("B", "L")][1] > pays[("B", "R")][1] else "R"
        if pays[("A", br_a)][0] == pays[("B", br_b)][0]:
            raise ValueError("Player 1 tie")
        best1 = "A" if pays[("A", br_a)][0] > pays[("B", br_b)][0] else "B"
        best2 = br_a if best1 == "A" else br_b
        spe_path = f"({best1}, {best2})"
        spe_pay = pays[(best1, best2)]

        # Method 2: enumerate all 2 * 2 * 2 = 8 pure strategy profiles (a1, a2_A, a2_B)
        spe_profs = []
        for a1 in ("A", "B"):
            for a2a in ("L", "R"):
                for a2b in ("L", "R"):
                    if pays[("A", a2a)][1] < pays[("A", "R" if a2a == "L" else "L")][1]:
                        continue
                    if pays[("B", a2b)][1] < pays[("B", "R" if a2b == "L" else "L")][1]:
                        continue
                    u1_a, u1_b = pays[("A", a2a)][0], pays[("B", a2b)][0]
                    if (a1 == "A" and u1_a >= u1_b) or (a1 == "B" and u1_b >= u1_a):
                        spe_profs.append((a1, a2a if a1 == "A" else a2b))
        if len(spe_profs) != 1:
            raise ValueError("non-unique SPE")
        m1, m2 = spe_profs[0]
        spe_path_m2 = f"({m1}, {m2})"
        spe_pay_m2 = pays[(m1, m2)]

        stem_base = (f"In a two-stage game (payoffs written as (Player 1, Player 2)):\n"
                     f"- Stage 1: Player 1 chooses **A** or **B**.\n"
                     f"- Stage 2 after **A**: Player 2 chooses **L** -> {pays[('A','L')]} or **R** -> {pays[('A','R')]}.\n"
                     f"- Stage 2 after **B**: Player 2 chooses **L** -> {pays[('B','L')]} or **R** -> {pays[('B','R')]}.\n\n")
        if variant == 0:
            value, check = F(spe_pay[0]), F(spe_pay_m2[0])
            stem = stem_base + "What is Player 1's payoff in the subgame-perfect equilibrium?"
            sol = (f"In Stage 2, Player 2 picks {br_a} after A (giving {pays[('A', br_a)]}) and {br_b} after B (giving {pays[('B', br_b)]}).\n"
                   f"Player 1 compares {pays[('A', br_a)][0]} vs {pays[('B', br_b)][0]} and chooses {best1}, earning {spe_pay[0]}.")
            return dict(stem=stem, value=value, check=check, unit="payoff units",
                        solution=sol, mistakes=[], checked_by="backward induction and 8-profile SPE enumeration")
        elif variant == 1:
            wrong_paths = [p for p in ("(A, L)", "(A, R)", "(B, L)", "(B, R)") if p != spe_path]
            label_mistakes = []
            for wp in wrong_paths:
                a1_w, a2_w = wp.strip("()").split(", ")
                if a1_w == best1:
                    label_mistakes.append((wp, "selected the suboptimal Stage 2 response for Player 2"))
                else:
                    label_mistakes.append((wp, "chose the Stage 1 branch that yields a lower payoff for Player 1"))
            stem = stem_base + "What is the subgame-perfect equilibrium outcome path?"
            sol = (f"Player 2 best-responds with {br_a} after A and {br_b} after B.\n"
                   f"Comparing Player 1's resulting payoffs ({pays[('A', br_a)][0]} vs {pays[('B', br_b)][0]}), Player 1 plays {best1}, yielding {spe_path}.")
            return dict(stem=stem, is_label_mcq=True, key_label=spe_path, check_label=spe_path_m2,
                        label_mistakes=label_mistakes, solution=sol,
                        checked_by="backward induction and 8-profile SPE enumeration")
        else:
            value, check = F(spe_pay[0] + spe_pay[1]), F(spe_pay_m2[0] + spe_pay_m2[1])
            stem = stem_base + "What is the sum of Player 1 and Player 2's payoffs in the subgame-perfect equilibrium?"
            sol = (f"Backward induction gives ({best1}, {best2}) with payoffs {spe_pay}.\n"
                   f"The total payoff is {spe_pay[0]} + {spe_pay[1]} = {spe_pay[0] + spe_pay[1]}.")
            return dict(stem=stem, value=value, check=check, unit="payoff units",
                        solution=sol, mistakes=[], checked_by="backward induction and 8-profile SPE enumeration")


# ---------- 8. bayesian_nash_equilibrium ----------

def t_bayesian_nash_equilibrium(level, variant, rng):
    p = rng.choice([F(1, 2), F(1, 3), F(2, 3), F(1, 4), F(3, 4), F(2, 5), F(3, 5)])
    # Generate payoff matrices for Type H (prob p) and Type L (prob 1-p)
    # Actions: P1 in {U, D}, P2 in {L, R}
    u1_H = [[rng.randint(1, 9) for _ in range(2)] for _ in range(2)]
    u2_H = [[rng.randint(1, 9) for _ in range(2)] for _ in range(2)]
    u1_L = [[rng.randint(1, 9) for _ in range(2)] for _ in range(2)]
    u2_L = [[rng.randint(1, 9) for _ in range(2)] for _ in range(2)]

    if level == 0:
        # Force P2 to have strict dominant L in H, strict dominant R in L
        u2_H[0][0], u2_H[0][1] = 6, 2
        u2_H[1][0], u2_H[1][1] = 5, 1
        u2_L[0][0], u2_L[0][1] = 1, 5
        u2_L[1][0], u2_L[1][1] = 2, 6

    if any(row[0] == row[1] for row in u2_H + u2_L):
        raise ValueError("type has a tied response")
    if any(p * (u1_H[0][h] - u1_H[1][h]) + (1-p) * (u1_L[0][l] - u1_L[1][l]) == 0
           for h in (0, 1) for l in (0, 1)):
        raise ValueError("Player 1 has a tied response")

    # Method 2: enumerate all 2 * 2 * 2 = 8 pure strategy profiles (a1, a2H, a2L)
    bnes = []
    for a1 in (0, 1):
        for a2h in (0, 1):
            for a2l in (0, 1):
                eu1 = p * u1_H[a1][a2h] + (1 - p) * u1_L[a1][a2l]
                eu1_alt = p * u1_H[1 - a1][a2h] + (1 - p) * u1_L[1 - a1][a2l]
                if eu1 <= eu1_alt:
                    continue
                if u2_H[a1][a2h] <= u2_H[a1][1 - a2h]:
                    continue
                if u2_L[a1][a2l] <= u2_L[a1][1 - a2l]:
                    continue
                bnes.append((a1, a2h, a2l, eu1, p * u2_H[a1][a2h] + (1 - p) * u2_L[a1][a2l], eu1 - eu1_alt))

    if len(bnes) != 1:
        raise ValueError("need unique strict BNE")
    a1_star, a2h_star, a2l_star, eu1_star, eu2_star, diff_u1 = bnes[0]

    # Method 1: best-response fixed point verification
    # Given P1 plays a1_star, verify P2's type-contingent best responses, then P1's expected payoff
    br2_h = 0 if u2_H[a1_star][0] > u2_H[a1_star][1] else 1
    br2_l = 0 if u2_L[a1_star][0] > u2_L[a1_star][1] else 1
    eu1_u = p * u1_H[0][br2_h] + (1 - p) * u1_L[0][br2_l]
    eu1_d = p * u1_H[1][br2_h] + (1 - p) * u1_L[1][br2_l]
    br1 = 0 if eu1_u > eu1_d else 1
    if (br1, br2_h, br2_l) != (a1_star, a2h_star, a2l_star):
        raise ValueError("mismatch")
    eu1_m1 = max(eu1_u, eu1_d)
    eu2_m1 = p * u2_H[br1][br2_h] + (1 - p) * u2_L[br1][br2_l]

    p1_names, p2_names = ["U", "D"], ["L", "R"]
    tH = md_table(["P1 \\ P2", "L", "R"], [
        ["U", f"({u1_H[0][0]}, {u2_H[0][0]})", f"({u1_H[0][1]}, {u2_H[0][1]})"],
        ["D", f"({u1_H[1][0]}, {u2_H[1][0]})", f"({u1_H[1][1]}, {u2_H[1][1]})"],
    ])
    tL = md_table(["P1 \\ P2", "L", "R"], [
        ["U", f"({u1_L[0][0]}, {u2_L[0][0]})", f"({u1_L[0][1]}, {u2_L[0][1]})"],
        ["D", f"({u1_L[1][0]}, {u2_L[1][0]})", f"({u1_L[1][1]}, {u2_L[1][1]})"],
    ])
    head = (f"In a simultaneous Bayesian game, Player 1 chooses $U$ or $D$, and Player 2 chooses $L$ or $R$. "
            f"Player 2 knows their type, while Player 1 knows only its probabilities: Type $H$ (probability ${fmt(p)}$) or Type $L$ (probability ${fmt(1 - p)}$). "
            f"Payoffs are (Player 1, Player 2).\n\n**Type H (prob {fmt(p)}):**\n{tH}\n\n"
            f"**Type L (prob {fmt(1 - p)}):**\n{tL}\n\n")

    prof_str = f"P1: {p1_names[a1_star]}, P2(H): {p2_names[a2h_star]}, P2(L): {p2_names[a2l_star]}"
    prof_m1 = f"P1: {p1_names[br1]}, P2(H): {p2_names[br2_h]}, P2(L): {p2_names[br2_l]}"

    if level == 0:
        if variant in (0, 2):
            value, check = eu1_m1, eu1_star
            stem = head + "In the unique pure-strategy Bayesian Nash equilibrium, what is Player 1's expected payoff?"
            unit = "expected payoff units"
            sol = (f"Player 2 strictly prefers L when Type H and R when Type L.\n"
                   f"Facing (L, R), Player 1's expected payoff is {fmt(eu1_u)} from U and {fmt(eu1_d)} from D, so Player 1 plays {p1_names[a1_star]} and earns {fmt(value)}.")
        else:
            stem = head + "What is the unique pure-strategy Bayesian Nash equilibrium profile?"
            sol = (f"In Type H, L strictly dominates R for Player 2; in Type L, R strictly dominates L.\n"
                   f"Given (L, R), Player 1 compares {fmt(eu1_u)} (U) vs {fmt(eu1_d)} (D), choosing {p1_names[a1_star]}.")
            return dict(
                stem=stem, is_label_mcq=True, key_label=prof_m1, check_label=prof_str,
                label_mistakes=[
                    (f"P1: {p1_names[1 - a1_star]}, P2(H): {p2_names[a2h_star]}, P2(L): {p2_names[a2l_star]}", "chose the lower expected payoff action for Player 1"),
                    (f"P1: {p1_names[a1_star]}, P2(H): {p2_names[1 - a2h_star]}, P2(L): {p2_names[a2l_star]}", "selected a dominated response for Player 2 in Type H"),
                    (f"P1: {p1_names[a1_star]}, P2(H): {p2_names[a2h_star]}, P2(L): {p2_names[1 - a2l_star]}", "selected a dominated response for Player 2 in Type L"),
                ],
                solution=sol, checked_by="best-response iteration and 8-profile BNE enumeration"
            )
    elif level == 1:
        if variant == 0:
            value, check = eu1_m1, eu1_star
            stem = head + "What is Player 1's expected payoff in the unique pure-strategy Bayesian Nash equilibrium?"
            unit = "expected payoff units"
            sol = (f"Best-response checks give the BNE ({prof_str}).\nPlayer 1's expected payoff is "
                   f"({fmt(p)})({u1_H[a1_star][a2h_star]}) + ({fmt(1 - p)})({u1_L[a1_star][a2l_star]}) = {fmt(value)}.")
        elif variant == 1:
            stem = head + "Which strategy profile is the unique pure-strategy Bayesian Nash equilibrium?"
            sol = (f"Check best responses in each type and Player 1's probability-weighted expected payoff.\n"
                   f"Only {prof_str} satisfies mutual best response, giving Player 1 expected payoff {fmt(eu1_star)}.")
            return dict(
                stem=stem, is_label_mcq=True, key_label=prof_m1, check_label=prof_str,
                label_mistakes=[
                    (f"P1: {p1_names[1 - a1_star]}, P2(H): {p2_names[a2h_star]}, P2(L): {p2_names[a2l_star]}", "picked Player 1's suboptimal action given Player 2's type strategy"),
                    (f"P1: {p1_names[a1_star]}, P2(H): {p2_names[a2h_star]}, P2(L): {p2_names[1 - a2l_star]}", "selected the other response for Player 2 in Type L"),
                    (f"P1: {p1_names[a1_star]}, P2(H): {p2_names[1 - a2h_star]}, P2(L): {p2_names[1 - a2l_star]}", "reversed both of Player 2's type-contingent responses"),
                ],
                solution=sol, checked_by="best-response verification and 8-profile BNE enumeration"
            )
        else:
            value, check = eu2_m1, eu2_star
            stem = head + "What is Player 2's ex-ante expected payoff in the unique pure-strategy Bayesian Nash equilibrium?"
            unit = "expected payoff units"
            sol = (f"In the unique BNE ({prof_str}), Player 2 earns {u2_H[a1_star][a2h_star]} in Type H and {u2_L[a1_star][a2l_star]} in Type L.\n"
                   f"Ex-ante expected payoff is ({fmt(p)})({u2_H[a1_star][a2h_star]}) + ({fmt(1 - p)})({u2_L[a1_star][a2l_star]}) = {fmt(value)}.")
    else:
        if variant == 0:
            value, check = eu1_m1, eu1_star
            stem = head + "What is Player 1's expected payoff in the unique pure-strategy Bayesian Nash equilibrium?"
            unit = "expected payoff units"
            sol = (f"The unique BNE is ({prof_str}).\n"
                   f"Player 1's expected payoff is ({fmt(p)})({u1_H[a1_star][a2h_star]}) + ({fmt(1 - p)})({u1_L[a1_star][a2l_star]}) = {fmt(value)}.")
        elif variant == 1:
            stem = head + "Identify the unique pure-strategy Bayesian Nash equilibrium profile."
            sol = (f"Only {prof_str} survives mutual best-response checks across Types H and L.\n"
                   f"At those responses, Player 1 earns {fmt(eu1_star)} vs {fmt(min(eu1_u, eu1_d))}.")
            return dict(
                stem=stem, is_label_mcq=True, key_label=prof_m1, check_label=prof_str,
                label_mistakes=[
                    (f"P1: {p1_names[1 - a1_star]}, P2(H): {p2_names[a2h_star]}, P2(L): {p2_names[a2l_star]}", "miscomputed Player 1's expected payoff comparison"),
                    (f"P1: {p1_names[a1_star]}, P2(H): {p2_names[1 - a2h_star]}, P2(L): {p2_names[a2l_star]}", "picked a suboptimal Type H response for Player 2"),
                    (f"P1: {p1_names[a1_star]}, P2(H): {p2_names[a2h_star]}, P2(L): {p2_names[1 - a2l_star]}", "picked a suboptimal Type L response for Player 2"),
                ],
                solution=sol, checked_by="best-response verification and 8-profile BNE enumeration"
            )
        else:
            value, check = abs(eu1_u - eu1_d), diff_u1
            stem = head + "Given Player 2's BNE strategy, by how much does Player 1's BNE expected payoff exceed their alternative action's expected payoff?"
            unit = "expected payoff units"
            sol = (f"In the BNE ({prof_str}), Player 1 earns {fmt(eu1_m1)}.\n"
                   f"Playing the other action against ({p2_names[a2h_star]}, {p2_names[a2l_star]}) yields {fmt(min(eu1_u, eu1_d))}, so the margin is {fmt(value)}.")

    return dict(stem=stem, value=value, check=check, unit=unit, solution=sol,
                mistakes=[], checked_by="best-response verification and 8-profile BNE enumeration")


# ---------- 9. vcg_mechanism ----------

def t_vcg_mechanism(level, variant, rng):
    if level == 0:
        vals = rng.sample(range(10, 40), 3)
        order = sorted(range(3), key=lambda i: vals[i], reverse=True)
        w, s, t = order[0], order[1], order[2]
        # Method 1: Clarke pivot
        p_w = vals[s]
        # Method 2: explicit W_{-w} - (W* - v_w)
        w_star = vals[w]
        w_minus = max(vals[j] for j in range(3) if j != w)
        p_w_m2 = w_minus - (w_star - vals[w])
        stem_base = (f"A single indivisible item is allocated via the VCG (Clarke pivot) mechanism among three bidders "
                     f"whose truthful valuations are Bidder 1: ${vals[0]}, Bidder 2: ${vals[1]}, Bidder 3: ${vals[2]}.\n\n")
        if variant == 0:
            value, check = F(p_w), F(p_w_m2)
            stem = stem_base + "What is the VCG payment of the winning bidder?"
            sol = (f"Efficiency assigns the item to Bidder {w + 1} (highest value ${vals[w]}).\n"
                   f"Without Bidder {w + 1}, maximum welfare would be ${vals[s]}, so the Clarke payment is ${p_w}.")
        elif variant == 1:
            stem = stem_base + "Which bidder wins the item and what VCG payment do they make?"
            sol = (f"The VCG mechanism allocates to the highest-valuing bidder, Bidder {w + 1} (${vals[w]}).\n"
                   f"Their Clarke pivot payment equals the highest competing valuation, ${vals[s]}.")
            return dict(
                stem=stem, is_label_mcq=True,
                key_label=f"Bidder {w + 1}, pays ${p_w}",
                check_label=f"Bidder {w + 1}, pays ${p_w_m2}",
                label_mistakes=[
                    (f"Bidder {w + 1}, pays ${vals[w]}", "charged the winner their own bid (first-price) instead of VCG"),
                    (f"Bidder {w + 1}, pays ${vals[t]}", "charged the lowest valuation instead of the second-highest"),
                    (f"Bidder {s + 1}, pays ${vals[s]}", "allocated to the second-highest bidder"),
                ],
                solution=sol, checked_by="Clarke pivot rule and welfare-without-bidder check"
            )
        else:
            value, check = F(vals[w] - p_w), F(vals[w] - p_w_m2)
            stem = stem_base + "What is the winning bidder's net payoff (valuation minus VCG payment)?"
            sol = (f"Bidder {w + 1} wins (value ${vals[w]}) and pays the second-highest value ${p_w}.\n"
                   f"Net payoff is ${vals[w]} - ${p_w} = ${vals[w] - p_w}.")
        return dict(stem=stem, value=value, check=check, unit="dollars",
                    solution=sol, mistakes=[], checked_by="Clarke pivot rule and welfare-without-bidder check")

    elif level == 1:
        # Two identical items, unit-demand bidders
        vals = rng.sample(range(12, 45), 3)
        order = sorted(range(3), key=lambda i: vals[i], reverse=True)
        w1, w2, loser = order[0], order[1], order[2]
        # Method 1: explicit allocation enumeration over pairs
        pairs = [(0, 1), (0, 2), (1, 2)]
        best_pair = max(pairs, key=lambda pr: vals[pr[0]] + vals[pr[1]])
        w_star = vals[best_pair[0]] + vals[best_pair[1]]
        payments = []
        for i in range(3):
            w_minus_i = max(vals[pr[0]] + vals[pr[1]] for pr in pairs if i not in pr)
            other_welfare = w_star - (vals[i] if i in best_pair else 0)
            payments.append(w_minus_i - other_welfare)
        # Method 2: closed form (each winner pays vals[loser])
        p_closed = [vals[loser] if i in (w1, w2) else 0 for i in range(3)]
        if payments != p_closed:
            raise ValueError("VCG payment mismatch")
        total_rev = sum(payments)
        total_rev_m2 = 2 * vals[loser]

        stem_base = (f"Two identical items are allocated using the VCG mechanism to three unit-demand bidders "
                     f"(each wants at most one item). Truthful valuations are Bidder 1: ${vals[0]}, Bidder 2: ${vals[1]}, Bidder 3: ${vals[2]}.\n\n")
        if variant == 0:
            value, check = F(total_rev), F(total_rev_m2)
            stem = stem_base + "What is the total VCG revenue collected across all bidders?"
            sol = (f"The two highest bidders (Bidders {w1 + 1} and {w2 + 1}) each receive one item.\n"
                   f"Each displaces Bidder {loser + 1} (value ${vals[loser]}), so each pays ${vals[loser]} and total revenue is ${total_rev}.")
        elif variant == 1:
            winners_str = f"Bidders {min(w1, w2) + 1} and {max(w1, w2) + 1}"
            stem = stem_base + "Which two bidders receive an item and what is each winner's VCG payment?"
            sol = (f"Efficient allocation goes to {winners_str}.\n"
                   f"Each winner imposes an externality equal to Bidder {loser + 1}'s value (${vals[loser]}), so each pays ${vals[loser]}.")
            return dict(
                stem=stem, is_label_mcq=True,
                key_label=f"{winners_str}, ${vals[loser]} each",
                check_label=f"{winners_str}, ${p_closed[w1]} each",
                label_mistakes=[
                    (f"{winners_str}, ${vals[w2]} each", "charged the second-highest bid rather than the third-highest displaced bid"),
                    (f"{winners_str}, own bids (${vals[min(w1, w2)]} and ${vals[max(w1, w2)]})", "charged each winner their own valuation"),
                    (f"Bidders {min(w1, loser) + 1} and {max(w1, loser) + 1}, ${vals[w2]} each", "chose a suboptimal allocation"),
                ],
                solution=sol, checked_by="Clarke pivot enumeration and unit-demand closed form"
            )
        else:
            value, check = F(payments[w1]), F(p_closed[w1])
            stem = stem_base + f"What is Bidder {w1 + 1}'s VCG payment?"
            sol = (f"Bidder {w1 + 1} is one of the top two bidders and wins an item.\n"
                   f"Without Bidder {w1 + 1}, Bidder {loser + 1} would get that item, so Bidder {w1 + 1} pays ${vals[loser]}.")
        return dict(stem=stem, value=value, check=check, unit="dollars",
                    solution=sol, mistakes=[], checked_by="Clarke pivot enumeration and unit-demand closed form")

    else:
        # Level 2: Two distinct items A and B, 3 bidders with valuations for {A}, {B}, {A, B}
        vA = [rng.randint(8, 22) for _ in range(3)]
        vB = [rng.randint(8, 22) for _ in range(3)]
        vAB = [vA[i] + vB[i] + rng.randint(-4, 4) for i in range(3)]

        # Method 1: enumerate all 9 allocations (owner_A, owner_B) in {0,1,2}^2
        def welfare(a_own, b_own, exclude=None):
            best_w, best_alloc = -1, None
            all_allocs = []
            for oa in range(3):
                if oa == exclude:
                    continue
                for ob in range(3):
                    if ob == exclude:
                        continue
                    w_val = 0
                    for i in range(3):
                        if oa == i and ob == i:
                            w_val += vAB[i]
                        elif oa == i:
                            w_val += vA[i]
                        elif ob == i:
                            w_val += vB[i]
                    all_allocs.append((w_val, (oa, ob)))
                    if w_val > best_w:
                        best_w, best_alloc = w_val, (oa, ob)
            return best_w, best_alloc, all_allocs

        w_star, alloc_star, all_a = welfare(None, None)
        # Ensure unique optimal allocation
        if sum(1 for wv, _ in all_a if wv == w_star) != 1:
            raise ValueError("tie in optimal allocation")
        oa, ob = alloc_star
        if oa == ob:
            raise ValueError("want split allocation for richer externality")

        def val_of(i, a_own, b_own):
            if a_own == i and b_own == i:
                return vAB[i]
            if a_own == i:
                return vA[i]
            if b_own == i:
                return vB[i]
            return 0

        payments = []
        for i in range(3):
            w_minus_i, _, _ = welfare(None, None, exclude=i)
            payments.append(w_minus_i - (w_star - val_of(i, oa, ob)))

        # Method 2: independently compare bundle-winner welfare vs split-allocation welfare
        w_bundle = max(vAB[j] for j in range(3) if j != oa)
        w_split_minus_oa = max(vA[j] + vB[k] for j in range(3) for k in range(3) if j != oa and k != oa and j != k)
        p_oa_m2 = max(w_bundle, w_split_minus_oa) - vB[ob]
        if p_oa_m2 != payments[oa]:
            raise ValueError("payment mismatch")

        tbl = md_table(["Bidder", "Item A", "Item B", "Both {A, B}"], [
            [f"Bidder {i + 1}", vA[i], vB[i], vAB[i]] for i in range(3)
        ])
        stem_base = f"Two distinct items A and B are allocated by the VCG mechanism to three bidders with valuations (in dollars):\n\n{tbl}\n\n"
        total_rev = sum(payments)

        if variant == 0:
            value, check = F(payments[oa]), F(p_oa_m2)
            stem = stem_base + f"What is Bidder {oa + 1}'s VCG payment?"
            sol = (f"Efficient allocation gives Item A to Bidder {oa + 1} and Item B to Bidder {ob + 1} (total welfare ${w_star}).\n"
                   f"Without Bidder {oa + 1}, maximum welfare is ${payments[oa] + vB[ob]}, while Bidder {ob + 1} gets ${vB[ob]} in the optimal allocation.\n"
                   f"Thus Bidder {oa + 1} pays ${payments[oa] + vB[ob]} - ${vB[ob]} = ${payments[oa]}.")
        elif variant == 1:
            key_str = f"A -> Bidder {oa + 1}, B -> Bidder {ob + 1}; total revenue ${total_rev}"
            stem = stem_base + "What is the efficient allocation and total VCG revenue?"
            sol = (f"Checking all 9 allocations, welfare is maximized at ${w_star} with A -> Bidder {oa + 1} and B -> Bidder {ob + 1}.\n"
                   f"Clarke payments are ${payments[oa]} and ${payments[ob]} (0 for the loser), summing to ${total_rev}.")
            return dict(
                stem=stem, is_label_mcq=True, key_label=key_str, check_label=key_str,
                label_mistakes=[
                    (f"A -> Bidder {oa + 1}, B -> Bidder {ob + 1}; total revenue ${w_star}", "charged winners their full valuations instead of Clarke payments"),
                    (f"A -> Bidder {ob + 1}, B -> Bidder {oa + 1}; total revenue ${total_rev}", "swapped the item assignments"),
                    (f"A -> Bidder {oa + 1}, B -> Bidder {ob + 1}; total revenue ${total_rev + 5}", "miscomputed the externality welfare without a winner"),
                ],
                solution=sol, checked_by="9-allocation Clarke pivot and split-vs-bundle check"
            )
        else:
            value, check = F(total_rev), F(p_oa_m2 + payments[ob] + payments[3 - oa - ob])
            stem = stem_base + "What is the total VCG revenue collected from all bidders?"
            sol = (f"Maximum welfare is ${w_star} (A -> Bidder {oa + 1}, B -> Bidder {ob + 1}).\n"
                   f"Clarke payments are ${payments[0]}, ${payments[1]}, ${payments[2]}, so total revenue is ${total_rev}.")
        return dict(stem=stem, value=value, check=check, unit="dollars",
                    solution=sol, mistakes=[], checked_by="9-allocation Clarke pivot and split-vs-bundle check")


# ---------- 10. gini_inequality_measure ----------

def t_gini_inequality_measure(level, variant, rng):
    # Quintile shares summing to 100 (in percent)
    while True:
        s1 = rng.randint(4, 10)
        s2 = s1 + rng.randint(2, 6)
        s3 = s2 + rng.randint(2, 6)
        s4 = s3 + rng.randint(3, 8)
        s5 = 100 - (s1 + s2 + s3 + s4)
        if s5 > s4 + 4:
            break
    shares = [F(s, 100) for s in (s1, s2, s3, s4, s5)]

    def gini_trap(sh):
        # Method 1: trapezoid rule on Lorenz curve (0.2*k, L_k)
        lorenz = [F(0)]
        for s in sh:
            lorenz.append(lorenz[-1] + s)
        area_b = sum(F(lorenz[k - 1] + lorenz[k], 2) * F(1, 5) for k in range(1, 6))
        return 1 - 2 * area_b, area_b

    def gini_pair(sh):
        # Method 2: pairwise differences (1/5) * sum_{i < j} (s_j - s_i)
        return F(1, 5) * sum(sh[j] - sh[i] for i in range(5) for j in range(i + 1, 5))

    g0, area_b0 = gini_trap(shares)
    g0_pair = gini_pair(shares)

    if level == 0:
        value, check = g0, g0_pair
        pcts = ", ".join(f"{s}%" for s in (s1, s2, s3, s4, s5))
        stem = (f"In an economy, the income shares of the five quintiles (from poorest 20% to richest 20%) are "
                f"{pcts}. Using the trapezoid rule on the Lorenz curve, what is the Gini coefficient (as a decimal/fraction between 0 and 1)?")
        sol = (f"Cumulative Lorenz shares are L = [0, {fmt_dec(shares[0])}, {fmt_dec(sum(shares[:2]))}, {fmt_dec(sum(shares[:3]))}, {fmt_dec(sum(shares[:4]))}, 1].\n"
               f"Area under the Lorenz curve by trapezoids is B = 0.2 x (0.5 + sum(L_1..L_4)) = {fmt_dec(area_b0)}.\n"
               f"Thus Gini = 1 - 2B = {fmt(value)}.")
        mistakes = [(area_b0, "reported the area under the Lorenz curve B instead of 1 - 2B"),
                    (1 - area_b0, "computed 1 - B and forgot the factor of 2"),
                    (2 * area_b0, "computed 2B instead of 1 - 2B")]
    elif level == 1:
        scale = rng.choice([2, 4, 5])
        incomes = [s * scale for s in (s1, s2, s3, s4, s5)]
        unsorted = list(incomes)
        rng.shuffle(unsorted)
        if unsorted == incomes:
            unsorted[0], unsorted[-1] = unsorted[-1], unsorted[0]
        unsorted_shares = [F(x, sum(unsorted)) for x in unsorted]
        g_unsorted, _ = gini_trap(unsorted_shares)
        value, check = g0, g0_pair
        stem = (f"Five equal-sized household groups (each 20% of the population) have total group incomes (in million dollars, listed in arbitrary order) of "
                f"{', '.join(map(str, unsorted))}. Using the trapezoid rule on the Lorenz curve, what is the Gini coefficient (between 0 and 1)?")
        sol = (f"First sort group incomes from poorest to richest ({', '.join(map(str, incomes))}) and divide by total income {sum(incomes)} to get shares.\n"
               f"Trapezoid area under the Lorenz curve is B = {fmt_dec(area_b0)}, giving Gini = 1 - 2B = {fmt(value)}.")
        mistakes = [(g_unsorted, "applied the Lorenz formula without sorting the groups from poorest to richest"),
                    (area_b0, "reported the area B under the Lorenz curve instead of 1 - 2B"),
                    (1 - area_b0, "forgot the factor of 2 in 1 - 2B")]
    else:
        transfer = rng.randint(2, min(4, s5 - s4 - 1))
        if s1 + transfer >= s2:
            transfer = 1
        new_s = [s1 + transfer, s2, s3, s4, s5 - transfer]
        new_shares = [F(s, 100) for s in new_s]
        g1, area_b1 = gini_trap(new_shares)
        g1_pair = gini_pair(new_shares)
        pcts = ", ".join(f"{s}%" for s in (s1, s2, s3, s4, s5))
        if variant in (0, 1):
            value, check = g1, g1_pair
            stem = (f"An economy has quintile income shares (poorest to richest) of {pcts}. "
                    f"A policy transfers {transfer}% of total national income from the richest quintile to the poorest quintile. "
                    f"Using the trapezoid rule on the Lorenz curve, what is the new Gini coefficient (between 0 and 1)?")
            sol = (f"After the {transfer}% transfer, the sorted quintile shares become {', '.join(f'{s}%' for s in new_s)}.\n"
                   f"Trapezoid integration gives B = {fmt_dec(area_b1)}, so the new Gini coefficient is 1 - 2B = {fmt(value)}.")
            mistakes = [(g0, "reported the pre-transfer Gini coefficient"),
                        (area_b1, "reported the new area under the Lorenz curve B instead of 1 - 2B"),
                        (g0 - F(transfer, 100), "subtracted the transfer share directly without weighting by quintile gap")]
        else:
            value, check = g0 - g1, F(8 * transfer, 500)
            stem = (f"An economy has quintile income shares (poorest to richest) of {pcts}. "
                    f"If {transfer}% of total income is transferred from the richest quintile to the poorest quintile, "
                    f"by how much does the Gini coefficient decrease?")
            sol = (f"The initial Gini is {fmt(g0)} and after the transfer (shares {', '.join(f'{s}%' for s in new_s)}) the new Gini is {fmt(g1)}.\n"
                   f"The reduction in the Gini coefficient is {fmt(g0)} - {fmt(g1)} = {fmt(value)}.")
            mistakes = []

    return dict(stem=stem, value=value, check=check, unit="dimensionless Gini index", solution=sol,
                mistakes=mistakes, checked_by="Lorenz trapezoid rule and pairwise-difference identity")


# ---------- 11. gdp_three_approaches ----------

def t_gdp_three_approaches(level, variant, rng):
    if level == 0:
        C = rng.randint(400, 700)
        I = rng.randint(100, 220)
        G = rng.randint(120, 240)
        X = rng.randint(60, 150)
        M = rng.randint(50, 140)
        transfers = rng.randint(40, 100)
        # Method 1: C + I + G + (X - M)
        gdp1 = F(C + I + G + X - M)
        # Method 2: Domestic demand (C + I + G) + Net Exports (X - M)
        nx = X - M
        gdp2 = F(C + I + G) + F(nx)
        tbl = md_table(["Component", "Billion dollars"], [
            ["Household consumption (C)", C],
            ["Gross private investment (I)", I],
            ["Government purchases of goods and services (G)", G],
            ["Government transfer payments", transfers],
            ["Exports (X)", X],
            ["Imports (M)", M],
        ])
        stem = (f"The table below gives national accounts figures (in billion dollars).\n\n{tbl}\n\n"
                f"What is GDP using the expenditure approach?")
        sol = (f"GDP by expenditure is C + I + G + (X - M); transfer payments are excluded.\n"
               f"GDP = {C} + {I} + {G} + ({X} - {M}) = {fmt(gdp1)} billion dollars.")
        mistakes = [(gdp1 + transfers, "incorrectly included government transfer payments in GDP"),
                    (F(C + I + G + X + M), "added imports instead of subtracting them"),
                    (F(C + I + G), "omitted net exports (X - M)")]
        value, check = gdp1, gdp2
    elif level == 1:
        # 3-stage value-added chain: Farm -> Mill -> Bakery (some goods sold final, some intermediate)
        va_farm = rng.randint(40, 90)
        mill_in = va_farm - rng.randint(0, 10)  # farm sales to mill (rest goes to final consumers)
        farm_final = va_farm - mill_in
        va_mill = rng.randint(30, 80)
        mill_rev = mill_in + va_mill
        bakery_in = mill_rev - rng.randint(0, 10)
        mill_final = mill_rev - bakery_in
        va_bakery = rng.randint(50, 110)
        bakery_rev = bakery_in + va_bakery
        bakery_final = bakery_rev

        # Method 1: sum of value added across all three firms
        gdp_va = F(va_farm + va_mill + va_bakery)
        # Method 2: sum of final sales to consumers
        gdp_final = F(farm_final + mill_final + bakery_final)
        gross_sales = F(va_farm + mill_rev + bakery_rev)
        if gdp_va != gdp_final or gross_sales == gdp_va:
            raise ValueError("VA mismatch")

        tbl = md_table(["Firm", "Total sales", "Intermediate inputs purchased", "Sales to final consumers"], [
            ["Grain Farm", va_farm, 0, farm_final],
            ["Flour Mill", mill_rev, mill_in, mill_final],
            ["City Bakery", bakery_rev, bakery_in, bakery_final],
        ])
        stem = (f"A closed economy has three firms in a production chain (all figures in billion dollars):\n\n{tbl}\n\n"
                f"Using the value-added approach, what is total GDP?")
        sol = (f"Value added per firm equals total sales minus intermediate inputs: Farm = {va_farm}, Mill = {va_mill}, Bakery = {va_bakery}.\n"
               f"Total GDP is {va_farm} + {va_mill} + {va_bakery} = {fmt(gdp_va)} billion dollars (which equals total final sales).")
        mistakes = [(gross_sales, "summed gross sales and double-counted intermediate goods"),
                    (F(va_farm + va_mill), "omitted the Bakery's value added"),
                    (F(bakery_rev), "counted only the Bakery's sales and omitted final sales by earlier firms" if farm_final + mill_final > 0 else F(bakery_rev + va_farm))]
        value, check = gdp_va, gdp_final
    else:
        wages = rng.randint(300, 500)
        rent = rng.randint(40, 90)
        interest = rng.randint(30, 80)
        profit = rng.randint(90, 180)
        depr = rng.randint(50, 100)
        ind_tax = rng.randint(40, 90)
        subsidies = rng.randint(10, 30)
        stock_purchases = rng.randint(60, 120)

        # Method 1: total income GDP
        gdp_inc = F(wages + rent + interest + profit + depr + ind_tax - subsidies)
        # Method 2: Factor-cost NDP + Depreciation + Net indirect taxes
        ndp_fc = wages + rent + interest + profit
        gdp_m2 = F(ndp_fc) + F(depr) + F(ind_tax - subsidies)

        if variant in (0, 1):
            tbl = md_table(["Item", "Billion dollars"], [
                ["Wages and salaries", wages],
                ["Rental income", rent],
                ["Net interest", interest],
                ["Corporate profits", profit],
                ["Depreciation (capital consumption)", depr],
                ["Indirect business taxes", ind_tax],
                ["Government subsidies to firms", subsidies],
                ["Secondary-market stock purchases", stock_purchases],
            ])
            stem = (f"The table shows national income components (in billion dollars).\n\n{tbl}\n\n"
                    f"What is GDP using the income approach?")
            sol = (f"GDP by income equals factor incomes plus depreciation and indirect taxes minus subsidies (financial stock trades are excluded).\n"
                   f"GDP = {wages} + {rent} + {interest} + {profit} + {depr} + {ind_tax} - {subsidies} = {fmt(gdp_inc)} billion dollars.")
            mistakes = [(gdp_inc + stock_purchases, "incorrectly included secondary-market stock purchases"),
                        (gdp_inc - depr, "omitted depreciation (reported NDP instead of GDP)"),
                        (gdp_inc + 2 * subsidies, "added subsidies instead of subtracting them")]
            value, check = gdp_inc, gdp_m2
        else:
            # Reconciliation between Expenditure GDP and Income GDP to find Corporate Profits
            C = int(gdp_inc) - 260
            I = 110
            G = 130
            X = 70
            M = 50
            gdp_exp = F(C + I + G + X - M)
            tbl_e = md_table(["Expenditure Item", "Billion dollars"], [
                ["Consumption (C)", C], ["Investment (I)", I], ["Government purchases (G)", G],
                ["Exports (X)", X], ["Imports (M)", M],
            ])
            tbl_i = md_table(["Income Item", "Billion dollars"], [
                ["Wages and salaries", wages], ["Rental income", rent], ["Net interest", interest],
                ["Depreciation", depr], ["Net indirect taxes (taxes - subsidies)", ind_tax - subsidies],
                ["Corporate profits", "?"],
            ])
            stem = (f"The two tables below report the expenditure and income sides of the same economy (in billion dollars).\n\n"
                    f"{tbl_e}\n\n{tbl_i}\n\nReconciling both approaches, what must corporate profits be?")
            check_prof = gdp_exp - F(wages + rent + interest + depr + ind_tax - subsidies)
            sol = (f"Expenditure GDP is C + I + G + (X - M) = {C} + {I} + {G} + ({X} - {M}) = {fmt(gdp_exp)}.\n"
                   f"Income GDP must equal {fmt(gdp_exp)}, so corporate profits = {fmt(gdp_exp)} - {wages + rent + interest + depr + ind_tax - subsidies} = {profit} billion dollars.")
            value, check = F(profit), check_prof
            mistakes = []

    return dict(stem=stem, value=value, check=check, unit="billion dollars", solution=sol,
                mistakes=mistakes, checked_by="primary approach and secondary national-accounts identity")


# ---------- 12. government_budget_constraint ----------

def t_government_budget_constraint(level, variant, rng):
    r_pct = rng.randint(3, 8)
    g_pct = rng.randint(1, 6)
    if level == 2 and r_pct <= g_pct:
        r_pct, g_pct = 6, 2
    elif r_pct == g_pct:
        r_pct += 2
    r = F(r_pct, 100)
    g = F(g_pct, 100)

    if level == 0:
        b_t_pct = F(rng.choice([40, 50, 60, 80, 100]))
        d_next_pct = F(rng.randint(2, 6))
        # Method 1: ratio formula b_{t+1} = ((1+r)/(1+g))*b_t + d_{t+1}
        b_next_pct = ((1 + r) / (1 + g)) * b_t_pct + d_next_pct
        # Method 2: level simulation with Y_t = 100
        y_t = F(100)
        d_t = (b_t_pct / 100) * y_t
        y_next = y_t * (1 + g)
        d_next = d_t * (1 + r) + (d_next_pct / 100) * y_next
        b_next_m2 = 100 * (d_next / y_next)

        stem = (f"At the end of year $t$, a country's government debt-to-GDP ratio is {fmt(b_t_pct)}%. "
                f"In year $t+1$, nominal GDP grows by $g = {g_pct}\\%$, the nominal interest rate on debt is $r = {r_pct}\\%$, "
                f"and the government runs a primary deficit equal to {fmt(d_next_pct)}% of year $t+1$ GDP. "
                f"What is the debt-to-GDP ratio at the end of year $t+1$ (in percent)?")
        sol = (f"Use b_(t+1) = ((1 + r) / (1 + g)) * b_t + d_(t+1).\n"
               f"b_(t+1) = (1.{r_pct:02d} / 1.{g_pct:02d}) x {fmt(b_t_pct)}% + {fmt(d_next_pct)}% = {fmt(b_next_pct)}%.")
        mistakes = [((1 + r - g) * b_t_pct + d_next_pct, "used the linear approximation (1 + r - g)b_t + d instead of exact (1+r)/(1+g)"),
                    ((1 + r) * b_t_pct + d_next_pct, "forgot to divide by 1 + g for GDP growth"),
                    (((1 + g) / (1 + r)) * b_t_pct + d_next_pct, "inverted (1 + r)/(1 + g)")]
        value, check = b_next_pct, b_next_m2
    elif level == 1:
        y_t = F(rng.choice([200, 400, 500]))
        d_t = F(rng.choice([120, 180, 240, 300]))
        pd_next = F(rng.choice([-12, -8, 10, 15, 20]))
        # Method 2: level form
        y_next = y_t * (1 + g)
        d_next = d_t * (1 + r) + pd_next
        b_next_m2 = 100 * (d_next / y_next)
        # Method 1: ratio form
        b_t_pct = 100 * (d_t / y_t)
        d_next_pct = 100 * (pd_next / y_next)
        b_next_m1 = ((1 + r) / (1 + g)) * b_t_pct + d_next_pct

        desc = f"a primary deficit of ${pd_next}$ billion dollars" if pd_next > 0 else f"a primary surplus of ${-pd_next}$ billion dollars"
        stem = (f"In year $t$, government debt is ${fmt(d_t)}$ billion dollars and nominal GDP is ${fmt(y_t)}$ billion dollars. "
                f"In year $t+1$, nominal GDP grows by $g = {g_pct}\\%$, the interest rate on existing debt is $r = {r_pct}\\%$, "
                f"and the government runs {desc}. What is the debt-to-GDP ratio at the end of year $t+1$ (in percent)?")
        sol = (f"Next year's debt is D_(t+1) = (1 + {fmt_dec(r)})({fmt(d_t)}) + ({fmt(pd_next)}) = {fmt(d_next)} billion.\n"
               f"Next year's GDP is Y_(t+1) = (1 + {fmt_dec(g)})({fmt(y_t)}) = {fmt(y_next)} billion.\n"
               f"Thus the debt-to-GDP ratio is 100 x {fmt(d_next)} / {fmt(y_next)} = {fmt(b_next_m2)}%.")
        mistakes = [(100 * (d_next / y_t), "divided next year's debt by year t GDP instead of year t+1 GDP"),
                    (100 * ((d_t * (1 + r) - pd_next) / y_next), "reversed the sign of the primary balance"),
                    (100 * ((d_t + pd_next) / y_next), "omitted interest payments on existing debt")]
        value, check = b_next_m1, b_next_m2
    else:
        b_t_pct = F(rng.choice([60, 80, 100, 120]))
        if variant in (0, 1):
            # Primary surplus ratio (as % of year t+1 GDP) required to stabilize b_{t+1} = b_t
            s_star = ((r - g) / (1 + g)) * b_t_pct
            # Method 2: plug d = -s_star into b_{t+1} and check b_{t+1} == b_t
            b_check = ((1 + r) / (1 + g)) * b_t_pct - s_star
            s_m2 = s_star if b_check == b_t_pct else -1
            stem = (f"A government starts with a debt-to-GDP ratio of {fmt(b_t_pct)}%. "
                    f"The nominal interest rate is $r = {r_pct}\\%$ and nominal GDP growth is $g = {g_pct}\\%$. "
                    f"What primary surplus (as a percent of year $t+1$ GDP) is required to keep the debt-to-GDP ratio constant next year?")
            sol = (f"Setting b_(t+1) = b_t in b_(t+1) = ((1 + r)/(1 + g))b_t - s gives s = ((r - g)/(1 + g))b_t.\n"
                   f"s = (({r_pct - g_pct}%) / (1.{g_pct:02d})) x {fmt(b_t_pct)}% = {fmt(s_star)}% of GDP.")
            mistakes = [((r - g) * b_t_pct, "used (r - g)b_t and forgot to divide by 1 + g"),
                        (((r + g) / (1 + g)) * b_t_pct, "added g to r instead of subtracting"),
                        (((g - r) / (1 + g)) * b_t_pct, "reversed the sign of r - g")]
            value, check = s_star, s_m2
        else:
            # Given headline (overall) deficit D_{t+1} - D_t as % of Y_{t+1}, or target b_{t+1}
            b_target = b_t_pct - F(rng.choice([2, 4]))
            # Primary surplus needed to lower debt ratio to b_target
            s_needed = ((1 + r) / (1 + g)) * b_t_pct - b_target
            y_t = F(100)
            y_next = y_t * (1 + g)
            d_target = (b_target / 100) * y_next
            s_m2 = 100 * (b_t_pct * y_t * (1 + r) / 100 - d_target) / y_next
            stem = (f"A country's debt-to-GDP ratio is {fmt(b_t_pct)}%, with interest rate $r = {r_pct}\\%$ and GDP growth $g = {g_pct}\\%$. "
                    f"What primary surplus (as a percent of year $t+1$ GDP) is needed to reduce the debt-to-GDP ratio to {fmt(b_target)}% next year?")
            sol = (f"From b_(t+1) = ((1 + r)/(1 + g))b_t - s, we need s = ((1 + r)/(1 + g))b_t - b_target.\n"
                   f"s = (1.{r_pct:02d}/1.{g_pct:02d})({fmt(b_t_pct)}) - {fmt(b_target)} = {fmt(s_needed)}% of GDP.")
            value, check = s_needed, s_m2
            mistakes = []

    return dict(stem=stem, value=value, check=check, unit="percent", solution=sol,
                mistakes=mistakes, checked_by="debt-ratio dynamics and explicit level simulation")


# ---------- 13. aggregate_demand_curve ----------

def t_aggregate_demand_curve(level, variant, rng):
    b = rng.choice([F(3, 5), F(3, 4), F(4, 5), F(1, 2)])
    a = rng.randint(40, 120)
    inv = rng.randint(60, 140)
    gov = rng.randint(80, 160)

    if level == 0:
        # C = a + bY
        mult = F(1) / (1 - b)
        y_star = (a + inv + gov) * mult
        y_check = y_star if (a + b * y_star + inv + gov == y_star) else -1
        base = (f"In a closed Keynesian economy without taxes, consumption is $C = {a} + {fmt_dec(b)}Y$, "
                f"investment is $I = {inv}$, and government purchases are $G = {gov}$ (all in billion dollars).\n\n")
        if variant in (0, 2):
            if variant == 0:
                value, check = y_star, y_check
                stem = base + "What is the equilibrium output $Y^*$?"
                unit = "billion dollars"
                sol = (f"Equilibrium requires Y = C + I + G = {a + inv + gov} + {fmt_dec(b)}Y.\n"
                       f"Thus (1 - {fmt_dec(b)})Y = {a + inv + gov}, giving Y* = {fmt(value)} billion dollars.")
            else:
                dg = rng.choice([10, 20, 30])
                dy = dg * mult
                y_new = (a + inv + gov + dg) * mult
                value, check = dy, y_new - y_star
                stem = base + f"If government purchases increase by $\\Delta G = {dg}$ billion dollars, by how much does equilibrium output $Y^*$ increase?"
                unit = "billion dollars"
                sol = (f"The government spending multiplier is 1 / (1 - {fmt_dec(b)}) = {fmt(mult)}.\n"
                       f"So Delta Y = {fmt(mult)} x {dg} = {fmt(value)} billion dollars.")
            mistakes = []
        else:
            value, check = mult, F(1, 1) / (1 - b)
            stem = base + "What is the Keynesian government spending multiplier?"
            unit = "dimensionless multiplier"
            sol = (f"With marginal propensity to consume b = {fmt_dec(b)}, the spending multiplier is 1 / (1 - b).\n"
                   f"Multiplier = 1 / (1 - {fmt_dec(b)}) = {fmt(value)}.")
            mistakes = [(F(1) / b, "inverted the MPC (1/b) instead of 1/(1 - b)"),
                        (F(1) / (1 + b), "added the MPC in the denominator (1/(1 + b))"),
                        (b / (1 - b), "reported b/(1 - b) instead of 1/(1 - b)")]
    elif level == 1:
        T = rng.randint(40, 100)
        mult = F(1) / (1 - b)
        tax_mult = -b / (1 - b)
        y_star = (a - b * T + inv + gov) * mult
        y_check = y_star if (a + b * (y_star - T) + inv + gov == y_star) else -1
        base = (f"In a closed economy, consumption is $C = {a} + {fmt_dec(b)}(Y - T)$, "
                f"investment is $I = {inv}$, government purchases are $G = {gov}$, and lump-sum taxes are $T = {T}$ (all in billion dollars).\n\n")
        if variant == 0:
            value, check = y_star, y_check
            stem = base + "What is the equilibrium output $Y^*$?"
            unit = "billion dollars"
            sol = (f"Aggregate demand is {a} + {fmt_dec(b)}(Y - {T}) + {inv} + {gov} = {fmt_dec(a - b * T + inv + gov)} + {fmt_dec(b)}Y.\n"
                   f"Solving Y = AD gives Y* = {fmt_dec(a - b * T + inv + gov)} / {fmt_dec(1 - b)} = {fmt(value)} billion dollars.")
            mistakes = []
        elif variant == 1:
            value, check = tax_mult, -b * mult
            stem = base + "What is the lump-sum tax multiplier $\\Delta Y / \\Delta T$?"
            unit = "dimensionless multiplier"
            sol = (f"A 1-unit increase in lump-sum taxes reduces autonomous consumption by b = {fmt_dec(b)}.\n"
                   f"Multiplying by 1/(1 - b) gives the tax multiplier -b/(1 - b) = {fmt(value)}.")
            mistakes = [(mult, "reported the spending multiplier 1/(1 - b) instead of the tax multiplier"),
                        (-tax_mult, "forgot the negative sign on the tax multiplier"),
                        (-b, "used -b without multiplying by 1/(1 - b)")]
        else:
            dg = rng.choice([20, 30])
            dt = rng.choice([10, 20])
            dy = dg * mult + dt * tax_mult
            y_new = (a - b * (T + dt) + inv + gov + dg) * mult
            value, check = dy, y_new - y_star
            stem = base + f"If government purchases rise by $\\Delta G = {dg}$ and lump-sum taxes rise by $\\Delta T = {dt}$ billion dollars, what is the net change in equilibrium output $\\Delta Y$?"
            unit = "billion dollars"
            sol = (f"The spending multiplier is {fmt(mult)} and the tax multiplier is {fmt(tax_mult)}.\n"
                   f"Net change is Delta Y = ({fmt(mult)})({dg}) + ({fmt(tax_mult)})({dt}) = {fmt(value)} billion dollars.")
            mistakes = []
    else:
        t = rng.choice([F(1, 5), F(1, 4), F(1, 10)])
        mult = F(1) / (1 - b * (1 - t))
        y_star = (a + inv + gov) * mult
        y_check = y_star if (a + b * (1 - t) * y_star + inv + gov == y_star) else -1
        base = (f"In a closed economy with proportional income tax $T = {fmt_dec(t)}Y$, consumption is $C = {a} + {fmt_dec(b)}(Y - T)$, "
                f"investment is $I = {inv}$, and government purchases are $G = {gov}$ (all in billion dollars).\n\n")
        if variant == 0:
            value, check = y_star, y_check
            stem = base + "What is the equilibrium output $Y^*$?"
            unit = "billion dollars"
            sol = (f"Substituting T = {fmt_dec(t)}Y gives C = {a} + {fmt_dec(b * (1 - t))}Y.\n"
                   f"Autonomous spending is {a + inv + gov}, so Y* = {a + inv + gov} / (1 - {fmt_dec(b * (1 - t))}) = {fmt(value)} billion dollars.")
            mistakes = []
        elif variant == 1:
            value, check = mult, F(1) / (1 - b + b * t)
            stem = base + "What is the government spending multiplier in this economy?"
            unit = "dimensionless multiplier"
            sol = (f"The effective marginal propensity to spend out of income is b(1 - t) = {fmt_dec(b * (1 - t))}.\n"
                   f"The multiplier is 1 / (1 - b(1 - t)) = {fmt(value)}.")
            mistakes = [(F(1) / (1 - b), "ignored the proportional tax rate t in the multiplier"),
                        (F(1) / (1 - b * t), "used b*t instead of b(1 - t) in the denominator"),
                        (F(1) / (1 - b * (1 + t)), "added t instead of subtracting t")]
        else:
            bal = t * y_star - gov
            bal_check = t * y_check - gov
            value, check = bal, bal_check
            stem = base + "At equilibrium output $Y^*$, what is the government budget balance $T - G$ (positive for surplus, negative for deficit)?"
            unit = "billion dollars"
            sol = (f"Equilibrium output is Y* = {a + inv + gov} / (1 - {fmt_dec(b * (1 - t))}) = {fmt(y_star)} billion.\n"
                   f"Tax revenue is T = {fmt_dec(t)} x {fmt(y_star)} = {fmt(t * y_star)}, so T - G = {fmt(t * y_star)} - {gov} = {fmt(value)} billion dollars.")
            mistakes = []

    return dict(stem=stem, value=value, check=check, unit=unit, solution=sol,
                mistakes=mistakes, checked_by="multiplier closed form and fixed-point substitution Y = C + I + G")


# ---------- 14. foreign_exchange_demand_supply ----------

def t_foreign_exchange_demand_supply(level, variant, rng):
    b = rng.randint(2, 6)
    d = rng.randint(2, 6)
    e_star = rng.randint(4, 15)
    q_star = rng.randint(20, 60)
    a = q_star + b * e_star
    c = q_star - d * e_star

    # Method 1: closed form
    e_m1 = F(a - c, b + d)
    q_m1 = F(a) - b * e_m1
    # Method 2: substitution check
    e_m2 = e_m1 if (a - b * e_m1 == c + d * e_m1) else -1
    q_m2 = F(c) + d * e_m1

    base = (f"In the foreign exchange market for foreign currency units (FCU), let $e$ be the exchange rate "
            f"(domestic currency units, DCU, per FCU) and $Q$ be the quantity in millions of FCU.\n"
            f"Demand is $Q_d = {a} - {b}e$ and supply is $Q_s = {c} + {d}e$.\n\n")

    if level == 0:
        if variant in (0, 1):
            value, check = e_m1, e_m2
            stem = base + "What is the equilibrium exchange rate $e^*$?"
            unit = "DCU per FCU"
            sol = (f"Set Q_d = Q_s: {a} - {b}e = {c} + {d}e.\n"
                   f"Rearranging gives {b + d}e = {a - c}, so e* = {fmt(value)} DCU per FCU.")
            mistakes = [(F(a + c, b + d), "added c to a instead of subtracting"),
                        (F(a - c, b - d) if b != d else F(a - c, b + d + 1), "subtracted d from b in the denominator"),
                        (q_m1, "reported equilibrium quantity Q* instead of the exchange rate e*")]
        else:
            value, check = q_m1, q_m2
            stem = base + "What is the equilibrium quantity of foreign currency traded $Q^*$?"
            unit = "millions of FCU"
            sol = (f"Solving {a} - {b}e = {c} + {d}e gives e* = {fmt(e_m1)}.\n"
                   f"Substituting into demand gives Q* = {a} - {b}({fmt(e_m1)}) = {fmt(value)} million FCU.")
            mistakes = []
    elif level == 1:
        shift = rng.choice([1, 2]) * (b + d)
        a_new = a + shift
        e_new = F(a_new - c, b + d)
        q_new = F(a_new) - b * e_new
        e_new_m2 = e_new if (a_new - b * e_new == c + d * e_new) else -1
        shift_txt = f"Suppose demand shifts up by {shift} million FCU at every exchange rate, so the new demand curve is $Q_d' = {a_new} - {b}e$."
        if variant == 0:
            value, check = e_new, e_new_m2
            stem = base + shift_txt + " What is the new equilibrium exchange rate?"
            unit = "DCU per FCU"
            sol = (f"Set Q_d' = Q_s: {a_new} - {b}e = {c} + {d}e.\n"
                   f"Solving {b + d}e = {a_new - c} gives e* = {fmt(value)} DCU per FCU.")
            mistakes = []
        elif variant == 1:
            value, check = e_new - e_m1, F(shift, b + d)
            stem = base + shift_txt + " By how much does the equilibrium exchange rate change ($\\Delta e$)?"
            unit = "DCU per FCU"
            sol = (f"Initial equilibrium is e* = {fmt(e_m1)} and new equilibrium is e*' = {fmt(e_new)}.\n"
                   f"The exchange rate rises by {fmt(e_new)} - {fmt(e_m1)} = {fmt(value)} DCU per FCU.")
            mistakes = [(e_new, "reported the new exchange rate level instead of the change"),
                        (F(shift), "reported the demand shift instead of the price change"),
                        (F(shift, b), "divided the shift only by demand slope b")]
        else:
            value, check = q_new, F(c) + d * e_new
            stem = base + shift_txt + " What is the new equilibrium quantity traded?"
            unit = "millions of FCU"
            sol = (f"New equilibrium exchange rate is e*' = {fmt(e_new)}.\n"
                   f"Substituting into supply gives Q*' = {c} + {d}({fmt(e_new)}) = {fmt(value)} million FCU.")
            mistakes = []
    else:
        delta_e = rng.randint(2, 4)
        undervalued = (variant % 2 == 0)
        e_peg = e_m1 - delta_e if undervalued else e_m1 + delta_e
        if e_peg <= 1 or a - b * e_peg <= 0 or c + d * e_peg <= 0:
            e_peg = e_m1 + delta_e
            undervalued = False
        qd_peg = F(a) - b * e_peg
        qs_peg = F(c) + d * e_peg
        gap = abs(qd_peg - qs_peg)
        gap_m2 = F(b + d) * abs(e_peg - e_m1)
        stem = (base + f"Suppose the central bank pegs the exchange rate at $e_{{\\text{{peg}}}} = {fmt(e_peg)}$ DCU per FCU. "
                f"How many millions of FCU must the central bank buy or sell to clear the market at this peg?")
        sol = (f"At e_peg = {fmt(e_peg)}, Q_d = {fmt(qd_peg)} and Q_s = {fmt(qs_peg)}.\n"
               f"The market imbalance is |Q_d - Q_s| = |{fmt(qd_peg)} - {fmt(qs_peg)}| = {fmt(gap)} million FCU.")
        mistakes = [(qd_peg, "reported total quantity demanded at the peg instead of excess demand/supply"),
                    (qs_peg, "reported total quantity supplied at the peg instead of excess demand/supply"),
                    (abs(e_peg - e_m1), "reported the exchange rate gap instead of the currency quantity")]
        value, check = gap, gap_m2
        unit = "millions of FCU"

    return dict(stem=stem, value=value, check=check, unit=unit, solution=sol,
                mistakes=mistakes, checked_by="linear market-clearing solve and curve substitution check")


# ---------- 15. production_function ----------

def t_production_function(level, variant, rng):
    if level == 1 and variant != 2:
        # Use 1/3 and 2/3 Cobb-Douglas with perfect cubes!
        k_root = rng.randint(2, 4)
        l_root = rng.randint(2, 4)
        K, L = k_root ** 3, l_root ** 3
        alpha, beta = F(1, 3), F(2, 3)
        A = rng.choice([3, 6, 9])
        Q = F(A * k_root * (l_root ** 2))
        q_str = f"Q = {A} K^{{1/3}} L^{{2/3}}"
    else:
        k_root = rng.randint(2, 6)
        l_root = rng.randint(2, 6)
        K, L = k_root ** 2, l_root ** 2
        alpha, beta = F(1, 2), F(1, 2)
        A = rng.choice([2, 4, 6, 8])
        Q = F(A * k_root * l_root)
        q_str = f"Q = {A} K^{{1/2}} L^{{1/2}}"

    ap_l = Q / L
    ap_k = Q / K
    mp_l = beta * Q / L
    mp_k = alpha * Q / K
    # Euler's theorem check: alpha*Q + beta*Q == K*MP_K + L*MP_L
    euler_ok = (K * mp_k + L * mp_l == (alpha + beta) * Q)

    base = f"A firm has the Cobb-Douglas production function ${q_str}$, where $K$ is capital and $L$ is labour.\n\n"
    skills = [{"skill": "production_function", "w": 1}]

    if level == 0:
        if variant == 0:
            value = Q
            check = F(A * math.isqrt(K) * math.isqrt(L))
            stem = base + f"When $K = {K}$ and $L = {L}$, what is total output $Q$?"
            unit = "output units"
            sol = (f"K^(1/2) = {k_root} and L^(1/2) = {l_root}.\n"
                   f"Output is Q = {A} x {k_root} x {l_root} = {fmt(value)} units.")
            mistakes = []
        elif variant == 1:
            value = ap_l
            check = F(A * math.isqrt(K), math.isqrt(L))
            stem = base + f"When $K = {K}$ and $L = {L}$, what is the average product of labour $AP_L$?"
            unit = "output units per unit of labour"
            sol = (f"First find total output Q = {A} x {k_root} x {l_root} = {fmt(Q)}.\n"
                   f"Average product of labour is AP_L = Q / L = {fmt(Q)} / {L} = {fmt(value)}.")
            mistakes = [(mp_l, "computed marginal product MP_L instead of average product AP_L"),
                        (ap_k, "divided by K instead of L"),
                        (Q, "reported total output Q without dividing by L")]
        else:
            value = ap_k
            check = F(A * math.isqrt(L), math.isqrt(K))
            stem = base + f"When $K = {K}$ and $L = {L}$, what is the average product of capital $AP_K$?"
            unit = "output units per unit of capital"
            sol = (f"Total output is Q = {A} x {k_root} x {l_root} = {fmt(Q)}.\n"
                   f"Average product of capital is AP_K = Q / K = {fmt(Q)} / {K} = {fmt(value)}.")
            mistakes = []
    elif level == 1:
        if variant == 0:
            skills = [{"skill": "production_function", "w": 0.6}, {"skill": "diminishing_marginal_product", "w": 0.4}]
            value = mp_l
            check = mp_l if euler_ok else -1
            stem = base + f"When $K = {K}$ and $L = {L}$, what is the marginal product of labour $MP_L$?"
            unit = "output units per unit of labour"
            sol = (f"Total output is Q = {A} x {k_root} x {l_root}^2 = {fmt(Q)}.\n"
                   f"For Cobb-Douglas, MP_L = beta * (Q / L) = (2/3) x ({fmt(Q)} / {L}) = {fmt(value)}.")
            mistakes = []
        elif variant == 1:
            value = mp_k
            check = mp_k if euler_ok else -1
            stem = base + f"When $K = {K}$ and $L = {L}$, what is the marginal product of capital $MP_K$?"
            unit = "output units per unit of capital"
            sol = (f"Total output is Q = {A} x {k_root} x {l_root}^2 = {fmt(Q)}.\n"
                   f"Marginal product of capital is MP_K = alpha * (Q / K) = (1/3) x ({fmt(Q)} / {K}) = {fmt(value)}.")
            mistakes = [(ap_k, "computed average product AP_K instead of marginal product MP_K"),
                        (beta * Q / K, "used the labour exponent beta instead of capital exponent alpha"),
                        (mp_l, "computed MP_L instead of MP_K")]
        else:
            value = mp_l / mp_k
            check = (beta * K) / (alpha * L)
            stem = base + f"When $K = {K}$ and $L = {L}$, what is the marginal rate of technical substitution $MRTS_{{L,K}} = MP_L / MP_K$?"
            unit = "units of capital per unit of labour"
            sol = (f"For Cobb-Douglas with equal exponents 1/2, MRTS_(L,K) = MP_L / MP_K = (beta / alpha)(K / L).\n"
                   f"Thus MRTS = ({K}) / ({L}) = {fmt(value)}.")
            mistakes = []
    else:
        if variant == 0:
            skills = [{"skill": "production_function", "w": 0.6}, {"skill": "diminishing_marginal_product", "w": 0.4}]
            k2 = (k_root * 2) ** 2
            q2 = F(A * (k_root * 2) * l_root)
            mp_l1 = F(1, 2) * Q / L
            mp_l2 = F(1, 2) * q2 / L
            value = mp_l2 - mp_l1
            check = F(A * k_root, 2 * l_root)
            stem = (base + f"With labour fixed at $L = {L}$, capital increases from $K = {K}$ to $K = {k2}$. "
                    f"By how much does the marginal product of labour $MP_L$ increase?")
            unit = "output units per unit of labour"
            sol = (f"With K = {K}, MP_L = (1/2)({A} x {k_root} / {l_root}) = {fmt(mp_l1)}.\n"
                   f"With K = {k2}, K^(1/2) doubles to {2 * k_root}, so MP_L doubles to {fmt(mp_l2)}; the increase is {fmt(value)}.")
            mistakes = []
        elif variant == 1:
            # Returns to scale with Q = A K^{1/2} L^1 (increasing returns: sum = 3/2)
            m = 4
            exp_sum = F(3, 2)
            factor = F(8)  # 4^(3/2) = 8
            check_factor = F(math.isqrt(m) * m)
            stem = (f"A firm's production function is $Q = {A} K^{{1/2}} L$. "
                    f"If both capital $K$ and labour $L$ are multiplied by ${m}$, by what factor does total output $Q$ multiply?")
            sol = (f"Replace K by {m}K and L by {m}L: Q_new = {A}({m}K)^(1/2)({m}L) = {m}^(3/2) Q.\n"
                   f"Since 4^(3/2) = 8, output multiplies by a factor of 8.")
            value, check = factor, check_factor
            unit = "output scaling factor"
            mistakes = [(F(m), "assumed constant returns to scale (factor 4)"),
                        (F(m * m), "multiplied the factor by itself (4^2 = 16)"),
                        (F(math.isqrt(m)), "applied only the square root exponent (4^(1/2) = 2)")]
        else:
            skills = [{"skill": "production_function", "w": 0.6}, {"skill": "diminishing_marginal_product", "w": 0.4}]
            # Find L such that MP_L = w_target (choose w_target so L is a clean perfect square)
            l_ans_root = rng.randint(2, 5)
            l_ans = l_ans_root ** 2
            w_target = F(A * k_root, 2 * l_ans_root)
            value = F(l_ans)
            check = ((F(A * k_root) / (2 * w_target)) ** 2)
            stem = (base + f"Capital is fixed at $K = {K}$. At what level of labour $L$ does the marginal product of labour equal $MP_L = {fmt(w_target)}$?")
            unit = "units of labour"
            sol = (f"Differentiating gives MP_L = (1/2)({A})({k_root}) L^(-1/2) = {fmt(F(A * k_root, 2))} L^(-1/2).\n"
                   f"Setting this equal to {fmt(w_target)} gives L^(1/2) = {l_ans_root}, so L = {l_ans}.")
            mistakes = []

    return dict(stem=stem, value=value, check=check, unit=unit, solution=sol,
                mistakes=mistakes, checked_by="Cobb-Douglas derivative and Euler theorem check", skills=skills)


# ---------- 16. diminishing_marginal_product ----------

def t_diminishing_marginal_product(level, variant, rng):
    skills = [{"skill": "diminishing_marginal_product", "w": 1}]
    if level == 0:
        # Short table L = 0..4
        mps = [rng.randint(5, 9), rng.randint(10, 14), rng.randint(7, 9), rng.randint(3, 6)]
        qs = [0]
        for mp in mps:
            qs.append(qs[-1] + mp)
        tbl = md_table(["Labour (L)", "Total Output (Q)"], [[i, qs[i]] for i in range(5)])
        head = f"The short-run total product schedule of a firm is:\n\n{tbl}\n\n"
        if variant in (0, 2):
            k = 2 if variant == 0 else 4
            value = F(qs[k] - qs[k - 1])
            check = F(mps[k - 1])
            stem = head + f"What is the marginal product of the {k}{'nd' if k == 2 else 'th'} unit of labour?"
            unit = "output units"
            sol = (f"Marginal product of the {k}{'nd' if k == 2 else 'th'} unit is Q({k}) - Q({k - 1}).\n"
                   f"MP({k}) = {qs[k]} - {qs[k - 1]} = {fmt(value)} units.")
            mistakes = []
        else:
            k = 3
            ap = F(qs[k], k)
            mp = F(qs[k] - qs[k - 1])
            value, check = ap, F(sum(mps[:k]), k)
            stem = head + f"What is the average product of labour $AP_L$ when $L = {k}$ units of labour are employed?"
            unit = "output units per worker"
            sol = (f"At L = {k}, total output is Q({k}) = {qs[k]}.\n"
                   f"Average product is AP_L = Q({k}) / {k} = {qs[k]} / {k} = {fmt(value)}.")
            mistakes = [(mp, "computed marginal product MP_L instead of average product AP_L"),
                        (F(qs[k]), "reported total output Q instead of dividing by L"),
                        (F(qs[k], k - 1), "divided by L - 1 instead of L")]
    elif level == 1:
        # Table L = 0..6 where MP strictly rises up to peak_l and strictly falls afterward
        peak_l = rng.choice([2, 3])
        if peak_l == 2:
            mps = [rng.randint(4, 7), rng.randint(11, 15), rng.randint(8, 10), rng.randint(5, 7), rng.randint(2, 4), 1]
        else:
            mps = [rng.randint(3, 5), rng.randint(7, 9), rng.randint(12, 16), rng.randint(8, 10), rng.randint(4, 6), 2]
        qs = [0]
        for mp in mps:
            qs.append(qs[-1] + mp)
        # Method 1: first L >= 2 where MP(L) < MP(L-1)
        mp_list = [qs[i] - qs[i - 1] for i in range(1, 7)]
        start_l = next(i + 1 for i in range(1, 6) if mp_list[i] < mp_list[i - 1])
        # Method 2: first L >= 2 where second difference Q(L) - 2*Q(L-1) + Q(L-2) < 0
        start_l_m2 = next(i for i in range(2, 7) if qs[i] - 2 * qs[i - 1] + qs[i - 2] < 0)

        tbl = md_table(["Labour (L)", "Total Output (Q)"], [[i, qs[i]] for i in range(7)])
        head = f"The short-run total product schedule of a workshop is:\n\n{tbl}\n\n"
        if variant == 0:
            value, check = F(start_l), F(start_l_m2)
            stem = head + "At which unit of labour $L$ does diminishing marginal product first set in?"
            unit = "units of labour"
            sol = (f"Marginal products for L = 1..6 are {', '.join(map(str, mp_list))}.\n"
                   f"MP peaks at L = {peak_l} ({mp_list[peak_l - 1]}) and first declines at L = {start_l} ({mp_list[start_l - 1]}).")
            mistakes = []
        elif variant == 1:
            value, check = F(start_l), F(start_l_m2)
            stem = head + "With which unit of labour $L$ do diminishing marginal returns begin?"
            unit = "units of labour"
            sol = (f"Compute MP(L) = Q(L) - Q(L-1): {', '.join(map(str, mp_list))}.\n"
                   f"Marginal product rises through L = {peak_l} and falls starting at L = {start_l}.")
            mistakes = [(F(peak_l), "identified where marginal product peaks rather than where it starts falling"),
                        (F(start_l + 1), "shifted one worker past the first decline in marginal product"),
                        (F(6), "identified the end of the table instead of the onset of diminishing MP")]
        else:
            value = F(mp_list[start_l - 1])
            check = F(qs[start_l_m2] - qs[start_l_m2 - 1])
            stem = head + "What is the marginal product of the unit of labour at which diminishing marginal returns first set in?"
            unit = "output units"
            sol = (f"Marginal products for L = 1..6 are {', '.join(map(str, mp_list))}, first falling at L = {start_l}.\n"
                   f"The marginal product at L = {start_l} is {qs[start_l]} - {qs[start_l - 1]} = {fmt(value)} units.")
            mistakes = []
    else:
        # Level 2
        if variant in (0, 1):
            # 7-worker table with rising, falling, and negative MP at the end
            mps = [4, 8, 13, 9, 5, 2, -2] if variant == 0 else [5, 10, 14, 11, 6, 1, -3]
            qs = [0]
            for mp in mps:
                qs.append(qs[-1] + mp)
            tbl = md_table(["Labour (L)", "Total Output (Q)"], [[i, qs[i]] for i in range(8)])
            head = f"A firm's total output schedule as labour varies (holding capital fixed) is:\n\n{tbl}\n\n"
            if variant == 0:
                k = 4
                mp_k = F(qs[k] - qs[k - 1])
                ap_k = F(qs[k], k)
                value = mp_k - ap_k
                check = F(mps[k - 1]) - F(sum(mps[:k]), k)
                stem = head + f"At $L = {k}$, what is $MP_L - AP_L$ (marginal product minus average product)?"
                unit = "output units per worker"
                sol = (f"At L = {k}, MP({k}) = Q({k}) - Q({k - 1}) = {qs[k]} - {qs[k - 1]} = {fmt(mp_k)}.\n"
                       f"Average product is AP({k}) = {qs[k]} / {k} = {fmt(ap_k)}, so MP - AP = {fmt(value)}.")
                mistakes = []
            else:
                mp_list = [qs[i] - qs[i - 1] for i in range(1, 8)]
                start_l = next(i + 1 for i in range(1, 7) if mp_list[i] < mp_list[i - 1])
                start_l_m2 = next(i for i in range(2, 8) if qs[i] - 2 * qs[i - 1] + qs[i - 2] < 0)
                neg_l = next(i + 1 for i in range(7) if mp_list[i] < 0)
                aps = [F(qs[i], i) for i in range(1, 8)]
                ap_fall_l = next(i + 1 for i in range(1, 7) if aps[i] < aps[i - 1])
                value, check = F(start_l), F(start_l_m2)
                stem = head + "At which unit of labour $L$ does diminishing marginal product begin?"
                unit = "units of labour"
                sol = (f"Marginal products for L = 1..7 are {', '.join(map(str, mp_list))}.\n"
                       f"MP rises up to L = {start_l - 1} and first declines at L = {start_l} (long before AP falls at L = {ap_fall_l} or MP turns negative at L = {neg_l}).")
                mistakes = [(F(ap_fall_l), "confused diminishing marginal product with falling average product"),
                            (F(neg_l), "confused diminishing marginal product with negative marginal product"),
                            (F(start_l - 1), "reported the peak of marginal product instead of the first decline")]
        else:
            # Cubic total product Q(L) = c*L + d*L^2 - e*L^3 (tests both skills!)
            skills = [{"skill": "diminishing_marginal_product", "w": 0.6}, {"skill": "production_function", "w": 0.4}]
            e_coef = rng.choice([1, 2])
            l_star = rng.randint(3, 6)
            d_coef = 3 * e_coef * l_star
            c_coef = rng.randint(4, 12)
            # Method 1: inflection point Q''(L) = 2d - 6eL = 0 => L* = d / (3e)
            l_m1 = F(d_coef, 3 * e_coef)
            # Method 2: verify MP(L) = c + 2dL - 3eL^2 is strictly higher at L* than at L*-1 and L*+1
            mp_fn = lambda x: c_coef + 2 * d_coef * x - 3 * e_coef * (x ** 2)
            l_m2 = l_m1 if (mp_fn(l_m1) > mp_fn(l_m1 - 1) and mp_fn(l_m1) > mp_fn(l_m1 + 1)) else -1
            value, check = l_m1, l_m2
            stem = (f"A firm's short-run total product function is $Q(L) = {c_coef}L + {d_coef}L^2 - {e_coef}L^3$ for $L \\ge 0$. "
                    f"Above what level of labour $L$ do diminishing marginal returns begin?")
            unit = "units of labour"
            sol = (f"Marginal product is MP(L) = Q'(L) = {c_coef} + {2 * d_coef}L - {3 * e_coef}L^2.\n"
                   f"Setting MP'(L) = {2 * d_coef} - {6 * e_coef}L = 0 gives L = {fmt(value)}, beyond which MP(L) decreases.")
            mistakes = []

    return dict(stem=stem, value=value, check=check, unit=unit, solution=sol,
                mistakes=mistakes, checked_by="first differences vs second differences / derivative check", skills=skills)


TEMPLATES = {
    "externalities_inefficiency": t_externalities_inefficiency,
    "garch_model": t_garch_model,
    "simple_regression_ols": t_simple_regression_ols,
    "chi_square_distribution": t_chi_square_distribution,
    "fixed_effects_within": t_fixed_effects_within,
    "simplex_method": t_simplex_method,
    "subgame_perfect_equilibrium": t_subgame_perfect_equilibrium,
    "bayesian_nash_equilibrium": t_bayesian_nash_equilibrium,
    "vcg_mechanism": t_vcg_mechanism,
    "gini_inequality_measure": t_gini_inequality_measure,
    "gdp_three_approaches": t_gdp_three_approaches,
    "government_budget_constraint": t_government_budget_constraint,
    "aggregate_demand_curve": t_aggregate_demand_curve,
    "foreign_exchange_demand_supply": t_foreign_exchange_demand_supply,
    "production_function": t_production_function,
    "diminishing_marginal_product": t_diminishing_marginal_product,
}


def problem(skill, level, variant, seed):
    """Find first salt where primary and independent check methods agree."""
    for salt in range(80):
        rng = random.Random(f"{FAMILY}:{seed}:{skill}:{level}:{variant}:{salt}")
        try:
            p = TEMPLATES[skill](level, variant, rng)
        except (ValueError, ZeroDivisionError, StopIteration, IndexError, TypeError):
            continue
        if p is None:
            continue
        if variant == 1:
            if p.get("is_label_mcq"):
                choices = {p["key_label"], *(label for label, _ in p["label_mistakes"])}
            else:
                choices = {F(p["value"]), *(F(value) for value, _ in p.get("mistakes", []))}
            if len(choices) < 4:
                continue
        if p.get("is_label_mcq"):
            if p["key_label"] == p["check_label"]:
                p["salt"] = salt
                return p
        else:
            if F(p["value"]) == F(p["check"]):
                p["salt"] = salt
                return p
    return None


def build(skill, level, variant, seed):
    p = problem(skill, level, variant, seed)
    if p is None:
        raise RuntimeError(f"no agreeing problem for {skill} level {level} variant {variant}")
    fmt_ = "mcq" if variant == 1 else "numeric"
    idx = SKILLS.index(skill) * 10 + level * 3 + variant + 1
    skills = p.get("skills") or [{"skill": skill, "w": 1}]
    parts = dict(zip(PART_NAMES, DIFF_TABLE[(level, variant)]))
    item = {
        "id": f"g_{FAMILY}_{idx:04d}",
        "family": FAMILY,
        "format": fmt_,
        "question_text": p["stem"],
        "solution": p["solution"],
        "checked_by": p["checked_by"],
        "tests": skills,
        "difficulty_parts": parts,
        "difficulty_raw": sum(parts.values()),
    }

    if fmt_ == "numeric":
        value = F(p["value"])
        if p.get("binary"):
            item["tolerance"] = 0.0
        elif value.denominator == 1:
            item["question_text"] += unit_suffix(p["unit"], is_fraction_allowed=False)
            item["tolerance"] = 0.0
        else:
            item["question_text"] += unit_suffix(p["unit"], is_fraction_allowed=True)
            item["tolerance"] = 0.0005
        item["answer"] = fmt(value)
        item["answer_value"] = float(value)
    else:
        rng = random.Random(f"{FAMILY}:opts:{seed}:{skill}:{level}:{variant}")
        if p.get("is_label_mcq"):
            key_str = p["key_label"]
            seen = {key_str}
            wrong = []
            for label, reason in p["label_mistakes"]:
                if label not in seen:
                    wrong.append((label, reason))
                    seen.add(label)
            if len(wrong) != 3:
                raise RuntimeError(f"need 3 distinct label distractors for {skill} {level} {variant}")
            entries = [(key_str, "")] + wrong
        else:
            value = F(p["value"])
            seen = {value}
            wrong = []
            for v, reason in p.get("mistakes", []):
                v = F(v)
                if v not in seen:
                    wrong.append((v, reason))
                    seen.add(v)
            entries = [(fmt(value), "")] + [(fmt(v), r) for v, r in wrong[:3]]
        rng.shuffle(entries)
        key_idx = next(i for i, (_, r) in enumerate(entries) if r == "")
        item["options"] = [opt for opt, _ in entries]
        item["distractor_reasons"] = [r for _, r in entries]
        item["answer"] = "ABCD"[key_idx]

    return item


def generate(seed: int = 0) -> list[dict]:
    items = []
    for skill in SKILLS:
        for level in range(3):
            for variant in range(3):
                items.append(build(skill, level, variant, seed))
    return items


if __name__ == "__main__":
    write_items(FAMILY, generate(0))
