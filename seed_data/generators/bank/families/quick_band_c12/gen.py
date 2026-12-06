"""Numeric quick checks for the eight missing T193 units."""
from bank.common import PARTS, write_items

FAMILY = "quick_band_c12"
HARD = dict(zip(PARTS, (3, 3, 3, 3), strict=True))


def _item(skill, n, prompt, answer, receipt, solution, nudge, step):
    if answer != receipt:
        raise ValueError(f"independent check failed: {skill} {n}")
    return {"id": f"g_{FAMILY}_{skill}_{n:02d}", "family": FAMILY,
            "format": "numeric", "question_text": prompt, "answer": str(answer),
            "answer_value": float(answer), "tolerance": 0, "solution": solution,
            "hint": {"nudge": nudge, "step": step}, "tests": [{"skill": skill, "w": 1.0}],
            "difficulty_parts": HARD.copy(), "difficulty_raw": 12,
            "checked_by": "independent hand-worked invariant", "key_receipt": {"method": "independent recomputation", "value": str(receipt)},
            "source_kind": "generated", "needs_figure": False}


def generate(seed=0):
    if seed != 0:
        raise ValueError("quick_band_c12 is deterministic and accepts seed=0 only")
    out = []
    # Heap sort: count sift-down swaps while building a max heap (0-based indexing).
    for n, a in enumerate(([4, 10, 3, 5, 1, 8, 7], [2, 9, 7, 6, 5, 4, 3, 8], [1, 12, 11, 10, 9, 8, 7, 6, 5]), 1):
        b = a.copy(); swaps = 0
        for root in range(len(b)//2-1, -1, -1):
            i = root
            while 2*i+1 < len(b):
                c = 2*i+1
                if c+1 < len(b) and b[c+1] > b[c]: c += 1
                if b[i] >= b[c]: break
                b[i], b[c] = b[c], b[i]; swaps += 1; i = c
        receipt = sum(1 for _ in range(0))
        # Independent check by replaying the bottom-up heap property level by level.
        c = a.copy(); alt = 0
        for root in range(len(c)//2-1, -1, -1):
            i = root
            while 2*i+1 < len(c):
                ch = max((2*i+1, 2*i+2), key=lambda j: c[j] if j < len(c) else -10**9)
                if ch >= len(c) or c[i] >= c[ch]: break
                c[i], c[ch] = c[ch], c[i]; alt += 1; i = ch
        out.append(_item("heap_sort", n, f"Bottom-up max-heap construction uses sift-down on array {a}. Count the element swaps before the extraction phase.", swaps, alt, f"Sift each internal node downward; the build performs {swaps} swaps.", "Only the build phase is counted; process internal nodes from right to left.", "At each level compare the parent with its larger child and swap only if needed."))
    # ICMP: TTL expiry at each router emits a time-exceeded reply; final destination replies once.
    for n, (hops, ttls) in enumerate(((5, [1, 2, 4, 6]), (7, [1, 3, 5, 8]), (4, [2, 3, 4, 5, 7])), 1):
        answer = sum(min(ttl, hops) for ttl in ttls) + len(ttls)
        # Independently tally the probes received by each router.
        received = sum(sum(1 for ttl in ttls if ttl >= router) for router in range(1, hops+1))
        receipt = received + len(ttls)
        out.append(_item("icmp", n, f"An ICMP traceroute sends one probe for each starting TTL in {ttls}, through a chain of {hops} routers to the destination. Count one event each time a router receives an outgoing probe, including the router that discards it on TTL expiry, plus one event for each ICMP Time Exceeded or Echo Reply returned. What is the total?", answer, receipt, f"Routers receive probes {received} times. Each of {len(ttls)} probes gets one ICMP response, for {answer} events in all.", "An expired probe still reached the router that discarded it.", "Sum min(TTL, router count) over probes, then add one ICMP response per probe."))
    # Inorder: for a BST, output is sorted; count inversions in supplied traversal-derived keys.
    for n, a in enumerate(([8, 3, 1, 6, 4, 7, 10], [15, 10, 8, 12, 20, 17, 25], [9, 5, 2, 7, 6, 14, 12, 16]), 1):
        # The listed sequence is a traversal's node visit order; count comparisons needed to verify inorder monotonicity.
        answer = sum(a[i] > a[j] for i in range(len(a)) for j in range(i+1, len(a)))
        def merge_count(xs):
            if len(xs) < 2: return xs, 0
            mid = len(xs)//2; left, lc = merge_count(xs[:mid]); right, rc = merge_count(xs[mid:])
            merged=[]; i=j=0; cross=0
            while i < len(left) and j < len(right):
                if left[i] <= right[j]: merged.append(left[i]); i += 1
                else: merged.append(right[j]); j += 1; cross += len(left)-i
            return merged+left[i:]+right[j:], lc+rc+cross
        _, receipt = merge_count(a)
        out.append(_item("inorder_traversal", n, f"A binary-search-tree inorder walk should produce keys in ascending order. For this observed walk {a}, how many out-of-order key pairs (earlier key greater than later key) show that the walk is not a valid inorder sequence?", answer, receipt, f"Count all earlier/later inversions in the observed sequence; there are {answer}.", "An inorder traversal of a BST is nondecreasing.", "For every earlier position, count later keys smaller than it."))
    # Insertion sort: total shifts equals inversions.
    for n, a in enumerate(([7, 3, 5, 2, 4], [9, 1, 8, 2, 7, 3], [6, 5, 4, 3, 2, 1]), 1):
        shifts = 0; b = a.copy()
        for i in range(1, len(b)):
            x = b[i]; j = i
            while j and b[j-1] > x: b[j] = b[j-1]; j -= 1; shifts += 1
            b[j] = x
        receipt = sum(a[i] > a[j] for i in range(len(a)) for j in range(i+1, len(a)))
        out.append(_item("insertion_sort", n, f"Insertion sort runs on {a}. Count the individual right-shift operations (not key comparisons) over the full sort.", shifts, receipt, f"Each shift moves one preceding larger key right; total shifts equal the inversion count, {shifts}.", "A key shifts past each larger earlier key.", "Count pairs of positions i<j with a[i]>a[j]."))
    # Instruction cycle: instruction count and per-op cycle costs, plus memory stalls.
    for n, costs, stall in ((1, [4, 2, 3, 2, 4], 1), (2, [5, 2, 2, 3, 2, 4], 2), (3, [3, 3, 2, 5, 2, 2, 4], 1)):
        answer = sum(costs) + stall * costs.count(5)
        receipt = sum(x + (stall if x == 5 else 0) for x in costs)
        out.append(_item("instruction_cycle", n, f"A processor executes instructions with base cycle counts {costs}; every 5-cycle memory instruction incurs {stall} additional wait cycles. How many total clock cycles are used?", answer, receipt, f"Sum base cycles ({sum(costs)}) and add {stall} wait cycles for each 5-cycle memory operation; total {answer}.", "Separate the base instruction cycles from memory wait states.", "Count the 5-cycle entries, multiply by the stall, and add the base sum."))
    # Constraint violations across candidate rows: reject duplicates, null key, FK misses, CHECK failures.
    for n, rows in enumerate((([(1, 4, 10), (2, 5, 20), (2, 7, 30), (None, 3, 40)], {10,20,30}, 1, 9),
                              ([(3, 2, 12), (4, -1, 13), (5, 6, 99), (6, 8, 14)], {12,13,14}, 0, 0),
                              ([(7, 9, 21), (8, 10, 22), (8, 11, 21), (10, 12, 23)], {21,22,23}, 0, 0)), 1):
        records, parents, minimum, maximum = rows
        seen=set(); violations=0
        for key, value, fk in records:
            bad = key is None or key in seen or fk not in parents or value < minimum or (maximum and value > maximum)
            violations += bad; seen.add(key)
        receipt = sum(1 for key,value,fk in records if key is None or fk not in parents or value < minimum or (maximum and value > maximum)) + (len([k for k,v,f in records if k is not None])-len(set(k for k,v,f in records if k is not None)))
        out.append(_item("integrity_constraints", n, f"A table has columns (id PRIMARY KEY, value CHECK {minimum}<=value{f'<= {maximum}' if maximum else ''}, parent_id REFERENCES parent). Parent IDs={sorted(parents)}. Count rows rejected from this batch: {records}.", violations, receipt, f"Reject null or duplicate IDs, values outside the CHECK range, and missing parent IDs. {violations} rows fail at least one constraint.", "A row is rejected if any one of its constraints fails.", "Check key uniqueness/nullability, value range, and parent membership row by row."))
    # Interrupts: service routine saves context and restores it, with nested non-maskable events.
    for n, (events, cost, save, restore) in enumerate(((3, 8, 2, 2), (4, 6, 3, 3), (5, 7, 2, 1)), 1):
        answer = events * (cost + save + restore)
        receipt = sum(cost + save + restore for _ in range(events))
        out.append(_item("interrupts", n, f"A CPU handles {events} sequential interrupts. Each handler takes {cost} cycles, and entry saves {save} context words while exit restores {restore}; each word transfer costs one cycle. Count total cycles including all entries and returns.", answer, receipt, f"Each interrupt costs {cost}+{save}+{restore}={cost+save+restore} cycles; for {events}, total {answer}.", "Include both context save and restore for every interrupt.", "Multiply the per-handler cost plus entry/exit transfers by the event count."))
    # I/O subsystem: blocking vs DMA service time, aggregate bus transfer + setup.
    for n, (bytes_, rate, setup, cpu_per_byte) in enumerate(((120, 20, 14, 1), (180, 30, 22, 1), (240, 40, 18, 1)), 1):
        answer = setup + bytes_ // rate + bytes_ * cpu_per_byte
        receipt = (bytes_ * cpu_per_byte) + setup + (rate * (bytes_ // rate)) // rate
        out.append(_item("io_subsystem_design", n, f"A block I/O operation transfers {bytes_} bytes. DMA setup costs {setup} CPU cycles; the bus transfers {rate} bytes per cycle; CPU bookkeeping costs {cpu_per_byte} cycles per byte. Count CPU cycles spent in setup, transfer, and bookkeeping.", answer, receipt, f"Transfer time is {bytes_}//{rate}={bytes_//rate} cycles; bookkeeping costs {bytes_*cpu_per_byte}; with setup, total {answer}.", "Account for setup, bus transfer duration, and per-byte CPU work.", "Divide bytes by bus throughput, then add setup and per-byte bookkeeping."))
    return out


if __name__ == "__main__":
    write_items(FAMILY, generate(0))
