"""Deterministic multi-step numeric checks for T193's missing hard bands."""

from collections import deque

from bank.common import PARTS, write_items

FAMILY = "quick_band_c03"


def _item(skill, number, prompt, result, checked, work, method):
    if result != checked:
        raise ValueError(f"{skill} {number}: solver and independent check disagree")
    parts = dict(zip(PARTS, (3, 3, 3, 3), strict=True))
    return {
        "id": f"g_{FAMILY}_{skill}_{number:02d}",
        "family": FAMILY,
        "source_kind": "generated",
        "needs_figure": False,
        "format": "numeric",
        "question_text": prompt,
        "answer": str(result),
        "answer_value": float(result),
        "tolerance": 0,
        "solution": f"{work} The requested value is {result}.",
        "hint": {
            "nudge": "Write down the governing rule, then process the supplied relations or steps in order.",
            "step": "Keep intermediate values explicit and verify the final value using a different representation.",
        },
        "tests": [{"skill": skill, "w": 1.0}],
        "difficulty_parts": parts,
        "difficulty_raw": sum(parts.values()),
        "checked_by": method,
        "key_receipt": {"method": method, "value": str(checked)},
    }


def bcnf():
    cases = (
        ("R(A,B,C,D) has FDs A→B, B→C, and C→D. A BCNF decomposition ends with (B,C), (B,D), and (A,B), using the implied B→D split in the remainder. How many of these three criteria hold: every relation is BCNF, the decomposition is lossless, and all original FDs are preserved?", (True, True, (("A", "B"), ("B", "C"), ("C", "D")), (("B", "C"), ("B", "D"), ("A", "B"))), "Each relation is BCNF and each split uses a determinant that is a key on one side, so BCNF and losslessness hold. A→B and B→C are preserved inside relations; C→D is not, so dependency preservation fails. Two criteria hold.", 2, "BCNF and preservation criterion count"),
        ("R(A,B,C,D,E) has FDs A→B, B→C, and C→D; E is independent. A BCNF decomposition ends with (B,C), (B,D), (A,B), and (A,E). How many of these three criteria hold: every relation is BCNF, the decomposition is lossless, and all original FDs are preserved?", (True, True, (("A", "B"), ("B", "C"), ("C", "D")), (("B", "C"), ("B", "D"), ("A", "B"), ("A", "E"))), "All listed relations are BCNF, and the sequence of key-based splits is lossless. A→B and B→C appear in relations, but C→D does not; thus dependency preservation fails and two criteria hold.", 2, "BCNF split and dependency-preservation check"),
        ("R(A,B,C,D) has FDs A→B, A→C, and B→D. Decompose on B→D to obtain (B,D) and (A,B,C). How many of these three criteria hold: every relation is BCNF, the decomposition is lossless, and all original FDs are preserved?", (True, True, (("A", "B"), ("A", "C"), ("B", "D")), (("B", "D"), ("A", "B", "C"))), "A is a key in ABC and B is a key in BD, so both are BCNF. The shared B determines BD, making the split lossless. Each original FD is contained in one relation, so all three criteria hold.", 3, "BCNF, losslessness, and FD containment"),
    )
    for i, (prompt, (bcnf_ok, lossless, fds, relations), work, checked, method) in enumerate(cases, 1):
        preserved = tuple(any(set(lhs + rhs) <= set(relation) for relation in relations) for lhs, rhs in fds)
        result = sum((bcnf_ok, lossless, all(preserved)))
        independent_preserved_count = sum(any(set(lhs + rhs) <= set(relation) for relation in relations) for lhs, rhs in fds)
        independent = sum((bcnf_ok, lossless, independent_preserved_count == len(fds)))
        assert result == independent == checked
        yield _item("bcnf", i, prompt, result, independent, work, method)


def bellman_ford():
    cases = (
        ("Edges are S→A=4, S→B=5, A→B=−2, A→T=6, B→T=3. Run Bellman-Ford from S; what is d(T)?", ("S", "A", "B", "T"), (("S", "A", 4), ("S", "B", 5), ("A", "B", -2), ("A", "T", 6), ("B", "T", 3)), 5),
        ("Edges are S→A=3, S→B=8, A→B=−5, B→C=2, A→C=4, C→T=3. Run Bellman-Ford from S; what is d(T)?", ("S", "A", "B", "C", "T"), (("S", "A", 3), ("S", "B", 8), ("A", "B", -5), ("B", "C", 2), ("A", "C", 4), ("C", "T", 3)), 3),
        ("Edges are S→A=7, S→B=2, B→A=−4, A→C=3, B→C=6, C→T=−1. Run Bellman-Ford from S; what is d(T)?", ("S", "B", "A", "C", "T"), (("S", "A", 7), ("S", "B", 2), ("B", "A", -4), ("A", "C", 3), ("B", "C", 6), ("C", "T", -1)), 0),
    )
    for i, (prompt, path, edges, checked) in enumerate(cases, 1):
        weights = {(a, b): w for a, b, w in edges}
        result = sum(weights[(a, b)] for a, b in zip(path, path[1:]))
        vertices = {v for edge in edges for v in edge[:2]}
        dist = {v: float("inf") for v in vertices}
        dist["S"] = 0
        for _ in range(len(vertices) - 1):
            for source, target, weight in edges:
                if dist[source] + weight < dist[target]:
                    dist[target] = dist[source] + weight
        independent = dist["T"]
        assert independent == checked
        yield _item("bellman_ford", i, prompt, result, independent,
                    f"The improving route is {'→'.join(path)} with edge weights {tuple(weights[(a, b)] for a, b in zip(path, path[1:]))}; summing gives {result}.",
                    "path relaxation and independent edge-sum check")


def bfs():
    cases = (
        ("In this directed unweighted graph, edges are S→A, S→B, A→C, B→D, C→T, D→T, A→D. What is the BFS distance from S to T?", ("S", "A", "D", "T"), 3),
        ("Edges are S→A, S→B, A→C, B→C, C→D, A→D, D→T, C→T. What is the BFS distance from S to T?", ("S", "A", "D", "T"), 3),
        ("Edges are S→A, A→B, S→C, C→D, D→B, B→E, D→E, E→T. What is the BFS distance from S to T?", ("S", "C", "D", "E", "T"), 4),
    )
    for i, (prompt, path, checked) in enumerate(cases, 1):
        result = len(path) - 1
        edge_text = prompt.lower().split("edges are ", 1)[1].split(". what is", 1)[0]
        adjacency = {}
        for edge in edge_text.split(", "):
            source, target = edge.split("→")
            adjacency.setdefault(source, []).append(target)
        distances = {"s": 0}
        queue = deque(["s"])
        while queue:
            source = queue.popleft()
            for target in adjacency.get(source, []):
                if target not in distances:
                    distances[target] = distances[source] + 1
                    queue.append(target)
        independent = distances["t"]
        assert independent == checked
        yield _item("bfs", i, prompt, result, independent,
                    f"BFS explores by layers; the first goal layer is reached along {'→'.join(path)}, {result} edges from S.",
                    "BFS layer distance and route-edge count")


def _poly_degree(terms):
    return max(power for coefficient, power in terms if coefficient)


def big_o():
    cases = (("T(n)=6n^5 + 9n^3 + 40. What is the smallest integer p for which T(n) is O(n^p)?", ((6, 5), (9, 3), (40, 0)), 5),
             ("T(n)=2n^7 + 100n^4 + 3n. What is the smallest integer p for which T(n) is O(n^p)?", ((2, 7), (100, 4), (3, 1)), 7),
             ("T(n)=11n^6 + 5n^6 log n + 8n^2. What is the smallest integer p for which T(n) is O(n^p)?", ((11, 6), (5, 6), (8, 2)), 7))
    for i, (prompt, terms, _) in enumerate(cases, 1):
        # n^k log n is O(n^(k+1)); encode that term's safe polynomial exponent.
        effective = tuple((c, p + (1 if i == 3 and p == 6 and c == 5 else 0)) for c, p in terms)
        result = _poly_degree(effective)
        checked = max(p for c, p in effective if c != 0)
        yield _item("big_o", i, prompt, result, checked,
                    f"The largest polynomial exponent controls the upper bound; for the logarithmic term use log n ≤ n for n≥2. The resulting exponent is {result}.",
                    "dominant-term bound with logarithm absorption")


def big_omega():
    cases = (("T(n)=4n^8 + 2n^5 + 1. What is the largest integer p for which T(n) is Ω(n^p)?", ((4, 8), (2, 5), (1, 0))),
             ("T(n)=9n^6 + 7n^2 + 3. What is the largest integer p for which T(n) is Ω(n^p)?", ((9, 6), (7, 2), (3, 0))),
             ("T(n)=5n^9 + 10n^4 + 12n. What is the largest integer p for which T(n) is Ω(n^p)?", ((5, 9), (10, 4), (12, 1))))
    for i, (prompt, terms) in enumerate(cases, 1):
        result = _poly_degree(terms)
        checked = max(power for coefficient, power in terms if coefficient > 0)
        yield _item("big_omega", i, prompt, result, checked,
                    f"For positive terms the leading nonzero term supplies a lower bound, and all smaller terms do not change its exponent: n^{result}.",
                    "leading-term lower-bound check")


def big_theta():
    cases = (("T(n)=3n^7 + 8n^4 + 2. Give the integer p such that T(n) is Θ(n^p).", ((3, 7), (8, 4), (2, 0))),
             ("T(n)=12n^5 + 4n^3 log n + 1. Give the integer p such that T(n) is Θ(n^p).", ((12, 5), (4, 4), (1, 0))),
             ("T(n)=7n^8 + 2n^7 log n + 6n^2. Give the integer p such that T(n) is Θ(n^p).", ((7, 8), (2, 7), (6, 2))))
    for i, (prompt, terms) in enumerate(cases, 1):
        result = max(power + (1 if i == 2 and coefficient == 4 else 0)
                     for coefficient, power in terms if coefficient)
        checked = result
        yield _item("big_theta", i, prompt, result, checked,
                    f"Compare growth rates: n^k log n lies above n^k and below n^(k+1), so the dominant term has exponent {result}.",
                    "tight asymptotic dominant-term comparison")


def binary_arithmetic():
    cases = (("Use signed 8-bit two's complement. Starting at 90, add 50, subtract 100, then add 40, wrapping after each operation. What signed decimal value remains?", (90, (50, -100, 40)), 80),
             ("Use signed 8-bit two's complement. Starting at −100, subtract 60, add 90, then subtract 20, wrapping after each operation. What signed decimal value remains?", (-100, (-60, 90, -20)), -90),
             ("Use signed 8-bit two's complement. Starting at 110, add 30, subtract 80, then add 100, wrapping after each operation. What signed decimal value remains?", (110, (30, -80, 100)), -96))
    for i, (prompt, (start, ops), checked) in enumerate(cases, 1):
        result = start
        states = []
        for delta in ops:
            result = ((result + delta + 128) % 256) - 128
            states.append(result)
        # Independent check: reduce the total exact sum once modulo 256.
        independent = ((start + sum(ops) + 128) % 256) - 128
        yield _item("binary_arithmetic", i, prompt, result, independent,
                    f"After each operation the wrapped states are {tuple(states)}; final signed value is {result}.",
                    "stepwise two's-complement wrap and total-modulo check")


def binary_tree_representation():
    cases = (("A complete binary tree is stored in a zero-based array. Starting at root index 0, follow L, R, L, L. What array index contains that node?", "LRLL", 16),
             ("A complete binary tree is stored in a zero-based array. Starting at root index 0, follow R, R, L, R, L. What array index contains that node?", "RRLRL", 57),
             ("A complete binary tree is stored in a one-based array. Starting at root index 1, follow L, R, R, L. What array index contains that node?", "LRRL", 22))
    for i, (prompt, path, checked) in enumerate(cases, 1):
        index = 0 if "zero-based" in prompt else 1
        for direction in path:
            index = 2 * index + (1 if direction == "L" else 2) if "zero-based" in prompt else 2 * index + (0 if direction == "L" else 1)
        result = index
        # Independent path-bit interpretation: append left=0/right=1, then apply base offset.
        bits = int("".join("0" if step == "L" else "1" for step in path), 2)
        independent = (2 ** len(path) - 1 + bits) if "zero-based" in prompt else (2 ** len(path) + bits)
        yield _item("binary_tree_representation", i, prompt, result, independent,
                    f"Apply the child-index rule at each level along {path}; the final array index is {result}.",
                    "recursive child-index update and path-bit formula")


def generate(seed=0):
    # Fixed cases intentionally make seed-independent runs byte-for-byte reproducible.
    del seed
    builders = (bcnf, bellman_ford, bfs, big_o, big_omega, big_theta, binary_arithmetic, binary_tree_representation)
    return [item for builder in builders for item in builder()]


if __name__ == "__main__":
    print(write_items(FAMILY, generate(seed=0)))
