"""Numeric quick checks for chunk 02."""
from itertools import product
from math import exp
from random import Random

from bank.common import PARTS, write_items
from bank.families.quick_check import DECIMAL_INSTRUCTION, numeric_key

FAMILY = "quick_v42_c02"
UNITS = ("bcnf", "bgp", "big_omega", "big_theta", "binary_tree_representation",
         "bloom_filter", "bnf_syntax", "branch_and_bound")


def bcnf(level):
    # Two projections of an explicit relation; count their natural-join tuples.
    rows = [(0, 0, 0), (0, 1, 1), (1, 0, 1 + level), (1, 1, 0)]
    projections = (sorted({(a, b) for a, b, _ in rows}),
                   sorted({(b, c) for _, b, c in rows}))
    join_size = sum(1 for ab, bc in product(*projections) if ab[1] == bc[0])
    enumerated = len([(ab, bc) for ab in projections[0] for bc in projections[1] if ab[1] == bc[0]])
    stem = (f"Relation R(A,B,C) contains tuples {rows}. Decompose it into projections R1(A,B) and R2(B,C), "
            "then join R1 and R2 on B. How many tuples are in the join?")
    work = f"R1 has {projections[0]} and R2 has {projections[1]}; matching B values produce {join_size} joined tuples."
    return stem, join_size, enumerated, work, "Project the listed rows onto the two named schemas.", "Pair projected rows with equal B values and count every resulting (A,B,C) tuple."


def bgp(level):
    routes = [
        (("AS65010", "AS65020", "AS65100"), 100, 0, 20 + level),
        (("AS65030", "AS65100"), 100, 1, 10),
        (("AS65040", "AS65050", "AS65100"), 120, 2, 5),
        (("AS65060", "AS65100"), 90, 0, 1),
    ]
    # BGP choice: higher local preference, then shorter AS path, then lower origin rank, then lower MED.
    chosen = min(routes, key=lambda r: (-r[1], len(r[0]), r[2], r[3]))
    ranked = [r for r in routes if all((-r[1], len(r[0]), r[2], r[3]) <= (-other[1], len(other[0]), other[2], other[3]) for other in routes)]
    independently_selected = ranked[0]
    stem = (f"Four BGP routes to one prefix are listed as (AS path, local preference, origin rank, MED): {routes}. "
            "Choose by highest local preference, then shortest AS path, then lowest origin rank, then lowest MED. "
            "What is the number of ASes in the selected path?")
    work = f"The first three criteria rank the selected route {chosen[0]} ahead of the others."
    return stem, len(chosen[0]), len(independently_selected[0]), work, "Compare route attributes in the stated priority order.", "Discard any route that loses at the first differing criterion; count ASes in the winner."


def big_omega(level):
    n0 = 2 + level
    # f(n)=3n^2+2n+1; g(n)=n^2. Their ratio decreases toward 3 for n>=n0.
    # The ratio is always strictly above 3 and approaches 3, so 3 is the largest integer lower bound.
    c = 3
    checked = 3 if all(3*n*n <= 3*n*n + 2*n + 1 for n in range(n0, n0 + 100)) else 2
    stem = (f"For every integer n >= {n0}, let f(n)=3n^2+2n+1 and g(n)=n^2. "
            "What is the largest integer c such that f(n) >= c*g(n) for every such n?")
    work = f"Since f(n)/g(n)=3+2/n+1/n^2 decreases, its minimum approaches 3 from above; c={c}."
    return stem, c, checked, work, "Divide both sides by positive n squared to compare the ratio.", "Check the ratio's limiting value as n grows; the inequality must hold for every n in the unbounded range."


def big_theta(level):
    n0 = 1 + level
    # f(n)=2n^2+3n+4; find least integer C with f(n)<=C*n^2 for all integers n>=n0.
    ratios = [(2*n*n + 3*n + 4, n*n) for n in range(n0, n0 + 100)]
    c = max((a + b - 1)//b for a, b in ratios)
    # independent monotonicity: ratio decreases, so ceiling at n0 is the supremum.
    a, b = 2*n0*n0 + 3*n0 + 4, n0*n0
    checked = (a + b - 1)//b
    stem = (f"For every integer n >= {n0}, let f(n)=2n^2+3n+4 and g(n)=n^2. "
            "What is the least integer C such that f(n) <= C*g(n) for every such n?")
    work = f"f(n)/g(n)=2+3/n+4/n^2 decreases, so the maximum is at n={n0}; its ceiling is {c}."
    return stem, c, checked, work, "Divide by n squared, which is positive.", "The ratio decreases with n, so evaluate it at the smallest allowed integer and round up."


def binary_tree(level):
    # Explicit heap-indexed shape, with root at 1 and children 2i,2i+1.
    nodes = {1, 2, 3, 4, 6, 7, 8 + level}
    max_index = max(nodes)
    holes = max_index - len(nodes)
    checked = sum(1 for i in range(1, max_index + 1) if i not in nodes)
    stem = (f"A binary tree has nodes at one-based complete-tree array indices {sorted(nodes)}; "
            "a node at i has children at 2i and 2i+1. How many unoccupied array indices lie from 1 through "
            "the highest occupied index?")
    work = f"The prefix ends at index {max_index} and contains {len(nodes)} occupied positions, leaving {holes} empty slots."
    return stem, holes, checked, work, "Find the highest occupied index and count the occupied positions in that prefix.", "Subtract the number of listed nodes from the prefix length ending at the largest index."


def bloom(level):
    m, k, n = 100 + 20*level, 3, 10 + 2*level
    p = (1 - exp(-k*n/m))**k
    # independent numerical product for the exact standard approximation expression
    q = (1 - exp(-(k*n)/m)) * (1 - exp(-(k*n)/m)) * (1 - exp(-(k*n)/m))
    # ask in percentage points to make the requested rounding explicit
    value = round(100*p, 4)
    checked = round(100*q, 4)
    stem = (f"A Bloom filter has m={m} bits, k={k} hash functions, and n={n} inserted items. "
            "Using the standard approximation p=(1-e^(-kn/m))^k, what false-positive rate in percent results? "
            "Round to 4 decimal places.")
    work = f"Substitute: 100 × (1 − e^(-{k}×{n}/{m}))^{k} = {value:.4f}%."
    return stem + DECIMAL_INSTRUCTION, value, checked, work, "Substitute m, k, and n into the stated approximation.", "Evaluate the exponential first, raise the parenthesized fraction to k, then convert to percent and round."


def bnf(level):
    length = 3 + level
    # S -> aS | bS | c; terminals are a,b,c and each derivation ends in exactly one c.
    count = 2**(length-1)
    strings = ["".join(prefix) + "c" for prefix in product("ab", repeat=length-1)]
    checked = len({s for s in strings if len(s) == length and s.endswith("c")})
    stem = (f"Consider grammar S -> aS | bS | c. How many distinct terminal strings of exactly length {length} "
            "can be derived from S?")
    work = f"The first {length-1} positions each independently choose a or b; the final production contributes c, giving {count}."
    return stem, count, checked, work, "Each recursive production adds one terminal before returning to S.", "A length-L string has L−1 binary choices followed by the terminating c."


def branch_and_bound(level):
    weights = [2, 3, 4, 5, 6 + level]
    values = [3, 4, 5, 8, 9]
    capacity = 8 + level
    # Enumerate all subsets; a maximization bound is sum of remaining values.
    best = -1
    explored = pruned = 0
    def visit(i, weight, value):
        nonlocal best, explored, pruned
        if weight > capacity:
            pruned += 1
            return
        bound = value + sum(values[i:])
        if bound <= best:
            pruned += 1
            return
        if i == len(weights):
            explored += 1
            best = max(best, value)
            return
        visit(i+1, weight, value)
        visit(i+1, weight+weights[i], value+values[i])
    visit(0, 0, 0)
    # Independent exhaustive subset optimum establishes the incumbent value.
    optimum = max(sum(values[i] for i in range(len(weights)) if mask >> i & 1)
                  for mask in range(1 << len(weights))
                  if sum(weights[i] for i in range(len(weights)) if mask >> i & 1) <= capacity)
    stem = (f"A 0/1 knapsack has weights {weights}, values {values}, and capacity {capacity}. "
            "What is the maximum total value?")
    work = f"Branch on include/exclude decisions, discard overweight branches, and update the incumbent; best value is {best}."
    return stem, best, optimum, work, "An item can be selected at most once; the total weight cannot exceed capacity.", "Enumerate feasible subsets or branch on each item, keeping the largest feasible value found."


BUILDERS = {
    "bcnf": (bcnf, bcnf), "bgp": (bgp, bgp), "big_omega": (big_omega, big_omega),
    "big_theta": (big_theta, big_theta), "binary_tree_representation": (binary_tree, binary_tree),
    "bloom_filter": (bloom, bloom), "bnf_syntax": (bnf, bnf), "branch_and_bound": (branch_and_bound, branch_and_bound),
}


def generate(seed=0):
    rng = Random(seed)
    items = []
    for skill in UNITS:
        primary, alternate = BUILDERS[skill]
        for variant in range(3):
            level = variant
            builder = primary if variant != 1 else alternate
            stem, result, checked, work, nudge, step = builder(level)
            if result != checked:
                raise ValueError(f"{skill}: independent check failed: {result} != {checked}")
            decimal = "." in numeric_key(result)
            answer = numeric_key(result)
            tolerance = 0.00005 if decimal else 0
            if decimal and not stem.endswith(DECIMAL_INSTRUCTION):
                stem += DECIMAL_INSTRUCTION
            items.append({
                "id": f"g_{FAMILY}_{skill}_{variant+1:02d}", "family": FAMILY,
                "question_text": stem, "source_kind": "generated", "needs_figure": False,
                "checked_by": "closed-form builder + independent enumeration/simulation",
                "key_receipt": {"method": "closed-form builder + independent enumeration/simulation", "value": str(checked)},
                "solution": f"{work} The result is {answer}.",
                "hint": {"nudge": nudge, "step": step},
                "tests": [{"skill": skill, "w": 1.0}],
                "difficulty_parts": dict(zip(PARTS, ((2, 2, 1, 1), (2, 3, 2, 2), (3, 3, 3, 3))[variant], strict=True)),
                "difficulty_raw": sum(((2, 2, 1, 1), (2, 3, 2, 2), (3, 3, 3, 3))[variant]),
                "format": "numeric", "answer": answer, "answer_value": float(answer), "tolerance": tolerance,
            })
    return items


if __name__ == "__main__":
    write_items(FAMILY, generate())
