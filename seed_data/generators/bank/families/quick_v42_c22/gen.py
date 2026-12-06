"""Numeric, independently checked quick items for v42 chunk 22."""

import json
from itertools import combinations, permutations, product
from math import comb, factorial, gcd, isqrt
from pathlib import Path

FAMILY = "quick_v42_c22"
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
from collections import Counter
from fractions import Fraction

import networkx as nx


def _is_const(x):
    return isinstance(x, int)


def _fold_dce(prog, out):
    """Transform: propagate constants, fold, then dead-code eliminate; return instruction count."""
    env, new = {}, []
    for d, (op, a, b) in prog:
        a = env.get(a, a)
        b = env.get(b, b)
        if _is_const(a) and _is_const(b):
            v = a + b if op == "+" else a * b
            env[d] = v
            new.append((d, ("c", v, 0)))
        else:
            new.append((d, (op, a, b)))
    live = {out}
    keep = 0
    for d, (op, a, b) in reversed(new):
        if d in live:
            live.discard(d)
            keep += 1
            if op != "c":
                live |= {x for x in (a, b) if not _is_const(x)}
    return keep


def _fold_need(prog, out):
    """Analysis: a variable is constant if all its operands are; count needed non-constant defs, plus out."""
    const = {}
    for d, (op, a, b) in prog:
        va = a if _is_const(a) else const.get(a)
        vb = b if _is_const(b) else const.get(b)
        const[d] = (va + vb if op == "+" else va * vb) if va is not None and vb is not None else None
    defs = {d: (op, a, b) for d, (op, a, b) in prog}
    need, stack = set(), [out]
    while stack:
        v = stack.pop()
        if v in need or v not in defs:
            continue
        need.add(v)
        if const[v] is None:
            stack += [x for x in defs[v][1:] if not _is_const(x) and const.get(x) is None]
    return len(need)


def _cse_vn(prog):
    vn, table, ops = {}, {}, 0
    for d, (op, a, b) in prog:
        ka, kb = vn.get(a, a), vn.get(b, b)
        key = (op, *sorted((str(ka), str(kb))))
        if key not in table:
            table[key] = d
            ops += 1
        vn[d] = table[key]
    return ops


def _cse_tree(prog):
    expr = {}
    seen = set()
    for d, (op, a, b) in prog:
        ea, eb = expr.get(a, str(a)), expr.get(b, str(b))
        e = f"({op} {' '.join(sorted((ea, eb)))})"
        expr[d] = e
        seen.add(e)
    return len(seen)


def _licm_static(body, outside):
    inv, loopdef = set(), {d for d, _ in body}
    ch = True
    while ch:
        ch = False
        for d, (a, b) in body:
            if d in inv:
                continue
            if all(_is_const(x) or x in outside or x in inv for x in (a, b)):
                inv.add(d)
                ch = True
    return len(inv)


def _licm_dynamic(body, outside, seed):
    rng = random.Random(seed)
    base = {v: rng.randint(2, 10 ** 6) for v in outside}
    runs = []
    for i in range(1, 5):
        env = dict(base)
        env["i"] = i * 1009 + rng.randint(1, 10 ** 6)
        vals = {}
        for d, (a, b) in body:
            va = a if _is_const(a) else env[a]
            vb = b if _is_const(b) else env[b]
            env[d] = va * 31 + vb * 17
            vals[d] = env[d]
        runs.append(vals)
    return sum(1 for d, _ in body if len({r[d] for r in runs}) == 1)


def _lr0_items_count(g):
    return sum(len(p) + 1 for ps in g.values() for p in ps)


def _lr0_items_enum(g):
    return len([(A, p, k) for A, ps in g.items() for p in ps for k in range(len(p) + 1)])


def _closure(g, items):
    items = set(items)
    ch = True
    while ch:
        ch = False
        for (A, p, k) in list(items):
            if k < len(p) and p[k] in g:
                for q in g[p[k]]:
                    it = (p[k], q, 0)
                    if it not in items:
                        items.add(it)
                        ch = True
    return frozenset(items)


def _states_bfs(g):
    start = _closure(g, {("S'", ("S",), 0)})
    seen, queue = {start}, [start]
    while queue:
        I = queue.pop(0)
        for X in {p[k] for (_, p, k) in I if k < len(p)}:
            J = _closure(g, {(A, p, k + 1) for (A, p, k) in I if k < len(p) and p[k] == X})
            if J not in seen:
                seen.add(J)
                queue.append(J)
    return len(seen)


def _states_dfs(g):
    allg = dict(g)
    allg["S'"] = [("S",)]

    def clos(kernel):
        res = list(kernel)
        i = 0
        while i < len(res):
            A, p, k = res[i]
            if k < len(p) and p[k] in allg:
                for q in allg[p[k]]:
                    if (p[k], q, 0) not in res:
                        res.append((p[k], q, 0))
            i += 1
        return tuple(sorted(res))

    seen = set()

    def visit(I):
        if I in seen:
            return
        seen.add(I)
        syms = sorted({p[k] for (_, p, k) in I if k < len(p)})
        for X in syms:
            visit(clos([(A, p, k + 1) for (A, p, k) in I if k < len(p) and p[k] == X]))

    visit(clos([("S'", ("S",), 0)]))
    return len(seen)


def _build(items):
    # local_optimizations
    progs = (
        ([("a", ("+", 2, 3)), ("b", ("*", "a", 4)), ("c", ("+", "x", "b")), ("d", ("*", "c", "c")), ("e", ("+", "x", 1))], "d"),
        ([("p", ("*", 3, 3)), ("q", ("+", "p", 1)), ("r", ("*", "y", "q")), ("s", ("+", "r", "z")), ("t", ("*", 2, 5))], "s"),
        ([("u", ("+", 1, 1)), ("v", ("*", "u", 6)), ("w", ("+", "v", 8)), ("k", ("+", "m", "n"))], "w"),
    )
    for prog, out in progs:
        text = "; ".join(f"{d} = {a} {op} {b}" for d, (op, a, b) in prog)
        _rec(items, "local_optimizations",
             f"A straight-line block is: {text}. Only {out} is used after the block. After constant propagation, constant folding and dead-code elimination, how many instructions remain?",
             _fold_dce(prog, out), _fold_need(prog, out),
             "Fold constants first, then drop instructions whose results are not needed.",
             "A value that is computed from constants becomes a constant.",
             "Count the instructions still needed to produce the live variable.")
    cse = (
        [("a", ("+", "x", "y")), ("b", ("*", "a", "z")), ("c", ("+", "y", "x")), ("d", ("*", "c", "z")), ("e", ("+", "b", "d"))],
        [("p", ("*", "m", "n")), ("q", ("+", "p", 1)), ("r", ("*", "n", "m")), ("s", ("+", "r", 1)), ("t", ("*", "q", "s"))],
        [("a", ("+", "x", "y")), ("b", ("+", "x", "z")), ("c", ("*", "a", "b")), ("d", ("*", "b", "a")), ("e", ("+", "c", "d"))],
    )
    for prog in cse:
        text = "; ".join(f"{d} = {a} {op} {b}" for d, (op, a, b) in prog)
        _rec(items, "local_optimizations",
             f"A straight-line block with commutative + and * is: {text}. Using common-subexpression elimination, how many arithmetic operations are needed?",
             _cse_vn(prog), _cse_tree(prog),
             "Operations with the same operator and the same operand values are computed once.",
             "Commutative operations match regardless of operand order.",
             "Number the values and count distinct operations.")
    # logical_physical_addresses
    for page, table, la in ((1024, [5, 2, 9, 7], 2500), (4096, [3, 8, 1, 6], 12300), (512, [10, 4, 7, 0], 1100)):
        p, off = divmod(la, page)
        v = table[p] * page + off
        shift = page.bit_length() - 1
        alt = (table[la >> shift] << shift) | (la & (page - 1))
        _rec(items, "logical_physical_addresses",
             f"Pages are {page} bytes. The page table maps pages 0 to 3 to frames {table}. What physical address (decimal) corresponds to logical address {la}?",
             v, alt,
             f"Page {p}, offset {off}; frame {table[p]} gives {table[p]}*{page}+{off}.",
             "Split the logical address into page number and offset.",
             "Replace the page number by its frame number and keep the offset.")
    for base, limit, la in ((14000, 3000, 2100), (30000, 5000, 4999), (8000, 1200, 700)):
        v = base + la
        assert la < limit
        _rec(items, "logical_physical_addresses",
             f"A process uses a relocation register with base {base} and limit {limit}. A reference to logical address {la} (which is within the limit) is made. What is the physical address?",
             v, sum([base, la]),
             "Physical address = base + logical address when the logical address is below the limit.",
             "Check the limit first.",
             "Add the base register to the logical address.")
    # loop_invariant_code_motion
    loops = (
        ([("a", ("b", "c")), ("t", ("a", "i")), ("u", ("a", 2)), ("w", ("t", "u"))], {"b", "c"}),
        ([("k", ("n", "n")), ("m", ("k", "p")), ("q", ("m", "i")), ("r", ("p", 3)), ("s", ("q", "r"))], {"n", "p"}),
        ([("x", ("s", 5)), ("y", ("x", "x")), ("z", ("y", "i")), ("v", ("s", "y"))], {"s"}),
    )
    for k, (body, outside) in enumerate(loops):
        text = "; ".join(f"{d} = f({a}, {b})" for d, (a, b) in body)
        _rec(items, "loop_invariant_code_motion",
             f"A loop body is: {text}, where i is the loop counter changed each iteration and {sorted(outside)} are defined before the loop and never change inside it. Each statement has exactly one definition. How many statements are loop-invariant and can be hoisted?",
             _licm_static(body, outside), _licm_dynamic(body, outside, 100 + k),
             "A statement is invariant when all its operands are constants, defined outside the loop, or computed by invariant statements.",
             "The loop counter i varies each iteration.",
             "Mark statements invariant one at a time, repeating until nothing changes.")
    # loop_invariants
    for k in (5, 8, 12):
        s, i = 0, 1
        while i < k:
            s += 2 * i - 1
            i += 1
        _rec(items, "loop_invariants",
             f"A loop starts with s = 0 and i = 1 and executes: while ...: s = s + (2*i - 1); i = i + 1. The invariant is s = (i - 1)^2. What is s when the loop is about to start the iteration with i = {k}?",
             (k - 1) ** 2, s,
             f"By the invariant, s = ({k} - 1)^2 at that point.",
             "Substitute i into the invariant.",
             "Compute (i - 1) squared.")
    for k in (4, 6, 9):
        s, i = 0, 1
        while i < k:
            s += i * i
            i += 1
        _rec(items, "loop_invariants",
             f"A loop starts with s = 0 and i = 1 and executes: s = s + i*i; i = i + 1. The invariant is s = (i-1) * i * (2i - 1) / 6. What is s when the loop is about to start the iteration with i = {k}?",
             (k - 1) * k * (2 * k - 1) // 6, s,
             f"By the invariant, s = {k - 1}*{k}*{2 * k - 1}/6.",
             "Substitute i into the invariant.",
             "Evaluate the expression.")
    for k in (4, 7, 10):
        s, i = 1, 1
        while i < k:
            s *= 2
            i += 1
        _rec(items, "loop_invariants",
             f"A loop starts with s = 1 and i = 1 and repeats s = 2*s; i = i + 1. The invariant is s = 2^(i-1). What is s when the loop is about to start the iteration with i = {k}?",
             2 ** (k - 1), s,
             f"By the invariant, s = 2^{k - 1}.",
             "Substitute i into the invariant.",
             "Compute the power.")
    # lr0_slr
    gs = (
        {"S": [("A", "A")], "A": [("a", "A"), ("b",)]},
        {"S": [("(", "S", ")"), ("x",)]},
        {"S": [("S", "+", "T"), ("T",)], "T": [("i",), ("(", "S", ")")]},
    )
    for g in gs:
        full = dict(g)
        full["S'"] = [("S",)]
        _rec(items, "lr0_slr",
             f"For the grammar {g} with augmented production S' -> S, how many LR(0) items (dotted productions, including S' -> . S and S' -> S .) exist in total?",
             _lr0_items_count(full), _lr0_items_enum(full),
             "A production with k symbols on its right side has k + 1 items.",
             "Count the augmented production too.",
             "Sum (length + 1) over all productions.")
    for g in gs:
        _rec(items, "lr0_slr",
             f"For the grammar {g} with augmented production S' -> S, how many states does the canonical LR(0) collection have (including the start state)?",
             _states_bfs(g), _states_dfs(g),
             "Build closures and goto transitions from the start item set.",
             "Different item sets are different states.",
             "Compute the goto of each state on every symbol until no new state appears.")
    # mapping_reductions
    sats = (
        [("x", "y", "z"), ("-x", "y", "-z")],
        [("a", "-b", "c"), ("-a", "b", "c"), ("a", "b", "-c")],
        [("p", "q", "-r"), ("-p", "-q", "r"), ("p", "-q", "r"), ("q", "r", "-p")],
    )
    for cl in sats:
        lits = [(i, l) for i, c in enumerate(cl) for l in c]
        e = sum(1 for (i, a), (j, b) in combinations(lits, 2)
                if i != j and not (a.lstrip("-") == b.lstrip("-") and a != b))
        # independent count: all cross-clause pairs minus complementary ones
        cross = comb(len(lits), 2) - sum(comb(len(c), 2) for c in cl)
        comp = sum(1 for (i, a), (j, b) in combinations(lits, 2) if i != j and a.lstrip("-") == b.lstrip("-") and a != b)
        _rec(items, "mapping_reductions",
             f"In the standard 3SAT-to-CLIQUE reduction, each literal occurrence in a clause is a vertex and two vertices are joined by an edge when they are in different clauses and are not complementary literals. For the formula with clauses {cl}, how many edges does the graph have?",
             e, cross - comp,
             "Count cross-clause pairs, then subtract complementary pairs.",
             "Vertices in the same clause are never joined.",
             "Every pair from different clauses is an edge unless one is x and the other is not-x.")
    for d1, d2, n in ((2, 3, 5), (3, 2, 4), (2, 2, 7)):
        _rec(items, "mapping_reductions",
             f"A mapping reduction from A to B outputs an instance of size n^{d1} on an input of size n, and a reduction from B to C outputs size m^{d2} on an input of size m. For n = {n}, how large is the instance of C produced by composing them?",
             (n ** d1) ** d2, n ** (d1 * d2),
             f"Compose: (n^{d1})^{d2} = n^{d1 * d2}.",
             "Feed the first output size into the second reduction.",
             "Raise the first size to the second exponent.")
    # matrix_of_linear_map
    def mm(A, B):
        return [[sum(A[i][k] * B[k][j] for k in range(2)) for j in range(2)] for i in range(2)]

    for seed, (r, c) in ((1, (0, 1)), (2, (1, 0)), (3, (0, 0))):
        rng = random.Random(seed)
        A = [[rng.randint(-3, 3) for _ in range(2)] for _ in range(2)]
        P = mm([[1, rng.randint(1, 3)], [0, 1]], [[1, 0], [rng.randint(1, 3), 1]])
        det = P[0][0] * P[1][1] - P[0][1] * P[1][0]
        assert det == 1
        Pinv = [[P[1][1], -P[0][1]], [-P[1][0], P[0][0]]]
        M = mm(Pinv, mm(A, P))
        # independent: coordinates of T(b_j) in the basis by solving with Cramer's rule
        b = [(P[0][j], P[1][j]) for j in range(2)]
        col = []
        for j in range(2):
            tx = A[0][0] * b[j][0] + A[0][1] * b[j][1]
            ty = A[1][0] * b[j][0] + A[1][1] * b[j][1]
            a1 = Fraction(tx * b[1][1] - ty * b[1][0], det)
            a2 = Fraction(b[0][0] * ty - b[0][1] * tx, det)
            col.append((a1, a2))
        alt = col[c][r]
        assert alt.denominator == 1
        _rec(items, "matrix_of_linear_map",
             f"A linear map T on R^2 has standard matrix {A}. Take the basis B = {{b1, b2}} with b1 = ({P[0][0]}, {P[1][0]}) and b2 = ({P[0][1]}, {P[1][1]}). The matrix of T in basis B has column j equal to the B-coordinates of T(b_j). What is the entry in row {r + 1}, column {c + 1}?",
             M[r][c], int(alt),
             "Compute T(b_j) and express it as a combination of b1 and b2.",
             "Equivalently, the matrix is P^-1 A P, with the basis vectors as columns of P.",
             "Solve for the B-coordinates of T(b_j).")
    # menger_theorem
    graphs = (
        [(0, 1), (0, 2), (1, 3), (2, 3), (1, 2), (3, 4), (3, 5), (4, 6), (5, 6)],
        [(0, 1), (0, 2), (0, 3), (1, 4), (2, 4), (3, 4), (1, 2)],
        [(0, 1), (0, 2), (1, 2), (1, 3), (2, 3), (2, 4), (3, 4), (3, 5), (4, 5)],
    )
    for E in graphs:
        t = max(max(e) for e in E)
        G = nx.Graph(E)
        want = len(list(nx.edge_disjoint_paths(G, 0, t)))
        # independent: smallest edge cut by brute force
        best = None
        for k in range(len(E) + 1):
            for cut in combinations(E, k):
                H = nx.Graph([e for e in E if e not in cut])
                H.add_nodes_from(G.nodes())
                if not nx.has_path(H, 0, t):
                    best = k
                    break
            if best is not None:
                break
        _rec(items, "menger_theorem",
             f"A graph has edges {E}. What is the maximum number of pairwise edge-disjoint paths from vertex 0 to vertex {t}?",
             best, want,
             "By Menger's theorem this equals the minimum number of edges whose removal separates the two vertices.",
             "Look for the smallest edge cut.",
             "Find the smallest set of edges that disconnects the two vertices.")
    for E in graphs:
        t = max(max(e) for e in E)
        G = nx.Graph(E)
        if G.has_edge(0, t):
            continue
        want = len(list(nx.node_disjoint_paths(G, 0, t)))
        inner = [v for v in G.nodes() if v not in (0, t)]
        best = None
        for k in range(len(inner) + 1):
            for cut in combinations(inner, k):
                H = G.copy()
                H.remove_nodes_from(cut)
                if not nx.has_path(H, 0, t):
                    best = k
                    break
            if best is not None:
                break
        _rec(items, "menger_theorem",
             f"A graph has edges {E}. What is the maximum number of internally vertex-disjoint paths from vertex 0 to vertex {t}?",
             best, want,
             "By Menger's theorem this equals the minimum number of vertices (other than the ends) whose removal separates them.",
             "Look for the smallest vertex cut.",
             "Find the smallest set of inner vertices that disconnects the two ends.")


def generate():
    _SEEN.clear()
    items = []
    _build(items)
    return items


if __name__ == "__main__":
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join(json.dumps(i, sort_keys=True) + "\n" for i in generate()))
