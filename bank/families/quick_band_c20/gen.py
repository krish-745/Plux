"""Three code-solved, independently re-derived hard checks for each T193 missing CS unit (chunk 20)."""
import random
from collections import Counter, deque
from fractions import Fraction
from itertools import groupby, product

from bank.common import PARTS, write_items

FAMILY = "quick_band_c20"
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


# 1. Process creation: copy-on-write frames -------------------------------------------------
def cow_tables(pages, events):
    pt, refs, nxt = {"P": list(range(pages))}, Counter(range(pages)), pages
    for ev in events:
        if ev[0] == "fork":
            pt[ev[2]] = list(pt[ev[1]])
            for f in pt[ev[2]]:
                refs[f] += 1
        else:
            _, proc, page = ev
            frame = pt[proc][page]
            if refs[frame] > 1:
                refs[frame] -= 1
                pt[proc][page] = nxt
                refs[nxt] = 1
                nxt += 1
    return sum(1 for r in refs.values() if r > 0)


def cow_groups(pages, events):
    groups = [[{"P"}] for _ in range(pages)]
    for ev in events:
        if ev[0] == "fork":
            for page in range(pages):
                next(g for g in groups[page] if ev[1] in g).add(ev[2])
        else:
            _, proc, page = ev
            group = next(g for g in groups[page] if proc in g)
            if len(group) > 1:
                group.remove(proc)
                groups[page].append({proc})
    return sum(len(g) for g in groups)


def process_creation():
    cases = [(6, [("fork", "P", "C1"), ("write", "C1", 0), ("write", "C1", 0), ("fork", "P", "C2"), ("write", "P", 0), ("write", "C2", 3), ("write", "P", 3)]),
             (8, [("fork", "P", "A"), ("fork", "A", "B"), ("write", "B", 1), ("write", "A", 1), ("write", "A", 2), ("fork", "B", "C"), ("write", "C", 1), ("write", "P", 2), ("write", "P", 5), ("write", "B", 5)]),
             (10, [("fork", "P", "X"), ("fork", "P", "Y"), ("fork", "X", "Z"), ("write", "X", 0), ("write", "Y", 0), ("write", "Z", 0), ("write", "P", 0), ("write", "Z", 7), ("write", "Y", 7), ("write", "X", 7), ("write", "P", 9)])]
    out = []
    for i, (pages, events) in enumerate(cases, 1):
        a, b = cow_tables(pages, events), cow_groups(pages, events)
        text = "; ".join(f"{e[1]} forks {e[2]}" if e[0] == "fork" else f"{e[1]} writes page {e[2]}" for e in events)
        out.append(item("process_creation", i, f"Process P starts with {pages} private pages (0..{pages-1}), each in its own physical frame. fork() uses copy-on-write: parent and child share frames read-only, and the first write by a process to a shared page gives that process a new private frame. Events in order: {text}. A process that writes a page it already holds privately uses no new frame. After all events (nothing exits), how many physical frames are in use?", a, b, "page tables with frame reference counts", "per-page sharing-group partitions", "A write copies only when the frame is still shared by more than one process.", "Replay the events, tracking which processes still share each page's frame.", "Count frames as the total number of private-or-shared page groups."))
    return out


# 2. Programmed I/O ---------------------------------------------------------------------------
def programmed_io():
    cases = [(800, 400000, 16, 600, 3, 0.1, 2500), (1000, 960000, 32, 900, 4, 0.2, 3000), (500, 250000, 8, 400, 2, 0.15, 1200)]
    out = []
    for i, (mhz, rate, buf, poll, per_byte, active, isr) in enumerate(cases, 1):
        clock, active = mhz * 10 ** 6, Fraction(active).limit_denominator(100)
        # Polling: poll at the buffer-fill rate always, move every byte.
        poll_frac = (Fraction(rate, buf) * poll + rate * per_byte) / clock
        int_frac = (active * Fraction(rate, buf) * isr + active * rate * per_byte) / clock
        a = rounded(100 * (poll_frac - int_frac), 2)
        # Independent: total cycles consumed in one second, from event counts.
        polls = rate // buf
        busy_poll = polls * poll + rate * per_byte
        irqs = active * polls
        busy_int = irqs * isr + active * rate * per_byte
        b = rounded(Fraction(busy_poll - busy_int) * 100 / clock, 2)
        out.append(item("programmed_io", i, f"A {mhz} MHz CPU serves a device that produces {rate} bytes/s into a {buf}-byte buffer. Programmed I/O polls once per buffer fill (even when the device is idle), each poll costs {poll} cycles, and the CPU copies every byte it moves at {per_byte} cycles/byte. In an interrupt-driven design the device is active only {float(active):.0%} of the time, one interrupt (cost {isr} cycles) serves each buffer fill while active, and the same per-byte copy cost applies to the bytes moved. How many percentage points of CPU time does the interrupt-driven design save per second, rounded to 2 decimal places?", a, b, "CPU fractions as exact rational formulas", "cycle accounting per second from event counts", "Compute busy cycles per second for both designs, then divide by the clock.", "Polling costs are paid whether or not the device is active; interrupt costs scale with the active fraction.", "Subtract the two CPU percentages.", tol=0.005))
    return out


# 3. Pumping lemma (CFL) ----------------------------------------------------------------------
def member_runs(lang, s):
    runs = [(k, len(list(g))) for k, g in groupby(s)]
    letters = [k for k, _ in runs]
    if letters != sorted(letters) or len(set(letters)) != len(letters):
        return False
    c = dict(runs)
    na, nb, nc = c.get("a", 0), c.get("b", 0), c.get("c", 0)
    if lang == "ab_or_bc":
        return na == nb or nb == nc
    if lang == "anbmcn":
        return nb >= 1 and na == nc
    if lang == "anbncn":
        return na == nb == nc
    raise ValueError(lang)


def member_counts(lang, s):
    if s != "".join(sorted(s)):
        return False
    cnt = Counter(s)
    tests = {"ab_or_bc": lambda: cnt["a"] == cnt["b"] or cnt["b"] == cnt["c"],
             "anbmcn": lambda: cnt["b"] >= 1 and cnt["a"] == cnt["c"],
             "anbncn": lambda: cnt["a"] == cnt["b"] == cnt["c"]}
    return tests[lang]()


def pump_count_solver(lang, w, p):
    total, n = 0, len(w)
    for i in range(n + 1):
        for j in range(i, n + 1):
            for k in range(j, n + 1):
                for l in range(k, n + 1):
                    u, v, x, y, z = w[:i], w[i:j], w[j:k], w[k:l], w[l:]
                    if len(v + y) >= 1 and len(v + x + y) <= p and all(member_runs(lang, u + v * e + x + y * e + z) for e in range(4)):
                        total += 1
    return total


def pump_count_check(lang, w, p):
    total, n = 0, len(w)
    for start in range(n + 1):
        for lv in range(p + 1):
            for lx in range(p + 1 - lv):
                for ly in range(p + 1 - lv - lx):
                    if lv + ly == 0 or start + lv + lx + ly > n:
                        continue
                    v, x, y = w[start:start + lv], w[start + lv:start + lv + lx], w[start + lv + lx:start + lv + lx + ly]
                    rest = w[start + lv + lx + ly:]
                    pumped = [w[:start] + v * e + x + y * e + rest for e in (0, 1, 2, 3)]
                    total += all(member_counts(lang, s) for s in pumped)
    return total


def pumping_cfl():
    cases = [("ab_or_bc", "aabbcc", 4, "{a^i b^j c^k : i = j or j = k}"), ("ab_or_bc", "aaabbbccc", 5, "{a^i b^j c^k : i = j or j = k}"),
             ("anbmcn", "aabcc", 4, "{a^n b^m c^n : n >= 0, m >= 1}")]
    out = []
    for i, (lang, w, p, text) in enumerate(cases, 1):
        assert member_runs(lang, w)
        a, b = pump_count_solver(lang, w, p), pump_count_check(lang, w, p)
        out.append(item("pumping_lemma_cfl", i, f"L = {text} over {{a,b,c}}. For w = {w} in L, count the decompositions w = u v x y z (positions matter, so equal strings at different places are different decompositions) with |v x y| <= {p}, |v y| >= 1, such that u v^e x y^e z is in L for every e in 0,1,2,3.", a, b, "four-cut enumeration with run-length membership", "start-and-length enumeration with sorted-letter count membership", f"Test every admissible decomposition of {w} against all four pump counts.", "Pumping succeeds only when the pumped pieces keep the language's counting condition for every e.", "Enumerate the cut positions, test the four pumped strings, and count the decompositions that pass all of them."))
    return out


# 4. Pumping lemma (regular) ------------------------------------------------------------------


def make_dfa(name):
    if name == "a_mod3":
        return {(q, c): (q + (c == "a")) % 3 for q in range(3) for c in "ab"}, {0}, "number of a's is divisible by 3", 3
    if name == "ab_parity":
        # state = (parity of length, last letter was a); accept even length ending in b.
        table, states = {}, [(par, la) for par in (0, 1) for la in (0, 1)]
        idx = {s: i for i, s in enumerate(states)}
        for s in states:
            for c in "ab":
                table[(idx[s], c)] = idx[((s[0] + 1) % 2, int(c == "a"))]
        return table, {idx[(0, 0)]}, "has even length and ends with b", 4
    if name == "b_mod2_a_mod2":
        table = {}
        for qa in (0, 1):
            for qb in (0, 1):
                table[(2 * qa + qb, "a")] = 2 * ((qa + 1) % 2) + qb
                table[(2 * qa + qb, "b")] = 2 * qa + (qb + 1) % 2
        return table, {0, 3}, "has an even number of a's and an even number of b's, or an odd number of both", 4
    raise ValueError(name)


def run_dfa(table, s, q=0):
    for c in s:
        q = table[(q, c)]
    return q


def pump_regular_solver(table, accept, w, p):
    count = 0
    for i in range(len(w) + 1):
        for j in range(i + 1, min(p, len(w)) + 1):
            x, y, z = w[:i], w[i:j], w[j:]
            if i + (j - i) <= p and all(run_dfa(table, x + y * e + z) in accept for e in range(8)):
                count += 1
    return count


def pump_regular_check(table, accept, w, p):
    count = 0
    for i in range(len(w) + 1):
        for j in range(i + 1, min(p, len(w)) + 1):
            q = run_dfa(table, w[:i])
            orbit, cur = [], q
            for _ in range(len(set(table.values())) + 1):
                orbit.append(cur)
                cur = run_dfa(table, w[i:j], cur)
            if all(run_dfa(table, w[j:], s) in accept for s in orbit):
                count += 1
    return count


def pumping_regular():
    cases = [("a_mod3", "babaabbb"), ("ab_parity", "abbaabab"), ("b_mod2_a_mod2", "aabbabab")]
    out = []
    for i, (name, w) in enumerate(cases, 1):
        table, accept, text, p = make_dfa(name)
        assert run_dfa(table, w) in accept, (name, w)
        a, b = pump_regular_solver(table, accept, w, p), pump_regular_check(table, accept, w, p)
        out.append(item("pumping_lemma_regular", i, f"A DFA over {{a,b}} with {p} states accepts the language of strings that {text}. Take w = {w} (which is in the language) and pumping length {p}. How many decompositions w = x y z with |x y| <= {p} and |y| >= 1 satisfy x y^e z in the language for every e >= 0? Decompositions are counted by positions.", a, b, "direct DFA runs for pump counts 0 through 7", "DFA state orbit under y followed by acceptance of z", f"Check each admissible (x,y,z) against the DFA for all pump counts.", "A pump count e takes the DFA through the orbit of states generated by repeating y.", "Use the DFA, not intuition: test every admissible split against all pump counts."))
    return out


# 5. Quantifiers ----------------------------------------------------------------------------
def relations(n):
    for bits in range(1 << (n * n)):
        yield [[bits >> (i * n + j) & 1 for j in range(n)] for i in range(n)]


def quantifiers():
    out = []
    n = 4
    D = range(n)
    a1 = sum(1 for R in relations(n) if all(any(R[x][y] for y in D) for x in D) and all(not R[x][x] for x in D))
    b1 = (2 ** (n - 1) - 1) ** n
    out.append(item("quantifiers", 1, f"On the domain {{1,...,{n}}}, how many binary relations R satisfy (for all x)(exists y) R(x,y) and (for all x) not R(x,x)?", a1, b1, "enumeration of all 65,536 relations with quantifier evaluation", "row-wise counting of non-empty off-diagonal rows", "Each x needs some y, and y = x is forbidden.", "Count choices row by row.", "Each row has n-1 usable positions and must not be empty."))
    a2 = sum(1 for R in relations(n) if all(R[x][y] == R[y][x] for x in D for y in D) and any(all(R[x][y] for y in D) for x in D))
    total = n * (n + 1) // 2
    b2 = 0
    from itertools import combinations
    for size in range(1, n + 1):
        for S in combinations(D, size):
            forced = total - (n - size) * (n - size + 1) // 2
            b2 += (-1) ** (size + 1) * 2 ** (total - forced)
    out.append(item("quantifiers", 2, f"On the domain {{1,...,{n}}}, how many symmetric relations R satisfy (exists x)(for all y) R(x,y)? Pairs (x,x) are allowed.", a2, b2, "enumeration of relations filtered by symmetry and quantifier evaluation", "inclusion-exclusion over the set of universal elements", "A symmetric relation is determined by its unordered pairs, loops included.", "A witness x forces every pair containing x; several witnesses overlap.", "Use inclusion-exclusion over non-empty sets of witnesses."))
    a3 = sum(1 for R in relations(n)
             if all(sum(R[x]) == 1 for x in D) and all(sum(R[x][y] for x in D) == 1 for y in D)
             and all(not (R[x][y] and R[y][x]) for x in D for y in D if True))
    # symmetric pairs R(x,y) and R(y,x) with x=y are also excluded, so no fixed points or 2-cycles.
    b3 = 6  # permutations of n=4 that are single 4-cycles: (4-1)!
    out.append(item("quantifiers", 3, f"On the domain {{1,...,{n}}}, how many binary relations R satisfy: (for all x)(exactly one y) R(x,y); (for all y)(exactly one x) R(x,y); and (for all x)(for all y) not (R(x,y) and R(y,x))?", a3, b3, "enumeration with explicit quantifier checks", "cycle-structure counting of permutations", "The first two conditions say R is a permutation.", "The last condition forbids fixed points and 2-cycles in that permutation.", "On four elements the only remaining cycle type is one 4-cycle."))
    return out


# 6. Queue operations ------------------------------------------------------------------------
def queue_array(size, ops):
    slots, front, rear, rejected = [None] * size, 0, 0, 0
    for op in ops:
        if op[0] == "E":
            if (rear + 1) % size == front:
                rejected += 1
            else:
                slots[rear] = op[1]
                rear = (rear + 1) % size
        elif front == rear:
            rejected += 1
        else:
            front = (front + 1) % size
    return 100 * rejected + 10 * front + rear


def queue_deque(size, ops):
    q, taken, put, rejected = deque(), 0, 0, 0
    for op in ops:
        if op[0] == "E":
            if len(q) == size - 1:
                rejected += 1
            else:
                q.append(op[1]); put += 1
        elif not q:
            rejected += 1
        else:
            q.popleft(); taken += 1
    return 100 * rejected + 10 * (taken % size) + put % size


def queue_operations():
    rnd = random.Random(2006)
    out = []
    for i, (size, length) in enumerate([(5, 16), (6, 20), (7, 24)], 1):
        ops = [("E", rnd.randint(1, 9)) if rnd.random() < (0.62 if i != 2 else 0.5) else ("D",) for _ in range(length)]
        a, b = queue_array(size, ops), queue_deque(size, ops)
        text = " ".join(f"E{o[1]}" if o[0] == "E" else "D" for o in ops)
        out.append(item("queue_operations", i, f"A circular array queue has {size} slots and starts empty with front = rear = 0. It uses the convention that one slot is kept unused, so the queue is full when (rear+1) mod {size} = front and empty when front = rear. Enqueue Ex stores x at rear then advances rear; D advances front. An enqueue on a full queue or dequeue on an empty queue is rejected and changes nothing. Operations in order: {text}. Report 100 x (number of rejected operations) + 10 x (final front) + (final rear).", a, b, "index-based circular array simulation", "logical deque with operation counters taken modulo the array size", "Front and rear only move on accepted operations.", "Count rejections as you replay, and note that pointers equal counts modulo the array size.", "Combine rejections, front and rear using the stated weights."))
    return out


# 7. Radix sort -------------------------------------------------------------------------------
def radix_pass_counting(a, base, digit):
    key = lambda v: v // base ** digit % base
    count = [0] * (base + 1)
    for v in a:
        count[key(v) + 1] += 1
    for d in range(base):
        count[d + 1] += count[d]
    out = [0] * len(a)
    for v in a:
        out[count[key(v)]] = v
        count[key(v)] += 1
    return out


def radix_pass_stable(a, base, digit):
    return sorted(a, key=lambda v: v // base ** digit % base)


def radix_sort():
    rnd = random.Random(2007)
    out = []
    for i, (base, top, passes, n) in enumerate([(10, 1000, 2, 11), (8, 512, 2, 12), (4, 256, 3, 12)], 1):
        data = rnd.sample(range(top // 5, top), n)
        x, y = list(data), list(data)
        for d in range(passes):
            x, y = radix_pass_counting(x, base, d), radix_pass_stable(y, base, d)
        a, b = sum(i2 * v for i2, v in enumerate(x, 1)), sum(i2 * v for i2, v in enumerate(y, 1))
        shown = [v if base == 10 else v for v in data]
        out.append(item("radix_sort", i, f"LSD radix sort uses base {base} with a stable counting sort on each digit, least-significant digit first. Starting array (decimal values): {shown}. Digits are the base-{base} digits of each value. After the first {passes} passes, number positions from 1. What is the sum over positions of position x value?", a, b, "stable counting sort with cumulative counts", "stable keyed sort per digit", "Each pass is stable, so equal digits keep their previous relative order.", "Convert to base-" + str(base) + " digits only as needed to extract each pass's key.", "Apply the passes in order, then weight by 1-based position."))
    return out


# 8. RAM/ROM types ---------------------------------------------------------------------------
def ram_rom_types():
    cases = [(2 ** 20, 32, 10, 8, 4, 64), (2 ** 22, 16, 11, 9, 8, 64), (3 * 2 ** 20, 24, 10, 10, 8, 32)]
    out = []
    for i, (words, width, rbits, cbits, chip_w, ms) in enumerate(cases, 1):
        rows, cols = 2 ** rbits, 2 ** cbits
        depth_chips = -(-words // (rows * cols))
        width_chips = -(-width // chip_w)
        chips = depth_chips * width_chips
        refresh_per_s = Fraction(chips * rows * 1000, ms)
        a = int(refresh_per_s)
        # Independent: capacity in bits, rounded up, then per-chip row refreshes over one second.
        total_bits = words * width
        chip_bits = rows * cols * chip_w
        # all chips are fully used in the chosen shapes only when depth and width tile exactly
        b_chips = -(-total_bits // chip_bits)
        b = int(Fraction(b_chips * rows * 1000, ms))
        if b_chips != chips:
            raise ValueError("tiling inexact")
        out.append(item("ram_rom_types", i, f"A DRAM memory has {words} words of {width} bits. Each chip has {rows} rows x {cols} columns of {chip_w}-bit cells (so it stores {rows*cols} words of {chip_w} bits), and chips are arranged to give the required width and depth with no partial chips. Each chip must refresh every row once every {ms} ms (one row per refresh operation). How many row-refresh operations does the whole memory perform per second across all chips?", a, b, "chip grid by depth and width", "total bit capacity divided by per-chip bits", f"The memory needs {chips} chips; each performs rows / {ms} ms refreshes.", "Count chips by depth and by width, or by total bits.", "Multiply the chip count by rows and by 1000/refresh-interval-in-ms."))
    return out


def generate(seed=0):
    if seed != 0:
        raise ValueError(f"{FAMILY} is deterministic and accepts seed=0 only")
    return [it for build in (process_creation, programmed_io, pumping_cfl, pumping_regular, quantifiers, queue_operations, radix_sort, ram_rom_types) for it in build()]


if __name__ == "__main__":
    print(write_items(FAMILY, generate(seed=0)))
