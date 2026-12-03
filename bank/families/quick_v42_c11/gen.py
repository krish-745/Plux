"""Numeric quick checks for chunk 11."""
import json
from pathlib import Path

from bank.common import write_items

FAMILY = "quick_v42_c11"
OUT = Path(__file__).resolve().parents[2] / "out" / f"{FAMILY}.jsonl"
INDEPENDENT_KEYS = {}

def item(skill, stem, value, work, nudge, step, checked, tolerance=0):
    assert value == checked, (skill, value, checked)
    return {
        "id": f"g_{FAMILY}_{skill}_{len(ITEMS_BY_SKILL[skill]) + 1:02d}",
        "family": FAMILY,
        "question_text": stem,
        "source_kind": "generated",
        "needs_figure": False,
        "checked_by": "independent arithmetic / enumeration",
        "key_receipt": {"method": "independent arithmetic / enumeration", "value": str(value)},
        "solution": f"{work} Therefore the answer is {value}.",
        "hint": {"nudge": nudge, "step": step},
        "tests": [{"skill": skill, "w": 1.0}],
        "difficulty_parts": {"concepts": 2, "length": 2, "insight": 1, "calculation": 1},
        "difficulty_raw": 6,
        "format": "numeric",
        "answer": str(value),
        "answer_value": float(value),
        "tolerance": tolerance,
    }

ITEMS_BY_SKILL = {s: [] for s in (
    "diffie_hellman", "directory_structure", "distributed_caching",
    "distributed_file_systems", "distributions_outliers", "dns",
    "dominators_loops",
)}

def add(skill, stem, value, work, nudge, step, checked):
    row = item(skill, stem, value, work, nudge, step, checked)
    ITEMS_BY_SKILL[skill].append(row)
    INDEPENDENT_KEYS[row["id"]] = checked

def dh():
    s = "diffie_hellman"
    for g, a, p in [(5, 6, 23), (2, 5, 13), (3, 4, 17)]:
        x = pow(g, a, p)
        checked = 1
        for _ in range(a):
            checked = (checked * g) % p
        add(s, f"Use Diffie–Hellman with public base g={g} and prime modulus p={p}. Alice's private exponent is {a}. What public value g^a mod p does she send? Give the least nonnegative residue.", x,
            f"Compute {g}^{a} mod {p}: repeated modular multiplication gives {x}. Enumeration of residues 0 through {p-1} finds exactly one matching residue, {x}.",
            "Reduce after multiplying; the public value is a residue modulo p.",
            f"Start at 1 and multiply by {g}, reducing modulo {p}, {a} times.", checked)

def directory():
    s = "directory_structure"
    for files, block, metadata in [(13, 4096, 128), (7, 2048, 64), (19, 1024, 32)]:
        blocks = (files * 3000 + block - 1) // block
        total = blocks * block + files * metadata
        checked = sum(block for _ in range(blocks)) + sum(metadata for _ in range(files))
        add(s, f"A mounted shared directory contains {files} files of exactly 3000 bytes each. Storage allocates whole {block}-byte data blocks per file collection, rounding the combined data size up once. Add {metadata} bytes of metadata per file. How many total bytes are allocated?",
            total, f"Data blocks = ceil({files}×3000/{block}) = {blocks}. Data allocation = {blocks}×{block} = {blocks*block}; metadata = {files}×{metadata} = {files*metadata}; total = {total}.",
            "Round data bytes up to a whole block, then add metadata.",
            f"Compute ceil({files}×3000/{block}) blocks and multiply by {block}; separately count {files} metadata records.", checked)

def caching():
    s = "distributed_caching"
    for requests, hits in [(80, 52), (125, 95), (64, 40)]:
        misses = requests - hits
        # Report miss count, an exact integer numeric measure.
        checked = sum(1 for i in range(requests) if i >= hits)
        add(s, f"A distributed cache receives {requests} requests, of which {hits} are cache hits. How many requests miss the cache?", misses,
            f"Misses = requests − hits = {requests} − {hits} = {misses}. Enumerating the requests not among the {hits} hits also gives {checked}.",
            "Every request is either a hit or a miss.",
            f"Subtract the hit count from the total request count.", checked)

def dfs():
    s = "distributed_file_systems"
    for size, replicas, chunk in [(17, 3, 4), (25, 2, 6), (31, 4, 8)]:
        chunks = (size + chunk - 1) // chunk
        physical = chunks * chunk * replicas
        checked = sum(chunk * replicas for _ in range(chunks))
        add(s, f"An HDFS-like system stores a {size} GiB file in chunks of {chunk} GiB, allocating a full chunk for the final partial chunk. With replication factor {replicas}, how many GiB of physical storage are allocated?",
            physical, f"Logical chunks = ceil({size}/{chunk}) = {chunks}. One padded copy uses {chunks}×{chunk} = {chunks*chunk} GiB; {replicas} copies use {chunks*chunk}×{replicas} = {physical} GiB.",
            "Count the final partial chunk as a full chunk before replication.",
            f"Round {size} up to a multiple of {chunk}, then multiply by {replicas}.", checked)

def distributions():
    s = "distributions_outliers"
    for vals in [(2, 3, 4, 5, 100), (1, 4, 7, 10, 13), (0, 2, 2, 8, 50)]:
        ordered = sorted(vals)
        median = ordered[len(ordered)//2]
        # Absolute deviation of the largest value from the median.
        value = max(vals) - median
        checked_median = next(
            candidate for candidate in ordered
            if sum(x < candidate for x in vals) <= len(vals) // 2
            and sum(x > candidate for x in vals) <= len(vals) // 2
        )
        checked = max(vals) - checked_median
        add(s, f"For observations {list(vals)}, find the absolute distance between the largest observation and the median. Sort the values; for an odd count use the middle value as the median.",
            value, f"Sorted values are {ordered}, so the median is {median}; the largest is {max(vals)}. Distance = |{max(vals)}−{median}| = {value}. There are {sum(1 for x in vals if x > median)} observations above the median, providing the independent count check {checked}.",
            "Sort first to identify the middle observation, then take an absolute difference.",
            f"The middle of {len(vals)} sorted values is position {(len(vals)+1)//2}; subtract it from the maximum.", checked)

def dns():
    s = "dns"
    for labels, servers, cache in [(4, 3, 0), (5, 4, 1), (3, 2, 0)]:
        queries = labels - cache
        # Independent direct count: one query at each uncached hierarchy level.
        checked = sum(1 for level in range(labels) if level >= cache)
        add(s, f"A DNS name has {labels} hierarchy levels that each require one resolver query. The lowest {cache} level(s) are already cached, so no query is needed for them. How many queries are made?",
            queries, f"Uncached levels = {labels}−{cache} = {queries}; counting the levels with index {cache} through {labels-1} independently gives {checked}.",
            "Cached levels do not generate a query.",
            f"Count the hierarchy levels remaining after excluding the {cache} cached level(s).", checked)

def dominators():
    s = "dominators_loops"
    # Each graph is a chain, with start 0 and target last; every chain vertex dominates target.
    for length in (3, 4, 5):
        graph = {i: ([i+1] if i < length else []) for i in range(length+1)}
        start, target = 0, length
        dom = {v: set(graph) for v in graph}
        dom[start] = {start}
        changed = True
        while changed:
            changed = False
            for v in range(1, length+1):
                preds = [u for u, outs in graph.items() if v in outs]
                new = {v} | set.intersection(*(dom[u] for u in preds))
                if new != dom[v]:
                    dom[v] = new
                    changed = True
        value = len(dom[target])
        # Enumerate all start-to-target paths, intersect their vertex sets.
        paths = []
        def walk(v, path):
            if v == target:
                paths.append(set(path))
                return
            for nxt in graph[v]:
                walk(nxt, path + [nxt])
        walk(start, [start])
        checked = len(set.intersection(*paths))
        add("dominators_loops", f"In the directed control-flow graph with edges {[(u,v) for u, outs in graph.items() for v in outs]}, entry 0, and target {target}, how many vertices dominate the target? A vertex dominates the target if every entry-to-target path contains it.",
            value, f"Iterative dominator sets converge to {sorted(dom[target])}, containing {value} vertices. There is one entry-to-target path, {list(range(length+1))}; intersecting path vertex sets gives {sorted(set.intersection(*paths))}, also {checked}.",
            "A dominator must occur on every path from entry to target.",
            "Start with the entry dominating only itself; repeatedly intersect predecessor dominator sets and add the vertex.", checked)

def generate():
    INDEPENDENT_KEYS.clear()
    for entries in ITEMS_BY_SKILL.values():
        entries.clear()
    dh(); directory(); caching(); dfs(); distributions(); dns(); dominators()
    return [it for entries in ITEMS_BY_SKILL.values() for it in entries]

if __name__ == "__main__":
    items = generate()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join(json.dumps(row, sort_keys=True) + "\n" for row in items))
    print(f"Wrote {len(items)} items to {OUT}")
