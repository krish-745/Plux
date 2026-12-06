"""Second problem structures for bounded algorithm checks."""

from collections import deque
from functools import partial
from heapq import heapreplace
from itertools import accumulate, combinations, permutations

from bank.families.quick_check import Case


def fenwick(rng, level):
    n = 11 + 3 * level
    position = rng.randrange(2, n - 1)
    cells = []
    i = position
    while i <= n:
        cells.append(i)
        i += i & -i
    check = sum(i - (i & -i) < position <= i for i in range(1, n + 1))
    return Case(f"A one-based Fenwick tree has {n} cells. A nonzero delta is added to array position {position}. "
                "How many internal tree cells are modified by the point update?",
                f"The propagation visits cells {cells}. Each step adds the current index's lowest set bit.",
                len(cells), check, "low-bit update path + exhaustive interval membership",
                "Each visited cell spans a block containing the updated position.",
                "Stop when the next low-bit jump would leave the tree.")


def segment(rng, level):
    n = 8 << level
    lo = rng.randrange(1, n // 2)
    hi = rng.randrange(n // 2, n - 1)
    left, right = lo + n, hi + n + 1
    used = 0
    while left < right:
        used += left % 2 + right % 2
        left = (left + 1) // 2
        right //= 2

    def cover(start, end):
        if end <= lo or start > hi:
            return 0
        if lo <= start and end <= hi + 1:
            return 1
        middle = (start + end) // 2
        return cover(start, middle) + cover(middle, end)

    return Case(f"A full segment tree has {n} leaves numbered from zero. An inclusive query covers {lo} through {hi}. "
                "It sums whole nodes whose intervals fit inside the query, without descending inside those nodes. "
                "Disjoint nodes contribute nothing. How many node sums are combined?",
                "At each level take the unpaired boundary intervals, then move up a level with the remaining interval.",
                used, cover(0, n), "iterative boundary walk + recursive disjoint-cover search",
                "A fully covered node contributes once, even if it has children.",
                "Split a partially covered interval into both children and skip disjoint children.")


def prefix(rng, level):
    xs = rng.sample(range(1, 27), 6 + 3 * level)
    totals = list(accumulate(xs, initial=0))
    lo, hi = sorted(rng.sample(range(1, len(xs)), 2))
    a = totals[-1] - (totals[hi + 1] - totals[lo])
    b = sum(xs[:lo] + xs[hi + 1:])
    return Case(f"An array's prefix sums (prefix length zero first) are {totals}. Delete the zero-based inclusive "
                f"slice from {lo} through {hi}. What is the sum of the elements left?",
                "Subtract the sum of the deleted slice from the sum of the whole array.", a, b,
                "prefix-length subtraction + summing retained elements",
                "Subtract only the elements in the deleted interval.",
                "Look up the prefix through its right endpoint and subtract the prefix strictly before its left endpoint.")


def kmp(rng, level):
    kernel = rng.choice(("ab", "aba", "bab", "aaab"))
    pattern = kernel * (2 + level) + rng.choice("ab")
    prefix = [0]
    for ch in pattern[1:]:
        j = prefix[-1]
        while j and pattern[j] != ch:
            j = prefix[j - 1]
        prefix.append(j + (pattern[j] == ch))
    b = max(i for i in range(len(pattern)) if pattern.endswith(pattern[:i]))
    return Case(f"KMP has just matched the full pattern `{pattern}`. Before it reads any new text characters, "
                "how many matched characters should it retain to continue looking for overlapping matches?",
                "After a match, keep the length in the last entry of the prefix-function table.",
                prefix[-1], b, "prefix-function recurrence + exhaustive proper-border search",
                "Keeping the whole match would report it twice.",
                "Find the longest proper prefix that is also a suffix of the matched pattern.")


def pairs(rng, level):
    xs = sorted(rng.sample(range(-12, 36), 8 + 4 * level))
    limit = sum(rng.sample(xs, 2))
    left, right, total = 0, len(xs) - 1, 0
    while left < right:
        if xs[left] + xs[right] <= limit:
            total += right - left
            left += 1
        else:
            right -= 1
    return Case(f"Given sorted values {xs}, count pairs of different positions i < j with sum at most {limit}.",
                "If the two endpoints meet the limit, pairing the left endpoint with any intervening entry also qualifies.",
                total, sum(x + y <= limit for x, y in combinations(xs, 2)), "two-pointer block counting + pair enumeration",
                "Use the fact that the values are sorted to count several pairs at once.",
                "If the current sum is too large, discard the right endpoint. Otherwise count its entire left-endpoint block.")


def memory(rng, level):
    width = 6 + 3 * level
    bytes_per_cell = rng.choice((2, 4, 8))
    budget = width * bytes_per_cell * rng.randrange(3, 6) + rng.randrange(1, width)
    b = len(range(width * bytes_per_cell, budget + 1, width * bytes_per_cell))
    return Case(f"A row-based DP uses {width} cells per row and {bytes_per_cell} bytes per cell, with no other storage "
                f"costs. The row cache has {budget} bytes. Keeping more complete rows avoids recomputing them. What is the "
                "maximum number of whole rows the cache can keep?",
                "Divide the budget by the number of bytes per row and discard any remainder.",
                budget // (width * bytes_per_cell), b, "whole-row floor division + enumerated fitting allocations",
                "A partial row does not qualify.", "Find the largest whole multiple of the row size at or below the budget.")


def bitmask(rng, level):
    n = 4 + level
    costs = [rng.sample(range(1, 21), n) for _ in range(n)]
    jobs = sorted(rng.sample(range(n), 2 + level))
    states = []
    for last in jobs:
        before = [j for j in jobs if j != last]
        best = min(sum(costs[i][j] for i, j in enumerate(order)) for order in permutations(before))
        states.append((best + costs[len(jobs) - 1][last], last))
    a = min(states)[1]
    b = min((sum(costs[i][j] for i, j in enumerate(order)), order[-1]) for order in permutations(jobs))[1]
    return Case(f"A bitmask DP assigns the first popcount(mask) workers to distinct jobs whose bit is set. Its "
                f"cost matrix is {costs}, with zero-based workers and jobs. For the state with jobs {jobs} set, "
                "which job is assigned last in a minimum-cost transition? If several qualify, choose the smallest job ID.",
                f"The candidate pairs (cost after the transition, last job) are {states}. Minimize this pair in order.",
                a, b, "optimal predecessor states + exhaustive full assignments",
                "A predecessor turns off the bit of the job assigned last.",
                "Add that last worker's cost to the optimal cost of the predecessor before applying the tie rule.")


def grid(rng, level):
    rows, cols = 3 + level, 4 + level
    costs = [[rng.randrange(1, 12) for _ in range(cols)] for _ in range(rows)]
    totals = {}
    for r in range(rows):
        for c in range(cols):
            totals[r, c] = costs[r][c] + min((totals[p] for p in ((r - 1, c), (r, c - 1)) if p in totals), default=0)
    paths = []
    for down in combinations(range(rows + cols - 2), rows - 1):
        r = c = 0
        total = costs[r][c]
        for i in range(rows + cols - 2):
            r += i in down
            c += i not in down
            total += costs[r][c]
        paths.append(total)
    return Case(f"Grid entry costs are {costs}. Move only down or right from the top-left to the bottom-right cell, "
                "paying each entered cell's cost as well as the starting cell's cost. What is the minimum total cost?",
                "Build the minimum cost to reach each cell from the minima at its two possible predecessors.",
                totals[rows - 1, cols - 1], min(paths), "minimum-cost grid recurrence + complete move-sequence enumeration",
                "Entry cost is independent of the direction of arrival.",
                "At each cell, choose the cheaper available predecessor and add this cell's cost.")


def jumps(rng, level):
    xs = [rng.randrange(4) for _ in range(9 + 3 * level)]
    xs[0] = rng.randrange(1, 4)
    farthest = 0
    for i, value in enumerate(xs):
        if i > farthest:
            break
        farthest = min(len(xs) - 1, max(farthest, i + value))
    seen = {0}
    queue = deque([0])
    while queue:
        i = queue.popleft()
        new = set(range(i + 1, min(len(xs), i + xs[i] + 1))) - seen
        queue.extend(new)
        seen.update(new)
    return Case(f"Starting at index zero in {xs}, each jump moves right by any positive distance at most the "
                "current entry, staying in bounds. What is the largest zero-based index reachable in any number of jumps?",
                "Scan reachable positions from left to right. Extend the frontier using each reachable position's jump limit.",
                farthest, max(seen), "greedy reachability frontier + graph traversal",
                "You cannot use the jump range of an unreachable position.",
                "Stop at the first position beyond the current reachable frontier.")


def rolling_hash(rng, level):
    xs = rng.choices(range(5), k=9 + 4 * level)
    width = 3 + level
    base, modulus = 5, rng.choice((5, 7, 11, 13))
    target = sum(x * base ** i for i, x in enumerate(reversed(xs[:width]))) % modulus
    current = count = 0
    for i, value in enumerate(xs):
        leaving = xs[i - width] if i >= width else 0
        current = (current * base + value - leaving * base ** width) % modulus
        count += i >= width - 1 and current == target
    hashes = [sum(x * base ** j for j, x in enumerate(reversed(xs[i:i + width]))) % modulus
              for i in range(len(xs) - width + 1)]
    return Case(f"For {xs}, take every full width-{width} window with step one. Hash it as the left-to-right "
                f"base-{base} value modulo {modulus}. How many windows share the first window's hash, including that first window?",
                f"The hashes in order are {hashes}. Count occurrences of the first hash even when the window contents differ.",
                count, hashes.count(target), "rolling recurrence + per-window polynomial recomputation",
                "Equal hashes need not mean equal windows.",
                "On a slide remove the outgoing place value before adding the next digit and reducing modulo the modulus.")


def median(rng, level):
    xs = rng.sample(range(-12, 38), 7 + 2 * level)
    threshold = rng.choice(xs)
    before = 0
    b = 0
    for i, value in enumerate(xs):
        before += value <= threshold
        if i % 2 == 0:
            b += before > i // 2
    a = sum(sorted(xs[:size])[size // 2] <= threshold for size in range(1, len(xs) + 1, 2))
    return Case(f"Numbers stream in this order: {xs}. After each odd number of arrivals, report the running median. "
                f"How many reported medians are at most {threshold}?",
                "At each odd prefix, compare its middle-ranked value with the threshold.",
                a, b, "sorting odd prefixes + online rank-threshold counts",
                "Use only numbers that have arrived when reporting a median.",
                "For an odd prefix the median is at most the threshold exactly when a majority of that prefix is.")


def merge_source(rng, level):
    lists = [sorted(rng.choices(range(8), k=4 + level)) for _ in range(3 + level)]
    rank = rng.randrange(2, sum(map(len, lists)))
    frontier = [deque(row) for row in lists]
    for _ in range(rank):
        i = min((row[0], j) for j, row in enumerate(frontier) if row)[1]
        frontier[i].popleft()
    b = sorted((x, j) for j, row in enumerate(lists) for x in row)[rank - 1][1]
    return Case(f"Merge sorted lists {lists} into nondecreasing order, choosing the smaller zero-based source list ID "
                f"when equal values compete. Which list supplies the item at one-based rank {rank}?",
                "Take the smallest available head, comparing source IDs after values; replace it from the same list.",
                i, b, "frontier merge + sort of tagged multiset",
                "Track which list supplies each item, including ties.",
                "Compare only the head of each nonempty remaining list.")


def top_k(rng, level):
    capacity = 3 + level
    initial = sorted(rng.sample(range(1, 30), capacity))
    additions = rng.sample(range(1, 40), 6 + 2 * level)
    heap = initial.copy()
    a = 0
    for x in additions:
        if x > heap[0]:
            heapreplace(heap, x)
            a += 1
    history = initial.copy()
    b = 0
    for x in additions:
        b += sum(y >= x for y in history) < capacity
        history.append(x)
    return Case(f"A top-{capacity} stream retains the largest {capacity} scores. Its retained scores are {initial}; "
                f"new scores arrive as {additions}. A score equal to the current cutoff never displaces a retained score. "
                "How many arrivals displace a retained score?",
                "Compare each arrival with the current minimum in the retained heap. Replace that minimum only on a strict increase.",
                a, b, "capped heap replacement + full stream rank counts",
                "The cutoff can increase after each admission.",
                "A score displaces an entry precisely when fewer than the capacity many earlier scores are at least that score.")


def capacity(rng, level):
    loads = [rng.randrange(2, 12) for _ in range(7 + 2 * level)]
    limit = max(loads) + rng.randrange(3, 12)
    running, days = 0, 1
    for weight in loads:
        if running + weight > limit:
            days += 1
            running = 0
        running += weight
    best = [0]
    for i in range(1, len(loads) + 1):
        best.append(1 + min(best[j] for j in range(i) if sum(loads[j:i]) <= limit))
    return Case(f"With maximum daily capacity {limit}, ship loads {loads} in order without splitting any load. "
                "Each day ships a contiguous block. What is the minimum number of days?",
                "Pack the longest fitting prefix each day, preserving order.",
                days, best[-1], "greedy contiguous packing + partition dynamic programming",
                "Using less capacity on a day cannot help ship the remaining suffix faster.",
                "Close a day's load only when the next listed package would exceed capacity.")


def neighbors(rng, level, right):
    xs = rng.choices(range(2, 12), k=8 + 4 * level)
    side, adjective = ("right", "larger") if right else ("left", "smaller")
    order = range(len(xs) - 1, -1, -1) if right else range(len(xs))
    stack, a = [], 0
    for i in order:
        while stack and (stack[-1] <= xs[i] if right else stack[-1] >= xs[i]):
            stack.pop()
        a += not stack
        stack.append(xs[i])
    b = sum(not any(x < y for y in xs[i + 1:]) if right else not any(y < x for y in xs[:i])
            for i, x in enumerate(xs))
    return Case(f"In {xs}, how many positions have no strictly {adjective} value anywhere to their {side}? "
                "Count an empty side as having no qualifying value.",
                f"Scan from the {side}; discard candidates that fail the strict comparison and count empty-stack positions.",
                a, b, "strict monotone stack + exhaustive neighbor search",
                "Equal values do not count as strictly greater or strictly smaller.",
                "Check the top after removing candidates that cannot qualify.")


def windows(rng, level):
    xs = rng.choices(range(1, 19), k=9 + 4 * level)
    width = 3 + level
    threshold = rng.randrange(8, 17)
    count = 0
    last = -width
    for i, value in enumerate(xs):
        if value >= threshold:
            last = i
        if i >= width - 1 and last > i - width:
            count += 1
    b = sum(max(xs[i:i + width]) >= threshold for i in range(len(xs) - width + 1))
    return Case(f"Slide a width-{width} window along {xs}, moving one position each time and using only full windows. "
                f"How many windows have maximum at least {threshold}?",
                "A full window qualifies while it still contains the most recent entry reaching the threshold.",
                count, b, "last qualifying index + independent slice maxima",
                "Overlapping windows count separately.",
                "Expire the most recent qualifying index when it has fallen off the left edge.")


def diameter(rng, level):
    n = 6 + 2 * level
    parents = [rng.randrange(child) for child in range(1, n)]
    anchor = rng.randrange(n)
    adjacency = [[] for _ in range(n)]
    for i, parent in enumerate(parents, 1):
        adjacency[i].append(parent)
        adjacency[parent].append(i)

    def farthest(source):
        found = {source: 0}
        queue = deque([source])
        while queue:
            u = queue.popleft()
            for v in adjacency[u]:
                if v not in found:
                    found[v] = found[u] + 1
                    queue.append(v)
        return max(found, key=found.get), max(found.values())

    endpoint, _ = farthest(0)
    _, old = farthest(endpoint)
    _, from_anchor = farthest(anchor)
    a = max(old, from_anchor + 1)
    adjacency.append([anchor])
    adjacency[anchor].append(n)
    b = max(farthest(i)[1] for i in range(n + 1))
    return Case(f"A tree is rooted at node 0. Parent IDs for nodes 1 through {n - 1} are {parents}. Attach a new leaf "
                f"to existing node {anchor}. What is the new diameter in edges?",
                "An old longest path still exists. Compare its length with a longest path from the added leaf.",
                a, b, "old diameter and endpoint extension + exhaustive all-source traversal",
                "Only paths including the new leaf can increase the diameter.",
                "The longest new path using the leaf is one edge plus the farthest old distance from its attachment.")


def lca(rng, level):
    n = 8 + 2 * level
    parents = [rng.randrange(child) for child in range(1, n)]
    pairs = [tuple(rng.sample(range(n), 2)) for _ in range(5 + level)]
    target = rng.choice(parents[1:])
    children = [[] for _ in range(n)]
    for child, parent in enumerate(parents, 1):
        children[parent].append(child)

    def descendants(i):
        return {i}.union(*(descendants(child) for child in children[i]))

    components = [descendants(child) for child in children[target]]
    under = {target}.union(*components)
    a = sum(u in under and v in under and all(u not in branch or v not in branch for branch in components)
            for u, v in pairs)

    def path(i):
        yield i
        while i:
            i = parents[i - 1]
            yield i

    b = sum(next(x for x in path(u) if x in set(path(v))) == target for u, v in pairs)
    return Case(f"Node 0 is the root. The parents of nodes 1 through {n - 1}, in order, are {parents}. "
                f"Among query pairs {pairs}, how many have node {target} as their lowest common ancestor?",
                "Both endpoints must lie in the target subtree. They must be in different child branches, or one must be the target.",
                a, b, "disjoint child-subtree classification + ancestor-chain intersection",
                "A pair inside the same child branch has a lower common ancestor.",
                "Look for pairs split between branches under the target, including pairs containing the target.")


def deserialize(rng, level):
    values = rng.sample(range(1, 30), 5 + level)

    def encode(seq):
        if not seq:
            return ["#"]
        root, *rest = seq
        return [root, *encode([x for x in rest if x < root]), *encode([x for x in rest if x > root])]

    data = encode(values)
    target = rng.choice(values[1:])
    slots = [0]
    for token in data:
        depth = slots.pop()
        if token == target:
            a = depth
        if token != "#":
            slots.extend((depth + 1, depth + 1))
    candidates = values.copy()
    b = 0
    while candidates[0] != target:
        root, *rest = candidates
        candidates = [x for x in rest if (x < root) == (target < root)]
        b += 1
    return Case(f"A binary tree is serialized as preorder tokens {data}, using '#' for each missing child. "
                f"After deserializing, what is the depth in edges of the node with value {target}?",
                "Read each token into the next pending child slot. A real value creates two child slots one level deeper.",
                a, b, "preorder pending-slot decoder + original BST insertion paths",
                "A missing-child token consumes a slot without opening new ones.",
                "After the root, consume the whole left-side encoding before reading the right-side encoding.")


ALTERNATES = {
    "x_fenwick_tree": fenwick, "x_segment_tree": segment, "x_prefix_sum": prefix, "x_string_matching_kmp": kmp,
    "x_two_pointers": pairs, "x_space_time_trade_offs": memory, "x_bitmask_dp": bitmask, "x_dp_on_grids_and_trees": grid,
    "x_jump_game": jumps, "x_rolling_hash": rolling_hash, "x_median_of_stream": median, "x_merge_k_sorted": merge_source,
    "x_top_k": top_k, "x_binary_search_on_answer": capacity, "x_monotonic_stack": partial(neighbors, right=False),
    "x_next_greater_element": partial(neighbors, right=True), "x_sliding_window_max": windows,
    "x_trees_and_bst_diameter": diameter, "x_trees_and_bst_lca": lca, "x_trees_and_bst_serialization": deserialize,
}
