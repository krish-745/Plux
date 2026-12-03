"""Deterministic hard numerical checks for selected T193 CS units."""
from bank.common import PARTS, write_items

FAMILY = "quick_band_c15"
HARD = dict(zip(PARTS, (3, 3, 3, 3), strict=True))


def _item(skill, n, prompt, answer, receipt, method, work, nudge, step):
    if answer != receipt:
        raise ValueError(f"independent check mismatch: {skill} #{n}")
    return {"id": f"g_{FAMILY}_{skill}_{n:02d}", "family": FAMILY,
        "question_text": prompt, "source_kind": "generated", "needs_figure": False,
        "format": "numeric", "answer": str(answer), "answer_value": float(answer),
        "tolerance": 0, "checked_by": method,
        "key_receipt": {"method": f"independent: {method}", "value": str(receipt)},
        "solution": f"{work} Therefore the requested value is {answer}.",
        "hint": {"nudge": nudge, "step": step},
        "tests": [{"skill": skill, "w": 1.0}],
        "difficulty_parts": HARD.copy(), "difficulty_raw": 12}


def _lcs(a, b):
    d = [[0] * (len(b) + 1) for _ in range(len(a) + 1)]
    for i, x in enumerate(a, 1):
        for j, y in enumerate(b, 1):
            d[i][j] = d[i-1][j-1] + 1 if x == y else max(d[i-1][j], d[i][j-1])
    return d[-1][-1]


def longest_common_subsequence():
    cases = [("ABCBDAB", "BDCABA"), ("XMJYAUZ", "MZJAWXU"), ("AGGTAB", "GXTXAYB")]
    for n, (a, b) in enumerate(cases, 1):
        ans = _lcs(a, b)
        # Independent exhaustive subsequence search over the shorter input.
        short, long = (a, b) if len(a) <= len(b) else (b, a)
        vals = ["".join(short[i] for i in range(len(short)) if mask >> i & 1)
                for mask in range(1 << len(short))]
        check = max(len(s) for s in vals if _is_subsequence(s, long))
        yield _item("longest_common_subsequence", n,
            f"For strings A={a} and B={b}, what is the length of a longest common subsequence (characters must retain order)?", ans, check,
            "LCS dynamic-programming table", f"Fill the prefix DP using match-diagonal plus one, otherwise max(top,left); the final table cell is {ans}.",
            "A subsequence may omit characters, but cannot reorder them.", "Compare prefixes: matching final characters extend the diagonal; otherwise discard one final character.")


def _is_subsequence(s, t):
    it = iter(t)
    return all(any(c == x for x in it) for c in s)


def master_theorem():
    # T(n)=2T(n/2)+n, T(1)=1: exact operation count at n=2^k.
    for n, k in ((8, 3), (16, 4), (32, 5)):
        ans = n * (k + 1)
        t = 1
        size = 2
        while size <= n:
            t = 2 * t + size
            size *= 2
        yield _item("master_theorem", k, f"A divide-and-conquer algorithm obeys T(1)=1 and T(n)=2T(n/2)+n for powers of two. What is T({n})?", ans, t,
            "Master-theorem level sum", f"This is the balanced case a=b^d, so each of k internal levels costs n; including n leaves of unit cost gives n(k+1)={ans}.",
            "Compare the work at each recursion-tree depth.", "There are k internal levels, each totaling n work, plus n leaves of cost one.")


def matrix_chain_multiplication():
    cases = [( [10, 30, 5, 60], 4500), ([40, 20, 30, 10, 30], 26000), ([5, 10, 3, 12, 5, 50, 6], 2010)]
    for n, (p, known) in enumerate(cases, 1):
        m = [[0] * (len(p)-1) for _ in p[:-1]]
        for span in range(2, len(p)):
            for i in range(len(p)-span):
                j = i + span - 1
                m[i][j] = min(m[i][q] + m[q+1][j] + p[i]*p[q+1]*p[j+1] for q in range(i,j))
        ans = m[0][-1]
        # Enumerate every parenthesization recursively, an independent Catalan search.
        check = min(_chain_costs(p, 0, len(p)-2))
        if ans != known:
            raise ValueError(f"bad fixture: expected {known}, computed {ans}")
        yield _item("matrix_chain_multiplication", n, f"Matrix dimensions are {p}. What is the minimum number of scalar multiplications to compute their product?", ans, check,
            "matrix-chain interval dynamic programming", f"For each interval, try every final split and add left cost, right cost, and the split multiplication cost; minimum={ans}.",
            "The cheapest order depends on the dimensions at each split.", "For each contiguous matrix interval, evaluate every possible last multiplication split.")


def _chain_costs(p, i, j):
    if i == j:
        return [0]
    return [a+b+p[i]*p[k+1]*p[j+1] for k in range(i,j)
            for a in _chain_costs(p,i,k) for b in _chain_costs(p,k+1,j)]


def memoization_vs_tabulation():
    # Count distinct non-base states evaluated for memoized grid paths with obstacles.
    grids = [({(1,1)}, 4, 4), ({(2,2)}, 4, 5), ({(1,3),(3,1)}, 5, 5)]
    for n, (blocked, rows, cols) in enumerate(grids, 1):
        memo = {}
        def value(r,c):
            if r < 0 or c < 0 or (r,c) in blocked: return 0
            if (r,c) not in memo:
                memo[r,c] = 1 if (r,c)==(0,0) else value(r-1,c)+value(r,c-1)
            return memo[r,c]
        paths = value(rows-1,cols-1)
        ans = len(memo)
        # Tabulate dependencies in row-major order and count cells actually stored.
        table = {}
        for r in range(rows):
            for c in range(cols):
                if (r,c) in blocked: continue
                table[r,c] = 1 if (r,c)==(0,0) else table.get((r-1,c),0)+table.get((r,c-1),0)
        check = sum((r,c) not in blocked for r in range(rows) for c in range(cols)
                    if (r,c)==(rows-1,cols-1) or table.get((r,c),0) >= 0)
        if paths != table.get((rows-1,cols-1),0) or check != len(table):
            raise ValueError("memo/tabulation fixture mismatch")
        yield _item("memoization_vs_tabulation", n, f"A top-down memoized right/down grid-path solver asks for paths from (0,0) to ({rows-1},{cols-1}); blocked cells are {sorted(blocked)}. Starting at the destination, it recurses to the top and left neighbors and immediately rejects blocked or out-of-bounds cells. How many distinct unblocked, in-bounds states does it evaluate, including (0,0) if reached?", ans, check,
            "memoized state visitation and bottom-up table", f"Memoization evaluates each reachable valid cell once; the requested count is {ans} states (there are {paths} paths).",
            "Count states reached by recursion, not the number of paths.", "Blocked cells return immediately; memoized valid coordinates are stored at most once.")


def maximum_subarray():
    cases = [[-2,1,-3,4,-1,2,1,-5,4], [5,-8,6,7,-2,3,-10,4], [-4,-2,-7,-1,-5]]
    for n, xs in enumerate(cases, 1):
        best = cur = xs[0]
        for x in xs[1:]:
            cur = max(x, cur+x); best = max(best,cur)
        check = max(sum(xs[i:j]) for i in range(len(xs)) for j in range(i+1,len(xs)+1))
        yield _item("maximum_subarray", n, f"For nonempty contiguous subarrays of {xs}, what is the maximum sum?", best, check,
            "suffix recurrence vs enumeration", f"At each index either extend the best ending sum or start a new subarray. The highest ending sum is {best}.",
            "Contiguous means no gaps; the interval cannot be empty.", "Compare starting a new subarray at the current value with adding it to the best prior ending sum.")


def memory_hierarchy():
    cases = [(1, 8, 80, .75, .75), (2, 12, 100, .50, .80), (1, 10, 70, .80, .50)]
    for n, (l1, l2, mem, h1, h2) in enumerate(cases, 1):
        ans = l1 + (1-h1) * (l2 + (1-h2) * mem)
        p1, p2, pm = h1, (1-h1)*h2, (1-h1)*(1-h2)
        check = p1*l1 + p2*(l1+l2) + pm*(l1+l2+mem)
        if abs(ans-round(ans)) > 1e-9 or abs(check-ans) > 1e-9:
            raise ValueError("memory fixture must yield the same exact integral ns")
        yield _item("memory_hierarchy", n,
            f"A serial hierarchy has L1={l1} ns, L2={l2} ns, and memory={mem} ns. Conditional hit rates are h1={h1:.0%} and h2={h2:.0%} among L1 misses. What is average access time in ns?",
            int(round(ans)), int(round(check)), "serial cache hierarchy average access time",
            f"Expected time is L1 time plus the L1-miss probability times L2 lookup and its miss penalty: {l1}+(1-{h1})×({l2}+(1-{h2})×{mem})={int(ans)} ns.",
            "L2's hit rate is conditional on missing L1.", "Weight the L1-hit, L2-hit, and memory outcome latencies by their probabilities.")


def generate(seed=0):
    if seed != 0:
        raise ValueError("quick_band_c15 is deterministic and accepts seed=0 only")
    builders = (longest_common_subsequence, master_theorem, matrix_chain_multiplication,
                maximum_subarray, memoization_vs_tabulation, memory_hierarchy)
    return [it for builder in builders for it in builder()]


if __name__ == "__main__":
    print(write_items(FAMILY, generate(seed=0)))
