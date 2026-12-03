"""GATE data structures and algorithms (T047, GATE-only skills): sorting counts, tree traversals, expression stacks, hashing, MST.
Shares the harness in cs_automata, with 2 items per band per skill (6 per skill).

Each key is computed two ways; a draw where they disagree is dropped:
  insertion_sort       shifts by running the sort  vs  counting inversions
  selection_sort       swaps by running the sort  vs  repeatedly removing the minimum and counting passes that moved something
  heap_sort            the build-heap array by index sift-down  vs  a recursive heapify on tuple trees
  linear_search        comparisons by running the search  vs  index arithmetic
  inorder/preorder/postorder/level_order_traversal   recursive (or queue) walk  vs  an explicit stack (or depth buckets)
  stack_applications   postfix evaluation with a stack  vs  Python evaluating the printed infix; infix to postfix by
                       shunting-yard  vs  postorder of the expression tree
  open_addressing      the table built by probing  vs  the same probe sequences checked against a set of taken slots
  separate_chaining    chain lists  vs  a counter of key mod m
  prim_mst             Prim  vs  Kruskal with union-find
Difficulty parts are each builder's rule, 1 to 4. Our own wording and numbers (bank/SPEC.md).
"""
import heapq
from collections import Counter, deque
from random import Random

from bank.families.cs_automata.gen import clamp, run_family

FAMILY = "cs_gate_ds"


def parts(c, l, i, k):
    return {"concepts": clamp(c), "length": clamp(l), "insight": clamp(i), "calculation": clamp(k)}


def show(a):
    return "[" + ", ".join(map(str, a)) + "]"


def distinct(rng, n, hi=60):
    return rng.sample(range(1, hi), n)


# ---------------------------------------------------------------- sorting
def ins_shifts(a):
    a, n = list(a), 0
    for i in range(1, len(a)):
        key, j = a[i], i - 1
        while j >= 0 and a[j] > key:
            a[j + 1] = a[j]
            j -= 1
            n += 1
        a[j + 1] = key
    return n


def inversions(a):
    return sum(a[i] > a[j] for i in range(len(a)) for j in range(i + 1, len(a)))


def build_insertion(rng, kind, _):
    n = rng.choice([5, 6, 7, 8, 9, 10, 12])
    a = distinct(rng, n)
    x, y = ins_shifts(a), inversions(a)
    if x != y or x < 2:
        return None
    wrongs = [(x + 1, "One shift too many."), (max(x - 1, 0), "One shift too few."), (n - 1, "Counts one comparison per element only."),
              (n * (n - 1) // 2, "The worst case, a reversed array.")]
    return dict(text=f"Insertion sort (ascending, shifting larger elements right) sorts {show(a)}. How many element shifts happen in total?",
                answer=x, parts=parts(2 + (n >= 9), n // 3, 1 + (n >= 7) + (n >= 10), 1 + (n >= 6) + (n >= 8) + (n >= 12)), wrongs=wrongs,
                by="running the sort vs counting inversions", solution="Each shift removes one inversion, so the count equals the number of pairs out of order.")


def sel_swaps(a):
    a, n = list(a), 0
    for i in range(len(a) - 1):
        m = a.index(min(a[i:]), i)
        if m != i:
            a[i], a[m] = a[m], a[i]
            n += 1
    return n


def build_selection(rng, kind, _):
    n = rng.choice([5, 6, 7, 8, 9, 10])
    a = distinct(rng, n)
    if kind == "swaps":
        x = sel_swaps(a)
        # second way: replay the passes on a copy using explicit index search over the unsorted suffix
        b, y = list(a), 0
        for i in range(n):
            j = min(range(i, n), key=lambda t: b[t])
            if j != i:
                b[i], b[j] = b[j], b[i]
                y += 1
        if x != y:
            return None
        wrongs = [(x + 1, "One swap too many."), (max(x - 1, 0), "One swap too few."), (n - 1, "Assumes a swap on every pass."), (n // 2, "A guess at half the passes.")]
        return dict(text=f"Selection sort (ascending, swapping the minimum of the unsorted part into place; no swap if it is already there) sorts {show(a)}. How many swaps happen?",
                    answer=x, parts=parts(2, n // 3, 1 + (n >= 8), 1 + (n >= 6) + (n >= 9) + (n >= 10)), wrongs=wrongs, by="two runs of the sort",
                    solution="Run each pass: find the minimum of the rest, and count a swap only when it is not already in front.")
    k = rng.randint(1, n - 2)
    b = list(a)
    for i in range(k):
        j = b.index(min(b[i:]), i)
        b[i], b[j] = b[j], b[i]
    c = list(a)
    for i in range(k):
        j = min(range(i, n), key=lambda t: c[t])
        c[i], c[j] = c[j], c[i]
    if b != c:
        return None
    wrongs = []
    for alt in (sorted(a)[:k] + [v for v in a if v not in sorted(a)[:k]], list(reversed(b)), sorted(a), sorted(b[:k]) + b[k:][::-1]):
        if alt != b:
            wrongs.append((show(alt), "Not the state of the array after exactly these passes."))
    return dict(text=f"Selection sort (ascending) runs on {show(a)}. What does the array look like after {k} pass{'es' if k > 1 else ''}?",
                answer=show(b), parts=parts(2, k + 1, 2, 2 + (n >= 8) + (k >= 3)), wrongs=wrongs, by="two runs of the sort", mcq_only=True,
                solution="After each pass the smallest remaining element is swapped to the front; the rest keeps its place except for the swapped one.")


def sift(a, i, n):
    while True:
        l, r, big = 2 * i + 1, 2 * i + 2, i
        if l < n and a[l] > a[big]:
            big = l
        if r < n and a[r] > a[big]:
            big = r
        if big == i:
            return
        a[i], a[big] = a[big], a[i]
        i = big


def heapify_tree(t):
    """Recursive max-heapify on (value, left, right) tuples; returns the heapified tree."""
    if t is None:
        return None
    v, l, r = t
    l, r = heapify_tree(l), heapify_tree(r)
    node = (v, l, r)
    while True:
        v, l, r = node
        cands = [c for c in (l, r) if c and c[0] > v]
        if not cands:
            return node
        top = max(cands, key=lambda c: c[0])
        if top is l:
            node = (top[0], (v, l[1], l[2]), r)
            node = (node[0], heapify_tree(node[1]), node[2])
        else:
            node = (top[0], l, heapify_tree((v, r[1], r[2])))


def to_tree(a, i=0):
    return None if i >= len(a) else (a[i], to_tree(a, 2 * i + 1), to_tree(a, 2 * i + 2))


def to_list(t, n):
    out, q = [], deque([t])
    while q:
        x = q.popleft()
        if x:
            out.append(x[0])
            q += [x[1], x[2]]
    return out


def build_heap_sort(rng, kind, _):
    n = rng.choice([5, 5, 6, 7, 8, 9, 10])
    a = distinct(rng, n)
    b = list(a)
    for i in range(n // 2 - 1, -1, -1):
        sift(b, i, n)
    c = to_list(heapify_tree(to_tree(a)), n)
    if b != c:
        return None
    wrongs = []
    d = list(a)
    for i in range(1, n):  # insertion-built heap: the common mix-up
        j = i
        while j and d[(j - 1) // 2] < d[j]:
            d[(j - 1) // 2], d[j] = d[j], d[(j - 1) // 2]
            j = (j - 1) // 2
    for alt, why in ((d, "Built by inserting one at a time, not by the bottom-up build."), (sorted(a, reverse=True), "A fully sorted array is a heap, but not the one the build produces."),
                     ([max(a)] + [x for x in a if x != max(a)], "Only moves the maximum to the root."), (list(a), "The array unchanged.")):
        if alt != b:
            wrongs.append((show(alt), why))
    return dict(text=f"The array {show(a)} is turned into a max-heap by the bottom-up build (sift down each internal node, from the last parent to the root). What is the array afterwards?",
                answer=show(b), parts=parts(2 + (n >= 8), n // 3 + (n >= 9), 1 + (n >= 6) + (n >= 9), 1 + (n >= 6) + (n >= 8) + (n >= 10)), wrongs=wrongs, by="index sift-down vs recursive tuple heapify",
                mcq_only=True, solution="Start at the last parent, sift each node down to the larger child while it is smaller, and move up to the root.")


def build_linear(rng, kind, _):
    n = rng.choice([6, 8, 10, 12, 15])
    a = rng.sample(range(1, 50), n)
    qs = [rng.choice(a) for _ in range(rng.randint(2, 4))] + ([rng.choice([x for x in range(1, 50) if x not in a])] if rng.random() < 0.5 else [])
    total = 0
    for q in qs:
        c = 0
        for v in a:
            c += 1
            if v == q:
                break
        total += c
    y = sum(a.index(q) + 1 if q in a else n for q in qs)
    if total != y:
        return None
    wrongs = [(total + 1, "One comparison too many."), (max(total - 1, 0), "One too few."), (sum(a.index(q) for q in qs if q in a) + n * sum(q not in a for q in qs), "Counts positions from 0, not comparisons."),
              (len(qs) * n, "Assumes every search scans the whole list.")]
    return dict(text=f"Linear search scans {show(a)} from the left and stops at the first match. How many element comparisons in total to search for each of {show(qs)}, one after another (a missing key costs a full scan)?",
                answer=total, parts=parts(1 + (len(qs) >= 4), len(qs), 1 + (len(qs) >= 4), 1 + (n >= 10) + (n >= 15) + (len(qs) >= 3)), wrongs=wrongs,
                by="running the scan vs index arithmetic", solution="A key at index i costs i + 1 comparisons; a missing key costs n.")


# ---------------------------------------------------------------- traversals
def bst_insert(t, k):
    if t is None:
        return (k, None, None)
    v, l, r = t
    return (v, bst_insert(l, k), r) if k < v else (v, l, bst_insert(r, k))


def pre(t):
    return [] if t is None else [t[0]] + pre(t[1]) + pre(t[2])


def ino(t):
    return [] if t is None else ino(t[1]) + [t[0]] + ino(t[2])


def post(t):
    return [] if t is None else post(t[1]) + post(t[2]) + [t[0]]


def level(t):
    out, q = [], deque([t])
    while q:
        x = q.popleft()
        if x:
            out.append(x[0])
            q += [x[1], x[2]]
    return out


def pre_stack(t):
    out, st = [], [t]
    while st:
        x = st.pop()
        if x:
            out.append(x[0])
            st += [x[2], x[1]]
    return out


def in_stack(t):
    out, st, cur = [], [], t
    while st or cur:
        while cur:
            st.append(cur)
            cur = cur[1]
        cur = st.pop()
        out.append(cur[0])
        cur = cur[2]
    return out


def post_stack(t):
    out, st = [], [t]
    while st:
        x = st.pop()
        if x:
            out.append(x[0])
            st += [x[1], x[2]]
    return out[::-1]


def level_buckets(t):
    out, depth = {}, [(t, 0)]
    while depth:
        x, d = depth.pop(0)
        if x:
            out.setdefault(d, []).append(x[0])
            depth += [(x[1], d + 1), (x[2], d + 1)]
    return [v for d in sorted(out) for v in out[d]]


TRAV = {"preorder": (pre, pre_stack, "root, left, right"), "inorder": (ino, in_stack, "left, root, right"),
        "postorder": (post, post_stack, "left, right, root"), "level": (level, level_buckets, "level by level, left to right")}


def make_traversal(order):
    f, g, rule = TRAV[order]

    def build(rng, kind, _):
        n = rng.choice([5, 6, 7, 8, 9, 10, 12])
        keys = distinct(rng, n)
        t = None
        for k in keys:
            t = bst_insert(t, k)
        a, b = f(t), g(t)
        if a != b:
            return None
        base = f"Keys are inserted one by one into an empty binary search tree (no balancing): {show(keys)}. "
        if kind == "order":
            alts = [x for x in (ino(t), pre(t), post(t), level(t)) if x != a]
            wrongs = [(show(x), "The sequence of a different traversal of the same tree.") for x in alts] + [(show(sorted(keys, reverse=True)), "Keys in descending order.")]
            return dict(text=base + f"What is the {order} traversal ({rule})?", answer=show(a), parts=parts(2, n // 3, 1 + (order == "postorder") + (n >= 9), 1 + (n >= 7) + (n >= 10)),
                        wrongs=wrongs, by="recursive walk vs explicit stack or buckets", mcq_only=True, solution=f"Build the tree, then visit {rule}.")
        k = rng.randint(2, n - 1)
        x = a[k - 1]
        wrongs = [(a[k], f"That is visit number {k + 1}."), (a[k - 2], f"That is visit number {k - 1}."), (sorted(keys)[k - 1], "The k-th smallest key, not the k-th visited."), (keys[k - 1], "The k-th inserted key.")]
        return dict(text=base + f"Which key is visited {k}{'nd' if k == 2 else 'rd' if k == 3 else 'th'} in the {order} traversal ({rule})?", answer=x,
                    parts=parts(3, n // 3 + 1, 2 + (order in ('postorder', 'level')) + (n >= 10), 2 + (n >= 8) + (k >= 6)), wrongs=wrongs,
                    by="recursive walk vs explicit stack or buckets", solution=f"Write out the {order} order and take entry {k}.")
    return build


# ---------------------------------------------------------------- stack applications
def rand_expr(rng, depth):
    if depth == 0 or rng.random() < 0.25:
        return ("n", rng.randint(1, 9))
    return (rng.choice("+-*"), rand_expr(rng, depth - 1), rand_expr(rng, depth - 1))


def infix(t, top=True):
    if t[0] == "n":
        return str(t[1])
    s = f"{infix(t[1], False)} {t[0]} {infix(t[2], False)}"
    return s if top else f"({s})"


def postfix(t):
    return [str(t[1])] if t[0] == "n" else postfix(t[1]) + postfix(t[2]) + [t[0]]


def eval_postfix(toks):
    st = []
    for x in toks:
        if x in "+-*":
            b, a = st.pop(), st.pop()
            st.append(a + b if x == "+" else a - b if x == "-" else a * b)
        else:
            st.append(int(x))
    return st[0]


def shunting(tokens):
    prec = {"+": 1, "-": 1, "*": 2}
    out, st = [], []
    for x in tokens:
        if x.isdigit():
            out.append(x)
        elif x in prec:
            while st and st[-1] in prec and prec[st[-1]] >= prec[x]:
                out.append(st.pop())
            st.append(x)
        elif x == "(":
            st.append(x)
        else:
            while st[-1] != "(":
                out.append(st.pop())
            st.pop()
    return out + st[::-1]


def build_stackapp(rng, kind, _):
    d = rng.choice([1, 2, 2, 3, 3])
    t = rand_expr(rng, d)
    if t[0] == "n":
        return None
    e = infix(t)
    toks = e.replace("(", " ( ").replace(")", " ) ").split()
    pf = postfix(t)
    if kind == "eval":
        a, b = eval_postfix(shunting(toks)), eval(e)  # noqa: S307  our own printed digits and + - * only
        if a != b or abs(a) < 2:
            return None
        n = len(pf)
        wrongs = [(a + 1, "A slip in one operation."), (-a, "The operands of a subtraction were swapped."), (eval(e.replace("*", "+")) if a != eval(e.replace("*", "+")) else a + 2, "Treats * like +."),
                  (eval_postfix([x for x in pf if x not in "+-*"][:1]) + 0 if False else a * 2, "Doubles the result.")]
        return dict(text=f"Evaluate the postfix expression `{' '.join(pf)}` with a stack (each operator pops two operands: the second popped is the left operand). What is the value?",
                    answer=a, parts=parts(2, n // 3, 1 + (d >= 3) + ("-" in pf), 1 + (n >= 7) + (n >= 11)), wrongs=wrongs, by="stack vs Python evaluating the infix",
                    solution="Push numbers; on an operator pop b then a and push a op b. The last value on the stack is the result.")
    a, b = shunting(toks), pf
    if a != b:
        return None
    alts = [" ".join(x) for x in ([x for x in pf if x.isdigit()] + [x for x in pf if not x.isdigit()],
                                   pf[::-1], [pf[-1]] + pf[:-1], pf[:-2] + pf[-1:] + pf[-2:-1]) if x != a]
    wrongs = [(x, "Not the postfix form of this expression.") for x in alts]
    return dict(text=f"Convert the infix expression `{e}` to postfix (* binds tighter than + and -; equal precedence is left to right).", answer=" ".join(a),
                parts=parts(2, len(pf) // 3, 2 + (d >= 3), 1 + (len(pf) >= 7) + (len(pf) >= 11)), wrongs=wrongs, by="shunting-yard vs postorder of the tree", mcq_only=True,
                solution="Scan left to right: output operands, hold operators on a stack and pop those of equal or higher precedence first.")


# ---------------------------------------------------------------- hashing
def probes(table, key, m, mode, h2):
    for i in range(m):
        slot = (key % m + (i if mode == "linear" else i * i if mode == "quadratic" else i * h2)) % m
        if table[slot] is None:
            return slot, i + 1
    return None, m


def build_open(rng, kind, _):
    m = rng.choice([7, 8, 9, 10, 11, 13])
    mode = rng.choice(["linear", "linear", "quadratic", "double"])
    if mode == "quadratic" and m not in (7, 11, 13):
        mode = "linear"
    n = rng.randint(4, min(m - 2, 9))
    keys = rng.sample(range(10, 100), n)
    h2f = lambda k: 1 + k % (m - 1)
    table, taken = [None] * m, set()
    last = None
    for k in keys:
        slot, cnt = None, 0
        for i in range(m):
            s = (k % m + (i if mode == "linear" else i * i if mode == "quadratic" else i * h2f(k))) % m
            cnt = i + 1
            if s not in taken:
                slot = s
                break
        if slot is None:
            return None
        taken.add(slot)
        table[slot] = k
        last = (k, slot, cnt)
    # second way: probe with the helper against a rebuilt table
    t2 = [None] * m
    for k in keys:
        slot, c = probes(t2, k, m, mode, h2f(k))
        if slot is None:
            return None
        t2[slot] = k
        last2 = (k, slot, c)
    if table != t2 or last != last2:
        return None
    rule = {"linear": "h(k) = k mod m, then h(k)+i", "quadratic": "h(k) = k mod m, then h(k)+i²",
            "double": f"h1(k) = k mod {m}, h2(k) = 1 + (k mod {m - 1}), probe h1 + i·h2"}[mode]
    base = f"An open-addressing hash table has {m} slots (0 to {m - 1}). Collisions use {mode} probing ({rule}, all mod {m}). Keys are inserted in this order: {show(keys)}. "
    if kind == "probes":
        c = last[2]
        wrongs = [(c + 1, "One probe too many."), (max(c - 1, 1), "One probe too few."), (1, "Assumes no collision."), (n, "Counts the keys inserted.")]
        return dict(text=base + f"How many probes (slots examined, counting the one finally used) does inserting the last key, {last[0]}, take?", answer=c,
                    parts=parts(2, n // 3, 1 + (mode != "linear") + (c >= 3), 1 + (n >= 5) + (n >= 7) + (mode == "double")), wrongs=wrongs, by="table build vs probe check", solution="Insert in order and follow the probe sequence of each key until a free slot.")
    slot = last[1]
    wrongs = [((slot + 1) % m, "One slot after the right one."), ((slot - 1) % m, "One slot before."), (last[0] % m, "The home slot, ignoring collisions."), ((slot + 2) % m, "Two slots after.")]
    return dict(text=base + f"In which slot does the last key, {last[0]}, end up?", answer=slot, parts=parts(2, n // 3, 1 + (mode != "linear") + (last[2] >= 3), 1 + (n >= 5) + (n >= 7) + (mode == "double")),
                wrongs=wrongs, by="table build vs probe check", solution="Insert the keys in order, resolving each collision by the stated probe rule.")


def build_chain(rng, kind, _):
    m = rng.choice([5, 6, 7, 8, 9, 10])
    n = rng.randint(m, m * 2 + 2)
    keys = rng.sample(range(10, 150), n)
    chains = {i: [] for i in range(m)}
    for k in keys:
        chains[k % m].append(k)
    a = max(len(v) for v in chains.values())
    c = Counter(k % m for k in keys)
    if a != max(c.values()):
        return None
    base = f"A hash table with {m} buckets uses separate chaining and h(k) = k mod {m}. Keys are inserted in this order: {show(keys)}. "
    if kind == "longest":
        wrongs = [(a + 1, "One more than the longest chain."), (max(a - 1, 1), "One less than the longest chain."), (-(-n // m), "The average, rounded up."), (len(set(k % m for k in keys)), "The number of non-empty buckets.")]
        return dict(text=base + "What is the length of the longest chain?", answer=a, parts=parts(2, n // 5, 1 + (a >= 3), 1 + (n >= 10) + (n >= 14) + (m >= 8)), wrongs=wrongs, by="chain lists vs a counter", solution="Group the keys by remainder and count the biggest group.")
    b = rng.randrange(m)
    x = len(chains[b])
    if x == 0:
        return None
    wrongs = [(x + 1, "One too many."), (max(x - 1, 0), "One too few."), (a if a != x else x + 2, "The longest chain, not this bucket's."), (-(-n // m), "The average chain length.")]
    return dict(text=base + f"How many keys end up in bucket {b}?", answer=x, parts=parts(1 + (n >= 10), n // 5, 1, 1 + (n >= 10) + (n >= 14) + (m >= 8)), wrongs=wrongs, by="chain lists vs a counter", solution=f"Count the keys whose remainder mod {m} is {b}.")


# ---------------------------------------------------------------- prim_mst
def prim_weight(n, edges):
    adj = {i: [] for i in range(n)}
    for u, v, w in edges:
        adj[u].append((w, v))
        adj[v].append((w, u))
    seen, h, total = set(), [(0, 0)], 0
    while h and len(seen) < n:
        w, u = heapq.heappop(h)
        if u in seen:
            continue
        seen.add(u)
        total += w
        for e in adj[u]:
            heapq.heappush(h, e)
    return total if len(seen) == n else None


def kruskal_weight(n, edges):
    p = list(range(n))

    def find(x):
        while p[x] != x:
            p[x] = p[p[x]]
            x = p[x]
        return x
    total, used = 0, 0
    for u, v, w in sorted(edges, key=lambda e: e[2]):
        a, b = find(u), find(v)
        if a != b:
            p[a] = b
            total += w
            used += 1
    return total if used == n - 1 else None


def build_prim(rng, kind, _):
    n = rng.choice([4, 5, 5, 6, 6, 7])
    names = "ABCDEFG"[:n]
    ws = rng.sample(range(1, 30), n * 2 + 2)
    edges, i = [], 0
    for v in range(1, n):  # a spanning chain first so the graph is connected
        edges.append((rng.randrange(v), v, ws[i]))
        i += 1
    for _ in range(rng.randint(2, n)):
        u, v = rng.sample(range(n), 2)
        if not any({u, v} == {a, b} for a, b, _ in edges) and i < len(ws):
            edges.append((u, v, ws[i]))
            i += 1
    a, b = prim_weight(n, edges), kruskal_weight(n, edges)
    if a is None or a != b:
        return None
    lst = ", ".join(f"{names[u]}-{names[v]}: {w}" for u, v, w in edges)
    wrongs = [(a + 1, "Off by one."), (sum(w for _, _, w in edges), "The total weight of all edges."), (a + min(w for _, _, w in edges), "A spanning tree with one cheap edge too many."),
              (a + max(w for _, _, w in edges) - min(w for _, _, w in edges), "Swaps the cheapest tree edge for the heaviest edge.")]
    return dict(text=f"A connected undirected graph has the weighted edges {lst}. What is the total weight of a minimum spanning tree (Prim's algorithm from {names[0]})?", answer=a,
                parts=parts(3, len(edges) // 3, 2 + (n >= 6), 1 + (n >= 5) + (len(edges) >= 7) + (n >= 7)), wrongs=wrongs, by="Prim vs Kruskal", solution="Grow the tree from the start vertex, always adding the cheapest edge to a new vertex; add the weights.")


SKILLS = {
    "insertion_sort": (build_insertion, ["shifts"]),
    "selection_sort": (build_selection, ["swaps", "state"]),
    "heap_sort": (build_heap_sort, ["build"]),
    "linear_search": (build_linear, ["total"]),
    "preorder_traversal": (make_traversal("preorder"), ["order", "kth"]),
    "inorder_traversal": (make_traversal("inorder"), ["order", "kth"]),
    "postorder_traversal": (make_traversal("postorder"), ["order", "kth"]),
    "level_order_traversal": (make_traversal("level"), ["order", "kth"]),
    "stack_applications": (build_stackapp, ["eval", "convert"]),
    "open_addressing": (build_open, ["probes", "slot"]),
    "separate_chaining": (build_chain, ["longest", "bucket"]),
    "prim_mst": (build_prim, ["weight"]),
}

HINTS = {
    ("insertion_sort", "shifts"): ("Each shift fixes exactly one pair that is out of order.", "Instead of tracing every pass, count the pairs (i, j) with i before j and a[i] larger than a[j]. That total equals the number of shifts."),
    ("selection_sort", "swaps"): ("Run the passes, and count a swap only when the minimum is not already at the front.", "On each pass find the smallest of the unsorted part. If it already sits at the first unsorted position, nothing moves; otherwise it swaps in. Add up the passes that swapped."),
    ("selection_sort", "state"): ("After each pass the front of the array is final and sorted.", "Do the passes one at a time: find the minimum of the unsorted part and swap it with the first unsorted element. Stop after the number of passes asked and write the whole array."),
    ("heap_sort", "build"): ("Start at the last parent and sift each node down, moving toward the root.", "The last parent sits at index n/2 − 1 (counting from 0). Sift it down by swapping with its larger child while that child is bigger, then do the same for the parent before it, up to the root."),
    ("linear_search", "total"): ("A key found at position i costs i comparisons when positions start at 1; a missing key costs the whole list.", "Find each key's place in the list and count comparisons up to and including the match. A key not in the list is compared with every element. Add the costs."),
    ("preorder_traversal", "order"): ("Build the search tree first: each key goes left if smaller, right if larger.", "Insert the keys in the given order. Then visit the root, then the whole left subtree, then the whole right subtree, applying the same rule at every node."),
    ("preorder_traversal", "kth"): ("Write the full preorder sequence, then pick the position.", "Build the tree by inserting in order, list the nodes root, left, right at every level, and read the entry at the requested place."),
    ("inorder_traversal", "order"): ("An inorder walk of a search tree visits the keys in a special order.", "Build the tree by inserting the keys. Visit the left subtree, then the node, then the right subtree at every node. Think about what that gives for a search tree."),
    ("inorder_traversal", "kth"): ("Write the full inorder sequence, then pick the position.", "Build the tree by inserting the keys in order. Visit left, node, right at every node, and read the entry at the requested place."),
    ("postorder_traversal", "order"): ("In postorder every node comes after both of its subtrees, so the root is last.", "Build the tree by inserting the keys. At each node visit the left subtree, then the right subtree, then the node itself."),
    ("postorder_traversal", "kth"): ("Write the full postorder sequence, then pick the position.", "Build the tree by inserting the keys. List left, right, node at every node, and read the entry at the requested place."),
    ("level_order_traversal", "order"): ("Visit the tree one depth at a time, left to right.", "Build the tree by inserting the keys. List the root, then its children, then their children, and so on, using a queue if it helps."),
    ("level_order_traversal", "kth"): ("Write the full level order, then pick the position.", "Build the tree by inserting the keys. Read it row by row, left to right, and take the entry at the requested place."),
    ("stack_applications", "eval"): ("Push numbers; when an operator comes, pop two values and push the result.", "Read the tokens left to right. On an operator pop the top two values: the first popped is the right operand. Push the result back. The last value left is the answer."),
    ("stack_applications", "convert"): ("Operands go straight to the output; operators wait on a stack until something of lower precedence arrives.", "Scan left to right. Output numbers at once. Before pushing an operator, pop and output any operator on top of the stack with equal or higher precedence. Empty the stack at the end."),
    ("open_addressing", "probes"): ("Insert the keys one by one; only the last insertion's probes count.", "Place each key at its home slot if free, otherwise follow the probe sequence of that key until a free slot appears. Count the slots looked at for the last key, including the free one."),
    ("open_addressing", "slot"): ("Insert the keys one by one, resolving each collision with the stated rule.", "Start each key at its home slot, and if it is taken follow the probe sequence until a free slot appears. The answer is where the last key lands."),
    ("separate_chaining", "longest"): ("Each key joins the chain of its remainder; count how many land in each bucket.", "Compute k mod the number of buckets for every key and tally them by bucket. The longest chain is the biggest tally."),
    ("separate_chaining", "bucket"): ("Only the keys with that remainder end up in the bucket.", "Compute each key's remainder after division by the number of buckets and count those equal to the bucket number."),
    ("prim_mst", "weight"): ("Grow the tree from the start vertex, always taking the cheapest edge that reaches a new vertex.", "Keep the set of vertices already in the tree. At each step choose the lightest edge leaving that set, add its endpoint and its weight, and stop when every vertex is in."),
}


def build(seed=0):
    return run_family(FAMILY, SKILLS, seed, HINTS, quota=2)


def generate(seed=0):
    return [item for item, _ in build(seed)]


if __name__ == "__main__":
    from bank.common import write_items
    write_items(FAMILY, generate())
