"""Code-keyed algorithm questions for the AI engineer skill graph."""
from heapq import heappop, heappush
from random import Random

from bank.families.cs_automata.gen import clamp, run_family
from bank.common import write_items

FAMILY = "ai_units1"
LEVELS = ("easy_num", "easy_mcq", "medium_num", "medium_mcq", "hard_num", "hard_mcq")


def _data(rng, kind, lo=4, hi=8):
    level = kind.split("_")[0]
    n = {"easy": 5, "medium": 9, "hard": 14}[level]
    return [rng.randint(lo, hi) for _ in range(n)]


def _parts(kind, concept=2):
    level = kind.split("_")[0]
    return {"concepts": concept if level == "easy" else min(4, concept + (level == "hard")),
            "length": {"easy": 1, "medium": 2, "hard": 4}[level],
            "insight": {"easy": 1, "medium": 2, "hard": 3}[level],
            "calculation": {"easy": 2, "medium": 3, "hard": 4}[level]}


def _spec(text, answer, parts, by, solution, wrongs, tol=0):
    return dict(text=text, answer=answer, parts=parts, by=by, solution=solution, wrongs=wrongs, tol=tol)


def build_prefix(rng, kind, _):
    a = _data(rng, kind, -5, 12)
    l = rng.randrange(0, len(a) // 2)
    r = rng.randrange(max(l + 1, len(a) // 2), len(a))
    total = sum(a[l:r + 1])
    prefix = [0]
    for x in a:
        prefix.append(prefix[-1] + x)
    checked = prefix[r + 1] - prefix[l]
    assert total == checked
    return _spec(f"For the array {a}, what is the inclusive range sum from index {l} through index {r}?",
                 total, _parts(kind), "direct sum vs prefix subtraction", f"Subtract the prefix before index {l} from the prefix through index {r}: {checked}.",
                 [(sum(a[l:r]), "Stops before including the right endpoint."), (sum(a[l + 1:r + 1]), "Starts one index too late."),
                  (total + a[l], "Includes the left endpoint twice."), (total + a[r], "Includes the right endpoint twice.")])


def build_kadane(rng, kind, _):
    a = _data(rng, kind, -9, 11)
    best = cur = a[0]
    for x in a[1:]:
        cur = max(x, cur + x)
        best = max(best, cur)
    brute = max(sum(a[i:j]) for i in range(len(a)) for j in range(i + 1, len(a) + 1))
    assert best == brute
    return _spec(f"What is the largest sum of any nonempty contiguous subarray of {a}?",
                 best, _parts(kind, 3), "Kadane recurrence vs interval enumeration", f"At each value, keep the better of starting fresh or extending the prior segment; the maximum is {best}.",
                 [(max(a), "Chooses only the largest single element."), (sum(a), "Adds the entire array, even across a harmful segment."),
                  (best - 1, "Misses one unit in the best interval."), (best + min(a), "Extends the best interval by a negative value.")])


def build_two(rng, kind, _):
    a = sorted(set(_data(rng, kind, 0, 18)))
    target = rng.randint(8, 22)
    left, right, count = 0, len(a) - 1, 0
    while left < right:
        s = a[left] + a[right]
        if s == target:
            count += 1
            left += 1
            right -= 1
        elif s < target:
            left += 1
        else:
            right -= 1
    brute = sum(a[i] + a[j] == target for i in range(len(a)) for j in range(i + 1, len(a)))
    assert count == brute
    return _spec(f"The values {a} are sorted and distinct. How many index pairs i < j have a[i] + a[j] = {target}?",
                 count, _parts(kind), "two-pointer scan vs all pairs", f"Move the left pointer up when the sum is too small and the right pointer down when too large; {count} pairs match.",
                 [(count + 1, "Counts one pair whose sum differs from the target."), (max(0, count - 1), "Misses one matching pair."),
                  (len(a) - count, "Confuses unmatched positions with matching pairs."), (0, "Assumes no pair can be counted.")])


def build_window(rng, kind, _):
    a = _data(rng, kind, -4, 13)
    k = {"easy": 2, "medium": 3, "hard": 5}[kind.split("_")[0]]
    sums = [sum(a[i:i + k]) for i in range(len(a) - k + 1)]
    rolling = sum(a[:k])
    best = rolling
    for i in range(k, len(a)):
        rolling += a[i] - a[i - k]
        best = max(best, rolling)
    assert best == max(sums)
    return _spec(f"For {a}, what is the maximum sum of any contiguous window of exactly {k} values?",
                 best, _parts(kind), "rolling window vs recomputed windows", f"Slide the window by adding its new value and removing its old first value. The maximum sum is {best}.",
                 [(max(a), "Returns the largest element instead of a window sum."), (sum(a[:k]), "Uses only the first window."),
                  (best + a[0], "Fails to remove the outgoing value."), (best - 1, "Undercounts the best window by one.")])


def build_nge(rng, kind, _):
    a = _data(rng, kind, -5, 15)
    i = rng.randrange(len(a) - 1)
    stack, out = [], [-1] * len(a)
    for j, x in enumerate(a):
        while stack and a[stack[-1]] < x:
            out[stack.pop()] = x
        stack.append(j)
    answer = out[i]
    brute = next((x for x in a[i + 1:] if x > a[i]), -1)
    assert answer == brute
    return _spec(f"In {a}, give the next strictly greater value to the right of index {i}; use -1 if none exists.",
                 answer, _parts(kind), "monotonic stack vs rightward scan", f"The first later value larger than {a[i]} is {answer}; if none occurs, the result is -1.",
                 [(a[i], "Returns the current value instead of a strictly greater later value."), (a[i] + 1, "Uses the next integer, not a value from the array."),
                  (-1 if answer != -1 else max(a), "Treats an existing next-greater value as absent, or vice versa."), (answer - 1, "Chooses a value below the actual next-greater value.")])


def build_histogram(rng, kind, _):
    h = _data(rng, kind, 0, 9)
    stack, best = [], 0
    for i, height in enumerate(h + [0]):
        start = i
        while stack and stack[-1][1] > height:
            j, old = stack.pop()
            best = max(best, old * (i - j))
            start = j
        stack.append((start, height))
    brute = max((min(h[i:j]) * (j - i) for i in range(len(h)) for j in range(i + 1, len(h) + 1)), default=0)
    assert best == brute
    return _spec(f"Histogram bar heights are {h}, with width 1 each. What is the largest rectangle area under consecutive bars?",
                 best, _parts(kind, 3), "increasing stack vs all intervals", f"For each possible span, its limiting height is the shortest bar; the largest area is {best}.",
                 [(max(h), "Uses the tallest bar's height without its full width."), (sum(h), "Adds bar heights instead of finding a rectangle."),
                  (best + 1, "Overstates the best rectangle by one."), (max(0, best - 1), "Undercounts the best rectangle by one.")])


def build_topk(rng, kind, _):
    a = _data(rng, kind, -12, 20)
    k = {"easy": 1, "medium": 3, "hard": 5}[kind.split("_")[0]]
    heap = []
    for x in a:
        heappush(heap, x)
        if len(heap) > k:
            heappop(heap)
    answer = heap[0]
    check = sorted(a, reverse=True)[k - 1]
    assert answer == check
    return _spec(f"For {a}, what is the {k}{'st' if k == 1 else 'rd' if k == 3 else 'th'} largest value?",
                 answer, _parts(kind), "size-k min-heap vs descending sort", f"Keep the k largest values in a min-heap; its root is the kth largest, {answer}.",
                 [(max(a), "Returns the largest value regardless of the requested rank."), (min(a), "Returns the smallest value."),
                  (answer + 1, "Moves one above the value at the requested rank."), (answer - 1, "Moves one below the value at the requested rank.")])


def build_merge(rng, kind, _):
    n = {"easy": 2, "medium": 3, "hard": 5}[kind.split("_")[0]]
    rows = [sorted(rng.sample(range(-15, 30), 4)) for _ in range(n)]
    merged = sorted(x for row in rows for x in row)
    heap = [(row[0], i, 0) for i, row in enumerate(rows)]
    import heapq
    heapq.heapify(heap)
    stream = []
    while heap:
        x, r, j = heappop(heap)
        stream.append(x)
        if j + 1 < len(rows[r]):
            heappush(heap, (rows[r][j + 1], r, j + 1))
    index = rng.randrange(len(merged))
    assert stream == merged
    return _spec(f"Merge these sorted lists: {rows}. What value is at zero-based index {index} in the merged order?",
                 stream[index], _parts(kind, 3), "k-way min-heap vs flatten and sort", f"Repeatedly take the smallest current list head and advance that list; index {index} contains {stream[index]}.",
                 [(stream[max(0, index - 1)], "Returns the preceding merged element."), (stream[min(len(stream)-1, index+1)], "Returns the following merged element."),
                  (merged[-1], "Returns the largest element rather than the requested position."), (merged[0], "Returns the smallest element rather than the requested position.")])


def build_capacity(rng, kind, _):
    weights = _data(rng, kind, 1, 12)
    days = {"easy": 3, "medium": 4, "hard": 5}[kind.split("_")[0]]
    def needed(cap):
        used, d = 0, 1
        for w in weights:
            if used + w > cap:
                d, used = d + 1, 0
            used += w
        return d
    lo, hi = max(weights), sum(weights)
    left, right = lo, hi
    while left < right:
        mid = (left + right) // 2
        if needed(mid) <= days:
            right = mid
        else:
            left = mid + 1
    answer = left
    linear = next(c for c in range(lo, hi + 1) if needed(c) <= days)
    assert answer == linear
    return _spec(f"Packages with weights {weights} must ship in order within {days} days. What is the minimum integer capacity per day?",
                 answer, _parts(kind, 3), "binary search on monotone feasibility vs linear capacity scan", f"Feasibility changes from false to true as capacity rises; the first feasible capacity is {answer}.",
                 [(max(weights), "Uses only the heaviest package and ignores the day limit."), (sum(weights), "Uses the capacity that ships everything in one day."),
                  (answer + 1, "Returns a feasible capacity above the minimum."), (max(0, answer - 1), "Returns a capacity below the feasible boundary.")])


def build_subsets(rng, kind, _):
    a = _data(rng, kind, -7, 10)
    target = rng.randint(-10, 18)
    count = 0
    for mask in range(1 << len(a)):
        if sum(a[i] for i in range(len(a)) if mask >> i & 1) == target:
            count += 1
    ways = {0: 1}
    for x in a:
        for s, c in list(ways.items()):
            ways[s + x] = ways.get(s + x, 0) + c
    check = ways.get(target, 0)
    assert count == check
    return _spec(f"How many subsets of the indexed values {a} have sum exactly {target}? Treat equal values at different indices as distinct choices.",
                 count, _parts(kind, 3), "bitmask enumeration vs running sum-count table", f"Visit each include-or-exclude choice once and count those whose selected values sum to {target}: {count}.",
                 [(2 ** len(a), "Counts every subset without checking its sum."), (count + 1, "Counts one extra subset."),
                  (max(0, count - 1), "Misses one qualifying subset."), (0, "Assumes the target cannot be made.")])


def build_cycle(rng, kind, _):
    n = {"easy": 7, "medium": 12, "hard": 18}[kind.split("_")[0]]
    entry = rng.randrange(1, n - 1)
    nxt = list(range(1, n)) + [entry]
    slow = fast = 0
    steps = 0
    while True:
        slow, fast, steps = nxt[slow], nxt[nxt[fast]], steps + 1
        if slow == fast:
            break
    brute = 1
    while True:
        slow_check = 0
        fast_check = 0
        for _ in range(brute):
            slow_check = nxt[slow_check]
        for _ in range(2 * brute):
            fast_check = nxt[fast_check]
        if slow_check == fast_check:
            break
        brute += 1
    assert slow == fast and steps == brute
    return _spec(f"A linked structure has one next pointer per node; the entry at index i gives that node's next index: {nxt}. Starting both pointers at node 0, how many rounds until a one-step slow pointer and a two-step fast pointer first meet?",
                 steps, _parts(kind, 3), "Floyd pointer simulation vs explicit pointer rounds", f"Advance the slow pointer once and the fast pointer twice per round; the first shared node appears after {steps} rounds.",
                 [(steps + 1, "Counts one extra pointer round."), (max(1, steps - 1), "Stops one round before the first meeting."),
                  (entry, "Confuses the cycle entry index with meeting time."), (n - entry, "Uses the cycle length instead of the first meeting time.")])


SKILLS = {
    "x_prefix_sum": (build_prefix, LEVELS),
    "x_kadane_s_algorithm": (build_kadane, LEVELS),
    "x_two_pointers": (build_two, LEVELS),
    "x_sliding_window_max": (build_window, LEVELS),
    "x_next_greater_element": (build_nge, LEVELS),
    "x_monotonic_stack": (build_histogram, LEVELS),
    "x_top_k": (build_topk, LEVELS),
    "x_merge_k_sorted": (build_merge, LEVELS),
    "x_binary_search_on_answer": (build_capacity, LEVELS),
    "x_recursion_and_backtracking_subsets": (build_subsets, LEVELS),
    "x_fast_and_slow_pointers": (build_cycle, LEVELS),
}

HINTS = {
    "x_prefix_sum": ("Use the accumulated total before and after the requested range.", "Form cumulative totals from left to right. Subtract the total before the left endpoint from the total through the right endpoint."),
    "x_kadane_s_algorithm": ("At each value, compare extending the current segment with starting a new one.", "Scan once, tracking the best segment ending here and the best segment seen anywhere. A negative running segment should not be carried when starting fresh is better."),
    "x_two_pointers": ("Use the sorted order to decide which endpoint to move.", "Compare the sum at both ends with the target. If it is too small, advance the left index; if too large, retreat the right index; record a match and move inward."),
    "x_sliding_window_max": ("Reuse the previous window total when moving one position.", "Compute the first window, then add the entering value and subtract the value just outside the new window. Track the largest total."),
    "x_next_greater_element": ("Scan to the right until the first strictly larger value.", "Compare later values in their original order. The first one greater than the value at the given index is the answer; use the specified sentinel if no such value exists."),
    "x_monotonic_stack": ("A short bar limits the rectangle that can span across it.", "Maintain increasing heights. When a lower bar arrives, pop taller bars and compute each popped height's widest span using the current index and the new stack top."),
    "x_top_k": ("Keep only the requested number of largest values while scanning.", "Maintain a min-heap of size k. Remove its smallest value whenever the heap grows beyond k; the heap root is the kth largest."),
    "x_merge_k_sorted": ("Only the current first unused value from each list can be next.", "Place each nonempty list head in a min-heap. Repeatedly remove the smallest, append it, and insert the next value from that same list."),
    "x_binary_search_on_answer": ("The capacity predicate changes monotonically as capacity increases.", "For a trial capacity, greedily fill each day in order and count days. Binary search for the first capacity whose day count is within the limit."),
    "x_recursion_and_backtracking_subsets": ("Each indexed value has an include choice and an exclude choice.", "Enumerate all include-or-exclude decisions, sum the chosen values for each subset, and count exactly those matching the target. Equal values at different indices remain separate choices."),
    "x_fast_and_slow_pointers": ("Advance the two pointers at different speeds and compare their nodes.", "In each round move the slow pointer once and the fast pointer twice. Stop at their first common node and count completed rounds."),
}


def build(seed=0):
    # The shared harness accepts two items per band; six level/style kinds give the required mix.
    import bank.families.cs_automata.gen as harness
    old = harness.QUOTA
    harness.QUOTA = 2
    try:
        hints = {(skill, kind): HINTS[skill] for skill, (_, kinds) in SKILLS.items() for kind in kinds}
        return run_family(FAMILY, SKILLS, seed, hints)
    finally:
        harness.QUOTA = old


def generate(seed=0):
    return [item for item, _ in build(seed)]


if __name__ == "__main__":
    write_items(FAMILY, generate())
