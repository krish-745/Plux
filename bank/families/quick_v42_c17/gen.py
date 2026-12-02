"""Numeric, independently checked quick items for v42 chunk 17."""

import json
from itertools import combinations, permutations, product
from math import comb, factorial, gcd, isqrt
from pathlib import Path

FAMILY = "quick_v42_c17"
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
from fractions import Fraction


def _hungarian(cost):
    n = len(cost)
    INF = float("inf")
    u, v, p, way = [0] * (n + 1), [0] * (n + 1), [0] * (n + 1), [0] * (n + 1)
    for i in range(1, n + 1):
        p[0] = i
        j0 = 0
        minv = [INF] * (n + 1)
        used = [False] * (n + 1)
        while True:
            used[j0] = True
            i0, delta, j1 = p[j0], INF, 0
            for j in range(1, n + 1):
                if not used[j]:
                    cur = cost[i0 - 1][j - 1] - u[i0] - v[j]
                    if cur < minv[j]:
                        minv[j], way[j] = cur, j0
                    if minv[j] < delta:
                        delta, j1 = minv[j], j
            for j in range(n + 1):
                if used[j]:
                    u[p[j]] += delta
                    v[j] -= delta
                else:
                    minv[j] -= delta
            j0 = j1
            if p[j0] == 0:
                break
        while j0:
            j1 = way[j0]
            p[j0] = p[j1]
            j0 = j1
    return -v[0]


def _tail_ge(n, k):
    """P(X >= k) for X ~ Bin(n, 1/2), by enumerating all 2^n sequences."""
    hits = sum(1 for s in range(2 ** n) if bin(s).count("1") >= k)
    return Fraction(hits, 2 ** n)


def _tile_dp(e):
    if isinstance(e, str):
        return 0
    op, a, b = e
    best = 1 + _tile_dp(a) + _tile_dp(b)
    if op == "+":
        for x, m in ((a, b), (b, a)):
            if not isinstance(m, str) and m[0] == "*":
                best = min(best, 1 + _tile_dp(x) + _tile_dp(m[1]) + _tile_dp(m[2]))
    return best


def _tile_all(e):
    """All achievable costs, enumerating every tiling choice."""
    if isinstance(e, str):
        return {0}
    op, a, b = e
    out = {1 + x + y for x in _tile_all(a) for y in _tile_all(b)}
    if op == "+":
        for x, m in ((a, b), (b, a)):
            if not isinstance(m, str) and m[0] == "*":
                out |= {1 + p + q + r for p in _tile_all(x) for q in _tile_all(m[1]) for r in _tile_all(m[2])}
    return out


def _show(e):
    return e if isinstance(e, str) else f"({_show(e[1])} {e[0]} {_show(e[2])})"


def _inorder(t):
    return [] if t is None else _inorder(t[1]) + [t[0]] + _inorder(t[2])


def _bst(keys):
    root = None

    def ins(t, k):
        if t is None:
            return [k, None, None]
        t[1 if k < t[0] else 2] = ins(t[1 if k < t[0] else 2], k)
        return t

    for k in keys:
        root = ins(root, k)
    return root


def _build(items):
    # hungarian_algorithm
    for seed, n in ((3, 3), (11, 4), (29, 4)):
        rng = random.Random(seed)
        c = [[rng.randint(2, 20) for _ in range(n)] for _ in range(n)]
        brute = min(sum(c[i][p[i]] for i in range(n)) for p in permutations(range(n)))
        _rec(items, "hungarian_algorithm",
             f"Assign {n} workers to {n} jobs one-to-one to minimise total cost. The cost matrix (rows are workers, columns are jobs) is {c}. What is the minimum total cost?",
             _hungarian(c), brute,
             "Row and column reductions followed by augmentation give an optimal assignment.",
             "Every worker gets exactly one job.",
             "Reduce rows and columns, then find a zero-cost perfect assignment, adjusting if needed.")
    # hypervisors_vm_management
    for M, d, B, k in ((800, 20, 40, 3), (1200, 30, 60, 4), (960, 10, 40, 3)):
        r = Fraction(d, B)
        total = M * sum(r ** i for i in range(k))
        closed = Fraction(M) * (1 - r ** k) / (1 - r)
        assert total.denominator == 1
        _rec(items, "hypervisors_vm_management",
             f"Pre-copy live migration moves a VM with {M} MB of memory over a link of {B} MB/s while the guest dirties {d} MB/s. Round 1 sends all {M} MB; each later round resends what was dirtied during the previous round. How many MB are sent in total over the first {k} rounds?",
             int(total), int(closed),
             f"Each round is {d}/{B} of the previous one, so the total is a geometric sum over {k} rounds.",
             "The data sent each round shrinks by a constant ratio.",
             "Compute the ratio of dirty rate to bandwidth and add the first rounds.")
    for ram, ratio_num, ratio_den, vm in ((64, 3, 2, 4), (128, 5, 4, 6), (96, 2, 1, 8)):
        v = (ram * ratio_num) // (vm * ratio_den)
        _rec(items, "hypervisors_vm_management",
             f"A host has {ram} GB of RAM and the hypervisor allows memory overcommit up to {ratio_num}/{ratio_den} of physical RAM. How many VMs of {vm} GB each can be placed?",
             v, sum(1 for i in range(1, 1000) if i * vm * ratio_den <= ram * ratio_num),
             f"Allowed virtual memory is {ram}*{ratio_num}/{ratio_den}, divided by {vm} and rounded down.",
             "Compute the total allowed memory first.",
             "Divide by the VM size and keep the whole VMs.")
    # hypotheses_errors
    for m, alpha_pct in ((2000, 5), (800, 1), (1500, 2)):
        v = m * alpha_pct // 100
        _rec(items, "hypotheses_errors",
             f"A lab runs {m} independent tests where every null hypothesis is true, each at significance level {alpha_pct / 100}. How many false rejections (Type I errors) are expected?",
             v, int(sum(Fraction(alpha_pct, 100) for _ in range(m))),
             f"Expected count is {m} times {alpha_pct / 100}.",
             "Each true null is rejected with probability alpha.",
             "Multiply the number of tests by alpha.")
    for n, alpha in ((10, Fraction(1, 20)), (12, Fraction(1, 20)), (15, Fraction(1, 20))):
        v = next(k for k in range(n + 1) if sum(comb(n, j) for j in range(k, n + 1)) * 1 <= alpha * 2 ** n)
        w = next(k for k in range(n + 1) if _tail_ge(n, k) <= alpha)
        _rec(items, "hypotheses_errors",
             f"Test H0: p = 1/2 against H1: p > 1/2 using the number of heads X in {n} fair-coin flips under H0. What is the smallest k such that rejecting H0 when X >= k keeps the Type I error at most 0.05?",
             v, w,
             f"Add upper-tail binomial probabilities from the top until the sum would exceed 0.05; k = {v}.",
             "Type I error is the probability of rejecting when H0 is true.",
             "Compute P(X >= k) under p = 1/2 for decreasing k.")
    # icmp
    for hops, probes in ((6, 3), (9, 2), (12, 4)):
        sent = replies = 0
        for ttl in range(1, hops + 1):
            for _ in range(probes):
                sent += 1
                if ttl < hops:
                    replies += 1  # router replies Time Exceeded
        _rec(items, "icmp",
             f"A traceroute sends {probes} probes per TTL from 1 up to the TTL that reaches the destination, which is {hops} hops away. Every intermediate router answers each expiring probe with an ICMP Time Exceeded message. How many Time Exceeded messages arrive in total?",
             replies, probes * (hops - 1),
             f"Routers at TTL 1 to {hops - 1} each send {probes} replies.",
             "The destination answers differently from the routers.",
             "Count intermediate routers and multiply by probes per hop.")
    for payload, mtu in ((4000, 1500), (2900, 1500), (6000, 1500)):
        data, left, frags = payload + 8, payload + 8, 0
        cap = (mtu - 20) // 8 * 8
        while left > 0:
            left -= min(left, cap)
            frags += 1
        _rec(items, "icmp",
             f"A ping sends an ICMP echo request with {payload} bytes of payload (8-byte ICMP header, 20-byte IP header) over a link with MTU {mtu}. How many IP fragments are sent?",
             -(-data // cap), frags,
             f"The ICMP message is {data} bytes and each fragment carries up to {cap} data bytes.",
             "Fragments carry the MTU minus the IP header, in multiples of 8.",
             "Divide the ICMP message length by the per-fragment capacity and round up.")
    # immutability_purity
    for n, k in ((8, 2), (10, 6), (12, 11)):
        copied = 0
        lst = list(range(n))
        for i in range(n):
            if i <= k:
                copied += 1
        _rec(items, "immutability_purity",
             f"An immutable singly linked list has {n} nodes. A persistent update replaces the element at 0-based position {k}, copying nodes before it and the node itself and sharing the rest. How many nodes of the old list are shared with the new list?",
             n - k - 1, n - copied,
             f"Nodes 0 through {k} are copied; the remaining {n - k - 1} are shared.",
             "Nodes after the changed one are unchanged and can be reused.",
             "Count the nodes after position k.")
    for n in (15, 31, 100):
        idx, depth = 1, 0
        while idx * 2 <= n:
            idx *= 2
            depth += 1
        _rec(items, "immutability_purity",
             f"A persistent complete binary tree stored in array layout has {n} nodes. Updating the deepest leftmost leaf uses path copying: every node on the root-to-leaf path is copied. How many nodes are copied?",
             n.bit_length(), depth + 1,
             f"The path has {depth + 1} nodes from the root to the leaf.",
             "Only the ancestors of the changed node must be copied.",
             "Follow the path from the root to the deepest leaf and count its nodes.")
    # inorder_traversal
    for keys in ((50, 30, 70, 20, 40, 60, 80), (8, 3, 10, 1, 6, 14, 4, 7, 13), (15, 6, 23, 4, 7, 71, 5, 50)):
        t = _bst(keys)
        order = _inorder(t)
        v = order[order.index(keys[0]) - 1]
        _rec(items, "inorder_traversal",
             f"Keys {list(keys)} are inserted in this order into an initially empty binary search tree. In an in-order traversal, which key is visited immediately before the root?",
             v, sorted(keys)[sorted(keys).index(keys[0]) - 1],
             f"In-order lists keys in sorted order: {order}; the key before {keys[0]} is {v}.",
             "In-order traversal of a BST is sorted order.",
             "Find the root in the sorted list and take its predecessor.")
    for keys in ((9, 4, 12, 2, 6, 11, 15), (20, 10, 30, 5, 15, 25, 35, 1), (7, 3, 9, 1, 5, 8, 12, 4)):
        t = _bst(keys)
        v = sum(_inorder(t)[:3])
        _rec(items, "inorder_traversal",
             f"Keys {list(keys)} are inserted in this order into an initially empty binary search tree. What is the sum of the first three keys visited by an in-order traversal?",
             v, sum(sorted(keys)[:3]),
             "The first three keys visited are the three smallest.",
             "In-order visits the left subtree, then the node, then the right subtree.",
             "Follow left children to the smallest key, then continue in sorted order.")
    # insertion_sort
    for arr in ((5, 2, 4, 6, 1, 3), (9, 7, 5, 3, 1), (4, 8, 1, 6, 2, 9, 3)):
        a, shifts = list(arr), 0
        for i in range(1, len(a)):
            key, j = a[i], i - 1
            while j >= 0 and a[j] > key:
                a[j + 1] = a[j]
                j -= 1
                shifts += 1
            a[j + 1] = key
        _rec(items, "insertion_sort",
             f"Insertion sort (ascending) is run on {list(arr)}. How many element shifts (moves of a larger element one place right) does it perform?",
             shifts, sum(1 for i, j in combinations(range(len(arr)), 2) if arr[i] > arr[j]),
             "The number of shifts equals the number of inverted pairs.",
             "Each shift fixes exactly one out-of-order pair.",
             "Count pairs where an earlier element is larger than a later one.")
    for arr in ((5, 2, 4, 6, 1, 3), (9, 7, 5, 3, 1), (2, 4, 1, 3, 5)):
        a, comps = list(arr), 0
        for i in range(1, len(a)):
            key, j = a[i], i - 1
            while j >= 0:
                comps += 1
                if a[j] > key:
                    a[j + 1] = a[j]
                    j -= 1
                else:
                    break
            a[j + 1] = key
        check = 0
        for i in range(1, len(arr)):
            g = sum(1 for x in arr[:i] if x > arr[i])
            check += g + (1 if g < i else 0)
        _rec(items, "insertion_sort",
             f"Insertion sort (ascending) scans each new element leftward, comparing it with its left neighbour until it finds a not-larger element or reaches the front. How many key comparisons does it make on {list(arr)}?",
             comps, check,
             "Each element costs one comparison per larger predecessor, plus one that stops the scan unless it reaches the front.",
             "Count larger predecessors for each element.",
             "Add one stopping comparison whenever the scan does not run off the front.")
    # instruction_selection
    exprs = (
        ("+", "a", ("*", "b", "c")),
        ("+", ("+", ("*", "a", "b"), ("*", "c", "d")), ("*", "e", "f")),
        ("*", ("+", "a", ("*", "b", "c")), ("+", ("*", "d", "e"), "f")),
    )
    for e in exprs:
        _rec(items, "instruction_selection",
             f"A target has ADD, MUL (cost 1 each, operands already in registers) and a fused multiply-add that computes x + y*z at cost 1. Using tree tiling, what is the minimum number of instructions to evaluate {_show(e)}, with all variables already in registers?",
             _tile_dp(e), min(_tile_all(e)),
             "Cover a + (b*c) shapes with one fused tile and the rest with ADD and MUL.",
             "A fused tile replaces an ADD whose operand is a MUL.",
             "Compute the cheapest tiling bottom-up.")


def generate():
    _SEEN.clear()
    items = []
    _build(items)
    return items


if __name__ == "__main__":
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join(json.dumps(i, sort_keys=True) + "\n" for i in generate()))
