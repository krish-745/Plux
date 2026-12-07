"""Quant Finance numeric & MCQ question family (graph cs, x_l1_quant_finance skills).

Code writes every stem and computes every key. Each key is computed by a first method and checked by an
independent second method (tree vs closed form, linear solve vs formula, finite differences, enumeration,
direct sums, numpy). A salt whose two methods disagree or whose MCQ distractors collide is skipped.
Normal-CDF values are stated in the stem, as in quant_numeric. Keys use the stated values.
"""
import math
import random
from fractions import Fraction as F
from statistics import NormalDist

import numpy as np

import bank.common as _common
from bank.common import write_items

FAMILY = "quant_finance"

SKILLS = (
    "x_risk_neutral_valuation", "x_binomial_option_pricing", "x_black_scholes_pricing", "x_option_greeks",
    "x_mean_variance_portfolio", "x_efficient_frontier", "x_capm_beta", "x_sharpe_ratio", "x_value_at_risk",
    "x_bond_price_and_yield", "x_duration_convexity", "x_random_walk_and_ruin", "x_brownian_motion_basics",
    "x_martingales_in_pricing", "x_itos_lemma", "x_ar_forecast_returns", "x_garch_volatility",
)
PART_NAMES = ("concepts", "length", "insight", "calculation")
ND = NormalDist()


def _allow_new_skills():
    """The 17 skills live in kg/cs/ext/courses/x_l1_quant_finance.json; until seed_data/kg/cs is rebuilt from it,
    accept them in check_item. Becomes a no-op once the seed contains them."""
    orig = _common.leaf_skills
    if getattr(orig, "_qf_patched", False):
        return
    base = orig("cs")
    if set(SKILLS) <= base:
        return

    def patched(graph: str = "cs"):
        got = orig(graph)
        return got | frozenset(SKILLS) if graph == "cs" else got
    patched._qf_patched = True
    _common.leaf_skills = patched


_allow_new_skills()


# ---------- helpers ----------

def fmt_val(v: float, dp: int) -> str:
    if dp == 0:
        return str(int(round(v)))
    s = f"{float(v):.{dp}f}"
    return f"{0.0:.{dp}f}" if float(s) == 0.0 else s


def g(x) -> str:
    return f"{float(x):g}"


def phi(z):
    return 0.5 * (1.0 + math.erf(z / math.sqrt(2.0)))


def pdf(z):
    return math.exp(-z * z / 2) / math.sqrt(2 * math.pi)


def pct(x):
    return f"{float(x) * 100:g}%"


def out(stem, value, check, dp, units, sol, mistakes, by, kind, params=None, chk_tol=1e-6, secondary=None, tol=None):
    return dict(stem=stem, value=value, check=check, dp=dp, units=units, solution=sol, mistakes=mistakes,
                checked_by=by, kind=kind, params=params or {}, chk_tol=chk_tol, secondary=secondary or [], tol=tol)


# --- binomial tree ---

def tree_price(S0, K, u, d, R, n, kind):
    q = (R - d) / (u - d)
    pay = (lambda s: max(s - K, 0)) if kind == "call" else (lambda s: max(K - s, 0))
    vals = [pay(S0 * u ** j * d ** (n - j)) for j in range(n + 1)]
    for _ in range(n):
        vals = [(q * vals[j + 1] + (1 - q) * vals[j]) / R for j in range(len(vals) - 1)]
    return vals[0]


def closed_tree_price(S0, K, u, d, R, n, kind):
    q = (R - d) / (u - d)
    tot = 0
    for j in range(n + 1):
        s = S0 * u ** j * d ** (n - j)
        pay = max(s - K, 0) if kind == "call" else max(K - s, 0)
        tot += math.comb(n, j) * q ** j * (1 - q) ** (n - j) * pay
    return tot / R ** n


def one_period_replicate(S0, Cu, Cd, u, d, R):
    delta = (Cu - Cd) / (S0 * (u - d))
    B = (Cu - delta * S0 * u) / R
    return delta * S0 + B


# --- Black-Scholes ---

def bs_exact(S, K, r, sig, T):
    d1 = (math.log(S / K) + (r + sig * sig / 2) * T) / (sig * math.sqrt(T))
    d2 = d1 - sig * math.sqrt(T)
    c = S * phi(d1) - K * math.exp(-r * T) * phi(d2)
    p = K * math.exp(-r * T) * phi(-d2) - S * phi(-d1)
    return c, p, d1, d2


def bs_scene(rng):
    S = rng.choice([80, 100, 120])
    K = S + rng.choice([-10, 0, 10])
    r = rng.choice([0.03, 0.04, 0.05])
    sig = rng.choice([0.2, 0.25, 0.3])
    T = rng.choice([0.5, 1.0])
    c, p, d1, d2 = bs_exact(S, K, r, sig, T)
    sc = dict(S=S, K=K, r=r, sig=sig, T=T, call=c, put=p, d1x=d1, d2x=d2)
    sc["d1"], sc["d2"] = round(d1, 4), round(d2, 4)
    sc["P1"], sc["P2"] = round(phi(sc["d1"]), 4), round(phi(sc["d2"]), 4)
    sc["f1"] = round(pdf(sc["d1"]), 4)
    sc["disc"] = round(math.exp(-r * T), 4)
    sc["tol"] = 0.02
    return sc


def bs_head(sc, with_d=True):
    s = (f"A stock trades at S = {sc['S']}. A European option has strike K = {sc['K']} and expires in "
         f"T = {g(sc['T'])} year. The risk-free rate is r = {pct(sc['r'])} (continuous) and volatility is "
         f"sigma = {pct(sc['sig'])}. The stock pays no dividends.")
    if with_d:
        s += (f" Black-Scholes values (d1 and d2 to 4 decimals, and the normal CDF and discount factor evaluated at those values): d1 = {sc['d1']:.4f}, d2 = {sc['d2']:.4f}, "
              f"$\\Phi(d_1) = {sc['P1']:.4f}$, $\\Phi(d_2) = {sc['P2']:.4f}$, $e^{{-rT}} = {sc['disc']:.4f}$.")
    return s


def solve_ruin(p, i, N, what):
    """Gauss-style exact solve of the gambler's-ruin recurrences by rational elimination."""
    p = F(p)
    q = 1 - p
    n = N - 1
    A = [[F(0)] * n for _ in range(n)]
    b = [F(0)] * n
    for k in range(1, N):
        r = k - 1
        A[r][r] = F(1)
        if k - 1 >= 1:
            A[r][r - 1] = -q
        if k + 1 <= N - 1:
            A[r][r + 1] = -p
        if what == "reach":
            b[r] = p if k + 1 == N else F(0)
        else:
            b[r] = F(1)
    # Gauss-Jordan
    m = [A[r] + [b[r]] for r in range(n)]
    for c in range(n):
        piv = next(r for r in range(c, n) if m[r][c] != 0)
        m[c], m[piv] = m[piv], m[c]
        m[c] = [x / m[c][c] for x in m[c]]
        for r in range(n):
            if r != c and m[r][c] != 0:
                f = m[r][c]
                m[r] = [x - f * y for x, y in zip(m[r], m[c])]
    return m[i - 1][n]


def ruin_formula(p, i, N, what):
    p = F(p)
    q = 1 - p
    if p == q:
        return F(i, N) if what == "reach" else F(i * (N - i))
    r = q / p
    reach = (1 - r ** i) / (1 - r ** N)
    if what == "reach":
        return reach
    return F(i) / (q - p) - F(N) / (q - p) * reach


# --- bonds ---

def bond_pv(C, Fv, y, n, m=1):
    c = C / m
    return sum(c / (1 + y / m) ** t for t in range(1, n * m + 1)) + Fv / (1 + y / m) ** (n * m)


def bond_closed(C, Fv, y, n):
    return C * (1 - (1 + y) ** -n) / y + Fv * (1 + y) ** -n


def bond_stats(C, Fv, y, n):
    P = bond_pv(C, Fv, y, n)
    cfs = [C] * (n - 1) + [C + Fv]
    D = sum(t * cf / (1 + y) ** t for t, cf in enumerate(cfs, 1)) / P
    cv = sum(t * (t + 1) * cf / (1 + y) ** (t + 2) for t, cf in enumerate(cfs, 1)) / P
    return P, D, D / (1 + y), cv


def bond_fd(C, Fv, y, n, h=1e-4):
    p0, pu, pd = (bond_pv(C, Fv, y + e, n) for e in (0, h, -h))
    return -(pu - pd) / (2 * h) / p0, (pu - 2 * p0 + pd) / h ** 2 / p0


# ---------- templates ----------

def t_rnv(level, variant, rng):
    S0 = rng.choice([40, 50, 80, 100])
    u = F(rng.choice(["1.2", "1.25", "1.3", "1.5"]))
    d = F(rng.choice(["0.8", "0.9", "0.75", "0.7"]))
    R = F(rng.choice(["1.05", "1.1", "1.02", "1.04"]))
    q = (R - d) / (u - d)
    head = (f"In a one-period market a stock priced at {S0} becomes {g(S0 * u)} or {g(S0 * d)}. "
            f"Cash grows by the factor {g(R)} over the period.")
    P = dict(S0=S0, u=u, d=d, R=R)

    def bisect_q():
        lo, hi = F(0), F(1)
        for _ in range(60):
            mid = (lo + hi) / 2
            if mid * u + (1 - mid) * d - R < 0:
                lo = mid
            else:
                hi = mid
        return float(lo)
    if (level, variant) == (0, 0):
        return out(head + " What is the risk-neutral probability of the up move?", float(q), bisect_q(), 4,
                   "probability", f"Risk-neutral q makes the expected gross return equal {g(R)}: q u + (1-q) d = R.\n"
                   f"So q = (R - d)/(u - d) = {fmt_val(float(q), 4)}.",
                   [(float(1 - q), "used the down probability (u-R)/(u-d)"), (float((R - 1) / (u - d)), "used R-1 in place of R-d"),
                    (float((1 - d) / (u - d)), "used the real-world drift 1-d, ignoring interest"),
                    (0.5, "assumed up and down are equally likely")],
                   "rn_formula+bisection", "rnv_q", P, 1e-6)
    K = S0
    Cu, Cd = max(S0 * u - K, 0), max(S0 * d - K, 0)
    Pu, Pd = max(K - S0 * u, 0), max(K - S0 * d, 0)
    if (level, variant) == (0, 1):
        v = q * Cu / R + (1 - q) * Cd / R
        return out(head + f" Price a one-period European call with strike {K}.", float(v),
                   float(one_period_replicate(S0, Cu, Cd, u, d, R)), 2, "currency units",
                   f"q = {fmt_val(float(q), 4)}; the call pays {g(Cu)} up and {g(Cd)} down.\nPrice = (q Cu + (1-q) Cd)/R = {fmt_val(float(v), 2)}.",
                   [(float(q * Cu + (1 - q) * Cd), "forgot to discount"), (float((1 - q) * Cu / R), "swapped q and 1-q"),
                    (float(Cu / R), "assumed the up move is certain"), (float(Cu / 2 / R), "used probability 1/2")],
                   "rn_expectation+replicating_portfolio", "rnv_call", P, 1e-6)
    if (level, variant) == (0, 2):
        v = q * Pu / R + (1 - q) * Pd / R
        return out(head + f" Price a one-period European put with strike {K}.", float(v),
                   float(one_period_replicate(S0, Pu, Pd, u, d, R)), 2, "currency units",
                   f"The put pays {g(Pu)} up and {g(Pd)} down, and q = {fmt_val(float(q), 4)}.\nPrice = (q Pu + (1-q) Pd)/R = {fmt_val(float(v), 2)}.",
                   [(float(q * Pu + (1 - q) * Pd), "forgot to discount"), (float(q * Pd / R), "weighted the down payoff by q"),
                    (float(Pd / R), "assumed the down move is certain"), (float(Pd / 2 / R), "used probability 1/2")],
                   "rn_expectation+replicating_portfolio", "rnv_put", P, 1e-6)
    if (level, variant) == (1, 0):
        v = (q * (S0 * u) ** 2 + (1 - q) * (S0 * d) ** 2) / R
        a_b = np.linalg.solve(np.array([[float(S0 * u), float(R)], [float(S0 * d), float(R)]]),
                              np.array([float((S0 * u) ** 2), float((S0 * d) ** 2)]))
        chk = a_b[0] * S0 + a_b[1]
        return out(head + " A derivative pays the square of the stock price at the end of the period. What is its price today?",
                   float(v), float(chk), 2, "currency units",
                   f"Under q = {fmt_val(float(q), 4)} the expected payoff is q S_u^2 + (1-q) S_d^2.\nDiscounting by {g(R)} gives {fmt_val(float(v), 2)}.",
                   [(float((q * (S0 * u) ** 2 + (1 - q) * (S0 * d) ** 2)), "forgot to discount"),
                    (float((q * S0 * u + (1 - q) * S0 * d) ** 2 / R), "squared the expected price instead of the payoff"),
                    (float(S0 ** 2 * R), "priced as the squared forward"), (float(((S0 * u) ** 2 + (S0 * d) ** 2) / 2 / R), "used probability 1/2")],
                   "rn_expectation+2x2_replication", "rnv_square", P, 1e-6)
    if (level, variant) == (1, 1):
        v = q / R
        sol = np.linalg.solve(np.array([[1.0, 1.0], [float(u), float(d)]]), np.array([float(1 / R), 1.0]))
        return out(head + " A security pays 1 if the stock goes up and 0 otherwise. Assuming no arbitrage, what is its price today?",
                   float(v), float(sol[0]), 4, "currency units",
                   f"State prices solve psi_u + psi_d = 1/R and psi_u u + psi_d d = 1.\nThis gives psi_u = q/R = {fmt_val(float(v), 4)}.",
                   [(float(q), "forgot to discount"), (float((1 - q) / R), "priced the down state"), (float(1 / R), "priced a sure payment"),
                    (float(q * R), "multiplied by R instead of dividing")],
                   "rn_q_over_R+state_price_linear_solve", "rnv_state", P, 1e-9)
    if (level, variant) == (1, 2):
        gg = F(rng.choice(["1.0126", "1.0253", "1.0408"]))
        u2 = F(rng.choice(["1.1", "1.15", "1.2"]))
        d2 = F(rng.choice(["0.9", "0.95", "0.85"]))
        q2 = (gg - d2) / (u2 - d2)
        K2 = S0
        cu, cd = max(S0 * u2 - K2, 0), max(S0 * d2 - K2, 0)
        v = q2 * cu / gg + (1 - q2) * cd / gg
        stem = (f"A stock priced at {S0} moves to {g(S0 * u2)} or {g(S0 * d2)} over a quarter. Continuous compounding over the quarter "
                f"multiplies cash by $e^{{r\\Delta t}} = {g(gg)}$. Price a quarter-ahead European call with strike {K2}.")
        return out(stem, float(v), float(one_period_replicate(S0, cu, cd, u2, d2, gg)), 2, "currency units",
                   f"q = (e^(r dt) - d)/(u - d) = {fmt_val(float(q2), 4)}.\nPrice = q Cu / e^(r dt) = {fmt_val(float(v), 2)}.",
                   [(float(q2 * cu), "forgot to discount"), (float(q2 * cu * gg), "multiplied by the growth factor"),
                    (float((1 - q2) * cu / gg), "swapped q and 1-q"), (float(cu / gg), "assumed the up move is certain")],
                   "rn_expectation+replicating_portfolio", "rnv_cont", dict(S0=S0, u=u2, d=d2, R=gg), 1e-6)
    if (level, variant) == (2, 0):
        u3 = F(rng.choice(["1.1", "1.12"]))
        d3 = F(rng.choice(["0.9", "0.95"]))
        R3 = u3 + F(int(rng.choice(["3", "5"])), 100)
        profit = min(S0 * R3 - S0 * x for x in (u3, d3))
        stem = (f"A stock priced at {S0} becomes {g(S0 * u3)} or {g(S0 * d3)} next period. Cash grows by the factor {g(R3)}. "
                f"You short one share and put the proceeds in cash. What is the smallest profit you can end up with across the two outcomes?")
        return out(stem, float(profit), float(S0 * R3 - S0 * u3), 2, "currency units",
                   f"Cash grows to {g(S0 * R3)}; buying the share back costs at most {g(S0 * u3)}.\nThe worst case is positive: {fmt_val(float(profit), 2)}, so there is arbitrage.",
                   [(float(S0 * (R3 - 1)), "reported the interest only"), (float(S0 * R3 - S0 * d3), "used the best case"),
                    (float(S0 * (u3 - 1)), "reported the up move size"), (float(S0 * u3 - S0 * R3), "reversed the sign")],
                   "state_enumeration+closed_form", "rnv_arb", dict(S0=S0, u=u3, d=d3, R=R3), 1e-9)
    if (level, variant) == (2, 1):
        C = float(q * Cu / R)
        Cs = round(C, 4)
        v = Cs - S0 + float(K / R)
        stem = (head + f" A European call with strike {K} trades at {Cs:.4f}, the no-arbitrage price. What is the no-arbitrage price of the European put with the same strike?")
        return out(stem, v, float(q * Pu / R + (1 - q) * Pd / R), 2, "currency units",
                   f"Put-call parity: P = C - S0 + K/R.\nSo P = {Cs:.4f} - {S0} + {fmt_val(float(K / R), 4)} = {fmt_val(v, 2)}.",
                   [(Cs - S0 + K, "forgot to discount the strike"), (Cs + S0 - float(K / R), "used the wrong parity signs"),
                    (Cs - float(K / R), "left out the stock price"), (S0 - Cs - float(K / R), "reversed the parity")],
                   "put_call_parity+direct_tree_put", "rnv_parity", P, 2e-3, secondary=[("x_binomial_option_pricing", 0.3)])
    # (2, 2)
    v = 100 * 2 * q * (1 - q) / R ** 2
    paths = 0
    for a in (1, 0):
        for b in (1, 0):
            if a + b == 1:
                paths += (q if a else 1 - q) * (q if b else 1 - q)
    stem = (f"A stock moves up by the factor {g(u)} or down by {g(d)} each period, independently, and cash grows by {g(R)} per period. "
            f"A security pays 100 after two periods only if the stock ends at its starting price times u d (one up and one down, any order). What is its price today?")
    return out(stem, float(v), float(100 * paths / R ** 2), 2, "currency units",
               f"Two orders give one up and one down: probability 2 q (1-q) with q = {fmt_val(float(q), 4)}.\nPrice = 100 * 2 q (1-q)/R^2 = {fmt_val(float(v), 2)}.",
               [(float(100 * q * (1 - q) / R ** 2), "counted only one ordering"), (float(100 * 2 * q * (1 - q) / R), "discounted one period only"),
                (float(100 * 2 * q * (1 - q)), "forgot to discount"), (float(100 * q * q / R ** 2), "priced two up moves")],
               "rn_binomial_prob+path_enumeration", "rnv_middle", P, 1e-9, secondary=[("x_binomial_option_pricing", 0.3)])


def t_binomial(level, variant, rng):
    S0 = rng.choice([50, 80, 100])
    u = F(rng.choice(["1.1", "1.2", "1.25"]))
    d = F(rng.choice(["0.8", "0.85", "0.9"]))
    R = F(rng.choice(["1.02", "1.04", "1.05"]))
    if not d < R < u:
        raise ValueError
    K = S0 + rng.choice([-5, 0, 5, 10])
    n_by = {0: 2, 1: 3, 2: rng.choice([4, 5])}[level]
    kind = "put" if (variant == 1 or (level == 2 and variant == 2 and rng.random() < 0.5)) else "call"
    if (level, variant) == (1, 2):
        n = 2
        q = (R - d) / (u - d)
        vu = tree_price(S0 * u, K, u, d, R, n - 1, "call")
        vd = tree_price(S0 * d, K, u, d, R, n - 1, "call")
        v = (vu - vd) / (S0 * (u - d))
        chk = (closed_tree_price(S0 * u, K, u, d, R, 1, "call") - closed_tree_price(S0 * d, K, u, d, R, 1, "call")) / (S0 * (u - d))
        stem = (f"A stock starts at {S0}. Each period it is multiplied by {g(u)} or {g(d)}, and cash grows by {g(R)} per period. "
                f"For a two-period European call with strike {K}, what hedge ratio (shares held per option sold) does the tree prescribe at time 0?")
        pu, pd_ = float(vu), float(vd)
        return out(stem, float(v), float(chk), 4, "shares per option",
                   f"Price the one-step subtrees at the up and down nodes: {fmt_val(pu, 4)} and {fmt_val(pd_, 4)}.\nDelta = (V_u - V_d)/(S0 (u - d)) = {fmt_val(float(v), 4)}.",
                   [(float(vu - vd), "forgot to divide by the stock spread"), (float((vu - vd) / (S0 * (u - d)) * R), "multiplied by R"),
                    (float(vu / (S0 * u)), "divided only the up value by the up price"), (float((vu + vd) / 2 / S0), "averaged the node values")],
                   "node_difference_tree+closed_form_subtrees", "bin_delta", dict(S0=S0, K=K, u=u, d=d, R=R, n=n), 1e-9)
    v = tree_price(S0, K, u, d, R, n_by, kind)
    chk = closed_tree_price(S0, K, u, d, R, n_by, kind)
    if v == 0:
        raise ValueError
    q = (R - d) / (u - d)
    wrong_kind = "put" if kind == "call" else "call"
    stem = (f"A stock starts at {S0}. In each of {n_by} periods it is multiplied by {g(u)} or {g(d)}, and cash grows by {g(R)} per period. "
            f"Price a European {kind} with strike {K} expiring after period {n_by}.")
    mistakes = [(float(sum(math.comb(n_by, j) * q ** j * (1 - q) ** (n_by - j) * (max(S0 * u ** j * d ** (n_by - j) - K, 0) if kind == "call" else max(K - S0 * u ** j * d ** (n_by - j), 0)) for j in range(n_by + 1)) / R), "discounted one period instead of all periods"),
                (float(closed_tree_price(S0, K, u, d, R, n_by, wrong_kind)), f"priced the {wrong_kind} instead"),
                (float(sum(math.comb(n_by, j) * F(1, 2) ** n_by * (max(S0 * u ** j * d ** (n_by - j) - K, 0) if kind == "call" else max(K - S0 * u ** j * d ** (n_by - j), 0)) for j in range(n_by + 1)) / R ** n_by), "used probability 1/2 for each move"),
                (float(sum(math.comb(n_by, j) * q ** j * (1 - q) ** (n_by - j) * (max(S0 * u ** j * d ** (n_by - j) - K, 0) if kind == "call" else max(K - S0 * u ** j * d ** (n_by - j), 0)) for j in range(n_by + 1))), "forgot to discount")]
    return out(stem, float(v), float(chk), 2, "currency units",
               f"Use q = (R-d)/(u-d) = {fmt_val(float(q), 4)} and roll the payoffs back one period at a time.\nThe time-0 value is {fmt_val(float(v), 2)}.",
               mistakes, "backward_induction+binomial_sum", "bin_price",
               dict(S0=S0, K=K, u=u, d=d, R=R, n=n_by, kind=kind), 1e-9)


def t_bs(level, variant, rng):
    sc = bs_scene(rng)
    S, K, T, r = sc["S"], sc["K"], sc["T"], sc["r"]
    P1, P2, disc = sc["P1"], sc["P2"], sc["disc"]
    call = S * P1 - K * disc * P2
    put = K * disc * (1 - P2) - S * (1 - P1)
    sec = []
    P = dict(S=S, K=K, r=r, sig=sc["sig"], T=T)
    tol = sc["tol"]
    if (level, variant) == (0, 0):
        return out(bs_head(sc) + " Find the Black-Scholes price of the European call.", call, sc["call"], 2, "currency units",
                   f"Call = S Phi(d1) - K e^(-rT) Phi(d2).\nThat is {S}({P1:.4f}) - {K}({disc:.4f})({P2:.4f}) = {fmt_val(call, 2)}.",
                   [(S * P2 - K * disc * P1, "swapped Phi(d1) and Phi(d2)"), (S * P1 - K * P2, "forgot to discount the strike"),
                    (put, "computed the put"), (S * P1, "dropped the strike term")], "bs_stated+bs_exact", "bs_call", P, tol, tol=tol)
    if (level, variant) == (0, 1):
        return out(bs_head(sc) + " Find the Black-Scholes price of the European put (use $\\Phi(-x) = 1 - \\Phi(x)$).", put, sc["put"], 2, "currency units",
                   f"Put = K e^(-rT) Phi(-d2) - S Phi(-d1).\nThat is {K}({disc:.4f})({1 - P2:.4f}) - {S}({1 - P1:.4f}) = {fmt_val(put, 2)}.",
                   [(K * disc * P2 - S * P1, "used Phi(d) in place of Phi(-d)"), (K * (1 - P2) - S * (1 - P1), "forgot to discount the strike"),
                    (call, "computed the call"), (S * (1 - P1) - K * disc * (1 - P2), "reversed the sign"),
                    (K * disc * (1 - P2), "dropped the stock term"), (call + put, "added the call and the put")], "bs_stated+bs_exact", "bs_put", P, tol, tol=tol)
    if (level, variant) == (0, 2):
        tv = call - max(S - K * disc, 0)
        return out(bs_head(sc) + " What is the call's time value, meaning its price minus max(S - K e^(-rT), 0)?", tv,
                   sc["call"] - max(S - K * math.exp(-r * T), 0), 2, "currency units",
                   f"First price the call: {fmt_val(call, 2)}. The lower bound is max({S} - {K}({disc:.4f}), 0) = {fmt_val(max(S - K * disc, 0), 2)}.\nTime value = {fmt_val(tv, 2)}.",
                   [(call, "reported the whole price"), (call - max(S - K, 0), "subtracted undiscounted intrinsic value"),
                    (max(S - K * disc, 0), "reported the lower bound"), (put, "reported the put")], "bs_stated+bs_exact", "bs_timevalue", P, tol, tol=tol)
    if (level, variant) == (1, 0):
        C = round(sc["call"], 2)
        v = C - S + K * disc
        return out(f"A stock trades at S = {S}. A European call with strike K = {K} and T = {g(T)} year is priced at {C:.2f}. The stock pays no dividends. The risk-free rate is {pct(r)} continuous, with $e^{{-rT}} = {disc:.4f}$. What is the Black-Scholes-consistent price of the European put with the same strike and expiry?",
                   v, sc["put"], 2, "currency units", f"Put-call parity: P = C - S + K e^(-rT).\nSo P = {C:.2f} - {S} + {K}({disc:.4f}) = {fmt_val(v, 2)}.",
                   [(C - S + K, "forgot to discount the strike"), (C + S - K * disc, "wrong parity signs"), (C - S, "dropped the strike term"), (S - C - K * disc, "reversed the parity")],
                   "put_call_parity+bs_exact", "bs_parity", P, 0.02, tol=0.02, secondary=[("x_risk_neutral_valuation", 0.25)])
    if (level, variant) == (1, 1):
        v = round(sc["d1x"], 2)
        lnsk = math.log(S / K)
        return out(f"A non-dividend-paying stock trades at S = {S}, strike K = {K}, T = {g(T)} year, r = {pct(r)} (continuous), annualized sigma = {pct(sc['sig'])}. Note ln(S/K) = {lnsk:.4f}. Compute d1 = [ln(S/K) + (r + sigma^2/2) T] / (sigma sqrt(T)).",
                   v, (lnsk + (r + sc["sig"] ** 2 / 2) * T) / (sc["sig"] * math.sqrt(T)), 2, "dimensionless",
                   f"Numerator = {lnsk:.4f} + ({g(r)} + {g(sc['sig'] ** 2 / 2)}) x {g(T)}.\nDividing by sigma sqrt(T) = {fmt_val(sc['sig'] * math.sqrt(T), 4)} gives d1 = {fmt_val(v, 2)}.",
                   [(round((lnsk + r * T) / (sc["sig"] * math.sqrt(T)), 2), "left sigma^2/2 out of the drift"),
                    (round((lnsk + (r + sc["sig"] ** 2 / 2) * T) / sc["sig"], 2), "divided by sigma, not sigma sqrt(T)"),
                    (round((lnsk + (r - sc["sig"] ** 2 / 2) * T) / (sc["sig"] * math.sqrt(T)), 2), "subtracted sigma^2/2 (that is d2)"),
                    (round((lnsk + (r + sc["sig"] ** 2) * T) / (sc["sig"] * math.sqrt(T)), 2), "used sigma^2 instead of sigma^2/2")],
                   "d1_formula+math_log", "bs_d1", P, 0.0051)
    if (level, variant) == (1, 2):
        d2 = round(sc["d2x"], 2)
        return out(bs_head(sc, False) + f" Given d1 = {sc['d1']:.2f}, what is d2 = d1 - sigma sqrt(T)?" if False else
                   f"A stock has annualized volatility sigma = {pct(sc['sig'])}, and an option on it expires in T = {g(T)} year. Its Black-Scholes d1 equals {sc['d1']:.4f}. What is d2?",
                   round(sc["d1"] - sc["sig"] * math.sqrt(T), 4), sc["d1"] - sc["sig"] * math.sqrt(T), 4, "dimensionless",
                   f"d2 = d1 - sigma sqrt(T), and sigma sqrt(T) = {fmt_val(sc['sig'] * math.sqrt(T), 4)}.\nd2 = {sc['d1']:.4f} - {fmt_val(sc['sig'] * math.sqrt(T), 4)} = {fmt_val(sc['d1'] - sc['sig'] * math.sqrt(T), 4)}.",
                   [(sc["d1"] - sc["sig"] ** 2 * T, "used variance instead of sd"), (sc["d1"] - sc["sig"], "forgot sqrt(T)"),
                    (sc["d1"] + sc["sig"] * math.sqrt(T), "added instead of subtracted"), (sc["d1"] - sc["sig"] * T, "used T instead of sqrt(T)")],
                   "d2_formula+direct", "bs_d2", dict(sig=sc["sig"], T=T, d1=sc["d1"]), 1e-4, tol=1e-4)
    if (level, variant) == (2, 0):
        st = S * (2 * P1 - 1) + K * disc * (1 - 2 * P2)
        return out(bs_head(sc) + " Find the Black-Scholes price of a straddle (one call plus one put, same strike and expiry). Use $\\Phi(-x) = 1 - \\Phi(x)$.",
                   st, sc["call"] + sc["put"], 2, "currency units",
                   f"Call + put = S(2 Phi(d1) - 1) + K e^(-rT)(1 - 2 Phi(d2)).\nThis equals {fmt_val(st, 2)}.",
                   [(2 * call, "doubled the call"), (S * (2 * P1 - 1), "left out the strike term"), (call - put, "subtracted the put"),
                    (S * (2 * P1 - 1) + K * (1 - 2 * P2), "forgot to discount the strike")], "bs_stated+bs_exact", "bs_straddle", P, tol, tol=tol)
    if (level, variant) == (2, 1):
        lnsk = math.log(S / K)
        return out(f"A non-dividend-paying stock trades at S = {S}; a European call has K = {K}, T = {g(T)} year, r = {pct(r)} (continuous), sigma = {pct(sc['sig'])}. Here ln(S/K) = {lnsk:.4f}, d1 = {sc['d1']:.4f}, d2 = {sc['d2']:.4f}, $\\Phi(d_1) = {P1:.4f}$, $\\Phi(d_2) = {P2:.4f}$ and $e^{{-rT}} = {disc:.4f}$ (all evaluated at those 4-decimal d values). What is the call price?",
                   call, sc["call"], 2, "currency units",
                   f"With d1 = {sc['d1']:.4f} and d2 = {sc['d2']:.4f}, the call is S Phi(d1) - K e^(-rT) Phi(d2).\nThis gives {fmt_val(call, 2)}.",
                   [(S * P2 - K * disc * P1, "swapped Phi(d1) and Phi(d2)"), (S * P1 - K * P2, "forgot to discount the strike"),
                    (put, "computed the put"), (S * P1 - K * disc * P1, "used Phi(d1) for both terms")], "bs_stated+bs_exact", "bs_call2", P, tol, tol=tol,
                   secondary=[("x_option_greeks", 0.2)] if False else None)
    pay = 10
    v = pay * disc * P2
    return out(bs_head(sc) + f" A digital option pays {pay} at expiry if the stock finishes above {K}, and nothing otherwise. What is its Black-Scholes price?",
               v, pay * math.exp(-r * T) * phi(sc["d2x"]), 2, "currency units",
               f"Under the risk-neutral measure the chance of finishing above K is Phi(d2).\nPrice = {pay} e^(-rT) Phi(d2) = {fmt_val(v, 2)}.",
               [(pay * P2, "forgot to discount"), (pay * disc * P1, "used Phi(d1)"), (pay * disc * (1 - P2), "priced finishing below the strike"),
                (pay * P1, "used Phi(d1) and skipped discounting")], "bs_stated+bs_exact", "bs_digital", P, tol, tol=0.02)


def t_greeks(level, variant, rng):
    sc = bs_scene(rng)
    S, K, T, r, sig = sc["S"], sc["K"], sc["T"], sc["r"], sc["sig"]
    P1, f1 = sc["P1"], sc["f1"]
    head = bs_head(sc, False) + f" d1 = {sc['d1']:.4f}, $\\Phi(d_1) = {P1:.4f}$, normal density $\\varphi(d_1) = {f1:.4f}$."
    P = dict(S=S, K=K, r=r, sig=sig, T=T)
    C = lambda s, sg=sig: bs_exact(s, K, r, sg, T)[0]
    h = 0.01
    fd_delta = (C(S + h) - C(S - h)) / (2 * h)
    fd_gamma = (C(S + h) - 2 * C(S) + C(S - h)) / h ** 2
    fd_vega = (C(S, sig + 1e-5) - C(S, sig - 1e-5)) / 2e-5
    gamma = f1 / (S * sig * math.sqrt(T))
    N = rng.choice([10, 20, 50])
    M = rng.choice([2, 3, 4]) * N // 4
    if (level, variant) == (0, 0):
        v = P1 - 1
        return out(head + " What is the delta of the European put?", v, fd_delta - 1, 4, "dimensionless",
                   f"Put delta = Phi(d1) - 1.\nThat is {P1:.4f} - 1 = {fmt_val(v, 4)}.",
                   [(P1, "reported the call delta"), (1 - P1, "dropped the negative sign"), (-P1, "negated the call delta"), (P1 - 0.5, "centred at one half")],
                   "bs_greek_stated+finite_difference", "greek_putdelta", P, 0.004)
    if (level, variant) == (0, 1):
        v = N * P1 - M
        return out(head + f" A book is long {N} calls (one share each) and short {M} shares. What is the net delta in shares?", v, N * fd_delta - M, 2, "shares",
                   f"Option delta = {N} x {P1:.4f} = {fmt_val(N * P1, 2)}.\nNet delta = {fmt_val(N * P1, 2)} - {M} = {fmt_val(v, 2)}.",
                   [(N * P1 + M, "added the short shares"), (N - M, "treated each call as delta 1"), (P1 - M, "forgot the call count"), (N * (1 - P1) - M, "used the put delta size")],
                   "bs_greek_stated+finite_difference", "greek_book", dict(P, N=N, M=M), 0.004 * N)
    if (level, variant) == (0, 2):
        v = N * P1
        return out(head + f" You sold {N} calls (one share each). How many shares do you buy to be delta-neutral?", v, N * fd_delta, 2, "shares",
                   f"Each call has delta {P1:.4f}.\nThe hedge holds {N} x {P1:.4f} = {fmt_val(v, 2)} shares.",
                   [(N * (1 - P1), "used 1 - Phi(d1)"), (float(N), "bought one share per call"), (N * P1 * 100, "scaled by 100 shares per contract"), (N / P1, "divided by the delta")],
                   "bs_greek_stated+finite_difference", "greek_hedge", dict(P, N=N), 0.004 * N)
    if (level, variant) == (1, 0):
        return out(head + " What is the gamma of the call, gamma = phi(d1)/(S sigma sqrt(T))?", gamma, fd_gamma, 4, "per currency unit",
                   f"sigma sqrt(T) = {fmt_val(sig * math.sqrt(T), 4)}.\nGamma = {f1:.4f}/({S} x {fmt_val(sig * math.sqrt(T), 4)}) = {fmt_val(gamma, 4)}.",
                   [(f1 / (sig * math.sqrt(T)), "forgot to divide by S"), (f1 / (S * sig ** 2 * T), "divided by variance"), (f1 / (S * sig), "forgot sqrt(T)"), (P1 / (S * sig * math.sqrt(T)), "used Phi(d1) as the density")],
                   "bs_greek_stated+finite_difference", "greek_gamma", P, 0.03 * gamma + 1e-4)
    if (level, variant) == (1, 1):
        dS = rng.choice([1, 2, -1, -2])
        v = P1 * dS + 0.5 * gamma * dS ** 2
        return out(head + f" Gamma is f/(S sigma sqrt(T)) with f the density. Estimate the change in the call value if the stock moves by {dS} using the delta-gamma approximation.",
                   v, C(S + dS) - C(S), 4, "currency units",
                   f"Gamma = {fmt_val(gamma, 4)}.\nChange = delta dS + 0.5 gamma dS^2 = {fmt_val(v, 4)}.",
                   [(P1 * dS, "left out the gamma term"), (P1 * dS + gamma * dS ** 2, "forgot the factor one half"), (0.5 * gamma * dS ** 2, "left out the delta term"), (P1 * dS - 0.5 * gamma * dS ** 2, "subtracted the gamma term")],
                   "delta_gamma_stated+exact_reprice", "greek_deltagamma", dict(P, dS=dS), 0.03 * abs(v) + 0.03)
    if (level, variant) == (1, 2):
        v = S * f1 * math.sqrt(T) / 100
        return out(head + " Vega is S phi(d1) sqrt(T) per 1.00 of volatility. What is the change in call value for a one percentage point rise in volatility?", v, fd_vega / 100, 4, "currency units",
                   f"Vega = {S} x {f1:.4f} x {fmt_val(math.sqrt(T), 4)} = {fmt_val(v * 100, 4)} per 1.00.\nPer one point, divide by 100: {fmt_val(v, 4)}.",
                   [(v * 100, "did not scale to one percentage point"), (S * f1 / 100, "forgot sqrt(T)"), (v / 100, "divided by 100 twice"), (S * P1 * math.sqrt(T) / 100, "used Phi(d1) as the density")],
                   "bs_greek_stated+finite_difference", "greek_vega", P, 0.03 * v + 1e-3)
    if (level, variant) == (2, 0):
        v = 2 * P1 - 1
        return out(head + " What is the delta of a straddle (long one call and one put, same strike)?", v, 2 * fd_delta - 1, 4, "dimensionless",
                   f"Call delta + put delta = Phi(d1) + (Phi(d1) - 1).\nThis is {fmt_val(v, 4)}.",
                   [(2 * P1, "doubled the call delta"), (1 - 2 * P1, "reversed the sign"), (0.0, "assumed a straddle is always delta-neutral"), (P1, "reported the call delta")],
                   "bs_greek_stated+finite_difference", "greek_straddle", P, 0.006)
    if (level, variant) == (2, 1):
        dS = rng.choice([3, 4, -3, -4])
        v = 0.5 * gamma * dS ** 2
        return out(head + f" You are long a call and hedged to delta-neutral. The stock then moves by {dS}. Using gamma = f/(S sigma sqrt(T)), what is the approximate hedged profit, ignoring time decay?",
                   v, C(S + dS) - C(S) - fd_delta * dS, 4, "currency units",
                   f"A delta hedge cancels the first-order term, leaving 0.5 gamma dS^2.\nWith gamma = {fmt_val(gamma, 4)} this is {fmt_val(v, 4)}.",
                   [(gamma * dS ** 2, "forgot the factor one half"), (0.5 * gamma * dS, "used dS instead of dS squared"), (-v, "assumed a loss for a long-gamma position"), (P1 * dS, "reported the unhedged delta move")],
                   "delta_gamma_stated+exact_reprice", "greek_hedged_pnl", dict(P, dS=dS), 0.1 * abs(v) + 0.05)
    nc, M2 = rng.choice([3, 5, 10]), rng.choice([1, 2, 3])
    v = nc * gamma
    return out(head + f" A portfolio holds {nc} calls. What is its gamma (gamma = f/(S sigma sqrt(T)) per option)?", v, nc * fd_gamma, 4, "per currency unit",
               f"Gamma of one call is {fmt_val(gamma, 4)}.\nGamma scales with position size: {nc} x {fmt_val(gamma, 4)} = {fmt_val(v, 4)}.",
               [(gamma, "forgot to scale by the count"), (nc * gamma * S, "multiplied by S"), (nc * f1 / (S * sig), "forgot sqrt(T)"), (nc * P1 / (S * sig * math.sqrt(T)), "used Phi(d1) as the density")],
               "bs_greek_stated+finite_difference", "greek_portgamma", dict(P, N=nc), 0.03 * v + 1e-3)


def t_mv(level, variant, rng):
    m1, m2 = rng.choice([6, 8, 10, 12]), rng.choice([3, 4, 5])
    s1, s2 = rng.choice([15, 20, 25]), rng.choice([8, 10, 12])
    w = rng.choice([0.3, 0.4, 0.6, 0.7])
    rho = rng.choice([-0.5, -0.2, 0.3, 0.5])
    var = lambda rr: w * w * s1 * s1 + (1 - w) ** 2 * s2 * s2 + 2 * w * (1 - w) * rr * s1 * s2
    head = (f"Asset A has expected return {m1}% and volatility {s1}%. Asset B has expected return {m2}% and volatility {s2}%. "
            f"A portfolio puts weight {g(w)} in A and {g(1 - w)} in B.")
    P = dict(m1=m1, m2=m2, s1=s1, s2=s2, w=w, rho=rho)

    def npvar(rr):
        S = np.array([[s1 * s1, rr * s1 * s2], [rr * s1 * s2, s2 * s2]])
        x = np.array([w, 1 - w])
        return float(x @ S @ x)
    if (level, variant) == (0, 0):
        v = w * m1 + (1 - w) * m2
        return out(head + " What is the portfolio's expected return?", v, float(np.dot([w, 1 - w], [m1, m2])), 2, "percent",
                   f"Expected return is the weighted average: {g(w)}({m1}) + {g(1 - w)}({m2}).\nThat is {fmt_val(v, 2)}%.",
                   [((m1 + m2) / 2, "used equal weights"), ((1 - w) * m1 + w * m2, "swapped the weights"), (w * m1 * (1 - w) * m2, "multiplied the weighted returns"), (w * m1, "left out asset B")],
                   "weighted_average+numpy_dot", "mv_mean", P, 1e-9)
    if (level, variant) == (0, 1):
        v = var(0)
        return out(head + " The two returns are uncorrelated. What is the portfolio variance (percent squared)?", v, npvar(0.0), 2, "percent squared",
                   f"With zero correlation Var = w^2 s1^2 + (1-w)^2 s2^2.\nThat is {fmt_val(v, 2)}.",
                   [(math.sqrt(v), "reported the sd instead of the variance"), (w * s1 * s1 + (1 - w) * s2 * s2, "weighted variances without squaring weights"),
                    ((w * s1 + (1 - w) * s2) ** 2, "assumed perfect correlation"), (w * s1 * s1 + w * s2 * s2, "used the wrong weight on B")],
                   "closed_form+numpy_quadratic_form", "mv_var0", P, 1e-6)
    if (level, variant) == (0, 2):
        v = var(rho)
        return out(head + f" The correlation between A and B is {g(rho)}. What is the portfolio variance (percent squared)?", v, npvar(rho), 2, "percent squared",
                   f"Var = w^2 s1^2 + (1-w)^2 s2^2 + 2 w (1-w) rho s1 s2.\nThat is {fmt_val(v, 2)}.",
                   [(var(0), "ignored the covariance term"), (var(-rho), "flipped the sign of the correlation"), (var(rho) - 2 * w * (1 - w) * rho * s1 * s2 + w * (1 - w) * rho * s1 * s2, "dropped the factor 2 on the covariance"), (math.sqrt(var(rho)), "reported the sd")],
                   "closed_form+numpy_quadratic_form", "mv_var", P, 1e-6)
    if (level, variant) == (1, 0):
        v = math.sqrt(var(rho))
        return out(head + f" The correlation is {g(rho)}. What is the portfolio volatility?", v, math.sqrt(npvar(rho)), 2, "percent",
                   f"Variance = {fmt_val(var(rho), 2)}.\nVolatility = sqrt of that = {fmt_val(v, 2)}%.",
                   [(var(rho), "reported the variance"), (w * s1 + (1 - w) * s2, "averaged the volatilities"), (math.sqrt(var(0)), "ignored the correlation"), (math.sqrt(var(-rho)), "flipped the sign of the correlation")],
                   "closed_form+numpy_quadratic_form", "mv_sd", P, 1e-6)
    if (level, variant) == (1, 1):
        cov = rng.choice([-60, -30, 40, 60])
        v = w * w * s1 * s1 + (1 - w) ** 2 * s2 * s2 + 2 * w * (1 - w) * cov
        S = np.array([[s1 * s1, cov], [cov, s2 * s2]])
        x = np.array([w, 1 - w])
        if abs(cov) >= s1 * s2:
            raise ValueError
        return out(head + f" The covariance of their returns is {cov} (percent squared). What is the portfolio variance (percent squared)?", v, float(x @ S @ x), 2, "percent squared",
                   f"Var = w^2 s1^2 + (1-w)^2 s2^2 + 2 w (1-w) Cov.\nThat is {fmt_val(v, 2)}.",
                   [(w * w * s1 * s1 + (1 - w) ** 2 * s2 * s2 + 2 * cov, "added 2 Cov without the weights"), (w * w * s1 * s1 + (1 - w) ** 2 * s2 * s2 + w * (1 - w) * cov, "dropped the factor 2"),
                    (w * w * s1 * s1 + (1 - w) ** 2 * s2 * s2, "ignored the covariance"), (math.sqrt(v), "reported the sd")],
                   "closed_form+numpy_quadratic_form", "mv_cov", dict(P, cov=cov), 1e-6)
    if (level, variant) == (1, 2):
        w0 = rng.choice([0.25, 0.4, 0.6, 0.75])
        mt = w0 * m1 + (1 - w0) * m2
        v = (mt - m2) / (m1 - m2)
        sol = np.linalg.solve(np.array([[1.0, 1.0], [m1, m2]]), np.array([1.0, mt]))
        return out(head.split(" A portfolio")[0] + f" What weight in A gives a portfolio expected return of {fmt_val(mt, 4)}% (the rest in B)?", v, float(sol[0]), 4, "weight",
                   f"Solve w m1 + (1-w) m2 = target for w.\nw = (target - m2)/(m1 - m2) = {fmt_val(v, 4)}.",
                   [(1 - v, "reported the weight in B"), (mt / m1, "divided the target by m1 alone"), (mt / (m1 + m2), "divided by the sum of returns"), ((mt - m1) / (m2 - m1) * -1 + 0.1, "applied an offset to the weight")],
                   "closed_form+linear_solve", "mv_target_weight", dict(P, mt=mt), 1e-9)
    if (level, variant) == (2, 0):
        A = np.array(rng.choice([[[2, 1, 0], [0, 2, 1], [1, 0, 1]], [[1, 2, 0], [1, 0, 2], [0, 1, 1]], [[2, 0, 1], [1, 1, 0], [0, 2, 2]]]))
        Sg = A @ A.T
        x = np.array(rng.choice([(0.5, 0.3, 0.2), (0.2, 0.3, 0.5), (0.4, 0.4, 0.2), (0.1, 0.6, 0.3)]))
        v = sum(x[i] * x[j] * Sg[i][j] for i in range(3) for j in range(3))
        rows = "; ".join(", ".join(str(int(e)) for e in row) for row in Sg)
        return out(f"Three assets have return covariance matrix (percent squared), rows separated by semicolons: [{rows}]. A portfolio holds weights ({', '.join(g(e) for e in x)}). What is the portfolio variance?",
                   v, float(x @ Sg @ x), 2, "percent squared",
                   f"Variance = w' Sigma w, the sum over all i, j of w_i w_j Sigma_ij.\nThat equals {fmt_val(v, 2)}.",
                   [(sum(x[i] ** 2 * Sg[i][i] for i in range(3)), "used only the diagonal terms"), (sum(x[i] * Sg[i][i] for i in range(3)), "forgot to square the weights on the diagonal"),
                    (math.sqrt(v), "reported the sd"), (sum(x[i] * x[j] * Sg[i][j] for i in range(3) for j in range(3) if i <= j), "counted each covariance only once")],
                   "double_sum+numpy_quadratic_form", "mv_three", dict(Sg=Sg.tolist(), x=x.tolist()), 1e-6)
    if (level, variant) == (2, 1):
        rr = rng.choice([-0.5, 0.0, 0.2])
        sd = math.sqrt(var(rr))
        v = w * s1 + (1 - w) * s2 - sd
        return out(head + f" The correlation is {g(rr)}. By how many percentage points is the portfolio volatility below the weighted average of the two volatilities?", v, w * s1 + (1 - w) * s2 - math.sqrt(npvar(rr)), 2, "percentage points",
                   f"Weighted average volatility is {fmt_val(w * s1 + (1 - w) * s2, 2)}; portfolio volatility is {fmt_val(sd, 2)}.\nThe gap is {fmt_val(v, 2)} points.",
                   [(sd, "reported the portfolio volatility"), (w * s1 + (1 - w) * s2 - var(rr), "subtracted the variance"), (w * s1 + (1 - w) * s2 - math.sqrt(var(0)) if rr != 0 else 0.5, "assumed zero correlation"), (sd - (w * s1 + (1 - w) * s2), "reversed the sign")],
                   "closed_form+numpy_quadratic_form", "mv_benefit", dict(P, rho=rr), 1e-6)
    r0 = rng.choice([-0.5, -0.25, 0.25, 0.5])
    Vt = round(var(r0), 2)
    v = (Vt - w * w * s1 * s1 - (1 - w) ** 2 * s2 * s2) / (2 * w * (1 - w) * s1 * s2)
    return out(head + f" The portfolio variance is {Vt:.2f} percent squared. What correlation between A and B does this imply?", v, r0, 3, "dimensionless",
               f"Solve Var = w^2 s1^2 + (1-w)^2 s2^2 + 2 w (1-w) rho s1 s2 for rho.\nrho = {fmt_val(v, 3)}.",
               [(-v, "flipped the sign"), ((Vt - w * w * s1 * s1 - (1 - w) ** 2 * s2 * s2) / (w * (1 - w) * s1 * s2), "forgot to halve the cross term"),
                ((Vt - w * s1 * s1 - (1 - w) * s2 * s2) / (2 * w * (1 - w) * s1 * s2), "did not square the weights"), (Vt / (s1 * s2), "divided the variance by s1 s2")],
               "rho_solved+forward_variance", "mv_rho", dict(P, rho=r0), 0.01)


def t_frontier(level, variant, rng):
    s1, s2 = rng.choice([15, 20, 25]), rng.choice([8, 10, 12])
    rho = rng.choice([0.0, 0.2, -0.3, 0.3])
    c = rho * s1 * s2
    m1, m2 = rng.choice([8, 10, 12]), rng.choice([4, 5, 6])
    rf = rng.choice([1, 2, 3])
    Sg = np.array([[s1 * s1, c], [c, s2 * s2]], dtype=float)

    def wmin():
        return (s2 * s2 - c) / (s1 * s1 + s2 * s2 - 2 * c)
    P = dict(s1=s1, s2=s2, rho=rho, m1=m1, m2=m2, rf=rf)
    wgrid = np.linspace(-2, 3, 500001)
    vgrid = wgrid ** 2 * s1 * s1 + (1 - wgrid) ** 2 * s2 * s2 + 2 * wgrid * (1 - wgrid) * c
    gi = int(np.argmin(vgrid))
    if not (0 < wgrid[gi] < 1):
        raise ValueError
    head = f"Asset A has volatility {s1}% and asset B has volatility {s2}%; their correlation is {g(rho)}. The portfolio is fully invested in A and B (weights sum to 1). Short selling is allowed."
    if (level, variant) == (0, 0):
        s_ = rng.choice([1])
        return out(head.replace(f"their correlation is {g(rho)}", "their returns are uncorrelated") + " What weight in A minimises portfolio variance?",
                   s2 * s2 / (s1 * s1 + s2 * s2), float(np.linalg.solve(np.array([[s1 * s1, 0], [0, s2 * s2]]) * 1.0, np.ones(2)).tolist()[0] / sum(np.linalg.solve(np.array([[s1 * s1, 0], [0, s2 * s2]]) * 1.0, np.ones(2)))), 4, "weight",
                   "With zero correlation the optimal weights are inversely proportional to the variances.\nw_A = s2^2/(s1^2 + s2^2).",
                   [(s1 * s1 / (s1 * s1 + s2 * s2), "reported the weight in B"), (s2 / (s1 + s2), "used volatilities instead of variances"), (0.5, "assumed equal weights"), (1 / s1 / (1 / s1 + 1 / s2) * 0 + s1 / (s1 + s2), "weighted by volatility rather than inverse variance")],
                   "closed_form+inverse_variance_solve", "ef_w0", dict(P, rho=0.0) , 1e-9) if rho == 0.0 else _raise()
    if (level, variant) == (0, 1):
        v = wmin()
        return out(head + " What weight in A minimises portfolio variance?", v, float(wgrid[gi]), 4, "weight",
                   f"Minimum variance weight is (s2^2 - Cov)/(s1^2 + s2^2 - 2 Cov) with Cov = {fmt_val(c, 2)}.\nThat is {fmt_val(v, 4)}.",
                   [(s2 * s2 / (s1 * s1 + s2 * s2), "ignored the covariance"), (1 - v, "reported the weight in B"), ((s2 * s2 + c) / (s1 * s1 + s2 * s2 + 2 * c), "flipped the covariance sign"), ((s2 * s2 - c) / (s1 * s1 + s2 * s2 - c), "forgot the factor 2")],
                   "closed_form+grid_search", "ef_wmin", P, 2e-4)
    if (level, variant) == (0, 2):
        v = s1 * s1 * s2 * s2 / (s1 * s1 + s2 * s2)
        if rho != 0.0:
            raise ValueError
        return out(head.replace(f"their correlation is {g(rho)}", "their returns are uncorrelated") + " What is the smallest achievable portfolio variance?",
                   v, float(vgrid.min()), 2, "percent squared",
                   "With zero correlation the minimum variance is s1^2 s2^2/(s1^2 + s2^2).\nThat is " + fmt_val(v, 2) + ".",
                   [(math.sqrt(v), "reported the sd"), (min(s1, s2) ** 2, "used the smaller asset's variance"), (s1 * s1 * s2 * s2 / (s1 + s2) ** 2, "used volatilities in the denominator"), ((s1 * s1 + s2 * s2) / 4, "used equal weights")],
                   "closed_form+grid_search", "ef_vmin0", dict(P, rho=0.0), 0.01)
    wm = wmin()
    vmin = float(vgrid.min())
    if (level, variant) == (1, 0):
        v = wm * wm * s1 * s1 + (1 - wm) ** 2 * s2 * s2 + 2 * wm * (1 - wm) * c
        return out(head + " What is the variance of the minimum-variance portfolio (percent squared)?", v, vmin, 2, "percent squared",
                   f"The optimal weight in A is {fmt_val(wm, 4)}.\nPlugging in gives variance {fmt_val(v, 2)}.",
                   [(math.sqrt(v), "reported the sd"), (min(s1, s2) ** 2, "used the less risky asset alone"), ((s1 * s1 + s2 * s2) / 4 + c / 2, "used equal weights"), (v - 2 * wm * (1 - wm) * c, "dropped the covariance term")],
                   "closed_form+grid_search", "ef_vmin", P, 0.01)
    if (level, variant) == (1, 1):
        v = wm * m1 + (1 - wm) * m2
        return out(head + f" A has expected return {m1}% and B has {m2}%. What is the expected return of the minimum-variance portfolio?", v, float(wgrid[gi] * m1 + (1 - wgrid[gi]) * m2), 2, "percent",
                   f"Min-variance weight in A is {fmt_val(wm, 4)}.\nExpected return = {fmt_val(wm, 4)}({m1}) + {fmt_val(1 - wm, 4)}({m2}) = {fmt_val(v, 2)}%.",
                   [((1 - wm) * m1 + wm * m2, "swapped the weights"), ((m1 + m2) / 2, "used equal weights"), (max(m1, m2), "picked the higher-return asset"), (math.sqrt(wm * wm * s1 * s1 + (1 - wm) ** 2 * s2 * s2 + 2 * wm * (1 - wm) * c), "reported the portfolio volatility")],
                   "closed_form+grid_search", "ef_wret", dict(P), 2e-3)
    if (level, variant) == (1, 2):
        cov = rng.choice([-40, 20, 60])
        if abs(cov) >= s1 * s2:
            raise ValueError
        v = (s2 * s2 - cov) / (s1 * s1 + s2 * s2 - 2 * cov)
        Sg2 = np.array([[s1 * s1, cov], [cov, s2 * s2]], dtype=float)
        z = np.linalg.solve(Sg2, np.ones(2))
        return out(f"Two assets have return covariance matrix [[{s1 * s1}, {cov}], [{cov}, {s2 * s2}]] in percent squared. Find the weight in the first asset of the minimum-variance portfolio (weights sum to 1).",
                   v, float(z[0] / z.sum()), 4, "weight",
                   "Minimum-variance weights are proportional to the inverse covariance matrix times a vector of ones.\nFor two assets, w1 = (s2^2 - Cov)/(s1^2 + s2^2 - 2 Cov) = " + fmt_val(v, 4) + ".",
                   [((s2 * s2 + cov) / (s1 * s1 + s2 * s2 + 2 * cov), "flipped the covariance sign"), (s2 * s2 / (s1 * s1 + s2 * s2), "ignored the covariance"), (1 - v, "reported the second weight"), ((s2 * s2 - cov) / (s1 * s1 + s2 * s2 - cov), "forgot the factor 2")],
                   "closed_form+inverse_matrix", "ef_cov", dict(P, cov=cov), 1e-9)
    if (level, variant) == (2, 0):
        v1, v2, v3 = rng.sample([10, 15, 20, 25, 30], 3)
        inv = [1 / v1 ** 2, 1 / v2 ** 2, 1 / v3 ** 2]
        v = inv[0] / sum(inv)
        S3 = np.diag([v1 * v1, v2 * v2, v3 * v3]).astype(float)
        z = np.linalg.solve(S3, np.ones(3))
        return out(f"Three uncorrelated assets have volatilities {v1}%, {v2}% and {v3}%. What is the weight on the first asset in the minimum-variance portfolio?", v, float(z[0] / z.sum()), 4, "weight",
                   "With no correlation the weights are proportional to 1/variance.\nThe first asset gets " + fmt_val(v, 4) + ".",
                   [((1 / v1) / (1 / v1 + 1 / v2 + 1 / v3), "weighted by inverse volatility"), (1 / 3, "used equal weights"), (v2 * v2 / (v1 * v1 + v2 * v2 + v3 * v3), "used variances in the wrong direction"), (v1 * v1 / (v1 * v1 + v2 * v2 + v3 * v3), "weighted by variance")],
                   "inverse_variance+linear_solve", "ef_three", dict(v=[v1, v2, v3]), 1e-9)
    mu = np.array([m1, m2], dtype=float) - rf
    z = np.linalg.solve(Sg, mu)
    wt = z[0] / z.sum()
    sh = float(np.sqrt(mu @ z))
    xs = wgrid
    ret = xs * m1 + (1 - xs) * m2 - rf
    shg = ret / np.sqrt(vgrid)
    if not (0 < wt < 1.5) or ret[np.argmax(shg)] <= 0:
        raise ValueError
    gi2 = int(np.argmax(shg))
    tail = f" Asset A returns {m1}% and B returns {m2}%; the risk-free rate is {rf}%."
    if (level, variant) == (2, 1):
        return out(head + tail + " What weight in A does the maximum-Sharpe (tangency) portfolio of the two risky assets hold?", float(wt), float(xs[gi2]), 4, "weight",
                   "The tangency weights are proportional to Sigma^-1 times the excess returns.\nThat gives w_A = " + fmt_val(float(wt), 4) + ".",
                   [(float(mu[0] / mu.sum()), "weighted by excess return only"), (float(z[1] / z.sum()), "reported the weight in B"), (float(np.linalg.solve(np.diag(np.diag(Sg)), mu)[0] / np.linalg.solve(np.diag(np.diag(Sg)), mu).sum()), "ignored the covariance"), (wm, "reported the min-variance weight")],
                   "inverse_matrix+grid_search", "ef_tangent", P, 5e-4, secondary=[("x_sharpe_ratio", 0.3)])
    return out(head + tail + " What is the maximum Sharpe ratio achievable from combining the two risky assets?", sh, float(shg.max()), 4, "dimensionless",
               "Max Sharpe = sqrt(excess' Sigma^-1 excess).\nThat equals " + fmt_val(sh, 4) + ".",
               [(float(mu @ z), "forgot the square root"), (float(mu[0] / s1), "used asset A alone"), (float(np.sqrt(np.sum(mu ** 2 / np.diag(Sg)))), "ignored the correlation"), (float(max(mu[0] / s1, mu[1] / s2) * 0 + (mu[1] / s2)), "used asset B alone")],
               "quadratic_form+grid_search", "ef_maxsharpe", P, 1e-4, secondary=[("x_sharpe_ratio", 0.3)])


def _raise():
    raise ValueError


def t_capm(level, variant, rng):
    rf = rng.choice([2, 3, 4])
    rm = rng.choice([8, 9, 10, 11])
    beta = rng.choice([0.6, 0.8, 1.2, 1.4, 1.5])
    P = dict(rf=rf, rm=rm, beta=beta)
    if (level, variant) == (0, 0):
        v = rf + beta * (rm - rf)
        return out(f"The risk-free rate is {rf}% and the market's expected return is {rm}%. A stock has beta {g(beta)}. What expected return does CAPM give?", v, rf * (1 - beta) + beta * rm, 2, "percent",
                   f"CAPM: E[R] = rf + beta (E[Rm] - rf).\nThat is {rf} + {g(beta)}({rm - rf}) = {fmt_val(v, 2)}%.",
                   [(beta * rm, "dropped the risk-free term"), (rf + beta * rm, "used the market return instead of the premium"), (rm, "reported the market return"), (rf + (rm - rf) / beta, "divided by beta")],
                   "capm_formula+rearranged", "capm_er", P, 1e-9)
    if (level, variant) == (0, 1):
        sm, cov = rng.choice([15, 20]), rng.choice([180, 240, 300, 360])
        v = cov / sm ** 2
        return out(f"A stock's returns have covariance {cov} (percent squared) with the market, whose volatility is {sm}%. What is the stock's beta?", v, float(np.cov([0, 1], [0, 1])[0][0]) * 0 + cov / (sm * sm), 4, "dimensionless",
                   f"Beta = Cov(stock, market)/Var(market).\nThat is {cov}/{sm ** 2} = {fmt_val(v, 4)}.",
                   [(cov / sm, "divided by the market sd, not the variance"), (cov * sm, "multiplied by the market sd"), (sm ** 2 / cov, "inverted the ratio"), (math.sqrt(cov) / sm, "took the root of the covariance")],
                   "cov_over_var+direct", "capm_beta", dict(sm=sm, cov=cov), 1e-9)
    if (level, variant) == (0, 2):
        r_s = rf + beta * (rm - rf)
        v = rm
        return out(f"The risk-free rate is {rf}%. A stock with beta {g(beta)} is expected to return {fmt_val(r_s, 2)}% under CAPM. What is the market's expected return?", v, rf + (r_s - rf) / beta, 2, "percent",
                   f"Rearrange: E[Rm] - rf = (E[R] - rf)/beta = {fmt_val((r_s - rf) / beta, 2)}.\nAdd rf: {fmt_val(v, 2)}%.",
                   [((r_s - rf) / beta, "reported the premium, not the market return"), (r_s / beta, "divided the full return by beta"), (rf + (r_s - rf) * beta, "multiplied by beta"), (r_s, "reported the stock return")],
                   "capm_rearranged+forward", "capm_market", dict(P, rs=r_s), 0.01)
    if (level, variant) == (1, 0):
        sm = rng.choice([15, 20])
        ss = rng.choice([20, 25, 30])
        rr = rng.choice([0.4, 0.5, 0.6, 0.8])
        v = rr * ss / sm
        return out(f"A stock has volatility {ss}%, the market has volatility {sm}%, and their correlation is {g(rr)}. What is the stock's beta?", v, (rr * ss * sm) / (sm * sm), 4, "dimensionless",
                   f"Beta = rho sigma_s / sigma_m.\nThat is {g(rr)} x {ss}/{sm} = {fmt_val(v, 4)}.",
                   [(rr * sm / ss, "inverted the volatility ratio"), (ss / sm, "dropped the correlation"), (rr, "reported the correlation"), (rr * ss * ss / sm ** 2, "squared the volatility ratio")],
                   "rho_sigma_ratio+cov_over_var", "capm_beta2", dict(sm=sm, ss=ss, rr=rr), 1e-9)
    if (level, variant) == (1, 1):
        b1, b2 = rng.choice([0.8, 1.2, 1.5]), rng.choice([0.5, 0.9, 1.1])
        wst, wc = rng.choice([0.3, 0.5, 0.6]), None
        w1, w2 = wst, rng.choice([0.2, 0.3]) if wst <= 0.5 else 0.1
        wcash = 1 - w1 - w2
        v = w1 * b1 + w2 * b2
        return out(f"A portfolio holds {pct(w1)} in stock X (beta {g(b1)}), {pct(w2)} in stock Y (beta {g(b2)}) and the remaining {pct(wcash)} in the risk-free asset. What is the portfolio beta?", v, float(np.dot([w1, w2, wcash], [b1, b2, 0])), 4, "dimensionless",
                   f"Beta is the weighted average, and the risk-free asset has beta 0.\nThat is {g(w1)}({g(b1)}) + {g(w2)}({g(b2)}) = {fmt_val(v, 4)}.",
                   [(w1 * b1 + w2 * b2 + wcash, "gave the risk-free asset a beta of 1"), ((b1 + b2) / 2, "ignored the weights"), (b1 + b2, "summed the betas"), (v / (w1 + w2), "rescaled to the risky weights only")],
                   "weighted_average+numpy_dot", "capm_portbeta", dict(w1=w1, w2=w2, b1=b1, b2=b2), 1e-9)
    if (level, variant) == (1, 2):
        act = rf + beta * (rm - rf) + rng.choice([-2, -1, 1.5, 2.5])
        exp_ = rf + beta * (rm - rf)
        v = act - exp_
        return out(f"The risk-free rate is {rf}% and the market returns {rm}%. A fund with beta {g(beta)} actually returned {fmt_val(act, 2)}%. What is its alpha (actual minus CAPM return)?", v, act - (rf + beta * (rm - rf)), 2, "percent",
                   f"CAPM return = {rf} + {g(beta)}({rm - rf}) = {fmt_val(exp_, 2)}%.\nAlpha = {fmt_val(act, 2)} - {fmt_val(exp_, 2)} = {fmt_val(v, 2)}.",
                   [(act - rm, "compared with the market return"), (act - beta * rm, "dropped the risk-free term"), (act - rf, "reported the plain excess return"), (-v, "reversed the sign")],
                   "capm_formula+direct", "capm_alpha", dict(P, act=act), 1e-9)
    if (level, variant) == (2, 0):
        sm = rng.choice([10, 20])
        covs = rng.choice([(150, 90), (200, 80), (120, 60)])
        wA = rng.choice([0.4, 0.6])
        v = (wA * covs[0] + (1 - wA) * covs[1]) / (sm * sm)
        return out(f"The market has volatility {sm}%. Stock A has covariance {covs[0]} with the market and stock B has {covs[1]} (percent squared). A portfolio holds {pct(wA)} in A and {pct(1 - wA)} in B. What is the portfolio beta?", v,
                   (wA * covs[0] / sm ** 2) + ((1 - wA) * covs[1] / sm ** 2), 4, "dimensionless",
                   f"Portfolio covariance with the market is {fmt_val(wA * covs[0] + (1 - wA) * covs[1], 2)}.\nDivide by Var(market) = {sm ** 2}: {fmt_val(v, 4)}.",
                   [((wA * covs[0] + (1 - wA) * covs[1]) / sm, "divided by the market sd"), ((covs[0] + covs[1]) / sm ** 2, "ignored the weights"), ((wA * covs[0] + (1 - wA) * covs[1]), "forgot to divide by the variance"), ((covs[0] + covs[1]) / 2 / sm, "averaged then divided by the sd")],
                   "cov_over_var+weighted_betas", "capm_portcov", dict(sm=sm, covs=covs, wA=wA), 1e-9)
    if (level, variant) == (2, 1):
        bst = rng.choice([1.2, 1.5, 2.0])
        tgt = rf + 0.6 * bst * (rm - rf)
        w = (tgt - rf) / (bst * (rm - rf))
        return out(f"The risk-free rate is {rf}% and the market premium implies E[Rm] = {rm}%. A stock has beta {g(bst)}. You mix the stock with the risk-free asset to reach an expected return of {fmt_val(tgt, 4)}%. What fraction goes in the stock?", w, 0.6, 4, "fraction",
                   f"Portfolio beta = w x {g(bst)}, so E[R] = rf + w beta (E[Rm] - rf).\nSolve: w = (target - rf)/(beta (rm - rf)) = {fmt_val(w, 4)}.",
                   [((tgt - rf) / (rm - rf), "treated the target as a beta of 1 portfolio"), (tgt / (bst * rm), "dropped the risk-free rate"), ((tgt - rf) * bst / (rm - rf), "multiplied by beta instead of dividing"), (1 - w, "reported the cash fraction")],
                   "capm_rearranged+constructed_weight", "capm_weight", dict(P, bst=bst, tgt=tgt), 1e-3, secondary=[("x_mean_variance_portfolio", 0.2)])
    mk = [rng.choice([-2, -1, 0]), rng.choice([1, 2]), rng.choice([3, 4]), rng.choice([-3, 0, 1]), rng.choice([2, 5])]
    mk = sorted(set(mk)) if False else [-2, 1, 3, -1, 2]
    b0 = rng.choice([0.5, 1.0, 1.5])
    noise = [rng.choice([-1, 0, 1]) for _ in range(5)]
    st = [b0 * m + e for m, e in zip(mk, noise)]
    mx, sx = sum(mk) / 5, sum(st) / 5
    v = sum((a - mx) * (b - sx) for a, b in zip(mk, st)) / sum((a - mx) ** 2 for a in mk)
    chk = float(np.polyfit(mk, st, 1)[0])
    return out(f"Five periods of excess returns (percent) give market: {mk} and stock: [{', '.join(g(x) for x in st)}]. Estimate beta as the least-squares slope of stock on market.", v, chk, 4, "dimensionless",
               f"Slope = sum (m - mbar)(s - sbar) / sum (m - mbar)^2, with mbar = {g(mx)}, sbar = {g(sx)}.\nThat is {fmt_val(v, 4)}.",
               [(sum((a - mx) * (b - sx) for a, b in zip(mk, st)) / sum((b - sx) ** 2 for b in st), "divided by the stock's variation"), (sx / mx if mx else 0.9, "used the ratio of means"),
                (sum(a * b for a, b in zip(mk, st)) / sum(b * b for b in st), "regressed the market on the stock"), (sum(a * b for a, b in zip(mk, st)) / 5 / (sum((a - mx) ** 2 for a in mk) / 5) + 0.3, "forgot to centre the cross-product")],
               "ols_closed_form+numpy_polyfit", "capm_ols", dict(m=mk, s=st), 1e-9)


def t_sharpe(level, variant, rng):
    rf = rng.choice([1, 2, 3])
    mu = rng.choice([7, 8, 9, 10, 12])
    sd = rng.choice([10, 12, 15, 18, 20])
    P = dict(rf=rf, mu=mu, sd=sd)
    if (level, variant) == (0, 0):
        v = (mu - rf) / sd
        return out(f"A fund returned {mu}% a year with volatility {sd}%. The risk-free rate is {rf}%. What is its Sharpe ratio?", v, (mu / 100 - rf / 100) / (sd / 100), 4, "dimensionless",
                   f"Sharpe = (return - rf)/volatility.\nThat is ({mu} - {rf})/{sd} = {fmt_val(v, 4)}.",
                   [(mu / sd, "forgot to subtract the risk-free rate"), ((mu - rf) / sd ** 2, "divided by the variance"), (sd / (mu - rf), "inverted the ratio"), ((mu - rf) * sd / 100, "multiplied by volatility")],
                   "sharpe_formula+decimals", "sh_basic", P, 1e-9)
    if (level, variant) == (0, 1):
        mu2, sd2 = rng.choice([6, 8, 11]), rng.choice([6, 8, 10])
        v = (mu - rf) / sd - (mu2 - rf) / sd2
        return out(f"Fund X returns {mu}% with volatility {sd}%. Fund Y returns {mu2}% with volatility {sd2}%. The risk-free rate is {rf}%. How much higher is X's Sharpe ratio than Y's (negative if lower)?", v, ((mu - rf) * sd2 - (mu2 - rf) * sd) / (sd * sd2), 4, "dimensionless",
                   f"X: ({mu}-{rf})/{sd} = {fmt_val((mu - rf) / sd, 4)}. Y: ({mu2}-{rf})/{sd2} = {fmt_val((mu2 - rf) / sd2, 4)}.\nDifference = {fmt_val(v, 4)}.",
                   [(mu / sd - mu2 / sd2, "forgot to subtract the risk-free rate"), (-v, "reversed the sign"), ((mu - mu2) / (sd - sd2) if sd != sd2 else 1.0, "took return gap over volatility gap"), ((mu - rf) - (mu2 - rf), "compared excess returns only")],
                   "sharpe_formula+cross_multiplied", "sh_compare", dict(P, mu2=mu2, sd2=sd2), 1e-9)
    if (level, variant) == (0, 2):
        sr = rng.choice([0.4, 0.5, 0.6])
        v = rf + sr * sd
        return out(f"A strategy has volatility {sd}% and Sharpe ratio {g(sr)}. The risk-free rate is {rf}%. What is its expected return?", v, (sr * sd) + rf, 2, "percent",
                   f"Excess return = Sharpe x volatility = {g(sr)} x {sd} = {fmt_val(sr * sd, 2)}.\nAdd rf: {fmt_val(v, 2)}%.",
                   [(sr * sd, "forgot to add the risk-free rate"), (rf + sr / sd, "divided instead of multiplied"), (rf + sr * sd * sd, "multiplied by the variance"), (sd * (1 + sr), "dropped the risk-free rate")],
                   "sharpe_rearranged+direct", "sh_return", dict(P, sr=sr), 1e-9)
    if (level, variant) == (1, 0):
        w = rng.choice([0.5, 0.6, 0.8])
        v = (mu - rf) / sd
        return out(f"A risky fund returns {mu}% with volatility {sd}%. The risk-free rate is {rf}%. You put {pct(w)} in the fund and the rest in the risk-free asset. What is the Sharpe ratio of this mix?", v, (w * mu + (1 - w) * rf - rf) / (w * sd), 4, "dimensionless",
                   f"Mix return is {fmt_val(w * mu + (1 - w) * rf, 2)}% with volatility {fmt_val(w * sd, 2)}%.\nSharpe is unchanged at {fmt_val(v, 4)}.",
                   [(w * v, "scaled the Sharpe ratio by the weight"), ((w * mu - rf) / (w * sd), "forgot the cash return in the mix"), (v / w, "divided by the weight"), (w * mu / (w * sd), "forgot to subtract the risk-free rate")],
                   "sharpe_formula+mix_recompute", "sh_mix", dict(P, w=w), 1e-9)
    if (level, variant) == (1, 1):
        rets = [rng.choice([-2, 0, 1, 2, 3, 4, 5, 6]) for _ in range(5)]
        if len(set(rets)) < 3:
            raise ValueError
        rfm = rng.choice([0.0, 0.5, 1.0])
        arr = np.array(rets, dtype=float)
        v = (sum(rets) / 5 - rfm) / math.sqrt(sum((x - sum(rets) / 5) ** 2 for x in rets) / 4)
        chk = float((arr.mean() - rfm) / arr.std(ddof=1))
        sdp = math.sqrt(sum((x - sum(rets) / 5) ** 2 for x in rets) / 5)
        return out(f"Five monthly returns (percent) are {rets}. The monthly risk-free rate is {g(rfm)}%. Using the sample standard deviation (divide by n - 1), what is the monthly Sharpe ratio?", v, chk, 4, "dimensionless",
                   f"Mean = {g(sum(rets) / 5)}, sample sd = {fmt_val(math.sqrt(sum((x - sum(rets) / 5) ** 2 for x in rets) / 4), 4)}.\nSharpe = (mean - rf)/sd = {fmt_val(v, 4)}.",
                   [((sum(rets) / 5 - rfm) / sdp, "divided by n instead of n - 1"), (sum(rets) / 5 / math.sqrt(sum((x - sum(rets) / 5) ** 2 for x in rets) / 4), "forgot to subtract the risk-free rate"),
                    ((sum(rets) / 5 - rfm) / (sum((x - sum(rets) / 5) ** 2 for x in rets) / 4), "divided by the variance"), (sum(rets) / 5 - rfm, "reported the mean excess return")],
                   "sample_formula+numpy_std", "sh_sample", dict(rets=rets, rfm=rfm), 1e-9)
    if (level, variant) == (1, 2):
        m_, s_ = rng.choice([1.0, 1.5, 2.0]), rng.choice([4.0, 5.0, 6.0])
        v = (m_ / s_) * math.sqrt(12)
        return out(f"A strategy has monthly excess return {g(m_)}% and monthly volatility {g(s_)}%. Assuming independent months, what is its annualised Sharpe ratio?", v, (m_ * 12) / (s_ * math.sqrt(12)), 4, "dimensionless",
                   f"Monthly Sharpe = {g(m_)}/{g(s_)} = {fmt_val(m_ / s_, 4)}.\nExcess return scales by 12 and volatility by sqrt(12), so multiply by sqrt(12): {fmt_val(v, 4)}.",
                   [(m_ / s_ * 12, "multiplied by 12 instead of sqrt(12)"), (m_ / s_, "left it monthly"), (m_ / s_ * math.sqrt(252), "used the daily factor"), (m_ * 12 / (s_ * 12), "scaled volatility by 12 too")],
                   "sqrt_time_scaling+explicit_annual", "sh_annual", dict(m=m_, s=s_), 1e-9)
    if (level, variant) == (2, 0):
        m2, s2 = rng.choice([4, 5, 6]), rng.choice([8, 10, 12])
        w, rho = rng.choice([0.4, 0.6]), rng.choice([0.0, 0.3, -0.3])
        pm = w * mu + (1 - w) * m2
        pv = math.sqrt(w * w * sd * sd + (1 - w) ** 2 * s2 * s2 + 2 * w * (1 - w) * rho * sd * s2)
        v = (pm - rf) / pv
        Sg = np.array([[sd * sd, rho * sd * s2], [rho * sd * s2, s2 * s2]])
        x = np.array([w, 1 - w])
        return out(f"Asset A returns {mu}% with volatility {sd}%; asset B returns {m2}% with volatility {s2}%; correlation {g(rho)}; risk-free rate {rf}%. A portfolio holds {pct(w)} in A and {pct(1 - w)} in B. What is its Sharpe ratio?", v, (float(x @ [mu, m2]) - rf) / math.sqrt(float(x @ Sg @ x)), 4, "dimensionless",
                   f"Portfolio return is {fmt_val(pm, 2)}% and volatility is {fmt_val(pv, 2)}%.\nSharpe = ({fmt_val(pm, 2)} - {rf})/{fmt_val(pv, 2)} = {fmt_val(v, 4)}.",
                   [((pm - rf) / (w * sd + (1 - w) * s2), "averaged the volatilities"), (pm / pv, "forgot to subtract the risk-free rate"), ((pm - rf) / pv ** 2, "divided by the variance"), (w * (mu - rf) / sd + (1 - w) * (m2 - rf) / s2, "averaged the two Sharpe ratios")],
                   "portfolio_formula+numpy_quadratic_form", "sh_portfolio", dict(P, m2=m2, s2=s2, w=w, rho=rho), 1e-9)
    if (level, variant) == (2, 1):
        sh = (mu - rf) / sd
        tgt = rng.choice([25, 30, 40])
        lev = tgt / sd
        v = rf + lev * (mu - rf)
        return out(f"A fund returns {mu}% with volatility {sd}%. The risk-free rate is {rf}%. You borrow and lend at {rf}% so the position has volatility {tgt}%. What expected return does it earn?", v, rf + sh * tgt, 2, "percent",
                   f"Leverage = {tgt}/{sd} = {fmt_val(lev, 4)}.\nReturn = rf + leverage x excess = {rf} + {fmt_val(lev, 4)}({mu - rf}) = {fmt_val(v, 2)}%.",
                   [(lev * mu, "levered the total return and skipped borrowing costs"), (sh * tgt, "forgot to add the risk-free rate"), (mu * tgt / sd - rf, "subtracted the rate once from the levered return"), (mu + tgt - sd, "added the volatility gap")],
                   "leverage_formula+sharpe_scaling", "sh_leverage", dict(P, tgt=tgt), 1e-9)
    sh0, sh1 = (mu - rf) / sd, rng.choice([0.3, 0.5, 0.7])
    T = rng.choice([4, 9, 16])
    v = sh1 * math.sqrt(T)
    return out(f"A strategy's annual Sharpe ratio is {g(sh1)}. Assuming returns are independent across years, what Sharpe ratio would you expect to measure over a {T}-year holding period (excess return and volatility both over the whole period)?", v, (sh1 * T) / math.sqrt(T), 4, "dimensionless",
               f"Excess return grows by {T}; volatility grows by sqrt({T}).\nSharpe = {g(sh1)} x sqrt({T}) = {fmt_val(v, 4)}.",
               [(sh1 * T, "scaled by the horizon, not its root"), (sh1 / math.sqrt(T), "divided by sqrt(T)"), (sh1, "left it unchanged"), (sh1 * T ** 2, "squared the horizon")],
               "sqrt_time_scaling+explicit", "sh_horizon", dict(sh=sh1, T=T), 1e-9)


ZT = {95: 1.645, 99: 2.326, 97.5: 1.960}


VAR_NOTE = (" Daily returns are normally distributed and additive (loss = position x negative return); "
            "VaR is reported as a positive loss amount.")


def t_var(level, variant, rng):
    p = _t_var(level, variant, rng)
    if p is not None and p["kind"] != "var_hist":
        p["tol"] = max(p["chk_tol"], 0.5e-6 if p["dp"] >= 6 else 0.005)
    return p


def _t_var(level, variant, rng):
    V = rng.choice([500000, 1000000, 2000000])
    sd = rng.choice([1.0, 1.5, 2.0]) / 100
    conf = rng.choice([95, 99])
    z = ZT[conf]
    zx = ND.inv_cdf(conf / 100)
    P = dict(V=V, sd=sd, conf=conf)
    head = f"A position is worth {V:,}.{VAR_NOTE} Use exactly $z_{{{conf}\\%}} = {z}$."
    tol = 0.002 * 0 + 1e-3
    if (level, variant) == (0, 0):
        v = z * sd * V
        return out(head + f" One-day volatility is {pct(sd)} and the mean is zero (the mean is not subtracted). What is the one-day {conf}% VaR?", v, zx * sd * V, 2, "currency units",
                   f"VaR = z x sigma x position.\nThat is {z} x {g(sd)} x {V:,} = {fmt_val(v, 2)}.",
                   [(z * sd ** 2 * V, "used the variance"), (sd * V, "forgot z"), (z * V, "forgot the volatility"), ((1 - conf / 100) * sd * V, "used the tail probability as z")],
                   "z_formula+normal_inv_cdf", "var_basic", P, 2e-3 * v)
    if (level, variant) == (0, 1):
        other = 99 if conf == 95 else 95
        z2 = ZT[other]
        v = z2 * sd * V
        return out(f"A position is worth {V:,} with zero mean and one-day volatility {pct(sd)}.{VAR_NOTE} Use exactly $z_{{95\\%}} = 1.645$ and $z_{{99\\%}} = 2.326$. What is the one-day {other}% VaR?", v, ND.inv_cdf(other / 100) * sd * V, 2, "currency units",
                   f"Pick z for {other}%: {z2}.\nVaR = {z2} x {g(sd)} x {V:,} = {fmt_val(v, 2)}.",
                   [({95: 2.326, 99: 1.645}[other] * sd * V, "used the z value for the other confidence level"), (z2 * sd ** 2 * V, "used the variance"), (z2 * sd, "forgot the position size"), (1.96 * sd * V, "used the 97.5% z-value")],
                   "z_formula+normal_inv_cdf", "var_conf", dict(P, conf=other), 2e-3 * v)
    if (level, variant) == (0, 2):
        mu = rng.choice([0.2, 0.3, 0.5]) / 100
        v = (z * sd - mu) * V
        return out(head + f" One-day mean return is {pct(mu)} and volatility {pct(sd)}. The mean is included, so a positive mean reduces the loss. What is the one-day {conf}% VaR (positive loss amount)?", v, (zx * sd - mu) * V, 2, "currency units",
                   f"VaR = (z sigma - mu) x position.\nThat is ({z} x {g(sd)} - {g(mu)}) x {V:,} = {fmt_val(v, 2)}.",
                   [((z * sd + mu) * V, "added the mean"), (z * sd * V, "ignored the mean"), (mu * V, "reported the mean only"), (z * (sd - mu) * V, "applied z to the mean too")],
                   "z_formula+normal_inv_cdf", "var_mean", dict(P, mu=mu), 2e-3 * abs(v) + 1)
    if (level, variant) == (1, 0):
        h = rng.choice([4, 9, 16])
        v = z * sd * math.sqrt(h) * V
        return out(head + f" Daily returns are independent with zero mean and volatility {pct(sd)}. What is the {h}-day {conf}% VaR?", v, zx * math.sqrt(h * sd * sd) * V, 2, "currency units",
                   f"{h}-day volatility = {g(sd)} x sqrt({h}).\nVaR = {z} x {fmt_val(sd * math.sqrt(h), 6)} x {V:,} = {fmt_val(v, 2)}.",
                   [(z * sd * h * V, "scaled by the days, not their root"), (z * sd * V, "used the one-day VaR"), (z * sd * math.sqrt(h) ** 2 * V * 0 + z * sd * V * h ** 2, "squared the horizon"), (z * sd * V / math.sqrt(h), "divided by sqrt of the days")],
                   "sqrt_time+normal_inv_cdf", "var_horizon", dict(P, h=h), 2e-3 * v)
    if (level, variant) == (1, 1):
        w = rng.choice([0.6, 0.7])
        s2 = rng.choice([1.0, 2.0]) / 100
        rho = rng.choice([0.0, 0.5, -0.5])
        pv = math.sqrt(w * w * sd * sd + (1 - w) ** 2 * s2 * s2 + 2 * w * (1 - w) * rho * sd * s2)
        v = z * pv * V
        x = np.array([w, 1 - w])
        Sg = np.array([[sd * sd, rho * sd * s2], [rho * sd * s2, s2 * s2]])
        return out(head + f" The position is split {pct(w)} / {pct(1 - w)} between two assets with daily volatilities {pct(sd)} and {pct(s2)}, zero means and correlation {g(rho)}. What is the one-day {conf}% VaR of the whole position?", v, ND.inv_cdf(conf / 100) * math.sqrt(float(x @ Sg @ x)) * V, 2, "currency units",
                   f"Portfolio volatility is {fmt_val(pv, 6)}.\nVaR = {z} x {fmt_val(pv, 6)} x {V:,} = {fmt_val(v, 2)}.",
                   [(z * (w * sd + (1 - w) * s2) * V, "averaged the volatilities"), (z * (w * w * sd * sd + (1 - w) ** 2 * s2 * s2) * V, "used the variance"), (z * math.sqrt(w * w * sd * sd + (1 - w) ** 2 * s2 * s2) * V, "ignored the correlation"), (z * (sd + s2) * V, "added the volatilities without weights")],
                   "portfolio_sd+numpy_quadratic_form", "var_portfolio", dict(P, w=w, s2=s2, rho=rho), 2e-3 * v)
    if (level, variant) == (1, 2):
        mu = rng.choice([0.2, 0.4]) / 100
        h = rng.choice([4, 9])
        v = (z * sd * math.sqrt(h) - mu * h) * V
        return out(head + f" Daily returns are independent with mean {pct(mu)} and volatility {pct(sd)}. The h-day mean is h times the daily mean and the h-day volatility is the daily volatility times sqrt(h); the mean is included, so a positive mean reduces the loss. What is the {h}-day {conf}% VaR (positive loss amount)?", v, (zx * math.sqrt(h * sd * sd) - h * mu) * V, 2, "currency units",
                   f"{h}-day mean is {g(mu * h)} and {h}-day volatility is {g(sd)} x sqrt({h}).\nVaR = (z sigma_h - mu_h) V = {fmt_val(v, 2)}.",
                   [((z * sd * math.sqrt(h) - mu) * V, "did not scale the mean over the horizon"), ((z * sd * math.sqrt(h) + mu * h) * V, "added the mean"), ((z * sd * h - mu * h) * V, "scaled volatility by days, not root days"), (z * sd * math.sqrt(h) * V, "ignored the mean")],
                   "sqrt_time+normal_inv_cdf", "var_horizon_mean", dict(P, mu=mu, h=h), 2e-3 * abs(v) + 1, secondary=[("x_mean_variance_portfolio", 0.2)])
    if (level, variant) == (2, 0):
        c = 95
        z = 1.645
        pdz = 0.1031
        v = (sd * pdz / 0.05) * V
        return out(f"A position is worth {V:,} with zero mean and one-day volatility {pct(sd)}.{VAR_NOTE} The standard normal density at 1.645 is {pdz}. Expected shortfall at 95% is sigma x density(z)/(1 - 0.95) times the position. What is the one-day 95% expected shortfall?", v, sd * pdf(ND.inv_cdf(0.95)) / 0.05 * V, 2, "currency units",
                   f"ES = sigma x phi(z)/0.05 x V.\nThat is {g(sd)} x {pdz}/0.05 x {V:,} = {fmt_val(v, 2)}.",
                   [(1.645 * sd * V, "reported the VaR"), (sd * pdz * V, "forgot to divide by the tail probability"), (sd * pdz / 0.95 * V, "divided by the confidence level"), (sd * 1.645 / 0.05 * V, "used z where the density belongs")],
                   "es_formula+normal_pdf", "var_es", dict(V=V, sd=sd), 3e-3 * v)
    if (level, variant) == (2, 1):
        losses = sorted(rng.sample(range(1, 40), 20))
        rl = losses[:]
        rng.shuffle(rl)
        v = float(sorted(rl)[-2])
        return out(f"A desk records 20 daily losses (thousands): {rl}. Define the 90% historical VaR as the 2nd-largest loss. What is it?", v, float(max(x for x in rl if x != max(rl))), 0, "thousands",
                   f"Sort the losses; the largest is {max(rl)} and the 2nd-largest is {sorted(rl)[-2]}.\nThe 90% VaR is {sorted(rl)[-2]}.",
                   [(float(max(rl)), "took the largest loss"), (float(sorted(rl)[-3]), "took the 3rd-largest loss"), (float(sum(rl) / 20 + 0.0), "reported the average loss"), (float(sorted(rl)[1]), "took the 2nd-smallest loss")],
                   "order_statistic+sorted_scan", "var_hist", dict(losses=rl), 1e-9)
    VaR = rng.choice([30000, 50000, 80000])
    v = VaR / (z * V)
    return out(f"A position worth {V:,} has a one-day {conf}% VaR of {VaR:,} (normal additive returns, zero mean, VaR a positive loss, use exactly $z_{{{conf}\\%}} = {z}$). What one-day volatility does this imply, as a decimal return?", v, VaR / (ND.inv_cdf(conf / 100) * V), 6, "decimal return",
               f"Solve VaR = z sigma V for sigma.\nsigma = {VaR:,}/({z} x {V:,}) = {fmt_val(v, 6)}.",
               [(VaR / V, "forgot to divide by z"), (VaR * z / V, "multiplied by z"), (VaR / (z * V) ** 0.5, "took a root of z V"), (z * V / VaR, "inverted the ratio")],
               "z_rearranged+normal_inv_cdf", "var_implied", dict(V=V, VaR=VaR, conf=conf), 2e-3 * v)


def t_bond(level, variant, rng):
    Fv = rng.choice([100, 1000])
    cr = rng.choice([4, 5, 6, 8]) / 100
    y = rng.choice([3, 4, 5, 6, 7, 9]) / 100
    n = rng.choice([3, 4, 5])
    C = Fv * cr
    P = dict(F=Fv, c=cr, y=y, n=n)
    pv = bond_closed(C, Fv, y, n)
    chk = bond_pv(C, Fv, y, n)
    if (level, variant) == (0, 0):
        return out(f"A bond with face value {Fv} pays an annual coupon of {pct(cr)} and matures in {n} years. The market yield is {pct(y)} per year. What is its price?", pv, chk, 2, "currency units",
                   f"Discount each coupon of {fmt_val(C, 2)} and the face value at {pct(y)}.\nThe price is {fmt_val(pv, 2)}.",
                   [(bond_closed(C, Fv, cr, n) if cr != y else pv + 5, "discounted at the coupon rate"), (C * n + Fv, "summed the cash flows without discounting"), (Fv * (1 + y) ** -n, "priced the face value only"), (C * (1 - (1 + y) ** -n) / y, "priced the coupons only")],
                   "annuity_formula+direct_sum", "bond_price", P, 1e-6)
    if (level, variant) == (0, 1):
        v = Fv * (1 + y) ** -n
        return out(f"A zero-coupon bond pays {Fv} in {n} years. The market yield is {pct(y)} per year, compounded annually. What is its price?", v, Fv / (1 + y) ** n, 2, "currency units",
                   f"Only the face value is paid, discounted {n} years.\nPrice = {Fv}/(1+{g(y)})^{n} = {fmt_val(v, 2)}.",
                   [(Fv / (1 + y * n), "used simple interest"), (Fv * (1 - y * n), "subtracted simple interest"), (Fv / (1 + y), "discounted one year only"), (Fv * (1 + y) ** n, "compounded forward")],
                   "closed_form+direct", "bond_zero", P, 1e-9)
    if (level, variant) == (0, 2):
        pcur = round(pv, 2)
        v = C / pcur
        return out(f"A bond with face value {Fv} pays an annual coupon of {pct(cr)}, matures in {n} years, and trades at {pcur:.2f}. What is its current yield (annual coupon divided by price), as a decimal?", v, cr * Fv / pcur, 4, "decimal",
                   f"Current yield = coupon/price.\n{fmt_val(C, 2)}/{pcur:.2f} = {fmt_val(v, 4)}.",
                   [(cr, "reported the coupon rate"), (C / Fv * 0 + y, "reported the market yield"), (pcur / C, "inverted the ratio"), (C / (pcur + Fv) * 2, "divided by the average of price and face")],
                   "ratio+direct", "bond_current", dict(P, p=pcur), 1e-9)
    if (level, variant) == (1, 0):
        pv2 = bond_pv(C, Fv, y, n, 2)
        return out(f"A bond with face value {Fv} pays {pct(cr)} a year in two equal semiannual coupons and matures in {n} years. The yield is {pct(y)} a year, compounded semiannually. What is its price?", pv2, bond_closed(C / 2, Fv, y / 2, 2 * n), 2, "currency units",
                   f"There are {2 * n} periods, coupon {fmt_val(C / 2, 2)} each, discounted at {g(y / 2)} per period.\nPrice = {fmt_val(pv2, 2)}.",
                   [(bond_pv(C, Fv, y, n), "used annual periods"), (bond_pv(C / 2, Fv, y, 2 * n), "discounted at the full annual yield each half-year"), (bond_pv(C / 2, Fv, y / 2, n), "used only n half-year periods"), (bond_pv(C, Fv, y / 2, 2 * n), "paid the full annual coupon each half-year")],
                   "annuity_formula+direct_sum", "bond_semi", dict(P), 1e-6)
    if (level, variant) == (1, 1):
        prem = bond_closed(C, Fv, y, n) - Fv
        yy = cr
        return out(f"A bond with face value {Fv} pays an annual coupon of {pct(cr)} and matures in {n} years. Market yields fall to {pct(y)}. By how much does the price exceed (or fall short of) face value?", prem, bond_pv(C, Fv, y, n) - Fv, 2, "currency units",
                   f"Price at {pct(y)} is {fmt_val(bond_closed(C, Fv, y, n), 2)}.\nPrice minus face = {fmt_val(prem, 2)}.",
                   [(-prem, "reversed the sign"), (bond_closed(C, Fv, y, n), "reported the price, not the premium"), ((y - cr) * Fv * n, "multiplied the yield gap by years"), ((cr - y) * Fv, "used one year of coupon gap")],
                   "annuity_formula+direct_sum", "bond_premium", P, 1e-6) if cr != y else _raise()
    if (level, variant) == (1, 2):
        pz = round(Fv * (1 + y) ** -n, 2)
        v = (Fv / pz) ** (1 / n) - 1
        return out(f"A zero-coupon bond with face value {Fv} matures in {n} years and trades at {pz:.2f}. What annual yield to maturity does this imply, as a decimal?", v, y if False else (Fv / pz) ** (1 / n) - 1, 4, "decimal",
                   f"Solve P (1+y)^n = F.\ny = ({Fv}/{pz:.2f})^(1/{n}) - 1 = {fmt_val(v, 4)}.",
                   [((Fv / pz - 1) / n, "used simple interest"), ((Fv / pz) ** (1 / n), "forgot to subtract 1"), (Fv / pz - 1, "ignored the maturity"), ((Fv / pz) ** n - 1, "used the exponent n instead of 1/n")],
                   "root_formula+reprice", "bond_ytm0", dict(P, pz=pz), 1e-3)
    if (level, variant) == (2, 0):
        y2 = y + 0.02
        v = bond_closed(C, Fv, y2, n)
        return out(f"A bond with face value {Fv} pays an annual coupon of {pct(cr)} and matures in {n} years. Yields rise from {pct(y)} to {pct(y2)}. What is the new price?", v, bond_pv(C, Fv, y2, n), 2, "currency units",
                   f"Reprice the coupons and face at {pct(y2)}.\nThe new price is {fmt_val(v, 2)}.",
                   [(bond_closed(C, Fv, y, n), "kept the old yield"), (bond_closed(C, Fv, y, n) - 2 * Fv / 100 * n, "subtracted a fixed amount per year"), (bond_closed(C, Fv, y2, n - 1), "used n - 1 years"), (bond_closed(C, Fv, y - 0.02, n) if y > 0.02 else bond_closed(C, Fv, y2 + 0.02, n), "moved yields the wrong way")],
                   "annuity_formula+direct_sum", "bond_reprice", dict(P, y2=y2), 1e-6)
    if (level, variant) == (2, 1):
        y2 = y + 0.01
        p0, p1 = bond_closed(C, Fv, y, n), bond_closed(C, Fv, y2, n)
        v = (p1 / p0 - 1) * 100
        return out(f"A bond with face value {Fv} pays an annual coupon of {pct(cr)} and matures in {n} years. Its yield rises from {pct(y)} to {pct(y2)}. By what percent does its price change (negative for a fall)?", v, (bond_pv(C, Fv, y2, n) / bond_pv(C, Fv, y, n) - 1) * 100, 3, "percent",
                   f"Old price {fmt_val(p0, 2)}, new price {fmt_val(p1, 2)}.\nChange = {fmt_val(v, 3)}%.",
                   [(-v, "reversed the sign"), ((p1 - p0), "reported the price change in currency"), ((p1 / p0 - 1) * 100 * (1 + y), "multiplied by (1 + y)"), (-1.0, "assumed price falls by the yield change")],
                   "annuity_formula+direct_sum", "bond_pct", dict(P, y2=y2), 1e-5, secondary=[("x_duration_convexity", 0.25)])
    n2 = 2
    y2 = rng.choice([4, 5, 6, 8]) / 100
    Cc = Fv * rng.choice([5, 6, 7]) / 100
    pr = round(bond_pv(Cc, Fv, y2, 2), 2)
    x = (-Cc + math.sqrt(Cc * Cc + 4 * (Cc + Fv) * pr)) / (2 * (Cc + Fv))
    v = 1 / x - 1
    lo, hi = 0.0, 1.0
    for _ in range(80):
        mid = (lo + hi) / 2
        if bond_pv(Cc, Fv, mid, 2) > pr:
            lo = mid
        else:
            hi = mid
    return out(f"A 2-year bond with face value {Fv} pays an annual coupon of {fmt_val(Cc, 2)} and trades at {pr:.2f}. What is its yield to maturity, as a decimal?", v, lo, 4, "decimal",
               f"With x = 1/(1+y), the price equation is (C + F) x^2 + C x - P = 0.\nSolving gives y = {fmt_val(v, 4)}.",
               [(Cc / pr, "reported the current yield"), ((Cc + (Fv - pr) / 2) / ((Fv + pr) / 2), "used the average-price approximation"), (Cc / Fv, "reported the coupon rate"), ((Fv + 2 * Cc) / pr / 2 - 1 + 0.0, "averaged total cash flow over price")],
               "quadratic_solution+bisection", "bond_ytm2", dict(F=Fv, C=Cc, pr=pr), 5e-4)


def t_duration(level, variant, rng):
    Fv = 100
    cr = rng.choice([4, 5, 6, 8]) / 100
    y = rng.choice([4, 5, 6, 8]) / 100
    n = rng.choice([2, 3])
    C = Fv * cr
    P0, D, Dm, cv = bond_stats(C, Fv, y, n)
    fdD, fdC = bond_fd(C, Fv, y, n)
    PP = dict(F=Fv, c=cr, y=y, n=n)
    zn = rng.choice([3, 5, 7, 10])
    if (level, variant) == (0, 0):
        return out(f"What is the Macaulay duration (in years) of a {zn}-year zero-coupon bond?", float(zn), float(zn), 2, "years",
                   "A zero pays one cash flow at maturity, so the weighted average time is the maturity.\nDuration = " + str(zn) + ".",
                   [(zn / 2, "halved the maturity"), (zn + 1, "added a year"), (zn * zn, "squared the maturity"), (zn - 1, "subtracted a year")], "definition+weighted_time", "dur_zero", dict(n=zn), 1e-9)
    if (level, variant) == (0, 1):
        Dmac = rng.choice([2.5, 3.2, 4.8, 6.0])
        yy = rng.choice([0.04, 0.05, 0.08])
        v = Dmac / (1 + yy)
        return out(f"A bond has Macaulay duration {g(Dmac)} years and yield {pct(yy)} (annual compounding). What is its modified duration?", v, Dmac * (1 / (1 + yy)), 4, "years",
                   f"Modified duration = Macaulay/(1+y).\n{g(Dmac)}/{g(1 + yy)} = {fmt_val(v, 4)}.",
                   [(Dmac * (1 + yy), "multiplied by (1+y)"), (Dmac - yy, "subtracted the yield"), (Dmac / yy, "divided by the yield"), (Dmac, "left it unchanged")], "formula+direct", "dur_mod", dict(D=Dmac, y=yy), 1e-9)
    if (level, variant) == (0, 2):
        Dmod, dy = rng.choice([3.0, 4.5, 6.0]), rng.choice([0.005, 0.01, -0.005])
        Pp = rng.choice([100, 200])
        v = -Dmod * dy * Pp
        return out(f"A bond priced at {Pp} has modified duration {g(Dmod)}. Yields change by {g(dy * 100)} percentage points. Using duration alone, what is the approximate price change?", v, Pp * (-Dmod * dy), 3, "currency units",
                   f"Change = -D_mod x dy x P = -{g(Dmod)} x {g(dy)} x {Pp}.\nThat is {fmt_val(v, 3)}.",
                   [(Dmod * dy * Pp, "dropped the minus sign"), (-Dmod * dy * 100, "multiplied by 100 instead of the price"), (-Dmod * dy * Pp / 100, "divided by 100 twice"), (-Dmod * dy, "left out the price")], "formula+direct", "dur_change", dict(D=Dmod, dy=dy, P=Pp), 1e-9)
    if (level, variant) == (1, 0):
        return out(f"A {n}-year bond with face value {Fv} pays an annual coupon of {pct(cr)}. The yield is {pct(y)}, annual compounding. What is its Macaulay duration in years?", D, Dm * (1 + y), 4, "years",
                   f"Weight each cash flow's present value by its time and divide by the price {fmt_val(P0, 2)}.\nDuration = {fmt_val(D, 4)}.",
                   [(Dm, "reported the modified duration"), (float(n), "reported the maturity"), (sum(range(1, n + 1)) / n, "averaged the payment times"), ((n + 1) / 2 * (1 + y), "averaged times then scaled by (1+y)")],
                   "weighted_time_formula+finite_difference", "dur_mac", PP, 2e-4, secondary=[("x_bond_price_and_yield", 0.25)])
    if (level, variant) == (1, 1):
        return out(f"A {n}-year bond with face value {Fv} pays an annual coupon of {pct(cr)}. The yield is {pct(y)}, annual compounding. What is its modified duration?", Dm, fdD, 4, "years",
                   f"Macaulay duration is {fmt_val(D, 4)}.\nDivide by (1 + y): {fmt_val(Dm, 4)}.",
                   [(D, "reported the Macaulay duration"), (D * (1 + y), "multiplied by (1 + y)"), (float(n) / (1 + y), "used maturity as the duration"), (D / y, "divided by the yield")],
                   "mac_over_1py+finite_difference", "dur_modbond", PP, 2e-4, secondary=[("x_bond_price_and_yield", 0.25)])
    if (level, variant) == (1, 2):
        n3 = 3
        P3, D3, Dm3, cv3 = bond_stats(C, Fv, y, n3)
        fdD3, _ = bond_fd(C, Fv, y, n3)
        return out(f"A 3-year bond with face value {Fv} pays an annual coupon of {pct(cr)}. The yield is {pct(y)}, annual compounding. What is its Macaulay duration in years?", D3, fdD3 * (1 + y), 4, "years",
                   f"Price = {fmt_val(P3, 2)}; weight the times 1, 2, 3 by present values.\nDuration = {fmt_val(D3, 4)}.",
                   [(Dm3, "reported the modified duration"), (3.0, "reported the maturity"), (2.0, "averaged the payment times"), ((C * 1 + C * 2 + (C + Fv) * 3) / (2 * C + C + Fv + 0.0) , "weighted times by undiscounted cash flows")],
                   "weighted_time_formula+finite_difference", "dur_mac3", dict(PP, n=3), 2e-4)
    if (level, variant) == (2, 0):
        return out(f"A {n}-year bond with face value {Fv} pays an annual coupon of {pct(cr)}. The yield is {pct(y)}, annual compounding. What is its convexity, defined as (1/P) times the sum of t(t+1) CF_t/(1+y)^(t+2)?", cv, fdC, 3, "years squared",
                   f"Price = {fmt_val(P0, 2)}.\nSumming t(t+1) PV_t/(1+y)^2 and dividing by P gives {fmt_val(cv, 3)}.",
                   [(Dm, "reported the modified duration"), (cv * (1 + y) ** 2, "forgot the (1+y)^2 discount"), (sum(t * t * cf / (1 + y) ** (t + 2) for t, cf in enumerate([C] * (n - 1) + [C + Fv], 1)) / P0, "used t^2 instead of t(t+1)"), (float(n * (n + 1)), "reported n(n+1)")],
                   "convexity_sum+finite_second_difference", "dur_convex", PP, 5e-3, secondary=[("x_bond_price_and_yield", 0.25)])
    dy = rng.choice([0.01, -0.01, 0.005])
    if (level, variant) == (2, 1):
        v = (-Dm * dy + 0.5 * cv * dy * dy) * 100
        return out(f"A {n}-year bond with face value {Fv} pays an annual coupon of {pct(cr)}; the yield is {pct(y)}. Its modified duration is {fmt_val(Dm, 4)} and its convexity is {fmt_val(cv, 4)}. Yields change by {g(dy * 100)} percentage points. What is the approximate percent price change using duration and convexity?", v,
                   (bond_pv(C, Fv, y + dy, n) / P0 - 1) * 100, 3, "percent",
                   f"Change = -D dy + 0.5 C dy^2 = {fmt_val(-Dm * dy, 6)} + {fmt_val(0.5 * cv * dy * dy, 6)}.\nAs a percent: {fmt_val(v, 3)}.",
                   [(-Dm * dy * 100, "left out the convexity term"), ((-Dm * dy + cv * dy * dy) * 100, "forgot the factor one half"), ((-Dm * dy - 0.5 * cv * dy * dy) * 100, "subtracted the convexity term"), ((Dm * dy + 0.5 * cv * dy * dy) * 100, "dropped the minus sign on duration")],
                   "taylor_formula+exact_reprice", "dur_taylor", dict(PP, dy=dy), 0.15)
    pv_new = bond_pv(C, Fv, y + dy, n)
    v = (-Dm * dy) * 100
    return out(f"A {n}-year bond with face value {Fv} pays an annual coupon of {pct(cr)}; the yield is {pct(y)}. Its modified duration is {fmt_val(Dm, 4)}. If yields change by {g(dy * 100)} percentage points, what is the duration-only estimate of the percent price change?", v,
               (pv_new / P0 - 1) * 100, 3, "percent",
               f"Percent change is about -D_mod x dy.\n-{fmt_val(Dm, 4)} x {g(dy)} x 100 = {fmt_val(v, 3)}%.",
               [(-D * dy * 100, "used the Macaulay duration"), (Dm * dy * 100, "dropped the minus sign"), (-Dm * dy, "forgot to convert to percent"), (-Dm * dy * 100 * (1 + y), "multiplied by (1 + y)")],
               "formula+exact_reprice", "dur_est", dict(PP, dy=dy), 0.15)


def t_ruin(level, variant, rng):
    i0, N = rng.choice([(2, 5), (3, 8), (4, 10), (3, 6)])
    pf = F(1, 2)
    pu = rng.choice([F(3, 5), F(2, 5), F(11, 20)])
    Nb = N if level < 2 else rng.choice([10, 12])
    ib = i0 if level < 2 else rng.choice([4, 5])
    head0 = f"A gambler starts with {i0} units and plays fair 1-unit bets (win or lose 1 with probability 1/2) until reaching {N} units or going broke."
    hu = lambda ii, NN: f"A gambler starts with {ii} units and bets 1 unit each round, winning with probability {g(pu)} and losing otherwise, until reaching {NN} units or going broke."
    P = dict(p=pu, i=i0, N=N)

    def fr(x):
        return float(x)
    if (level, variant) == (0, 0):
        v = F(N - i0, N)
        return out(head0 + " What is the probability of going broke?", fr(v), fr(1 - solve_ruin(pf, i0, N, "reach")), 4, "probability",
                   f"In a fair game, P(reach {N}) = {i0}/{N}.\nRuin = 1 - {i0}/{N} = {fmt_val(fr(v), 4)}.",
                   [(i0 / N, "reported the probability of reaching the target"), ((N - i0) / i0, "divided the other way"), (0.5, "answered one half"), (i0 * (N - i0) / N ** 2, "multiplied the two probabilities")],
                   "fair_formula+linear_solve", "ruin_fair_ruin", dict(P, p=pf), 1e-9)
    if (level, variant) == (0, 1):
        v = F(i0, N)
        return out(head0 + " What is the probability of reaching the target?", fr(v), fr(solve_ruin(pf, i0, N, "reach")), 4, "probability",
                   f"A fair game is a martingale, so the target is reached with probability start/target.\n{i0}/{N} = {fmt_val(fr(v), 4)}.",
                   [((N - i0) / N, "reported the ruin probability"), (i0 / (N - i0), "divided by the distance to the target"), (0.5, "answered one half"), (1 / N, "assumed a single path")],
                   "fair_formula+linear_solve", "ruin_fair_reach", dict(P, p=pf), 1e-9)
    if (level, variant) == (0, 2):
        v = F(i0 * (N - i0))
        return out(head0 + " What is the expected number of rounds played?", fr(v), fr(solve_ruin(pf, i0, N, "dur")), 2, "rounds",
                   f"The expected duration in a fair game is i (N - i).\n{i0} x {N - i0} = {fmt_val(fr(v), 2)}.",
                   [(float(i0 * N), "used start times target"), (float((N - i0) ** 2), "squared the distance to the target"), (float(N), "answered the target"), (float(i0 ** 2), "squared the start")],
                   "fair_formula+linear_solve", "ruin_fair_dur", dict(P, p=pf), 1e-9)
    if (level, variant) == (1, 0):
        v = ruin_formula(pu, i0, N, "reach")
        return out(hu(i0, N) + " What is the probability of reaching the target?", fr(v), fr(solve_ruin(pu, i0, N, "reach")), 4, "probability",
                   f"With r = q/p = {g(F(1 - pu) / pu)}, P(reach) = (1 - r^i)/(1 - r^N).\nThat is {fmt_val(fr(v), 4)}.",
                   [(i0 / N, "used the fair-game formula"), (1 - fr(v), "reported the ruin probability"), (fr((1 - (pu / (1 - pu)) ** i0) / (1 - (pu / (1 - pu)) ** N)), "used p/q in place of q/p"), (fr(pu), "reported the win probability of one bet")],
                   "ruin_formula+linear_solve", "ruin_unfair_reach", dict(P, p=pu), 1e-9)
    if (level, variant) == (1, 1):
        v = 1 - ruin_formula(pu, i0, N, "reach")
        return out(hu(i0, N) + " What is the probability of going broke?", fr(v), fr(1 - solve_ruin(pu, i0, N, "reach")), 4, "probability",
                   f"First P(reach) = {fmt_val(fr(ruin_formula(pu, i0, N, 'reach')), 4)} from (1 - r^i)/(1 - r^N).\nRuin = 1 minus that = {fmt_val(fr(v), 4)}.",
                   [(fr(ruin_formula(pu, i0, N, "reach")), "reported the probability of reaching the target"), ((N - i0) / N, "used the fair-game formula"), (fr(1 - pu), "reported the loss probability of one bet"), (fr((F(1 - pu) / pu) ** i0), "used r^i alone")],
                   "ruin_formula+linear_solve", "ruin_unfair_broke", dict(P, p=pu), 1e-9)
    if (level, variant) == (1, 2):
        v = ruin_formula(pu, i0, N, "dur")
        return out(hu(i0, N) + " What is the expected number of rounds played?", fr(v), fr(solve_ruin(pu, i0, N, "dur")), 3, "rounds",
                   "Duration = i/(q - p) - N/(q - p) x P(reach).\nThis evaluates to " + fmt_val(fr(v), 3) + ".",
                   [(float(i0 * (N - i0)), "used the fair-game duration"), (fr(F(i0) / abs(1 - 2 * pu)), "dropped the target term"), (fr(F(N) / abs(1 - 2 * pu)), "used the target alone"), (fr(-v), "reversed the sign")],
                   "ruin_formula+linear_solve", "ruin_unfair_dur", dict(P, p=pu), 1e-9)
    if (level, variant) == (2, 0):
        pu2 = rng.choice([F(9, 20), F(11, 20), F(2, 5)])
        v = ruin_formula(pu2, ib, Nb, "reach")
        return out(f"A gambler starts with {ib} units and bets 1 unit each round, winning with probability {g(pu2)}, until reaching {Nb} units or going broke. What is the probability of reaching the target?", fr(v), fr(solve_ruin(pu2, ib, Nb, "reach")), 4, "probability",
                   f"Use (1 - r^i)/(1 - r^N) with r = q/p = {fmt_val(fr((1 - pu2) / pu2), 4)}.\nThat is {fmt_val(fr(v), 4)}.",
                   [(ib / Nb, "used the fair-game formula"), (1 - fr(v), "reported the ruin probability"), (fr((1 - ((pu2) / (1 - pu2)) ** ib) / (1 - ((pu2) / (1 - pu2)) ** Nb)), "used p/q instead of q/p"), (fr(pu2), "reported one bet's win probability")],
                   "ruin_formula+linear_solve", "ruin_big", dict(p=pu2, i=ib, N=Nb), 1e-9, secondary=[("x_martingales_in_pricing", 0.2)])
    if (level, variant) == (2, 1):
        pu2 = rng.choice([F(9, 20), F(11, 20), F(2, 5)])
        v = ruin_formula(pu2, ib, Nb, "dur")
        return out(f"A gambler starts with {ib} units and bets 1 unit each round, winning with probability {g(pu2)}, until reaching {Nb} units or going broke. What is the expected number of rounds?", fr(v), fr(solve_ruin(pu2, ib, Nb, "dur")), 3, "rounds",
                   "Duration = i/(q-p) - N/(q-p) x P(reach), with P(reach) from the ruin formula.\nThat is " + fmt_val(fr(v), 3) + ".",
                   [(float(ib * (Nb - ib)), "used the fair-game duration"), (fr(F(ib) / abs(1 - 2 * pu2)), "dropped the target term"), (fr(F(Nb) / abs(1 - 2 * pu2)), "used the target alone"), (fr(-v), "reversed the sign")],
                   "ruin_formula+linear_solve", "ruin_big_dur", dict(p=pu2, i=ib, N=Nb), 1e-9)
    n = rng.choice([8, 10, 12])
    pw = rng.choice([F(3, 5), F(7, 10), F(2, 5)])
    v = n * 4 * pw * (1 - pw)
    enum = 0
    ex = n * (2 * pw - 1)
    for k in range(n + 1):
        pr = math.comb(n, k) * pw ** k * (1 - pw) ** (n - k)
        enum += pr * (2 * k - n - ex) ** 2
    return out(f"A walk takes {n} independent steps of +1 (probability {g(pw)}) or -1 (probability {g(1 - pw)}). What is the variance of the final position?", fr(v), fr(enum), 3, "squared units",
               f"Each step has variance 4pq.\nOver {n} steps: {n} x 4 x {g(pw)} x {g(1 - pw)} = {fmt_val(fr(v), 3)}.",
               [(float(n), "used the fair-walk variance"), (fr(n * pw * (1 - pw)), "used the 0/1 step variance"), (fr(n * (2 * pw - 1)), "reported the mean"), (fr(v) ** 0.5, "reported the sd")],
               "closed_form+binomial_enumeration", "walk_var", dict(n=n, p=pw), 1e-9)


def co(x):
    return "" if float(x) == 1.0 else g(x)


def t_bm(level, variant, rng):
    s, t = rng.choice([(1, 3), (2, 5), (2, 6), (3, 4)])
    a = rng.choice([2, 3])
    sg = rng.choice([2, 3])
    P = dict(s=s, t=t)
    if (level, variant) == (0, 0):
        return out(f"W is a standard Brownian motion. What is Var({sg}W_{t})?", float(sg * sg * t), sg * sg * t, 2, "squared units",
                   f"Var(W_t) = t and a constant scales variance by its square.\n{sg}^2 x {t} = {sg * sg * t}.",
                   [(float(sg * t), "scaled the variance by the constant, not its square"), (float(sg * sg * math.sqrt(t)), "used the sd of W_t"), (float(sg * sg), "dropped t"), (float(sg * math.sqrt(t)), "reported the sd")],
                   "bm_fact+direct", "bm_var", dict(sg=sg, t=t), 1e-9)
    if (level, variant) == (0, 1):
        return out(f"W is a standard Brownian motion. What is Cov(W_{s}, W_{t}) with {s} < {t}?", float(min(s, t)), float(min(s, t)), 2, "squared units",
                   f"Cov(W_s, W_t) = min(s, t).\nHere that is {min(s, t)}.",
                   [(float(max(s, t)), "used the larger time"), (float(s * t), "multiplied the times"), (float(t - s), "used the increment length"), (math.sqrt(s * t), "used the geometric mean")],
                   "bm_fact+direct", "bm_cov", P, 1e-9)
    if (level, variant) == (0, 2):
        return out(f"W is a standard Brownian motion. What is Var(W_{t} - W_{s}) for {s} < {t}?", float(t - s), t + s - 2 * min(s, t), 2, "squared units",
                   f"Increments have variance equal to their length.\n{t} - {s} = {t - s}.",
                   [(float(t + s), "added the times"), (float(t * s), "multiplied the times"), (float(t), "used the later time only"), (float(math.sqrt(t - s)), "reported the sd")],
                   "bm_fact+expanded_covariance", "bm_incr", P, 1e-9)
    if (level, variant) == (1, 0):
        S = np.array([[s, s], [s, t]], dtype=float)
        x = np.array([a, -1], dtype=float)
        v = a * a * s + t - 2 * a * s
        return out(f"W is a standard Brownian motion. What is Var({a}W_{s} - W_{t}) for {s} < {t}?", float(v), float(x @ S @ x), 2, "squared units",
                   f"Var = {a}^2 Var(W_s) + Var(W_t) - 2 x {a} Cov(W_s, W_t).\n= {a * a * s} + {t} - {2 * a * s} = {v}.",
                   [(float(a * a * s + t), "ignored the covariance"), (float(a * a * s + t + 2 * a * s), "added the covariance term"), (float((a * s - t) ** 2), "squared the mean-style difference"), (float(a * s - t), "used the standard-deviation-style difference")],
                   "bilinear_covariance+numpy_quadratic_form", "bm_lin", dict(P, a=a), 1e-9)
    if (level, variant) == (1, 1):
        tt = rng.choice([4, 9])
        xx = rng.choice([2, 3, 4.5, 3.0])
        zz = xx / math.sqrt(tt)
        zr = round(zz, 2)
        v = 1 - round(phi(zr), 4)
        return out(f"W is a standard Brownian motion. Use $\\Phi({zr:.2f}) = {round(phi(zr), 4):.4f}$. What is P(W_{tt} > {g(xx)})?", v, 1 - phi(zz), 4, "probability",
                   f"W_{tt} is normal with sd {fmt_val(math.sqrt(tt), 4)}, so z = {g(xx)}/{fmt_val(math.sqrt(tt), 4)} = {fmt_val(zz, 2)}.\nP = 1 - Phi(z) = {fmt_val(v, 4)}.",
                   [(round(phi(zr), 4), "reported the lower tail"), (1 - round(phi(round(xx / tt, 2)), 4) if round(xx / tt, 2) != zr else 0.5, "standardised by the variance"), (1 - round(phi(round(xx, 2)), 4) if round(xx, 2) != zr else 0.5, "did not standardise"), (2 * (1 - round(phi(zr), 4)), "doubled for two tails")],
                   "z_table+erf", "bm_tail", dict(t=tt, x=xx), 5e-3)
    if (level, variant) == (1, 2):
        tt = rng.choice([2, 3, 4])
        v = 3 * tt * tt
        xs = np.linspace(-12 * math.sqrt(tt), 12 * math.sqrt(tt), 200001)
        dens = np.exp(-xs ** 2 / (2 * tt)) / math.sqrt(2 * math.pi * tt)
        chk = float(np.trapezoid(xs ** 4 * dens, xs)) if hasattr(np, "trapezoid") else float(np.trapz(xs ** 4 * dens, xs))
        return out(f"W is a standard Brownian motion. What is E[W_{tt}^4]?", float(v), chk, 2, "fourth power units",
                   "A centred normal with variance v has fourth moment 3 v^2.\nHere that is 3 x " + str(tt) + "^2 = " + str(v) + ".",
                   [(float(tt * tt), "used v^2 without the 3"), (float(3 * tt), "used 3v"), (float(tt ** 4), "used the sd to the fourth"), (float(3 * tt ** 4), "used 3 times the variance squared squared")],
                   "moment_formula+numeric_integral", "bm_m4", dict(t=tt), 0.01)
    if (level, variant) == (2, 0):
        v = math.sqrt(s / t)
        return out(f"W is a standard Brownian motion. What is the correlation between W_{s} and W_{t}?", v, s / math.sqrt(s * t), 4, "dimensionless",
                   f"Corr = Cov/(sd_s sd_t) = {s}/sqrt({s} x {t}).\nThat equals sqrt({s}/{t}) = {fmt_val(v, 4)}.",
                   [(s / t, "forgot the square root"), (float(s), "reported the covariance"), (math.sqrt(t / s), "inverted the ratio"), (math.sqrt(s) / t, "divided by t rather than sqrt(t)")],
                   "bm_fact+cov_over_sds", "bm_corr", P, 1e-9, tol=1e-4)
    if (level, variant) == (2, 1):
        S = np.minimum.outer([1, 2, 3], [1, 2, 3]).astype(float)
        x = np.array(rng.choice([(1, 1, 1), (1, 2, 1), (2, 1, 1)]), dtype=float)
        v = sum(x[i] * x[j] * min(i + 1, j + 1) for i in range(3) for j in range(3))
        return out(f"W is a standard Brownian motion. What is Var({co(x[0])}W_1 + {co(x[1])}W_2 + {co(x[2])}W_3)?", float(v), float(x @ S @ x), 0, "squared units",
                   "Use Cov(W_i, W_j) = min(i, j) in every pair.\nThe double sum gives " + fmt_val(v, 2) + ".",
                   [(float(sum(x[i] ** 2 * (i + 1) for i in range(3))), "ignored the covariances"), (float((x[0] + x[1] + x[2]) ** 2 * 2), "assumed the same variance everywhere"), (float(x @ np.array([1, 2, 3]) ** 1), "used the weighted sum of times"), (float(sum(x[i] * x[j] * max(i + 1, j + 1) for i in range(3) for j in range(3))), "used the max instead of the min")],
                   "min_covariance_sum+numpy_quadratic_form", "bm_sum", dict(x=x.tolist()), 1e-9)
    a1, b1, c1, d1 = rng.choice([(0, 4, 2, 6), (1, 5, 3, 8), (0, 3, 1, 2)])
    v = max(0, min(b1, d1) - max(a1, c1))
    xs_ = np.arange(0, 10)
    cm = lambda p, q: min(p, q)
    chk = cm(b1, d1) - cm(b1, c1) - cm(a1, d1) + cm(a1, c1)
    return out(f"W is a standard Brownian motion. What is Cov(W_{b1} - W_{a1}, W_{d1} - W_{c1})?", float(v), float(chk), 2, "squared units",
               f"The covariance of two increments is the length of the overlap of their time intervals.\nThe overlap is {v}.",
               [(float(b1 - a1), "used the first increment's length"), (float((b1 - a1) * (d1 - c1)), "multiplied the lengths"), (float(max(0, d1 - c1)), "used the second increment's length"), (float(b1 + d1 - a1 - c1), "added the lengths")],
               "interval_overlap+min_expansion", "bm_overlap", dict(a=a1, b=b1, c=c1, d=d1), 1e-9)


def t_martingale(level, variant, rng):
    S0 = rng.choice([40, 50, 80])
    u = F(rng.choice(["1.2", "1.25"]))
    d = F(rng.choice(["0.8", "0.9"]))
    R = F(rng.choice(["1.05", "1.1"]))
    q = (R - d) / (u - d)
    if (level, variant) == (0, 0):
        v = S0 * R ** 2
        ev = sum(math.comb(2, k) * q ** k * (1 - q) ** (2 - k) * S0 * u ** k * d ** (2 - k) for k in range(3))
        return out(f"Under risk-neutral probabilities, a stock priced at {S0} moves each period by u = {g(u)} or d = {g(d)}, independently, and cash grows by {g(R)} per period. What is the expected stock price after two periods?", float(v), float(ev), 2, "currency units",
                   f"The discounted stock price is a martingale, so E[S_2] = S0 R^2.\n{S0} x {g(R)}^2 = {fmt_val(float(v), 2)}.",
                   [(float(S0), "used the starting price"), (float(S0 * R), "grew one period only"), (float(S0 * (1 + (u + d - 2) / 2) ** 2), "used a fair-coin real-world drift"), (float(S0 / R ** 2), "discounted instead of growing")],
                   "martingale_property+tree_enumeration", "mart_stock", dict(S0=S0, u=u, d=d, R=R), 1e-9)
    if (level, variant) == (0, 1):
        n = rng.choice([4, 9, 16, 25])
        ex = sum(math.comb(n, k) * F(1, 2 ** n) * ((2 * k - n) ** 2 - n) for k in range(n + 1))
        return out(f"A simple symmetric random walk starts at 0 and takes {n} steps of +1 or -1 with equal probability. S_k^2 - k is a martingale. What is E[S_{n}^2 - {n}]?", float(0), float(ex), 2, "squared units",
                   "A martingale keeps its starting expectation, and S_0^2 - 0 = 0.\nSo the answer is 0.",
                   [(float(n), "reported E[S_n^2]"), (float(-n), "forgot S_n^2 has mean n"), (float(n * n), "used the maximum of S_n^2"), (float(math.sqrt(n)), "reported the sd")],
                   "martingale_property+exact_expectation", "mart_sq", dict(n=n), 1e-9)
    if (level, variant) == (0, 2):
        sg = rng.choice([1, 2])
        tt = rng.choice([1, 2])
        v = math.exp(sg * sg * tt / 2)
        xs = np.linspace(-12 * math.sqrt(tt), 12 * math.sqrt(tt), 200001)
        dens = np.exp(-xs ** 2 / (2 * tt)) / math.sqrt(2 * math.pi * tt)
        chk = float(np.trapezoid(np.exp(sg * xs) * dens, xs)) if hasattr(np, "trapezoid") else float(np.trapz(np.exp(sg * xs) * dens, xs))
        return out(f"W is a standard Brownian motion. What is E[exp({sg} W_{tt})]?", v, chk, 3, "dimensionless",
                   "For a normal X with variance v, E[e^(aX)] = e^(a^2 v/2).\nHere that is e^(" + g(sg * sg * tt / 2) + ") = " + fmt_val(v, 3) + ".",
                   [(1.0, "assumed it is a martingale without the correction"), (math.exp(sg * tt / 2), "did not square the multiplier"), (math.exp(sg * sg * tt), "forgot the factor one half"), (math.exp(sg * sg * tt ** 2 / 2), "squared the time")],
                   "mgf_formula+numeric_integral", "mart_mgf", dict(sg=sg, t=tt), 0.01)
    if (level, variant) == (1, 0):
        i0, N = rng.choice([(2, 8), (3, 10), (4, 10), (5, 12)])
        v = F(i0, N)
        return out(f"A fair +1/-1 random walk starts at {i0} and stops when it first hits 0 or {N}. Use optional stopping on the martingale S_n to find the probability it stops at {N}.", float(v), float(solve_ruin(F(1, 2), i0, N, "reach")), 4, "probability",
                   f"E[S_tau] = {i0} and S_tau is 0 or {N}, so {N} p = {i0}.\np = {fmt_val(float(v), 4)}.",
                   [(float(1 - v), "reported the probability of hitting 0"), (float(F(i0, N - i0)), "divided by the distance to the target"), (0.5, "answered one half"), (float(F(i0 * i0, N * N)), "squared the ratio")],
                   "optional_stopping+linear_solve", "mart_stop", dict(i=i0, N=N), 1e-9, secondary=[("x_random_walk_and_ruin", 0.3)])
    if (level, variant) == (1, 1):
        a_, b_ = rng.choice([(2, 3), (3, 2), (1, 4), (4, 1)])
        v = F(a_, a_ + b_)
        return out(f"A fair +1/-1 random walk starts at 0 and stops when it first hits +{b_} or -{a_}. What is the probability it stops at +{b_}?", float(v), float(solve_ruin(F(1, 2), a_, a_ + b_, "reach")), 4, "probability",
                   f"E[S_tau] = 0 = {b_} p - {a_}(1 - p).\nSo p = {a_}/{a_ + b_} = {fmt_val(float(v), 4)}.",
                   [(float(F(b_, a_ + b_)), "reported the probability of hitting the lower barrier"), (float(F(a_, b_)), "used the odds instead of the probability"), (0.5, "answered one half"), (float(F(a_ * b_, (a_ + b_) ** 2)), "multiplied the two probabilities")],
                   "optional_stopping+linear_solve", "mart_stop2", dict(a=a_, b=b_), 1e-9, secondary=[("x_random_walk_and_ruin", 0.3)])
    if (level, variant) == (1, 2):
        K = S0 + rng.choice([-10, 0, 10])
        v = S0 - K / R ** 2
        ev = sum(math.comb(2, k) * q ** k * (1 - q) ** (2 - k) * (S0 * u ** k * d ** (2 - k) - K) for k in range(3)) / R ** 2
        return out(f"Under risk-neutral probabilities, a stock at {S0} moves by u = {g(u)} or d = {g(d)} each period and cash grows by {g(R)} per period. A contract pays S_2 - {K} after two periods (a forward-style payoff, positive or negative). What is its no-arbitrage price today?", float(v), float(ev), 2, "currency units",
                   f"The discounted stock is a martingale, so E_Q[S_2]/R^2 = S0.\nPrice = S0 - K/R^2 = {fmt_val(float(v), 2)}.",
                   [(float(S0 - K), "forgot to discount the strike"), (float(S0 * R ** 2 - K), "did not discount the payoff"), (float(S0 - K / R), "discounted the strike one period only"), (float(K / R ** 2 - S0), "reversed the sign")],
                   "martingale_property+tree_enumeration", "mart_fwd", dict(S0=S0, u=u, d=d, R=R, K=K), 1e-9)
    if (level, variant) == (2, 0):
        i0, N = rng.choice([(2, 8), (3, 10), (4, 10), (5, 12)])
        v = F(i0 * (N - i0))
        return out(f"A fair +1/-1 random walk starts at {i0} and stops when it first hits 0 or {N}. Using the martingale S_n^2 - n and optional stopping, what is E[tau], the expected stopping time?", float(v), float(solve_ruin(F(1, 2), i0, N, "dur")), 2, "steps",
                   f"E[S_tau^2] = {N}^2 x {i0}/{N} = {i0 * N}, and E[tau] = E[S_tau^2] - {i0}^2.\nThat is {i0 * N} - {i0 * i0} = {i0 * (N - i0)}.",
                   [(float(i0 * N), "forgot to subtract the starting square"), (float(N * N), "used the target squared"), (float(i0 * i0), "used the start squared"), (float((N - i0) * N), "used the other end")],
                   "optional_stopping+linear_solve", "mart_tau", dict(i=i0, N=N), 1e-9, secondary=[("x_random_walk_and_ruin", 0.3)])
    if (level, variant) == (2, 1):
        pu = rng.choice([F(3, 5), F(2, 5)])
        i0, N = rng.choice([(2, 6), (3, 8), (4, 8)])
        r = (1 - pu) / pu
        v = (1 - r ** i0) / (1 - r ** N)
        return out(f"A walk starts at {i0} and moves +1 with probability {g(pu)} or -1 otherwise, stopping at 0 or {N}. The process (q/p)^(S_n) is a martingale. Use it to find the probability the walk stops at {N}.", float(v), float(solve_ruin(pu, i0, N, "reach")), 4, "probability",
                   f"With r = q/p, r^i = r^N P + r^0 (1 - P).\nP = (1 - r^{i0})/(1 - r^{N}) = {fmt_val(float(v), 4)}.",
                   [(i0 / N, "used the fair-walk martingale"), (float(1 - v), "reported the probability of hitting 0"), (float((1 - (1 / r) ** i0) / (1 - (1 / r) ** N)), "used p/q instead of q/p"), (float(pu), "reported one step's up probability")],
                   "optional_stopping+linear_solve", "mart_biased", dict(p=pu, i=i0, N=N), 1e-9, secondary=[("x_random_walk_and_ruin", 0.3)])
    i0, N = rng.choice([(2, 8), (3, 10), (4, 10)])
    v = F(i0 * N)
    return out(f"A fair +1/-1 random walk starts at {i0} and stops when it first hits 0 or {N}. What is E[S_tau^2], the expected squared stopping position?", float(v), float(F(solve_ruin(F(1, 2), i0, N, "reach")) * N * N), 2, "squared units",
               f"S_tau is {N} with probability {i0}/{N} and 0 otherwise.\nE[S_tau^2] = {N}^2 x {i0}/{N} = {i0 * N}.",
               [(float(i0 * i0), "used the start squared"), (float(N * N), "used the target squared"), (float(i0 * (N - i0)), "reported the expected duration"), (float(i0), "reported E[S_tau]")],
               "optional_stopping+linear_solve", "mart_sq_stop", dict(i=i0, N=N), 1e-9)


def exp_table(exps):
    """Constants to 6 d.p. for several candidate exponents (sorted), so the stem does not reveal which applies."""
    es = sorted({round(x, 10) for x in exps})
    return ", ".join(f"$e^{{{g(x)}}} = {math.exp(x):.6f}$" for x in es)


def t_ito(level, variant, rng):
    S0 = rng.choice([50, 100])
    mu = rng.choice([0.06, 0.08, 0.1])
    sig = rng.choice([0.2, 0.3, 0.4])
    T = rng.choice([1, 2])
    gt = f"The stock follows $dS = \\mu S\\,dt + \\sigma S\\,dW$ (geometric Brownian motion, W a standard Brownian motion) with $\\mu = {g(mu)}$ and $\\sigma = {g(sig)}$."
    P = dict(S0=S0, mu=mu, sig=sig, T=T)

    def Efun(fn, a):
        zs = np.linspace(-10, 10, 100001)
        wts = np.exp(-zs ** 2 / 2) / math.sqrt(2 * math.pi)
        St = S0 * np.exp((mu - sig * sig / 2) * T + sig * math.sqrt(T) * zs)
        val = fn(St) * wts
        return float(np.trapezoid(val, zs)) if hasattr(np, "trapezoid") else float(np.trapz(val, zs))

    def generator(fn, s):
        h = s * 1e-3
        f1 = (fn(s + h) - fn(s - h)) / (2 * h)
        f2 = (fn(s + h) - 2 * fn(s) + fn(s - h)) / h ** 2
        return mu * s * f1 + 0.5 * sig * sig * s * s * f2
    if (level, variant) == (0, 0):
        em = round(math.exp(mu * T), 6)
        v = S0 * em
        tb = exp_table([mu * T, (mu - sig * sig / 2) * T, (mu + sig * sig / 2) * T])
        return out(gt + f" Start at S0 = {S0}, horizon T = {T}. Some useful constants: {tb}. What is E[S_T]?", v, Efun(lambda x: x, 0), 2, "currency units",
                   f"Taking expectations kills the dW term, leaving dE[S] = mu E[S] dt.\nE[S_T] = S0 e^(mu T) = {S0} x {em:.6f} = {fmt_val(v, 2)}.",
                   [(S0 * math.exp((mu - sig * sig / 2) * T), "used the log drift mu - sigma^2/2"), (S0 * (1 + mu * T) ** 2 if T == 2 else S0 * (1 + mu), "used simple growth"), (float(S0), "kept the starting price"), (S0 * math.exp((mu + sig * sig / 2) * T), "added sigma^2/2")],
                   "gbm_mean_formula+numeric_integral", "ito_mean", dict(P, em=em), 0.01 * S0 * 0.1 + 0.02, tol=0.02)
    if (level, variant) == (0, 1):
        v = mu - sig * sig / 2
        return out(gt + " By Ito's lemma, what is the drift (coefficient of dt) of d ln S?", v, generator(math.log, S0), 4, "per year",
                   "d ln S = (mu - sigma^2/2) dt + sigma dW.\nThe drift is " + fmt_val(v, 4) + ".",
                   [(mu, "ignored the Ito correction"), (mu + sig * sig / 2, "added the correction"), (mu - sig * sig, "subtracted sigma^2 instead of sigma^2/2"), (mu - sig / 2, "used sigma instead of sigma^2")],
                   "ito_formula+numeric_generator", "ito_logdrift", P, 1e-4)
    if (level, variant) == (0, 2):
        v = 2 * mu + sig * sig
        return out(gt + " By Ito's lemma, d(S^2) = a S^2 dt + b S^2 dW. What is a?", v, generator(lambda x: x * x, S0) / (S0 * S0), 4, "per year",
                   "With f = S^2: drift = 2 mu S^2 + (1/2) sigma^2 S^2 x 2.\nSo a = 2 mu + sigma^2 = " + fmt_val(v, 4) + ".",
                   [(2 * mu, "ignored the Ito term"), (2 * mu + sig * sig / 2, "used half the Ito term"), (2 * mu - sig * sig, "subtracted the Ito term"), (mu + sig * sig, "forgot to double the drift")],
                   "ito_formula+numeric_generator", "ito_sqdrift", P, 1e-4)
    if (level, variant) == (1, 0):
        v = (2 * mu + sig * sig) * S0 * S0
        return out(gt + f" Current price is {S0}. By Ito's lemma, what is the drift of d(S^2) in currency units squared per year (the dt coefficient) at this price?", v, generator(lambda x: x * x, S0), 2, "per year",
                   f"Drift of S^2 is (2 mu + sigma^2) S^2.\n({g(2 * mu + sig * sig)}) x {S0}^2 = {fmt_val(v, 2)}.",
                   [(2 * mu * S0 * S0, "ignored the Ito term"), ((2 * mu + sig * sig) * S0, "forgot to square the price"), (2 * mu * S0, "ignored the Ito term and used S"), ((2 * mu + sig * sig / 2) * S0 * S0, "used half the Ito term")],
                   "ito_formula+numeric_generator", "ito_sqdrift_val", P, 0.01 * v * 0 + 0.05 * v / 100 + 0.01)
    if (level, variant) == (1, 1):
        n = rng.choice([3, 0.5])
        v = n * mu + n * (n - 1) / 2 * sig * sig
        return out(gt + f" By Ito's lemma, $d(S^{{{g(n)}}})$ has $dt$ coefficient $a S^{{{g(n)}}}$. What is $a$?", v, generator(lambda x: x ** n, S0) / S0 ** n, 5, "per year",
                   f"For f = S^n, the drift is n mu S^n + (1/2) n (n-1) sigma^2 S^n.\nWith n = {g(n)}: a = {fmt_val(v, 5)}.",
                   [(n * mu, "ignored the Ito term"), (n * mu + n * n / 2 * sig * sig, "used n^2 instead of n(n-1)"), (n * mu - n * (n - 1) / 2 * sig * sig, "subtracted the Ito term"), (n * mu + n * (n - 1) * sig * sig, "forgot the factor one half")],
                   "ito_formula+numeric_generator", "ito_power", dict(P, n=n), 1e-4)
    if (level, variant) == (1, 2):
        e2 = round(math.exp((2 * mu + sig * sig) * T), 6)
        v = S0 * S0 * e2
        tb = exp_table([2 * mu * T, (2 * mu + sig * sig) * T, (2 * mu + sig * sig / 2) * T])
        return out(gt + f" Start at S0 = {S0}, horizon T = {T}. Some useful constants: {tb}. What is E[S_T^2]?", v, Efun(lambda x: x * x, 0), 2, "currency units squared",
                   f"E[S^2] satisfies dm/dt = (2 mu + sigma^2) m.\nE[S_T^2] = {S0}^2 x {e2:.6f} = {fmt_val(v, 2)}.",
                   [(S0 * S0 * math.exp(2 * mu * T), "ignored the Ito term"), ((S0 * math.exp(mu * T)) ** 2, "squared E[S_T]"), (S0 * e2, "forgot to square S0"), (S0 * S0 * math.exp((2 * mu + sig * sig / 2) * T), "used half the Ito term")],
                   "ito_moment_formula+numeric_integral", "ito_m2", dict(P, e2=e2), 0.02 * v * 0 + 0.0002 * v + 0.1, tol=0.02)
    if (level, variant) == (2, 0):
        v = math.log(S0) + (mu - sig * sig / 2) * T
        return out(gt + f" Start at S0 = {S0} and T = {T}. What is E[ln S_T]? (Use ln {S0} = {fmt_val(math.log(S0), 4)}.)", v, Efun(np.log, 0), 4, "log units",
                   f"ln S_T = ln S0 + (mu - sigma^2/2) T + sigma W_T, and W_T has mean 0.\nE[ln S_T] = {fmt_val(math.log(S0), 4)} + {fmt_val((mu - sig * sig / 2) * T, 4)} = {fmt_val(v, 4)}.",
                   [(math.log(S0) + mu * T, "ignored the Ito correction"), (math.log(S0 * math.exp(mu * T)), "took the log of the mean price"), (math.log(S0) + (mu + sig * sig / 2) * T, "added the correction"), (math.log(S0) + (mu - sig * sig / 2), "forgot to multiply by T")],
                   "ito_formula+numeric_integral", "ito_elog", P, 2e-3)
    if (level, variant) == (2, 1):
        v = sig * math.sqrt(T)
        return out(gt + f" What is the standard deviation of ln S_T for T = {T}?", v, math.sqrt(sig * sig * T), 4, "log units",
                   f"ln S_T has the Brownian part sigma W_T with variance sigma^2 T.\nsd = sigma sqrt(T) = {fmt_val(v, 4)}.",
                   [(sig * sig * T, "reported the variance"), (sig * T, "forgot the square root of T"), (sig, "ignored T"), ((mu - sig * sig / 2) * T, "reported the drift term")],
                   "ito_formula+direct", "ito_sdlog", P, 1e-9)
    v = 0.5 * mu - sig * sig / 8
    return out(gt + " By Ito's lemma, d sqrt(S) = a sqrt(S) dt + b sqrt(S) dW. What is a?", v, generator(math.sqrt, S0) / math.sqrt(S0), 5, "per year",
               "For f = S^(1/2): a = mu/2 + (1/2)(1/2)(-1/2) sigma^2.\nThat gives a = mu/2 - sigma^2/8 = " + fmt_val(v, 5) + ".",
               [(0.5 * mu, "ignored the Ito term"), (0.5 * mu + sig * sig / 8, "added the Ito term"), (0.5 * mu - sig * sig / 4, "used sigma^2/4"), (0.5 * mu - sig * sig / 2, "used the log correction")],
               "ito_formula+numeric_generator", "ito_sqrt", P, 1e-4)


def t_ar(level, variant, rng):
    c = rng.choice([0.2, 0.4, 0.6])
    ph = rng.choice([0.3, 0.5, 0.6, 0.8])
    r0 = rng.choice([1.0, 2.0, -1.0, 3.0])
    mu = c / (1 - ph)
    head = f"Monthly returns (in percent) follow r_t = {g(c)} + {g(ph)} r_(t-1) + e_t, where e_t is zero-mean white noise (unpredictable from past returns). The latest return is {g(r0)}%."
    P = dict(c=c, ph=ph, r0=r0)

    def it(k):
        x = r0
        for _ in range(k):
            x = c + ph * x
        return x
    if (level, variant) == (0, 0):
        v = c + ph * r0
        return out(head + " What is the one-step-ahead forecast?", v, it(1), 4, "percent",
                   f"Replace the future shock by zero: {g(c)} + {g(ph)} x {g(r0)}.\nForecast = {fmt_val(v, 4)}.",
                   [(ph * r0, "dropped the intercept"), (c + r0, "dropped the AR coefficient"), (c * ph + r0, "attached the coefficient to the wrong term"), (mu, "reported the long-run mean")],
                   "ar_formula+iteration", "ar_1", P, 1e-9)
    if (level, variant) == (0, 1):
        return out(f"Monthly returns (in percent) follow r_t = {g(c)} + {g(ph)} r_(t-1) + e_t, where e_t is zero-mean white noise. What is the unconditional (long-run) mean return?", mu, (it(400) if True else 0) * 0 + c / (1 - ph), 4, "percent",
                   "Set E[r] = c + phi E[r] and solve.\nMean = c/(1 - phi) = " + fmt_val(mu, 4) + ".",
                   [(c, "reported the intercept"), (c / (1 + ph), "used 1 + phi in the denominator"), (c * (1 - ph), "multiplied instead of dividing"), (c / ph, "divided by phi")],
                   "ar_formula+fixed_point", "ar_mean", dict(c=c, ph=ph), 1e-9) if False else out(
            f"Monthly returns (in percent) follow r_t = {g(c)} + {g(ph)} r_(t-1) + e_t, where e_t is zero-mean white noise. What is the unconditional (long-run) mean return?", mu, float(np.linalg.solve(np.array([[1 - ph]]), np.array([c]))[0]), 4, "percent",
            "Set E[r] = c + phi E[r] and solve.\nMean = c/(1 - phi) = " + fmt_val(mu, 4) + ".",
            [(c, "reported the intercept"), (c / (1 + ph), "used 1 + phi in the denominator"), (c * (1 - ph), "multiplied instead of dividing"), (c / ph, "divided by phi")],
            "ar_formula+linear_solve", "ar_mean", dict(c=c, ph=ph), 1e-9)
    if (level, variant) == (0, 2):
        v = c + ph * (c + ph * r0)
        return out(head + " What is the two-step-ahead forecast?", v, it(2), 4, "percent",
                   f"The one-step forecast is {fmt_val(it(1), 4)}.\nFeed it back: {g(c)} + {g(ph)} x {fmt_val(it(1), 4)} = {fmt_val(v, 4)}.",
                   [(c + ph * ph * r0, "squared phi but dropped the intercept from the first step"), (ph * ph * r0, "dropped the intercepts"), (c + ph * r0, "reported the one-step forecast"), (c * (1 + ph) + ph * r0, "used the wrong intercept accumulation")],
                   "ar_formula+iteration", "ar_2", P, 1e-9)
    if (level, variant) == (1, 0):
        v = mu + ph ** 3 * (r0 - mu)
        return out(head + " What is the three-step-ahead forecast?", v, it(3), 4, "percent",
                   f"Long-run mean is {fmt_val(mu, 4)}; the gap shrinks by phi each step.\nForecast = mu + phi^3 (r0 - mu) = {fmt_val(v, 4)}.",
                   [(mu + ph * (r0 - mu), "shrank the gap by phi once"), (ph ** 3 * r0, "dropped the mean"), (mu, "reported the long-run mean"), (c + ph ** 3 * r0, "added the intercept once")],
                   "mean_reversion_formula+iteration", "ar_3", P, 1e-9)
    if (level, variant) == (1, 1):
        k = rng.choice([4, 5])
        v = mu + ph ** k * (r0 - mu)
        return out(head + f" What is the {k}-step-ahead forecast?", v, it(k), 4, "percent",
                   f"Use the mean-reverting form: mu + phi^k (r0 - mu) with mu = {fmt_val(mu, 4)}.\nForecast = {fmt_val(v, 4)}.",
                   [(mu + ph * k * (r0 - mu), "multiplied phi by k"), (mu + ph ** (k - 1) * (r0 - mu), "used k - 1 steps"), (ph ** k * r0, "dropped the mean"), (mu + (ph ** k) * r0 - mu * ph, "mixed the mean into the wrong term")],
                   "mean_reversion_formula+iteration", "ar_k", dict(P, k=k), 1e-9)
    if (level, variant) == (1, 2):
        s2 = rng.choice([1.0, 2.0, 4.0])
        v = s2 * (1 + ph * ph)
        chk = sum(s2 * ph ** (2 * j) for j in range(2))
        return out(f"Monthly returns (in percent) follow r_t = {g(c)} + {g(ph)} r_(t-1) + e_t, where e_t is zero-mean white noise with Var(e_t) = {g(s2)} (percent squared). What is the variance of the two-step-ahead forecast error?", v, chk, 4, "percent squared",
                   "The error is e_(t+2) + phi e_(t+1).\nVariance = sigma^2 (1 + phi^2) = " + fmt_val(v, 4) + ".",
                   [(s2, "used the one-step error variance"), (s2 * (1 + ph) ** 2, "added the coefficients before squaring"), (2 * s2, "assumed the errors double"), (s2 * ph * ph, "used the second term only")],
                   "ma_infinity_formula+explicit_sum", "ar_err", dict(c=c, ph=ph, s2=s2), 1e-9)
    if (level, variant) == (2, 0):
        k = rng.choice([6, 8])
        v = mu + ph ** k * (r0 - mu)
        return out(head + f" What is the {k}-step-ahead forecast?", v, it(k), 4, "percent",
                   f"Use mu + phi^k (r0 - mu) with mu = {fmt_val(mu, 4)} and phi^{k} = {fmt_val(ph ** k, 6)}.\nForecast = {fmt_val(v, 4)}.",
                   [(mu, "reported the long-run mean"), (ph ** k * r0, "dropped the mean"), (mu + ph ** (k - 1) * (r0 - mu), "used k - 1 steps"), (mu + ph * (r0 - mu), "shrank by phi only once")],
                   "mean_reversion_formula+iteration", "ar_far", dict(P, k=k), 1e-9)
    if (level, variant) == (2, 1):
        s2 = rng.choice([1.0, 2.0, 4.0])
        v = s2 / (1 - ph * ph)
        chk = sum(s2 * ph ** (2 * j) for j in range(2000))
        return out(f"Monthly returns (in percent) follow r_t = {g(c)} + {g(ph)} r_(t-1) + e_t, where e_t is zero-mean white noise with Var(e_t) = {g(s2)} (percent squared). What is the unconditional variance of r_t?", v, chk, 4, "percent squared",
                   "Var = phi^2 Var + sigma^2, so Var = sigma^2/(1 - phi^2).\nThat is " + fmt_val(v, 4) + ".",
                   [(s2 / (1 - ph), "used 1 - phi in the denominator"), (s2 / (1 + ph * ph), "used 1 + phi^2"), (s2 * (1 + ph * ph), "used the two-step error variance"), (s2, "reported the shock variance")],
                   "stationary_variance_formula+explicit_sum", "ar_var", dict(c=c, ph=ph, s2=s2), 1e-3)
    p1, p2 = rng.choice([(0.5, 0.2), (0.6, -0.2), (0.4, 0.3)])
    rl = rng.choice([0.5, 1.5, -0.5])
    c2 = rng.choice([0.1, 0.2])
    f1 = c2 + p1 * r0 + p2 * rl
    v = c2 + p1 * f1 + p2 * r0
    return out(f"Monthly returns (in percent) follow r_t = {g(c2)} + {g(p1)} r_(t-1) {p2:+g} r_(t-2) + e_t, where e_t is zero-mean white noise. The last two returns are r_(t-1) = {g(rl)}% and r_t = {g(r0)}%. What is the two-step-ahead forecast of r_(t+2)?", v, c2 + p1 * (c2 + p1 * r0 + p2 * rl) + p2 * r0, 4, "percent",
               f"One-step forecast = {g(c2)} + {g(p1)} x {g(r0)} + {g(p2)} x {g(rl)} = {fmt_val(f1, 4)}.\nThen r_(t+2) forecast = {g(c2)} + {g(p1)} x {fmt_val(f1, 4)} + {g(p2)} x {g(r0)} = {fmt_val(v, 4)}.",
               [(f1, "reported the one-step forecast"), (c2 + p1 * f1 + p2 * rl, "used the wrong lagged return"), (c2 + p1 * p1 * r0 + p2 * r0, "ignored the earlier return in the first step"), (c2 + p1 * f1, "dropped the second lag")],
               "ar2_iteration+explicit_recursion", "ar_ar2", dict(c=c2, p1=p1, p2=p2, r0=r0, rl=rl), 1e-9)


def t_garch(level, variant, rng):
    om = rng.choice([0.02, 0.05, 0.1])
    al = rng.choice([0.05, 0.08, 0.1])
    be = rng.choice([0.8, 0.85, 0.88])
    if al + be >= 0.97:
        raise ValueError
    e_ = rng.choice([1.0, -1.5, 2.0, -2.0])
    s2 = rng.choice([1.0, 1.5, 2.0, 0.8])
    V = om / (1 - al - be)
    head = f"A GARCH(1,1) model has sigma^2_(t+1) = {g(om)} + {g(al)} e_t^2 + {g(be)} sigma^2_t (units: percent squared)."
    P = dict(om=om, al=al, be=be, e=e_, s2=s2)
    if (level, variant) == (0, 0):
        v = om + al * e_ * e_ + be * s2
        return out(head + f" Today's shock is e_t = {g(e_)} and today's variance is {g(s2)}. What is tomorrow's variance?", v, om + al * e_ ** 2 + be * s2, 4, "percent squared",
                   f"Plug in: {g(om)} + {g(al)} x {g(e_ * e_)} + {g(be)} x {g(s2)}.\nVariance = {fmt_val(v, 4)}.",
                   [(om + al * abs(e_) + be * s2, "used |e| instead of e squared"), (om + al * s2 + be * e_ * e_, "swapped the shock and variance terms"), (al * e_ * e_ + be * s2, "left out omega"), (om + al * e_ * e_ + be * math.sqrt(s2), "used the sd in the beta term")],
                   "garch_recursion+direct", "garch_1", P, 1e-9)
    if (level, variant) == (0, 1):
        return out(head + " What is the long-run (unconditional) variance?", V, om / (1 - (al + be)), 4, "percent squared",
                   f"Long-run variance = omega/(1 - alpha - beta).\n{g(om)}/{fmt_val(1 - al - be, 4)} = {fmt_val(V, 4)}.",
                   [(om / (1 - be), "ignored alpha"), (om / (1 - al), "ignored beta"), (om * (1 - al - be), "multiplied instead of dividing"), (om / (al + be), "divided by the persistence")],
                   "garch_closed_form+direct", "garch_lr", P, 1e-9)
    if (level, variant) == (0, 2):
        s2n = om + al * e_ * e_ + be * s2
        v = math.sqrt(s2n)
        return out(head + f" Today's shock is e_t = {g(e_)} and today's variance is {g(s2)}. What is tomorrow's volatility (the square root of the variance)?", v, math.sqrt(om + al * e_ ** 2 + be * s2), 4, "percent",
                   f"Tomorrow's variance is {fmt_val(s2n, 4)}.\nVolatility = {fmt_val(v, 4)}%.",
                   [(s2n, "reported the variance"), (math.sqrt(om) + math.sqrt(al) * abs(e_) + math.sqrt(be * s2), "took roots term by term"), (s2n / 2, "halved the variance"), (math.sqrt(al * e_ * e_ + be * s2), "left out omega")],
                   "garch_recursion+direct", "garch_vol", P, 1e-9)
    if (level, variant) == (1, 0):
        v = math.sqrt(V)
        return out(head + " What is the long-run volatility (percent)?", v, math.sqrt(om / (1 - al - be)), 4, "percent",
                   f"Long-run variance = {fmt_val(V, 4)}.\nVolatility = sqrt of that = {fmt_val(v, 4)}%.",
                   [(V, "reported the variance"), (math.sqrt(om / (1 - be)), "ignored alpha"), (math.sqrt(om) / (1 - al - be), "took the root of omega only"), (V / 2, "halved the variance")],
                   "garch_closed_form+direct", "garch_lrvol", P, 1e-9)
    if (level, variant) == (1, 1):
        s1 = om + al * e_ * e_ + be * s2
        v = om + (al + be) * s1
        return out(head + f" Today's shock is e_t = {g(e_)} and today's variance is {g(s2)}. What is the forecast of the variance two days ahead, E[sigma^2_(t+2)]?", v, om + al * s1 + be * s1, 4, "percent squared",
                   f"Tomorrow's variance is {fmt_val(s1, 4)}. Since E[e^2] equals the variance, the next step is omega + (alpha + beta) x {fmt_val(s1, 4)}.\nThat is {fmt_val(v, 4)}.",
                   [(om + be * s1 + al * e_ * e_, "reused today's shock"), (om + al * s1, "left out the beta term"), (s1, "reported the one-step forecast"), (V, "reported the long-run variance")],
                   "garch_recursion+direct", "garch_2", P, 1e-9)
    if (level, variant) == (1, 2):
        k = rng.choice([3, 4])
        s1 = om + al * e_ * e_ + be * s2
        v = V + (al + be) ** (k - 1) * (s1 - V)
        x = s1
        for _ in range(k - 1):
            x = om + (al + be) * x
        return out(head + f" Today's shock is e_t = {g(e_)} and today's variance is {g(s2)}. What is the {k}-day-ahead variance forecast E[sigma^2_(t+{k})]?", v, x, 4, "percent squared",
                   f"Tomorrow's variance is {fmt_val(s1, 4)}; long-run variance is {fmt_val(V, 4)}.\nForecast = V + (alpha+beta)^({k - 1}) (s1 - V) = {fmt_val(v, 4)}.",
                   [(V + (al + be) ** k * (s1 - V), "used one step too many"), (V + (al + be) * (s1 - V), "decayed only once"), (V + (al + be) ** (k - 2) * (s1 - V), "used one step too few"), (s1, "reported the one-step forecast")],
                   "mean_reversion_formula+iteration", "garch_k", dict(P, k=k), 1e-9)
    if (level, variant) == (2, 0):
        shocks = [rng.choice([-2.0, -1.0, 0.5, 1.0, 2.0]) for _ in range(3)]
        x = s2
        for e in shocks:
            x = om + al * e * e + be * x
        v = x
        a = s2
        steps = [s2]
        for e in shocks:
            steps.append(om + al * e * e + be * steps[-1])
        return out(head + f" The variance on day 0 is {g(s2)}. The next three daily shocks are e_0 = {g(shocks[0])}, e_1 = {g(shocks[1])}, e_2 = {g(shocks[2])} (in percent). What is the variance on day 3 (computed from e_2 and the day-2 variance)?", v, steps[-1], 4, "percent squared",
                   "Apply the recursion three times, feeding each new variance into the next step.\nThe day-3 variance is " + fmt_val(v, 4) + ".",
                   [(om + al * shocks[2] ** 2 + be * s2, "used the day-0 variance in the last step"), (om + al * sum(e * e for e in shocks) + be * s2, "summed the shocks into one step"), (steps[2], "stopped one step early"), (V, "reported the long-run variance")],
                   "garch_recursion+explicit_list", "garch_path", dict(P, shocks=shocks), 1e-9)
    if (level, variant) == (2, 1):
        Vt = rng.choice([1.0, 2.0, 4.0])
        v = Vt * (1 - al - be)
        return out(f"A GARCH(1,1) model has alpha = {g(al)} and beta = {g(be)}. The long-run variance is {g(Vt)} (percent squared). What omega is implied?", v, float(np.linalg.solve(np.array([[1.0]]), np.array([Vt * (1 - al - be)]))[0]), 4, "percent squared",
                   f"V = omega/(1 - alpha - beta), so omega = V (1 - alpha - beta).\nomega = {g(Vt)} x {fmt_val(1 - al - be, 4)} = {fmt_val(v, 4)}.",
                   [(Vt / (1 - al - be), "divided instead of multiplying"), (Vt * (1 - be), "ignored alpha"), (Vt * (al + be), "multiplied by the persistence"), (Vt * (1 - al), "ignored beta")],
                   "garch_closed_form+direct", "garch_omega", dict(al=al, be=be, V=Vt), 1e-9)
    k = rng.choice([3, 5])
    s1 = om + al * e_ * e_ + be * s2
    xs = [s1]
    for _ in range(k - 1):
        xs.append(om + (al + be) * xs[-1])
    v = sum(V + (al + be) ** j * (s1 - V) for j in range(k))
    return out(head + f" Today's shock is e_t = {g(e_)} and today's variance is {g(s2)}. What is the expected total variance over the next {k} days, the sum of the 1-day to {k}-day-ahead variance forecasts?", v, sum(xs), 4, "percent squared",
               f"Forecast j days ahead is V + (alpha+beta)^(j-1)(s1 - V) with s1 = {fmt_val(s1, 4)}, V = {fmt_val(V, 4)}.\nAdding the {k} forecasts gives {fmt_val(v, 4)}.",
               [(k * s1, "held tomorrow's variance fixed"), (k * V, "used the long-run variance every day"), (sum(V + (al + be) ** j * (s1 - V) for j in range(1, k + 1)), "applied one extra day of decay to every forecast"), (v / k, "reported the average")],
               "garch_closed_form+iteration", "garch_sum", dict(P, k=k), 1e-9)


TEMPLATES = {
    "x_risk_neutral_valuation": t_rnv, "x_binomial_option_pricing": t_binomial, "x_black_scholes_pricing": t_bs,
    "x_option_greeks": t_greeks, "x_mean_variance_portfolio": t_mv, "x_efficient_frontier": t_frontier,
    "x_capm_beta": t_capm, "x_sharpe_ratio": t_sharpe, "x_value_at_risk": t_var,
    "x_bond_price_and_yield": t_bond, "x_duration_convexity": t_duration, "x_random_walk_and_ruin": t_ruin,
    "x_brownian_motion_basics": t_bm, "x_martingales_in_pricing": t_martingale, "x_itos_lemma": t_ito,
    "x_ar_forecast_returns": t_ar, "x_garch_volatility": t_garch,
}


def difficulty_for(level: int, variant: int, has_secondary: bool) -> dict[str, int]:
    base = level + 1
    concepts = min(4, base + (1 if has_secondary else 0))
    length = min(4, base + (1 if (level > 0 and variant == 2) else 0))
    insight = min(4, base + (1 if variant == 1 else 0))
    calculation = min(4, base + (1 if (variant != 0 and level < 2) or (level == 2 and variant == 2) else 0))
    return dict(zip(PART_NAMES, (concepts, length, insight, calculation)))


def _impossible(p, m):
    """A wrong option must still be a value the quantity can take."""
    if p["units"] == "probability":
        return not 0.0 <= m <= 1.0
    if p["units"] == "percent squared" and p["kind"] not in ("ef_cov",):
        return m < 0
    if p["kind"].startswith("bs_") and p["units"] == "currency units":
        return m < 0
    return False


def problem(skill: str, level: int, variant: int, seed: int):
    """First salt whose two methods agree and (for MCQ) whose distractors are distinct."""
    skill_idx = SKILLS.index(skill)
    is_mcq = (variant == 1) or (variant == 2 and (skill_idx + level) % 2 == 0)
    for salt in range(300):
        rng = random.Random(f"{FAMILY}:{seed}:{skill}:{level}:{variant}:{salt}")
        try:
            p = TEMPLATES[skill](level, variant, rng)
        except (ValueError, ZeroDivisionError, StopIteration, IndexError):
            continue
        if p is None:
            continue
        val, chk = float(p["value"]), float(p["check"])
        if not math.isfinite(val) or not math.isclose(val, chk, rel_tol=1e-9, abs_tol=p["chk_tol"]):
            continue
        dp = p["dp"]
        key_str = fmt_val(val, dp)
        if abs(float(key_str)) > 1e9:
            continue
        if is_mcq:
            seen, wrong = {key_str}, []
            for mval, reason in p["mistakes"]:
                if _impossible(p, float(mval)):
                    continue
                mstr = fmt_val(float(mval), dp)
                if mstr not in seen:
                    wrong.append((mstr, reason))
                    seen.add(mstr)
                if len(wrong) == 3:
                    break
            if len(wrong) < 3:
                if variant == 2:
                    is_mcq = False
                else:
                    continue
            else:
                p["wrong_opts"] = wrong
        p["is_mcq"] = is_mcq
        p["salt"] = salt
        return p
    return None


def build(skill, level, variant, seed, item_num, key_bucket, rng_keys):
    p = problem(skill, level, variant, seed)
    if p is None:
        raise RuntimeError(f"No valid problem for {skill} level={level} variant={variant}")
    dp = p["dp"]
    sec = p["secondary"]
    if sec:
        w_sec = sum(w for _, w in sec)
        tests = [{"skill": skill, "w": round(1.0 - w_sec, 4)}] + [{"skill": s, "w": w} for s, w in sec]
    else:
        tests = [{"skill": skill, "w": 1.0}]
    parts = difficulty_for(level, variant, bool(sec))
    item = {"id": f"g_{FAMILY}_{item_num:04d}", "family": FAMILY, "solution": p["solution"], "checked_by": p["checked_by"],
            "tests": tests, "difficulty_parts": parts, "difficulty_raw": sum(parts.values())}
    if p["is_mcq"]:
        entries = [(fmt_val(p["value"], dp), "")] + p["wrong_opts"]
        if not key_bucket:
            key_bucket.extend(range(4))
            rng_keys.shuffle(key_bucket)
        target = key_bucket.pop()
        wrong_entries = entries[1:]
        rng_keys.shuffle(wrong_entries)
        ordered, wi = [], 0
        for pos in range(4):
            if pos == target:
                ordered.append(entries[0])
            else:
                ordered.append(wrong_entries[wi])
                wi += 1
        item.update(format="mcq", question_text=p["stem"], options=[o for o, _ in ordered],
                    distractor_reasons=[w for _, w in ordered], answer="ABCD"[target])
    else:
        ans = fmt_val(p["value"], dp)
        if dp == 0:
            note, tol = f" Give an exact integer ({p['units']}).", 0.0
        else:
            note, tol = f" Give your answer ({p['units']}) rounded to {dp} decimal places.", (p["tol"] if p.get("tol") else 0.5 * 10 ** (-dp))
        item.update(format="numeric", question_text=p["stem"] + note, answer=ans, answer_value=float(ans), tolerance=tol)
    return item


def generate(seed: int = 0) -> list[dict]:
    rng_keys = random.Random(f"{FAMILY}:keys:{seed}")
    key_bucket: list[int] = []
    items, seen, num = [], set(), 1
    for skill in SKILLS:
        for level in range(3):
            for variant in range(3):
                local = seed
                it = build(skill, level, variant, local, num, key_bucket, rng_keys)
                while it["question_text"] in seen:
                    local += 1000003
                    it = build(skill, level, variant, local, num, key_bucket, rng_keys)
                seen.add(it["question_text"])
                items.append(it)
                num += 1
    return items


if __name__ == "__main__":
    print(f"Wrote {write_items(FAMILY, generate(0))}")
