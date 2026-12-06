"""Numeric, independently checked quick items for v42 chunk 44."""

import json
import math
import random
import re
from decimal import ROUND_HALF_UP, Decimal
from fractions import Fraction
from itertools import combinations, permutations, product
from math import comb, factorial, gcd, isqrt
from pathlib import Path

FAMILY = "quick_v42_c44"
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


def _topo_orders_brute(n, prec):
    cnt = 0
    for p in permutations(range(n)):
        pos = {v: i for i, v in enumerate(p)}
        cnt += all(pos[a] < pos[b] for a, b in prec)
    return cnt


def _topo_dp(n, prec):
    pred = [0] * n
    for a, b in prec:
        pred[b] |= 1 << a
    dp = [0] * (1 << n)
    dp[0] = 1
    for m in range(1 << n):
        if dp[m]:
            for v in range(n):
                if not m >> v & 1 and pred[v] & ~m == 0:
                    dp[m | 1 << v] += dp[m]
    return dp[-1]


def _paint_a(n, k):
    # cubes with exactly k painted faces
    return {3: 8, 2: 12 * (n - 2), 1: 6 * (n - 2) ** 2, 0: (n - 2) ** 3}[k]


def _paint_b(n, k):
    c = 0
    for x, y, z in product(range(n), repeat=3):
        faces = sum(1 for v in (x, y, z) if v in (0, n - 1))
        c += faces == k
    return c


def _calc_prec(toks):
    # precedence climbing: + - (1, left), * (2, left), ^ (3, right)
    prec = {"+": (1, "L"), "-": (1, "L"), "*": (2, "L"), "^": (3, "R")}
    pos = [0]

    def parse(minp):
        lhs = int(toks[pos[0]])
        pos[0] += 1
        while pos[0] < len(toks) and prec[toks[pos[0]]][0] >= minp:
            op = toks[pos[0]]
            p, assoc = prec[op]
            pos[0] += 1
            rhs = parse(p + 1 if assoc == "L" else p)
            lhs = lhs + rhs if op == "+" else lhs - rhs if op == "-" else lhs * rhs if op == "*" else lhs ** rhs
        return lhs

    return parse(1)


def _py(toks):
    return eval("".join(toks).replace("^", "**"))


def _flat_left(toks):
    v = int(toks[0])
    for i in range(1, len(toks), 2):
        o, r = toks[i], int(toks[i + 1])
        v = v + r if o == "+" else v - r if o == "-" else v * r
    return v


def _flat_b(toks):
    acc = int(toks[0])
    rest = toks[1:]
    while rest:
        o, r, rest = rest[0], int(rest[1]), rest[2:]
        acc = eval(f"{acc}{o}{r}")
    return acc


def _table_a(P, T):
    return sum(P ** t for t in range(1, T + 1))


def _table_b(P, T):
    return (P ** (T + 1) - P) // (P - 1)


def _angle_a(a, m):
    th = math.asin(math.sqrt(a))
    M = 2 ** m
    y = round(th * M / math.pi)
    return math.sin(math.pi * y / M) ** 2


def _angle_b(a, m):
    th = math.asin(math.sqrt(a))
    M = 2 ** m
    best = min(range(M // 2 + 1), key=lambda y: abs(math.pi * y / M - th))
    return math.sin(math.pi * best / M) ** 2


def _simpson(f, lo, hi, N=2000):
    h = (hi - lo) / N
    s = f(lo) + f(hi)
    for i in range(1, N):
        s += f(lo + i * h) * (4 if i % 2 else 2)
    return s * h / 3


def _beta_mean_grid(a, b, N=2000):
    w = lambda p: p ** (a - 1) * (1 - p) ** (b - 1)
    return _simpson(lambda p: p * w(p), 0, 1, N) / _simpson(w, 0, 1, N)


def _beta_tail_grid(a, b, x, N=2000):
    w = lambda p: p ** (a - 1) * (1 - p) ** (b - 1)
    return _simpson(w, x, 1, N) / _simpson(w, 0, 1, N)


def _build(items):
    # web_architecture
    for n, rtt in ((10, 40), (24, 25), (7, 60)):
        _rec(items, "web_architecture",
             f"A web page is one HTML file plus {n} images on the same server. With non-persistent HTTP (a new TCP connection for each object, run one after another), each object costs 1 round trip to set up the connection and 1 round trip for the request and response. Transmission times are ignored. If one round trip takes {rtt} ms, how many ms does it take to load the whole page?",
             2 * (n + 1) * rtt, sum(2 * rtt for _ in range(n + 1)),
             "There are n + 1 objects.",
             "Each object takes two round trips.",
             "Multiply the objects by 2 round trips.")
        _rec(items, "web_architecture",
             f"A web page is one HTML file plus {n} images on the same server. With persistent HTTP without pipelining, one TCP connection is set up once (1 round trip) and then each object costs 1 round trip for its request and response, one after another. Transmission times are ignored. If one round trip takes {rtt} ms, how many ms does it take to load the whole page?",
             (1 + n + 1) * rtt, rtt + sum(rtt for _ in range(n + 1)),
             "Set up the connection once.",
             "Then each object needs one round trip.",
             "Add the setup to the n + 1 requests.")
    for lat_hit, lat_miss, hit in ((2, 100, 0.9), (5, 80, 0.75), (1, 200, 0.95)):
        ex = Fraction(str(hit)) * lat_hit + (1 - Fraction(str(hit))) * lat_miss
        _recd(items, "web_architecture",
              f"A web cache answers a request in {lat_hit} ms on a hit and the request takes {lat_miss} ms on a miss (the origin server answers). The hit ratio is {hit}. What is the average response time in milliseconds?",
              float(ex), hit * lat_hit + (1 - hit) * lat_miss, 2,
              "Weight each latency by its probability.",
              "The miss ratio is 1 minus the hit ratio.",
              "Average = h x hit time + (1 - h) x miss time.")
    # x_analytical_reasoning
    for n, pair in ((6, (0, 1)), (7, (2, 3)), (5, (0, 4))):
        a = 2 * factorial(n - 1)
        _rec(items, "x_analytical_reasoning",
             f"{n} friends sit in a row of {n} chairs. Two particular friends insist on sitting next to each other (in either order). In how many different arrangements can all {n} be seated?",
             a, sum(1 for p in permutations(range(n)) if abs(p.index(pair[0]) - p.index(pair[1])) == 1),
             "Treat the two friends as one block.",
             "The block can be arranged in 2 ways inside.",
             "Count the arrangements of n - 1 units times 2.")
    for n in (5, 6, 7):
        _rec(items, "x_analytical_reasoning",
             f"{n} people stand in a line. Two particular people, Ann and Raj, must not stand next to each other. In how many different orders can the line form?",
             factorial(n) - 2 * factorial(n - 1), sum(1 for p in permutations(range(n)) if abs(p.index(0) - p.index(1)) != 1),
             "Subtract the arrangements where they are together from all arrangements.",
             "Together: treat them as one block, with 2 inner orders.",
             "n! - 2(n - 1)!.")
    for n, prec in ((5, [(0, 1), (1, 2), (3, 4)]), (6, [(0, 3), (1, 3), (2, 4), (3, 5)]), (5, [(0, 2), (1, 2), (2, 3), (2, 4)])):
        _rec(items, "x_analytical_reasoning",
             f"Tasks 0 to {n - 1} are done one at a time. The rules are: " + ", ".join(f"task {a} before task {b}" for a, b in prec) + f". In how many different orders can all {n} tasks be done?",
             _topo_dp(n, prec), _topo_orders_brute(n, prec),
             "List the rules as a precedence graph.",
             "Count the orders that respect every rule.",
             "Count the linear extensions.")
    # x_spatial_reasoning
    for n, k in ((4, 2), (5, 1), (6, 0), (5, 3)):
        _rec(items, "x_spatial_reasoning",
             f"A {n} x {n} x {n} cube is painted red on all six outer faces and then cut into {n ** 3} unit cubes. How many unit cubes have exactly {k} red face{'s' if k != 1 else ''}?",
             _paint_a(n, k), _paint_b(n, k),
             "Classify the unit cubes as corner, edge, face or inner.",
             "Count each kind with the number of faces it shows.",
             "Corners show 3, edges 2, faces 1 and inner cubes 0.")
    for n in (4, 6):
        _rec(items, "x_spatial_reasoning",
             f"How many squares of all sizes (with sides along the grid lines) are in an {n} x {n} grid of unit squares?",
             n * (n + 1) * (2 * n + 1) // 6, sum((n - s + 1) ** 2 for s in range(1, n + 1)),
             "Count the squares of each side length.",
             "Side s fits in (n - s + 1)^2 positions.",
             "Add over all sizes.")
    # yacc_bison
    exprs = (["2", "+", "3", "*", "4", "-", "5"], ["2", "*", "3", "+", "4", "*", "5"], ["2", "^", "3", "^", "2", "+", "1"], ["8", "-", "3", "-", "2", "*", "2"])
    for ex in exprs:
        decl = "%left '+' '-' then %left '*' then %right '^' (later lines bind tighter)"
        _rec(items, "yacc_bison",
             f"A Yacc grammar for expressions uses E : E '+' E | E '-' E | E '*' E | E '^' E | NUM with the declarations {decl}. What value does the parser compute for the input {' '.join(ex)}?",
             _calc_prec(ex), _py(ex),
             "The later a declaration, the higher the precedence.",
             "%left groups equal operators from the left and %right from the right.",
             "Apply the higher precedence operators first.")
    for ex in list(exprs[:2]) + [["6", "-", "2", "*", "3", "+", "4"]]:
        _rec(items, "yacc_bison",
             f"A Yacc grammar for expressions uses E : E '+' E | E '-' E | E '*' E | NUM with the single declaration %left '+' '-' '*' (all three operators on one line). What value does the parser compute for the input {' '.join(ex)}?",
             _flat_left(ex), _flat_b(ex),
             "Operators declared on the same line have equal precedence.",
             "%left means they group from the left.",
             "Evaluate strictly from left to right.")
    # agent_types
    for P, T in ((4, 5), (3, 8), (10, 4), (2, 12)):
        _rec(items, "agent_types",
             f"A table-driven agent looks up its action in a table indexed by the complete percept sequence. There are {P} possible percepts and the agent lives for {T} time steps, so the table needs one entry for every sequence of 1 to {T} percepts. How many entries does the table have?",
             _table_a(P, T), _table_b(P, T),
             "A sequence of length t has P^t possibilities.",
             "Add the counts for lengths 1 to T.",
             "Use the geometric sum.")
    for n in (3, 4, 5):
        states = sum(1 for room in range(n) for dirt in product((0, 1), repeat=n))
        _rec(items, "agent_types",
             f"A model-based vacuum agent keeps an internal state made of its own position among {n} rooms in a row and a clean-or-dirty flag for each room. How many different internal states are possible?",
             n * 2 ** n, states,
             "The position and each flag are independent choices.",
             "Each room has 2 flag values.",
             "Multiply the position choices by 2^n.")
    # amplitude_estimation
    for a, m in ((0.3, 4), (0.12, 5), (0.5, 3), (0.7, 6)):
        _recd(items, "amplitude_estimation",
              f"A quantum amplitude estimation circuit with {m} counting qubits (M = 2^{m}) estimates a = sin^2(theta) as sin^2(pi y / M), where y is the integer in 0 to M/2 with pi y / M closest to theta. The true value is a = {a}. What estimate does it output?",
              _angle_a(a, m), _angle_b(a, m), 3,
              "Find theta = arcsin of the square root of a.",
              "Pick y as the nearest multiple of pi / M.",
              "Evaluate sin^2 at that angle.")
    for m in (3, 5, 8):
        calls = sum(2 ** j for j in range(m))
        _rec(items, "amplitude_estimation",
             f"In the standard amplitude estimation circuit with {m} counting qubits, the counting qubit j (j = 0, 1, ...) controls 2^j applications of the Grover iterate Q. How many applications of Q are used in total?",
             2 ** m - 1, calls,
             "Add up 2^j over the counting qubits.",
             "The sum is a geometric series.",
             "Total = 2^m - 1.")
    # bayes_in_r
    for a, b, k, n in ((2, 3, 7, 10), (1, 1, 12, 20), (4, 2, 3, 15)):
        _recd(items, "bayes_in_r",
              f"A binomial likelihood with {k} successes in {n} trials is combined with a Beta({a}, {b}) prior for the success probability. What is the posterior mean?",
              (a + k) / (a + b + n), _beta_mean_grid(a + k, b + n - k), 3,
              "The posterior is Beta(a + k, b + n - k).",
              "The mean of Beta(p, q) is p / (p + q).",
              "Divide a + k by a + b + n.")
    for a, b, x in ((3, 4, 0.5), (5, 2, 0.6), (2, 6, 0.3)):
        nn_ = a + b - 1
        tail = sum(comb(nn_, j) * x ** j * (1 - x) ** (nn_ - j) for j in range(0, a))
        _recd(items, "bayes_in_r",
              f"The posterior distribution of a probability theta is Beta({a}, {b}). What is P(theta > {x})?",
              tail, _beta_tail_grid(a, b, x), 3,
              "For whole-number parameters the Beta tail equals a binomial probability.",
              "P(Beta(a, b) > x) = P(Binomial(a + b - 1, x) at most a - 1).",
              "Add the binomial terms for 0 to a - 1 successes.")
    # bayesian_case_studies
    for k, n in ((8, 10), (12, 20), (30, 50)):
        bf = Fraction(2 ** n, (n + 1) * comb(n, k))
        m1 = Fraction(1, 2 ** n)
        m2 = Fraction(factorial(k) * factorial(n - k), factorial(n + 1))
        _recd(items, "bayesian_case_studies",
              f"Two models explain a particular sequence of {n} coin flips with {k} heads: M0 says the coin is fair, and M1 puts a uniform prior on the heads probability. What is the Bayes factor P(data | M1) / P(data | M0)?",
              float(m2 / m1), float(bf), 3,
              "The marginal likelihood of M1 integrates the likelihood over the prior.",
              "For the uniform prior it is k! (n - k)! / (n + 1)!.",
              "Divide it by the likelihood 2^-n of the fair coin.")
    for a, b, k, n in ((1, 1, 7, 10), (2, 2, 8, 13), (3, 1, 4, 8)):
        pa = Fraction(a + k, a + b + n)
        aa, bb = a, b
        for i in range(n):
            if i < k:
                aa += 1
            else:
                bb += 1
        _recd(items, "bayesian_case_studies",
              f"A Beta({a}, {b}) prior is used for the success probability of a process. After {k} successes and {n - k} failures, what is the posterior predictive probability that the next trial succeeds?",
              float(pa), float(Fraction(aa, aa + bb)), 3,
              "The predictive probability is the posterior mean.",
              "Update the Beta parameters with the counts.",
              "Divide the new first parameter by the sum.")


def generate():
    _SEEN.clear()
    items = []
    _build(items)
    return items


if __name__ == "__main__":
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join(json.dumps(i, sort_keys=True) + "\n" for i in generate()))
