"""Deterministic, code-keyed questions for the gate_numeric5 family."""

import itertools
import random
import sqlite3
from fractions import Fraction

from bank.common import write_items

FAMILY = 'gate_numeric5'
SKILLS = ('x_trees_and_bst_traversals', 'x_topological_sort', 'x_sql_joins', 'x_sql_aggregations',
          'x_quick_sort', 'x_operating_systems_scheduling', 'x_operating_systems_deadlocks',
          'x_mst_kruskal_prim', 'x_lis_lcs', 'x_linked_lists_reversal',
          'x_graphs_dijkstra', 'x_cycle_detection', 'x_computer_architecture_pipelining',
          'x_binary_search', 'x_bfs_dfs', 'x_memory_hierarchy')


def problem(kind, level, variant):
    n = (5, 7, 9)[level] + variant
    if kind == 0:
        nodes = list(range(1, n + 1))
        def visit(i):
            return [] if i > n else visit(2*i) + [i] + visit(2*i+1)
        order = visit(1)
        rank = n // 2 + 1
        stem = (f'A binary tree has nodes numbered 1 through {n}. Node i has left child 2i '
                f'and right child 2i+1 when the child number is at most {n}. '
                f'In an inorder traversal, what is the label of the {rank}th visited node? '
                'Give the exact integer label, without rounding.')
        value = order[rank - 1]
        solution = f'Visit each left subtree, then its root, then its right subtree.\nThe inorder sequence is {order}; position {rank} contains {value}.'
    elif kind == 1:
        # A chain and independent vertices: enumerate all valid orders.
        chain = level + 2
        vertices = list(range(1, n + 1))
        edges = [(i, i+1) for i in range(1, chain)]
        value = sum(all(p.index(a) < p.index(b) for a, b in edges) for p in itertools.permutations(vertices))
        stem = (f'A directed acyclic graph has vertices {vertices} and edges {edges}; '
                'there are no other edges. How many topological orders does it have? '
                'Give the exact integer count, without rounding.')
        solution = f'The first {chain} vertices must occur in the stated chain order.\n'
        solution += f'Choose their positions and permute the other vertices; the count is {value}.'
    elif kind in (2, 3):
        left = [(i, i % (level + 2)) for i in range(1, n+1)]
        right = [(i % (level + 2), i+variant+1) for i in range(1, n+1)]
        db = sqlite3.connect(':memory:')
        try:
            db.execute('CREATE TABLE l(id INTEGER, k INTEGER)')
            db.execute('CREATE TABLE r(k INTEGER, v INTEGER)')
            db.executemany('INSERT INTO l VALUES (?, ?)', left)
            db.executemany('INSERT INTO r VALUES (?, ?)', right)
            query = ('SELECT COUNT(*) FROM l JOIN r ON l.k=r.k' if kind == 2 else
                     'SELECT SUM(r.v) FROM l JOIN r ON l.k=r.k WHERE l.id % 2 = 0')
            value = db.execute(query).fetchone()[0]
        finally:
            db.close()
        stem = (f'Tables L(id,k) = {left} and R(k,v) = {right} contain exactly the listed rows, '
                f'including duplicates if shown. Evaluate `{query}` using SQL bag semantics. '
                'Give the exact integer result, without rounding.')
        solution = ('Match every pair of rows whose k values agree.\n'
                    f'{"Count the resulting pairs" if kind == 2 else "Keep even L.id values and sum their matched R.v values"}; the result is {value}.')
    elif kind == 4:
        values = [((i * 7 + variant * 3) % n) + 1 for i in range(n)]
        # Rotate the distinct input if multiplication modulo n would repeat keys.
        if len(set(values)) != n:
            values = list(range(2, n + 1)) + [1]
        a = values[:]
        pivot = a[-1]
        boundary = 0
        for j in range(len(a)-1):
            if a[j] <= pivot:
                a[boundary], a[j] = a[j], a[boundary]
                boundary += 1
        a[boundary], a[-1] = a[-1], a[boundary]
        value = boundary
        stem = (f'Apply one Lomuto partition to {values}, using the last element as pivot. '
                'Scan left to right and swap every value at most the pivot into the prefix, '
                'then swap the pivot into place. What is its final zero-based index? '
                'Give the exact integer index, without rounding.')
        solution = f'The pivot is {pivot}; partition the other entries around it.\nThe array becomes {a}, with the pivot at index {value}.'
    elif kind == 5:
        bursts = [((i * 3 + variant) % 5) + 1 for i in range(level + 3)]
        quantum = 2 + variant
        remaining = bursts[:]
        t = 0
        finish = [0] * len(bursts)
        while any(remaining):
            for i in range(len(bursts)):
                if remaining[i]:
                    run = min(quantum, remaining[i])
                    remaining[i] -= run
                    t += run
                    if not remaining[i]:
                        finish[i] = t
        value = Fraction(sum(f - b for f, b in zip(finish, bursts)), len(bursts))
        stem = (f'Processes arrive at time zero in the listed round-robin order, with CPU bursts '
                f'{bursts} milliseconds. The quantum is {quantum} milliseconds and switches cost zero. '
                'What is the average waiting time of the processes, in milliseconds? '
                'Give an exact integer or fraction, without rounding.')
        solution = f'Round-robin completion times in the given order are {finish} ms.\nSubtract each burst from its completion time and average to get {value} ms.'
    elif kind == 6:
        maximum = [i + 2 for i in range(level + 3)]
        allocated = [1] * len(maximum)
        available = 1 - variant
        work = available
        pending = list(range(len(maximum)))
        done = []
        while pending:
            possible = next((i for i in pending if maximum[i] - allocated[i] <= work), None)
            if possible is None:
                break
            pending.remove(possible)
            done.append(possible)
            work += allocated[possible]
        value = int(not pending)
        stem = (f'A system has one resource type. In process order P0 onward, maximum claims are {maximum}, '
                f'current allocations are {allocated}, and {available} units are available. '
                'Each remaining need is maximum minus allocation. A process may finish when its need '
                'is available, after which it releases its allocation. Does a safe sequence exist? '
                'Enter the exact integer 1 for yes or 0 for no; do not round.')
        solution = f'Test remaining needs against the available work and release each finishing allocation.\nThe selected process indices are {done}; the answer is {value}.'
    elif kind == 7:
        vertices = list(range(level + 4))
        edges = [(i, i+1, i+variant+1) for i in range(len(vertices)-1)]
        edges += [(i, i+2, i+variant+4) for i in range(len(vertices)-2)]
        parent = list(vertices)
        def root(x):
            while parent[x] != x:
                x = parent[x]
            return x
        chosen = []
        for a, b, w in sorted(edges, key=lambda e: e[2]):
            x, y = root(a), root(b)
            if x != y:
                parent[x] = y
                chosen.append((a, b, w))
        value = sum(e[2] for e in chosen)
        stem = (f'An undirected graph has vertices {vertices} and weighted edges {edges}, written (u,v,weight). '
                'What is the weight of a minimum spanning tree? Give the exact integer weight, without rounding.')
        solution = f'Add edges in increasing weight when they join different components.\nThe selected edges are {chosen}; their total weight is {value}.'
    elif kind == 8:
        a = ('ABACABACAB')[:n]
        b = ('BACABCABCA')[variant:variant+n]
        dp = [[0]*(len(b)+1) for _ in range(len(a)+1)]
        for i, x in enumerate(a, 1):
            for j, y in enumerate(b, 1):
                dp[i][j] = dp[i-1][j-1]+1 if x == y else max(dp[i-1][j], dp[i][j-1])
        value = dp[-1][-1]
        stem = (f'Find the length of a longest common subsequence of strings `{a}` and `{b}`. '
                'A subsequence need not be contiguous. Give the exact integer number of characters, without rounding.')
        solution = f'Build the prefix LCS table, using a diagonal increment for matching characters and otherwise the larger adjacent entry.\nThe final table entry is {value} characters.'
    elif kind == 9:
        values = list(range(1, n+1))
        k = level + 2
        result = []
        for i in range(0, len(values), k):
            block = values[i:i+k]
            result.extend(block[::-1] if len(block) == k else block)
        rank = n//2 + 1
        value = result[rank-1]
        stem = (f'A linked list contains {values}. Reverse each consecutive complete group of {k} nodes; '
                f'leave any final shorter group unchanged. What is the value at one-based position {rank} '
                'afterward? Give the exact integer node value, without rounding.')
        solution = f'Reverse the complete blocks in order and retain any incomplete suffix.\nThe resulting list is {result}; position {rank} contains {value}.'
    elif kind == 10:
        vertices = list(range(level+4))
        edges = [(i, i+1, i+variant+2) for i in range(len(vertices)-1)]
        edges += [(i, i+2, i+variant+4) for i in range(len(vertices)-2)]
        dist = [float('inf')]*len(vertices); dist[0] = 0
        pending = set(vertices)
        while pending:
            u = min(pending, key=lambda i: dist[i]); pending.remove(u)
            for x, y, w in edges:
                if x == u: dist[y] = min(dist[y], dist[u]+w)
        value = dist[-1]
        stem = (f'A directed graph has vertices {vertices} and edges {edges}, written (source,destination,weight). '
                f'Find the shortest path distance from 0 to {vertices[-1]}. '
                'Give the exact integer distance, without rounding.')
        solution = f'Settle the nearest unsettled vertex and relax its outgoing edges.\nThe final distance labels are {dist}; the target distance is {value}.'
    elif kind == 11:
        vertices = list(range(level+4))
        edges = [(i, i+1) for i in range(len(vertices)-1)] + [(len(vertices)-1, variant)]
        colour = [0]*len(vertices)
        back = []
        def visit(u):
            colour[u] = 1
            for a, b in edges:
                if a == u:
                    if colour[b] == 1: back.append((a,b))
                    elif colour[b] == 0: visit(b)
            colour[u] = 2
        for u in vertices:
            if colour[u] == 0: visit(u)
        value = len(back)
        stem = (f'Run depth-first search on the directed graph with vertices {vertices} and edges {edges}. '
                'Start new DFS trees in ascending vertex order, and scan outgoing neighbours in ascending order. '
                'Count edges to vertices currently on the recursion stack, including self-loops. '
                'Give the exact integer number of back edges, without rounding.')
        solution = f'Mark a vertex active on entry and finished on return; edges to active vertices are back edges.\nThe back edges are {back}, so the count is {value}.'
    elif kind == 12:
        stages = 4 + level
        stalls = [variant+1, level+1]
        value = stages+n-1+sum(stalls)
        stem = (f'An initially empty {stages}-stage pipeline processes {n} instructions in order. '
                f'Without stalls it takes stages + instructions - 1 cycles. Two hazards add {stalls} '
                'whole stall cycles, with no overlap between them. How many cycles elapse through '
                'completion of the last instruction? Give the exact integer number of cycles, without rounding.')
        solution = f'The ideal pipeline takes {stages}+{n}-1 = {stages+n-1} cycles.\nAdd the nonoverlapping stalls {stalls} to obtain {value} cycles.'
    elif kind == 13:
        values = list(range(2, 2*n+1, 2)); target = values[variant+n//3]
        lo, hi, count = 0, len(values)-1, 0
        while lo <= hi:
            mid = (lo+hi)//2; count += 1
            if values[mid] == target: break
            if values[mid] < target: lo = mid+1
            else: hi = mid-1
        value = count
        stem = (f'Binary search for {target} in the sorted array {values}. Use inclusive bounds, '
                'mid = floor((low+high)/2), and compare the target to the middle element once per iteration. '
                'How many element comparisons occur until the target is found? '
                'Give the exact integer count, without rounding.')
        solution = f'Each comparison halves the remaining inclusive interval.\nTracing the specified midpoint rule finds {target} in {value} comparisons.'
    elif kind == 14:
        vertices = list(range(level+5))
        edges = [(i, i+1) for i in range(len(vertices)-1)] + [(0, 2+variant)]
        adjacency = {i: [] for i in vertices}
        for a,b in edges: adjacency[a].append(b); adjacency[b].append(a)
        queue = [0]; seen = {0}; order = []
        while queue:
            u = queue.pop(0); order.append(u)
            for v in sorted(adjacency[u]):
                if v not in seen: seen.add(v); queue.append(v)
        rank = 3 + variant
        value = order[rank-1]
        stem = (f'Run breadth-first search from vertex 0 on the undirected graph with vertices {vertices} '
                f'and edges {edges}. Visit neighbours in ascending numeric order and mark them when enqueued. '
                f'What is the vertex at one-based position {rank} in the BFS order? '
                'Give the exact integer vertex label, without rounding.')
        solution = f'Enqueue each unvisited neighbour in ascending order.\nThe BFS order is {order}; position {rank} contains vertex {value}.'
    else:
        miss = n
        value = 1 + miss
        stem = (f'A cache lookup takes 1 ns. The local miss rate is {miss}%, and each miss adds '
                'a 100 ns penalty after the lookup. What is the average memory access time in ns? '
                'Give the exact integer number of ns, without rounding.')
        solution = f'The expected miss penalty is ({miss}/100) × 100 = {miss} ns.\nAdd the 1 ns lookup to obtain {value} ns.'
    return stem, value, solution


def generate(seed=0):
    items = []
    for kind, skill in enumerate(SKILLS):
        for level in range(3):
            for variant in range(2):
                stem, value, solution = problem(kind, level, variant)
                parts = dict(zip(('concepts', 'length', 'insight', 'calculation'),
                                 ((1, 1, 1, 2), (2, 2, 2, 2), (3, 3, 3, 3))[level]))
                items.append(dict(id=f'g_{FAMILY}_{len(items)+1:04d}', family=FAMILY,
                    format='numeric', question_text=stem, answer=str(value), answer_value=float(value),
                    tolerance=0, solution=solution, tests=[{'skill': skill, 'w': 1.0}],
                    difficulty_parts=parts, difficulty_raw=sum(parts.values()),
                    checked_by='independent test'))
                if kind == 15 and variant == 1:
                    row = items[-1]
                    miss = (5, 7, 9)[level] + variant
                    choices = [(value, ''), (miss, 'Omits the lookup time.'),
                               (1, 'Ignores all miss penalties.'), (101, 'Assumes every access misses.')]
                    random.Random(seed + level).shuffle(choices)
                    row.pop('answer_value'); row.pop('tolerance')
                    row.update(format='mcq', options=[str(v) for v, _ in choices],
                               distractor_reasons=[why for _, why in choices],
                               answer='ABCD'[next(i for i, (_, why) in enumerate(choices) if not why)])
                if kind == 11 and variant == 1:
                    row = items[-1]
                    edge_count = level + 4
                    choices = [(value, ''), (0, 'Ignores the edge returning to an active ancestor.'),
                               (edge_count, 'Counts every edge as a back edge.'),
                               (edge_count-1, 'Counts the forward chain edges instead of back edges.')]
                    random.Random(seed + level + 10).shuffle(choices)
                    row.pop('answer_value'); row.pop('tolerance')
                    row.update(format='mcq', options=[str(v) for v, _ in choices],
                               distractor_reasons=[why for _, why in choices],
                               answer='ABCD'[next(i for i, (_, why) in enumerate(choices) if not why)])
    return items


if __name__ == '__main__':
    write_items(FAMILY, generate())
