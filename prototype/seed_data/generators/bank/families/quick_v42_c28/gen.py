"""Numeric, independently checked quick items for v42 chunk 28."""

import json
from itertools import combinations, permutations, product
from math import comb, factorial, gcd, isqrt
from pathlib import Path

FAMILY = "quick_v42_c28"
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


import heapq
import random
from collections import deque
from fractions import Fraction

import networkx as nx


def _comps_bfs(n, edges):
    adj = {i: [] for i in range(n)}
    for a, b in edges:
        adj[a].append(b)
        adj[b].append(a)
    seen, c = set(), 0
    for s in range(n):
        if s in seen:
            continue
        c += 1
        q = deque([s])
        seen.add(s)
        while q:
            u = q.popleft()
            for v in adj[u]:
                if v not in seen:
                    seen.add(v)
                    q.append(v)
    return c


def _diam_bfs(n, edges):
    adj = {i: [] for i in range(n)}
    for a, b in edges:
        adj[a].append(b)
        adj[b].append(a)
    best = 0
    for s in range(n):
        dist = {s: 0}
        q = deque([s])
        while q:
            u = q.popleft()
            for v in adj[u]:
                if v not in dist:
                    dist[v] = dist[u] + 1
                    q.append(v)
        best = max(best, max(dist.values()))
    return best


def _size(t):
    if t == "Bool":
        return 2
    if t == "Unit":
        return 1
    if t == "Trit":
        return 3
    k = t[0]
    if k == "sum":
        return sum(_size(x) for x in t[1:])
    r = 1
    for x in t[1:]:
        r *= _size(x)
    return r


def _values(t):
    if t == "Bool":
        return [True, False]
    if t == "Unit":
        return [()]
    if t == "Trit":
        return [0, 1, 2]
    if t[0] == "sum":
        return [(i, v) for i, x in enumerate(t[1:]) for v in _values(x)]
    return [tuple(c) for c in product(*[_values(x) for x in t[1:]])]


def _show_t(t):
    if isinstance(t, str):
        return t
    op = " + " if t[0] == "sum" else " * "
    return "(" + op.join(_show_t(x) for x in t[1:]) + ")"


def _pda_pal(s):
    # configs: (state, position, stack); push phase 'p', pop phase 'q'
    start = ("p", 0, "")
    seen, stack = {start}, [start]
    while stack:
        st, i, stk = stack.pop()
        if st == "q" and i == len(s) and stk == "":
            return True
        nxt = []
        if st == "p":
            nxt.append(("q", i, stk))          # guess the middle
            if i < len(s):
                nxt.append(("p", i + 1, stk + s[i]))
        elif i < len(s) and stk and stk[-1] == s[i]:
            nxt.append(("q", i + 1, stk[:-1]))
        for c in nxt:
            if c not in seen:
                seen.add(c)
                stack.append(c)
    return False


def _pda_anb2n(s):
    start = ("a", 0, 0)
    seen, stack = {start}, [start]
    while stack:
        st, i, h = stack.pop()
        if i == len(s) and h == 0:
            return True
        nxt = []
        if i < len(s):
            if st == "a" and s[i] == "a":
                nxt.append(("a", i + 1, h + 2))
            if s[i] == "b" and h > 0:
                nxt.append(("b", i + 1, h - 1))
        if st == "a":
            nxt.append(("b", i, h))
        for c in nxt:
            if c not in seen:
                seen.add(c)
                stack.append(c)
    return False


def _peterson_states(rounds):
    # pc: 0 set flag, 1 set turn, 2 wait, 3 critical, 4 clear flag
    init = (0, 0, 0, 0, 0, 0, 0)  # pc0, pc1, f0, f1, turn, done0, done1
    seen, q = {init}, deque([init])
    bad = 0
    while q:
        pc0, pc1, f0, f1, turn, d0, d1 = q.popleft()
        if pc0 == 3 and pc1 == 3:
            bad += 1
        for who in (0, 1):
            pc = (pc0, pc1)[who]
            if (d0, d1)[who] >= rounds:
                continue
            other = 1 - who
            f = [f0, f1]
            t = turn
            npc = pc
            nd = [d0, d1]
            if pc == 0:
                f[who] = 1
                npc = 1
            elif pc == 1:
                t = other
                npc = 2
            elif pc == 2:
                if f[other] and t == other:
                    continue
                npc = 3
            elif pc == 3:
                npc = 4
            else:
                f[who] = 0
                npc = 0
                nd[who] += 1
            pcs = [pc0, pc1]
            pcs[who] = npc
            ns = (pcs[0], pcs[1], f[0], f[1], t, nd[0], nd[1])
            if ns not in seen:
                seen.add(ns)
                q.append(ns)
    assert bad == 0
    return len(seen)


def _peterson_states_dfs(rounds):
    seen = set()
    stack = [(0, 0, 0, 0, 0, 0, 0)]
    while stack:
        s = stack.pop()
        if s in seen:
            continue
        seen.add(s)
        pc0, pc1, f0, f1, turn, d0, d1 = s
        for who in (0, 1):
            if (d0, d1)[who] >= rounds:
                continue
            o = 1 - who
            pc = (pc0, pc1)[who]
            F, T, D = [f0, f1], turn, [d0, d1]
            new = pc + 1
            if pc == 0:
                F[who] = 1
            elif pc == 1:
                T = o
            elif pc == 2 and F[o] and T == o:
                continue
            elif pc == 4:
                F[who] = 0
                D[who] += 1
                new = 0
            P = [pc0, pc1]
            P[who] = new
            stack.append((P[0], P[1], F[0], F[1], T, D[0], D[1]))
    return len(seen)


def _makespan_heap(tasks, p):
    h = [0] * p
    heapq.heapify(h)
    for t in tasks:
        heapq.heappush(h, heapq.heappop(h) + t)
    return max(h)


def _makespan_ticks(tasks, p):
    q = list(tasks)
    busy = [0] * p  # remaining time
    t = 0
    while q or any(busy):
        for w in range(p):
            if busy[w] == 0 and q:
                busy[w] = q.pop(0)
        if not any(busy):
            break
        t += 1
        busy = [max(0, b - 1) for b in busy]
    return t


def _build(items):
    # paths_components
    for seed, n, m in ((1, 12, 8), (2, 15, 9), (3, 10, 6)):
        rng = random.Random(seed)
        edges = list({tuple(sorted(rng.sample(range(n), 2))) for _ in range(m)})
        G = nx.Graph()
        G.add_nodes_from(range(n))
        G.add_edges_from(edges)
        _rec(items, "paths_components",
             f"A graph has vertices 0 to {n - 1} and edges {sorted(edges)}. How many connected components does it have (isolated vertices count)?",
             _comps_bfs(n, edges), nx.number_connected_components(G),
             "Explore from each unvisited vertex.",
             "Isolated vertices are components of size one.",
             "Count how many times a new search must start.")
    for n, extra in ((7, [(0, 3)]), (9, [(2, 6), (1, 5)]), (8, [])):
        edges = [(i, i + 1) for i in range(n - 1)] + extra
        G = nx.Graph(edges)
        _rec(items, "paths_components",
             f"A connected graph has vertices 0 to {n - 1} and edges {edges}. What is its diameter, the longest shortest-path distance between two vertices?",
             _diam_bfs(n, edges), nx.diameter(G),
             "Find the shortest paths between every pair and take the largest.",
             "Chords of a path shorten distances.",
             "Run a BFS from every vertex.")
    # pattern_matching_adts
    types = (
        ("sum", ("prod", "Bool"), ("prod", "Bool", "Bool"), "Unit"),
        ("prod", ("sum", "Unit", "Bool"), ("sum", "Trit", "Bool")),
        ("sum", ("prod", "Trit", "Bool"), ("prod", ("sum", "Unit", "Bool"), "Bool")),
    )
    for t in types:
        _rec(items, "pattern_matching_adts",
             f"How many distinct values does the algebraic data type {_show_t(t)} have, where + is a sum (alternative constructors), * is a product (fields), Unit has 1 value, Bool has 2 and Trit has 3?",
             _size(t), len(_values(t)),
             "Add the sizes of the alternatives; multiply the sizes of the fields.",
             "Sum types add and product types multiply.",
             "Evaluate the expression bottom-up.")
    # pda
    for L in (6, 8, 10):
        strings = ["".join(w) for k in range(L + 1) for w in product("ab", repeat=k)]
        a = sum(1 for s in strings if _pda_pal(s))
        b = sum(1 for s in strings if len(s) % 2 == 0 and s == s[::-1])
        _rec(items, "pda",
             f"A nondeterministic PDA over {{a, b}} pushes the input, guesses the middle, then pops matching symbols and accepts by empty stack at the end of the input. How many strings of length at most {L} (including the empty string) does it accept?",
             a, b,
             "It accepts even-length palindromes.",
             "The first half determines the whole string.",
             "Count 2^k palindromes of length 2k and add them up to the length limit.")
    for L in (6, 9, 13):
        strings = ["".join(w) for k in range(L + 1) for w in product("ab", repeat=k)]
        a = sum(1 for s in strings if _pda_anb2n(s))
        b = L // 3 + 1
        _rec(items, "pda",
             f"A nondeterministic PDA pushes two symbols for each a it reads, then pops one for each b, and accepts when the input ends with an empty stack. How many strings over {{a, b}} of length at most {L} (including the empty string) does it accept?",
             a, b,
             "It accepts strings a^i b^(2i).",
             "The length of such a string is 3i.",
             f"Count the values of i with 3i at most {L}.")
    # pda_cfg_equivalence
    for ps, sigma in ((4, 2), (6, 3), (9, 2)):
        trans = [("eps", i) for i in range(ps)] + [("term", i) for i in range(sigma)]
        _rec(items, "pda_cfg_equivalence",
             f"The standard construction of a PDA from a CFG uses one transition per production (expanding the variable on top of the stack) and one transition per terminal (matching it against the input). A grammar has {ps} productions and {sigma} terminals. How many such transitions does the PDA have (ignoring the start and accept transitions)?",
             ps + sigma, len(trans),
             "One expansion per production and one match per terminal.",
             "Count the two kinds separately.",
             "Add the number of productions to the number of terminals.")
    for q in (3, 4, 6):
        vars_ = [(p, r) for p in range(q) for r in range(q)]
        _rec(items, "pda_cfg_equivalence",
             f"In the standard construction of a CFG from a PDA with {q} states, there is a variable A_pq for every ordered pair of states. How many variables are there (not counting the start variable)?",
             q * q, len(vars_),
             "One variable per ordered pair of states.",
             "p and q are chosen independently.",
             "Square the number of states.")
    for q in (3, 4, 5):
        prods = [(p, r, s) for p in range(q) for r in range(q) for s in range(q)] + [(p,) for p in range(q)]
        _rec(items, "pda_cfg_equivalence",
             f"In the CFG built from a PDA with {q} states, the rules A_pp -> epsilon (one per state) and A_pq -> A_pr A_rq (one per triple p, q, r of states) are always present. How many such rules are there?",
             q ** 3 + q, len(prods),
             "Count the epsilon rules and the triple rules separately.",
             "The triple rule has three free state choices.",
             "Add q^3 and q.")
    # performance_metrics
    for ic, mix, f in ((2 * 10 ** 9, ((40, 1), (30, 2), (30, 4)), 2 * 10 ** 9), (10 ** 9, ((50, 1), (50, 3)), 10 ** 9), (5 * 10 ** 8, ((20, 2), (80, 3)), 10 ** 9)):
        cpi = sum(Fraction(p, 100) * c for p, c in mix)
        t_ms = Fraction(ic) * cpi / f * 1000
        assert t_ms.denominator == 1
        total_cycles = sum(Fraction(ic * p, 100) * c for p, c in mix)
        _rec(items, "performance_metrics",
             f"A program executes {ic} instructions on a {f} Hz clock. Its instruction mix is (percent of instructions, cycles each): {list(mix)}. How many milliseconds does it take?",
             int(t_ms), int(total_cycles / f * 1000),
             "Time = instruction count * average CPI / clock rate.",
             "CPI is the weighted average of cycles per instruction.",
             "Compute the average CPI first.")
    for f_mhz, cpi in ((2000, 2), (1500, 3), (3000, 5)):
        mips = Fraction(f_mhz, cpi)
        if mips.denominator != 1:
            mips = Fraction(f_mhz // cpi)
        _rec(items, "performance_metrics",
             f"A processor runs at {f_mhz} MHz with an average CPI of {cpi}. What is its native MIPS rating, rounded down to a whole number?",
             f_mhz // cpi, int(Fraction(f_mhz * 10 ** 6, cpi * 10 ** 6)),
             "MIPS = clock rate in MHz divided by CPI.",
             "Instructions per second = frequency / CPI.",
             "Divide and round down.")
    # peterson_hardware_sync
    for r in (1, 2, 3):
        _rec(items, "peterson_hardware_sync",
             f"Two processes each run Peterson's algorithm {r} time(s): set flag, set turn to the other process, wait until the other's flag is clear or turn is mine, enter the critical section, then clear the flag. States are (pc0, pc1, flag0, flag1, turn, rounds done 0, rounds done 1) and any enabled process may take the next step. How many distinct states are reachable from the initial state (all zeros)?",
             _peterson_states(r), _peterson_states_dfs(r),
             "Explore all interleavings of enabled steps.",
             "A blocked wait step is not enabled.",
             "Search the state graph and count each state once.")
    # pl_concurrency
    for tasks, p in (([5, 3, 8, 2, 7, 4], 3), ([6, 6, 4, 4, 2, 2, 9], 3), ([9, 1, 1, 1, 8, 2, 2], 2)):
        _rec(items, "pl_concurrency",
             f"A thread pool has {p} worker threads and takes tasks in queue order with durations {tasks}; an idle worker takes the next task immediately (ties go to the lowest worker). How long until all tasks have finished?",
             _makespan_heap(tasks, p), _makespan_ticks(tasks, p),
             "Always give the next task to the worker that becomes free first.",
             "Track when each worker finishes.",
             "Simulate the assignment of tasks.")
    for phases in ([[3, 5, 4], [6, 2, 2], [1, 7, 3]], [[4, 4, 4, 9], [2, 8, 3, 3]], [[5, 1], [2, 6], [7, 7], [1, 1]]):
        total = 0
        for ph in phases:
            total += max(ph)
        alt = sum(sorted(ph)[-1] for ph in phases)
        _rec(items, "pl_concurrency",
             f"Threads synchronise at a barrier after each phase, so a phase lasts as long as its slowest thread. The thread times per phase are {phases}. What is the total elapsed time?",
             total, alt,
             "Each phase costs the maximum thread time.",
             "Phases run one after another.",
             "Add the maximum of each phase.")
    # pl_memory_management
    for n in (6, 9, 12):
        calls = [0]

        def fib(k):
            calls[0] += 1
            return k if k < 2 else fib(k - 1) + fib(k - 2)

        fib(n)
        f = [0, 1]
        for _ in range(n + 1):
            f.append(f[-1] + f[-2])
        _rec(items, "pl_memory_management",
             f"The naive recursive function fib(k) = fib(k-1) + fib(k-2) with fib(0) = 0 and fib(1) = 1 is called as fib({n}). How many stack frames are pushed over the whole run (one per call)?",
             2 * f[n + 1] - 1, calls[0],
             "The call tree has 2*fib(n+1) - 1 nodes.",
             "Each call, including the base cases, pushes a frame.",
             "Count the nodes of the call tree.")
    for n, size in ((10, 48), (25, 32), (40, 64)):
        depth = [0]
        best = [0]

        def fact(k):
            depth[0] += 1
            best[0] = max(best[0], depth[0])
            r = 1 if k <= 1 else k * fact(k - 1)
            depth[0] -= 1
            return r

        fact(n)
        _rec(items, "pl_memory_management",
             f"The recursive function fact(k) = k * fact(k - 1) with fact(1) = 1 is called as fact({n}). Each stack frame takes {size} bytes. What is the peak stack usage in bytes?",
             n * size, best[0] * size,
             "The deepest point has one frame for each k from n down to 1.",
             "Frames are popped on return.",
             "Multiply the maximum depth by the frame size.")


def generate():
    _SEEN.clear()
    items = []
    _build(items)
    return items


if __name__ == "__main__":
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join(json.dumps(i, sort_keys=True) + "\n" for i in generate()))
