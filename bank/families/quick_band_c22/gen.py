"""Three code-solved, independently re-derived hard checks for each T193 missing CS unit (chunk 22)."""
import math
import random
import sqlite3
from fractions import Fraction
from itertools import combinations, product

from bank.common import PARTS, write_items

FAMILY = "quick_band_c22"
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


def rounded(value, places):
    scaled = value * 10 ** places
    if abs(scaled - scaled.__floor__() - Fraction(1, 2)) < Fraction(1, 50):
        raise ValueError("rounding tie risk")
    return f"{round(scaled) / 10 ** places:.{places}f}"


# 1. Relation closures --------------------------------------------------------------------------------
def warshall(n, pairs, reflexive=False, symmetric=False):
    m = [[False] * n for _ in range(n)]
    for a, b in pairs:
        m[a][b] = True
        if symmetric:
            m[b][a] = True
    if reflexive:
        for i in range(n):
            m[i][i] = True
    for k in range(n):
        for i in range(n):
            for j in range(n):
                m[i][j] = m[i][j] or (m[i][k] and m[k][j])
    return sum(map(sum, m))


def components(n, pairs):
    parent = list(range(n))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    for a, b in pairs:
        parent[find(a)] = find(b)
    return [[v for v in range(n) if find(v) == r] for r in {find(v) for v in range(n)}]


def _unused_reach_count(n, pairs):
    adj = {v: [b for a, b in pairs if a == v] for v in range(n)}
    total = 0
    for v in range(n):
        seen, stack = set(), list(adj[v])
        while stack:
            x = stack.pop()
            if x not in seen:
                seen.add(x); stack += adj[x]
        total += len(seen)
    return total


def relation_closures():
    rnd = random.Random(2201)
    out = []
    for i, (n, k, kind) in enumerate([(7, 6, "equiv"), (7, 8, "refl_trans"), (8, 7, "sym_then_trans")], 1):
        pairs = sorted({(rnd.randrange(n), rnd.randrange(n)) for _ in range(k)})
        shown = [(a + 1, b + 1) for a, b in pairs]
        if kind == "equiv":
            a = warshall(n, pairs, reflexive=True, symmetric=True)
            b = sum(len(c) ** 2 for c in components(n, pairs))
            text = "the smallest equivalence relation containing R (reflexive, symmetric and transitive)"
        elif kind == "refl_trans":
            a = warshall(n, pairs, reflexive=True)
            # Reachability by paths of length >= 0: nonzero-length reach plus the start vertex itself.
            adj = {v: [d for c, d in pairs if c == v] for v in range(n)}
            b = 0
            for v in range(n):
                stack, seen = list(adj[v]), set()
                while stack:
                    x = stack.pop()
                    if x not in seen:
                        seen.add(x); stack += adj[x]
                b += len(seen | {v})
            text = "the reflexive transitive closure of R"
        else:
            a = warshall(n, pairs, symmetric=True)
            b = sum(len(c) ** 2 for c in components(n, pairs) if any(x in c and y in c for x, y in pairs))
            text = "the transitive closure of the symmetric closure of R"
        out.append(item("relation_closures", i, f"R is a relation on {{1,...,{n}}} with pairs {shown}. How many ordered pairs are in {text}?", a, b, "Warshall's algorithm on the Boolean matrix", "connected components or graph reachability counting", "Closures can be computed as paths: reflexive adds zero-length paths, symmetric adds reversed edges.", "Decide the closure order first, then count ordered pairs rather than components.", "Count the final pairs, remembering that a vertex has (x,x) only when the closure produces it."))
    return out


# 2. Relation properties ---------------------------------------------------------------------------------
def all_relations(n):
    for bits in range(1 << (n * n)):
        yield [[bits >> (i * n + j) & 1 for j in range(n)] for i in range(n)]


def reflexive(R, n):
    return all(R[i][i] for i in range(n))


def symmetric(R, n):
    return all(R[i][j] == R[j][i] for i in range(n) for j in range(n))


def antisymmetric(R, n):
    return all(not (R[i][j] and R[j][i]) for i in range(n) for j in range(n) if i != j)


def transitive(R, n):
    return all(not (R[i][j] and R[j][k]) or R[i][k] for i in range(n) for j in range(n) for k in range(n))


def bell(n):
    row = [1]
    for _ in range(n):
        nxt = [row[-1]]
        for x in row:
            nxt.append(nxt[-1] + x)
        row = nxt
    return row[0]


def stirling2(n, k):
    return sum((-1) ** (k - j) * math.comb(k, j) * j ** n for j in range(k + 1)) // math.factorial(k)


def relation_properties():
    n = 4
    rels = list(all_relations(n))
    out = []
    a1 = sum(1 for R in rels if reflexive(R, n) and antisymmetric(R, n))
    out.append(item("relation_properties", 1, f"How many binary relations on a {n}-element set are both reflexive and antisymmetric?", a1, 3 ** math.comb(n, 2), "enumeration of all 65,536 relations with property tests", "per-pair choice counting", "Antisymmetry restricts each unordered pair of distinct elements; reflexivity fixes the diagonal.", "Count independently for each unordered pair {x,y}.", "Each such pair may have neither, x to y, or y to x."))
    a2 = sum(1 for R in rels if symmetric(R, n) and transitive(R, n))
    b2 = sum(math.comb(n, k) * bell(k) for k in range(n + 1))
    out.append(item("relation_properties", 2, f"How many binary relations on a {n}-element set are both symmetric and transitive (not necessarily reflexive)?", a2, b2, "enumeration of all 65,536 relations with property tests", "choose the elements related to themselves, then partition them", "An element that appears in any pair is related to itself by symmetry and transitivity.", "Choose which elements participate, then count equivalence relations on that subset.", "Sum C(n,k) times the number of partitions of k elements."))
    a3 = sum(1 for R in rels if reflexive(R, n) and transitive(R, n))

    def posets(k):
        return sum(1 for R in all_relations(k) if reflexive(R, k) and antisymmetric(R, k) and transitive(R, k))
    b3 = sum(stirling2(n, k) * posets(k) for k in range(1, n + 1))
    out.append(item("relation_properties", 3, f"How many reflexive and transitive relations (preorders) exist on a labelled {n}-element set?", a3, b3, "enumeration of all 65,536 relations with property tests", "partition into equivalence classes, then count labelled partial orders on the classes", "A preorder is an equivalence relation on indistinguishable elements plus a partial order on the classes.", "Count by number of equivalence classes k.", "Multiply the number of ways to form k classes by the number of labelled partial orders on k classes."))
    return out


# 3. Relational algebra ------------------------------------------------------------------------------------------
def sql_count(tables, query):
    con = sqlite3.connect(":memory:")
    for name, (cols, rows) in tables.items():
        con.execute(f"create table {name} ({', '.join(cols)})")
        con.executemany(f"insert into {name} values ({', '.join('?' * len(cols))})", sorted(rows))
    result = con.execute(query).fetchall()
    con.close()
    return len(set(result))


def relational_algebra():
    rnd = random.Random(2203)

    def rel(cols, n, dom):
        return (cols, {tuple(rnd.randint(1, d) for d in dom) for _ in range(n)})
    out = []
    # 1: pi_A(R join sigma_{C>=3}(S)) minus pi_A(sigma_{B<3}(R))
    R, S = rel(("A", "B"), 14, (7, 5)), rel(("B", "C"), 9, (5, 5))
    py = {a for a, b in R[1] for b2, c in S[1] if b == b2 and c >= 3} - {a for a, b in R[1] if b < 3}
    q = "select a from r join s on r.b = s.b where c >= 3 except select a from r where b < 3"
    out.append(item("relational_algebra", 1, f"Relations R(A,B) = {sorted(R[1])} and S(B,C) = {sorted(S[1])}. Evaluate π_A(R ⋈ σ_C≥3(S)) − π_A(σ_B<3(R)) with set semantics. How many tuples are in the result?", len(py), sql_count({"r": R, "s": S}, q), "tuple-set evaluation of the algebra expression", "equivalent SQL run in SQLite", "Evaluate inside out: select, join, project, then subtract.", "Use set semantics, so duplicate projected values count once.", "Count distinct A values left after the difference."))
    # 2: division
    R2 = rel(("A", "B"), 34, (5, 4))
    T = ("B", {(1,), (3,)})
    bs = {b for (b,) in T[1]}
    py = {a for a in {a for a, _ in R2[1]} if bs <= {b for a2, b in R2[1] if a2 == a}}
    q = "select distinct a from r r1 where not exists (select b from t where b not in (select b from r r2 where r2.a = r1.a))"
    out.append(item("relational_algebra", 2, f"Relations R(A,B) = {sorted(R2[1])} and T(B) = {sorted(T[1])}. How many tuples are in the relational division R ÷ T?", len(py), sql_count({"r": R2, "t": (("B",), T[1])}, q), "tuple-set evaluation of division", "double NOT EXISTS SQL in SQLite", "Division returns each A whose set of B values contains every B in T.", "Group R by A and test containment of T.", "Count the A values that pass."))
    # 3: self join
    R3 = rel(("A", "B"), 16, (7, 5))
    py = {(a1, a2) for a1, b1 in R3[1] for a2, b2 in R3[1] if b1 == b2 and a1 < a2}
    q = "select distinct r1.a, r2.a from r r1 join r r2 on r1.b = r2.b where r1.a < r2.a"
    out.append(item("relational_algebra", 3, f"Relation R(A,B) = {sorted(R3[1])}. Evaluate π_A1,A2(σ_A1<A2(ρ(R1(A1,B))⋈ρ(R2(A2,B)))) with set semantics, joining on the shared B. How many tuples result?", len(py), sql_count({"r": R3}, q), "tuple-set evaluation of a renamed self-join", "equivalent SQL run in SQLite", "Rename the two copies, join on B, then compare the two A values.", "Keep distinct ordered pairs (A1, A2) with A1 < A2.", "Count distinct pairs after projection."))
    return out


# 4. Relational calculus -----------------------------------------------------------------------------------------------
def relational_calculus():
    rnd = random.Random(2204)
    students = list(range(1, 9))
    courses = {1: "CS", 2: "CS", 3: "EE", 4: "EE", 5: "CS", 6: "MA"}
    takes = sorted({(rnd.choice(students), rnd.choice(list(courses))) for _ in range(12)} | {(3, 1), (3, 2), (3, 5), (6, 1), (6, 2), (6, 5)})
    cs_rows = sorted(courses.items())
    tables = {"student": (("sid",), {(s,) for s in students}), "takes": (("sid", "cid"), set(takes)), "course": (("cid", "dept"), set(cs_rows))}
    header = f"Student ids 1..8; Takes(sid,cid) = {takes}; Course(cid,dept) = {cs_rows}. "
    out = []
    py1 = {s for s in students if any(t == (s, c) and courses[c] == "CS" for t in takes for c in courses)}
    q1 = "select distinct s.sid from student s where exists (select 1 from takes t join course c on t.cid = c.cid where t.sid = s.sid and c.dept = 'CS')"
    out.append(item("relational_calculus", 1, header + "How many students s satisfy {s | Student(s) ∧ ∃t∈Takes ∃c∈Course (t.sid = s ∧ t.cid = c.cid ∧ c.dept = 'CS')}?", len(py1), sql_count(tables, q1), "finite-domain quantifier evaluation", "EXISTS query in SQLite", "The existential quantifier needs one witness enrollment in a CS course.", "Evaluate the condition for each student id.", "Count the students with at least one such witness."))
    taken = {s: {c for s2, c in takes if s2 == s} for s in students}
    py2 = {s for s in students if all(c not in courses or courses[c] != "CS" or c in taken[s] for c in courses)}
    q2 = "select s.sid from student s where not exists (select 1 from course c where c.dept = 'CS' and not exists (select 1 from takes t where t.sid = s.sid and t.cid = c.cid))"
    out.append(item("relational_calculus", 2, header + "How many students s satisfy {s | Student(s) ∧ ∀c∈Course (c.dept = 'CS' → ∃t∈Takes (t.sid = s ∧ t.cid = c.cid))}?", len(py2), sql_count(tables, q2), "finite-domain universal quantifier evaluation", "double NOT EXISTS query in SQLite", "The implication is vacuously true for non-CS courses.", "A student qualifies only if no CS course lacks a matching enrollment.", "Count students whose enrollments cover all CS courses."))
    py3 = {s for s in students if taken[s] and not any(courses[c] == "EE" for c in taken[s])}
    q3 = "select distinct t.sid from takes t where not exists (select 1 from takes t2 join course c on t2.cid = c.cid where t2.sid = t.sid and c.dept = 'EE')"
    out.append(item("relational_calculus", 3, header + "How many students s satisfy {s | ∃t∈Takes (t.sid = s) ∧ ¬∃t2∈Takes ∃c∈Course (t2.sid = s ∧ t2.cid = c.cid ∧ c.dept = 'EE')}?", len(py3), sql_count(tables, q3), "finite-domain quantifier evaluation", "NOT EXISTS query in SQLite", "The first conjunct requires at least one enrollment; the second forbids any EE enrollment.", "Compute each student's course set and test both parts.", "Count students with a non-empty record and no EE course."))
    return out


# 5. Reliable data transfer ---------------------------------------------------------------------------------------------
def sw_expected_closed(M, tx, rtt, timeout, pd, pa):
    q = (1 - pd) * (1 - pa)
    per = q * (tx + rtt) + (1 - q) * (timeout)
    return M * (per / q)


def sw_expected_series(M, tx, rtt, timeout, pd, pa):
    q = (1 - pd) * (1 - pa)
    total = 0.0
    for failures in range(400):
        prob = (1 - q) ** failures * q
        total += prob * (failures * timeout + tx + rtt)
    return M * total


def window_min_search(tx, rtt):
    n = 1
    while n * tx < tx + rtt:
        n += 1
    return n


def reliable_data_transfer():
    out = []
    cases = [(100, 8, 40, 60, Fraction(1, 10), Fraction(1, 20)), (250, 12, 80, 150, Fraction(3, 20), Fraction(1, 10))]
    for i, (M, tx, rtt, timeout, pd, pa) in enumerate(cases, 1):
        a = rounded(sw_expected_closed(M, tx, rtt, timeout, pd, pa), 2)
        b = f"{round(sw_expected_series(M, tx, rtt, timeout, float(pd), float(pa)), 2):.2f}"
        out.append(item("reliable_data_transfer", i, f"A stop-and-wait sender transmits {M} packets one at a time. A packet takes {tx} ms to transmit and its ACK returns {rtt} ms later when both survive. Each data packet is lost with probability {pd} and each ACK independently with probability {pa}; after a loss the sender times out {timeout} ms after starting the attempt (the timeout interval includes transmission) and resends. The expected time for all packets, in ms, rounded to 2 decimal places?", a, b, "geometric-attempt expectation in exact fractions", "truncated sum over the number of failed attempts", "An attempt succeeds only if the data packet and its ACK both survive.", "Expected time per packet = expected failures x timeout + one successful attempt.", "Multiply the per-packet expectation by the number of packets.", tol=0.005))
    for i, (tx, rtt) in enumerate([(2, 38)], 3):
        n = window_min_search(tx, rtt)
        sr_bits = (2 * n - 1).bit_length()
        a = n * 100 + sr_bits
        b = math.ceil((tx + rtt) / tx) * 100 + math.ceil(math.log2(2 * math.ceil((tx + rtt) / tx)))
        out.append(item("reliable_data_transfer", i, f"A sender needs enough outstanding packets to keep a link fully busy: each packet takes {tx} ms to transmit and its ACK returns {rtt} ms after transmission ends. Let N be the smallest window that keeps the sender transmitting continuously, and let B be the minimum number of sequence-number bits for Selective Repeat with window N (the sequence space must be at least 2N). Report 100 x N + B.", a, b, "search for the smallest window with continuous transmission", "closed-form ceiling of cycle time over transmission time and ceiling log2(2N)", "The sender is idle until the first ACK returns unless the window covers one transmit-plus-ACK cycle.", "Find N from the cycle time, then size the sequence space for Selective Repeat.", "Use ceiling(log2(2N)) for B and combine as stated."))
    return out


# 6. Rice's theorem (finite model of the criterion) ---------------------------------------------------------------------------
MACHINES = [("M1", "Lε", 3), ("M2", "Lε", 6), ("M3", "Lfin", 4), ("M4", "Lfin", 7), ("M5", "Lreg", 5), ("M6", "Lreg", 2), ("M7", "Lall", 8), ("M8", "Lall", 3)]
LANG = {"Lε": {"empty": False, "contains_eps": True, "finite": True}, "Lfin": {"empty": False, "contains_eps": False, "finite": True},
        "Lreg": {"empty": False, "contains_eps": False, "finite": False}, "Lall": {"empty": False, "contains_eps": True, "finite": False}}
PROPS = [
    ("the language L(M) contains the empty string", lambda m: LANG[m[1]]["contains_eps"]),
    ("M has at least five states", lambda m: m[2] >= 5),
    ("L(M) is finite", lambda m: LANG[m[1]]["finite"]),
    ("L(M) is finite or M has an even number of states", lambda m: LANG[m[1]]["finite"] or m[2] % 2 == 0),
    ("L(M) is not empty", lambda m: not LANG[m[1]]["empty"]),
    ("L(M) is infinite and contains the empty string", lambda m: not LANG[m[1]]["finite"] and LANG[m[1]]["contains_eps"]),
    ("M has fewer than ten states", lambda m: m[2] < 10),
    ("L(M) does not contain the empty string and M has more than two states", lambda m: not LANG[m[1]]["contains_eps"] and m[2] > 2),
    ("M has an odd number of states", lambda m: m[2] % 2 == 1),
    ("L(M) is infinite", lambda m: not LANG[m[1]]["finite"]),
]


def rice_applies_group(prop, machines):
    by_lang = {}
    for m in machines:
        by_lang.setdefault(m[1], set()).add(prop(m))
    semantic = all(len(v) == 1 for v in by_lang.values())
    values = {prop(m) for m in machines}
    return semantic and len(values) == 2


def rice_applies_pairs(prop, machines):
    semantic = all(prop(a) == prop(b) for a, b in combinations(machines, 2) if a[1] == b[1])
    nontrivial = any(prop(m) for m in machines) and not all(prop(m) for m in machines)
    return semantic and nontrivial


def rice_theorem():
    out = []
    for i, idx in enumerate([[0, 1, 2, 3, 4], [2, 4, 5, 6, 7, 8], [0, 3, 5, 7, 8, 9]], 1):
        props = [PROPS[k] for k in idx]
        a = sum(rice_applies_group(p, MACHINES) for _, p in props)
        b = sum(rice_applies_pairs(p, MACHINES) for _, p in props)
        listing = "; ".join(f"({n}) {t}" for n, (t, _) in enumerate(props, 1))
        table = ", ".join(f"{n}: language {l}, {s} states" for n, l, s in MACHINES)
        out.append(item("rice_theorem", i, f"Treat the following eight Turing machines as the whole universe: {table}. A property of machines is an index set when machines with the same language always agree on it. Rice's theorem applies to a property exactly when it depends only on the language (a semantic property) and is non-trivial (some machine has it and some machine does not). Of these properties, {listing}, how many satisfy Rice's two conditions?", a, b, "grouping machines by language and checking value consistency", "pairwise comparison of machines with equal languages plus a triviality test", "A property that distinguishes two machines for the same language is not semantic.", "For each property, test consistency within each language and then triviality.", "Count the properties that pass both tests."))
    return out


# 7. RISC vs CISC --------------------------------------------------------------------------------------------------------------
def risc_cisc():
    cases = [
        ({"addmem": 40000, "move": 25000, "branch": 15000}, {"addmem": (3, 1.0), "move": (1, 1.0), "branch": (1, 2.0)}, {"addmem": (1, 4.0), "move": (1, 2.0), "branch": (1, 3.0)}, 2000, 1000),
        ({"addmem": 60000, "move": 30000, "branch": 20000}, {"addmem": (3, 1.2), "move": (1, 1.0), "branch": (2, 1.5)}, {"addmem": (1, 5.0), "move": (1, 2.5), "branch": (1, 3.0)}, 1500, 1200),
        ({"addmem": 25000, "move": 35000, "branch": 30000}, {"addmem": (4, 1.1), "move": (1, 1.0), "branch": (1, 1.7)}, {"addmem": (1, 6.0), "move": (1, 2.0), "branch": (1, 3.5)}, 2500, 1500),
    ]
    out = []
    for i, (tasks, risc, cisc, risc_mhz, cisc_mhz) in enumerate(cases, 1):
        t_risc = sum(Fraction(n) * risc[k][0] * Fraction(risc[k][1]).limit_denominator(100) for k, n in tasks.items()) / (risc_mhz * 10 ** 6)
        t_cisc = sum(Fraction(n) * cisc[k][0] * Fraction(cisc[k][1]).limit_denominator(100) for k, n in tasks.items()) / (cisc_mhz * 10 ** 6)
        a = rounded((t_cisc - t_risc) * 10 ** 6, 2)
        cyc_r = sum(n * risc[k][0] * risc[k][1] for k, n in tasks.items())
        cyc_c = sum(n * cisc[k][0] * cisc[k][1] for k, n in tasks.items())
        b = rounded(Fraction(round(cyc_c * 100), 100) / cisc_mhz - Fraction(round(cyc_r * 100), 100) / risc_mhz, 2)
        desc = ", ".join(f"{n} {k} operations" for k, n in tasks.items())
        spec = lambda m: ", ".join(f"{k}: {c[0]} instr x CPI {c[1]}" for k, c in m.items())
        out.append(item("risc_vs_cisc", i, f"A program performs {desc}. On a RISC machine at {risc_mhz} MHz each operation compiles to ({spec(risc)}). On a CISC machine at {cisc_mhz} MHz each operation is ({spec(cisc)}). How many microseconds longer (CISC minus RISC; negative if CISC is faster) does the CISC execution take, rounded to 2 decimal places?", a, b, "exact instruction counts, CPI and clock rate", "cycle totals divided by MHz", "Execution time = instruction count x CPI / clock rate on each machine.", "Multiply operations by instructions per operation and CPI for every class, then use each clock rate.", "Subtract the RISC time from the CISC time in microseconds.", tol=0.005))
    return out


# 8. Rules of inference -------------------------------------------------------------------------------------------------------------
def V(x): return ("v", x)
def N(x): return ("n", x)
def A(x, y): return ("a", x, y)
def O(x, y): return ("o", x, y)
def I(x, y): return ("i", x, y)


def ev(f, env):
    k = f[0]
    if k == "v":
        return env[f[1]]
    if k == "n":
        return not ev(f[1], env)
    x, y = ev(f[1], env), ev(f[2], env)
    return (x and y) if k == "a" else (x or y) if k == "o" else ((not x) or y)


def bits(f, names):
    n = len(names)
    full = (1 << (1 << n)) - 1
    k = f[0]
    if k == "v":
        i = names.index(f[1])
        mask = 0
        for row in range(1 << n):
            if row >> i & 1:
                mask |= 1 << row
        return mask
    if k == "n":
        return full ^ bits(f[1], names)
    x, y = bits(f[1], names), bits(f[2], names)
    return (x & y) if k == "a" else (x | y) if k == "o" else ((full ^ x) | y)


def show(f):
    k = f[0]
    if k == "v":
        return f[1]
    if k == "n":
        return "¬" + show(f[1])
    sym = {"a": "∧", "o": "∨", "i": "→"}[k]
    return f"({show(f[1])} {sym} {show(f[2])})"


def rename(f, m):
    if f[0] == "v":
        return V(m[f[1]])
    return (f[0], *(rename(x, m) for x in f[1:]))


TEMPLATES = [
    ([I(V("p"), V("q")), V("p")], V("q")), ([I(V("p"), V("q")), N(V("q"))], N(V("p"))),
    ([I(V("p"), V("q")), I(V("q"), V("r"))], I(V("p"), V("r"))), ([O(V("p"), V("q")), N(V("p"))], V("q")),
    ([I(V("p"), V("q")), V("q")], V("p")), ([I(V("p"), V("q")), N(V("p"))], N(V("q"))),
    ([A(I(V("p"), V("q")), I(V("r"), V("s"))), O(V("p"), V("r"))], O(V("q"), V("s"))),
    ([O(V("p"), V("q")), O(N(V("p")), V("r"))], O(V("q"), V("r"))), ([O(V("p"), V("q")), V("p")], N(V("q"))),
    ([I(V("p"), V("q"))], I(N(V("q")), N(V("p")))), ([I(V("p"), V("q"))], I(V("q"), V("p"))),
    ([I(V("p"), V("q")), I(V("r"), V("q"))], I(V("p"), V("r"))), ([N(A(V("p"), V("q"))), V("p")], N(V("q"))),
    ([I(A(V("p"), V("q")), V("r"))], I(V("p"), I(V("q"), V("r")))), ([I(V("p"), I(V("q"), V("r")))], I(I(V("p"), V("q")), V("r"))),
    ([N(O(V("p"), V("q")))], O(N(V("p")), N(V("q")))),
]


def rules_of_inference():
    rnd = random.Random(2208)
    out = []
    for i in range(1, 4):
        picks = rnd.sample(TEMPLATES, 8)
        args, valid_rows, valid_bits = [], 0, 0
        for prem, concl in picks:
            names = rnd.sample("pqrs", 4)
            m = dict(zip("pqrs", names, strict=True))
            prem, concl = [rename(f, m) for f in prem], rename(concl, m)
            args.append((prem, concl))
            vs = sorted({n for f in prem + [concl] for n in _vars(f)})
            ok = all(ev(concl, dict(zip(vs, row, strict=True))) for row in product((False, True), repeat=len(vs))
                     if all(ev(p, dict(zip(vs, row, strict=True))) for p in prem))
            valid_rows += ok
            full = (1 << (1 << len(vs))) - 1
            pmask = full
            for p in prem:
                pmask &= bits(p, vs)
            valid_bits += (pmask & ~bits(concl, vs)) == 0
        text = "; ".join(f"({k}) " + ", ".join(show(p) for p in prem) + " ∴ " + show(c) for k, (prem, c) in enumerate(args, 1))
        out.append(item("rules_of_inference", i, f"Classify these eight arguments as valid or invalid by semantics: {text}. How many are valid?", valid_rows, valid_bits, "row-by-row truth-table evaluation", "bit-parallel truth-table masks", "An argument is valid exactly when no row makes all premises true and the conclusion false.", "Name the form (modus ponens, hypothetical syllogism, affirming the consequent, etc.) or test counterexample rows.", "Count the arguments with no counterexample."))
    return out


def _vars(f):
    return {f[1]} if f[0] == "v" else set().union(*(_vars(x) for x in f[1:]))


def generate(seed=0):
    if seed != 0:
        raise ValueError(f"{FAMILY} is deterministic and accepts seed=0 only")
    return [it for build in (relation_closures, relation_properties, relational_algebra, relational_calculus, reliable_data_transfer,
                             rice_theorem, risc_cisc, rules_of_inference) for it in build()]


if __name__ == "__main__":
    print(write_items(FAMILY, generate(seed=0)))
