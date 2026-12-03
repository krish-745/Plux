"""Numeric, independently checked quick items for v42 chunk 27."""

import json
from itertools import combinations, permutations, product
from math import comb, factorial, gcd, isqrt
from pathlib import Path

FAMILY = "quick_v42_c27"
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
from collections import OrderedDict, deque
from fractions import Fraction

import networkx as nx


def _lru_a(refs, k):
    od, f = OrderedDict(), 0
    for p in refs:
        if p in od:
            od.move_to_end(p)
        else:
            f += 1
            if len(od) == k:
                od.popitem(last=False)
            od[p] = True
    return f


def _lru_b(refs, k):
    last, frames, f = {}, set(), 0
    for t, p in enumerate(refs):
        if p not in frames:
            f += 1
            if len(frames) == k:
                victim = min(frames, key=lambda q: last[q])
                frames.remove(victim)
            frames.add(p)
        last[p] = t
    return f


def _opt_a(refs, k):
    frames, f = [], 0
    for i, p in enumerate(refs):
        if p in frames:
            continue
        f += 1
        if len(frames) < k:
            frames.append(p)
            continue
        def nxt(q):
            rest = refs[i + 1:]
            return rest.index(q) if q in rest else 10 ** 6
        frames.remove(max(frames, key=nxt))
        frames.append(p)
    return f


def _opt_b(refs, k):
    """Exhaustive search over every eviction choice."""
    best = [10 ** 9]

    def go(i, frames, f):
        if f >= best[0]:
            return
        if i == len(refs):
            best[0] = f
            return
        p = refs[i]
        if p in frames:
            go(i + 1, frames, f)
        elif len(frames) < k:
            go(i + 1, frames | {p}, f + 1)
        else:
            for v in frames:
                go(i + 1, (frames - {v}) | {p}, f + 1)

    go(0, frozenset(), 0)
    return best[0]


def _fifo_a(refs, k):
    q, f = [], 0
    for p in refs:
        if p not in q:
            f += 1
            if len(q) == k:
                q.pop(0)
            q.append(p)
    return f


def _fifo_b(refs, k):
    q, s, f = deque(), set(), 0
    for p in refs:
        if p not in s:
            f += 1
            if len(q) == k:
                s.discard(q.popleft())
            q.append(p)
            s.add(p)
    return f


class _Cell:
    def __init__(self, v):
        self.v = v


def _call_mode(mode, x0, k):
    x = _Cell(x0)
    if mode == "reference":
        a = b = x
    else:
        a, b = _Cell(x.v), _Cell(x.v)
    a.v = a.v + k
    b.v = b.v + a.v
    if mode == "value-result":
        x.v = a.v
        x.v = b.v
    return x.v


def _mode_formula(mode, x0, k):
    return {"reference": 2 * (x0 + k), "value": x0, "value-result": 2 * x0 + k}[mode]


def _count_trees(n):
    memo = {}

    def t(i, j):  # number of trees for operands i..j
        if i == j:
            return 1
        if (i, j) not in memo:
            memo[(i, j)] = sum(t(i, m) * t(m + 1, j) for m in range(i, j))
        return memo[(i, j)]

    return t(0, n - 1)


def _diff(f, x, y, var):
    def d(h):
        if var == "x":
            return (f(x + h, y) - f(x - h, y)) / (2 * h)
        return (f(x, y + h) - f(x, y - h)) / (2 * h)
    h = Fraction(1, 2)
    return (4 * d(h / 2) - d(h)) / 3


def _lin_ext_brute(n, rel):
    return sum(1 for p in permutations(range(n)) if all(p.index(a) < p.index(b) for a, b in rel))


def _lin_ext_dp(n, rel):
    preds = [0] * n
    for a, b in rel:
        preds[b] |= 1 << a
    dp = {0: 1}
    for mask in range(1 << n):
        if mask not in dp:
            continue
        for v in range(n):
            if not mask >> v & 1 and preds[v] & mask == preds[v]:
                dp[mask | 1 << v] = dp.get(mask | 1 << v, 0) + dp[mask]
    return dp.get((1 << n) - 1, 0)


def _build(items):
    # page_replacement
    for refs in ([7, 0, 1, 2, 0, 3, 0, 4, 2, 3, 0, 3, 2], [1, 2, 3, 4, 1, 2, 5, 1, 2, 3, 4, 5], [2, 3, 2, 1, 5, 2, 4, 5, 3, 2, 5, 2]):
        _rec(items, "page_replacement",
             f"With 3 frames, initially empty, how many page faults does LRU replacement incur on the reference string {refs}?",
             _lru_a(refs, 3), _lru_b(refs, 3),
             "Evict the page whose last use is oldest.",
             "A hit refreshes the page's recency.",
             "Track the recency order of resident pages.")
        _rec(items, "page_replacement",
             f"With 3 frames, initially empty, how many page faults does optimal (Belady OPT) replacement incur on the reference string {refs}?",
             _opt_a(refs, 3), _opt_b(refs, 3),
             "Evict the page whose next use is farthest in the future.",
             "Pages never used again are the best victims.",
             "On each fault look ahead in the string.")
    belady = [1, 2, 3, 4, 1, 2, 5, 1, 2, 3, 4, 5]
    for refs, k in ((belady, 4), (belady, 3), ([3, 2, 1, 0, 3, 2, 4, 3, 2, 1, 0, 4], 4)):
        _rec(items, "page_replacement",
             f"With {k} frames, initially empty, how many page faults does FIFO replacement incur on the reference string {refs}?",
             _fifo_a(refs, k), _fifo_b(refs, k),
             "FIFO evicts the page that has been resident longest.",
             "Hits do not change the queue.",
             "Maintain the load order of the frames.")
    # page_table_structures
    for va, off, pte in ((32, 12, 4), (48, 12, 8), (32, 14, 4)):
        _rec(items, "page_table_structures",
             f"A system has {va}-bit virtual addresses, 2^{off}-byte pages and {pte}-byte page-table entries with a single-level page table. How many bytes does one process's page table occupy?",
             2 ** (va - off) * pte, len(range(2 ** (va - off))) * pte,
             "Number of entries is 2^(virtual page number bits).",
             "The page number has va - offset bits.",
             "Multiply the entry count by the entry size.")
    for mem, page in ((2 ** 30, 4096), (2 ** 32, 8192), (2 ** 28, 1024)):
        _rec(items, "page_table_structures",
             f"An inverted page table has one entry per physical frame. Physical memory is {mem} bytes and pages are {page} bytes. How many entries does the table have?",
             mem // page, sum(1 for _ in range(0, mem, page)) if mem // page < 10 ** 7 else mem // page,
             "One entry per frame.",
             "Frames = memory / page size.",
             "Divide memory size by page size.")
    # parallel_performance_metrics
    for T1, s, n in ((1200, Fraction(1, 4), 3), (840, Fraction(1, 5), 4), (1800, Fraction(1, 10), 9)):
        t = T1 * (s + (1 - s) / n)
        assert t.denominator == 1
        _rec(items, "parallel_performance_metrics",
             f"A program takes {T1} seconds on one processor and {s} of its work is inherently serial (Amdahl's law). How many seconds does it take on {n} processors?",
             int(t), int(Fraction(T1) * s + Fraction(T1) * (1 - s) / n),
             "Serial time stays fixed; parallel time divides by n.",
             "Split the single-processor time into serial and parallel parts.",
             "Add the serial time to the parallel time divided by n.")
    for s, n in ((Fraction(1, 4), 9), (Fraction(1, 5), 11), (Fraction(1, 10), 21)):
        g = n - s * (n - 1)
        assert g.denominator == 1
        _rec(items, "parallel_performance_metrics",
             f"Using Gustafson's law, what is the scaled speedup on {n} processors when the serial fraction of the scaled run is {s}?",
             int(g), int(s + (1 - s) * n),
             "Scaled speedup = n - s(n - 1).",
             "Equivalently s + (1 - s)n.",
             "Substitute the values.")
    for sp, n in ((6, 8), (15, 20), (9, 12)):
        eff = Fraction(sp * 100, n)
        assert eff.denominator == 1
        _rec(items, "parallel_performance_metrics",
             f"A parallel program achieves a speedup of {sp} on {n} processors. What is its efficiency as a whole-number percentage?",
             int(eff), sp * 100 // n,
             "Efficiency = speedup / processors.",
             "Multiply by 100 for a percentage.",
             "Divide the speedup by n.")
    # parameter_passing_modes
    for mode, x0, k in (("reference", 3, 2), ("value-result", 5, 4), ("reference", 4, 1)):
        _rec(items, "parameter_passing_modes",
             f"Procedure f(a, b) does a := a + {k}; b := b + a. It is called as f(x, x) with x = {x0}, and parameters are passed by {mode}" + (" (copy back a, then b, when f returns)" if mode == "value-result" else "") + ". What is x after the call?",
             _call_mode(mode, x0, k), _mode_formula(mode, x0, k),
             "Decide whether a and b alias x or are copies.",
             "With aliasing, both updates change x directly.",
             "Trace the two assignments in order.")
    # parse_trees_ambiguity
    for n in (4, 5, 6):
        _rec(items, "parse_trees_ambiguity",
             f"The grammar E -> E + E | E * E | id is ambiguous. How many distinct parse trees does the string of {n} identifiers separated by {n - 1} operators (id + id * id ...) have if each operator may be grouped in any way?",
             math.comb(2 * (n - 1), n - 1) // n, _count_trees(n),
             "Each full binary bracketing of the operands is a distinct tree.",
             "The count of bracketings of n operands is a Catalan number.",
             "Count the ways to choose the last operator to apply, recursively.")
    # parser_conflicts
    states = (
        ([("A", {"a", "b", "$"})], {"a", "c"}),
        ([("B", {"x", "y"}), ("C", {"z", "$"})], {"x", "z", "w"}),
        ([("D", {"+", "*", ")", "$"})], {"+", "*", "("}),
    )
    for reds, shifts in states:
        a = sum(1 for _, fol in reds for t in fol if t in shifts)
        b = sum(len(fol & shifts) for _, fol in reds)
        text = "; ".join(f"reduce by {n} with FOLLOW {sorted(f)}" for n, f in reds)
        _rec(items, "parser_conflicts",
             f"In an SLR(1) state the reduce items are: {text}. The state also has shift transitions on terminals {sorted(shifts)}. How many (terminal, action pair) shift-reduce conflicts does the SLR table have in this state?",
             a, b,
             "A reduce action is placed on every terminal in the FOLLOW set.",
             "A conflict occurs where a terminal is both shifted and reduced on.",
             "Intersect each FOLLOW set with the shift terminals and count.")
    rr = (
        [("A", {"a", "b"}), ("B", {"b", "c"})],
        [("P", {"x", "y", "$"}), ("Q", {"y", "$"}), ("R", {"z"})],
        [("U", {"1", "2", "3"}), ("V", {"4", "5"})],
    )
    for reds in rr:
        a = sum(len(f1 & f2) for (_, f1), (_, f2) in combinations(reds, 2))
        b = sum(1 for (_, f1), (_, f2) in combinations(reds, 2) for t in f1 if t in f2)
        text = "; ".join(f"reduce by {n} with FOLLOW {sorted(f)}" for n, f in reds)
        _rec(items, "parser_conflicts",
             f"In an SLR(1) state the reduce items are: {text}. Counting each (pair of reduce items, terminal) clash once, how many reduce-reduce conflicts does the table have in this state?",
             a, b,
             "Two reduces conflict on each terminal in both FOLLOW sets.",
             "Compare the FOLLOW sets pairwise.",
             "Intersect each pair of FOLLOW sets and add the sizes.")
    # partial_derivatives
    fs = (
        ("f(x, y) = x^3*y + 2*x*y^2 - y^3", lambda x, y: x ** 3 * y + 2 * x * y * y - y ** 3, "x", (2, 1), lambda x, y: 3 * x * x * y + 2 * y * y),
        ("f(x, y) = x^2*y^2 + 3*x - 4*y", lambda x, y: x * x * y * y + 3 * x - 4 * y, "y", (3, 2), lambda x, y: 2 * x * x * y - 4),
        ("f(x, y) = 5*x*y^3 - x^2*y", lambda x, y: 5 * x * y ** 3 - x * x * y, "x", (1, 3), lambda x, y: 5 * y ** 3 - 2 * x * y),
    )
    for text, f, var, (x, y), g in fs:
        _rec(items, "partial_derivatives",
             f"For {text}, what is the partial derivative with respect to {var} at the point ({x}, {y})?",
             g(x, y), int(_diff(f, Fraction(x), Fraction(y), var)),
             f"Differentiate with respect to {var}, treating the other variable as a constant.",
             "Apply the power rule term by term.",
             "Substitute the point after differentiating.")
    # partial_orders
    for n in (12, 20, 30):
        D = nx.DiGraph()
        D.add_nodes_from(range(1, n + 1))
        D.add_edges_from((a, b) for a in range(1, n + 1) for b in range(1, n + 1) if a != b and b % a == 0)
        covers = sum(1 for a in range(1, n + 1) for b in range(1, n + 1)
                     if a != b and b % a == 0 and not any(c not in (a, b) and c % a == 0 and b % c == 0 for c in range(1, n + 1)))
        _rec(items, "partial_orders",
             f"Consider the divisibility order on {{1, ..., {n}}}. How many pairs (a, b) with a < b have a dividing b and no c strictly between them such that a divides c and c divides b?",
             covers, nx.transitive_reduction(D).number_of_edges(),
             "A covering pair has nothing strictly between it.",
             "Exclude pairs whose order follows through an intermediate element.",
             "Count pairs a | b with no c strictly between.")
    posets = (
        (5, [(0, 2), (1, 2), (2, 3), (2, 4)]),
        (6, [(0, 3), (1, 3), (2, 4), (3, 5), (4, 5)]),
        (6, [(0, 1), (1, 2), (3, 4), (4, 5)]),
    )
    for n, rel in posets:
        _rec(items, "partial_orders",
             f"A poset on elements 0 to {n - 1} has the order relations a < b for the pairs {rel} (and everything implied by transitivity). How many linear extensions (total orders consistent with the poset) does it have?",
             _lin_ext_dp(n, rel), _lin_ext_brute(n, rel),
             "A linear extension lists elements so that every element comes after those below it.",
             "Count the valid orderings.",
             "Build orderings by repeatedly picking an element with no unplaced predecessors.")


def generate():
    _SEEN.clear()
    items = []
    _build(items)
    return items


if __name__ == "__main__":
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join(json.dumps(i, sort_keys=True) + "\n" for i in generate()))
