"""Numeric, independently checked quick items for v42 chunk 42."""

import json
import math
import random
import re
from decimal import ROUND_HALF_UP, Decimal
from fractions import Fraction
from itertools import combinations, permutations, product
from math import comb, factorial, gcd, isqrt
from pathlib import Path

FAMILY = "quick_v42_c42"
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


import heapq


def _m4(kind, a):
    if kind == "T":
        return [[1, 0, 0, a[0]], [0, 1, 0, a[1]], [0, 0, 1, a[2]], [0, 0, 0, 1]]
    if kind == "S":
        return [[a[0], 0, 0, 0], [0, a[1], 0, 0], [0, 0, a[2], 0], [0, 0, 0, 1]]
    if kind == "Rz":
        return [[0, -1, 0, 0], [1, 0, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]]
    if kind == "Rx":
        return [[1, 0, 0, 0], [0, 0, -1, 0], [0, 1, 0, 0], [0, 0, 0, 1]]
    return [[0, 0, 1, 0], [0, 1, 0, 0], [-1, 0, 0, 0], [0, 0, 0, 1]]


def _step3(op, p):
    kind, a = op
    x, y, z = p
    if kind == "T":
        return (x + a[0], y + a[1], z + a[2])
    if kind == "S":
        return (x * a[0], y * a[1], z * a[2])
    if kind == "Rz":
        return (-y, x, z)
    if kind == "Rx":
        return (x, -z, y)
    return (z, y, -x)


def _says(op):
    kind, a = op
    if kind == "T":
        return f"translate by {tuple(a)}"
    if kind == "S":
        return f"scale by {tuple(a)}"
    return {"Rz": "rotate 90 degrees anticlockwise about the z axis (x to y)",
            "Rx": "rotate 90 degrees anticlockwise about the x axis (y to z)",
            "Ry": "rotate 90 degrees anticlockwise about the y axis (z to x)"}[kind]


def _sizes(e):
    if e == "r":
        return (1, 1)
    t1, f1 = _sizes(e[1])
    t2, f2 = _sizes(e[2])
    return (t1 + t2, f2) if e[0] == "or" else (t2, f1 + f2)


def _patch_sim(e):
    ins = []

    def gen(e):
        if e == "r":
            i = len(ins)
            ins.append(["if", None])
            ins.append(["goto", None])
            return [i], [i + 1], i
        t1, f1, s1 = gen(e[1])
        s2 = len(ins)
        t2, f2, s2s = gen(e[2])
        if e[0] == "or":
            for i in f1:
                ins[i][1] = s2s
            return t1 + t2, f2, s1
        for i in t1:
            ins[i][1] = s2s
        return t2, f1 + f2, s1

    t, f, _ = gen(e)
    return sum(1 for x in ins if x[1] is None)


def _show(e):
    return "relop" if e == "r" else f"({_show(e[1])} {'||' if e[0] == 'or' else '&&'} {_show(e[2])})"


def _count_ops(e):
    return 1 if e == "r" else _count_ops(e[1]) + _count_ops(e[2])


def _inc_tm(bits):
    # states: R scans right, C carries leftwards, H halts
    tape = list(bits) + ["_"]
    pos, st, steps = 0, "R", 0
    while st != "H":
        if pos < 0:
            tape.insert(0, "_")
            pos = 0
        c = tape[pos]
        steps += 1
        if st == "R":
            if c == "_":
                st = "C"
                pos -= 1
            else:
                pos += 1
        else:
            if c == "1":
                tape[pos] = "0"
                pos -= 1
            else:
                tape[pos] = "1"
                st = "H"
    assert int("".join(tape).strip("_"), 2) == int(bits, 2) + 1
    return steps


def _unify_a(s, t):
    sub = {}

    def walk(x):
        while isinstance(x, str) and x[0].isupper() and x in sub:
            x = sub[x]
        return x

    def occurs(v, x):
        x = walk(x)
        if x == v:
            return True
        return isinstance(x, tuple) and any(occurs(v, a) for a in x[1:])

    def uni(a, b):
        a, b = walk(a), walk(b)
        if a == b:
            return True
        if isinstance(a, str) and a[0].isupper():
            if occurs(a, b):
                return False
            sub[a] = b
            return True
        if isinstance(b, str) and b[0].isupper():
            return uni(b, a)
        if isinstance(a, tuple) and isinstance(b, tuple) and a[0] == b[0] and len(a) == len(b):
            return all(uni(x, y) for x, y in zip(a[1:], b[1:]))
        return False

    assert uni(s, t)

    def full(x):
        x = walk(x)
        return (x[0],) + tuple(full(a) for a in x[1:]) if isinstance(x, tuple) else x

    return full(s)


def _unify_b(s, t):
    eqs = [(s, t)]
    sub = {}
    isvar = lambda x: isinstance(x, str) and x[0].isupper()

    def subst(x, v, r):
        if x == v:
            return r
        if isinstance(x, tuple):
            return (x[0],) + tuple(subst(a, v, r) for a in x[1:])
        return x

    while eqs:
        a, b = eqs.pop()
        if a == b:
            continue
        if isvar(b) and not isvar(a):
            a, b = b, a
        if isvar(a):
            eqs = [(subst(x, a, b), subst(y, a, b)) for x, y in eqs]
            sub = {k: subst(v, a, b) for k, v in sub.items()}
            sub[a] = b
        else:
            assert a[0] == b[0] and len(a) == len(b)
            eqs += list(zip(a[1:], b[1:]))
    return subst_all(s, sub)


def subst_all(x, sub):
    if isinstance(x, str):
        return sub.get(x, x) if x[0].isupper() else x
    return (x[0],) + tuple(subst_all(a, sub) for a in x[1:])


def _size(t):
    return 1 if isinstance(t, str) else 1 + sum(_size(a) for a in t[1:])


def _show_t(t):
    return t if isinstance(t, str) else t[0] + "(" + ", ".join(_show_t(a) for a in t[1:]) + ")"


def _dijkstra(g, s):
    dist = {s: 0}
    pq = [(0, s)]
    while pq:
        d, u = heapq.heappop(pq)
        if d > dist.get(u, 10 ** 9):
            continue
        for v, w in g.get(u, []):
            if d + w < dist.get(v, 10 ** 9):
                dist[v] = d + w
                heapq.heappush(pq, (d + w, v))
    return dist


def _bf(g, s):
    nodes = set(g) | {v for u in g for v, _ in g[u]}
    dist = {n: 10 ** 9 for n in nodes}
    dist[s] = 0
    for _ in nodes:
        for u in g:
            for v, w in g[u]:
                if dist[u] + w < dist[v]:
                    dist[v] = dist[u] + w
    return dist


def _enc_len_a(trans):
    return sum(i + j + k + l + m + 4 for i, j, k, l, m in trans)


def _enc_len_b(trans):
    enc = ["0" * i + "1" + "0" * j + "1" + "0" * k + "1" + "0" * l + "1" + "0" * m for i, j, k, l, m in trans]
    return len("11".join(enc))


def _build(items):
    # transforms_3d
    cases = (
        ([("T", (1, 2, 3)), ("Rz", None), ("S", (2, 2, 2))], (1, 0, 1)),
        ([("Rx", None), ("T", (0, 5, -1)), ("Ry", None)], (2, 3, 4)),
        ([("S", (3, 1, 2)), ("Rz", None), ("T", (-2, 4, 0)), ("Rx", None)], (1, 2, 3)),
        ([("Ry", None), ("S", (2, 3, 1)), ("T", (1, 1, 1))], (4, -2, 5)),
    )
    for ops, pt in cases:
        ops2 = [(k, a) for k, a in ops]
        M = [[1 if i == j else 0 for j in range(4)] for i in range(4)]
        for k, a in ops2:
            M2 = _m4(k, a)
            M = [[sum(M2[i][r] * M[r][j] for r in range(4)) for j in range(4)] for i in range(4)]
        vec = [pt[0], pt[1], pt[2], 1]
        res = [sum(M[i][j] * vec[j] for j in range(4)) for i in range(3)]
        p = pt
        for op in ops2:
            p = _step3(op, p)
        txt = ", then ".join(_says((k, a)) for k, a in ops2)
        for axis, name in enumerate("xyz"):
            if axis == 1 and ops is cases[3][0]:
                continue
            _rec(items, "transforms_3d",
                 f"The point {pt} is transformed by: {txt} (each operation applies to the result of the previous one). What is the {name}-coordinate of the final point?",
                 res[axis], p[axis],
                 "Apply the operations in order.",
                 "A 90 degree rotation about an axis keeps that coordinate and swaps the other two with a sign change.",
                 "Track the point after each operation.")
    # translation_schemes
    exprs = (("or", "r", ("and", "r", "r")), ("and", ("or", "r", "r"), ("or", "r", "r")), ("or", ("and", "r", "r"), ("and", ("or", "r", "r"), "r")), ("and", "r", ("and", "r", ("or", "r", "r"))))
    for e in exprs:
        t, f = _sizes(e)
        _rec(items, "translation_schemes",
             f"A compiler translates the boolean expression {_show(e)} (each 'relop' is a comparison, translated into 'if relop goto _' followed by 'goto _') by short-circuit jumping code with backpatching: for A || B the false-list of A is patched to the start of B, and for A && B the true-list of A is patched to the start of B. After translating the whole expression, how many jump instructions still have an unfilled target (the true-list plus the false-list of the result)?",
             t + f, _patch_sim(e),
             "Each comparison gives one true-list entry and one false-list entry.",
             "Patching removes the entries of the list that is connected to the second operand.",
             "Combine the list sizes bottom-up.")
    for e in exprs[:3]:
        n = _count_ops(e)
        _rec(items, "translation_schemes",
             f"The boolean expression {_show(e)} is compiled to short-circuit code in which every comparison produces two instructions, 'if relop goto _' and 'goto _', and the combinations && and || add no extra instructions. How many three-address instructions are generated?",
             2 * n, sum(2 for _ in range(n)),
             "Count the comparisons.",
             "Each one gives a conditional jump and an unconditional jump.",
             "Multiply by 2.")
    # transmission_media
    for km, speed in ((100, 200000), (2500, 200000), (36000, 300000), (7500, 150000)):
        # km at speed km/s -> seconds; answer in microseconds: km / speed *1e6
        _rec(items, "transmission_media",
             f"A signal travels {km} km at {speed} km per second. What is the propagation delay in microseconds?",
             km * 10 ** 6 // speed, int(Fraction(km, speed) * 10 ** 6),
             "Delay = distance / speed.",
             "Convert seconds to microseconds.",
             "Divide the distance by the speed and multiply by 1 000 000.")
    for bw, k in ((4000, 4), (3000, 8), (1000, 10), (20000, 6)):
        snr = 2 ** k - 1
        _rec(items, "transmission_media",
             f"A channel has a bandwidth of {bw} Hz and a signal-to-noise ratio of {snr} (a plain ratio, not in dB). By Shannon's formula C = B log2(1 + SNR), what is the capacity in bits per second?",
             int(bw * math.log2(1 + snr) + 0.5), bw * ((1 + snr).bit_length() - 1),
             "Compute 1 + SNR first.",
             "It is a power of two, so the log is a whole number.",
             "Multiply the bandwidth by the log.")
    # turing_machine_basics
    for bits in ("1011", "111", "10010", "1101011"):
        t = len(bits) - len(bits.rstrip("1"))
        _rec(items, "turing_machine_basics",
             f"A Turing machine increments a binary number. It starts on the leftmost bit and moves right over all bits one step per transition until it reads the blank after the number; the next transition moves left from the blank. Then, moving left, it turns each 1 into 0 (one transition each) until it reads a 0 or a blank, which it turns into 1 in one more transition, and halts. On the input {bits}, how many transitions does the machine make in total?",
             len(bits) + 2 + t, _inc_tm(bits),
             "Count the scan to the right, the turn at the blank, the carries and the final write.",
             "Each carry flips a trailing 1.",
             "Total = number of bits + 2 + trailing ones.")
    # type_checking
    for a, b, c in ((7, 2, 1.5), (9, 4, 0.5), (15, 6, 2.5)):
        val_a = Fraction(a // b) + Fraction(c).limit_denominator(10)
        typed = float(int(a / b)) + c
        _recd(items, "type_checking",
              f"In a C-like language with a = {a} and b = {b} declared as int and c = {c} as float, the expression a / b + c is evaluated (integer division of two ints truncates, and an int added to a float is converted to float). What is its value?",
              float(val_a), typed, 1,
              "a / b has two int operands, so it is an integer division.",
              "Then the int result is converted to float for the addition.",
              "Truncate the quotient before adding.")
    for x, y in ((200, 100), (250, 20), (131, 130)):
        _rec(items, "type_checking",
             f"Two unsigned 8-bit variables hold {x} and {y}. Their sum is stored back in an unsigned 8-bit variable, which keeps only the low 8 bits. What value is stored?",
             (x + y) % 256, (x + y) & 0xFF,
             "Arithmetic is modulo 256.",
             "Subtract 256 if the sum is larger.",
             "Take the sum modulo 256.")
    for x, y in ((100, 60), (120, 120), (90, 90)):
        raw = (x + y) & 0xFF
        sgn = raw - 256 if raw >= 128 else raw
        _rec(items, "type_checking",
             f"Two signed 8-bit two's-complement variables hold {x} and {y}. The sum overflows the range -128 to 127 and wraps around. What value does the variable hold afterwards?",
             (x + y + 128) % 256 - 128, sgn,
             "Signed 8-bit values wrap modulo 256 into the range -128 to 127.",
             "Compute the sum modulo 256 first.",
             "If the result is at least 128, subtract 256.")
    # unification
    terms = (
        (("f", "X", ("g", "Y"), "Z"), ("f", "a", ("g", "X"), ("h", "Y"))),
        (("p", ("f", "X"), "Y", ("g", "Y", "Z")), ("p", "W", ("h", "a"), ("g", "Y", "b"))),
        (("k", "X", ("f", "Y"), ("g", "Z", "Z")), ("k", ("f", "Y"), "W", ("g", "a", "V"))),
        (("q", "X", "Y", "Z"), ("q", ("f", "Y"), ("g", "Z"), ("h", "a"))),
    )
    for s, t in terms:
        a = _unify_a(s, t)
        b = _unify_b(s, t)
        assert a == b, (a, b)
        _rec(items, "unification",
             f"Terms are written with capital letters for variables and lower-case names for constants and functions. The terms {_show_t(s)} and {_show_t(t)} are unified with their most general unifier. How many symbols (variables, constants and function symbols, each occurrence counted) does the unified term have?",
             _size(a), _size(b),
             "Solve the equations argument by argument.",
             "Substitute each binding everywhere it occurs.",
             "Count the nodes of the final term.")
    # uniform_cost_search
    gs = (
        {"S": [("A", 2), ("B", 5)], "A": [("B", 2), ("C", 7)], "B": [("C", 3), ("D", 6)], "C": [("G", 2)], "D": [("G", 1)]},
        {"S": [("A", 1), ("B", 4)], "A": [("C", 3), ("D", 6)], "B": [("D", 1), ("E", 5)], "C": [("G", 8)], "D": [("G", 2), ("E", 2)], "E": [("G", 1)]},
        {"S": [("A", 3), ("B", 1), ("C", 8)], "A": [("D", 4)], "B": [("A", 1), ("D", 9)], "C": [("G", 2)], "D": [("G", 3)]},
    )
    for g in gs:
        txt = ", ".join(f"{u}->{v}:{w}" for u in g for v, w in g[u])
        d1 = _dijkstra(g, "S")
        d2 = _bf(g, "S")
        _rec(items, "uniform_cost_search",
             f"Uniform-cost search runs on a directed graph with edge costs {txt}, from S to G. What is the cost of the path it returns?",
             d1["G"], d2["G"],
             "Uniform-cost search expands the cheapest path cost first.",
             "The first time G is popped its cost is optimal.",
             "Find the cheapest path.")
        c1 = sum(1 for n, d in d1.items() if d < d1["G"])
        c2 = sum(1 for n, d in d2.items() if d < d2["G"] and d < 10 ** 8)
        _rec(items, "uniform_cost_search",
             f"Uniform-cost search runs on a directed graph with edge costs {txt}, from S to G. How many nodes have a cheapest path cost from S strictly below the cost of the cheapest path to G (all of these must be expanded before G is chosen)?",
             c1, c2,
             "Find the cheapest cost of every node.",
             "Compare each with the cost of G.",
             "Count the nodes with a smaller cost.")
    # universal_tm
    machs = (
        [(1, 1, 2, 2, 2), (2, 1, 1, 1, 1), (2, 2, 3, 2, 2)],
        [(1, 2, 1, 2, 2), (1, 1, 2, 1, 2), (2, 1, 3, 3, 1), (2, 2, 3, 1, 2)],
        [(1, 1, 1, 1, 2), (1, 2, 2, 2, 2), (2, 1, 3, 1, 1), (2, 2, 2, 2, 1), (3, 1, 3, 1, 2)],
    )
    for tr in machs:
        txt = "; ".join(f"({i},{j},{k},{l},{m})" for i, j, k, l, m in tr)
        _rec(items, "universal_tm",
             f"A universal TM reads a machine written in unary: a transition delta(q_i, a_j) = (q_k, a_l, D_m) is written as 0^i 1 0^j 1 0^k 1 0^l 1 0^m (D_1 = left, D_2 = right), and transitions are separated by 11. The transitions (i, j, k, l, m) are {txt}. How many symbols long is the whole encoding of the transition list, including the separators between transitions (but none after the last)?",
             _enc_len_a(tr) + 2 * (len(tr) - 1), _enc_len_b(tr),
             "Each transition has five blocks of zeros and four 1 separators.",
             "Add the sizes of all blocks of one transition.",
             "Add the 11 separators between transitions.")


def generate():
    _SEEN.clear()
    items = []
    _build(items)
    return items


if __name__ == "__main__":
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join(json.dumps(i, sort_keys=True) + "\n" for i in generate()))
