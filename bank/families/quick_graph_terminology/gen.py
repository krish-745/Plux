"""Graph vocabulary checks for directed reachability and weighted degree."""

from collections import deque
from itertools import permutations

from bank.common import write_items
from bank.families.quick_check import Case, generate as generate_cases


FAMILY = "quick_graph_terminology"
SKILL = "graph_terminology"


def degree(rng, level):
    n = 5 + level
    u, v, predecessor, successor = rng.sample(range(n), 4)
    arcs = {(predecessor, v), (v, predecessor), (v, u), (v, successor)}
    pairs = [pair for pair in permutations(range(n), 2) if pair not in arcs and pair[1] != v]
    arcs.update(rng.sample(pairs, 3 + 2 * level))
    weighted = [(a, b, rng.randrange(2, 10)) for a, b in sorted(arcs)]
    weighted.append((u, v, rng.randrange(2, 10)))
    rng.shuffle(weighted)

    incoming = {a for a, b, _ in weighted if b == v}
    outgoing = {b for a, b, _ in weighted if a == v}
    before = len(incoming)
    # There is already a reverse arc. Reversing u -> v removes it from u's row
    # and keeps the existing v -> u cell occupied.
    adjacency = [[False] * n for _ in range(n)]
    for a, b, _ in weighted:
        adjacency[a][b] = True
    adjacency[u][v] = False
    adjacency[v][u] = True
    checked = sum(row[v] for row in adjacency) + sum(adjacency[v])
    result = before - 1 + len(outgoing)
    wrongs = [
        (before - 1, "This counts only arcs entering the vertex after the edit."),
        (len(outgoing), "This counts only arcs leaving the vertex after the edit."),
        (before + len(outgoing), "This assumes the reversal preserves total degree even when the reverse arc is already present."),
        (2 * len(outgoing), "This assumes the number of incoming arcs equals the number of outgoing arcs."),
    ]
    rng.shuffle(wrongs)
    return Case(
        f"A simple directed graph has vertices 0 through {n - 1}. Its arcs are given as "
        f"(tail, head, weight) triples {weighted}. Reverse arc ({u}, {v}); if the reverse arc already exists, "
        f"keep only that existing arc. What is the total degree (in-degree + out-degree) of vertex {v} afterwards?",
        f"Vertex {v} has {before} incoming arcs and {len(outgoing)} outgoing arcs originally. "
        "The arc reversal removes one incoming arc. The reverse is already present, so it adds no outgoing arc. "
        "Each surviving arc counts once regardless of weight.",
        result, checked, "incoming/outgoing incidence counts + Boolean adjacency-matrix edit",
        "For directed degree, count arcs by endpoint and ignore their weights.",
        "Remove the old arc. In this simple graph, a pre-existing arc in the reverse direction is counted only once.",
        tuple(wrongs), range(2 * n - 1),
    )


def reachability(rng, level):
    n = 7 + 2 * level
    vertices = rng.sample(range(n), n)
    source, a, b, c, d, e, f, *extra = vertices
    arcs = {(source, a), (a, b), (b, c), (c, a), (d, b), (e, c), (f, d)}
    detached_branch = {f}
    for vertex in extra:
        parent = rng.choice([c, *sorted(detached_branch)])
        arcs.add((parent, vertex))
        if parent in detached_branch:
            detached_branch.add(vertex)
    arcs.update(rng.sample([(b, a), (c, b)], level))
    listed = sorted(arcs)
    rng.shuffle(listed)
    distance = {source: 0}
    queue = deque([source])
    adjacency = {u: [v for start, v in listed if start == u] for u in vertices}
    while queue:
        u = queue.popleft()
        for v in adjacency[u]:
            if v not in distance:
                distance[v] = distance[u] + 1
                queue.append(v)
    # Boolean transitive closure with a fixed intermediate-vertex order.
    paths = [[(i, j) in arcs or i == j for j in range(n)] for i in range(n)]
    for via in range(n):
        for i in range(n):
            for j in range(n):
                paths[i][j] |= paths[i][via] and paths[via][j]
    wrongs = [
        (len(distance), "This counts the starting vertex as one of the destinations."),
        (len(adjacency[source]), "This counts only one-arc destinations and misses paths with multiple arcs."),
        (n - 1, "This ignores direction and counts every member of the weakly connected component."),
        (sum(row[source] for row in paths) - 1, "This counts vertices with paths to the source instead of paths from it."),
        (sum(0 < d <= 2 for d in distance.values()), "This stops after at most two arcs."),
        (len((distance.keys() | {u for u, v in arcs if v in {a, b, c}}) - {source}),
         "This follows arcs into the cycle backwards, then continues forward from their tails."),
    ]
    rng.shuffle(wrongs)
    return Case(
        f"A directed graph has vertices 0 through {n - 1} and arcs {listed}, given as (tail, head). "
        f"How many vertices other than {source} can be reached by a directed path starting at {source}? "
        "Follow arcs only from tail to head and count each destination once.",
        f"Following outward arcs from {source} reaches {sorted(distance.keys() - {source})}. "
        "Several paths to the same vertex still contribute only one destination.",
        len(distance) - 1, sum(paths[source]) - 1, "breadth-first reachability + Boolean transitive closure",
        "Incoming arcs cannot be followed backwards.",
        "Start with the source marked. Repeatedly mark the heads of outgoing arcs from marked vertices until no new vertex is marked.",
        tuple(wrongs), range(n),
    )


BUILDERS = {SKILL: degree}
ALTERNATES = {SKILL: reachability}


def generate(seed=0):
    return generate_cases(FAMILY, BUILDERS, ALTERNATES, seed, require_mcq=True)


if __name__ == "__main__":
    write_items(FAMILY, generate())
