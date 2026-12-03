"""Numeric, independently checked quick items for v42 chunk 29."""

import json
from itertools import combinations, permutations, product
from math import comb, factorial, gcd, isqrt
from pathlib import Path

FAMILY = "quick_v42_c29"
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


import heapq
import math
import random
import statistics
from fractions import Fraction


def _andersen_naive(stmts):
    pts = {}
    ch = True
    while ch:
        ch = False
        for kind, a, b in stmts:
            before = sum(len(v) for v in pts.values())
            if kind == "addr":      # a = &b
                pts.setdefault(a, set()).add(b)
            elif kind == "copy":    # a = b
                pts.setdefault(a, set()).update(pts.get(b, set()))
            elif kind == "load":    # a = *b
                for o in set(pts.get(b, set())):
                    pts.setdefault(a, set()).update(pts.get(o, set()))
            elif kind == "store":   # *a = b
                for o in set(pts.get(a, set())):
                    pts.setdefault(o, set()).update(pts.get(b, set()))
            if sum(len(v) for v in pts.values()) != before:
                ch = True
    return sum(len(v) for v in pts.values())


def _andersen_wl(stmts):
    pts, edges = {}, {}
    work = []
    loads = [(a, b) for k, a, b in stmts if k == "load"]
    stores = [(a, b) for k, a, b in stmts if k == "store"]

    def add_edge(u, v):
        if v not in edges.setdefault(u, set()):
            edges[u].add(v)
            work.append(u)

    for k, a, b in stmts:
        if k == "addr":
            pts.setdefault(a, set()).add(b)
            work.append(a)
        elif k == "copy":
            add_edge(b, a)
    while work:
        n = work.pop()
        for o in list(pts.get(n, ())):
            for a, b in loads:
                if b == n:
                    add_edge(o, a)
            for a, b in stores:
                if a == n:
                    add_edge(b, o)
        for m in list(edges.get(n, ())):
            new = pts.get(n, set()) - pts.setdefault(m, set())
            if new:
                pts[m] |= new
                work.append(m)
    return sum(len(v) for v in pts.values())


def _pcp_bfs(tiles, maxlen):
    from collections import deque
    q = deque((("", "", 0),))
    seen = set()
    while q:
        top, bot, n = q.popleft()
        if n >= maxlen:
            continue
        for t, b in tiles:
            nt, nb = top + t, bot + b
            if not (nt.startswith(nb) or nb.startswith(nt)):
                continue
            if nt == nb:
                return n + 1
            # keep only the unmatched part
            if len(nt) >= len(nb):
                key = ("t", nt[len(nb):])
            else:
                key = ("b", nb[len(nt):])
            if key not in seen or True:
                q.append((nt, nb, n + 1))
    return None


def _pcp_brute(tiles, maxlen):
    for L in range(1, maxlen + 1):
        for seq in product(range(len(tiles)), repeat=L):
            if "".join(tiles[i][0] for i in seq) == "".join(tiles[i][1] for i in seq):
                return L
    return None


def _bst(keys):
    root = None

    def ins(t, k):
        if t is None:
            return [k, None, None]
        i = 1 if k < t[0] else 2
        t[i] = ins(t[i], k)
        return t

    for k in keys:
        root = ins(root, k)
    return root


def _post_rec(t):
    return [] if t is None else _post_rec(t[1]) + _post_rec(t[2]) + [t[0]]


def _post_iter(t):
    out, st = [], [t]
    while st:
        n = st.pop()
        if n is None:
            continue
        out.append(n[0])
        st += [n[1], n[2]]
    return out[::-1]


def _pre_rec(t):
    return [] if t is None else [t[0]] + _pre_rec(t[1]) + _pre_rec(t[2])


def _pre_iter(t):
    out, st = [], [t]
    while st:
        n = st.pop()
        if n is None:
            continue
        out.append(n[0])
        st += [n[2], n[1]]
    return out


def _prim_weight(n, E):
    adj = {i: [] for i in range(n)}
    for a, b, w in E:
        adj[a].append((w, b))
        adj[b].append((w, a))
    seen, h, tot = set(), [(0, 0)], 0
    while h:
        w, u = heapq.heappop(h)
        if u in seen:
            continue
        seen.add(u)
        tot += w
        for x in adj[u]:
            if x[1] not in seen:
                heapq.heappush(h, x)
    return tot


def _kruskal_weight(n, E):
    p = list(range(n))

    def f(x):
        while p[x] != x:
            p[x] = p[p[x]]
            x = p[x]
        return x

    tot = 0
    for a, b, w in sorted(E, key=lambda e: e[2]):
        if f(a) != f(b):
            p[f(a)] = f(b)
            tot += w
    return tot


def _prim_third_heap(n, E):
    adj = {i: [] for i in range(n)}
    for a, b, w in E:
        adj[a].append((w, b))
        adj[b].append((w, a))
    seen, h, order = set(), [(0, 0)], []
    while h and len(order) < n:
        w, u = heapq.heappop(h)
        if u in seen:
            continue
        seen.add(u)
        order.append(w)
        for x in adj[u]:
            if x[1] not in seen:
                heapq.heappush(h, x)
    return order[3]  # the third tree edge (order[0] is the root's 0)


def _prim_third_scan(n, E):
    W = {}
    for a, b, w in E:
        W[(a, b)] = W[(b, a)] = w
    tree, order = {0}, []
    while len(tree) < n:
        w, v = min((W[(u, v)], v) for u in tree for v in range(n) if v not in tree and (u, v) in W)
        tree.add(v)
        order.append(w)
    return order[2]


def _fermat_a(n):
    return sum(1 for a in range(1, n) if pow(a, n - 1, n) == 1)


def _fermat_b(n):
    cnt = 0
    for a in range(1, n):
        x = 1
        for _ in range(n - 1):
            x = x * a % n
        cnt += x == 1
    return cnt


def _mr_a(n):
    d, r = n - 1, 0
    while d % 2 == 0:
        d //= 2
        r += 1
    cnt = 0
    for a in range(1, n):
        x = pow(a, d, n)
        ok = x in (1, n - 1)
        for _ in range(r - 1):
            if ok:
                break
            x = x * x % n
            ok = x == n - 1
        cnt += ok
    return cnt


def _mr_b(n):
    d, r = n - 1, 0
    while d % 2 == 0:
        d //= 2
        r += 1
    return sum(1 for a in range(1, n) if pow(a, d, n) == 1 or any(pow(a, d * 2 ** i, n) == n - 1 for i in range(r)))


def _pr_add(x, y):
    r = x
    for _ in range(y):
        r += 1
    return r


def _pr_mult(x, y):
    r = 0
    for _ in range(y):
        r = _pr_add(r, x)
    return r


def _pr_exp(x, y):
    r = 1
    for _ in range(y):
        r = _pr_mult(r, x)
    return r


def _pr_fact(n):
    r = 1
    for i in range(n):
        r = _pr_mult(r, i + 1)
    return r


def _pr_monus(x, y):
    r = x
    for _ in range(y):
        r = r - 1 if r > 0 else 0
    return r


def _build(items):
    # pointer_alias_analysis
    progs = (
        [("addr", "p", "a"), ("addr", "q", "b"), ("copy", "r", "p"), ("copy", "r", "q"), ("store", "r", "q")],
        [("addr", "p", "x"), ("addr", "x", "y"), ("load", "q", "p"), ("copy", "r", "q"), ("addr", "q", "z")],
        [("addr", "p", "a"), ("addr", "q", "b"), ("addr", "s", "p"), ("load", "t", "s"), ("store", "t", "q")],
    )
    for pr in progs:
        text = "; ".join({"addr": "{} = &{}", "copy": "{} = {}", "load": "{} = *{}", "store": "*{} = {}"}[k].format(a, b) for k, a, b in pr)
        _rec(items, "pointer_alias_analysis",
             f"Run Andersen's inclusion-based, flow-insensitive points-to analysis on: {text}. What is the total number of points-to facts (variable, target) in the final solution?",
             _andersen_naive(pr), _andersen_wl(pr),
             "Apply the four constraint rules until nothing changes.",
             "A load or store goes through everything its pointer may point to.",
             "Propagate sets along copies, loads and stores to a fixpoint.")
    # population_vs_sample
    def find_data(seed, divisor_choice):
        rng = random.Random(seed)
        while True:
            n = rng.randint(4, 6)
            data = [rng.randint(1, 15) for _ in range(n)]
            m = Fraction(sum(data), n)
            ss = sum((x - m) ** 2 for x in data)
            d = n - 1 if divisor_choice == "sample" else n
            if m.denominator == 1 and (ss / d).denominator == 1:
                return data

    for seed in (1, 2, 3):
        data = find_data(seed, "sample")
        _rec(items, "population_vs_sample",
             f"The data {data} is a sample drawn from a larger population. What is the unbiased sample variance (dividing by n - 1)?",
             int(statistics.variance([Fraction(x) for x in data])), int(sum((x - Fraction(sum(data), len(data))) ** 2 for x in data) / (len(data) - 1)),
             "Divide the sum of squared deviations by n - 1.",
             "Compute the mean first.",
             "Sum the squared deviations from the mean and divide by n - 1.")
    for seed in (4, 5, 6):
        data = find_data(seed, "pop")
        _rec(items, "population_vs_sample",
             f"The data {data} is the entire population. What is the population variance (dividing by n)?",
             int(statistics.pvariance([Fraction(x) for x in data])), int(sum((x - Fraction(sum(data), len(data))) ** 2 for x in data) / len(data)),
             "A full population divides by n.",
             "Compute the mean first.",
             "Sum the squared deviations from the mean and divide by n.")
    # post_correspondence_problem
    cands = []
    seed = 0
    while len(cands) < 3:
        seed += 1
        rng = random.Random(seed)
        k = 3
        tiles = [("".join(rng.choice("ab") for _ in range(rng.randint(1, 3))), "".join(rng.choice("ab") for _ in range(rng.randint(1, 3)))) for _ in range(k)]
        if len({t for t in tiles}) < k:
            continue
        r = _pcp_brute(tiles, 5)
        if r and r >= 3 and tiles not in [c[0] for c in cands]:
            cands.append((tiles, r))
    for tiles, r in cands:
        _rec(items, "post_correspondence_problem",
             f"A PCP instance has tiles (top, bottom) numbered 1 to 3: {tiles}. Tiles may be reused. What is the smallest number of tiles in a sequence whose top string equals its bottom string?",
             r, _pcp_bfs(tiles, 5),
             "Search sequences of tiles whose top and bottom stay prefix-compatible.",
             "The shorter side must always be a prefix of the longer side.",
             "Try sequences in increasing length until the two strings match.")
    # postorder_traversal / preorder_traversal
    trees = ((50, 30, 70, 20, 40, 60, 80), (8, 3, 10, 1, 6, 14, 4, 7, 13), (15, 6, 23, 4, 7, 71, 5, 50))
    for keys in trees:
        t = _bst(keys)
        pos = len(keys) // 2
        _rec(items, "postorder_traversal",
             f"Keys {list(keys)} are inserted in this order into an initially empty binary search tree. A post-order traversal (left, right, node) lists the nodes. Which key is in position {pos} (the first position is 1)?",
             _post_rec(t)[pos - 1], _post_iter(t)[pos - 1],
             "Post-order visits both subtrees before the node.",
             "Build the BST first.",
             "List the keys in left, right, node order.")
    for keys in trees:
        t = _bst(keys)
        k = sorted(keys)[len(keys) // 2]
        _rec(items, "preorder_traversal",
             f"Keys {list(keys)} are inserted in this order into an initially empty binary search tree. A pre-order traversal (node, left, right) lists the nodes. At which position (the first position is 1) does key {k} appear?",
             _pre_rec(t).index(k) + 1, _pre_iter(t).index(k) + 1,
             "Pre-order visits the node before its subtrees.",
             "Build the BST first.",
             "List the keys in node, left, right order.")
    # prim_mst
    for seed, n in ((1, 7), (2, 8), (3, 9)):
        rng = random.Random(seed)
        pairs = [(a, b) for a in range(n) for b in range(a + 1, n) if rng.random() < 0.55 or b == a + 1]
        ws = rng.sample(range(1, 60), len(pairs))
        E = [(a, b, w) for (a, b), w in zip(pairs, ws)]
        _rec(items, "prim_mst",
             f"An undirected graph has vertices 0 to {n - 1} and weighted edges (u, v, w): {E}. What is the total weight of a minimum spanning tree?",
             _prim_weight(n, E), _kruskal_weight(n, E),
             "Grow the tree from one vertex by always taking the cheapest edge leaving it.",
             "All weights are distinct, so the MST is unique.",
             "Add the cheapest crossing edge until all vertices are in.")
    for seed, n in ((4, 7), (5, 8), (6, 9)):
        rng = random.Random(seed)
        pairs = [(a, b) for a in range(n) for b in range(a + 1, n) if rng.random() < 0.6 or b == a + 1]
        ws = rng.sample(range(1, 60), len(pairs))
        E = [(a, b, w) for (a, b), w in zip(pairs, ws)]
        _rec(items, "prim_mst",
             f"Prim's algorithm starts at vertex 0 on the graph with weighted edges (u, v, w): {E} (all weights distinct). What is the weight of the third edge it adds to the tree?",
             _prim_third_heap(n, E), _prim_third_scan(n, E),
             "At each step Prim adds the cheapest edge from the tree to a new vertex.",
             "Track the tree after each addition.",
             "Run Prim for three steps.")
    # primality_testing
    for n in (15, 21, 91):
        _rec(items, "primality_testing",
             f"For the composite number n = {n}, how many bases a in 1..{n - 1} satisfy a^(n-1) = 1 (mod n), that is, are Fermat liars?",
             _fermat_a(n), _fermat_b(n),
             "Test the Fermat condition for every base.",
             "A base must be coprime to n to be a liar.",
             "Compute a^(n-1) mod n for each a and count the ones equal to 1.")
    for n in (65, 85, 91):
        _rec(items, "primality_testing",
             f"For the odd composite n = {n}, how many bases a in 1..{n - 1} pass the Miller-Rabin test (are strong liars)? Write n - 1 = 2^r * d with d odd; a passes if a^d = 1 or a^(d*2^i) = -1 (mod n) for some 0 <= i < r.",
             _mr_a(n), _mr_b(n),
             "Strong liars are a subset of Fermat liars.",
             "Compute d and r first.",
             "Test each base with repeated squaring.")
    # primitive_recursive_functions
    for x, y in ((2, 5), (3, 4), (5, 3)):
        _rec(items, "primitive_recursive_functions",
             f"Define add(x, 0) = x, add(x, S(y)) = S(add(x, y)); mult(x, 0) = 0, mult(x, S(y)) = add(mult(x, y), x); exp(x, 0) = 1, exp(x, S(y)) = mult(exp(x, y), x). What is exp({x}, {y})?",
             _pr_exp(x, y), x ** y,
             "Unfold the recursion: exp is repeated multiplication.",
             "Each level applies the previous function y times.",
             f"Compute {x} multiplied by itself {y} times.")
    for n in (4, 5, 6):
        _rec(items, "primitive_recursive_functions",
             f"Define fact(0) = 1 and fact(S(n)) = mult(S(n), fact(n)), where mult is primitive recursive multiplication. What is fact({n})?",
             _pr_fact(n), math.factorial(n),
             "Unfold the recursion down to fact(0).",
             "fact(S(n)) multiplies by S(n).",
             f"Multiply 1 through {n}.")
    for n in (50, 99, 200):
        mu = next(y for y in range(10 ** 4) if y * y > n)
        _rec(items, "primitive_recursive_functions",
             f"For the mu-recursive function g(n) = mu y [ y*y > n ], the least y with y*y greater than n, what is g({n})?",
             mu, math.isqrt(n) + 1,
             "The mu operator searches y = 0, 1, 2, ... for the first success.",
             "Find the first y whose square exceeds n.",
             "Compute the integer square root and add one.")


def generate():
    _SEEN.clear()
    items = []
    _build(items)
    return items


if __name__ == "__main__":
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join(json.dumps(i, sort_keys=True) + "\n" for i in generate()))
