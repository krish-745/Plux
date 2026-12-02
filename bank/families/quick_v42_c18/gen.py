"""Numeric, independently checked quick items for v42 chunk 18."""

import json
from itertools import combinations, permutations, product
from math import comb, factorial, gcd, isqrt
from pathlib import Path

FAMILY = "quick_v42_c18"
OUT = Path(__file__).resolve().parents[2] / "out" / f"{FAMILY}.jsonl"
_SEEN = {}


def _rec(items, skill, stem, value, independent, work, nudge, step):
    assert value == independent, (skill, stem, value, independent)
    k = _SEEN[skill] = _SEEN.get(skill, 0) + 1
    items.append({
        "id": f"g_{FAMILY}_{skill}_{k:02d}", "family": FAMILY,
        "question_text": stem, "source_kind": "generated", "needs_figure": False,
        "checked_by": "independent second computation",
        "key_receipt": {"method": "independent second computation", "value": str(value)},
        "solution": f"{work} The result is {value}.",
        "hint": {"nudge": nudge, "step": step}, "tests": [{"skill": skill, "w": 1.0}],
        "difficulty_parts": {"calculation": 2, "concepts": 2, "insight": 1, "length": 1},
        "difficulty_raw": 6, "format": "numeric", "answer": str(value),
        "answer_value": float(value), "tolerance": 0,
    })


import ipaddress
from fractions import Fraction


def _reach_bfs(g, s):
    seen, q = {s}, [s]
    while q:
        x = q.pop(0)
        for y in g.get(x, ()):
            if y not in seen:
                seen.add(y)
                q.append(y)
    return len(seen)


def _reach_dfs(g, s, seen=None):
    seen = set() if seen is None else seen
    seen.add(s)
    for y in g.get(s, ()):
        if y not in seen:
            _reach_dfs(g, y, seen)
    return len(seen)


def _paths_dp(g, s, t, memo=None):
    memo = {} if memo is None else memo
    if s == t:
        return 1
    if s not in memo:
        memo[s] = sum(_paths_dp(g, y, t, memo) for y in g.get(s, ()))
    return memo[s]


def _paths_enum(g, s, t):
    if s == t:
        return [[s]]
    return [[s] + p for y in g.get(s, ()) for p in _paths_enum(g, y, t)]


def _build(items):
    # integrity_constraints
    for keys in ((1, 2, 2, 3, 1, 4), (5, 5, 6, 7, 7, 7, 8), (10, 20, 10, 30, 20, 40, 50)):
        acc = []
        for k in keys:
            if k not in acc:
                acc.append(k)
        _rec(items, "integrity_constraints",
             f"Rows with these primary key values are inserted one at a time, in order, into an empty table: {list(keys)}. Any insert that would duplicate an existing key is rejected. How many rows end up in the table?",
             len(acc), len(set(keys)),
             "A primary key allows each value once; later duplicates are rejected.",
             "Rejected inserts do not enter the table.",
             "Count the distinct key values.")
    for vals in ((7, None, 8, None, 7, 9), (None, None, None, 4, 4), (1, None, 2, 1, None, 3, 3)):
        kept = []
        for v in vals:
            if v is None or v not in kept:
                kept.append(v)
        _rec(items, "integrity_constraints",
             f"A column has a UNIQUE constraint and allows NULL (a NULL never equals another value, so repeated NULLs are allowed). Values are inserted in order: {['NULL' if v is None else v for v in vals]}. Duplicate non-NULL values are rejected. How many rows end up in the table?",
             len(kept), len({v for v in vals if v is not None}) + sum(1 for v in vals if v is None),
             "NULLs are always accepted; non-NULL values must be distinct.",
             "NULL is not equal to NULL in a UNIQUE check.",
             "Add the number of distinct non-NULL values to the number of NULLs.")
    for parents, children in (((1, 2, 3), (1, 1, 4, 5, 2)), ((10, 20), (10, 30, 30, 20, 40, 10)), ((1, 2, 3, 4), (4, 4, 9, 3, 7, 1))):
        bad = 0
        for c in children:
            if c not in parents:
                bad += 1
        _rec(items, "integrity_constraints",
             f"A parent table has primary keys {list(parents)}. A child table has a foreign key column with values {list(children)}. How many child rows violate referential integrity?",
             bad, len([c for c in children if c not in set(parents)]),
             "A violating row names a parent key that does not exist.",
             "Every foreign key value must match some parent key.",
             "Check each child value against the parent keys.")
    # interprocedural_analysis
    graphs = (
        {"main": ["a", "b"], "a": ["c"], "b": ["c", "d"], "c": [], "d": ["a"], "x": ["y"], "y": []},
        {"main": ["f", "g"], "f": ["h"], "g": ["h", "i"], "h": ["j"], "i": ["j"], "j": [], "k": ["f"]},
        {"main": ["p"], "p": ["q", "r"], "q": ["p"], "r": ["s"], "s": [], "t": ["r"], "u": []},
    )
    for g in graphs:
        _rec(items, "interprocedural_analysis",
             f"A call graph has these edges (caller: callees): {g}. How many functions, including main, can main reach?",
             _reach_bfs(g, "main"), _reach_dfs(g, "main"),
             "Follow call edges from main.",
             "Functions with no path from main are dead code here.",
             "Traverse the graph from main and count visited functions.")
    dags = (
        ({"main": ["a", "b"], "a": ["c", "d"], "b": ["c", "d"], "c": ["e"], "d": ["e"], "e": []}, "e"),
        ({"main": ["f", "g", "h"], "f": ["k"], "g": ["k"], "h": ["k"], "k": []}, "k"),
        ({"main": ["a", "b"], "a": ["b", "c"], "b": ["c"], "c": []}, "c"),
    )
    for g, t in dags:
        _rec(items, "interprocedural_analysis",
             f"In an acyclic call graph with edges (caller: callees) {g}, a context-sensitive analysis distinguishes each call string. How many distinct call strings lead from main to {t}?",
             _paths_dp(g, "main", t), len(_paths_enum(g, "main", t)),
             "Each distinct path from main to the function is its own calling context.",
             "Multiply or add path counts along the graph.",
             f"Count paths into {t} by summing over its callers.")
    # interrupts
    for rate, isr, ctx in ((2000, 10, 5), (500, 30, 20), (4000, 4, 1)):
        us_per_s = sum(isr + ctx for _ in range(rate))
        _rec(items, "interrupts",
             f"A device raises {rate} interrupts per second. Each costs {isr} microseconds in the handler plus {ctx} microseconds of context-switch overhead. How many milliseconds of CPU time per second are spent on interrupts?",
             rate * (isr + ctx) // 1000, us_per_s // 1000,
             f"Each interrupt costs {isr + ctx} microseconds; multiply by the rate and convert to ms.",
             "Add handler and overhead time first.",
             "Total microseconds per second divided by 1000 gives ms.")
    for base, n, size in ((0x1000, 12, 4), (0x0800, 33, 8), (0x2000, 7, 4)):
        _rec(items, "interrupts",
             f"An interrupt vector table starts at address {base} (decimal) and each entry is {size} bytes. At what decimal address is the entry for vector number {n}?",
             base + n * size, [base + i * size for i in range(n + 1)][-1],
             f"Address = base + vector*entry size = {base} + {n}*{size}.",
             "Entries are laid out contiguously from vector 0.",
             "Multiply the vector number by the entry size and add the base.")
    # intserv_diffserv
    for x, y in ((1, 1), (3, 2), (4, 3)):
        dscp = 8 * x + 2 * y
        _rec(items, "intserv_diffserv",
             f"The DiffServ class AF{x}{y} has DSCP = 8*{x} + 2*{y}. The DSCP occupies the upper six bits of the IP ToS/Traffic Class byte. What is the decimal value of that byte when the two low bits are zero?",
             dscp << 2, int(f"{dscp:06b}00", 2),
             f"DSCP is {dscp}; shifting left two bits gives {dscp * 4}.",
             "Two bits sit below the DSCP.",
             "Multiply the DSCP by 4.")
    for b, r, t in ((3000, 1000, 4), (1500, 500, 6), (8000, 2500, 3)):
        _rec(items, "intserv_diffserv",
             f"A token bucket has depth {b} bytes (initially full) and fills at {r} bytes per second. What is the maximum number of bytes a source may send in the first {t} seconds?",
             b + r * t, sum([b] + [r] * t),
             "Allowed traffic is the stored burst plus tokens generated during the interval.",
             "The bucket starts full.",
             "Add the depth to rate times time.")
    # io_subsystem_design
    for rpm, seek, kb, mbps in ((6000, 4000, 8, 100), (12000, 3000, 16, 80), (7500, 5000, 4, 40)):
        rot = Fraction(60_000_000, rpm) / 2
        xfer = Fraction(kb * 1000, mbps)  # microseconds at MB/s (1 MB = 1e6 B)
        v = seek + rot + xfer
        assert v.denominator == 1
        _rec(items, "io_subsystem_design",
             f"A disk spins at {rpm} RPM, has an average seek of {seek} microseconds and transfers at {mbps} MB/s (1 MB = 1,000,000 bytes, 1 KB = 1,000 bytes). What is the average time in microseconds to read one {kb} KB block, counting seek, average rotational latency (half a rotation) and transfer?",
             int(v), seek + 30_000_000 // rpm + kb * 1000 // mbps,
             "Average rotational latency is half a revolution.",
             "Convert the RPM to microseconds per revolution.",
             "Add seek, half revolution and transfer time.")
    for seek, rot, xfer in ((4000, 3000, 1000), (8000, 2000, 2000), (2500, 2500, 1000)):
        total = seek + rot + xfer
        _rec(items, "io_subsystem_design",
             f"A random disk read takes {seek} microseconds of seek, {rot} microseconds of rotational latency and {xfer} microseconds of transfer. How many such reads can the disk complete per second, rounded down to a whole number?",
             1_000_000 // total, int(Fraction(1_000_000, total)),
             f"Each read takes {total} microseconds, so reads per second is 1,000,000 divided by {total}.",
             "Add the three components.",
             "Divide one second in microseconds by the access time.")
    # ipc
    for n in (4, 7, 12):
        _rec(items, "ipc",
             f"{n} processes each need a two-way channel to every other process, using one unidirectional pipe per direction. How many pipes are needed in total?",
             n * (n - 1), sum(1 for a in range(n) for b in range(n) if a != b),
             "Each ordered pair of processes needs its own pipe.",
             "Directions count separately.",
             "Count ordered pairs of distinct processes.")
    for m, s in ((50, 200), (120, 64), (1000, 8)):
        copied = 0
        for _ in range(m):
            copied += s  # user to kernel
            copied += s  # kernel to user
        _rec(items, "ipc",
             f"A sender passes {m} messages of {s} bytes each to a receiver using message passing through the kernel. The data is copied once into the kernel and once out. How many bytes are copied in total?",
             2 * m * s, copied,
             "Every message is copied twice.",
             "Shared memory would avoid these copies.",
             "Multiply messages, size and two copies.")
    for n in (3, 5, 8):
        fds = sum(2 for _ in range(n))
        _rec(items, "ipc",
             f"A parent builds a ring of {n} processes connected by {n} pipes. Each pipe creates one read end and one write end. How many file descriptors does the parent create before closing any?",
             2 * n, fds,
             "Each pipe gives two descriptors.",
             "A pipe is a pair of descriptors.",
             "Multiply the number of pipes by two.")
    # ipv4_subnetting_cidr
    for p in (26, 21, 29):
        net = ipaddress.ip_network(f"10.0.0.0/{p}")
        _rec(items, "ipv4_subnetting_cidr",
             f"How many usable host addresses does a /{p} IPv4 subnet have (network and broadcast addresses excluded)?",
             2 ** (32 - p) - 2, net.num_addresses - 2,
             f"There are 2^{32 - p} addresses; subtract two.",
             "The host bits are 32 minus the prefix length.",
             "Compute 2^(32-p) minus 2.")
    for p, q in ((24, 28), (16, 20), (22, 27)):
        net = ipaddress.ip_network(f"172.16.0.0/{p}")
        _rec(items, "ipv4_subnetting_cidr",
             f"How many /{q} subnets can a /{p} block be divided into?",
             2 ** (q - p), len(list(net.subnets(new_prefix=q))),
             f"Borrowing {q - p} bits gives 2^{q - p} subnets.",
             "Count the extra prefix bits.",
             "Compute two to the power of the prefix difference.")
    for third in (4, 8, 16):
        nets = [ipaddress.ip_network(f"192.168.{third + i}.0/24") for i in range(4)]
        sup = list(ipaddress.collapse_addresses(nets))
        assert len(sup) == 1
        _rec(items, "ipv4_subnetting_cidr",
             f"The four contiguous /24 networks 192.168.{third}.0/24 through 192.168.{third + 3}.0/24 are summarised into one route. What prefix length does the summary have?",
             22, sup[0].prefixlen,
             "Four /24 networks form a /22 when aligned.",
             "Four networks need two extra bits.",
             "Subtract two from 24.")
    # ipv6
    for p in (48, 52, 56):
        net = ipaddress.ip_network(f"2001:db8::/{p}")
        _rec(items, "ipv6",
             f"How many /64 subnets are inside one IPv6 /{p} prefix?",
             2 ** (64 - p), len(list(net.subnets(new_prefix=64))),
             f"64 - {p} = {64 - p} extra bits gives 2^{64 - p} subnets.",
             "Subnet IDs sit between the prefix and the 64-bit interface ID.",
             "Compute two to the power of 64 minus the prefix length.")
    for first in (0x3C, 0xA0, 0x02):
        flipped = first ^ 0x02
        alt = first + 2 if not (first & 2) else first - 2
        _rec(items, "ipv6",
             f"A MAC address begins with byte {first} (decimal). In its modified EUI-64 interface identifier the universal/local bit (value 2 in that byte) is flipped. What is the decimal value of the first byte of the identifier?",
             flipped, alt,
             "Flipping the bit with value 2 adds 2 if it is clear and subtracts 2 if it is set.",
             "Only one bit in the first byte changes.",
             "Check whether bit value 2 is set in the byte.")


def generate():
    _SEEN.clear()
    items = []
    _build(items)
    return items


if __name__ == "__main__":
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join(json.dumps(i, sort_keys=True) + "\n" for i in generate()))
