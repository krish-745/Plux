"""Numeric, independently checked quick items for v42 chunk 38."""

import json
import math
import random
import re
from decimal import ROUND_HALF_UP, Decimal
from fractions import Fraction
from itertools import combinations, permutations, product
from math import comb, factorial, gcd, isqrt
from pathlib import Path

FAMILY = "quick_v42_c38"
OUT = Path(__file__).resolve().parents[2] / "out" / f"{FAMILY}.jsonl"
_SEEN = {}


def _emit(items, skill, stem, answer, work, nudge, step, tol):
    k = _SEEN[skill] = _SEEN.get(skill, 0) + 1
    items.append({
        "id": f"g_{FAMILY}_{skill}_{k:02d}", "family": FAMILY,
        "question_text": stem, "source_kind": "generated", "needs_figure": False,
        "checked_by": "independent second computation",
        "key_receipt": {"method": "independent second computation", "value": answer},
        "solution": f"{work} The result is {answer}.",
        "hint": {"nudge": nudge, "step": step}, "tests": [{"skill": skill, "w": 1.0}],
        "difficulty_parts": {"calculation": 2, "concepts": 2, "insight": 1, "length": 1},
        "difficulty_raw": 6, "format": "numeric", "answer": answer,
        "answer_value": float(answer), "tolerance": tol,
    })


def _rec(items, skill, stem, value, independent, work, nudge, step):
    assert value == independent, (skill, stem, value, independent)
    assert int(value) == value
    _emit(items, skill, stem, str(int(value)), work, nudge, step, 0)


def _recd(items, skill, stem, a, b, places, work, nudge, step):
    """Decimal answer rounded to `places`; a and b are two independent computations."""
    assert abs(float(a) - float(b)) < 1e-9, (skill, stem, a, b)
    s = abs(Fraction(float(a))) * 10 ** places
    frac = s - math.floor(s)
    assert abs(frac - Fraction(1, 2)) > Fraction(1, 1000), ("tie", skill, stem, a)
    q = Decimal(repr(float(a))).quantize(Decimal(1).scaleb(-places), rounding=ROUND_HALF_UP)
    ans = format(q, "f")
    assert ans not in ("0", "-0") or places == 0
    stem = f"{stem} Give the answer rounded to {places} decimal places."
    _emit(items, skill, stem, ans, work, nudge, step, 0.5 * 10 ** -places)


def _many(items, skill, cases, stem, key, chk, work, nudge, step):
    for c in cases:
        _rec(items, skill, stem(c), key(c), chk(c), work, nudge, step)


import sqlite3
from functools import lru_cache


def _lev_dp(a, b):
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def _lev_rec(a, b):
    @lru_cache(None)
    def f(i, j):
        if i == len(a):
            return len(b) - j
        if j == len(b):
            return len(a) - i
        if a[i] == b[j]:
            return f(i + 1, j + 1)
        return 1 + min(f(i + 1, j), f(i, j + 1), f(i + 1, j + 1))

    return f(0, 0)


def _arm_a(v):
    for r in range(0, 32, 2):
        rot = ((v << r) | (v >> (32 - r))) & 0xFFFFFFFF if r else v
        if rot < 256:
            return True
    return False


def _arm_b(v):
    if v == 0:
        return True
    bits = [i for i in range(32) if v >> i & 1]
    # cyclic span of the set bits must fit in 8 positions starting at an even position
    for start in range(0, 32, 2):
        if all(((b - start) % 32) < 8 for b in bits):
            return True
    return False


def _overflow_a(W, depth):
    return max(0, depth - (W - 2))


def _overflow_b(W, depth):
    traps = 0
    resident = 1
    for _ in range(depth):
        if resident == W - 1:
            traps += 1
        else:
            resident += 1
    return traps


class _N:
    def __init__(self, k):
        self.k, self.l, self.r = k, None, None


def _bst_insert(root, k):
    if root is None:
        return _N(k)
    n = root
    while True:
        if k < n.k:
            if n.l is None:
                n.l = _N(k)
                break
            n = n.l
        else:
            if n.r is None:
                n.r = _N(k)
                break
            n = n.r
    return root


def _depth(root, k):
    d, n = 0, root
    while n.k != k:
        n = n.l if k < n.k else n.r
        d += 1
    return d


def _splay_rot(root, k):
    rots = [0]

    def rot_up(p, x):          # rotate x above its parent p, return x
        if p.l is x:
            p.l, x.r = x.r, p
        else:
            p.r, x.l = x.l, p
        rots[0] += 1
        return x

    def splay(n, key):
        if n.k == key:
            return n
        if key < n.k:
            c = n.l
            if c.k == key:
                return rot_up(n, c)
            if key < c.k:
                c.l = splay(c.l, key)
                n = rot_up(n, c)
                return rot_up(n, n.l)
            c.r = splay(c.r, key)
            n.l = rot_up(c, c.r)
            return rot_up(n, n.l)
        c = n.r
        if c.k == key:
            return rot_up(n, c)
        if key > c.k:
            c.r = splay(c.r, key)
            n = rot_up(n, c)
            return rot_up(n, n.r)
        c.l = splay(c.l, key)
        n.r = rot_up(c, c.l)
        return rot_up(n, n.r)

    # the zig-zig above rotates the parent first (n over c), then the child (c over x)
    new = splay(root, k)
    return new, rots[0]


def _size(n):
    return 0 if n is None else 1 + _size(n.l) + _size(n.r)


def _idf(nodes, succ, defs, entry):
    preds = {n: [] for n in nodes}
    for a in nodes:
        for b in succ[a]:
            preds[b].append(a)
    dom = {n: set(nodes) for n in nodes}
    dom[entry] = {entry}
    ch = True
    while ch:
        ch = False
        for n in nodes:
            if n == entry:
                continue
            new = {n} | set.intersection(*[dom[p] for p in preds[n]])
            if new != dom[n]:
                dom[n], ch = new, True
    idom = {n: max(dom[n] - {n}, key=lambda d: len(dom[d])) for n in nodes if n != entry}
    df = {n: set() for n in nodes}
    for n in nodes:
        if len(preds[n]) >= 2:
            for p in preds[n]:
                r = p
                while r != idom[n]:
                    df[r].add(n)
                    r = idom[r]
    work, phi = list(defs | {entry}), set()
    while work:
        n = work.pop()
        for y in df[n]:
            if y not in phi:
                phi.add(y)
                if y not in defs:
                    work.append(y)
    return len(phi)


def _phi_reach(nodes, succ, defs, entry):
    preds = {n: [] for n in nodes}
    for a in nodes:
        for b in succ[a]:
            preds[b].append(a)
    d = set(defs) | {entry}
    phi = set()
    while True:
        out = {n: set() for n in nodes}
        for _ in range(len(nodes) + 2):
            for n in nodes:
                inn = set().union(*[out[p] for p in preds[n]]) if preds[n] else set()
                if n in phi:
                    out[n] = {n}
                elif n in d:
                    out[n] = {n}
                else:
                    out[n] = inn
        newphi = set()
        for n in nodes:
            inn = set().union(*[out[p] for p in preds[n]]) if preds[n] else set()
            if len(inn) > 1:
                newphi.add(n)
        if newphi == phi:
            return len(phi)
        phi = newphi


def _build(items):
    # sparc_arm
    for W, depth in ((8, 12), (6, 9), (8, 7), (4, 10)):
        _rec(items, "sparc_arm",
             f"A SPARC processor has {W} register windows, one of which is always reserved, so a program can keep {W - 1} windows in use. A program starts with one window in use and calls procedures {depth} levels deep without returning. How many window overflow traps occur (each trap happens when a call needs a window and none is free)?",
             _overflow_a(W, depth), _overflow_b(W, depth),
             "Each call uses one more window until none are free.",
             "After that, every further call causes an overflow trap.",
             "Overflows = depth - (windows in use limit - 1).")
    for vals in ((0xFF, 0x104, 0x3FC00, 0x101, 0xFF000000, 0x1FE), (0x12C, 0x55, 0xF000000F, 0x102, 0x3F8, 0x80000001), (0xABCD, 0x2A0, 0xC0000034, 0x1FF, 0x7F8, 0x500)):
        _rec(items, "sparc_arm",
             f"An ARM data-processing instruction can encode a 32-bit constant only as an 8-bit value rotated right by an even number of bits. How many of the constants {[hex(v) for v in vals]} can be encoded?",
             sum(_arm_a(v) for v in vals), sum(_arm_b(v) for v in vals),
             "Check whether the set bits fit inside an 8-bit window at an even position.",
             "The window may wrap around from bit 31 to bit 0.",
             "Count the constants for which some even rotation gives a value below 256.")
    # spelling_correction
    for a, b in (("kitten", "sitting"), ("graffe", "giraffe"), ("recieve", "receive"), ("intention", "execution")):
        _rec(items, "spelling_correction",
             f"What is the edit distance between '{a}' and '{b}' when insertion, deletion and substitution each cost 1?",
             _lev_dp(a, b), _lev_rec(a, b),
             "Use the dynamic programming recurrence over prefixes.",
             "A match costs 0, otherwise take the cheapest of the three edits.",
             "Fill the table and read the last cell.")
    for pw, pxw in (((0.6, 0.3, 0.1), (0.2, 0.5, 0.7)), ((0.5, 0.25, 0.25), (0.1, 0.4, 0.9)), ((0.7, 0.2, 0.1), (0.3, 0.6, 0.8))):
        scores = [p * q for p, q in zip(pw, pxw)]
        a = scores[0] / sum(scores)
        fr = [Fraction(str(p)) * Fraction(str(q)) for p, q in zip(pw, pxw)]
        b = fr[0] / sum(fr)
        _recd(items, "spelling_correction",
              f"A noisy-channel spell checker has three candidate corrections with priors P(w) = {list(pw)} and channel probabilities P(x | w) = {list(pxw)} for the typed word x. What is the posterior probability P(w | x) of the first candidate, normalised over the three candidates?",
              a, float(b), 3,
              "P(w | x) is proportional to P(w) x P(x | w).",
              "Normalise by the sum over the three candidates.",
              "Divide the first product by the sum of the three products.")
    # splay_trees
    for keys, tgt in (([50, 30, 70, 20, 40, 60, 80, 10], 10), ([8, 4, 12, 2, 6, 10, 14, 1, 3], 3), ([5, 3, 8, 1, 4, 7, 9, 2, 6], 6)):
        root = None
        for k in keys:
            root = _bst_insert(root, k)
        d = _depth(root, tgt)
        new, rots = _splay_rot(root, tgt)
        assert new.k == tgt
        _rec(items, "splay_trees",
             f"Keys {keys} are inserted in this order into an ordinary binary search tree (no splaying during insertion). Key {tgt} is then splayed to the root using zig, zig-zig and zig-zag steps. How many single rotations does the splay perform in total?",
             d, rots,
             "A zig is 1 rotation; a zig-zig or zig-zag is 2.",
             "The steps together lift the key by its depth.",
             "The rotations equal the depth of the key.")
    for keys, tgt in (([50, 30, 70, 20, 40, 60, 80, 10], 40), ([8, 4, 12, 2, 6, 10, 14, 1, 3], 10), ([5, 3, 8, 1, 4, 7, 9, 2, 6], 7)):
        root = None
        for k in keys:
            root = _bst_insert(root, k)
        new, _ = _splay_rot(root, tgt)
        _rec(items, "splay_trees",
             f"Keys {keys} are inserted in this order into an ordinary binary search tree, then key {tgt} is splayed to the root. How many nodes are in the left subtree of the root afterwards?",
             sum(1 for k in keys if k < tgt), _size(new.l),
             "After splaying, the key is the root.",
             "The left subtree holds exactly the smaller keys.",
             "Count the keys smaller than the splayed key.")
    # sql_ddl
    for cols, page in (({"id": 4, "name": 30, "dob": 4, "bal": 8}, 4096), ({"a": 8, "b": 8, "c": 100, "d": 4}, 8192), ({"k": 4, "v": 60}, 4096)):
        row = sum(cols.values())
        coltxt = ", ".join(f"{c} ({s} bytes)" for c, s in cols.items())
        _rec(items, "sql_ddl",
             f"A table is created with the columns {coltxt}. Rows are stored with no extra overhead. How many whole rows fit in one {page}-byte page?",
             page // row, len([1 for i in range(1, page + 1) if i * row <= page]),
             "The row size is the sum of the column sizes.",
             "Whole rows only.",
             "Divide the page size by the row size and round down.")
    for cols, N in (({"id": 4, "name": 30, "dob": 4, "bal": 8}, 1000), ({"a": 8, "b": 8, "c": 100, "d": 4}, 500), ({"k": 4, "v": 60}, 2000)):
        row = sum(cols.values())
        page = 4096
        per = page // row
        pages = 0
        left = N
        while left > 0:
            left -= min(per, left)
            pages += 1
        _rec(items, "sql_ddl",
             f"A table has columns of {list(cols.values())} bytes and no row overhead. With {page}-byte pages that hold whole rows only, how many pages does the table need for {N} rows?",
             -(-N // per), pages,
             "First find the rows per page.",
             "Divide the rows by the rows per page.",
             "Round up to the next whole page.")
    # sql_dml
    base = [(1, "ann", 50, "d1"), (2, "bob", 70, "d1"), (3, "cy", 40, "d2"), (4, "di", 90, "d2"), (5, "ed", 60, "d3"), (6, "flo", 30, "d1")]
    con = sqlite3.connect(":memory:")

    def fresh():
        con.execute("DROP TABLE IF EXISTS emp")
        con.execute("CREATE TABLE emp (id INT, name TEXT, sal INT, dept TEXT)")
        con.executemany("INSERT INTO emp VALUES (?,?,?,?)", base)

    rows = [f"({i}, '{n}', {s}, '{d}')" for i, n, s, d in base]
    head = "emp(id, name, sal, dept) holds " + ", ".join(rows) + "."
    for thr, dept in ((50, "d1"), (40, "d2"), (65, "d3")):
        fresh()
        cur = con.execute(f"DELETE FROM emp WHERE sal > {thr} OR dept = '{dept}'")
        a = cur.rowcount
        b = len([r for r in base if r[2] > thr or r[3] == dept])
        _rec(items, "sql_dml",
             f"{head} How many rows does DELETE FROM emp WHERE sal > {thr} OR dept = '{dept}' remove?",
             b, a,
             "A row is deleted if either condition holds.",
             "Test each row against both conditions.",
             "Count the rows that match.")
    for pct, dept in ((10, "d1"), (50, "d2"), (20, "d3")):
        fresh()
        con.execute(f"UPDATE emp SET sal = sal + sal * {pct} / 100 WHERE dept = '{dept}'")
        a = con.execute("SELECT SUM(sal) FROM emp").fetchone()[0]
        b = sum(s + s * pct // 100 if d == dept else s for _, _, s, d in base)
        _rec(items, "sql_dml",
             f"{head} After UPDATE emp SET sal = sal + sal * {pct} / 100 WHERE dept = '{dept}' (integer arithmetic, so the division truncates), what is SUM(sal) over all rows?",
             b, a,
             "Update only the rows of the department.",
             "Integer division truncates after the multiplication.",
             "Add the updated and untouched salaries.")
    for lim in (3, 4, 5):
        fresh()
        con.execute(f"INSERT INTO emp SELECT id + 10, name, sal * 2, dept FROM emp WHERE id <= {lim}")
        a = con.execute("SELECT COUNT(*) FROM emp WHERE sal > 80").fetchone()[0]
        allr = base + [(i + 10, n, s * 2, d) for i, n, s, d in base if i <= lim]
        b = sum(1 for r in allr if r[2] > 80)
        _rec(items, "sql_dml",
             f"{head} Then INSERT INTO emp SELECT id + 10, name, sal * 2, dept FROM emp WHERE id <= {lim} runs. How many rows of emp now have sal > 80?",
             b, a,
             "The insert copies the rows with id up to the limit, doubling the salary.",
             "Count the original and the new rows that pass the test.",
             "Add the matching rows of both groups.")
    # sql_functions_procedures
    for cond, upd in (("dept = 'd1'", "sal = sal + 1"), ("sal >= 50", "sal = sal - 1"), ("dept <> 'd2'", "sal = sal * 2")):
        fresh()
        con.execute("DROP TABLE IF EXISTS log")
        con.execute("CREATE TABLE log (id INT)")
        con.execute("CREATE TRIGGER t AFTER UPDATE ON emp FOR EACH ROW BEGIN INSERT INTO log VALUES (NEW.id); END")
        con.execute(f"UPDATE emp SET {upd} WHERE {cond}")
        a = con.execute("SELECT COUNT(*) FROM log").fetchone()[0]
        con.execute("DROP TRIGGER t")
        pyc = {"dept = 'd1'": lambda r: r[3] == "d1", "sal >= 50": lambda r: r[2] >= 50, "dept <> 'd2'": lambda r: r[3] != "d2"}[cond]
        b = sum(1 for r in base if pyc(r))
        _rec(items, "sql_functions_procedures",
             f"{head} A row-level trigger AFTER UPDATE ON emp FOR EACH ROW inserts one row into an audit table. How many audit rows exist after UPDATE emp SET {upd} WHERE {cond}?",
             b, a,
             "A row-level trigger fires once per updated row.",
             "Count the rows matched by the WHERE clause.",
             "One audit row per matching row.")
    for lim in (3, 5, 6):
        fresh()
        con.execute("DROP TABLE IF EXISTS log")
        con.execute("CREATE TABLE log (id INT)")
        con.execute("CREATE TRIGGER t AFTER DELETE ON emp FOR EACH ROW WHEN OLD.sal >= 50 BEGIN INSERT INTO log VALUES (OLD.id); END")
        con.execute(f"DELETE FROM emp WHERE id <= {lim}")
        a = con.execute("SELECT COUNT(*) FROM log").fetchone()[0]
        con.execute("DROP TRIGGER t")
        b = sum(1 for r in base if r[0] <= lim and r[2] >= 50)
        _rec(items, "sql_functions_procedures",
             f"{head} A trigger AFTER DELETE ON emp FOR EACH ROW WHEN OLD.sal >= 50 inserts one audit row. How many audit rows exist after DELETE FROM emp WHERE id <= {lim}?",
             b, a,
             "The trigger fires for each deleted row, but only when the WHEN test holds.",
             "Count the deleted rows with sal at least 50.",
             "One audit row per such row.")
    # sql_views
    for thr, cond in ((50, "dept = 'd1'"), (60, "dept <> 'd3'"), (35, "dept = 'd2'")):
        fresh()
        con.execute(f"CREATE VIEW v AS SELECT id, sal FROM emp WHERE sal > {thr}")
        con.execute(f"UPDATE emp SET sal = sal + 25 WHERE {cond}")
        a = con.execute("SELECT COUNT(*) FROM v").fetchone()[0]
        con.execute("DROP VIEW v")
        newb = [(i, n, s + 25 if (d == "d1" if "d1" in cond else d != "d3" if "<>" in cond else d == "d2") else s, d) for i, n, s, d in base]
        b = sum(1 for r in newb if r[2] > thr)
        _rec(items, "sql_views",
             f"{head} A view v is defined as SELECT id, sal FROM emp WHERE sal > {thr}. Then UPDATE emp SET sal = sal + 25 WHERE {cond} runs. How many rows does SELECT * FROM v return?",
             b, a,
             "A view is evaluated against the current table.",
             "Apply the update first, then test each row.",
             "Count the rows whose new salary exceeds the threshold.")
    for thr in (50, 60, 75):
        fresh()
        con.execute(f"CREATE VIEW v AS SELECT dept, SUM(sal) AS tot FROM emp GROUP BY dept HAVING SUM(sal) > {thr}")
        a = con.execute("SELECT COUNT(*) FROM v").fetchone()[0]
        con.execute("DROP VIEW v")
        tot = {}
        for _, _, s, d in base:
            tot[d] = tot.get(d, 0) + s
        b = sum(1 for t in tot.values() if t > thr)
        _rec(items, "sql_views",
             f"{head} A view v is SELECT dept, SUM(sal) AS tot FROM emp GROUP BY dept HAVING SUM(sal) > {thr}. How many rows does SELECT * FROM v return?",
             b, a,
             "Group the rows by department and add the salaries.",
             "Keep the groups whose total exceeds the threshold.",
             "Count the surviving groups.")
    # ssa_form
    cfgs = (
        (list(range(1, 6)), {1: [2, 3], 2: [4], 3: [4], 4: [5], 5: []}, {2, 3}),
        (list(range(1, 7)), {1: [2], 2: [3, 4], 3: [5], 4: [5], 5: [2, 6], 6: []}, {3, 5}),
        (list(range(1, 8)), {1: [2, 3], 2: [4], 3: [4, 5], 4: [6], 5: [6], 6: [7], 7: []}, {2, 5, 6}),
        (list(range(1, 7)), {1: [2], 2: [3], 3: [4, 2], 4: [5, 6], 5: [6], 6: []}, {3, 5}),
    )
    for nodes, succ, defs in cfgs:
        edges = ", ".join(f"{a}->{b}" for a in nodes for b in succ[a])
        _rec(items, "ssa_form",
             f"A control-flow graph has nodes {nodes[0]} to {nodes[-1]} (node 1 is the entry) and edges {edges}. Variable x is assigned in the nodes {sorted(defs)} and also counts as defined at the entry. Using minimal SSA construction with phi functions at iterated dominance frontiers, how many phi functions for x are placed?",
             _idf(nodes, succ, defs, 1), _phi_reach(nodes, succ, defs, 1),
             "A phi is needed where two different definitions of x can reach a join.",
             "A phi function is itself a new definition and can cause further phis.",
             "Compute the dominance frontiers and iterate until no new phi appears.")


def generate():
    _SEEN.clear()
    items = []
    _build(items)
    return items


if __name__ == "__main__":
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join(json.dumps(i, sort_keys=True) + "\n" for i in generate()))
