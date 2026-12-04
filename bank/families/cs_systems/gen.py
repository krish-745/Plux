"""Operating systems and networks, numeric (T047): paging, pipelining, file allocation, IP, multiple access.
Shares the harness in cs_automata. Every key is computed two ways; a draw where they disagree is dropped:
  paging                    page-replacement faults: a queue/list simulation  vs  a per-page timestamp or next-use rule;
                            address translation: divmod  vs  shifts and masks
  pipeline_basics           the closed form (k + n - 1 + stalls)  vs  a cycle-by-cycle simulation of every instruction
  file_allocation_methods   blocks by formula  vs  filling blocks byte by byte in a loop
  ip_forwarding_datagram    longest-prefix match with `ipaddress`  vs  integer masks;  fragments by formula  vs  cutting a payload
  mac_protocols             CSMA/CD minimum frame by formula  vs  searching the smallest frame that outlasts the round trip;
                            ALOHA throughput by closed form  vs  the binomial limit with a large population
Difficulty parts are each builder's rule, 1 to 4. Our own wording and numbers (bank/SPEC.md).
"""
import ipaddress
import math
from fractions import Fraction

from bank.families.cs_automata.gen import clamp, count_wrongs, run_family

FAMILY = "cs_systems"


def num_wrongs(c, extra):
    return [(c + 1, "Off by one."), (max(c - 1, 0), "Off by one the other way.")] + extra


# ---------------------------------------------------------------- paging
def faults_queue(refs, frames, policy):
    mem, order, n = [], [], 0
    for i, p in enumerate(refs):
        if p in mem:
            if policy == "LRU":
                order.remove(p)
                order.append(p)
            continue
        n += 1
        if len(mem) == frames:
            if policy == "OPT":
                future = [(refs[i + 1:].index(q) if q in refs[i + 1:] else 10 ** 6, k) for k, q in enumerate(mem)]
                victim = mem[max(future)[1]]
            else:
                victim = order[0]
            mem.remove(victim)
            if victim in order:
                order.remove(victim)
        mem.append(p)
        order.append(p)
    return n


def faults_stamp(refs, frames, policy):
    stamp, n = {}, 0
    for i, p in enumerate(refs):
        if p in stamp:
            if policy == "LRU":
                stamp[p] = i
            continue
        n += 1
        if len(stamp) == frames:
            if policy == "OPT":
                nxt = {q: next((j for j in range(i + 1, len(refs)) if refs[j] == q), len(refs) + 1) for q in stamp}
                victim = max(nxt, key=lambda q: (nxt[q], -list(stamp).index(q)))
            else:
                victim = min(stamp, key=lambda q: stamp[q])  # FIFO: stamp is the load time; LRU: the last use
            del stamp[victim]
        stamp[p] = i
    return n


def build_paging(rng, kind, _):
    if kind == "faults":
        pages = rng.choice([4, 5, 6])
        refs = [rng.randrange(pages) for _ in range(rng.choice([8, 10, 12, 14, 16]))]
        frames = rng.choice([3, 3, 4])
        policy = rng.choice(["FIFO", "LRU", "OPT"])
        a, b = faults_queue(refs, frames, policy), faults_stamp(refs, frames, policy)
        if a != b:
            return None
        others = {p: faults_queue(refs, frames, p) for p in ("FIFO", "LRU", "OPT")}
        wrongs = [(v, f"This is the count for {p}, not {policy}.") for p, v in others.items() if p != policy] + \
                 num_wrongs(a, [(len(set(refs)), "Counts only the distinct pages, ignoring replacement.")])
        parts = {"concepts": 2 + (policy == "OPT"), "length": clamp(len(refs) // 4), "insight": clamp(1 + (policy != "FIFO") + (policy == "OPT")),
                 "calculation": clamp(1 + (frames == 4) + (len(refs) >= 12) + (len(refs) >= 16))}
        how = {"FIFO": "evict the page that has been in memory longest", "LRU": "evict the page whose last use is oldest",
               "OPT": "evict the page whose next use is farthest in the future (or never)"}[policy]
        return dict(step=f"Walk through the string and keep the frames after each reference. A reference to a page already in a frame is a hit. "
                    f"On a miss with all frames full, {how}. Count the misses.",
                    text=f"A process has {frames} page frames, all empty at the start. It references pages in this order: "
                    f"{', '.join(map(str, refs))}. How many page faults occur under {policy} replacement "
                    "(the first use of each page counts as a fault)?", answer=a, parts=parts, wrongs=wrongs,
                    by="queue simulation vs timestamps", solution=f"Walk the string, keep the frames, and replace by {policy}: {a} faults.")
    k = rng.choice([8, 9, 10, 12])
    npages = rng.choice([4, 6, 8])
    table = rng.sample(range(16), npages)
    page = rng.randrange(npages)
    off = rng.randrange(2 ** k)
    addr = page * 2 ** k + off
    a = table[page] * 2 ** k + off
    b = ((table[addr >> k]) << k) | (addr & (2 ** k - 1))
    if a != b:
        return None
    t = ", ".join(f"page {i} → frame {f}" for i, f in enumerate(table))
    wrongs = [(page * 2 ** k + off, "Returns the logical address unchanged."), (table[page] * 2 ** k, "Drops the offset."),
              (table[page] + off, "Adds the frame number instead of shifting it by the page size."), (table[(page + 1) % npages] * 2 ** k + off, "Looks up the next page.")]
    parts = {"concepts": 2, "length": clamp(1 + (npages >= 6) + (npages >= 8)), "insight": clamp(1 + (k >= 10)),
             "calculation": clamp(1 + (addr >= 2 ** 12) + (addr >= 2 ** 13) + (k >= 10))}
    return dict(text=f"Pages are {2 ** k} bytes. The page table maps {t}. What is the physical address (as a decimal number) for "
                f"logical address {addr}?", answer=a, parts=parts, wrongs=wrongs, by="divmod vs shifts and masks",
                solution=f"Page = {addr} div {2 ** k} = {page}, offset {off}. Frame {table[page]} gives {table[page]}·{2 ** k} + {off} = {a}.")


# ---------------------------------------------------------------- pipeline_basics
def pipe_sim(k, n, stalls):
    """Cycle-by-cycle: an instruction enters stage 0 when the previous one has left it; bubbles delay the whole stream."""
    finish, start = [], 0
    for i in range(n):
        t = start + (stalls.get(i, 0))
        finish.append(t + k)
        start = t + 1
    return finish[-1]


def build_pipe(rng, kind, _):
    k, n = rng.choice([3, 4, 5, 5, 6]), rng.choice([5, 8, 10, 12, 20, 50, 100])
    nst = rng.choice([0, 0, 1, 2, 3])
    stalls = {rng.randrange(1, n): 1 for _ in range(nst)} if nst else {}
    s = sum(stalls.values())
    if kind == "cycles":
        a, b = k + n - 1 + s, pipe_sim(k, n, stalls)
        if a != b:
            return None
        wrongs = num_wrongs(a, [(k * n, "Assumes no overlap: every instruction takes all k cycles."), (n + k, "Adds k instead of k - 1 for the fill time."),
                                (k + n - 1, "Ignores the stall cycles.") if s else (n, "Counts one cycle per instruction, forgetting the fill time.")])
        text = f"A {k}-stage pipeline runs {n} instructions, one stage per cycle. " + \
               (f"Hazards add {s} stall cycle{'s' if s != 1 else ''} in total. " if s else "There are no stalls. ") + \
               "How many cycles does it take to finish all of them?"
        parts = {"concepts": 2, "length": clamp(1 + (n >= 10) + bool(s)), "insight": clamp(1 + bool(s) + (s >= 2)), "calculation": clamp(1 + (n >= 50) + (s >= 2))}
        return dict(text=text, answer=a, parts=parts, wrongs=wrongs, by="formula vs cycle simulation",
                    solution=f"The first instruction needs {k} cycles; each later one finishes one cycle after the previous, plus stalls: {k} + {n - 1} + {s} = {a}.")
    stages = [rng.choice([10, 15, 20, 25, 30, 40]) for _ in range(k)]
    latch = rng.choice([0, 2, 5])
    cyc = max(stages) + latch
    a = (k + n - 1 + s) * cyc
    b = pipe_sim(k, n, stalls) * cyc
    if a != b:
        return None
    wrongs = num_wrongs(a, [(n * sum(stages), "Time without a pipeline: every instruction runs through all stages in turn."),
                            ((k + n - 1 + s) * max(stages), "Leaves out the latch delay in the clock cycle."),
                            ((k + n - 1 + s) * (sum(stages) // k + latch), "Uses the average stage time, not the slowest stage.")])
    text = (f"A {k}-stage pipeline has stage delays {', '.join(map(str, stages))} ns and a latch delay of {latch} ns between stages "
            f"(the clock cycle is the slowest stage plus the latch). It runs {n} instructions" +
            (f" with {s} stall cycle{'s' if s != 1 else ''}. " if s else " with no stalls. ") + "What is the total time in ns?")
    parts = {"concepts": 3, "length": clamp(2 + (n >= 10) + bool(s)), "insight": clamp(2 + (latch > 0) + bool(s)), "calculation": clamp(2 + (n >= 50) + (latch > 0))}
    return dict(text=text, answer=a, parts=parts, wrongs=wrongs, by="formula vs cycle simulation",
                solution=f"Clock cycle = {max(stages)} + {latch} = {cyc} ns. Cycles = {k} + {n - 1} + {s} = {k + n - 1 + s}. Time = {a} ns.")


# ---------------------------------------------------------------- file_allocation_methods
def fill_blocks(size, per_block):
    blocks, left = 0, size
    while left > 0:
        blocks += 1
        left -= per_block
    return blocks


def build_alloc(rng, kind, _):
    B = rng.choice([512, 1024, 2048, 4096])
    p = rng.choice([4, 8])
    size = rng.randrange(3 * B, 60 * B)
    if kind == "linked":
        a, b = math.ceil(size / (B - p)), fill_blocks(size, B - p)
        if a != b:
            return None
        wrongs = num_wrongs(a, [(math.ceil(size / B), "Ignores the pointer stored in each block."), (math.ceil(size / (B - p)) * 2, "Doubles the count.")])
        parts = {"concepts": 2, "length": 2, "insight": clamp(1 + (B >= 2048)), "calculation": clamp(1 + (size >= 20 * B) + (size >= 40 * B))}
        return dict(text=f"Blocks are {B} bytes. A linked allocation scheme keeps a {p}-byte pointer to the next block inside every block. "
                    f"How many blocks does a {size}-byte file need?", answer=a, parts=parts, wrongs=wrongs, by="formula vs filling loop",
                    solution=f"Each block holds {B} - {p} = {B - p} data bytes, so ceil({size} / {B - p}) = {a} blocks.")
    per = B // p
    data = fill_blocks(size, B)
    if kind == "indexed":
        idx = fill_blocks(data, per)
        a, b = data + idx, math.ceil(size / B) + math.ceil(math.ceil(size / B) / per)
        if a != b:
            return None
        wrongs = num_wrongs(a, [(data, "Counts only the data blocks."), (data + 1, "Assumes one index block always holds every pointer."),
                                (a + (idx - 1 if idx > 1 else 1), "Counts an extra index block.")])
        parts = {"concepts": 3, "length": clamp(2 + (idx > 1)), "insight": clamp(2 + (idx > 1)), "calculation": clamp(2 + (size >= 30 * B) + (idx > 1))}
        return dict(text=f"Blocks are {B} bytes and a block pointer is {p} bytes. An indexed scheme keeps the file's pointers in index "
                    f"blocks (as many index blocks as needed, each full before the next). How many blocks in total (data plus index) does a "
                    f"{size}-byte file use?", answer=a, parts=parts, wrongs=wrongs, by="formula vs filling loop",
                    solution=f"Data blocks = ceil({size} / {B}) = {data}. One index block holds {per} pointers, so {idx} index blocks. Total {a}.")
    # two-level index: one top block points at second-level blocks that point at data
    big = rng.randrange(per + 5, per * 3) * B
    data = fill_blocks(big, B)
    second = fill_blocks(data, per)
    a = data + second + 1
    b = math.ceil(big / B) + math.ceil(math.ceil(big / B) / per) + 1
    if a != b or second > per:
        return None
    wrongs = num_wrongs(a, [(data + second, "Forgets the top-level index block."), (data + 1, "Uses a single index level."), (data + 2 * second + 1, "Counts second-level blocks twice.")])
    parts = {"concepts": 4, "length": 3, "insight": clamp(3 + (second >= 3)), "calculation": clamp(3 + (big >= 400 * B))}
    return dict(text=f"Blocks are {B} bytes and a block pointer is {p} bytes. A two-level index uses one top block whose pointers point to "
                f"second-level index blocks, which point to data blocks. How many blocks in total (top, second-level and data) does a "
                f"{big}-byte file use?", answer=a, parts=parts, wrongs=wrongs, by="formula vs filling loop",
                solution=f"Data blocks = {data}; a second-level block holds {per} pointers, so {second} of them; plus the top block: {a}.")


# ---------------------------------------------------------------- ip_forwarding_datagram
def lpm_ip(routes, dest):
    d = ipaddress.ip_address(dest)
    hits = [(ipaddress.ip_network(n).prefixlen, i) for n, i in routes if d in ipaddress.ip_network(n)]
    return max(hits)[1], len(hits)


def lpm_int(routes, dest):
    d = int(ipaddress.ip_address(dest))
    best, hits = (-1, None), 0
    for net, iface in routes:
        base, plen = net.split("/")
        plen = int(plen)
        m = (0xFFFFFFFF << (32 - plen)) & 0xFFFFFFFF if plen else 0
        if d & m == int(ipaddress.ip_address(base)) & m:
            hits += 1
            best = max(best, (plen, iface))
    return best[1], hits


def build_ip(rng, kind, _):
    if kind == "route":
        a, b = rng.randrange(1, 223), rng.randrange(256)
        c = rng.randrange(256)
        routes = [(f"{a}.{b}.0.0/16", "eth0"), (f"{a}.{b}.{c}.0/24", "eth1"), (f"{a}.0.0.0/8", "eth2"), ("0.0.0.0/0", "eth3")]
        rng.shuffle(routes)
        dest = rng.choice([f"{a}.{b}.{c}.{rng.randrange(1, 255)}", f"{a}.{b}.{(c + 1) % 256}.{rng.randrange(1, 255)}",
                           f"{a}.{(b + 1) % 256}.{rng.randrange(256)}.{rng.randrange(1, 255)}", f"{(a % 222) + 1 + 1}.{b}.{c}.9"])
        x, y = lpm_ip(routes, dest), lpm_int(routes, dest)
        if x != y:
            return None
        iface, hits = x
        table = "\n".join(f"| {n} | {i} |" for n, i in routes)
        reasons = {"eth0": "The /16 route is not the longest match.", "eth1": "The /24 route does not match this address or is not the longest.",
                   "eth2": "Only the shortest, /8, route matches; a longer one does too.", "eth3": "The default route is used only when nothing else matches."}
        wrongs = [(i, reasons[i]) for i in ("eth0", "eth1", "eth2", "eth3") if i != iface]
        parts = {"concepts": 2, "length": 2, "insight": clamp(1 + (hits >= 2) + (hits >= 3)), "calculation": clamp(1 + (hits >= 2) + (hits >= 4))}
        text = f"A router has this forwarding table:\n\n| destination network | interface |\n| --- | --- |\n{table}\n\nA datagram arrives for {dest}. Which interface does the router use (longest prefix wins)?"
        return dict(text=text, answer=iface, parts=parts, wrongs=wrongs, by="ipaddress vs integer masks", mcq_only=True,
                    solution=f"{hits} route(s) contain {dest}; the longest prefix among them sends it out {iface}.")
    mtu = rng.choice([296, 576, 1000, 1280, 1500])
    total = rng.choice([1500, 2400, 3000, 4000, 5000, 8000]) + rng.randrange(0, 40) * 8
    if total <= mtu:
        return None
    payload, per = total - 20, ((mtu - 20) // 8) * 8
    a = math.ceil(payload / per)
    pieces, left = 0, payload  # second way: cut the payload piece by piece
    while left > 0:
        left -= min(per, left)
        pieces += 1
    if a != pieces:
        return None
    wrongs = num_wrongs(a, [(math.ceil(total / mtu), "Divides the whole datagram by the MTU, ignoring the 20-byte header in every fragment."),
                            (math.ceil(payload / (mtu - 20)), "Does not round the data per fragment down to a multiple of 8.")])
    parts = {"concepts": 3, "length": 3, "insight": clamp(3 + (per != mtu - 20)), "calculation": clamp(2 + (total >= 4000) + (a >= 6))}
    return dict(text=f"An IPv4 datagram of {total} bytes (20-byte header included) crosses a link with MTU {mtu} bytes. Fragment data "
                "lengths must be multiples of 8 (except the last). How many fragments are sent?", answer=a, parts=parts, wrongs=wrongs,
                by="formula vs cutting the payload", solution=f"Data per fragment = floor(({mtu} - 20) / 8)·8 = {per}. Payload {payload} / {per} → {a} fragments.")


# ---------------------------------------------------------------- mac_protocols
def build_mac(rng, kind, _):
    if kind == "frame":
        R = rng.choice([10, 100, 1000])
        segs = [rng.choice([0.5, 1.0, 1.5, 2.0, 2.5]) for _ in range(rng.choice([1, 1, 2, 3]))]
        d = sum(segs)  # km, signal speed 200000 km/s
        a = Fraction(R) * Fraction(str(d)) * 10
        if a.denominator != 1:
            return None
        a = int(a)
        lo, hi = 1, 10 ** 7  # smallest frame whose transmit time reaches the round trip (the test is monotone in bits)
        while lo < hi:
            mid = (lo + hi) // 2
            if Fraction(mid, R * 10 ** 6) >= Fraction(2 * Fraction(str(d)), 200000):
                hi = mid
            else:
                lo = mid + 1
        b = lo
        if a != b:
            return None
        wrongs = num_wrongs(a, [(a // 2, "Uses one-way propagation, not the round trip."), (a * 2, "Doubles the round trip."), (a * 10, "Slips a factor of 10 in the units.")])
        parts = {"concepts": 2 + (len(segs) > 1), "length": clamp(1 + (len(segs) > 1) + (len(segs) >= 3)),
                 "insight": clamp(1 + (len(segs) > 1) + (R >= 100)), "calculation": clamp(1 + (R >= 100) + (len(segs) >= 3) + (R >= 1000))}
        where = f"a cable of {segs[0]} km" if len(segs) == 1 else "cable segments of " + ", ".join(f"{s} km" for s in segs) + " in series"
        return dict(text=f"A CSMA/CD network runs at {R} Mbps over {where}; signals travel at 200,000 km/s and repeaters add no delay. "
                    "What is the smallest frame size, in bits, that lets the sender detect a collision?", answer=a, parts=parts, wrongs=wrongs,
                    by="formula vs smallest frame search", solution=f"Round trip = 2·{d} km / 200000 km/s. The frame must last that long: {R} Mbps × round trip = {a} bits.")
    G = rng.choice([0.1, 0.2, 0.25, 0.3, 0.4, 0.5, 0.6, 0.75, 1.0])
    pure = rng.choice([True, False])
    k = 2 if pure else 1
    a = round(G * math.exp(-k * G), 3)
    N = 10 ** 6
    b = round(G * (1 - G / N) ** (k * N), 3)
    if abs(a - b) > 1e-9:
        return None
    other = round(G * math.exp(-(1 if pure else 2) * G), 3)
    wrongs = [(other, "Uses the formula of the other ALOHA variant."), (round(G * math.exp(-G * k) * 2, 3), "Doubles the result."), (round(math.exp(-k * G), 3), "Forgets to multiply by G."), (round(G, 3), "Assumes no collisions.")]
    parts = {"concepts": 3, "length": 2, "insight": clamp(2 + (not pure)), "calculation": clamp(3 + (G >= 0.5))}
    return dict(text=f"In {'pure' if pure else 'slotted'} ALOHA the offered load is G = {G} frames per frame time. What is the throughput S, "
                "rounded to 3 decimal places?", answer=a, parts=parts, wrongs=wrongs, by="closed form vs binomial limit", tol=0.0005,
                solution=f"S = G·e^(-{k}G) = {a}.")


SKILLS = {
    "paging": (build_paging, ["faults", "translate"]),
    "pipeline_basics": (build_pipe, ["cycles", "time"]),
    "file_allocation_methods": (build_alloc, ["linked", "indexed", "two_level"]),
    "ip_forwarding_datagram": (build_ip, ["route", "fragments"]),
    "mac_protocols": (build_mac, ["frame", "aloha"]),
}


HINTS = {
    ("paging", "faults"): ("Track the frames after every reference and mark each miss.", "unused"),
    ("paging", "translate"): ("Split the logical address into a page number and an offset, using the page size.",
                              "Divide the address by the page size: the quotient is the page number and the remainder is the offset. "
                              "Look the page up in the table, then compute frame number times page size plus the offset."),
    ("pipeline_basics", "cycles"): ("The first instruction needs every stage; each later one finishes a cycle after the one before.",
                                    "Total cycles = number of stages + (number of instructions - 1) + the stall cycles."),
    ("pipeline_basics", "time"): ("Find the clock cycle first: the slowest stage plus the latch delay.",
                                  "Cycle time = longest stage + latch. Cycles = stages + (instructions - 1) + stalls. "
                                  "Multiply the number of cycles by the cycle time."),
    ("file_allocation_methods", "linked"): ("Each block stores a pointer, so it holds less file data than its size.",
                                            "Data per block = block size - pointer size. Divide the file size by that and round up."),
    ("file_allocation_methods", "indexed"): ("Count the data blocks, then the index blocks needed to point at them.",
                                             "Data blocks = file size / block size, rounded up. One index block holds block size / pointer size "
                                             "pointers. Divide the data blocks by that, round up, and add the two counts."),
    ("file_allocation_methods", "two_level"): ("Count data blocks, then the second-level blocks that point at them, then the single top block.",
                                               "Data blocks = file size / block size, rounded up. Each second-level block holds block size / "
                                               "pointer size pointers, so divide and round up. Add the one top-level block."),
    ("ip_forwarding_datagram", "route"): ("Find every route whose prefix covers the address, then pick by prefix length.",
                                          "For each entry compare the first prefix-length bits of the address with its network. Keep the "
                                          "entries that match and choose the one with the longest prefix. The default route matches everything but is shortest."),
    ("ip_forwarding_datagram", "fragments"): ("Every fragment repeats the 20-byte header, and its data length must be a multiple of 8.",
                                              "Data per fragment = the largest multiple of 8 that is at most MTU - 20. Divide the original "
                                              "payload (total length - 20) by it and round up."),
    ("mac_protocols", "frame"): ("The sender must still be transmitting when news of a collision comes back.",
                                 "Round trip time = 2 x total distance / signal speed. Smallest frame in bits = data rate x round trip time. "
                                 "Watch the units: Mbps, km and km per second."),
    ("mac_protocols", "aloha"): ("Use the throughput formula for this ALOHA variant, with G as the offered load.",
                                 "Pure ALOHA: S = G e^(-2G). Slotted ALOHA: S = G e^(-G). Put in the given G and round to 3 places."),
}


def build(seed=0):
    return run_family(FAMILY, SKILLS, seed, HINTS)


def generate(seed=0):
    return [item for item, _ in build(seed)]


if __name__ == "__main__":
    from bank.common import write_items
    write_items(FAMILY, generate())
