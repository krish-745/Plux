"""Exact answers for the probability role-play briefs, each checked two ways."""
import json
import random
import re
from fractions import Fraction as F
from itertools import permutations, product
from math import comb
from pathlib import Path

BRIEFS = Path(__file__).parent / "briefs.json"
WORDS = {2: "two", 3: "three", 4: "four", 6: "six"}


def solve(a, b):
    """Gaussian elimination over Fractions for A x = b."""
    n = len(a)
    m = [row[:] + [b[i]] for i, row in enumerate(a)]
    for c in range(n):
        p = next(r for r in range(c, n) if m[r][c] != 0)
        m[c], m[p] = m[p], m[c]
        m[c] = [v / m[c][c] for v in m[c]]
        for r in range(n):
            if r != c and m[r][c] != 0:
                m[r] = [x - m[r][c] * y for x, y in zip(m[r], m[c])]
    return [m[i][n] for i in range(n)]


def mc(trial, n, seed=7):
    rng = random.Random(seed)
    return sum(trial(rng) for _ in range(n)) / n


# Each function returns (exact value, independent value, tolerance).
def p01():  # HH: E0 = 1 + (E0+E1)/2, E1 = 1 + E0/2
    e = solve([[F(1, 2), F(-1, 2)], [F(-1, 2), F(1)]], [F(1), F(1)])[0]
    def t(r):
        n, run = 0, 0
        while run < 2:
            n += 1
            run = run + 1 if r.random() < 0.5 else 0
        return n
    return e, mc(t, 40000), 0.15


def p02():  # Bayes
    pos, hit = F(1, 100) * F(9, 10) + F(99, 100) * F(1, 20), F(9, 1000)
    pop = [(d, t) for d in (1, 0) for t in (1, 0)]
    w = {(1, 1): F(1, 100) * F(9, 10), (0, 1): F(99, 100) * F(1, 20)}
    return hit / pos, w[(1, 1)] / (w[(1, 1)] + w[(0, 1)]), 0


def p03():  # two reds from 3R 2B
    balls = "RRRBB"
    n = k = 0
    for a, b in permutations(range(5), 2):
        n += 1
        k += balls[a] == balls[b] == "R"
    return F(3, 5) * F(2, 4), F(k, n), 0


def p04():  # expected heads of 4 coins
    tot = sum(sum(c) for c in product((0, 1), repeat=4))
    return 4 * F(1, 2), F(tot, 16), 0


def p05():  # at least one head in 3
    k = sum(1 for c in product((0, 1), repeat=3) if any(c))
    return 1 - F(1, 2) ** 3, F(k, 8), 0


def p06():  # first six
    e = solve([[F(1, 6)]], [F(1)])[0]
    def t(r):
        n = 1
        while r.randrange(6) != 5:
            n += 1
        return n
    return e, mc(t, 40000), 0.1


def p07():  # HT: E0 = 1 + (E0+E1)/2, E1 = 1 + E1/2
    e = solve([[F(1, 2), F(-1, 2)], [F(0), F(1, 2)]], [F(1), F(1)])[0]
    def t(r):
        n, prev = 0, None
        while True:
            n += 1
            x = r.random() < 0.5
            if prev is True and not x:
                return n
            prev = x
    return e, mc(t, 40000, 3), 0.1


def p08():  # 4 people, 10-day year, shared birthday
    exact = 1 - F(10 * 9 * 8 * 7, 10**4)
    k = sum(len(set(c)) < 4 for c in product(range(10), repeat=4))
    return exact, F(k, 10**4), 0


def p09():  # coupon collector, 4 coupons
    e = sum(F(4, 4 - k) for k in range(4))
    def t(r):
        seen, n = set(), 0
        while len(seen) < 4:
            seen.add(r.randrange(4))
            n += 1
        return n
    return e, mc(t, 40000, 5), 0.15


def p10():  # fair walk from 3, absorbing at 0 and 10
    n, s = 10, 3
    a = [[F(0)] * (n - 1) for _ in range(n - 1)]
    b = [F(0)] * (n - 1)
    for i in range(1, n):
        a[i - 1][i - 1] = F(1)
        if i > 1:
            a[i - 1][i - 2] = F(-1, 2)
        if i < n - 1:
            a[i - 1][i] = F(-1, 2)
        else:
            b[i - 1] = F(1, 2)
    return solve(a, b)[s - 1], F(s, n), 0


def _shoelace(pts):
    return abs(sum(x1 * y2 - x2 * y1 for (x1, y1), (x2, y2) in zip(pts, pts[1:] + pts[:1]))) / 2


def p11():  # broken stick: two triangles in the unit square
    t1 = [(F(0), F(1, 2)), (F(1, 2), F(1, 2)), (F(1, 2), F(1))]
    t2 = [(F(1, 2), F(0)), (F(1, 2), F(1, 2)), (F(1), F(1, 2))]
    def t(r):
        x, y = sorted((r.random(), r.random()))
        return max(x, y - x, 1 - y) < 0.5
    return _shoelace(t1) + _shoelace(t2), mc(t, 60000, 11), 0.01


def p12():  # urn 4R 6B, 3 draws, exactly 2 red
    k = n = 0
    urn = "R" * 4 + "B" * 6
    for tri in permutations(range(10), 3):
        n += 1
        k += sum(urn[i] == "R" for i in tri) == 2
    return F(comb(4, 2) * comb(6, 1), comb(10, 3)), F(k, n), 0


def p13():  # expected max of two dice
    exact = sum(1 - F(k - 1, 6) ** 2 for k in range(1, 7))
    return exact, F(sum(max(a, b) for a in range(1, 7) for b in range(1, 7)), 36), 0


def p14():  # Monty Hall, switch wins
    num = den = F(0)
    for car in range(3):  # you always pick door 0; host opens door 1
        pr = F(1, 3)
        if car == 0:
            pr *= F(1, 2)
        elif car == 1:
            pr = F(0)
        den += pr
        num += pr * (car == 2)
    win = F(0)
    for car in range(3):
        goats = [d for d in (1, 2) if d != car]
        for h in goats:
            other = ({1, 2} - {h}).pop()
            win += F(1, 3) * F(1, len(goats)) * (other == car)
    return num / den, win, 0


def p15():  # roll die, optionally reroll once
    ev = F(7, 2)
    exact = sum(F(max(v, ev)) for v in range(1, 7)) / 6
    best = max(F(sum(v if v >= t else ev for v in range(1, 7)), 6) for t in range(1, 8))
    return exact, best, 0


CHECKS = {f"probability_{i:02d}": f for i, f in enumerate(
    [p01, p02, p03, p04, p05, p06, p07, p08, p09, p10, p11, p12, p13, p14, p15], 1)}


def forms(x):
    out = {str(x), f"{float(x):.3f}", f"{float(x):.3f}".rstrip("0").rstrip("."), f"{float(x) * 100:.1f}%"}
    if x.denominator == 1 and int(x) in WORDS:
        out.add(WORDS[int(x)])
    return out


def mentions(text, x):
    t = text.casefold()
    return any(re.search(r"(?<![\w./])" + re.escape(f) + r"(?![\w/]|\.\d)", t) for f in forms(x))


def check(brief_id, brief):
    exact, other, tol = CHECKS[brief_id]()
    assert abs(float(exact) - float(other)) <= tol, (brief_id, exact, other)
    if tol == 0:
        assert exact == other
    text = next(p["expected"] for p in brief["points"] if p["id"] in ("answer", "result", "posterior"))
    assert mentions(text, exact), (brief_id, exact, text)
    return exact


def check_all():
    rows = {r["id"]: r for r in json.loads(BRIEFS.read_text(encoding="utf-8")) if r["kind"] == "probability"}
    assert set(rows) == set(CHECKS), set(rows) ^ set(CHECKS)
    return {i: check(i, rows[i]) for i in sorted(rows)}


if __name__ == "__main__":
    for k, v in check_all().items():
        print(k, v, float(v))
