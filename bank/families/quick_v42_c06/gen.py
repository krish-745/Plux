"""Numeric quick checks for small graph and structure calculations."""

from itertools import combinations
import json
from pathlib import Path
import random

from bank.common import ROOT, PARTS

FAMILY = "quick_v42_c06"


def _connected_subsets(vertices, edges, count):
    """Count proper colorings by backtracking; colors are symmetry-broken."""
    adjacency = {v: set() for v in vertices}
    for a, b in edges:
        adjacency[a].add(b)
        adjacency[b].add(a)
    colors = {}

    def visit(index):
        if index == len(vertices):
            return 1
        v = vertices[index]
        used = {colors[u] for u in adjacency[v] if u in colors}
        total = 0
        for color in range(count):
            if color not in used:
                colors[v] = color
                total += visit(index + 1)
                del colors[v]
        return total

    return visit(0)


def build_chromatic(rng, level):
    n = 3 + level
    vertices = list(range(n))
    edges = {(i, i + 1) for i in range(n - 1)}
    if level:
        edges.add((0, n - 1))
    k = 2 + level
    # Inclusion/exclusion over edge constraints is an independent polynomial evaluation.
    terms = 0
    edge_list = list(edges)
    for mask in range(1 << len(edge_list)):
        selected = [edge_list[i] for i in range(len(edge_list)) if mask & (1 << i)]
        parent = list(range(n))
        def find(x):
            while parent[x] != x:
                x = parent[x]
            return x
        for a, b in selected:
            parent[find(a)] = find(b)
        components = len({find(i) for i in vertices})
        terms += (-1 if len(selected) % 2 else 1) * k ** components
    checked = _connected_subsets(vertices, edges, k)
    edge_text = sorted(tuple(sorted(e)) for e in edges)
    prompt = (f"For the undirected graph with vertices {vertices} and edges {edge_text}, evaluate its chromatic "
              f"polynomial at k={k}. Count assignments of k labeled colors with adjacent vertices differently colored.")
    work = f"Inclusion-exclusion over the {len(edges)} edge-equality events gives {terms}; direct coloring backtracking gives {checked}."
    return prompt, work, terms, checked, "edge-subset inclusion-exclusion / direct coloring enumeration", "Each edge forbids assignments where its endpoints share a color.", "For each subset of forbidden equalities, merge its endpoints and count k choices per resulting component.", "chromatic_polynomial"


def build_cheeger(rng, level):
    # For a d-regular graph, normalized Laplacian lambda_2 and conductance phi
    # obey lambda_2/2 <= phi <= sqrt(2 lambda_2). All decimals are exact tenths.
    lam10 = 2 + level
    lam = lam10 / 10
    lower10 = lam10 / 20
    # Ask for the upper bound in tenths to keep an exact integer key: ceil(sqrt(2λ)*10).
    upper10 = 0
    while upper10 * upper10 < 20 * lam10:
        upper10 += 1
    prompt = (f"A d-regular graph has second normalized-Laplacian eigenvalue λ₂={lam:.1f}. Using Cheeger's "
              f"inequality λ₂/2 ≤ φ ≤ √(2λ₂), what is the smallest whole-number upper bound in tenths for φ? "
              "Round upward to a tenth; the key is an integer number of tenths.")
    actual_upper = upper10 / 10
    work = f"√(2×{lam:.1f})≈{(2 * lam) ** 0.5:.6f}; rounding upward to tenths gives {upper10} tenths."
    checked = 0
    while (checked / 10) ** 2 < 2 * lam:
        checked += 1
    return prompt, work, upper10, checked, "integer-square ceiling / direct inequality loop", "Use the upper Cheeger bound, not the lower bound.", "Square the candidate tenth and compare with 2λ₂; increase until it is no longer smaller.", "cheeger_inequality"


def build_cycle(rng, level):
    total = 8 + 3 * level
    entry = 2 + level
    cycle = 3 + 2 * level
    successor = [(i + 1) % cycle for i in range(cycle)] + [entry] * (total - cycle)
    # Independent visited-position simulation from the head.
    seen = {}
    node = 0
    while node not in seen:
        seen[node] = len(seen)
        node = successor[node]
    result = len(seen) - seen[node]
    prompt = (f"A singly linked structure has nodes 0 through {total - 1}; the next-pointer list by node index is {successor}. "
              "Starting at node 0 and following next pointers, how many distinct nodes are in the eventual cycle?")
    work = f"The first repeated node is {node}, first seen at step {seen[node]}; {len(seen) - seen[node]} nodes form the cycle."
    return prompt, work, cycle, result, "constructed cycle-length formula / visited-node simulation", "The answer is the repeating segment, not the full reachable list.", "Record the first step at which each node appears; stop at the first repeated node and subtract its first step.", "circular_linked_list"


def build_clique(rng, level):
    n = 5 + level
    # A planted clique plus a deterministic sparse remainder.
    planted = 2 + level
    edges = {(a, b) for a, b in combinations(range(planted), 2)}
    for a, b in combinations(range(n), 2):
        if b >= planted and (a * 7 + b * 3 + level) % 4 == 0:
            edges.add((a, b))
    result = planted
    # Separate verifier enumerates all subsets and tests pair membership.
    checked = max((size for size in range(n + 1)
                   if any(all(tuple(sorted(pair)) in edges for pair in combinations(group, 2))
                          for group in combinations(range(n), size))), default=0)
    prompt = f"An undirected graph has vertices 0 through {n - 1} and edges {sorted(edges)}. What is the size of its maximum clique?"
    work = f"Vertices 0 through {planted - 1} form a clique of size {planted}; checking every vertex subset confirms none larger."
    return prompt, work, result, checked, "planted-clique construction / exhaustive subset verification", "A clique requires every pair of its vertices to be adjacent.", "Check subsets from largest to smallest; accept a subset only when every pair is an edge.", "clique_problem"


BUILDERS = {"chromatic_polynomial": build_chromatic, "cheeger_inequality": build_cheeger,
            "circular_linked_list": build_cycle, "clique_problem": build_clique}


def generate(seed=0):
    items = []
    for skill, builder in sorted(BUILDERS.items()):
        rng = random.Random(f"{seed}:{skill}")
        for level in range(3):
            prompt, work, result, checked, method, nudge, step, _ = builder(rng, level)
            if result != checked:
                raise ValueError(f"{skill}: independent checks disagree: {result} != {checked}")
            item_id = f"g_{FAMILY}_{skill}_{level + 1:02d}"
            parts = dict(zip(PARTS, ((2, 2, 1, 1), (2, 3, 2, 2), (3, 3, 3, 3))[level], strict=True))
            items.append({
                "id": item_id, "family": FAMILY, "question_text": prompt,
                "source_kind": "generated", "needs_figure": False,
                "checked_by": method, "key_receipt": {"method": method, "value": str(checked)},
                "solution": f"{work} The result is {result}.",
                "hint": {"nudge": nudge, "step": step},
                "tests": [{"skill": skill, "w": 1.0}], "difficulty_parts": parts,
                "difficulty_raw": sum(parts.values()), "format": "numeric",
                "answer": str(result), "answer_value": float(result), "tolerance": 0,
            })
    return items


if __name__ == "__main__":
    output = ROOT / "bank" / "out" / f"{FAMILY}.jsonl"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text("".join(json.dumps(item, sort_keys=True) + "\n" for item in generate()), encoding="utf-8")
    print(f"{output}: {len(generate())} items")
