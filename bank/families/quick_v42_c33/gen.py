"""Numeric, independently checked quick items for v42 chunk 33."""

import json
from itertools import combinations, permutations, product
from math import comb, factorial, gcd, isqrt
from pathlib import Path

FAMILY = "quick_v42_c33"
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


def _rank_gauss(M):
    A = [[Fraction(x) for x in r] for r in M]
    rank, rows, cols = 0, len(A), len(A[0])
    for c in range(cols):
        p = next((r for r in range(rank, rows) if A[r][c] != 0), None)
        if p is None:
            continue
        A[rank], A[p] = A[p], A[rank]
        for r in range(rows):
            if r != rank and A[r][c] != 0:
                f = A[r][c] / A[rank][c]
                A[r] = [x - f * y for x, y in zip(A[r], A[rank])]
        rank += 1
    return rank


def _det(M):
    n = len(M)
    if n == 1:
        return M[0][0]
    return sum((-1) ** j * M[0][j] * _det([r[:j] + r[j + 1:] for r in M[1:]]) for j in range(n))


def _rank_minors(M):
    rows, cols = len(M), len(M[0])
    for k in range(min(rows, cols), 0, -1):
        for rs in combinations(range(rows), k):
            for cs in combinations(range(cols), k):
                if _det([[M[r][c] for c in cs] for r in rs]) != 0:
                    return k
    return 0


def _rd_iter(defs, succ, entry, exit_):
    # defs: node -> var defined (or None)
    OUT = {n: set() for n in defs}
    ch = True
    while ch:
        ch = False
        for n in defs:
            IN = set()
            for p in defs:
                if n in succ[p]:
                    IN |= OUT[p]
            new = ({d for d in IN if defs[d] != defs[n]} if defs[n] else set(IN)) | ({n} if defs[n] else set())
            if new != OUT[n]:
                OUT[n] = new
                ch = True
    return len(OUT[exit_])


def _rd_reach(defs, succ, entry, exit_):
    cnt = 0
    for d, v in defs.items():
        if not v:
            continue
        seen, st = set(), list(succ[d])
        reached = False
        while st:
            n = st.pop()
            if n == exit_ and defs[n] != v:
                reached = True
            if n in seen:
                continue
            seen.add(n)
            if defs[n] == v:
                continue
            st += succ[n]
        # exit counts if reached as a successor chain, including exit redefining v after being reached
        if d == exit_:
            reached = True
        cnt += reached
    return cnt


def _hanoi_calls(n):
    c = [0]

    def h(k):
        c[0] += 1
        if k > 0:
            h(k - 1)
            h(k - 1)

    h(n)
    return c[0]


def _gcd_rec(a, b):
    return 0 if b == 0 else 1 + _gcd_rec(b, a % b)


def _gcd_iter(a, b):
    n = 0
    while b:
        a, b = b, a % b
        n += 1
    return n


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


def _inorder_stack(t):
    st, cur, best = [], t, 0
    while cur or st:
        while cur:
            st.append(cur)
            best = max(best, len(st))
            cur = cur[1]
        cur = st.pop()
        cur = cur[2]
    return best


def _stack_rec(t, b=0):
    if t is None:
        return b
    return max(b + 1, _stack_rec(t[1], b + 1), _stack_rec(t[2], b))


class _RD:
    def __init__(self, toks):
        self.t, self.i, self.calls = toks, 0, 0

    def peek(self):
        return self.t[self.i] if self.i < len(self.t) else None

    def E(self):
        self.calls += 1
        self.T()
        self.Ep()

    def Ep(self):
        self.calls += 1
        if self.peek() == "+":
            self.i += 1
            self.T()
            self.Ep()

    def T(self):
        self.calls += 1
        self.F()
        self.Tp()

    def Tp(self):
        self.calls += 1
        if self.peek() == "*":
            self.i += 1
            self.F()
            self.Tp()

    def F(self):
        self.calls += 1
        self.i += 1  # id


def _rb_min(bh):
    return 1 if bh == 0 else 0 if False else (2 * _rb_min(bh - 1) + 1) if bh > 1 else 1


def _rb_min_nodes(bh):
    def build(h):
        return 0 if h == 0 else 1 + 2 * build(h - 1)
    return build(bh)


def _rb_max_nodes(bh):
    def build(h, red_ok):
        # black node with two red children each having two black children
        if h == 0:
            return 0
        return 1 + 2 * (1 + 2 * build(h - 1, True))
    return build(bh, True)


def _re_states(r):
    k = r[0]
    if k == "sym":
        return 2
    if k == "cat":
        return _re_states(r[1]) + _re_states(r[2]) - 1
    if k == "alt":
        return _re_states(r[1]) + _re_states(r[2]) + 2
    return _re_states(r[1]) + 2


def _re_show(r):
    k = r[0]
    if k == "sym":
        return r[1]
    if k == "cat":
        return _re_show(r[1]) + _re_show(r[2])
    if k == "alt":
        return "(" + _re_show(r[1]) + "|" + _re_show(r[2]) + ")"
    return "(" + _re_show(r[1]) + ")*"


def _re_count(r, acc):
    acc[r[0]] = acc.get(r[0], 0) + 1
    for x in r[1:]:
        if isinstance(x, tuple):
            _re_count(x, acc)
    return acc


def _build(items):
    # range_null_space
    for seed, shape in ((1, (3, 4)), (2, (4, 4)), (3, (3, 5))):
        rng = random.Random(seed)
        r, c = shape
        M = [[rng.randint(-3, 3) for _ in range(c)] for _ in range(r)]
        M[-1] = [M[0][j] + M[1][j] for j in range(c)]  # force dependence
        _rec(items, "range_null_space",
             f"A linear map has matrix {M} (rows listed). What is the dimension of its null space (the nullity)?",
             c - _rank_gauss(M), c - _rank_minors(M),
             "Rank-nullity: nullity = number of columns - rank.",
             "The range's dimension is the rank.",
             "Row reduce to find the rank, then subtract it from the column count.")
    # reaching_definitions
    cfgs = (
        ({1: "x", 2: "y", 3: None, 4: "x", 5: "z", 6: None}, {1: [2], 2: [3], 3: [4, 6], 4: [5], 5: [3], 6: []}, 6),
        ({1: "a", 2: "b", 3: "a", 4: None, 5: "b", 6: "c", 7: None}, {1: [2], 2: [3, 4], 3: [5], 4: [5], 5: [6], 6: [7], 7: []}, 7),
        ({1: "i", 2: "s", 3: None, 4: "s", 5: "i", 6: None}, {1: [2], 2: [3], 3: [4, 6], 4: [5], 5: [3], 6: []}, 6),
    )
    for defs, succ, ex in cfgs:
        text = ", ".join(f"S{n}" + (f" defines {v}" if v else " defines nothing") for n, v in defs.items())
        _rec(items, "reaching_definitions",
             f"A flow graph has nodes {text}, and edges {succ}, entered at S1. How many definitions reach the exit node S{ex} (that is, reach the point just after that node, counting the node's own definition and not counting definitions it kills)?",
             _rd_iter(defs, succ, 1, ex), _rd_reach(defs, succ, 1, ex),
             "A definition reaches a point if some path avoids another definition of the same variable.",
             "Loops let later definitions reach earlier-looking nodes.",
             "Compute the IN and OUT sets until nothing changes.")
    # recognizable_decidable
    for K in (5, 8, 12):
        steps = sum(k for k in range(1, K + 1) for _ in range(k))
        _rec(items, "recognizable_decidable",
             f"A dovetailing recogniser runs in stages: in stage k it simulates machines 1 to k for k steps each (fresh restarts allowed). How many machine-steps are simulated in total during stages 1 to {K}?",
             K * (K + 1) * (2 * K + 1) // 6, steps,
             "Stage k costs k machines times k steps.",
             "Sum k squared.",
             f"Add 1 + 4 + 9 + ... up to {K}^2.")
    for i, t in ((3, 7), (9, 4), (6, 6)):
        st = next(k for k in range(1, 100) if k >= i and k >= t)
        _rec(items, "recognizable_decidable",
             f"In the dovetailing scheme where stage k simulates machines 1 to k for k steps, machine {i} accepts after exactly {t} steps. In which stage is the acceptance first observed?",
             max(i, t), st,
             "The machine must have been started and given enough steps.",
             "Both k >= i and k >= t are needed.",
             "Take the larger of the two numbers.")
    # recursion_call_stack
    for n in (4, 6, 8):
        _rec(items, "recursion_call_stack",
             f"hanoi(k) makes two recursive calls to hanoi(k-1) when k > 0 and none when k = 0. How many calls (including the first) does hanoi({n}) make in total?",
             2 ** (n + 1) - 1, _hanoi_calls(n),
             "The call tree is a full binary tree of depth n.",
             "Count calls level by level.",
             f"Compute 2^({n}+1) - 1.")
    for a, b in ((48, 18), (89, 55), (1071, 462)):
        _rec(items, "recursion_call_stack",
             f"gcd(a, b) returns a when b = 0 and otherwise calls gcd(b, a mod b). How many recursive calls (not counting the first call) are made when evaluating gcd({a}, {b})?",
             _gcd_rec(a, b), _gcd_iter(a, b),
             "Each call replaces the pair by (b, a mod b).",
             "Stop when the second argument is 0.",
             "Run Euclid's algorithm and count the steps.")
    # recursion_with_explicit_stack
    for keys in ((50, 30, 70, 20, 40, 60, 80, 10), (8, 3, 10, 1, 6, 14, 4, 7, 13), (5, 4, 3, 2, 1, 6, 7)):
        t = _bst(keys)
        _rec(items, "recursion_with_explicit_stack",
             f"Keys {list(keys)} are inserted into an empty binary search tree. An iterative in-order traversal uses an explicit stack: it pushes nodes while going left, pops a node to visit it, then moves to its right child. What is the largest size the stack reaches?",
             _inorder_stack(t), _stack_rec(t),
             "The stack holds the nodes whose left subtrees are being processed.",
             "A node leaves the stack before its right subtree is entered.",
             "Trace pushes and pops through the traversal.")
    # recursive_descent
    for toks in (["id", "+", "id", "*", "id"], ["id", "*", "id", "*", "id", "+", "id"], ["id", "+", "id", "+", "id", "+", "id", "*", "id"]):
        p = _RD(toks)
        p.E()
        P = toks.count("+")
        M = toks.count("*")
        f = P + 1 + M
        _rec(items, "recursive_descent",
             f"A recursive-descent parser uses procedures E -> T E', E' -> + T E' | epsilon, T -> F T', T' -> * F T' | epsilon and F -> id (one procedure each). Each procedure invocation counts as one call. Parsing {' '.join(toks)} starting with a call to E, how many procedure calls are made in total?",
             1 + 2 * (P + 1) + 2 * f, p.calls,
             "Count E once, each T and E' per term, and each F and T' per factor.",
             "E' and T' are also called once on the empty case at the end of their chains.",
             "Add the calls for each procedure.")
    # red_black_trees
    for bh in (3, 4, 5):
        _rec(items, "red_black_trees",
             f"A red-black tree has black-height {bh} (every root-to-leaf path has {bh} black internal nodes). What is the smallest number of internal nodes it can have?",
             2 ** bh - 1, _rb_min_nodes(bh),
             "The fewest nodes occur when all nodes are black.",
             "That tree is perfectly balanced.",
             f"Compute 2^{bh} - 1.")
    for bh in (2, 3, 4):
        _rec(items, "red_black_trees",
             f"A red-black tree has black-height {bh} (every root-to-leaf path has {bh} black internal nodes, and no red node has a red child). What is the largest number of internal nodes it can have?",
             4 ** bh - 1, _rb_max_nodes(bh),
             "Alternate black and red levels so every path doubles its length.",
             "Each black level is followed by a full red level.",
             f"Compute 4^{bh} - 1.")
    # regex_automata_equivalence
    regs = (
        ("cat", ("sym", "a"), ("cat", ("sym", "b"), ("sym", "c"))),
        ("star", ("alt", ("sym", "a"), ("sym", "b"))),
        ("cat", ("star", ("alt", ("sym", "a"), ("sym", "b"))), ("cat", ("sym", "a"), ("cat", ("sym", "b"), ("sym", "b")))),
    )
    for r in regs:
        cnt = _re_count(r, {})
        formula = 2 * cnt.get("sym", 0) - cnt.get("cat", 0) + 2 * cnt.get("alt", 0) + 2 * cnt.get("star", 0)
        _rec(items, "regex_automata_equivalence",
             f"Thompson's construction builds an NFA for the regular expression {_re_show(r)}: each symbol gets 2 states, a union adds 2 new states (new start and new accept), a star adds 2 new states, and a concatenation merges the first part's accept state with the second part's start state. How many states does the NFA have?",
             formula, _re_states(r),
             "Add up the states contributed by each operator.",
             "Concatenation removes one state per join.",
             "Count symbols, unions, stars and concatenations.")


def generate():
    _SEEN.clear()
    items = []
    _build(items)
    return items


if __name__ == "__main__":
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join(json.dumps(i, sort_keys=True) + "\n" for i in generate()))
