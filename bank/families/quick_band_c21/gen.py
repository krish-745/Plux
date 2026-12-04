"""Three code-solved, independently re-derived hard checks for each T193 missing CS unit (chunk 21)."""
import random
import re
from collections import Counter
from functools import lru_cache
from itertools import product

from bank.common import PARTS, write_items

FAMILY = "quick_band_c21"
BANDS = {"hard": (12, 3), "medium": (8, 2)}


def item(skill, n, prompt, answer, check, method, check_method, work, nudge, step, tol=0, band="hard"):
    if str(answer) != str(check):
        raise ValueError(f"independent receipt differs for {skill} {n}")
    raw, part = BANDS[band]
    return {"id": f"g_{FAMILY}_{skill}_{n:02d}", "family": FAMILY, "question_text": prompt,
            "source_kind": "generated", "needs_figure": False, "format": "numeric",
            "answer": str(answer), "answer_value": float(answer), "tolerance": tol,
            "checked_by": method, "key_receipt": {"method": f"independent: {check_method}", "value": str(check)},
            "solution": f"{work} The result is {answer}.", "hint": {"nudge": nudge, "step": step},
            "tests": [{"skill": skill, "w": 1.0}],
            "difficulty_parts": dict(zip(PARTS, (part,) * 4, strict=True)), "difficulty_raw": raw}


# 1. Reaching definitions -------------------------------------------------------------------
def make_cfg(rnd, nblocks):
    defs, blocks, did = [], [], 0
    for b in range(nblocks):
        mine = []
        for _ in range(rnd.randint(1, 2)):
            did += 1
            mine.append((did, rnd.choice("xyz")))
        blocks.append(mine)
    edges = {(b, b + 1) for b in range(nblocks - 1)}
    for _ in range(3):
        a, c = rnd.randrange(nblocks), rnd.randrange(nblocks)
        if a != c:
            edges.add((a, c))
    return blocks, sorted(edges)


def reaching_bitset(blocks, edges):
    n = len(blocks)
    all_defs = {d: v for b in blocks for d, v in b}
    gen, kill = [], []
    for b in blocks:
        last = {v: d for d, v in b}
        g = set(last.values())
        gen.append(g)
        kill.append({d for d, v in all_defs.items() if v in last and d not in g})
    preds = {b: [a for a, c in edges if c == b] for b in range(n)}
    inn, out = [set() for _ in range(n)], [set(g) for g in gen]
    changed = True
    while changed:
        changed = False
        for b in range(n):
            inn[b] = set().union(*(out[p] for p in preds[b])) if preds[b] else set()
            new = gen[b] | (inn[b] - kill[b])
            if new != out[b]:
                out[b], changed = new, True
    return sum(len(s) for s in inn)


def reaching_paths(blocks, edges):
    succ = {b: [c for a, c in edges if a == b] for b in range(len(blocks))}
    reach = [set() for _ in blocks]
    for b, mine in enumerate(blocks):
        last = {v: d for d, v in mine}
        for var, d in last.items():
            stack, seen = list(succ[b]), set()
            while stack:
                x = stack.pop()
                if x in seen:
                    continue
                seen.add(x)
                reach[x].add(d)
                if not any(v == var for _, v in blocks[x]):
                    stack += succ[x]
    return sum(len(s) for s in reach)


def reaching_definitions():
    rnd = random.Random(2101)
    out = []
    for i, nb in enumerate([6, 7, 8], 1):
        blocks, edges = make_cfg(rnd, nb)
        a, b = reaching_bitset(blocks, edges), reaching_paths(blocks, edges)
        text = "; ".join(f"B{k}: " + ", ".join(f"d{d}:{v}=..." for d, v in blk) for k, blk in enumerate(blocks))
        out.append(item("reaching_definitions", i, f"A control-flow graph has blocks and definitions {text}. Edges: {[(f'B{a_}', f'B{b_}') for a_, b_ in edges]}. B0 is the entry and no definition reaches it from outside. Solve the reaching-definitions analysis. What is the sum, over all blocks, of the number of definitions in IN[B]?", a, b, "iterative gen/kill dataflow to a fixed point", "per-definition path search stopped by redefinitions", "OUT[B] = gen[B] union (IN[B] minus kill[B]); only the last definition of a variable in a block is generated.", "Iterate until no OUT set changes, handling loops.", "Add the sizes of all IN sets."))
    return out


# 2. Recognizable vs decidable: dovetailing ------------------------------------------------------
def dovetail_sim(halts):
    """halts[j] = steps machine j+1 needs to accept, or None if it never halts."""
    steps_done, stage = 0, 0
    while True:
        stage += 1
        for j in range(1, stage + 1):
            s = halts[j - 1] if j <= len(halts) else None
            for t in range(1, stage + 1):
                steps_done += 1
                if s is not None and t == s:
                    return steps_done
    return None


def dovetail_formula(halts):
    best = None
    for k in range(1, 200):
        for j in range(1, k + 1):
            s = halts[j - 1] if j <= len(halts) else None
            if s is not None and s <= k:
                best = (k, j, s)
                break
        if best:
            break
    k, j, s = best
    return sum(m * m for m in range(1, k)) + (j - 1) * k + s


def recognizable_decidable():
    cases = [[None, 7, None, 3, 9], [None, None, 11, None, 6, 5], [None, 14, None, None, 9, None, 12, 10]]
    out = []
    for i, halts in enumerate(cases, 1):
        a, b = dovetail_sim(halts), dovetail_formula(halts)
        listing = ", ".join(f"M{j} {'never halts' if s is None else f'accepts after exactly {s} steps'}" for j, s in enumerate(halts, 1))
        out.append(item("recognizable_decidable", i, f"A recognizer for a union of languages dovetails machines M1, M2, ... on an input. Stage k runs M1, M2, ..., Mk in that order, each restarted from scratch for at most k steps (1 step costs 1 unit of simulation time), and it stops immediately when a machine accepts. Machines: {listing}; machines beyond these never halt. How many simulation steps have been executed in total when the recognizer first accepts?", a, b, "stage-by-stage dovetailing simulation", "closed-form sum of completed stages plus partial stage", "A machine that needs s steps can only be accepted in a stage k with k >= its index and k >= s.", "Find the first stage and machine that succeeds, then add all earlier stages' work.", "Earlier stages cost k*k each; in the final stage add k per earlier machine plus the accepting steps."))
    return out


# 3. Recursion with an explicit stack ----------------------------------------------------------
def ackermann_depth_recursive(m0, n0):
    best = {"d": 0, "calls": 0}

    def ack(m, n, d):
        best["d"] = max(best["d"], d)
        best["calls"] += 1
        if m == 0:
            return n + 1
        if n == 0:
            return ack(m - 1, 1, d + 1)
        return ack(m - 1, ack(m, n - 1, d + 1), d + 1)
    ack(m0, n0, 1)
    return best["d"]


def ackermann_depth_stack(m0, n0):
    stack, ret, deepest = [[m0, n0, 0]], None, 1
    while stack:
        deepest = max(deepest, len(stack))
        frame = stack[-1]
        m, n, stage = frame
        if stage == 0:
            if m == 0:
                ret = n + 1
                stack.pop()
            elif n == 0:
                frame[2] = 2
                stack.append([m - 1, 1, 0])
            else:
                frame[2] = 1
                stack.append([m, n - 1, 0])
        elif stage == 1:
            frame[2] = 2
            stack.append([m - 1, ret, 0])
        else:
            stack.pop()
    return deepest


def recursion_with_explicit_stack():
    out = []
    for i, (m, n) in enumerate([(2, 3), (3, 2), (3, 3)], 1):
        a = ackermann_depth_recursive(m, n)
        # Explicit-stack machine keeps at most one pending "outer" frame per recursion level plus the live call.
        b = ackermann_depth_stack(m, n)
        out.append(item("recursion_with_explicit_stack", i, f"The recursive function A(m,n) is: if m=0 return n+1; if n=0 return A(m-1,1); otherwise return A(m-1, A(m, n-1)). Counting the initial call as depth 1 and every active (not yet returned) call as one frame, what is the maximum number of simultaneously active calls during A({m},{n})?", a, b, "instrumented recursion tracking active-call depth", "explicit continuation-stack machine", "Each nested A(m, n-1) call must finish before the outer call to A(m-1, ...) starts.", "Simulate with a stack of pending outer calls instead of the system call stack.", "Track the largest stack size reached."))
    return out


# 4. Recursive descent -----------------------------------------------------------------------------
def tokenise(s):
    return re.findall(r"id|[+*()]", s)


def rd_calls(tokens):
    toks, pos, calls = tokens + ["$"], [0], [0]

    def E():
        calls[0] += 1; T(); Ep()

    def Ep():
        calls[0] += 1
        if toks[pos[0]] == "+":
            pos[0] += 1; T(); Ep()

    def T():
        calls[0] += 1; F(); Tp()

    def Tp():
        calls[0] += 1
        if toks[pos[0]] == "*":
            pos[0] += 1; F(); Tp()

    def F():
        calls[0] += 1
        if toks[pos[0]] == "id":
            pos[0] += 1
        else:
            assert toks[pos[0]] == "(", toks
            pos[0] += 1; E()
            assert toks[pos[0]] == ")"
            pos[0] += 1
    E()
    assert toks[pos[0]] == "$"
    return calls[0]


TABLE = {("E", "id"): ["T", "E'"], ("E", "("): ["T", "E'"], ("E'", "+"): ["+", "T", "E'"], ("E'", ")"): [], ("E'", "$"): [],
         ("T", "id"): ["F", "T'"], ("T", "("): ["F", "T'"], ("T'", "*"): ["*", "F", "T'"], ("T'", "+"): [], ("T'", ")"): [], ("T'", "$"): [],
         ("F", "id"): ["id"], ("F", "("): ["(", "E", ")"]}


def ll1_expansions(tokens):
    toks, pos, stack, count = tokens + ["$"], 0, ["E"], 0
    while stack:
        top = stack.pop()
        if top in {"E", "E'", "T", "T'", "F"}:
            count += 1
            stack.extend(reversed(TABLE[(top, toks[pos])]))
        else:
            assert top == toks[pos]
            pos += 1
    assert toks[pos] == "$"
    return count


def recursive_descent():
    out = []
    for i, s in enumerate(["id+id*id", "(id+id)*(id*id)+id", "id*(id+id*(id+id))+id*id"], 1):
        a, b = rd_calls(tokenise(s)), ll1_expansions(tokenise(s))
        out.append(item("recursive_descent", i, f"A recursive-descent parser has one procedure for each nonterminal of E→T E', E'→+T E' | ε, T→F T', T'→*F T' | ε, F→(E) | id, chosen by one token of lookahead. Every call to E, E', T, T' or F counts, including calls that match ε. How many procedure calls occur when it parses {s} to end of input?", a, b, "instrumented recursive-descent parser", "LL(1) table-driven stack parser counting nonterminal expansions", "One procedure call corresponds to one nonterminal node in the parse tree.", "Parse the expression and count every nonterminal node, including the ε-expanding E' and T' calls.", "Count either calls in the parser or nonterminal nodes in the parse tree."))
    return out


# 5. Regex / automata equivalence: minimal DFA size ---------------------------------------------------------
def render(r):
    k = r[0]
    if k == "lit":
        return r[1]
    if k == "cat":
        return f"(?:{render(r[1])}{render(r[2])})"
    if k == "alt":
        return f"(?:{render(r[1])}|{render(r[2])})"
    return f"(?:{render(r[1])})*"


def pretty(r):
    k = r[0]
    if k == "lit":
        return r[1]
    if k == "cat":
        return f"({pretty(r[1])}{pretty(r[2])})"
    if k == "alt":
        return f"({pretty(r[1])}|{pretty(r[2])})"
    return f"({pretty(r[1])})*"


def thompson(r, counter):
    s, f = next(counter), next(counter)
    k = r[0]
    trans = []
    if k == "lit":
        trans.append((s, r[1], f))
    elif k == "cat":
        s1, f1, t1 = thompson(r[1], counter)
        s2, f2, t2 = thompson(r[2], counter)
        trans += t1 + t2 + [(s, None, s1), (f1, None, s2), (f2, None, f)]
    elif k == "alt":
        s1, f1, t1 = thompson(r[1], counter)
        s2, f2, t2 = thompson(r[2], counter)
        trans += t1 + t2 + [(s, None, s1), (s, None, s2), (f1, None, f), (f2, None, f)]
    else:
        s1, f1, t1 = thompson(r[1], counter)
        trans += t1 + [(s, None, s1), (f1, None, s1), (s, None, f), (f1, None, f)]
    return s, f, trans


def itertools_count():
    n = 0
    while True:
        yield n
        n += 1


def minimal_dfa_size(r):
    s, f, trans = thompson(r, itertools_count())

    def closure(states):
        stack, seen = list(states), set(states)
        while stack:
            q = stack.pop()
            for a, c, b in trans:
                if a == q and c is None and b not in seen:
                    seen.add(b); stack.append(b)
        return frozenset(seen)
    start = closure({s})
    dfa, work, delta = {start}, [start], {}
    while work:
        cur = work.pop()
        for c in "ab":
            nxt = closure({b for a, ch, b in trans if a in cur and ch == c})
            delta[(cur, c)] = nxt
            if nxt not in dfa:
                dfa.add(nxt); work.append(nxt)
    part = {q: f in q for q in dfa}
    while True:
        sig = {q: (part[q], part[delta[(q, "a")]], part[delta[(q, "b")]]) for q in dfa}
        ids = {v: i for i, v in enumerate(sorted(set(sig.values()), key=repr))}
        new = {q: ids[sig[q]] for q in dfa}
        if len(set(new.values())) == len(set(part.values())) and all(
                (new[p] == new[q]) == (part[p] == part[q]) for p in dfa for q in dfa):
            return len(set(new.values()))
        part = new


def nerode_classes(r, bound=7):
    pattern = re.compile(render(r))
    strings = ["".join(w) for n in range(bound + 1) for w in product("ab", repeat=n)]
    signatures = {tuple(bool(pattern.fullmatch(p + s)) for s in strings) for p in strings}
    return len(signatures)


def regex_automata_equivalence():
    lit = lambda c: ("lit", c)
    cat = lambda x, y: ("cat", x, y)
    alt = lambda x, y: ("alt", x, y)
    star = lambda x: ("star", x)
    regs = [cat(cat(cat(star(alt(lit("a"), lit("b"))), lit("a")), lit("b")), lit("b")),
            star(alt(cat(lit("a"), lit("b")), cat(lit("b"), lit("a")))),
            cat(cat(star(lit("a")), cat(lit("b"), star(lit("a")))), cat(lit("b"), star(alt(lit("a"), cat(lit("b"), lit("a"))))))]
    out = []
    for i, r in enumerate(regs, 1):
        a, b = minimal_dfa_size(r), nerode_classes(r)
        out.append(item("regex_automata_equivalence", i, f"Over the alphabet {{a,b}}, the regular expression is {pretty(r)}. Convert it to an equivalent complete DFA (including a dead state if one is needed) and minimise it. How many states does the minimal complete DFA have?", a, b, "Thompson NFA, subset construction and partition refinement", "Myhill-Nerode classes of prefixes tested against the regex", "Equivalent regex, NFA and DFA recognise the same language; minimal DFA states are Myhill-Nerode classes.", "Build the NFA, determinise it, then merge indistinguishable states.", "Count the classes after refinement, remembering the dead state when a prefix can never be completed."))
    return out


# 6. Registers and shift registers ---------------------------------------------------------------------------
def shift_step(state, taps, mode, width):
    bits = [(state >> k) & 1 for k in range(width)]
    fb = 0
    for t in taps:
        fb ^= bits[t]
    if mode == "and_or":
        fb = (bits[taps[0]] & bits[taps[1]]) | (fb ^ 1 if bits[0] == 0 else 0)
    return ((state << 1) | fb) & ((1 << width) - 1)


def rho_simulation(start, step):
    seen, order, s = {}, [], start
    while s not in seen:
        seen[s] = len(order); order.append(s); s = step(s)
    return len(order)


def rho_floyd(start, step):
    tort, hare = step(start), step(step(start))
    while tort != hare:
        tort, hare = step(tort), step(step(hare))
    mu, tort = 0, start
    while tort != hare:
        tort, hare, mu = step(tort), step(hare), mu + 1
    lam, hare = 1, step(tort)
    while tort != hare:
        hare, lam = step(hare), lam + 1
    return mu + lam


def registers_shift_registers():
    out = []
    specs = [(5, (4, 2), "xor", 0b00001), (6, (5, 4), "xor", 0b000101), (6, (5, 2), "and_or", 0b000110), (7, (6, 5), "and_or", 0b0000011)]
    for i, (width, taps, mode, start) in enumerate([specs[0], specs[2], specs[3]], 1):
        step = lambda s, w=width, t=taps, m=mode: shift_step(s, t, m, w)
        a, b = rho_simulation(start, step), rho_floyd(start, step)
        rule = f"new bit = bit{taps[0]} XOR bit{taps[1]}"
        if mode == "and_or":
            rule = f"new bit = (bit{taps[0]} AND bit{taps[1]}) OR (bit0 = 0 AND (bit{taps[0]} XOR bit{taps[1]}) = 0)"
        out.append(item("registers_shift_registers", i, f"A {width}-bit left-shift register (bit0 is the least-significant bit) shifts every clock: all bits move up one place, the top bit is discarded, and bit0 receives the feedback bit computed from the old state. Feedback: {rule}. Starting from the binary state {start:0{width}b}, how many distinct states does the register visit before the first repeat (counting the starting state)?", a, b, "state-trace simulation with a visited set", "Floyd cycle detection for tail length plus cycle length", "Simulate clock by clock and watch for the first repeated state.", "The count equals the tail length plus the cycle length.", "List successive states until one reappears."))
    return out


# 7. Regular closure properties ---------------------------------------------------------------------------
def dfa_mod(letter, m, residues):
    table = {(q, c): (q + (c == letter)) % m for q in range(m) for c in "ab"}
    return table, 0, {q for q in range(m) if q in residues}


def dfa_substring(pat):
    n = len(pat)
    table = {}
    for q in range(n + 1):
        for c in "ab":
            if q == n:
                table[(q, c)] = n
                continue
            s = pat[:q] + c
            k = min(len(s), n)
            while k and s[-k:] != pat[:k]:
                k -= 1
            table[(q, c)] = k
    return table, 0, {n}


def dfa_len_mod(m, residues):
    return {(q, c): (q + 1) % m for q in range(m) for c in "ab"}, 0, set(residues)


def count_product(dfas, combine, n):
    counts = {tuple(d[1] for d in dfas): 1}
    for _ in range(n):
        nxt = Counter()
        for st, ways in counts.items():
            for c in "ab":
                nxt[tuple(d[0][(q, c)] for d, q in zip(dfas, st, strict=True))] += ways
        counts = nxt
    return sum(w for st, w in counts.items() if combine(*(q in d[2] for d, q in zip(dfas, st, strict=True))))


def regular_closure_properties():
    cases = [
        (lambda s: s.count("a") % 3 == 0, lambda s: "bb" in s, lambda s: len(s) % 4 in (0, 1), lambda x, y, z: (x and not y) or z,
         (dfa_mod("a", 3, {0}), dfa_substring("bb"), dfa_len_mod(4, {0, 1})), "(L1 minus L2) union L3", "L1 = strings whose number of a's is divisible by 3; L2 = strings containing bb; L3 = strings whose length mod 4 is 0 or 1"),
        (lambda s: s.count("b") % 2 == 1, lambda s: "aba" in s, lambda s: len(s) % 3 == 2, lambda x, y, z: (not x or y) and not z,
         (dfa_mod("b", 2, {1}), dfa_substring("aba"), dfa_len_mod(3, {2})), "(complement of L1 union L2) intersect complement of L3", "L1 = strings with an odd number of b's; L2 = strings containing aba; L3 = strings whose length mod 3 is 2"),
        (lambda s: s.count("a") % 4 == 1, lambda s: "abb" in s, lambda s: s.count("b") % 3 == 2, lambda x, y, z: (x ^ y) and not z,
         (dfa_mod("a", 4, {1}), dfa_substring("abb"), dfa_mod("b", 3, {2})), "(L1 symmetric-difference L2) minus L3", "L1 = strings whose number of a's mod 4 is 1; L2 = strings containing abb; L3 = strings whose number of b's mod 3 is 2"),
    ]
    out = []
    for i, (p1, p2, p3, combine, dfas, expr, desc) in enumerate(cases, 1):
        n = 11 if i == 1 else 12
        a = count_product(list(dfas), combine, n)
        b = sum(1 for w in product("ab", repeat=n) if combine(p1("".join(w)), p2("".join(w)), p3("".join(w))))
        out.append(item("regular_closure_properties", i, f"Over {{a,b}}: {desc}. How many strings of length exactly {n} belong to {expr}?", a, b, "product-DFA path counting", "direct predicate test of every string", "Regular languages are closed under union, intersection, difference and complement, so a product DFA accepts the combination.", "Count strings by running the product automaton for the given length, or test each length-12 string against the Boolean combination.", "Use the Boolean combination of the three acceptance conditions on the product states."))
    return out


# 8. Regular grammars -------------------------------------------------------------------------------------
def grammar_counts_subsets(rules, start, n):
    cur = Counter({frozenset({start}): 1})
    for _ in range(n):
        nxt = Counter()
        for subset, ways in cur.items():
            for c in "ab":
                target = frozenset(b for a, ch, b in rules if a in subset and ch == c and b is not None)
                nxt[target] += ways
        cur = nxt
    eps = {r[0] for r in rules if r[1] is None}
    return sum(w for subset, w in cur.items() if subset & eps)


def grammar_brute(rules, start, n):
    rhs = {}
    for a, ch, b in rules:
        rhs.setdefault(a, []).append((ch, b))

    @lru_cache(None)
    def derives(nt, s):
        for ch, b in rhs.get(nt, []):
            if ch is None and s == "":
                return True
            if ch is not None and s and s[0] == ch and derives(b, s[1:]):
                return True
        return False
    return sum(1 for w in product("ab", repeat=n) if derives(start, "".join(w)))


def regular_grammars():
    n = 10
    grammars = [
        ([("S", "a", "S"), ("S", "b", "A"), ("A", "a", "B"), ("A", "b", "S"), ("B", "a", "B"), ("B", None, None), ("S", None, None)],
         "S→aS | bA | ε; A→aB | bS; B→aB | ε"),
        ([("S", "a", "A"), ("S", "a", "B"), ("A", "b", "A"), ("A", "a", "C"), ("B", "a", "B"), ("B", "b", "C"), ("C", "a", "S"), ("C", None, None)],
         "S→aA | aB; A→bA | aC; B→aB | bC; C→aS | ε"),
        ([("S", "b", "S"), ("S", "a", "A"), ("A", "a", "B"), ("A", "b", "S"), ("B", "a", "B"), ("B", "b", "C"), ("C", "a", "A"), ("C", "b", "C"), ("C", None, None), ("A", None, None)],
         "S→bS | aA; A→aB | bS | ε; B→aB | bC; C→aA | bC | ε"),
    ]
    out = []
    for i, (rules, text) in enumerate(grammars, 1):
        a, b = grammar_counts_subsets(rules, "S", n), grammar_brute(rules, "S", n)
        out.append(item("regular_grammars", i, f"A right-linear grammar over {{a,b}} has start symbol S and productions {text}. How many distinct strings of length exactly {n} does it generate? (The grammar may be ambiguous, so count strings, not derivations.)", a, b, "subset-construction counting of distinct strings", "memoised derivability test over every length-10 string", "A right-linear grammar is an NFA; distinct strings correspond to subset states, not derivation paths.", "Track the set of nonterminals reachable after each prefix.", "Add the number of strings whose final subset contains a nonterminal with an ε production."))
    return out


def generate(seed=0):
    if seed != 0:
        raise ValueError(f"{FAMILY} is deterministic and accepts seed=0 only")
    return [it for build in (reaching_definitions, recognizable_decidable, recursion_with_explicit_stack, recursive_descent, regex_automata_equivalence,
                             registers_shift_registers, regular_closure_properties, regular_grammars) for it in build()]


if __name__ == "__main__":
    print(write_items(FAMILY, generate(seed=0)))
