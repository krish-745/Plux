"""Numeric, independently checked quick items for v42 chunk 39."""

import json
import math
import random
import re
from decimal import ROUND_HALF_UP, Decimal
from fractions import Fraction
from itertools import combinations, permutations, product
from math import comb, factorial, gcd, isqrt
from pathlib import Path

FAMILY = "quick_v42_c39"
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


from collections import deque


def _gs_queue(mp, wp):
    n = len(mp)
    rank = [{m: r for r, m in enumerate(p)} for p in wp]
    nxt, engaged, free, props = [0] * n, [None] * n, deque(range(n)), 0
    while free:
        m = free.popleft()
        w = mp[m][nxt[m]]
        nxt[m] += 1
        props += 1
        if engaged[w] is None:
            engaged[w] = m
        elif rank[w][m] < rank[w][engaged[w]]:
            free.append(engaged[w])
            engaged[w] = m
        else:
            free.append(m)
    return props


def _gs_rounds(mp, wp):
    n = len(mp)
    cur = {m: None for m in range(n)}
    pos = {m: 0 for m in range(n)}
    props = 0
    while True:
        active = [m for m in range(n) if cur[m] is None]
        if not active:
            return props
        offers = {}
        for m in range(n):
            if cur[m] is not None:
                offers.setdefault(cur[m], []).append(m)
        for m in active:
            w = mp[m][pos[m]]
            pos[m] += 1
            props += 1
            offers.setdefault(w, []).append(m)
        for w, ms in offers.items():
            best = min(ms, key=lambda m: wp[w].index(m))
            for m in ms:
                cur[m] = w if m == best else None


def _stable_a(mp, wp):
    n = len(mp)
    cnt = 0
    for perm in permutations(range(n)):
        ok = True
        for m in range(n):
            for w in range(n):
                if perm[m] != w and mp[m].index(w) < mp[m].index(perm[m]):
                    mw = perm.index(w)
                    if wp[w].index(m) < wp[w].index(mw):
                        ok = False
        cnt += ok
    return cnt


def _stable_b(mp, wp):
    n = len(mp)
    mrank = [[mp[m].index(w) for w in range(n)] for m in range(n)]
    wrank = [[wp[w].index(m) for m in range(n)] for w in range(n)]
    cnt = 0
    for match in product(range(n), repeat=n):
        if len(set(match)) < n:
            continue
        inv = {w: m for m, w in enumerate(match)}
        block = any(mrank[m][w] < mrank[m][match[m]] and wrank[w][m] < wrank[w][inv[w]]
                    for m in range(n) for w in range(n) if match[m] != w)
        cnt += not block
    return cnt


def _post_a(tokens):
    st = []
    for t in tokens:
        if t in "+-*":
            b, a = st.pop(), st.pop()
            st.append(a + b if t == "+" else a - b if t == "-" else a * b)
        else:
            st.append(int(t))
    return st[0]


def _post_b(tokens):
    def build(i):
        t = tokens[i]
        if t in "+-*":
            r, i = build(i - 1)
            l, i = build(i)
            return f"({l}{t}{r})", i
        return t, i - 1

    expr, _ = build(len(tokens) - 1)
    return eval(expr)


def _maxdepth_a(tokens):
    st = best = 0
    for t in tokens:
        st += 1 if t not in "+-*" else -1
        best = max(best, st)
    return best


def _maxdepth_b(tokens):
    st, best = [], 0
    for t in tokens:
        if t in "+-*":
            st.pop()
            st.pop()
            st.append(0)
        else:
            st.append(int(t))
        best = max(best, len(st))
    return best


def _copies_a(n):
    cap, size, copies = 1, 0, 0
    for _ in range(n):
        if size == cap:
            copies += size
            cap *= 2
        size += 1
    return copies


def _copies_b(n):
    k = 0
    while 2 ** k < n:
        k += 1
    return 2 ** k - 1 if n > 1 else 0


def _run(procs, entry, mode):
    stack = []
    glob = procs["__g"]

    def lookup(name):
        if mode == "dynamic":
            for fr in reversed(stack):
                if name in fr:
                    return fr[name]
        else:
            if name in stack[-1]:
                return stack[-1][name]
        return glob[name]

    def call(p):
        stack.append(dict(procs[p]["loc"]))
        tot = 0
        for t in procs[p]["body"]:
            if isinstance(t, int):
                tot += t
            elif t[0] == "var":
                tot += lookup(t[1])
            else:
                tot += call(t[1])
        stack.pop()
        return tot

    return call(entry)


def _scope_formula(G, c, L, mult, mode):
    f_static = G + c
    f_dyn = L + c
    f = f_static if mode == "static" else f_dyn
    return f + mult * L


def _build(items):
    # stable_matching
    prefs = (
        ([[0, 1, 2], [0, 1, 2], [0, 1, 2]], [[0, 1, 2], [0, 1, 2], [0, 1, 2]]),
        ([[0, 1, 2], [1, 2, 0], [2, 0, 1]], [[1, 2, 0], [2, 0, 1], [0, 1, 2]]),
        ([[0, 1, 2, 3], [0, 1, 2, 3], [1, 0, 3, 2], [3, 2, 1, 0]], [[3, 2, 1, 0], [0, 1, 2, 3], [1, 0, 2, 3], [0, 3, 1, 2]]),
        ([[0, 1, 2], [1, 0, 2], [0, 1, 2]], [[2, 1, 0], [0, 2, 1], [1, 0, 2]]),
    )
    for mp, wp in prefs:
        _rec(items, "stable_matching",
             f"In Gale-Shapley with men proposing, the men 0..{len(mp) - 1} have preference lists (best first) {mp} over the women, and the women have preference lists {wp} over the men. How many proposals are made in total until the algorithm stops?",
             _gs_queue(mp, wp), _gs_rounds(mp, wp),
             "Each free man proposes to the best woman he has not tried.",
             "A woman keeps the better of her current partner and the new proposer.",
             "Count every proposal until nobody is free.")
    for mp, wp in prefs[1:]:
        _rec(items, "stable_matching",
             f"Men 0..{len(mp) - 1} have preference lists {mp} over women 0..{len(mp) - 1} (best first), and the women's lists over the men are {wp}. A matching is stable if no man and woman both prefer each other to their partners. How many stable perfect matchings exist?",
             _stable_a(mp, wp), _stable_b(mp, wp),
             "Check every perfect matching for a blocking pair.",
             "A blocking pair is a man and woman who both prefer each other to their partners.",
             "Count the matchings with no blocking pair.")
    # stack_applications
    exprs = (["3", "4", "+", "2", "*", "7", "-"], ["5", "1", "2", "+", "4", "*", "+", "3", "-"], ["2", "3", "4", "*", "5", "+", "6", "-", "*"])
    for ex in exprs:
        _rec(items, "stack_applications",
             f"A stack machine evaluates the postfix expression {' '.join(ex)} (operands are pushed; an operator pops the top two, applies itself with the lower one on the left, and pushes the result). What value is left on the stack?",
             _post_a(ex), _post_b(ex),
             "Push numbers; an operator pops two and pushes one.",
             "The first popped value is the right operand.",
             "Work left to right.")
    for ex in exprs:
        _rec(items, "stack_applications",
             f"A stack machine evaluates the postfix expression {' '.join(ex)} by pushing every operand and, for each operator, popping two values and pushing one. What is the largest number of values on the stack at any moment?",
             _maxdepth_a(ex), _maxdepth_b(ex),
             "An operand adds one to the stack and an operator removes one net.",
             "Track the stack size after each token.",
             "Take the maximum over the run.")
    # stack_implementations
    for n in (9, 17, 64, 100):
        _rec(items, "stack_implementations",
             f"An array-based stack starts with capacity 1 and doubles its capacity (copying all existing elements into the new array) when a push finds it full. After {n} pushes, how many element copies have been made in total by all the resizes?",
             _copies_a(n), _copies_b(n),
             "A resize happens when the size equals the capacity.",
             "The resizes copy 1, 2, 4, ... elements.",
             "Add the copies of every resize.")
    for n in (9, 17, 64):
        cap = 1
        while cap < n:
            cap *= 2
        _rec(items, "stack_implementations",
             f"An array-based stack starts with capacity 1 and doubles its capacity whenever a push finds it full. After {n} pushes, what is its capacity?",
             cap, 2 ** (n - 1).bit_length() if n > 1 else 1,
             "The capacity is a power of two.",
             "It is the smallest power of two that holds n elements.",
             "Double until it reaches at least n.")
    # static_dynamic_scoping
    for G, c, L, mult in ((1, 2, 10, 3), (5, 1, 7, 2), (4, 6, 2, 5)):
        src = (f"int x = {G}; int f() {{ return x + {c}; }} int g() {{ int x = {L}; return f() + {mult} * x; }} "
               f"What does g() return under static (lexical) scoping?")
        procs = {"__g": {"x": G}, "f": {"loc": {}, "body": [("var", "x"), c]}, "g": {"loc": {"x": L}, "body": [("call", "f")] + [("var", "x")] * mult}}
        _rec(items, "static_dynamic_scoping",
             f"Consider the program: {src}",
             _scope_formula(G, c, L, mult, "static"), _run(procs, "g", "static"),
             "Static scoping looks up a name where the function was written.",
             "f sees the global x.",
             "Add f's result to the local x repeated.")
        _rec(items, "static_dynamic_scoping",
             f"Consider the program: int x = {G}; int f() {{ return x + {c}; }} int g() {{ int x = {L}; return f() + {mult} * x; }} What does g() return under dynamic scoping (a name is looked up through the chain of callers)?",
             _scope_formula(G, c, L, mult, "dynamic"), _run(procs, "g", "dynamic"),
             "Dynamic scoping uses the most recent binding on the call stack.",
             "When g calls f, g's local x is the newest x.",
             "Add f's result with the local x to g's own use of x.")
    # static_dynamic_typing
    for n, m, k in ((100, 3, 4), (50, 10, 2), (1000, 1, 6)):
        ops_source = k
        runtime = sum(k for _ in range(n)) * 1
        _rec(items, "static_dynamic_typing",
             f"A loop body contains {k} arithmetic operations and the loop runs {n} times. A dynamically typed implementation checks the operand types at every operation it executes. How many type checks occur at run time in the whole loop?",
             n * k, runtime,
             "Dynamic typing checks each time an operation runs.",
             "The checks happen once per execution.",
             "Multiply the operations by the iterations.")
        _rec(items, "static_dynamic_typing",
             f"A statically typed compiler checks each arithmetic operation in the source once, before the program runs. A function has {m} loops each containing {k} arithmetic operations and each running {n} times. How many type checks does the compiler make for the function (counting only these operations)?",
             m * k, sum(1 for _ in range(m) for _ in range(k)),
             "The compiler looks at each operation in the source once.",
             "The number of iterations does not matter.",
             "Multiply the loops by the operations in each.")
    # static_vs_dynamic_analysis
    for conds in (["a", "b", "a"], ["p", "q", "p", "q"], ["x", "y", "z", "x", "y"], ["u", "u", "v", "u"]):
        d = len(set(conds))
        feas = 0
        for path in product((0, 1), repeat=len(conds)):
            val = {}
            ok = True
            for c, v in zip(conds, path):
                if val.setdefault(c, v) != v:
                    ok = False
            feas += ok
        _rec(items, "static_vs_dynamic_analysis",
             f"A function has {len(conds)} if-statements in a row testing the conditions {conds} (the same name is the same condition, which no statement changes). A path-insensitive static analysis treats every combination of branch outcomes as possible. How many of its paths can never happen in a real run?",
             2 ** len(conds) - 2 ** d, 2 ** len(conds) - feas,
             "The static analysis counts 2 to the number of statements paths.",
             "A real run has one outcome per distinct condition.",
             "Subtract 2^(distinct conditions) from 2^(statements).")
    # strassen_matrix_multiplication
    def add_rec(k):
        return 0 if k == 0 else 7 * add_rec(k - 1) + 18 * (2 ** (k - 1)) ** 2

    def mul_rec(k):
        return 1 if k == 0 else 7 * mul_rec(k - 1)

    for k in (3, 4, 5):
        _rec(items, "strassen_matrix_multiplication",
             f"Strassen's method multiplies two {2 ** k} x {2 ** k} matrices by splitting each into four blocks, using 7 block products and 18 block additions or subtractions, and recursing down to 1 x 1 matrices. How many scalar additions and subtractions are done in total?",
             6 * (7 ** k - 4 ** k), add_rec(k),
             "Each level has 7 sub-problems plus 18 block additions of the half-size.",
             "A block of size n/2 has (n/2)^2 entries.",
             "Solve the recurrence A(n) = 7A(n/2) + 18(n/2)^2 with A(1) = 0.")
    # strings_languages
    for s in ("abab", "aabaa", "abcabc", "banana"):
        a = len({s[i:j] for i in range(len(s) + 1) for j in range(i, len(s) + 1)})
        suffixes = sorted(s[i:] for i in range(len(s)))
        lcp = 0
        for x, y in zip(suffixes, suffixes[1:]):
            c = 0
            while c < min(len(x), len(y)) and x[c] == y[c]:
                c += 1
            lcp += c
        b = len(s) * (len(s) + 1) // 2 - lcp + 1
        _rec(items, "strings_languages",
             f"How many different substrings does the string '{s}' have, counting the empty string once?",
             a, b,
             "A substring is a prefix of a suffix.",
             "Different positions can give the same substring.",
             "List the distinct substrings by length.")
    for A, B in ((["a", "ab", "b"], ["b", "ba", ""]), (["0", "01", "011"], ["1", "11", "0"]), (["x", "xy"], ["y", "yy", "xy", "x"])):
        a = len({u + v for u in A for v in B})
        pairs = [(u, v) for u in A for v in B]
        b = len(set(map(lambda p: p[0] + p[1], pairs)))
        # count by length classes as an independent route
        by = {}
        for u in A:
            for v in B:
                by.setdefault(len(u) + len(v), set()).add(u + v)
        assert sum(len(x) for x in by.values()) == a == b
        _rec(items, "strings_languages",
             f"Let L1 = {A} and L2 = {B} be finite languages of strings (the item '' is the empty string). How many different strings are in the concatenation L1 L2 (every string of L1 followed by every string of L2)?" if "" in B else
             f"Let L1 = {A} and L2 = {B} be finite languages. How many different strings are in the concatenation L1 L2 (every string of L1 followed by every string of L2)?",
             a, sum(len(x) for x in by.values()),
             "Form every concatenation uv with u in L1 and v in L2.",
             "Different pairs can give the same string.",
             "Count the distinct results.")


def generate():
    _SEEN.clear()
    items = []
    _build(items)
    return items


if __name__ == "__main__":
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join(json.dumps(i, sort_keys=True) + "\n" for i in generate()))
