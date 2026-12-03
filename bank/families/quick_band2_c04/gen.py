"""Three medium-band computed checks for each T193 software gap in chunk 04."""
import base64
import hashlib
import hmac
import functools
import json
import posixpath
from collections import Counter
from fractions import Fraction
from random import Random

from bank.common import PARTS, write_items

FAMILY = "quick_band2_c04"
PARTS_MEDIUM = dict(zip(PARTS, (2, 2, 2, 3), strict=True))
PARTS_BY_SKILL = {"disjoint_set_union": dict(zip(PARTS, (2, 2, 2, 2), strict=True))}


def item(skill, n, prompt, answer, independent, method, work, nudge, step):
    parts = PARTS_BY_SKILL.get(skill, PARTS_MEDIUM).copy()
    if answer != independent:
        raise ValueError(f"independent receipt differs for {skill} {n}: {answer} vs {independent}")
    return {"id": f"g_{FAMILY}_{skill}_{n:02d}", "family": FAMILY,
            "question_text": prompt, "source_kind": "generated", "needs_figure": False,
            "format": "numeric", "answer": str(answer), "answer_value": float(answer),
            "tolerance": 0, "checked_by": method,
            "key_receipt": {"method": f"independent: {method}", "value": str(independent)},
            "solution": f"{work} The result is {answer}.",
            "hint": {"nudge": nudge, "step": step},
            "tests": [{"skill": skill, "w": 1.0}],
            "difficulty_parts": parts, "difficulty_raw": sum(parts.values())}


# ---------------------------------------------------------------- disjoint-set union
def dsu_items():
    out = []

    def edges_for(rng, n, m):
        return [tuple(rng.sample(range(n), 2)) for _ in range(m)]

    # 1: depth of a node after union by size without compression
    rng = Random("dsu1")
    while True:
        n = 12
        ops = edges_for(rng, n, 9)
        parent, size = list(range(n)), [1] * n

        def find(x):
            while parent[x] != x:
                x = parent[x]
            return x

        for a, b in ops:
            ra, rb = find(a), find(b)
            if ra == rb:
                continue
            if size[ra] < size[rb]:
                ra, rb = rb, ra
            parent[rb] = ra  # larger (or first on a tie) stays root
            size[ra] += size[rb]
        depths = []
        for x in range(n):
            d, y = 0, x
            while parent[y] != y:
                y, d = parent[y], d + 1
            depths.append(d)
        if max(depths) >= 2:
            break
    target = depths.index(max(depths))
    key = max(depths)
    # independent: explicit sets; every member of a set that is attached under another gets deeper by one
    sets = {i: {i} for i in range(n)}
    root_of = {i: i for i in range(n)}
    depth = Counter()
    for a, b in ops:
        ra, rb = root_of[a], root_of[b]
        if ra == rb:
            continue
        if len(sets[ra]) < len(sets[rb]):
            ra, rb = rb, ra
        for m in sets[rb]:
            depth[m] += 1
            root_of[m] = ra
        sets[ra] |= sets.pop(rb)
    chk = max(depth[i] for i in range(n))
    out.append(item("disjoint_set_union", 1,
        f"A disjoint-set forest over elements 0 to {n - 1} starts with every element alone. Union(a, b) finds both roots; if they differ, the root of the smaller tree (by element count) is attached under the other root, and when the sizes are equal the root of a's tree stays the root. There is no path compression. Operations in order: {ops}. What is the greatest depth of any element (the root has depth 0)?",
        key, chk, "parent-pointer walk versus tracking merged member sets",
        f"Following parent pointers after all unions, the deepest element ({target}) sits {key} edges below its root.",
        "Always attach the smaller tree under the larger one's root.",
        "After all unions, count the parent steps from each element to its root."))
    # 2: number of components
    rng = Random("dsu2")
    n = 16
    ops = edges_for(rng, n, 11)
    parent = list(range(n))

    def find2(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for a, b in ops:
        parent[find2(a)] = find2(b)
    key = len({find2(i) for i in range(n)})
    adj = {i: set() for i in range(n)}
    for a, b in ops:
        adj[a].add(b)
        adj[b].add(a)
    seen, chk = set(), 0
    for s in range(n):
        if s in seen:
            continue
        chk += 1
        stack = [s]
        while stack:
            u = stack.pop()
            if u in seen:
                continue
            seen.add(u)
            stack.extend(adj[u] - seen)
    out.append(item("disjoint_set_union", 2,
        f"{n} elements numbered 0 to {n - 1} start in separate sets. The unions applied are {ops}. How many sets remain?",
        key, chk, "union-find roots versus depth-first component search",
        "Each union that joins two different sets reduces the set count by one.",
        "Merging two elements already in the same set changes nothing.",
        "Track which sets merge, or count the connected components of the edges."))
    # 3: first edge that closes a cycle
    rng = Random("dsu3")
    while True:
        n = 10
        ops = edges_for(rng, n, 9)
        parent = list(range(n))
        first = None
        for i, (a, b) in enumerate(ops, 1):
            ra, rb = find2(a), find2(b)
            if ra == rb:
                first = i
                break
            parent[ra] = rb
        if first and first > 3:
            break
    key = first
    adj = {i: set() for i in range(n)}
    chk = None
    for i, (a, b) in enumerate(ops, 1):
        stack, seen = [a], set()
        while stack:
            u = stack.pop()
            if u in seen:
                continue
            seen.add(u)
            stack.extend(adj[u])
        if b in seen:
            chk = i
            break
        adj[a].add(b)
        adj[b].add(a)
    out.append(item("disjoint_set_union", 3,
        f"Edges are added to a graph on {n} vertices in this order (numbered from 1): {ops}. Using find on both endpoints before each union, the first edge whose endpoints already share a root closes a cycle. What is the 1-based position of that edge?",
        key, chk, "union-find root comparison versus reachability search before each insertion",
        "An edge closes a cycle exactly when its endpoints are already connected by earlier edges.",
        "Before adding each edge, check whether its two ends already have the same root.",
        "Process the edges in order and stop at the first one that fails the check."))
    return out


# ---------------------------------------------------------------- factory
def factory_items():
    out = []
    # 1: constructor calls with caching and aliases
    rng = Random("fac1")
    canon = ["pdf", "html", "csv", "json", "xml"]
    alias = {"PDF": "pdf", "htm": "html", "text/csv": "csv", "JSON": "json"}
    reqs = [rng.choice(list(alias) + canon + ["zip", "yaml"]) for _ in range(16)]
    default = "plain"
    cache, calls = {}, 0
    for r in reqs:
        k = alias.get(r, r)
        k = k if k in canon else default
        if k not in cache:
            cache[k] = object()
            calls += 1
    key = calls
    keys = {alias.get(r, r) if alias.get(r, r) in canon else default for r in reqs}
    chk = len(keys)
    out.append(item("factory_pattern", 1,
        f"A document factory knows the canonical types {canon} and the aliases {alias} (each alias maps to its canonical type). Any other name returns the default 'plain' type. The factory caches one instance per canonical type (including 'plain') and constructs a type only the first time it is requested. Requests in order: {reqs}. How many constructor calls occur?",
        key, chk, "stateful cache simulation versus set of resolved types",
        "Each request resolves to a canonical type or the default; each distinct resolved type is built exactly once.",
        "Resolve aliases and unknown names before looking in the cache.",
        "Count the distinct resolved types."))
    # 2: comparisons saved by registry
    rng = Random("fac2")
    order = ["circle", "square", "triangle", "hexagon", "star", "arrow"]
    reqs = [rng.choice(order + ["blob"]) for _ in range(20)]
    chain = 0
    for r in reqs:
        for i, name in enumerate(order, 1):
            chain += 1
            if name == r:
                break
    registry = len(reqs)
    key = chain - registry
    pos = {n: i for i, n in enumerate(order, 1)}
    chk = sum(pos.get(r, len(order)) for r in reqs) - len(reqs)
    out.append(item("factory_pattern", 2,
        f"A factory written as an if/else chain tests names in the order {order} and stops at the first match; an unknown name is tested against all six. A dictionary-based registry needs exactly one lookup per request. For the requests {reqs}, how many more name comparisons does the chain make than the registry makes lookups (comparison count minus lookup count)?",
        key, chk, "per-request chain walk versus positional lookup table",
        "The chain costs the position of the requested name (6 for an unknown name); the registry costs one per request.",
        "A request for the k-th listed name costs k comparisons in the chain.",
        "Add chain costs over all requests and subtract the number of requests."))
    # 3: abstract factory product count
    rng = Random("fac3")
    families = {"dark": ["button", "menu", "dialog"], "light": ["button", "menu", "dialog", "tooltip"], "contrast": ["button", "dialog"]}
    reqs = [(rng.choice(list(families)), rng.choice(["button", "menu", "dialog", "tooltip"])) for _ in range(14)]
    made = [(f, p) for f, p in reqs if p in families[f]]
    key = len(set(made))
    chk = sum(1 for f in families for p in families[f] if (f, p) in set(reqs))
    out.append(item("factory_pattern", 3,
        f"An abstract GUI factory has families with products: {families}. A request (family, product) fails if that family has no such product. Each successful request returns a cached product object per (family, product) pair. For the requests {reqs}, how many distinct product objects exist at the end?",
        key, chk, "set of successful pairs versus scanning every offered pair for a request",
        "Only offered (family, product) pairs succeed; repeated requests reuse the cached object.",
        "Discard requests for products a family does not offer.",
        "Count the distinct successful pairs."))
    return out


# ---------------------------------------------------------------- Kafka
def kafka_items():
    out = []
    # 1: busiest partition
    rng = Random("kafka1")
    P = 6
    keys = [rng.choice(["user", "order", "cart", "pay", "ship", "ping", "auth", "mail", "log", "tag"]) + str(rng.randint(1, 4)) for _ in range(30)]
    h = lambda k: sum(ord(c) for c in k) % P
    cnt = Counter(h(k) for k in keys)
    key = max(cnt.values())
    buckets = [[] for _ in range(P)]
    for k in keys:
        buckets[sum(map(ord, k)) % P].append(k)
    chk = max(len(b) for b in buckets)
    out.append(item("kafka", 1,
        f"A topic has {P} partitions. The producer picks a partition as (sum of the character codes of the message key) mod {P}. Thirty messages have the keys {keys}. How many messages land in the busiest partition?",
        key, chk, "counter of hashed partitions versus explicit per-partition lists",
        "Messages with the same key always reach the same partition; counting per partition gives the maximum.",
        "Compute the key hash for each message, then group by partition.",
        "Count messages per partition and take the largest."))
    # 2: range assignor lag
    rng = Random("kafka2")
    P, C = rng.choice((11, 13, 17)), rng.choice((3, 4, 5))
    end = [rng.randint(100, 500) for _ in range(P)]
    committed = [e - rng.randint(0, 60) for e in end]
    j = rng.randrange(C)
    base, extra = divmod(P, C)
    start = j * base + min(j, extra)
    count = base + (1 if j < extra else 0)
    key = sum(end[p] - committed[p] for p in range(start, start + count))
    mine = [p for p in range(P) if (p - (j * base + min(j, extra))) >= 0 and p < (j + 1) * base + min(j + 1, extra)]
    chk = sum(end[p] - committed[p] for p in mine)
    out.append(item("kafka", 2,
        f"A topic has {P} partitions numbered 0 to {P - 1}; a consumer group has {C} members numbered 0 to {C - 1}. The range assignor gives each member consecutive partitions: the first {P % C} members get {P // C + 1} partitions each and the rest get {P // C}. Log-end offsets per partition are {end} and committed offsets are {committed}. What is the total consumer lag (end offset minus committed offset) of member {j}?",
        key, chk, "start-and-count arithmetic versus filtering partitions by range bounds",
        f"Member {j} owns {count} consecutive partitions starting at {start}; summing end minus committed over them gives {key}.",
        "Work out which consecutive partitions belong to the member before looking at offsets.",
        "Lag is the log-end offset minus the committed offset, summed over the member's partitions."))
    # 3: writable partitions under min.insync.replicas
    rng = Random("kafka3")
    brokers = 6
    parts = [rng.sample(range(brokers), 3) for _ in range(10)]
    down = set(rng.sample(range(brokers), 2))
    min_isr = 2
    key = sum(1 for p in parts if len(set(p) - down) >= min_isr)
    chk = sum(1 for p in parts if sum(b not in down for b in p) >= min_isr)
    out.append(item("kafka", 3,
        f"Ten partitions each have three replicas on brokers 0 to {brokers - 1}: {parts}. Brokers {sorted(down)} are down. A producer with acks=all can write to a partition only if at least {min_isr} of its replicas are alive (min.insync.replicas = {min_isr}). How many partitions accept writes?",
        key, chk, "set difference versus per-replica liveness count",
        "A partition is writable when at least two of its three replicas run on live brokers.",
        "Remove the down brokers from each replica list.",
        "Count partitions that keep at least two replicas."))
    return out


# ---------------------------------------------------------------- observer
def observer_items():
    out = []
    names = ["A", "B", "C", "D"]

    def sim(ops):
        subs, delivered = {}, 0
        for op in ops:
            if op[0] == "sub":
                subs[op[1]] = op[2]
            elif op[0] == "unsub":
                subs.pop(op[1], None)
            else:
                for nme in list(subs):
                    delivered += 1
                    if subs[nme] == "once":
                        del subs[nme]
        return delivered

    for n in (1, 2, 3):
        rng = Random(f"obs{n}")
        while True:
            ops = []
            for _ in range(14):
                r = rng.random()
                if r < 0.3:
                    ops.append(("sub", rng.choice(names), rng.choice(["always", "once"])))
                elif r < 0.45:
                    ops.append(("unsub", rng.choice(names)))
                else:
                    ops.append(("notify",))
            if sum(o[0] == "notify" for o in ops) >= 4:
                break
        key = sim(ops)
        # independent: per-event accounting of who is subscribed, as a set rebuilt from the operation history
        active = {}
        chk = 0
        for i, op in enumerate(ops):
            if op[0] == "sub":
                active[op[1]] = op[2]
            elif op[0] == "unsub":
                active.pop(op[1], None)
            else:
                receivers = [k for k in active]
                chk += len(receivers)
                for k in receivers:
                    if active[k] == "once":
                        active.pop(k)
        text = "; ".join(" ".join(o) for o in ops)
        out.append(item("observer_pattern", n,
            f"A subject keeps a registry of observers by name. 'sub X always' registers or replaces X so it receives every notification; 'sub X once' registers or replaces X so it is removed right after receiving one notification; 'unsub X' removes X if present; 'notify' sends one update to every currently registered observer. Operations in order: {text}. How many update calls are delivered in total?",
            key, chk, "mutating registry with removal during notify versus replay of an active map",
            "Each notify delivers to the registered observers at that moment, and once-only observers disappear after receiving it.",
            "Track the registry through each operation; replacing an observer overwrites its mode.",
            "Add the size of the registry at every notify."))
    return out


# ---------------------------------------------------------------- singleton
@functools.cache
def interleavings(lengths):
    """All distinct merges of per-thread step sequences, as tuples of thread numbers."""
    if not any(lengths):
        return [()]
    out = []
    for t, left in enumerate(lengths):
        if left:
            rest = lengths[:t] + (left - 1,) + lengths[t + 1:]
            out.extend((t, *tail) for tail in interleavings(rest))
    return out


def singleton_items():
    out = []

    def run_naive(order, threads):
        pc = [0] * threads
        seen = [None] * threads
        shared = None
        created = 0
        for t in order:
            step = pc[t]
            if step == 0:
                seen[t] = shared
            elif step == 1 and seen[t] is None:
                created += 1
                seen[t] = ("obj", created)
            elif step == 2 and seen[t] is not None and shared is None:
                shared = seen[t]
            pc[t] += 1
        return created

    # 1 and 2: unsynchronised lazy init, threads x 3 steps (read, construct-if-null, publish)
    for n, threads, thr in ((1, 2, 2), (2, 3, 3)):
        orders = interleavings((3,) * threads)
        key = sum(1 for o in orders if run_naive(o, threads) >= thr)
        # independent: depth-first search over schedules, counting leaves instead of ranking permutations
        def dfs(pc, shared, seen, created):
            if all(p == 3 for p in pc):
                return int(created >= thr)
            total = 0
            for t in range(threads):
                if pc[t] == 3:
                    continue
                p2, s2, sh2, c2 = list(pc), list(seen), shared, created
                if pc[t] == 0:
                    s2[t] = sh2
                elif pc[t] == 1 and s2[t] is None:
                    c2 += 1
                    s2[t] = c2
                elif pc[t] == 2 and s2[t] is not None and sh2 is None:
                    sh2 = s2[t]
                p2[t] += 1
                total += dfs(p2, sh2, s2, c2)
            return total

        chk = dfs([0] * threads, None, [None] * threads, 0)
        out.append(item("singleton_pattern", n,
            f"A lazy singleton is not synchronised. Each of {threads} threads runs three atomic steps in order: (1) read the shared instance into a local variable; (2) if the local variable is null, construct a new object into it; (3) if the local variable is non-null and the shared instance is still null, store the local one as the shared instance. Steps of different threads interleave in every possible way. In how many interleavings are at least {thr} objects constructed?",
            key, chk, "step-by-step schedule execution versus recursive depth-first search over schedules",
            f"There are {len(orders)} interleavings; a thread constructs only if it read before any publish of an earlier-built object.",
            "A thread constructs only when its first step sees no instance.",
            "Enumerate schedules and count constructors in each."))
    # 3: lock-protected double-checked creation, valid schedules
    steps = ["read1", "lock", "read2", "build", "store", "unlock"]
    orders = interleavings((6, 6))

    def valid_dfs(order):
        pc, holder = [0, 0], None
        for t in order:
            s = steps[pc[t]]
            if s == "lock":
                if holder is not None:
                    return False
                holder = t
            elif s == "unlock":
                holder = None
            pc[t] += 1
        return True

    key = sum(1 for o in orders if valid_dfs(o))
    chk = 0
    for o in orders:
        idx = {0: [], 1: []}
        for i, t in enumerate(o):
            idx[t].append(i)
        a = (idx[0][1], idx[0][5])
        b = (idx[1][1], idx[1][5])
        chk += (a[1] < b[0]) or (b[1] < a[0])
    out.append(item("singleton_pattern", 3,
        "Double-checked locking runs these six atomic steps per thread: read1, lock, read2, build, store, unlock. Two threads run them in order and the lock allows only one holder at a time, so a thread cannot execute its lock step while the other holds the lock. The total number of interleavings of the 12 steps is 924. How many interleavings are possible in which neither thread ever tries to lock while the other holds the lock?",
        key, chk, "lock-state schedule check versus disjoint critical-section intervals",
        "The critical section runs from a thread's lock step to its unlock step; the schedule is allowed only if the two critical sections do not overlap.",
        "Two critical sections overlap when one thread locks before the other unlocks and vice versa.",
        "Count interleavings where one thread's unlock comes before the other thread's lock."))
    return out



# ---------------------------------------------------------------- unix filesystem
def unix_items():
    out = []
    # 1: umask result
    rng = Random("unix1")
    while True:
        umask = "".join(rng.choice("0123567") for _ in range(3))
        base = rng.choice((0o666, 0o777))
        res = base & ~int(umask, 8) & 0o777
        if base != res:
            break
    key = int(format(res, "03o"))
    chk = int("".join(str(int(b) & ~int(u) & 7) for b, u in zip(format(base, "03o"), umask)))
    out.append(item("unix_filesystem_basics", 1,
        f"A process with umask {umask} creates a new {'file with requested mode 666' if base == 0o666 else 'directory with requested mode 777'}. What permission mode results? Give the three octal digits as one number.",
        key, chk, "bitwise and-not versus digit-wise masking",
        f"The kernel clears the bits set in the umask from the requested mode, giving {key}.",
        "A umask removes permissions; it never adds them.",
        "Clear, digit by digit, every bit that is set in the umask."))
    # 2: count readable and writable accesses
    rng = Random("unix2")
    users = {"ann": ["dev"], "bob": ["ops"], "cy": ["dev", "ops"], "dee": []}
    files = []
    for i in range(6):
        files.append((f"f{i}", rng.choice(list(users)), rng.choice(["dev", "ops", "stf"]), rng.choice(["640", "664", "600", "620", "646", "444"])))
    mode_bits = lambda mode, who: int(mode[who])
    key = 0
    for u, groups in users.items():
        for _, owner, grp, mode in files:
            who = 0 if u == owner else (1 if grp in groups else 2)
            key += bool(mode_bits(mode, who) & 2)
    chk = 0
    for u, groups in users.items():
        for _, owner, grp, mode in files:
            rwx = "".join("rwx"[i] if int(d) & (4 >> i) else "-" for d in mode for i in range(3))
            part = rwx[:3] if u == owner else (rwx[3:6] if grp in groups else rwx[6:])
            chk += "w" in part
    out.append(item("unix_filesystem_basics", 2,
        f"Group memberships: {users}. Files as (name, owner, group, mode): {files}. The first matching class applies: owner bits if the user is the owner, otherwise group bits if the user belongs to the file's group, otherwise other bits. For how many (user, file) pairs is write permission granted?",
        key, chk, "bit test on octal digits versus scanning rwx strings",
        "For each pair, choose the owner, group or other digit and test whether its write bit (value 2) is set.",
        "Only one class applies per pair: owner first, then group, then other.",
        "Count the pairs whose selected digit has the write bit."))
    # 3: path depth after cd sequence
    rng = Random("unix3")
    dirs = ["a", "bin", "etc", "usr", "tmp", "lib"]
    steps = [rng.choice(dirs + ["..", "..", "."]) for _ in range(12)]
    cwd = ["home", "u"]
    for s in steps:
        if s == "..":
            if cwd:
                cwd.pop()
        elif s != ".":
            cwd.append(s)
    key = len(cwd)
    chk = len([p for p in posixpath.normpath("/home/u/" + "/".join(steps)).split("/") if p])
    out.append(item("unix_filesystem_basics", 3,
        f"The working directory is /home/u. The commands cd {', cd '.join(steps)} are run in order, each one relative to the current directory ('..' goes to the parent, '.' stays; none of the names are symbolic links, and '..' at the root stays at the root). How many components does the final absolute path have? (/ alone has 0.)",
        key, chk, "stack of path components versus normalising the joined path",
        "Each named step pushes a component, '..' pops one if possible, and '.' does nothing.",
        "Treat the path as a stack of directory names.",
        "Apply the 12 steps in order and count what remains on the stack."))
    return out


# ---------------------------------------------------------------- REST
def rest_items():
    out = []
    # 1: token bucket 429 count
    rng = Random("rest1")
    cap, rate = rng.choice((3, 4, 5)), rng.choice((1, 2))
    times = sorted(rng.randint(0, 20) for _ in range(18))
    tokens, last, rejected = Fraction(cap), 0, 0
    for t in times:
        tokens = min(Fraction(cap), tokens + (t - last) * rate)
        last = t
        if tokens >= 1:
            tokens -= 1
        else:
            rejected += 1
    key = rejected
    # independent: tick-by-tick simulation with integer seconds
    tok, rej, ti = cap, 0, 0
    pending = Counter(times)
    for sec in range(0, max(times) + 1):
        if sec > 0:
            tok = min(cap, tok + rate)
        for _ in range(pending.get(sec, 0)):
            if tok >= 1:
                tok -= 1
            else:
                rej += 1
    chk = rej
    out.append(item("x_apis_rest", 1,
        f"An API allows bursts using a token bucket: the bucket starts full with {cap} tokens, gains {rate} token(s) at the start of each whole second (never above {cap}), and every request consumes one token or is rejected with HTTP 429. Requests arrive at these whole-second timestamps (several may share a second): {times}. How many requests receive 429?",
        key, chk, "elapsed-time refill versus second-by-second simulation",
        "Tokens refill between requests up to the capacity; a request finding fewer than one token gets a 429.",
        "Refill at the start of each second before serving that second's requests.",
        "Walk through the requests in time order, tracking the token count."))
    # 2: resources created with retries
    rng = Random("rest2")
    reqs = []
    for _ in range(12):
        kind = rng.choice(["POST", "POST-KEY", "PUT"])
        ident = rng.randint(1, 4)
        reqs.append((kind, ident))
    store, seen_keys, created = {}, set(), 0
    for kind, ident in reqs:
        if kind == "POST":
            created += 1
            store[("p", created)] = True
        elif kind == "POST-KEY":
            if ident not in seen_keys:
                seen_keys.add(ident)
                created += 1
                store[("k", ident)] = True
        else:
            store[("put", ident)] = True
    key = len(store)
    n_post = sum(k == "POST" for k, _ in reqs)
    n_key = len({i for k, i in reqs if k == "POST-KEY"})
    n_put = len({i for k, i in reqs if k == "PUT"})
    chk = n_post + n_key + n_put
    out.append(item("x_apis_rest", 2,
        f"A client sends these requests (method, identifier) in order, some of them retries: {reqs}. 'POST' creates a new resource every time. 'POST-KEY' is a POST sent with an Idempotency-Key equal to the identifier: the first one creates a resource and later ones with the same key create nothing. 'PUT' on /items/identifier creates that item or replaces it. Different kinds never overlap resources. How many resources exist at the end?",
        key, chk, "stateful server simulation versus counting distinct creators",
        "Plain POSTs each create one resource; keyed POSTs and PUTs create one per distinct identifier.",
        "Retries are harmless only for requests that are idempotent or carry an idempotency key.",
        "Count plain POSTs, distinct keys and distinct PUT identifiers."))
    # 3: conditional GET 200 count
    rng = Random("rest3")
    versions, v = [], 1
    for _ in range(14):
        v += rng.choice((0, 0, 1))
        versions.append(v)
    key, etag = 0, None
    for ver in versions:
        if ver != etag:
            key += 1
            etag = ver
    chk = 1 + sum(1 for a, b in zip(versions, versions[1:]) if a != b)
    out.append(item("x_apis_rest", 3,
        f"A resource's ETag changes only when its version number changes. A client calls GET once at each of 14 moments, sending If-None-Match with the ETag of the last response it received (none on the first call). The server's version at those moments is {versions}. The server answers 304 when the ETag matches and 200 otherwise. How many 200 responses does the client receive?",
        key, chk, "stateful client ETag simulation versus counting version changes",
        "The first call is always a 200, and each later call is a 200 only when the version changed since the previous call.",
        "A matching ETag gives 304 with no body.",
        "Count the first call plus every change of version between consecutive calls."))
    return out


# ---------------------------------------------------------------- JWT
def b64(data):
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def unb64(s):
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


def hmac_manual(key, msg):
    block = 64
    if len(key) > block:
        key = hashlib.sha256(key).digest()
    key = key.ljust(block, b"\x00")
    ipad = bytes(k ^ 0x36 for k in key)
    opad = bytes(k ^ 0x5C for k in key)
    return hashlib.sha256(opad + hashlib.sha256(ipad + msg).digest()).digest()


def jwt_items():
    out = []
    # 1: valid tokens by time claims with leeway
    rng = Random("jwt1")
    now, leeway = 1000, rng.choice((10, 30))
    while True:
        toks = [(rng.randint(850, 1100), rng.randint(900, 1200)) for _ in range(9)]  # (nbf, exp)
        if all(abs(now - nbf) != leeway and abs(exp - now) != leeway for nbf, exp in toks):
            break
    key = sum(1 for nbf, exp in toks if nbf <= now + leeway and now - leeway < exp)
    chk = sum(1 for nbf, exp in toks if (now - exp) < leeway and (nbf - now) <= leeway)
    out.append(item("x_auth_jwt", 1,
        f"A server checks JWT time claims at now = {now} (seconds) with {leeway} seconds of clock-skew leeway: a token is accepted if nbf <= now + leeway and exp > now - leeway. Tokens as (nbf, exp): {toks}. How many tokens are accepted?",
        key, chk, "direct inequality test versus age-based test",
        "A token must not be too early (nbf) and must not have expired by more than the leeway (exp).",
        "Apply both inequalities to each token and keep those that pass both.",
        "Count tokens satisfying the two conditions."))
    # 2: total lifetime from encoded payloads
    rng = Random("jwt2")
    claims = [{"sub": f"u{i}", "iat": 1_700_000_000 + rng.randint(0, 5000), "exp": 0} for i in range(5)]
    for c in claims:
        c["exp"] = c["iat"] + rng.choice((300, 900, 3600, 7200))
    toks = [b64(b'{"alg":"HS256","typ":"JWT"}') + "." + b64(json.dumps(c, separators=(",", ":")).encode()) + ".sig" for c in claims]
    key = sum(json.loads(unb64(t.split(".")[1]))["exp"] - json.loads(unb64(t.split(".")[1]))["iat"] for t in toks)
    chk = sum(c["exp"] - c["iat"] for c in claims)
    out.append(item("x_auth_jwt", 2,
        f"Five JWTs have these header.payload.signature strings (signatures are irrelevant here): {toks}. Each payload is base64url-encoded JSON containing iat and exp in seconds. What is the sum of the five token lifetimes (exp minus iat)?",
        key, chk, "decoding the payloads versus reading the claims they were built from",
        "Decode each middle segment from base64url to JSON and subtract iat from exp.",
        "The payload is the second dot-separated segment.",
        "Decode all five payloads and add up exp minus iat."))
    # 3: HS256 signature verification
    rng = Random("jwt3")
    secret = b"funda-test-secret"
    header = b64(b'{"alg":"HS256","typ":"JWT"}')
    toks, truth = [], 0
    for i in range(6):
        payload = b64(json.dumps({"sub": f"u{i}", "n": rng.randint(1, 99)}, separators=(",", ":")).encode())
        sig = hmac.new(secret, f"{header}.{payload}".encode(), hashlib.sha256).digest()
        if rng.random() < 0.5:
            tampered = payload[:-1] + ("A" if payload[-1] != "A" else "B")
            toks.append(f"{header}.{tampered}.{b64(sig)}")
        else:
            toks.append(f"{header}.{payload}.{b64(sig)}")
    key = sum(1 for t in toks if hmac.compare_digest(
        hmac.new(secret, t.rsplit(".", 1)[0].encode(), hashlib.sha256).digest(), unb64(t.rsplit(".", 1)[1])))
    chk = sum(1 for t in toks if hmac_manual(secret, t.rsplit(".", 1)[0].encode()) == unb64(t.rsplit(".", 1)[1]))
    out.append(item("x_auth_jwt", 3,
        f"The shared HS256 secret is the ASCII string funda-test-secret. A token is valid if its signature segment equals the base64url (no padding) of HMAC-SHA256 over the text 'header.payload' with that secret. Tokens: {toks}. How many are valid?",
        key, chk, "standard library HMAC versus RFC 2104 construction by hand",
        "Recompute HMAC-SHA256 over the first two segments and compare with the third segment.",
        "A tampered payload changes the MAC, so its stored signature no longer matches.",
        "Recompute each signature from header.payload and count the matches."))
    return out


def generate(seed=0):
    if seed != 0:
        raise ValueError("quick_band2_c04 is deterministic and accepts seed=0 only")
    return (dsu_items() + factory_items() + kafka_items() + observer_items() + singleton_items()
            + unix_items() + rest_items() + jwt_items())


if __name__ == "__main__":
    print(write_items(FAMILY, generate(seed=0)))
