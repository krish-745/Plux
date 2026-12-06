"""Numeric, independently checked quick items for v42 chunk 25."""

import json
from itertools import combinations, permutations, product
from math import comb, factorial, gcd, isqrt
from pathlib import Path

FAMILY = "quick_v42_c25"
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


import math

import networkx as nx

MATCH, MIS, GAP = 1, -1, -2


def _nw_dp(a, b):
    m, n = len(a), len(b)
    T = [[0] * (n + 1) for _ in range(m + 1)]
    for i in range(1, m + 1):
        T[i][0] = i * GAP
    for j in range(1, n + 1):
        T[0][j] = j * GAP
    for i in range(1, m + 1):
        for j in range(1, n + 1):
            s = MATCH if a[i - 1] == b[j - 1] else MIS
            T[i][j] = max(T[i - 1][j - 1] + s, T[i - 1][j] + GAP, T[i][j - 1] + GAP)
    return T[m][n]


def _nw_rec(a, b):
    if not a:
        return GAP * len(b)
    if not b:
        return GAP * len(a)
    s = MATCH if a[0] == b[0] else MIS
    return max(s + _nw_rec(a[1:], b[1:]), GAP + _nw_rec(a[1:], b), GAP + _nw_rec(a, b[1:]))


def _closure_a(attrs, fds):
    cl = set(attrs)
    ch = True
    while ch:
        ch = False
        for l, r in fds:
            if set(l) <= cl and not set(r) <= cl:
                cl |= set(r)
                ch = True
    return cl


def _closure_b(attrs, fds):
    cl = set(attrs)
    pending = list(fds)
    while True:
        fired = [f for f in pending if set(f[0]) <= cl]
        if not fired:
            return cl
        for f in fired:
            cl |= set(f[1])
            pending.remove(f)


def _keys(attrs, fds, closure):
    keys = []
    for k in range(1, len(attrs) + 1):
        for c in combinations(attrs, k):
            if closure(c, fds) >= set(attrs) and not any(set(key) <= set(c) for key in keys):
                keys.append(c)
    return keys


def _tree_count_det(G):
    nodes = list(G.nodes())
    n = len(nodes)
    L = [[Fraction(0)] * n for _ in range(n)]
    idx = {v: i for i, v in enumerate(nodes)}
    for u, v in G.edges():
        i, j = idx[u], idx[v]
        L[i][i] += 1
        L[j][j] += 1
        L[i][j] -= 1
        L[j][i] -= 1
    M = [row[1:] for row in L[1:]]
    m = n - 1
    det = Fraction(1)
    for c in range(m):
        p = next(r for r in range(c, m) if M[r][c] != 0)
        if p != c:
            M[c], M[p] = M[p], M[c]
            det = -det
        det *= M[c][c]
        for r in range(c + 1, m):
            f = M[r][c] / M[c][c]
            for k in range(c, m):
                M[r][k] -= f * M[c][k]
    return int(det)


def _tree_count_brute(G):
    E = list(G.edges())
    n = G.number_of_nodes()
    cnt = 0
    for sub in combinations(E, n - 1):
        H = nx.Graph(list(sub))
        H.add_nodes_from(G.nodes())
        if nx.is_connected(H):
            cnt += 1
    return cnt


from fractions import Fraction  # noqa: E402


def _build(items):
    # needleman_wunsch
    for a, b in (("GATTA", "GCATA"), ("ACGT", "AGT"), ("TCAG", "TAG")):
        _rec(items, "needleman_wunsch",
             f"Globally align \"{a}\" and \"{b}\" with Needleman-Wunsch using match +1, mismatch -1 and gap -2. What is the optimal alignment score?",
             _nw_dp(a, b), _nw_rec(a, b),
             "Fill the DP table with the best of diagonal, up and left moves.",
             "The first row and column are multiples of the gap penalty.",
             "The answer is in the bottom-right cell.")
    # nested_quantifiers
    preds = (
        ("there exists y in D with y > x and y is a multiple of x", lambda x, y, N: y > x and y % x == 0, 12),
        ("for every y in D, x + y <= 10 or y <= 3", lambda x, y, N: x + y <= 10 or y <= 3, 8),
        ("there exists y in D with x*y = 12", lambda x, y, N: x * y == 12, 12),
    )
    for k, (text, f, N) in enumerate(preds):
        D = range(1, N + 1)
        if k == 1:
            a = sum(1 for x in D if all(f(x, y, N) for y in D))
            b = 0
            for x in D:
                ok = True
                for y in D:
                    if not f(x, y, N):
                        ok = False
                        break
                b += ok
        else:
            a = sum(1 for x in D if any(f(x, y, N) for y in D))
            b = 0
            for x in D:
                found = False
                for y in D:
                    if f(x, y, N):
                        found = True
                b += found
        _rec(items, "nested_quantifiers",
             f"Over the domain D = {{1, ..., {N}}}, how many values of x make the statement true: {text}?",
             a, b,
             "Fix x, then test the inner quantifier over all y.",
             "A universal inner quantifier needs every y; an existential one needs at least one.",
             "Count the x values that pass the inner test.")
    # network_edge_core
    for size, hops, pkts in ((12, 3, 4), (20, 4, 5), (9, 2, 3)):
        # each packet takes 1 time unit per link; store-and-forward pipeline
        finish = [[0] * (hops + 1) for _ in range(pkts + 1)]
        for p in range(1, pkts + 1):
            for h in range(1, hops + 1):
                finish[p][h] = max(finish[p - 1][h], finish[p][h - 1]) + 1
        _rec(items, "network_edge_core",
             f"A message is cut into {pkts} equal packets. Each packet needs 1 time unit to be sent on one link, and each of the {hops} links forwards a packet only after receiving it completely (store-and-forward). Links work in parallel on different packets. How many time units until the last packet reaches the destination?",
             pkts + hops - 1, finish[pkts][hops],
             "The first packet needs one unit per link; each later packet finishes one unit after the previous.",
             "Pipeline: the last packet follows the others by one unit each.",
             "Add the number of packets and links, then subtract one.")
    for R, r in ((1_000_000, 100_000), (2_000_000, 150_000), (10_000_000, 600_000)):
        users = 0
        used = 0
        while used + r <= R:
            used += r
            users += 1
        _rec(items, "network_edge_core",
             f"A {R} bits/s link uses circuit switching and each call reserves {r} bits/s. How many calls can be carried at once?",
             R // r, users,
             "Each call reserves a fixed share of the capacity.",
             "Divide the capacity by the reserved rate.",
             "Round down to a whole number of calls.")
    # network_routing_fault_tolerance
    gs = (
        nx.cycle_graph(6),
        nx.complete_graph(4),
        nx.Graph([(0, 1), (1, 2), (2, 3), (3, 0), (0, 2), (3, 4), (4, 5), (5, 3)]),
    )
    for G in gs:
        best = None
        E = list(G.edges())
        for k in range(len(E) + 1):
            for cut in combinations(E, k):
                H = nx.Graph([e for e in E if e not in cut])
                H.add_nodes_from(G.nodes())
                if not nx.is_connected(H):
                    best = k
                    break
            if best is not None:
                break
        _rec(items, "network_routing_fault_tolerance",
             f"A network has links {sorted(map(tuple, map(sorted, G.edges())))}. What is the smallest number of link failures that can disconnect it?",
             nx.edge_connectivity(G), best,
             "This is the minimum edge cut, the edge connectivity.",
             "A vertex of low degree gives an upper bound.",
             "Find the smallest set of links whose removal splits the network.")
    for G in (nx.cycle_graph(5), nx.complete_graph(4), nx.Graph([(0, 1), (1, 2), (2, 0), (2, 3), (3, 4), (4, 2)])):
        _rec(items, "network_routing_fault_tolerance",
             f"A network has links {sorted(map(tuple, map(sorted, G.edges())))}. How many different spanning trees does it have, that is, loop-free sets of links that keep all routers connected?",
             _tree_count_det(G), _tree_count_brute(G),
             "Use Kirchhoff's matrix-tree theorem or enumerate edge sets.",
             "A spanning tree on n routers has n - 1 links.",
             "Count the n-1 link subsets that connect all routers.")
    # network_topologies
    for r, c in ((3, 4), (5, 5), (4, 7)):
        _rec(items, "network_topologies",
             f"A 2D mesh of {r} rows and {c} columns connects each node to its horizontal and vertical neighbours (no wraparound). How many links does it have?",
             r * (c - 1) + c * (r - 1), nx.grid_2d_graph(r, c).number_of_edges(),
             "Count horizontal links per row and vertical links per column.",
             "Each row has c - 1 horizontal links.",
             "Add r(c-1) and c(r-1).")
    for d in (3, 4, 6):
        G = nx.hypercube_graph(d)
        _rec(items, "network_topologies",
             f"A {d}-dimensional hypercube has 2^{d} nodes, with two nodes linked when their labels differ in exactly one bit. How many links does it have?",
             d * 2 ** (d - 1), G.number_of_edges(),
             f"Each of the {2 ** d} nodes has {d} links and each link is counted twice.",
             "Degree is the dimension.",
             "Compute nodes times degree divided by 2.")
    for r, c in ((3, 5), (6, 4), (2, 9)):
        _rec(items, "network_topologies",
             f"What is the diameter, in hops, of a {r} by {c} 2D mesh without wraparound?",
             r + c - 2, nx.diameter(nx.grid_2d_graph(r, c)),
             "The farthest pair is opposite corners.",
             "Moving between corners takes (r-1) vertical and (c-1) horizontal hops.",
             "Add the two distances.")
    # nfv
    for demand, cap in ((950, 200), (1200, 300), (4100, 500)):
        n = 0
        while n * cap < demand:
            n += 1
        _rec(items, "nfv",
             f"A virtual firewall instance handles {cap} Mbps. Traffic of {demand} Mbps must be served. What is the minimum number of instances?",
             math.ceil(demand / cap), n,
             "Divide demand by per-instance capacity and round up.",
             "A partial instance is still a whole instance.",
             "Find the smallest n with n times capacity at least the demand.")
    for chain, link in (([40, 25, 60], 5), ([100, 80, 20, 30], 10), ([15, 15, 15], 20)):
        t = 0
        for i, v in enumerate(chain):
            t += v
            if i < len(chain) - 1:
                t += link
        _rec(items, "nfv",
             f"A service chain has virtual functions with processing delays {chain} microseconds and a {link} microsecond link between each consecutive pair. What is the end-to-end delay in microseconds?",
             sum(chain) + link * (len(chain) - 1), t,
             "Add processing delays and the links between functions.",
             "There is one fewer link than functions.",
             "Sum the delays then add links times (functions - 1).")
    # nonmalicious_program_errors
    for buf, ln in ((16, 24), (8, 20), (32, 48)):
        mem = [0] * (buf + 64)
        for i in range(ln):
            mem[i] = 1
        mem[ln] = 1  # terminating NUL counted as a written byte
        over = sum(1 for i in range(buf, len(mem)) if mem[i])
        _rec(items, "nonmalicious_program_errors",
             f"A C program copies a string of {ln} characters into a char buffer of {buf} bytes with strcpy, which also copies the terminating NUL byte. How many bytes are written beyond the end of the buffer?",
             ln + 1 - buf, over,
             "strcpy writes the characters plus the NUL.",
             "The total written is length + 1.",
             "Subtract the buffer size from the number of bytes written.")
    for steps in (2, 3, 4):
        # process A does `steps` ops in order, process B does 1 op; count placements of B strictly between first and last A op
        total = 0
        for pos in range(steps + 1):
            if 0 < pos < steps:
                total += 1
        _rec(items, "nonmalicious_program_errors",
             f"Process A performs {steps} operations in order, the first being a permission check and the last being the use of the file. An attacker's single operation can run at any point in the interleaving. In how many of the {steps + 1} possible positions does the attacker's operation fall strictly between the check and the use (a TOCTOU window)?",
             steps - 1, total,
             "The attacker must run after the first operation and before the last.",
             "Count the gaps between A's operations.",
             f"There are {steps - 1} gaps between the {steps} operations.")
    # normal_forms_1nf_3nf
    specs = (
        ("ABCDE", [("A", "B"), ("B", "C"), ("CD", "E")], "AD"),
        ("ABCDEF", [("A", "BC"), ("C", "D"), ("DE", "F")], "AE"),
        ("ABCDE", [("AB", "C"), ("C", "D"), ("D", "E")], "AB"),
    )
    for attrs, fds, start in specs:
        text = ", ".join(f"{l} -> {r}" for l, r in fds)
        _rec(items, "normal_forms_1nf_3nf",
             f"A relation R({', '.join(attrs)}) has functional dependencies {text}. How many attributes are in the closure of {{{', '.join(start)}}}?",
             len(_closure_a(start, fds)), len(_closure_b(start, fds)),
             "Repeatedly add right-hand sides whose left-hand sides are inside the closure.",
             "Start with the given attributes.",
             "Apply dependencies until nothing new is added.")
    for attrs, fds, _ in specs:
        text = ", ".join(f"{l} -> {r}" for l, r in fds)
        _rec(items, "normal_forms_1nf_3nf",
             f"A relation R({', '.join(attrs)}) has functional dependencies {text}. How many candidate keys does it have?",
             len(_keys(attrs, fds, _closure_a)), len(_keys(attrs, fds, _closure_b)),
             "A candidate key is a minimal attribute set whose closure is every attribute.",
             "Attributes never on a right-hand side must be in every key.",
             "Test small attribute sets by computing closures.")


def generate():
    _SEEN.clear()
    items = []
    _build(items)
    return items


if __name__ == "__main__":
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join(json.dumps(i, sort_keys=True) + "\n" for i in generate()))
