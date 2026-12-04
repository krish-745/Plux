"""Three medium-band computed checks for each T193 software gap in chunk 05."""
import heapq
import itertools
import math
from collections import OrderedDict
from fractions import Fraction
from random import Random

from bank.common import PARTS, write_items

FAMILY = "quick_band2_c05"
PARTS_MEDIUM = dict(zip(PARTS, (2, 2, 2, 3), strict=True))
PARTS_BY_SKILL = {}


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


# ---------------------------------------------------------------- RBAC
def rbac_items():
    out = []
    perms_all = ["read", "write", "delete", "audit", "export", "admin", "invite"]
    roles = ["viewer", "editor", "manager", "auditor", "owner"]
    # 1: effective permissions through role inheritance
    rng = Random("rbac1")
    while True:
        grant = {r: set(rng.sample(perms_all, rng.randint(1, 3))) for r in roles}
        parents = {r: [p for p in roles[:i] if rng.random() < 0.4] for i, r in enumerate(roles)}  # inherits from earlier roles
        user = rng.sample(roles[2:], 1)[0]
        seen, stack = set(), [user]
        while stack:
            r = stack.pop()
            if r in seen:
                continue
            seen.add(r)
            stack.extend(parents[r])
        eff = set().union(*(grant[r] for r in seen))
        if len(seen) >= 2 and len(eff) >= 3:
            break
    key = len(eff)
    # independent: fixed-point iteration on permission sets
    perm = {r: set(grant[r]) for r in roles}
    changed = True
    while changed:
        changed = False
        for r in roles:
            for p in parents[r]:
                if not perm[p] <= perm[r]:
                    perm[r] |= perm[p]
                    changed = True
    chk = len(perm[user])
    out.append(item("x_auth_security_rbac", 1,
        f"In a role hierarchy each role has its own permissions: {{{', '.join(f'{r}: {sorted(grant[r])}' for r in roles)}}}. A role also inherits everything its parents have (transitively): {parents}. A user holds only the role '{user}'. How many distinct permissions does the user have?",
        key, chk, "graph walk over parents versus fixed-point propagation of permission sets",
        f"The role reaches {len(seen)} roles through inheritance; their permissions union to {key}.",
        "Inheritance is transitive: include parents of parents.",
        "Collect the union of permissions over every role reachable from the user's role."))
    # 2: requests allowed with explicit deny overriding allow
    rng = Random("rbac2")
    pol = []
    for _ in range(8):
        pol.append((rng.choice(["allow", "deny"]), rng.choice(["alice", "bob", "carol", "*"]), rng.choice(["read", "write", "delete", "*"]), rng.choice(["doc", "log", "*"])))
    reqs = [(rng.choice(["alice", "bob", "carol"]), rng.choice(["read", "write", "delete"]), rng.choice(["doc", "log"])) for _ in range(12)]

    def match(rule, req):
        return all(r in ("*", q) for r, q in zip(rule[1:], req))

    key = 0
    for rq in reqs:
        hits = [r[0] for r in pol if match(r, rq)]
        key += ("allow" in hits) and ("deny" not in hits)
    chk = 0
    for rq in reqs:
        allows = sum(1 for r in pol if r[0] == "allow" and match(r, rq))
        denies = sum(1 for r in pol if r[0] == "deny" and match(r, rq))
        chk += int(allows > 0 and denies == 0)
    out.append(item("x_auth_security_rbac", 2,
        f"An authorisation policy has these rules (effect, user, action, resource), where * matches anything: {pol}. A request is permitted only if at least one allow rule matches and no deny rule matches (deny always wins; no match means refused). Requests (user, action, resource): {reqs}. How many are permitted?",
        int(key), int(chk), "matching rule effects set versus counting allow and deny matches",
        "For each request, collect the effects of the rules that match it; deny wins over allow.",
        "A wildcard matches any value in its position.",
        "Check each request against every rule and count those with an allow and no deny."))
    # 3: separation-of-duty violations
    rng = Random("rbac3")
    users = {f"u{i}": set(rng.sample(["requester", "approver", "payer", "auditor", "clerk"], rng.randint(1, 3))) for i in range(10)}
    conflicts = [("requester", "approver"), ("approver", "payer"), ("payer", "auditor")]
    key = sum(any(a in rs and b in rs for a, b in conflicts) for rs in users.values())
    chk = sum(1 for rs in users.values() if any({a, b} <= rs for a, b in conflicts))
    shown = {u: sorted(r) for u, r in users.items()}
    out.append(item("x_auth_security_rbac", 3,
        f"Separation-of-duty rules forbid a user from holding both roles of any pair in {conflicts}. Role assignments: {shown}. How many users violate at least one rule?",
        key, chk, "pair membership test versus subset test on role sets",
        "A user violates a rule when both roles of some forbidden pair are in their role set.",
        "Check every forbidden pair against each user's roles.",
        "Count users with at least one violated pair; count each user once."))
    return out


# ---------------------------------------------------------------- blue-green deployments
def deploy_items():
    out = []
    # 1: green requests during staged shift
    rng = Random("bg1")
    pct = [5, 10, 25, 50, 75, 100]
    rate = rng.choice((200, 300, 400))
    mins = [rng.randint(2, 9) for _ in pct]
    key = sum(rate * m * p // 100 for m, p in zip(mins, pct))
    chk = 0
    for m, p in zip(mins, pct):
        for _ in range(m):
            chk += rate * p // 100
    out.append(item("x_blue_green_deploys", 1,
        f"A release shifts traffic to the green environment in stages: {pct} percent of requests for {mins} minutes respectively. The service receives {rate} requests per minute throughout (every stage percentage gives a whole number of requests per minute). How many requests does green serve over all stages?",
        key, chk, "per-stage product versus minute-by-minute accumulation",
        "Green's share in a stage times the request rate times the stage length gives the stage's requests.",
        "Convert each percentage to requests per minute first.",
        "Multiply by the minutes in each stage and add the stages."))
    # 2: errors before rollback
    rng = Random("bg2")
    errs_per_min = [rng.randint(1, 5) for _ in range(rng.randint(3, 7))]
    errs_per_min.append(rng.randint(6, 30))
    errs_per_min += [rng.randint(1, 30) for _ in range(12 - len(errs_per_min))]
    # rollback when a minute's error count exceeds 5% of green requests that minute, green share 20% => 100 req/min
    green = 100
    limit = 5
    key, total = None, 0
    for m, e in enumerate(errs_per_min, 1):
        total += e
        if e > limit:
            key = total
            break
    chk = None
    cum = [sum(errs_per_min[:i + 1]) for i in range(12)]
    first = next(i for i, e in enumerate(errs_per_min) if e > limit)
    chk = cum[first]
    out.append(item("x_blue_green_deploys", 2,
        f"Green receives 20 percent of 500 requests per minute (100 per minute). Its error counts per minute, starting at minute 1, are {errs_per_min}. The pipeline rolls back immediately after the first minute in which errors exceed 5 percent of green's requests that minute. How many green errors occurred in total up to and including that minute?",
        key, chk, "running total with early exit versus prefix sums and first-index lookup",
        "Five percent of 100 requests is five errors; find the first minute with more than five.",
        "Stop counting at the first minute whose error count is over the limit.",
        "Add the error counts of all minutes up to and including it."))
    # 3: instance-hours of running both environments
    rng = Random("bg3")
    n_blue, n_green = rng.randint(4, 12), rng.randint(4, 12)
    ramp, soak, drain = rng.randint(10, 50), rng.randint(20, 90), rng.randint(5, 40)
    price = rng.choice((3, 5, 8))
    key = (n_blue * (ramp + soak + drain) + n_green * (ramp + soak + drain)) * price
    events = [(0, ramp), (ramp, ramp + soak), (ramp + soak, ramp + soak + drain)]
    chk = 0
    for a, b in events:
        for minute in range(a, b):
            chk += (n_blue + n_green) * price
    out.append(item("x_blue_green_deploys", 3,
        f"During a blue-green release both environments run: blue with {n_blue} instances and green with {n_green}. The release has a ramp phase of {ramp} minutes, a soak phase of {soak} minutes and a drain phase of {drain} minutes, and both environments run for all three phases. Each instance costs {price} cents per minute. What is the total cost in cents of the instances during the release?",
        key, chk, "one product formula versus per-minute accumulation across phases",
        f"Both fleets run {ramp + soak + drain} minutes with {n_blue + n_green} instances in total.",
        "Both environments are billed during every phase.",
        "Multiply instances, minutes and the per-minute price."))
    return out


# ---------------------------------------------------------------- component lifecycle
def lifecycle_items():
    out = []
    # 1: effect and cleanup calls with a dependency array
    rng = Random("lc1")
    props = [rng.randint(1, 3) for _ in range(12)]
    key = 0
    prev = None
    for i, v in enumerate(props):
        if i == 0 or v != prev:
            if i > 0:
                key += 1  # cleanup of the previous effect
            key += 1  # run the effect
        prev = v
    key += 1  # cleanup on unmount
    changes = sum(1 for a, b in zip(props, props[1:]) if a != b)
    chk = (1 + changes) * 2
    out.append(item("x_component_lifecycle", 1,
        f"A React component has useEffect(() => {{ ...; return cleanup; }}, [value]). It renders 12 times with value = {props}, then unmounts. The effect runs after a render when value differs from the previous render (and after the first render); before each re-run the previous cleanup runs, and the last cleanup runs on unmount. How many calls to the effect function and to cleanup functions happen in total?",
        key, chk, "render-by-render simulation versus counting value changes",
        "Every execution of the effect is eventually followed by exactly one cleanup call.",
        "Count the renders where the dependency changed, including the first.",
        "Each effect execution produces one cleanup, so total calls are twice the number of executions."))
    # 2: mounts across visibility toggles
    rng = Random("lc2")
    flags = [[rng.random() < 0.5 for _ in range(3)] for _ in range(10)]
    mounted = [False] * 3
    key = 0
    for row in flags:
        for i, v in enumerate(row):
            if v and not mounted[i]:
                key += 1
            mounted[i] = v
    chk = 0
    for i in range(3):
        col = [row[i] for row in flags]
        chk += sum(1 for j, v in enumerate(col) if v and (j == 0 or not col[j - 1]))
    out.append(item("x_component_lifecycle", 2,
        f"A parent renders three conditional children, child i being rendered when its flag is true. Over 10 consecutive renders the flags (child 0, 1, 2) are {flags}. A child is mounted when it appears after being absent (or at its first render if true), and unmounted when it disappears. How many mount events happen in total?",
        key, chk, "state tracking per render versus counting rising edges per child",
        "A mount happens each time a flag goes from absent (or the start) to true.",
        "A child that stays rendered across consecutive renders is not mounted again.",
        "Count false-to-true transitions, treating the start as false, for each child."))
    # 3: renders with state bail-out
    rng = Random("lc3")
    start = 0
    handlers = [[rng.randint(0, 3) for _ in range(rng.randint(1, 3))] for _ in range(10)]
    state, key = start, 0
    for calls in handlers:
        final = calls[-1]
        if final != state:
            key += 1
            state = final
    seq = [start] + [h[-1] for h in handlers]
    chk = sum(1 for a, b in zip(seq, seq[1:]) if a != b)
    out.append(item("x_component_lifecycle", 3,
        f"A component starts with state {start}. Each of 10 click handlers calls setState one or more times with these values, in order: {handlers}. React batches the calls inside one handler into a single update using the last value, and skips re-rendering when the final value equals the current state. How many re-renders result from the 10 handlers?",
        key, chk, "stateful handler loop versus counting changes in the sequence of final values",
        "Only the last setState value in a handler matters, and an unchanged state causes no render.",
        "Reduce each handler to the final value it sets.",
        "Count how often that final value differs from the state before the handler."))
    return out


# ---------------------------------------------------------------- semaphores
def semaphore_items():
    out = []

    def jobs(rng, n):
        t, jb = 0, []
        for _ in range(n):
            t += rng.randint(0, 3)
            jb.append((t, rng.randint(2, 9)))
        return jb

    # 1: makespan with K permits, FIFO
    rng = Random("sem1")
    K, jb = rng.choice((2, 3)), jobs(rng, 10)
    free = [0] * K
    heapq.heapify(free)
    last = 0
    for arr, dur in jb:
        t = max(arr, heapq.heappop(free))
        heapq.heappush(free, t + dur)
        last = max(last, t + dur)
    key = last
    slots = [0] * K
    for arr, dur in jb:
        i = min(range(K), key=lambda x: slots[x])
        slots[i] = max(arr, slots[i]) + dur
    chk = max(slots)
    out.append(item("x_concurrency_semaphores", 1,
        f"A counting semaphore starts with {K} permits. Ten tasks (arrival time, hold duration) arrive in this order: {jb}. A task acquires a permit as soon as it has arrived and a permit is free (waiting tasks are served first-come first-served), holds it for its duration, then releases it. At what time does the last task release its permit?",
        key, chk, "min-heap of release times versus per-permit slot array",
        "Each task starts at the later of its arrival and the earliest time any permit becomes free.",
        "Keep track of when each permit next becomes free.",
        "Process the tasks in order; assign each to the permit that frees first."))
    # 2: total waiting time
    rng = Random("sem2")
    K, jb = rng.choice((2, 3)), jobs(rng, 10)
    free = [0] * K
    total = 0
    for arr, dur in jb:
        free.sort()
        start = max(arr, free[0])
        total += start - arr
        free[0] = start + dur
    key = total
    h = [0] * K
    heapq.heapify(h)
    chk = 0
    for arr, dur in jb:
        t = heapq.heappop(h)
        s = arr if t <= arr else t
        chk += s - arr
        heapq.heappush(h, s + dur)
    out.append(item("x_concurrency_semaphores", 2,
        f"A semaphore with {K} permits guards a resource. Ten tasks (arrival time, hold duration) are {jb}. Each waits in arrival order until a permit is free and then holds it for its duration. What is the sum over all tasks of the time spent waiting (start time minus arrival time)?",
        key, chk, "sorted free-time list versus heap of free times",
        "A task waits only if all permits are busy when it arrives.",
        "Its start time is the later of its arrival and the earliest permit release.",
        "Subtract arrival from start for every task and add them."))
    # 3: non-blocking bounded buffer attempts
    rng = Random("sem3")
    N = rng.choice((2, 3, 4))
    ops = "".join(rng.choice("PPC") for _ in range(24))
    empty, full, fails = N, 0, 0
    for o in ops:
        if o == "P":
            if empty > 0:
                empty -= 1
                full += 1
            else:
                fails += 1
        else:
            if full > 0:
                full -= 1
                empty += 1
            else:
                fails += 1
    key = fails
    items, chk = 0, 0
    for o in ops:
        if o == "P":
            if items < N:
                items += 1
            else:
                chk += 1
        elif items > 0:
            items -= 1
        else:
            chk += 1
    out.append(item("x_concurrency_semaphores", 3,
        f"A bounded buffer of capacity {N} is guarded by two counting semaphores: 'empty' (starting at {N}) and 'full' (starting at 0). A producer step P does a non-blocking try-wait on empty and, if it succeeds, posts full; a consumer step C does a try-wait on full and, if it succeeds, posts empty. A failed try-wait does nothing. The steps run one at a time in this order: {ops}. How many try-waits fail?",
        key, chk, "two-semaphore bookkeeping versus a single occupancy counter",
        "empty plus full always equals the capacity, so one counter describes both.",
        "A producer step fails when the buffer is full and a consumer step fails when it is empty.",
        "Simulate the steps in order and count the failures."))
    return out


# ---------------------------------------------------------------- flexbox and grid
def flex_items():
    out = []
    # 1: flex-grow distribution
    rng = Random("css1")
    while True:
        W, gap = rng.choice((600, 720, 800, 960)), rng.choice((0, 10, 20))
        n = 3
        basis = [rng.randint(60, 200) for _ in range(n)]
        grow = [rng.randint(0, 3) for _ in range(n)]
        free = W - sum(basis) - gap * (n - 1)
        if free > 0 and sum(grow) > 0 and (free * grow[1]) % sum(grow) == 0 and grow[1] > 0:
            break
    key = basis[1] + free * grow[1] // sum(grow)
    # independent: distribute free space one pixel at a time among growing items in proportion
    final = [Fraction(b) for b in basis]
    share = [Fraction(g, sum(grow)) for g in grow]
    for _ in range(free):
        for i in range(n):
            final[i] += share[i]
    chk = int(final[1])
    out.append(item("x_css_flexbox_grid", 1,
        f"A flex container is {W}px wide with column-gap {gap}px and three items with flex-basis {basis} px and flex-grow {grow}, flex-shrink 1, no min or max widths and no padding or borders. The items do not wrap. What is the final width in pixels of the second item?",
        key, chk, "closed-form proportional share versus distributing leftover pixels incrementally",
        f"The leftover space is container width minus bases minus gaps ({free}px); it is split in proportion to flex-grow.",
        "Subtract the gaps and the sum of the bases from the container width first.",
        "Share the leftover in the ratio of the flex-grow values and add the second item's share to its basis."))
    # 2: grid fr track width
    rng = Random("css2")
    while True:
        W, gap = rng.choice((800, 900, 1000, 1200)), rng.choice((8, 16, 20))
        fixed = [rng.choice((80, 120, 160, 200))]
        frs = [rng.randint(1, 3) for _ in range(3)]
        cols = len(fixed) + len(frs)
        rem = W - sum(fixed) - gap * (cols - 1)
        if rem > 0 and (rem * frs[0]) % sum(frs) == 0:
            break
    key = rem * frs[0] // sum(frs)
    unit = Fraction(rem, sum(frs))
    chk = int(unit * frs[0])
    out.append(item("x_css_flexbox_grid", 2,
        f"A grid container is {W}px wide with grid-template-columns: {fixed[0]}px {' '.join(f'{f}fr' for f in frs)}; and column-gap: {gap}px. What is the width in pixels of the first fr column?",
        key, chk, "leftover divided across fr total versus width of one fr unit times the fr count",
        f"Fixed tracks and gaps use {W - rem}px, leaving {rem}px to split in the ratio {':'.join(map(str, frs))}.",
        "Fr units share only what remains after fixed tracks and gaps.",
        "Divide the remaining width by the sum of the fr values, then multiply by the first column's fr."))
    # 3: auto-fill column count
    rng = Random("css3")
    while True:
        W, m, gap = rng.randint(700, 1300), rng.choice((120, 150, 180, 220)), rng.choice((8, 12, 16))
        cols = (W + gap) // (m + gap)
        edge = (W + gap) % (m + gap)
        if edge not in (0, m + gap - 1):
            break
    key = cols
    n = 0
    while (n + 1) * m + n * gap <= W:
        n += 1
    chk = n
    out.append(item("x_css_flexbox_grid", 3,
        f"A container is {W}px wide and uses grid-template-columns: repeat(auto-fill, minmax({m}px, 1fr)) with column-gap: {gap}px. How many columns does the grid create?",
        key, chk, "floor of (width plus gap) over (min plus gap) versus adding columns while they fit",
        f"Each added column needs {m}px plus a {gap}px gap; as many fit as keep the total within {W}px.",
        "n columns need n times the minimum width plus (n - 1) gaps.",
        "Find the largest n for which that total does not exceed the container width."))
    return out


# ---------------------------------------------------------------- data structures
def ds_items():
    out = []
    # 1: BST height from insertion order
    rng = Random("ds1")
    keys = rng.sample(range(1, 60), 14)
    root = None
    nodes = {}
    height = 0
    depth = {}
    for k in keys:
        if root is None:
            root = k
            depth[k] = 1
            nodes[k] = [None, None]
        else:
            cur = root
            d = 1
            while True:
                side = 0 if k < cur else 1
                if nodes[cur][side] is None:
                    nodes[cur][side] = k
                    nodes[k] = [None, None]
                    depth[k] = d + 1
                    break
                cur = nodes[cur][side]
                d += 1
    key = max(depth.values())

    def h(seq):
        if not seq:
            return 0
        first = seq[0]
        return 1 + max(h([x for x in seq[1:] if x < first]), h([x for x in seq[1:] if x > first]))

    chk = h(keys)
    out.append(item("x_data_structures", 1,
        f"Keys are inserted in this order into an initially empty, unbalanced binary search tree: {keys}. The tree's height is the number of nodes on its longest root-to-leaf path. What is the height?",
        key, chk, "pointer insertion versus recursive partition around the first element",
        "Each key goes left or right of every node on its path, so the first key splits the rest into two independent subtrees.",
        "Insert the keys one at a time, following comparisons from the root.",
        "Record the depth at which each key lands; the height is the largest depth."))
    # 2: LRU hits
    rng = Random("ds2")
    cap = rng.choice((3, 4))
    refs = [rng.randint(1, 7) for _ in range(30)]
    cache, hits = OrderedDict(), 0
    for r in refs:
        if r in cache:
            hits += 1
            cache.move_to_end(r)
        else:
            if len(cache) == cap:
                cache.popitem(last=False)
            cache[r] = 1
    key = hits
    chk = 0
    for i, r in enumerate(refs):
        prev = max((j for j in range(i) if refs[j] == r), default=None)
        if prev is not None and len(set(refs[prev + 1:i])) < cap:
            chk += 1
    out.append(item("x_data_structures", 2,
        f"An LRU cache holds {cap} entries (each access moves the key to most-recent; a miss inserts it, evicting the least-recent key if full). Accessed keys in order: {refs}. How many accesses are hits?",
        key, chk, "ordered-dict simulation versus stack-distance counting of distinct intervening keys",
        "A key hits exactly when fewer than the capacity of distinct other keys were accessed since its previous use.",
        "Track recency order; a hit moves the key to the front.",
        "Count accesses whose key is still in the cache."))
    # 3: hash table with chaining: comparisons for unsuccessful searches
    rng = Random("ds3")
    m = rng.choice((7, 8, 9))
    stored = rng.sample(range(10, 200), 16)
    queries = rng.sample([x for x in range(10, 200) if x not in stored], 8)
    chains = [0] * m
    for s in stored:
        chains[s % m] += 1
    key = sum(chains[q % m] for q in queries)
    table = [[] for _ in range(m)]
    for s in stored:
        table[s % m].append(s)
    chk = 0
    for q in queries:
        for x in table[q % m]:
            chk += int(x != q)
    out.append(item("x_data_structures", 3,
        f"A hash table with {m} buckets uses h(k) = k mod {m} and chaining. The keys {stored} are inserted. An unsuccessful search for a key compares it with every key in its bucket. For the absent keys {queries}, how many key comparisons are made in total?",
        key, chk, "bucket-length counts versus walking each chain",
        "A search for an absent key walks its entire bucket.",
        "Find the bucket of each query and count that bucket's length.",
        "Add the lengths of the queried buckets."))
    return out


# ---------------------------------------------------------------- DOM manipulation
def dom_items():
    out = []

    def build(rng):
        nodes = {0: {"cls": set(), "ch": []}}
        for i in range(1, 15):
            parent = rng.randrange(i)
            cls = {c for c in ("hot", "cold", "tab") if rng.random() < 0.35}
            nodes[i] = {"cls": cls, "ch": []}
            nodes[parent]["ch"].append(i)
        return nodes

    def parent_table(nodes):
        return {c: p for p, n in nodes.items() for c in n["ch"]}

    def count_hot(nodes, root=0):
        total, stack = 0, [root]
        while stack:
            u = stack.pop()
            total += "hot" in nodes[u]["cls"]
            stack.extend(nodes[u]["ch"])
        return total

    # 1: after moves, count hot elements under the root
    rng = Random("dom1")
    nodes = build(rng)
    pt = parent_table(nodes)
    ops = []
    for _ in range(5):
        mover = rng.randrange(1, 15)
        target = rng.randrange(15)
        # skip moves that would create a cycle
        anc, x = set(), target
        while x in pt:
            anc.add(x)
            x = pt[x]
        if mover in anc or mover == target:
            continue
        ops.append((mover, target))
        pt[mover] = target
    desc = {i: sorted(n["cls"]) for i, n in nodes.items()}
    kids = {i: list(n["ch"]) for i, n in nodes.items() if n["ch"]}
    # key: tree mutation with appendChild semantics
    import copy
    t = copy.deepcopy(nodes)
    for mover, target in ops:
        for n in t.values():
            if mover in n["ch"]:
                n["ch"].remove(mover)
        t[target]["ch"].append(mover)
    # remove the first operation's subtree entirely as a detach test
    detach = ops[0][0] if ops else 1
    for n in t.values():
        if detach in n["ch"]:
            n["ch"].remove(detach)
    key = count_hot(t)
    # independent: parent-pointer table, climb from every node to see whether it still reaches the root
    par = parent_table(nodes)
    for mover, target in ops:
        par[mover] = target
    par.pop(detach, None)
    chk = 0
    for i in range(15):
        x = i
        while x in par:
            x = par[x]
        chk += int(x == 0 and "hot" in nodes[i]["cls"])
    out.append(item("x_dom_manipulation", 1,
        f"A DOM has elements 0 (the root) to 14. Children by parent: {kids}. Class lists by element (empty if omitted): { {i: c for i, c in desc.items() if c} }. The script calls parent.appendChild(el) for (el, parent) pairs {ops} in order (appendChild moves an element with its subtree), then calls removeChild to detach element {detach} from wherever it now is. How many elements that are still attached under element 0, including element 0 itself, have class 'hot'?",
        key, chk, "mutated child lists versus parent-pointer climb to the root",
        "appendChild first removes the element from its old parent; detaching an element removes its whole subtree from the document.",
        "Apply the moves in order, then detach the stated element.",
        "Count elements with class hot whose parent chain still reaches element 0."))
    # 2: cloneNode(true) node count
    rng = Random("dom2")
    nodes = build(rng)
    sub = rng.choice([i for i in nodes if nodes[i]["ch"]])

    def size(u):
        return 1 + sum(size(c) for c in nodes[u]["ch"])

    copies = rng.randint(2, 4)
    key = size(0) + copies * size(sub)
    # independent: list nodes by explicit stack and count
    def subtree(u):
        out_, st = [], [u]
        while st:
            x = st.pop()
            out_.append(x)
            st.extend(nodes[x]["ch"])
        return out_

    chk = len(subtree(0)) + sum(len(subtree(sub)) for _ in range(copies))
    kids = {i: list(n["ch"]) for i, n in nodes.items() if n["ch"]}
    out.append(item("x_dom_manipulation", 2,
        f"A document tree has 15 elements with children by parent {kids} (element 0 is the root). The script runs el.cloneNode(true) on element {sub} {copies} times and appends every clone to the root. How many elements are in the document afterwards?",
        key, chk, "recursive subtree size versus explicit traversal list length",
        f"Element {sub}'s subtree has {size(sub)} elements; each deep clone adds that many.",
        "cloneNode(true) copies the element and all its descendants.",
        "Add the original element count and the clones' sizes."))
    # 3: querySelectorAll('.a .b') descendant count
    rng = Random("dom3")
    nodes = build(rng)
    for n in nodes.values():
        n["cls"] = {c for c in ("hot", "cold") if rng.random() < 0.4}
    pt = parent_table(nodes)
    key = 0
    for u in nodes:
        if "cold" in nodes[u]["cls"]:
            x = u
            while x in pt:
                x = pt[x]
                if "hot" in nodes[x]["cls"]:
                    key += 1
                    break
    key = key
    # independent: for every hot element, collect all descendants with class cold; take the union
    found = set()
    for u in nodes:
        if "hot" in nodes[u]["cls"]:
            st = list(nodes[u]["ch"])
            while st:
                x = st.pop()
                if "cold" in nodes[x]["cls"]:
                    found.add(x)
                st.extend(nodes[x]["ch"])
    chk = len(found)
    kids = {i: list(n["ch"]) for i, n in nodes.items() if n["ch"]}
    cls = {i: sorted(n["cls"]) for i, n in nodes.items() if n["cls"]}
    out.append(item("x_dom_manipulation", 3,
        f"A document has elements 0 (root) to 14 with children by parent {kids}. Elements with classes: {cls}. How many elements does document.querySelectorAll('.hot .cold') return (elements with class cold that have at least one ancestor with class hot; an element is returned once)?",
        key, chk, "ancestor walk per candidate versus descendant walk per hot element",
        "The descendant selector looks at ancestors of each cold element, not only its parent.",
        "For every cold element, climb the parent chain and look for a hot ancestor.",
        "Count each qualifying element once."))
    return out


# ---------------------------------------------------------------- GitHub Actions
def actions_items():
    out = []
    # 1: matrix job count
    rng = Random("gha1")
    os_ = ["ubuntu", "windows", "macos"]
    py = ["3.10", "3.11", "3.12", "3.13"]
    node = ["18", "20", "22"]
    dims = [os_, py, node]
    excl = [(rng.choice(os_), rng.choice(py), None) for _ in range(2)]
    incl = rng.randint(1, 3)
    combos = [c for c in itertools.product(*dims)]
    kept = [c for c in combos if not any(c[0] == e[0] and c[1] == e[1] for e in excl)]
    key = len(kept) + incl
    n_excl_pairs = len({(e[0], e[1]) for e in excl})
    chk = len(os_) * len(py) * len(node) - n_excl_pairs * len(node) + incl
    out.append(item("x_github_actions", 1,
        f"A job's strategy.matrix has os = {os_}, python = {py} and node = {node}. It excludes combinations matching these (os, python) pairs, whatever the node version: {sorted({(e[0], e[1]) for e in excl})}. It also has {incl} include entries that each add a new, separate combination. How many jobs run?",
        key, chk, "enumerated and filtered product versus arithmetic on excluded pairs",
        f"The full product has {len(combos)} jobs; each distinct excluded pair removes {len(node)} of them, then the include entries add {incl}.",
        "Excludes remove every combination that matches the stated pair.",
        "Multiply the dimension sizes, subtract the excluded jobs and add the extra includes."))
    # 2: billed minutes with OS multipliers
    rng = Random("gha2")
    mult = {"ubuntu": 1, "windows": 2, "macos": 10}
    jobs = [(rng.choice(list(mult)), rng.randint(30, 400)) for _ in range(8)]  # seconds
    key = sum(mult[o] * -(-s // 60) for o, s in jobs)
    chk = 0
    for o, s in jobs:
        minutes = 0
        t = 0
        while t < s:
            minutes += 1
            t += 60
        chk += minutes * mult[o]
    out.append(item("x_github_actions", 2,
        f"Billing rounds each job's runtime up to whole minutes and multiplies by the runner's rate: {mult}. A workflow's jobs, as (runner OS, runtime in seconds), are {jobs}. How many billed minutes does the workflow use?",
        key, chk, "ceiling division with multiplier versus counting started minutes",
        "Every started minute is billed in full, then scaled by the OS multiplier.",
        "Round each runtime up to whole minutes before applying the multiplier.",
        "Add the multiplied minutes of all jobs."))
    # 3: critical path of needs
    rng = Random("gha3")
    names = list("ABCDEFGH")
    dur = {n: rng.randint(2, 12) for n in names}
    needs = {n: [m for m in names[:i] if rng.random() < 0.35] for i, n in enumerate(names)}
    memo = {}

    def finish(n):
        if n not in memo:
            memo[n] = dur[n] + max((finish(p) for p in needs[n]), default=0)
        return memo[n]

    key = max(finish(n) for n in names)
    start = {}
    for n in names:  # names are in topological order
        start[n] = max((start[p] + dur[p] for p in needs[n]), default=0)
    chk = max(start[n] + dur[n] for n in names)
    out.append(item("x_github_actions", 3,
        f"A workflow's jobs have runtimes in minutes {dur} and 'needs' dependencies {needs}. A job starts when all jobs it needs have finished, and there is enough runner capacity to run independent jobs in parallel. How many minutes until the whole workflow finishes?",
        key, chk, "memoised longest finish time versus forward start-time propagation",
        "The workflow finishes when the slowest chain of dependent jobs does.",
        "A job's finish time is its runtime plus the latest finish time among the jobs it needs.",
        "Take the maximum finish time over all jobs."))
    return out


def generate(seed=0):
    if seed != 0:
        raise ValueError("quick_band2_c05 is deterministic and accepts seed=0 only")
    return (rbac_items() + deploy_items() + lifecycle_items() + semaphore_items() + flex_items()
            + ds_items() + dom_items() + actions_items())


if __name__ == "__main__":
    print(write_items(FAMILY, generate(seed=0)))
