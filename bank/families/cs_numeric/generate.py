"""CS numeric questions (graph cs, skills in seed_data/kg/cs and common).

Code writes every stem and computes every key. Each key is computed by a first method and checked by a second,
different method (elimination, a closed form, a simulation, a formula identity). An item whose two methods disagree
is retried with a new salt and never shipped. Difficulty is set by the rule in REPORT.md.
"""
import math
import random
from fractions import Fraction as F

from bank.common import write_items

FAMILY = "cs_numeric"
SKILLS = ("matrix_operations", "determinants", "matrix_inverse", "hash_functions", "base_conversion", "cache_basics",
          "recursion_tracing", "kmeans_algorithm", "riemann_integral", "c_for_loop", "c_nested_loops",
          "backpropagation", "mlp_architecture")
PART_NAMES = ("concepts", "length", "insight", "calculation")
PARTS = {0: (1, 1, 2), 1: (2, 2, 3), 2: (3, 3, 4)}  # concepts, length, insight by level (easy, medium, hard)


# ---------- helpers ----------

def fmt(v):
    v = F(v)
    return str(v.numerator) if v.denominator == 1 else f"{v.numerator}/{v.denominator}"


def tex(m):
    return r"\begin{pmatrix}" + r" \\ ".join(" & ".join(str(x) for x in row) for row in m) + r"\end{pmatrix}"


def rmat(rng, n, m, lo, hi):
    return [[rng.randint(lo, hi) for _ in range(m)] for _ in range(n)]


def matmul(a, b):
    return [[sum(F(a[i][t]) * b[t][j] for t in range(len(b))) for j in range(len(b[0]))] for i in range(len(a))]


def transpose(a):
    return [list(r) for r in zip(*a)]


def minor(m, r, c):
    return [[m[i][j] for j in range(len(m)) if j != c] for i in range(len(m)) if i != r]


def det(m):
    """Laplace expansion along the first row."""
    if len(m) == 1:
        return F(m[0][0])
    return sum((-1) ** j * m[0][j] * det(minor(m, 0, j)) for j in range(len(m)))


def sarrus(m):
    (a, b, c), (d, e, f), (g, h, i) = m
    return F(a * e * i + b * f * g + c * d * h - c * e * g - b * d * i - a * f * h)


def solve(a, b):
    """Gauss-Jordan elimination over the rationals; raises ZeroDivisionError or StopIteration when singular."""
    n = len(a)
    m = [[F(x) for x in row] + [F(b[i])] for i, row in enumerate(a)]
    for c in range(n):
        p = next(r for r in range(c, n) if m[r][c] != 0)
        m[c], m[p] = m[p], m[c]
        for r in range(n):
            if r != c and m[r][c] != 0:
                f = m[r][c] / m[c][c]
                m[r] = [x - f * y for x, y in zip(m[r], m[c])]
    return [m[i][n] / m[i][i] for i in range(n)]


def nonzero_det(m):
    if det(m) == 0:
        raise ValueError("singular")


def rand_nonzero(rng, lo, hi):
    v = 0
    while v == 0:
        v = rng.randint(lo, hi)
    return v


# ---------- templates: each returns dict(stem, value, check, solution, mistakes, checked_by) or raises ----------

def t_matrix_operations(level, variant, rng):
    if level == 2:
        a, b, c = (rmat(rng, 3, 3, -3, 3) for _ in range(3))
        i, j = rng.randrange(3), rng.randrange(3)
        value = matmul(matmul(a, b), c)[i][j]
        check = matmul(a, matmul(b, c))[i][j]
        stem = (rf"Let $A={tex(a)}$, $B={tex(b)}$ and $C={tex(c)}$. "
                rf"Find the entry in row {i + 1}, column {j + 1} of the product $ABC$.")
        mistakes = [(-value, "sign slip on the final sum"),
                    (matmul(matmul(a, b), c)[j][i], "read the transposed entry"),
                    (matmul(a, b)[i][j], "stopped after the first product and ignored C")]
        solution = "Form AB first, then multiply by C; the entry is the row-by-column sum. A(BC) gives the same entry."
        return dict(stem=stem, value=value, check=check, solution=solution, mistakes=mistakes,
                    checked_by="associativity: (AB)C and A(BC)")
    m, k, n = (2, 2, 2) if level == 0 else (2, 3, 2)
    a = rmat(rng, m, k, -4, 4)
    b = rmat(rng, k, n, -4, 4)
    i, j = rng.randrange(m), rng.randrange(n)
    value = matmul(a, b)[i][j]
    check = sum(transpose(b)[j][t] * transpose(a)[t][i] for t in range(k))  # via (B^T)(A^T) transposes
    stem = (rf"Let $A={tex(a)}$ and $B={tex(b)}$. "
            rf"Find the entry in row {i + 1}, column {j + 1} of the product $AB$.")
    mistakes = [(-value, "sign slip"),
                (sum(x * x for x in a[i]), "squared row i of A instead of multiplying by B"),
                (value + 1, "off by one in the final sum")]
    solution = "The entry (i, j) of AB is the dot product of row i of A with column j of B. Transposing both gives the same sum."
    return dict(stem=stem, value=value, check=check, solution=solution, mistakes=mistakes,
                checked_by="row-column dot product and transpose identity")


def t_determinants(level, variant, rng):
    if level == 0:
        m = rmat(rng, 2, 2, -5, 5)
    else:
        m = rmat(rng, 3, 3, -3, 3)
        if level == 1:
            m[1][0] = 0
    value = det(m)
    check = sarrus(m) if len(m) == 3 else det(transpose(m))
    stem = rf"Find the determinant of $M={tex(m)}$."
    if len(m) == 2:
        (a, b), (c, d) = m
        mistakes = [(a * d + b * c, "forgot the minus sign"), (F(a * d), "dropped the bc product"),
                    (-value, "swapped the sign of the whole result")]
    else:
        (a, b, c), (d, e, f), (g, h, i) = m
        unsigned = F(a * e * i + b * f * g + c * d * h + c * e * g + b * d * i + a * f * h)
        mistakes = [(unsigned, "added the Sarrus products that should be subtracted"),
                    (-value, "swapped the sign of the whole result"),
                    (value + a * i, "used a wrong cofactor term")]
    solution = "Expand along a row (cofactors), or use Sarrus for a 3 by 3 matrix. Both give the same value."
    return dict(stem=stem, value=value, check=check, solution=solution, mistakes=mistakes,
                checked_by="Laplace expansion and Sarrus rule" if len(m) == 3 else "Laplace expansion and transpose")


def t_matrix_inverse(level, variant, rng):
    n = 3 if level == 2 else 2
    lo, hi = (-9, 9) if level == 1 else (-5, 5)
    while True:
        m = rmat(rng, n, n, lo, hi)
        d = det(m)
        if d != 0 and abs(d) > 1:
            break
    i, j = rng.randrange(n), rng.randrange(n)
    # adjugate: inverse entry (i, j) is the cofactor C(j, i) divided by det
    cof = (-1) ** (i + j) * det(minor(m, j, i))
    value = F(cof) / d
    check = solve(m, [1 if r == j else 0 for r in range(n)])[i]  # column j of the inverse by elimination
    stem = rf"Let $A={tex(m)}$. Find the entry in row {i + 1}, column {j + 1} of $A^{{-1}}$."
    mistakes = [(-value, "sign slip in the cofactor"),
                (F((-1) ** (i + j) * det(minor(m, i, j))) / d, "used the cofactor at (i, j) instead of (j, i)"),
                (F(1, d), "used the reciprocal of the determinant alone")]
    solution = "Find the cofactor of the transposed position, divide by det(A). Solving A x = e_j by elimination gives the same entry."
    return dict(stem=stem, value=value, check=check, solution=solution, mistakes=mistakes,
                checked_by="adjugate formula and Gauss-Jordan elimination")


def t_hash_functions(level, variant, rng):
    if level == 0:
        m = rng.choice([7, 10, 11, 13])
        n = rng.randint(2, m - 2)
        value = F(n, m)
        check = 1 - F(m - n, m)
        stem = rf"A hash table has $m = {m}$ slots and holds $n = {n}$ keys. Find its load factor $\alpha = n/m$."
        mistakes = [(F(m, n), "inverted the ratio"), (F(n + 1, m), "counted one key too many"),
                    (F(m - n, m), "used the free fraction instead")]
        return dict(stem=stem, value=value, check=check, solution=f"The load factor is keys over slots: {n} divided by {m}.",
                    mistakes=mistakes, checked_by="ratio and 1 minus free fraction")
    if level == 1:
        m = rng.choice([7, 10, 11])
        n = rng.randint(3, 5)
        keys = rng.sample(range(1, 40), n)
        t = rng.randrange(n)
        table, slots = [None] * m, []
        for k in keys:
            p = k % m
            while table[p] is not None:
                p = (p + 1) % m
            table[p] = k
            slots.append(p)
        occupied, slots2 = set(), []
        for k in keys:
            p = k % m
            while p in occupied:
                p = (p + 1) % m
            occupied.add(p)
            slots2.append(p)
        value, check = slots[t], slots2[t]
        home = keys[t] % m
        stem = (rf"Keys are inserted in this order into an open-addressing table of size ${m}$ with "
                rf"$h(k) = k \bmod {m}$ and linear probing: {', '.join(map(str, keys))}. "
                rf"Give the slot index, counting from 0, where the key {keys[t]} is stored.")
        mistakes = [(home, "stopped at the home slot without probing"),
                    ((home + 2) % m, "probed two slots instead of one"),
                    ((home - 1) % m, "probed backwards")]
        return dict(stem=stem, value=value, check=check, solution="Start at h(k); step forward one slot at a time until a free slot is found.",
                    mistakes=mistakes, checked_by="array scan and set-based probing")
    m = 11
    if variant == 1:
        mm = 10
        n = rng.randint(4, 7)
        alpha = F(n, mm)
        value = (1 + 1 / (1 - alpha) ** 2) / 2
        check = ((1 - alpha) ** 2 + 1) / (2 * (1 - alpha) ** 2)
        stem = (rf"An open-addressing table with linear probing has $m = {mm}$ slots and $n = {n}$ keys. "
                rf"Using the formula for an unsuccessful search, $\tfrac{{1}}{{2}}\left(1 + \tfrac{{1}}{{(1-\alpha)^2}}\right)$, "
                rf"find the expected number of probes at $\alpha = n/m$.")
        mistakes = [(1 / (1 - alpha), "used the single-term formula 1/(1 - alpha)"),
                    (1 + 1 / (1 - alpha) ** 2, "forgot the factor one half"),
                    ((1 + 1 / (1 - alpha)) / 2, "used the first power instead of the square")]
        return dict(stem=stem, value=value, check=check, solution="Substitute alpha = n/m into the unsuccessful-search formula and simplify.",
                    mistakes=mistakes, checked_by="formula and its algebraic rearrangement")
    occupied = set(rng.sample(range(m), 5))
    h = rng.randrange(m)
    p = None
    for i in range(m):  # method 1: loop over probes
        q = (h + i * i) % m
        if q not in occupied:
            p = q
            break
    probes = [(h + i * i) % m for i in range(m)]  # method 2: first empty slot in the probe list
    check = next(q for q in dict.fromkeys(probes) if q not in occupied)
    stem = (rf"A table of size $m = 11$ has slots {sorted(occupied)} occupied and all others empty. "
            rf"A key hashes to $h(k) = {h}$. Using quadratic probing $(h(k) + i^2) \bmod 11$ for $i = 0, 1, 2, \dots$, "
            rf"find the slot where the key is first placed, counting slots from 0.")
    mistakes = [((h + 1) % m, "used linear steps instead of i squared"),
                ((h + 4) % m, "jumped to i = 2 without checking i = 1"),
                (h, "stopped at the home slot")]
    return dict(stem=stem, value=p, check=check, solution="Try i = 0, 1, 2 and so on; the first empty slot in the sequence wins.",
                mistakes=mistakes, checked_by="loop over probes and first-empty search over the probe list")


def t_base_conversion(level, variant, rng):
    if level == 0:
        length = rng.randint(6, 8)
        bits = "1" + "".join(rng.choice("01") for _ in range(length - 1))
        value = int(bits, 2)
        check = sum(int(c) * 2 ** (len(bits) - 1 - i) for i, c in enumerate(bits))
        stem = rf"Convert the binary number ${bits}_2$ to decimal."
        mistakes = [(int(bits[::-1], 2), "read the bits in reverse order"), (value + 1, "off by one"),
                    (value // 2, "shifted right by one place")]
        return dict(stem=stem, value=value, check=check, solution="Each bit is worth a power of two, from the right starting at 2^0.",
                    mistakes=mistakes, checked_by="int base 2 and positional sum")
    if level == 1:
        digits = rng.choice("123456789ABCDEF") + "".join(
            rng.choice("0123456789ABCDEF") for _ in range(rng.randint(1, 3)))
        value = int(digits, 16)
        val = {c: int(c, 16) if c.isdigit() else 10 + "ABCDEF".index(c) for c in set(digits)}
        check = sum(val[c] * 16 ** (len(digits) - 1 - i) for i, c in enumerate(digits))
        stem = rf"Convert the hexadecimal number ${digits}_{{16}}$ to decimal."
        mistakes = [(value + 16, "added one unit to the 16s place"), (value - 16, "took one unit from the 16s place"),
                    (value // 16, "dropped the last digit")]
        return dict(stem=stem, value=value, check=check, solution="Weight each hex digit by a power of 16, letters A to F as 10 to 15.",
                    mistakes=mistakes, checked_by="int base 16 and positional sum")
    b = rng.randrange(128, 256)
    value = b - 256
    check = -(((~b) & 0xFF) + 1)
    stem = rf"An 8-bit two's complement byte holds the hexadecimal value ${b:02X}_{{16}}$. What is its decimal value?"
    mistakes = [(F(b), "read the byte as unsigned"), (F(-b), "took the magnitude with the wrong sign"),
                (F(b - 255), "off by one in the subtraction")]
    return dict(stem=stem, value=value, check=check, solution="If the top bit is set, subtract 256 from the unsigned value.",
                mistakes=mistakes, checked_by="subtract 256 and invert-and-add-one")


def t_cache_basics(level, variant, rng):
    if level == 0:
        w = rng.choice([16, 32])
        blk = rng.choice([8, 16, 32, 64])
        sets = rng.choice([32, 64, 128, 256, 512])
        value = w - int(math.log2(sets)) - int(math.log2(blk))
        check = w - (blk - 1).bit_length() - (sets - 1).bit_length()
        stem = rf"A cache has ${sets}$ sets and blocks of ${blk}$ bytes. Addresses are ${w}$ bits wide and byte-addressed. How many tag bits does each line store?"
        mistakes = [(F(w - int(math.log2(blk))), "forgot to remove the index bits"),
                    (F(w - int(math.log2(sets))), "forgot to remove the offset bits"),
                    (F(int(math.log2(sets)) + int(math.log2(blk))), "used the index and offset as the tag")]
        return dict(stem=stem, value=value, check=check, solution="Offset bits = log2(block size), index bits = log2(sets), tag = address bits minus both.",
                    mistakes=mistakes, checked_by="log2 and bit-length of the sizes")
    if level == 1:
        acc = rng.randint(50, 400)
        miss = rng.randint(1, acc - 1)
        value = F(acc - miss, acc)
        check = 1 - F(miss, acc)
        stem = rf"A program makes ${acc}$ accesses to a cache, and ${miss}$ of them miss. What is the hit ratio? Give an exact fraction."
        mistakes = [(F(miss, acc), "gave the miss ratio"), (F(acc - miss, miss), "divided hits by misses"),
                    (F(miss, acc - miss), "divided misses by hits")]
        return dict(stem=stem, value=value, check=check, solution="Hits are accesses minus misses; the hit ratio is hits over accesses.",
                    mistakes=mistakes, checked_by="hits over accesses and one minus miss ratio")
    t1 = rng.choice([1, 2])
    m1 = F(rng.choice([1, 2, 3, 5]), 10)
    t2 = rng.choice([8, 10, 12])
    m2 = F(rng.choice([1, 2, 4]), 10)
    tm = rng.choice([100, 120, 200])
    value = t1 + m1 * (t2 + m2 * tm)
    check = t1 + m1 * t2 + m1 * m2 * tm
    stem = (rf"A two-level cache has an L1 hit time of ${t1}$ ns, an L1 miss rate of ${fmt(m1)}$, "
            rf"an L2 access time of ${t2}$ ns, an L2 local miss rate of ${fmt(m2)}$ and a memory access time of ${tm}$ ns. "
            rf"Find the average memory access time in ns.")
    mistakes = [(t1 + m1 * (t2 + tm), "ignored the L2 miss rate"),
                (t1 + t2 + m2 * tm, "added the L2 time instead of weighting it"),
                (t1 + m1 * tm, "skipped L2 entirely")]
    return dict(stem=stem, value=value, check=check, solution="AMAT = L1 hit time + L1 miss rate times (L2 time + L2 miss rate times memory time).",
                mistakes=mistakes, checked_by="nested formula and its expanded sum")


def t_recursion_tracing(level, variant, rng):
    if level == 0:
        n = rng.randint(4, 8)

        def run(k):
            return k if k < 2 else run(k - 1) + 2 * run(k - 2)
        g = [0, 1]
        for k in range(2, n + 1):
            g.append(g[k - 1] + 2 * g[k - 2])
        value, check = run(n), g[n]
        code = ("def f(n):\n    if n < 2:\n        return n\n    return f(n - 1) + 2 * f(n - 2)")
        stem = f"Given the function below, what does `f({n})` return?\n\n```python\n{code}\n```"
        fib = [0, 1]
        for k in range(2, n + 1):
            fib.append(fib[-1] + fib[-2])
        mistakes = [(F(fib[n]), "used the ordinary Fibonacci recurrence"), (F(value + 1), "off by one"),
                    (F(2 * value), "doubled the result")]
        return dict(stem=stem, value=value, check=check, solution="Each call adds f(n-1) and twice f(n-2); tabulating the values gives the same result.",
                    mistakes=mistakes, checked_by="run the recursion and tabulate the recurrence")
    if level == 1:
        e = rng.randint(1, 63)
        counter = [0]

        def power(b, x):
            counter[0] += 1
            if x == 0:
                return 1
            half = power(b, x // 2)
            return half * half if x % 2 == 0 else half * half * b
        power(2, e)
        value, check = counter[0], e.bit_length() + 1
        code = ("def power(b, e):\n    if e == 0:\n        return 1\n    half = power(b, e // 2)\n"
                "    if e % 2 == 0:\n        return half * half\n    return half * half * b")
        stem = (f"The function below computes a power by halving the exponent.\n\n```python\n{code}\n```\n\n"
                f"How many calls to `power`, including the first call, are made by `power(2, {e})`?")
        mistakes = [(F(e + 1), "assumed one call per unit of exponent"),
                    (F(e.bit_length()), "forgot the call that reaches e = 0"),
                    (F(e.bit_length() + 2), "counted two extra calls")]
        return dict(stem=stem, value=value, check=check, solution="The exponent halves each call, so the number of calls is the bit length of e plus one.",
                    mistakes=mistakes, checked_by="run the recursion counter and the bit-length formula")
    n = rng.randint(5, 12)
    counter = [0]

    def fib(x):
        counter[0] += 1
        return 1 if x < 2 else fib(x - 1) + fib(x - 2)
    fib(n)
    std = [0, 1, 1]
    for k in range(3, n + 2):
        std.append(std[-1] + std[-2])
    value, check = counter[0], 2 * std[n + 1] - 1
    code = "def fib(n):\n    if n < 2:\n        return 1\n    return fib(n - 1) + fib(n - 2)"
    stem = (f"The function below returns 1 for n below 2.\n\n```python\n{code}\n```\n\n"
            f"How many calls to `fib`, including the first call, are made by `fib({n})`?")
    mistakes = [(F(std[n + 1]), "counted the return values instead of the calls"),
                (F(2 * std[n] - 1), "used the index one lower"), (F(value + 1), "counted one call too many")]
    return dict(stem=stem, value=value, check=check, solution="Let C(n) be the calls. C(n) = C(n-1) + C(n-2) + 1, which solves to 2F(n+1) - 1.",
                mistakes=mistakes, checked_by="run the counter and the closed form 2F(n+1)-1")


def _assign_2d(points, centres):
    """Method 1: squared distances, ties rejected."""
    groups = [[] for _ in centres]
    for p in points:
        d = [(p[0] - c[0]) ** 2 + (p[1] - c[1]) ** 2 for c in centres]
        best = min(d)
        if d.count(best) > 1:
            raise ValueError("tie")
        groups[d.index(best)].append(p)
    return groups


def t_kmeans_algorithm(level, variant, rng):
    if level == 0:
        pts = sorted(rng.sample(range(0, 13), 5))
        c1, c2 = sorted(rng.sample(range(0, 13), 2))
        cl1 = []
        for p in pts:
            d1, d2 = abs(p - c1), abs(p - c2)
            if d1 == d2:
                raise ValueError("tie")
            if d1 < d2:
                cl1.append(p)
        if not cl1 or len(cl1) == len(pts):
            raise ValueError("empty cluster")
        value = F(sum(cl1), len(cl1))
        mid = F(c1 + c2, 2)  # method 2: points below the midpoint join c1
        below = [p for p in pts if p < mid]
        check = F(sum(below), len(below))
        stem = (rf"One-dimensional k-means with $k = 2$ has points {pts} and current centres $c_1 = {c1}$ and $c_2 = {c2}$. "
                rf"Do one assignment step, where each point joins its nearest centre, and then one update step. "
                rf"What is the new value of $c_1$?")
        rest = [p for p in pts if p not in cl1]
        mistakes = [(F(sum(pts), len(pts)), "averaged all the points"), (F(c1), "kept the old centre"),
                    (F(sum(rest), len(rest)), "averaged the points of the other cluster")]
        return dict(stem=stem, value=value, check=check, solution="Assign each point to its nearest centre, then average the points that joined centre 1.",
                    mistakes=mistakes, checked_by="squared-distance assignment and midpoint threshold")
    if level == 1:
        pts = rng.sample([(x, y) for x in range(0, 10) for y in range(0, 10)], 6)
        c1 = (rng.randint(0, 9), rng.randint(0, 9))
        c2 = (rng.randint(0, 9), rng.randint(0, 9))
        if c1 == c2:
            raise ValueError("same centre")
        g1, g2 = _assign_2d(pts, [c1, c2])
        if not g1 or not g2:
            raise ValueError("empty cluster")
        value = F(sum(p[0] for p in g2), len(g2))
        # method 2: perpendicular bisector; p joins c2 when p.(c2-c1) > (|c2|^2 - |c1|^2)/2
        dv = (c2[0] - c1[0], c2[1] - c1[1])
        rhs = F(c2[0] ** 2 + c2[1] ** 2 - c1[0] ** 2 - c1[1] ** 2, 2)
        side2 = [p for p in pts if p[0] * dv[0] + p[1] * dv[1] > rhs]
        check = F(sum(p[0] for p in side2), len(side2))
        stem = (rf"Two-dimensional k-means with $k = 2$ has points {pts}. Current centres are $c_1 = {c1}$ and $c_2 = {c2}$. "
                rf"Do one assignment step using Euclidean distance, then one update step. "
                rf"What is the x-coordinate of the new $c_2$?")
        mistakes = [(F(c2[0]), "kept the old x-coordinate"),
                    (F(sum(p[0] for p in pts), len(pts)), "averaged all the points"),
                    (F(sum(p[0] for p in g1), len(g1)), "averaged the points of centre 1")]
        return dict(stem=stem, value=value, check=check, solution="Assign each point to the nearer centre, then average the x-values of the points that joined c2.",
                    mistakes=mistakes, checked_by="squared-distance assignment and perpendicular bisector")
    pts = rng.sample([(x, y) for x in range(0, 10) for y in range(0, 10)], 7)
    cents = rng.sample(pts, 3)
    groups = _assign_2d(pts, cents)
    if any(len(g) == 0 for g in groups):
        raise ValueError("empty cluster")
    means = [(F(sum(p[0] for p in g), len(g)), F(sum(p[1] for p in g), len(g))) for g in groups]
    value = sum((p[0] - m[0]) ** 2 + (p[1] - m[1]) ** 2 for g, m in zip(groups, means) for p in g)
    check = sum(
        sum(F(p[0]) ** 2 + F(p[1]) ** 2 for p in g) - len(g) * (m[0] ** 2 + m[1] ** 2) for g, m in zip(groups, means))
    stem = (rf"Two-dimensional k-means with $k = 3$ has points {pts} and initial centres {cents}. "
            rf"Do one assignment step using Euclidean distance, then one update step so each centre becomes its cluster mean. "
            rf"Compute the within-cluster sum of squared distances to the new centres.")
    mistakes = [(value + 1, "off by one in the total"), (sum(
        (p[0] - c[0]) ** 2 + (p[1] - c[1]) ** 2 for g, c in zip(groups, cents) for p in g),
        "measured to the old centres instead of the new means"), (-value, "sign slip")]
    return dict(stem=stem, value=value, check=check, solution="Assign, take each cluster mean, then sum squared distances to the means.",
                mistakes=mistakes, checked_by="direct squared distances and the sum-of-squares identity")


def t_riemann_integral(level, variant, rng):
    L = rng.choice([2, 3, 4])
    if level == 0:
        a = rng.randint(1, 4)
        b = rng.randint(-3, 3)
        n = 4
        h = F(L, n)
        f = lambda x: a * x + b
        value = sum(f(i * h) for i in range(n))
        check = h * (n * b + a * h * F(n * (n - 1), 2))
        sign = "+" if b >= 0 else "-"
        stem = (rf"Let $f(x) = {a}x {sign} {abs(b)}$. Approximate $\int_0^{L} f(x)\,dx$ with a left-endpoint "
                rf"Riemann sum using $n = 4$ equal subintervals.")
        right = sum(f((i + 1) * h) for i in range(n))
        exact = F(a * L * L, 2) + b * L
        mistakes = [(right, "used right endpoints"), (exact, "gave the exact integral instead of the sum"),
                    ((value + right) / 2, "averaged left and right sums")]
        return dict(stem=stem, value=value, check=check, solution="Sample f at the left end of each subinterval, multiply by the width, and add.",
                    mistakes=mistakes, checked_by="sum of samples and the linear-sum identity")
    if level == 1:
        a = rand_nonzero(rng, -3, 3)
        b = rng.randint(-4, 4)
        n = 4
        h = F(L, n)
        value = sum(a * ((2 * i + 1) * h / 2) ** 2 + b for i in range(n)) * h
        exact = F(a * L ** 3, 3) + b * L
        check = exact - F(a * L * h * h, 12)  # midpoint error for a quadratic is exactly a*L*h^2/12
        stem = (rf"Let $f(x) = {a}x^2 {'+' if b >= 0 else '-'} {abs(b)}$. Approximate $\int_0^{L} f(x)\,dx$ with the "
                rf"midpoint rule using $n = 4$ equal subintervals.")
        left = sum(f_v for f_v in [a * (i * h) ** 2 + b for i in range(n)]) * h
        mistakes = [(left, "used left endpoints"), (exact, "gave the exact integral"),
                    (exact + F(a * L * h * h, 12), "added the error with the wrong sign")]
        return dict(stem=stem, value=value, check=check, solution="Evaluate f at each midpoint, multiply by h, then add. For a quadratic the midpoint error is a L h^2 / 12.",
                    mistakes=mistakes, checked_by="midpoint sum and exact integral with error term")
    a = rng.randint(1, 3)
    b = rng.randint(-2, 2)
    n = 6
    h = F(L, n)
    f = lambda x: a * x * x + b * x
    value = sum(f((i + 1) * h) for i in range(n))
    left = sum(f(i * h) for i in range(n))
    check = left + f(F(L)) - f(F(0))  # right sum minus left sum telescopes to f(b) - f(a)
    stem = (rf"Let $f(x) = {a}x^2 {'+' if b >= 0 else '-'} {abs(b)}x$. Approximate $\int_0^{L} f(x)\,dx$ with a right-endpoint "
            rf"Riemann sum using $n = 6$ equal subintervals.")
    exact = F(a * L ** 3, 3) + F(b * L * L, 2)
    trap = left + (f(F(L)) - f(F(0))) / 2
    mistakes = [(left, "used left endpoints"), (exact, "gave the exact integral"), (trap, "used the trapezoid rule")]
    return dict(stem=stem, value=value, check=check, solution="Sample f at the right end of each subinterval and add the products with width h.",
                mistakes=mistakes, checked_by="right sum and left sum with telescoping identity")


def _c_loop_stem(code, question):
    return f"The C code below runs. {question}\n\n```c\n{code}\n```"


def t_c_for_loop(level, variant, rng):
    if level == 0:
        a, b, k = rng.randint(1, 5), rng.randint(10, 30), rng.randint(2, 4)
        value = sum(range(a, b + 1, k))
        count = (b - a) // k + 1
        last = a + (count - 1) * k
        check = count * (a + last) // 2
        code = f"int s = 0;\nfor (int i = {a}; i <= {b}; i += {k})\n    s += i;\nprintf(\"%d\", s);"
        stem = _c_loop_stem(code, "What number does it print?")
        mistakes = [(F(sum(range(a, b, k))), "used < instead of <="), (F(sum(range(a, b + 1))), "ignored the step"),
                    (F(count), "printed the number of terms")]
        return dict(stem=stem, value=value, check=check, solution="The loop adds an arithmetic series; its sum is terms times the average of first and last.",
                    mistakes=mistakes, checked_by="loop simulation and arithmetic-series formula")
    if level == 1:
        n = rng.randint(10, 40)
        c = 0
        for i in range(n):
            if i % 3 == 0:
                c += 1
        value, check = c, (n + 2) // 3
        code = f"int c = 0;\nfor (int i = 0; i < {n}; i++) {{\n    if (i % 3 == 0)\n        c++;\n}}\nprintf(\"%d\", c);"
        stem = _c_loop_stem(code, "What number does it print?")
        mistakes = [(F(n // 3), "counted multiples of 3 from 1 only"), (F((n + 1) // 3), "off by one at the top end"),
                    (F(n - n // 3), "counted the non-multiples")]
        return dict(stem=stem, value=value, check=check, solution="Count the values 0, 3, 6 and so on below n: that is ceiling of n over 3.",
                    mistakes=mistakes, checked_by="loop simulation and ceiling formula")
    n = rng.randint(20, 200)
    c, x = 0, n
    while x > 0:
        c += 1
        x //= 2
    value, check = c, n.bit_length()
    code = f"int c = 0;\nfor (int i = {n}; i > 0; i = i / 2)\n    c++;\nprintf(\"%d\", c);"
    stem = _c_loop_stem(code, "What number does it print?")
    mistakes = [(F(n.bit_length() + 1), "counted one extra pass"), (F(n.bit_length() - 1), "missed the last pass"),
                (F(n // 2), "counted the halvings as a value, not passes")]
    return dict(stem=stem, value=value, check=check, solution="The loop halves i with integer division until it reaches zero; the number of passes is the bit length of n.",
                mistakes=mistakes, checked_by="loop simulation and bit-length formula")


def t_c_nested_loops(level, variant, rng):
    if level == 0:
        a, b = rng.randint(2, 9), rng.randint(2, 9)
        c = 0
        for _ in range(a):
            for _ in range(b):
                c += 1
        value, check = c, a * b
        code = (f"int c = 0;\nfor (int i = 0; i < {a}; i++)\n    for (int j = 0; j < {b}; j++)\n        c++;\n"
                f"printf(\"%d\", c);")
        stem = _c_loop_stem(code, "What number does it print?")
        mistakes = [(F(a + b), "added the two loop bounds"), (F(a * (b - 1)), "missed the last inner pass"),
                    (F(a * b - 1), "started the count at one less")]
        return dict(stem=stem, value=value, check=check, solution="The inner loop runs b times for each of the a outer passes, so the count is a times b.",
                    mistakes=mistakes, checked_by="loop simulation and product formula")
    if level == 1:
        a = rng.randint(3, 8)
        b = rng.randint(a, 12)
        c = 0
        for i in range(a):
            for j in range(i, b):
                c += 1
        value, check = c, a * b - a * (a - 1) // 2
        code = (f"int c = 0;\nfor (int i = 0; i < {a}; i++)\n    for (int j = i; j < {b}; j++)\n        c++;\n"
                f"printf(\"%d\", c);")
        stem = _c_loop_stem(code, "What number does it print?")
        mistakes = [(F(a * b), "ignored that the inner loop starts at i"), (F(a * b - a), "dropped one pass per row"),
                    (F(b * (b + 1) // 2), "used the triangular number of b")]
        return dict(stem=stem, value=value, check=check, solution="Row i contributes b minus i passes; summing over i gives a times b minus a(a-1)/2.",
                    mistakes=mistakes, checked_by="loop simulation and triangular-sum formula")
    a = rng.randint(3, 40)
    c = 0
    i = 1
    while i <= a:
        for _ in range(i):
            c += 1
        i *= 2
    value, check = c, 2 ** a.bit_length() - 1
    code = (f"int c = 0;\nfor (int i = 1; i <= {a}; i *= 2)\n    for (int j = 0; j < i; j++)\n        c++;\n"
            f"printf(\"%d\", c);")
    stem = _c_loop_stem(code, "What number does it print?")
    mistakes = [(F(2 ** a.bit_length()), "off by one in the total"), (F(a * (a + 1) // 2), "summed every value up to a"),
                (F(a.bit_length()), "counted the outer passes only")]
    return dict(stem=stem, value=value, check=check, solution="The outer values are powers of two up to a; the inner loops add them, giving 2 to the bit length of a, minus one.",
                mistakes=mistakes, checked_by="loop simulation and power-of-two formula")


def t_backpropagation(level, variant, rng):
    h = F(1, 10)  # central difference is exact for a quadratic loss in one weight
    if level == 0:
        x = rand_nonzero(rng, -4, 4)
        w1, w2 = rand_nonzero(rng, -3, 3), rand_nonzero(rng, -3, 3)
        t = rng.randint(-5, 5)

        def loss(v):
            return F(((w2 * v * x) - t) ** 2, 2)
        y = w2 * w1 * x
        value = (y - t) * w2 * x
        check = (loss(F(w1) + h) - loss(F(w1) - h)) / (2 * h)
        stem = (rf"A network has input $x = {x}$, one hidden linear unit with weight $w_1 = {w1}$, and one output linear unit "
                rf"with weight $w_2 = {w2}$. Its output is $y = w_2 w_1 x$ and the loss is $L = \tfrac{{1}}{{2}}(y - t)^2$ "
                rf"with target $t = {t}$. Find $\partial L / \partial w_1$ at these weights.")
        mistakes = [((y - t) * w2, "dropped the input x from the chain rule"),
                    ((y - t) * w1 * x, "used w1 where w2 belongs"), (-value, "sign slip")]
        return dict(stem=stem, value=value, check=check, solution="Chain rule: dL/dy = y - t, dy/dw1 = w2 x. Multiply them.",
                    mistakes=mistakes, checked_by="chain rule and central difference (exact for quadratics)")
    if level == 1:
        x = rand_nonzero(rng, -3, 3)
        w1, w2 = rand_nonzero(rng, -3, 3), rand_nonzero(rng, -3, 3)
        b1, b2 = rng.randint(-2, 2), rng.randint(-2, 2)
        t = rng.randint(-4, 4)

        def loss(bb):
            hid = w1 * x + bb
            return F((w2 * hid + b2 - t) ** 2, 2)
        hid = w1 * x + b1
        y = w2 * hid + b2
        value = (y - t) * w2
        check = (loss(F(b1) + h) - loss(F(b1) - h)) / (2 * h)
        stem = (rf"A hidden linear unit computes $h = w_1 x + b_1$, and the output linear unit computes $y = w_2 h + b_2$. "
                rf"Take $x = {x}$, $w_1 = {w1}$, $b_1 = {b1}$, $w_2 = {w2}$, $b_2 = {b2}$, with loss $L = \tfrac{{1}}{{2}}(y - t)^2$ "
                rf"and target $t = {t}$. Find $\partial L / \partial b_1$.")
        mistakes = [((y - t) * x, "differentiated with respect to w1 instead of b1"), ((y - t), "forgot the output weight"),
                    (-value, "sign slip")]
        return dict(stem=stem, value=value, check=check, solution="The bias enters h with coefficient 1, so dL/db1 = (y - t) w2.",
                    mistakes=mistakes, checked_by="chain rule and central difference (exact for quadratics)")
    x1, x2 = rand_nonzero(rng, -3, 3), rand_nonzero(rng, -3, 3)
    w1, w2 = rand_nonzero(rng, -3, 3), rand_nonzero(rng, -3, 3)
    v = rand_nonzero(rng, -3, 3)
    t = rng.randint(-4, 4)

    def loss(ww):
        return F((v * (w1 * x1 + ww * x2) - t) ** 2, 2)
    hid = w1 * x1 + w2 * x2
    y = v * hid
    value = (y - t) * v * x2
    check = (loss(F(w2) + h) - loss(F(w2) - h)) / (2 * h)
    stem = (rf"One hidden linear unit computes $h = w_1 x_1 + w_2 x_2$, and the output linear unit computes $y = v h$. "
            rf"Take $x_1 = {x1}$, $x_2 = {x2}$, $w_1 = {w1}$, $w_2 = {w2}$, $v = {v}$, with loss $L = \tfrac{{1}}{{2}}(y - t)^2$ "
            rf"and target $t = {t}$. Find $\partial L / \partial w_2$.")
    mistakes = [((y - t) * v * x1, "used x1 instead of x2"), ((y - t) * x2, "dropped the output weight v"),
                (-value, "sign slip")]
    return dict(stem=stem, value=value, check=check, solution="dL/dw2 = (y - t) times v times x2 by the chain rule.",
                mistakes=mistakes, checked_by="chain rule and central difference (exact for quadratics)")


def t_mlp_architecture(level, variant, rng):
    if level == 0:
        sizes = [rng.randint(2, 4), rng.randint(2, 5), rng.randint(1, 3)]
        bias_from = 1
    elif level == 1:
        sizes = [rng.randint(2, 6) for _ in range(4)]
        bias_from = 1
    else:
        sizes = [rng.randint(2, 6) for _ in range(4)]
        bias_from = len(sizes) - 1  # biases only on the output layer
    value = 0
    for i in range(len(sizes) - 1):
        value += sizes[i] * sizes[i + 1]
        if i + 1 >= bias_from:
            value += sizes[i + 1]
    weights = sum(a * b for a, b in zip(sizes, sizes[1:]))
    biases = sum(sizes[bias_from:])
    check = weights + biases
    if level == 0:
        stem = (f"A fully connected network has layer sizes {sizes} (input layer first). Every unit in one layer connects "
                f"to every unit in the next, and each unit in a non-input layer has one bias. How many trainable parameters does it have?")
    elif level == 1:
        stem = (f"A fully connected network has layer sizes {sizes} (input layer first). Every unit in one layer connects "
                f"to every unit in the next, and each unit in a non-input layer has one bias. How many trainable parameters does it have?")
    else:
        stem = (f"A fully connected network has layer sizes {sizes} (input layer first). Every unit in one layer connects "
                f"to every unit in the next. Only the output layer has biases, one per output unit. How many trainable parameters does it have?")
    mistakes = [(F(weights), "left out the biases"), (F(value - sizes[-1]), "dropped the output-layer biases"),
                (F(math.prod(sizes)), "multiplied the layer sizes instead of summing products")]
    return dict(stem=stem, value=value, check=check, solution="Each pair of adjacent layers has size product weights, plus one bias per unit where biases are present.",
                mistakes=mistakes, checked_by="layer loop and separate weight-plus-bias sums")


TEMPLATES = {
    "matrix_operations": t_matrix_operations, "determinants": t_determinants, "matrix_inverse": t_matrix_inverse,
    "hash_functions": t_hash_functions, "base_conversion": t_base_conversion, "cache_basics": t_cache_basics,
    "recursion_tracing": t_recursion_tracing, "kmeans_algorithm": t_kmeans_algorithm,
    "riemann_integral": t_riemann_integral, "c_for_loop": t_c_for_loop, "c_nested_loops": t_c_nested_loops,
    "backpropagation": t_backpropagation, "mlp_architecture": t_mlp_architecture,
}


def problem(skill, level, variant, seed):
    """First salt whose two methods agree; None if none does."""
    for salt in range(60):
        rng = random.Random(f"{FAMILY}:{seed}:{skill}:{level}:{variant}:{salt}")
        try:
            p = TEMPLATES[skill](level, variant, rng)
        except (ValueError, ZeroDivisionError, StopIteration, IndexError):
            continue
        if p is not None and F(p["value"]) == F(p["check"]):
            p["salt"] = salt
            return p
    return None


def build(skill, level, variant, seed):
    p = problem(skill, level, variant, seed)
    if p is None:
        raise RuntimeError(f"no agreeing problem for {skill} level {level} variant {variant}")
    value = F(p["value"])
    fmt_ = "mcq" if variant == 1 else "numeric"
    idx = SKILLS.index(skill) * 100 + level * 10 + variant + 1
    item = {
        "id": f"g_{FAMILY}_{idx:04d}", "family": FAMILY, "format": fmt_,
        "question_text": p["stem"], "solution": p["solution"], "checked_by": p["checked_by"],
        "tests": [{"skill": skill, "w": 1}],
    }
    calc = min(4, 1 + level + variant % 2)
    parts = dict(zip(PART_NAMES, (*PARTS[level], calc)))
    item["difficulty_parts"] = parts
    item["difficulty_raw"] = sum(parts.values())
    if fmt_ == "numeric":
        if value.denominator != 1:
            item["question_text"] += " Give an exact fraction, or a decimal rounded to 3 decimal places."
        item["answer"] = fmt(value)
        item["answer_value"] = float(value)
        item["tolerance"] = 0.0 if value.denominator == 1 else 0.0005
    else:
        rng = random.Random(f"{FAMILY}:opts:{seed}:{skill}:{level}:{variant}")
        wrong = []
        seen = {value}
        for v, reason in p["mistakes"]:
            v = F(v)
            if v not in seen:
                wrong.append((v, reason))
                seen.add(v)
        step = 1
        while len(wrong) < 3:
            v = value + step
            step += 1
            if v not in seen:
                wrong.append((v, "a near-miss of the key value"))
                seen.add(v)
        entries = [(value, "")] + wrong[:3]
        rng.shuffle(entries)
        key = next(i for i, (v, _) in enumerate(entries) if v == value)
        item["options"] = [fmt(v) for v, _ in entries]
        item["distractor_reasons"] = [r for _, r in entries]
        item["answer"] = "ABCD"[key]
    return item


def generate(seed: int = 0) -> list[dict]:
    items = []
    for skill in SKILLS:
        for level in range(3):
            for variant in range(3):
                items.append(build(skill, level, variant, seed))
    return items


if __name__ == "__main__":
    write_items(FAMILY, generate(0))
