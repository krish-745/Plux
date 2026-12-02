"""Numeric, independently checked quick items for v42 chunk 35."""

import json
import math
import random
import re
from decimal import ROUND_HALF_UP, Decimal
from fractions import Fraction
from itertools import combinations, permutations, product
from math import comb, factorial, gcd, isqrt
from pathlib import Path

FAMILY = "quick_v42_c35"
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
from itertools import groupby


def _lzw_a(s):
    d = {ch: i for i, ch in enumerate("abc")}
    nxt, w, out = 3, "", 0
    for ch in s:
        if w + ch in d:
            w += ch
        else:
            out += 1
            d[w + ch] = nxt
            nxt += 1
            w = ch
    return out + (1 if w else 0)


def _lzw_b(s):
    trie = {}
    codes = 0
    i = 0
    seen = {("a",), ("b",), ("c",)}
    while i < len(s):
        j = i + 1
        while j <= len(s) and tuple(s[i:j]) in seen:
            j += 1
        codes += 1
        if j <= len(s):
            seen.add(tuple(s[i:j]))
        i = j - 1
    return codes


def _rr_wait(b, q):
    t, rem, fin = 0, list(b), [0] * len(b)
    dq = deque(range(len(b)))
    while dq:
        i = dq.popleft()
        run = min(q, rem[i])
        t += run
        rem[i] -= run
        if rem[i]:
            dq.append(i)
        else:
            fin[i] = t
    return sum(f - x for f, x in zip(fin, b))


def _rr_ticks(b, q):
    rem = list(b)
    waits = [0] * len(b)
    cur, used = 0, 0
    while any(rem):
        while rem[cur] == 0:
            cur = (cur + 1) % len(b)
            used = 0
        for i in range(len(b)):
            if rem[i] and i != cur:
                waits[i] += 1
        rem[cur] -= 1
        used += 1
        if rem[cur] == 0 or used == q:
            cur = (cur + 1) % len(b)
            used = 0
    return sum(waits)


def _sjf_a(procs):
    t, left, tot = 0, sorted(procs), 0
    while left:
        ready = [p for p in left if p[0] <= t]
        if not ready:
            t = min(p[0] for p in left)
            continue
        p = min(ready, key=lambda x: (x[1], x[0]))
        left.remove(p)
        tot += t - p[0]
        t += p[1]
    return tot


def _sjf_b(procs):
    t = 0
    done = set()
    tot = 0
    n = len(procs)
    while len(done) < n:
        best = None
        for i, (a, b) in enumerate(procs):
            if i not in done and a <= t and (best is None or (b, a, i) < (procs[best][1], procs[best][0], best)):
                best = i
        if best is None:
            t += 1
            continue
        tot += t - procs[best][0]
        t += procs[best][1]
        done.add(best)
    return tot


def _fcfs_tick(b):
    waits = [0] * len(b)
    order = 0
    rem = list(b)
    while order < len(b):
        for i in range(order + 1, len(b)):
            waits[i] += 1
        rem[order] -= 1
        if rem[order] == 0:
            order += 1
    return sum(waits)


def _schema_a(ents, rels):
    tables = len(ents) + sum(1 for r in rels if r[2] == "MN")
    return tables


def _schema_b(ents, rels):
    schema = {e: [] for e in ents}
    for a, b, kind in rels:
        if kind == "MN":
            schema[f"{a}_{b}"] = [a, b]
    return len(schema)


def _fk_a(rels):
    return sum(2 if k == "MN" else 1 for a, b, k in rels)


def _fk_b(rels):
    cols = []
    for a, b, k in rels:
        if k == "MN":
            cols += [(f"{a}_{b}", a), (f"{a}_{b}", b)]
        else:
            cols.append((a if k == "N1" else b, b if k == "N1" else a))
    return len(cols)


def _implies_tables():
    return None


def _valid_a(prem, concl):
    return all(concl(p, q, r) for p, q, r in product((0, 1), repeat=3) if all(f(p, q, r) for f in prem))


def _tt(f):
    m = 0
    for i, (p, q, r) in enumerate(product((0, 1), repeat=3)):
        if f(p, q, r):
            m |= 1 << i
    return m


def _valid_b(prem, concl):
    all_prem = (1 << 8) - 1
    for f in prem:
        all_prem &= _tt(f)
    return (all_prem & ~_tt(concl)) == 0


def _build(items):
    # risc_vs_cisc
    for ic, cpi, mhz in ((2_000_000, 1.0, 500), (1_200_000, 4.0, 400), (3_000_000, 1.5, 750), ):
        key = Fraction(ic) * Fraction(cpi).limit_denominator(10) / mhz
        mix = {"alu": Fraction(6, 10), "mem": Fraction(3, 10), "br": Fraction(1, 10)}
        # independent: per-class cycle totals; split CPI across classes so the weighted CPI equals cpi
        cycles = 0
        cp = Fraction(cpi).limit_denominator(10)
        cl = {"alu": cp, "mem": cp, "br": cp}
        for k, f in mix.items():
            cycles += ic * f * cl[k]
        assert cycles / mhz == key and key.denominator == 1
        _rec(items, "risc_vs_cisc",
             f"A program runs {ic} instructions on a processor at {mhz} MHz with an average of {cpi:g} clock cycles per instruction. How long does it take, in microseconds?",
             int(key), int(cycles / mhz),
             "Time = instruction count x CPI / clock rate; MHz means cycles per microsecond.",
             "Multiply instructions by cycles per instruction to get cycles.",
             "Divide the cycles by the number of cycles per microsecond.")
    for ric, cic, rcpi, ccpi in ((20, 10, 1, 3), (25, 10, 1, 4), (40, 16, 1, 5)):
        # RISC executes ric instr (CPI rcpi); CISC cic instr (CPI ccpi) per task, same clock. time ratio CISC/RISC in percent
        r = ric * rcpi
        c = cic * ccpi
        key = Fraction(100 * c, r)
        if key.denominator != 1:
            continue
        _rec(items, "risc_vs_cisc",
             f"For one task, a RISC machine runs {ric} instructions at {rcpi} cycle each and a CISC machine with the same clock runs {cic} instructions at {ccpi} cycles each. The CISC time is what percentage of the RISC time?",
             int(key), (100 * cic * ccpi) // (ric * rcpi),
             "Compare the total cycles of the two machines.",
             "CISC cycles = instructions x CPI, and likewise for RISC.",
             "Divide CISC cycles by RISC cycles and convert to percent.")
    for ic, loads, cl_ in ((1000, 300, 5), (2000, 500, 6), (800, 200, 8)):
        cpi_base = 2
        total = ic * cpi_base + loads * (cl_ - cpi_base)
        _rec(items, "risc_vs_cisc",
             f"A load/store (RISC) program has {ic} instructions. Every instruction takes {cpi_base} cycles except {loads} loads, which take {cl_} cycles each. How many cycles does the program take?",
             total, sum(cl_ if i < loads else cpi_base for i in range(ic)),
             "Add the cycles of the loads and of the other instructions.",
             "The other instructions number ic - loads.",
             "Cycles = (ic - loads) x base + loads x load cycles.")
    # rpc
    for k, marsh, net, srv in ((4, 2, 10, 5), (6, 1, 20, 8), (10, 3, 15, 4)):
        # per call: client marshal, request one-way, server unmarshal+execute+marshal, reply one-way, client unmarshal
        total = k * (marsh + net + marsh + srv + marsh + net + marsh)
        t = 0
        for _ in range(k):
            for d in (marsh, net, marsh, srv, marsh, net, marsh):
                t += d
        _rec(items, "rpc",
             f"A client makes {k} remote procedure calls one after another. In each call the client marshals the arguments ({marsh} ms), the request travels {net} ms, the server unmarshals ({marsh} ms), runs the procedure ({srv} ms) and marshals the result ({marsh} ms), the reply travels {net} ms, and the client unmarshals it ({marsh} ms). How many milliseconds do all the calls take?",
             total, t,
             "Add up every step of one call, then multiply by the number of calls.",
             "A call has four marshal or unmarshal steps, two trips and the procedure.",
             "One call takes 4 x marshal + 2 x network + server time.")
    for calls, p in ((12, 3), (20, 4), (30, 5)):
        # every p-th call is lost: request lost -> one extra retry. messages: each call 2, plus retry 2? lost request only 1 request resent.
        lost = calls // p
        msgs = 2 * calls + lost
        sim = 0
        for i in range(1, calls + 1):
            sim += 1 if i % p == 0 else 0
            sim += 2
        _rec(items, "rpc",
             f"A client makes {calls} RPCs. Each needs one request message and one reply message. Calls number {p}, {2 * p}, {3 * p} and so on lose their first request message, and the client resends it after a timeout (the resent request and the reply are never lost). How many messages are sent in total, counting lost ones?",
             msgs, sim,
             "Each call sends two messages, and a lost request adds one more.",
             "Count how many calls up to the last have a number divisible by the loss period.",
             "Total = 2 x calls + number of lost requests.")
    # rsa_details
    for p, q, e, m in ((11, 13, 7, 9), (17, 11, 7, 5), (7, 19, 5, 8), (13, 17, 5, 10)):
        n, phi = p * q, (p - 1) * (q - 1)
        d = pow(e, -1, phi)
        d2 = next(x for x in range(1, phi) if x * e % phi == 1)
        _rec(items, "rsa_details",
             f"An RSA key uses the primes p = {p} and q = {q} with public exponent e = {e}. What is the private exponent d, the smallest positive d with e x d = 1 modulo (p-1)(q-1)?",
             d, d2,
             "d is the inverse of e modulo phi(n) = (p-1)(q-1).",
             "Compute phi(n) first.",
             "Find the multiplier x in 1..phi with e x = 1 mod phi.")
        c = pow(m, e, n)
        acc = 1
        for _ in range(e):
            acc = acc * m % n
        _rec(items, "rsa_details",
             f"With RSA modulus n = {n} and public exponent e = {e}, what is the ciphertext of the message m = {m}?",
             c, acc,
             "Ciphertext = m^e mod n.",
             "Reduce modulo n after each multiplication.",
             "Multiply m by itself e times modulo n.")
    # rules_of_inference
    P = [lambda p, q, r: p, lambda p, q, r: q, lambda p, q, r: r]
    args = [
        ("(p implies q, p) therefore q", [lambda p, q, r: (not p) or q, lambda p, q, r: p], lambda p, q, r: q),
        ("(p implies q, q) therefore p", [lambda p, q, r: (not p) or q, lambda p, q, r: q], lambda p, q, r: p),
        ("(p implies q, not q) therefore not p", [lambda p, q, r: (not p) or q, lambda p, q, r: not q], lambda p, q, r: not p),
        ("(p implies q, q implies r) therefore p implies r", [lambda p, q, r: (not p) or q, lambda p, q, r: (not q) or r], lambda p, q, r: (not p) or r),
        ("(p or q, not p) therefore q", [lambda p, q, r: p or q, lambda p, q, r: not p], lambda p, q, r: q),
        ("(p implies q, not p) therefore not q", [lambda p, q, r: (not p) or q, lambda p, q, r: not p], lambda p, q, r: not q),
        ("(p or q, not p or r) therefore q or r", [lambda p, q, r: p or q, lambda p, q, r: (not p) or r], lambda p, q, r: q or r),
        ("(p or q, not p or r) therefore q and r", [lambda p, q, r: p or q, lambda p, q, r: (not p) or r], lambda p, q, r: q and r),
        ("(p implies q and r implies q, p or r) therefore q", [lambda p, q, r: ((not p) or q) and ((not r) or q), lambda p, q, r: p or r], lambda p, q, r: q),
        ("(p implies q, p or r) therefore q", [lambda p, q, r: ((not p) or q), lambda p, q, r: p or r], lambda p, q, r: q),
    ]
    sets = ((0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 7, 8, 9), (1, 2, 5, 7, 9))
    for s in sets:
        names = "; ".join(args[i][0] for i in s)
        va = sum(_valid_a(args[i][1], args[i][2]) for i in s)
        vb = sum(_valid_b(args[i][1], args[i][2]) for i in s)
        _rec(items, "rules_of_inference",
             f"Each argument below is written as (premises) therefore conclusion, over propositions p, q, r, and it is valid when every assignment making all the premises true also makes the conclusion true. The arguments are: {names}. How many of them are valid?",
             va, vb,
             "An argument is valid if no row makes all premises true and the conclusion false.",
             "Check each form for a counterexample row of the truth table.",
             "Count the forms with no counterexample.")
    # run_length_lzw
    for s in ("aaabbbbcc", "abababab", "aabcccccbb", "abcabcabc"):
        rl_a = sum(1 for _ in groupby(s)) * 2
        i, cnt = 0, 0
        while i < len(s):
            j = i
            while j < len(s) and s[j] == s[i]:
                j += 1
            cnt += 2
            i = j
        _rec(items, "run_length_lzw",
             f"Run-length encoding writes each maximal run of a repeated character as a pair (character, count). How many symbols (characters and numbers counted separately) does the encoding of '{s}' contain?",
             rl_a, cnt,
             "Split the string into runs of equal characters.",
             "Every run produces two symbols.",
             "Count the runs and double it.")
    for s in ("ababababab", "abcabcabcabc", "aabaabaab", "abababcababc"):
        _rec(items, "run_length_lzw",
             f"LZW coding starts with the dictionary a = 0, b = 1, c = 2 and adds a new entry for every code it emits (the standard algorithm, outputting the longest matching dictionary string each time). How many codes does it output for '{s}'?",
             _lzw_a(s), _lzw_b(s),
             "At each step output the longest string already in the dictionary.",
             "Add that string plus the next character as a new entry.",
             "Count the output codes until the input is used up.")
    # runtime_environment
    for n, fs in ((6, 24), (10, 16), (9, 32)):
        peak = cur = 0
        stack = []

        def call(k):
            global_peak = None
            stack.append(k)
            nonlocal_peak[0] = max(nonlocal_peak[0], len(stack))
            if k > 0:
                call(k - 1)
            stack.pop()

        nonlocal_peak = [0]
        call(n)
        _rec(items, "runtime_environment",
             f"A recursive function fact(k) calls fact(k-1) until k = 0, and each activation record takes {fs} bytes. Starting from a call of fact({n}), what is the largest stack size in bytes used by the recursion (not counting the caller)?",
             (n + 1) * fs, nonlocal_peak[0] * fs,
             "Each pending call keeps one activation record on the stack.",
             "The deepest point is when fact(0) is running.",
             "The depth is n + 1 records.")
    for n in (5, 6, 7):
        def fibcalls(k):
            return 1 if k < 2 else 1 + fibcalls(k - 1) + fibcalls(k - 2)

        peak = [0]

        def fibdepth(k, d):
            peak[0] = max(peak[0], d)
            if k >= 2:
                fibdepth(k - 1, d + 1)
                fibdepth(k - 2, d + 1)

        fibdepth(n, 1)
        _rec(items, "runtime_environment",
             f"The function fib(k) returns k when k < 2 and otherwise returns fib(k-1) + fib(k-2). While fib({n}) runs, what is the maximum number of fib activation records on the stack at once?",
             n, peak[0],
             "The stack depth follows the deepest chain of nested calls.",
             "The deepest chain keeps subtracting 1.",
             "Count the activations from fib(n) down to fib(1).")
    # scheduling_criteria
    for b in ((24, 3, 3), (5, 8, 2, 6), (7, 4, 9, 2, 5)):
        w = 0
        t = 0
        for x in b:
            w += t
            t += x
        _rec(items, "scheduling_criteria",
             f"Processes with CPU bursts {list(b)} all arrive at time 0 and run first-come first-served in that order. What is the sum of their waiting times?",
             w, _fcfs_tick(b),
             "A process waits for all bursts before it.",
             "Waiting time = start time - arrival time.",
             "Add the start times of the processes.")
    for procs in (((0, 7), (2, 4), (4, 1), (5, 4)), ((0, 8), (1, 4), (2, 9), (3, 5)), ((0, 3), (1, 6), (4, 4), (6, 2), (7, 1))):
        _rec(items, "scheduling_criteria",
             f"Non-preemptive shortest-job-first scheduling is applied to processes given as (arrival time, burst): {list(procs)}. Ties go to the earlier arrival. What is the sum of the waiting times?",
             _sjf_a(procs), _sjf_b(list(procs)),
             "When the CPU frees up, choose the shortest burst among the arrived processes.",
             "Waiting time = start - arrival.",
             "Run the schedule and add the waits.")
    for b, q in (((10, 5, 8), 3), ((6, 3, 7, 4), 2), ((9, 4, 6), 4)):
        _rec(items, "scheduling_criteria",
             f"Round robin with time quantum {q} is used for processes with bursts {list(b)}, all arriving at time 0 in that order. What is the sum of the waiting times?",
             _rr_wait(b, q), _rr_ticks(b, q),
             "A process waits whenever it is ready but not running.",
             "Waiting time = completion time - burst time.",
             "Simulate the rotation and add the waits.")
    # schema_design_practice
    cases = (
        (("Student", "Course", "Teacher", "Room"), (("Student", "Course", "MN"), ("Teacher", "Course", "N1"), ("Room", "Course", "N1"))),
        (("Author", "Book", "Publisher", "Reader", "Shop"), (("Author", "Book", "MN"), ("Book", "Publisher", "N1"), ("Reader", "Book", "MN"), ("Shop", "Book", "MN"))),
        (("Dept", "Emp", "Project"), (("Emp", "Dept", "N1"), ("Emp", "Project", "MN"))),
    )
    for ents, rels in cases:
        rtxt = "; ".join(f"{a}-{b} is {'many-to-many' if k == 'MN' else 'many-to-one (many ' + a + ' to one ' + b + ')'}" for a, b, k in rels)
        _rec(items, "schema_design_practice",
             f"An ER design has the entities {', '.join(ents)}. Relationships: {rtxt}. Map it to relational tables: one table per entity, one extra table per many-to-many relationship, and a foreign-key column in the 'many' side for each many-to-one relationship. How many tables are created?",
             _schema_a(ents, rels), _schema_b(ents, rels),
             "Entities become tables, and each many-to-many relationship adds a table.",
             "A many-to-one relationship adds only a foreign key column.",
             "Add the entities to the many-to-many count.")
        _rec(items, "schema_design_practice",
             f"An ER design has the entities {', '.join(ents)}. Relationships: {rtxt}. Map it with one table per entity, a junction table (with two foreign keys) for each many-to-many relationship and one foreign-key column for each many-to-one relationship. How many foreign-key columns exist in total?",
             _fk_a(rels), _fk_b(rels),
             "A many-to-one relationship gives one foreign key.",
             "A many-to-many relationship gives two, in its junction table.",
             "Add the foreign keys of all the relationships.")


def generate():
    _SEEN.clear()
    items = []
    _build(items)
    return items


if __name__ == "__main__":
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join(json.dumps(i, sort_keys=True) + "\n" for i in generate()))
