"""Keys, recurrences, row operations and TCP numbers (T047 batch 4). Shares the harness in cs_automata.

Each key is computed two ways; a draw where they disagree is dropped:
  relations_keys              every minimal superkey by subset enumeration  vs  a search that first fixes the attributes no FD
                              produces (they must be in every key) and grows from there (the closure routine is shared and
                              is itself tested against a different fixpoint in test_gen.py)
  recurrence_from_code        run the generated function with a counter  vs  evaluate its recurrence bottom-up
  elementary_row_operations   apply the operations to the rows with Fractions  vs  multiply by the elementary matrices;
                              rank by elimination  vs  the largest non-zero minor
  tcp_connection_management   closed-form seq/ack arithmetic  vs  replaying the segments byte by byte
Difficulty parts are each builder's rule, 1 to 4. Our own wording and numbers (bank/SPEC.md).
"""
from fractions import Fraction
from itertools import combinations, permutations

from bank.families.cs_automata.gen import clamp, run_family

FAMILY = "cs_core2"


# ---------------------------------------------------------------- relations_keys
def closure(attrs, fds):
    got = set(attrs)
    changed = True
    while changed:
        changed = False
        for lhs, rhs in fds:
            if set(lhs) <= got and not set(rhs) <= got:
                got |= set(rhs)
                changed = True
    return got


def keys_by_subsets(R, fds):
    supers = [set(c) for n in range(1, len(R) + 1) for c in combinations(R, n) if closure(c, fds) >= set(R)]
    return sorted("".join(sorted(s)) for s in supers if not any(t < s for t in supers))


def keys_by_pruned_search(R, fds):
    produced = {a for _, rhs in fds for a in rhs}
    must = set(R) - produced  # an attribute no FD produces is in every key
    rest = [a for a in R if a not in must]
    found = []
    for n in range(0, len(rest) + 1):
        for extra in combinations(rest, n):
            cand = must | set(extra)
            if cand and not any(set(k) <= cand for k in found) and closure(cand, fds) >= set(R):
                found.append("".join(sorted(cand)))
    return sorted(found)


def build_keys(rng, kind, _):
    R = "ABCDE"[:rng.choice([4, 5, 5])]
    fds = []
    for _ in range(rng.randint(2, 4)):
        lhs = "".join(sorted(rng.sample(R, rng.randint(1, 2))))
        rhs = rng.choice([a for a in R if a not in lhs])
        if (lhs, rhs) not in fds:
            fds.append((lhs, rhs))
    a, b = keys_by_subsets(R, fds), keys_by_pruned_search(R, fds)
    if a != b or not 1 <= len(a) <= 4:
        return None
    fd_text = ", ".join(f"{l} → {r}" for l, r in fds)
    base = f"A relation R({', '.join(R)}) satisfies the functional dependencies {fd_text}.\n\n"
    composite = max(len(k) for k in a)
    parts = {"concepts": 3, "length": clamp(len(fds) - 1), "insight": clamp(1 + (len(a) > 1) + (composite >= 3)),
             "calculation": clamp(1 + (len(R) == 5) + (len(a) >= 3) + (len(fds) >= 4))}
    if kind == "count":
        n = len(a)
        wrongs = [(n + 1, "Counts a superkey that is not minimal."), (max(n - 1, 0), "Misses a key."), (len(R), "Counts the attributes."),
                  (2 ** len(R) - 1, "Counts every non-empty attribute set.")]
        return dict(text=base + "How many candidate keys does R have?", answer=n, parts=parts, wrongs=wrongs, by="subset search vs pruned search",
                    solution=f"Find the attributes no FD produces; they are in every key. Grow the set until its closure is all of R, "
                             f"and keep only minimal sets: {n} keys.")
    key = rng.choice(a)
    supers = ["".join(sorted(set(key) | {x})) for x in R if x not in key and "".join(sorted(set(key) | {x})) not in a]
    nots = ["".join(c) for n in range(1, len(R)) for c in combinations(R, n) if closure(c, fds) < set(R)]
    wrongs = [(s, "A superkey, but not minimal.") for s in supers[:1]] + [(w, "Its closure is missing attributes.") for w in nots[::max(1, len(nots) // 3)]]
    return dict(text=base + "Which attribute set is a candidate key of R?", answer=key, parts=parts, wrongs=wrongs, by="subset search vs pruned search",
                solution=f"The closure of {key} is all of R and no proper subset reaches it, so {key} is a candidate key.", mcq_only=True)


# ---------------------------------------------------------------- recurrence_from_code
ARG = {"n-1": lambda n: n - 1, "n-2": lambda n: n - 2, "n//2": lambda n: n // 2}


def run_calls(a, g, extra, n):
    """Execute the function: count calls (extra = False) or loop iterations (extra = True)."""
    state = {"c": 0}

    def f(m):
        state["c"] += 1 if not extra else 0
        if m <= 1:
            return
        if extra:
            state["c"] += m
        for _ in range(a):
            f(ARG[g](m))
    f(n)
    return state["c"]


def rec_value(a, g, extra, n):
    val = {0: 0 if extra else 1, 1: 0 if extra else 1}
    for m in range(2, n + 1):
        val[m] = a * val[ARG[g](m)] + (m if extra else 1)
    return val[n]


def rec_text(a, g, extra):
    call = f"{a}·T({g.replace('//', '/')})" if a > 1 else f"T({g.replace('//', '/')})"
    return f"T(n) = {call} + {'n' if extra else '1'}"


def code_text(a, g, extra):
    body = "    for i in range(n): work()\n" if extra else ""
    calls = "".join(f"    f({g})\n" for _ in range(a))
    return f"```python\ndef f(n):\n    if n <= 1:\n        return\n{body}{calls}```\n"


def build_rec(rng, kind, _):
    a, g, extra = rng.choice([1, 2, 2, 3]), rng.choice(list(ARG)), rng.choice([False, True])
    if g == "n//2" and a == 3 and not extra:
        return None
    if g != "n//2" and a == 3:
        return None  # too large to read off a small n
    n = rng.randint(4, 9 if g == "n//2" else 7)
    x, y = run_calls(a, g, extra, n), rec_value(a, g, extra, n)
    if x != y or x > 3000:
        return None
    what = "loop iterations in total (each `work()` call counts as one)" if extra else "calls to f in total, counting the first call"
    ask = "how many loop iterations of `work()` happen in total" if extra else "how many calls to f happen in total, counting the first call"
    base = code_text(a, g, extra)
    parts = {"concepts": 3, "length": clamp(1 + (n >= 6) + (a >= 2)), "insight": clamp(1 + (g == "n//2") + extra + (a == 3)),
             "calculation": clamp(1 + (n >= 5) + (x >= 100) + (x >= 1000))}
    if kind == "value":
        wrongs = [(x + 1, "Off by one: counts a call too many."), (max(x - 1, 0), "Off by one: misses the base case."),
                                                          (x * 2, "Doubles the count."), (n * a, "Counts only the first level.")]
        return dict(text=f"{base}\nWhen `f({n})` runs, {ask}?", answer=x, parts=parts, wrongs=wrongs,
                    by="execution vs recurrence", solution=f"The recurrence is {rec_text(a, g, extra)} with T(1) = {'0' if extra else '1'}; evaluating up to n = {n} gives {x}.")
    correct = rec_text(a, g, extra)
    cands = [(rec_text(a2, g2, e2), r) for a2, g2, e2, r in
             [(a, g, not extra, "Wrong additive cost for this code."),
              (a + 1 if a < 3 else a - 1, g, extra, "Wrong number of recursive calls."),
              (a, [h for h in ARG if h != g][0], extra, "Wrong argument in the recursive call."),
              (a, [h for h in ARG if h != g][1], extra, "Wrong argument in the recursive call.")]]
    wrongs = [(t, r) for t, r in cands if t != correct]
    parts["calculation"] = 1
    return dict(text=f"{base}\nLet T(n) count the {'loop iterations' if extra else 'calls to f (the first included)'}. Which recurrence describes the code?",
                answer=correct, parts=parts, wrongs=wrongs, by="execution vs recurrence", mcq_only=True,
                solution=f"There are {a} recursive call(s) on `{g}`, and each call adds {'n loop iterations' if extra else 'one call'}: {correct}.",
                check=lambda: all(run_calls(a, g, extra, m) == rec_value(a, g, extra, m) for m in range(2, 8)))


# ---------------------------------------------------------------- elementary_row_operations
def apply_ops(M, ops):
    M = [[Fraction(x) for x in row] for row in M]
    for kind, i, j, c in ops:
        if kind == "add":  # Ri <- Ri + c·Rj
            M[i] = [x + c * y for x, y in zip(M[i], M[j])]
        elif kind == "scale":
            M[i] = [c * x for x in M[i]]
        else:
            M[i], M[j] = M[j], M[i]
    return M


def matmul(A, B):
    return [[sum(A[i][k] * B[k][j] for k in range(len(B))) for j in range(len(B[0]))] for i in range(len(A))]


def elementary(n, op):
    kind, i, j, c = op
    E = [[Fraction(int(r == s)) for s in range(n)] for r in range(n)]
    if kind == "add":
        E[i][j] = Fraction(c)
    elif kind == "scale":
        E[i][i] = Fraction(c)
    else:
        E[i], E[j] = E[j], E[i]
    return E


def apply_matrices(M, ops):
    M = [[Fraction(x) for x in row] for row in M]
    for op in ops:
        M = matmul(elementary(len(M), op), M)
    return M


def rank_elim(M):
    M = [[Fraction(x) for x in row] for row in M]
    r = 0
    for c in range(len(M[0])):
        p = next((i for i in range(r, len(M)) if M[i][c] != 0), None)
        if p is None:
            continue
        M[r], M[p] = M[p], M[r]
        for i in range(len(M)):
            if i != r and M[i][c] != 0:
                f = M[i][c] / M[r][c]
                M[i] = [x - f * y for x, y in zip(M[i], M[r])]
        r += 1
    return r


def det(A):
    n = len(A)
    if n == 1:
        return A[0][0]
    return sum((-1) ** j * A[0][j] * det([row[:j] + row[j + 1:] for row in A[1:]]) for j in range(n))


def rank_minors(M):
    for k in range(min(len(M), len(M[0])), 0, -1):
        for rows in combinations(range(len(M)), k):
            for cols in combinations(range(len(M[0])), k):
                if det([[Fraction(M[r][c]) for c in cols] for r in rows]) != 0:
                    return k
    return 0


def build_rows(rng, kind, _):
    n, m = 3, rng.choice([3, 4])
    M = [[rng.randint(-4, 5) for _ in range(m)] for _ in range(n)]
    show = lambda A: "\n".join("| " + " | ".join(str(x) for x in row) + " |" for row in A)
    header = "| " + " | ".join(f"c{j + 1}" for j in range(m)) + " |\n| " + " | ".join("---" for _ in range(m)) + " |\n"
    base = "Matrix A (rows R1, R2, R3):\n\n" + header + show(M) + "\n\n"
    if kind == "entry":
        ops, text = [], []
        for _ in range(rng.choice([1, 2, 3])):
            i, j = rng.sample(range(n), 2)
            c = rng.choice([-3, -2, -1, 2, 3])
            ops.append(("add", i, j, c))
            text.append(f"R{i + 1} ← R{i + 1} {'+' if c > 0 else '−'} {abs(c)}·R{j + 1}")
        r, s = rng.randrange(n), rng.randrange(m)
        a, b = apply_ops(M, ops)[r][s], apply_matrices(M, ops)[r][s]
        if a != b or a.denominator != 1 or a == 0:
            return None
        a = int(a)
        parts = {"concepts": 2, "length": clamp(len(ops) + 1), "insight": 1 + (len(ops) >= 2), "calculation": clamp(1 + len(ops) + (m == 4))}
        before = apply_ops(M, ops[:-1])[r][s]
        wrongs = [(a + 1, "A slip of one in the last addition."), (-a, "A sign error in the multiplier."), (int(before) if before.denominator == 1 else a + 2, "The entry before the last operation."),
                  (M[r][s], "The original entry, before any operation.")]
        return dict(text=base + "Apply, in order: " + "; ".join(text) + f". What is the entry in row {r + 1}, column {s + 1} of the result?",
                    answer=a, parts=parts, wrongs=wrongs, by="row operations vs elementary matrices",
                    solution="Apply each operation to the whole row, left to right, and read the entry: " + str(a) + ".")
    # rank: make the rows dependent half the time
    if rng.random() < 0.6:
        c1, c2 = rng.choice([-2, -1, 1, 2, 3]), rng.choice([-1, 1, 2])
        M[2] = [c1 * x + c2 * y for x, y in zip(M[0], M[1])]
        base = "Matrix A (rows R1, R2, R3):\n\n" + header + show(M) + "\n\n"
    a, b = rank_elim(M), rank_minors(M)
    if a != b:
        return None
    parts = {"concepts": 3, "length": 3, "insight": clamp(2 + (a < 3)), "calculation": clamp(2 + (m == 4) + (a == 3))}
    wrongs = [(3, "Counts every row, ignoring dependent ones."), (a + 1 if a < 3 else 2, "One pivot too many."), (max(a - 1, 0), "Misses a pivot."), (m, "Counts the columns.")]
    return dict(text=base + "What is the rank of A (the number of non-zero rows in its row echelon form)?", answer=a, parts=parts, wrongs=wrongs,
                by="elimination vs largest non-zero minor", solution=f"Reduce to row echelon form and count the non-zero rows: {a}.")


# ---------------------------------------------------------------- tcp_connection_management
def build_tcp(rng, kind, _):
    x, y = rng.randrange(100, 9000), rng.randrange(100, 9000)
    sizes = [rng.choice([100, 200, 250, 400, 500, 1000]) for _ in range(rng.choice([1, 2, 3]))]
    head = (f"A client opens a TCP connection to a server. The client's initial sequence number is {x} and the server's is {y}. "
            "SYN and FIN each use one sequence number.\n\n")
    if kind == "synack":
        a = x + 1
        wrongs = [(x, "The acknowledgement names the next byte expected, so it is one more than the SYN's number."), (y + 1, "Mixes up the two sequence numbers."), (x + 2, "Adds one too many."), (y, "That is the server's own sequence number.")]
        parts = {"concepts": 2, "length": 1, "insight": 2, "calculation": 1}
        return dict(text=head + "What acknowledgement number is in the server's SYN-ACK segment?", answer=a, parts=parts, wrongs=wrongs,
                    by="formula vs byte replay", solution="The ACK number is the next sequence number expected, the SYN number plus one.")
    if kind == "data":
        sent = sum(sizes)
        a = y + 1  # the server's next expected byte is irrelevant here; the question asks the server's ACK to the client's data
        a = x + 1 + sent
        replay = x + 1
        for s in sizes:
            replay += s  # each segment advances the expected byte by its length
        if a != replay:
            return None
        txt = ", ".join(map(str, sizes))
        wrongs = [(x + sent, "Forgets that the SYN used one sequence number."), (x + 1 + sent - sizes[-1], "Acknowledges only up to the second-to-last segment."), (x + 2 + sent, "Counts the SYN twice."), (y + 1 + sent, "Starts from the server's sequence number.")]
        parts = {"concepts": 3, "length": clamp(1 + len(sizes)), "insight": 3, "calculation": clamp(2 + (len(sizes) >= 2) + (len(sizes) >= 3))}
        return dict(text=head + f"After the handshake the client sends data segments of {txt} bytes, in order, and all arrive. "
                    "What acknowledgement number does the server send after the last segment?", answer=a, parts=parts, wrongs=wrongs,
                    by="formula vs byte replay", solution="The first data byte has number x + 1; the ACK is the number of the next byte expected, after all the bytes.")
    sent = sum(sizes)
    a = x + 1 + sent + 1  # the FIN's own number, and the ack after it is one more
    replay = x + 1
    for s in sizes:
        replay += s
    replay += 1  # the FIN
    replay += 0
    if a - 1 != replay:
        return None
    wrongs = [(x + 1 + sent, "Forgets that the FIN uses one sequence number."), (x + sent + 3, "Counts the FIN twice."), (x + 1 + sent + 2, "Adds one too many for the FIN."), (y + sent + 2, "Starts from the server's number.")]
    parts = {"concepts": 4, "length": clamp(2 + len(sizes)), "insight": 3, "calculation": clamp(2 + (len(sizes) >= 2) + (len(sizes) >= 3))}
    txt = ", ".join(map(str, sizes))
    return dict(text=head + f"After the handshake the client sends data segments of {txt} bytes and then a FIN, with no loss. "
                "What acknowledgement number does the server put in its ACK of the FIN?", answer=a, parts=parts, wrongs=wrongs,
                by="formula vs byte replay", solution="Count x + 1 for the SYN, the data bytes, then one for the FIN; the ACK is the next number expected.")


SKILLS = {
    "relations_keys": (build_keys, ["count", "which"]),
    "recurrence_from_code": (build_rec, ["value", "form"]),
    "elementary_row_operations": (build_rows, ["entry", "rank"]),
    "tcp_connection_management": (build_tcp, ["synack", "data", "fin"]),
}

HINTS = {
    ("relations_keys", "count"): ("Find the attributes that no dependency produces; every key must contain them.",
                                  "Start from those attributes and compute their closure with the dependencies. If it is not every attribute, add attributes "
                                  "until it is. Keep only sets with no smaller set that also works, then count them."),
    ("relations_keys", "which"): ("Compute the closure of each option: a key reaches every attribute and has no redundant attribute.",
                                  "For each option apply the dependencies repeatedly to grow the set. A candidate key reaches all attributes, and "
                                  "removing any one attribute from it must lose some. One option meets both tests."),
    ("recurrence_from_code", "value"): ("Write the recurrence for the code, with its base case, then fill a small table from the bottom up.",
                                        "Read the base case and the recursive calls from the code and write T(n) in terms of smaller values. "
                                        "Compute T for each n up to the one asked, reusing earlier values."),
    ("recurrence_from_code", "form"): ("Count how many recursive calls the code makes, what argument each gets, and what extra work each call does.",
                                       "The number of calls is the coefficient of T, the argument is inside it, and any loop or constant work is the added term. "
                                       "Match all three against the options."),
    ("elementary_row_operations", "entry"): ("Apply the operations one at a time to the whole row, in the order given.",
                                             "Each operation replaces a whole row, so update every entry of that row, not just one. Use the updated rows "
                                             "for the next step, then read off the entry asked for."),
    ("elementary_row_operations", "rank"): ("Reduce to row echelon form and count the rows that are not all zeros.",
                                            "Use row operations to create zeros below each pivot. Rows that become all zeros mean the rows were dependent. "
                                            "The rank is the number of non-zero rows left."),
    ("tcp_connection_management", "synack"): ("An acknowledgement number names the next byte the receiver expects.",
                                              "The SYN used up one sequence number, so the receiver expects the number after it. Work from the client's initial "
                                              "sequence number."),
    ("tcp_connection_management", "data"): ("Remember that the SYN used one sequence number before the first data byte.",
                                            "The first data byte is numbered one after the client's initial number. Add the lengths of all the segments to find "
                                            "the next byte number, which is what the server acknowledges."),
    ("tcp_connection_management", "fin"): ("The SYN and the FIN each take one sequence number; data bytes take one each.",
                                           "Start after the SYN, add the data lengths, then account for the FIN. The acknowledgement is the next number "
                                           "the receiver expects after the FIN."),
}


def build(seed=0):
    return run_family(FAMILY, SKILLS, seed, HINTS)


def generate(seed=0):
    return [item for item, _ in build(seed)]


if __name__ == "__main__":
    from bank.common import write_items
    write_items(FAMILY, generate())
