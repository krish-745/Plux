"""Numeric, independently checked quick items for v42 chunk 34."""

import json
from itertools import combinations, permutations, product
from math import comb, factorial, gcd, isqrt
from pathlib import Path

FAMILY = "quick_v42_c34"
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


def _chi_brute(n, E):
    for k in range(1, n + 1):
        for col in product(range(k), repeat=n):
            if all(col[a] != col[b] for a, b in E):
                return k


def _chi_bt(n, E):
    adj = {i: set() for i in range(n)}
    for a, b in E:
        adj[a].add(b)
        adj[b].add(a)

    def ok(k):
        col = {}

        def go(v):
            if v == n:
                return True
            for c in range(k):
                if all(col.get(u) != c for u in adj[v]):
                    col[v] = c
                    if go(v + 1):
                        return True
                    del col[v]
            return False

        return go(0)

    return next(k for k in range(1, n + 1) if ok(k))


def _overlap(iv):
    ev = sorted([(s, 1) for s, e in iv] + [(e, -1) for s, e in iv], key=lambda x: (x[0], x[1]))
    cur = best = 0
    for _, d in ev:
        cur += d
        best = max(best, cur)
    return best


def _greedy_iv(iv):
    free, used = [], 0
    ends = []
    for s, e in sorted(iv):
        slot = next((i for i, en in enumerate(ends) if en <= s), None)
        if slot is None:
            ends.append(e)
        else:
            ends[slot] = e
    return len(ends)


def _lang_count(n):
    return sum(1 for w in product("ab", repeat=n) if w.count("a") % 2 == 0 and w.count("b") % 3 == 0)


def _lang_dp(n):
    dp = {(0, 0): 1}
    for _ in range(n):
        nd = {}
        for (x, y), c in dp.items():
            nd[((x + 1) % 2, y)] = nd.get(((x + 1) % 2, y), 0) + c
            nd[(x, (y + 1) % 3)] = nd.get((x, (y + 1) % 3), 0) + c
        dp = nd
    return dp.get((0, 0), 0)


def _rg_enum(g, n):
    out, frontier = set(), {("", "S")}
    for _ in range(n + 1):
        nxt = set()
        for pre, nt in frontier:
            for rhs in g[nt]:
                if rhs == "":
                    out.add(pre)
                elif len(rhs) == 1 and rhs.islower():
                    out.add(pre + rhs)
                else:
                    nxt.add((pre + rhs[0], rhs[1]))
        frontier = {f for f in nxt if len(f[0]) <= n}
    return sum(1 for s in out if len(s) == n)


def _rg_matrix(g, n):
    names = list(g)
    vec = {"S": 1}
    total = 0
    for step in range(n + 1):
        if step == n:
            for nt, c in vec.items():
                total += c * sum(1 for rhs in g[nt] if rhs == "" or (len(rhs) == 1 and rhs.islower() and False))
            # terminal rules of the form 'a' (single lowercase) add one symbol, handled below
        nv = {}
        for nt, c in vec.items():
            for rhs in g[nt]:
                if len(rhs) == 2:
                    nv[rhs[1]] = nv.get(rhs[1], 0) + c
        vec = nv
    return total


def _rel_sets(n, kind):
    pairs = [(i, j) for i in range(n) for j in range(n)]
    cnt = 0
    for mask in range(1 << len(pairs)):
        R = {pairs[k] for k in range(len(pairs)) if mask >> k & 1}
        if kind == "reflexive":
            ok = all((i, i) in R for i in range(n))
        elif kind == "symmetric":
            ok = all((j, i) in R for i, j in R)
        elif kind == "antisymmetric":
            ok = all(not ((j, i) in R and i != j) for i, j in R)
        elif kind == "transitive":
            ok = all((i, l) in R for i, j in R for k, l in R if j == k)
        else:
            ok = (all((i, i) in R for i in range(n)) and all((j, i) in R for i, j in R)
                  and all((i, l) in R for i, j in R for k, l in R if j == k))
        cnt += ok
    return cnt


def _gbn_sim(m, N, k):
    log = []
    f = 0
    while f < m:
        log.append(f)
        if f == k:
            last = f
            while last + 1 < min(k + N, m):
                last += 1
                log.append(last)
            log.extend(range(k, last + 1))
            f = last
        f += 1
    return len(log)


def _count_sat(n, cl):
    return sum(1 for a in product((0, 1), repeat=n)
               if all(any((a[abs(l) - 1] == 1) == (l > 0) for l in c) for c in cl))


def _count_ie(n, cl):
    tot = 0
    for r in range(len(cl) + 1):
        for S in combinations(cl, r):
            fixed = {}
            ok = True
            for c in S:
                for l in c:
                    v = 0 if l > 0 else 1  # falsify literal
                    if fixed.setdefault(abs(l), v) != v:
                        ok = False
            if ok:
                tot += (-1) ** r * 2 ** (n - len(fixed))
    return tot


def _res_a(cl):
    out = set()
    for i in range(len(cl)):
        for j in range(i + 1, len(cl)):
            for l in cl[i]:
                if -l in cl[j]:
                    r = (set(cl[i]) - {l}) | (set(cl[j]) - {-l})
                    if not any(-x in r for x in r):
                        out.add(frozenset(r))
    return len(out)


def _res_b(cl):
    S = [frozenset(c) for c in cl]
    out = set()
    for c1, c2 in combinations(S, 2):
        for l in c1 & {-x for x in c2}:
            r = (c1 - {l}) | (c2 - {-l})
            if all(-x not in r for x in r):
                out.add(r)
    return len(out)


def _su(t):
    if isinstance(t, str):
        return 1
    a, b = _su(t[1]), _su(t[2])
    return max(a, b) if a != b else a + 1


def _regs_order(t):
    """Min registers over all child evaluation orders by simulation: need(first) vs need(second)+1."""
    if isinstance(t, str):
        return 1
    a, b = _regs_order(t[1]), _regs_order(t[2])
    return min(max(a, b + 1), max(b, a + 1))


def _show(t):
    return t if isinstance(t, str) else f"({_show(t[1])} {t[0]} {_show(t[2])})"


def _build(items):
    # register_allocation
    gs = (
        (5, [(0, 1), (1, 2), (2, 3), (3, 4), (4, 0)]),
        (6, [(0, 1), (0, 2), (1, 2), (2, 3), (3, 4), (3, 5), (4, 5)]),
        (6, [(0, 1), (0, 2), (0, 3), (1, 2), (1, 3), (2, 3), (3, 4), (4, 5)]),
    )
    for n, E in gs:
        _rec(items, "register_allocation",
             f"Variables v0 to v{n - 1} interfere (are live at the same time) for the pairs {E}. What is the minimum number of registers needed to colour the interference graph so that interfering variables get different registers?",
             _chi_brute(n, E), _chi_bt(n, E),
             "Find the smallest number of colours.",
             "A clique of size k needs k colours.",
             "Test k = 1, 2, 3, ... until a valid colouring exists.")
    ivs = (
        [(0, 4), (1, 3), (2, 6), (5, 8), (7, 9)],
        [(0, 2), (1, 5), (3, 7), (4, 6), (6, 9), (8, 10)],
        [(0, 10), (1, 3), (2, 4), (3, 5), (4, 6), (5, 7)],
    )
    for iv in ivs:
        _rec(items, "register_allocation",
             f"Live ranges (start, end) are {iv}; a range is live from its start up to but not including its end, so a range ending at t does not conflict with one starting at t. What is the minimum number of registers needed?",
             _overlap(iv), _greedy_iv(iv),
             "For interval live ranges the answer equals the maximum overlap.",
             "Sweep from left to right counting active ranges.",
             "Find the largest number of ranges live at the same time.")
    # regular_closure_properties
    for n in (6, 8, 10):
        _rec(items, "regular_closure_properties",
             f"L1 is the set of strings over {{a, b}} with an even number of a's and L2 is the set with a number of b's that is a multiple of 3. Their intersection is regular (product DFA). How many strings of length {n} are in L1 intersect L2?",
             _lang_dp(n), _lang_count(n),
             "Run the product DFA with 2 * 3 states.",
             "Track a-parity and b-count mod 3 together.",
             "Count paths of length n from the start to the accepting state.")
    # regular_grammars
    gr = (
        ({"S": ["aS", "bA", ""], "A": ["bA", "aS"]}, 6),
        ({"S": ["aA", "bS", ""], "A": ["aS", "bA"]}, 7),
        ({"S": ["aS", "bB", ""], "B": ["aB", "b"]}, 6),
    )
    # use a transition-matrix count (unambiguous grammars)
    for g, n in gr:
        a = _rg_enum(g, n)
        # independent: direct DP over (nonterminal) with strings counted by dictionary of prefixes
        cnt = {"S": 1}
        total = 0
        for step in range(n + 1):
            nxt = {}
            for nt, c in cnt.items():
                for rhs in g[nt]:
                    if rhs == "" and step == n:
                        total += c
                    elif len(rhs) == 1 and rhs.islower() and step + 1 == n:
                        total += c
                    elif len(rhs) == 2:
                        nxt[rhs[1]] = nxt.get(rhs[1], 0) + c
            cnt = nxt
        text = "; ".join(f"{k} -> {' | '.join(v if v else 'epsilon' for v in vs)}" for k, vs in g.items())
        _rec(items, "regular_grammars",
             f"A right-linear grammar has rules {text} with start symbol S (each string has a unique derivation). How many strings of length {n} does it generate?",
             total, a,
             "Each derivation step adds one terminal and moves to a new nonterminal.",
             "Track how many derivations are at each nonterminal.",
             "Count derivation paths of the right length that end with a terminating rule.")
    # relation_properties
    for kind, n, formula in (("reflexive", 4, 2 ** (4 * 3)), ("symmetric", 4, 2 ** 10), ("antisymmetric", 3, 2 ** 3 * 3 ** 3), ("transitive", 3, 171), ("equivalence", 4, 15)):
        word = "equivalence relations" if kind == "equivalence" else f"{kind} relations"
        _rec(items, "relation_properties",
             f"How many {word} are there on a set of {n} elements?",
             formula, _rel_sets(n, kind),
             "Count how many choices the property leaves for each pair.",
             "Each ordered pair is either in the relation or not.",
             "Count the free choices after applying the property.")
    # reliable_data_transfer
    for m, N, k in ((10, 4, 2), (8, 3, 6), (12, 5, 11)):
        _rec(items, "reliable_data_transfer",
             f"A Go-Back-N sender with window size {N} sends frames 0 to {m - 1}. Frames 0 to {k - 1} have all been acknowledged before frame {k} is first sent. The first transmission of frame {k} is lost; every other transmission arrives, and the receiver discards frames that arrive out of order. Before the timeout for frame {k} fires, the sender keeps sending new frames until its window starting at frame {k} is full or no frames remain. On the timeout it resends frame {k} and every frame after it that it had already sent, then carries on with the rest. How many frame transmissions occur in total?",
             m + min(N, m - k), _gbn_sim(m, N, k),
             "The lost packet and the later ones sent before the timeout are retransmitted.",
             "The receiver discards out-of-order packets.",
             "Add the number of retransmitted packets to the original count.")
    for tx, rtt in ((1, 19), (2, 38), (5, 95)):
        u = Fraction(100 * tx, tx + rtt)
        assert u.denominator == 1
        _rec(items, "reliable_data_transfer",
             f"A stop-and-wait sender needs {tx} ms to transmit a packet and the round-trip propagation time is {rtt} ms. What is the sender utilisation as a whole-number percentage?",
             int(u), 100 * tx // (tx + rtt),
             "Utilisation = transmit time / (transmit time + RTT).",
             "The sender idles while waiting for the ack.",
             "Compute tx / (tx + RTT) and convert to percent.")
    # resolution_propositional
    cnfs = (
        (3, [(1, 2), (-1, 3), (-2, -3)]),
        (4, [(1, -2), (2, 3), (-3, 4), (-1, -4), (2, -4)]),
        (3, [(1, 2, 3), (-1, 2), (-2, 3), (-3, 1)]),
    )
    for n, cl in cnfs:
        _rec(items, "resolution_propositional",
             f"How many of the 2^{n} truth assignments over variables x1..x{n} satisfy the CNF with clauses {cl} (a negative number means a negated variable)?",
             _count_sat(n, cl), _count_ie(n, cl),
             "A clause is violated by exactly one assignment of its variables.",
             "Count the assignments that satisfy every clause.",
             "Enumerate the assignments or use inclusion-exclusion over violated clauses.")
    rcl = (
        [(1, 2), (-1, 3), (-2, 3), (-3, 4)],
        [(1, 2, 3), (-1, -2), (-3, 2), (1, -3)],
        [(1,), (-1, 2), (-2, 3), (-3,)],
    )
    for cl in rcl:
        _rec(items, "resolution_propositional",
             f"Take the clauses {cl}. Resolving every pair of clauses on every complementary literal pair, ignoring tautological results, how many distinct resolvents (as sets of literals; the empty clause counts) are produced in one round?",
             _res_a(cl), _res_b(cl),
             "Resolve two clauses on a literal and its complement.",
             "Drop any resolvent containing both a literal and its negation.",
             "Compare every pair of clauses and collect the distinct results.")
    # retargetable_codegen
    trees = (
        ("+", ("*", "a", "b"), ("*", "c", "d")),
        ("-", ("+", ("*", "a", "b"), "c"), ("*", "d", ("+", "e", "f"))),
        ("+", ("+", ("+", "a", "b"), "c"), ("+", "d", "e")),
    )
    for t in trees:
        _rec(items, "retargetable_codegen",
             f"A machine evaluates binary operations into registers (operands are loaded into registers, an operation overwrites one operand's register). By the Sethi-Ullman method, what is the minimum number of registers needed to evaluate {_show(t)} (children may be evaluated in either order)?",
             _su(t), _regs_order(t),
             "Label leaves 1; a node gets the larger child label, or label + 1 when the two are equal.",
             "Evaluate the child needing more registers first.",
             "Compute the labels bottom-up.")


def generate():
    _SEEN.clear()
    items = []
    _build(items)
    return items


if __name__ == "__main__":
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join(json.dumps(i, sort_keys=True) + "\n" for i in generate()))
