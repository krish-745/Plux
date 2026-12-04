"""Numeric, independently checked quick items for v42 chunk 31."""

import json
from itertools import combinations, permutations, product
from math import comb, factorial, gcd, isqrt
from pathlib import Path

FAMILY = "quick_v42_c31"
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
from collections import Counter


def _inter(counts):
    if sum(counts) == 0:
        return [()]
    out = []
    for t, c in enumerate(counts):
        if c:
            nxt = list(counts)
            nxt[t] -= 1
            out += [(t,) + r for r in _inter(nxt)]
    return out


def _pump_a(n, p):
    cnt = 0
    for a in range(n + 1):
        for lv in range(n - a + 1):
            for lx in range(n - a - lv + 1):
                for ly in range(n - a - lv - lx + 1):
                    if lv + ly >= 1 and lv + lx + ly <= p:
                        cnt += 1
    return cnt


def _pump_b(n, p):
    cnt = 0
    for a, b, c, d in combinations_wr(range(n + 1), 4):
        if (b - a) + (d - c) >= 1 and d - a <= p:
            cnt += 1
    return cnt


def combinations_wr(it, k):
    from itertools import combinations_with_replacement
    return combinations_with_replacement(it, k)


def _modinv_brute(e, phi):
    return next(d for d in range(1, phi) if e * d % phi == 1)


def _modpow_loop(b, e, m):
    r = 1
    for _ in range(e):
        r = r * b % m
    return r


def _build(items):
    # proof_by_contradiction
    for m in (3, 4, 5):
        N = 2 * m
        need = next(k for k in range(1, N + 1)
                    if all(any(abs(a - b) == 1 for a, b in combinations(s, 2)) for s in combinations(range(1, N + 1), k)))
        _rec(items, "proof_by_contradiction",
             f"What is the smallest k such that every k-element subset of {{1, ..., {N}}} contains two consecutive integers? (Proof by contradiction: a subset with no two consecutive integers has at most {m} elements.)",
             m + 1, need,
             f"Pair the numbers as (1,2), (3,4), ...; {m} pairs means {m + 1} picks force a pair.",
             "Assume a larger subset has no two consecutive integers and look for a contradiction.",
             "Use the pigeonhole principle on consecutive pairs.")
    # protection_access_matrix
    mats = (
        {"D1": {"F1": "r", "F2": "rw", "P": ""}, "D2": {"F1": "", "F2": "r", "P": "x"}, "D3": {"F1": "rw", "F2": "", "P": "x"}},
        {"A": {"o1": "rwx", "o2": "r", "o3": ""}, "B": {"o1": "r", "o2": "", "o3": "w"}, "C": {"o1": "", "o2": "rw", "o3": "rwx"}, "D": {"o1": "", "o2": "", "o3": "r"}},
        {"u": {"a": "rw", "b": "r"}, "v": {"a": "r", "b": "rw"}, "w": {"a": "", "b": "x"}},
    )
    for M in mats:
        total = sum(len(r) for row in M.values() for r in row.values())
        cnt = Counter()
        for row in M.values():
            for r in row.values():
                for ch in r:
                    cnt[ch] += 1
        _rec(items, "protection_access_matrix",
             f"An access matrix is given as (domain: {{object: rights}}): {M}. How many individual access rights are granted in total (each letter in a cell counts as one)?",
             total, sum(cnt.values()),
             "Add up the rights in every cell.",
             "Empty cells grant nothing.",
             "Count the letters in all cells.")
    for M in mats:
        subj = list(M)[0]
        objs = list(M[subj])
        obj = objs[1]
        acl = sum(1 for d in M if M[d][obj])
        _rec(items, "protection_access_matrix",
             f"An access matrix is given as (domain: {{object: rights}}): {M}. How many entries does the access control list of object {obj} have (domains with at least one right to it)?",
             len([d for d, row in M.items() if row[obj] != ""]), acl,
             "An ACL is the column of the matrix for that object.",
             "Skip domains with an empty cell.",
             "Count non-empty cells in the object's column.")
    # protection_mechanisms
    for reqs, ring in (([(3, 3), (3, 1), (1, 3), (0, 2), (2, 2), (3, 0)], "x"), ([(1, 1), (2, 1), (0, 0), (3, 2), (1, 0), (2, 3)], "x"), ([(0, 3), (3, 3), (2, 0), (1, 2), (2, 1), (3, 1)], "x")):
        a = sum(1 for caller, target in reqs if caller <= target)
        b = len([r for r in reqs if not (r[0] > r[1])])
        _rec(items, "protection_mechanisms",
             f"In a ring protection scheme ring 0 is most privileged. A process in ring c may access an object in ring t only if c <= t. Given (c, t) requests {reqs}, how many are allowed?",
             a, b,
             "Lower ring numbers are more privileged.",
             "Compare c with t for each request.",
             "Count requests with c at most t.")
    for base, limit, addrs in ((1000, 500, [999, 1000, 1499, 1500, 1200, 400]), (4096, 1024, [4095, 4096, 5119, 5120, 4500]), (200, 50, [199, 200, 249, 250, 225, 0, 260])):
        a = sum(1 for x in addrs if base <= x < base + limit)
        b = sum(1 for x in addrs if 0 <= x - base < limit)
        _rec(items, "protection_mechanisms",
             f"A base register holds {base} and the limit register holds {limit}, so an address x is legal when {base} <= x < {base + limit}. Of the addresses {addrs}, how many are legal?",
             a, b,
             "The legal range is base up to but not including base + limit.",
             "The upper bound is excluded.",
             "Check each address against both ends.")
    # pspace_tqbf
    forms = (
        ("exists y forall z : (x or y) and (not y or z or x)", lambda x, y, z: (x or y) and ((not y) or z or x), "yz"),
        ("forall y exists z : (x xor y) or z", lambda x, y, z: (x != y) or z, "yz"),
        ("exists y forall z : (y and not z) or (x and z)", lambda x, y, z: (y and not z) or (x and z), "yz"),
    )
    for k, (text, f, _) in enumerate(forms):
        T = (False, True)
        if k == 1:
            a = sum(1 for x in T if all(any(f(x, y, z) for z in T) for y in T))
            b = 0
            for x in T:
                ok = True
                for y in T:
                    found = False
                    for z in T:
                        if f(x, y, z):
                            found = True
                    ok = ok and found
                b += ok
        else:
            a = sum(1 for x in T if any(all(f(x, y, z) for z in T) for y in T))
            b = 0
            for x in T:
                ok = False
                for y in T:
                    good = True
                    for z in T:
                        if not f(x, y, z):
                            good = False
                    ok = ok or good
                b += ok
        # use a second formula family to reach 3 items with distinct stems
        _rec(items, "pspace_tqbf",
             f"For the quantified formula Q(x) = {text}, over Boolean variables, for how many of the two values of x (false, true) is Q(x) true?",
             a, b,
             "Evaluate the quantifiers from the outside in, trying each value of the free variable.",
             "A universal quantifier needs all values; an existential needs one.",
             "Evaluate Q(false) and Q(true) separately.")
    for n in (3, 4, 5):
        # count assignments to x of "forall y exists z : x1..: parity" style: number of x in {0,1}^n with majority true
        a = sum(1 for x in product((0, 1), repeat=n) if sum(x) * 2 > n)
        b = sum(math.comb(n, k) for k in range(n + 1) if 2 * k > n)
        _rec(items, "pspace_tqbf",
             f"A QBF game has free Boolean variables x1..x{n} and the inner formula is true exactly when more than half of them are true. For how many of the 2^{n} assignments is it true?",
             a, b,
             "Count assignments with more than n/2 true values.",
             "Sum binomial coefficients above the midpoint.",
             "Add C(n, k) for each k above n/2.")
    # pthreads
    for n in (3, 4, 5):
        _rec(items, "pthreads",
             f"Main creates {n} threads that each print one distinct line and then joins all of them, with no other synchronisation. In how many different orders can the {n} lines appear?",
             math.factorial(n), len(set(permutations(range(n)))),
             "Any thread may print first.",
             "Each ordering of threads is possible.",
             "Count permutations of the threads.")
    for n in (2, 3):
        # each thread prints two lines in order
        seqs = _inter([2] * n)
        _rec(items, "pthreads",
             f"{n} threads each print line A then line B (in that order within the thread) with no synchronisation. Counting which thread printed each line, how many different interleavings of the {2 * n} lines are possible?",
             math.factorial(2 * n) // 2 ** n, len(seqs),
             "Divide all orderings by the 2 fixed orders inside each thread.",
             "Each thread's two lines keep their order.",
             "Compute (2n)! / 2^n.")
    for n, k in ((4, 250), (8, 100), (5, 1000)):
        total = 0
        for _ in range(n):
            for _ in range(k):
                total += 1
        _rec(items, "pthreads",
             f"{n} threads each increment a shared counter {k} times while holding a mutex, starting from 0. What is the final value of the counter?",
             n * k, total,
             "With the mutex no update is lost.",
             "Every increment takes effect.",
             "Multiply threads by increments.")
    # public_key_basics
    for p, q, e in ((5, 11, 3), (7, 13, 5), (11, 17, 7)):
        n, phi = p * q, (p - 1) * (q - 1)
        d = pow(e, -1, phi)
        _rec(items, "public_key_basics",
             f"In textbook RSA, p = {p}, q = {q} and the public exponent is e = {e}. What is the private exponent d, the inverse of e modulo (p-1)(q-1) in the range 1 to (p-1)(q-1)-1?",
             d, _modinv_brute(e, phi),
             "d satisfies e*d = 1 mod phi(n).",
             f"phi(n) = {phi}.",
             "Search or use the extended Euclidean algorithm.")
    for n, e, m in ((55, 3, 9), (91, 5, 4), (187, 7, 5)):
        _rec(items, "public_key_basics",
             f"With RSA public key (n, e) = ({n}, {e}), what is the ciphertext of the message m = {m}, that is, m^e mod n?",
             pow(m, e, n), _modpow_loop(m, e, n),
             "Encrypt by modular exponentiation.",
             "Reduce mod n after each multiplication.",
             f"Compute {m}^{e} mod {n}.")
    # pumping_lemma_cfl
    for n, p in ((6, 3), (7, 4), (8, 3)):
        _rec(items, "pumping_lemma_cfl",
             f"A string of length {n} is split as u v x y z with |vxy| <= {p} and |vy| >= 1 (positions matter, so decompositions that cut at different places count separately even if the substrings are equal). How many such decompositions exist?",
             _pump_a(n, p), _pump_b(n, p),
             "Choose where u ends and the lengths of v, x and y.",
             "The conditions limit |vxy| and require v or y to be non-empty.",
             "Enumerate cut positions with the two constraints.")


def generate():
    _SEEN.clear()
    items = []
    _build(items)
    return items


if __name__ == "__main__":
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join(json.dumps(i, sort_keys=True) + "\n" for i in generate()))
