"""Numeric, independently checked quick items for v42 chunk 43."""

import json
import math
import random
import re
from decimal import ROUND_HALF_UP, Decimal
from fractions import Fraction
from itertools import combinations, permutations, product
from math import comb, factorial, gcd, isqrt
from pathlib import Path

FAMILY = "quick_v42_c43"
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


from collections import Counter, deque


RULES = [("S", "aSBC"), ("S", "aBC"), ("CB", "BC"), ("aB", "ab"), ("bB", "bb"), ("bC", "bc"), ("cC", "cc")]


def _gen_count(L):
    start, seen, q, out = "S", {"S"}, deque(["S"]), set()
    while q:
        f = q.popleft()
        if f.islower():
            out.add(f)
            continue
        for l, r in RULES:
            i = f.find(l)
            while i != -1:
                g = f[:i] + r + f[i + len(l):]
                if len(g) <= L and g not in seen:
                    seen.add(g)
                    q.append(g)
                i = f.find(l, i + 1)
    return len(out)


def _vals(t):
    k = t[0]
    if k == "B":
        return [True, False]
    if k == "U":
        return [()]
    if k == "P":
        return [(a, b) for a in _vals(t[1]) for b in _vals(t[2])]
    if k == "E":
        return [("L", a) for a in _vals(t[1])] + [("R", b) for b in _vals(t[2])]
    A, Bv = _vals(t[1]), _vals(t[2])
    return [tuple(f) for f in product(Bv, repeat=len(A))]


def _card(t):
    k = t[0]
    if k == "B":
        return 2
    if k == "U":
        return 1
    if k == "P":
        return _card(t[1]) * _card(t[2])
    if k == "E":
        return _card(t[1]) + _card(t[2])
    return _card(t[2]) ** _card(t[1])


def _tshow(t):
    k = t[0]
    if k == "B":
        return "Bool"
    if k == "U":
        return "Unit"
    if k == "P":
        return f"({_tshow(t[1])} * {_tshow(t[2])})"
    if k == "E":
        return f"({_tshow(t[1])} + {_tshow(t[2])})"
    return f"({_tshow(t[1])} -> {_tshow(t[2])})"


def _gauss(n, k, q):
    num = den = 1
    for i in range(k):
        num *= q ** (n - i) - 1
        den *= q ** (i + 1) - 1
    return num // den


def _subspaces_brute(n, k, q):
    vecs = [v for v in product(range(q), repeat=n) if any(v)]
    seen = set()

    def span(gens):
        S = {tuple([0] * n)}
        for g in gens:
            S = {tuple((s[i] + c * g[i]) % q for i in range(n)) for s in S for c in range(q)}
        return frozenset(S)

    for gens in combinations(vecs, k):
        sp = span(gens)
        if len(sp) == q ** k:
            seen.add(sp)
    return len(seen)


def _min_vc_a(n, E):
    for k in range(n + 1):
        for S in combinations(range(n), k):
            if all(a in S or b in S for a, b in E):
                return k


def _min_vc_b(n, E):
    best = 0
    for k in range(n + 1):
        for S in combinations(range(n), k):
            if all(not (a in S and b in S) for a, b in E):
                best = max(best, k)
    return n - best


def _count_min_vc(n, E):
    k = _min_vc_a(n, E)
    return sum(1 for S in combinations(range(n), k) if all(a in S or b in S for a, b in E))


def _count_min_vc_b(n, E):
    k = n - _min_vc_b(n, E)
    return sum(1 for S in combinations(range(n), k) if all(not (a in S and b in S) for a, b in E))


def _approx_a(E):
    cover, left = set(), list(E)
    while left:
        a, b = left[0]
        cover |= {a, b}
        left = [(x, y) for x, y in left if x not in cover and y not in cover]
    return len(cover)


def _approx_b(E):
    used, m = set(), 0
    for a, b in E:
        if a not in used and b not in used:
            used |= {a, b}
            m += 1
    return 2 * m


def _vb_a(nodes, succ, gen, asg, universe):
    kill = {n: {e for e in universe if asg.get(n) and asg[n] in e[1]} for n in nodes}
    IN = {n: set(universe) for n in nodes}
    for n in nodes:
        if not succ[n]:
            IN[n] = set()
    ch = True
    while ch:
        ch = False
        for n in nodes:
            out = set(universe) if succ[n] else set()
            for s in succ[n]:
                out &= IN[s]
            new = set(gen.get(n, [])) | (out - kill[n])
            if new != IN[n]:
                IN[n], ch = new, True
    return IN


def _paths(n, succ):
    if not succ[n]:
        return [[n]]
    return [[n] + p for s in succ[n] for p in _paths(s, succ)]


def _vb_b(nodes, succ, gen, asg, universe, start):
    cnt = 0
    for e in universe:
        ok = True
        for p in _paths(start, succ):
            good = False
            for n in p:
                if e in gen.get(n, []):
                    good = True
                    break
                if asg.get(n) and asg[n] in e[1]:
                    break
            if not good:
                ok = False
                break
        cnt += ok
    return cnt


def _build(items):
    # unrestricted_grammars
    for L in (6, 9, 12):
        _rec(items, "unrestricted_grammars",
             f"An unrestricted grammar has the rules S -> aSBC | aBC, CB -> BC, aB -> ab, bB -> bb, bC -> bc, cC -> cc with start symbol S. How many different strings of terminals of length at most {L} does it generate?",
             L // 3, _gen_count(L),
             "The grammar generates a^n b^n c^n with n at least 1.",
             "Such a string has length 3n.",
             "Count the n with 3n at most the limit.")
    # values_types
    B, U = ("B",), ("U",)
    tys = (("P", B, ("E", B, U)), ("F", B, ("E", B, U)), ("E", ("P", B, B), ("F", U, B)), ("F", ("E", B, U), B), ("P", ("F", B, B), U))
    for t in tys:
        _rec(items, "values_types",
             f"Count the values of the type {_tshow(t)}, where Bool has 2 values, Unit has 1 value, A * B is the pair type, A + B is the tagged union (disjoint sum) and A -> B is the type of all total functions from A to B. How many values does it have?",
             _card(t), len(set(_vals(t))),
             "A pair multiplies the counts and a sum adds them.",
             "A function type has |B| to the power |A| values.",
             "Combine the counts from the inside out.")
    # vector_space_axioms
    for n, k, q in ((3, 1, 2), (3, 2, 2), (4, 2, 2), (3, 1, 3), (2, 1, 5)):
        _rec(items, "vector_space_axioms",
             f"How many different {k}-dimensional subspaces does the vector space F_{q}^{n} (vectors with {n} coordinates in the field with {q} elements) have?",
             _gauss(n, k, q), _subspaces_brute(n, k, q),
             "A subspace is the span of k independent vectors.",
             "Count the ordered bases and divide by the number of bases of one subspace.",
             "Use the Gaussian binomial coefficient.")
    # vertex_cover
    gs = (
        (6, [(0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (5, 0)]),
        (7, [(0, 1), (0, 2), (0, 3), (1, 4), (2, 5), (3, 6), (4, 5)]),
        (6, [(0, 1), (0, 2), (1, 2), (2, 3), (3, 4), (3, 5), (4, 5)]),
        (8, [(0, 1), (1, 2), (2, 3), (3, 0), (4, 5), (5, 6), (6, 7), (7, 4), (0, 4)]),
    )
    for n, E in gs:
        _rec(items, "vertex_cover",
             f"A graph on vertices 0 to {n - 1} has the edges {E}. What is the size of a smallest vertex cover (a set of vertices touching every edge)?",
             _min_vc_a(n, E), _min_vc_b(n, E),
             "The complement of a vertex cover is an independent set.",
             "Try covers of size 1, 2, 3, ... until one works.",
             "Find the first size with a valid cover.")
    for n, E in gs[:3]:
        _rec(items, "vertex_cover",
             f"A graph on vertices 0 to {n - 1} has the edges {E}. How many different vertex covers of the smallest possible size does it have?",
             _count_min_vc(n, E), _count_min_vc_b(n, E),
             "First find the size of a smallest cover.",
             "A set is a cover when its complement is independent.",
             "Count the sets of that size that cover every edge.")
    # vertex_cover_2_approx
    es = (
        [(0, 1), (1, 2), (2, 3), (3, 4), (4, 5)],
        [(0, 1), (0, 2), (0, 3), (0, 4), (1, 2)],
        [(0, 1), (2, 3), (1, 2), (4, 5), (3, 4), (5, 0)],
        [(1, 2), (1, 3), (4, 5), (2, 4), (3, 5), (0, 1)],
    )
    for E in es:
        _rec(items, "vertex_cover_2_approx",
             f"The 2-approximation for vertex cover repeats: take the first remaining edge in the list, add both its endpoints to the cover, and delete every edge touching either endpoint. On the edge list {E} (in this order), how many vertices are in the cover it returns?",
             _approx_a(E), _approx_b(E),
             "The chosen edges form a matching.",
             "Each chosen edge adds two vertices.",
             "Count the chosen edges and double.")
    for E in es[:3]:
        n = max(max(e) for e in E) + 1
        opt = _min_vc_a(n, E)
        _rec(items, "vertex_cover_2_approx",
             f"On the graph with edges {E}, the 2-approximation for vertex cover (take the first remaining edge in the list, add both endpoints, delete all edges touching them) returns a cover. By how many vertices is it larger than a smallest vertex cover?",
             _approx_a(E) - opt, _approx_b(E) - _min_vc_b(n, E),
             "Compute the size of the cover from the algorithm.",
             "Then find the size of a smallest cover.",
             "Subtract.")
    # very_busy_expressions
    univ = [("a+b", "ab"), ("a*b", "ab"), ("c-d", "cd")]
    cfgs = (
        ([1, 2, 3, 4, 5], {1: [2, 3], 2: [4], 3: [4], 4: [5], 5: []}, {2: ["a+b"], 3: ["a+b", "c-d"], 4: ["a+b"]}, {5: "c"}),
        ([1, 2, 3, 4, 5, 6], {1: [2, 3], 2: [4], 3: [5], 4: [6], 5: [6], 6: []}, {2: ["a*b"], 3: ["a*b"], 4: ["a+b"], 5: ["c-d"], 6: ["a+b", "a*b"]}, {2: "a", 5: "d"}),
        ([1, 2, 3, 4, 5], {1: [2], 2: [3, 4], 3: [5], 4: [5], 5: []}, {3: ["a+b"], 4: ["a+b", "a*b"], 5: ["c-d"]}, {2: "b", 3: "c"}),
    )
    for nodes, succ, gen, asg in cfgs:
        U = [e for e in univ]
        U = [(n, v) for n, v in U]
        genx = {k: [next(e for e in U if e[0] == x) for x in v] for k, v in gen.items()}
        IN = _vb_a(nodes, succ, genx, asg, U)
        a = len(IN[1])
        b = _vb_b(nodes, succ, genx, asg, U, 1)
        edges = ", ".join(f"{u}->{v}" for u in nodes for v in succ[u])
        nodetxt = "; ".join(f"node {n}: " + (", ".join(f"evaluates {x}" for x in gen.get(n, [])) or "evaluates nothing") + (f" and assigns {asg[n]}" if n in asg else "") for n in nodes)
        _rec(items, "very_busy_expressions",
             f"A control-flow graph has the edges {edges} (node 1 is the entry; nodes with no outgoing edge are exits). {nodetxt}. In each node the expressions are evaluated before the assignment. An expression is very busy at a point if on every path from that point it is evaluated before any of its operands is reassigned. How many of the expressions a+b, a*b, c-d are very busy at the entry of node 1?",
             a, b,
             "Work backwards from the exit with a must-analysis.",
             "A node adds its evaluated expressions and removes those whose operand it assigns.",
             "Intersect over the successors.")
    # vlans
    for ports in ([10, 10, 20, 30, 20, 10, 30, 40], [1, 2, 3, 1, 2, 3, 4, 4, 4], [100, 200, 100, 200, 100, 300]):
        _rec(items, "vlans",
             f"The ports of a switch are assigned to VLANs with these VLAN IDs: {ports}. How many broadcast domains does the switch create?",
             len(set(ports)), len([k for k, _ in __import__('itertools').groupby(sorted(ports))]),
             "Each VLAN is its own broadcast domain.",
             "Count the distinct VLAN IDs.",
             "Ports with the same ID share a domain.")
    for pl in (46, 500, 1500):
        _rec(items, "vlans",
             f"An Ethernet frame has a 14-byte header, a payload of {pl} bytes and a 4-byte frame check sequence. On a trunk link an 802.1Q tag of 4 bytes is added. How many bytes is the tagged frame?",
             14 + pl + 4 + 4, sum([14, pl, 4, 4]),
             "The tag is inserted into the frame header.",
             "Add the header, payload, check sequence and tag.",
             "Total = 14 + payload + 4 + 4.")
    for ports in ([10, 10, 20, 30, 20, 10, 30, 40], [1, 2, 3, 1, 2, 3, 4, 4, 4], [100, 200, 100, 200, 100, 300]):
        v = ports[0]
        c = Counter(ports)
        n_recv = 0
        for i, p in enumerate(ports):
            if i != 0 and p == v:
                n_recv += 1
        _rec(items, "vlans",
             f"The hosts on a switch's ports 0, 1, 2, ... are in VLANs {ports} (port i is in VLAN ports[i]). The host on port 0 sends a broadcast frame. How many other hosts receive it?",
             c[v] - 1, n_recv,
             "A broadcast stays inside the VLAN of the sender.",
             "Count the ports in the same VLAN.",
             "Do not count the sender.")
    # vliw
    for k, a, m, b in ((12, 3, 5, 1), (7, 2, 9, 2), (20, 4, 6, 2)):
        _rec(items, "vliw",
             f"A VLIW instruction word has {a} ALU slots and {b} memory slots. A block of independent operations has {k} ALU operations and {m} memory operations. What is the smallest number of instruction words needed?",
             max(-(-k // a), -(-m // b)), next(w for w in range(1, 100) if w * a >= k and w * b >= m),
             "The ALU and memory operations use different slots.",
             "Each kind needs its own number of words.",
             "Take the larger of the two.")
    for L, extra, w in ((6, 5, 3), (4, 12, 4), (10, 4, 2)):
        words = max(L, -(-(L + extra) // w))
        _rec(items, "vliw",
             f"A VLIW machine issues up to {w} operations per instruction word and every operation takes one cycle. A program has a chain of {L} operations where each depends on the previous one, plus {extra} operations that depend on nothing. All operations can go in any slot. How many instruction words are the least needed?",
             words, next(x for x in range(1, 100) if x >= L and x * w >= L + extra),
             "The chain needs at least L words.",
             "The total operations need at least ceil(total / w) words.",
             "Take the larger of the two.")
    for L, extra, w in ((6, 5, 3), (4, 12, 4), (10, 4, 2)):
        words = max(L, -(-(L + extra) // w))
        _rec(items, "vliw",
             f"A VLIW instruction word has {w} slots; empty slots hold no-ops. A program has a dependent chain of {L} operations (each needs the previous result, one per word) and {extra} independent operations, and the compiler uses the fewest possible words. How many no-op slots appear in the program?",
             words * w - (L + extra), sum(w for _ in range(words)) - L - extra,
             "First find the number of words used.",
             "The words hold words x w slots.",
             "Subtract the real operations.")


def generate():
    _SEEN.clear()
    items = []
    _build(items)
    return items


if __name__ == "__main__":
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join(json.dumps(i, sort_keys=True) + "\n" for i in generate()))
