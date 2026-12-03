"""Numeric, independently checked quick items for v42 chunk 37."""

import json
import math
import random
import re
from decimal import ROUND_HALF_UP, Decimal
from fractions import Fraction
from itertools import combinations, permutations, product
from math import comb, factorial, gcd, isqrt
from pathlib import Path

FAMILY = "quick_v42_c37"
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


from collections import Counter


def _rd(tokens):
    pos = [0]
    count = [0]

    def peek():
        return tokens[pos[0]] if pos[0] < len(tokens) else None

    def E():
        T()
        count[0] += 1          # E -> T
        while peek() == "+":
            pos[0] += 1
            T()
            count[0] += 1      # E -> E + T

    def T():
        F()
        count[0] += 1          # T -> F
        while peek() == "*":
            pos[0] += 1
            F()
            count[0] += 1      # T -> T * F

    def F():
        if peek() == "id":
            pos[0] += 1
        else:
            pos[0] += 1
            E()
            pos[0] += 1
        count[0] += 1          # F -> id | ( E )

    E()
    # the first "E -> T" is a real reduction, but loop reductions replace E with E + T; no extra count needed
    return len(tokens) + count[0]


def _sr(tokens):
    stack, i, acts = [], 0, 0
    while True:
        nxt = tokens[i] if i < len(tokens) else "$"
        if stack and stack[-1] == "id":
            stack[-1:] = ["F"]
            acts += 1
        elif len(stack) >= 3 and stack[-3] == "(" and stack[-2] == "E" and stack[-1] == ")":
            stack[-3:] = ["F"]
            acts += 1
        elif len(stack) >= 3 and stack[-3:] == ["T", "*", "F"]:
            stack[-3:] = ["T"]
            acts += 1
        elif stack and stack[-1] == "F" and not (len(stack) >= 2 and stack[-2] == "*"):
            stack[-1:] = ["T"]
            acts += 1
        elif len(stack) >= 3 and stack[-3:] == ["E", "+", "T"] and nxt != "*":
            stack[-3:] = ["E"]
            acts += 1
        elif stack and stack[-1] == "T" and nxt != "*" and not (len(stack) >= 2 and stack[-2] == "*") and (len(stack) == 1 or stack[-2] == "("):
            stack[-1:] = ["E"]
            acts += 1
        elif nxt != "$":
            stack.append(nxt)
            i += 1
            acts += 1
        else:
            break
    assert stack == ["E"], stack
    return acts


def _sw_dp(a, b, m=2, mm=-1, g=-1):
    H = [[0] * (len(b) + 1) for _ in range(len(a) + 1)]
    best = 0
    for i in range(1, len(a) + 1):
        for j in range(1, len(b) + 1):
            s = m if a[i - 1] == b[j - 1] else mm
            H[i][j] = max(0, H[i - 1][j - 1] + s, H[i - 1][j] + g, H[i][j - 1] + g)
            best = max(best, H[i][j])
    return best


def _nw(a, b, m, mm, g):
    from functools import lru_cache

    @lru_cache(None)
    def f(i, j):
        if i == 0:
            return j * g
        if j == 0:
            return i * g
        return max(f(i - 1, j - 1) + (m if a[i - 1] == b[j - 1] else mm), f(i - 1, j) + g, f(i, j - 1) + g)

    return f(len(a), len(b))


def _sw_brute(a, b, m=2, mm=-1, g=-1):
    best = 0
    for i in range(len(a) + 1):
        for j in range(i, len(a) + 1):
            for k in range(len(b) + 1):
                for l in range(k, len(b) + 1):
                    best = max(best, _nw(a[i:j], b[k:l], m, mm, g))
    return best


def _inv_merge(a):
    def go(x):
        if len(x) <= 1:
            return x, 0
        l, cl = go(x[:len(x) // 2])
        r, cr = go(x[len(x) // 2:])
        out, c, i, j = [], cl + cr, 0, 0
        while i < len(l) and j < len(r):
            if l[i] <= r[j]:
                out.append(l[i])
                i += 1
            else:
                out.append(r[j])
                c += len(l) - i
                j += 1
        return out + l[i:] + r[j:], c

    return go(list(a))[1]


def _bubble_swaps(a):
    a = list(a)
    n = len(a)
    sw = 0
    for _ in range(n):
        for j in range(n - 1):
            if a[j] > a[j + 1]:
                a[j], a[j + 1] = a[j + 1], a[j]
                sw += 1
    return sw


def _depth_ms(n):
    if n <= 1:
        return 1
    return 1 + max(_depth_ms(n // 2), _depth_ms(n - n // 2))


def _probes(n):
    worst = 0
    for target in range(n):
        lo, hi, c = 0, n - 1, 0
        while lo <= hi:
            mid = (lo + hi) // 2
            c += 1
            if mid == target:
                break
            if mid < target:
                lo = mid + 1
            else:
                hi = mid - 1
        worst = max(worst, c)
    return worst


def _qs_depth_worst(n):
    a = list(range(n))
    depth = [0]

    def qs(x, d):
        if len(x) <= 1:
            depth[0] = max(depth[0], d)
            return
        p = x[0]
        qs([v for v in x[1:] if v < p], d + 1)
        qs([v for v in x[1:] if v >= p], d + 1)

    qs(a, 1)
    return depth[0]


def _tseitin_a(t):
    ops = {"and": 3, "or": 3, "not": 2}

    def go(n):
        if isinstance(n, str):
            return 0
        return ops[n[0]] + sum(go(c) for c in n[1:])

    return go(t) + 1


def _tseitin_b(t):
    clauses = []
    cnt = [0]

    def enc(n):
        if isinstance(n, str):
            return n
        cnt[0] += 1
        g = f"g{cnt[0]}"
        cs = [enc(c) for c in n[1:]]
        if n[0] == "and":
            clauses.extend([(f"-{g}", cs[0]), (f"-{g}", cs[1]), (g, f"-{cs[0]}", f"-{cs[1]}")])
        elif n[0] == "or":
            clauses.extend([(f"-{g}", cs[0], cs[1]), (g, f"-{cs[0]}"), (g, f"-{cs[1]}")])
        else:
            clauses.extend([(f"-{g}", f"-{cs[0]}"), (g, cs[0])])
        return g

    root = enc(t)
    clauses.append((root,))
    return len(clauses)


def _show(t):
    if isinstance(t, str):
        return t
    if t[0] == "not":
        return f"not {_show(t[1])}"
    return f"({_show(t[1])} {t[0]} {_show(t[2])})"


def _build(items):
    # shell_commands_utilities
    files = (
        ["apple", "pear", "apple", "fig", "pear", "apple", "kiwi"],
        ["b", "a", "c", "a", "b", "d", "e", "e", "e"],
        ["x1", "x2", "x1", "x3", "x2", "x4"],
    )
    for fl in files:
        txt = "\\n".join(fl)
        _rec(items, "shell_commands_utilities",
             f"A file data.txt holds these {len(fl)} lines, one per line: {', '.join(fl)}. What number does the command sort data.txt | uniq | wc -l print?",
             len(set(fl)), len([k for k, _ in __import__('itertools').groupby(sorted(fl))]),
             "sort puts equal lines next to each other, and uniq drops adjacent repeats.",
             "wc -l counts the lines left.",
             "Count the distinct lines.")
    for fl in files:
        top = Counter(fl).most_common(1)[0]
        _rec(items, "shell_commands_utilities",
             f"A file data.txt holds these lines: {', '.join(fl)}. The command sort data.txt | uniq -c | sort -nr | head -1 prints the most frequent line with its count. What is that count?",
             top[1], max(fl.count(x) for x in set(fl)),
             "uniq -c prefixes every distinct line with its number of occurrences.",
             "sort -nr puts the largest count first.",
             "Find the highest number of repeats.")
    for fl, a, b in ((files[0], 2, 4), (files[1], 3, 7), (files[2], 1, 5)):
        _rec(items, "shell_commands_utilities",
             f"A file data.txt has these lines: {', '.join(fl)}. How many lines does the command head -n {b} data.txt | tail -n {b - a + 1} print?",
             min(b - a + 1, min(b, len(fl))), len(fl[a - 1:b]),
             "head -n k keeps the first k lines and tail -n m keeps the last m of what it receives.",
             "head passes at most as many lines as the file holds.",
             "Take the smaller of m and the lines head produced.")
    # shift_reduce
    exprs = (
        ["id", "+", "id", "*", "id"],
        ["(", "id", "+", "id", ")", "*", "id"],
        ["id", "*", "id", "*", "id", "+", "id"],
        ["id", "+", "(", "id", "*", "id", "+", "id", ")"],
    )
    for ex in exprs:
        _rec(items, "shift_reduce",
             f"A shift-reduce parser for the grammar E -> E + T | T, T -> T * F | F, F -> ( E ) | id parses the tokens {' '.join(ex)}. Counting each shift and each reduce as one action (the parser accepts when E is on the stack and the input is empty), how many actions does it perform?",
             _rd(ex), _sr(ex),
             "Every token is shifted once.",
             "Every production used in the rightmost derivation is one reduce.",
             "Add the tokens to the number of reductions.")
    # single_cycle_datapath
    delays = ({"imem": 200, "reg": 100, "alu": 200, "dmem": 200, "regw": 100}, {"imem": 250, "reg": 150, "alu": 300, "dmem": 350, "regw": 150}, {"imem": 100, "reg": 50, "alu": 120, "dmem": 160, "regw": 50})
    for d in delays:
        paths = {
            "lw": ["imem", "reg", "alu", "dmem", "regw"],
            "sw": ["imem", "reg", "alu", "dmem"],
            "R": ["imem", "reg", "alu", "regw"],
            "beq": ["imem", "reg", "alu"],
        }
        key = d["imem"] + d["reg"] + d["alu"] + d["dmem"] + d["regw"]
        chk = max(sum(d[s] for s in p) for p in paths.values())
        _rec(items, "single_cycle_datapath",
             f"In a single-cycle MIPS datapath the delays in ps are instruction memory {d['imem']}, register read {d['reg']}, ALU {d['alu']}, data memory {d['dmem']}, register write {d['regw']} (all other delays are zero). A load word uses all five stages, a store uses the first four, an R-type uses the instruction memory, register read, ALU and register write, and a branch uses the first three. What clock period in ps does the datapath need?",
             key, chk,
             "The clock must fit the slowest instruction.",
             "The load word uses every stage.",
             "Add the five delays.")
    for d, N in ((delays[0], 1000), (delays[1], 500), (delays[2], 2000)):
        per = d["imem"] + d["reg"] + d["alu"] + d["dmem"] + d["regw"]
        _rec(items, "single_cycle_datapath",
             f"A single-cycle processor has a clock period of {per} ps. How many nanoseconds does it take to run {N} instructions, one per cycle?",
             per * N // 1000, sum(per for _ in range(N)) // 1000,
             "Every instruction takes one clock period.",
             "Multiply the period by the number of instructions.",
             "Divide the picoseconds by 1000 for nanoseconds.")
    # smith_waterman
    for a, b in (("ACGT", "AGT"), ("GATTA", "GCTA"), ("TGCA", "TCGA"), ("AAGC", "CAGG")):
        _rec(items, "smith_waterman",
             f"Smith-Waterman local alignment of {a} and {b} uses +2 for a match, -1 for a mismatch and -1 per gap symbol (linear gap). What is the best local alignment score?",
             _sw_dp(a, b), _sw_brute(a, b),
             "Fill the matrix, never letting a cell go below 0.",
             "The score is the largest cell.",
             "Take the maximum entry of the matrix.")
    # smt_solvers
    for n, m in ((8, 3), (10, 4), (12, 5)):
        cnt = sum(1 for x in range(0, n + 1) for y in range(0, n + 1) if x + y <= n and x - y >= -m and y <= n - 1)
        # closed form: count of (x, y) integers, x,y >= 0, x + y <= n, y - x <= m, y <= n - 1
        ys = 0
        for y in range(0, n):
            lo = max(0, y - m)
            hi = n - y
            ys += max(0, hi - lo + 1)
        _rec(items, "smt_solvers",
             f"An SMT query over integers x and y asks for solutions of x >= 0, y >= 0, x + y <= {n}, y - x <= {m} and y <= {n - 1}. How many integer pairs (x, y) satisfy all the constraints?",
             ys, cnt,
             "Fix y and count the allowed values of x.",
             "x lies between max(0, y - m) and n - y.",
             "Sum the counts over y.")
    ts = (("and", ("or", "a", "b"), ("not", "c")), ("or", ("and", "a", "b"), ("and", ("not", "a"), "c")), ("and", ("and", "a", ("or", "b", "c")), ("or", ("not", "b"), "d")))
    for t in ts:
        _rec(items, "smt_solvers",
             f"A solver turns the formula {_show(t)} into CNF by the Tseitin encoding: every and/or/not node gets a fresh variable, an and or or node adds 3 clauses defining it, a not node adds 2 clauses, and one final unit clause asserts the variable of the root. How many clauses does the encoding have?",
             _tseitin_a(t), _tseitin_b(t),
             "Count the operator nodes of each type.",
             "Each and/or node adds 3 clauses; each not node adds 2.",
             "Add 1 for the root's unit clause.")
    # socket_programming
    for tot, buf in ((1000, 128), (4096, 512), (250, 64), (1, 8)):
        calls, left = 0, tot
        while left > 0:
            left -= min(buf, left)
            calls += 1
        _rec(items, "socket_programming",
             f"A TCP client sends {tot} bytes in one go and the receiver reads with recv() into a buffer of {buf} bytes, which returns as many bytes as are available up to the buffer size and the data is all available. How many recv() calls that return data are needed to read all the bytes?",
             math.ceil(tot / buf), calls,
             "Each call reads at most the buffer size.",
             "The last call may read fewer bytes.",
             "Divide the bytes by the buffer size and round up.")
    for sizes, buf in (([100, 600, 300], 500), ([50, 700, 20, 1000], 256), ([10, 20, 30], 25)):
        _rec(items, "socket_programming",
             f"A UDP sender sends datagrams of {sizes} bytes. The receiver calls recvfrom() once per datagram with a buffer of {buf} bytes, and any bytes beyond the buffer are discarded. How many bytes in total does the application receive?",
             sum(min(s, buf) for s in sizes), sum(s - max(0, s - buf) for s in sizes),
             "One recvfrom() returns one datagram, cut at the buffer size.",
             "A datagram larger than the buffer loses its tail.",
             "Add the smaller of each size and the buffer.")
    # sort_properties
    for a in ([3, 1, 2, 5, 4], [9, 7, 5, 3, 1, 8], [2, 8, 4, 6, 1, 7, 3]):
        brute = sum(1 for i in range(len(a)) for j in range(i + 1, len(a)) if a[i] > a[j])
        _rec(items, "sort_properties",
             f"How many inversions (pairs of positions i < j with a[i] > a[j]) does the array {a} have?",
             _inv_merge(a), brute,
             "Count the pairs that are out of order.",
             "Compare each element with the ones after it.",
             "Add the counts over all positions.")
    for a in ([3, 1, 2, 5, 4], [9, 7, 5, 3, 1, 8], [2, 8, 4, 6, 1, 7, 3]):
        brute = sum(1 for i in range(len(a)) for j in range(i + 1, len(a)) if a[i] > a[j])
        _rec(items, "sort_properties",
             f"Bubble sort repeatedly swaps adjacent elements that are out of order until the array is sorted. How many swaps does it make on {a}?",
             brute, _bubble_swaps(a),
             "Each adjacent swap fixes exactly one out-of-order pair.",
             "The swaps equal the number of inversions.",
             "Count the pairs i < j with a[i] > a[j].")
    # space_complexity
    for n in (5, 16, 100, 1000):
        _rec(items, "space_complexity",
             f"Merge sort on {n} elements splits an array into halves (the left half gets floor(n/2) elements) until pieces have 1 element. Counting a call on a 1-element piece, what is the maximum number of nested calls on the stack, which sets the stack space?",
             _depth_ms(n), 1 + math.ceil(math.log2(n)),
             "The stack depth follows the longest chain of nested calls.",
             "The larger half has ceil(n/2) elements.",
             "The depth is 1 + ceil(log2 n).")
    for n in (7, 100, 1000, 500):
        _rec(items, "space_complexity",
             f"An iterative binary search runs on a sorted array of {n} distinct elements, using constant extra space. In the worst case, how many array positions are probed (each probe checks the middle of the remaining range, with mid = floor((lo + hi) / 2))?",
             math.floor(math.log2(n)) + 1, _probes(n),
             "Each probe halves the range.",
             "The worst case ends when the range is empty or one element.",
             "The probes equal floor(log2 n) + 1.")
    for n in (5, 12, 30):
        _rec(items, "space_complexity",
             f"Quicksort always picks the first element as pivot and recurses on the two parts. On an already sorted array of {n} distinct elements, counting a call on a 1-element piece, what is the greatest number of nested calls on the stack?",
             n, _qs_depth_worst(n),
             "On sorted input the first pivot is the smallest element.",
             "One part is empty and the other has one fewer element.",
             "The depth grows by one for each element.")


def generate():
    _SEEN.clear()
    items = []
    _build(items)
    return items


if __name__ == "__main__":
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join(json.dumps(i, sort_keys=True) + "\n" for i in generate()))
