"""Three code-solved, independently re-derived hard checks for each T193 missing CS unit (chunk 26)."""
import math
import random
from fractions import Fraction
from functools import lru_cache
from itertools import product

from bank.common import PARTS, write_items

FAMILY = "quick_band_c26"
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


# 1. System calls and dual mode ----------------------------------------------------------------------------------
def syscalls_dual_mode():
    out = []
    # (1) read/write copy loop with an explicit buffer.
    for i, (size, buf, switch, base, per_byte) in enumerate([(100_000, 4096, 300, 500, 2), (250_000, 8192, 250, 400, 1)], 1):
        total, remaining, calls = 0, size, 0

        def sys(nbytes):
            return 2 * switch + base + nbytes * per_byte
        total += 2 * sys(0)                      # open input and output
        while True:
            n = min(buf, remaining)
            total += sys(n); calls += 1           # read
            if n == 0:
                break
            total += sys(n); calls += 1           # write
            remaining -= n
        total += 2 * sys(0)                      # close both
        full, rest = divmod(size, buf)
        blocks = full + (1 if rest else 0)
        count = 4 + 2 * blocks + 1
        b = 2 * switch * count + base * count + 2 * size * per_byte
        a = rounded(Fraction(total, 1000), 2) if total % 10 else f"{total / 1000:.2f}"
        bb = f"{b / 1000:.2f}"
        out.append(item("system_calls_dual_mode", i, f"A copy program opens an input file and an output file, then runs: while ((n = read(in, buf, {buf})) > 0) write(out, buf, n); then closes both files. The input has {size} bytes. Every system call costs {switch} cycles to enter kernel mode, {switch} cycles to return to user mode, {base} cycles of fixed kernel work, and {per_byte} cycles per byte transferred; open and close transfer no bytes. User-mode computation is free. At 1 GHz, how many microseconds do all system calls take (to 2 decimal places)?", a, bb, "loop simulation that charges each system call", "closed-form syscall count and byte totals", "Count every read, including the final one that returns 0.", "Count the calls first (open, close, reads, writes), then add per-call and per-byte costs.", "Convert cycles to microseconds at 1 GHz.", tol=0.005))
    # (3) mode switches over a run.
    syscalls, faults, runtime_ms, tick = 1840, 63, 1000, 4
    sim, t = 0, 0
    events = [("sys", k) for k in range(syscalls)] + [("pf", k) for k in range(faults)] + [("tick", k) for k in range(runtime_ms // tick)]
    for kind, _ in events:
        sim += 2
    out.append(item("system_calls_dual_mode", 3, f"During a {runtime_ms} ms run a process makes {syscalls} system calls and takes {faults} page faults, and a timer interrupt fires every {tick} ms. Each trap or interrupt entered from user mode causes one switch into kernel mode and one back to user mode. How many user/kernel mode switches occur?", sim, 2 * syscalls + 2 * faults + 2 * (runtime_ms // tick), "event-by-event switch counting", "closed-form count of each event type", "Each event costs two mode switches.", "Count syscalls, faults and timer interrupts separately.", "Add them and double."))
    return out


# 2. TCP congestion control ----------------------------------------------------------------------------------------
def reno_loop(events, rounds, ssth0):
    cwnd, ssth, sent = 1, ssth0, 0
    for r in range(1, rounds + 1):
        sent += cwnd
        if r in events:
            ssth = max(cwnd // 2, 2)
            cwnd = 1 if events[r] == "T" else ssth
        elif cwnd < ssth:
            cwnd = min(cwnd * 2, ssth)
        else:
            cwnd += 1
    return sent


def reno_piecewise(events, rounds, ssth0):
    def f(c0, s, i):
        if c0 >= s:
            return c0 + i
        n_ss = math.ceil(math.log2(s / c0))
        while c0 * 2 ** n_ss < s:
            n_ss += 1
        return min(c0 * 2 ** i, s) + max(0, i - n_ss)
    sent, c0, s, start = 0, 1, ssth0, 1
    for r in range(1, rounds + 1):
        cw = f(c0, s, r - start)
        sent += cw
        if r in events:
            s = max(cw // 2, 2)
            c0 = 1 if events[r] == "T" else s
            start = r + 1
    return sent


def tcp_congestion_control():
    cases = [({7: "T", 14: "D"}, 20, 16), ({6: "D", 11: "D", 17: "T"}, 24, 16), ({9: "T", 15: "T", 21: "D"}, 26, 20)]
    out = []
    for i, (events, rounds, s0) in enumerate(cases, 1):
        a, b = reno_loop(events, rounds, s0), reno_piecewise(events, rounds, s0)
        ev = ", ".join(f"round {r}: {'timeout' if k == 'T' else 'three duplicate ACKs'}" for r, k in sorted(events.items()))
        out.append(item("tcp_congestion_control", i, f"A TCP Reno sender starts at cwnd = 1 MSS with ssthresh = {s0} MSS. In each RTT round it sends cwnd segments; at the end of a round without loss, cwnd doubles in slow start (but never exceeds ssthresh) or grows by 1 MSS once cwnd >= ssthresh. Loss events at the end of a round: {ev}. A timeout sets ssthresh = max(cwnd/2, 2) (integer division) and cwnd = 1; three duplicate ACKs set ssthresh = max(cwnd/2, 2) and cwnd = ssthresh. Rounds are numbered from 1 and the loss round's segments are still sent at that round's cwnd. How many segments are sent in rounds 1 to {rounds}?", a, b, "round-by-round Reno state loop", "closed-form cwnd per phase between loss events", "Between losses cwnd follows a doubling phase then a linear phase.", "Track cwnd and ssthresh across each loss event.", "Add the cwnd value of every round."))
    return out


# 3. TCP flow control ------------------------------------------------------------------------------------------------------
def flow_rounds_buffer(B, R, MSS, F):
    buf, sent, rounds = 0, 0, 0
    while sent < F:
        window = (B - buf) // MSS * MSS
        s = min(F - sent, window)
        buf += s; sent += s
        buf -= min(R, buf)
        rounds += 1
    return rounds


def flow_rounds_seq(B, R, MSS, F):
    last_sent = last_read = 0
    rounds = 0
    while last_sent < F:
        rwnd = B - (last_sent - last_read)
        send = min(F - last_sent, rwnd - rwnd % MSS)
        last_sent += send
        last_read = min(last_sent, last_read + R)
        rounds += 1
    return rounds


def window_shift_a(rate_bps, rtt_ms):
    bdp = Fraction(rate_bps) * Fraction(rtt_ms, 1000) / 8
    shift = 0
    while 65535 * 2 ** shift < bdp:
        shift += 1
    return shift


def window_shift_b(rate_bps, rtt_ms):
    bdp = rate_bps * rtt_ms / 8000
    return max(0, math.ceil(math.log2(bdp / 65535)))


def tcp_flow_control():
    out = []
    a = flow_rounds_buffer(8000, 3000, 1000, 60000)
    out.append(item("tcp_flow_control", 1, "A receiver has an 8000-byte buffer and its application reads 3000 bytes at the end of every RTT round. In each round the sender transmits whole 1000-byte segments that fit within the window advertised from the previous round's free buffer space (the first round's window is 8000 bytes, and zero-window rounds still take an RTT). The sender has 60000 bytes to send. In how many RTT rounds is everything transmitted? Within a round: the segments arrive, then the application reads.", a, flow_rounds_seq(8000, 3000, 1000, 60000), "buffer-occupancy simulation", "cumulative sent and read byte counters", "The window is free buffer space, not the whole buffer.", "Track free space after each round's application read.", "Count rounds until all bytes are sent."))
    for i, (rate, rtt) in enumerate([(1_000_000_000, 85), (10_000_000_000, 40)], 2):
        s = window_shift_a(rate, rtt)
        cap = Fraction(65535 * 2 ** (s - 1) * 8, 1) / Fraction(rtt, 1000)
        a = rounded(min(cap, Fraction(rate)) / 10 ** 6, 2)
        s2 = window_shift_b(rate, rtt)
        b = rounded(min(Fraction(65535 * 2 ** (s2 - 1) * 8) / Fraction(rtt, 1000), Fraction(rate)) / 10 ** 6, 2)
        out.append(item("tcp_flow_control", i, f"A path has a {rate // 10**6} Mbit/s bottleneck and a {rtt} ms round-trip time. The TCP window field is 16 bits (maximum 65535 bytes), and the window scale option multiplies it by 2^s. Let s be the smallest shift that lets the window reach the bandwidth-delay product. If the receiver instead used shift s-1, what is the maximum throughput in Mbit/s (window divided by RTT, capped at the link rate), rounded to 2 decimal places?", a, b, "smallest shift by search with exact fractions", "log2 formula and throughput recomputation", "The bandwidth-delay product is rate x RTT in bytes.", "Find the minimum shift, then use one less.", "Throughput = window bytes x 8 / RTT.", tol=0.005))
    return out


# 4. Thread synchronization ----------------------------------------------------------------------------------------------------
def sync_dfs(threads, kind, cap):
    @lru_cache(None)
    def go(pcs, held):
        if all(pc == len(t) for pc, t in zip(pcs, threads, strict=True)):
            return 1
        total = 0
        for k, t in enumerate(threads):
            if pcs[k] == len(t):
                continue
            st = t[pcs[k]]
            nh = held
            if st == "L":
                if held >= cap:
                    continue
                nh += 1
            elif st == "U":
                nh -= 1
            total += go(pcs[:k] + (pcs[k] + 1,) + pcs[k + 1:], nh)
        return total
    return go(tuple(0 for _ in threads), 0)


def sync_brute(threads, cap):
    labels = [k for k, t in enumerate(threads) for _ in t]
    count = 0
    for order in set_permutations(labels):
        pcs, held, ok = [0] * len(threads), 0, True
        for k in order:
            st = threads[k][pcs[k]]
            pcs[k] += 1
            if st == "L":
                if held >= cap:
                    ok = False; break
                held += 1
            elif st == "U":
                held -= 1
        count += ok
    return count


def set_permutations(labels):
    counts = {x: labels.count(x) for x in set(labels)}
    n = len(labels)
    seq = []

    def go():
        if len(seq) == n:
            yield tuple(seq)
            return
        for x in sorted(counts):
            if counts[x]:
                counts[x] -= 1; seq.append(x)
                yield from go()
                seq.pop(); counts[x] += 1
    yield from go()


def thread_synchronization():
    out = []
    cases = [([("a", "L", "b", "U", "c"), ("d", "e", "L", "f", "U")], 1, "mutex"),
             ([("L", "a", "U", "b"), ("L", "c", "U", "d"), ("L", "e", "U", "f")], 1, "mutex"),
             ([("L", "a", "b", "U"), ("L", "c", "d", "U"), ("L", "e", "f", "U")], 2, "semaphore")]
    for i, (threads, cap, kind) in enumerate(cases, 1):
        threads = [tuple("L" if s == "L" else "U" if s == "U" else s for s in t) for t in threads]
        a, b = sync_dfs(tuple(threads), kind, cap), sync_brute(threads, cap)
        desc = " | ".join(f"T{k + 1}: " + "; ".join({"L": "lock" if kind == "mutex" else "wait(sem)", "U": "unlock" if kind == "mutex" else "signal(sem)"}.get(s, s) for s in t) for k, t in enumerate(threads))
        what = "a mutex" if kind == "mutex" else "a counting semaphore initialised to 2"
        out.append(item("thread_synchronization", i, f"Threads share {what}: {desc}. Statements a, b, c, ... are ordinary actions. A thread that cannot acquire the lock or semaphore does not run until it can. Counting each complete execution as the sequence of executed statements, how many distinct complete executions (interleavings) exist?", a, b, "depth-first search over scheduler choices with blocking", "enumeration of all statement interleavings filtered by lock validity", "A blocked thread contributes no step until the lock is released.", "Count interleavings where no thread acquires the lock while the maximum number of holders is reached.", "Search schedule prefixes, or filter all interleavings."))
    return out


# 5. TM enumerators ------------------------------------------------------------------------------------------------------------------
def enum_index_sim(pred, w):
    n = 0
    for length in range(len(w) + 1):
        for t in product("ab", repeat=length):
            s = "".join(t)
            if pred(s):
                n += 1
                if s == w:
                    return n
    return None


def enum_index_count(count_completions, w):
    total = 0
    for length in range(len(w)):
        total += count_completions("", length)
    rank = 0
    for i, ch in enumerate(w):
        if ch == "b":
            rank += count_completions(w[:i] + "a", len(w) - i - 1)
    return total + rank + 1


def tm_enumerators():
    out = []
    bal = lambda s: s.count("a") == s.count("b")

    def bal_c(prefix, extra, n=None):
        d = prefix.count("a") - prefix.count("b")
        need = -d
        if (extra + need) % 2 or abs(need) > extra:
            return 0
        return math.comb(extra, (extra + need) // 2)
    w = "abbaabbbaaba"
    out.append(item("tm_enumerators", 1, f"An enumerator prints, in shortlex order (shorter strings first, then alphabetical with a < b), every string over {{a,b}} with equally many a's and b's, starting with the empty string. What is the 1-based position of {w} in the output?", enum_index_sim(bal, w), enum_index_count(bal_c, w), "shortlex generation filtered by the language", "counting strings by length and lexicographic prefix", "Count all shorter members first, then members of the same length that come before the string.", "Each 'b' in the string could instead have been 'a' at that position; count completions that stay in the language.", "Sum shorter-length counts and prefix-rank counts."))
    even_a = lambda s: s.count("a") % 2 == 0

    def even_c(prefix, extra, n=None):
        need = prefix.count("a") % 2
        return 2 ** (extra - 1) if extra else (1 if need == 0 else 0)
    w = "babaabbaabab"
    out.append(item("tm_enumerators", 2, f"An enumerator prints, in shortlex order (a < b), every string over {{a,b}} with an even number of a's, starting with the empty string. What is the 1-based position of {w}?", enum_index_sim(even_a, w), enum_index_count(even_c, w), "shortlex generation filtered by the language", "counting strings by length and lexicographic prefix", "Count shorter members first, then same-length members smaller than the string.", "At each b, count strings that put a there instead and still end with an even number of a's.", "Use 2^(remaining-1) for each prefix with remaining positions."))
    two = lambda s: s.count("a") == 2 * s.count("b")

    def two_c(prefix, extra, n=None):
        a, b = prefix.count("a"), prefix.count("b")
        total_len = len(prefix) + extra
        if total_len % 3:
            return 0
        k = total_len // 3
        need_b = k - b
        need_a = 2 * k - a
        if need_b < 0 or need_a < 0 or need_a + need_b != extra:
            return 0
        return math.comb(extra, need_b)

    def two_total(prefix, length):
        return two_c("", length)
    w = "aabaabbaaaba"
    out.append(item("tm_enumerators", 3, f"An enumerator prints, in shortlex order (a < b), every string over {{a,b}} that has exactly twice as many a's as b's, starting with the empty string. What is the 1-based position of {w}?", enum_index_sim(two, w), enum_index_count(lambda p, e: two_c(p, e), w), "shortlex generation filtered by the language", "counting strings by length and lexicographic prefix", "Only lengths divisible by 3 contain members.", "Count members of shorter lengths, then members with the same length that come earlier lexicographically.", "Use binomial counts of completions for each prefix."))
    return out


# 6. TM variants ---------------------------------------------------------------------------------------------------------------------------
def increment_steps_sim(w, count):
    total = 0
    for x in range(count):
        tape = [int(ch) for ch in format(x, f"0{w}b")]
        head, state, steps = 0, "q0", 0
        while state != "halt":
            steps += 1
            sym = tape[head] if 0 <= head < len(tape) else None
            if state == "q0":
                if sym is None:
                    state, head = "q1", head - 1
                else:
                    head += 1
            else:
                if sym == 1:
                    tape[head] = 0; head -= 1
                else:
                    tape[head] = 1; state = "halt"
        total += steps
    return total


def tm_variants():
    out = []
    w, count = 7, 100
    formula = count * (w + 2) + sum(count // 2 ** k for k in range(1, w + 1))
    out.append(item("tm_variants", 1, f"A single-tape Turing machine increments a {w}-bit binary counter, most significant bit first on a blank-bordered tape. It starts on the leftmost bit in state q0: on a bit it moves right; on the blank after the last bit it moves left into q1; in q1 a 1 becomes 0 and it moves left, while a 0 becomes 1 and it halts. Each transition is one step. The counter is incremented from 0 repeatedly (each run starts with the head on the leftmost bit). What is the total number of steps for the {count} increments from value 0 up to value {count - 1} before each increment?", increment_steps_sim(w, count), formula, "step-by-step Turing machine simulation", "closed-form scan cost plus trailing-ones count", "Each run scans right across all bits, then flips the trailing 1s and one 0.", "Cost per run = bits + 2 + trailing ones of the value.", "Sum trailing ones over the values with floor(N/2^k) counts."))
    nums, target = [3, 5, 6, 7, 9, 11, 12, 14, 15, 18], 40
    brute = sum(1 for bits in product((0, 1), repeat=len(nums)) if sum(n for n, b in zip(nums, bits, strict=True) if b) == target)
    dp = {0: 1}
    for n in nums:
        nxt = dict(dp)
        for s, c in dp.items():
            nxt[s + n] = nxt.get(s + n, 0) + c
        dp = nxt
    out.append(item("tm_variants", 2, f"A nondeterministic Turing machine decides subset sum by guessing, for each of the numbers {nums} in order, whether to include it (so it has one computation branch per choice sequence), and then accepts a branch exactly when the chosen numbers sum to {target}. How many accepting computation branches does it have?", brute, dp.get(target, 0), "enumeration of all computation branches", "dynamic programming over reachable sums", "Each branch is one include/exclude choice per number.", "Count the subsets that sum to the target.", "Count subset-sum ways with a DP over partial sums."))
    n, c = 12, 3
    total, layout = 0, n + 1
    for step in range(1, n + 1):          # copy phase: tape 2 grows by one cell per step
        total += c * layout; layout += 1
    for step in range(n):                 # compare phase: layouts stay the same
        total += c * layout
    out.append(item("tm_variants", 3, f"A two-tape Turing machine copies its {n}-symbol input from tape 1 to tape 2 (one new cell on tape 2 per step) and then runs {n} more steps comparing the tapes without changing their lengths. A single-tape machine simulates it by keeping tape 1, a # separator, and tape 2 on one tape, initially {n} + 1 cells long. To simulate one step it sweeps the whole current contents once from left to right and once back, at a total cost of {c} x (current layout length) for the step. What is the total simulation cost?", total, c * ((n + 1) * n + n * (n - 1) // 2 + n * (2 * n + 1)), "step-by-step simulation cost accounting", "closed-form sums over copy and compare phases", "The layout grows by one cell per copy step, so each step is more expensive than the last.", "Sum the cost over copy steps and compare steps separately.", "Copy-phase layouts run from n + 1 up; compare-phase layouts are 2n + 1."))
    return out


# 7. Translation schemes ---------------------------------------------------------------------------------------------------------------
def binary_fraction_attr(s):
    whole, frac = s.split(".")

    def L(bits):
        val, length = 0, 0
        for ch in bits:
            val, length = 2 * val + int(ch), length + 1
        return val, length
    v1, _ = L(whole)
    v2, l2 = L(frac)
    value = Fraction(v1) + Fraction(v2, 2 ** l2)
    return int(value * 2 ** l2)


def expr_inherited(s):
    toks = [t for t in s.replace("(", " ( ").replace(")", " ) ").replace("+", " + ").replace("-", " - ").replace("*", " * ").split()]
    pos = [0]

    def E():
        t = T()
        return Ep(t)

    def Ep(inh):
        if pos[0] < len(toks) and toks[pos[0]] in "+-":
            op = toks[pos[0]]; pos[0] += 1
            t = T()
            return Ep(inh + t if op == "+" else inh - t)
        return inh

    def T():
        f = F()
        return Tp(f)

    def Tp(inh):
        if pos[0] < len(toks) and toks[pos[0]] == "*":
            pos[0] += 1
            f = F()
            return Tp(inh * f)
        return inh

    def F():
        t = toks[pos[0]]; pos[0] += 1
        if t == "(":
            v = E(); pos[0] += 1
            return v
        return int(t)
    return E()


def weighted_depth_attr(s):
    toks = s.replace("(", " ( ").replace(")", " ) ").split()
    pos = [0]

    def lst(depth):
        pos[0] += 1
        total = 0
        while toks[pos[0]] != ")":
            if toks[pos[0]] == "(":
                total += lst(depth + 1)
            else:
                total += int(toks[pos[0]]) * depth; pos[0] += 1
        pos[0] += 1
        return total
    return lst(1)


def weighted_depth_scan(s):
    depth, total = 0, 0
    for tok in s.replace("(", " ( ").replace(")", " ) ").split():
        if tok == "(":
            depth += 1
        elif tok == ")":
            depth -= 1
        else:
            total += int(tok) * depth
    return total


def translation_schemes():
    out = []
    s = "11010.01101"
    f = len(s.split(".")[1])
    out.append(item("translation_schemes", 1, f"Attribute grammar: N → L1 . L2 with N.val = L1.val + L2.val / 2^(L2.len); L → L1 B with L.val = 2*L1.val + B.val and L.len = L1.len + 1; L → B with L.val = B.val and L.len = 1; B → 0 | 1 with B.val the bit. Evaluate N.val for {s}. Report N.val x 2^{f} (an integer).", binary_fraction_attr(s), int(s.replace(".", ""), 2), "synthesized val and len attribute evaluation", "reading the digits as one integer", "The fractional part's value is its integer value divided by 2 to its length.", "Compute L1.val and L2.val and L2.len, then combine them.", f"Multiply the final value by 2^{f}."))
    exprs = ["7+3*(4-2)*5-6*2+9", "(8-3)*(2+4)-7*(5-1)+10*3", "2*(3+4*(5-2))-(6+7)*2+11"]
    for i, e in enumerate(exprs[1:], 2):
        out.append(item("translation_schemes", i, f"A left-recursion-free translation scheme is E → T {{E'.inh = T.val}} E' {{E.val = E'.syn}}; E' → + T {{E'1.inh = E'.inh + T.val}} E'1 {{E'.syn = E'1.syn}} | - T {{E'1.inh = E'.inh - T.val}} E'1 | ε {{E'.syn = E'.inh}}; T → F {{T'.inh = F.val}} T' {{T.val = T'.syn}}; T' → * F {{T'1.inh = T'.inh * F.val}} T'1 {{T'.syn = T'1.syn}} | ε {{T'.syn = T'.inh}}; F → ( E ) | integer. What is E.val for {e}?", expr_inherited(e), eval(e), "recursive-descent evaluation with inherited and synthesized attributes", "direct arithmetic evaluation", "Inherited attributes carry the left operand's partial result into the tail.", "Parse with the LL(1) grammar and evaluate each tail with its inherited value.", "Apply the scheme step by step; the answer is the expression's value."))
    lists = "(3 (4 (1 2) 5) 6 (2 (7)) (8 (1 (3)) 2))"
    out.append(item("translation_schemes", 3, f"A nested list L → ( items ) has integers and nested lists as items. Its translation scheme passes an inherited depth (the outermost list has depth 1; items of a list of depth d have depth d unless they are lists, which have depth d + 1) and each integer contributes value x depth. What is the total translated value for {lists}?", weighted_depth_attr(lists), weighted_depth_scan(lists), "recursive evaluation with inherited depth", "single-pass bracket depth counter", "Depth increases at each opening bracket and decreases at each closing bracket.", "Multiply each integer by the number of unclosed brackets before it.", "Add all weighted integers."))
    return out[:3] if False else [out[0], out[1], out[3]]


# 8. Trees properties ----------------------------------------------------------------------------------------------------------------------------
def complete_mary_leaves(m, n):
    children = {}
    for v in range(1, n):
        children.setdefault((v - 1) // m, []).append(v)
    return sum(1 for v in range(n) if v not in children)


def shapes_count(n, hmax):
    @lru_cache(None)
    def shapes(size, h):
        if size == 0:
            return 1
        if h == 0:
            return 0
        return sum(shapes(left, h - 1) * shapes(size - 1 - left, h - 1) for left in range(size))
    return shapes(n, hmax)


def shapes_enumerate(n, hmax):
    def gen(size):
        if size == 0:
            yield (None, 0)
            return
        for left in range(size):
            for l in gen(left):
                for r in gen(size - 1 - left):
                    yield ((l, r), 1 + max(l[1], r[1]))
    return sum(1 for _, h in gen(n) if h <= hmax)


def bst_depth_sum(keys):
    depth = {}
    root = keys[0]
    left, right = {}, {}
    for k in keys:
        if k == root:
            depth[k] = 0
            continue
        cur, d = root, 0
        while True:
            d += 1
            nxt = left if k < cur else right
            if cur in nxt:
                cur = nxt[cur]
            else:
                nxt[cur] = k; depth[k] = d
                break
    return sum(depth.values())


def bst_depth_ancestors(keys):
    order = {k: i for i, k in enumerate(keys)}
    srt = sorted(keys)
    idx = {k: i for i, k in enumerate(srt)}
    total = 0
    for k in keys:
        for j in keys:
            if j == k:
                continue
            lo, hi = sorted((idx[j], idx[k]))
            if order[j] == min(order[x] for x in srt[lo:hi + 1]):
                total += 1
    return total


def trees_properties():
    rnd = random.Random(2608)
    out = []
    m, n = 4, 143
    leaves_formula = n - math.ceil((n - 1) / m)
    out.append(item("trees_properties", 1, f"A complete {m}-ary tree (all levels full except possibly the last, which is filled from the left) has {n} nodes. How many of its nodes are leaves?", complete_mary_leaves(m, n), leaves_formula, "explicit level-order construction and leaf count", "internal-node count ceil((n-1)/m) formula", "Every node except the root has one parent; internal nodes are the parents of nodes 1..n-1.", "Index nodes level by level; node v has parent floor((v-1)/m).", "Leaves = n minus the number of distinct parents."))
    n, h = 9, 4
    out.append(item("trees_properties", 2, f"How many distinct binary tree shapes (unlabelled, with left and right children distinguished) have {n} nodes and height at most {h}? A single node has height 1.", shapes_enumerate(n, h), shapes_count(n, h), "explicit enumeration of all tree shapes with height measurement", "recurrence over (nodes, height bound)", "Split the nodes between left and right subtrees; both must respect the smaller height bound.", "Count shapes by root split, with the empty tree as one shape.", "Use a table indexed by node count and height bound."))
    keys = rnd.sample(range(1, 100), 14)
    out.append(item("trees_properties", 3, f"Insert the keys {keys} in this order into an initially empty binary search tree (smaller keys left). The root has depth 0. What is the sum of the depths of all nodes (the internal path length)?", bst_depth_sum(keys), bst_depth_ancestors(keys), "explicit BST insertion and depth accumulation", "ancestor test by minimum insertion time over each key interval", "A node's depth equals its number of ancestors.", "Key j is an ancestor of key k exactly when j was inserted before every key between them in sorted order.", "Add the ancestor counts over all keys."))
    return out


def generate(seed=0):
    if seed != 0:
        raise ValueError(f"{FAMILY} is deterministic and accepts seed=0 only")
    return [it for build in (system_calls, tcp_congestion_control, tcp_flow_control, thread_synchronization, tm_enumerators,
                             tm_variants, translation_schemes, trees_properties) for it in build()]


def system_calls():
    return syscalls_dual_mode()


if __name__ == "__main__":
    print(write_items(FAMILY, generate(seed=0)))
