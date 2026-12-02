"""Numeric, independently checked quick items for v42 chunk 19."""

import json
from itertools import combinations, permutations, product
from math import comb, factorial, gcd, isqrt
from pathlib import Path

FAMILY = "quick_v42_c19"
OUT = Path(__file__).resolve().parents[2] / "out" / f"{FAMILY}.jsonl"
_SEEN = {}


def _rec(items, skill, stem, value, independent, work, nudge, step):
    assert value == independent, (skill, stem, value, independent)
    k = _SEEN[skill] = _SEEN.get(skill, 0) + 1
    items.append({
        "id": f"g_{FAMILY}_{skill}_{k:02d}", "family": FAMILY,
        "question_text": stem, "source_kind": "generated", "needs_figure": False,
        "checked_by": "independent second computation",
        "key_receipt": {"method": "independent second computation", "value": str(value)},
        "solution": f"{work} The result is {value}.",
        "hint": {"nudge": nudge, "step": step}, "tests": [{"skill": skill, "w": 1.0}],
        "difficulty_parts": {"calculation": 2, "concepts": 2, "insight": 1, "length": 1},
        "difficulty_raw": 6, "format": "numeric", "answer": str(value),
        "answer_value": float(value), "tolerance": 0,
    })


import random
from fractions import Fraction

import networkx as nx


def _num_jac_det(f, x, y):
    """Determinant of the Jacobian by Richardson-extrapolated central differences (exact for cubics)."""
    def d(i, var, h):
        def val(sx, sy):
            return f(x + sx, y + sy)[i]
        if var == 0:
            return (val(h, 0) - val(-h, 0)) / (2 * h)
        return (val(0, h) - val(0, -h)) / (2 * h)

    def dd(i, var):
        h = Fraction(1, 2)
        return (4 * d(i, var, h / 2) - d(i, var, h)) / 3

    return dd(0, 0) * dd(1, 1) - dd(0, 1) * dd(1, 0)


def _church(n):
    return lambda f: lambda x: _apply_n(f, n, x)


def _apply_n(f, n, x):
    for _ in range(n):
        x = f(x)
    return x


def _unchurch(c):
    return c(lambda k: k + 1)(0)


def _switch_a(ports, frames):
    table, copies = {}, 0
    for src, dst, inp in frames:
        table[src] = inp
        copies += (ports - 1) if dst not in table else (0 if table[dst] == inp else 1)
    return copies


def _switch_b(ports, frames):
    known = []
    out = []
    for src, dst, inp in frames:
        known = [(m, p) for m, p in known if m != src] + [(src, inp)]
        hit = [p for m, p in known if m == dst]
        out.append(list(range(ports - 1)) if not hit else ([] if hit[0] == inp else [hit[0]]))
    return sum(len(o) for o in out)


def _lfp_steps(n, step):
    s, applications = set(), 0
    while True:
        nxt = {0} | {x + step for x in s if x + step <= n}
        applications += 1
        if nxt == s:
            return len(s), applications
        s = nxt


def _tb_sim(times, T, b):
    tokens, last, ok = Fraction(b), 0, 0
    for t in times:
        tokens = min(Fraction(b), tokens + Fraction(t - last, T))
        last = t
        if tokens >= 1:
            tokens -= 1
            ok += 1
    return ok


def _tb_gcra(times, T, b):
    tat, ok = Fraction(0), 0
    for t in times:
        if t >= tat - (b - 1) * T:
            tat = max(Fraction(t), tat) + T
            ok += 1
    return ok


def _fit_a(pts):
    n = len(pts)
    sx = sum(x for x, _ in pts)
    sy = sum(y for _, y in pts)
    sxx = sum(x * x for x, _ in pts)
    sxy = sum(x * y for x, y in pts)
    m = Fraction(n * sxy - sx * sy, n * sxx - sx * sx)
    return m, Fraction(sy, n) - m * Fraction(sx, n)


def _fit_b(pts):
    n = len(pts)
    mx, my = Fraction(sum(x for x, _ in pts), n), Fraction(sum(y for _, y in pts), n)
    m = sum((x - mx) * (y - my) for x, y in pts) / sum((x - mx) ** 2 for x, _ in pts)
    return m, my - m * mx


def _int_dataset(seed):
    rng = random.Random(seed)
    while True:
        xs = list(range(-2, 3))
        pts = [(x, rng.randint(-10, 20)) for x in xs]
        m, c = _fit_a(pts)
        if m.denominator == 1 and c.denominator == 1 and m != 0:
            return pts


def _build(items):
    # jacobians
    fs = (
        ("(x^2*y, x + y^3)", lambda x, y: (x * x * y, x + y ** 3), lambda x, y: 2 * x * y * 3 * y * y - x * x * 1, (2, 1)),
        ("(x*y, x^2 - y^2)", lambda x, y: (x * y, x * x - y * y), lambda x, y: y * (-2 * y) - x * (2 * x), (3, 2)),
        ("(x^3 + y, x*y^2)", lambda x, y: (x ** 3 + y, x * y * y), lambda x, y: 3 * x * x * 2 * x * y - 1 * y * y, (2, 3)),
    )
    for label, f, det, (x, y) in fs:
        _rec(items, "jacobians",
             f"Let F(x, y) = {label}. What is the determinant of the Jacobian matrix of F at the point ({x}, {y})?",
             det(x, y), int(_num_jac_det(f, Fraction(x), Fraction(y))),
             "Build the 2x2 matrix of partial derivatives and take its determinant.",
             "Rows are the components of F, columns are x and y.",
             "Evaluate each partial derivative at the point, then compute ad - bc.")
    # kuratowski_wagner
    for n in (5, 6, 8):
        H = nx.Graph()
        H.add_nodes_from(range(n))
        for e in nx.complete_graph(n).edges():
            H.add_edge(*e)
            if not nx.check_planarity(H)[0]:
                H.remove_edge(*e)
        _rec(items, "kuratowski_wagner",
             f"A planar graph on n >= 3 vertices has at most 3n - 6 edges. What is the smallest number of edges that must be deleted from the complete graph K{n} to make it planar?",
             comb(n, 2) - (3 * n - 6), comb(n, 2) - H.number_of_edges(),
             f"K{n} has {comb(n, 2)} edges and a maximal planar graph on {n} vertices has {3 * n - 6}.",
             "Maximal planar graphs are triangulations.",
             "Subtract the planar maximum from the edge count of the complete graph.")
    for v, e in ((8, 12), (10, 20), (6, 9)):
        G = nx.cycle_graph(v)  # connected planar skeleton, then add chords while planar
        for a in range(v):
            for b in range(a + 2, v):
                if G.number_of_edges() < e and not G.has_edge(a, b) and not (a == 0 and b == v - 1):
                    G.add_edge(a, b)
                    if not nx.check_planarity(G)[0]:
                        G.remove_edge(a, b)
        if G.number_of_edges() != e:
            continue
        ok, emb = nx.check_planarity(G)
        faces, seen = 0, set()
        for u, w in emb.edges():
            if (u, w) in seen:
                continue
            faces += 1
            emb.traverse_face(u, w, mark_half_edges=seen)
        _rec(items, "kuratowski_wagner",
             f"A connected planar graph has {v} vertices and {e} edges. How many faces does any planar drawing have, counting the outer face?",
             e - v + 2, faces,
             "Euler's formula gives V - E + F = 2.",
             "The outer face counts.",
             "Rearrange Euler's formula for F.")
    # lambda_calculus
    def plus(m): return lambda n: lambda f: lambda x: m(f)(n(f)(x))
    def mult(m): return lambda n: lambda f: m(n(f))
    def expo(m): return lambda n: n(m)
    c = _church
    exprs = (
        ("MULT 3 4", 3 * 4, _unchurch(mult(c(3))(c(4)))),
        ("PLUS 5 (MULT 2 3)", 5 + 2 * 3, _unchurch(plus(c(5))(mult(c(2))(c(3))))),
        ("EXP 2 5", 2 ** 5, _unchurch(expo(c(2))(c(5)))),
    )
    for label, val, run in exprs:
        _rec(items, "lambda_calculus",
             f"Using Church numerals (n = lambda f. lambda x. f applied n times to x), PLUS = lambda m n f x. m f (n f x), MULT = lambda m n f. m (n f) and EXP = lambda m n. n m, what natural number does {label} beta-reduce to?",
             val, run,
             "Reduce by beta steps and read off how many times f is applied.",
             "Church numeral n applies f exactly n times.",
             "Translate PLUS, MULT and EXP into addition, multiplication and powers.")
    # lan_ethernet_switching
    for d, v, R in ((2500, 200_000_000, 10_000_000), (1000, 200_000_000, 100_000_000), (500, 250_000_000, 50_000_000)):
        bits = Fraction(2 * d, v) * R
        assert bits.denominator == 1
        _rec(items, "lan_ethernet_switching",
             f"In CSMA/CD the minimum frame must last at least one round-trip propagation time. A {d} m segment has propagation speed {v} m/s and bit rate {R} bits/s. What is the minimum frame size in bits?",
             int(bits), 2 * d * R // v,
             "A sender must still be transmitting when a collision signal returns.",
             "The round trip is twice the one-way delay.",
             "Multiply the round-trip time by the bit rate.")
    seqs = (
        (4, [("A", "B", 0), ("B", "A", 1), ("A", "B", 0), ("C", "A", 2)]),
        (3, [("A", "B", 0), ("B", "C", 1), ("C", "B", 2), ("B", "A", 1), ("A", "C", 0)]),
        (5, [("A", "Z", 0), ("Z", "A", 4), ("B", "A", 1), ("A", "B", 0), ("A", "Z", 0)]),
    )
    for ports, fr in seqs:
        _rec(items, "lan_ethernet_switching",
             f"A learning switch with {ports} ports starts with an empty table. It learns each frame's source on arrival, then forwards by the destination: unknown destinations are flooded to every other port, known ones go to one port, and frames to the arrival port are dropped. Frames (source, destination, arrival port): {fr}. How many frame copies leave the switch in total?",
             _switch_a(ports, fr), _switch_b(ports, fr),
             "Track the table after each frame and count output copies.",
             "Flooding makes ports - 1 copies.",
             "Update the table first, then look up the destination.")
    # lattices_fixpoints
    for n, step in ((9, 2), (20, 3), (15, 4)):
        size, apps = _lfp_steps(n, step)
        _rec(items, "lattices_fixpoints",
             f"Over subsets of {{0, ..., {n}}} ordered by inclusion, f(S) = {{0}} union {{x + {step} : x in S, x + {step} <= {n}}} is monotone. How many elements does its least fixed point have?",
             len(range(0, n + 1, step)), size,
             f"The least fixed point is the multiples of {step} up to {n}.",
             "Start from the empty set and iterate f.",
             "Each iteration adds one new multiple.")
        _rec(items, "lattices_fixpoints",
             f"Starting from the empty set, apply f(S) = {{0}} union {{x + {step} : x in S, x + {step} <= {n}}} repeatedly, over subsets of {{0, ..., {n}}}. How many applications of f are needed before an application leaves S unchanged (counting that final unchanged application)?",
             len(range(0, n + 1, step)) + 1, apps,
             "Each of the first applications adds one element; one more confirms stability.",
             "The iteration grows by one element each time.",
             "Add one to the size of the fixed point.")
    # lazy_evaluation
    for n, k in ((10, 3), (100, 4), (1000, 5)):
        calls = [0]

        def f(x):
            calls[0] += 1
            return x * x

        gen = (f(x) for x in range(n))
        for _ in range(k):
            next(gen)
        _rec(items, "lazy_evaluation",
             f"Under lazy evaluation, take {k} (map f [1..{n}]) evaluates only the elements it needs. How many calls to f are made when taking the first {k} results?",
             k, calls[0],
             "Lazy evaluation computes list elements on demand.",
             "Only demanded elements are computed.",
             f"Only the first {k} elements are demanded.")
    for n, j in ((8, 3), (12, 6), (5, 1)):
        evaluated = [0]

        def cond(i):
            evaluated[0] += 1
            return i != j

        all((cond(i) for i in range(1, n + 1)))
        _rec(items, "lazy_evaluation",
             f"A short-circuit conjunction c1 && c2 && ... && c{n} evaluates left to right and stops at the first false operand. Only c{j} is false. How many operands are evaluated?",
             j, evaluated[0],
             f"Evaluation stops at operand {j}.",
             "Operands after the first false one are never evaluated.",
             f"Count operands up to and including c{j}.")
    for cost, uses in ((7, 2), (11, 3), (5, 4)):
        by_need = cost
        by_name = sum(cost for _ in range(uses))
        _rec(items, "lazy_evaluation",
             f"A function body uses its argument {uses} times. The argument expression costs {cost} reduction steps to evaluate. How many steps are spent evaluating that argument under call-by-name, which re-evaluates it at each use?",
             cost * uses, by_name,
             "Call-by-name substitutes the unevaluated expression, so each use evaluates it again.",
             "Call-by-need would evaluate it once.",
             "Multiply the cost by the number of uses.")
    # leaky_token_bucket
    for times, T, b in (([0, 1, 2, 3, 4, 5], 2, 2), ([0, 0, 0, 1, 9, 9, 9, 10], 3, 3), ([0, 1, 2, 3, 4, 5, 6, 7], 3, 1)):
        _rec(items, "leaky_token_bucket",
             f"A token bucket holds up to {b} tokens and starts full. One token is added every {T} time units. Each packet needs one token and is dropped if none is available. Packets arrive at times {times}. How many are accepted?",
             _tb_sim(times, T, b), _tb_gcra(times, T, b),
             "Refill the bucket for the elapsed time, then spend a token if possible.",
             "The token count is capped at the bucket depth.",
             "Trace the token count packet by packet.")
    for bsz, R, r in ((6000, 2000, 500), (9000, 5000, 2000), (4000, 1500, 500)):
        tokens, t = bsz, 0
        while tokens > 0:
            tokens -= R - r
            t += 1
        _rec(items, "leaky_token_bucket",
             f"A token bucket of depth {bsz} bytes starts full and refills at {r} bytes per second. A source sends at {R} bytes per second continuously. After how many whole seconds does the bucket run out of tokens? (The result is a whole number of seconds.)",
             bsz // (R - r), t,
             "The bucket drains at the sending rate minus the refill rate.",
             "Net drain per second is R - r.",
             "Divide the depth by the net drain.")
    # least_squares
    for seed, what in ((1, "slope"), (2, "intercept"), (3, "slope")):
        pts = _int_dataset(seed)
        m, c = _fit_a(pts)
        m2, c2 = _fit_b(pts)
        v = m if what == "slope" else c
        w = m2 if what == "slope" else c2
        _rec(items, "least_squares",
             f"The least-squares line y = m*x + c is fitted to the points {pts}. What is the {what}?",
             int(v), int(w),
             "Use the normal equations on the sums of x, y, x^2 and xy.",
             "The x values are symmetric about zero.",
             f"Compute the {what} from the sums.")
    for seed in (4, 5, 6):
        pts = _int_dataset(seed)
        m, c = _fit_a(pts)
        m2, c2 = _fit_b(pts)
        _rec(items, "least_squares",
             f"The least-squares line is fitted to the points {pts}. What does it predict for y at x = 4?",
             int(4 * m + c), int(4 * m2 + c2),
             "Fit the line first, then evaluate it at x = 4.",
             "Compute slope and intercept.",
             "Plug x = 4 into y = m*x + c.")


def generate():
    _SEEN.clear()
    items = []
    _build(items)
    return items


if __name__ == "__main__":
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join(json.dumps(i, sort_keys=True) + "\n" for i in generate()))
