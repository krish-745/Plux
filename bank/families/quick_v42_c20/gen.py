"""Numeric, independently checked quick items for v42 chunk 20."""

import json
from itertools import combinations, permutations, product
from math import comb, factorial, gcd, isqrt
from pathlib import Path

FAMILY = "quick_v42_c20"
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


import re
from fractions import Fraction


def _bst(keys):
    root = None

    def ins(t, k):
        if t is None:
            return [k, None, None]
        i = 1 if k < t[0] else 2
        t[i] = ins(t[i], k)
        return t

    for k in keys:
        root = ins(root, k)
    return root


def _bfs_queue(t):
    out, q = [], [(t, 0)]
    while q:
        n, d = q.pop(0)
        if n is None:
            continue
        out.append((n[0], d))
        q += [(n[1], d + 1), (n[2], d + 1)]
    return out


def _levels_rec(t, d=0, acc=None):
    acc = {} if acc is None else acc
    if t is not None:
        acc.setdefault(d, []).append(t[0])
        _levels_rec(t[1], d + 1, acc)
        _levels_rec(t[2], d + 1, acc)
    return acc


RULES = (("num", r"[0-9]+"), ("id", r"[a-z]+"), ("op", r"<=|<|==|="))


def _lex_a(s, rules=RULES):
    pat = re.compile("|".join(f"(?P<{n}>{p})" for n, p in rules) + r"|\s+")
    return [m.lastgroup for m in pat.finditer(s) if m.lastgroup]


def _lex_b(s, rules=RULES):
    out, i = [], 0
    while i < len(s):
        if s[i].isspace():
            i += 1
            continue
        best = None
        for n, p in rules:
            m = re.compile(p).match(s, i)
            if m and (best is None or m.end() > best[1]):
                best = (n, m.end())
        out.append(best[0])
        i = best[1]
    return out


KW = (("if", r"if"), ("id", r"[a-z]+"), ("op", r"<=|<"), ("num", r"[0-9]+"))


def _nfa_k(k):
    # states 0..k+1; state 0 loops; on '1' go to 1; then any symbol advances; accept k+1
    def step(S, c):
        T = set()
        for s in S:
            if s == 0:
                T.add(0)
                if c == "1":
                    T.add(1)
            elif s <= k:
                T.add(s + 1)
        return frozenset(T)
    return step


def _dfa_bfs(k):
    step = _nfa_k(k)
    start = frozenset({0})
    seen, q = {start}, [start]
    while q:
        S = q.pop()
        for c in "01":
            T = step(S, c)
            if T not in seen:
                seen.add(T)
                q.append(T)
    return len(seen)


def _dfa_enum(k):
    step = _nfa_k(k)
    seen = set()
    for L in range(0, k + 4):
        for w in product("01", repeat=L):
            S = frozenset({0})
            for c in w:
                S = step(S, c)
            seen.add(S)
    return len(seen)


def _build(items):
    # level_order_traversal
    trees = ((50, 30, 70, 20, 40, 60, 80, 10, 45), (8, 3, 10, 1, 6, 14, 4, 7, 13), (15, 6, 23, 4, 7, 71, 5, 50, 2, 9))
    for keys in trees:
        t = _bst(keys)
        order = _bfs_queue(t)
        lv = _levels_rec(t)
        widest = max(len(v) for v in lv.values())
        _rec(items, "level_order_traversal",
             f"Keys {list(keys)} are inserted in this order into an initially empty binary search tree. What is the largest number of nodes found on any single level?",
             max(sum(1 for _, d in order if d == k) for k in lv), widest,
             "Level-order traversal visits nodes level by level.",
             "The root is level 0.",
             "Count the nodes at each depth and take the largest.")
    for keys, pos in ((trees[0], 5), (trees[1], 6), (trees[2], 7)):
        t = _bst(keys)
        order = _bfs_queue(t)
        lv = _levels_rec(t)
        flat = [x for d in sorted(lv) for x in lv[d]]
        _rec(items, "level_order_traversal",
             f"Keys {list(keys)} are inserted in this order into an initially empty binary search tree. A level-order traversal visits left child before right child on each level. Which key is visited at position {pos} (counting the root as position 1)?",
             order[pos - 1][0], flat[pos - 1],
             "Level-order uses a queue, so the root comes first and then each level left to right.",
             "Build the BST first.",
             "List the keys level by level and read off the position.")
    # lex_flex
    for s in ("x1 <= 42 == y", "count=10 <= limit < 200", "a<b<=c==d=7"):
        # a1 style: ids are [a-z]+ so digits split
        a, b = _lex_a(s), _lex_b(s)
        _rec(items, "lex_flex",
             f"A Flex scanner has rules num = [0-9]+, id = [a-z]+, and operators <=, <, == and =. White space is skipped and the longest match always wins. How many tokens does it return for the input \"{s}\"?",
             len(a), len(b),
             "Scan left to right, taking the longest match at each position.",
             "Digits and letters belong to different rules.",
             "Split the input into maximal lexemes and count them.")
    # lexer_conflict_resolution
    for words in ("if iffy if x1 ifx", "if if if ife xif", "a if b iff if c"):
        # B: keyword = exact word "if"
        a = _lex_b(words, KW)
        b = [w for w in words.split() if w == "if"]
        _rec(items, "lexer_conflict_resolution",
             f"A lexer has rules in this priority order: keyword \"if\", identifier [a-z]+ (and digits are not part of identifiers), operators, numbers [0-9]+. It uses longest match and, on ties, the earlier rule. The input is \"{words}\" with spaces between words. How many tokens are classified as the keyword?",
             sum(1 for t in a if t == "if"), len(b),
             "A word counts as the keyword only when it is exactly if; longer words are identifiers.",
             "Compare match lengths first, then rule order.",
             "Check each word: the identifier rule wins whenever it matches more characters.")
    for s in ("a<=b<c", "x<y<=z<=w", "p<q<r<s<=t"):
        a = [m for m in re.findall(r"<=|<", s)]
        b = _lex_b(s, KW)
        n_ops = sum(1 for t in b if t == "op")
        _rec(items, "lexer_conflict_resolution",
             f"A lexer with longest-match tokenises \"{s}\" using rules <= , < and [a-z]+. How many operator tokens (<= or <) does it produce?",
             n_ops, len(a),
             "At each < the two-character operator <= wins when it matches.",
             "Longest match takes precedence over rule order.",
             "Scan the operators and treat <= as a single token.")
    # lexer_from_automata
    for k in (2, 3, 4):
        _rec(items, "lexer_from_automata",
             f"An NFA over {{0,1}} accepts strings whose {k + 1}-th symbol from the right is 1 (it has {k + 2} states). Subset construction from its start state produces how many reachable DFA states (counting the start set)?",
             2 ** (k + 1), _dfa_enum(k) if _dfa_bfs(k) == _dfa_enum(k) else -1,
             f"The DFA must remember the last {k + 1} symbols, giving 2^{k + 1} reachable subsets.",
             "Each reachable subset records which of the last symbols were 1.",
             "Count the distinct bit patterns of the last symbols.")
    # limit_epsilon_delta
    for a, b, x0, eps in ((3, 1, 2, 12), (5, -2, 1, 20), (4, 7, -3, 28)):
        L = a * x0 + b
        d = 1
        while abs(a * (x0 + d) + b - L) <= eps:
            d += 1
        _rec(items, "limit_epsilon_delta",
             f"For f(x) = {a}x + ({b}), lim as x tends to {x0} of f(x) = {L}. Given epsilon = {eps}, what is the largest delta such that |x - {x0}| < delta guarantees |f(x) - {L}| <= {eps}?",
             eps // abs(a), d - 1,
             f"|f(x) - {L}| = {abs(a)}|x - {x0}|, so delta = epsilon/{abs(a)}.",
             "The error is a constant multiple of the distance from the point.",
             "Divide epsilon by the absolute slope.")
    # limits_two_var
    for a, b, m in ((7, 3, 1), (6, 1, 2), (11, 1, 3)):
        val = Fraction(a + b * m * m, 1 + m * m)
        assert val.denominator == 1
        t = Fraction(1, 1000)
        direct = (a * t * t + b * (m * t) ** 2) / (t * t + (m * t) ** 2)
        _rec(items, "limits_two_var",
             f"Let f(x, y) = ({a}x^2 + {b}y^2)/(x^2 + y^2). What value does f approach as (x, y) tends to (0, 0) along the line y = {m}x?",
             int(val), int(direct),
             f"On y = {m}x the ratio is ({a} + {b}*{m}^2)/(1 + {m}^2).",
             "Substitute y = m x and cancel x^2.",
             "Evaluate the resulting constant.")
    # line_coding_pcm
    for fmax, L in ((4000, 256), (3400, 128), (20000, 65536)):
        bits = next(n for n in range(1, 40) if 2 ** n >= L)
        _rec(items, "line_coding_pcm",
             f"A signal with maximum frequency {fmax} Hz is sampled at the Nyquist rate and quantised to {L} levels using PCM. What is the bit rate in bits per second?",
             2 * fmax * (L.bit_length() - 1), 2 * fmax * bits,
             f"Sample at {2 * fmax} Hz with {bits} bits per sample.",
             "Bits per sample is log2 of the number of levels.",
             "Multiply the sampling rate by bits per sample.")
    for bits_s in ("1100101", "10110", "00111010"):
        lv = []
        for ch in bits_s:
            lv += [1, -1] if ch == "1" else [-1, 1]  # Manchester: 1 = high then low
        trans = sum(1 for i in range(1, len(lv)) if lv[i] != lv[i - 1])
        formula = len(bits_s) + sum(1 for i in range(1, len(bits_s)) if bits_s[i] == bits_s[i - 1])
        _rec(items, "line_coding_pcm",
             f"The bit string {bits_s} is sent with Manchester coding (1 is a high-to-low transition in the middle of the bit, 0 is low-to-high). Counting every change of signal level from the first half-bit to the last, how many transitions occur?",
             formula, trans,
             "Each bit has one mid-bit transition; an extra one occurs at a boundary when adjacent bits are equal.",
             "Equal neighbours force a boundary transition.",
             "Add the number of bits to the number of equal adjacent pairs.")
    # linear_bounded_automata
    for q, g, n in ((2, 3, 3), (3, 2, 4), (4, 3, 2)):
        brute = sum(1 for _s in range(q) for _p in range(n) for _t in product(range(g), repeat=n))
        _rec(items, "linear_bounded_automata",
             f"A linear bounded automaton has {q} states and a tape alphabet of {g} symbols. On an input of length {n} it never leaves the {n} input cells. How many distinct configurations (state, head position, tape contents) exist?",
             q * n * g ** n, brute,
             f"Configurations = states * positions * tape contents = {q}*{n}*{g}^{n}.",
             "The tape contents are a string of fixed length.",
             "Multiply the three independent choices.")


def generate():
    _SEEN.clear()
    items = []
    _build(items)
    return items


if __name__ == "__main__":
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join(json.dumps(i, sort_keys=True) + "\n" for i in generate()))
