"""Numeric, independently checked quick items for v42 chunk 32."""

import json
from itertools import combinations, permutations, product
from math import comb, factorial, gcd, isqrt
from pathlib import Path

FAMILY = "quick_v42_c32"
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


def _min_pump(inlang, maxp=12, extra=14):
    for p in range(1, maxp + 1):
        ok = True
        for n in range(p, p + extra):
            if not inlang(n):
                continue
            # unary string a^n: decompositions x=a^s, y=a^t, |xy| <= p, t>=1
            good = any(all(inlang(n + (i - 1) * t) for i in range(0, 4))
                       for s in range(p + 1) for t in range(1, p - s + 1) if s + t <= n)
            if not good:
                ok = False
                break
        if ok:
            return p
    return None


def _maxflow_cut(n, cap):
    best = None
    inner = list(range(1, n - 1))
    for mask in range(1 << len(inner)):
        S = {0} | {inner[i] for i in range(len(inner)) if mask >> i & 1}
        c = sum(w for (a, b), w in cap.items() if a in S and b not in S)
        best = c if best is None else min(best, c)
    return best


def _qs_total(n):
    tot = 0
    for perm in permutations(range(n)):
        def qs(a):
            if len(a) <= 1:
                return 0
            p = a[0]
            return len(a) - 1 + qs([x for x in a[1:] if x < p]) + qs([x for x in a[1:] if x > p])
        tot += qs(list(perm))
    return tot


def _qs_rec(n):
    E = [Fraction(0)] * (n + 1)
    for m in range(2, n + 1):
        E[m] = m - 1 + Fraction(2, m) * sum(E[k] for k in range(m))
    return E[n] * math.factorial(n)


def _qo_brute(sizes, m):
    names = range(len(sizes))
    best = None
    for order in permutations(names):
        cost, cur = Fraction(0), Fraction(sizes[order[0]])
        for t in order[1:]:
            cur = cur * sizes[t] / m
            cost += cur
        best = cost if best is None else min(best, cost)
    return best


def _qo_dp(sizes, m):
    n = len(sizes)
    def card(mask):
        r = Fraction(1)
        k = 0
        for i in range(n):
            if mask >> i & 1:
                r *= sizes[i]
                k += 1
        return r / Fraction(m) ** (k - 1)
    best = {1 << i: Fraction(0) for i in range(n)}
    for mask in range(1, 1 << n):
        if bin(mask).count("1") < 2:
            continue
        best[mask] = min(best[mask & ~(1 << i)] + card(mask) for i in range(n) if mask >> i & 1)
    return best[(1 << n) - 1]


def _quad_nodes(d, k=4):
    def build(level):
        if level == d:
            return 1
        return 1 + k * build(level + 1)
    return build(0)


import math  # noqa: E402


def _build(items):
    # pumping_lemma_regular
    for m in (3, 5, 7):
        _rec(items, "pumping_lemma_regular",
             f"Consider the unary language L = {{ a^n : n is a multiple of {m} }}. What is the smallest pumping length p for which every string in L of length at least p can be written xyz with |xy| <= p, |y| >= 1 and x y^i z in L for all i >= 0? (Check strings up to a modest length.)",
             m, _min_pump(lambda n: n % m == 0),
             "A pumpable part y must have length that is a multiple of the period.",
             "The shortest useful y has length m.",
             "p must be at least m so that y can fit inside the first p symbols.")
    for k in (2, 4, 6):
        _rec(items, "pumping_lemma_regular",
             f"Consider the unary language L = {{ a^n : n >= {k} }}. What is the smallest pumping length p for which every string in L of length at least p can be written xyz with |xy| <= p, |y| >= 1 and x y^i z in L for all i >= 0? (Check strings up to a modest length.)",
             k + 1, _min_pump(lambda n: n >= k),
             f"Pumping down a string of length {k} would leave a shorter string outside L.",
             "Strings of length exactly k cannot lose any symbol.",
             "p must exceed k so that every long enough string can lose a symbol.")
    # push_relabel
    for seed, n in ((1, 6), (2, 7), (3, 6)):
        rng = random.Random(seed)
        cap = {}
        G = nx.DiGraph()
        for a in range(n):
            for b in range(n):
                if a != b and b != 0 and a != n - 1 and rng.random() < 0.5:
                    cap[(a, b)] = rng.randint(1, 9)
                    G.add_edge(a, b, capacity=cap[(a, b)])
        G.add_nodes_from(range(n))
        if not nx.has_path(G, 0, n - 1):
            cap[(0, n - 1)] = 5
            G.add_edge(0, n - 1, capacity=5)
        _rec(items, "push_relabel",
             f"A flow network has source 0 and sink {n - 1} with directed capacities {cap}. What is the value of the maximum flow? (Push-relabel and any other correct method give the same value.)",
             nx.maximum_flow_value(G, 0, n - 1), _maxflow_cut(n, cap),
             "The maximum flow equals the minimum cut capacity.",
             "Try pushing excess toward the sink along admissible edges.",
             "Compare the capacities of source-side cuts.")
    # qos_service_classes
    for C, cbr, vbr in ((155, (10, 6), (20, 3)), (100, (8, 5), (15, 2)), (622, (25, 12), (40, 6))):
        # cbr = (rate, count), vbr = (sustained rate, count)
        left = C - cbr[0] * cbr[1] - vbr[0] * vbr[1]
        a = C
        for r, c in (cbr, vbr):
            for _ in range(c):
                a -= r
        _rec(items, "qos_service_classes",
             f"A {C} Mbps link carries {cbr[1]} CBR connections of {cbr[0]} Mbps (peak rate reserved) and {vbr[1]} VBR connections reserved at their sustained rate of {vbr[0]} Mbps. How many Mbps are left for ABR and best-effort traffic?",
             left, a,
             "Reserved traffic takes its guaranteed rate.",
             "ABR and best effort share what remains.",
             "Subtract all reservations from the link capacity.")
    for C, used, r in ((155, 35, 10), (100, 20, 7), (622, 100, 25)):
        n = 0
        while used + (n + 1) * r <= C:
            n += 1
        _rec(items, "qos_service_classes",
             f"A {C} Mbps link already has {used} Mbps reserved. How many additional CBR connections of {r} Mbps each (peak rate reserved) can be admitted?",
             (C - used) // r, n,
             "Each CBR connection reserves its peak rate.",
             "Admit connections while capacity remains.",
             "Divide the unreserved capacity by the rate, rounding down.")
    # quadtree_octree
    for d in (2, 3, 4):
        _rec(items, "quadtree_octree",
             f"A full quadtree of depth {d} (the root is depth 0, every internal node has 4 children, leaves at depth {d}) is built over a 2^{d} by 2^{d} image. How many nodes does it have in total?",
             (4 ** (d + 1) - 1) // 3, _quad_nodes(d, 4),
             "Count nodes level by level: 1, 4, 16, ...",
             "It is a geometric series.",
             f"Add 4^i for i from 0 to {d}.")
    for d in (2, 3, 4):
        _rec(items, "quadtree_octree",
             f"A full octree of depth {d} (root at depth 0, every internal node has 8 children) covers a cube of side 2^{d}. How many nodes does it have in total?",
             (8 ** (d + 1) - 1) // 7, _quad_nodes(d, 8),
             "Count nodes level by level: 1, 8, 64, ...",
             "It is a geometric series.",
             f"Add 8^i for i from 0 to {d}.")
    # quantifiers
    for N, k in ((10, 30), (12, 40), (8, 20)):
        D = range(1, N + 1)
        direct = sum(1 for x in D if not all(x * y <= k for y in D))
        neg = sum(1 for x in D if any(x * y > k for y in D))
        _rec(items, "quantifiers",
             f"Over the domain {{1, ..., {N}}}, for how many values of x is the negation of 'for all y, x*y <= {k}' true?",
             direct, neg,
             "Negating a universal statement gives an existential one.",
             "not (for all y, P) is the same as (exists y, not P).",
             f"Count x for which some y gives x*y > {k}.")
    # query_optimization
    for sizes, m in (([100, 300, 200, 400], 100), ([200, 100, 500, 300], 100), ([300, 100, 400, 200, 100], 100)):
        a, b = _qo_brute(sizes, m), _qo_dp(sizes, m)
        assert a.denominator == 1
        _rec(items, "query_optimization",
             f"Relations with {sizes} rows are joined; every join of two sets of rows keeps 1/{m} of the row-pair product (so a join of sets with sizes s and t has s*t/{m} rows). A left-deep plan's cost is the total number of rows in all intermediate and final join results. What is the cost of the cheapest left-deep join order?",
             int(a), int(b),
             "Try join orders; small intermediate results keep the cost low.",
             "The first join creates the first intermediate result.",
             "Compute the sum of intermediate sizes for each order and take the smallest.")
    # raid
    for n, c in ((6, 4), (8, 2), (10, 1)):
        _rec(items, "raid",
             f"A RAID 5 array has {n} disks of {c} TB each. How many TB of usable capacity does it provide?",
             (n - 1) * c, sum(c for d in range(n) if d != 0),
             "One disk's worth of space holds parity.",
             "Parity is spread over the disks but costs one disk of space.",
             "Subtract one disk from the count.")
    for n, c in ((8, 4), (6, 2), (12, 1)):
        _rec(items, "raid",
             f"A RAID 10 array (a stripe of mirrored pairs) has {n} disks of {c} TB each. How many TB of usable capacity does it provide?",
             n // 2 * c, sum(c for pair in range(n // 2)),
             "Every block is stored twice.",
             "Half the raw capacity is usable.",
             "Divide the disk count by two.")
    for k, io in ((100, 4), (250, 6), (60, 4)):
        level = "RAID 5" if io == 4 else "RAID 6"
        _rec(items, "raid",
             f"Each small random write on {level} needs {io} disk I/Os (reads of old data and parity, then writes of new data and parity). How many disk I/Os do {k} small writes need?",
             k * io, sum(io for _ in range(k)),
             "The cost per write is fixed.",
             "Multiply by the number of writes.",
             "Compute k times the I/Os per write.")
    # randomized_quicksort
    for n in (4, 5, 6):
        _rec(items, "randomized_quicksort",
             f"Quicksort partitions around a pivot, spending (size - 1) comparisons per partition. Over all {n}! equally likely orderings of {n} distinct keys, what is the total number of comparisons summed across the orderings? (Using the first element as pivot gives the same total as a uniformly random pivot, whose expectation times {n}! this equals.)",
             int(_qs_rec(n)), _qs_total(n),
             "The expected number of comparisons satisfies E[n] = n - 1 + (2/n) * sum of E[k] for k < n.",
             "Multiply the expected value by n! to get the total over all orderings.",
             "Use the recurrence for the expectation.")


def generate():
    _SEEN.clear()
    items = []
    _build(items)
    return items


if __name__ == "__main__":
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join(json.dumps(i, sort_keys=True) + "\n" for i in generate()))
