"""Numeric, independently checked quick items for v42 chunk 40."""

import json
import math
import random
import re
from decimal import ROUND_HALF_UP, Decimal
from fractions import Fraction
from itertools import combinations, permutations, product
from math import comb, factorial, gcd, isqrt
from pathlib import Path

FAMILY = "quick_v42_c40"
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


def _sh_sched(refs):
    busy, t, last = set(), 0, 0
    for r in refs:
        t += 1
        while t in busy:
            t += 1
        if r:
            busy.add(t + 3)
        last = t
    return last + 4


def _sh_cycles(refs):
    # cycle-by-cycle: stage 0 = IF, 1 = ID, 2 = EX, 3 = MEM, 4 = WB
    n = len(refs)
    flight = []          # list of [instr index, stage]
    nxt, cycle, done = 0, 0, 0
    while done < n:
        cycle += 1
        mem_busy = any(st == 3 and refs[i] for i, st in flight)
        # advance in-flight instructions
        newf = []
        for i, st in flight:
            if st < 4:
                newf.append([i, st + 1])
                if st + 1 == 4:
                    done += 1
        flight = newf
        mem_busy = any(st == 3 and refs[i] for i, st in flight)
        if nxt < n and not mem_busy:
            flight.append([nxt, 0])
            nxt += 1
    return cycle


def _sp_cycles(N, w, k):
    cyc, i = 0, 0
    while i < N:
        i += w
        cyc += 1
    return cyc + k - 1


def _sp_dep_a(N, w, dep):
    issue, c, slots = [], 1, 0
    for i in range(N):
        if slots == w or (i in dep and issue and issue[-1] == c):
            c += 1
            slots = 0
        issue.append(c)
        slots += 1
    return issue[-1]


def _sp_dep_b(N, w, dep):
    cyc = {}
    prev = 0
    for i in range(N):
        e = 1 if i == 0 else prev
        if i in dep:
            e = prev + 1
        while cyc.get(e, 0) >= w:
            e += 1
        cyc[e] = cyc.get(e, 0) + 1
        prev = e
    return max(cyc)


def _live_a(events):
    scopes = [set()]
    best = 0
    for ev in events:
        if ev == "{":
            scopes.append(set())
        elif ev == "}":
            scopes.pop()
        else:
            scopes[-1].add(ev)
        best = max(best, sum(len(s) for s in scopes))
    return best


def _live_b(events):
    table, depth, best = [], 0, 0
    for ev in events:
        if ev == "{":
            depth += 1
        elif ev == "}":
            table = [(n, d) for n, d in table if d < depth]
            depth -= 1
        else:
            if (ev, depth) not in table:
                table.append((ev, depth))
        best = max(best, len(table))
    return best


def _lookup_steps(events, q):
    scopes = [set()]
    for ev in events:
        if ev == "{":
            scopes.append(set())
        elif ev == "}":
            scopes.pop()
        else:
            scopes[-1].add(ev)
    steps = 0
    for s in reversed(scopes):
        steps += 1
        if q in s:
            return steps
    return None


def _lookup_b(events, q):
    depth, decl = 0, []
    for ev in events:
        if ev == "{":
            depth += 1
        elif ev == "}":
            decl = [(n, d) for n, d in decl if d < depth]
            depth -= 1
        else:
            decl.append((ev, depth))
    ds = [d for n, d in decl if n == q]
    return depth - max(ds) + 1 if ds else None


def _catalan_rec(n, memo={}):
    if n == 0:
        return 1
    if n not in memo:
        memo[n] = sum(_catalan_rec(i) * _catalan_rec(n - 1 - i) for i in range(n))
    return memo[n]


def _build(items):
    # structural_hazards
    for refs in ([0, 1, 0, 0, 0, 0, 0, 0], [1, 1, 0, 0, 1, 0, 0, 0, 0, 0], [0, 0, 1, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0]):
        names = " ".join("M" if r else "A" for r in refs)
        _rec(items, "structural_hazards",
             f"A 5-stage pipeline (IF, ID, EX, MEM, WB) has one memory shared by instruction fetch and data access, with no other hazards. When an instruction is in MEM, the fetch of the next instruction waits one cycle (a bubble). The program is {names}, where M is a load or store (uses MEM) and A is an ALU instruction. In which cycle does the last instruction finish, if the first instruction is fetched in cycle 1?",
             _sh_sched(refs), _sh_cycles(refs),
             "A memory instruction in MEM blocks the fetch in that cycle.",
             "Each bubble delays all the later instructions by one cycle.",
             "Count the cycles of the pipeline with the bubbles inserted.")
    for n, f in ((1000, 3), (200, 5), (600, 4)):
        refs = [1 if i % f == 0 else 0 for i in range(n)]
        _rec(items, "structural_hazards",
             f"A machine with a single memory port for instructions and data stalls the pipeline for one cycle for every load or store (one stall per load or store). A program has {n} instructions, every {f}th of which is a load or store, starting with the first. Ignoring the pipeline fill time, how many extra stall cycles does the program suffer?",
             -(-n // f), sum(refs),
             "One stall per memory instruction.",
             "Count the instructions at positions 1, 1 + f, 1 + 2f, ....",
             "Divide the instructions by f and round up.")
    # structural_induction_recursion
    for a0, c, d, n in ((1, 2, 3, 6), (5, 3, 1, 5), (2, 4, -2, 6)):
        seq = a0
        for _ in range(n):
            seq = c * seq + d
        closed = c ** n * (a0 + Fraction(d, c - 1)) - Fraction(d, c - 1)
        _rec(items, "structural_induction_recursion",
             f"A sequence is defined recursively by a(0) = {a0} and a(k) = {c} a(k-1) + ({d}) for k > 0. What is a({n})?",
             int(closed), seq,
             "Apply the recursive rule step by step.",
             "Each term uses the one before it.",
             "Compute a(1), a(2), ... up to the one asked.")
    for n in (4, 6, 8):
        _rec(items, "structural_induction_recursion",
             f"Binary trees are defined recursively: the empty tree is a binary tree, and a node with a left and a right binary tree is a binary tree. How many different binary trees have exactly {n} nodes?",
             comb(2 * n, n) // (n + 1), _catalan_rec(n),
             "Split the nodes between the left and right subtrees.",
             "With n nodes, one is the root and the rest are shared by the subtrees.",
             "Sum the products of the counts over all splits.")
    # superpipelining
    for k, m, N, t in ((5, 2, 100, 10), (6, 3, 200, 12), (4, 4, 50, 8)):
        cyc = 0
        # cycle simulation: first instruction needs k*m cycles, then one finishes per cycle
        for i in range(N):
            cyc = k * m if i == 0 else cyc + 1
        _rec(items, "superpipelining",
             f"A scalar pipeline has {k} stages and a {t} ns clock. A superpipelined version splits every stage into {m} equal parts, so it has {k * m} stages and a clock of {t}/{m} ns. How many ns does it take to execute {N} independent instructions (one issued per clock, no stalls)?",
             (k * m + N - 1) * t // m, cyc * t // m,
             "Time = (stages + instructions - 1) x clock period.",
             "The new clock period is the old one divided by m.",
             "Use k x m stages in the formula.")
    # superscalar
    for N, w, k in ((100, 2, 5), (97, 4, 6), (1000, 3, 5)):
        _rec(items, "superscalar",
             f"A {w}-issue superscalar processor with a {k}-stage pipeline issues up to {w} independent instructions per cycle, with no stalls. How many cycles does it take to finish {N} independent instructions?",
             -(-N // w) + k - 1, _sp_cycles(N, w, k),
             "The issue cycles are the instructions divided by the width, rounded up.",
             "Add the pipeline fill time.",
             "Cycles = ceil(N / w) + k - 1.")
    for N, w, dep in ((8, 2, {1, 3, 5, 7}), (9, 4, {3, 6}), (10, 3, {2, 5, 8})):
        _rec(items, "superscalar",
             f"A {w}-issue in-order superscalar processor issues instructions 0 to {N - 1} in program order, at most {w} per cycle, and an instruction cannot issue in the same cycle as the one before it if it depends on it. Instructions {sorted(dep)} each depend on the previous instruction. In how many cycles are all the instructions issued?",
             _sp_dep_a(N, w, dep), _sp_dep_b(N, w, dep),
             "Fill each cycle with up to w instructions in order.",
             "A dependent instruction must wait for the next cycle.",
             "Start a new cycle when the slots are full or a dependence blocks.")
    # symbol_tables
    progs = (
        ["a", "b", "{", "a", "c", "{", "d", "}", "e", "}", "f"],
        ["x", "{", "y", "z", "{", "x", "y", "{", "w", "}", "}", "}"],
        ["p", "{", "q", "}", "{", "r", "s", "t", "}", "u", "{", "v", "}"],
    )
    for ev in progs:
        txt = " ".join(ev)
        _rec(items, "symbol_tables",
             f"A compiler keeps a symbol table with one scope for each pair of braces. The program declares names and opens and closes blocks in this order: {txt}. An opening brace starts a new scope; a closing brace discards all the names of the innermost scope, and each letter declares a new name in the innermost scope. What is the largest number of entries in the table at any moment?",
             _live_a(ev), _live_b(ev),
             "Entries leave the table when their block closes.",
             "Track the table size after each token.",
             "Take the maximum.")
    for ev, q in ((progs[0], "b"), (["x", "{", "y", "{", "z", "{", "w"], "x"), (["x", "{", "y", "{", "z", "{", "w"], "z")):
        _rec(items, "symbol_tables",
             f"A symbol table is a stack of scopes. A name is looked up from the innermost scope outwards and each scope searched counts as one step. After this sequence (a letter declares a name in the innermost scope, an opening brace starts a scope and a closing brace ends one): {' '.join(ev)}, how many scopes are searched to find the name {q} (counting the scope where it is found)?",
             _lookup_steps(ev, q), _lookup_b(ev, q),
             "Start with the innermost open scope.",
             "Move outwards one scope at a time.",
             "Count the scopes up to and including the one with the name.")
    # symmetric_crypto_basics
    for L in (15, 16, 100, 257):
        _rec(items, "symmetric_crypto_basics",
             f"A message of {L} bytes is encrypted with a 16-byte block cipher in CBC mode with PKCS#7 padding (1 to 16 padding bytes, always at least one), and the random 16-byte IV is sent in front of the ciphertext. How many bytes are sent in total?",
             (L // 16 + 1) * 16 + 16, 16 + next(b * 16 for b in range(1, 100) if b * 16 >= L + 1),
             "Padding always adds at least one byte.",
             "Round the padded length up to a multiple of 16.",
             "Add the 16-byte IV.")
    for blocks in (["A", "B", "A", "C", "B", "A"], ["x", "x", "x", "y"], ["p", "q", "r", "s", "p", "q", "r", "s", "t"]):
        _rec(items, "symmetric_crypto_basics",
             f"A plaintext consists of 16-byte blocks labelled {blocks} (equal labels mean equal blocks). It is encrypted in ECB mode with one key. How many different ciphertext blocks appear?",
             len(set(blocks)), len({b: 1 for b in blocks}),
             "ECB encrypts each block independently with the same key.",
             "Equal plaintext blocks give equal ciphertext blocks.",
             "Count the distinct labels.")
    for kb in (128, 192, 256):
        nk = kb // 32
        nr = nk + 6
        _rec(items, "symmetric_crypto_basics",
             f"AES with a {kb}-bit key uses Nr = Nk + 6 rounds, where Nk is the number of 32-bit key words, and it needs one 16-byte round key before the first round and one for each round. How many bytes of round keys are generated in total?",
             (nr + 1) * 16, sum(16 for _ in range(nr + 1)),
             "Find Nk and then the number of rounds.",
             "There are Nr + 1 round keys.",
             "Multiply by 16 bytes.")
    # system_calls_dual_mode
    for size, buf in ((10000, 4096), (65536, 1024), (500, 128)):
        reads = 0
        left = size
        while left > 0:
            left -= min(buf, left)
            reads += 1
        total_calls = 2 + 2 * reads + 1       # open source, open dest, reads and writes, close
        _rec(items, "system_calls_dual_mode",
             f"A program copies a {size}-byte file by calling open() on the source, open() on the destination, then read() and write() in a loop with a {buf}-byte buffer until all the bytes are copied, and finally one close() (only the destination is closed). Every system call switches from user mode to kernel mode and back, which counts as 2 mode switches. How many mode switches occur in total?",
             2 * (3 + 2 * -(-size // buf)), 2 * total_calls,
             "Count the system calls first.",
             "Each loop pass makes one read and one write.",
             "Multiply the number of calls by 2.")
    for n, per in ((50, 3), (120, 2), (400, 1)):
        _rec(items, "system_calls_dual_mode",
             f"A loop runs {n} times and in each pass it makes {per} system calls and does ordinary computation in user mode. Each system call enters the kernel once and returns to user mode once. How many times does the CPU enter kernel mode during the loop?",
             n * per, sum(per for _ in range(n)),
             "Each system call enters kernel mode once.",
             "Count the calls in total.",
             "Multiply the passes by the calls per pass.")


def generate():
    _SEEN.clear()
    items = []
    _build(items)
    return items


if __name__ == "__main__":
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join(json.dumps(i, sort_keys=True) + "\n" for i in generate()))
