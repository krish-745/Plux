"""Automata and formal languages (T047, QB-01): DFA runs, the subset construction, regular expressions, grammars.

Code writes every stem and computes every key, each one two independent ways; a draw where the two disagree is dropped:
  dfa                 run the table  vs  compose the per-letter transition maps (state questions), and for counts
                      a layer-by-layer DP  vs  brute force over every string
  nfa_to_dfa          breadth-first search of reachable subsets  vs  layer-by-layer closure up to 2^n - 1 symbols
  regular_expressions python `re.fullmatch` over every string  vs  a Brzozowski-derivative matcher on our own tree
  grammars_derivations  a fixpoint of the languages up to length n  vs  memoised span membership of every string
Every stem is our own wording (bank/SPEC.md). The difficulty rule is each builder's `parts`, each part 1 to 4.
Per skill: 4 easy, 4 medium and 4 hard items (raw 4-7, 8-11, 12-16), so bank.common.check_spread is empty.
"""
import re
from functools import cache, reduce
from itertools import product
from random import Random

from bank.common import band, write_items

FAMILY = "cs_automata"
QUOTA = 4  # items per band per skill
BANDS = ("easy", "medium", "hard")


def strings(n, alphabet="ab"):
    return ["".join(t) for t in product(alphabet, repeat=n)]


def clamp(v):
    return max(1, min(4, v))


def mcq(rng, correct, wrongs, slot):
    """options, answer letter, reasons for four distinct options with the key at `slot`; None if fewer than 3 wrongs."""
    chosen, seen = [], {correct}
    for value, reason in wrongs:
        if value not in seen:
            seen.add(value)
            chosen.append((value, reason))
        if len(chosen) == 3:
            break
    if len(chosen) < 3:
        return None
    rng.shuffle(chosen)
    chosen.insert(slot, (correct, ""))
    return [str(v) for v, _ in chosen], "ABCD"[slot], [r for _, r in chosen]


def count_wrongs(correct, n, what):
    return [(2 ** n - correct, f"Counts the {what} strings of length {n} that are rejected, not accepted."),
            (correct + 1, "Off by one: one string too many."),
            (max(correct - 1, 0), "Off by one: one string too few."),
            (correct * 2, "Doubles the count."),
            (2 ** (n - 1), "Takes half of all the strings regardless of the machine.")]


# ---------------------------------------------------------------- dfa
def dfa_run(delta, w):
    s = 0
    for c in w:
        s = delta[s][c]
    return s


def dfa_compose(delta, w):
    maps = {c: tuple(delta[s][c] for s in range(len(delta))) for c in "ab"}
    f = reduce(lambda g, c: tuple(maps[c][x] for x in g), w, tuple(range(len(delta))))
    return f[0]


def dfa_count_dp(delta, acc, n):
    cur = {0: 1}
    for _ in range(n):
        nxt = {}
        for s, c in cur.items():
            for ch in "ab":
                t = delta[s][ch]
                nxt[t] = nxt.get(t, 0) + c
        cur = nxt
    return sum(c for s, c in cur.items() if s in acc)


def dfa_count_brute(delta, acc, n):
    return sum(dfa_run(delta, w) in acc for w in strings(n))


def dfa_table(delta, acc):
    rows = ["| state | on a | on b |", "| --- | --- | --- |"]
    rows += [f"| q{s} | q{delta[s]['a']} | q{delta[s]['b']} |" for s in range(len(delta))]
    names = ", ".join(f"q{s}" for s in sorted(acc))
    return (f"A DFA over {{a, b}} has states q0 to q{len(delta) - 1}, start state q0 and accepting states {{{names}}}. "
            "Its transitions are:\n\n" + "\n".join(rows) + "\n\n")


def build_dfa(rng, kind, band_want):
    k = rng.choice([2, 3, 4, 5])
    delta = [{c: rng.randrange(k) for c in "ab"} for _ in range(k)]
    acc = set(rng.sample(range(k), rng.randint(1, k - 1)))
    base = dfa_table(delta, acc)
    if kind == "state":
        n = rng.randint(3, 9)
        w = "".join(rng.choice("ab") for _ in range(n))
        a, b = dfa_run(delta, w), dfa_compose(delta, w)
        if a != b:
            return None
        text = base + f"After reading the string `{w}` from the start state, which state is the DFA in? Give the number i of q_i."
        parts = {"concepts": 1, "length": clamp(1 + (n >= 5) + (n >= 8)), "insight": clamp(1 + (k >= 4)),
                 "calculation": clamp(1 + (k >= 4) + (n >= 7))}
        return dict(text=text, answer=a, parts=parts, wrongs=[(x, "Stops after a wrong number of symbols or misreads a row.") for x in
                    [dfa_run(delta, w[:-1]), (a + 1) % k, (a - 1) % k, dfa_run(delta, w[1:])]], by="run vs map composition",
                    solution=f"Follow the table one symbol at a time from q0: the run of `{w}` ends in q{a}.", n=n)
    if kind == "count":
        n = rng.randint(3, 8)
        a, b = dfa_count_dp(delta, acc, n), dfa_count_brute(delta, acc, n)
        if a != b or a in (0, 2 ** n):
            return None
        text = base + f"How many strings of length exactly {n} over {{a, b}} does this DFA accept?"
        parts = {"concepts": 3, "length": clamp(1 + (n >= 4) + (n >= 6) + (n >= 8)), "insight": clamp(2 + (k >= 4) + (k >= 5)),
                 "calculation": clamp(1 + (k >= 3) + (n >= 6) + (k >= 5))}
        return dict(text=text, answer=a, parts=parts, wrongs=count_wrongs(a, n, "accepted"), by="layer DP vs brute force",
                    solution=f"Count paths layer by layer: how many strings reach each state after each symbol. "
                             f"Adding the counts of the accepting states after {n} symbols gives {a}.", n=n)
    # "which": exactly one of four strings is accepted
    n = rng.randint(4, 8)
    pool = rng.sample(strings(n), 4)
    verdict = [dfa_run(delta, w) in acc for w in pool]
    if sum(verdict) != 1:
        return None
    key = pool[verdict.index(True)]
    wrongs = [(w, f"Ends in q{dfa_run(delta, w)}, which is not accepting.") for w, v in zip(pool, verdict) if not v]
    parts = {"concepts": 2, "length": clamp(1 + (n >= 5) + (n >= 7)), "insight": clamp(1 + (k >= 4)),
             "calculation": clamp(2 + (k >= 4) + (n >= 7))}
    return dict(text=base + "Which of these strings does the DFA accept?", answer=key, parts=parts, wrongs=wrongs,
                by="run vs map composition", solution=f"Run each string from q0. Only `{key}` ends in an accepting state.", n=n,
                check=lambda: all((dfa_run(delta, w) in acc) == (dfa_compose(delta, w) in acc) for w in pool))


# ---------------------------------------------------------------- nfa_to_dfa
def nfa_bfs(delta, n):
    start = frozenset([0])
    seen, queue = {start}, [start]
    while queue:
        s = queue.pop(0)
        for c in "ab":
            t = frozenset(x for q in s for x in delta[q][c])
            if t not in seen:
                seen.add(t)
                queue.append(t)
    return seen


def nfa_layers(delta, n):
    layer, seen = {frozenset([0])}, {frozenset([0])}
    for _ in range(2 ** n):  # a new subset appears within 2^n - 1 symbols
        layer = {frozenset(x for q in s for x in delta[q][c]) for s in layer for c in "ab"}
        seen |= layer
    return seen


def nfa_table(delta, acc):
    show = lambda s: "{" + ", ".join(f"q{x}" for x in sorted(s)) + "}" if s else "{}"
    rows = ["| state | on a | on b |", "| --- | --- | --- |"]
    rows += [f"| q{q} | {show(delta[q]['a'])} | {show(delta[q]['b'])} |" for q in range(len(delta))]
    names = ", ".join(f"q{s}" for s in sorted(acc))
    return (f"An NFA over {{a, b}} (no epsilon moves) has states q0 to q{len(delta) - 1}, start state q0 and accepting states "
            f"{{{names}}}. Its transitions are:\n\n" + "\n".join(rows) + "\n\n"), show


def build_nfa(rng, kind, band_want):
    n = rng.choice([2, 3, 3, 4, 4, 5])
    delta = [{c: frozenset(x for x in range(n) if rng.random() < 0.4) for c in "ab"} for _ in range(n)]
    acc = set(rng.sample(range(n), rng.randint(1, n - 1)))
    base, show = nfa_table(delta, acc)
    a, b = nfa_bfs(delta, n), nfa_layers(delta, n)
    if a != b:
        return None
    parts = {"concepts": 3, "length": clamp(n - 1), "insight": clamp(2 + (n >= 4)), "calculation": clamp(1 + (n >= 3) + (n >= 5))}
    if kind == "states":
        c = len(a)
        if c < 2:
            return None
        wrongs = [(2 ** n, "Counts every subset of the NFA's states, reachable or not."), (n, "Counts the NFA's own states."),
                  (c - 1, "Leaves out one reachable subset (often the empty set)."), (c + 1, "Counts one subset that is not reachable."),
                  (len(a - {frozenset()}), "Leaves out the empty set, which is a real, rejecting DFA state.")]
        return dict(text=base + "Build the DFA by the subset construction, starting from {q0}. How many states does it have "
                    "(count only subsets reachable from the start, and count the empty set if it is reachable)?",
                    answer=c, parts=parts, wrongs=wrongs, by="BFS vs layer closure",
                    solution=f"Expand {{q0}}, then every new subset on a and b until none is new: {c} reachable subsets.", n=n)
    if kind == "accepting":
        c = sum(bool(s & acc) for s in a)
        if c in (0, len(a)):
            return None
        wrongs = [(len(a) - c, "Counts the rejecting DFA states."), (len(a), "Counts every reachable subset, accepting or not."),
                  (c + 1, "Counts one subset too many."), (max(c - 1, 0), "Misses a subset that holds an accepting NFA state.")]
        parts["calculation"] = clamp(parts["calculation"] + 1)
        return dict(text=base + "Build the DFA by the subset construction, starting from {q0}. A DFA state accepts when it "
                    "contains an accepting NFA state. How many reachable DFA states accept?", answer=c, parts=parts,
                    wrongs=wrongs, by="BFS vs layer closure",
                    solution=f"Of the {len(a)} reachable subsets, {c} contain an accepting NFA state.", n=n)
    # "after": the subset reached on a string, as an option
    w = "".join(rng.choice("ab") for _ in range(rng.randint(2, 5)))
    run = frozenset([0])
    for ch in w:
        run = frozenset(x for q in run for x in delta[q][ch])
    if not run:
        return None
    # second way: states reachable by any path, found by trying every state sequence
    paths = {path[-1] for path in product(range(n), repeat=len(w)) if all(path[i + 1] in delta[path[i]][w[i]] for i in range(len(w) - 1))
             and path[0] in delta[0][w[0]]}
    if paths != set(run):
        return None
    wrongs = [(show(frozenset(x for x in range(n) if x not in run)), "The complement of the right set."),
              (show(frozenset(x for q in run for x in delta[q]["a" if w[-1] == "b" else "b"])), "Uses the other letter on the last step."),
              (show(frozenset(x for q in [0] for x in delta[q][w[0]])), "Stops after the first symbol."),
              (show(run | {0}), "Keeps the start state in the set by mistake."),
              (show(frozenset(sorted(run)[:-1])), "Drops one reachable state.")]
    parts["length"] = clamp(len(w) - 1)
    return dict(text=base + f"After reading `{w}` from {{q0}} in the subset construction, which set of NFA states is the DFA in?",
                answer=show(run), parts=parts, wrongs=wrongs, by="subset step vs explicit paths",
                solution=f"Apply the table to the whole current set at each symbol of `{w}`; the set after the last symbol is {show(run)}.",
                n=n, mcq_only=True)


# ---------------------------------------------------------------- regular_expressions
EPS, EMPTY = ("eps",), ("empty",)


def rx_gen(rng, depth):
    if depth == 0 or rng.random() < 0.25:
        return ("lit", rng.choice("ab"))
    op = rng.choice(["cat", "cat", "alt", "star", "opt"])
    if op in ("cat", "alt"):
        return (op, rx_gen(rng, depth - 1), rx_gen(rng, depth - 1))
    inner = rx_gen(rng, depth - 1)
    return (op, inner) if inner[0] not in ("star", "opt") else ("lit", rng.choice("ab"))


def rx_str(r, outer=0):
    k = r[0]
    if k == "lit":
        return r[1]
    if k == "cat":
        s = rx_str(r[1], 1) + rx_str(r[2], 1)
        return f"({s})" if outer == 2 else s
    if k == "alt":
        s = rx_str(r[1], 0) + "|" + rx_str(r[2], 0)
        return f"({s})" if outer >= 1 else s
    inner = rx_str(r[1], 2)
    return inner + ("*" if k == "star" else "?")


def nullable(r):
    k = r[0]
    return {"eps": True, "empty": False, "lit": False, "star": True, "opt": True}.get(k) if k not in ("cat", "alt") else \
        (nullable(r[1]) and nullable(r[2]) if k == "cat" else nullable(r[1]) or nullable(r[2]))


def deriv(r, c):
    k = r[0]
    if k in ("eps", "empty"):
        return EMPTY
    if k == "lit":
        return EPS if r[1] == c else EMPTY
    if k == "alt":
        return ("alt", deriv(r[1], c), deriv(r[2], c))
    if k == "cat":
        first = ("cat", deriv(r[1], c), r[2])
        return ("alt", first, deriv(r[2], c)) if nullable(r[1]) else first
    if k == "star":
        return ("cat", deriv(r[1], c), r)
    return deriv(r[1], c)  # opt


def rx_match_deriv(r, w):
    for c in w:
        r = deriv(r, c)
    return nullable(r)


def build_rx(rng, kind, band_want):
    tree = rx_gen(rng, rng.choice([1, 2, 2, 3]))
    s = rx_str(tree)
    if len(s) < 3 or "**" in s or not any(ch in s for ch in "|*?"):
        return None
    base = (f"Regular expression R = `{s}` over {{a, b}}. Here `|` is union, `*` is zero or more repeats and `?` is optional; "
            "concatenation has no symbol.\n\n")
    depth = max(len(s) // 4, 1)
    if kind == "count":
        n = rng.randint(3, 7)
        a = sum(bool(re.fullmatch(s, w)) for w in strings(n))
        b = sum(rx_match_deriv(tree, w) for w in strings(n))
        if a != b or a in (0, 2 ** n):
            return None
        parts = {"concepts": 3, "length": clamp(1 + (len(s) >= 6) + (n >= 6)), "insight": clamp(2 + ("*" in s) + (len(s) >= 9)),
                 "calculation": clamp(1 + (n >= 5) + (n >= 7) + ("*" in s))}
        return dict(text=base + f"How many strings of length exactly {n} over {{a, b}} does R match in full?", answer=a, parts=parts,
                    wrongs=count_wrongs(a, n, "matching"), by="re.fullmatch vs derivatives",
                    solution=f"List the length-{n} strings the expression can produce, or count them part by part: {a} match.", n=n)
    n = rng.randint(3, 6)
    pool = rng.sample(strings(n), 4)
    verdict = [bool(re.fullmatch(s, w)) for w in pool]
    if sum(verdict) != 1 or verdict != [rx_match_deriv(tree, w) for w in pool]:
        return None
    key = pool[verdict.index(True)]
    wrongs = [(w, "Cannot be split into pieces that the expression allows.") for w, v in zip(pool, verdict) if not v]
    parts = {"concepts": 2, "length": clamp(1 + (len(s) >= 6)), "insight": clamp(1 + ("*" in s) + (len(s) >= 9)),
             "calculation": clamp(1 + (n >= 5) + (len(s) >= 7))}
    return dict(text=base + "Which of these strings does R match in full?", answer=key, parts=parts, wrongs=wrongs,
                by="re.fullmatch vs derivatives", solution=f"Try to split each string by the shape of R. Only `{key}` fits it.", n=n)


# ---------------------------------------------------------------- grammars_derivations
def cfg_gen(rng):
    def rhs(allow_nt, terminal_only):
        for _ in range(50):
            r = "".join(rng.choice("ab" + allow_nt) for _ in range(rng.randint(1, 3)))
            if len(r) == 1 and r in allow_nt:  # no unit rule
                continue
            if terminal_only and any(c in allow_nt for c in r):
                continue
            return r
        return "ab"
    g = {"S": [rhs("SA", True)] + [rhs("SA", False) for _ in range(rng.randint(1, 2))],
         "A": [rhs("A", True)] + ([rhs("A", False)] if rng.random() < 0.6 else [])}
    g = {k: list(dict.fromkeys(v)) for k, v in g.items()}
    return g if any("A" in r for r in g["S"]) and len(g["S"]) >= 2 else None


def cfg_fixpoint(g, n):
    lang = {x: set() for x in g}
    changed = True
    while changed:
        changed = False
        for x, rhss in g.items():
            for rhs in rhss:
                acc = {""}
                for c in rhs:
                    part = {c} if c in "ab" else lang[c]
                    acc = {u + v for u in acc for v in part if len(u) + len(v) <= n}
                new = acc - lang[x]
                if new:
                    lang[x] |= new
                    changed = True
    return lang


def cfg_member(g, w):
    @cache
    def d(x, i, j):
        return any(match(rhs, 0, i, j) for rhs in g[x])

    def match(rhs, k, i, j):
        if k == len(rhs):
            return i == j
        c = rhs[k]
        if c in "ab":
            return i < j and w[i] == c and match(rhs, k + 1, i + 1, j)
        return any(d(c, i, m) and match(rhs, k + 1, m, j) for m in range(i + 1, j + 1 - (len(rhs) - k - 1)))
    return d("S", 0, len(w)) if w else False


def build_cfg(rng, kind, band_want):
    g = cfg_gen(rng)
    if g is None:
        return None
    n = rng.randint(3, 7)
    lang = cfg_fixpoint(g, n)["S"]
    exact = {w for w in lang if len(w) == n}
    member = {w for w in strings(n) if cfg_member(g, w)}
    if exact != member or not 1 <= len(exact) < 2 ** n:
        return None
    text = "A context-free grammar with start symbol S has the productions:\n\n" + "\n".join(
        f"- {x} → {' | '.join(rs)}" for x, rs in g.items()) + "\n\nTerminals are a and b; S and A are non-terminals.\n\n"
    size = sum(len(r) for rs in g.values() for r in rs)
    parts = {"concepts": 3, "length": clamp(n - 2), "insight": clamp(2 + (len(g["S"]) >= 3) + (size >= 10)),
             "calculation": clamp(1 + (n >= 5) + (n >= 7) + (size >= 9))}
    if kind == "count":
        a = len(exact)
        return dict(text=text + f"How many strings of length exactly {n} can S derive?", answer=a, parts=parts,
                    wrongs=count_wrongs(a, n, "derivable"), by="language fixpoint vs span membership",
                    solution=f"Build the strings each non-terminal derives up to length {n}; the length-{n} strings of S number {a}.", n=n)
    pool_yes = sorted(exact)
    pool_no = sorted(set(strings(n)) - exact)
    if len(pool_no) < 3:
        return None
    key = rng.choice(pool_yes)
    wrongs = [(w, "No sequence of productions from S gives this string.") for w in rng.sample(pool_no, 3)]
    parts.update(concepts=2, calculation=clamp(parts["calculation"] - 1))
    return dict(text=text + "Which of these strings can S derive?", answer=key, parts=parts, wrongs=wrongs,
                by="language fixpoint vs span membership",
                solution=f"Only `{key}` can be built by expanding S with the productions; the others cannot.", n=n,
                check=lambda: all(cfg_member(g, w) == (w in exact) for w in [key] + [x for x, _ in wrongs]))


# ---------------------------------------------------------------- the family
SKILLS = {
    "dfa": (build_dfa, ["state", "count", "which"]),
    "nfa_to_dfa": (build_nfa, ["states", "accepting", "after"]),
    "regular_expressions": (build_rx, ["count", "which"]),
    "grammars_derivations": (build_cfg, ["count", "which"]),
}


def hint_leaks(item, nudge, step):
    """Why a hint is unusable: too long, or it gives the key away (the same check kg/hint_check.py runs on the seed)."""
    import importlib.util
    from pathlib import Path
    spec = importlib.util.spec_from_file_location("hint_check", Path(__file__).resolve().parents[3] / "kg" / "hint_check.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    out = []
    if len(nudge.split()) > 35 or len(step.split()) > 80:
        out.append("too long")
    for text in (nudge, step):
        out += mod.leaks(item["format"], item["answer"], item.get("options"), text)
    return out


def run_family(family, skills, seed=0, hints=None, quota=QUOTA):
    """The shared harness: per skill QUOTA items in each band, key at a rotating slot, numeric or mcq by position.
    `hints[(skill, kind)]` is (nudge, step); a spec's own "step" wins. A draw whose hint leaks the key is dropped."""
    rng = Random(seed)
    out, seen, n_item = [], set(), 0
    for skill, (builder, kinds) in skills.items():
        need = {b: quota for b in BANDS}
        for attempt in range(6000):
            if not any(need.values()):
                break
            kind = kinds[attempt % len(kinds)]
            spec = builder(rng, kind, None)
            if spec is None or "check" in spec and not spec["check"]():
                continue
            raw = sum(spec["parts"].values())
            b = band(raw)
            if need[b] == 0 or spec["text"] in seen:
                continue
            seen.add(spec["text"])
            need[b] -= 1
            n_item += 1
            item = {"id": f"g_{family}_{n_item:04d}", "family": family, "question_text": spec["text"],
                    "solution": spec["solution"], "tests": [{"skill": skill, "w": 1}], "difficulty_parts": spec["parts"],
                    "difficulty_raw": raw, "checked_by": spec["by"]}
            as_mcq = spec.get("mcq_only") or isinstance(spec["answer"], str) or n_item % 2 == 0
            built = mcq(rng, spec["answer"], spec["wrongs"], n_item % 4) if as_mcq else None
            if as_mcq and built is None:
                if isinstance(spec["answer"], str):
                    need[b] += 1
                    n_item -= 1
                    seen.discard(spec["text"])
                    continue
                as_mcq = False
            if as_mcq:
                options, letter, reasons = built
                item.update(format="mcq", options=options, answer=letter, distractor_reasons=reasons)
            else:
                item.update(format="numeric", answer=str(spec["answer"]), answer_value=float(spec["answer"]), tolerance=spec.get("tol", 0))
            nudge, step = hints[(skill, kind)]
            step = spec.get("step", step)
            if hint_leaks(item, nudge, step):
                need[b] += 1
                n_item -= 1
                seen.discard(spec["text"])
                continue
            item["hint"] = {"nudge": nudge, "step": step}
            out.append((item, spec))
        else:
            raise RuntimeError(f"{skill}: quota not met for seed {seed}")
    return out




HINTS = {
    ("dfa", "state"): ("Start at q0 and read one symbol at a time, using the table row of the state you are in.",
                       "Write down the states you pass through. Begin at q0, read the string from left to right, and for each symbol look up "
                       "the next state in the row of the current state. The last state in your list is the one asked for."),
    ("dfa", "count"): ("Count strings state by state: after each symbol, how many strings end in each state?",
                       "Start with one string, the empty one, in q0. For each further symbol, send every count along the a-edge and the b-edge "
                       "to the target states, adding counts that land in the same state. After the last symbol, add the counts of the accepting states."),
    ("dfa", "which"): ("Run each option through the table; only the state where it ends matters.",
                       "Start at q0 and read each string symbol by symbol, writing the state after each step. Compare the final state of each "
                       "run with the accepting states listed. Exactly one of the four strings ends in one."),
    ("nfa_to_dfa", "states"): ("Treat each set of NFA states as one DFA state, starting from {q0}.",
                               "From {q0}, compute the set reached on a and the set reached on b, taking the union over the members. Do the same "
                               "for every new set. Stop when no new set appears, then count the sets, including the empty set if it appeared."),
    ("nfa_to_dfa", "accepting"): ("Find every reachable set of NFA states first, then ask which ones hold an accepting state.",
                                  "Expand {q0} on a and b, taking unions of table entries, until no new set appears. A set accepts when it "
                                  "contains at least one accepting NFA state. Mark those sets and count them."),
    ("nfa_to_dfa", "after"): ("Move the whole set of states at every symbol, not one state.",
                              "Begin with {q0}. For each symbol of the string, replace the current set with the union of the table entries "
                              "of its members for that symbol. The set after the last symbol is what you need."),
    ("regular_expressions", "count"): ("Work out which strings each part of the expression allows, then combine them for the length asked.",
                                       "Split R at its top-level union or concatenation. List the strings each part can give, build the strings "
                                       "of the length asked by joining parts, and remove duplicates before you count."),
    ("regular_expressions", "which"): ("Check each string against the shape of R, from left to right.",
                                       "For each option, try to cut it into pieces that the parts of R allow, respecting stars, unions and optional "
                                       "parts. A string that cannot be cut that way is not matched. Exactly one option can."),
    ("grammars_derivations", "count"): ("Find what each non-terminal can derive, shortest strings first.",
                                        "List the strings A can derive up to the length you need, then use them inside the productions of S. "
                                        "Keep only the strings of the length asked, and count the different ones."),
    ("grammars_derivations", "which"): ("Try to rebuild each string from S by choosing productions.",
                                        "Look at how each production of S begins and ends and see which options fit. Expand A inside it. "
                                        "A string that no choice of productions can produce is ruled out."),
}


def build(seed=0):
    return run_family(FAMILY, SKILLS, seed, HINTS)


def generate(seed=0):
    return [item for item, _ in build(seed)]


if __name__ == "__main__":
    write_items(FAMILY, generate())
