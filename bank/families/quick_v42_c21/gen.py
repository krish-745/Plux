"""Numeric, independently checked quick items for v42 chunk 21."""

import json
from itertools import combinations, permutations, product
from math import comb, factorial, gcd, isqrt
from pathlib import Path

FAMILY = "quick_v42_c21"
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


def _dijkstra(g, s, t):
    dist = {s: 0}
    pq = [(0, s)]
    while pq:
        d, u = heapq.heappop(pq)
        if d > dist.get(u, 10 ** 9):
            continue
        for v, w in g[u]:
            if d + w < dist.get(v, 10 ** 9):
                dist[v] = d + w
                heapq.heappush(pq, (d + w, v))
    return dist[t]


def _bellman(g, s, t):
    dist = {u: 10 ** 9 for u in g}
    dist[s] = 0
    for _ in range(len(g)):
        for u in g:
            for v, w in g[u]:
                dist[v] = min(dist[v], dist[u] + w)
    return dist[t]


def _rand_graph(seed, n):
    rng = random.Random(seed)
    g = {i: [] for i in range(n)}
    for i in range(n):
        for j in range(i + 1, n):
            if rng.random() < 0.6 or j == i + 1:
                w = rng.randint(1, 9)
                g[i].append((j, w))
                g[j].append((i, w))
    return g


class _Node:
    def __init__(self, v):
        self.v, self.next = v, None


class _LQ:
    def __init__(self):
        self.head = self.tail = None
        self.n = 0

    def enq(self, v):
        nd = _Node(v)
        if self.tail:
            self.tail.next = nd
        else:
            self.head = nd
        self.tail = nd
        self.n += 1

    def deq(self):
        nd = self.head
        self.head = nd.next
        if self.head is None:
            self.tail = None
        self.n -= 1
        return nd.v


def _live_in_back(prog, out):
    live = {out}
    for d, uses in reversed(prog):
        live = (live - {d}) | set(uses)
    return len(live)


def _live_in_fwd(prog):
    defined, out = set(), set()
    for d, uses in prog:
        for u in uses:
            if u not in defined:
                out.add(u)
        defined.add(d)
    return len(out)


def _pressure_back(prog, out_live):
    live, best = set(out_live), len(out_live)
    for d, uses in reversed(prog):
        live = (live - {d}) | set(uses)
        best = max(best, len(live))
    return best


def _pressure_ranges(prog, out_live):
    # variable live range: from the statement before its first use after the last def
    n = len(prog)
    points = [set() for _ in range(n + 1)]  # live at point i = before statement i
    vars_ = {d for d, _ in prog} | {u for _, us in prog for u in us} | set(out_live)
    for v in vars_:
        for i in range(n + 1):
            # live before stmt i if some statement j >= i uses v before any redefinition, or v in out_live
            j = i
            live = False
            while j < n:
                if v in prog[j][1]:
                    live = True
                    break
                if prog[j][0] == v:
                    break
                j += 1
            else:
                live = v in out_live
            if live:
                points[i].add(v)
    return max(len(p) for p in points)


def _nullable_first(g, syms, depth=7):
    """All terminal strings (<= depth) derivable from the symbol sequence."""
    lang = {A: set() for A in g}
    ch = True
    while ch:
        ch = False
        for A, ps in g.items():
            for p in ps:
                out = {()}
                for s in p:
                    ex = lang[s] if s in g else {(s,)}
                    out = {w + x for w in out for x in ex if len(w + x) <= depth}
                if not out <= lang[A]:
                    lang[A] |= out
                    ch = True
    out = {()}
    for s in syms:
        ex = lang[s] if s in g else {(s,)}
        out = {w + x for w in out for x in ex if len(w + x) <= depth}
    return out


def _ll1_fix(g, start):
    first = {A: set() for A in g}
    nullable = {A: False for A in g}
    ch = True
    while ch:
        ch = False
        for A, ps in g.items():
            for p in ps:
                nl = True
                for s in p:
                    if s in g:
                        if not first[s] <= first[A]:
                            first[A] |= first[s]
                            ch = True
                        if not nullable[s]:
                            nl = False
                            break
                    else:
                        if s not in first[A]:
                            first[A].add(s)
                            ch = True
                        nl = False
                        break
                if nl and not nullable[A]:
                    nullable[A] = True
                    ch = True

    def first_seq(seq):
        out, nl = set(), True
        for s in seq:
            if s in g:
                out |= first[s]
                if not nullable[s]:
                    nl = False
                    break
            else:
                out.add(s)
                nl = False
                break
        return out, nl

    follow = {A: set() for A in g}
    follow[start].add("$")
    ch = True
    while ch:
        ch = False
        for A, ps in g.items():
            for p in ps:
                for i, s in enumerate(p):
                    if s in g:
                        f, nl = first_seq(p[i + 1:])
                        add = f | (follow[A] if nl else set())
                        if not add <= follow[s]:
                            follow[s] |= add
                            ch = True
    n = 0
    for A, ps in g.items():
        for p in ps:
            f, nl = first_seq(p)
            n += len(f | (follow[A] if nl else set()))
    return n


def _ll1_enum(g, start, bound=9):
    # sentential forms reachable from start (leftmost derivations), bounded length
    forms, frontier = {(start,)}, [(start,)]
    while frontier:
        f = frontier.pop()
        for i, s in enumerate(f):
            if s in g:
                for p in g[s]:
                    nf = f[:i] + p + f[i + 1:]
                    if len(nf) <= bound and nf not in forms:
                        forms.add(nf)
                        frontier.append(nf)
    follow = {A: set() for A in g}
    for f in forms:
        for i, s in enumerate(f):
            if s in g:
                for w in _nullable_first(g, f[i + 1:], 3):
                    follow[s].add(w[0] if w else "$")
    n = 0
    for A, ps in g.items():
        for p in ps:
            words = _nullable_first(g, p, 4)
            ts = {w[0] for w in words if w}
            if () in words:
                ts |= follow[A]
            n += len(ts)
    return n


def _lb_greedy_heap(costs, k):
    h = [(0, i) for i in range(k)]
    heapq.heapify(h)
    for c in costs:
        t, i = heapq.heappop(h)
        heapq.heappush(h, (t + c, i))
    return max(t for t, _ in h)


def _lb_greedy_list(costs, k):
    load = [0] * k
    for c in costs:
        load[load.index(min(load))] += c
    return max(load)


def _build(items):
    # linear_map_definition
    for (a, b), (c, d), (x, y) in (((2, 3), (-1, 4), (5, 2)), ((1, -2), (3, 0), (4, -3)), ((0, 5), (2, 2), (-2, 6))):
        # T(e1) = (a, b), T(e2) = (c, d); first component of T(x, y)
        mat = [[a, c], [b, d]]
        v = mat[0][0] * x + mat[0][1] * y
        _rec(items, "linear_map_definition",
             f"T is a linear map from R^2 to R^2 with T(1, 0) = ({a}, {b}) and T(0, 1) = ({c}, {d}). What is the first coordinate of T({x}, {y})?",
             a * x + c * y, v,
             f"By linearity T({x}, {y}) = {x}*T(1,0) + {y}*T(0,1).",
             "Write the input as a combination of the basis vectors.",
             "Scale the images of the basis vectors and add the first coordinates.")
    # linear_search
    for n in (6, 11, 20):
        total = sum(sum(1 for _ in range(i + 1)) for i in range(n))
        _rec(items, "linear_search",
             f"Linear search scans an array of {n} distinct elements from the front and stops when it finds the target. Summing over each of the {n} possible targets, what is the total number of comparisons?",
             n * (n + 1) // 2, total,
             "Finding the element at position i takes i comparisons; sum 1 to n.",
             "The first element takes one comparison.",
             "Add 1 + 2 + ... + n.")
    for arr, tgt in (([4, 9, 2, 7, 5, 1], 7), ([8, 3, 6, 6, 2, 9, 1], 6), ([5, 5, 5, 3, 8], 8)):
        cnt = 0
        for x in arr:
            cnt += 1
            if x == tgt:
                break
        _rec(items, "linear_search",
             f"Linear search for {tgt} in the array {arr} scans left to right and stops at the first match. How many element comparisons does it make?",
             arr.index(tgt) + 1, cnt,
             f"The first match is at 0-based index {arr.index(tgt)}.",
             "Each element examined is one comparison.",
             "Find the first position of the target and add one.")
    # linear_time_selection
    for n in (23, 50, 101):
        groups = [list(range(i, min(i + 5, n))) for i in range(0, n, 5)]
        _rec(items, "linear_time_selection",
             f"Median of medians splits {n} elements into groups of 5 (the last group may be smaller) and takes each group's median. How many group medians are found?",
             -(-n // 5), len(groups),
             f"ceil({n}/5) groups.",
             "A partial last group still has a median.",
             "Divide by 5 and round up.")
    for n in (23, 52, 101):
        groups = [list(range(i, min(i + 5, n))) for i in range(0, n, 5)]
        last = len(groups[-1])
        _rec(items, "linear_time_selection",
             f"Median of medians splits {n} elements into consecutive groups of 5, leaving a smaller last group when needed. How many elements are in the last group?",
             n % 5 or 5, last,
             f"{n} mod 5 is the remainder; a zero remainder means a full group of 5.",
             "Only the final group can be short.",
             "Take n modulo 5 and use 5 if it is 0.")
    # link_state_routing
    for seed, n in ((1, 6), (2, 7), (3, 8)):
        g = _rand_graph(seed, n)
        _rec(items, "link_state_routing",
             f"An OSPF area has routers 0 to {n - 1} and links with costs (router: [(neighbour, cost)]) {g}. Router 0 runs SPF. What is its shortest-path cost to router {n - 1}?",
             _dijkstra(g, 0, n - 1), _bellman(g, 0, n - 1),
             "Run Dijkstra's algorithm from router 0 over the link-state database.",
             "Costs are symmetric.",
             "Settle routers in increasing distance until the target is reached.")
    # linked_queue
    seqs = (
        ["e1", "e2", "e3", "d", "e4", "d", "e5"],
        ["e7", "e8", "d", "d", "e9", "e2", "e6", "d"],
        ["e4", "d", "e5", "e6", "e7", "d", "d", "e8", "e9"],
    )
    for seq in seqs:
        q, dq = _LQ(), deque()
        for op in seq:
            if op == "d":
                q.deq()
                dq.popleft()
            else:
                q.enq(int(op[1:]))
                dq.append(int(op[1:]))
        _rec(items, "linked_queue",
             f"A queue implemented as a linked list with head and tail pointers starts empty. Apply these operations in order (eK enqueues K, d dequeues): {seq}. What value is at the head of the queue afterwards?",
             q.head.v, dq[0],
             "Dequeue removes from the head; enqueue appends at the tail.",
             "Track the contents after each operation.",
             "Apply the operations and read the front element.")
        _rec(items, "linked_queue",
             f"A linked-list queue starts empty. Apply these operations in order (eK enqueues K, d dequeues): {seq}. How many elements remain?",
             q.n, len(dq),
             "Each enqueue adds one element and each dequeue removes one.",
             "Dequeues never happen on an empty queue in this sequence.",
             "Subtract the dequeues from the enqueues.")
    # liveness_analysis
    progs = (
        ([("a", ["x", "y"]), ("b", ["a", "z"]), ("c", ["b", "x"])], "c"),
        ([("t", ["p"]), ("u", ["t", "q"]), ("t", ["u", "p"]), ("v", ["t", "r"])], "v"),
        ([("m", ["a", "b"]), ("n", ["m", "c"]), ("m", ["n"]), ("o", ["m", "a", "d"])], "o"),
    )
    for prog, out in progs:
        text = "; ".join(f"{d} = f({', '.join(u)})" for d, u in prog)
        _rec(items, "liveness_analysis",
             f"A straight-line block is: {text}. Only {out} is live at the end of the block. How many variables are live on entry to the block?",
             _live_in_back(prog, out), _live_in_fwd(prog),
             "Work backwards, removing definitions and adding uses.",
             "Variables defined in the block before their use are not live on entry.",
             "Equivalently, count variables used before being defined.")
    for prog, out in progs:
        text = "; ".join(f"{d} = f({', '.join(u)})" for d, u in prog)
        _rec(items, "liveness_analysis",
             f"A straight-line block is: {text}. Only {out} is live after the last statement. What is the largest number of variables live at any point (between statements, at entry, or at exit)?",
             _pressure_back(prog, [out]), _pressure_ranges(prog, [out]),
             "Compute the live set at every program point and take the biggest.",
             "Walk backwards, updating the live set.",
             "Count live variables at each boundary between statements.")
    # ll1_parsing
    grammars = (
        ({"E": [("T", "X")], "X": [("+", "T", "X"), ()], "T": [("F", "Y")], "Y": [("*", "F", "Y"), ()], "F": [("(", "E", ")"), ("i",)]}, "E"),
        ({"S": [("A", "B")], "A": [("a", "A"), ()], "B": [("b",), ("c", "B")]}, "S"),
        ({"S": [("a", "S", "b"), ("C",)], "C": [("c",), ()]}, "S"),
    )
    for g, st in grammars:
        _rec(items, "ll1_parsing",
             f"For the grammar {g} (empty tuple = epsilon, start symbol {st}), how many (production, terminal) entries does the LL(1) parsing table contain, counting the end marker $ as a terminal?",
             _ll1_fix(g, st), _ll1_enum(g, st),
             "Each production fills the cells for FIRST of its body, plus FOLLOW of its head when the body is nullable.",
             "Compute FIRST and FOLLOW first.",
             "Add up the table cells production by production.")
    # load_balancing
    for seed, k in ((1, 3), (2, 4), (3, 3)):
        rng = random.Random(seed)
        costs = [rng.randint(1, 9) for _ in range(10)]
        _rec(items, "load_balancing",
             f"Requests with these service times arrive in order: {costs}. Each is sent to the server with the least current total load (ties go to the lowest-numbered server). With {k} servers, what is the largest total load once all requests are assigned?",
             _lb_greedy_heap(costs, k), _lb_greedy_list(costs, k),
             "Track each server's load and always add to the smallest.",
             "Process requests in arrival order.",
             "Keep a running load per server and take the maximum at the end.")
    for w, total in (((3, 2, 1), 24), ((5, 3, 2), 40), ((4, 1, 1), 30)):
        seq = [i for i, wi in enumerate(w) for _ in range(wi)]
        got = [0] * len(w)
        for r in range(total):
            got[seq[r % len(seq)]] += 1
        _rec(items, "load_balancing",
             f"A weighted round-robin balancer cycles through servers A, B and C with weights {w[0]}, {w[1]} and {w[2]}: in each cycle A gets {w[0]} requests, then B gets {w[1]}, then C gets {w[2]}. Out of {total} requests (a whole number of cycles), how many does server A receive?",
             total * w[0] // sum(w), got[0],
             "Each cycle gives A its weight out of the total weight.",
             "Count whole cycles.",
             "Multiply the number of cycles by A's weight.")


def generate():
    _SEEN.clear()
    items = []
    _build(items)
    return items


if __name__ == "__main__":
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join(json.dumps(i, sort_keys=True) + "\n" for i in generate()))
