"""Numeric, independently checked quick items for v42 chunk 30."""

import json
from itertools import combinations, permutations, product
from math import comb, factorial, gcd, isqrt
from pathlib import Path

FAMILY = "quick_v42_c30"
OUT = Path(__file__).resolve().parents[2] / "out" / f"{FAMILY}.jsonl"
_SEEN = {}


def _rec(items, skill, stem, value, independent, work, nudge, step):
    assert value == independent, (skill, stem, value, independent)
    k = _SEEN[skill] = _SEEN.get(skill, 0) + 1
    items.append({
        "id": f"g_{FAMILY}_{skill}_{k:02d}", "family": FAMILY,
        "question_text": stem, "source_kind": "generated", "needs_figure": False,
        "checked_by": "independent second computation",
        "key_receipt": {"method": "independent second computation", "value": str(value)},
        "solution": f"{work} The result is {value}.",
        "hint": {"nudge": nudge, "step": step}, "tests": [{"skill": skill, "w": 1.0}],
        "difficulty_parts": {"calculation": 2, "concepts": 2, "insight": 1, "length": 1},
        "difficulty_raw": 6, "format": "numeric", "answer": str(value),
        "answer_value": float(value), "tolerance": 0,
    })


from collections import deque


def _rr_wait_queue(bursts, q):
    rem = list(bursts)
    dq = deque(range(len(rem)))
    t, done = 0, {}
    while dq:
        i = dq.popleft()
        run = min(q, rem[i])
        t += run
        rem[i] -= run
        if rem[i]:
            dq.append(i)
        else:
            done[i] = t
    return sum(done[i] - bursts[i] for i in done)


def _rr_wait_ticks(bursts, q):
    rem = list(bursts)
    n = len(rem)
    wait = [0] * n
    order = list(range(n))
    while any(rem):
        i = order.pop(0)
        for _ in range(min(q, rem[i])):
            rem[i] -= 1
            for j in range(n):
                if j != i and rem[j] > 0:
                    wait[j] += 1
        if rem[i]:
            order.append(i)
    return sum(wait)


def _prio_wait_sort(jobs):
    t, tot = 0, 0
    for b, p in sorted(jobs, key=lambda x: x[1]):
        tot += t
        t += b
    return tot


def _prio_wait_scan(jobs):
    left = list(jobs)
    t, tot = 0, 0
    while left:
        j = min(left, key=lambda x: x[1])
        left.remove(j)
        tot += t
        t += j[0]
    return tot


def _paths(k):
    T = {"N": ["R"], "R": ["U"], "U": ["R", "W", "X"], "W": ["R"], "X": []}
    # A: dynamic programming over steps
    cur = {"N": 1}
    for _ in range(k):
        nxt = {}
        for s, c in cur.items():
            for d in T[s]:
                nxt[d] = nxt.get(d, 0) + c
        cur = nxt
    a = cur.get("X", 0)

    def dfs(s, left):
        if left == 0:
            return 1 if s == "X" else 0
        return sum(dfs(d, left - 1) for d in T[s])

    return a, dfs("N", k)


def _fork_tree(k):
    procs = [0]
    for _ in range(k):
        procs += [p for p in list(procs)]  # every process forks one child
    return len(procs)


def _fork_loop(n):
    procs = ["parent"]
    for i in range(n):
        # each iteration: only the parent forks; the child breaks out
        procs.append(f"child{i}")
    return len(procs)


def _dep_dataflow(stmts, succ, entry):
    # stmts: id -> (def, uses)
    IN = {s: set() for s in stmts}
    OUT = {s: set() for s in stmts}
    ch = True
    while ch:
        ch = False
        for s in stmts:
            preds = [p for p in stmts if s in succ[p]]
            IN[s] = set().union(*[OUT[p] for p in preds]) if preds else set()
            d, _ = stmts[s]
            new = {x for x in IN[s] if stmts[x][0] != d} | {s}
            if new != OUT[s]:
                OUT[s] = new
                ch = True
    return sum(1 for s, (d, uses) in stmts.items() for u in uses for x in IN[s] if stmts[x][0] == u)


def _dep_paths(stmts, succ, entry):
    pairs = set()

    def walk(s, last):
        d, uses = stmts[s]
        for u in uses:
            if u in last:
                pairs.add((last[u], s, u))
        nl = dict(last)
        nl[d] = s
        for t in succ[s]:
            walk(t, nl)

    walk(entry, {})
    return len(pairs)


def _slice_graph(prog, var):
    # prog: list of (def, uses); data-dependence graph, then backward reachability
    deps = {}
    last = {}
    for i, (d, uses) in enumerate(prog):
        deps[i] = {last[u] for u in uses if u in last}
        last[d] = i
    start = last[var]
    seen, st = set(), [start]
    while st:
        x = st.pop()
        if x in seen:
            continue
        seen.add(x)
        st += deps[x]
    return len(seen)


def _slice_weiser(prog, var):
    rel, n = {var}, 0
    for d, uses in reversed(prog):
        if d in rel:
            n += 1
            rel = (rel - {d}) | set(uses)
    return n


def _build(items):
    # priority_round_robin
    for bursts, q in (([10, 5, 8], 4), ([6, 3, 9, 2], 3), ([12, 4, 7, 5], 5)):
        _rec(items, "priority_round_robin",
             f"Processes with CPU bursts {bursts} all arrive at time 0 in this order and are scheduled by round robin with quantum {q}. What is the sum of their waiting times?",
             _rr_wait_queue(bursts, q), _rr_wait_ticks(bursts, q),
             "Waiting time is completion time minus burst time.",
             "Preempted processes go to the back of the queue.",
             "Simulate quantum by quantum and record each completion time.")
    for jobs in (([(6, 3), (2, 1), (8, 4), (3, 2)]), ([(5, 2), (9, 1), (4, 3)]), ([(7, 4), (1, 1), (3, 3), (2, 2), (6, 5)])):
        _rec(items, "priority_round_robin",
             f"Jobs given as (burst, priority) are {jobs}; all arrive at time 0 and a lower number means higher priority. With non-preemptive priority scheduling, what is the sum of the waiting times?",
             _prio_wait_sort(jobs), _prio_wait_scan(jobs),
             "Run jobs in priority order without preemption.",
             "A job's wait is the total burst of the jobs before it.",
             "Sort by priority and add up the start times.")
    # procedural_data_abstraction
    for m, k in ((2, 4), (3, 3), (2, 6)):
        count = sum(1 for L in range(k + 1) for _ in product(range(m), repeat=L))
        _rec(items, "procedural_data_abstraction",
             f"A stack abstract data type holds items drawn from {m} possible values and has capacity at most {k}. How many distinct stack contents (including the empty stack) are possible?",
             sum(m ** i for i in range(k + 1)), count,
             "Count the contents of each length and add them.",
             "Order matters in a stack.",
             "Sum m^i for i from 0 to the capacity.")
    for n in (5, 8, 11):
        deps = sum(1 for i in range(n) for j in range(n) if i < j)
        _rec(items, "procedural_data_abstraction",
             f"A system has {n} modules arranged in strict layers, one module per layer, where each module may use only modules in lower layers. How many different dependencies (ordered pairs 'uses') are allowed?",
             n * (n - 1) // 2, deps,
             "Each unordered pair gives exactly one allowed direction.",
             "A module cannot use itself or a higher module.",
             "Count pairs of modules.")
    # process_concept
    for k in (5, 7, 9):
        a, b = _paths(k)
        _rec(items, "process_concept",
             f"A process starts in New. The allowed transitions are New to Ready, Ready to Running, Running to Ready, Running to Waiting, Running to Terminated and Waiting to Ready. How many different sequences of exactly {k} transitions take it from New to Terminated?",
             a, b,
             "Count paths in the state diagram.",
             "Terminated has no outgoing transitions.",
             "Track how many paths reach each state after each step.")
    # process_creation
    for k in (2, 3, 5):
        _rec(items, "process_creation",
             f"A program calls fork() {k} times in a row, unconditionally, with no exit calls. Counting the original, how many processes exist at the end?",
             2 ** k, _fork_tree(k),
             "Every existing process doubles at each fork.",
             "Children also run the later fork calls.",
             "Compute 2 to the power of the number of forks.")
    for n in (3, 6, 9):
        _rec(items, "process_creation",
             f"A parent runs a loop i = 0..{n - 1} calling fork(); the child executes break immediately and exits the loop, while the parent continues. How many processes exist at the end, counting the parent?",
             n + 1, _fork_loop(n),
             "Only the parent keeps forking.",
             "Each iteration adds exactly one child.",
             "Add one to the iteration count.")
    # program_dependence_graph
    cfgs = (
        ({1: ("x", []), 2: ("y", ["x"]), 3: ("z", ["x"]), 4: ("w", ["y", "z"]), 5: ("x", ["w"]), 6: ("v", ["x", "w"])},
         {1: [2, 3], 2: [4], 3: [4], 4: [5], 5: [6], 6: []}),
        ({1: ("a", []), 2: ("b", ["a"]), 3: ("a", ["b"]), 4: ("c", ["a", "b"]), 5: ("d", ["c", "a"])},
         {1: [2], 2: [3, 4], 3: [5], 4: [5], 5: []}),
        ({1: ("p", []), 2: ("q", []), 3: ("r", ["p"]), 4: ("p", ["q"]), 5: ("s", ["p", "r"]), 6: ("t", ["s", "q"])},
         {1: [2], 2: [3, 4], 3: [5], 4: [5], 5: [6], 6: []}),
    )
    for stmts, succ in cfgs:
        text = "; ".join(f"S{i}: {d} = f({', '.join(u)})" for i, (d, u) in stmts.items())
        _rec(items, "program_dependence_graph",
             f"A program has statements {text}, with control flow edges {succ}, starting at S1. How many data-dependence edges (a definition reaching a use of the same variable) does its program dependence graph contain?",
             _dep_dataflow(stmts, succ, 1), _dep_paths(stmts, succ, 1),
             "A definition reaches a use if some path avoids a redefinition.",
             "Both branches of a split can reach the join.",
             "For each use, count the definitions of that variable that reach it.")
    # program_slicing
    progs = (
        ([("a", ["i"]), ("b", ["a"]), ("c", ["j"]), ("d", ["b", "c"]), ("e", ["a"]), ("f", ["d", "e"])], "d"),
        ([("x", []), ("y", ["x"]), ("x", ["y"]), ("z", ["x", "y"]), ("w", ["z"]), ("y", ["w"])], "z"),
        ([("s", []), ("t", ["s"]), ("u", ["t"]), ("s", ["u", "t"]), ("v", ["s"]), ("t", ["v"])], "t"),
    )
    for prog, var in progs:
        text = "; ".join(f"{d} = f({', '.join(u)})" for d, u in prog)
        _rec(items, "program_slicing",
             f"A straight-line program is: {text}. How many statements are in the backward static slice with respect to the final value of {var} at the end of the program?",
             _slice_graph(prog, var), _slice_weiser(prog, var),
             "Include statements the criterion depends on, directly or transitively.",
             "Follow the last definition of each used variable.",
             "Work backwards, keeping a set of relevant variables.")
    # programmable_logic_devices
    for n, m in ((3, 4), (4, 8), (5, 16)):
        _rec(items, "programmable_logic_devices",
             f"A ROM has {n} address lines and {m}-bit words. How many bits of storage does it hold?",
             2 ** n * m, sum(m for _ in range(2 ** n)),
             "One word per address.",
             "There are 2^n addresses.",
             "Multiply words by word width.")
    for n, p, m in ((4, 6, 3), (5, 8, 4), (3, 5, 2)):
        and_cells = sum(1 for _ in range(2 * n) for _ in range(p))
        or_cells = sum(1 for _ in range(p) for _ in range(m))
        _rec(items, "programmable_logic_devices",
             f"A PLA has {n} inputs (each available true and complemented), {p} product terms and {m} outputs. Both the AND plane and the OR plane are programmable. How many programmable crosspoints does it have?",
             2 * n * p + p * m, and_cells + or_cells,
             "The AND plane has 2n rows by p columns; the OR plane has p by m.",
             "Inputs come in true and complement form.",
             "Add the crosspoints of the two planes.")
    for n, t, m in ((4, 3, 4), (6, 4, 8), (5, 2, 6)):
        _rec(items, "programmable_logic_devices",
             f"A PAL has {n} inputs (true and complement lines), {m} outputs, and each output ORs a fixed {t} product terms. Only the AND plane is programmable. How many programmable crosspoints does it have?",
             2 * n * t * m, sum(2 * n for _ in range(t * m)),
             "Each product term can connect to any of 2n input lines.",
             "The OR plane is fixed.",
             "Multiply 2n by the total number of product terms.")
    # programmed_io
    for f, c in ((120_000_000, 40), (200_000_000, 25), (90_000_000, 30)):
        _rec(items, "programmed_io",
             f"A CPU at {f} Hz runs a polling loop that takes {c} cycles per transferred byte (including status checks). What is the maximum transfer rate in bytes per second?",
             f // c, len(range(0, f, c)),
             "Each byte occupies the CPU for c cycles.",
             "Rate = clock frequency / cycles per byte.",
             "Divide the clock rate by the cycles per byte.")
    for n, polls, c, t in ((1000, 12, 4, 20), (500, 30, 5, 10), (2000, 5, 8, 30)):
        total = 0
        for _ in range(n):
            total += polls * c + t
        _rec(items, "programmed_io",
             f"To read {n} bytes by programmed I/O, the CPU polls the status register {polls} times per byte on average at {c} cycles per poll, then spends {t} cycles transferring the byte. How many cycles does the whole transfer take?",
             n * (polls * c + t), total,
             "Per byte cost is polls times poll cost plus transfer cost.",
             "Multiply by the number of bytes.",
             "Compute one byte's cost, then multiply by n.")


def generate():
    _SEEN.clear()
    items = []
    _build(items)
    return items


if __name__ == "__main__":
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join(json.dumps(i, sort_keys=True) + "\n" for i in generate()))
