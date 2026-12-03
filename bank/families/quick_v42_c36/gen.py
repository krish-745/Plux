"""Numeric, independently checked quick items for v42 chunk 36."""

import json
import math
import random
import re
from decimal import ROUND_HALF_UP, Decimal
from fractions import Fraction
from itertools import combinations, permutations, product
from math import comb, factorial, gcd, isqrt
from pathlib import Path

FAMILY = "quick_v42_c36"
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


def _sctp_a(n, s, lost):
    stream = lost % s
    blocked = sum(1 for i in range(lost, n) if i % s == stream)
    return n - blocked


def _sctp_b(n, s, lost):
    got = []
    nxt = {k: None for k in range(s)}
    stuck = set()
    for i in range(n):
        k = i % s
        if i == lost:
            stuck.add(k)
        if k not in stuck:
            got.append(i)
    return len(got)


def _pack_a(sizes, mtu):
    pk, cur = 1, 12
    for z in sizes:
        c = 16 + z + (-z % 4)
        if cur + c > mtu:
            pk += 1
            cur = 12
        cur += c
    return pk


def _pack_b(sizes, mtu):
    packets = [[]]
    for z in sizes:
        c = 16 + 4 * math.ceil(z / 4)
        if 12 + sum(packets[-1]) + c > mtu:
            packets.append([])
        packets[-1].append(c)
    return len(packets)


def _pin_a(times, T):
    n, last = 0, None
    for t in sorted(times):
        if last is None or t - last > T:
            n += 1
        last = t
    return n


def _pin_b(times, T):
    ev = set(times)
    entry, n = None, 0
    for t in range(max(times) + 1):
        if entry is not None and t - entry > T:
            entry = None
        if t in ev:
            if entry is None:
                n += 1
            entry = t
    return n


def _sel_swaps_a(a):
    a = list(a)
    sw = 0
    for i in range(len(a) - 1):
        m = i
        for j in range(i + 1, len(a)):
            if a[j] < a[m]:
                m = j
        if m != i:
            a[i], a[m] = a[m], a[i]
            sw += 1
    return sw


def _sel_swaps_b(a):
    a = list(a)
    sw = 0
    for i in range(len(a)):
        tail = a[i:]
        j = i + tail.index(min(tail))
        if j != i:
            a[i], a[j] = a[j], a[i]
            sw += 1
    return sw


def _sel_cmp_loops(n):
    c = 0
    for i in range(n - 1):
        for j in range(i + 1, n):
            c += 1
    return c


def _topo_count(n, edges):
    pred = [0] * n
    for a, b in edges:
        pred[b] |= 1 << a
    dp = {0: 1}
    for _ in range(n):
        nd = {}
        for mask, c in dp.items():
            for v in range(n):
                if not mask >> v & 1 and pred[v] & ~mask == 0:
                    nd[mask | 1 << v] = nd.get(mask | 1 << v, 0) + c
        dp = nd
    return dp.get((1 << n) - 1, 0)


def _ser_pairs(sched):
    conf = set()
    for i, (t1, o1, x1) in enumerate(sched):
        for t2, o2, x2 in sched[i + 1:]:
            if t1 != t2 and x1 == x2 and "W" in (o1, o2):
                conf.add((t1, t2))
    return conf


def _ser_brute(sched):
    ts = sorted({t for t, _, _ in sched})
    conf = _ser_pairs(sched)
    cnt = 0
    for perm in permutations(ts):
        pos = {t: i for i, t in enumerate(perm)}
        if all(pos[a] < pos[b] for a, b in conf):
            cnt += 1
    return cnt


def _build(items):
    # sctp
    for n, s, lost in ((12, 3, 4), (20, 4, 5), (15, 5, 7)):
        _rec(items, "sctp",
             f"Messages 0 to {n - 1} are sent in order, message i on stream i mod {s}, and each stream delivers its own messages in order. Message {lost} is lost in transit and its retransmission has not arrived yet; all the other messages have arrived. How many messages can the application read at this moment?",
             _sctp_a(n, s, lost), _sctp_b(n, s, lost),
             "Only the stream that lost a message has to wait for it.",
             "Messages of the other streams are delivered at once.",
             "Count the messages of the blocked stream from the lost one on, and subtract.")
    for sizes, mtu in (((100, 200, 300, 50), 600), ((500, 500, 500), 1000), ((30, 70, 90, 110, 130, 150), 400)):
        _rec(items, "sctp",
             f"An SCTP sender bundles DATA chunks into packets in order, starting a new packet when the next chunk would not fit. A packet has a 12-byte common header, and each DATA chunk is 16 bytes of header plus its payload padded to a multiple of 4 bytes. With an MTU of {mtu} bytes and chunks with payloads {list(sizes)}, how many packets are sent?",
             _pack_a(sizes, mtu), _pack_b(sizes, mtu),
             "Compute each chunk's padded size.",
             "A new packet starts when the next chunk would not fit.",
             "Fill packets in order and count them.")
    # sdn
    for times, T in (([0, 3, 4, 12, 13, 30], 5), ([1, 2, 8, 9, 10, 20, 26], 6), ([0, 7, 14, 15, 40, 41, 47], 7)):
        _rec(items, "sdn",
             f"An SDN switch has no flow entry at the start. A flow's packets arrive at times {times} (in seconds). The first packet that finds no matching entry goes to the controller (a packet-in) and installs an entry; the entry is removed once {T} seconds pass with no packet matching it (idle timeout), and every matching packet resets the timer. How many packet-in messages are sent?",
             _pin_a(times, T), _pin_b(times, T),
             "A packet-in happens whenever no entry exists.",
             "An entry expires when the gap between packets is longer than the timeout.",
             "Count the first packet plus each gap longer than the timeout.")
    # segmentation
    for segs, q in (({0: (1000, 400), 1: (5000, 200), 2: (300, 100)}, (1, 150)), ({0: (2000, 500), 1: (100, 50), 2: (8000, 1000)}, (2, 777)), ({0: (700, 300), 1: (4000, 800)}, (1, 799))):
        sg, off = q
        base, lim = segs[sg]
        assert off < lim
        mem = {}
        for s, (b, l) in segs.items():
            for o in range(l):
                mem[(s, o)] = b + o
        _rec(items, "segmentation",
             f"A segment table gives (base, limit) as {segs}. What physical address does the logical address (segment {sg}, offset {off}) map to?",
             base + off, mem[q],
             "Physical address = segment base + offset, if the offset is below the limit.",
             "Look up the base of the segment.",
             "Add the offset to the base.")
    for segs in ({0: (1000, 400), 1: (5000, 200), 2: (300, 100)}, {0: (0, 64), 1: (64, 128), 2: (512, 32), 3: (900, 16)}, {0: (10, 5), 1: (100, 25)}):
        _rec(items, "segmentation",
             f"A process has segments with (base, limit) values {segs}. How many distinct logical addresses (segment, offset) are valid?",
             sum(l for b, l in segs.values()), len([(s, o) for s, (b, l) in segs.items() for o in range(l)]),
             "An offset is valid when it is below the segment's limit.",
             "Each segment contributes its limit's worth of addresses.",
             "Add the limits.")
    # selection_sort
    for a in ([64, 25, 12, 22, 11], [5, 4, 3, 2, 1, 0], [3, 1, 2, 7, 5, 6, 4]):
        _rec(items, "selection_sort",
             f"Selection sort finds the minimum of the unsorted part and swaps it into place (a swap happens only if the minimum is not already in that position). How many swaps does it make on {a}?",
             _sel_swaps_a(a), _sel_swaps_b(a),
             "Run the passes; each pass fixes one position.",
             "Skip the swap when the minimum is already in place.",
             "Count the passes that make a swap.")
    for n in (8, 12, 25):
        _rec(items, "selection_sort",
             f"How many element comparisons does selection sort make on an array of {n} distinct elements, whatever their order?",
             n * (n - 1) // 2, _sel_cmp_loops(n),
             "Pass i compares the minimum with each later element.",
             "The passes make n-1, n-2, ..., 1 comparisons.",
             "Add them up.")
    # semigroups_monoids
    for n in (30, 60, 72, 210):
        _rec(items, "semigroups_monoids",
             f"In the monoid of integers modulo {n} under multiplication, an element e is idempotent when e x e = e. How many idempotent elements are there (counting 0 and 1)?",
             2 ** len({p for p in range(2, n + 1) if n % p == 0 and all(p % d for d in range(2, p))}), sum(1 for e in range(n) if e * e % n == e),
             "By the Chinese remainder theorem the count is 2 to the number of distinct prime factors.",
             "Each prime-power part has only 0 and 1 as idempotents.",
             "Count the distinct primes of the modulus.")
    for n, x in ((20, 4), (36, 6), (50, 5), (45, 3)):
        seen, cur = {1}, x % n
        while cur not in seen:
            seen.add(cur)
            cur = cur * x % n
        # independent: powers x^0..x^(n-1) as a set
        pw = {pow(x, k, n) for k in range(n + 1)}
        _rec(items, "semigroups_monoids",
             f"In the monoid of integers modulo {n} under multiplication, how many different elements are in the submonoid generated by {x} (the powers {x}^0 = 1, {x}^1, {x}^2, ... taken modulo {n})?",
             len(seen), len(pw),
             "Compute the powers until one repeats.",
             "Collect the distinct values, including 1.",
             "Count the distinct powers.")
    # separate_chaining
    for m, ks in ((7, [50, 700, 76, 85, 92, 73, 101]), (5, [12, 22, 32, 7, 17, 4, 10, 15]), (10, [31, 41, 51, 12, 22, 3, 63, 73, 13])):
        tab = [[] for _ in range(m)]
        for k in ks:
            tab[k % m].append(k)
        a = max(len(c) for c in tab)
        from collections import Counter
        b = max(Counter(k % m for k in ks).values())
        _rec(items, "separate_chaining",
             f"Keys {ks} are inserted into a hash table with {m} buckets and hash function h(k) = k mod {m}, using separate chaining. What is the length of the longest chain?",
             a, b,
             "Group the keys by their remainder.",
             "A chain holds all keys with the same remainder.",
             "Find the largest group.")
    for m, ks, q in ((5, [12, 22, 32, 7, 17, 4], 12), (4, [5, 9, 13, 2, 6, 8, 12], 5), (6, [6, 12, 18, 7, 13, 5], 12)):
        tab = [[] for _ in range(m)]
        for k in ks:
            tab[k % m].insert(0, k)          # new keys go to the front of the chain
        a = tab[q % m].index(q) + 1
        later = sum(1 for k in ks[ks.index(q) + 1:] if k % m == q % m)
        _rec(items, "separate_chaining",
             f"Keys {ks} are inserted in this order into a hash table with {m} buckets, h(k) = k mod {m}, separate chaining, each new key placed at the front of its chain. How many key comparisons does a successful search for {q} make?",
             a, later + 1,
             "Find the chain of the key and its position from the front.",
             "Keys inserted after it sit in front of it.",
             "The comparisons equal 1 plus the keys of the same chain inserted later.")
    # sequential_intro_ee
    for N in (10, 17, 100, 60):
        f = 0
        while 2 ** f < N:
            f += 1
        _rec(items, "sequential_intro_ee",
             f"What is the smallest number of flip-flops needed to build a counter with {N} distinct states?",
             math.ceil(math.log2(N)), f,
             "n flip-flops give 2^n states.",
             "Find the smallest n with 2^n at least the number of states.",
             "Take the ceiling of log2 of the states.")
    for N, s, k in ((10, 3, 47), (12, 7, 100), (60, 45, 130)):
        cur = s
        for _ in range(k):
            cur = (cur + 1) % N
        _rec(items, "sequential_intro_ee",
             f"A synchronous mod-{N} up counter (counting 0, 1, ..., {N - 1}, 0, ...) starts in state {s}. What state is it in after {k} clock pulses?",
             (s + k) % N, cur,
             "The counter wraps around every N pulses.",
             "Add the pulses to the starting state.",
             "Take the remainder modulo N.")
    for n in (4, 6, 8):
        # ring vs Johnson: states visited by an n-bit Johnson counter from all zeros
        st = (0,) * n
        seen = []
        while st not in seen:
            seen.append(st)
            st = (1 - st[-1],) + st[:-1]
        _rec(items, "sequential_intro_ee",
             f"An {n}-bit Johnson (twisted-ring) counter starts at all zeros, and on each clock pulse every bit shifts right while the complement of the last bit enters the first position. How many distinct states does it pass through before returning to all zeros?",
             2 * n, len(seen),
             "A Johnson counter fills with ones and then empties again.",
             "Fill takes n pulses and emptying takes n pulses.",
             "The sequence length is 2n.")
    # serializability
    scheds = (
        [("T1", "R", "x"), ("T2", "W", "x"), ("T1", "W", "y"), ("T3", "R", "y"), ("T2", "R", "z")],
        [("T1", "R", "x"), ("T2", "R", "y"), ("T3", "W", "x"), ("T4", "W", "y"), ("T1", "R", "z"), ("T2", "W", "z")],
        [("T1", "W", "a"), ("T2", "R", "a"), ("T3", "R", "b"), ("T1", "W", "b"), ("T4", "R", "c")],
    )
    for sc in scheds:
        ts = sorted({t for t, _, _ in sc})
        idx = {t: i for i, t in enumerate(ts)}
        edges = {(idx[a], idx[b]) for a, b in _ser_pairs(sc)}
        txt = ", ".join(f"{o}{t[1]}({x})" for t, o, x in sc)
        _rec(items, "serializability",
             f"A schedule is {txt}, where Ri(x) and Wi(x) mean transaction Ti reads or writes data item x. The schedule is conflict serialisable. How many different serial orders are conflict equivalent to it?",
             _topo_count(len(ts), edges), _ser_brute(sc),
             "Two operations conflict when they touch the same item, belong to different transactions and one is a write.",
             "Each conflict forces an order between two transactions.",
             "Count the orders of the transactions that respect every forced order.")


def generate():
    _SEEN.clear()
    items = []
    _build(items)
    return items


if __name__ == "__main__":
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join(json.dumps(i, sort_keys=True) + "\n" for i in generate()))
