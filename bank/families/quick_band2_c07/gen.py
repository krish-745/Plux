"""Three medium-band computed checks for each T193 software gap in chunk 07."""
import ast
import functools
import itertools
import operator
import re
import sys
from fractions import Fraction
from random import Random

import numpy as np

from bank.common import PARTS, write_items

FAMILY = "quick_band2_c07"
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


# ---------------------------------------------------------------- documentation
def doc_items():
    out = []
    # 1: public functions without docstrings
    rng = Random("doc1")
    names = ["load", "save", "_tmp", "parse", "render", "_helper", "merge", "split", "audit", "sync"]
    lines, truth = [], 0
    for nm in names:
        has = rng.random() < 0.5
        lines.append(f"def {nm}(x):")
        if has:
            lines.append('    """Do the thing."""')
        lines.append("    return x")
    src = "\n".join(lines)
    tree = ast.parse(src)
    key = sum(1 for n in tree.body if isinstance(n, ast.FunctionDef) and not n.name.startswith("_") and ast.get_docstring(n) is None)
    chk = len(re.findall(r"^def ([a-z]\w*)\(x\):\n    return", src, flags=re.M))
    out.append(item("x_process_documentation", 1,
        f"A module's source is:\n{src}\nA public function is one whose name does not start with an underscore. How many public functions have no docstring?",
        key, chk, "AST docstring lookup versus pattern for a def immediately followed by its return",
        "Only functions with no string right after the def line are undocumented.",
        "Ignore names that start with an underscore.",
        "Count public definitions that are not followed by a docstring."))
    # 2: stale docs
    rng = Random("doc2")
    mods = {f"m{i}": (rng.randint(1, 300), rng.randint(1, 300)) for i in range(12)}  # (code changed day, doc updated day)
    key = sum(1 for c, d in mods.values() if d < c)
    chk = sum(1 for c, d in mods.values() if sorted((c, d))[0] == d and c != d)
    tie = sum(1 for c, d in mods.values() if c == d)
    out.append(item("x_process_documentation", 2,
        f"Each module has a day number for its last code change and for its last documentation update, written as (code day, documentation day): {mods}. A page is stale when the documentation was updated before the code last changed (updated on the same day is not stale). How many pages are stale?",
        key, chk, "direct comparison versus ordering each pair",
        "Compare the two day numbers for every module.",
        "Stale means the documentation day is smaller than the code day.",
        "Count the modules where the doc day is strictly earlier."))
    # 3: runbook references
    rng = Random("doc3")
    pages = [f"p{i}" for i in range(10)]
    links = {p: [q for q in rng.sample(pages + ["x1", "x2", "x3"], rng.randint(1, 3)) if q != p] for p in pages}
    key = sum(1 for p in pages for q in links[p] if q not in pages)
    graph = {p: set(links[p]) for p in pages}
    chk = len([(p, q) for p, qs in graph.items() for q in qs - set(pages)])
    out.append(item("x_process_documentation", 3,
        f"A docs site has pages {pages}. The links on each page are {links}. A link to a name that is not a page of the site is broken. How many broken links does the site have in total (count each link occurrence)?",
        key, chk, "membership test per link versus set difference per page",
        "A broken link points to a name outside the list of pages.",
        "Check each link against the list of site pages.",
        "Add the broken links across all pages."))
    return out


# ---------------------------------------------------------------- race conditions
def race_items():
    out = []

    def interleave(lengths):
        if not any(lengths):
            yield ()
            return
        for t, left in enumerate(lengths):
            if left:
                rest = lengths[:t] + (left - 1,) + lengths[t + 1:]
                for tail in interleave(rest):
                    yield (t, *tail)

    def run_counter(order, per_thread):
        shared, local = 0, {}
        pc = [0] * len(per_thread)
        for t in order:
            step = pc[t]
            if step % 2 == 0:
                local[t] = shared
            else:
                shared = local[t] + 1
            pc[t] += 1
        return shared

    # 1 and 2: lost update counts
    for n, (threads, incs) in enumerate(((2, 2), (3, 1)), 1):
        lengths = (2 * incs,) * threads
        key = sum(1 for o in interleave(lengths) if run_counter(o, lengths) == threads * incs)
        # independent: enumerate distinct permutations of thread labels and evaluate with per-increment bookkeeping
        labels = [t for t in range(threads) for _ in range(2 * incs)]
        seen = set(itertools.permutations(labels))
        chk = 0
        for o in seen:
            shared = 0
            reads = {}
            count = {t: 0 for t in range(threads)}
            for t in o:
                k = count[t]
                count[t] += 1
                if k % 2 == 0:
                    reads[t] = shared
                else:
                    shared = reads[t] + 1
            chk += shared == threads * incs
        out.append(item("x_race_conditions", n,
            f"{threads} threads each run an unsynchronised counter increment {incs} time(s) in a row. One increment is two atomic steps: read the shared counter into a local variable, then write local + 1 back to the shared counter. The counter starts at 0. All interleavings of the {threads * 2 * incs} steps (keeping each thread's own steps in order) are equally possible schedules. In how many schedules is the final value {threads * incs}, meaning no update is lost?",
            key, chk, "recursive schedule generator versus distinct permutations of thread labels",
            "An update is lost when one thread writes a value computed from a read that happened before the other's write.",
            "Enumerate the schedules and run each one.",
            "Count the schedules that end with every increment counted."))
    # 3: check-then-act overdraft
    lengths = (3, 3)
    amount, balance = 70, 100  # each withdraws 70 from 100: check balance>=70, read, write
    def run_w(order):
        bal = balance
        ok = [None, None]
        loc = [None, None]
        pc = [0, 0]
        for t in order:
            s = pc[t]
            if s == 0:
                ok[t] = bal >= amount
            elif s == 1:
                loc[t] = bal
            else:
                if ok[t]:
                    bal = loc[t] - amount
            pc[t] += 1
        return bal
    key = sum(1 for o in interleave(lengths) if run_w(o) < 0)
    # final balance < 0 impossible with the stored-value write; use "both withdrawals succeed" instead
    def both(order):
        bal = balance
        ok, loc, pc, did = [None, None], [None, None], [0, 0], 0
        for t in order:
            s = pc[t]
            if s == 0:
                ok[t] = bal >= amount
            elif s == 1:
                loc[t] = bal
            else:
                if ok[t]:
                    bal = loc[t] - amount
                    did += 1
            pc[t] += 1
        return did
    key = sum(1 for o in interleave(lengths) if both(o) == 2)
    # independent: both succeed iff both checks happen before the first write (step index 2 of either thread)
    chk = 0
    for o in set(itertools.permutations([0, 0, 0, 1, 1, 1])):
        idx = {0: [], 1: []}
        for i, t in enumerate(o):
            idx[t].append(i)
        first_write = min(idx[0][2], idx[1][2])
        chk += idx[0][0] < first_write and idx[1][0] < first_write
    out.append(item("x_race_conditions", 3,
        f"An account holds {balance}. Two threads each run a withdrawal of {amount} in three atomic steps: (1) check that the balance is at least {amount}; (2) read the balance into a local variable; (3) if the check passed, write local - {amount} as the new balance. Steps of the two threads interleave in every possible way (20 schedules). In how many schedules do both withdrawals pass their check and go through, so the account pays out twice?",
        key, chk, "schedule execution versus an ordering condition on the checks and the first write",
        "Both checks must see the original balance, which requires them to occur before either write.",
        "Look at where each thread's check falls compared with the first write step.",
        "Count schedules where both check steps come before the first write step."))
    return out


# ---------------------------------------------------------------- React hooks
def hooks_items():
    out = []
    # 1: batched updates
    rng = Random("hook1")
    start = rng.randint(0, 5)
    calls = [rng.choice(["+1", "f+1", "f*2", "=5", "=c+2"]) for _ in range(6)]
    c = start
    state = c
    for call in calls:
        if call == "+1" or call == "=c+2":
            pass
    # key: apply the queue to the state
    s = start
    for call in calls:
        if call == "f+1":
            s = s + 1
        elif call == "f*2":
            s = s * 2
        elif call == "=5":
            s = 5
        elif call == "+1":
            s = start + 1
        else:
            s = start + 2
    key = s
    q = start
    for call in calls:
        q = {"f+1": lambda v: v + 1, "f*2": lambda v: v * 2, "=5": lambda v: 5,
             "+1": lambda v: start + 1, "=c+2": lambda v: start + 2}[call](q)
    chk = q
    desc = {"+1": "setCount(count + 1)", "f+1": "setCount(c => c + 1)", "f*2": "setCount(c => c * 2)", "=5": "setCount(5)", "=c+2": "setCount(count + 2)"}
    out.append(item("x_react_next_js_hooks", 1,
        f"A component renders with count = {start}. One click handler calls, in this order: {[desc[c] for c in calls]}. React batches all calls into one update: a value (or an expression using the render's count) replaces the state, and an updater function receives the latest queued state. What is count after the next render?",
        key, chk, "case-by-case state update versus a table of update functions",
        "Expressions that read count use the value from the current render; updater functions use the queued value.",
        "Process the calls in order, tracking the queued state.",
        "A plain value ignores whatever was queued before it."))
    # 2: memo recomputations with unstable object dependencies
    rng = Random("hook2")
    renders = [(rng.randint(1, 3), rng.randint(1, 3), rng.random() < 0.4) for _ in range(12)]  # (a, b, uses inline object dep)
    prev, key = None, 0
    for a, b, inline in renders:
        deps = (a, b)
        if prev is None or deps != prev[0] or inline:
            key += 1
        prev = (deps, inline)
    chk = 1 + sum(1 for i in range(1, 12) if renders[i][:2] != renders[i - 1][:2] or renders[i][2])
    out.append(item("x_react_next_js_hooks", 2,
        f"useMemo(compute, deps) recomputes when any dependency differs (by Object.is) from the previous render's, and on the first render. Over 12 renders the props (a, b, flag) are {renders}. The dependency array is [a, b] plus, when flag is true, a fresh object literal created in that render (which is never equal to the previous render's). How many times does compute run?",
        key, chk, "stateful dependency comparison versus counting renders that differ from their predecessor",
        "A fresh object literal always counts as a changed dependency.",
        "Compare each render's a and b with the previous render's, and check the flag.",
        "Count the first render plus every render where something changed or the flag is true."))
    # 3: stale closure in an interval
    rng = Random("hook3")
    events = [rng.choice(["tick", "tick", "tick", "dep"]) for _ in range(14)]
    count, captured = 0, 0
    for e in events:
        if e == "dep":
            captured = count  # effect re-runs and the new closure captures the current count
        else:
            count = captured + 1
    key = count
    segs, cur = [[]], 0
    for e in events:
        if e == "dep":
            segs.append([])
        else:
            segs[-1].append(e)
    c0 = 0
    for i, seg in enumerate(segs):
        if seg:
            c0 = c0_seg = (c0 if i else 0) + 0
    # independent: segment-wise: the closure of a segment starts from the count at the segment start
    cnt = 0
    for seg in segs:
        base = cnt
        if seg:
            cnt = base + 1
    chk = cnt
    out.append(item("x_react_next_js_hooks", 3,
        f"A component keeps count in state (starting at 0) and runs useEffect(() => {{ const id = setInterval(() => setCount(count + 1), 1000); return () => clearInterval(id); }}, [dep]). The interval callback uses the count captured when the effect last ran. Events in order: {events}, where 'tick' is one interval firing and 'dep' means dep changed, so the effect re-runs (re-creating the interval, capturing the current count). What is count after all events?",
        key, chk, "event-by-event closure simulation versus segment-wise reasoning between dependency changes",
        "Within one effect run the callback always starts from the same captured count.",
        "Split the events at each dep change; inside a segment every tick sets the same value.",
        "Each non-empty segment sets count to its captured value plus one."))
    return out


# ---------------------------------------------------------------- requirements
def req_items():
    out = []
    # 1: WSJF top item
    rng = Random("req1")
    while True:
        feats = [(rng.randint(1, 13), rng.randint(1, 13), rng.randint(1, 13), rng.randint(1, 13)) for _ in range(7)]
        scores = [Fraction(v + t + r, s) for v, t, r, s in feats]
        top = sorted(scores, reverse=True)
        if top[0] != top[1]:
            break
    key = 1 + scores.index(max(scores))
    arr = np.array(feats, dtype=float)
    chk = int(np.argmax(arr[:, :3].sum(axis=1) / arr[:, 3])) + 1
    out.append(item("x_requirement_gathering", 1,
        f"Seven features are scored (user value, time criticality, risk reduction, job size) on a scale of 1 to 13: {feats}. Weighted shortest job first ranks features by (value + time criticality + risk reduction) / job size. Which feature number (1 to 7, in the listed order) ranks first?",
        key, chk, "exact fraction comparison versus numpy float ratios",
        "Benefit is the sum of three scores, not their average.",
        "Add the three benefit scores before dividing by job size.",
        "Compute every ratio and pick the largest."))
    # 2: minimum interviews to cover all requirements
    rng = Random("req2")
    while True:
        stake = [set(rng.sample(range(10), rng.randint(2, 5))) for _ in range(7)]
        if set().union(*stake) == set(range(10)):
            break
    key = next(k for k in range(1, 8) if any(set().union(*c) == set(range(10)) for c in itertools.combinations(stake, k)))
    masks = [sum(1 << r for r in s) for s in stake]
    full = (1 << 10) - 1
    best = 8
    for subset in range(1 << 7):
        m = 0
        for i in range(7):
            if subset >> i & 1:
                m |= masks[i]
        if m == full:
            best = min(best, bin(subset).count("1"))
    chk = best
    out.append(item("x_requirement_gathering", 2,
        f"Each of seven stakeholders knows about some of the ten requirement areas numbered 0 to 9: {[sorted(s) for s in stake]}. What is the smallest number of stakeholders you must interview so that every area is covered by at least one of them?",
        key, chk, "combination search by size versus bitmask over every subset",
        "Try sets of stakeholders of increasing size until their areas cover all ten.",
        "Union the areas of each candidate group.",
        "The answer is the size of the smallest group whose union is everything."))
    # 3: untraced requirements
    rng = Random("req3")
    reqs = [f"R{i}" for i in range(14)]
    tests = {f"T{i}": rng.sample(reqs, rng.randint(1, 3)) for i in range(7)}
    covered = set().union(*(set(v) for v in tests.values()))
    key = sum(1 for r in reqs if r not in covered)
    matrix = {r: [r in v for v in tests.values()] for r in reqs}
    chk = sum(1 for r in reqs if not any(matrix[r]))
    out.append(item("x_requirement_gathering", 3,
        f"A traceability table links tests to the requirements they verify: {tests}. The requirements are {reqs}. How many requirements have no test linked to them?",
        key, chk, "set difference versus a requirement-by-test matrix",
        "A requirement is untraced when no test mentions it.",
        "Collect every requirement named by any test.",
        "Subtract that set from the full list."))
    return out


# ---------------------------------------------------------------- SRP
def srp_items():
    out = []
    fields = ["a", "b", "c", "d", "e", "f"]
    # 1: components of methods linked by shared fields
    rng = Random("srp1")
    methods = {f"m{i}": set(rng.sample(fields, rng.randint(1, 2))) for i in range(9)}
    parent = {m: m for m in methods}

    def find(x):
        while parent[x] != x:
            x = parent[x]
        return x

    owner = {}
    for m, fs in methods.items():
        for f in fs:
            if f in owner:
                parent[find(m)] = find(owner[f])
            else:
                owner[f] = m
    key = len({find(m) for m in methods})
    names = list(methods)
    adj = {m: [n for n in names if n != m and methods[m] & methods[n]] for m in names}
    seen, chk = set(), 0
    for m in names:
        if m in seen:
            continue
        chk += 1
        st = [m]
        while st:
            x = st.pop()
            if x in seen:
                continue
            seen.add(x)
            st.extend(adj[x])
    out.append(item("x_solid_srp", 1,
        f"A class has these methods, each using some instance fields: { {m: sorted(f) for m, f in methods.items()} }. Splitting the class so that methods using a common field end up together (directly or through a chain of shared fields) gives the finest split that keeps related methods together. How many classes result?",
        key, chk, "union-find over shared fields versus graph search on method adjacency",
        "Two methods belong together if they share a field, and the relation chains.",
        "Treat methods as nodes joined when they share a field.",
        "Count the connected groups."))
    # 2: LCOM1
    rng = Random("srp2")
    while True:
        methods = {f"m{i}": set(rng.sample(fields, rng.randint(1, 3))) for i in range(7)}
        pairs = list(itertools.combinations(methods, 2))
        disjoint = sum(1 for a, b in pairs if not methods[a] & methods[b])
        sharing = len(pairs) - disjoint
        if disjoint > sharing:
            break
    key = disjoint - sharing
    mat = np.array([[f in methods[m] for f in fields] for m in methods], dtype=int)
    inter = mat @ mat.T
    iu = np.triu_indices(len(methods), 1)
    chk = int((inter[iu] == 0).sum() - (inter[iu] > 0).sum())
    out.append(item("x_solid_srp", 2,
        f"Methods of a class and the fields they access: { {m: sorted(f) for m, f in methods.items()} }. The lack-of-cohesion measure LCOM1 is P - Q, where P is the number of method pairs sharing no field and Q the number of pairs sharing at least one (use 0 if negative). What is LCOM1?",
        key, chk, "pair loops versus a method-by-field incidence matrix product",
        "Check all 21 method pairs for a common field.",
        "A pair counts toward P when its field sets are disjoint and toward Q otherwise.",
        "Subtract Q from P."))
    # 3: retests before and after the split
    rng = Random("srp3")
    actors = ["billing", "reporting", "ops"]
    methods = [(f"m{i}", rng.choice(actors)) for i in range(12)]
    changes = [rng.choice(actors) for _ in range(9)]
    size = {a: sum(1 for _, x in methods if x == a) for a in actors}
    key = len(methods) * len(changes) - sum(size[c] for c in changes)
    before = sum(len(methods) for _ in changes)
    after = 0
    for c in changes:
        after += len([m for m, x in methods if x == c])
    chk = before - after
    out.append(item("x_solid_srp", 3,
        f"A class has these methods, each serving one actor: {methods}. Change requests come from these actors in order: {changes}. Each request modifies methods serving only that actor, and every method in the class holding the change must be retested. If the single class is split into one class per actor, how many fewer method retests happen in total across all requests?",
        key, chk, "closed-form difference versus summing retest counts before and after the split",
        "Before the split every request retests all methods; after it, only the actor's own class.",
        "Count methods per actor.",
        "Subtract the retests after the split from those before."))
    return out


# ---------------------------------------------------------------- integration testing
def integration_items():
    out = []
    # 1: top-down stub total
    rng = Random("int1")
    n = 10
    parent = {i: rng.randrange(0, i) for i in range(1, n)}
    kids = {i: [c for c, p in parent.items() if p == i] for i in range(n)}
    order = [0]
    for node in order:
        order.extend(kids[node])
    integrated, key = set(), 0
    for node in order:
        integrated.add(node)
        key += len({c for p in integrated for c in kids[p]} - integrated)
    chk = 0
    for k in range(1, n + 1):
        done = set(order[:k])
        chk += sum(1 for c in range(1, n) if parent[c] in done and c not in done)
    out.append(item("x_testing_integration", 1,
        f"A system's modules 0 to {n - 1} form a call tree; each module's caller is {parent} (module 0 has none). Top-down integration adds modules in breadth-first order starting from 0. After each module is integrated, every module that an integrated module calls but that is not yet integrated needs a stub. Add up the number of stubs needed after each of the {n} integration steps. What is the total?",
        key, chk, "frontier set from callee lists versus counting from the parent table",
        "At each step the stubs are the callees of integrated modules that are still missing.",
        "List the integration order first, then count the missing callees after every step.",
        "Add the counts over all steps."))
    # 2: parallel-safe batches = chromatic number
    rng = Random("int2")
    nodes = 8
    while True:
        edges = {tuple(sorted(rng.sample(range(nodes), 2))) for _ in range(rng.randint(10, 16))}
        adj = {i: {j for a, b in edges for i2, j in ((a, b), (b, a)) if i2 == i} for i in range(nodes)}
        key = next(k for k in range(1, nodes + 1) if any(
            all(col[a] != col[b] for a, b in edges) for col in itertools.product(range(k), repeat=nodes) if col[0] == 0))
        if key >= 3:
            break
    # independent: smallest number of independent sets that cover the vertices, by bitmask DP
    indep = [m for m in range(1, 1 << nodes) if all(not (m >> a & 1 and m >> b & 1) for a, b in edges)]
    best = [99] * (1 << nodes)
    best[0] = 0
    for m in range(1 << nodes):
        if best[m] == 99:
            continue
        low = next((i for i in range(nodes) if not m >> i & 1), None)
        if low is None:
            continue
        for s in indep:
            if s >> low & 1 and not s & m:
                best[m | s] = min(best[m | s], best[m] + 1)
    chk = best[(1 << nodes) - 1]
    out.append(item("x_testing_integration", 2,
        f"Eight integration tests numbered 0 to 7 share databases: tests in each of these pairs cannot run at the same time because they modify the same tables: {sorted(edges)}. Tests not in conflict can run together. Tests are grouped into batches that run one after another. What is the smallest number of batches?",
        key, chk, "brute-force colourings versus bitmask dynamic programme over independent sets",
        "A batch is a set of tests with no conflicting pair; the minimum number of batches is the chromatic number of the conflict graph.",
        "Try to colour the conflict graph with as few colours as possible.",
        "Increase the number of colours until a valid assignment exists."))
    # 3: end-to-end scenarios through a call DAG
    rng = Random("int3")
    n = 9
    succ = {i: [j for j in range(i + 1, n) if rng.random() < 0.35] for i in range(n)}
    for i in range(n - 1):
        if not succ[i]:
            succ[i].append(rng.randint(i + 1, n - 1))

    @functools.cache
    def paths(u):
        return 1 if u == n - 1 else sum(paths(v) for v in succ[u])

    key = paths(0)
    dp = [0] * n
    dp[0] = 1
    for u in range(n):
        for v in succ[u]:
            dp[v] += dp[u]
    chk = dp[n - 1]
    out.append(item("x_testing_integration", 3,
        f"A request enters at module 0 and ends at module {n - 1}. Module calls (module: modules it may call next) are {succ}. Each distinct sequence of modules from 0 to {n - 1} is one end-to-end scenario that needs an integration test. How many scenarios are there?",
        key, chk, "memoised path counting versus forward dynamic programme over the topological order",
        "The number of paths into a module is the sum of the paths into its callers.",
        "Count paths from module 0, adding along the edges in order.",
        "Read the count at the last module."))
    return out


# ---------------------------------------------------------------- TDD / test adequacy
SRC = """def f(x, y):
    if x > 3 and y < 5:
        return x + y
    elif x == 0:
        return y
    else:
        return x * y
"""


def tdd_items():
    out = []

    def run(src, args):
        ns = {}
        exec(src, ns)
        return ns["f"](*args)

    def lines_hit(src, tests):
        hit = set()

        def tracer(frame, event, arg):
            if frame.f_code.co_name == "f":
                if event == "line":
                    hit.add(frame.f_lineno)
                return tracer
            return None

        ns = {}
        exec(src, ns)
        old = sys.gettrace()
        sys.settrace(tracer)
        try:
            for a in tests:
                ns["f"](*a)
        finally:
            sys.settrace(old)
        return len(hit)

    # 1: executed statements by tests
    rng = Random("tdd1")
    tests = [(rng.randint(0, 6), rng.randint(0, 8)) for _ in range(3)]
    key = lines_hit(SRC, tests)
    cov = {1: False, 2: False, 3: False, 4: False, 5: False, 6: False}
    cov = set()
    for x, y in tests:
        cov.add(2)
        if x > 3 and y < 5:
            cov.add(3)
        else:
            cov.add(4)
            if x == 0:
                cov.add(5)
            else:
                cov.add(6)
    chk = len(cov)
    out.append(item("x_testing_tdd", 1,
        f"A test suite for this function has the calls {tests}.\n{SRC}The function has five executable lines: the if test, the elif test, and the three return statements. How many of those five lines does the suite run at least once?",
        key, chk, "line tracing during execution versus hand-evaluating the branch conditions",
        "A line counts only if some test reaches it.",
        "Work out which branch each test takes.",
        "Count the distinct lines reached across all tests."))
    # 2: mutants killed
    muts = [("x > 3", "x >= 3"), ("y < 5", "y <= 5"), ("x == 0", "x != 0"), ("x + y", "x - y"), ("x * y", "x + y"), ("and", "or")]
    rng = Random("tdd2")
    tests = [(rng.randint(0, 6), rng.randint(0, 8)) for _ in range(4)]
    key = 0
    for a, b in muts:
        mutated = SRC.replace(a, b, 1)
        if any(run(mutated, t) != run(SRC, t) for t in tests):
            key += 1

    def fn(gt, lt, eq, add, mul, conj):
        def g(x, y):
            if conj(gt(x, 3), lt(y, 5)):
                return add(x, y)
            elif eq(x, 0):
                return y
            return mul(x, y)
        return g

    base = dict(gt=operator.gt, lt=operator.lt, eq=operator.eq, add=operator.add, mul=operator.mul, conj=lambda p, q: p and q)
    variants = [dict(base, gt=operator.ge), dict(base, lt=operator.le), dict(base, eq=operator.ne),
                dict(base, add=operator.sub), dict(base, mul=operator.add), dict(base, conj=lambda p, q: p or q)]
    ref = fn(**base)
    chk = sum(1 for v in variants if any(fn(**v)(*t) != ref(*t) for t in tests))
    out.append(item("x_testing_tdd", 2,
        f"A function is:\n{SRC}Six mutants each change one thing: {muts} (replace the first matching text). A mutant is killed if at least one test gives a different result from the original function. The tests (x, y) are {tests}. How many mutants are killed?",
        key, chk, "executing mutated source versus a parametrised function with swapped operators",
        "Run every test on every mutant and compare with the original's output.",
        "A mutant survives when all tests agree with the original.",
        "Count the mutants for which some test differs."))
    # 3: smallest test set that kills all killable mutants
    rng = Random("tdd3")
    while True:
        pool = [(rng.randint(0, 6), rng.randint(0, 8)) for _ in range(8)]
        kills = []
        for t in pool:
            kills.append(sum(1 << i for i, (a, b) in enumerate(muts) if run(SRC.replace(a, b, 1), t) != run(SRC, t)))
        target = 0
        for k in kills:
            target |= k
        key = next(k for k in range(1, 9) if any(
            functools.reduce(operator.or_, (kills[i] for i in c)) == target for c in itertools.combinations(range(8), k)))
        if key >= 2:
            break
    best = 9
    for subset in range(1, 1 << 8):
        m = 0
        for i in range(8):
            if subset >> i & 1:
                m |= kills[i]
        if m == target:
            best = min(best, bin(subset).count("1"))
    chk = best
    out.append(item("x_testing_tdd", 3,
        f"A function is:\n{SRC}Six mutants each change one thing: {muts} (replace the first matching text). Candidate tests (x, y): {pool}. Using only the mutants that at least one candidate kills, what is the smallest number of candidate tests that together kill every one of those killable mutants?",
        key, chk, "combination search over executed mutants versus bitmask subset scan",
        "First find which mutants each candidate test kills.",
        "A mutant counts as killable if at least one candidate distinguishes it.",
        "Look for the smallest group of tests whose kill sets union to all killable mutants."))
    return out


# ---------------------------------------------------------------- trade-offs
def tradeoff_items():
    out = []
    # 1: weighted decision matrix
    rng = Random("trade1")
    while True:
        w = [rng.randint(1, 5) for _ in range(4)]
        opts = [[rng.randint(1, 10) for _ in range(4)] for _ in range(5)]
        sc = [sum(a * b for a, b in zip(w, o)) for o in opts]
        if sorted(sc)[-1] != sorted(sc)[-2]:
            break
    key = 1 + sc.index(max(sc))
    chk = int(np.argmax(np.array(opts) @ np.array(w))) + 1
    out.append(item("x_trade_offs", 1,
        f"Five designs are scored from 1 to 10 on four criteria: {opts}. The criteria weights are {w}. A design's total is the weighted sum of its scores. Which design number (1 to 5, in the listed order) has the highest total?",
        key, chk, "weighted sums in a loop versus matrix-vector product",
        "Multiply each score by its criterion weight and add across criteria.",
        "Compute all five totals.",
        "Pick the position of the largest total."))
    # 2: break-even volume
    rng = Random("trade2")
    while True:
        fa, va = rng.randint(2000, 9000), rng.randint(5, 20)
        fb, vb = rng.randint(200, 1500), rng.randint(21, 40)
        if fa > fb and vb > va and (fa - fb) % (vb - va) != 0:
            break
    key = -(-(fa - fb) // (vb - va))
    n = 0
    while fb + vb * n < fa + va * n:
        n += 1
    chk = n
    out.append(item("x_trade_offs", 2,
        f"Option A costs {fa} to set up and {va} per unit; option B costs {fb} to set up and {vb} per unit. B is cheaper at small volumes. What is the smallest whole number of units at which A's total cost is strictly lower than B's?",
        key, chk, "solving the cost inequality versus increasing volume until A is cheaper",
        "Compare total cost for each option: fixed plus per-unit times volume.",
        "Find the volume where the totals are equal, then step to the next whole number.",
        "A is strictly cheaper once volume exceeds the break-even point."))
    # 3: Pareto-optimal options
    rng = Random("trade3")
    while True:
        pts = list({(rng.randint(1, 12), rng.randint(1, 12), rng.randint(1, 12)) for _ in range(12)})
        # lower cost, lower latency, higher quality is better
        def dom(a, b):
            return a[0] <= b[0] and a[1] <= b[1] and a[2] >= b[2] and a != b
        key = sum(1 for p in pts if not any(dom(q, p) for q in pts))
        if 3 <= key <= 7:
            break
    arr = np.array(pts)
    chk = 0
    for i, p in enumerate(arr):
        better_eq = (arr[:, 0] <= p[0]) & (arr[:, 1] <= p[1]) & (arr[:, 2] >= p[2])
        better_eq[i] = False
        chk += int(not better_eq.any())
    out.append(item("x_trade_offs", 3,
        f"Twelve candidate designs have (cost, latency, quality): {pts}. Lower cost, lower latency and higher quality are better. A design is dominated if another design is at least as good on all three measures (and is a different design). How many designs are not dominated?",
        key, chk, "pairwise dominance function versus vectorised comparison over all points",
        "A design stays on the trade-off frontier when no other design matches or beats it on every measure.",
        "Compare each design against all others.",
        "Count the designs with no dominating partner."))
    return out


def generate(seed=0):
    if seed != 0:
        raise ValueError("quick_band2_c07 is deterministic and accepts seed=0 only")
    return (doc_items() + race_items() + hooks_items() + req_items() + srp_items()
            + integration_items() + tdd_items() + tradeoff_items())


if __name__ == "__main__":
    print(write_items(FAMILY, generate(seed=0)))
