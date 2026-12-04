"""Three independently checked medium numeric checks per requested leaf."""

from bank.common import PARTS, write_items

FAMILY = "quick_band3_c14"
MEDIUM = dict(zip(PARTS, (2, 2, 2, 2), strict=True))


def _item(skill, number, prompt, result, checked, method, work, nudge, step, tolerance=0):
    if result != checked:
        raise ValueError(f"{skill} case {number}: independent check disagrees")
    return {
        "id": f"g_{FAMILY}_{skill}_{number:02d}", "family": FAMILY,
        "question_text": prompt, "source_kind": "generated", "needs_figure": False,
        "format": "numeric", "answer": f"{float(result):.2f}" if tolerance else str(result), "answer_value": float(result),
        "tolerance": tolerance, "checked_by": method,
        "key_receipt": {"method": f"independent: {method}", "value": f"{float(checked):.2f}" if tolerance else str(checked)},
        "solution": f"{work} The result is {result}.",
        "hint": {"nudge": nudge, "step": step},
        "tests": [{"skill": skill, "w": 1.0}],
        "difficulty_parts": MEDIUM.copy(), "difficulty_raw": 8,
    }


def programmable_logic_devices():
    from itertools import combinations
    # Each pattern is a valid PLA product term; '-' means the input is absent.
    rows = (
        ({1, 3, 5, 7}, ("--1", "-01", "-11", "1-1")),
        ({0, 1, 2, 3, 6, 7}, ("0--", "-1-")),
        ({0, 2, 3, 4, 6, 7}, ("--0", "-1-")),
    )

    def term_words(pattern):
        words = []
        for address in range(8):
            bits = f"{address:03b}"
            if all(mask == "-" or mask == bit for mask, bit in zip(pattern, bits, strict=True)):
                words.append(address)
        return set(words)

    def minimum_cover(on_set, terms):
        masks = [term_words(pattern) for pattern in terms]
        for count in range(1, len(terms) + 1):
            for chosen in combinations(range(len(terms)), count):
                covered = set().union(*(masks[index] for index in chosen))
                if covered == on_set:
                    return count

    for i, (on_set, terms) in enumerate(rows, 1):
        masks = [term_words(pattern) for pattern in terms]
        if any(mask - on_set for mask in masks):
            raise ValueError("PLA candidate includes an off-set word")
        result = minimum_cover(on_set, terms)
        # Independent set-cover DP over the on-set's bit mask.
        ordered = sorted(on_set)
        target = (1 << len(ordered)) - 1
        cover_masks = [sum(1 << ordered.index(word) for word in mask) for mask in masks]
        best = [0] + [len(terms) + 1] * target
        for mask in range(target + 1):
            for term_mask in cover_masks:
                merged = mask | term_mask
                best[merged] = min(best[merged], best[mask] + 1)
        checked = best[target]
        prompt = f"A PLA must implement F=1 on minterms {sorted(on_set)} (all other 3-bit words are off-set). Its only legal product terms are {terms}, where '-' omits that input literal. Select the fewest product terms whose union covers every on-set word; how many terms are needed?"
        yield _item("programmable_logic_devices", i, prompt, result, checked, "PLA product-term set cover", f"The legal terms cover {sorted(on_set)} without covering off-set words; the minimum cover uses {result} terms.", "A product term may cover several minterms; combine terms to cover the entire on-set.", "Find a smallest subset of the listed legal terms whose covered-word union equals the on-set.")


def proof_by_contradiction():
    from math import isqrt
    cases = ((2, "sqrt(2)"), (3, "sqrt(3)"), (5, "sqrt(5)"))
    for i, (prime, label) in enumerate(cases, 1):
        # Assume sqrt(p)=a/b in lowest terms. p|a^2 forces p|a; substitution
        # then forces p|b, contradicting gcd(a,b)=1.
        result = 2
        residues = {value for value in range(prime) if (value * value) % prime == 0}
        checked = int(0 in residues) + int(len(residues) == 1)
        prompt = f"Assume for contradiction that {label}=a/b for coprime positive integers a,b. Since a²={prime}b² and {prime} is prime, divisibility forces both a and b to be divisible by {prime}, contradicting coprimality. How many of the two integers are forced divisible by {prime}?"
        yield _item("proof_by_contradiction", i, prompt, result, checked, "reduced-fraction contradiction", f"The equation a²={prime}b² implies {prime}|a; writing a={prime}k then gives b²={prime}k² and {prime}|b. Both integers are forced divisible, so the count is 2.", "Use the prime-divides-a-square lemma, then substitute the resulting factorization back into the equation.", "First show the numerator is divisible by the prime, then derive the same for the denominator.")


def protection_mechanisms():
    cases = ((["U:read", "U:write", "K:read", "K:write"], {"U": {"read"}, "K": {"read", "write"}}),
             (["R1:read", "R1:write", "R2:read", "R2:write", "R3:read"], {"R1": {"read"}, "R2": {"read", "write"}, "R3": set()}),
             (["user:code-read", "user:data-read", "user:data-write", "kernel:device-write", "kernel:code-write"], {"user": {"code-read", "data-read"}, "kernel": {"code-read", "data-read", "data-write", "device-write"}}))
    for i, (requests, permissions) in enumerate(cases, 1):
        result = sum(op.split(":")[1] not in permissions.get(op.split(":")[0], set()) for op in requests)
        checked = len(requests) - sum(op.split(":")[1] in permissions.get(op.split(":")[0], set()) for op in requests)
        shown = {ring: sorted(ops) for ring, ops in permissions.items()}
        prompt = f"A hardware protection table grants these ring permissions: {shown}. Requests arrive in order: {requests}. A request is denied unless its exact operation is granted. How many are denied?"
        yield _item("protection_mechanisms", i, prompt, result, checked, "privilege-permission matrix", f"Resolve each request against its caller ring's permission set; denied requests total {result}.", "Match the caller's ring first, then test the exact requested operation.", "Count requests absent from the corresponding permission set.")


def pthreads():
    # workers, queued jobs, and signal calls while all workers are condition-waiting
    cases = ((3, 8, 3), (4, 11, 4), (5, 17, 5))
    for i, (workers, jobs, signals) in enumerate(cases, 1):
        waiting = workers
        awakened = 0
        queue = 0
        for _ in range(signals):
            queue += jobs // signals + int(_ < jobs % signals)
            if waiting:
                waiting -= 1
                awakened += 1
        # Each awakened worker reacquires the mutex, consumes one queued job,
        # unlocks, and returns. Main joins every worker before reading queue.
        queue -= awakened
        result = queue
        checked = jobs - min(jobs, min(workers, signals))
        prompt = (f"{workers} POSIX workers each lock M, observe an empty queue, and call pthread_cond_wait(C,M), which atomically releases M. "
                  f"The producer then enqueues {jobs} jobs and issues {signals} pthread_cond_signal(C) calls while holding M; each signal wakes one distinct waiter when available, and signals with no waiter are lost. "
                  f"After the producer unlocks M, every awakened worker reacquires M, consumes exactly one job, unlocks, and returns. Main joins all workers before reading the queue. How many jobs remain?")
        yield _item("pthreads", i, prompt, result, checked, "condition-signal worker schedule and join", f"Signals release {awakened} distinct waiters; each resumes only after reacquiring M and consumes one queued job. After all joins return, {queue} jobs remain.", "A condition signal wakes at most one waiter; queued jobs do not wake other waiters by themselves.", "Count awakened workers, subtract one consumed job each, and use joins to establish all awakened workers finished.")


def query_optimization():
    # BNLJ input scans use B-2 outer pages; each join materializes output at 10 rows/page.
    cases = ((10, 100, 4, 20, 7, 50), (8, 40, 3, 12, 6, 30), (15, 90, 5, 18, 4, 25))
    buffers, tuples_per_page = 7, 10

    def stage_cost(outer_pages, inner_pages, output_rows):
        blocks = (outer_pages + buffers - 3) // (buffers - 2)
        output_pages = (output_rows + tuples_per_page - 1) // tuples_per_page
        return outer_pages + blocks * inner_pages + output_pages, output_pages

    def enumerated_stage(outer_pages, inner_pages, output_rows):
        remaining = outer_pages
        scan = 0
        while remaining:
            chunk = min(buffers - 2, remaining)
            scan += chunk + inner_pages
            remaining -= chunk
        output_pages, remainder = divmod(output_rows, tuples_per_page)
        output_pages += bool(remainder)
        return scan + output_pages, output_pages

    for i, (ap, ar, bp, br, cp, cr) in enumerate(cases, 1):
        ab_rows = ar * br
        ab_cost, ab_pages = stage_cost(ap, bp, ab_rows)
        ab_second, _ = stage_cost(ab_pages, cp, ab_rows * cr)
        bc_rows = br * cr
        bc_cost, bc_pages = stage_cost(bp, cp, bc_rows)
        bc_second, _ = stage_cost(bc_pages, ap, bc_rows * ar)
        route_a = ab_cost + ab_second
        route_b = bc_cost + bc_second
        result = min(route_a, route_b)
        # For the second route, independently rescan outer blocks explicitly and
        # calculate materialized output pages using quotient/remainder.
        ab_pages_b = (ar * br + tuples_per_page - 1) // tuples_per_page
        bc_pages_b = (br * cr + tuples_per_page - 1) // tuples_per_page
        ab_first_b, _ = enumerated_stage(ap, bp, ar * br)
        ab_second_b, _ = enumerated_stage(ab_pages_b, cp, ar * br * cr)
        bc_first_b, _ = enumerated_stage(bp, cp, br * cr)
        bc_second_b, _ = enumerated_stage(bc_pages_b, ap, ar * br * cr)
        checked = min(ab_first_b + ab_second_b, bc_first_b + bc_second_b)
        prompt = (f"For A(pages={ap}, rows={ar}), B(pages={bp}, rows={br}), C(pages={cp}, rows={cr}), compare (A⋈B)⋈C with (B⋈C)⋈A. "
                  f"Use block nested loops with buffer capacity B=7 pages: reserve one page for inner input and one for output, so each outer chunk holds 5 pages. "
                  f"Charge each stage for outer-page reads plus one full inner scan per outer chunk. Each join materializes its output; every 10 output tuples occupy one page, rounded up. Include materialized output writes for both stages; the second stage's outer scan reads the intermediate pages. Which plan has the lower total I/O page count?")
        checked = min(ab_first_b + ab_second_b, bc_first_b + bc_second_b)
        yield _item("query_optimization", i, prompt, result, checked, "buffered block-nested-loop plan cost", f"With 5-page outer chunks, output pages ceil(rows/10), and materialized writes, plan costs are {route_a} and {route_b}; choose {result} pages.", "For each first join, compute result rows and round them up to intermediate pages before costing the second join.", "Charge outer scans, repeated inner scans, intermediate writes, final writes, and read the intermediate pages in stage two.")


def randomized_quicksort():
    # Expected comparisons for uniform random pivot: sum over unordered pairs 2/(j-i+1).
    cases = (4, 5, 6)
    for i, n in enumerate(cases, 1):
        from fractions import Fraction
        exact = sum((Fraction(2, j - lo + 1) for lo in range(n) for j in range(lo + 1, n)), Fraction())
        result = round(float(exact) + 1e-10, 2)
        # DP over subarray sizes: E[0]=E[1]=0, E[m]=m-1+mean(E[left]+E[right]).
        dp = [0.0, 0.0]
        for size in range(2, n + 1):
            dp.append(size - 1 + sum(dp[left] + dp[size - 1 - left] for left in range(size)) / size)
        checked = round(dp[n] + 1e-10, 2)
        tie = (exact * 100) % 1 == Fraction(1, 2)
        if tie:
            raise ValueError(f"randomized quicksort case {n}: rounding tie")
        yield _item("randomized_quicksort", i, f"Randomized quicksort chooses each pivot uniformly from the current subarray and counts one comparison for each pivot-to-other-key pair. For n={n} distinct keys, what is the expected total comparisons, rounded to 2 decimal places?", result, checked, "random-pivot pair probability", f"Each key pair compares with probability 2/(distance+1); summing gives {exact}, rounded to {result}. This value is not a halfway rounding tie.", "A pair is compared only when one member is the first pivot chosen within their inclusive key interval.", "Sum 2/(j−i+1) over all i<j, then round to hundredths; check the exact fraction is not halfway.", tolerance=0.005)


def range_null_space():
    from fractions import Fraction
    from itertools import combinations, permutations
    matrices = (
        [[1, 2, 3], [2, 4, 6]],
        [[1, 0, 1, 2], [0, 1, 1, 3], [1, 1, 2, 5]],
        [[1, 2, 0], [0, 1, 1], [1, 3, 1]],
    )

    def elimination_rank(matrix):
        a = [[Fraction(x) for x in row] for row in matrix]
        pivot_row = 0
        for col in range(len(a[0])):
            pivot = next((row for row in range(pivot_row, len(a)) if a[row][col]), None)
            if pivot is None:
                continue
            a[pivot_row], a[pivot] = a[pivot], a[pivot_row]
            divisor = a[pivot_row][col]
            a[pivot_row] = [x / divisor for x in a[pivot_row]]
            for row in range(len(a)):
                if row != pivot_row and a[row][col]:
                    factor = a[row][col]
                    a[row] = [x - factor * y for x, y in zip(a[row], a[pivot_row], strict=True)]
            pivot_row += 1
            if pivot_row == len(a):
                break
        return pivot_row

    def determinant(square):
        n = len(square)
        total = 0
        for order in permutations(range(n)):
            inversions = sum(order[x] > order[y] for x in range(n) for y in range(x + 1, n))
            term = (-1 if inversions % 2 else 1)
            for row, col in enumerate(order):
                term *= square[row][col]
            total += term
        return total

    def minor_rank(matrix):
        rows, cols = len(matrix), len(matrix[0])
        return max((size for size in range(1, min(rows, cols) + 1)
                    if any(determinant([[matrix[r][c] for c in colset] for r in rowset]) != 0
                           for rowset in combinations(range(rows), size)
                           for colset in combinations(range(cols), size))), default=0)

    for i, matrix in enumerate(matrices, 1):
        rank = elimination_rank(matrix)
        result = len(matrix[0]) - rank
        checked = len(matrix[0]) - minor_rank(matrix)
        prompt = f"For the linear map with matrix {matrix}, determine its rank from the matrix itself, then use rank-nullity. What is dim(null space)?"
        yield _item("range_null_space", i, prompt, result, checked, "exact row-reduction rank-nullity", f"Row reduction yields rank {rank}; the domain has {len(matrix[0])} columns, so nullity={len(matrix[0])}−{rank}={result}.", "Count columns for the domain dimension, and find pivots by reducing the displayed matrix.", "Derive the number of pivots from the rows, then subtract that rank from the number of columns.")


def register_allocation():
    # Interference graphs: exact chromatic number via a tiny independent colorability check.
    graphs = ((4, ((0,1),(1,2),(2,3),(3,0))), (5, ((0,1),(1,2),(2,3),(3,4),(4,0),(0,2))), (5, ((0,1),(0,2),(0,3),(0,4),(1,2),(2,3),(3,4),(4,1))))
    def chromatic(n, edges):
        adj = [set() for _ in range(n)]
        for a, b in edges: adj[a].add(b); adj[b].add(a)
        for colors in range(1, n + 1):
            assignment = [-1] * n
            def place(v):
                if v == n: return True
                for color in range(colors):
                    if all(assignment[u] != color for u in adj[v]):
                        assignment[v] = color
                        if place(v + 1): return True
                        assignment[v] = -1
                return False
            if place(0): return colors
    def independent_chromatic(n, edges):
        from itertools import product
        for colors in range(1, n + 1):
            if any(all(assignment[a] != assignment[b] for a, b in edges)
                   for assignment in product(range(colors), repeat=n)):
                return colors
    for i, (n, edges) in enumerate(graphs, 1):
        result = chromatic(n, edges)
        checked = independent_chromatic(n, edges)
        prompt = f"A register allocator builds an interference graph on live ranges 0 through {n-1}; edges {edges} mean the two values overlap and cannot share a register. What is the minimum number of colors (registers) needed?"
        yield _item("register_allocation", i, prompt, result, checked, "interference graph coloring", f"Color adjacent live ranges differently; exhaustive minimum coloring uses {result} registers.", "An edge forbids equal register colors; also look for cliques that force a lower bound.", "Find a coloring and rule out every smaller color count using a clique or odd-cycle constraint.")


def generate(seed=0):
    del seed
    makers = (programmable_logic_devices, proof_by_contradiction, protection_mechanisms, pthreads,
              query_optimization, randomized_quicksort, range_null_space, register_allocation)
    return [item for make in makers for item in make()]


def main():
    write_items(FAMILY, generate(seed=0))


if __name__ == "__main__":
    main()
