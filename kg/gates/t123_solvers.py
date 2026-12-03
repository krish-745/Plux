"""Deterministic, item-specific checks of v38 PYQ keys.

Transcribe inputs from the seed prompts and options. Solvers receive no answer
row. Each result records the modeled convention or why it could not be fixed.
"""

import heapq
import ipaddress
import itertools
import math
import operator
import re
import statistics
from collections import deque
from dataclasses import dataclass
from fractions import Fraction
from functools import cache

@dataclass(frozen=True)
class Result:
    method: str
    value: object
    issue: str | None = None


def struct_layout():
    def size(alignment):
        offset = 0
        for width, boundary in zip((4, 8, 2), (4, alignment, 2), strict=True):
            offset = math.ceil(offset / boundary) * boundary + width
        return math.ceil(offset / max(4, alignment)) * max(4, alignment)

    return Result("Lay out members with 4-byte and 8-byte float alignment.",
                  {"B": size(4), "C": size(8)}, "The prompt gives widths but leaves alignment unspecified.")


def array_pointer():
    int_width, pointer_width, index = 4, 8, 2
    true_offset = index * 3 * int_width
    offsets = [true_offset + step * 3 * int_width for step in (3 * pointer_width, 3 * int_width)]
    assert all(offset != true_offset for offset in offsets)
    return Result("Apply C pointer arithmetic in whole int[3] elements. The first two options add a second offset and the third has an invalid type expression.", "D")


def array_memory():
    n, payload, pointer = 12, 4, 8
    return Result("Compare array slots with one next pointer per list node at equal occupancy, then with spare array capacity.",
                  {"equal_occupancy": "B" if n * payload < n * (payload + pointer) else "D",
                   "array_bytes_with_spare_capacity": 4 * n * payload, "list_bytes": n * (payload + pointer)},
                  "The memory comparison depends on array capacity and representation.")


def replaced_literal():
    indices = (0, 0 + 3 - 1 + 1 - 2, 1)
    return Result("Evaluate the three array indices and check the seed placeholder against char[10].",
                  {"indices": indices, "placeholder_length": len("[institute]")},
                  "The seed includes a redacted string that exceeds the declared array size.")


def malformed_for():
    fields = "k < 3; k++".split(";")
    return Result("Count the clauses in the C for header. A three-clause for header requires two semicolons.",
                  "C" if len(fields) != 3 else "D")


def unsuccessful_searches():
    @cache
    def comparison_counts(length):
        if not length:
            return {0}
        left = (length - 1) // 2
        return {1 + count for count in comparison_counts(left) | comparison_counts(length - 1 - left)}

    return Result("Visit both subinterval sizes of each binary-search decision and count absent-key depths.",
                  [100 * count for count in sorted(comparison_counts(1_000_000))],
                  "The queried values or a worst-case qualifier are required for one total.")


def expression(tokens):
    stack = []
    operations = {"+": operator.add, "-": operator.sub, "*": operator.mul,
                  "/": lambda a, b: int(Fraction(a, b))}
    for token in tokens.split():
        if token.isdecimal():
            stack.append(int(token))
        else:
            right, left = stack.pop(), stack.pop()
            stack.append(operations[token](left, right))
    value, = stack
    return str(value)


def input_restricted_deque():
    operations = ("appendleft", "append", "popleft", "pop")
    permitted = {"append", "popleft", "pop"}
    pending = deque([1, 2])
    for operation in operations:
        if operation in permitted:
            args = (3,) if operation == "append" else ()
            getattr(pending, operation)(*args)
    assert tuple(pending) == (2,)
    return Result("Simulate conventional rear-insertion deque operations and identify the excluded operation.",
                  "ABCD"[operations.index((set(operations) - permitted).pop())])


def max_heap():
    heap = [-x for x in (10, 8, 5, 3, 2)]
    for value in (1, 7):
        heapq.heappush(heap, -value)
    options = ((10, 8, 7, 5, 3, 2, 1), (10, 8, 7, 2, 3, 1, 5),
               (10, 8, 7, 1, 2, 3, 5), (10, 8, 7, 3, 2, 1, 5))
    return Result("Insert in a binary max-heap by sifting up.", "ABCD"[options.index(tuple(-x for x in heap))])


def bst_delete():
    def inorder(tree):
        if tree is None:
            return ()
        key, left, right = tree
        return (*inorder(left), key, *inorder(right))

    leaf = lambda n: (n, None, None)
    original = (2, leaf(1), leaf(3))
    leaf_removed = (2, None, leaf(3))
    pred, succ = (1, None, leaf(3)), (3, leaf(1), None)
    supported = {
        "A": inorder(leaf_removed) == (2, 3) and original[1] != leaf_removed[1],
        "B": original[1] == leaf_removed[1],
        "C": inorder(pred) == (1, 3), "D": inorder(succ) == (1, 3),
    }
    return Result("Model the pointer update for a non-root leaf and test replacement with both in-order neighbors.",
                  ",".join(option for option, valid in supported.items() if valid))


def avl_rotations():
    def insert(tree, key):
        if tree is None:
            return (key, None, None)
        value, left, right = tree
        return (value, insert(left, key), right) if key < value else (value, left, insert(right, key))

    def left(tree):
        key, x, (next_key, y, z) = tree
        return next_key, (key, x, y), z

    def right(tree):
        key, (next_key, x, y), z = tree
        return next_key, x, (key, y, z)

    target = (2, (1, None, None), (3, None, None))
    for keys, rotations in (
        ((3, 2, 1), lambda t: right(t)), ((1, 2, 3), lambda t: left(t)),
        ((3, 1, 2), lambda t: right((t[0], left(t[1]), t[2]))),
        ((1, 3, 2), lambda t: left((t[0], t[1], right(t[2])))),
    ):
        tree = None
        for key in keys:
            tree = insert(tree, key)
        assert rotations(tree) == target
    return Result("Insert the four unbalanced shapes, then verify the single and compound rotations.", "B,C,D")


def graphic_bfs():
    common = ("MN", "MO", "MR", "NO", "NQ", "OP", "QP")
    options = ("MNOPQR", "NQMPOR", "QMNPRO", "QMNPOR")

    def reachable_orders(edges):
        possible = set()
        for option in options:
            order = {node: i for i, node in enumerate(option)}
            visited = {option[0]}
            pending = deque(visited)
            visits = ""
            while pending:
                node = pending.popleft()
                visits += node
                neighbors = {edge[1 - edge.index(node)] for edge in edges if node in edge}
                for neighbor in sorted(neighbors - visited, key=order.__getitem__):
                    pending.append(neighbor)
                    visited.add(neighbor)
            if visits == option:
                possible.add("ABCD"[options.index(option)])
        return sorted(possible)

    results = {"seed_graph_markup": reachable_orders(common), "seed_prose": reachable_orders((*common, "MQ"))}
    if results["seed_graph_markup"] == results["seed_prose"] and len(results["seed_prose"]) == 1:
        return Result("Run BFS for each option under both seed graph transcriptions.", results["seed_prose"][0])
    return Result("Run BFS for each option under both seed graph transcriptions.", results,
                  "The seed prose and markup disagree on edge M–Q. Check the source figure.")


def union_rank():
    unions = ((1, 2), (3, 4), (1, 3), (5, 6), (7, 8), (8, 9), (5, 7), (1, 9))

    def root(parent, node, compress=False):
        if parent[node] == node:
            return node
        found = root(parent, parent[node], compress)
        if compress:
            parent[node] = found
        return found

    def outcomes(parent, rank, remaining, compress_union):
        if not remaining:
            root(parent, 5, True)
            root(parent, 1, True)
            yield parent
            return
        a, b = (root(parent, n, compress_union) for n in remaining[0])
        if rank[a] < rank[b]:
            a, b = b, a
        tie = rank[a] == rank[b]
        for top, child in ((a, b), (b, a)) if tie else ((a, b),):
            new_parent, new_rank = parent[:], rank[:]
            new_parent[child] = top
            new_rank[top] += tie
            yield from outcomes(new_parent, new_rank, remaining[1:], compress_union)

    observed = set()
    for compress in (False, True):
        for p in outcomes(list(range(10)), [0] * 10, unions, compress):
            checks = [
                all(p[i] == 9 for i in range(1, 10) if i != 5),
                all(p[i] == 8 for i in range(1, 10) if i != 3),
                p[1] == 2 and p[2] == 4 and p[4] == 8,
                p[4] == 3 and p[3] == 7,
            ]
            observed.add("".join(option for option, valid in zip("ABCD", checks, strict=True) if valid))
    if len(observed) == 1 and len(next(iter(observed))) == 1:
        return Result("Enumerate union-by-rank tie breakings and path compression.", observed.pop())
    return Result("Enumerate union-by-rank tie breakings and path compression.", sorted(observed),
                  "Union rank alone does not specify a unique parent array. An empty string means no option matches.")


def binary_search_progress():
    lo, hi = 0, 1
    mid = (lo + hi) // 2
    stalls = (mid, hi) == (lo, hi)
    assert stalls and (mid + 1, hi) != (lo, hi)
    return Result("Trace a two-element interval that repeats when a midpoint is retained without progress. The midpoint formula itself works in exact-width arithmetic without overflow.", "B")


def simplex_convention():
    # Maximize 3x + 2y. Compare row-0 storage as z - c*x = 0 or c*x - z = 0.
    costs = (3, 2)
    pivot = costs.index(max(costs))
    negatives = tuple(-cost for cost in costs)
    assert negatives.index(min(negatives)) == pivot
    return Result("Compute the same entering column with both signs of the objective row.",
                  {"z_minus_cx": "C", "cx_minus_z": "A"},
                  "The seed does not specify the sign convention for row 0.")


def languages():
    # L2 pairs each a and b with a trailing c. For L1, pump a^p b^p
    # c^(p+2) down/up: preserving a=b requires equal changes in a,b;
    # preserving c>=a+2 under pumping both ways requires equal changes
    # in a,c too. No length-p pumping window touches all three blocks.
    p = 5
    word = "a" * p + "b" * p + "c" * (p + 2)
    def in_l1(text):
        counts = {char: text.count(char) for char in "abc"}
        return bool(re.fullmatch("a+b+c+", text)) and counts["a"] == counts["b"] > 1 and counts["c"] >= counts["a"] + 2

    for start in range(len(word)):
        stops = range(start, min(start + p, len(word)) + 1)
        for first, second, end in itertools.combinations_with_replacement(stops, 3):
            if first == start and end == second:
                continue
            u, v, x, y, z = word[:start], word[start:first], word[first:second], word[second:end], word[end:]
            assert any(not in_l1(u + v * n + x + y * n + z) for n in (0, 2))
    l2_words = {"a" * m + "b" * n + "c" * (m + n) for m, n in itertools.product(range(2, 7), repeat=2)}
    generated_by_grammar = {"aa" + "a" * m + "bb" + "b" * n + "c" * n + "cc" + "c" * m + "cc"
                            for m, n in itertools.product(range(5), repeat=2)}
    assert generated_by_grammar == l2_words
    return Result("Verify a CFG construction for L2 and the pumping-window obstruction for L1 with finite witnesses supporting the general argument.", "C")


def regex_options():
    alpha, beta = r"(0*10*)*", r"((11*)|(00*))*"
    assert all(re.fullmatch(pattern, value) for pattern in (alpha, beta) for value in ("010101", "101010"))
    return Result("Run both regular expressions on every option's witness.", "D" if re.fullmatch(beta, "000000") and not re.fullmatch(alpha, "000000") else None)


def nfa_options():
    transitions = {1: {"": {2, 4}}, 2: {"0": {2, 3}}, 3: {"": {5}}, 4: {"1": {5}}, 5: {"1": {4}}}

    def closure(states):
        states = set(states)
        next_states = states | {dst for state in states for dst in transitions[state].get("", ())}
        return closure(next_states) if states != next_states else states

    def accepts(word):
        states = closure({1})
        for symbol in word:
            states = closure(dst for state in states for dst in transitions[state].get(symbol, ()))
        return bool(states & {2, 5})

    options = (r"(00)*|1(11)*", r"0*|(1|0(00)*)(11)*", r"(00)*|(1|(00)*)(11)*", r"0+|1(11)*|0(11)*")
    tests = ("", "0", "1", "01", "011", "0011")
    mismatches = {
        choice: [word for word in tests if accepts(word) != bool(re.fullmatch(pattern, word))]
        for choice, pattern in zip("ABCD", options, strict=True)
    }
    assert all(mismatches.values())
    return Result("Simulate the NFA in seed Figure 2 and find a concrete counterexample to each option.",
                  {"valid_choices": [], "counterexamples": mismatches})


def multiplier_circuit():
    # In a row-adder implementation, each subsequent partial-product row has
    # one overlap boundary without carry-in and one high bit with carry-in.
    return Result("Count half-adders for two legitimate array layouts.",
                  {"4_bit_regular_array": 4, "4_bit_ripple_row_array": 2 * (4 - 1)},
                  "The required circuit topology is unspecified.")


def resistant_center():
    initial, perturbed = (0, 1, 4, 4, 9, 10, 11), (-1000, 1, 4, 4, 9, 10, 11)
    assert statistics.mean(initial) != statistics.mean(perturbed)
    assert statistics.median(initial) == statistics.median(perturbed)
    return Result("Perturb a tail value and compare the mean to the order-statistic median, which remains within the central ranks.", "B")


def normal_properties():
    distribution = statistics.NormalDist(mu=7, sigma=2)
    mean = distribution.mean
    choices = {"A": False, "B": False, "C": math.isclose(distribution.cdf(mean - 2), 1 - distribution.cdf(mean + 2)),
               "D": distribution.inv_cdf(0.5) == mean}
    return Result("Check symmetry and the median with the normal CDF. Ordinary kurtosis is 3.", [key for key, valid in choices.items() if valid])


def sampling_design():
    # Taking one observation from each group always retains both strata.
    sizes = [len({g for g, _ in sample}) for sample in itertools.product((("G1", 1), ("G1", 2)), (("G2", 1), ("G2", 2)))]
    return Result("Enumerate one random draw from every stratum and compare it to sampling whole groups.", "A" if sizes == [2] * 4 else "B")


def dispersion():
    original, changed = (0, 1, 2, 3), (0, 1, 2, 100)

    def changes(scale):
        a, b = [scale * x for x in original], [scale * x for x in changed]
        return {"range": max(b) - max(a), "sd": statistics.pstdev(b) - statistics.pstdev(a),
                "variance": statistics.pvariance(b) - statistics.pvariance(a)}

    return Result("Change one tail value and re-express the same observations on two scales.",
                  {"original_units": changes(1), "scaled_units": changes(0.001)},
                  "No sensitivity metric or common scale for comparing dispersion measures is specified.")


def ipv4_masks():
    a, b = map(ipaddress.IPv4Address, ("10.105.1.113", "10.105.1.91"))
    masks = ("255.255.255.0", "255.255.255.128", "255.255.255.192", "255.255.255.224")
    violations = [option for option, mask in zip("ABCD", masks, strict=True)
                  if int(a) & int(ipaddress.IPv4Address(mask)) != int(b) & int(ipaddress.IPv4Address(mask))]
    return Result("Bitwise-mask both IPv4 addresses and compare network prefixes.", "".join(violations))


def distance_vector():
    # Q5's same-source seed diagram transcription supplies N3's neighbors.
    costs = (6, 2)
    advertised_after_link_loss = (math.inf, 8)
    return Result("On round one, minimize link cost plus the previous advertisement from N2 and N4.",
                  str(min(a + b for a, b in zip(costs, advertised_after_link_loss, strict=True))))


def diffuse_light():
    # I_center=1/2 and I_corner=(1/2)h/sqrt(h²+5²+5²).
    cosine = 1 - 0.01 / 0.5
    diffuse_height = math.sqrt(50 * cosine**2 / (1 - cosine**2))
    return Result("Solve the Lambertian center-versus-corner difference for a light at height h.",
                  str(round(diffuse_height, 2)),
                  "The computed height assumes diffuse intensity only. The shared seed stem also gives a specular coefficient and omits a shininess parameter.")


def critical_path():
    graph = ((4, ()), (4, ()), (2, (1,)), (4, (1,)), (3, (2,)), (2, (5,)),
             (8, (3, 4, 6)), (12, (3, 4, 6)), (18, (3, 4, 6)), (10, (6,)), (8, (7, 8, 9)), (2, (10, 11)))
    end = {}
    for i, (duration, previous) in enumerate(graph, start=1):
        end[i] = duration + max((end[j] for j in previous), default=0)
    return Result("Compute earliest finish times in the dependency DAG.", str(max(end.values())))


def hdfs_blocks():
    full, remainder = divmod(514, 128)
    logical = full + bool(remainder)
    return Result("Divide by the default HDFS 2.x block size and account for the replication factor.",
                  {"logical_count": logical, "logical_sizes": [128] * full + [remainder], "replicas": 3 * logical})


def epicyclic():
    n2, n3, n4, n5 = 60, 16, 24, 100
    assert n2 + n3 == n5 - n4  # external 2–3 and internal 4–5 share a carrier radius
    fixed_carrier_ratio = -Fraction(n2 * n4, n3 * n5)
    carrier = (0 - fixed_carrier_ratio * 100) / (1 - fixed_carrier_ratio)
    return Result("Use Problem 12.22's seed tooth counts and mesh layout. Solve the relative-speed relation with gear 5 held.", str(round(float(carrier), 2)))


def open_differential():
    carrier_rpm = Fraction(500 * 28, 92)
    return Result("Use seed Problem 12.31's 28:92 drive-to-ring tooth counts and equal side gears. Set left RPM to zero and double carrier RPM.", str(round(float(2 * carrier_rpm), 1)))


def option_for_fraction(numerator, denominator, options):
    probability = Fraction(numerator, denominator)
    return "ABCD"[[Fraction(value) for value in options].index(probability)]


# Use full identifiers at the registry boundary. Each function above binds
# explicitly transcribed inputs to one item from the pinned release.
SOLVERS = {
    "q_csx02_ese2024_cf66a9_1": struct_layout,
    "q_csx02_ese2024_cf66a9_13": array_pointer,
    "q_csx02_ese2024_cf66a9_25": array_memory,
    "q_csx02_ese2024_cf66a9_30": replaced_literal,
    "q_csx02_mse_e20239_16": malformed_for,
    "q_csx03_mse2025_512892_1": unsuccessful_searches,
    "q_csx03_mse2025_512892_20": lambda: Result("Evaluate the prefix expression after converting it to postfix order.",
                                              expression("6 4 * 3 + 12 2 / -")),
    "q_csx03_quiz2011_434010_a19": max_heap,
    "q_csx03_quiz2011_434010_a2": bst_delete,
    "q_csx03_quiz2011_434010_a39": avl_rotations,
    "q_csx03_quiz2026_3fbfab_i_6": input_restricted_deque,
    "q_csx03_quiz2026_3fbfab_ii_2": lambda: Result("Apply the integer-division stack evaluator to the postfix expression.", expression("9 5 2 * + 9 6 - / 6 3 * +")),
    "q_csx06_ese_d3b95f_20": graphic_bfs,
    "q_csx06_ese_e6af58_6": union_rank,
    "q_csx06_quiz2025_dff399_25": binary_search_progress,
    "q_csx10_mse_08ea04_a2": simplex_convention,
    "q_csx11_mse_950b79_a11": languages,
    "q_csx11_mse_950b79_a5": regex_options,
    "q_csx11_mse_950b79_a9": nfa_options,
    "q_csx16_mse_2758d1_1_vi": multiplier_circuit,
    "q_csx17_mse2024_8bff22_15": resistant_center,
    "q_csx17_mse2024_8bff22_28": normal_properties,
    "q_csx17_other_1dda4d_1": lambda: Result("Enumerate primes among the six equally likely die outcomes.",
                                           option_for_fraction(sum(x > 1 and all(x % d for d in range(2, math.isqrt(x) + 1)) for x in range(1, 7)), 6, ("1/6", "2/6", "3/6", "4/6"))),
    "q_csx17_other_1dda4d_14": sampling_design,
    "q_csx17_other_1dda4d_22": dispersion,
    "q_csx17_other_1dda4d_3": lambda: Result("Count three face ranks in each of four suits.",
                                           option_for_fraction(3 * 4, 13 * 4, ("1/13", "3/13", "1/4", "3/4"))),
    "q_csx19_ese_fc7618_5": lambda: Result("Weight cache-hit and miss latency by the stated probabilities.", str(Fraction(4, 5) * 5 + Fraction(1, 5) * 50)),
    "q_csx19_ese_fe54b6_9_a": lambda: Result("Count page-index and word-offset bits.", str((32 - 1).bit_length() + (512 - 1).bit_length())),
    "q_csx19_ese_fe54b6_9_b": lambda: Result("Count frame-index and word-offset bits.", str((32 - 1).bit_length() + (512 - 1).bit_length())),
    "q_csx20_ese2013_19d33e_1_a_i": lambda: Result("Count IPv4 addresses under the /20 prefix and exclude broadcast and network.", str(2 ** (32 - 20) - 2)),
    "q_csx20_other_3eb3fa_6": distance_vector,
    "q_csx20_other_3eb3fa_8": ipv4_masks,
    "q_csx24_ese2017_c682f0_8_c": diffuse_light,
    "q_csx31_mse2010_d20da1_6_b": critical_path,
    "q_csx59_mse2024_d296ed_2_b": hdfs_blocks,
    "q_eex02_ese2025_784b41_1_xix": lambda: Result("Negate the integer and mask to eight bits.", f"{(-int('10011100', 2)) & 0xff:08b}"),
    "q_eex02_ese2025_784b41_1_xv": lambda: Result("Convert decimal to its requested octal notation.", format(153, "o")),
    "q_mex17_other_319fae_12_23": epicyclic,
    "q_mex17_other_319fae_12_32": open_differential,
}

SOURCE_REQUIRED = {
    "q_csx12_ese2025_354119_14": "Figure 1's partial lock order is a bare image reference in the seed.",
    "q_csx17_other_1dda4d_19": "The prompt asks for the meaning of the name; no offered definition follows from the mathematical theorem.",
    "q_mex17_other_319fae_12_2": "Prior Problem 12.1 lists tooth counts but its text does not pair them reliably with every gear and mesh.",
    "q_mex17_other_319fae_12_29": "Prior Problem 12.28's seed text gives tooth counts but does not identify the mesh topology.",
    "q_mex17_other_319fae_12_30": "Prior Problem 12.28's seed text gives tooth counts but does not identify the mesh topology.",
}

SUPPORTING_QUESTIONS = {
    "q_csx20_other_3eb3fa_6": "q_csx20_other_3eb3fa_5",
    "q_mex17_other_319fae_12_2": "q_mex17_other_319fae_12_1",
    "q_mex17_other_319fae_12_23": "q_mex17_other_319fae_12_22",
    "q_mex17_other_319fae_12_29": "q_mex17_other_319fae_12_28",
    "q_mex17_other_319fae_12_30": "q_mex17_other_319fae_12_28",
    "q_mex17_other_319fae_12_32": "q_mex17_other_319fae_12_31",
}
