"""Three code-solved, independently re-derived hard checks for each T193 missing CS unit (chunk 24)."""
import random
import sqlite3
from collections import deque
from fractions import Fraction

from bank.common import PARTS, write_items

FAMILY = "quick_band_c24"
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


# 1. Shift-reduce parsing ---------------------------------------------------------------------------------------
def tokens_of(s):
    out, i = [], 0
    while i < len(s):
        if s.startswith("id", i):
            out.append("id"); i += 2
        else:
            out.append(s[i]); i += 1
    return out


def sr_moves(tokens):
    stack, i, moves = [], 0, 0
    while True:
        la = tokens[i] if i < len(tokens) else "$"
        if stack[-1:] == ["id"]:
            stack[-1] = "F"
        elif stack[-3:] == ["(", "E", ")"]:
            stack[-3:] = ["F"]
        elif stack[-3:] == ["T", "*", "F"]:
            stack[-3:] = ["T"]
        elif stack[-1:] == ["F"]:
            stack[-1] = "T"
        elif stack[-3:] == ["E", "+", "T"] and la != "*":
            stack[-3:] = ["E"]
        elif stack[-1:] == ["T"] and la != "*" and stack[-2:-1] != ["+"]:
            stack[-1] = "E"
        elif i < len(tokens):
            stack.append(tokens[i]); i += 1
            moves += 1
            continue
        else:
            break
        moves += 1
    assert stack == ["E"], stack
    return moves


def split_top(tokens, sep):
    parts, cur, depth = [], [], 0
    for t in tokens:
        depth += (t == "(") - (t == ")")
        if t == sep and depth == 0:
            parts.append(cur); cur = []
        else:
            cur.append(t)
    return parts + [cur]


def reductions_E(tokens):
    terms = split_top(tokens, "+")
    total = len(terms)
    for term in terms:
        factors = split_top(term, "*")
        total += len(factors)
        for f in factors:
            total += 1 + (reductions_E(f[1:-1]) if f[0] == "(" else 0)
    return total


def shift_reduce():
    out = []
    for i, s in enumerate(["id+id*id", "(id+id)*id+id*(id*id+id)", "id*(id+(id*id+id)*id)+(id+id)*id*id"], 1):
        toks = tokens_of(s)
        a, b = sr_moves(toks), len(toks) + reductions_E(toks)
        out.append(item("shift_reduce", i, f"A shift-reduce parser for E→E+T | T, T→T*F | F, F→(E) | id reduces whenever the top of the stack is a handle and the next input token cannot extend it (for example it keeps T when the next token is *). Parse {s} with $ as the end marker. Count every shift and every reduce (not the final accept). How many actions are taken?", a, b, "stack-based shift-reduce simulation", "token count plus nonterminal-node count of the parse tree", "Every token is shifted once; every nonterminal node of the parse tree is created by one reduce.", "Count tokens, then count E, T and F nodes (each factor gives an F and a T node).", "Add the shifts and reductions."))
    return out


# 2. Signed number representation ------------------------------------------------------------------------------------
def to_bits(v, n, rep):
    mask = (1 << n) - 1
    if v >= 0:
        return [(v >> k) & 1 for k in range(n)]
    pattern = (v & mask) if rep == "twos" else ((~(-v)) & mask)
    return [(pattern >> k) & 1 for k in range(n)]


def from_bits(bits, rep):
    n = len(bits)
    pattern = sum(b << k for k, b in enumerate(bits))
    if not bits[-1]:
        return pattern
    if rep == "twos":
        return pattern - (1 << n)
    return -((~pattern) & ((1 << n) - 1))


def add_bits(x, y, rep):
    carry, out = 0, []
    for a, b in zip(x, y, strict=True):
        s = a + b + carry
        out.append(s & 1)
        carry = s >> 1
    if rep == "ones" and carry:
        carry2, fixed = 1, []
        for bit in out:
            s = bit + carry2
            fixed.append(s & 1)
            carry2 = s >> 1
        out = fixed
    return out


def signed_number_representation():
    out = []
    cases = [(8, "twos", [93, 47, -120, 85, -64, 100]), (6, "twos", [25, 19, -30, 17, 28, -9, 22]), (8, "ones", [100, -45, 83, -120, 77, 64])]
    for i, (n, rep, vals) in enumerate(cases, 1):
        acc = to_bits(0, n, rep)
        for v in vals:
            acc = add_bits(acc, to_bits(v, n, rep), rep)
        a = from_bits(acc, rep)
        if rep == "twos":
            half, mod = 1 << (n - 1), 1 << n
            b = (sum(vals) + half) % mod - half
        else:
            pattern = 0
            for v in vals:
                pattern = (pattern + (v % 255)) % 255
            b = pattern if pattern < 128 else pattern - 255
        name = "two's complement" if rep == "twos" else "one's complement with end-around carry"
        out.append(item("signed_number_representation", i, f"A {n}-bit adder works in {name}. Starting from 0, it adds {vals} one value at a time to an {n}-bit accumulator; overflow is not trapped, so the accumulator simply keeps the {n} result bits. What decimal value does the final accumulator represent?", a, b, "bit-level ripple adder simulation", "modular arithmetic on the representation's pattern space", "Each stored value is an n-bit pattern, and an overflow changes the pattern's meaning rather than stopping the sum.", "Add the patterns bit by bit (with end-around carry for one's complement), step by step.", "Decode the final accumulator in the same representation."))
    return out


# 3. Single-cycle datapath -----------------------------------------------------------------------------------------------
def single_cycle_datapath():
    cases = [({"IF": 200, "ID": 100, "EX": 150, "MEM": 250, "WB": 100}, {"R": 45, "lw": 25, "sw": 15, "beq": 15}, 2_000_000),
             ({"IF": 180, "ID": 120, "EX": 200, "MEM": 220, "WB": 90}, {"R": 50, "lw": 20, "sw": 10, "beq": 20}, 3_000_000),
             ({"IF": 250, "ID": 130, "EX": 170, "MEM": 300, "WB": 110}, {"R": 40, "lw": 30, "sw": 10, "beq": 20}, 1_500_000)]
    stages = {"R": ["IF", "ID", "EX", "WB"], "lw": ["IF", "ID", "EX", "MEM", "WB"], "sw": ["IF", "ID", "EX", "MEM"], "beq": ["IF", "ID", "EX"]}
    out = []
    for i, (delay, mix, n) in enumerate(cases, 1):
        single_clock = max(sum(delay[s] for s in st) for st in stages.values())
        multi_clock = max(delay.values())
        cpi = sum(Fraction(p, 100) * len(stages[k]) for k, p in mix.items())
        a = rounded((n * cpi * multi_clock - Fraction(n * single_clock)) / 10 ** 6, 2)
        # Independent: accumulate execution time instruction class by instruction class in picoseconds.
        single_total, multi_total = 0, 0
        for k, p in mix.items():
            count = Fraction(n * p, 100)
            single_total += count * max(sum(delay[s] for s in st) for st in stages.values())
            multi_total += count * len(stages[k]) * max(delay.values())
        b = rounded((multi_total - single_total) / 10 ** 6, 2)
        out.append(item("single_cycle_datapath", i, f"Stage delays in ps: {delay}. A single-cycle datapath has one clock period long enough for the slowest instruction class (R-type: IF, ID, EX, WB; lw: IF, ID, EX, MEM, WB; sw: IF, ID, EX, MEM; beq: IF, ID, EX), with CPI 1. A multicycle design has a clock equal to the slowest stage delay and takes one cycle per stage the instruction uses. For a program of {n} instructions with mix {mix} percent, how many microseconds longer does the multicycle design take than the single-cycle design, rounded to 2 decimal places? (Negative if the multicycle design is faster.)", a, b, "closed-form single-cycle and multicycle execution time", "per-class accumulation of both execution times", "The single-cycle clock must fit the longest instruction path, even when most instructions are shorter.", "Compute the single-cycle period from the lw path, and the multicycle CPI from the mix.", "Convert picoseconds to microseconds after subtracting.", tol=0.005))
    return out


# 4. Socket programming: listen backlog ----------------------------------------------------------------------------------------
def backlog_tick(arrivals, service, backlog):
    served = dropped = 0
    busy_until, queue, t = 0, deque(), 0
    pending = deque(sorted(arrivals))
    while pending or queue or busy_until > t:
        if busy_until == t and queue:
            queue.popleft(); busy_until = t + service
        while pending and pending[0] == t:
            pending.popleft()
            if busy_until <= t and not queue:
                busy_until = t + service; served += 1
            elif len(queue) < backlog:
                queue.append(t); served += 1
            else:
                dropped += 1
        t += 1
    return dropped


def backlog_clients(arrivals, service, backlog):
    starts, free, dropped = [], 0, 0
    for a in sorted(arrivals):
        if free <= a:
            starts.append(a); free = a + service
        elif sum(1 for s in starts if s > a) < backlog:
            starts.append(free); free += service
        else:
            dropped += 1
    return dropped


def socket_programming():
    rnd = random.Random(2404)
    out = []
    for i, (service, backlog) in enumerate([(7, 2), (10, 3), (6, 1)], 1):
        arrivals = sorted(rnd.sample(range(0, 60), 16))
        a, b = backlog_tick(arrivals, service, backlog), backlog_clients(arrivals, service, backlog)
        out.append(item("socket_programming", i, f"An iterative TCP server calls listen with a backlog of {backlog}: up to {backlog} completed connections can wait to be accept()ed while it serves one client; a connection arriving when the wait queue is full is dropped. Serving each client takes {service} ms, and when it finishes it immediately accept()s the next waiting connection (a finish and an arrival at the same millisecond: the finish happens first). Clients arrive at ms {arrivals}. How many connections are dropped?", a, b, "millisecond-by-millisecond server and queue simulation", "per-client start-time bookkeeping", "A client that arrives while the server is busy waits only if fewer than backlog clients already wait.", "Track when the server frees up and how many accepted clients have not yet started service.", "Count arrivals that find the queue full."))
    return out


# 5. Sort properties (stability) -------------------------------------------------------------------------------------------------------
def selection_records(recs):
    a = list(recs)
    for i in range(len(a) - 1):
        m = min(range(i, len(a)), key=lambda j: (a[j][0], j))
        a[i], a[m] = a[m], a[i]
    return a


def lomuto(recs):
    a = list(recs)

    def qs(lo, hi):
        if lo >= hi:
            return
        pivot, i = a[hi][0], lo
        for j in range(lo, hi):
            if a[j][0] <= pivot:
                a[i], a[j] = a[j], a[i]; i += 1
        a[i], a[hi] = a[hi], a[i]
        qs(lo, i - 1); qs(i + 1, hi)
    qs(0, len(a) - 1)
    return a


def heapsort(recs):
    a = list(recs)

    def sift(root, end):
        while 2 * root + 1 <= end:
            child = 2 * root + 1
            if child + 1 <= end and a[child + 1][0] > a[child][0]:
                child += 1
            if a[root][0] >= a[child][0]:
                return
            a[root], a[child] = a[child], a[root]
            root = child
    n = len(a)
    for s in range(n // 2 - 1, -1, -1):
        sift(s, n - 1)
    for end in range(n - 1, 0, -1):
        a[0], a[end] = a[end], a[0]
        sift(0, end - 1)
    return a


def reversed_equal_pairs_scan(result):
    return sum(1 for x in range(len(result)) for y in range(x + 1, len(result)) if result[x][0] == result[y][0] and result[x][1] > result[y][1])


def reversed_equal_pairs_positions(original, result):
    pos = {tag: p for p, (_, tag) in enumerate(result)}
    return sum(1 for x in range(len(original)) for y in range(x + 1, len(original))
               if original[x][0] == original[y][0] and pos[original[x][1]] > pos[original[y][1]])


def sort_properties():
    rnd = random.Random(2405)
    out = []
    for i, (name, fn) in enumerate([("selection sort (swap the minimum into place)", selection_records),
                                    ("recursive quicksort with Lomuto partition (pivot = last element, move elements <= pivot left)", lomuto),
                                    ("heapsort (build a max-heap, then repeatedly swap the root to the end and sift down)", heapsort)], 1):
        recs = [(rnd.randint(1, 4), tag) for tag in range(1, 13)]
        res = fn(recs)
        assert [k for k, _ in res] == sorted(k for k, _ in recs)
        a, b = reversed_equal_pairs_scan(res), reversed_equal_pairs_positions(recs, res)
        text = ", ".join(f"{k}{chr(96 + t)}" for k, t in recs)
        out.append(item("sort_properties", i, f"Records are written key-then-tag, with tags a to l marking their original order: {text}. Sort by key only using {name}. How many pairs of records with equal keys end up in the opposite order from their original order (stability violations)?", a, b, "algorithm run followed by scanning the output for reversed equal-key pairs", "original-to-final position map of each equal-key pair", "A stable sort keeps equal keys in original order; these algorithms do not guarantee it.", "Run the algorithm fully, tracking record tags, not just keys.", "Count equal-key pairs whose final order is the reverse of the original."))
    return out


# 6. Space complexity ---------------------------------------------------------------------------------------------------------------------
def merge_sort_peak(n, frame):
    peak = cur = 0

    def sort(size):
        nonlocal peak, cur
        cur += frame
        peak = max(peak, cur)
        if size > 1:
            sort(size // 2)
            sort(size - size // 2)
            cur += size
            peak = max(peak, cur)
            cur -= size
        cur -= frame
    sort(n)
    return peak


def merge_sort_formula(n, frame):
    best, level, size = 0, 0, n
    while True:
        best = max(best, (level + 1) * frame + size if size > 1 else (level + 1) * frame)
        if size <= 1:
            break
        size, level = -(-size // 2), level + 1
    return best


def quicksort_peak(n, frame):
    a, peak, cur = list(range(n)), 0, 0

    def qs(lo, hi):
        nonlocal peak, cur
        if lo >= hi:
            return
        cur += frame
        peak = max(peak, cur)
        pivot, i = a[hi], lo
        for j in range(lo, hi):
            if a[j] <= pivot:
                a[i], a[j] = a[j], a[i]; i += 1
        a[i], a[hi] = a[hi], a[i]
        qs(lo, i - 1); qs(i + 1, hi)
        cur -= frame
    qs(0, n - 1)
    return peak


def single_buffer_peak(n, frame):
    peak = cur = n
    depth = 0

    def sort(size):
        nonlocal peak, cur, depth
        cur += frame
        peak = max(peak, cur)
        if size > 1:
            sort(size // 2)
            sort(size - size // 2)
        cur -= frame
    sort(n)
    return peak


def space_complexity():
    out = []
    n, c = 1000, 12
    out.append(item("space_complexity", 1, f"Top-down merge sort on {n} elements allocates a fresh temporary array holding exactly the current subarray (one word per element) just before each merge and frees it right after. Each active recursive call (sizes split as floor(size/2) and the rest) uses a {c}-word frame, and the input array itself is not counted. What is the peak number of words in use?", merge_sort_peak(n, c), merge_sort_formula(n, c), "instrumented recursive allocation trace", "level-by-level frames plus largest subarray formula", "A merge temporarily holds a temporary array while only the frames above it are active.", "Compare peak usage at each recursion level: frames so far plus that level's largest merge buffer.", "Take the largest level total."))
    n, c = 45, 7
    out.append(item("space_complexity", 2, f"Recursive quicksort (Lomuto partition, pivot = last element, recursion on both sides, no call is made for fewer than 2 elements) runs on the already sorted array of {n} distinct elements. Each active call uses a {c}-word frame. What is the peak stack space in words?", quicksort_peak(n, c), (n - 1) * c, "instrumented quicksort recursion on the sorted input", "worst-case recursion-depth formula", "On sorted input every partition leaves one empty side and one side one element shorter.", "Find the maximum number of simultaneously active non-trivial calls.", "Multiply the depth by the frame size."))
    n, c = 700, 9
    depth = 1
    size = n
    while size > 1:
        size = -(-size // 2); depth += 1
    out.append(item("space_complexity", 3, f"Merge sort on {n} elements uses one auxiliary array of {n} words allocated once at the start, plus a {c}-word stack frame per active recursive call (splitting into floor(size/2) and the rest). What is the peak number of words in use (the input array is not counted)?", single_buffer_peak(n, c), n + depth * c, "instrumented recursive trace", "auxiliary buffer plus depth times frame size", "The buffer is permanent; the stack grows only along the deepest chain of active calls.", "Find the deepest recursion chain, including the final one-element call.", "Add the buffer and depth times frame words."))
    return out


# 7. SQL DDL ----------------------------------------------------------------------------------------------------------------------------------
def ddl_ops(rnd, n_parent, n_child):
    ops = []
    for k in range(n_parent):
        ops.append(("ip", rnd.randint(1, 7), rnd.choice(["u", "v", "w", "x", None, None])))
    for k in range(n_child):
        ops.append(("ic", rnd.randint(1, 9), rnd.choice([None, 1, 2, 3, 4, 5, 6, 7, 9]), rnd.choice([-1, 0, 2, 5, 8])))
    for k in range(3):
        ops.append(("dp", rnd.randint(1, 7)))
    rnd.shuffle(ops)
    return ops


def ddl_model(ops, mode):
    parent, child = {}, {}
    for op in ops:
        if op[0] == "ip":
            _, pid, code = op
            if pid in parent or (code is not None and code in parent.values()):
                continue
            parent[pid] = code
        elif op[0] == "ic":
            _, cid, pid, qty = op
            if cid in child or qty <= 0 or (pid is not None and pid not in parent):
                continue
            child[cid] = [pid, qty]
        else:
            pid = op[1]
            if pid not in parent:
                continue
            refs = [c for c, (p, _) in child.items() if p == pid]
            if mode == "restrict" and refs:
                continue
            del parent[pid]
            for c in refs:
                if mode == "cascade":
                    del child[c]
                elif mode == "setnull":
                    child[c][0] = None
    return parent, child


def ddl_sqlite(ops, mode):
    con = sqlite3.connect(":memory:")
    con.execute("pragma foreign_keys = on")
    action = {"cascade": "on delete cascade", "setnull": "on delete set null", "restrict": "on delete restrict"}[mode]
    con.execute("create table parent (id integer primary key, code text unique)")
    con.execute(f"create table child (cid integer primary key, pid integer references parent(id) {action}, qty integer check (qty > 0))")
    for op in ops:
        try:
            if op[0] == "ip":
                con.execute("insert into parent values (?, ?)", op[1:])
            elif op[0] == "ic":
                con.execute("insert into child values (?, ?, ?)", op[1:])
            else:
                con.execute("delete from parent where id = ?", (op[1],))
        except sqlite3.IntegrityError:
            pass
    parents = con.execute("select count(*) from parent").fetchone()[0]
    children = con.execute("select count(*) from child").fetchone()[0]
    nulls = con.execute("select count(*) from child where pid is null").fetchone()[0]
    con.close()
    return parents, children, nulls


def sql_ddl():
    rnd = random.Random(2407)
    out = []
    for i, (mode, what) in enumerate([("cascade", "children"), ("setnull", "nulls"), ("restrict", "parents")], 1):
        ops = ddl_ops(rnd, 7, 9)
        p, c = ddl_model(ops, mode)
        a = {"children": len(c), "nulls": sum(1 for v in c.values() if v[0] is None), "parents": len(p)}[what]
        sp, sc, sn = ddl_sqlite(ops, mode)
        b = {"children": sc, "nulls": sn, "parents": sp}[what]
        text = "; ".join(f"INSERT parent({o[1]}, {o[2] if o[2] is not None else 'NULL'})" if o[0] == "ip" else
                         f"INSERT child({o[1]}, {o[2] if o[2] is not None else 'NULL'}, {o[3]})" if o[0] == "ic" else f"DELETE parent {o[1]}" for o in ops)
        asked = {"children": "rows in child", "nulls": "rows in child whose pid is NULL", "parents": "rows in parent"}[what]
        action = {"cascade": "ON DELETE CASCADE", "setnull": "ON DELETE SET NULL", "restrict": "ON DELETE RESTRICT"}[mode]
        out.append(item("sql_ddl", i, f"CREATE TABLE parent(id INTEGER PRIMARY KEY, code TEXT UNIQUE); CREATE TABLE child(cid INTEGER PRIMARY KEY, pid INTEGER REFERENCES parent(id) {action}, qty INTEGER CHECK (qty > 0)). Foreign keys are enforced. The statements run in order, and a statement that violates a constraint fails alone and changes nothing (NULL values never violate UNIQUE or CHECK): {text}. How many {asked} remain at the end?", a, b, "Python model of key, UNIQUE, CHECK and referential actions", "the statements executed in SQLite with enforced foreign keys", "Check each statement against its table's constraints before applying it.", "Track parent and child rows, applying the referential action on each parent delete.", "Count the requested rows after the last statement."))
    return out


# 8. SQL DML -----------------------------------------------------------------------------------------------------------------------------------
STATEMENTS = {
    "u10": ("UPDATE emp SET sal = sal + sal / 10 WHERE dept = 'A'", "update emp set sal = sal + sal / 10 where dept = 'A'"),
    "dbelow": ("DELETE FROM emp WHERE sal < (SELECT AVG(sal) FROM emp e2 WHERE e2.dept = emp.dept)", "delete from emp where sal < (select avg(sal) from emp e2 where e2.dept = emp.dept)"),
    "ins2x": ("INSERT INTO emp SELECT id + 100, dept, sal * 2 FROM emp WHERE sal > 5000", "insert into emp select id + 100, dept, sal * 2 from emp where sal > 5000"),
    "mv3": ("UPDATE emp SET dept = 'B' WHERE id % 3 = 0", "update emp set dept = 'B' where id % 3 = 0"),
    "dec": ("UPDATE emp SET sal = sal - 50 WHERE sal = (SELECT MAX(sal) FROM emp e2 WHERE e2.dept = emp.dept)", "update emp set sal = sal - 50 where sal = (select max(sal) from emp e2 where e2.dept = emp.dept)"),
}


def dml_model(rows, steps):
    rows = [dict(r) for r in rows]
    for s in steps:
        snap = [dict(r) for r in rows]
        if s == "u10":
            for r in rows:
                if r["dept"] == "A":
                    r["sal"] += r["sal"] // 10
        elif s == "dbelow":
            avg = {d: Fraction(sum(r["sal"] for r in snap if r["dept"] == d), sum(1 for r in snap if r["dept"] == d)) for d in {r["dept"] for r in snap}}
            rows = [r for r in rows if not r["sal"] < avg[r["dept"]]]
        elif s == "ins2x":
            rows += [{"id": r["id"] + 100, "dept": r["dept"], "sal": r["sal"] * 2} for r in snap if r["sal"] > 5000]
        elif s == "mv3":
            for r in rows:
                if r["id"] % 3 == 0:
                    r["dept"] = "B"
        else:
            top = {d: max(r["sal"] for r in snap if r["dept"] == d) for d in {r["dept"] for r in snap}}
            for r in rows:
                if r["sal"] == top[r["dept"]]:
                    r["sal"] -= 50
    return sum(r["sal"] for r in rows)


def dml_sqlite(rows, steps):
    con = sqlite3.connect(":memory:")
    con.execute("create table emp (id integer primary key, dept text, sal integer)")
    con.executemany("insert into emp values (?, ?, ?)", [(r["id"], r["dept"], r["sal"]) for r in rows])
    for s in steps:
        con.execute(STATEMENTS[s][1])
    total = con.execute("select sum(sal) from emp").fetchone()[0]
    con.close()
    return total


def sql_dml():
    rnd = random.Random(2408)
    out = []
    plans = [["u10", "dbelow", "mv3", "ins2x"], ["mv3", "dec", "u10", "dbelow"], ["ins2x", "u10", "dec", "dbelow", "mv3"]]
    for i, steps in enumerate(plans, 1):
        rows = [{"id": k, "dept": rnd.choice("AAB"), "sal": rnd.randrange(2000, 9000, 100)} for k in range(1, 10)]
        a, b = dml_model(rows, steps), dml_sqlite(rows, steps)
        listing = "; ".join(f"({k}, '{r['dept']}', {r['sal']})" for k, r in zip(range(1, 10), rows, strict=True))
        script = "; ".join(f"{n}) {STATEMENTS[s][0]}" for n, s in enumerate(steps, 1))
        out.append(item("sql_dml", i, f"Table emp(id INTEGER PRIMARY KEY, dept TEXT, sal INTEGER) holds (id, dept, sal): {listing}. Integer division truncates. Each statement sees the table as it was when that statement began. Run in order: {script}. What is SUM(sal) at the end?", a, b, "Python model of each statement's set-based semantics", "the same script executed in SQLite", "Each statement is evaluated against the table state before that statement runs.", "Apply the statements one by one, recomputing department averages or maxima as the table changes.", "Add the final salary column."))
    return out


def generate(seed=0):
    if seed != 0:
        raise ValueError(f"{FAMILY} is deterministic and accepts seed=0 only")
    return [it for build in (shift_reduce, signed_number_representation, single_cycle_datapath, socket_programming, sort_properties,
                             space_complexity, sql_ddl, sql_dml) for it in build()]


if __name__ == "__main__":
    print(write_items(FAMILY, generate(seed=0)))
