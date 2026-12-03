"""Deterministic numeric checks for T193 medium-band targets."""
from collections import defaultdict, deque
from itertools import count

from bank.common import PARTS, write_items

FAMILY = "quick_band_c30"
MEDIUM = dict(zip(PARTS, (2, 2, 2, 2), strict=True))


def item(skill, i, prompt, answer, receipt, method, check_method, solution, nudge, step):
    if answer != receipt:
        raise ValueError(f"{skill} case {i}: independent receipt disagrees")
    return {
        "id": f"g_{FAMILY}_{skill}_{i:02d}", "family": FAMILY,
        "question_text": prompt, "source_kind": "generated", "needs_figure": False,
        "format": "numeric", "answer": str(answer), "answer_value": float(answer),
        "tolerance": 0, "checked_by": method,
        "key_receipt": {"method": check_method, "value": str(receipt)},
        "solution": f"{solution} The result is {answer}.",
        "hint": {"nudge": nudge, "step": step},
        "tests": [{"skill": skill, "w": 1.0}],
        "difficulty_parts": MEDIUM.copy(), "difficulty_raw": 8,
    }


def countability():
    for i, (x, y) in enumerate(((2, 3), (4, 2), (1, 7)), 1):
        diagonal = x + y
        earlier = diagonal * (diagonal + 1) // 2
        ans = earlier + x
        order = [
            (left, total - left)
            for total in range(diagonal + 1)
            for left in range(total + 1)
        ]
        check = order.index((x, y))
        yield item("countability", i,
            "Enumerate pairs of nonnegative integers by increasing coordinate sum. "
            "Within each sum, list pairs by increasing first coordinate, starting at index 0 for (0, 0). "
            f"What is the index of ({x}, {y}) in this bijection?",
            ans, check, "closed-form diagonal rank", "explicit pair enumeration",
            f"All diagonals before sum {diagonal} contribute {earlier} pairs. "
            f"On the target diagonal, {x} pairs have a smaller first coordinate.",
            "Pairs with one fixed coordinate sum form a finite diagonal.",
            "Add the lengths of the earlier diagonals, then count the preceding pairs on the target diagonal.")


def critical_points_hessian_test():
    for i, h in enumerate((((6, 2), (2, 4)), ((-4, 0), (0, -2)), ((1, 3), (3, 1))), 1):
        tr = h[0][0] + h[1][1]
        det = h[0][0] * h[1][1] - h[0][1] * h[1][0]
        ans = 2 if det > 0 and tr > 0 else 0 if det > 0 and tr < 0 else 1
        pivot = h[0][0]
        # Completing the square leaves diagonal coefficients a and det(H)/a.
        second_sign = (h[1][1] * pivot - h[0][1] ** 2) * pivot
        check = int(pivot > 0) + int(second_sign > 0)
        yield item("critical_points_hessian_test", i,
            f"At a critical point the Hessian is {h}. How many positive eigenvalues does it have, counted with multiplicity?",
            ans, check, "Hessian trace and determinant", "quadratic-form square completion",
            f"Trace={tr}, determinant={det}; their signs determine that {ans} eigenvalues are positive.",
            "For a symmetric 2×2 Hessian, use its trace and determinant to distinguish the eigenvalue signs.",
            "Compute trace and determinant; a negative determinant means one eigenvalue of each sign.")


def cyk_parsing():
    binary = {("A", "B"): {"S"}, ("B", "C"): {"B"}}
    lexical = {"a": {"A"}, "b": {"B", "C"}}
    for i, word in enumerate(("babb", "abab", "bbaab"), 1):
        n = len(word)
        table = {(j, 1): set(lexical.get(ch, ())) for j, ch in enumerate(word)}
        for length in range(2, n + 1):
            for start in range(n - length + 1):
                found = set()
                for cut in range(1, length):
                    left, right = table[start, cut], table[start + cut, length - cut]
                    for pair, parents in binary.items():
                        if pair[0] in left and pair[1] in right:
                            found.update(parents)
                table[start, length] = found
        ans = sum(bool(x) for x in table.values())
        memo = {}
        def derives(start, length, sym):
            key = (start, length, sym)
            if key not in memo:
                if length == 1:
                    memo[key] = sym in lexical.get(word[start], set())
                else:
                    memo[key] = any(
                        sym in parents and derives(start, cut, pair[0])
                        and derives(start + cut, length - cut, pair[1])
                        for cut in range(1, length) for pair, parents in binary.items())
            return memo[key]
        check = sum(any(derives(s, length, v) for v in "SABC")
                    for length in range(1, n + 1) for s in range(n - length + 1))
        yield item("cyk_parsing", i,
            f"For the CNF grammar S→AB, A→a, B→BC|b, C→b, run CYK on {word!r}. How many substring cells have a nonempty nonterminal set?",
            ans, check, "bottom-up CYK", "top-down grammar derivability",
            f"Initialize lexical cells and combine binary splits. Occupied spans, counted by length, are "
            f"{[sum(bool(table[s, length]) for s in range(n - length + 1)) for length in range(1, n + 1)]}.",
            "Each table cell represents one contiguous substring.",
            "Count occupied one-symbol cells, then occupied longer spans.")


def data_communication_basics():
    for i, (b, m, snr) in enumerate(((3, 8, 15), (2, 4, 31), (5, 16, 31)), 1):
        nyq = 2 * b * (m.bit_length() - 1)
        sha = b * (snr.bit_length())
        ans = min(nyq, sha)
        signal_sequences = m ** (2 * b)
        channel_sequences = (1 + snr) ** b
        check = next(rate for rate in count(1) if 2**rate > min(signal_sequences, channel_sequences)) - 1
        yield item("data_communication_basics", i,
            f"A channel has bandwidth {b} kHz, {m} signal levels, and S/N={snr}. Using Nyquist 2B log2(M) and Shannon B log2(1+S/N), what is the limiting rate in kb/s?",
            ans, check, "Nyquist and Shannon logarithmic bounds", "integer bit-rate feasibility by exponentiation",
            f"Nyquist gives {nyq} kb/s; Shannon gives {sha} kb/s. The limiting rate is their minimum.",
            "Calculate both bounds; the rate must satisfy both.",
            "Use the powers of two inside the logarithms, then take the smaller result.")


def dataflow_framework():
    cases = (
        (("entry", ("a",), ("left", "right")), ("left", ("b",), ("join",)),
         ("right", ("c",), ("join",)), ("join", ("d",), ())),
        (("entry", ("p", "q"), ("left", "right")), ("left", ("r",), ("join",)),
         ("right", ("s", "t"), ("join",)), ("join", ("u",), ())),
        (("entry", ("x",), ("left", "right")), ("left", ("y", "z"), ("join",)),
         ("right", ("w",), ("join",)), ("join", ("v",), ())),
    )
    for i, blocks in enumerate(cases, 1):
        gen = {b: set(g) for b, g, _ in blocks}
        succ = {b: edges for b, _, edges in blocks}
        pred = defaultdict(set)
        for b, edges in succ.items():
            for c in edges:
                pred[c].add(b)
        universe = set().union(*gen.values())
        ins = {b: set() if b == "entry" else set(universe) for b in gen}
        outs = {b: ins[b] | gen[b] for b in gen}
        q = deque(b for b in gen if b != "entry")
        queued = set(q)
        while q:
            b = q.popleft()
            queued.remove(b)
            incoming = set.intersection(*(outs[p] for p in pred[b]))
            outgoing = incoming | gen[b]
            if (incoming, outgoing) != (ins[b], outs[b]):
                ins[b], outs[b] = incoming, outgoing
                for child in succ[b]:
                    if child not in queued:
                        q.append(child)
                        queued.add(child)
        ans = len(outs["join"])
        # Independent path model intersects facts over every path to join.
        paths = []
        def visit(b, facts):
            facts = facts | gen[b]
            if b == "join":
                paths.append(facts)
            else:
                for child in succ[b]:
                    visit(child, facts)
        visit("entry", set())
        check = len(set.intersection(*paths))
        yield item("dataflow_framework", i,
            f"In a forward definite-assignment analysis, no variables are assigned on entry. Each block generates the listed variables; merge is set intersection. Blocks/edges: {[(b, sorted(gen[b]), succ[b]) for b in gen]}. How many variables are definitely assigned after the join block?",
            ans, check, "monotone worklist", "explicit intersection of complete paths",
            f"Propagate facts using intersection at the merge, then add join assignments; the fixed-point OUT set has {ans} variables.",
            "A variable is definite only if it is present on every incoming path.",
            "Intersect predecessor facts and include assignments generated at join.")


def generate(seed=0):
    if seed != 0:
        raise ValueError("quick_band_c30 accepts seed=0 only")
    builders = (countability, critical_points_hessian_test, cyk_parsing,
                data_communication_basics, dataflow_framework)
    return [x for build in builders for x in build()]


if __name__ == "__main__":
    print(write_items(FAMILY, generate(seed=0)))
