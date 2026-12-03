"""Numeric, independently checked quick items for v42 chunk 16."""

import json
from itertools import combinations, permutations, product
from math import comb, factorial, gcd, isqrt
from pathlib import Path

FAMILY = "quick_v42_c16"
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


from functools import reduce


def _stuff_loop(bits):
    out, ones = [], 0
    for b in bits:
        out.append(b)
        ones = ones + 1 if b == "1" else 0
        if ones == 5:
            out.append("0")
            ones = 0
    return len(out)


def _stuff_runs(bits):
    runs = [r for r in bits.split("0")]
    return len(bits) + sum(len(r) // 5 for r in runs)


def _heap_swaps_iter(a):
    a = list(a)
    n, swaps = len(a), 0
    for s in range(n // 2 - 1, -1, -1):
        i = s
        while True:
            big, l, r = i, 2 * i + 1, 2 * i + 2
            if l < n and a[l] > a[big]:
                big = l
            if r < n and a[r] > a[big]:
                big = r
            if big == i:
                break
            a[i], a[big] = a[big], a[i]
            swaps += 1
            i = big
    return swaps, a


def _heap_swaps_rec(a):
    a = list(a)
    box = [0]

    def sift(i):
        n = len(a)
        kids = [k for k in (2 * i + 1, 2 * i + 2) if k < n]
        if not kids:
            return
        k = max(kids, key=lambda j: a[j])
        if a[k] > a[i]:
            a[i], a[k] = a[k], a[i]
            box[0] += 1
            sift(k)

    for s in reversed(range(len(a) // 2)):
        sift(s)
    return box[0], a


def _hidden_geo(pos, R):
    n, cnt = len(pos), 0
    for a, c in combinations(range(n), 2):
        if abs(pos[a] - pos[c]) > R and any(
                abs(pos[a] - pos[b]) <= R and abs(pos[c] - pos[b]) <= R for b in range(n) if b not in (a, c)):
            cnt += 1
    return cnt


def _hidden_graph(pos, R):
    n = len(pos)
    adj = [[abs(pos[i] - pos[j]) <= R for j in range(n)] for i in range(n)]
    pairs = set()
    for b in range(n):
        nb = [i for i in range(n) if i != b and adj[b][i]]
        for a, c in combinations(nb, 2):
            if not adj[a][c]:
                pairs.add((a, c))
    return len(pairs)


def _fold_rec(fn, acc, xs, right):
    if not xs:
        return acc
    if right:
        return fn(xs[0], _fold_rec(fn, acc, xs[1:], True))
    return _fold_rec(fn, fn(acc, xs[0]), xs[1:], False)


def _build(items):
    # hash_security_properties
    for n in (40, 56, 96):
        _rec(items, "hash_security_properties",
             f"A hash function has an n = {n} bit output. A generic birthday attack finds a collision after about 2^(n/2) hash evaluations. What is log2 of that number of evaluations?",
             n // 2, isqrt(2 ** n).bit_length() - 1,
             f"Collision work is 2^(n/2) = 2^{n // 2}.",
             "Birthday collisions need about the square root of the output space.",
             "Take the square root of 2^n and read off the exponent.")
    for n in (5, 8, 11):
        _rec(items, "hash_security_properties",
             f"An n = {n} bit hash has {2 ** n} possible outputs. What is the smallest number of distinct messages that guarantees two of them have the same hash, by the pigeonhole principle?",
             2 ** n + 1, len(range(2 ** n)) + 1,
             f"With {2 ** n} outputs, {2 ** n + 1} messages force a repeat.",
             "A guarantee needs more messages than outputs.",
             "Count the outputs and add one.")
    # hashes_macs_signatures
    for n in (5, 9, 14):
        _rec(items, "hashes_macs_signatures",
             f"{n} parties each want to authenticate messages to every other party using a distinct symmetric MAC key per pair. How many keys are needed in total?",
             n * (n - 1) // 2, len(list(combinations(range(n), 2))),
             f"There is one key per unordered pair: {n}*{n - 1}/2.",
             "A key is shared by exactly two parties.",
             "Count unordered pairs of parties.")
    for n in (6, 10, 20):
        _rec(items, "hashes_macs_signatures",
             f"With public-key signatures, each of {n} parties needs one signing key pair. How many private keys exist in total, and how many extra keys does pairwise MAC need compared with that? Give only the number of pairwise MAC keys minus {n}.",
             n * (n - 1) // 2 - n, sum(1 for _ in combinations(range(n), 2)) - n,
             f"Pairwise MAC needs {n * (n - 1) // 2} keys; signatures need {n} private keys; the difference is {n * (n - 1) // 2 - n}.",
             "Pairwise MAC grows quadratically.",
             "Compute the pair count, then subtract the number of parties.")
    # hdlc_framing
    for bits in ("0111111011111001", "1111111111110111110", "01111101111111111"):
        _rec(items, "hdlc_framing",
             f"HDLC bit stuffing inserts a 0 after every five consecutive 1s in the data. How many bits long is the frame data {bits} after stuffing (flags excluded)?",
             _stuff_loop(bits), _stuff_runs(bits),
             f"Scan left to right, inserting a 0 after each run of five 1s, restarting the count after each insert.",
             "After an inserted 0, the count of consecutive ones restarts.",
             "Mark each point where five 1s in a row have just occurred.")
    for bits in ("11111", "1111111111", "111110111110"):
        _rec(items, "hdlc_framing",
             f"Data bits {bits} are sent in an HDLC frame with bit stuffing (a 0 is inserted after five consecutive 1s). How many 0 bits are inserted?",
             _stuff_loop(bits) - len(bits), _stuff_runs(bits) - len(bits),
             "Each completed group of five consecutive 1s adds one 0.",
             "Stuffing happens even when the five 1s are the final bits of the data.",
             "Count completed groups of five 1s, restarting after each insert.")
    # heap_sort
    for arr in ((3, 9, 2, 1, 4, 5), (4, 1, 3, 2, 16, 9, 10, 14, 8, 7), (5, 3, 17, 10, 84, 19, 6, 22, 9)):
        sw, h = _heap_swaps_iter(arr)
        sw2, h2 = _heap_swaps_rec(arr)
        assert h == h2
        _rec(items, "heap_sort",
             f"Build a max-heap in place from the array {list(arr)} using bottom-up heapify (sift down from the last parent to the root, swapping with the larger child). How many swaps are performed in total?",
             sw, sw2,
             f"Sifting down each parent in turn gives the heap {h} with {sw} swaps.",
             "Start at index n/2 - 1 and move toward the root.",
             "At each step, swap with the larger child only while it exceeds the node.")
    # hidden_terminal_rts_cts
    for pos, R in (((0, 4, 8), 5), ((0, 3, 6, 9, 12), 4), ((0, 2, 5, 9, 14, 20), 6)):
        _rec(items, "hidden_terminal_rts_cts",
             f"Wireless stations sit on a line at positions {list(pos)} and each hears only stations within distance {R}. How many pairs of stations are hidden terminals, meaning out of each other's range but both in range of some third station?",
             _hidden_geo(pos, R), _hidden_graph(pos, R),
             "List each out-of-range pair and look for a station that hears both.",
             "Hidden terminals need a common neighbour.",
             "Test every pair that cannot hear each other.")
    # higher_order_functions
    for xs in ((1, 2, 3, 4, 5), (2, 7, 4, 9), (10, 3, 8, 6, 1)):
        v = reduce(lambda a, x: a - x, xs, 0)
        _rec(items, "higher_order_functions",
             f"What does foldl (\\acc x -> acc - x) 0 {list(xs)} evaluate to? foldl combines from the left starting at 0.",
             v, _fold_rec(lambda a, x: a - x, 0, list(xs), False),
             "Subtract each element from the running total in order.",
             "foldl keeps an accumulator that moves left to right.",
             "Start at 0 and subtract the elements one at a time.")
    for xs in ((1, 2, 3, 4), (5, 2, 8), (6, 1, 4, 2, 3)):
        v = reduce(lambda acc, x: x - acc, reversed(xs), 0)
        _rec(items, "higher_order_functions",
             f"What does foldr (\\x acc -> x - acc) 0 {list(xs)} evaluate to? foldr combines from the right, starting with 0 after the last element.",
             v, _fold_rec(lambda x, acc: x - acc, 0, list(xs), True),
             "Work from the last element inwards, each time computing x minus the result so far.",
             "The innermost application uses the last element and 0.",
             "Evaluate x_n - 0, then x_(n-1) minus that, and so on.")
    # hoare_logic
    for a, b, c in ((2, 3, 11), (3, -4, 20), (5, 1, 33)):
        # {P} x := a*x + b {x > c}; wp is a*x + b > c; smallest integer x
        v = (c - b) // a + 1
        _rec(items, "hoare_logic",
             f"For the assignment x := {a}*x + ({b}) with postcondition x > {c}, the weakest precondition is {a}*x + ({b}) > {c}. What is the smallest integer x satisfying this precondition?",
             v, next(x for x in range(-200, 200) if a * x + b > c),
             f"Solve {a}x > {c - b}, so x > {(c - b) / a}; the smallest integer is {v}.",
             "Substitute the assignment into the postcondition.",
             "Solve the inequality for x and take the next integer.")
    for a, b, c in ((2, 1, 15), (4, 3, 31), (3, 2, 17)):
        v = (c - b) // a
        _rec(items, "hoare_logic",
             f"For x := {a}*x + {b} with postcondition x <= {c}, what is the largest integer x that satisfies the weakest precondition?",
             v, max(x for x in range(-200, 200) if a * x + b <= c),
             f"The weakest precondition is {a}x + {b} <= {c}, so x <= {(c - b) / a}; the largest integer is {v}.",
             "Replace x in the postcondition by the right-hand side.",
             "Solve the inequality and take the floor.")
    # homogeneous_coordinates
    def mm(A, B):
        return [[sum(A[i][k] * B[k][j] for k in range(3)) for j in range(3)] for i in range(3)]

    for tx, ty, s, px, py in ((3, 2, 2, 4, 1), (-1, 5, 3, 2, 2), (4, -2, 5, 1, 3)):
        T = [[1, 0, tx], [0, 1, ty], [0, 0, 1]]
        S = [[s, 0, 0], [0, s, 0], [0, 0, 1]]
        M = mm(S, T)  # translate first, then scale
        x = M[0][0] * px + M[0][1] * py + M[0][2]
        _rec(items, "homogeneous_coordinates",
             f"A 2D point ({px}, {py}) in homogeneous coordinates is first translated by ({tx}, {ty}) and then uniformly scaled by {s} about the origin. What is the x coordinate of the result?",
             x, s * (px + tx),
             f"Translation gives x = {px + tx}; scaling multiplies by {s}.",
             "Apply the translation before the scale.",
             "Compose the 3x3 matrices in the order they are applied.")
    for px, py, w in ((6, 9, 3), (10, 4, 2), (14, 21, 7)):
        _rec(items, "homogeneous_coordinates",
             f"The homogeneous point ({px}, {py}, {w}) represents a 2D Cartesian point. What is x + y of that point?",
             (px + py) // w, px // w + py // w,
             f"Divide by w: ({px // w}, {py // w}).",
             "Divide the first two components by the last.",
             "Convert to Cartesian, then add.")


def generate():
    _SEEN.clear()
    items = []
    _build(items)
    return items


if __name__ == "__main__":
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join(json.dumps(i, sort_keys=True) + "\n" for i in generate()))
