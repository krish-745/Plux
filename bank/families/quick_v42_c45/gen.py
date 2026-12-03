"""Numeric, independently checked quick items for v42 chunk 45."""

import json
import math
import random
import re
from decimal import ROUND_HALF_UP, Decimal
from fractions import Fraction
from itertools import combinations, permutations, product
from math import comb, factorial, gcd, isqrt
from pathlib import Path

FAMILY = "quick_v42_c45"
OUT = Path(__file__).resolve().parents[2] / "out" / f"{FAMILY}.jsonl"
_SEEN = {}


def _emit(items, skill, stem, answer, work, nudge, step, tol):
    k = _SEEN[skill] = _SEEN.get(skill, 0) + 1
    items.append({
        "id": f"g_{FAMILY}_{skill}_{k:02d}", "family": FAMILY,
        "question_text": stem, "source_kind": "generated", "needs_figure": False,
        "checked_by": "independent second computation",
        "key_receipt": {"method": "independent second computation", "value": answer},
        "solution": f"{work} The result is {answer}.",
        "hint": {"nudge": nudge, "step": step}, "tests": [{"skill": skill, "w": 1.0}],
        "difficulty_parts": {"calculation": 2, "concepts": 2, "insight": 1, "length": 1},
        "difficulty_raw": 6, "format": "numeric", "answer": answer,
        "answer_value": float(answer), "tolerance": tol,
    })


def _rec(items, skill, stem, value, independent, work, nudge, step):
    assert value == independent, (skill, stem, value, independent)
    assert int(value) == value
    _emit(items, skill, stem, str(int(value)), work, nudge, step, 0)


def _recd(items, skill, stem, a, b, places, work, nudge, step):
    """Decimal answer rounded to `places`; a and b are two independent computations."""
    assert abs(float(a) - float(b)) < 1e-9, (skill, stem, a, b)
    s = abs(Fraction(float(a))) * 10 ** places
    frac = s - math.floor(s)
    assert abs(frac - Fraction(1, 2)) > Fraction(1, 1000), ("tie", skill, stem, a)
    q = Decimal(repr(float(a))).quantize(Decimal(1).scaleb(-places), rounding=ROUND_HALF_UP)
    ans = format(q, "f")
    assert ans not in ("0", "-0") or places == 0
    stem = f"{stem} Give the answer rounded to {places} decimal places."
    _emit(items, skill, stem, ans, work, nudge, step, 0.5 * 10 ** -places)


def _many(items, skill, cases, stem, key, chk, work, nudge, step):
    for c in cases:
        _rec(items, skill, stem(c), key(c), chk(c), work, nudge, step)


import statistics


def _ses_rec(xs, al, s0):
    s = s0
    for x in xs:
        s = al * x + (1 - al) * s
    return s


def _ses_closed(xs, al, s0):
    n = len(xs)
    return sum(al * (1 - al) ** (n - 1 - i) * x for i, x in enumerate(xs)) + (1 - al) ** n * s0


def _tfidf_a(docs, d, term):
    toks = docs[d].split()
    tf = toks.count(term) / len(toks)
    df = sum(1 for x in docs if term in x.split())
    return tf * math.log(len(docs) / df)


def _tfidf_b(docs, d, term):
    freq = {}
    for i, doc in enumerate(docs):
        for t in set(doc.split()):
            freq[t] = freq.get(t, 0) + 1
    words = docs[d].split()
    cnt = sum(1 for w in words if w == term)
    return (cnt / len(words)) * (math.log(len(docs)) - math.log(freq[term]))


def _acf_ar1(phi, k, n=400):
    psi = [phi ** j for j in range(n)]
    return sum(psi[j] * psi[j + k] for j in range(n - k)) / sum(p * p for p in psi)


def _acf_ma1(th):
    psi = [1, th]
    return psi[0] * psi[1] / (psi[0] ** 2 + psi[1] ** 2)


def _mixed_value(M):
    a, b, c, d = M[0][0], M[0][1], M[1][0], M[1][1]
    return Fraction(a * d - b * c, a + d - b - c)


def _mixed_grid(M):
    # row player maximises the minimum expected payoff, scanning x over a fine grid
    c1 = lambda x: x * M[0][0] + (1 - x) * M[1][0]
    c2 = lambda x: x * M[0][1] + (1 - x) * M[1][1]
    # the maximin point of two lines is where they cross: bisect on their difference
    lo, hi = 0.0, 1.0
    s = c1(lo) - c2(lo) > 0
    for _ in range(100):
        mid = (lo + hi) / 2
        if (c1(mid) - c2(mid) > 0) == s:
            lo = mid
        else:
            hi = mid
    return min(c1(lo), c2(lo))


def _ind_count_rec(vs, E):
    if not vs:
        return 1
    v = next(iter(vs))
    nbrs = {b if a == v else a for a, b in E if v in (a, b)}
    rest = vs - {v}
    E1 = [(a, b) for a, b in E if v not in (a, b)]
    E2 = [(a, b) for a, b in E1 if a not in nbrs and b not in nbrs]
    return _ind_count_rec(rest, E1) + _ind_count_rec(rest - nbrs, E2)


def _ind_count_brute(n, E):
    return sum(1 for m in range(1 << n) if all(not (m >> a & 1 and m >> b & 1) for a, b in E))


def _knap_dp(ws, cap):
    ways = [0] * (cap + 1)
    ways[0] = 1
    for w in ws:
        for c in range(cap, w - 1, -1):
            ways[c] += ways[c - w]
    return sum(ways)


def _knap_brute(ws, cap):
    return sum(1 for m in range(1 << len(ws)) if sum(w for i, w in enumerate(ws) if m >> i & 1) <= cap)


def _ternary(f, lo, hi):
    # f is a convex quadratic: bisect on the sign of a central difference (exact slope for quadratics)
    for _ in range(200):
        mid = (lo + hi) / 2
        if f(mid + 1) - f(mid - 1) > 0:
            hi = mid
        else:
            lo = mid
    return (lo + hi) / 2


def _build(items):
    # bayesian_vs_frequentist
    for a, b, k, n in ((1, 1, 7, 10), (2, 5, 12, 40), (3, 3, 4, 9)):
        aa, bb = a, b
        for i in range(n):
            if i < k:
                aa += 1
            else:
                bb += 1
        _recd(items, "bayesian_vs_frequentist",
              f"A Bayesian gives a coin's heads probability a Beta({a}, {b}) prior and then sees {k} heads in {n} flips. What is the posterior mean?",
              float(Fraction(a + k, a + b + n)), float(Fraction(aa, aa + bb)), 3,
              "Add the heads to the first parameter and the tails to the second.",
              "The mean of Beta(p, q) is p / (p + q).",
              "Divide the new first parameter by the new sum.")
    for k, n in ((7, 10), (12, 40), (30, 50)):
        data = [1] * k + [0] * (n - k)
        _recd(items, "bayesian_vs_frequentist",
              f"A frequentist estimates a coin's heads probability by p-hat = k / n from {k} heads in {n} flips. What is the standard error sqrt(p-hat (1 - p-hat) / n) of this estimate?",
              math.sqrt(k / n * (1 - k / n) / n), statistics.pstdev(data) / math.sqrt(n), 3,
              "The standard error uses the estimated proportion.",
              "Compute p-hat (1 - p-hat) / n.",
              "Take the square root.")
    # bayesian_vs_nonbayesian_ml
    for xs, s2, mu0, t2 in (([4.0, 5.0, 6.0, 5.0], 4.0, 0.0, 1.0), ([2.0, 3.0, 4.0], 1.0, 5.0, 2.0), ([10.0, 12.0, 8.0, 9.0, 11.0], 9.0, 6.0, 3.0)):
        n = len(xs)
        xbar = sum(xs) / n
        a = (n * xbar / s2 + mu0 / t2) / (n / s2 + 1 / t2)
        post = lambda m: -sum((x - m) ** 2 for x in xs) / (2 * s2) - (m - mu0) ** 2 / (2 * t2)
        b = _ternary(lambda m: -post(m), -100, 100)
        _recd(items, "bayesian_vs_nonbayesian_ml",
              f"Data {xs} are drawn from a normal distribution with known variance {s2} and unknown mean. The prior on the mean is normal with mean {mu0} and variance {t2}. What is the MAP estimate of the mean (the mode of the posterior)?",
              a, b, 3,
              "The posterior is normal, so its mode is its mean.",
              "Weight the sample mean and the prior mean by their precisions.",
              "Divide (n xbar / sigma^2 + mu0 / tau^2) by (n / sigma^2 + 1 / tau^2).")
    for xs, ys, lam in (([1, 2, 3], [2, 4, 5], 3), ([1, 2, 4], [3, 5, 9], 3), ([2, 3, 5, 6], [1, 2, 3, 5], 4)):
        sxy = sum(x * y for x, y in zip(xs, ys))
        sxx = sum(x * x for x in xs)
        w = Fraction(sxy, sxx + lam)
        loss = lambda w_: sum((y - w_ * x) ** 2 for x, y in zip(xs, ys)) + lam * w_ * w_
        _recd(items, "bayesian_vs_nonbayesian_ml",
              f"Ridge regression through the origin fits y = w x by minimising the sum of (y - w x)^2 plus {lam} w^2 (a Gaussian prior on w) for the points x = {xs}, y = {ys}. What is the best w?",
              float(w), _ternary(loss, -50, 50), 3,
              "Set the derivative of the penalised loss to zero.",
              "The result is sum(xy) / (sum(x^2) + lambda).",
              "Compute the two sums and divide.")
    # bigdata_time_series_text
    for xs, al, s0 in (([10, 12, 11, 14], 0.5, 10), ([20, 18, 22, 25, 24], 0.4, 20), ([5, 7, 6, 8, 9, 7], 0.3, 5)):
        _recd(items, "bigdata_time_series_text",
              f"Simple exponential smoothing with smoothing factor {al} starts from the level {s0} and updates it with the observations {xs} in order (new level = alpha x observation + (1 - alpha) x old level). What is the final level, which is the forecast for the next period?",
              _ses_rec(xs, al, s0), _ses_closed(xs, al, s0), 3,
              "Update the level once per observation.",
              "Each update weights the new observation by alpha.",
              "Apply the update repeatedly.")
    docs = ("big data big cluster spark", "spark stream text data", "text mining on big text corpus", "time series data big forecast")
    for d, term in ((0, "big"), (2, "text"), (1, "spark")):
        _recd(items, "bigdata_time_series_text",
              f"A corpus has the four documents {list(docs)}. The tf-idf weight of a term in a document is (count of the term in the document / number of words in the document) x ln(number of documents / number of documents that contain the term). What is the tf-idf weight of '{term}' in document number {d} (counting from 0)?",
              _tfidf_a(list(docs), d, term), _tfidf_b(list(docs), d, term), 3,
              "Compute the term frequency in the document.",
              "Then the inverse document frequency with the natural log.",
              "Multiply the two.")
    # box_jenkins
    for phi, k in ((0.6, 1), (0.5, 3), (-0.7, 2)):
        _recd(items, "box_jenkins",
              f"A stationary AR(1) process x_t = {phi} x_(t-1) + e_t has autocorrelation rho(k) = phi^k. What is the theoretical autocorrelation at lag {k}?",
              phi ** k, _acf_ar1(phi, k), 3,
              "For an AR(1) the autocorrelation decays geometrically.",
              "rho(k) = phi to the power k.",
              "Raise phi to the lag.")
    for th in (0.5, -0.8, 0.3):
        _recd(items, "box_jenkins",
              f"An MA(1) process x_t = e_t + ({th}) e_(t-1) has a lag-1 autocorrelation of theta / (1 + theta^2). What is it?",
              th / (1 + th * th), _acf_ma1(th), 3,
              "The only nonzero covariance at lag 1 is theta sigma^2.",
              "The variance is (1 + theta^2) sigma^2.",
              "Divide the two.")
    for n, s2, k in ((100, 2.5, 3), (200, 1.2, 5), (150, 0.8, 4)):
        _recd(items, "box_jenkins",
              f"A model with {k} parameters is fitted to {n} observations and the residual variance is {s2}. Using AIC = n ln(sigma^2) + 2k, what is the AIC?",
              n * math.log(s2) + 2 * k, sum(math.log(s2) for _ in range(n)) + 2 * k, 2,
              "Take the natural log of the residual variance.",
              "Multiply by the number of observations.",
              "Add twice the number of parameters.")
    # co_game_theory
    mixed = (([[3, -1], [-2, 4]]), ([[5, 1], [2, 6]]), ([[2, -3], [-1, 5]]), ([[4, 0], [1, 3]]))
    for M in mixed:
        v = _mixed_value(M)
        _recd(items, "co_game_theory",
              f"In a zero-sum game the row player's payoffs are {M} (rows are the row player's choices). It has no saddle point. By the minimax theorem, what is the value of the game when both players use their best mixed strategies?",
              float(v), _mixed_grid(M), 3,
              "Make the row player indifferent between the two columns.",
              "For [[a, b], [c, d]] the value is (ad - bc) / (a + d - b - c).",
              "Substitute the payoffs.")
    for M in ([[3, 2, 4], [5, 4, 6], [1, 0, 7]], [[4, 2, 3], [5, 3, 4], [1, 0, 6]], [[6, 5, 7], [3, 2, 4], [8, 5, 9]]):
        mm = max(min(r) for r in M)
        mx = min(max(M[i][j] for i in range(3)) for j in range(3))
        assert mm == mx
        _rec(items, "co_game_theory",
             f"In a zero-sum game the row player's payoffs are {M}. The game has a saddle point. What is the value of the game?",
             mm, mx,
             "The row player maximises the row minimum.",
             "The column player minimises the column maximum.",
             "At a saddle point the two are equal.")
    # combinatorial_problem_modelling
    for ws, cap in (([3, 5, 7, 2, 4], 10), ([4, 4, 6, 8, 3, 5], 12), ([2, 3, 5, 7, 11, 13], 15)):
        _rec(items, "combinatorial_problem_modelling",
             f"A 0-1 integer program has variables x_i (item i is taken) and the single constraint sum of w_i x_i <= {cap} with weights {ws}. How many 0-1 vectors satisfy the constraint (the empty selection counts)?",
             _knap_dp(ws, cap), _knap_brute(ws, cap),
             "Count the subsets whose total weight is at most the capacity.",
             "Count subsets by total weight.",
             "Add the counts for all weights up to the capacity.")
    gs = ((6, [(0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (5, 0)]), (7, [(0, 1), (0, 2), (0, 3), (1, 2), (3, 4), (4, 5), (5, 6)]), (6, [(0, 1), (1, 2), (0, 2), (3, 4), (4, 5), (3, 5)]))
    for n, E in gs:
        cons = ", ".join(f"x{a} + x{b} <= 1" for a, b in E)
        _rec(items, "combinatorial_problem_modelling",
             f"An independent-set model has 0-1 variables x0 to x{n - 1} and the constraints {cons}. How many 0-1 vectors satisfy all the constraints (the all-zero vector counts)?",
             _ind_count_rec(set(range(n)), E), _ind_count_brute(n, E),
             "Each constraint forbids choosing both ends of an edge.",
             "Count the sets with no two linked vertices.",
             "Branch on one vertex: leave it out, or take it and drop its neighbours.")
    # complex_vector_spaces
    pairs = (
        (((1, 2), (3, -1)), ((2, 0), (1, 1))),
        (((0, 1), (2, 2), (1, -1)), ((1, 1), (0, 3), (2, 0))),
        (((3, 0), (1, -2)), ((0, 2), (4, 1))),
    )
    for u, v in pairs:
        ip = sum(complex(a, b).conjugate() * complex(c, d) for (a, b), (c, d) in zip(u, v))
        re = sum(a * c + b * d for (a, b), (c, d) in zip(u, v))
        im = sum(a * d - b * c for (a, b), (c, d) in zip(u, v))
        ut = ", ".join(f"{a}{'+' if b >= 0 else '-'}{abs(b)}i" for a, b in u)
        vt = ", ".join(f"{a}{'+' if b >= 0 else '-'}{abs(b)}i" for a, b in v)
        _rec(items, "complex_vector_spaces",
             f"For complex vectors u = ({ut}) and v = ({vt}), the inner product is <u, v> = sum of conj(u_k) v_k. What is the real part of <u, v>?",
             re, int(ip.real), "Conjugate the entries of u first.",
             "conj(a + bi)(c + di) = (ac + bd) + (ad - bc)i.",
             "Add the real parts over all entries.")
        _rec(items, "complex_vector_spaces",
             f"For complex vectors u = ({ut}) and v = ({vt}), the inner product is <u, v> = sum of conj(u_k) v_k. What is the imaginary part of <u, v>?",
             im, int(ip.imag), "Conjugate the entries of u first.",
             "conj(a + bi)(c + di) = (ac + bd) + (ad - bc)i.",
             "Add the imaginary parts over all entries.")
        nrm = sum(a * a + b * b for a, b in u)
        _rec(items, "complex_vector_spaces",
             f"The complex vector u = ({ut}) has squared norm <u, u> = sum of |u_k|^2. What is its squared norm?",
             nrm, int(sum(abs(complex(a, b)) ** 2 for a, b in u) + 0.5),
             "The squared magnitude of a + bi is a^2 + b^2.",
             "Add over all the entries.",
             "Sum the squares of real and imaginary parts.")


def generate():
    _SEEN.clear()
    items = []
    _build(items)
    return items


if __name__ == "__main__":
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join(json.dumps(i, sort_keys=True) + "\n" for i in generate()))
