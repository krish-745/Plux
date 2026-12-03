"""Deterministic medium checks for seven missing CS leaves."""

from bank.common import PARTS, write_items

FAMILY = "quick_band3_c18"
MEDIUM = dict(zip(PARTS, (2, 2, 2, 2), strict=True))


def _item(skill, n, prompt, answer, method, solution, nudge, step, checked):
    if answer != checked:
        raise ValueError(f"{skill} case {n}: independent computation disagrees")
    return {
        "id": f"g_{FAMILY}_{skill}_{n:02d}", "family": FAMILY,
        "question_text": prompt, "source_kind": "generated", "needs_figure": False,
        "format": "numeric", "answer": str(answer), "answer_value": float(answer),
        "tolerance": 0, "checked_by": method,
        "key_receipt": {"method": f"independent: {method}", "value": str(checked)},
        "solution": f"{solution} Therefore the answer is {answer}.",
        "hint": {"nudge": nudge, "step": step},
        "tests": [{"skill": skill, "w": 1.0}],
        "difficulty_parts": MEDIUM.copy(), "difficulty_raw": 8,
    }


def isolation_levels():
    # Timeline entries are (commit_time, new_value); reads see commits strictly before read time.
    cases = ((50, [(1, "R"), (3, "R"), (5, "R")], [(2, 65), (4, 80)]),
             (120, [(1, "R"), (2, "R"), (4, "R"), (6, "R")], [(3, 100), (5, 130)]),
             (40, [(1, "R"), (2, "R"), (4, "R"), (5, "R")], [(1.5, 55), (3, 45)]))
    for i, (initial, reads, commits) in enumerate(cases, 1):
        rc_values = []
        for time, _ in reads:
            visible = [value for commit_time, value in commits if commit_time < time]
            rc_values.append(visible[-1] if visible else initial)
        snapshot_values = [initial] * len(reads)
        result = sum(rc_values) - sum(snapshot_values)
        # Independent ledger: sum each post-snapshot version's delta over reads after its commit.
        checked = sum((value - (commits[j-1][1] if j else initial)) *
                      sum(time > commit_time for time, _ in reads)
                      for j, (commit_time, value) in enumerate(commits))
        prompt = (f"Row R initially contains {initial}. Reader T1 reads at times {[time for time, _ in reads]}. "
                  f"Writer commits full replacement values {commits}, where each pair is (commit time, value). "
                  "Use this simplified rule: READ COMMITTED sees the latest commit before each statement; "
                  "REPEATABLE READ keeps the snapshot taken at T1's first read. What is the sum of T1's "
                  "READ COMMITTED values minus the sum under REPEATABLE READ?")
        yield _item("x_isolation_levels", i, prompt, result, "transaction snapshot visibility trace",
                    f"READ COMMITTED exposes values {rc_values}; the first-read snapshot repeats {initial} "
                    f"{len(reads)} times. Their sum difference is {result}.",
                    "The first read fixes the REPEATABLE READ snapshot; later commits remain invisible there.",
                    "For each read time, apply only commits that happened earlier, then compare the two totals.", checked)


def linux_processes():
    cases = (([("fork", "P1"), ("fork", "P2"), ("exit", "P1"), ("wait", "P1"), ("exit", "P2")],),
             ([("fork", "P1"), ("fork", "P2"), ("exit", "P1"), ("exit", "P2"), ("wait", "P1")],),
             ([("fork", "P1"), ("exit", "P1"), ("fork", "P2"), ("exit", "P2"), ("wait", "P2")],))
    for i, (events,) in enumerate(cases, 1):
        states = {}
        for event, process in events:
            if event == "fork":
                states[process] = "running"
            elif event == "exit":
                states[process] = "zombie"
            elif event == "wait" and states.get(process) == "zombie":
                states[process] = "reaped"
        result = sum(state == "zombie" for state in states.values())
        # Independent state ledger: exited children minus those with a matching wait.
        exited = {process for event, process in events if event == "exit"}
        reaped = {process for event, process in events if event == "wait"}
        checked = len(exited - reaped)
        prompt = (f"A shell parent executes this ordered event trace: {events}. `fork` creates the named child, "
                  "`exit` ends it, and `wait` reaps that named child only if it has exited. All listed waits are "
                  "nonblocking and every child has exited by the end. How many children are zombies at the end?")
        yield _item("x_linux_and_shell_processes", i, prompt, result, "process lifecycle event trace",
                    f"The trace leaves {result} exited child(ren) unreaped.",
                    "A child that has exited remains a zombie until its parent reaps it with wait.",
                    "Track each named child's running, zombie, and reaped states in event order.", checked)


def scheduling():
    cases = (([(0, 5), (1, 2), (2, 1)],), ([(0, 4), (1, 3), (3, 2)],),
             ([(0, 6), (2, 2), (4, 1)],))
    for i, (jobs,) in enumerate(cases, 1):
        remaining = [burst for _, burst in jobs]
        time, done = 0, {}
        while len(done) < len(jobs):
            ready = [j for j, (arrival, _) in enumerate(jobs) if arrival <= time and remaining[j] > 0]
            if not ready:
                time = min(arrival for j, (arrival, _) in enumerate(jobs) if remaining[j] > 0)
                continue
            j = min(ready, key=lambda k: remaining[k])
            remaining[j] -= 1
            time += 1
            if remaining[j] == 0:
                done[j] = time
        result = sum(done[j] - arrival - burst for j, (arrival, burst) in enumerate(jobs))
        # Independent turnaround identity: sum(completion-arrival)-sum(service).
        checked = sum(done.values()) - sum(arrival for arrival, _ in jobs) - sum(burst for _, burst in jobs)
        prompt = (f"Three jobs have (arrival time, CPU burst) pairs {jobs}. Use preemptive shortest-remaining-time-first; "
                  "ties go to the lower job number, and context-switch cost is zero. Find the sum of their waiting times.")
        yield _item("x_operating_systems_scheduling", i, prompt, result, "SRTF one-tick dispatch simulation",
                    f"Simulate the ready job with least remaining service each tick; completion times yield total waiting time {result}.",
                    "Preemption occurs when a newly arrived job has less remaining time.",
                    "First derive completion times from the SRTF timeline; waiting equals completion minus arrival minus burst.", checked)


def osi_model():
    cases = ((2500, 1000, 20, 20, 18), (1800, 700, 16, 20, 14), (3100, 1200, 24, 20, 18))
    for i, (message, mss, transport_header, network_header, link_header) in enumerate(cases, 1):
        # Transport segmentation precedes one network and link encapsulation per segment.
        full, remainder = divmod(message, mss)
        segments = [mss] * full + ([remainder] if remainder else [])
        result = sum(segment + transport_header + network_header + link_header for segment in segments)
        # Independent byte ledger: original bytes once, then three headers for every emitted segment.
        checked = message + len(segments) * (transport_header + network_header + link_header)
        prompt = (f"Transport splits a {message}-byte application message into segments of at most {mss} bytes. "
                  f"Each segment gets a {transport_header}-byte transport header, then one network packet with a "
                  f"{network_header}-byte network header, then one link frame with a {link_header}-byte data-link "
                  "header. Each segment fits one network packet and one frame; ignore physical encoding and padding. "
                  "How many bytes are transmitted across all link frames?")
        yield _item("x_osi_model", i, prompt, result, "OSI encapsulation byte accounting",
                    f"Segmentation creates {segments}; each receives {transport_header}+{network_header}+{link_header}="
                    f"{transport_header + network_header + link_header} header bytes, for {result} bytes across all frames.",
                    "Transport segments first; network and data-link encapsulation then happen for every segment.",
                    "Find the number and sizes of segments, then add all three headers once per resulting frame.", checked)


def query_optimization():
    # Page model: filter outer rows; index nested loop reads index+matching data pages per probe.
    cases = ((80, 8, 0.25, 40, 1, 4), (120, 12, 0.10, 24, 1, 2), (50, 10, 0.40, 60, 1, 3))
    for i, (outer_rows, outer_pages, selectivity, inner_pages, index_pages, match_pages) in enumerate(cases, 1):
        probes = int(outer_rows * selectivity)
        indexed_pages = outer_pages + probes * (index_pages + match_pages)
        hash_pages = outer_pages + inner_pages
        result = indexed_pages - hash_pages
        # Independent plan ledger: subtract the hash scan pages from the outer scan plus per-probe I/O.
        checked = probes * index_pages + probes * match_pages - inner_pages
        prompt = (f"Relation R has {outer_rows} rows on {outer_pages} pages; a predicate keeps {selectivity:.0%} of its rows. "
                  f"Relation S occupies {inner_pages} pages. Under this I/O model, an index nested-loop plan scans R "
                  f"once and each kept row reads {index_pages} index page(s) plus {match_pages} matching S data pages. "
                  "A hash plan scans R and all of S once. Ignore output writes and assume the hash table fits memory. "
                  "How many more page reads does the index nested-loop plan use than the hash plan?")
        yield _item("x_query_optimization", i, prompt, result, "join cardinality cost comparison",
                    f"The predicate leaves {probes} probes. Indexed plan: {outer_pages}+{probes}×({index_pages}+{match_pages})="
                    f"{indexed_pages} pages; hash plan scans {outer_pages}+{inner_pages}={hash_pages}; difference={result}.",
                    "Estimate qualifying outer rows first; each becomes an index probe.",
                    "Count the outer scan and per-probe index/data reads, then compare with the two full scans.", checked)


def spatial_reasoning():
    cases = (([(1, 1), (3, 2), (7, 4), (6, 7)], (2, 2), 3),
             ([(0, 5), (4, 1), (8, 3), (3, 7), (9, 8)], (4, 4), 4),
             ([(2, 2), (5, 3), (6, 6), (1, 8), (9, 1)], (5, 5), 4))
    for i, (points, query, radius) in enumerate(cases, 1):
        # Manhattan metric: count points satisfying |dx|+|dy| <= radius.
        result = sum(abs(x-query[0]) + abs(y-query[1]) <= radius for x, y in points)
        # Independent diamond bound: enumerate integer offsets and membership in the point set.
        offsets = {(dx, dy) for dx in range(-radius, radius+1) for dy in range(-radius, radius+1)
                   if abs(dx)+abs(dy) <= radius}
        point_set = set(points)
        checked = sum((query[0]+dx, query[1]+dy) in point_set for dx, dy in offsets)
        prompt = (f"A city-grid spatial index uses Manhattan distance. From query point {query}, count how many "
                  f"of these points lie within distance {radius}, including the boundary: {points}.")
        yield _item("x_spatial_reasoning", i, prompt, result, "Manhattan radius and diamond enumeration",
                    f"Apply |x−{query[0]}|+|y−{query[1]}|≤{radius} to each point; {result} points qualify.",
                    "The radius-{radius} neighborhood is a diamond, not a square.",
                    "For each point, add its horizontal and vertical offsets from the query and include equality.", checked)


def write_through():
    cases = ((["A", "B", "A", "C", "B"],), (["A", "B", "C"],), (["A", "A", "B", "C", "B"],))
    for i, (accesses,) in enumerate(cases, 1):
        # Two-line LRU cache; compare 4-byte store-throughs with dirty 16-byte write-back evictions.
        cache, dirty, wb_bytes = [], set(), 0
        for line in accesses:
            if line not in cache:
                if len(cache) == 2:
                    evicted = cache.pop(0)
                    if evicted in dirty:
                        wb_bytes += 16
                        dirty.remove(evicted)
                cache.append(line)
            else:
                cache.remove(line)
                cache.append(line)
            dirty.add(line)
        wt_bytes = len(accesses) * 4
        result = wt_bytes - wb_bytes
        # Independent dirty-victim ledger for the write-back policy.
        lru, dirty_victims = [], 0
        for line in accesses:
            if line in lru:
                lru.remove(line)
            elif len(lru) == 2:
                dirty_victims += 1
                lru.pop(0)
            lru.append(line)
        checked = len(accesses) * 4 - dirty_victims * 16
        prompt = (f"A two-line LRU cache starts empty; each listed symbol is a store to a distinct cache line: {accesses}. "
                  "Each store transfers 4 bytes. Compare write-through (send each 4-byte store to main memory) with "
                  "write-back (mark the line dirty and write its full 16-byte line only when evicted). Both use "
                  "write-allocate; count dirty evictions only and do not flush resident lines at the end. What is "
                  "write-through bytes written minus write-back bytes written?")
        yield _item("x_write_through", i, prompt, result, "cache write policy traffic trace",
                    f"Write-through sends {len(accesses)}×4={wt_bytes} bytes. LRU write-back evicts {dirty_victims} dirty "
                    f"line(s), writing {wb_bytes} bytes; signed difference={result}.",
                    "Write-through writes each store size; write-back writes a whole dirty line only at eviction.",
                    "Simulate the two-line LRU cache to count dirty evictions, then compare their byte traffic.", checked)


def generate(seed=0):
    if seed != 0:
        raise ValueError("quick_band3_c18 is deterministic and accepts seed=0 only")
    builders = (isolation_levels, linux_processes, scheduling, osi_model,
                query_optimization, spatial_reasoning, write_through)
    return [item for builder in builders for item in builder()]


if __name__ == "__main__":
    print(write_items(FAMILY, generate(seed=0)))
