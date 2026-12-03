"""Three code-solved, independently re-derived hard checks for each T193 missing CS unit."""
from fractions import Fraction
from functools import lru_cache
from itertools import permutations, product
from math import comb

from bank.common import PARTS, write_items

FAMILY = "quick_band_c18"
HARD = dict(zip(PARTS, (3, 3, 3, 3), strict=True))


def item(skill, n, prompt, answer, check, method, check_method, work, nudge, step, tol=0):
    if str(answer) != str(check):
        raise ValueError(f"independent receipt differs for {skill} {n}")
    return {"id": f"g_{FAMILY}_{skill}_{n:02d}", "family": FAMILY, "question_text": prompt,
            "source_kind": "generated", "needs_figure": False, "format": "numeric",
            "answer": str(answer), "answer_value": float(answer), "tolerance": tol,
            "checked_by": method, "key_receipt": {"method": f"independent: {check_method}", "value": str(check)},
            "solution": f"{work} The result is {answer}.", "hint": {"nudge": nudge, "step": step},
            "tests": [{"skill": skill, "w": 1.0}], "difficulty_parts": HARD.copy(), "difficulty_raw": 12}


def rounded(value, places):
    scaled = value * 10 ** places
    if abs(scaled - scaled.__floor__() - Fraction(1, 2)) < Fraction(1, 50):
        raise ValueError("rounding tie risk")
    return f"{round(scaled) / 10 ** places:.{places}f}"


# 1. Parameter passing -----------------------------------------------------------------
def run_proc(mode, x0, p, q, r):
    """Simulate f(a,b){a=a+p; b=b*q; x=x+r; return a+b+x} called as f(x,x) over named cells."""
    mem = {"x": x0}
    loc = {"a": "x", "b": "x"} if mode == "reference" else {"a": "a", "b": "b"}
    if mode != "reference":
        mem["a"] = mem["b"] = x0
    mem[loc["a"]] += p
    mem[loc["b"]] *= q
    mem["x"] += r
    ret = mem[loc["a"]] + mem[loc["b"]] + mem["x"]
    if mode == "value-result":
        mem["x"] = mem["a"]
        mem["x"] = mem["b"]
    return ret + mem["x"]


def closed_form(mode, x0, p, q, r):
    if mode == "value":
        return (x0 + p) + x0 * q + 2 * (x0 + r)
    if mode == "reference":
        return 4 * ((x0 + p) * q + r)
    return (x0 + p) + x0 * q + (x0 + r) + x0 * q


def passing():
    out = []
    for i, (mode, x0, p, q, r) in enumerate([("reference", 3, 2, 3, 4), ("value-result", 5, 3, 2, 6), ("value", 4, 5, 3, 7)], 1):
        a, b = run_proc(mode, x0, p, q, r), closed_form(mode, x0, p, q, r)
        out.append(item("parameter_passing_modes", i, f"Global x={x0}. Procedure f(a,b) executes a=a+{p}; b=b*{q}; x=x+{r}; return a+b+x. The call is f(x,x) using {mode} parameter passing (value-result copies a then b back to x when f returns, after the return expression is evaluated). Find (the returned value) + (the final value of x).", a, b, "memory-cell simulation of the call", "closed-form algebra for each passing mode", f"Simulate the cells under {mode}.", "Decide whether a, b and x are separate cells, one aliased cell, or copied out at return.", "Apply the three assignments in order, evaluate the return expression, then apply any copy-out."))
    return out


# 2. Parse trees --------------------------------------------------------------------------
def tree_count_cyk(tokens):
    n = len(tokens)
    cnt = {}
    for length in range(1, n + 1):
        for i in range(n - length + 1):
            j = i + length
            total = 1 if length == 1 and tokens[i] == "n" else 0
            if length >= 3 and tokens[i] == "(" and tokens[j - 1] == ")":
                total += cnt.get((i + 1, j - 1), 0)
            for k in range(i + 1, j - 1):
                if tokens[k] in "+*":
                    total += cnt.get((i, k), 0) * cnt.get((k + 1, j), 0)
            cnt[(i, j)] = total
    return cnt[(0, n)]


def tree_count_catalan(s):
    ops, inner, depth, start = 0, 1, 0, 0
    for idx, ch in enumerate(s):
        if ch == "(":
            if depth == 0:
                start = idx + 1
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth == 0:
                inner *= tree_count_catalan(s[start:idx])
        elif depth == 0 and ch in "+*":
            ops += 1
    return inner * comb(2 * ops, ops) // (ops + 1)


def parse_trees():
    out = []
    for i, s in enumerate(["n+n*n+(n*n+n)", "(n+n*n)*n+n*n+n", "(n+(n*n+n))*(n+n)+n*n"], 1):
        a, b = tree_count_cyk(list(s)), tree_count_catalan(s)
        out.append(item("parse_trees_ambiguity", i, f"Grammar: E → E+E | E*E | (E) | n, with no precedence or associativity rules. How many distinct parse trees does {s} have?", a, b, "interval-DP parse-tree counting", "Catalan products over parenthesis-free operator runs", "A parenthesised group is one atom with its own count; each top-level operator run with k operators contributes Catalan(k).", "Ambiguity multiplies: independent groupings at the top level and inside each bracket.", "Count top-level binary operators k for Catalan(k), then multiply by the count inside every bracket."))
    return out


# 3. LR conflicts -------------------------------------------------------------------------
def lr_prep(rules):
    nts = {lhs for lhs, _ in rules}
    prods = [("S'", (rules[0][0],))] + rules
    follow = {nt: set() for nt in nts}
    first = {nt: set() for nt in nts}
    follow[rules[0][0]].add("$")
    changed = True
    while changed:
        before = (sum(map(len, first.values())), sum(map(len, follow.values())))
        for lhs, rhs in rules:
            first[lhs] |= first[rhs[0]] if rhs[0] in nts else {rhs[0]}
            for pos, sym in enumerate(rhs):
                if sym in nts:
                    if pos + 1 < len(rhs):
                        nxt = rhs[pos + 1]
                        follow[sym] |= first[nxt] if nxt in nts else {nxt}
                    else:
                        follow[sym] |= follow[lhs]
        changed = before != (sum(map(len, first.values())), sum(map(len, follow.values())))
    return nts, prods, follow


def conflicts_closure(rules):
    nts, prods, follow = lr_prep(rules)

    def close(items):
        items = set(items)
        grew = True
        while grew:
            grew = False
            for (pi, dot) in list(items):
                rhs = prods[pi][1]
                if dot < len(rhs) and rhs[dot] in nts:
                    for qi, (lhs, _) in enumerate(prods):
                        if lhs == rhs[dot] and (qi, 0) not in items:
                            items.add((qi, 0)); grew = True
        return frozenset(items)

    start = close({(0, 0)})
    states, work = {start}, [start]
    while work:
        st = work.pop()
        for sym in {prods[pi][1][d] for pi, d in st if d < len(prods[pi][1])}:
            nxt = close({(pi, d + 1) for pi, d in st if d < len(prods[pi][1]) and prods[pi][1][d] == sym})
            if nxt not in states:
                states.add(nxt); work.append(nxt)
    total = 0
    for st in states:
        acts = {}
        for pi, d in st:
            lhs, rhs = prods[pi]
            if d < len(rhs) and rhs[d] not in nts:
                acts.setdefault(rhs[d], set()).add("shift")
            if d == len(rhs) and pi:
                for t in follow[lhs]:
                    acts.setdefault(t, set()).add(f"reduce{pi}")
        total += sum(1 for v in acts.values() if len(v) > 1)
    return total


def conflicts_nfa(rules):
    nts, prods, follow = lr_prep(rules)

    def eps(states):
        stack, seen = list(states), set(states)
        while stack:
            pi, d = stack.pop()
            rhs = prods[pi][1]
            if d < len(rhs) and rhs[d] in nts:
                for qi in (q for q, pr in enumerate(prods) if pr[0] == rhs[d]):
                    if (qi, 0) not in seen:
                        seen.add((qi, 0)); stack.append((qi, 0))
        return frozenset(seen)

    symbols = nts | {s for _, rhs in prods for s in rhs}
    dfa = {eps({(0, 0)})}
    frontier = list(dfa)
    while frontier:
        cur = frontier.pop()
        for sym in symbols:
            moved = {(pi, d + 1) for pi, d in cur if d < len(prods[pi][1]) and prods[pi][1][d] == sym}
            if moved:
                nxt = eps(moved)
                if nxt not in dfa:
                    dfa.add(nxt); frontier.append(nxt)
    total = 0
    for st in dfa:
        shifts = {prods[pi][1][d] for pi, d in st if d < len(prods[pi][1]) and prods[pi][1][d] not in nts}
        reduces = [(pi, t) for pi, d in st if pi and d == len(prods[pi][1]) for t in follow[prods[pi][0]]]
        for t in shifts | {t for _, t in reduces}:
            if (t in shifts) + sum(1 for _, rt in reduces if rt == t) > 1:
                total += 1
    return total


def parser_conflicts():
    grammars = [
        ([("S", ("L", "=", "R")), ("S", ("R",)), ("L", ("*", "R")), ("L", ("i",)), ("R", ("L",))], "S→L=R | R, L→*R | i, R→L"),
        ([("E", ("E", "+", "E")), ("E", ("E", "*", "E")), ("E", ("i",))], "E→E+E | E*E | i"),
        ([("E", ("E", "+", "E")), ("E", ("E", "*", "E")), ("E", ("-", "E")), ("E", ("i",))], "E→E+E | E*E | -E | i"),
    ]
    out = []
    for i, (rules, text) in enumerate(grammars, 1):
        a, b = conflicts_closure(rules), conflicts_nfa(rules)
        out.append(item("parser_conflicts", i, f"Build the canonical LR(0) automaton for the augmented grammar {text} and an SLR(1) table (reduce on FOLLOW). How many (state, terminal) ACTION cells hold more than one action?", a, b, "closure/goto LR(0) automaton plus SLR table", "item-NFA subset construction plus per-terminal action count", "Count the multiply-defined ACTION cells of the SLR table.", "Find states containing both a completed item and a shift item, or two completed items.", "For each such state count each terminal where more than one action applies."))
    return out


# 4. Partial orders -----------------------------------------------------------------------
def extensions_dp(n, edges):
    pred = [0] * n
    for a, b in edges:
        pred[b] |= 1 << a
    ways = {0: 1}
    for mask in range(1 << n):
        if mask in ways:
            for v in range(n):
                if not mask >> v & 1 and pred[v] & mask == pred[v]:
                    ways[mask | 1 << v] = ways.get(mask | 1 << v, 0) + ways[mask]
    return ways[(1 << n) - 1]


def extensions_perm(n, edges):
    return sum(1 for p in permutations(range(n)) if all(p.index(a) < p.index(b) for a, b in edges))


def partial_orders():
    posets = [(6, [(0, 2), (1, 2), (2, 4), (3, 4), (4, 5)]), (7, [(0, 3), (1, 3), (1, 4), (2, 4), (3, 5), (4, 6)]),
              (7, [(0, 1), (0, 2), (1, 3), (2, 3), (3, 4), (5, 6), (4, 6)])]
    out = []
    for i, (n, edges) in enumerate(posets, 1):
        a, b = extensions_dp(n, edges), extensions_perm(n, edges)
        out.append(item("partial_orders", i, f"A poset on elements 0..{n-1} has cover relations {edges}, where (u,v) means u<v. How many linear extensions (total orders preserving every relation) does it have?", a, b, "downset-lattice path counting", "brute-force permutation filtering", "Count topological orders by extending down-closed sets one available element at a time.", "A linear extension adds only elements whose predecessors have all been placed.", "Count paths through the lattice of down-closed subsets, or enumerate orders and filter."))
    return out


# 5. PDA ----------------------------------------------------------------------------------
def npda_accepts(word, pushes):
    """Nondeterministic PDA: each a pushes one of `pushes` markers, each b pops one; accept on empty stack."""
    heights, seen_b = {0}, False
    for ch in word:
        if ch == "a" and not seen_b:
            heights = {h + p for h in heights for p in pushes}
        elif ch == "b":
            seen_b = True
            heights = {h - 1 for h in heights if h > 0}
        else:
            return False
        if not heights:
            return False
    return 0 in heights


def pda():
    out = []
    for i, (pushes, n) in enumerate([((1, 2), 12), ((1, 3), 14), ((2, 3), 15)], 1):
        a = sum(1 for length in range(n + 1) for w in product("ab", repeat=length) if npda_accepts("".join(w), pushes))
        lo, hi = min(pushes), max(pushes)
        b = sum(1 for na in range(n + 1) for nb in range(n + 1 - na)
                if any(nb == na * lo + k * (hi - lo) for k in range(na + 1)))
        out.append(item("pda", i, f"An NPDA reads a's then b's. On each a it nondeterministically pushes {' or '.join(map(str, pushes))} markers; each b pops one marker; it accepts by empty stack at the end of input. How many distinct strings over {{a,b}} of length at most {n} does it accept (including the empty string)?", a, b, "exhaustive NPDA configuration simulation", "counting (a-count, b-count) pairs by arithmetic", f"Accepted strings are a^i b^j where j is a sum of i pushes from {pushes}; count those with i+j<={n}.", "First describe the accepted a^i b^j pairs, then count the pairs under the length bound.", "For i a's the achievable stack heights are sums of i values from the push set."))
    return out


# 6. PDA / CFG equivalence -------------------------------------------------------------------
def min_moves_bfs(word):
    """Standard one-state PDA for S→aSb | SS | ε: expand the top S, or pop a matching terminal."""
    rules = ["aSb", "SS", ""]
    seen, frontier, steps = {(0, "S")}, [(0, "S")], 0
    while frontier:
        nxt = []
        for pos, stack in frontier:
            if pos == len(word) and not stack:
                return steps
            if not stack:
                continue
            top, rest = stack[0], stack[1:]
            if top == "S":
                for rhs in rules:
                    cfg = (pos, rhs + rest)
                    if len(cfg[1]) <= len(word) - pos + 2 and cfg not in seen:
                        seen.add(cfg); nxt.append(cfg)
            elif pos < len(word) and word[pos] == top:
                cfg = (pos + 1, rest)
                if cfg not in seen:
                    seen.add(cfg); nxt.append(cfg)
        frontier, steps = nxt, steps + 1
    return None


def min_derivation(word):
    @lru_cache(None)
    def d(i, j):
        best = 10 ** 9
        if i == j:
            best = 1
        if j - i >= 2 and word[i] == "a" and word[j - 1] == "b":
            best = min(best, 1 + d(i + 1, j - 1))
        for k in range(i + 1, j):
            best = min(best, 1 + d(i, k) + d(k, j))
        return best
    return d(0, len(word)) + len(word)


def pda_cfg():
    out = []
    for i, w in enumerate(["aabbab", "abaabbab", "aaabbbabab"], 1):
        a, b = min_moves_bfs(w), min_derivation(w)
        out.append(item("pda_cfg_equivalence", i, f"The one-state PDA built from S→aSb | SS | ε starts with S on its stack. A move either replaces a top S by a right-hand side or pops a matching terminal while reading. What is the fewest number of moves in an accepting computation on {w}?", a, b, "breadth-first search over PDA configurations", "interval DP for fewest leftmost-derivation steps plus terminal matches", "Each S expansion is one move and each input symbol is one pop.", "Moves correspond to leftmost-derivation steps plus terminal matches.", "Minimise expansions over the grammar's split structure, then add the string length."))
    return out


# 7. Performance metrics --------------------------------------------------------------------
def performance():
    out = []
    cases = [([(40, 1), (35, 2), (25, 5)], 3, 1), ([(50, 1), (30, 3), (20, 6)], 2, 2), ([(45, 2), (35, 3), (20, 8)], 4, 1)]
    for i, (mix, ghz, places) in enumerate(cases, 1):
        cpi = sum(Fraction(f, 100) * c for f, c in mix)
        a = rounded(Fraction(ghz * 1000) / cpi, places)
        n = 10 ** 6
        seconds = sum(Fraction(f * n, 100) * c for f, c in mix) / (ghz * 10 ** 9)
        b = rounded(Fraction(n) / seconds / 10 ** 6, places)
        out.append(item("performance_metrics", i, f"A processor runs at {ghz} GHz. Its instruction mix is {', '.join(f'{f}% at CPI {c}' for f, c in mix)}. What is the native MIPS rate, rounded to {places} decimal place{'s' if places != 1 else ''}?", a, b, "weighted CPI and MIPS formula", "total cycles and execution time for one million instructions", f"Average CPI is {float(cpi):.4f}; MIPS is clock in MHz divided by CPI.", "Weight each class's CPI by its fraction of instructions.", "MIPS equals clock rate in MHz divided by average CPI.", tol=0.5 * 10 ** -places))
    return out


# 8. Peterson ---------------------------------------------------------------------------------
ORDER = {"peterson": ("flag", "turn"), "swapped": ("turn", "flag")}


def peterson_sim(variant, length, want):
    total = 0
    for sched in product((0, 1), repeat=length):
        pc, flag, turn = [0, 0], [0, 0], 0
        for p in sched:
            j = 1 - p
            if pc[p] < 2:
                if ORDER[variant][pc[p]] == "flag":
                    flag[p] = 1
                else:
                    turn = j
                pc[p] += 1
            elif pc[p] == 2 and not (flag[j] and turn == j):
                pc[p] = 3
        total += bool(want(tuple(pc)))
    return total


def peterson_dp(variant, length, want):
    dist = {(0, 0, 0, 0, 0): 1}
    for _ in range(length):
        nxt = {}
        for (p0, p1, f0, f1, t), ways in dist.items():
            for who in (0, 1):
                pcs, fl, tn, j = [p0, p1], [f0, f1], t, 1 - who
                if pcs[who] < 2:
                    if ORDER[variant][pcs[who]] == "flag":
                        fl[who] = 1
                    else:
                        tn = j
                    pcs[who] += 1
                elif pcs[who] == 2 and not (fl[j] == 1 and tn == j):
                    pcs[who] = 3
                key = (pcs[0], pcs[1], fl[0], fl[1], tn)
                nxt[key] = nxt.get(key, 0) + ways
        dist = nxt
    return sum(w for (p0, p1, *_), w in dist.items() if want((p0, p1)))


def peterson():
    out = []
    specs = [("peterson", 9, lambda pc: pc[0] == 3, "P0 is in its critical section"),
             ("swapped", 9, lambda pc: pc == (3, 3), "both processes are in their critical sections"),
             ("peterson", 11, lambda pc: pc[0] == 3 and pc[1] != 3, "P0 is in its critical section and P1 is not")]
    for i, (variant, length, want, phrase) in enumerate(specs, 1):
        a, b = peterson_sim(variant, length, want), peterson_dp(variant, length, want)
        if i == 2 and a == 0:
            raise ValueError("swapped variant should expose a violation")
        entry = "set flag[i]=1, then set turn=j" if variant == "peterson" else "set turn=j, then set flag[i]=1"
        out.append(item("peterson_hardware_sync", i, f"Two processes i in {{0,1}} (j=1-i) use this entry code: {entry}, then spin while flag[j]==1 and turn==j, then enter the critical section and stay there. Each scheduler step runs one single-statement action of the chosen process (a spin test is one step; a process already in its critical section does nothing). Both start with flag=0 and turn=0. Among all 2^{length} scheduler choice sequences of length {length}, how many leave the system with {phrase}?", a, b, "brute-force schedule enumeration", "dynamic programming over reachable-state counts", f"Enumerating all {2**length} schedules and testing the final state.", "Track each process's program counter, both flags and turn.", "Count schedules by state, or enumerate them and test the final state."))
    return out


def generate(seed=0):
    if seed != 0:
        raise ValueError("quick_band_c18 is deterministic and accepts seed=0 only")
    return [it for build in (passing, parse_trees, parser_conflicts, partial_orders, pda, pda_cfg, performance, peterson) for it in build()]


if __name__ == "__main__":
    print(write_items(FAMILY, generate(seed=0)))
