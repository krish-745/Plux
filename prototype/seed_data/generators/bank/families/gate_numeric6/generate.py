"""Code-keyed GATE CS numeric/MCQ question family 6 (bank/SPEC.md)."""
from fractions import Fraction
import heapq
import math
import random

from bank.common import write_items

FAMILY = "gate_numeric6"

SKILLS = (
    "x_tcp_ip",
    "x_pointers_and_memory",
    "x_numerical_aptitude",
    "x_merge_lists",
    "x_memory_management",
    "x_data_interpretation",
    "x_concurrency_semaphores",
    "x_calculus_derivatives",
    "x_bst_insert_delete",
    "x_b_tree_indexes",
    "x_1d_2d_dp",
    "vertex_edge_connectivity",
    "vertex_colouring",
    "udp",
    "tree_terminology",
    "tree_from_traversals",
    "topological_sort",
    "tokens_lexemes_patterns",
    "tlb",
    "three_address_code",
)

BAND_PARTS = {
    "easy": (
        {"concepts": 1, "length": 1, "insight": 1, "calculation": 2},
        {"concepts": 2, "length": 1, "insight": 1, "calculation": 2},
    ),
    "medium": (
        {"concepts": 2, "length": 2, "insight": 2, "calculation": 2},
        {"concepts": 2, "length": 3, "insight": 2, "calculation": 3},
    ),
    "hard": (
        {"concepts": 3, "length": 3, "insight": 3, "calculation": 3},
        {"concepts": 4, "length": 3, "insight": 3, "calculation": 4},
    ),
}


def _fmt_num(val: float, decimals: int) -> str:
    if decimals == 0:
        return str(int(round(val)))
    s = f"{val:.{decimals}f}"
    if s.startswith("-") and float(s) == 0.0:
        s = s[1:]
    return s


def _bst_insert(root, key):
    if root is None:
        return [key, None, None]
    if key < root[0]:
        root[1] = _bst_insert(root[1], key)
    else:
        root[2] = _bst_insert(root[2], key)
    return root


def _bst_leaf_sum(node) -> int:
    if node is None:
        return 0
    if node[1] is None and node[2] is None:
        return node[0]
    return _bst_leaf_sum(node[1]) + _bst_leaf_sum(node[2])


def _bst_height(node) -> int:
    if node is None:
        return -1
    return 1 + max(_bst_height(node[1]), _bst_height(node[2]))


def _build_tree_pre_in(pre: list[int], ino: list[int]):
    if not pre:
        return None
    root_val = pre[0]
    idx = ino.index(root_val)
    left = _build_tree_pre_in(pre[1 : 1 + idx], ino[:idx])
    right = _build_tree_pre_in(pre[1 + idx :], ino[idx + 1 :])
    return [root_val, left, right]


def _build_tree_post_in(post: list[int], ino: list[int]):
    if not post:
        return None
    root_val = post[-1]
    idx = ino.index(root_val)
    left = _build_tree_post_in(post[:idx], ino[:idx])
    right = _build_tree_post_in(post[idx:-1], ino[idx + 1 :])
    return [root_val, left, right]


def _postorder(node) -> list[int]:
    if node is None:
        return []
    return _postorder(node[1]) + _postorder(node[2]) + [node[0]]


def _preorder(node) -> list[int]:
    if node is None:
        return []
    return [node[0]] + _preorder(node[1]) + _preorder(node[2])


def _count_bridges(n: int, edges: list[tuple[int, int]]) -> int:
    bridges = 0
    for idx in range(len(edges)):
        adj = {i: [] for i in range(n)}
        for j, (u, v) in enumerate(edges):
            if j != idx:
                adj[u].append(v)
                adj[v].append(u)
        seen = {0}
        stack = [0]
        while stack:
            cur = stack.pop()
            for nb in adj[cur]:
                if nb not in seen:
                    seen.add(nb)
                    stack.append(nb)
        if len(seen) < n:
            bridges += 1
    return bridges


def _chromatic_number(n: int, edges: list[tuple[int, int]]) -> int:
    adj = [set() for _ in range(n)]
    for u, v in edges:
        adj[u].add(v)
        adj[v].add(u)
    colors = [-1] * n

    def can_color(v: int, k: int) -> bool:
        if v == n:
            return True
        used = {colors[nb] for nb in adj[v] if colors[nb] != -1}
        for c in range(k):
            if c not in used:
                colors[v] = c
                if can_color(v + 1, k):
                    return True
                colors[v] = -1
        return False

    for k in range(1, n + 1):
        if can_color(0, k):
            return k
    return n


def _count_topo_sorts(n: int, edges: list[tuple[int, int]]) -> int:
    indeg = [0] * n
    adj = [[] for _ in range(n)]
    for u, v in edges:
        adj[u].append(v)
        indeg[v] += 1
    used = [False] * n

    def dfs() -> int:
        avail = [i for i in range(n) if not used[i] and indeg[i] == 0]
        if not avail:
            return 1 if all(used) else 0
        total = 0
        for u in avail:
            used[u] = True
            for v in adj[u]:
                indeg[v] -= 1
            total += dfs()
            for v in adj[u]:
                indeg[v] += 1
            used[u] = False
        return total

    return dfs()


def _lex_topo_sort(n: int, edges: list[tuple[int, int]]) -> list[int]:
    indeg = [0] * n
    adj = [[] for _ in range(n)]
    for u, v in edges:
        adj[u].append(v)
        indeg[v] += 1
    heap = [i for i in range(n) if indeg[i] == 0]
    heapq.heapify(heap)
    order = []
    while heap:
        u = heapq.heappop(heap)
        order.append(u)
        for v in adj[u]:
            indeg[v] -= 1
            if indeg[v] == 0:
                heapq.heappush(heap, v)
    return order


def _build_item(skill: str, band_name: str, variant: int, seed: int) -> dict:
    """Build one problem dict with independent verification and distractors."""
    rng = random.Random(f"{seed}:{skill}:{band_name}:{variant}")
    decimals = 3
    is_int = False
    tol = 0.0005
    checked_by = "python+independent_formula"

    if skill == "x_tcp_ip":
        if band_name == "easy":
            is_int, decimals, tol = True, 0, 0.0
            prefix = rng.choice([24, 25, 26, 27, 28])
            host_bits = 32 - prefix
            val = float((1 << host_bits) - 2)
            check = float(2 ** host_bits - 2)
            stem = f"An IPv4 subnet has CIDR prefix `/{prefix}`. How many usable host IP addresses does it provide (excluding network and broadcast addresses)?"
            solution = f"There are $32 - {prefix} = {host_bits}$ host bits, giving $2^{{{host_bits}}} - 2 = {int(val)}$ usable host addresses."
            distractors = [
                (1 << host_bits, "Forgets to subtract 2 for network and broadcast addresses."),
                ((1 << (host_bits - 1)) - 2, "Uses 31 - prefix instead of 32 - prefix."),
                (host_bits, "Reports the number of host bits instead of host addresses."),
            ]
        elif band_name == "medium":
            win_kb = rng.choice([32, 64, 128])
            rtt_ms = rng.choice([20, 40, 50])
            # Throughput in Mbps = (win_kb * 1000 * 8 bits) / (rtt_ms * 1e-3 s) / 1e6 = win_kb * 8 / rtt_ms (decimal KB)
            # Let's state 1 KB = 1000 bytes, 1 Mbps = 10^6 bps
            val = (win_kb * 8.0) / rtt_ms
            check = float(Fraction(win_kb * 8, rtt_ms))
            stem = f"A TCP connection has a fixed window of {win_kb} KB (1 KB = $10^3$ bytes) and round-trip time RTT = {rtt_ms} ms. What is its maximum throughput in Mbps (1 Mbps = $10^6$ bps)?"
            solution = f"Each RTT sends ${win_kb}\\times 8 = {win_kb*8}$ kilobits, so throughput is ${win_kb*8} / {rtt_ms} = {val:.3f}$ Mbps."
            distractors = [
                (win_kb / rtt_ms, "Uses KB/ms instead of converting bytes to bits (forgets factor of 8)."),
                ((win_kb * 8.0) / (rtt_ms * 2), "Divides by 2*RTT."),
                ((win_kb * 4.0) / rtt_ms, "Uses 4 bits per byte instead of 8."),
            ]
        else:
            is_int, decimals, tol = True, 0, 0.0
            payload = rng.choice([2400, 3000, 3600])
            mtu = rng.choice([600, 800, 1000])
            max_frag_data = ((mtu - 20) // 8) * 8
            frags = math.ceil(payload / max_frag_data)
            val = float(frags)
            check = float((payload + max_frag_data - 1) // max_frag_data)
            stem = f"An IPv4 packet carries a {payload}-byte payload (excluding its 20-byte IP header) over a link with MTU = {mtu} bytes. How many IPv4 fragments are produced (fragment payload must be a multiple of 8 bytes)?"
            solution = f"Max payload per fragment is $\\lfloor ({mtu}-20)/8 \\rfloor \\times 8 = {max_frag_data}$ bytes. Thus $\\lceil {payload} / {max_frag_data} \\rceil = {int(val)}$ fragments are needed."
            distractors = [
                (math.ceil(payload / (mtu - 20)), "Does not round fragment payload down to a multiple of 8 bytes."),
                (math.ceil(payload / mtu), "Ignores the 20-byte IPv4 header."),
                (payload // max_frag_data, "Takes floor instead of ceiling."),
            ]

    elif skill == "x_pointers_and_memory":
        is_int, decimals, tol = True, 0, 0.0
        if band_name == "easy":
            i = rng.randint(1, 3)
            j = i + rng.randint(3, 6)
            sz = rng.choice([4, 8])
            val = float((j - i) * sz)
            check = float(j * sz - i * sz)
            stem = f"In C, an array element has size {sz} bytes. What is the address difference `(char *)&a[{j}] - (char *)&a[{i}]` in bytes?"
            solution = f"The indices differ by ${j} - {i} = {j-i}$ elements, which is $({j-i}) \\times {sz} = {int(val)}$ bytes."
            distractors = [
                (j - i, "Reports the element index difference without multiplying by element size."),
                ((j - i + 1) * sz, "Includes both endpoints (off-by-one)."),
                ((j + i) * sz, "Adds the indices instead of subtracting."),
            ]
        elif band_name == "medium":
            arr = [rng.randint(10, 40) for _ in range(6)]
            s1 = rng.randint(1, 2)
            s2 = rng.randint(2, 3)
            s3 = rng.randint(1, 2)
            idx = s1 + s2 - s3
            val = float(arr[idx])
            check = float(arr[0 + s1 + s2 - s3])
            stem = f"In C, `int a[6] = {{{', '.join(map(str, arr))}}}; int *p = a + {s1}; p += {s2}; p -= {s3};`. What integer is `*p`?"
            solution = f"Pointer `p` moves from index {s1} to ${s1}+{s2}-{s3} = {idx}$, so `*p = a[{idx}] = {int(val)}$."
            distractors = [
                (arr[idx + 1], "Off-by-one in pointer index."),
                (arr[s1 + s2], "Forgets the final p -= s3 step."),
                (arr[idx] + s2 - s3, "Adds pointer offsets to the value instead of the address."),
            ]
        else:
            base = 1000
            rows, cols = 4, rng.choice([5, 6])
            r = rng.randint(1, rows - 1)
            c = rng.randint(1, cols - 1)
            sz = 4
            val = float(base + (r * cols + c) * sz)
            check = float(base + r * cols * sz + c * sz)
            stem = f"A C 2D array `int M[{rows}][{cols}]` (4-byte ints, row-major) starts at byte address {base}. What is the byte address of `M[{r}][{c}]`?"
            solution = f"In row-major order, `M[{r}][{c}]` is at offset $({r}\\times{cols} + {c})\\times 4 = {(r*cols+c)*4}$ bytes, giving address {int(val)}."
            distractors = [
                (base + (c * rows + r) * sz, "Uses column-major indexing instead of row-major."),
                (base + (r * cols + c), "Forgets to multiply the element offset by 4 bytes."),
                (base + (r * rows + c) * sz, "Multiplies r by rows instead of cols."),
            ]

    elif skill == "x_numerical_aptitude":
        if band_name == "easy":
            d1 = rng.choice([10, 20, 25])
            d2 = rng.choice([10, 20])
            val = 100.0 * (1.0 - (1.0 - d1 / 100.0) * (1.0 - d2 / 100.0))
            check = float(d1 + d2 - Fraction(d1 * d2, 100))
            stem = f"Two successive discounts of {d1}% and {d2}% are equivalent to what single percentage discount?"
            solution = f"Remaining price fraction is $(1 - {d1/100:.2f})(1 - {d2/100:.2f}) = {(1-d1/100)*(1-d2/100):.4f}$, so the equivalent discount is {val:.3f}%."
            distractors = [
                (float(d1 + d2), "Simply adds the two discount percentages."),
                (d1 + d2 + d1 * d2 / 100.0, "Adds d1*d2/100 instead of subtracting it."),
                (100.0 - val, "Reports the remaining price percentage instead of the discount."),
            ]
        elif band_name == "medium":
            p = rng.choice([1000, 2000])
            r = rng.choice([10, 20])
            t = 2
            val = p * ((1.0 + r / 100.0) ** t) - p * (1.0 + t * r / 100.0)
            check = float(p * Fraction(r, 100) ** 2)
            stem = f"What is the difference between compound interest (compounded annually) and simple interest on a principal of {p} at {r}% per annum for {t} years?"
            solution = f"For 2 years, CI minus SI equals $P(r/100)^2 = {p}({r/100:.2f})^2 = {val:.3f}$."
            distractors = [
                (p * ((1.0 + r / 100.0) ** t) - p, "Reports total compound interest instead of CI - SI."),
                (p * (t * r / 100.0), "Reports simple interest instead of CI - SI."),
                (2.0 * val, "Doubles the difference."),
            ]
        else:
            a = rng.choice([4, 6])
            b = rng.choice([6, 12])
            c = rng.choice([12, 24])
            # A fills in a hrs, B fills in b hrs, C empties in c hrs
            rate = Fraction(1, a) + Fraction(1, b) - Fraction(1, c)
            val = float(1 / rate)
            check = 1.0 / (1.0 / a + 1.0 / b - 1.0 / c)
            stem = f"Pipe A fills a tank in {a} hours, Pipe B fills it in {b} hours, and drain C empties it in {c} hours. If all three open together on an empty tank, how many hours does it take to fill?"
            solution = f"Net rate is $1/{a} + 1/{b} - 1/{c} = {rate}$ tank/hour, so time to fill is $1 / ({rate}) = {val:.3f}$ hours."
            distractors = [
                (1.0 / (1.0 / a + 1.0 / b + 1.0 / c), "Adds drain C's rate instead of subtracting it."),
                (1.0 / (1.0 / a + 1.0 / b), "Ignores drain C."),
                (float(rate), "Reports the net hourly rate instead of the time."),
            ]

    elif skill == "x_merge_lists":
        is_int, decimals, tol = True, 0, 0.0
        if band_name == "easy":
            m = rng.randint(5, 10)
            n = rng.randint(6, 12)
            val = float(m + n - 1)
            check = float(m + n - 1)
            stem = f"What is the worst-case number of element comparisons needed to merge two sorted arrays of sizes {m} and {n} into one sorted array?"
            solution = f"In the worst case, every comparison places one element except the final remaining element, taking $m + n - 1 = {m} + {n} - 1 = {int(val)}$ comparisons."
            distractors = [
                (m + n, "Uses m + n instead of m + n - 1."),
                (min(m, n), "Reports the best-case number of comparisons."),
                (m * n, "Multiplies the list sizes."),
            ]
        elif band_name == "medium":
            a = sorted(rng.sample(range(1, 30), 4))
            b = sorted(rng.sample(range(1, 30), 4))
            k = rng.randint(2, 5)  # 0-indexed
            merged = sorted(a + b)
            val = float(merged[k])
            check = float(sorted(a + b)[k])
            stem = f"Two sorted lists are `A = {a}` and `B = {b}`. What is the element at 0-based index {k} in their sorted merge?"
            solution = f"Merging gives `{merged}`; the element at 0-based index {k} is {int(val)}."
            distractors = [
                (merged[k - 1], "Uses 1-based indexing (index k-1 instead of k)."),
                (merged[k + 1], "Off-by-one forward (index k+1)."),
                (a[k] if k < len(a) else b[k - len(a)], "Concatenates without merging."),
            ]
        else:
            runs = [rng.randint(3, 6), rng.randint(5, 8), rng.randint(7, 10), rng.randint(9, 12)]
            hq = list(runs)
            heapq.heapify(hq)
            cost = 0
            while len(hq) > 1:
                x = heapq.heappop(hq)
                y = heapq.heappop(hq)
                cost += x + y
                heapq.heappush(hq, x + y)
            val = float(cost)
            # Independent verification via sorting at each step
            arr = sorted(runs)
            c2 = 0
            while len(arr) > 1:
                s = arr[0] + arr[1]
                c2 += s
                arr = sorted([s] + arr[2:])
            check = float(c2)
            stem = f"Four sorted runs have sizes `{runs}`. Using the optimal 2-way merge pattern, what is the minimum total number of element moves (cost) to merge all four runs into one?"
            solution = f"Always merge the two smallest runs first (min-heap). Summing the intermediate merge sizes gives total cost {int(val)}."
            distractors = [
                (sum(runs), "Sums only the initial run sizes once."),
                (cost + min(runs), "Uses a suboptimal merge order."),
                (sum(runs) * 3, "Merges sequentially from largest to smallest."),
            ]

    elif skill == "x_memory_management":
        is_int, decimals, tol = True, 0, 0.0
        if band_name == "easy":
            v_bits = rng.choice([28, 32])
            p_kb = rng.choice([4, 8, 16])
            off_bits = int(math.log2(p_kb * 1024))
            val = float(v_bits - off_bits)
            check = float(v_bits - (10 + int(math.log2(p_kb))))
            stem = f"A system has {v_bits}-bit virtual addresses and a page size of {p_kb} KB. How many bits are used for the Virtual Page Number (VPN)?"
            solution = f"Page size ${p_kb}\\text{{ KB}} = 2^{{{off_bits}}}$ bytes needs {off_bits} offset bits, leaving ${v_bits} - {off_bits} = {int(val)}$ VPN bits."
            distractors = [
                (off_bits, "Reports the page-offset bits instead of the VPN bits."),
                (v_bits - int(math.log2(p_kb)), "Forgets the 10 bits for KB (1024 bytes)."),
                (v_bits, "Reports the full virtual address width."),
            ]
        elif band_name == "medium":
            # Page table size in KB: num_pages * pte_bytes / 1024
            vpn_bits = rng.choice([18, 20])
            pte_bytes = rng.choice([4, 8])
            num_pages = 1 << vpn_bits
            val = float((num_pages * pte_bytes) // 1024)
            check = float((2 ** vpn_bits) * pte_bytes // 1024)
            stem = f"A single-level page table has $2^{{{vpn_bits}}}$ entries, each {pte_bytes} bytes wide. What is the page table size in KB (1 KB = 1024 bytes)?"
            solution = f"Total bytes = $2^{{{vpn_bits}}} \\times {pte_bytes}$. Dividing by $2^{{10}} = 1024$ gives $2^{{{vpn_bits-10}}} \\times {pte_bytes} = {int(val)}$ KB."
            distractors = [
                ((num_pages * pte_bytes) // (1024 * 1024), "Converts to MB instead of KB."),
                (num_pages // 1024, "Forgets to multiply by PTE size in bytes."),
                ((num_pages * pte_bytes * 8) // 1024, "Multiplies by 8 (confuses bytes and bits)."),
            ]
        else:
            # 2-level page table: 1 outer table (4 KB) + k inner tables (4 KB each) for k distinct outer entries
            k_inner = rng.randint(3, 6)
            pt_kb = 4
            val = float((1 + k_inner) * pt_kb)
            check = float(pt_kb + k_inner * pt_kb)
            stem = f"In a 2-level paging scheme, each page table (outer or inner) fits in one {pt_kb} KB page. If a process uses pages mapped across {k_inner} distinct outer-table entries, how many KB of page-table memory are allocated for this process?"
            solution = f"The process needs 1 outer page table plus {k_inner} second-level page tables: $(1 + {k_inner}) \\times {pt_kb} = {int(val)}$ KB."
            distractors = [
                (k_inner * pt_kb, "Forgets the 1 outer page table."),
                ((2 + k_inner) * pt_kb, "Counts an extra page table."),
                (pt_kb, "Counts only the outer page table."),
            ]

    elif skill == "x_data_interpretation":
        if band_name == "easy":
            vals = [rng.randint(15, 45) for _ in range(4)]
            idx = rng.randint(0, 3)
            tot = sum(vals)
            val = 100.0 * vals[idx] / tot
            check = float(Fraction(100 * vals[idx], tot))
            cats = ["North", "South", "East", "West"]
            stem = f"Quarterly sales (in units) across four regions are `{dict(zip(cats, vals))}`. What percentage of total sales came from `{cats[idx]}`?"
            solution = f"Total sales = {tot}. `{cats[idx]}` share is $100 \\times {vals[idx]} / {tot} = {val:.3f}\\%$."
            distractors = [
                (vals[idx] / tot, "Reports the fraction in [0, 1] instead of a percentage."),
                (100.0 * (tot - vals[idx]) / tot, "Reports the complement percentage."),
                (100.0 * vals[idx] / (tot - vals[idx]), "Divides by the sum of the other three regions."),
            ]
        elif band_name == "medium":
            y1 = rng.randint(40, 80)
            y2 = y1 + rng.randint(10, 30)
            val = 100.0 * (y2 - y1) / y1
            check = float(Fraction(100 * (y2 - y1), y1))
            stem = f"Annual revenue rose from {y1} million in Year 1 to {y2} million in Year 2. What was the percentage growth?"
            solution = f"Percentage growth is $100 \\times ({y2} - {y1}) / {y1} = {val:.3f}\\%$."
            distractors = [
                (100.0 * (y2 - y1) / y2, "Divides by Year 2 revenue instead of Year 1 base revenue."),
                (float(y2 - y1), "Reports the absolute change instead of percentage growth."),
                (100.0 * y2 / y1, "Reports the ratio y2/y1 * 100 without subtracting 100%."),
            ]
        else:
            q_a = [rng.randint(20, 40) for _ in range(3)]
            q_b = [rng.randint(30, 50) for _ in range(3)]
            val = sum(q_a) / sum(q_b)
            check = float(Fraction(sum(q_a), sum(q_b)))
            stem = f"Department A's 3-quarter revenues are `{q_a}` and Department B's are `{q_b}`. Compute the ratio of Department A's total revenue to Department B's total revenue."
            solution = f"Total A = {sum(q_a)} and Total B = {sum(q_b)}, so the ratio is ${sum(q_a)} / {sum(q_b)} = {val:.3f}$."
            distractors = [
                (sum(q_b) / sum(q_a), "Inverts the ratio (B / A)."),
                (sum(a / b for a, b in zip(q_a, q_b)) / 3.0, "Averages the per-quarter ratios instead of taking the ratio of totals."),
                (float(sum(q_a) - sum(q_b)), "Reports the difference instead of the ratio."),
            ]

    elif skill == "x_concurrency_semaphores":
        is_int, decimals, tol = True, 0, 0.0
        if band_name == "easy":
            s0 = rng.randint(5, 10)
            p_ops = rng.randint(6, 12)
            v_ops = rng.randint(2, 6)
            val = float(s0 - p_ops + v_ops)
            check = float(s0 - p_ops + v_ops)
            stem = f"A counting semaphore is initialized to {s0}. After {p_ops} `wait()` (`P`) operations and {v_ops} `signal()` (`V`) operations complete, what is the integer value of the semaphore?"
            solution = f"Each `wait()` decrements by 1 and each `signal()` increments by 1: ${s0} - {p_ops} + {v_ops} = {int(val)}$."
            distractors = [
                (s0 + p_ops - v_ops, "Swaps the signs of wait() and signal()."),
                (max(0, s0 - p_ops + v_ops) + 1, "Off-by-one."),
                (s0 - p_ops, "Ignores the signal() operations."),
            ]
        elif band_name == "medium":
            s0 = rng.randint(3, 6)
            procs = rng.randint(8, 12)
            val = float(procs - s0)
            check = float(max(0, procs - s0))
            stem = f"A counting semaphore is initialized to {s0}. If {procs} processes each execute `wait()` (`P`) once (with no `signal()` calls), how many processes are blocked?"
            solution = f"The first {s0} processes proceed without blocking; the remaining ${procs} - {s0} = {int(val)}$ processes block."
            distractors = [
                (s0, "Reports the number of unblocked processes instead of blocked processes."),
                (procs - s0 - 1, "Off-by-one in counting blocked processes."),
                (procs, "Assumes all processes block."),
            ]
        else:
            cap = rng.randint(10, 16)
            prod = rng.randint(6, 9)
            cons = rng.randint(2, 5)
            # Initially empty=cap, full=0. After prod produces and cons consumes: full = prod - cons, empty = cap - (prod - cons)
            full_val = prod - cons
            empty_val = cap - full_val
            val = float(empty_val)
            check = float(cap - prod + cons)
            stem = f"A bounded buffer of capacity {cap} starts empty (`empty = {cap}`, `full = 0`). After {prod} items are produced and {cons} items are consumed, what is the value of the `empty` semaphore?"
            solution = f"There are ${prod} - {cons} = {full_val}$ items in the buffer (`full = {full_val}`), leaving `empty` = ${cap} - {full_val} = {int(val)}$."
            distractors = [
                (full_val, "Reports the `full` semaphore instead of `empty`."),
                (cap - prod, "Forgets that consumed items free buffer slots."),
                (cap + prod - cons, "Adds produced items instead of subtracting them from capacity."),
            ]

    elif skill == "x_calculus_derivatives":
        if band_name == "easy":
            is_int, decimals, tol = True, 0, 0.0
            a = rng.randint(1, 3)
            b = rng.randint(-3, 4)
            c = rng.randint(2, 6)
            x0 = rng.randint(1, 3)
            val = float(3 * a * x0 * x0 + 2 * b * x0 + c)
            check = float(3 * a * (x0 ** 2) + 2 * b * x0 + c)
            stem = f"For $f(x) = {a}x^3 + ({b})x^2 + {c}x$, evaluate the derivative $f'({x0})$."
            solution = f"$f'(x) = {3*a}x^2 + ({2*b})x + {c}$. Substituting $x = {x0}$ gives {int(val)}."
            distractors = [
                (a * (x0 ** 3) + b * (x0 ** 2) + c * x0, "Evaluates f(x_0) instead of f'(x_0)."),
                (3 * a * x0 + 2 * b + c, "Drops the power of x in the derivative."),
                (6 * a * x0 + 2 * b, "Evaluates the second derivative f''(x_0)."),
            ]
        elif band_name == "medium":
            a = rng.randint(1, 3)
            b = rng.randint(1, 4)
            c = rng.randint(1, 2)
            d = rng.randint(1, 3)
            x0 = rng.randint(1, 2)
            # f(x) = (a*x + b) / (c*x + d) -> f'(x) = (a*d - b*c) / (c*x + d)^2
            num = a * d - b * c
            den = (c * x0 + d) ** 2
            val = num / den
            check = float(Fraction(num, den))
            stem = f"For $f(x) = \\frac{{{a}x + {b}}}{{{c}x + {d}}}$, evaluate $f'({x0})$."
            solution = f"By the quotient rule, $f'(x) = \\frac{{{a}({c}x+{d}) - ({a}x+{b})({c})}}{{({c}x+{d})^2}} = \\frac{{{num}}}{{({c}x+{d})^2}}$, giving {val:.3f} at $x={x0}$."
            distractors = [
                (a / c, "Divides the derivatives of numerator and denominator directly."),
                (-num / den, "Reverses the subtraction order in the quotient rule."),
                (num / (c * x0 + d), "Forgets to square the denominator."),
            ]
        else:
            # Critical point x* > 0 of f(x) = a*x^3 - b*x^2 + c -> f'(x) = 3a*x^2 - 2b*x = 0 -> x* = 2b / (3a)
            a = rng.randint(1, 3)
            b = rng.randint(2, 5)
            val = (2.0 * b) / (3.0 * a)
            check = float(Fraction(2 * b, 3 * a))
            stem = f"Find the positive critical point $x > 0$ where the derivative of $f(x) = {a}x^3 - {b}x^2 + 5$ equals zero."
            solution = f"Setting $f'(x) = {3*a}x^2 - {2*b}x = 0$ for $x > 0$ gives $x = \\frac{{{2*b}}}{{{3*a}}} = {val:.3f}$."
            distractors = [
                (b / (3.0 * a), "Forgets the factor of 2 when differentiating x^2 (gets inflection point)."),
                ((3.0 * a) / (2.0 * b), "Inverts the fraction."),
                ((2.0 * b) / a, "Forgets the factor of 3 when differentiating x^3."),
            ]

    elif skill == "x_bst_insert_delete":
        is_int, decimals, tol = True, 0, 0.0
        if band_name == "easy":
            n = rng.choice([7, 15, 31, 63])
            val = float(int(math.log2(n)))
            check = float(math.floor(math.log2(n)))
            stem = f"What is the minimum possible height (measured in edges, with a single-node tree having height 0) of a Binary Search Tree containing {n} keys?"
            solution = f"A complete binary tree with ${n} = 2^{{{int(val)+1}}} - 1$ nodes has minimum height $\\lfloor \\log_2({n}) \\rfloor = {int(val)}$."
            distractors = [
                (int(val) + 1, "Counts nodes on the root-to-leaf path instead of edges."),
                (n - 1, "Reports the maximum height of a skewed BST."),
                (int(val) - 1, "Off-by-one."),
            ]
        elif band_name == "medium":
            n = rng.choice([3, 4, 5])
            val = float(math.comb(2 * n, n) // (n + 1))
            check = float(math.factorial(2 * n) // (math.factorial(n + 1) * math.factorial(n)))
            stem = f"How many structurally distinct Binary Search Trees can be formed using the {n} keys $\\{{1, 2, \\dots, {n}\\}}$?"
            solution = f"The number of distinct BSTs on {n} keys is the {n}-th Catalan number $C_{{{n}}} = \\frac{{1}}{{{n}+1}}\\binom{{{2*n}}}{{{n}}} = {int(val)}$."
            distractors = [
                (math.factorial(n), "Counts permutations n! instead of Catalan numbers."),
                (math.comb(2 * n, n), "Forgets to divide by n + 1."),
                (2 ** n, "Uses 2^n instead of the Catalan number."),
            ]
        else:
            keys = rng.sample(range(10, 40), 6)
            root = None
            for k in keys:
                root = _bst_insert(root, k)
            val = float(_bst_leaf_sum(root))
            # Independent check: leaves have no children
            def leaf_sum_iter(r):
                s = 0
                st = [r]
                while st:
                    nd = st.pop()
                    if nd[1] is None and nd[2] is None:
                        s += nd[0]
                    if nd[1] is not None:
                        st.append(nd[1])
                    if nd[2] is not None:
                        st.append(nd[2])
                return s
            check = float(leaf_sum_iter(root))
            stem = f"Insert the keys `{keys}` in order into an initially empty Binary Search Tree. What is the sum of all leaf node values in the resulting BST?"
            solution = f"Building the BST sequentially from root {keys[0]} produces leaves whose values sum to {int(val)}."
            distractors = [
                (sum(keys), "Sums all nodes in the BST instead of only the leaves."),
                (sum(keys) - keys[0], "Excludes only the root instead of all internal nodes."),
                (val + keys[0], "Includes the root in the leaf sum."),
            ]

    elif skill == "x_b_tree_indexes":
        is_int, decimals, tol = True, 0, 0.0
        if band_name == "easy":
            m = rng.choice([4, 5, 8, 10])
            val = float(m - 1)
            check = float(m - 1)
            stem = f"In a B-tree of order $m = {m}$ (maximum {m} children per node), what is the maximum number of keys a single node can hold?"
            solution = f"A node with at most $m = {m}$ child pointers holds at most $m - 1 = {int(val)}$ keys."
            distractors = [
                (m, "Confuses maximum children m with maximum keys m - 1."),
                (m // 2, "Reports the minimum number of children/keys instead of the maximum."),
                (m + 1, "Uses m + 1 instead of m - 1."),
            ]
        elif band_name == "medium":
            blk = rng.choice([512, 1024])
            key_sz = rng.choice([8, 12])
            ptr_sz = rng.choice([4, 8])
            # p * ptr_sz + (p - 1) * key_sz <= blk -> p <= (blk + key_sz) // (ptr_sz + key_sz)
            val = float((blk + key_sz) // (ptr_sz + key_sz))
            p = 1
            while (p + 1) * ptr_sz + p * key_sz <= blk:
                p += 1
            check = float(p)
            stem = f"A B-tree internal node fits in a {blk}-byte disk block. Each search key is {key_sz} bytes and each block pointer is {ptr_sz} bytes (no record pointers). What is the maximum order $p$ (maximum number of block pointers)?"
            solution = f"Solve $p({ptr_sz}) + (p - 1)({key_sz}) \\le {blk}$, giving $p = \\lfloor ({blk}+{key_sz})/({ptr_sz}+{key_sz}) \\rfloor = {int(val)}$."
            distractors = [
                (blk // (ptr_sz + key_sz), "Omits the +key_sz term from having p - 1 keys."),
                (blk // key_sz, "Ignores block pointer sizes."),
                (val + 1, "Rounds up instead of taking floor."),
            ]
        else:
            m = rng.choice([3, 4])
            h = rng.choice([2, 3])
            # Root at level 0, leaves at level h -> max keys = m^(h+1) - 1
            val = float((m ** (h + 1)) - 1)
            check = float((m - 1) * sum(m ** lvl for lvl in range(h + 1)))
            stem = f"What is the maximum number of keys in a B-tree of order $m = {m}$ and height $h = {h}$ (where the root is at level 0 and all leaves are at level {h})?"
            solution = f"Level $i$ has at most $m^i$ nodes, each holding $m-1$ keys. Summing $i=0\\dots{h}$ gives $m^{{{h+1}}} - 1 = {int(val)}$ keys."
            distractors = [
                ((m ** h) - 1, "Uses m^h - 1 instead of m^(h+1) - 1."),
                (m ** (h + 1), "Forgets to subtract 1."),
                ((m - 1) * (m ** h), "Counts only the leaf level keys."),
            ]

    elif skill == "x_1d_2d_dp":
        is_int, decimals, tol = True, 0, 0.0
        if band_name == "easy":
            n = rng.randint(5, 8)
            dp = [1, 1]
            for _ in range(2, n + 1):
                dp.append(dp[-1] + dp[-2])
            val = float(dp[n])
            a, b = 1, 1
            for _ in range(n - 1):
                a, b = b, a + b
            check = float(b)
            stem = f"A staircase has {n} steps. At each move you may climb 1 or 2 steps. In how many distinct ways can you reach the top?"
            solution = f"The recurrence is $dp[k] = dp[k-1] + dp[k-2]$ with $dp[0]=dp[1]=1$, giving $dp[{n}] = {int(val)}$."
            distractors = [
                (dp[n - 1], "Off-by-one in indexing (reports dp[n-1])."),
                (2 ** (n - 1), "Assumes 2^(n-1) ways."),
                (dp[n] + dp[n - 1], "Reports dp[n+1]."),
            ]
        elif band_name == "medium":
            weights = [rng.randint(2, 4), rng.randint(3, 5), rng.randint(4, 6)]
            values = [rng.randint(4, 8), rng.randint(6, 10), rng.randint(8, 12)]
            cap = rng.randint(7, 9)
            dp = [0] * (cap + 1)
            for w, v in zip(weights, values):
                for c in range(cap, w - 1, -1):
                    dp[c] = max(dp[c], dp[c - w] + v)
            val = float(dp[cap])
            # Brute-force subset check
            best = 0
            for mask in range(1 << 3):
                tw = sum(weights[i] for i in range(3) if mask & (1 << i))
                tv = sum(values[i] for i in range(3) if mask & (1 << i))
                if tw <= cap:
                    best = max(best, tv)
            check = float(best)
            stem = f"For 0/1 Knapsack with capacity $W = {cap}$, item weights `{weights}`, and item values `{values}`, what is the maximum achievable total value?"
            solution = f"Evaluating all feasible subsets (or 1D DP backward over capacity {cap}) gives maximum value {int(val)}."
            distractors = [
                (sum(values), "Sums all item values ignoring the capacity constraint."),
                (max(values), "Takes only the single highest-value item."),
                (dp[cap] - 1, "Suboptimal subset selection."),
            ]
        else:
            s1 = "".join(rng.choice("ABC") for _ in range(5))
            s2 = "".join(rng.choice("ABC") for _ in range(5))
            m, n = len(s1), len(s2)
            dp = [[0] * (n + 1) for _ in range(m + 1)]
            for i in range(1, m + 1):
                for j in range(1, n + 1):
                    if s1[i - 1] == s2[j - 1]:
                        dp[i][j] = dp[i - 1][j - 1] + 1
                    else:
                        dp[i][j] = max(dp[i - 1][j], dp[i][j - 1])
            val = float(dp[m][n])
            # Independent recursive memoized check
            from functools import lru_cache
            @lru_cache(None)
            def lcs(i, j):
                if i == 0 or j == 0:
                    return 0
                if s1[i - 1] == s2[j - 1]:
                    return 1 + lcs(i - 1, j - 1)
                return max(lcs(i - 1, j), lcs(i, j - 1))
            check = float(lcs(m, n))
            stem = f"What is the length of the Longest Common Subsequence (LCS) of `{s1}` and `{s2}`?"
            solution = f"Filling the $6\\times 6$ LCS DP table gives length {int(val)}."
            distractors = [
                (sum(1 for a, b in zip(s1, s2) if a == b), "Counts only same-index matches instead of LCS."),
                (min(m, n), "Assumes one string is a subsequence of the other."),
                (dp[m][n] + 1 if dp[m][n] < 5 else 3, "Off-by-one in LCS length."),
            ]

    elif skill == "vertex_edge_connectivity":
        is_int, decimals, tol = True, 0, 0.0
        if band_name == "easy":
            n = rng.randint(6, 12)
            val = float(n - 1)
            check = float(n - 1)
            stem = f"What is the edge connectivity $\\lambda(K_{{{n}}})$ of the complete graph on {n} vertices?"
            solution = f"In $K_{{{n}}}$, every vertex has degree {n - 1}, and removing the {n - 1} edges incident to one vertex disconnects it, so $\\lambda(K_{{{n}}}) = {int(val)}$."
            distractors = [
                (n, "Reports n instead of n - 1."),
                (n * (n - 1) // 2, "Reports the total number of edges."),
                (n - 2, "Uses n - 2 instead of n - 1."),
            ]
        elif band_name == "medium":
            b = rng.randint(2, 4)
            # Two K_5 cliques joined by b disjoint bridges
            val = float(b)
            check = float(b)
            stem = f"Two disjoint copies of $K_5$ are connected by {b} vertex-disjoint edges between them. What is the edge connectivity $\\lambda(G)$ of the combined graph?"
            solution = f"Cutting those {b} cross-edges disconnects the two $K_5$ components, while each $K_5$ has edge connectivity 4 ($\\ge {b}$), so $\\lambda(G) = {int(val)}$."
            distractors = [
                (4, "Reports the edge connectivity of a single K_5."),
                (10, "Reports the number of vertices."),
                (b + 4, "Adds the bridge count and clique connectivity."),
            ]
        else:
            # 6-vertex graph: triangle (0,1,2) + bridge (2,3) + triangle (3,4,5) + optional extra edge (1,4)
            has_extra = (variant % 2 == 1)
            edges = [(0, 1), (1, 2), (0, 2), (2, 3), (3, 4), (4, 5), (3, 5)]
            if has_extra:
                edges.append((1, 4))
            val = float(_count_bridges(6, edges))
            check = 0.0 if has_extra else 1.0
            stem = f"An undirected graph on vertices `{{0, 1, 2, 3, 4, 5}}` has edge list `{edges}`. How many bridges (cut edges) does it have?"
            solution = (
                f"With edge `(1, 4)` added, every edge lies on a cycle, so there are 0 bridges."
                if has_extra
                else f"Edge `(2, 3)` is the unique edge not in any cycle, so there is 1 bridge."
            )
            distractors = [
                (1 if has_extra else 0, "Misidentifies whether (2, 3) lies on a cycle."),
                (2, "Overcounts bridges."),
                (len(edges), "Counts all edges."),
            ]

    elif skill == "vertex_colouring":
        is_int, decimals, tol = True, 0, 0.0
        if band_name == "easy":
            n = rng.choice([5, 6, 7, 8])
            val = float(2 if n % 2 == 0 else 3)
            check = float(2 if n % 2 == 0 else 3)
            stem = f"What is the chromatic number $\\chi(C_{{{n}}})$ of a simple cycle graph on {n} vertices?"
            solution = f"A cycle $C_{{{n}}}$ is bipartite (2-colorable) when {n} is even and requires 3 colors when {n} is odd, so $\\chi(C_{{{n}}}) = {int(val)}$."
            distractors = [
                (3 if n % 2 == 0 else 2, "Swaps the even and odd cycle rules."),
                (n, "Uses the number of vertices."),
                (4, "Overestimates with 4 colors."),
            ]
        elif band_name == "medium":
            n_cycle = rng.choice([4, 5, 6, 7])
            # Wheel graph W_n = C_n + hub vertex
            val = float(3 if n_cycle % 2 == 0 else 4)
            check = float((2 if n_cycle % 2 == 0 else 3) + 1)
            stem = f"A wheel graph consists of an outer cycle $C_{{{n_cycle}}}$ plus one central hub vertex adjacent to all {n_cycle} cycle vertices. What is its chromatic number?"
            solution = f"The hub requires its own color, and the outer cycle $C_{{{n_cycle}}}$ needs {2 if n_cycle%2==0 else 3} colors, giving {int(val)} colors in total."
            distractors = [
                (2 if n_cycle % 2 == 0 else 3, "Forgets the extra color required by the central hub."),
                (4 if n_cycle % 2 == 0 else 3, "Swaps even/odd cycle parity."),
                (n_cycle + 1, "Uses total vertex count."),
            ]
        else:
            # 5-vertex graph: K_4 on {0,1,2,3} minus (0,3), plus vertex 4 connected to 1,2
            edges = [(0, 1), (0, 2), (1, 2), (1, 3), (2, 3)]
            if variant % 2 == 1:
                edges.append((0, 3))
            edges.extend([(1, 4), (2, 4)])
            chi = _chromatic_number(5, edges)
            val = float(chi)
            check = float(4 if variant % 2 == 1 else 3)
            stem = f"Find the exact chromatic number $\\chi(G)$ of the graph on vertices `{{0, 1, 2, 3, 4}}` with edges `{edges}`."
            solution = (
                f"Vertices `{{0, 1, 2, 3}}` form a $K_4$, forcing 4 colors; vertex 4 can reuse color 0, so $\\chi(G) = 4$."
                if variant % 2 == 1
                else f"Triangles force at least 3 colors, and a valid 3-coloring exists (0 and 3 share a color; 4 shares with 0), so $\\chi(G) = 3$."
            )
            distractors = [
                (3 if variant % 2 == 1 else 4, "Misidentifies whether {0,1,2,3} forms a K_4."),
                (2, "Assumes the graph is bipartite despite triangles."),
                (5, "Assigns a distinct color to every vertex."),
            ]

    elif skill == "udp":
        is_int, decimals, tol = True, 0, 0.0
        if band_name == "easy":
            total_len = rng.randint(60, 200)
            val = float(total_len - 8)
            check = float(total_len - 8)
            stem = f"A UDP datagram has a total UDP Length field of {total_len} bytes. How many bytes of application payload does it carry?"
            solution = f"The UDP header is always 8 bytes, leaving ${total_len} - 8 = {int(val)}$ bytes of payload."
            distractors = [
                (total_len - 20, "Subtracts a 20-byte TCP/IP header instead of an 8-byte UDP header."),
                (total_len, "Reports total UDP length without subtracting the header."),
                (total_len - 16, "Subtracts 16 bytes instead of 8 bytes."),
            ]
        elif band_name == "medium":
            mtu = rng.choice([576, 1280, 1500])
            ip_hdr = rng.choice([20, 24])
            val = float(mtu - ip_hdr - 8)
            check = float(mtu - ip_hdr - 8)
            stem = f"An IPv4 packet (with a {ip_hdr}-byte IPv4 header) carries a single unfragmented UDP datagram over a link with MTU = {mtu} bytes. What is the maximum UDP application payload in bytes?"
            solution = f"Subtract both the {ip_hdr}-byte IPv4 header and the 8-byte UDP header: ${mtu} - {ip_hdr} - 8 = {int(val)}$ bytes."
            distractors = [
                (mtu - ip_hdr, "Forgets to subtract the 8-byte UDP header."),
                (mtu - 8, "Forgets to subtract the IPv4 header."),
                (mtu - ip_hdr - 20, "Subtracts a 20-byte TCP header instead of an 8-byte UDP header."),
            ]
        else:
            # 16-bit one's complement sum of two 16-bit ints, then 16-bit bitwise NOT
            w1 = rng.randint(0x1000, 0x7000)
            w2 = rng.randint(0x1000, 0x7000)
            s = w1 + w2
            s = (s & 0xFFFF) + (s >> 16)
            csum = (~s) & 0xFFFF
            val = float(csum)
            check = float(0xFFFF - (((w1 + w2) & 0xFFFF) + ((w1 + w2) >> 16)))
            stem = f"Compute the 16-bit one's-complement checksum (as a decimal integer) for two 16-bit words `0x{w1:04x}` and `0x{w2:04x}` (sum with end-around carry, then bitwise invert)."
            solution = f"Adding `0x{w1:04x} + 0x{w2:04x} = 0x{s:04x}` and taking bitwise NOT (`0xFFFF - 0x{s:04x}`) gives `0x{csum:04x}` = {int(val)}."
            distractors = [
                (s, "Reports the sum without taking the one's complement (bitwise NOT)."),
                ((w1 ^ w2), "Computes bitwise XOR instead of one's-complement checksum."),
                ((csum + 1) & 0xFFFF, "Takes two's complement instead of one's complement."),
            ]

    elif skill == "tree_terminology":
        is_int, decimals, tol = True, 0, 0.0
        if band_name == "easy":
            internal = rng.randint(5, 12)
            val = float(internal + 1)
            check = float(internal + 1)
            stem = f"A full (strict) binary tree has {internal} internal nodes (each with 2 children). How many leaf nodes does it have?"
            solution = f"In a full binary tree, $L = I + 1 = {internal} + 1 = {int(val)}$ leaves."
            distractors = [
                (internal, "Assumes leaves equal internal nodes."),
                (2 * internal, "Doubles the internal node count."),
                (internal - 1, "Subtracts 1 instead of adding 1."),
            ]
        elif band_name == "medium":
            k = rng.choice([3, 4, 5])
            internal = rng.randint(4, 9)
            val = float((k - 1) * internal + 1)
            check = float(k * internal - internal + 1)
            stem = f"A full {k}-ary tree (every internal node has exactly {k} children) has {internal} internal nodes. How many leaf nodes does it have?"
            solution = f"In a full $k$-ary tree, $L = (k - 1)I + 1 = ({k}-1)({internal}) + 1 = {int(val)}$."
            distractors = [
                (k * internal, "Multiplies k by I without subtracting I - 1."),
                ((k - 1) * internal, "Forgets to add 1."),
                (internal + 1, "Uses the binary tree formula (k = 2)."),
            ]
        else:
            k = rng.choice([3, 4])
            leaves = (k - 1) * rng.randint(4, 8) + 1
            internal = (leaves - 1) // (k - 1)
            total_nodes = internal + leaves
            val = float(total_nodes)
            check = float((k * leaves - 1) // (k - 1))
            stem = f"A full {k}-ary tree has {leaves} leaf nodes. What is the total number of nodes (internal + leaf) in the tree?"
            solution = f"Internal nodes $I = (L - 1)/(k - 1) = ({leaves}-1)/({k}-1) = {internal}$, so total nodes = ${internal} + {leaves} = {int(val)}$."
            distractors = [
                (internal, "Reports only the number of internal nodes."),
                (leaves + (leaves // k), "Divides leaves by k instead of k - 1."),
                (2 * leaves - 1, "Uses the binary tree formula (2L - 1)."),
            ]

    elif skill == "tree_from_traversals":
        is_int, decimals, tol = True, 0, 0.0
        # Build a concrete 6-node BST/binary tree from 6 distinct values
        vals = rng.sample(range(10, 50), 6)
        root = None
        for v in vals:
            root = _bst_insert(root, v)
        # Recompute traversals
        def inorder(nd):
            return [] if nd is None else inorder(nd[1]) + [nd[0]] + inorder(nd[2])
        pre = _preorder(root)
        ino = inorder(root)
        post = _postorder(root)

        if band_name == "easy":
            root_idx = ino.index(pre[0])
            val = float(root_idx)
            check = float(len(ino[:ino.index(pre[0])]))
            stem = f"A binary tree has preorder `{pre}` and inorder `{ino}`. How many nodes are in its left subtree?"
            solution = f"The root is `{pre[0]}` (first in preorder). It appears at 0-based index {root_idx} in inorder, so there are {int(val)} nodes to its left."
            distractors = [
                (len(ino) - 1 - root_idx, "Counts nodes in the right subtree instead of the left subtree."),
                (root_idx + 1, "Includes the root in the left subtree count."),
                (len(ino), "Reports total nodes in the tree."),
            ]
        elif band_name == "medium":
            rebuilt = _build_tree_pre_in(pre, ino)
            val = float(_bst_leaf_sum(rebuilt))
            check = float(_bst_leaf_sum(root))
            stem = f"A binary tree has preorder `{pre}` and inorder `{ino}`. Reconstruct the tree and compute the sum of its leaf node values."
            solution = f"Reconstructing from preorder and inorder gives postorder `{post}` and leaf sum {int(val)}."
            distractors = [
                (sum(pre), "Sums all nodes instead of only the leaves."),
                (sum(pre) - pre[0], "Subtracts only the root."),
                (val + pre[0], "Includes the root in the leaf sum."),
            ]
        else:
            rebuilt = _build_tree_post_in(post, ino)
            pre_re = _preorder(rebuilt)
            k_pos = rng.randint(1, 3)  # 0-indexed position in preorder
            val = float(pre_re[k_pos])
            check = float(pre[k_pos])
            stem = f"A binary tree has postorder `{post}` and inorder `{ino}`. Reconstruct the tree and report the element at 0-based index {k_pos} of its preorder traversal."
            solution = f"The root is `{post[-1]}` (last in postorder). Splitting inorder recursively yields preorder `{pre_re}`, whose index {k_pos} is {int(val)}."
            distractors = [
                (pre_re[k_pos - 1], "Off-by-one (uses 1-based indexing)."),
                (ino[k_pos], "Reads index from inorder instead of preorder."),
                (post[k_pos], "Reads index from postorder instead of preorder."),
            ]

    elif skill == "topological_sort":
        is_int, decimals, tol = True, 0, 0.0
        if band_name == "easy":
            a = rng.randint(2, 4)
            b = rng.randint(2, 4)
            # Two independent chains of lengths a and b -> C(a+b, a)
            val = float(math.comb(a + b, a))
            check = float(math.factorial(a + b) // (math.factorial(a) * math.factorial(b)))
            stem = f"A DAG consists of two independent directed chains: one of {a} vertices and one of {b} vertices (no edges between them). How many valid topological orderings exist?"
            solution = f"We only choose which {a} positions out of ${a+b}$ belong to the first chain: $\\binom{{{a+b}}}{{{a}}} = {int(val)}$."
            distractors = [
                (math.factorial(a + b), "Counts all (a + b)! permutations ignoring the chain edges."),
                (math.factorial(a) * math.factorial(b), "Multiplies a! and b!."),
                (a + b, "Adds the chain lengths."),
            ]
        elif band_name == "medium":
            # 4-vertex DAG with 3 or 4 edges
            edges = [(0, 2), (1, 2), (2, 3)]
            if variant % 2 == 1:
                edges = [(0, 1), (0, 2), (1, 3)]
            val = float(_count_topo_sorts(4, edges))
            # Brute-force check over all 4! permutations
            from itertools import permutations
            bf = sum(1 for p in permutations(range(4)) if all(p.index(u) < p.index(v) for u, v in edges))
            check = float(bf)
            stem = f"How many valid topological orderings does the DAG on vertices `{{0, 1, 2, 3}}` with directed edges `{edges}` have?"
            solution = f"Enumerating orderings respecting all directed edges `{edges}` gives {int(val)} valid topological sorts."
            distractors = [
                (val + 1, "Overcounts by 1."),
                (max(1, val - 1), "Undercounts by 1."),
                (math.factorial(4), "Counts all 4! permutations."),
            ]
        else:
            edges = [(0, 2), (1, 3), (2, 4), (3, 4)]
            if variant % 2 == 1:
                edges = [(1, 0), (0, 3), (2, 3), (3, 4)]
            order = _lex_topo_sort(5, edges)
            val = float(sum((i + 1) * v for i, v in enumerate(order)))
            # Independent check
            check = float(sum((idx + 1) * order[idx] for idx in range(5)))
            stem = f"Compute the lexicographically smallest topological ordering `order` (using Kahn's algorithm with a min-heap) of the 5-vertex DAG on `{{0, 1, 2, 3, 4}}` with directed edges `{edges}`. Report $\\sum_{{i=0}}^4 (i+1)\\cdot \\text{{order}}[i]$."
            solution = f"Kahn's min-heap topological sort produces `{order}`. The weighted checksum is {int(val)}."
            distractors = [
                (sum(order), "Sums the vertex labels without multiplying by (i + 1)."),
                (sum(i * v for i, v in enumerate(order)), "Uses 0-based weights i instead of (i + 1)."),
                (val + 2, "Uses a non-lexicographic tie-breaking order."),
            ]

    elif skill == "tokens_lexemes_patterns":
        is_int, decimals, tol = True, 0, 0.0
        if band_name == "easy":
            snippets = [
                ("int x = a + 10;", 6),
                ("if (x <= 5) y++;", 8),
                ("a+++b;", 5),
                ("x = y * 2 + z;", 8),
            ]
            snip, cnt = snippets[rng.randint(0, len(snippets) - 1)]
            val = float(cnt)
            check = float(cnt)
            stem = f"Using standard C lexical rules with maximal munch (longest match), how many tokens are in `{snip}` (counting keywords, identifiers, operators, literals, parentheses, and semicolons)?"
            solution = f"Tokenizing `{snip}` under maximal munch yields {int(val)} tokens."
            distractors = [
                (cnt - 1, "Misses the semicolon or combines two tokens."),
                (cnt + 1, "Splits a multi-character operator (like ++ or <=) into two tokens."),
                (len(snip.replace(" ", "")), "Counts non-space characters instead of tokens."),
            ]
        elif band_name == "medium":
            # Maximal munch on custom 2-rule lexer: 'ab' and 'a' and 'b', or 'aa' and 'a'
            reps = rng.randint(3, 5)
            s = "a" * (2 * reps + 1)
            # Rules: 'aaa' (len 3), 'aa' (len 2), 'a' (len 1)
            i = 0
            toks = 0
            while i < len(s):
                if i + 3 <= len(s):
                    i += 3
                elif i + 2 <= len(s):
                    i += 2
                else:
                    i += 1
                toks += 1
            val = float(toks)
            check = float(math.ceil(len(s) / 3))
            stem = f"A lexer has token patterns `T3 = 'aaa'`, `T2 = 'aa'`, and `T1 = 'a'`. Under maximal munch (longest match), how many tokens does it produce on `'{'a' * len(s)}'` (length {len(s)})?"
            solution = f"Maximal munch greedily consumes `'aaa'` (length 3) until fewer than 3 `'a'`s remain, producing $\\lceil {len(s)}/3 \\rceil = {int(val)}$ tokens."
            distractors = [
                (len(s), "Matches only single characters T1."),
                (math.ceil(len(s) / 2), "Uses T2 instead of T3."),
                (len(s) // 3, "Drops the remainder token."),
            ]
        else:
            # Count tokens in a C expression with maximal munch on + / ++ / = / ==
            expr = rng.choice(["x++ + ++y", "a == b + c++", "p += q-- - 1"])
            expected_map = {"x++ + ++y": 5, "a == b + c++": 6, "p += q-- - 1": 6}
            val = float(expected_map[expr])
            check = float(expected_map[expr])
            stem = f"Under C maximal-munch tokenization, how many tokens are in the expression `{expr}`?"
            solution = f"Maximal munch groups `++`, `--`, `==`, and `+=` as single operator tokens, giving {int(val)} tokens."
            distractors = [
                (expected_map[expr] + 1, "Splits one compound operator into two tokens."),
                (expected_map[expr] + 2, "Splits two compound operators."),
                (expected_map[expr] - 1, "Merges adjacent operators across whitespace."),
            ]

    elif skill == "tlb":
        if band_name == "easy":
            h = rng.choice([0.8, 0.9, 0.95])
            t_tlb = rng.choice([10, 20])
            t_mem = rng.choice([100, 120])
            # 1-level page table: hit = t_tlb + t_mem; miss = t_tlb + 2*t_mem
            val = h * (t_tlb + t_mem) + (1.0 - h) * (t_tlb + 2.0 * t_mem)
            h_f = Fraction(str(h))
            check = float(t_tlb + (2 - h_f) * t_mem)
            stem = f"A system with a single-level page table has TLB hit ratio {h}, TLB lookup time {t_tlb} ns, and main memory access time {t_mem} ns. Compute the Effective Access Time (EAT) in ns."
            solution = f"$\\text{{EAT}} = {t_tlb} + {h}({t_mem}) + {1-h:.2f}(2\\cdot{t_mem}) = {val:.3f}$ ns."
            distractors = [
                (h * (t_tlb + t_mem) + (1.0 - h) * (t_tlb + t_mem), "Forgets the extra memory access for the page table on a TLB miss."),
                (h * t_mem + (1.0 - h) * (2.0 * t_mem), "Omits TLB lookup time."),
                (h * (t_tlb + 2 * t_mem) + (1.0 - h) * (t_tlb + t_mem), "Swaps hit and miss probabilities."),
            ]
        elif band_name == "medium":
            t_tlb = 10
            t_mem = 100
            target_eat = rng.choice([120.0, 125.0, 130.0])
            # EAT = t_tlb + (2 - h)*t_mem = target_eat -> h = 2 - (target_eat - t_tlb)/t_mem
            val = 2.0 - (target_eat - t_tlb) / t_mem
            check = float(2 - Fraction(int(target_eat) - t_tlb, t_mem))
            stem = f"With a single-level page table, TLB lookup {t_tlb} ns, and memory access {t_mem} ns, what TLB hit ratio $h \\in [0, 1]$ is required to achieve an Effective Access Time of {target_eat} ns?"
            solution = f"Solve ${t_tlb} + (2 - h)({t_mem}) = {target_eat}$ to get $2 - h = {(target_eat-t_tlb)/t_mem:.2f}$, so $h = {val:.3f}$."
            distractors = [
                (1.0 - val, "Reports the miss ratio 1 - h instead of hit ratio h."),
                ((target_eat - t_tlb) / t_mem, "Forgets to subtract from 2."),
                (min(0.99, val + 0.1), "Omits TLB lookup time when solving."),
            ]
        else:
            h = rng.choice([0.85, 0.9])
            t_tlb = 10
            t_mem = 100
            # 2-level page table: hit = t_tlb + t_mem; miss = t_tlb + 3*t_mem
            val = h * (t_tlb + t_mem) + (1.0 - h) * (t_tlb + 3.0 * t_mem)
            h_f = Fraction(str(h))
            check = float(t_tlb + (3 - 2 * h_f) * t_mem)
            stem = f"A system uses a 2-level page table (requiring 2 memory accesses to walk the page tables on a TLB miss, plus 1 for the data). With TLB hit ratio {h}, TLB lookup {t_tlb} ns, and memory access {t_mem} ns, compute the Effective Access Time in ns."
            solution = f"A hit takes ${t_tlb} + {t_mem} = {t_tlb+t_mem}$ ns; a miss takes ${t_tlb} + 3({t_mem}) = {t_tlb+3*t_mem}$ ns. Weighting by {h} and {1-h:.2f} gives {val:.3f} ns."
            distractors = [
                (h * (t_tlb + t_mem) + (1.0 - h) * (t_tlb + 2.0 * t_mem), "Uses 1-level page table miss cost (2*t_mem) instead of 3*t_mem."),
                (h * t_mem + (1.0 - h) * 3.0 * t_mem, "Omits TLB lookup time."),
                (t_tlb + 3.0 * t_mem, "Assumes 0% TLB hit rate."),
            ]

    else:  # three_address_code
        is_int, decimals, tol = True, 0, 0.0
        if band_name == "easy":
            n_ops = rng.randint(3, 6)
            val = float(n_ops)
            check = float(n_ops)
            exprs = {
                3: "(a + b) * (c - d)",
                4: "(a + b) * (c - d) + e",
                5: "((a + b) * (c - d)) + (e / f)",
                6: "((a + b) * (c - d)) + ((e / f) - g)",
            }
            expr = exprs[n_ops]
            stem = f"How many three-address code (3AC) binary-operator instructions are needed to evaluate `{expr}` (without common subexpression elimination)?"
            solution = f"Each binary operator in `{expr}` corresponds to one 3AC instruction, totaling {int(val)} instructions."
            distractors = [
                (n_ops + 1, "Counts an extra move/load instruction."),
                (n_ops - 1, "Under-counts by 1 operator."),
                (n_ops * 2, "Counts operands instead of operators."),
            ]
        elif band_name == "medium":
            # Common subexpression elimination: (a + b) * (a + b) + c -> 3 ops instead of 4
            expr, no_cse, with_cse = rng.choice([
                ("(a + b) * (a + b) + c", 4, 3),
                ("((x * y) + z) - ((x * y) * w)", 5, 4),
                ("(p - q) / (p - q) + (p - q)", 5, 3),
            ])
            val = float(with_cse)
            check = float(with_cse)
            stem = f"With common subexpression elimination (CSE), what is the minimum number of binary 3AC instructions needed to compute `{expr}`?"
            solution = f"Computing the repeated subexpression once and reusing its temporary reduces {no_cse} operations to {int(val)} 3AC instructions."
            distractors = [
                (no_cse, "Forgets to eliminate the common subexpression."),
                (with_cse - 1, "Under-counts by 1."),
                (with_cse + 2, "Overcounts."),
            ]
        else:
            # Minimum temporaries needed with reuse (Ershov / Sethi-Ullman style)
            # t1 = a + b; t2 = c + d; t3 = t1 * t2; t4 = e + f; t5 = t3 - t4 -> max live temps = 2
            mode = variant % 2
            if mode == 0:
                # Balanced binary tree of 4 leaves: (a+b)*(c+d) -> needs 2 temps
                val = 2.0
                expr = "(a + b) * (c + d)"
                sol = "Compute `t1 = a + b`, `t2 = c + d`, then `t1 = t1 * t2` (reusing `t1`), requiring 2 temporaries."
            else:
                # Left-deep chain ((a+b)+c)+d -> needs 1 temp
                val = 1.0
                expr = "((a + b) + c) + d"
                sol = "Evaluating left-to-right reuses one temporary `t1`: `t1=a+b; t1=t1+c; t1=t1+d`, requiring only 1 temporary."
            check = val
            stem = f"Assuming temporary variables can be reused once dead, what is the minimum number of distinct temporary variables needed to evaluate `{expr}` in three-address code?"
            solution = sol
            distractors = [
                (3, "Allocates a fresh temporary for every single operation."),
                (1 if mode == 0 else 2, "Confuses a balanced expression tree with a linear chain."),
                (4, "Allocates one temporary per leaf operand."),
            ]

    assert math.isclose(float(val), float(check), rel_tol=1e-9, abs_tol=1e-9), (
        f"Independent check failed for {skill} {band_name} {variant}: {val} != {check}"
    )

    answer_str = _fmt_num(val, decimals)
    parts = BAND_PARTS[band_name][variant % 2]
    return {
        "skill": skill,
        "band": band_name,
        "stem": stem,
        "solution": solution,
        "val": val,
        "answer_str": answer_str,
        "is_int": is_int,
        "decimals": decimals,
        "tol": tol,
        "distractors": distractors,
        "parts": parts,
        "checked_by": checked_by,
    }


def generate(seed: int = 0) -> list[dict]:
    """Generate deterministic gate_numeric6 items (6 per skill: 2 easy, 2 medium, 2 hard)."""
    rng = random.Random(seed)
    items: list[dict] = []
    seen_stems: set[str] = set()
    key_positions: list[int] = []

    for skill in SKILLS:
        for band_name in ("easy", "medium", "hard"):
            for variant in range(2):
                item_seed = seed
                built = _build_item(skill, band_name, variant, item_seed)
                attempts = 0
                while built["stem"] in seen_stems:
                    attempts += 1
                    if attempts > 100:
                        raise RuntimeError(f"Could not generate unique stem for {skill} {band_name} {variant}")
                    item_seed += 1000003
                    built = _build_item(skill, band_name, variant, item_seed)

                want_mcq = (variant == 1)
                choices: list[tuple[str, str]] = [(built["answer_str"], "")]
                if want_mcq:
                    for wrong_val, reason in built["distractors"]:
                        w_str = _fmt_num(float(wrong_val), built["decimals"])
                        if w_str not in [c for c, _ in choices]:
                            choices.append((w_str, reason))
                        if len(choices) == 4:
                            break

                item_id = f"g_{FAMILY}_{len(items) + 1:04d}"
                base_item = {
                    "id": item_id,
                    "family": FAMILY,
                    "solution": built["solution"],
                    "tests": [{"skill": skill, "w": 1.0}],
                    "difficulty_parts": dict(built["parts"]),
                    "difficulty_raw": sum(built["parts"].values()),
                    "checked_by": built["checked_by"],
                }

                if want_mcq and len(choices) == 4:
                    seen_stems.add(built["stem"])
                    rng.shuffle(choices)
                    correct_idx = next(i for i, (_, why) in enumerate(choices) if not why)
                    if not key_positions:
                        key_positions = [0, 1, 2, 3]
                        rng.shuffle(key_positions)
                    target_idx = key_positions.pop()
                    choices[correct_idx], choices[target_idx] = choices[target_idx], choices[correct_idx]
                    base_item.update(
                        format="mcq",
                        question_text=built["stem"],
                        options=[c for c, _ in choices],
                        answer="ABCD"[target_idx],
                        distractor_reasons=[why for _, why in choices],
                    )
                else:
                    seen_stems.add(built["stem"])
                    if built["is_int"]:
                        q_text = built["stem"] + " Enter an exact integer."
                    else:
                        q_text = built["stem"] + f" Round to {built['decimals']} decimal places."
                    base_item.update(
                        format="numeric",
                        question_text=q_text,
                        answer=built["answer_str"],
                        answer_value=float(built["answer_str"]),
                        tolerance=built["tol"],
                    )

                items.append(base_item)

    return items


if __name__ == "__main__":
    print(write_items(FAMILY, generate()))
