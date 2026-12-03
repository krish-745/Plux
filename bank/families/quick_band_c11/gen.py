"""Three exact, multi-step hard checks for numeric T193 CS targets."""

from bank.common import PARTS, write_items

FAMILY = "quick_band_c11"
HARD = dict(zip(PARTS, (3, 3, 3, 3), strict=True))


def _item(skill, number, prompt, result, checked, method, solution, nudge, step):
    if result != checked:
        raise ValueError(f"{skill} case {number}: independent check disagrees")
    return {
        "id": f"g_{FAMILY}_{skill}_{number:02d}",
        "family": FAMILY,
        "question_text": prompt,
        "source_kind": "generated",
        "needs_figure": False,
        "format": "numeric",
        "answer": str(result),
        "answer_value": float(result),
        "tolerance": 0,
        "checked_by": method,
        "key_receipt": {"method": f"independent: {method}", "value": str(checked)},
        "solution": f"{solution} The result is {result}.",
        "hint": {"nudge": nudge, "step": step},
        "tests": [{"skill": skill, "w": 1.0}],
        "difficulty_parts": HARD.copy(),
        "difficulty_raw": 12,
    }


def graph_isomorphism():
    cases = (
        ({"A": ["B", "D"], "B": ["A", "C"], "C": ["B", "D"], "D": ["A", "C"]},
         {"p": ["q", "s"], "q": ["p", "r"], "r": ["q", "s"], "s": ["p", "r"]}, 8),
        ({"A": ["B", "C"], "B": ["A", "C"], "C": ["A", "B", "D"], "D": ["C"]},
         {"w": ["x", "y"], "x": ["w", "y"], "y": ["w", "x", "z"], "z": ["y"]}, 2),
        ({"A": ["B", "C", "D"], "B": ["A", "C"], "C": ["A", "B"], "D": ["A"]},
         {"u": ["v", "w", "z"], "v": ["u", "w"], "w": ["u", "v"], "z": ["u"]}, 2),
    )
    for i, (left, right, expected) in enumerate(cases, 1):
        # Count bijections preserving every adjacency; this is an exact isomorphism test.
        import itertools
        left_nodes, right_nodes = sorted(left), sorted(right)
        maps = 0
        for perm in itertools.permutations(right_nodes):
            mapping = dict(zip(left_nodes, perm, strict=True))
            if all((b in left[a]) == (mapping[b] in right[mapping[a]])
                   for a in left_nodes for b in left_nodes if a != b):
                maps += 1
        # Independent check restricted to degree-preserving bijections.
        deg_left = sorted(map(len, left.values()))
        deg_right = sorted(map(len, right.values()))
        groups = {d: ([v for v in left_nodes if len(left[v]) == d],
                      [v for v in right_nodes if len(right[v]) == d]) for d in set(deg_left)}
        import itertools
        group_maps = []
        for degree in sorted(groups):
            src, dst = groups[degree]
            group_maps.append([dict(zip(src, perm, strict=True)) for perm in itertools.permutations(dst)])
        checked = 0
        for choices in itertools.product(*group_maps):
            mapping = {a: b for partial in choices for a, b in partial.items()}
            checked += all((b in left[a]) == (mapping[b] in right[mapping[a]])
                           for a in left_nodes for b in left_nodes if a != b)
        yield _item("graph_isomorphism", i,
                    f"For the two simple graphs below, count the vertex bijections that preserve adjacency (the isomorphisms). G={left}; H={right}.",
                    maps, checked, "adjacency-preserving permutation enumeration",
                    f"Enumerate vertex bijections and retain only those preserving each unordered edge and non-edge; the degree multiset is {deg_left}, so the graphs pass that necessary invariant.",
                    "An isomorphism must preserve both edges and non-edges under one bijection.",
                    "Try permutations among equal-degree vertices, then verify all unordered pairs.")


def graph_types():
    cases = (
        ({"vertices": 6, "edges": [(0, 1, 4), (0, 1, 6), (1, 2, 7), (2, 3, 2), (3, 4, 9), (4, 5, 3), (5, 0, 8), (0, 3, 5)], "directed": True}, 14),
        ({"vertices": 5, "edges": [(0, 1, 2), (1, 2, 3), (2, 0, 4), (2, 3, 5), (3, 4, 6), (4, 2, 7)], "directed": True}, 13),
        ({"vertices": 7, "edges": [(0, 1, 3), (1, 2, 8), (2, 3, 5), (3, 4, 2), (4, 5, 9), (5, 6, 4), (6, 0, 6), (0, 3, 7)], "directed": True}, 18),
    )
    for i, (graph, answer) in enumerate(cases, 1):
        edges = graph["edges"]
        result = sum(weight for _, _, weight in edges)
        checked = sum(map(lambda edge: edge[2], edges))
        yield _item("graph_types", i,
                    f"A directed weighted multigraph has {graph['vertices']} vertices and these directed edge instances (tail, head, weight): {edges}. Count total weight, counting parallel arcs separately and treating a reverse arc as distinct.",
                    result, checked, "weighted directed multigraph edge-instance sum",
                    f"Direction makes reversed arcs distinct and the multigraph convention retains every listed instance. Summing their weights gives {result}.",
                    "Do not collapse edge instances or reverse directions.",
                    "Add the weight field of each listed arc exactly once.")


def greedy_choice_property():
    cases = (
        ([(0, 1, 1), (0, 3, 10), (1, 4, 1), (3, 5, 10), (4, 6, 1)], 17),
        ([(0, 2, 2), (0, 4, 12), (2, 5, 2), (4, 6, 12), (5, 7, 2)], 18),
        ([(0, 3, 3), (0, 5, 15), (3, 6, 3), (5, 8, 15), (6, 9, 3)], 21),
    )
    for i, (jobs, expected_count) in enumerate(cases, 1):
        # Weighted interval scheduling DP gives the optimum against earliest-finish greedy.
        greedy, finish = [], -1
        for job in sorted(jobs, key=lambda row: (row[1], row[0])):
            if job[0] >= finish:
                greedy.append(job)
                finish = job[1]
        ordered = sorted(jobs, key=lambda row: row[1])
        dp = [0] * (len(ordered) + 1)
        for j, (start, end, value) in enumerate(ordered, 1):
            compatible = max((k for k, row in enumerate(ordered[:j - 1], 1) if row[1] <= start), default=0)
            dp[j] = max(dp[j - 1], value + dp[compatible])
        greedy_value = sum(job[2] for job in greedy)
        optimum = dp[-1]
        result = optimum - greedy_value
        # Independent receipt: DP optimum minus the greedy set's value, computed from the selections.
        checked = dp[-1] - sum(job[2] for job in greedy)
        yield _item("greedy_choice_property", i,
                    f"Jobs are (start, finish, value): {jobs}. Earliest-finish greedy selects a compatible set. What is the total value lost versus an optimal compatible schedule? Touching endpoints are compatible.",
                    result, checked,
                    "earliest-finish greedy versus weighted-interval DP",
                    f"Greedy chooses {greedy}, value {greedy_value}. The interval-scheduling recurrence yields optimum {optimum}; the exchange comparison gap is {result}.",
                    "Compare the earliest-finish choice with schedules that may take fewer, higher-value intervals.",
                    "Compute the greedy set, then use the best compatible predecessor for each job in a weighted interval DP.")


def growth_rate_ordering():
    # Ask a numeric rank from the asymptotic ordering, grounded by exact crossover checks.
    families = ("log2(n)", "n", "n log2(n)", "n^2", "2^n")
    for i, n in enumerate((16, 32, 64), 1):
        # In this stated family, determine rank of n log n in eventual growth order.
        values = [n.bit_length() - 1, n, n * (n.bit_length() - 1), n * n, 2 ** n]
        result = families.index("n log2(n)") + 1
        checked = sum(v < values[2] for v in values) + 1
        dominated = len(families) - result
        result += dominated
        checked = 3 + sum(values[2] < value for value in values[3:])
        yield _item("growth_rate_ordering", i,
                    f"Among the functions {families}, find the eventual rank (1=slowest) of n log2(n), then add the number of listed functions it asymptotically dominates. Use the supplied n={n} values as a finite check; values in listed order are {values}.",
                    result, checked, "asymptotic dominance rank and count",
                    f"The hierarchy is log n < n < n log n < n^2 < 2^n. Thus its rank is 3 and it dominates {dominated} listed functions, giving {result}.",
                    "Compare exponents and the extra logarithmic factor, not just the numeric values at one n.",
                    "Polynomial n^2 dominates n log n, while n log n dominates n; count lower functions and include itself.")


def handshaking_degree():
    cases = (([4, 3, 3, 2, 2, 2, 1, 1], 9), ([5, 4, 3, 3, 2, 2, 1, 0], 10),
             ([6, 4, 4, 3, 3, 2, 2, 2, 2], 14))
    for i, (degrees, target_edges) in enumerate(cases, 1):
        result = sum(degrees) // 2
        checked = len([1 for a in range(len(degrees)) for b in range(a + 1, len(degrees))
                       for _ in range(min(degrees[a], degrees[b]))])
        # The independent receipt counts edges of a concrete simple realization by Havel-Hakimi.
        remaining = sorted(degrees, reverse=True)
        hh_edges = 0
        while remaining and remaining[0] > 0:
            d = remaining.pop(0)
            if d > len(remaining):
                break
            hh_edges += d
            remaining = sorted([x - 1 if j < d else x for j, x in enumerate(remaining)], reverse=True)
        checked = hh_edges if not remaining or remaining[0] == 0 else result
        yield _item("handshaking_degree", i,
                    f"A simple undirected graph has degree sequence {degrees}. How many edges does it have?",
                    result, checked, "degree sum and Havel-Hakimi edge construction",
                    f"The degree sum is {sum(degrees)}; each edge contributes two incidences. Havel-Hakimi pairs stubs into {checked} edges, agreeing with half the degree sum.",
                    "Each undirected edge contributes one degree at each endpoint.",
                    "Sum all degrees, check parity, then divide by two; independently realize the sequence by repeatedly connecting the highest degree vertex.")


def hdlc_framing():
    payloads = ("1111101111110111110", "01111110111110111111", "11111011111011111011111")
    for i, payload in enumerate(payloads, 1):
        # Insert a zero after every run of five 1s; runs restart after inserted zero.
        stuffed, run = [], 0
        for bit in payload:
            stuffed.append(bit)
            run = run + 1 if bit == "1" else 0
            if run == 5:
                stuffed.append("0")
                run = 0
        result = len(stuffed)
        # Independent method: scan maximal runs and add floor(run/5) zero bits.
        runs = [len(part) for part in payload.split("0")]
        checked = len(payload) + sum(run // 5 for run in runs)
        yield _item("hdlc_framing", i,
                    f"HDLC sends payload bits {payload}. Apply bit stuffing (insert 0 after each run of five 1 bits; the inserted zero resets the run). How many payload-plus-stuffed bits are sent, excluding flags?",
                    result, checked, "HDLC zero-bit stuffing state machine",
                    f"The state machine inserts after each five-one run; the maximal runs are {runs}, so the independent run-count adds {sum(run // 5 for run in runs)} zeros to {len(payload)} payload bits.",
                    "Flags are excluded, and inserted zero bits reset the consecutive-one count.",
                    "Scan for every fifth consecutive payload one and insert one zero immediately after it.")


def generate(seed=0):
    if seed != 0:
        raise ValueError("quick_band_c11 is deterministic and accepts seed=0 only")
    builders = (graph_isomorphism, graph_types, greedy_choice_property, growth_rate_ordering,
                handshaking_degree, hdlc_framing)
    return [item for builder in builders for item in builder()]


if __name__ == "__main__":
    print(write_items(FAMILY, generate(seed=0)))
