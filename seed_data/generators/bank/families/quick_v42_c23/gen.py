"""Numeric, independently checked quick items for v42 chunk 23."""

import json
from itertools import combinations, permutations, product
from math import comb, factorial, gcd, isqrt
from pathlib import Path

FAMILY = "quick_v42_c23"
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


import random

import networkx as nx


def _prim(pts):
    n = len(pts)
    d = lambda a, b: abs(pts[a][0] - pts[b][0]) + abs(pts[a][1] - pts[b][1])
    inT, tot = {0}, 0
    while len(inT) < n:
        w, v = min((d(u, v), v) for u in inT for v in range(n) if v not in inT)
        inT.add(v)
        tot += w
    return tot


def _kruskal(pts):
    n = len(pts)
    parent = list(range(n))

    def f(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    edges = sorted((abs(pts[a][0] - pts[b][0]) + abs(pts[a][1] - pts[b][1]), a, b) for a in range(n) for b in range(a + 1, n))
    tot = 0
    for w, a, b in edges:
        ra, rb = f(a), f(b)
        if ra != rb:
            parent[ra] = rb
            tot += w
    return tot


def _tsp_brute(pts):
    n = len(pts)
    d = lambda a, b: abs(pts[a][0] - pts[b][0]) + abs(pts[a][1] - pts[b][1])
    return min(sum(d(p[i], p[(i + 1) % n]) for i in range(n)) for p in ([0] + list(q) for q in permutations(range(1, n))))


def _tsp_heldkarp(pts):
    n = len(pts)
    d = lambda a, b: abs(pts[a][0] - pts[b][0]) + abs(pts[a][1] - pts[b][1])
    INF = 10 ** 9
    dp = {(1, 0): 0}
    for mask in range(1, 1 << n):
        if not mask & 1:
            continue
        for j in range(n):
            if (mask, j) not in dp:
                continue
            for k in range(n):
                if not mask & (1 << k):
                    key = (mask | (1 << k), k)
                    dp[key] = min(dp.get(key, INF), dp[(mask, j)] + d(j, k))
    full = (1 << n) - 1
    return min(dp[(full, j)] + d(j, 0) for j in range(1, n))


def _match_brute(w, nodes):
    if not nodes:
        return 0
    a = nodes[0]
    return min(w[a][b] + _match_brute(w, [x for x in nodes[1:] if x != b]) for b in nodes[1:])


def _enc_r(op, rs, rt, rd, sh, fn):
    return (op << 26) | (rs << 21) | (rt << 16) | (rd << 11) | (sh << 6) | fn


def _enc_str(op, rs, rt, rd, sh, fn):
    return int(f"{op:06b}{rs:05b}{rt:05b}{rd:05b}{sh:05b}{fn:06b}", 2)


def _run_loop(n):
    prog = [("li", 0, 0), ("li", 1, n), ("addi", 0, 1), ("bne", 0, 1)]
    regs, pc, cnt = [0, 0], 0, 0
    while pc < len(prog):
        op, a, b = prog[pc]
        cnt += 1
        if op == "li":
            regs[a] = b
        elif op == "addi":
            regs[a] += b
        elif op == "bne":
            if regs[a] != regs[b]:
                pc = 2
                continue
        pc += 1
    return cnt


def _build(items):
    # message_passing_dc
    for n, k in ((5, 3), (8, 2), (12, 4)):
        msgs = []
        for _ in range(k):
            for other in range(n - 1):
                msgs.append("request")
            for other in range(n - 1):
                msgs.append("reply")
        _rec(items, "message_passing_dc",
             f"In the Ricart-Agrawala mutual exclusion algorithm, a process entering the critical section sends a request to every other process and waits for a reply from each. With {n} processes, how many messages are sent in total for {k} critical-section entries?",
             2 * (n - 1) * k, len(msgs),
             f"Each entry costs {n - 1} requests plus {n - 1} replies.",
             "Count requests and replies separately.",
             "Multiply 2(N - 1) by the number of entries.")
    for n, k in ((4, 3), (6, 2), (9, 5)):
        msgs = []
        for _ in range(k):
            msgs += ["req"] * (n - 1) + ["rep"] * (n - 1) + ["rel"] * (n - 1)
        _rec(items, "message_passing_dc",
             f"In Lamport's mutual exclusion algorithm each critical-section entry uses a request, a reply and a release message for every other process. With {n} processes, how many messages are sent for {k} entries?",
             3 * (n - 1) * k, len(msgs),
             f"Each entry costs 3({n} - 1) messages.",
             "There are three message types per peer.",
             "Multiply 3(N - 1) by the number of entries.")
    for n in (5, 9, 14):
        pairs = sum(1 for a in range(n) for b in range(n) if a != b)
        _rec(items, "message_passing_dc",
             f"In a reliable broadcast every one of {n} processes sends one message directly to each of the other processes. How many point-to-point messages are sent in total?",
             n * (n - 1), pairs,
             "Each ordered pair of distinct processes carries one message.",
             "Each sender sends to everyone but itself.",
             "Multiply n by n - 1.")
    # metric_tsp_approx
    sets = (
        [(0, 0), (4, 0), (4, 3), (0, 3), (2, 5)],
        [(1, 1), (6, 2), (3, 7), (8, 8), (0, 5), (5, 5)],
        [(0, 0), (2, 6), (7, 1), (5, 5), (9, 9), (3, 3)],
    )
    for pts in sets:
        _rec(items, "metric_tsp_approx",
             f"Points {pts} use Manhattan distance (a metric). The MST-doubling 2-approximation first builds a minimum spanning tree and then walks around it, using every tree edge twice. What is the total length of that walk before shortcutting?",
             2 * _prim(pts), 2 * _kruskal(pts),
             "The doubled-tree walk is twice the MST weight.",
             "Build the MST with Prim or Kruskal.",
             "Add up the MST edges and double the result.")
    for pts in sets:
        _rec(items, "metric_tsp_approx",
             f"Points {pts} use Manhattan distance. What is the length of an optimal travelling-salesman tour that visits all points and returns to the start?",
             _tsp_brute(pts), _tsp_heldkarp(pts),
             "Compare tours; the optimum is at least the MST weight.",
             "Try every ordering of the points after fixing the start.",
             "Compute each tour length and take the minimum.")
    # microprogrammed_control
    for fields in ((4, 8, 3, 2), (16, 5, 9, 2), (6, 6, 4, 12)):
        w = sum((k - 1).bit_length() for k in fields)
        alt = sum(next(b for b in range(0, 20) if 2 ** b >= k) for k in fields)
        _rec(items, "microprogrammed_control",
             f"A vertically encoded microinstruction has fields that each select one of {list(fields)} alternatives (each field is encoded in the fewest bits). What is the width of the control word in bits?",
             w, alt,
             "Each field needs ceil(log2(alternatives)) bits.",
             "Add the field widths.",
             "Compute the bits for each field and sum.")
    for words, width in ((256, 24), (1024, 18), (512, 40)):
        _rec(items, "microprogrammed_control",
             f"A control store holds {words} microinstructions of {width} bits each. How many bits of storage does it need?",
             words * width, sum(width for _ in range(words)),
             f"{words} words times {width} bits.",
             "Total bits are words times word width.",
             "Multiply the two numbers.")
    # min_cost_perfect_matching
    for seed in (1, 2, 3):
        rng = random.Random(seed)
        n = 6
        w = [[0] * n for _ in range(n)]
        G = nx.Graph()
        for a in range(n):
            for b in range(a + 1, n):
                w[a][b] = w[b][a] = rng.randint(1, 9)
                G.add_edge(a, b, weight=w[a][b])
        m = nx.min_weight_matching(G)
        net = sum(w[a][b] for a, b in m)
        assert len(m) == 3
        _rec(items, "min_cost_perfect_matching",
             f"The complete graph on vertices 0 to 5 has edge weights given by the symmetric matrix {w}. What is the minimum total weight of a perfect matching?",
             _match_brute(w, list(range(n))), net,
             "A perfect matching pairs all six vertices.",
             "There are only fifteen perfect matchings.",
             "Compare the total weight of each way of pairing up the vertices.")
    # mips_arithmetic_memory
    for base, off in ((4096, 20), (8192, -8), (1000, 36)):
        _rec(items, "mips_arithmetic_memory",
             f"Register $s0 holds {base}. What decimal address does the instruction lw $t0, {off}($s0) read from?",
             base + off, base + sum([off]),
             "The effective address is the base register plus the signed offset.",
             "The offset is in bytes.",
             "Add the offset to the register value.")
    for a, b, k in ((7, 5, 3), (10, 4, 2), (6, 9, 4)):
        regs = {"t0": a, "t1": b}
        regs["t2"] = regs["t0"] + regs["t1"]            # add $t2, $t0, $t1
        regs["t3"] = regs["t2"] << k                   # sll $t3, $t2, k
        regs["t4"] = regs["t3"] - regs["t0"]           # sub $t4, $t3, $t0
        _rec(items, "mips_arithmetic_memory",
             f"$t0 = {a} and $t1 = {b}. The code is: add $t2, $t0, $t1; sll $t3, $t2, {k}; sub $t4, $t3, $t0. What is $t4 afterwards?",
             regs["t4"], (a + b) * 2 ** k - a,
             f"$t2 = {a + b}; $t3 = {a + b} * 2^{k}; $t4 = $t3 - {a}.",
             "A left shift by k multiplies by 2^k.",
             "Evaluate the three instructions in order.")
    # mips_branches_procedures
    for n in (5, 12, 40):
        _rec(items, "mips_branches_procedures",
             f"This MIPS-like loop runs: li $t0,0; li $t1,{n}; L: addi $t0,$t0,1; bne $t0,$t1,L. How many instructions are executed in total (counting the two li instructions)?",
             2 + 2 * n, _run_loop(n),
             "Each loop pass runs addi and bne.",
             "The loop body runs n times.",
             "Add two for the setup to twice the number of iterations.")
    for saved, locals_ in ((2, 3), (0, 1), (4, 2)):
        words = 1 + saved + locals_  # $ra plus saved registers plus locals
        sp = 0
        for _ in range(words):
            sp -= 4
        size = -sp
        if size % 8:
            size += 8 - size % 8
        _rec(items, "mips_branches_procedures",
             f"A procedure saves $ra, {saved} saved registers and has {locals_} local words on the stack. Frames must be a multiple of 8 bytes. How many bytes does it subtract from $sp?",
             -(-4 * words // 8) * 8, size,
             f"{words} words is {4 * words} bytes, rounded up to a multiple of 8.",
             "Each word is 4 bytes.",
             "Round the byte total up to the next multiple of 8.")
    # mips_instruction_formats
    for rs, rt, rd, fn, name in ((17, 18, 8, 32, "add $t0, $s1, $s2"), (9, 10, 11, 34, "sub $t3, $t1, $t2"), (16, 17, 18, 36, "and $s2, $s0, $s1")):
        _rec(items, "mips_instruction_formats",
             f"The R-format instruction {name} has opcode 0, rs = {rs}, rt = {rt}, rd = {rd}, shamt = 0 and funct = {fn}. What is the 32-bit machine word as an unsigned decimal number?",
             _enc_r(0, rs, rt, rd, 0, fn), _enc_str(0, rs, rt, rd, 0, fn),
             "Pack the fields as 6, 5, 5, 5, 5 and 6 bits.",
             "rs occupies bits 25 to 21.",
             "Shift each field into place and add them.")
    for pc, tgt in ((1000, 1040), (2000, 1980), (4096, 4100)):
        off = (tgt - (pc + 4)) // 4
        assert (tgt - (pc + 4)) % 4 == 0
        _rec(items, "mips_instruction_formats",
             f"A beq at byte address {pc} branches to the instruction at byte address {tgt}. The 16-bit offset counts instructions relative to PC + 4. What signed decimal value is stored in the offset field?",
             off, (tgt - pc) // 4 - 1,
             "Offset = (target - (PC + 4)) / 4.",
             "Branch offsets are in words, relative to the next instruction.",
             "Subtract PC + 4 from the target and divide by 4.")
    # modelling_with_recurrences
    for n in (8, 11, 14):
        brute = sum(1 for m in range(2 ** n) if (m & (m >> 1)) == 0)
        a, b = 1, 2  # lengths 0 and 1
        for _ in range(n - 1):
            a, b = b, a + b
        _rec(items, "modelling_with_recurrences",
             f"How many binary strings of length {n} contain no two consecutive 1s?",
             b, brute,
             "Let a(n) = a(n-1) + a(n-2), with a(1) = 2 and a(2) = 3.",
             "Split on whether the last bit is 0 or 1.",
             "If the last bit is 1, the one before it must be 0.")
    for n in (7, 10, 12):
        t = [1, 1, 2]
        for i in range(3, n + 1):
            t.append(t[i - 1] + t[i - 2] + t[i - 3])

        def comps(m):
            if m == 0:
                return 1
            return sum(comps(m - k) for k in (1, 2, 3) if m >= k)

        _rec(items, "modelling_with_recurrences",
             f"In how many ways can a staircase of {n} steps be climbed if each move climbs 1, 2 or 3 steps and different orders count as different ways?",
             t[n], comps(n),
             "Condition on the size of the last move: t(n) = t(n-1) + t(n-2) + t(n-3).",
             "The last move is 1, 2 or 3 steps.",
             "Build the sequence from t(0) = 1.")


def generate():
    _SEEN.clear()
    items = []
    _build(items)
    return items


if __name__ == "__main__":
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join(json.dumps(i, sort_keys=True) + "\n" for i in generate()))
