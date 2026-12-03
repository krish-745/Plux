"""Three code-solved, independently re-derived hard checks for each T193 missing CS unit (chunk 19)."""
import random
from collections import deque
from heapq import heappop, heappush
from itertools import product

from bank.common import PARTS, write_items

FAMILY = "quick_band_c19"
BANDS = {"hard": (12, 3), "medium": (8, 2)}


def item(skill, n, prompt, answer, check, method, check_method, work, nudge, step, tol=0, band="hard"):
    if str(answer) != str(check):
        raise ValueError(f"independent receipt differs for {skill} {n}")
    raw, part = BANDS[band]
    return {"id": f"g_{FAMILY}_{skill}_{n:02d}", "family": FAMILY, "question_text": prompt,
            "source_kind": "generated", "needs_figure": False, "format": "numeric",
            "answer": str(answer), "answer_value": float(answer), "tolerance": tol,
            "checked_by": method, "key_receipt": {"method": f"independent: {check_method}", "value": str(check)},
            "solution": f"{work} The result is {answer}.", "hint": {"nudge": nudge, "step": step},
            "tests": [{"skill": skill, "w": 1.0}],
            "difficulty_parts": dict(zip(PARTS, (part,) * 4, strict=True)), "difficulty_raw": raw}


# 1. Planar graphs ------------------------------------------------------------------------
def grid_edges(rows, cols):
    edges = []
    for r in range(rows):
        for c in range(cols):
            if c + 1 < cols:
                edges.append(((r, c), (r, c + 1)))
            if r + 1 < rows:
                edges.append(((r, c), (r + 1, c)))
    return edges


def faces_euler(rows, cols, deleted):
    edges = [e for e in grid_edges(rows, cols) if e not in deleted]
    parent = {(r, c): (r, c) for r in range(rows) for c in range(cols)}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    for a, b in edges:
        parent[find(a)] = find(b)
    comps = len({find(v) for v in parent})
    return len(edges) - rows * cols + 1 + comps


def faces_dual(rows, cols, deleted):
    # Faces are classes of unit squares (and the outside) joined across every deleted edge.
    cells = {(i, j) for i in range(rows - 1) for j in range(cols - 1)} | {"out"}
    parent = {c: c for c in cells}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def cell(i, j):
        return (i, j) if (i, j) in cells else "out"
    for (r1, c1), (r2, c2) in deleted:
        if r1 == r2:
            sides = (cell(r1 - 1, c1), cell(r1, c1))
        else:
            sides = (cell(r1, c1 - 1), cell(r1, c1))
        parent[find(sides[0])] = find(sides[1])
    return len({find(c) for c in cells})


def planar():
    cases = [(4, 5, [((1, 1), (1, 2)), ((1, 2), (1, 3)), ((0, 2), (1, 2)), ((1, 2), (2, 2)), ((2, 3), (2, 4))]),
             (5, 5, [((1, 1), (1, 2)), ((1, 1), (2, 1)), ((1, 2), (2, 2)), ((2, 1), (2, 2)), ((3, 3), (3, 4)), ((0, 3), (1, 3)), ((2, 3), (3, 3))]),
             (4, 6, [((0, 0), (0, 1)), ((0, 0), (1, 0)), ((1, 3), (1, 4)), ((1, 4), (2, 4)), ((2, 3), (2, 4)), ((1, 3), (2, 3)), ((3, 1), (3, 2)), ((2, 1), (3, 1))])]
    out = []
    for i, (r, c, deleted) in enumerate(cases, 1):
        a, b = faces_euler(r, c, deleted), faces_dual(r, c, deleted)
        out.append(item("planar_graphs", i, f"Draw the {r}x{c} grid graph with vertices (row,col), rows 0..{r-1} and columns 0..{c-1}, joining each vertex to its horizontal and vertical neighbours. Delete these edges: {deleted}. In the remaining plane drawing, how many faces are there, counting the outer face?", a, b, "Euler's formula with component counting", "merging unit squares across deleted edges in the dual", "Euler's formula for a plane graph with k components gives v - e + f = 1 + k.", "Count vertices, remaining edges and connected components; deleted edges can isolate vertices.", "Use f = e - v + 1 + components, or merge faces across each deleted edge."))
    return out


# 2. PCP ----------------------------------------------------------------------------------
def pcp_brute(tiles, limit=8):
    for length in range(1, limit + 1):
        for seq in product(range(len(tiles)), repeat=length):
            if "".join(tiles[i][0] for i in seq) == "".join(tiles[i][1] for i in seq):
                return length
    return None


def pcp_bfs(tiles):
    seen, queue = set(), deque()
    for a, b in tiles:
        queue.append((1, a, b))
    while queue:
        depth, top, bottom = queue.popleft()
        short, long_ = sorted((top, bottom), key=len)
        if not long_.startswith(short):
            continue
        if top == bottom:
            return depth
        state = ("top" if len(top) > len(bottom) else "bottom", long_[len(short):])
        if state in seen:
            continue
        seen.add(state)
        for a, b in tiles:
            queue.append((depth + 1, top + a, bottom + b))
    return None


def pcp():
    sets = [[("a", "baa"), ("aa", "aaa"), ("abb", "b"), ("aa", "bba")], [("a", "aba"), ("bb", "b"), ("aba", "bb"), ("b", "bba")],
            [("b", "a"), ("a", "bab"), ("aa", "a")]]
    out = []
    for i, tiles in enumerate(sets, 1):
        a, b = pcp_brute(tiles), pcp_bfs(tiles)
        out.append(item("post_correspondence_problem", i, f"PCP instance with tiles (top/bottom) {tiles}, indexed from 0 in that order. Tiles may be reused. What is the smallest number of tiles in a sequence whose concatenated tops equal the concatenated bottoms?", a, b, "length-ordered exhaustive search over tile sequences", "breadth-first search over overhang states", "Track the overhang by which side is longer and what extra suffix it carries.", "A partial sequence is viable only if one side is a prefix of the other.", "Extend sequences by one tile at a time, pruning mismatches, until the two strings are equal."))
    return out


# 3. Postorder ----------------------------------------------------------------------------
def bst_insert(keys):
    nodes = {}
    root = None
    for k in keys:
        nodes[k] = [None, None]
        if root is None:
            root = k
            continue
        cur = root
        while True:
            side = 0 if k < cur else 1
            if nodes[cur][side] is None:
                nodes[cur][side] = k
                break
            cur = nodes[cur][side]
    return root, nodes


def weighted(seq):
    return sum(i * k for i, k in enumerate(seq, 1))


def postorder_rec(root, nodes):
    if root is None:
        return []
    return postorder_rec(nodes[root][0], nodes) + postorder_rec(nodes[root][1], nodes) + [root]


def preorder_rec(root, nodes):
    if root is None:
        return []
    return [root] + preorder_rec(nodes[root][0], nodes) + preorder_rec(nodes[root][1], nodes)


def postorder_stack(root, nodes):
    # Reverse of a root-right-left walk.
    out, stack = [], [root]
    while stack:
        cur = stack.pop()
        out.append(cur)
        for child in nodes[cur]:
            if child is not None:
                stack.append(child)
    return out[::-1]


def postorder():
    rnd = random.Random(1903)
    out = []
    for i, n in enumerate([9, 11, 13], 1):
        keys = rnd.sample(range(1, 60), n)
        root, nodes = bst_insert(keys)
        a, b = weighted(postorder_rec(root, nodes)), weighted(postorder_stack(root, nodes))
        out.append(item("postorder_traversal", i, f"Insert the keys {keys} in this order into an initially empty binary search tree (smaller keys go left). List the keys in postorder (left, right, root) and number positions from 1. What is the sum over positions of position x key?", a, b, "recursive postorder of the built BST", "reversed iterative root-right-left walk with an explicit stack", "Build the tree first; postorder visits both subtrees before the node.", "Write the postorder list, then weight each key by its 1-based position.", "Sum position x key over the postorder list."))
    return out


# 4. Preorder -----------------------------------------------------------------------------
def build_from_in_post(inorder, post):
    index = {k: i for i, k in enumerate(inorder)}
    nodes = {k: [None, None] for k in inorder}

    def build(lo, hi, plo, phi):
        if lo > hi:
            return None
        root = post[phi]
        mid = index[root]
        left_size = mid - lo
        nodes[root][0] = build(lo, mid - 1, plo, plo + left_size - 1)
        nodes[root][1] = build(mid + 1, hi, plo + left_size, phi - 1)
        return root
    return build(0, len(inorder) - 1, 0, len(post) - 1), nodes


def preorder_iter(root, nodes):
    out, stack = [], [root]
    while stack:
        cur = stack.pop()
        out.append(cur)
        left, right = nodes[cur]
        if right is not None:
            stack.append(right)
        if left is not None:
            stack.append(left)
    return out


def preorder():
    rnd = random.Random(1904)
    out = []
    for i, n in enumerate([9, 11, 12], 1):
        keys = rnd.sample(range(1, 70), n)
        hidden_root, hidden_nodes = bst_insert(keys)
        inorder = sorted(keys)
        post = postorder_rec(hidden_root, hidden_nodes)
        root, nodes = build_from_in_post(inorder, post)
        a = weighted(preorder_iter(root, nodes))
        # Independent: a binary tree with sorted inorder is the BST obtained by inserting its postorder reversed.
        check_root, check_nodes = bst_insert(post[::-1])
        b = weighted(preorder_rec(check_root, check_nodes))
        out.append(item("preorder_traversal", i, f"A binary tree has distinct keys. Its inorder traversal is {inorder} and its postorder traversal is {post}. List its preorder traversal (root, left, right) with positions from 1. What is the sum over positions of position x key?", a, b, "recursive reconstruction from inorder and postorder, then stack preorder", "reverse-postorder BST insertion and recursive preorder", "The last postorder key is the root; its inorder position splits the two subtrees.", "Rebuild the tree recursively, then write the root-left-right order.", "Sum position x key over the preorder list."))
    return out


# 5. Prim's MST ---------------------------------------------------------------------------
def random_graph(rnd, n, extra):
    pairs = {(i, rnd.randrange(i)) for i in range(1, n)}
    while len(pairs) < n - 1 + extra:
        a, b = rnd.sample(range(n), 2)
        pairs.add((max(a, b), min(a, b)))
    weights = rnd.sample(range(1, 60), len(pairs))
    return [(b, a, w) for (a, b), w in zip(sorted(pairs), weights, strict=True)]


def prim_heap(n, edges):
    adj = {v: [] for v in range(n)}
    for a, b, w in edges:
        adj[a].append((w, b)); adj[b].append((w, a))
    seen, heap, picked = {0}, list(adj[0]), []
    heap.sort()
    while len(seen) < n:
        w, v = heappop(heap)
        if v in seen:
            continue
        seen.add(v); picked.append(w)
        for item_ in adj[v]:
            if item_[1] not in seen:
                heappush(heap, item_)
    return sum(i * w for i, w in enumerate(picked, 1)), sum(picked)


def prim_scan(n, edges):
    tree, picked = {0}, []
    while len(tree) < n:
        w, v = min((w, b if a in tree else a) for a, b, w in edges if (a in tree) != (b in tree))
        tree.add(v); picked.append(w)
    return sum(i * w for i, w in enumerate(picked, 1)), sum(picked)


def kruskal_total(n, edges):
    parent = list(range(n))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    total = 0
    for a, b, w in sorted(edges, key=lambda e: e[2]):
        if find(a) != find(b):
            parent[find(a)] = find(b); total += w
    return total


def prim():
    rnd = random.Random(1905)
    out = []
    for i, (n, extra) in enumerate([(7, 5), (8, 6), (9, 8)], 1):
        edges = random_graph(rnd, n, extra)
        (a, total), (b, total2) = prim_heap(n, edges), prim_scan(n, edges)
        if not total == total2 == kruskal_total(n, edges):
            raise ValueError("Prim and Kruskal weights disagree")
        out.append(item("prim_mst", i, f"An undirected weighted graph on vertices 0..{n-1} has edges (u,v,weight) {edges}; all weights are distinct. Run Prim's algorithm from vertex 0 and number the tree edges in the order they are added, starting at 1. What is the sum over added edges of order number x edge weight?", a, b, "binary-heap Prim", "naive cut scan for the lightest crossing edge, with total weight cross-checked by Kruskal", "Each step adds the lightest edge crossing from the tree to the rest.", "Record the weights in the order added, not just the total.", "Multiply each recorded weight by its 1-based step and add."))
    return out


# 6. Priority queue ADT ---------------------------------------------------------------------
def heap_array(ops):
    a = []
    for op in ops:
        if op == "X":
            a[0] = a[-1]
            a.pop()
            i = 0
            while True:
                kids = [j for j in (2 * i + 1, 2 * i + 2) if j < len(a)]
                if not kids:
                    break
                j = min(kids, key=lambda k: a[k])
                if a[j] >= a[i]:
                    break
                a[i], a[j] = a[j], a[i]
                i = j
        else:
            a.append(op)
            i = len(a) - 1
            while i and a[(i - 1) // 2] > a[i]:
                a[(i - 1) // 2], a[i] = a[i], a[(i - 1) // 2]
                i = (i - 1) // 2
    return a


class Node:
    def __init__(self, val, parent):
        self.val, self.parent, self.kids = val, parent, []


def heap_nodes(ops):
    root, size = None, 0

    def walk(position):
        node = root
        for bit in bin(position)[3:]:
            node = node.kids[int(bit)]
        return node
    for op in ops:
        if op == "X":
            last = walk(size)
            size -= 1
            if last is root:
                root = None
                continue
            last.parent.kids.remove(last)
            root.val = last.val
            node = root
            while node.kids:
                small = min(node.kids, key=lambda k: k.val)
                if small.val >= node.val:
                    break
                node.val, small.val = small.val, node.val
                node = small
        else:
            size += 1
            if root is None:
                root = Node(op, None)
                continue
            parent = walk(size // 2)
            node = Node(op, parent)
            parent.kids.append(node)
            while node.parent and node.parent.val > node.val:
                node.parent.val, node.val = node.val, node.parent.val
                node = node.parent
    out, level = [], [root] if root else []
    while level:
        out += [n.val for n in level]
        level = [k for n in level for k in n.kids]
    return out


def priority_queue():
    rnd = random.Random(1906)
    out = []
    for i, (inserts, extracts) in enumerate([(10, 3), (12, 4), (14, 5)], 1):
        keys = rnd.sample(range(1, 80), inserts)
        ops = keys[:6]
        rest = keys[6:]
        pattern = ["X"] * extracts
        for p in pattern:
            ops += [rest.pop(0), rest.pop(0)] if len(rest) >= 2 else rest[:1]
            ops.append(p)
        ops += rest
        a, b = weighted(heap_array(ops)), weighted(heap_nodes(ops))
        shown = ", ".join("extract-min" if o == "X" else f"insert {o}" for o in ops)
        out.append(item("priority_queue_adt", i, f"Start with an empty array-based binary min-heap (1-indexed, children of i at 2i and 2i+1). Apply: {shown}. Insertion sifts up; extract-min moves the last element to the root and sifts down, swapping with the smaller child. Read the final array from index 1 to n. What is the sum over indices of index x value?", a, b, "array heap simulation", "linked complete-tree nodes addressed by binary position paths", "Maintain the complete-tree shape; only values move.", "Replay operations one by one and track the whole array.", "Sum index x value over the final array."))
    return out


# 7. Priority + round robin -----------------------------------------------------------------
def prr_ticks(procs, q):
    ready, queue = {}, {}
    rem = {n: b for n, _, b, _ in procs}
    prio = {n: p for n, _, _, p in procs}
    t, running, left, finish = 0, None, 0, {}
    while len(finish) < len(procs):
        for n, arr, _, p in procs:
            if arr == t:
                queue.setdefault(p, deque()).append(n)
        if running and left == 0:
            queue.setdefault(prio[running], deque()).append(running)
            running = None
        live = [p for p, d in queue.items() if d]
        if running and live and min(live) < prio[running]:
            queue.setdefault(prio[running], deque()).append(running)
            running = None
        if running is None and live:
            running = queue[min(live)].popleft()
            left = q
        if running:
            rem[running] -= 1
            left -= 1
            if rem[running] == 0:
                finish[running] = t + 1
                running = None
        t += 1
    return sum(finish.values())


def prr_events(procs, q):
    pending = sorted(procs, key=lambda p: p[1])
    rem = {n: b for n, _, b, _ in procs}
    prio = {n: p for n, _, _, p in procs}
    queue, t, finish = {}, 0, {}
    while len(finish) < len(procs):
        while pending and pending[0][1] <= t:
            queue.setdefault(pending[0][3], deque()).append(pending.pop(0)[0])
        live = [p for p, d in queue.items() if d]
        if not live:
            t = pending[0][1]
            continue
        cur = queue[min(live)].popleft()
        higher = [a for _, a, _, p in pending if p < prio[cur]]
        span = min(rem[cur], q, (min(higher) - t) if higher else 10 ** 9)
        rem[cur] -= span
        t += span
        while pending and pending[0][1] <= t:
            queue.setdefault(pending[0][3], deque()).append(pending.pop(0)[0])
        if rem[cur] == 0:
            finish[cur] = t
        else:
            queue.setdefault(prio[cur], deque()).append(cur)
    return sum(finish.values())


def priority_rr():
    cases = [([("A", 0, 7, 2), ("B", 1, 4, 2), ("C", 2, 5, 1), ("D", 3, 3, 2), ("E", 12, 4, 1)], 3),
             ([("A", 0, 8, 3), ("B", 2, 6, 2), ("C", 3, 5, 2), ("D", 5, 4, 1), ("E", 6, 3, 3), ("F", 9, 4, 2)], 2),
             ([("A", 0, 6, 2), ("B", 0, 5, 2), ("C", 4, 7, 1), ("D", 5, 4, 1), ("E", 8, 6, 2), ("F", 20, 3, 3)], 3)]
    out = []
    for i, (procs, q) in enumerate(cases, 1):
        a, b = prr_ticks(procs, q), prr_events(procs, q)
        out.append(item("priority_round_robin", i, f"Preemptive priority scheduling (smaller number = higher priority) with round robin of quantum {q} among equal priorities. Processes (name, arrival, burst, priority): {procs}. A higher-priority arrival preempts immediately; a preempted or quantum-expired process joins the tail of its priority queue after any process arriving at that instant, and every dispatch gets a fresh quantum. What is the sum of the completion times of all processes?", a, b, "tick-by-tick scheduler simulation", "event-driven simulation over dispatch intervals", "Only the highest nonempty priority queue is served, round robin within it.", "Track each queue, the running process and when the next higher-priority arrival occurs.", "Add each process's completion time after simulating to the end."))
    return out


# 8. Process concept ----------------------------------------------------------------------
def flatten(ops):
    flat = []
    for op in ops:
        if op[0] == "LOOP":
            for _ in range(op[1]):
                flat += flatten(op[2])
        elif op[0] == "IFC":
            body = flatten(op[1])
            flat += [("IFC", len(body))] + body
        else:
            flat.append(op)
    return flat


def simulate_procs(ops):
    flat, prints, procs, stack = flatten(ops), 0, 1, [0]
    while stack:
        pc = stack.pop()
        while pc < len(flat):
            op = flat[pc]
            if op[0] == "F":
                procs += 1
                stack.append(pc + 1)
                pc += 1
            elif op[0] == "P":
                prints += 1
                pc += 1
            else:
                procs += 1
                stack.append(pc + 1)
                pc += 1 + op[1]
    return prints, procs


def count_procs(ops, m):
    prints = 0
    for op in ops:
        if op[0] == "F":
            m *= 2
        elif op[0] == "P":
            prints += m
        elif op[0] == "IFC":
            body_prints, body_end = count_procs(op[1], m)
            prints += body_prints
            m += body_end
        else:
            for _ in range(op[1]):
                body_prints, m = count_procs(op[2], m)
                prints += body_prints
    return prints, m


def render(ops, indent=0):
    pad = "  " * indent
    lines = []
    for op in ops:
        if op[0] == "F":
            lines.append(f"{pad}fork();")
        elif op[0] == "P":
            lines.append(f'{pad}printf("X");')
        elif op[0] == "IFC":
            lines += [f"{pad}if (fork() == 0) {{", *render(op[1], indent + 1), f"{pad}}}"]
        else:
            lines += [f"{pad}for (i = 0; i < {op[1]}; i++) {{", *render(op[2], indent + 1), f"{pad}}}"]
    return lines


def process_concept():
    progs = [([("F",), ("IFC", [("F",), ("P",)]), ("P",), ("F",), ("P",)], "prints"),
             ([("LOOP", 3, [("IFC", [("P",)]), ("F",)]), ("P",)], "prints"),
             ([("LOOP", 3, [("IFC", [("F",)]), ("F",)]), ("IFC", [("P",)]), ("P",)], "procs")]
    out = []
    for i, (ops, ask) in enumerate(progs, 1):
        sim_prints, sim_procs = simulate_procs(ops)
        cnt_prints, cnt_end = count_procs(ops, 1)
        if sim_procs != cnt_end:
            raise ValueError("process counts disagree")
        a, b = (sim_prints, cnt_prints) if ask == "prints" else (sim_procs, cnt_end)
        question = "How many X characters are printed in total?" if ask == "prints" else "How many processes exist in total at the end, including the original?"
        code = "\n".join(render(ops))
        out.append(item("process_concept", i, f"Every fork() succeeds; the parent continues and the child starts at the next statement. A process that passes the end of the code exits. Code, run by one initial process:\n{code}\n{question}", a, b, "process-by-process program-counter simulation", "population counting over the nested code structure", "A fork duplicates every process executing that statement; an if-child body is executed only by the new children.", "Track how many processes reach each statement, and add the children that rejoin after an if block.", "Count printf executions or live processes statement by statement."))
    return out


def generate(seed=0):
    if seed != 0:
        raise ValueError(f"{FAMILY} is deterministic and accepts seed=0 only")
    return [it for build in (planar, pcp, postorder, preorder, prim, priority_queue, priority_rr, process_concept) for it in build()]


if __name__ == "__main__":
    print(write_items(FAMILY, generate(seed=0)))
