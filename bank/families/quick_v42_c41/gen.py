"""Numeric, independently checked quick items for v42 chunk 41."""

import json
import math
import random
import re
from decimal import ROUND_HALF_UP, Decimal
from fractions import Fraction
from itertools import combinations, permutations, product
from math import comb, factorial, gcd, isqrt
from pathlib import Path

FAMILY = "quick_v42_c41"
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


def _cwnd_sim(ssth, rtts, loss=None):
    cw = 1
    hist = []
    for r in range(1, rtts + 1):
        if loss and r == loss:
            ssth = max(cw // 2, 2)
            cw = 1
        elif cw < ssth:
            cw = min(2 * cw, ssth)
        else:
            cw += 1
        hist.append(cw)
    return hist[-1]


def _cwnd_closed(ssth, rtts):
    # no loss: double until ssth, then add one per RTT
    k = 0
    cw = 1
    while cw < ssth:
        cw = min(2 * cw, ssth)
        k += 1
    return cw + max(0, rtts - k)


def _cwnd_loss_b(ssth, rtts, loss):
    # phase lists: before the timeout, and after it
    before = _cwnd_sim(ssth, loss - 1)
    ss2 = max(before // 2, 2)
    after_rounds = rtts - loss + 1
    # after the timeout the window starts at 1 and the new threshold is ss2
    cw = 1
    rounds = after_rounds - 1
    while rounds > 0 and cw < ss2:
        cw = min(2 * cw, ss2)
        rounds -= 1
    return cw + rounds


def _rwnd_sim(buf, events):
    held = 0
    for e in events:
        held = max(0, held + e)
    return buf - held


def _inter(a, b):
    from itertools import combinations as C
    cnt = 0
    for pos in C(range(a + b), a):
        cnt += 1
    return cnt


def _inter_atomic(a, b, atom_a, atom_b):
    # thread A has a steps and the block atom_a (a run of steps) is atomic; likewise B. Enumerate sequences.
    A = [("a", i) for i in range(a)]
    B = [("b", i) for i in range(b)]
    cnt = 0
    for choice in set(permutations("a" * a + "b" * b)):
        ia = ib = 0
        order = []
        for c in choice:
            if c == "a":
                order.append(("a", ia))
                ia += 1
            else:
                order.append(("b", ib))
                ib += 1
        ok = True
        # a block of A (indices atom_a) must be contiguous in the order, and the same for B
        for t, (lo, hi) in (("a", atom_a), ("b", atom_b)):
            idx = [k for k, x in enumerate(order) if x[0] == t and lo <= x[1] <= hi]
            if idx[-1] - idx[0] != len(idx) - 1:
                ok = False
        cnt += ok
    return cnt


def _blocked_sim(S, ops):
    val, blocked = S, 0
    for o in ops:
        if o == "P":
            if val > 0:
                val -= 1
            else:
                blocked += 1
        else:
            if blocked:
                blocked -= 1
            else:
                val += 1
    return blocked


def _shortlex_list(n):
    out = [""]
    for L in range(1, n + 1):
        for t in product("01", repeat=L):
            out.append("".join(t))
    return out


def _shortlex_idx(s):
    v = 0
    for ch in s:
        v = v * 2 + (1 if ch == "0" else 2)
    return v + 1


def _fold(p):
    return 2 * p if p >= 0 else -2 * p - 1


def _fold_enum(p):
    cells = []
    k = 0
    # enumerate the order 0, -1, 1, -2, 2, ... and read off the index of the position
    q = 0
    seq = [0]
    for i in range(1, abs(p) + 3):
        seq += [-i, i]
    cells = [x for x in seq]
    # sequence 0, -1, 1, -2, 2 ... corresponds to indices 0, 1, 2, 3, 4
    seq2 = []
    for i in range(0, abs(p) + 3):
        if i == 0:
            seq2.append(0)
        else:
            seq2.extend([-i, i])
    return seq2.index(p)


def _bfs_nodes(b, d):
    level, tot = 1, 0
    for _ in range(d + 1):
        tot += level
        level *= b
    return tot


def _apply(ops, pt):
    x, y = pt
    for o in ops:
        if o[0] == "T":
            x, y = x + o[1], y + o[2]
        elif o[0] == "S":
            x, y = x * o[1], y * o[2]
        elif o[0] == "R90":
            x, y = -y, x
    return x, y


def _mat(o):
    if o[0] == "T":
        return [[1, 0, o[1]], [0, 1, o[2]], [0, 0, 1]]
    if o[0] == "S":
        return [[o[1], 0, 0], [0, o[2], 0], [0, 0, 1]]
    return [[0, -1, 0], [1, 0, 0], [0, 0, 1]]


def _mm(A, B):
    return [[sum(A[i][k] * B[k][j] for k in range(3)) for j in range(3)] for i in range(3)]


def _build(items):
    # tangent_plane_normal
    for a, b, c, x0, y0, dx, dy in ((1, 2, 3, 1, 2, 1, 1), (2, -1, 1, 3, 1, 2, 1), (1, 1, 1, 2, 2, -1, 2), (3, 0, 2, 1, 1, 1, 2)):
        f = lambda x, y: a * x * x + b * x * y + c * y * y
        fx = 2 * a * x0 + b * y0
        fy = b * x0 + 2 * c * y0
        z = f(x0, y0) + fx * dx + fy * dy
        h = Fraction(1, 2)
        nfx = (f(x0 + h, y0) - f(x0 - h, y0)) / (2 * h)
        nfy = (f(x0, y0 + h) - f(x0, y0 - h)) / (2 * h)
        z2 = f(x0, y0) + nfx * dx + nfy * dy
        expr = f"{a}x^2 + ({b})xy + {c}y^2"
        _rec(items, "tangent_plane_normal",
             f"The surface is z = {expr}. The tangent plane at the point where x = {x0}, y = {y0} is z = f(x0, y0) + fx (x - x0) + fy (y - y0). What is the height z of this tangent plane above the point (x, y) = ({x0 + dx}, {y0 + dy})?",
             z, z2,
             "Compute the partial derivatives fx and fy at the point.",
             "fx = 2a x + b y and fy = b x + 2c y for this surface.",
             "Put the displacements into the plane equation.")
    # tcp_congestion_control
    for ssth, r in ((16, 10), (8, 12), (32, 9), (20, 8)):
        _rec(items, "tcp_congestion_control",
             f"A TCP sender starts with a congestion window of 1 MSS and a slow-start threshold of {ssth} MSS. In slow start the window doubles every RTT (but never goes above the threshold), and after reaching the threshold it grows by 1 MSS every RTT. With no loss, what is the window in MSS at the end of RTT number {r}? (The window after the first RTT is 2 if the threshold allows.)",
             _cwnd_closed(ssth, r), _cwnd_sim(ssth, r),
             "Double until the threshold, then add one per round.",
             "Count how many rounds reach the threshold.",
             "Add the remaining rounds to the threshold.")
    for ssth, r, loss in ((16, 10, 7), (32, 12, 9), (64, 14, 8)):
        _rec(items, "tcp_congestion_control",
             f"A TCP Tahoe sender starts with a window of 1 MSS and a threshold of {ssth} MSS. Each RTT the window doubles up to the threshold and then grows by 1 MSS. At the start of RTT {loss} a timeout is detected: the threshold becomes half of the window (at least 2 MSS), the window drops to 1 MSS, and the sender restarts in slow start in that same RTT, so RTT {loss} ends with the window equal to 1. What is the window at the end of RTT {r}?",
             _cwnd_sim(ssth, r, loss), _cwnd_loss_b(ssth, r, loss),
             "After the timeout the window is 1 and the threshold is half of the old window.",
             "Slow start doubles up to the new threshold.",
             "Then add one per RTT.")
    # tcp_flow_control
    for buf, rcvd, read in ((65536, 40000, 25000), (8192, 6000, 1000), (30000, 30000, 12345)):
        _rec(items, "tcp_flow_control",
             f"A TCP receiver has a buffer of {buf} bytes. It has received {rcvd} bytes in total and the application has read {read} bytes of them. What receive window in bytes does it advertise?",
             buf - (rcvd - read), _rwnd_sim(buf, [rcvd, -read]),
             "rwnd = buffer - (last byte received - last byte read).",
             "The data not yet read occupies the buffer.",
             "Subtract the unread bytes from the buffer.")
    for rwnd, rtt in ((65000, 50), (48000, 24), (125000, 100)):
        _rec(items, "tcp_flow_control",
             f"A sender may have at most {rwnd} bytes unacknowledged (the receive window limits it) and the round-trip time is {rtt} ms. The link is fast enough that only the window limits the sender. At most how many bytes per second can it send?",
             rwnd * 1000 // rtt, sum(rwnd for _ in range(1000 // rtt)) + rwnd * (1000 % rtt) // rtt,
             "One window is sent per round trip.",
             "There are 1000 / RTT round trips per second.",
             "Throughput = window / RTT.")
    # thread_synchronization
    for a, b in ((4, 3), (5, 5), (6, 2)):
        _rec(items, "thread_synchronization",
             f"Thread A runs {a} atomic steps and thread B runs {b} atomic steps, each thread in its own order. How many different interleavings of the two threads are possible?",
             comb(a + b, a), _inter(a, b),
             "An interleaving chooses which positions in the final order belong to A.",
             "The steps of each thread keep their order.",
             "Count the ways to choose the positions of A's steps.")
    for a, b, ra, rb in ((4, 3, (1, 2), (0, 1)), (3, 3, (0, 2), (1, 1)), (5, 2, (1, 3), (0, 1))):
        # a block of consecutive steps ra of A is a critical section (cannot be split by B) and rb of B
        la, lb = ra[1] - ra[0] + 1, rb[1] - rb[0] + 1
        ea, eb = a - la + 1, b - lb + 1
        _rec(items, "thread_synchronization",
             f"Thread A has {a} steps and thread B has {b} steps, numbered from 0. A's steps {ra[0]} to {ra[1]} form a critical section guarded by the same lock as B's steps {rb[0]} to {rb[1]}, so each of those blocks runs with no step of the other thread in between. All other steps can interleave freely, and each thread keeps its own order. How many interleavings of all the steps are allowed?",
             comb(ea + eb, ea), _inter_atomic(a, b, ra, rb),
             "A block that runs without interruption behaves like a single step.",
             "Merge each critical section into one step.",
             "Count the interleavings of the shortened step lists.")
    for S, ops in ((0, "PPVPV"), (1, "PPPVPP"), (2, "VPPPPV")):
        a = max(0, ops.count("P") - ops.count("V") - S)
        _rec(items, "thread_synchronization",
             f"A counting semaphore starts at {S}. Threads perform the operations {', '.join(ops)} in this order, one thread per P or V. A P on a zero semaphore blocks the thread; a V wakes one blocked thread if there is one, otherwise it increments the semaphore. How many threads are blocked at the end?",
             a, _blocked_sim(S, ops),
             "The semaphore value never goes below zero.",
             "A V first wakes a blocked thread.",
             "Blocked = P count - V count - start value, if positive.")
    # time_space_complexity_tm
    for n, sweeps in ((6, 6), (10, 10), (20, 5)):
        steps = 0
        for _ in range(sweeps):
            for _ in range(n - 1):
                steps += 1
            for _ in range(n - 1):
                steps += 1
        _rec(items, "time_space_complexity_tm",
             f"A single-tape Turing machine works on an input of {n} symbols with the head on the leftmost symbol. It makes {sweeps} full sweeps; each sweep moves the head from the leftmost symbol to the rightmost symbol and back to the leftmost, one cell per step. How many steps does it take in total?",
             2 * (n - 1) * sweeps, steps,
             "One sweep right is n - 1 moves.",
             "A sweep there and back is 2(n - 1) steps.",
             "Multiply by the number of sweeps.")
    for Q, G, n in ((3, 2, 3), (4, 3, 3), (2, 3, 4)):
        brute = sum(1 for _ in product(range(Q), range(n), product(range(G), repeat=n)))
        _rec(items, "time_space_complexity_tm",
             f"A TM with {Q} states and {G} tape symbols is confined to the first {n} cells of its tape (using only {n} cells of space). A configuration is a state, a head position and the contents of the {n} cells. What is the largest number of distinct configurations it can have?",
             Q * n * G ** n, brute,
             "Multiply the independent choices.",
             "The cell contents have G^n possibilities.",
             "Configurations = states x positions x G^n.")
    # tm_enumerators
    for s in ("1011", "0", "110", "0100"):
        L = _shortlex_list(len(s))
        _rec(items, "tm_enumerators",
             f"An enumerator prints all binary strings in shortlex order: shorter strings first, strings of equal length in dictionary order, starting with the empty string (the 1st string printed). As which number printed is the string {s}?",
             _shortlex_idx(s), L.index(s) + 1,
             "Count the strings shorter than it first.",
             "Then count the strings of the same length that come before it.",
             "Add the two counts and 1.")
    for n in (5, 8, 11):
        _rec(items, "tm_enumerators",
             f"An enumerator prints all binary strings in shortlex order starting with the empty string. How many strings does it print before it prints the first string of length {n}?",
             2 ** n - 1, len(_shortlex_list(n - 1)),
             "Count the strings of each shorter length.",
             "There are 2^k strings of length k.",
             "Add 2^0 + 2^1 + ... + 2^(n-1).")
    # tm_variants
    for b, d in ((2, 5), (3, 4), (4, 3), (5, 3)):
        level, seen, total = [0], 0, 0
        for _ in range(d):
            level = [c for _ in level for c in range(b)]
            total += len(level)
        _rec(items, "tm_variants",
             f"A nondeterministic TM has at most {b} choices at every step and runs for at most {d} steps. A deterministic machine simulates it breadth-first and visits every configuration of the computation tree, including the starting one. How many nodes does the full tree have in the worst case?",
             _bfs_nodes(b, d), total + 1,
             "Level k of the tree has b^k nodes.",
             "Add the levels from 0 to the depth.",
             "Use the geometric sum.")
    for p in (5, -3, 0, -8, 12):
        _rec(items, "tm_variants",
             f"A TM with a two-way infinite tape (positions ... -2, -1, 0, 1, 2 ...) is simulated by a TM with a one-way tape by folding: positions 0, 1, 2, ... go to cells 0, 2, 4, ... and positions -1, -2, -3, ... go to cells 1, 3, 5, .... Which cell of the one-way tape holds position {p}?",
             _fold(p), _fold_enum(p),
             "Non-negative positions use the even cells.",
             "Negative positions use the odd cells.",
             "Cell = 2p for p at least 0, and -2p - 1 for negative p.")
    # transforms_2d
    cases = (
        ([("T", 3, -1), ("R90",), ("S", 2, 2)], (1, 2)),
        ([("S", 3, 1), ("T", -2, 4), ("R90",)], (2, 5)),
        ([("R90",), ("T", 5, 5), ("S", 2, 3)], (-1, 4)),
        ([("T", 1, 1), ("S", 2, 2), ("T", -3, 2), ("R90",)], (4, 0)),
    )
    for ops, pt in cases:
        M = [[1, 0, 0], [0, 1, 0], [0, 0, 1]]
        for o in ops:
            M = _mm(_mat(o), M)
        x = M[0][0] * pt[0] + M[0][1] * pt[1] + M[0][2]
        y = M[1][0] * pt[0] + M[1][1] * pt[1] + M[1][2]
        txt = ", then ".join("translate by (%d, %d)" % (o[1], o[2]) if o[0] == "T" else "scale by (%d, %d)" % (o[1], o[2]) if o[0] == "S" else "rotate 90 degrees anticlockwise about the origin" for o in ops)
        ax, ay = _apply(ops, pt)
        _rec(items, "transforms_2d",
             f"The point {pt} is transformed by: {txt} (each operation applies to the result of the previous one). What is the x-coordinate of the final point?",
             x, ax,
             "Apply the operations in the order given.",
             "A 90 degree anticlockwise rotation maps (x, y) to (-y, x).",
             "Track the point after each operation.")
        _rec(items, "transforms_2d",
             f"The point {pt} is transformed by: {txt} (each operation applies to the result of the previous one). What is the y-coordinate of the final point?",
             y, ay,
             "Apply the operations in the order given.",
             "A 90 degree anticlockwise rotation maps (x, y) to (-y, x).",
             "Track the point after each operation.")


def generate():
    _SEEN.clear()
    items = []
    _build(items)
    return items


if __name__ == "__main__":
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join(json.dumps(i, sort_keys=True) + "\n" for i in generate()))
