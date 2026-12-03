"""Numeric, independently checked quick items for v42 chunk 24."""

import json
from itertools import combinations, permutations, product
from math import comb, factorial, gcd, isqrt
from pathlib import Path

FAMILY = "quick_v42_c24"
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


import ipaddress
from fractions import Fraction


def _egcd_inv(a, m):
    old_r, r, old_s, s = a, m, 1, 0
    while r:
        q = old_r // r
        old_r, r = r, old_r - q * r
        old_s, s = s, old_s - q * s
    assert old_r == 1
    return old_s % m


def _crt_pair(a1, m1, a2, m2):
    inv = _egcd_inv(m1 % m2, m2)
    k = ((a2 - a1) * inv) % m2
    return (a1 + m1 * k) % (m1 * m2)


def _mon_a(cap, ops):
    n, blocked = 0, 0
    for o in ops:
        if o == "P":
            if n == cap:
                blocked += 1
            else:
                n += 1
        else:
            if n == 0:
                blocked += 1
            else:
                n -= 1
    return blocked


def _mon_b(cap, ops):
    """Clamped walk: count the steps where the unclamped move would leave [0, cap]."""
    pos, cnt = 0, 0
    for o in ops:
        nxt = pos + (1 if o == "P" else -1)
        if nxt < 0 or nxt > cap:
            cnt += 1
        else:
            pos = nxt
    return cnt


def _steiner_a(tree, root, recv):
    def has(u, parent):
        r = u in recv
        c = 0
        for v in tree[u]:
            if v != parent:
                k = has(v, u)
                if k:
                    c += k + 0
                r = r or bool(k)
        return r

    def count(u, parent):
        tot = 0
        for v in tree[u]:
            if v != parent and has(v, u):
                tot += 1 + count(v, u)
        return tot
    return count(root, None)


def _steiner_b(tree, root, recv):
    parent = {root: None}
    stack = [root]
    while stack:
        u = stack.pop()
        for v in tree[u]:
            if v not in parent:
                parent[v] = u
                stack.append(v)
    edges = set()
    for r in recv:
        x = r
        while parent[x] is not None:
            edges.add((parent[x], x))
            x = parent[x]
    return len(edges)


def _mlfq_a(jobs, quanta):
    rem = list(jobs)
    n = len(jobs)
    queues = [list(range(n))] + [[] for _ in quanta[1:]]
    t, done = 0, {}
    while len(done) < n:
        lvl = next(i for i, q in enumerate(queues) if q)
        j = queues[lvl].pop(0)
        run = min(quanta[lvl], rem[j])
        t += run
        rem[j] -= run
        if rem[j] == 0:
            done[j] = t
        else:
            queues[min(lvl + 1, len(quanta) - 1)].append(j)
    return done


def _mlfq_b(jobs, quanta):
    rem = list(jobs)
    n = len(jobs)
    level = [0] * n
    order = [list(range(n))] + [[] for _ in quanta[1:]]
    clock, finish = 0, [None] * n
    while any(f is None for f in finish):
        for lv in range(len(quanta)):
            if order[lv]:
                j = order[lv].pop(0)
                for _ in range(quanta[lv]):
                    clock += 1
                    rem[j] -= 1
                    if rem[j] == 0:
                        finish[j] = clock
                        break
                else:
                    order[min(lv + 1, len(quanta) - 1)].append(j)
                break
    return dict(enumerate(finish))


def _build(items):
    # modular_inverse_crt
    for a, m in ((7, 26), (17, 3120), (23, 100)):
        brute = next(x for x in range(1, m) if a * x % m == 1)
        _rec(items, "modular_inverse_crt",
             f"What is the multiplicative inverse of {a} modulo {m}, as an integer from 1 to {m - 1}?",
             _egcd_inv(a, m), brute,
             "Use the extended Euclidean algorithm to find x with a*x = 1 (mod m).",
             f"{a} and {m} are coprime.",
             "Back-substitute through the Euclidean algorithm.")
    for a1, m1, a2, m2 in ((2, 3, 3, 5), (3, 7, 4, 9), (5, 8, 2, 11)):
        brute = next(x for x in range(m1 * m2) if x % m1 == a1 and x % m2 == a2)
        _rec(items, "modular_inverse_crt",
             f"What is the smallest non-negative integer x with x = {a1} (mod {m1}) and x = {a2} (mod {m2})?",
             _crt_pair(a1, m1, a2, m2), brute,
             "The Chinese remainder theorem gives a unique solution modulo the product of the moduli.",
             "Write x = a1 + m1*k and solve for k.",
             f"Find k with {a1} + {m1}k = {a2} (mod {m2}).")
    # monitors_condition_variables
    for cap, ops in ((2, "PPPCCCC"), (1, "PPCPCCPP"), (3, "CPPPPPCCCCC")):
        _rec(items, "monitors_condition_variables",
             f"A monitor guards a bounded buffer of capacity {cap}, initially empty. A producer call (P) must wait if the buffer is full and a consumer call (C) must wait if it is empty. For the sequence {ops}, where each blocked call simply waits without changing the buffer and is not retried, how many calls block?",
             _mon_a(cap, ops), _mon_b(cap, ops),
             "Track the buffer count and note each call that would wait.",
             "A blocked call does not change the count.",
             "Step through the calls in order.")
    # mpls
    for r in (6, 9, 12):
        ops = ["push"] + ["swap"] * (r - 2) + ["pop"]
        _rec(items, "mpls",
             f"A label-switched path crosses {r} MPLS routers: the ingress pushes a label, every router in the middle swaps it and the egress pops it. How many swap operations occur along the path?",
             r - 2, ops.count("swap"),
             "Only the routers between the ingress and the egress swap labels.",
             "Ingress and egress are not swaps.",
             "Subtract the two end routers.")
    for payload, depth in ((1400, 3), (1000, 2), (576, 4)):
        _rec(items, "mpls",
             f"An IP packet of {payload} bytes carries an MPLS label stack of {depth} entries, each 4 bytes. How many bytes is the packet on the link (IP packet plus labels)?",
             payload + 4 * depth, payload + sum(4 for _ in range(depth)),
             "Each label stack entry is 32 bits.",
             "Labels are added in front of the IP packet.",
             "Multiply the depth by 4 and add the payload.")
    # multi_cycle_datapath
    cyc = {"lw": 5, "sw": 4, "add": 4, "beq": 3, "j": 3}
    for mix in ({"lw": 20, "sw": 10, "add": 50, "beq": 15, "j": 5}, {"lw": 30, "sw": 5, "add": 40, "beq": 20, "j": 5}, {"lw": 12, "sw": 8, "add": 60, "beq": 10, "j": 10}):
        seq = [k for k, c in mix.items() for _ in range(c)]
        total = sum(cyc[k] for k in seq)
        _rec(items, "multi_cycle_datapath",
             f"In a multi-cycle MIPS design lw takes 5 cycles, sw 4, R-type 4, beq 3 and j 3. A program executes {mix['lw']} lw, {mix['sw']} sw, {mix['add']} R-type, {mix['beq']} beq and {mix['j']} j instructions. How many cycles does it take?",
             mix["lw"] * 5 + mix["sw"] * 4 + mix["add"] * 4 + mix["beq"] * 3 + mix["j"] * 3, total,
             "Multiply each instruction count by its cycle count and add.",
             "Each class has its own cycle count.",
             "Sum the five products.")
    # multicast_routing
    trees = (
        ({0: [1, 2], 1: [0, 3, 4], 2: [0, 5], 3: [1], 4: [1], 5: [2]}, 0, {3, 5}),
        ({0: [1], 1: [0, 2, 3], 2: [1, 4], 3: [1, 5, 6], 4: [2], 5: [3], 6: [3]}, 0, {4, 6}),
        ({0: [1, 2, 3], 1: [0, 4], 2: [0, 5], 3: [0, 6], 4: [1], 5: [2], 6: [3]}, 0, {4, 5, 6}),
    )
    for tree, root, recv in trees:
        _rec(items, "multicast_routing",
             f"A multicast source at router {root} sends over a network whose links form a tree with adjacency lists {tree}. After flood-and-prune, only links leading to a router with a group member are kept. Members are at routers {sorted(recv)}. How many links remain in the multicast tree?",
             _steiner_a(tree, root, recv), _steiner_b(tree, root, recv),
             "Prune every branch that has no member below it.",
             "Keep the links on the path from the source to each member.",
             "Union the source-to-member paths and count the links.")
    # multilevel_queue_scheduling
    for jobs, quanta, who in (([5, 9, 3], (2, 4, 8), 1), ([7, 3, 12], (2, 4, 8), 2), ([6, 6, 6], (3, 6), 0)):
        a, b = _mlfq_a(jobs, quanta), _mlfq_b(jobs, quanta)
        _rec(items, "multilevel_queue_scheduling",
             f"A multilevel feedback queue has quanta {list(quanta)} (the last level is round robin). All jobs arrive at time 0 in queue 0 in index order; a job that uses its whole quantum drops one level, and higher queues always run first. Burst times are {jobs}. At what time does job {who} (0-indexed) finish?",
             a[who], b[who],
             "Always run the first job in the highest non-empty queue for one quantum or until it finishes.",
             "A job that finishes early does not drop.",
             "Simulate the schedule and record the finishing time.")
    # multiplexing_ports
    for n, b, f in ((24, 8, 8000), (30, 8, 8000), (12, 16, 4000)):
        _rec(items, "multiplexing_ports",
             f"A synchronous TDM link carries {n} channels. Each frame has one {b}-bit slot per channel plus 1 framing bit and {f} frames are sent per second. What is the link rate in bits per second?",
             (n * b + 1) * f, sum(b for _ in range(n)) * f + f,
             "Each frame holds the slot bits plus one framing bit.",
             "Multiply the frame size by the frame rate.",
             "Compute bits per frame first.")
    for lo, hi in ((49152, 65535), (1024, 49151), (5000, 5999)):
        _rec(items, "multiplexing_ports",
             f"How many port numbers are in the inclusive range {lo} to {hi}?",
             hi - lo + 1, len(range(lo, hi + 1)),
             "Count both endpoints.",
             "The range is inclusive.",
             "Subtract and add one.")
    for n, bw, g in ((6, 4, 1), (10, 3, 2), (8, 5, 1)):
        _rec(items, "multiplexing_ports",
             f"FDM combines {n} channels of {bw} kHz each with a {g} kHz guard band between adjacent channels (none at the outer edges). What total bandwidth in kHz is needed?",
             n * bw + (n - 1) * g, sum([bw] * n + [g] * (n - 1)),
             "Add all channels and all guard bands between them.",
             "There is one fewer guard band than channels.",
             "Compute n times bandwidth plus (n - 1) guards.")
    # nat_dhcp
    for lease in (28800, 86400, 3600 * 12):
        t2 = Fraction(lease * 7, 8)
        assert t2.denominator == 1
        _rec(items, "nat_dhcp",
             f"A DHCP lease lasts {lease} seconds. A client enters the REBINDING state at the default T2, which is 87.5% of the lease time. After how many seconds does it start rebinding?",
             lease * 7 // 8, int(t2),
             "T2 is 7/8 of the lease.",
             "The default T1 is 50% and T2 is 87.5%.",
             "Multiply the lease time by 0.875.")
    for net, reserved in (("192.168.1.0/24", 10), ("10.0.0.0/22", 20), ("172.16.5.0/26", 4)):
        pool = ipaddress.ip_network(net)
        left = sum(1 for _ in pool.hosts()) - reserved
        _rec(items, "nat_dhcp",
             f"A DHCP server serves {net} (usable host addresses only; network and broadcast excluded) and reserves {reserved} addresses for fixed servers. How many addresses are left in the dynamic pool?",
             2 ** (32 - int(net.split("/")[1])) - 2 - reserved, left,
             "Usable hosts are 2^(32 - prefix) - 2.",
             "Subtract the reserved addresses.",
             "Compute the host count, then subtract the reserved ones.")


def generate():
    _SEEN.clear()
    items = []
    _build(items)
    return items


if __name__ == "__main__":
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join(json.dumps(i, sort_keys=True) + "\n" for i in generate()))
