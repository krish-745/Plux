"""Three code-solved, independently re-derived hard checks for each T193 missing CS unit (chunk 23)."""
import math
import random
from collections import deque
from fractions import Fraction
from itertools import permutations

from bank.common import PARTS, write_items

FAMILY = "quick_band_c23"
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


# 1. Runtime environment: peak stack from a call tree ---------------------------------------------------------
SIZES = {"main": (0, 2), "A": (2, 1), "B": (1, 3), "C": (3, 0), "D": (0, 4)}


def frame(name):
    params, local = SIZES[name]
    return 16 + 4 * (params + local)


def gen_tree(rnd, name, depth, budget):
    kids = []
    for _ in range(rnd.randint(0, 3) if depth < 4 else 0):
        if budget[0] <= 0:
            break
        budget[0] -= 1
        kids.append(gen_tree(rnd, rnd.choice("ABCD"), depth + 1, budget))
    return (name, kids)


def tree_text(t):
    return t[0] if not t[1] else f"{t[0]}{{ " + " ".join(tree_text(k) for k in t[1]) + " }"


def peak_events(t):
    stack, peak, cur = [], 0, 0
    events = []

    def walk(node):
        events.append(("call", node[0]))
        for kid in node[1]:
            walk(kid)
        events.append(("ret", node[0]))
    walk(t)
    for kind, name in events:
        if kind == "call":
            stack.append(name); cur += frame(name); peak = max(peak, cur)
        else:
            cur -= frame(stack.pop())
    return peak


def peak_paths(t):
    return frame(t[0]) + max((peak_paths(k) for k in t[1]), default=0)


def runtime_environment():
    rnd = random.Random(2301)
    out = []
    while len(out) < 3:
        tree = gen_tree(rnd, "main", 0, [12])
        a, b = peak_events(tree), peak_paths(tree)
        depth = len(tree_text(tree).split())
        if depth < 9 or a == sum(frame(n) for n in tree_text(tree).replace("{", " ").replace("}", " ").split()):
            continue
        table = ", ".join(f"{k}: {v[0]} params, {v[1]} locals" for k, v in SIZES.items())
        out.append(item("runtime_environment", len(out) + 1, f"Each activation record occupies 16 bytes of linkage (return address, dynamic link, static link, saved frame pointer) plus 4 bytes per parameter and 4 bytes per local variable. Procedures: {table}. Execution (braces list the calls a procedure makes, in order, before it returns): {tree_text(tree)}. Frames are freed on return. What is the peak stack size in bytes during the run?", a, b, "call and return event simulation of the stack", "maximum root-to-leaf frame-size sum in the call tree", "Frames pile up along one chain of active calls; returned calls no longer count.", "Find the deepest-in-bytes chain of active calls, not the total of all frames.", "Add the frame sizes along each call path and take the largest."))
    return out


# 2. Scheduling criteria -----------------------------------------------------------------------------------------
def tick_sim(procs, policy, q):
    n = len(procs)
    rem = [b for _, b in procs]
    finish, first = [None] * n, [None] * n
    t, running, left, queue = 0, None, 0, deque()
    while any(f is None for f in finish):
        if policy == "rr":
            for i, (a, _) in enumerate(procs):
                if a == t:
                    queue.append(i)
            if running is not None and left == 0:
                queue.append(running); running = None
            if running is None and queue:
                running = queue.popleft(); left = q
        else:
            ready = [i for i in range(n) if procs[i][0] <= t and finish[i] is None]
            if policy == "srtf" and ready:
                running = min(ready, key=lambda i: (rem[i], i))
            elif policy == "sjf" and running is None and ready:
                running = min(ready, key=lambda i: (procs[i][1], i))
        if running is not None:
            if first[running] is None:
                first[running] = t
            rem[running] -= 1; left -= 1
            if rem[running] == 0:
                finish[running] = t + 1; running = None
        t += 1
    return finish, first


def event_sim(procs, policy, q):
    n = len(procs)
    rem = [b for _, b in procs]
    finish, first = [None] * n, [None] * n
    t, queue, arrived = 0, deque(), set()

    def admit():
        for i in sorted(range(n), key=lambda i: (procs[i][0], i)):
            if procs[i][0] <= t and i not in arrived:
                arrived.add(i)
                if policy == "rr":
                    queue.append(i)
    while any(f is None for f in finish):
        admit()
        if policy == "rr":
            if not queue:
                t = min(procs[i][0] for i in range(n) if i not in arrived)
                continue
            cur = queue.popleft()
            span = min(rem[cur], q)
        else:
            ready = [i for i in arrived if finish[i] is None]
            if not ready:
                t = min(procs[i][0] for i in range(n) if i not in arrived)
                continue
            if policy == "srtf":
                cur = min(ready, key=lambda i: (rem[i], i))
                later = [procs[i][0] for i in range(n) if procs[i][0] > t]
                span = min(rem[cur], (min(later) - t) if later else rem[cur])
            else:
                cur = min(ready, key=lambda i: (procs[i][1], i))
                span = rem[cur]
        if first[cur] is None:
            first[cur] = t
        t += span
        rem[cur] -= span
        admit()
        if rem[cur] == 0:
            finish[cur] = t
        elif policy == "rr":
            queue.append(cur)
    return finish, first


def metric(procs, finish, first, kind):
    n = len(procs)
    if kind == "waiting":
        return Fraction(sum(f - a - b for f, (a, b) in zip(finish, procs, strict=True)), n)
    if kind == "turnaround":
        return Fraction(sum(f - a for f, (a, _) in zip(finish, procs, strict=True)), n)
    return Fraction(sum(s - a for s, (a, _) in zip(first, procs, strict=True)), n)


def scheduling_criteria():
    cases = [("srtf", None, "waiting", [(0, 8), (1, 4), (2, 9), (3, 5), (6, 2), (7, 3)]),
             ("sjf", None, "turnaround", [(0, 7), (2, 4), (4, 1), (5, 4), (6, 6), (9, 2), (10, 3)]),
             ("rr", 3, "response", [(0, 7), (1, 5), (2, 3), (4, 6), (5, 2), (9, 4)])]
    names = {"srtf": "preemptive shortest-remaining-time-first (ties go to the earlier-listed process; re-decided at every arrival)",
             "sjf": "non-preemptive shortest-job-first (ties go to the earlier-listed process)",
             "rr": "round robin with quantum 3 (new arrivals join the queue before a process whose quantum just expired is re-queued)"}
    out = []
    for i, (policy, q, kind, procs) in enumerate(cases, 1):
        a = rounded(metric(procs, *tick_sim(procs, policy, q), kind), 2)
        b = rounded(metric(procs, *event_sim(procs, policy, q), kind), 2)
        out.append(item("scheduling_criteria", i, f"Processes (arrival, burst) in listed order: {procs}. Schedule them with {names[policy]}. What is the average {kind} time, rounded to 2 decimal places?", a, b, "tick-by-tick schedule simulation", "event-driven schedule simulation from decision points", "Waiting time = turnaround - burst; response time = first dispatch - arrival.", "Build the Gantt chart, record completion and first-start times, then average the requested criterion.", "Divide the total by the number of processes.", tol=0.005))
    return out


# 3. Segmentation ------------------------------------------------------------------------------------------------------
def segmentation():
    rnd = random.Random(2303)
    out = []
    for i, (sb, ob) in enumerate([(2, 8), (3, 7), (2, 9)], 1):
        nseg = 2 ** sb
        table, base = {}, 1000
        for s in range(nseg):
            limit = rnd.randint(40, 2 ** ob - 20)
            table[s] = (base, limit)
            base += limit + rnd.randint(10, 500)
        addrs = [(rnd.randrange(nseg) << ob) | rnd.randrange(2 ** ob) for _ in range(9)]
        total = 0
        for addr in addrs:
            seg, off = addr >> ob, addr & (2 ** ob - 1)
            if off < table[seg][1]:
                total += table[seg][0] + off
        lookup = {(s << ob) | o: b + o for s, (b, lim) in table.items() for o in range(lim)}
        b_total = sum(lookup[a] for a in addrs if a in lookup)
        shown = ", ".join(f"S{s}: base {b}, limit {lim}" for s, (b, lim) in table.items())
        out.append(item("segmentation", i, f"A logical address has a {sb}-bit segment number followed by a {ob}-bit offset. Segment table: {shown}. An access is valid when offset < limit. For logical addresses {addrs} (decimal), what is the sum of the physical addresses of the valid accesses? Invalid accesses fault and add nothing.", total, b_total, "bit-field decoding with limit checks", "explicit logical-to-physical map of every valid byte", "Split each address into segment and offset, check the limit, then add the base.", "Faulting accesses contribute nothing to the total.", "Add base + offset for each valid access."))
    return out


# 4. Selection sort -------------------------------------------------------------------------------------------------------
def selection_trace(a, passes):
    a = list(a)
    swaps = updates = 0
    for i in range(min(passes, len(a) - 1)):
        m = i
        for j in range(i + 1, len(a)):
            if a[j] < a[m]:
                m = j
                updates += 1
        if m != i:
            a[i], a[m] = a[m], a[i]
            swaps += 1
    return a, swaps, updates


def selection_sort():
    rnd = random.Random(2304)
    out = []
    data = [rnd.sample(range(1, 60), 10) for _ in range(3)]
    d1 = data[0]
    a, _, _ = selection_trace(d1, 4)
    # Independent: after k passes the head holds the k smallest (swap displacements follow the swap rule).
    b_arr = list(d1)
    for i in range(4):
        m = min(range(i, len(b_arr)), key=lambda j: (b_arr[j], j))
        b_arr[i], b_arr[m] = b_arr[m], b_arr[i]
    out.append(item("selection_sort", 1, f"Selection sort (find the minimum of the unsorted suffix, then swap it into the next position) is run on {d1}. After exactly 4 passes, number positions from 1. What is the sum over positions of position x value?", sum(i * v for i, v in enumerate(a, 1)), sum(i * v for i, v in enumerate(b_arr, 1)), "in-place selection sort trace", "argmin-by-key functional simulation", "Each pass swaps the minimum of the suffix into place, which also moves the displaced element.", "Track the whole array, not just the sorted prefix.", "Weight each value by its 1-based position after pass 4."))
    d2 = data[1]
    _, swaps, _ = selection_trace(d2, 99)
    perm = sorted(range(len(d2)), key=lambda i: d2[i])
    # Independent: simulate with position bookkeeping in a dict value -> index.
    pos, arr, cnt = {v: i for i, v in enumerate(d2)}, list(d2), 0
    for i, target in enumerate(sorted(d2)):
        if arr[i] != target:
            j = pos[target]
            arr[i], arr[j] = arr[j], arr[i]
            pos[arr[i]], pos[arr[j]] = i, j
            cnt += 1
    out.append(item("selection_sort", 2, f"Selection sort swaps the found minimum into place only when it is at a different index. On the distinct values {d2}, how many swaps are performed in total?", swaps, cnt, "instrumented selection sort", "value-to-position bookkeeping simulation", "The sort must place each sorted value in turn, and a swap happens only when the target value is not already there.", "Walk the sorted order and count mismatches against the current array.", "Count only the passes whose minimum is not already at position i."))
    d3 = data[2]
    _, _, updates = selection_trace(d3, 99)
    records = 0
    for i in range(len(d3) - 1):
        arr = selection_trace(d3, i)[0]
        window = arr[i:]
        records += sum(1 for k, v in enumerate(window) if k > 0 and v < min(window[:k]))
    out.append(item("selection_sort", 3, f"In selection sort, the index of the current minimum is updated each time the inner loop finds a strictly smaller element than the current minimum. How many such updates occur in all passes when sorting {d3}?", updates, records, "instrumented inner-loop update count", "count strict prefix minima in each pass's suffix", "In each pass an update corresponds to a new strict minimum while scanning the suffix from its second element.", "Rebuild the array state before each pass and count record lows after the first element.", "Sum the record-low counts over all passes."))
    return out


# 5. Semigroups and monoids ----------------------------------------------------------------------------------------------------
def compose(f, g):
    return tuple(f[g[x]] for x in range(len(f)))


def generated_bfs(gens):
    seen, queue = set(gens), deque(gens)
    while queue:
        s = queue.popleft()
        for g in gens:
            t = compose(g, s)
            if t not in seen:
                seen.add(t); queue.append(t)
    return len(seen)


def generated_closure(gens):
    elems = set(gens)
    while True:
        new = {compose(f, g) for f in elems for g in elems} - elems
        if not new:
            return len(elems)
        elems |= new


def distinct_primes(n):
    count, p = 0, 2
    while n > 1:
        if n % p == 0:
            count += 1
            while n % p == 0:
                n //= p
        p += 1
    return count


def semigroups_monoids():
    out = []
    n = 2520
    a = sum(1 for x in range(n) if x * x % n == x)
    out.append(item("semigroups_monoids", 1, f"In the commutative monoid (Z_{n}, multiplication mod {n}), how many elements e satisfy e*e = e?", a, 2 ** distinct_primes(n), "brute-force idempotent test of every element", "Chinese remainder theorem count of 0/1 choices per prime power", "An idempotent is 0 or 1 modulo each prime-power factor independently.", "Factor the modulus and count choices per factor.", "Multiply the number of choices over the distinct prime powers."))
    m = 60
    a = sum(1 for x in range(m) for y in range(m) if x * y % m == 0)
    out.append(item("semigroups_monoids", 2, f"In the monoid (Z_{m}, multiplication mod {m}), how many ordered pairs (x, y) satisfy x*y = 0?", a, sum(math.gcd(x, m) for x in range(m)), "brute-force test of every ordered pair", "sum over x of the number of y that are multiples of m/gcd(x,m)", "For fixed x, y must be a multiple of m / gcd(x, m).", "Count solutions y for each x, then sum.", "The number of valid y for x is gcd(x, m)."))
    gens = [(1, 2, 3, 0, 4), (0, 0, 2, 3, 4)]
    out.append(item("semigroups_monoids", 3, f"Consider functions on {{0,1,2,3,4}} written as the tuple (f(0),f(1),f(2),f(3),f(4)), composed as (f∘g)(x) = f(g(x)). How many functions are in the subsemigroup generated by f = {gens[0]} and g = {gens[1]} (all finite products, no identity added unless generated)?", generated_bfs(gens), generated_closure(gens), "breadth-first multiplication by generators", "iterating all pairwise products to closure", "A generated subsemigroup contains every finite product of the generators.", "Multiply known elements by generators until nothing new appears, or close under all pairs.", "Count the distinct tuples."))
    return out


# 6. Separate chaining ------------------------------------------------------------------------------------------------------------
def chain_sim(m, mult, add, keys, searches, head):
    table = [[] for _ in range(m)]
    for k in keys:
        b = (mult * k + add) % m
        if head:
            table[b].insert(0, k)
        else:
            table[b].append(k)
    total = 0
    for s in searches:
        chain = table[(mult * s + add) % m]
        total += chain.index(s) + 1 if s in chain else len(chain)
    return total


def chain_formula(m, mult, add, keys, searches, head):
    bucket = lambda k: (mult * k + add) % m
    total = 0
    for s in searches:
        same = [k for k in keys if bucket(k) == bucket(s)]
        if s in keys:
            idx = same.index(s)
            total += (len(same) - idx) if head else idx + 1
        else:
            total += len(same)
    return total


def separate_chaining():
    rnd = random.Random(2306)
    out = []
    for i, (m, mult, add, head) in enumerate([(7, 3, 2, True), (9, 4, 1, False), (8, 5, 3, True)], 1):
        keys = rnd.sample(range(10, 100), 13)
        searches = rnd.sample(keys, 5) + rnd.sample([k for k in range(10, 100) if k not in keys], 4)
        rnd.shuffle(searches)
        a, b = chain_sim(m, mult, add, keys, searches, head), chain_formula(m, mult, add, keys, searches, head)
        where = "at the head of its chain" if head else "at the tail of its chain"
        out.append(item("separate_chaining", i, f"A hash table with {m} buckets uses separate chaining and h(k) = ({mult}k + {add}) mod {m}. Insert {keys} in order, each new key {where}. Then search for {searches} in order (no insertions). Each comparison of the search key with a stored key counts once; an unsuccessful search compares with every key in its chain. What is the total number of key comparisons?", a, b, "bucket-list simulation with real chains", "chain-position and bucket-population formulas", "Chain order depends on whether insertion is at the head or tail.", "For each searched key, find its bucket, chain order and whether it is present.", "A present key costs its 1-based chain position; an absent key costs the chain length."))
    return out


# 7. Sequential circuits (flip-flop networks) ---------------------------------------------------------------------------------
def b2i(x):
    return int(bool(x))


CIRCUITS = [
    ("JK", "J0 = NOT Q2, K0 = 1; J1 = Q0, K1 = Q0; J2 = Q0 AND Q1, K2 = Q2", lambda q: ((not q[2], 1), (q[0], q[0]), (q[0] and q[1], q[2])), "Q2 AND NOT Q1", lambda q: q[2] and not q[1], 3, 50),
    ("D", "D0 = NOT (Q2 XOR Q1); D1 = Q0; D2 = Q1 AND NOT Q0 OR Q2 AND Q0", lambda q: (not (q[2] ^ q[1]), q[0], (q[1] and not q[0]) or (q[2] and q[0])), "Q1 XOR Q2", lambda q: q[1] ^ q[2], 3, 62),
    ("T", "T0 = NOT Q3; T1 = Q0; T2 = Q0 AND Q1; T3 = Q2 AND Q0 AND Q1 AND NOT Q3 OR Q3", lambda q: (not q[3], q[0], q[0] and q[1], (q[2] and q[0] and q[1] and not q[3]) or q[3]), "Q3 XOR Q1", lambda q: q[3] ^ q[1], 4, 70),
]


def ff_step(kind, spec, q):
    ins = spec(q)
    nxt = []
    for bit, inp in zip(q, ins, strict=True):
        if kind == "JK":
            j, k = inp
            nxt.append(int((j and not bit) or (not k and bit)))
        elif kind == "D":
            nxt.append(int(bool(inp)))
        else:
            nxt.append(int(bit ^ bool(inp)))
    return tuple(nxt)


def sequential_intro_ee():
    out = []
    for i, (kind, text, spec, zt, z, width, clocks) in enumerate(CIRCUITS, 1):
        state, a = (0,) * width, 0
        trace = []
        for _ in range(clocks):
            state = ff_step(kind, spec, state)
            trace.append(state)
            a += bool(z(state))
        # Independent: cycle decomposition of the state graph.
        succ = lambda s: ff_step(kind, spec, s)
        order, seen, s = [], {}, (0,) * width
        while s not in seen:
            seen[s] = len(order); order.append(s); s = succ(s)
        mu = seen[s]
        cyc = order[mu:]
        # state after clock c (c>=1) is order[c] while c < len(order), else periodic.
        def state_at(c):
            return order[c] if c < len(order) else cyc[(c - mu) % len(cyc)]
        b = sum(bool(z(state_at(c))) for c in range(1, clocks + 1))
        ffnames = {"JK": "JK flip-flops (Q+ = J·Q' + K'·Q)", "D": "D flip-flops", "T": "T flip-flops (toggle when T = 1)"}[kind]
        out.append(item("sequential_intro_ee", i, f"A synchronous circuit of {width} {ffnames} Q0..Q{width-1} has inputs {text}. All flip-flops are clocked together from the all-zero state. After each of {clocks} clock pulses, the output Z = {zt} is sampled (the state after pulse 1 is the first sample). For how many of the {clocks} samples is Z = 1?", a, b, "clock-by-clock flip-flop simulation", "rho (tail and cycle) decomposition of the state graph", "On each clock every flip-flop updates from the old state simultaneously.", "Find the successor state function, then follow it from 0 for the required pulses.", "Count samples where the output expression is true."))
    return out


# 8. Serializability -----------------------------------------------------------------------------------------------------------------
def make_schedule(rnd):
    txns = {t: [(t, rnd.choice("RW"), rnd.choice("xyz")) for _ in range(3)] for t in range(1, 5)}
    cursors = {t: 0 for t in txns}
    sched = []
    while any(cursors[t] < 3 for t in txns):
        t = rnd.choice([t for t in txns if cursors[t] < 3])
        sched.append(txns[t][cursors[t]]); cursors[t] += 1
    return sched


def conflicts(sched):
    return {(i, j) for i in range(len(sched)) for j in range(i + 1, len(sched))
            if sched[i][0] != sched[j][0] and sched[i][2] == sched[j][2] and "W" in (sched[i][1], sched[j][1])}


def serial_orders_graph(sched):
    n = 4
    edges = {(sched[i][0] - 1, sched[j][0] - 1) for i, j in conflicts(sched)}
    ways = {0: 1}
    for mask in range(1 << n):
        if mask in ways:
            for v in range(n):
                if not mask >> v & 1 and all((u, v) not in edges or mask >> u & 1 for u in range(n)):
                    ways[mask | 1 << v] = ways.get(mask | 1 << v, 0) + ways[mask]
    return ways.get((1 << n) - 1, 0)


def serial_orders_brute(sched):
    count = 0
    ids = {op: k for k, op in enumerate(sched)}
    for order in permutations(range(1, 5)):
        serial = [op for t in order for op in sched if op[0] == t]
        serial_pos = {}
        for k, op in enumerate(serial):
            serial_pos.setdefault(op, []).append(k)
        used = {}
        pos_of = []
        for op in sched:
            idx = used.get(op, 0)
            used[op] = idx + 1
            pos_of.append(serial_pos[op][idx])
        if all(pos_of[i] < pos_of[j] for i, j in conflicts(sched)):
            count += 1
    return count


def serializability():
    rnd = random.Random(2308)
    out = []
    while len(out) < 3:
        sched = make_schedule(rnd)
        a = serial_orders_graph(sched)
        if not 2 <= a <= 6 or len(conflicts(sched)) < 6:
            continue
        b = serial_orders_brute(sched)
        text = " ".join(f"{op[1]}{op[0]}({op[2]})" for op in sched)
        out.append(item("serializability", len(out) + 1, f"Schedule S over data items x, y, z: {text}. Two operations conflict when they belong to different transactions, access the same item and at least one is a write. How many serial orders of T1..T4 are conflict-equivalent to S?", a, b, "precedence-graph topological-order counting", "brute-force comparison of conflicting-pair order against all 24 serial schedules", "A serial order is equivalent exactly when it respects every precedence edge.", "Build edges Ti to Tj for each conflicting pair where Ti's operation comes first.", "Count the linear orders of the transactions consistent with the graph."))
    return out


def generate(seed=0):
    if seed != 0:
        raise ValueError(f"{FAMILY} is deterministic and accepts seed=0 only")
    return [it for build in (runtime_environment, scheduling_criteria, segmentation, selection_sort, semigroups_monoids,
                             separate_chaining, sequential_intro_ee, serializability) for it in build()]


if __name__ == "__main__":
    print(write_items(FAMILY, generate(seed=0)))
