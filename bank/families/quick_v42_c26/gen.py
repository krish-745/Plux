"""Numeric, independently checked quick items for v42 chunk 26."""

import json
from itertools import combinations, permutations, product
from math import comb, factorial, gcd, isqrt
from pathlib import Path

FAMILY = "quick_v42_c26"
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
from fractions import Fraction


def _reach_bfs(g, roots):
    seen, q = set(roots), list(roots)
    while q:
        u = q.pop(0)
        for v in g.get(u, ()):
            if v not in seen:
                seen.add(v)
                q.append(v)
    return seen


def _reach_dfs(g, roots):
    seen = set()

    def go(u):
        if u in seen:
            return
        seen.add(u)
        for v in g.get(u, ()):
            go(v)

    for r in roots:
        go(r)
    return seen


def _interleavings(counts):
    """All distinct interleavings of sequences with the given lengths (as thread-id tuples)."""
    if sum(counts) == 0:
        return [()]
    out = []
    for t, c in enumerate(counts):
        if c:
            nxt = list(counts)
            nxt[t] -= 1
            out += [(t,) + rest for rest in _interleavings(nxt)]
    return out


def _probe_lin(h, i, m, key):
    return (h + i) % m


def _probe_quad(h, i, m, key):
    return (h + i * i) % m


def _probe_dbl(h, i, m, key):
    return (h + i * (7 - key % 7)) % m


def _insert_list(keys, m, probe):
    table, probes = [None] * m, 0
    for k in keys:
        i = 0
        while True:
            probes += 1
            pos = probe(k % m, i, m, k)
            if table[pos] is None:
                table[pos] = k
                break
            i += 1
    return probes


def _insert_dict(keys, m, probe):
    table, probes = {}, 0
    for k in keys:
        pos_seq = (probe(k % m, i, m, k) for i in range(10 * m))
        for pos in pos_seq:
            probes += 1
            if pos not in table:
                table[pos] = k
                break
    return probes


def _run(prog, env):
    kind = prog[0]
    if kind == "seq":
        n = 0
        for p in prog[1:]:
            n += _run(p, env)
        return n
    if kind == "assign":
        env[prog[1]] = prog[2](env)
        return 1
    if kind == "while":
        n = 0
        while prog[1](env):
            n += _run(prog[2], env)
        return n


def _build(items):
    # object_lifecycle_memory
    heaps = (
        ({"a": ["b", "c"], "b": ["d"], "c": [], "d": ["b"], "e": ["f"], "f": [], "g": ["g"]}, ["a"]),
        ({"r": ["x"], "x": ["y"], "y": ["z"], "z": [], "p": ["q"], "q": ["p"], "s": []}, ["r", "s"]),
        ({"m": ["n", "o"], "n": ["o"], "o": ["m"], "t": ["u"], "u": ["v"], "v": ["t"], "w": []}, ["m"]),
    )
    for g, roots in heaps:
        total = len(g)
        a, b = _reach_bfs(g, roots), _reach_dfs(g, roots)
        assert a == b
        _rec(items, "object_lifecycle_memory",
             f"A heap's references (object: objects it points to) are {g} and the roots are {roots}. A mark-sweep collector runs. How many objects are freed?",
             total - len(a), total - len(b),
             "Mark everything reachable from the roots; sweep the rest.",
             "Cycles unreachable from the roots are still garbage.",
             "Count the unmarked objects.")
    # oop_multithreading
    for a, b in ((3, 3), (4, 2), (5, 4)):
        _rec(items, "oop_multithreading",
             f"Thread 1 executes {a} atomic steps and thread 2 executes {b} atomic steps, each in program order. How many distinct interleavings of the steps are possible?",
             math.comb(a + b, a), len(set(_interleavings([a, b]))),
             "Choose which positions of the combined sequence belong to thread 1.",
             "Order inside each thread is fixed.",
             "Compute the binomial coefficient C(a + b, a).")
    for n in (2, 3, 4):
        good = 0
        for order in _interleavings([2] * n):
            x, regs, seen = 0, {}, [0] * n
            for t in order:
                if seen[t] == 0:
                    regs[t] = x
                else:
                    x = regs[t] + 1
                seen[t] += 1
            good += x == n
        _rec(items, "oop_multithreading",
             f"{n} threads each run an unsynchronised increment of a shared counter that starts at 0: first a read into a local variable, then a write of local + 1. Counting every interleaving of the {2 * n} steps (each thread's read comes before its write), how many interleavings end with the counter equal to {n}?",
             math.factorial(n), good,
             "The result is correct only if no thread's read-write pair is interleaved with another's write.",
             "Each thread's read and write must be adjacent in effect.",
             "Count the orders in which the threads run one after another.")
    # open_addressing
    for keys, m in (([10, 22, 31, 4, 15, 28], 11), ([5, 16, 27, 38, 49], 11), ([7, 18, 29, 40, 51, 62], 13)):
        _rec(items, "open_addressing",
             f"Keys {keys} are inserted in order into an empty hash table of size {m} with h(k) = k mod {m} and linear probing. How many table slots are examined in total during all insertions?",
             _insert_list(keys, m, _probe_lin), _insert_dict(keys, m, _probe_lin),
             "Each insertion examines slots until it finds an empty one.",
             "Linear probing tries h(k), h(k)+1, ...",
             "Add up the probes for each key.")
    for keys, m in (([10, 22, 31, 4, 15], 11), ([14, 25, 36, 47, 58], 11), ([9, 22, 35, 48, 61], 13)):
        _rec(items, "open_addressing",
             f"Keys {keys} are inserted in order into an empty hash table of size {m} using double hashing: slot i of the probe sequence is (k mod {m} + i*(7 - k mod 7)) mod {m}. How many slots are examined in total?",
             _insert_list(keys, m, _probe_dbl), _insert_dict(keys, m, _probe_dbl),
             "The step size depends on the key.",
             "Probe 0 is the home slot.",
             "Follow each key's probe sequence until an empty slot is found.")
    # operational_semantics
    progs = (
        ("x := 5; y := 1; while x > 0 do (y := y * x; x := x - 1)", ("seq", ("assign", "x", lambda e: 5), ("assign", "y", lambda e: 1),
         ("while", lambda e: e["x"] > 0, ("seq", ("assign", "y", lambda e: e["y"] * e["x"]), ("assign", "x", lambda e: e["x"] - 1)))),
         "y", lambda: math.factorial(5)),
        ("x := 6; s := 0; while x > 0 do (s := s + x; x := x - 1)", ("seq", ("assign", "x", lambda e: 6), ("assign", "s", lambda e: 0),
         ("while", lambda e: e["x"] > 0, ("seq", ("assign", "s", lambda e: e["s"] + e["x"]), ("assign", "x", lambda e: e["x"] - 1)))),
         "s", lambda: sum(range(1, 7))),
        ("a := 1; n := 0; while a < 100 do (a := a * 3; n := n + 1)", ("seq", ("assign", "a", lambda e: 1), ("assign", "n", lambda e: 0),
         ("while", lambda e: e["a"] < 100, ("seq", ("assign", "a", lambda e: e["a"] * 3), ("assign", "n", lambda e: e["n"] + 1)))),
         "n", lambda: next(k for k in range(1, 20) if 3 ** k >= 100)),
    )
    for text, ast, var, expect in progs:
        env = {}
        _run(ast, env)
        _rec(items, "operational_semantics",
             f"Evaluate the WHILE program: {text}. Starting from an empty state, what is the final value of {var}?",
             env[var], expect(),
             "Apply the small-step rules for assignment, sequence and while.",
             "The loop unfolds while its condition holds.",
             "Trace the variables through each iteration.")
    for text, ast, var, expect in progs:
        env = {}
        steps = _run(ast, env)
        _rec(items, "operational_semantics",
             f"Evaluate the WHILE program: {text}. How many assignment statements are executed in total before the program terminates?",
             steps, 2 + {0: 5, 1: 6, 2: 5}[progs.index((text, ast, var, expect))] * 2,
             "Count the two initial assignments plus the loop body assignments per iteration.",
             "Each iteration runs two assignments.",
             "Multiply the iteration count by two and add the initial assignments.")
    # os_objectives
    for q, s in ((90, 10), (40, 10), (95, 5)):
        u = Fraction(q * 100, q + s)
        assert u.denominator == 1
        _rec(items, "os_objectives",
             f"A time-sharing scheduler uses a {q} ms quantum and spends {s} ms on each context switch. What percentage of CPU time does useful work (assume every quantum is fully used)?",
             int(u), q * 100 // (q + s),
             "Useful fraction = quantum / (quantum + switch cost).",
             "Each cycle has one quantum and one switch.",
             "Compute q/(q+s) and convert to a percentage.")
    for n, s in ((500, 8), (1200, 5), (90, 25)):
        _rec(items, "os_objectives",
             f"A system performs {n} context switches per second and each costs {s} microseconds. How many microseconds of every second are lost to context switching?",
             n * s, sum(s for _ in range(n)),
             "Total overhead is count times cost.",
             "Both numbers are per second.",
             "Multiply the two.")
    # os_types
    for periods in ((4, 6, 10), (5, 8, 20), (3, 7, 14)):
        H = math.lcm(*periods)
        brute = next(t for t in range(1, 10 ** 5) if all(t % p == 0 for p in periods))
        _rec(items, "os_types",
             f"A real-time system has periodic tasks with periods {list(periods)} ms, all released together at time 0. After how many ms do all three release at the same instant again (the hyperperiod)?",
             H, brute,
             "The hyperperiod is the least common multiple of the periods.",
             "Find the smallest time that is a multiple of every period.",
             "Take the LCM.")
    for periods in ((4, 6, 12), (5, 10, 20), (3, 6, 9)):
        H = math.lcm(*periods)
        rel = sum(H // p for p in periods)
        brute = sum(1 for t in range(H) for p in periods if t % p == 0)
        _rec(items, "os_types",
             f"Periodic tasks with periods {list(periods)} ms are all released at time 0. How many job releases occur in the interval from 0 up to (not including) the hyperperiod?",
             rel, brute,
             "Each task releases H/period jobs per hyperperiod.",
             "Compute the LCM of the periods first.",
             "Add H divided by each period.")
    # osi_tcpip_layers
    for msg, mss in ((10000, 1460), (4500, 1000), (65535, 1460)):
        frames = -(-msg // mss)
        left, cnt = msg, 0
        while left > 0:
            left -= min(left, mss)
            cnt += 1
        _rec(items, "osi_tcpip_layers",
             f"An application sends {msg} bytes over TCP with a maximum segment size of {mss} bytes of data. How many segments are needed?",
             frames, cnt,
             "Divide the data by the MSS and round up.",
             "The last segment can be shorter.",
             "Round the quotient up.")
    for msg, mss in ((3000, 1000), (2920, 1460), (5000, 1500)):
        segs = -(-msg // mss)
        total = msg + segs * (20 + 20 + 18)
        wire = 0
        left = msg
        while left > 0:
            payload = min(left, mss)
            wire += payload + 20 + 20 + 18
            left -= payload
        _rec(items, "osi_tcpip_layers",
             f"{msg} bytes are sent in TCP segments of at most {mss} data bytes. Each segment adds a 20-byte TCP header, a 20-byte IP header and an 18-byte Ethernet header and trailer. How many bytes are sent on the wire in total?",
             total, wire,
             "Every segment carries 58 bytes of headers.",
             "Count segments first.",
             "Add segments times 58 to the data size.")
    # p2p_applications
    for N, F, us, d, u in ((10, 15000, 30, 2, 1), (20, 8000, 40, 4, 2), (5, 6000, 10, 3, 1)):
        cs = max(Fraction(N * F, us), Fraction(F, d))
        _rec(items, "p2p_applications",
             f"A server with upload rate {us} Mbps sends a {F} Mbit file to {N} clients, each with download rate {d} Mbps, using client-server distribution. The time is max(N*F/u_s, F/d_min). How many seconds does it take?",
             int(cs), int(max(N * F // us, F // d)),
             "The server must upload N copies, and the slowest client must download one.",
             "Compare the two bounds.",
             "Take the larger of the two times.")
    for N, F, us, d, u in ((10, 15000, 30, 2, 1), (20, 8000, 40, 4, 2), (5, 6000, 10, 3, 1)):
        p2p = max(Fraction(F, us), Fraction(F, d), Fraction(N * F, us + N * u))
        assert p2p.denominator == 1
        _rec(items, "p2p_applications",
             f"A server with upload rate {us} Mbps shares a {F} Mbit file with {N} peers, each with download rate {d} Mbps and upload rate {u} Mbps, using peer-to-peer distribution. The time is max(F/u_s, F/d_min, N*F/(u_s + N*u)). How many seconds does it take?",
             int(p2p), max(F // us, F // d, N * F // (us + N * u)),
             "Peers add upload capacity as they receive data.",
             "Evaluate all three terms.",
             "Take the largest.")


def generate():
    _SEEN.clear()
    items = []
    _build(items)
    return items


if __name__ == "__main__":
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join(json.dumps(i, sort_keys=True) + "\n" for i in generate()))
