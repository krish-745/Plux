"""Bounded traces for algorithms and data structures shared across the tech goals."""

from collections import deque
from functools import partial
from heapq import heappop, heappush, merge, nlargest
from itertools import accumulate, combinations, permutations, product
from math import comb
from statistics import median

from bank.common import write_items
from bank.families.quick_algorithms.alternate import ALTERNATES as SECONDARY
from bank.families.quick_check import Case, generate as generate_cases

FAMILY = "quick_algorithms"


def range_sum(rng, level, structure):
    xs = rng.sample(range(2, 39), 5 + 2 * level)
    left = rng.randrange(1, 4)
    right = rng.randrange(left + 1, len(xs))
    updates = [(rng.randrange(len(xs)), rng.randrange(2, 10)) for _ in range(level + 1)] if structure != "prefix" else []
    changed = xs.copy()
    for index, count in updates:
        changed[index] += count
    a = sum(changed[left:right + 1])
    if structure == "segment":
        def visit(lo, hi):
            if lo > right or hi < left:
                return 0
            if left <= lo and hi <= right:
                return sum(xs[lo:hi + 1]) + sum(delta for i, delta in updates if lo <= i <= hi)
            mid = (lo + hi) // 2
            return visit(lo, mid) + visit(mid + 1, hi)

        b = visit(0, len(xs) - 1)
    else:
        totals = list(accumulate(xs, initial=0))
        b = totals[right + 1] - totals[left]
    operation = f" Apply these point additions in order as (index, amount): {updates}." if updates else ""
    names = {"prefix": "a prefix-sum array", "segment": "a sum segment tree"}
    steps = {
        "prefix": "Subtract the sum through the position before the left endpoint from the sum through the right endpoint.",
        "segment": "During the query, stop on fully covered tree nodes and skip disjoint nodes.",
    }
    return Case(f"Build {names[structure]} for the zero-indexed values {xs}.{operation} "
                f"What sum does an inclusive query from index {left} to index {right} return?",
                f"After any updates, the covered values are {changed[left:right + 1]}. Add those values.", a, b,
                f"array scan + {structure} query", "Identify the first and last elements included in the query.", steps[structure],
                ((sum(changed[left:right]), "This excludes the right endpoint."),
                 (sum(changed[left + 1:right + 1]), "This excludes the left endpoint."),
                 (sum(xs[left:right + 1]), "This uses the original values before point additions."),
                 (sum(changed[:right + 1]), "This returns the right prefix without subtracting the left prefix."),
                 (sum(changed[left - 1:right + 1]), "This subtracts the prefix one position too early."),
                 (sum(changed[left:]), "This includes everything from the left endpoint to the end of the array.")),
                range(0, sum(changed) + 1))


def fenwick_cell(rng, level):
    n = 8 + 4 * level
    initial = rng.sample(range(1, 18), n)
    cell = rng.choice([i for i in range(2, n + 1, 2) if i & (i - 1)])
    width = 1
    while cell % (2 * width) == 0:
        width *= 2
    position = rng.randrange(cell - width + 1, cell + 1)
    outside = rng.randrange(1, cell - width + 1)
    updates = [(position, rng.randrange(2, 12)), (outside, rng.randrange(2, 12))]
    changed = initial.copy()
    for i, delta in updates:
        changed[i - 1] += delta
    answer = sum(changed[cell - width:cell])

    tree = [0] * (n + 1)
    for source, delta in [*enumerate(initial, 1), *updates]:
        i = source
        while i <= n:
            tree[i] += delta
            i += i & -i
    return Case(f"A Fenwick sum tree is built from one-based array values {initial}. Apply point additions "
                f"(one-based position, delta) {updates}. What value is stored in internal tree cell {cell} after both additions?",
                f"Cell {cell} covers array positions {cell - width + 1} through {cell}, inclusive. Only the first update "
                "is in its block; sum the updated block.", answer, tree[cell],
                "covered block calculation + full point-update propagation",
                "An internal Fenwick cell stores a block ending at its index.",
                "The block length is the value of the index's lowest set bit.",
                ((sum(initial[cell - width:cell]), "This asks what the cell stored before either update."),
                 (sum(changed[:cell]), "This returns the full prefix ending at the cell."),
                 (changed[cell - 1], "This returns one updated array entry rather than the Fenwick block."),
                 (answer + updates[1][1], "This incorrectly propagates the outside delta into the specified cell."),
                 (sum(changed[max(0, cell - 2 * width):cell]), "This doubles the length of the block stored by the cell."),
                 (sum(changed[cell - width + 1:cell]), "This excludes the first element of the cell's block.")),
                range(1, sum(changed) + 1))


def kmp(rng, level):
    pattern = rng.choice(("aba", "aab", "bab", "abb")) + "ab"[:level]
    pieces = [rng.choice(("a", "b", pattern)) for _ in range(5 + 3 * level)]
    text = pattern + "".join(pieces)
    starts = [i for i in range(len(text)) if text.startswith(pattern, i)]
    failure = [0] * len(pattern)
    for i in range(1, len(pattern)):
        j = failure[i - 1]
        while j and pattern[i] != pattern[j]:
            j = failure[j - 1]
        failure[i] = j + (pattern[i] == pattern[j])
    j = matches = 0
    for char in text:
        while j and char != pattern[j]:
            j = failure[j - 1]
        j += char == pattern[j]
        if j == len(pattern):
            matches += 1
            j = failure[j - 1]
    return Case(f"KMP searches text `{text}` for pattern `{pattern}`. Count complete matches, including overlaps.",
                f"The prefix-function array is {failure}. Scanning from the left flags matches at zero-based starts {starts}.",
                len(starts), matches, "substring scan + KMP prefix-function trace",
                "A full match can have a suffix that starts another match.",
                "After a mismatch or full match, use the prefix function to retain the longest usable prefix.")


def pairs(rng, level):
    xs = sorted(rng.sample(range(1, 42), 8 + 4 * level))
    target = sum(rng.sample(xs, 2))
    valid = [(a, b) for a, b in combinations(xs, 2) if a + b == target]
    left, right, count = 0, len(xs) - 1, 0
    while left < right:
        total = xs[left] + xs[right]
        count += total == target
        left += total <= target
        right -= total >= target
    return Case(f"Given the sorted distinct values {xs}, how many unordered pairs of different positions sum to {target}?",
                f"Start with the two end positions and move inward according to the sum. The qualifying pairs are {valid}.",
                len(valid), count, "enumeration + two-pointer scan", "Start with the smallest and largest entries.",
                "A low sum needs a larger left value. A high sum needs a smaller right value. Move both after a match.")


def row_tradeoff(rng, level):
    rows = rng.randrange(4, 22) + 10 * level
    cols = rng.randrange(5, 25) + 10 * level
    cell = rng.choice((2, 4, 8))
    saved = (rows * cols - 2 * cols) * cell
    simulated = sum(cell for r, _ in product(range(rows), range(cols)) if r >= 2)
    return Case(f"A dynamic program fills {rows} rows of {cols} cells. Each cell takes {cell} bytes; each row uses only the "
                "previous row. Compare full-table storage with two row buffers. How many bytes do the two buffers save?",
                f"Full storage is {rows} × {cols} × {cell} bytes and two buffers take 2 × {cols} × {cell} bytes. Subtract.",
                saved, simulated, "space formula + cell enumeration", "Determine how many rows each approach retains.",
                "Multiply retained rows by their row size in bytes, then compare the two memory totals.")


def assignment(rng, level):
    n = 4 + level
    costs = [rng.sample(range(2, 32), n) for _ in range(n)]
    jobs = sorted(rng.sample(range(n), n - 1))
    target = sum(1 << job for job in jobs)
    dp = [float("inf")] * (1 << n)
    dp[0] = 0
    for mask in range(1, 1 << n):
        worker = mask.bit_count() - 1
        dp[mask] = min(dp[mask ^ (1 << job)] + costs[worker][job] for job in range(n) if mask & (1 << job))
    answer, order = min((sum(costs[i][job] for i, job in enumerate(p)), p) for p in permutations(jobs))
    return Case(f"Assign workers to distinct jobs, one each. Rows of {costs} give costs in zero-based worker and job order. "
                "In the bitmask DP, bit j (bit 0 is the least significant) means job j is assigned, and a state with k "
                f"set bits assigns the first k workers. What is the minimum cost stored at mask 0b{target:0{n}b}?",
                f"Let DP[mask] store the minimum assigning the first popcount(mask) workers. Try each set bit as their last job. "
                f"An optimal assignment sends the workers in the state to jobs {list(order)}.", answer, dp[target],
                "permutation exhaustion + bitmask dynamic programming", "Use a mask to represent the set of assigned jobs.",
                "For each set bit, try adding its cost for the current last worker to the best value of the smaller mask.")


def grid_paths(rng, level):
    rows = 3 + level
    cols = 4 + level
    y, x = rng.randrange(1, rows), rng.randrange(1, cols - 1)
    moves = rows + cols - 2
    all_paths = comb(moves, rows - 1)
    blocked = comb(y + x, y) * comb(moves - y - x, rows - 1 - y)
    dp = [[0] * cols for _ in range(rows)]
    dp[0][0] = 1
    for r, c in product(range(rows), range(cols)):
        if (r, c) != (0, 0) and (r, c) != (y, x):
            dp[r][c] = (dp[r - 1][c] if r else 0) + (dp[r][c - 1] if c else 0)
    return Case(f"A {rows}-row, {cols}-column grid has one blocked cell at zero-based (row, column) = ({y}, {x}). "
                "Move only right and down. How many paths run from the top left to the bottom right?",
                f"There are {all_paths} unrestricted paths. Paths through the blocked cell factor into a prefix and a suffix, "
                f"giving {blocked} disallowed paths. Subtract.", all_paths - blocked, dp[-1][-1],
                "binomial path decomposition + grid dynamic programming", "The blocked cell contributes no paths.",
                "Each other cell gets the total arriving from above and from the left. Start with one at the origin.",
                ((all_paths, "This includes paths through the blocked cell."),
                 (blocked, "This counts the paths to exclude.")))


def jumps(rng, level):
    xs = [rng.randint(1, 3) for _ in range(7 + 3 * level)]
    distance = [len(xs)] * len(xs)
    distance[0] = 0
    for i, cap in enumerate(xs):
        for j in range(i + 1, min(len(xs), i + cap + 1)):
            distance[j] = min(distance[j], distance[i] + 1)
    frontier, far, count = 0, 0, 0
    for i, cap in enumerate(xs[:-1]):
        far = max(far, i + cap)
        if i == frontier:
            frontier = far
            count += 1
    return Case(f"Start at index 0 of {xs}. From index i, jump forward by any distance up to the value at i. "
                "What is the minimum number of jumps to the last index?",
                f"The minimum jump counts by index are {distance}. Each reachable position can update the next positions "
                "using its count plus one.", distance[-1], count, "forward shortest-path DP + greedy jump frontiers",
                "Group positions by how many jumps it takes to reach them.",
                "Scan the positions reachable with the current jump count and record their farthest onward reach.")


def rolling_hash(rng, level):
    base, mod = rng.choice((5, 7, 11)), rng.choice((17, 29, 37))
    width = 3 + level
    xs = [rng.randint(1, 4) for _ in range(width + 1 + level)]
    last = sum(x * base ** (width - 1 - i) for i, x in enumerate(xs[-width:])) % mod
    current = 0
    for i, x in enumerate(xs):
        if i >= width:
            current -= xs[i - width] * base ** (width - 1)
        current = (current * base + x) % mod
    return Case(f"Slide a width-{width} window one position at a time across {xs}. A window’s rolling hash is its "
                f"left-to-right base-{base} value modulo {mod}. What is the hash of the last full window?",
                f"The last window contains {xs[-width:]}. The place values from left to right are "
                f"{[base ** e for e in reversed(range(width))]}. Form the weighted sum and reduce modulo {mod}.",
                last, current, "direct polynomial evaluation + rolling update", "Find the window that touches the right endpoint.",
                "Subtract the outgoing highest-place contribution, shift the remaining value, add the new value, and reduce.")


def heap_query(rng, level, mode):
    n = 7 + 4 * level
    xs = rng.sample(range(3, 97), n)
    if mode == "median":
        low, high = [], []
        for x in xs:
            heappush(low, -x)
            heappush(high, -heappop(low))
            if len(high) > len(low):
                heappush(low, -heappop(high))
        a = median(xs)
        b = -low[0]
        text = f"Numbers arrive in this order: {xs}. What is the final median?"
        work = f"The sorted stream is {sorted(xs)}. The middle entry is the median."
        step = "Balance a max-heap for the lower half and a min-heap for the upper half. The lower heap keeps the extra entry."
    elif mode == "merge":
        groups = [sorted(xs[i::3 + level]) for i in range(3 + level)]
        rank = rng.randrange(2, n)
        a, b = sorted(xs)[rank - 1], list(merge(*groups))[rank - 1]
        text = f"Merge these sorted lists in increasing order: {groups}. What is the entry at one-based rank {rank}?"
        work = f"Repeatedly remove the smallest list head. The first {rank} outputs are {sorted(xs)[:rank]}."
        step = "Keep one candidate per nonempty list. Poll the smallest and refill from the same list."
    else:
        rank = rng.randrange(2, n)
        a, b = sorted(xs, reverse=True)[rank - 1], nlargest(rank, xs)[-1]
        text = f"A stream contains these scores in arrival order: {xs}. What is the lowest score among its top {rank}?"
        work = f"Descending sorting gives {sorted(xs, reverse=True)}. Take the last score in the retained prefix."
        step = "Use a min-heap capped at the requested size. If the heap grows beyond it, discard the minimum."
        ordered = sorted(xs, reverse=True)
        wrongs = (
            (ordered[rank], "This reads the cutoff rank as a zero-based index in descending order."),
            (ordered[rank - 2], "This retains one too few scores."),
            (sorted(xs)[rank - 1], "This selects the cutoff among the smallest scores."),
            (max(xs), "This reports the best score instead of the cutoff."),
            (min(xs), "This takes the minimum over all scores instead of only the retained scores."),
        )
        return Case(text, work, a, b, "sorting + fixed-size heap",
                    "Track only values relevant to the requested rank.", step, wrongs, frozenset(xs))
    return Case(text, work, a, b, f"sort-based result + {mode} heap trace", "Track only values relevant to the requested rank.", step)


def cycle(rng, level, *, meeting=False):
    tail, loop = rng.randrange(1, 6) + level, rng.randrange(2, 7) + level
    n = tail + loop + 3
    order = [0, *rng.sample(range(1, n), tail + loop - 1)]
    links = [rng.randrange(n) for _ in range(n)]
    for current, following in zip(order, [*order[1:], order[tail]], strict=True):
        links[current] = following
    seen = {}
    i = 0
    while i not in seen:
        seen[i] = len(seen)
        i = links[i]
    a = len(seen) - seen[i]
    slow = fast = 0
    while True:
        slow, fast = links[slow], links[links[fast]]
        if slow == fast:
            break
    if meeting:
        first_round = next(turn for turn in range(1, len(order) + 1)
                           if turn >= tail and turn % loop == 0)
        answer = order[tail + (first_round - tail) % loop]
        return Case(f"The zero-based successor array is {links}. Two pointers start at node 0. Each round, advance "
                    "one by one edge and the other by two edges. At which node ID do they first meet after a round?",
                    "The pointers first coincide in the cycle, when the distance between them is a multiple of the cycle length.",
                    slow, answer, "Floyd step replay + distance congruence in generated graph",
                    "Ignore the initial shared position before either pointer moves.",
                    "Track both successors in every round, including the fast pointer's intermediate edge.")
    b = 1
    fast = links[slow]
    while fast != slow:
        fast = links[fast]
        b += 1
    return Case(f"In the zero-based successor array {links}, the value at each index is the next node ID. Start from node 0. "
                "How many nodes are in the loop found by fast and slow pointers?",
                f"The first repeated node is {i}, reached initially after {seen[i]} moves and again after {len(seen)}. "
                "Their difference is the loop length.", a, b, "visited positions + Floyd cycle-length trace",
                "After the two pointers meet, their meeting node is inside the loop.",
                "Keep one pointer at the meeting node and count steps for the other pointer to return to it.")


def capacity(rng, level):
    loads = [rng.randrange(2, 19) for _ in range(6 + 2 * level)]
    days = 2 + level

    def enough(cap):
        used, current = 1, 0
        for load in loads:
            if current + load > cap:
                used, current = used + 1, 0
            current += load
        return used <= days

    lo, hi = max(loads), sum(loads)
    while lo < hi:
        mid = (lo + hi) // 2
        if enough(mid):
            hi = mid
        else:
            lo = mid + 1
    b = min(max(sum(loads[i:j]) for i, j in zip((0, *cuts), (*cuts, len(loads))))
            for cuts in combinations(range(1, len(loads)), days - 1))
    return Case(f"Ship loads {loads} in their listed order within {days} days. Each day ships a contiguous run, without "
                "splitting a load. What is the smallest integer daily capacity?",
                f"For each capacity, pack the longest possible prefix each day. Binary search between {max(loads)} and "
                f"{sum(loads)} for the first capacity whose day count is at most {days}. The previous capacity is infeasible.",
                lo, b, "feasibility binary search + exhaustive contiguous partitions", "Feasibility is monotone in capacity.",
                "For a trial capacity, pack loads greedily in order and count the days required.")


def stack_query(rng, level, mode):
    n = 6 + 3 * level
    xs = rng.choices(range(2, 15), k=n)
    index = rng.randrange(1, n - 1)
    if mode == "window":
        w = 2 + level
        left = rng.randrange(n - w + 1)
        a = max(xs[left:left + w])
        q = deque()
        for i, x in enumerate(xs[:left + w]):
            if q and q[0] <= i - w:
                q.popleft()
            while q and xs[q[-1]] < x:
                q.pop()
            q.append(i)
        b = xs[q[0]]
        prompt = (f"Slide a window of width {w} across {xs}, starting from the left. What is the maximum in the window "
                  f"that starts at zero-based index {left}?")
        work = f"Discard indices outside the window. The active slice is {xs[left:left + w]}; take its largest entry."
        step = "Keep values in descending order in the deque and remove expired indices from the front."
        method = "slice maximum + monotone deque"
    else:
        right = mode == "greater"
        direct = (next((j for j in range(index + 1, n) if xs[j] > xs[index]), -1) if right
                  else next((j for j in range(index - 1, -1, -1) if xs[j] < xs[index]), -1))
        stack = []
        for i in (range(n - 1, index - 1, -1) if right else range(index + 1)):
            while stack and (xs[stack[-1]] <= xs[i] if right else xs[stack[-1]] >= xs[i]):
                stack.pop()
            b = stack[-1] if stack else -1
            stack.append(i)
        a = direct
        side, comparison = ("right", "larger") if right else ("left", "smaller")
        prompt = (f"In {xs}, find the zero-based index of the nearest strictly {comparison} value to the {side} "
                  f"of index {index}. Enter -1 if none exists.")
        work = f"The starting value is {xs[index]}. Walk towards the {side} and stop at the first qualifying value, if any."
        step = "Scan toward the target from the far end, popping entries that cannot qualify before recording the top."
        method = "linear neighbor scan + monotone stack"
    return Case(prompt, work, a, b, method, "Exclude positions that are outside the requested side or range.", step)


def tree(rng, level, mode):
    n = rng.randrange(6, 10) + level * 3
    parents = [rng.randrange(child) for child in range(1, n)]
    ancestors = [[0]]
    for i, parent in enumerate(parents, 1):
        ancestors.append([*ancestors[parent], i])
    if mode == "lca":
        labels = [0, *rng.sample(range(1, n), n - 1)]
        old_to_new = dict(enumerate(labels))
        new_parents = dict(sorted((labels[child], labels[parent]) for child, parent in enumerate(parents, 1)))
        x, y = rng.sample(range(1, n), 2)
        u, v = labels[x], labels[y]
        paths = [[old_to_new[i] for i in ancestors[node]] for node in (x, y)]
        a = [left for left, right in zip(*paths) if left == right][-1]
        children = [[] for _ in range(n)]
        for child, parent in new_parents.items():
            children[parent].append(child)
        def search(node):
            hits = int(node in (u, v))
            found = None
            for child in children[node]:
                count, candidate = search(child)
                hits += count
                if candidate is not None:
                    found = candidate
            return hits, found if found is not None else node if hits == 2 else None
        b = search(0)[1]
        question = f"What is the node ID of the lowest common ancestor of nodes {u} and {v}?"
        work = f"The root paths are {paths[0]} and {paths[1]}. Keep their last common node."
        step = "Compare the paths from the root in order. Labels do not indicate depth."
        method = "common root-path prefix + bottom-up subtree membership search"
        parents = list(new_parents.values())
    else:
        def length(u, v):
            return len(ancestors[u]) + len(ancestors[v]) - 2 * len(set(ancestors[u]) & set(ancestors[v]))

        a, endpoint, other = max((length(u, v), u, v) for u, v in combinations(range(n), 2))
        children = [[] for _ in range(n)]
        for i, parent in enumerate(parents, 1):
            children[parent].append(i)
        heights = [0] * n
        b = 0
        for u in reversed(range(n)):
            lengths = sorted((1 + heights[v] for v in children[u]), reverse=True)
            heights[u] = next(iter(lengths), 0)
            b = max(b, sum(lengths[:2]))
        question = "What is the diameter, measured in edges?"
        work = ("Compute child heights bottom-up and combine the two largest branches at each node. "
                f"One maximizing path has endpoints {endpoint} and {other}.")
        step = "A longest path passing through a node joins its two deepest distinct child branches when both exist."
        method = "all-pairs root-path distances + bottom-up heights"
    return Case(f"Root a tree at node 0. The parents of nodes 1 through {n - 1}, in order, are {parents}. {question}",
                work, a, b, method, "Use the parent pointers to establish which nodes share paths.", step)


def serialization(rng, level):
    n = rng.randrange(5, 9) + 2 * level
    values = rng.sample(range(1, 40), n)

    def encoding(seq):
        if not seq:
            return [None]
        root, *tail = seq
        return [root, *encoding([x for x in tail if x < root]), *encoding([x for x in tail if x > root])]

    data = encoding(values)
    index = rng.choice([i for i, x in enumerate(data) if x is not None])

    root = [values[0], None, None]
    for value in values[1:]:
        node = root
        while True:
            child = 1 if value < node[0] else 2
            if node[child] is None:
                node[child] = [value, None, None]
                break
            node = node[child]

    def iterative(root):
        stack = [root]
        output = []
        while stack:
            node = stack.pop()
            if node is None:
                output.append(None)
            else:
                val, left, right = node
                output.append(val)
                stack.extend((right, left))
        return output

    written = ["#" if x is None else x for x in data]
    return Case(f"Insert {values} into an empty BST in that order. Serialize with preorder traversal, emitting `#` for every "
                f"missing child. A node value is at zero-based token index {index}. What is that value?",
                f"Split insertions at each root into its left and right subtrees. The token stream is {written}. Index into it "
                "with the missing-child tokens included.", data[index], iterative(root)[index],
                "recursive BST partition + iterative insertion and stack serialization", "Preorder emits the root first.",
                "After each value, emit the entire left subtree before the right subtree, including each missing child.")


def sudoku(rng, level, *, count=False):
    labels = rng.sample(range(1, 5), 4)
    original = tuple(tuple(labels[(r * 2 + r // 2 + c) % 4] for c in range(4)) for r in range(4))
    missing = set(rng.sample(list(product(range(4), repeat=2)), 4 + 2 * level))
    target = min(missing)
    puzzle = [[0 if (r, c) in missing else original[r][c] for c in range(4)] for r in range(4)]
    digits = {1, 2, 3, 4}
    blanks = sorted(missing)

    def solve(i):
        if i == len(blanks):
            yield puzzle[target[0]][target[1]]
            return
        r, c = blanks[i]
        used = set(puzzle[r]) | {row[c] for row in puzzle}
        used |= {puzzle[y][x] for y in range(r // 2 * 2, r // 2 * 2 + 2)
                 for x in range(c // 2 * 2, c // 2 * 2 + 2)}
        for value in digits - used:
            puzzle[r][c] = value
            yield from solve(i + 1)
        puzzle[r][c] = 0

    solutions = list(solve(0))
    rows = [[p for p in permutations(range(1, 5)) if all(not clue or clue == value for clue, value in zip(row, p))]
            for row in puzzle]
    checked = [board[target[0]][target[1]] for board in product(*rows)
            if all(len(set(col)) == 4 for col in zip(*board))
            and all(len({board[y][x] for y in (r, r + 1) for x in (c, c + 1)}) == 4
                    for r, c in product((0, 2), repeat=2))]
    if count:
        return Case(f"A 4 × 4 Sudoku has clues {puzzle}, with zero for a blank. Every row, column and aligned "
                    "2 × 2 box must contain digits 1 through 4, once each. How many complete boards satisfy the clues?",
                    "Backtrack through the blanks and count every branch that reaches a complete legal board.",
                    len(solutions), len(checked), "cell backtracking + row-permutation board enumeration",
                    "One valid completion does not establish uniqueness.",
                    "Try every still-legal digit at each blank and add the completions from all branches.")
    return Case(f"Solve this 4 × 4 Sudoku, with zeros for blanks: {puzzle}. Each row, column and aligned 2 × 2 box "
                f"must contain the digits 1–4 once each. What is the largest possible digit at zero-based row "
                f"{target[0]}, column {target[1]}, among all completions?",
                "Try legal digits at the target in descending order. For each, backtrack through the other blanks and "
                "discard any branch whose next blank has no legal digit. Keep the first value with a full completion.",
                max(solutions), max(checked), "cell constraint backtracking + row permutation exhaustion",
                "A blank’s candidates must be missing from its row, column and box.",
                "Try target candidates from largest to smallest and reject a choice if every completion of it fails.",
                tuple((value, "This is not the largest digit that allows a full legal completion.") for value in sorted(digits)))


BUILDERS = {
    "x_fenwick_tree": fenwick_cell, "x_segment_tree": partial(range_sum, structure="segment"),
    "x_prefix_sum": partial(range_sum, structure="prefix"), "x_string_matching_kmp": kmp, "x_two_pointers": pairs,
    "x_space_time_trade_offs": row_tradeoff, "x_bitmask_dp": assignment, "x_dp_on_grids_and_trees": grid_paths,
    "x_jump_game": jumps, "x_rolling_hash": rolling_hash,
    "x_median_of_stream": partial(heap_query, mode="median"), "x_merge_k_sorted": partial(heap_query, mode="merge"),
    "x_top_k": partial(heap_query, mode="top"), "x_fast_and_slow_pointers": cycle, "x_binary_search_on_answer": capacity,
    "x_monotonic_stack": partial(stack_query, mode="smaller"), "x_next_greater_element": partial(stack_query, mode="greater"),
    "x_sliding_window_max": partial(stack_query, mode="window"), "x_trees_and_bst_diameter": partial(tree, mode="diameter"),
    "x_trees_and_bst_lca": partial(tree, mode="lca"), "x_trees_and_bst_serialization": serialization,
    "x_recursion_and_backtracking_sudoku": sudoku,
}


ALTERNATES = {
    **SECONDARY, "x_fast_and_slow_pointers": partial(cycle, meeting=True),
    "x_recursion_and_backtracking_sudoku": partial(sudoku, count=True),
}


def generate(seed=0):
    return generate_cases(FAMILY, BUILDERS, ALTERNATES, seed)


if __name__ == "__main__":
    write_items(FAMILY, generate())
