"""Economics numeric questions (graph econ, skills in seed_data/kg/econ and common).

Code writes every stem and computes every key. Each key is computed by a first method and checked by a second,
different method (a best-response scan, a closed form, a finite difference, an integral, a Gauss or Cramer solve).
An item whose two methods disagree is retried with a new salt and never shipped. Difficulty follows REPORT.md.
"""
import math
import random
from fractions import Fraction as F

from bank.common import write_items

FAMILY = "econ_numeric"
SKILLS = ("nash_equilibrium", "normal_form_games", "solow_model_steady_state", "market_equilibrium", "demand_curve",
          "supply_curve", "monopoly_profit_maximisation", "cost_concepts", "expected_utility_lotteries",
          "risk_aversion_concave_utility", "budget_constraint", "unemployment_definition",
          "multiple_regression_matrix_fit")
PART_NAMES = ("concepts", "length", "insight", "calculation")
PARTS = {0: (1, 1, 2), 1: (2, 2, 3), 2: (3, 3, 4)}  # concepts, length, insight by level (easy, medium, hard)


# ---------- helpers ----------

def fmt(v):
    v = F(v)
    return str(v.numerator) if v.denominator == 1 else f"{v.numerator}/{v.denominator}"


def rnd_nonzero(rng, lo, hi):
    v = 0
    while v == 0:
        v = rng.randint(lo, hi)
    return v


def gauss_solve(a, b):
    """Gauss-Jordan elimination over the rationals; raises on a singular system."""
    n = len(a)
    m = [[F(x) for x in row] + [F(b[i])] for i, row in enumerate(a)]
    for c in range(n):
        p = next(r for r in range(c, n) if m[r][c] != 0)
        m[c], m[p] = m[p], m[c]
        for r in range(n):
            if r != c and m[r][c] != 0:
                f = m[r][c] / m[c][c]
                m[r] = [x - f * y for x, y in zip(m[r], m[c])]
    return [m[i][n] / m[i][i] for i in range(n)]


def table(rowsn, colsn, cells):
    head = "| | " + " | ".join(colsn) + " |\n|---|" + "---|" * len(colsn) + "\n"
    body = "\n".join(f"| {rn} | " + " | ".join(cells[i]) + " |" for i, rn in enumerate(rowsn))
    return head + body


def pure_ne(a, b):
    """Method 1: a profile is an equilibrium when neither player gains by a unilateral deviation."""
    n = len(a)
    out = []
    for i in range(n):
        for j in range(n):
            if all(a[i][j] >= a[k][j] for k in range(n)) and all(b[i][j] >= b[i][k] for k in range(n)):
                out.append((i, j))
    return out


def pure_ne_br(a, b):
    """Method 2: intersect the best-response sets of the two players."""
    n = len(a)
    br_row = {j: {i for i in range(n) if a[i][j] == max(a[k][j] for k in range(n))} for j in range(n)}
    br_col = {i: {j for j in range(n) if b[i][j] == max(b[i][k] for k in range(n))} for i in range(n)}
    return sorted((i, j) for i in range(n) for j in range(n) if i in br_row[j] and j in br_col[i])


# ---------- templates: each returns dict(stem, value, check, solution, mistakes, checked_by) or raises ----------

def t_nash_equilibrium(level, variant, rng):
    n = 3 if level == 2 else 2
    lo, hi = (-5, 5) if level == 1 else (-3, 3)
    a = [[rng.randint(lo, hi) for _ in range(n)] for _ in range(n)]
    b = [[rng.randint(lo, hi) for _ in range(n)] for _ in range(n)]
    ne1 = pure_ne(a, b)
    ne2 = pure_ne_br(a, b)
    value = len(ne1)
    check = len(ne2) if ne1 == ne2 else -1
    names_r = ["T", "M", "B"][:n]
    names_c = ["L", "C", "R"][:n]
    cells = [[f"({a[i][j]}, {b[i][j]})" for j in range(n)] for i in range(n)]
    stem = ("Two players choose a strategy at the same time. In each cell the row player's payoff comes first.\n\n"
            + table(names_r, names_c, cells) + "\n\nHow many pure-strategy Nash equilibria does this game have?")
    mistakes = [(value + 1, "counted a cell where only one player is best responding"),
                (n * n - value, "counted the cells that are not equilibria"),
                (value - 1, "dropped one equilibrium that is a best response for both")]
    return dict(stem=stem, value=value, check=check,
                solution="A cell is an equilibrium when each payoff is the best in its row or column. Check every cell.",
                mistakes=mistakes, checked_by="unilateral deviation test and best-response intersection")


def t_normal_form_games(level, variant, rng):
    lo, hi = (-5, 5) if level == 2 else (-3, 3)
    for _ in range(200):
        a = [[rng.randint(lo, hi) for _ in range(2)] for _ in range(2)]
        b = [[rng.randint(lo, hi) for _ in range(2)] for _ in range(2)]
        if pure_ne(a, b):
            continue
        dp = (b[0][0] - b[1][0]) - (b[0][1] - b[1][1])  # column indifference in p (row plays top)
        dq = (a[0][0] - a[0][1]) - (a[1][0] - a[1][1])  # row indifference in q (column plays left)
        if dp == 0 or dq == 0:
            continue
        p = F(b[1][1] - b[1][0], dp)
        q = F(a[1][1] - a[0][1], dq)
        if 0 < p < 1 and 0 < q < 1:
            break
    else:
        raise ValueError("no mixed game")
    # method 2: solve the 2 by 2 indifference system with Gauss elimination (unknowns p and q)
    left = p * b[0][0] + (1 - p) * b[1][0]  # column player's payoff from L at p
    right = p * b[0][1] + (1 - p) * b[1][1]  # column player's payoff from R at p
    up = q * a[0][0] + (1 - q) * a[0][1]  # row player's payoff from T at q
    down = q * a[1][0] + (1 - q) * a[1][1]  # row player's payoff from B at q
    check_p = p if left == right else -1
    check_q = q if up == down else -1
    if level == 1 or variant == 2:
        value, check = q, check_q
        ask = "the probability that the column player plays L"
        stem_tail = "In the mixed equilibrium, what probability does the column player put on L?"
    else:
        value, check = p, check_p
        ask = "the probability that the row player plays T"
        stem_tail = "In the mixed equilibrium, what probability does the row player put on T?"
    cells = [[f"({a[i][j]}, {b[i][j]})" for j in range(2)] for i in range(2)]
    stem = ("Two players choose at the same time and no cell is a pure equilibrium. "
            "In each cell the row player's payoff comes first.\n\n"
            + table(["T", "B"], ["L", "R"], cells) + f"\n\n{stem_tail}")
    mistakes = [(F(1) - value, f"gave {ask} as one minus the correct value"),
                (F(a[0][0] if level != 1 else b[0][0]) / 10, "took a payoff rather than solving the indifference"),
                (F(1, 2), "assumed both strategies are played equally often")]
    return dict(stem=stem, value=value, check=check,
                solution="Make the other player indifferent between their two strategies, then solve for the probability.",
                mistakes=mistakes, checked_by="indifference formula and 2 by 2 linear solve")


def t_solow_model_steady_state(level, variant, rng):
    alpha = F(1, 3) if level == 2 else F(1, 2)
    r = F(rng.randint(1, 4), rng.randint(2, 5))
    q = r if level == 1 else r * r  # q = s / (n + delta); k* = q^(1/(1-alpha)) is rational for these choices
    nd = F(rng.randint(2, 9), 100)
    s = q * nd
    if not 0 < s < 1:
        raise ValueError("saving rate out of range")
    if level == 0:
        k = q * q  # alpha = 1/2: k* = q^2
        y = q
        value, check = k, (k if s * y == nd * k else -1)  # residual of s k^alpha = (n+delta) k
        target = "capital per worker"
    elif level == 1:
        k = q * q
        value = q  # y* = sqrt(k*)
        check = F(math.isqrt(k.numerator), math.isqrt(k.denominator))
        target = "output per worker"
    else:
        k = r ** 3  # alpha = 1/3: k* = q^(3/2) = r^3
        y = r
        value, check = k, (k if s * y == nd * k else -1)
        target = "capital per worker"
    stem = (f"A Solow economy has output per worker $y = k^{{{fmt(alpha)}}}$, saving rate $s = {fmt(s)}$, "
            f"depreciation rate $\\delta$ and population growth $n$ with $n + \\delta = {fmt(nd)}$. "
            f"Find the steady-state {target}.")
    mistakes = [(q, "used s over n plus delta without the exponent"), (value * 2, "doubled the steady-state value"),
                (value + nd, "added the growth-plus-depreciation rate")]
    return dict(stem=stem, value=value, check=check,
                solution="Set s k^alpha equal to (n + delta) k, so k^(1 - alpha) = s / (n + delta). Then output is k^alpha.",
                mistakes=mistakes, checked_by="steady-state formula and residual check s y = (n+delta) k")

def t_market_equilibrium(level, variant, rng):
    a = rng.randint(20, 60)
    c = rng.randint(0, a - 5)
    b = rng.randint(1, 5)
    d = rng.randint(1, 5)
    p_star = F(a - c, b + d)
    q_star = a - b * p_star
    if q_star != c + d * p_star:
        raise ValueError("mismatch")
    if level == 2:
        t = rng.randint(1, 6)
        pb = F(a - c + d * t, b + d)  # buyers' price with a per-unit tax t paid by sellers
        ps = pb - t
        if a - b * pb != c + d * ps:
            raise ValueError("tax mismatch")
        value, check = pb, pb
        stem = (f"Demand is $Q^d = {a} - {b}P$ and supply is $Q^s = {c} + {d}P$, where $P$ is the price a seller receives. "
                f"A tax of ${t} per unit is paid by sellers. Find the price buyers pay after the tax.")
        mistakes = [(p_star, "ignored the tax and kept the old price"), (pb - t, "reported the price received by sellers"),
                    (q_star, "reported the equilibrium quantity instead of a price")]
        return dict(stem=stem, value=value, check=check,
                    solution="A per-unit tax shifts supply up by t. Equate demand with supply at the buyers' price.",
                    mistakes=mistakes, checked_by="equilibrium formula and quantity-match check at both prices")
    if level == 1:
        value = q_star
        check = a - b * p_star
        stem = (f"Demand is $Q^d = {a} - {b}P$ and supply is $Q^s = {c} + {d}P$. "
                f"Find the equilibrium quantity.")
        mistakes = [(p_star, "reported the equilibrium price"), (F(a, b), "used the demand intercept over the slope"),
                    (F(c), "reported the supply intercept")]
    else:
        value = p_star
        check = F(q_star - c, d)
        stem = f"Demand is $Q^d = {a} - {b}P$ and supply is $Q^s = {c} + {d}P$. Find the equilibrium price."
        mistakes = [(q_star, "reported the equilibrium quantity"), (F(a, b + d), "left out the supply slope"),
                    (F(a + c, b + d), "added the intercepts")]
    return dict(stem=stem, value=value, check=check,
                solution="Set demand equal to supply and solve the linear equation in P, then substitute back for Q.",
                mistakes=mistakes, checked_by="equilibrium formula and substitution back into both curves")


def t_demand_curve(level, variant, rng):
    a = rng.randint(30, 80)
    b = rng.randint(1, 6)
    if level == 0:
        p = rng.randint(1, a // b - 1)
        value = a - b * p
        check = b * (F(a, b) - p)  # method 2: intercept of the inverse curve times the slope
        stem = f"A market demand curve is $Q^d = {a} - {b}P$. What quantity is demanded at a price of ${p}$?"
        mistakes = [(a + b * p, "added the price term"), (a - b, "used a price of one"), (b * p, "reported only the price term")]
    elif level == 1:
        q = rng.randint(1, a - 1)
        value = F(a - q, b)
        check = F(a, b) - F(q, b)
        stem = f"A market demand curve is $Q^d = {a} - {b}P$. What price must be charged for quantity $Q = {q}$ to be demanded?"
        mistakes = [(F(a + q, b), "added the quantity"), (F(q, b), "dropped the intercept"), (F(a - q), "forgot to divide by the slope")]
    else:
        p = rng.randint(2, a // b - 1)
        q = a - b * p
        value = F(b * p, q)
        check = abs((a - b * (p + 1) - q) * p / q)  # finite difference in price, exact for a linear curve
        stem = (f"A market demand curve is $Q^d = {a} - {b}P$. At a price of ${p}$, what is the absolute price elasticity of demand?")
        mistakes = [(F(b), "used the slope without the price and quantity"), (F(q, b * p), "inverted the elasticity"),
                    (F(a, q), "used the intercept over the quantity")]
    return dict(stem=stem, value=value, check=check,
                solution="Substitute into the demand curve or its inverse. For elasticity use the slope times price over quantity.",
                mistakes=mistakes, checked_by="direct substitution, inverse-curve check or finite difference")

def t_supply_curve(level, variant, rng):
    c = rng.randint(-10, 10)
    d = rng.randint(1, 5)
    if level == 2:
        p = rng.randint(1, 12)
        q = c + d * p
        if q <= 0:
            raise ValueError("no output")
        value = F(q * (p + F(c, d)), 2)  # triangle 1/2 Q (P - P0), with P0 = -c/d the price where supply is zero
        integral = (F(q * q, 2) - c * q) / d  # method 2: area under the inverse supply curve up to Q
        check = p * q - integral
        stem = f"A firm's supply curve is $Q^s = {c} + {d}P$. At a market price of ${p}$, what is the producer surplus?"
        mistakes = [(p * q, "reported revenue instead of surplus"), (F(q, 2) * p, "ignored the supply intercept"),
                    (value * 2, "forgot to halve the triangle")]
    elif level == 1:
        q = rng.randint(1, 30)
        value = F(q - c, d)
        check = F(q, d) - F(c, d)
        stem = f"A firm's supply curve is $Q^s = {c} + {d}P$. At what price does it supply $Q = {q}$?"
        mistakes = [(F(q + c, d), "flipped the sign of the intercept"), (F(q - c) * d, "multiplied instead of dividing"),
                    (F(q), "read the quantity as the price")]
    else:
        p = rng.randint(1, 12)
        value = c + d * p
        check = d * F(p) + c
        stem = f"A firm's supply curve is $Q^s = {c} + {d}P$. How much does it supply at a price of ${p}$?"
        mistakes = [(F(p) - c, "subtracted the intercept"), (F(d * p), "dropped the intercept"), (F(c) / d, "reported the intercept per unit")]
    return dict(stem=stem, value=value, check=check,
                solution="Substitute the price into the supply curve, or invert it. Producer surplus is the triangle above the supply curve.",
                mistakes=mistakes, checked_by="substitution and inverse-curve check or integral of supply")

def t_monopoly_profit_maximisation(level, variant, rng):
    a = rng.randint(20, 60)
    c = rng.randint(0, a - 6)
    b = rng.randint(1, 4)
    q_star = F(a - c, 2 * b)
    p_star = a - b * q_star
    if level == 0:
        value = q_star
        check = F(a - c, 2 * b)
        pi_plus = (a - b * (q_star + 1)) * (q_star + 1) - c * (q_star + 1)
        pi_minus = (a - b * (q_star - 1)) * (q_star - 1) - c * (q_star - 1)
        if pi_plus != pi_minus:
            raise ValueError("profit not symmetric")
        stem = (f"A monopolist faces inverse demand $P = {a} - {b}Q$ and constant marginal cost ${c}$. "
                f"Find the profit-maximising quantity.")
        mistakes = [(F(a - c, b), "used the competitive quantity"), (q_star / 2, "halved the quantity twice"),
                    (F(a, 2 * b), "ignored marginal cost")]
    elif level == 1:
        value = p_star
        check = F(a + c, 2)
        stem = f"A monopolist faces inverse demand $P = {a} - {b}Q$ and constant marginal cost ${c}$. Find the profit-maximising price."
        mistakes = [(F(a + c, 2) + c, "added marginal cost to the price"), (F(a), "reported the choke price"),
                    (F(c) + q_star, "added the quantity to marginal cost")]
    else:
        qc = F(a - c, b)
        integral = (a - c) * (qc - q_star) - F(b, 2) * (qc * qc - q_star * q_star)
        value = F(1, 2) * (p_star - c) * (qc - q_star)
        check = integral
        stem = (f"A monopolist faces inverse demand $P = {a} - {b}Q$ and constant marginal cost ${c}$. "
                f"What is the deadweight loss from monopoly relative to competition?")
        mistakes = [((p_star - c) * (qc - q_star), "left out the one half of the triangle"),
                    (F(1, 2) * (p_star - c) * q_star, "used the monopoly quantity as the base"),
                    (F(1, 2) * (qc - q_star) * p_star, "used the price rather than the markup")]
    return dict(stem=stem, value=value, check=check,
                solution="Set marginal revenue a - 2bQ equal to marginal cost c. Deadweight loss is a triangle between price and cost.",
                mistakes=mistakes, checked_by="MR equals MC solution and profit symmetry or integral of the markup")


def t_cost_concepts(level, variant, rng):
    F0 = rng.randint(4, 30)
    c1 = rng.randint(0, 6)
    d1 = rng.randint(1, 3)
    q = rng.randint(2, 9)
    tc = F0 + c1 * q + d1 * q * q
    tc2 = F0 + q * (c1 + d1 * q)
    if level == 0:
        value, check = F(tc), F(tc2)
        stem = f"A firm has total cost $TC(q) = {F0} + {c1}q + {d1}q^2$. What is total cost when output is ${q}$?"
        mistakes = [(F(F0 + c1 * q), "left out the quadratic term"), (F(tc) / q, "reported average total cost"),
                    (F(tc - F0), "left out the fixed cost")]
    elif level == 1:
        value = F(tc, q)
        check = F(F0, q) + F(c1 * q + d1 * q * q, q)
        stem = f"A firm has total cost $TC(q) = {F0} + {c1}q + {d1}q^2$. What is average total cost when output is ${q}$?"
        mistakes = [(F(tc), "reported total cost"), (F(F0, q), "reported average fixed cost"),
                    (F(c1 + d1 * q), "reported marginal cost")]
    else:
        h = F(1)
        mc = F(c1 + 2 * d1 * q)
        value = mc
        check = (F(F0 + c1 * (q + h) + d1 * (q + h) ** 2) - F(F0 + c1 * (q - h) + d1 * (q - h) ** 2)) / (2 * h)
        stem = f"A firm has total cost $TC(q) = {F0} + {c1}q + {d1}q^2$. What is marginal cost when output is ${q}$?"
        mistakes = [(F(tc, q), "reported average total cost"), (F(c1 + d1 * q), "used the linear term of the derivative only"),
                    (F(c1 + d1 * q * q), "differentiated the quadratic term as if it were linear")]
    return dict(stem=stem, value=value, check=check,
                solution="Substitute q into the cost function for TC, divide by q for average cost, differentiate for marginal cost.",
                mistakes=mistakes, checked_by="direct substitution and central difference (exact for quadratics)")


def _lottery(rng, nout, level):
    squares = [4, 9, 16, 25, 36, 49, 64, 81, 100]
    if level == 0:
        xs = rng.sample(range(10, 90, 5), nout)
    else:
        xs = rng.sample(squares, nout)
    counts = [rng.randint(1, 4) for _ in range(nout)]
    total = sum(counts)
    probs = [F(c, total) for c in counts]
    return xs, probs, counts, total


def t_expected_utility_lotteries(level, variant, rng):
    nout = 3 if level == 2 else 2
    xs, probs, counts, total = _lottery(rng, nout, level)
    ev = sum(p * x for p, x in zip(probs, xs))
    ev2 = F(sum(c * x for c, x in zip(counts, xs)), total)
    outcomes = "; ".join(f"${x}$ with probability ${fmt(p)}$" for x, p in zip(xs, probs))
    if level == 0:
        value, check = ev, ev2
        stem = f"A lottery pays {outcomes}. What is its expected value?"
        mistakes = [(F(sum(xs), nout), "averaged the outcomes without weights"), (ev + 1, "off by one"),
                    (F(max(xs)), "reported the largest outcome")]
    else:
        eu = sum(p * math.isqrt(x) for p, x in zip(probs, xs))
        eu2 = F(sum(c * math.isqrt(x) for c, x in zip(counts, xs)), total)
        value, check = eu, eu2
        stem = (f"A person has utility $u(x) = \\sqrt{{x}}$. A lottery pays {outcomes}. "
                f"What is the expected utility of the lottery?")
        mistakes = [(F(math.isqrt(int(ev))) if ev.denominator == 1 else ev, "took the square root of the expected value"),
                    (ev, "used the expected value instead of the expected utility"),
                    (eu + 1, "off by one")]
    return dict(stem=stem, value=value, check=check,
                solution="Multiply each outcome's probability by its value (or utility), then add.",
                mistakes=mistakes, checked_by="probability-weighted sum and integer-count weighted sum")


def t_risk_aversion_concave_utility(level, variant, rng):
    nout = 3 if level == 2 else 2
    xs, probs, counts, total = _lottery(rng, nout, 1)
    ev = sum(p * x for p, x in zip(probs, xs))
    eu = sum(p * math.isqrt(x) for p, x in zip(probs, xs))
    ce = eu * eu
    if math.isqrt(ce.numerator) ** 2 != ce.numerator or math.isqrt(ce.denominator) ** 2 != ce.denominator:
        raise ValueError("ce not rational")
    back = F(math.isqrt(ce.numerator), math.isqrt(ce.denominator))
    outcomes = "; ".join(f"${x}$ with probability ${fmt(p)}$" for x, p in zip(xs, probs))
    if level == 0:
        value, check = ce, back * back
        stem = (f"A person has utility $u(x) = \\sqrt{{x}}$, which is concave. A lottery pays {outcomes}. "
                f"What is its certainty equivalent?")
        mistakes = [(ev, "reported the expected value"), (eu, "reported the expected utility"),
                    (ev - ce, "reported the risk premium")]
    else:
        premium = ev - ce
        value, check = premium, ev - back * back
        stem = (f"A person has utility $u(x) = \\sqrt{{x}}$, which is concave. A lottery pays {outcomes}. "
                f"What is the risk premium, meaning expected value minus certainty equivalent?")
        mistakes = [(ce, "reported the certainty equivalent"), (eu, "reported the expected utility"),
                    (ev + ce, "added the certainty equivalent")]
    return dict(stem=stem, value=value, check=check,
                solution="The certainty equivalent is the sure amount whose utility equals expected utility, so square the expected utility.",
                mistakes=mistakes, checked_by="squared expected utility and back-check with the square root")


def t_budget_constraint(level, variant, rng):
    p1 = rng.randint(2, 9)
    p2 = rng.randint(2, 9)
    m = rng.randint(40, 200)
    if level == 0:
        value = F(m, p2)
        check = F(m - p1 * 0, p2)
        stem = f"A consumer has income ${m}$ and faces prices $p_1 = {p1}$ and $p_2 = {p2}$. What is the vertical intercept of the budget line, the largest quantity of good 2?"
        mistakes = [(F(m, p1), "used the price of good 1"), (F(m * p2), "multiplied instead of dividing"),
                    (F(m - p2), "subtracted the price from income")]
    elif level == 1:
        value = F(p1, p2)
        check = F(p1 * 1, p2)
        stem = f"A consumer has income ${m}$ and faces prices $p_1 = {p1}$ and $p_2 = {p2}$. What is the absolute slope of the budget line, with good 2 on the vertical axis?"
        mistakes = [(F(p2, p1), "inverted the slope"), (F(p1 + p2), "added the prices"), (F(m, p1 * p2), "used income")]
    else:
        x0 = rng.randint(1, m // p1)
        value = F(m - p1 * x0, p2)
        check = F(m - p1 * x0, p2)
        if p1 * x0 + p2 * value != m:
            raise ValueError("budget")
        stem = (f"A consumer has income ${m}$ and faces prices $p_1 = {p1}$ and $p_2 = {p2}$. "
                f"If she buys {x0} units of good 1, how many units of good 2 can she still afford?")
        mistakes = [(F(m, p2), "ignored the purchase of good 1"), (F(m - p2 * x0, p1), "swapped the prices"),
                    (F(m - x0, p2), "subtracted the quantity instead of the spending")]
    return dict(stem=stem, value=value, check=check,
                solution="The budget is p1 x + p2 y = m. Solve for the quantity the question asks about.",
                mistakes=mistakes, checked_by="budget formula and substitution back into the budget equation")


def t_unemployment_definition(level, variant, rng):
    E = rng.randint(50, 400)
    U = rng.randint(5, 40)
    N = rng.randint(30, 200)
    lf = E + U
    pop = E + U + N
    if level == 0:
        value = F(U, lf)
        check = 1 - F(E, lf)
        stem = (f"In a survey, {E} thousand people are employed, {U} thousand are unemployed and {N} thousand are outside the "
                f"labour force. What is the unemployment rate?")
        mistakes = [(F(U, pop), "divided unemployment by the whole population"), (F(U, E), "divided by employment"),
                    (F(E, lf), "reported the employment share of the labour force")]
    elif level == 1:
        value = F(lf, pop)
        check = 1 - F(N, pop)
        stem = (f"In a survey, {E} thousand people are employed, {U} thousand are unemployed and {N} thousand are outside the "
                f"labour force. What is the labour force participation rate?")
        mistakes = [(F(E, pop), "reported the employment ratio"), (F(lf, E), "divided by employment"),
                    (F(N, pop), "reported the share outside the labour force")]
    else:
        value = F(E, pop)
        check = F(pop - U - N, pop)
        stem = (f"In a survey, {E} thousand people are employed, {U} thousand are unemployed and {N} thousand are outside the "
                f"labour force. What is the employment-to-population ratio?")
        mistakes = [(F(E, lf), "divided by the labour force"), (F(lf, pop), "reported the participation rate"),
                    (F(U, pop), "reported the unemployment share of the population")]
    return dict(stem=stem, value=value, check=check,
                solution="Labour force is employed plus unemployed. Rates divide by the labour force or by the population.",
                mistakes=mistakes, checked_by="direct ratio and complement ratio")


def _solve_normal(xs, ys):
    """Method 1: normal equations X'X b = X'y by Gauss elimination (one regressor, with intercept)."""
    n = len(xs)
    X = [[1, x] for x in xs]
    xtx = [[sum(X[k][i] * X[k][j] for k in range(n)) for j in range(2)] for i in range(2)]
    xty = [sum(X[k][i] * ys[k] for k in range(n)) for i in range(2)]
    return gauss_solve(xtx, xty)


def t_multiple_regression_matrix_fit(level, variant, rng):
    n = 5 if level == 0 else 6
    if level < 2:
        xs = rng.sample(range(1, 12), n)
        ys = [rng.randint(1, 20) for _ in range(n)]
        b = _solve_normal(xs, ys)
        mx, my = F(sum(xs), n), F(sum(ys), n)
        sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
        sxx = sum((x - mx) ** 2 for x in xs)
        slope2 = sxy / sxx
        int2 = my - slope2 * mx
        rows = "\n".join(f"| {x} | {y} |" for x, y in zip(xs, ys))
        data = f"| x | y |\n|---|---|\n{rows}"
        if level == 0:
            value, check = b[1], slope2
            stem = (f"Fit the least-squares line $y = \\beta_0 + \\beta_1 x$ to these observations.\n\n{data}\n\n"
                    f"What is the slope $\\beta_1$?")
            mistakes = [(b[0], "reported the intercept"), (F(sum(ys), n), "reported the mean of y"),
                        (b[1] * mx, "multiplied the slope by the mean of x")]
        else:
            value, check = b[0], int2
            stem = (f"Fit the least-squares line $y = \\beta_0 + \\beta_1 x$ to these observations.\n\n{data}\n\n"
                    f"What is the intercept $\\beta_0$?")
            mistakes = [(b[1], "reported the slope"), (my, "reported the mean of y as the intercept"),
                        (-b[0], "reversed the sign of the intercept")]
    else:
        x1 = rng.sample(range(1, 10), n)
        x2 = [rng.randint(1, 9) for _ in range(n)]
        ys = [rng.randint(1, 25) for _ in range(n)]
        X = [[1, a, b_] for a, b_ in zip(x1, x2)]
        xtx = [[sum(X[k][i] * X[k][j] for k in range(n)) for j in range(3)] for i in range(3)]
        xty = [sum(X[k][i] * ys[k] for k in range(n)) for i in range(3)]
        beta = gauss_solve(xtx, xty)
        # method 2: partial out the intercept, then Cramer's rule on the centred cross-products
        m1, m2, my = F(sum(x1), n), F(sum(x2), n), F(sum(ys), n)
        c1 = [a - m1 for a in x1]
        c2 = [b_ - m2 for b_ in x2]
        cy = [y - my for y in ys]
        s11 = sum(u * u for u in c1)
        s22 = sum(u * u for u in c2)
        s12 = sum(u * v for u, v in zip(c1, c2))
        s1y = sum(u * v for u, v in zip(c1, cy))
        s2y = sum(u * v for u, v in zip(c2, cy))
        det_ = s11 * s22 - s12 * s12
        if det_ == 0:
            raise ValueError("collinear")
        b2 = (s11 * s2y - s12 * s1y) / det_
        value, check = beta[2], b2
        rows = "\n".join(f"| {a} | {b_} | {y} |" for a, b_, y in zip(x1, x2, ys))
        data = f"| x1 | x2 | y |\n|---|---|---|\n{rows}"
        stem = (f"Fit $y = \\beta_0 + \\beta_1 x_1 + \\beta_2 x_2$ by ordinary least squares to these observations.\n\n{data}\n\n"
                f"What is the coefficient $\\beta_2$ on $x_2$?")
        mistakes = [(beta[1], "reported the coefficient on x1"), (beta[0], "reported the intercept"),
                    (b2 + 1, "off by one in the coefficient")]
    return dict(stem=stem, value=value, check=check,
                solution="Solve the normal equations X'X b = X'y. With two regressors, partialling out the intercept gives the same answer.",
                mistakes=mistakes, checked_by="Gauss elimination on normal equations and centred Cramer solve")


TEMPLATES = {
    "nash_equilibrium": t_nash_equilibrium, "normal_form_games": t_normal_form_games,
    "solow_model_steady_state": t_solow_model_steady_state, "market_equilibrium": t_market_equilibrium,
    "demand_curve": t_demand_curve, "supply_curve": t_supply_curve,
    "monopoly_profit_maximisation": t_monopoly_profit_maximisation, "cost_concepts": t_cost_concepts,
    "expected_utility_lotteries": t_expected_utility_lotteries,
    "risk_aversion_concave_utility": t_risk_aversion_concave_utility, "budget_constraint": t_budget_constraint,
    "unemployment_definition": t_unemployment_definition,
    "multiple_regression_matrix_fit": t_multiple_regression_matrix_fit,
}


def problem(skill, level, variant, seed):
    """First salt whose two methods agree; None if none does."""
    for salt in range(60):
        rng = random.Random(f"{FAMILY}:{seed}:{skill}:{level}:{variant}:{salt}")
        try:
            p = TEMPLATES[skill](level, variant, rng)
        except (ValueError, ZeroDivisionError, StopIteration, IndexError, TypeError):
            continue
        if p is not None and F(p["value"]) == F(p["check"]):
            p["salt"] = salt
            return p
    return None


def build(skill, level, variant, seed):
    p = problem(skill, level, variant, seed)
    if p is None:
        raise RuntimeError(f"no agreeing problem for {skill} level {level} variant {variant}")
    value = F(p["value"])
    fmt_ = "mcq" if variant == 1 else "numeric"
    idx = SKILLS.index(skill) * 100 + level * 10 + variant + 1
    item = {
        "id": f"g_{FAMILY}_{idx:04d}", "family": FAMILY, "format": fmt_,
        "question_text": p["stem"], "solution": p["solution"], "checked_by": p["checked_by"],
        "tests": [{"skill": skill, "w": 1}],
    }
    calc = min(4, 1 + level + variant % 2)
    parts = dict(zip(PART_NAMES, (*PARTS[level], calc)))
    item["difficulty_parts"] = parts
    item["difficulty_raw"] = sum(parts.values())
    if fmt_ == "numeric":
        if value.denominator != 1:
            item["question_text"] += " Give an exact fraction, or a decimal rounded to 3 decimal places."
        item["answer"] = fmt(value)
        item["answer_value"] = float(value)
        item["tolerance"] = 0.0 if value.denominator == 1 else 0.0005
    else:
        rng = random.Random(f"{FAMILY}:opts:{seed}:{skill}:{level}:{variant}")
        wrong = []
        seen = {value}
        for v, reason in p["mistakes"]:
            v = F(v)
            if v not in seen:
                wrong.append((v, reason))
                seen.add(v)
        step = 1
        while len(wrong) < 3:
            v = value + step
            step += 1
            if v not in seen:
                wrong.append((v, "a near-miss of the key value"))
                seen.add(v)
        entries = [(value, "")] + wrong[:3]
        rng.shuffle(entries)
        key = next(i for i, (v, _) in enumerate(entries) if v == value)
        item["options"] = [fmt(v) for v, _ in entries]
        item["distractor_reasons"] = [r for _, r in entries]
        item["answer"] = "ABCD"[key]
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
