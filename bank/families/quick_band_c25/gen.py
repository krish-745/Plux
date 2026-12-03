"""Three code-solved, independently re-derived hard checks for each T193 missing CS unit (chunk 25)."""
import random
from functools import lru_cache
from itertools import accumulate
from math import comb

from bank.common import PARTS, write_items

FAMILY = "quick_band_c25"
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


# 1. Stack applications ---------------------------------------------------------------------------------------
def longest_valid_stack(s):
    stack, best = [-1], 0
    for i, ch in enumerate(s):
        if ch == "(":
            stack.append(i)
        else:
            stack.pop()
            if stack:
                best = max(best, i - stack[-1])
            else:
                stack.append(i)
    return best


def longest_valid_brute(s):
    def balanced(t):
        depth = 0
        for ch in t:
            depth += 1 if ch == "(" else -1
            if depth < 0:
                return False
        return depth == 0
    return max((j - i for i in range(len(s)) for j in range(i + 2, len(s) + 1, 2) if balanced(s[i:j])), default=0)


PREC = {"+": 1, "-": 1, "*": 2, "^": 3}


def shunting(tokens):
    out, ops = [], []
    for t in tokens:
        if t.isdigit():
            out.append(t)
        elif t == "(":
            ops.append(t)
        elif t == ")":
            while ops[-1] != "(":
                out.append(ops.pop())
            ops.pop()
        else:
            while ops and ops[-1] != "(" and (PREC[ops[-1]] > PREC[t] or (PREC[ops[-1]] == PREC[t] and t != "^")):
                out.append(ops.pop())
            ops.append(t)
    return out + ops[::-1]


def eval_postfix(post):
    st = []
    for t in post:
        if t.isdigit():
            st.append(int(t))
        else:
            b, a = st.pop(), st.pop()
            st.append({"+": a + b, "-": a - b, "*": a * b, "^": a ** b}[t])
    return st[0]


def peak_postfix(post):
    depth = peak = 0
    for t in post:
        depth += 1 if t.isdigit() else -1
        peak = max(peak, depth)
    return peak


def need_tree(tokens):
    # Recursive-descent tree: needed operand-stack depth is max(left, right + 1) for left-to-right evaluation.
    pos = [0]

    def atom():
        t = tokens[pos[0]]; pos[0] += 1
        if t == "(":
            v = expr(0); pos[0] += 1
            return v
        return 1

    def expr(minp):
        left = atom()
        while pos[0] < len(tokens) and tokens[pos[0]] in PREC and PREC[tokens[pos[0]]] >= minp:
            op = tokens[pos[0]]; pos[0] += 1
            right = expr(PREC[op] if op == "^" else PREC[op] + 1)
            left = max(left, right + 1)
        return left
    return expr(0)


def stack_applications():
    rnd = random.Random(2501)
    out = []
    s = "".join(rnd.choice("(()") if rnd.random() < 0.5 else rnd.choice("()") for _ in range(30))
    while longest_valid_stack(s) < 6:
        s = "".join(rnd.choice("(()") if rnd.random() < 0.5 else rnd.choice("()") for _ in range(30))
    out.append(item("stack_applications", 1, f"For the string of parentheses {s}, what is the length of the longest contiguous substring that is a balanced parenthesis sequence?", longest_valid_stack(s), longest_valid_brute(s), "index-stack scan", "brute-force balance test on every even-length substring", "Keep the index just before the current balanced run on a stack.", "Push indices of unmatched '(' and a sentinel; pop on ')'.", "Measure each run as the current index minus the new stack top."))
    toks = "7 + 3 * 2 ^ 2 ^ 2 - ( 4 + 1 ) * ( 6 - 2 ) ^ 2 + 5".split()
    py = " ".join(toks).replace("^", "**")
    out.append(item("stack_applications", 2, f"Convert {' '.join(toks)} to postfix with the shunting-yard algorithm (^ is right-associative and binds tighter than * which binds tighter than + and -; left-associative otherwise), then evaluate the postfix expression with an operand stack. What is the value?", eval_postfix(shunting(toks)), eval(py), "shunting-yard conversion and operand-stack evaluation", "direct evaluation with the same operator precedence", "Higher precedence operators leave the operator stack first; ^ chains group to the right.", "Produce the postfix string, then reduce with a stack.", "Evaluate left to right, applying each operator to the top two values."))
    toks = "( a + b ) * ( c - ( d + e * f ) ) + g * ( h + i )".replace("a", "1").replace("b", "2").replace("c", "3").replace("d", "4").replace("e", "5").replace("f", "6").replace("g", "7").replace("h", "8").replace("i", "9").split()
    out.append(item("stack_applications", 3, f"Evaluate {' '.join(toks)} by converting it to postfix and executing the postfix with an operand stack. What is the maximum number of values on the operand stack at any moment during execution?", peak_postfix(shunting(toks)), need_tree(toks), "postfix execution with a stack-depth counter", "left-to-right evaluation-tree depth recurrence", "Every operand pushes one value and every binary operator replaces two values by one.", "Convert to postfix first, then track the stack height after each token.", "Take the largest height reached."))
    return out


# 2. Stack implementations ----------------------------------------------------------------------------------------------
def two_stack_array(n, ops):
    arr, t1, t2, fails = [None] * n, -1, n, 0
    for which, kind in ops:
        if kind == "push":
            if t1 + 1 == t2:
                fails += 1
            elif which == 1:
                t1 += 1; arr[t1] = 1
            else:
                t2 -= 1; arr[t2] = 2
        elif which == 1:
            if t1 == -1:
                fails += 1
            else:
                t1 -= 1
        elif t2 == n:
            fails += 1
        else:
            t2 += 1
    return fails


def two_stack_heights(n, ops):
    h, fails = {1: 0, 2: 0}, 0
    for which, kind in ops:
        if kind == "push":
            if h[1] + h[2] == n:
                fails += 1
            else:
                h[which] += 1
        elif h[which] == 0:
            fails += 1
        else:
            h[which] -= 1
    return fails


def three_stack_segments(n, ops):
    seg = n // 3
    tops = [i * seg - 1 for i in range(3)]
    base = [i * seg - 1 for i in range(3)]
    fails = 0
    for which, kind in ops:
        w = which - 1
        if kind == "push":
            if tops[w] == base[w] + seg:
                fails += 1
            else:
                tops[w] += 1
        elif tops[w] == base[w]:
            fails += 1
        else:
            tops[w] -= 1
    return fails


def three_stack_counters(n, ops):
    cap, h, fails = n // 3, [0, 0, 0], 0
    for which, kind in ops:
        w = which - 1
        if kind == "push":
            if h[w] >= cap:
                fails += 1
            else:
                h[w] += 1
        elif h[w] == 0:
            fails += 1
        else:
            h[w] -= 1
    return fails


def linked_peak_sim(ops, node):
    heap, peak = [], 0
    for kind in ops:
        if kind == "push":
            heap.append(node)
        elif heap:
            heap.pop()
        peak = max(peak, sum(heap))
    return peak


def linked_peak_prefix(ops, node):
    height, deltas = 0, []
    for kind in ops:
        if kind == "push":
            height += 1
        elif height:
            height -= 1
        deltas.append(height)
    return max(deltas) * node


def stack_implementations():
    rnd = random.Random(2502)
    out = []
    n = 10
    ops = [(rnd.choice((1, 2)), "push" if rnd.random() < 0.62 else "pop") for _ in range(40)]
    text = " ".join(f"{k[0].upper()}{w}" for w, k in ops)
    out.append(item("stack_implementations", 1, f"Two stacks share one array of {n} cells: stack 1 grows up from cell 0 and stack 2 grows down from cell {n-1}. Operations (P1 = push onto stack 1, O2 = pop from stack 2, and so on): {text}. A push fails only when the array is completely full; a pop fails when its stack is empty. How many operations fail?", two_stack_array(n, ops), two_stack_heights(n, ops), "index-pointer simulation of the shared array", "height counters for the two stacks", "The array is full when the two tops meet, regardless of which stack owns the cells.", "Track both stack tops, or both heights.", "Count each failed operation once."))
    n = 15
    ops = [(rnd.choice((1, 2, 3)), "push" if rnd.random() < 0.65 else "pop") for _ in range(45)]
    text = " ".join(f"{k[0].upper()}{w}" for w, k in ops)
    out.append(item("stack_implementations", 2, f"Three stacks share an array of {n} cells in fixed equal segments (cells 0-4, 5-9, 10-14, each stack growing upward within its own segment). Operations (P2 = push onto stack 2, O3 = pop from stack 3, ...): {text}. A push fails when its own segment is full; a pop fails when its stack is empty. How many operations fail?", three_stack_segments(n, ops), three_stack_counters(n, ops), "base and top pointer simulation of segments", "per-stack height counters against segment capacity", "Each stack can only use its own segment, even if other segments have free cells.", "Track each stack's top relative to its segment.", "Count failed pushes and failed pops."))
    ops = ["push" if rnd.random() < 0.6 else "pop" for _ in range(40)]
    node = 32
    text = " ".join("P" if k == "push" else "O" for k in ops)
    out.append(item("stack_implementations", 3, f"A linked-list stack allocates one {node}-byte node per push and frees it on pop (a pop on an empty stack does nothing). Operations (P = push, O = pop): {text}. What is the peak number of bytes held by the stack's nodes?", linked_peak_sim(ops, node), linked_peak_prefix(ops, node), "allocation list simulation", "maximum running stack height times node size", "Memory use is the number of live nodes times the node size.", "Track the stack height, remembering pops on an empty stack do nothing.", "Multiply the maximum height by the node size."))
    return out


# 3. Stack operations --------------------------------------------------------------------------------------------------------
def stack_ops_aux(ops):
    main, mins, maxs, total = [], [], [], 0
    for op in ops:
        if op[0] == "push":
            main.append(op[1]); mins.append(min(op[1], mins[-1]) if mins else op[1]); maxs.append(max(op[1], maxs[-1]) if maxs else op[1])
        elif op[0] == "pop":
            total += main.pop(); mins.pop(); maxs.pop()
        elif op[0] == "top":
            total += main[-1]
        elif op[0] == "min":
            total += mins[-1]
        else:
            total += maxs[-1]
    return total


def stack_ops_scan(ops):
    data, total = [], 0
    for op in ops:
        if op[0] == "push":
            data.append(op[1])
        elif op[0] == "pop":
            total += data.pop()
        elif op[0] == "top":
            total += data[-1]
        elif op[0] == "min":
            total += min(data)
        else:
            total += max(data)
    return total


def stack_perms_generate(n, first):
    results = set()

    def go(nxt, stack, outp):
        if len(outp) == n:
            results.add(tuple(outp)); return
        if nxt <= n:
            go(nxt + 1, stack + [nxt], outp)
        if stack:
            go(nxt, stack[:-1], outp + [stack[-1]])
    go(1, [], [])
    return sum(1 for p in results if p[0] == first)


def stack_perms_dp(n, first):
    @lru_cache(None)
    def paths(pushed, size, remaining_pops):
        if pushed == n:
            return 1
        total = paths(pushed + 1, size + 1, remaining_pops)
        if size:
            total += paths(pushed, size - 1, remaining_pops)
        return total
    # after `first` pushes and one pop the first output is `first`; count completions.
    return _complete(n, first)


def _complete(n, first):
    @lru_cache(None)
    def ways(pushed, size):
        if pushed == n:
            return 1
        res = ways(pushed + 1, size + 1)
        if size:
            res += ways(pushed, size - 1)
        return res
    return ways(first, first - 1)


def stack_operations():
    rnd = random.Random(2503)
    out = []
    for i, kinds in enumerate([("min", "top"), ("max", "min"), ("top", "max", "min")], 1):
        if i == 3:
            break
        ops, size = [], 0
        for _ in range(26):
            r = rnd.random()
            if size < 2 or r < 0.5:
                ops.append(("push", rnd.randint(1, 30))); size += 1
            elif r < 0.7:
                ops.append(("pop",)); size -= 1
            else:
                ops.append((rnd.choice(kinds),))
        text = " ".join(f"push({o[1]})" if o[0] == "push" else f"{o[0]}()" for o in ops)
        out.append(item("stack_operations", i, f"A stack starts empty. Operations run in order: {text}. pop() returns and removes the top; top() returns the top; min() and max() return the smallest and largest value currently on the stack. All queries are on a non-empty stack. What is the sum of every value returned by pop, top, min and max?", stack_ops_aux(ops), stack_ops_scan(ops), "main stack with running-min and running-max stacks", "direct scan of the live stack for every query", "A running-min or running-max stack stores the extreme value as of each depth.", "Replay the stack, answering each query from the current contents.", "Add all returned values."))
    n, first = 8, 4
    out.append(item("stack_operations", 3, f"The numbers 1..{n} are pushed in increasing order, and pops may be interleaved arbitrarily (every pushed number is eventually popped). The pop order forms an output permutation. How many distinct achievable output permutations begin with {first}?", stack_perms_generate(n, first), stack_perms_dp(n, first), "generation of all stack-achievable permutations", "path-counting over (pushed, stack size) states", "Popping 4 first forces 1, 2, 3 and 4 to be pushed and 3 values left on the stack.", "Count completions of the push-pop sequence after the first pop.", "Count the remaining push-pop interleavings from the state after the first pop."))
    return out


# 4. Static versus dynamic scoping -----------------------------------------------------------------------------------------------
PROGS = [
    {"main": (None, {"x": 10, "y": 1}, [("call", "P"), ("out", "x"), ("call", "Q"), ("out", "y")]),
     "P": ("main", {"x": 5}, [("call", "R"), ("out", "x")]),
     "Q": ("main", {"y": 20}, [("add", "x", 2), ("call", "R"), ("out", "y")]),
     "R": ("main", {}, [("add", "x", 3), ("add", "y", 4), ("out", "x"), ("out", "y")])},
    {"main": (None, {"a": 4, "b": 7}, [("call", "S"), ("out", "a"), ("call", "T"), ("out", "b")]),
     "S": ("main", {"b": 2}, [("add", "a", 5), ("call", "U"), ("out", "b")]),
     "T": ("main", {"a": 9}, [("call", "U"), ("add", "b", 1), ("out", "a")]),
     "U": ("main", {}, [("add", "a", 3), ("add", "b", 2), ("out", "a"), ("out", "b")])},
    {"main": (None, {"k": 1, "m": 2}, [("call", "A"), ("out", "k"), ("out", "m")]),
     "A": ("main", {"k": 10}, [("call", "B"), ("add", "k", 1), ("out", "k")]),
     "B": ("A", {"m": 20}, [("add", "k", 2), ("call", "C"), ("out", "m")]),
     "C": ("main", {}, [("add", "k", 4), ("add", "m", 8), ("out", "k"), ("out", "m")])},
]


def run_scoped(prog, mode):
    outs, stack = [], []

    def find(name, frame_idx):
        while frame_idx is not None:
            f = stack[frame_idx]
            if name in f["vars"]:
                return f
            frame_idx = f["static"] if mode == "static" else (frame_idx - 1 if frame_idx > 0 else None)
        raise KeyError(name)

    def call(name):
        parent, local, body = prog[name]
        static = None
        if parent is not None:
            static = next(i for i in range(len(stack) - 1, -1, -1) if stack[i]["name"] == parent)
        stack.append({"name": name, "vars": dict(local), "static": static})
        me = len(stack) - 1
        for st in body:
            if st[0] == "call":
                call(st[1])
            elif st[0] == "add":
                find(st[1], me)["vars"][st[1]] += st[2]
            else:
                outs.append(find(st[1], me)["vars"][st[1]])
        stack.pop()
    call("main")
    return outs


def run_shallow_dynamic(prog):
    cells, outs = {}, []

    def call(name):
        _, local, body = prog[name]
        saved = {v: cells.get(v) for v in local}
        cells.update(local)
        for st in body:
            if st[0] == "call":
                call(st[1])
            elif st[0] == "add":
                cells[st[1]] += st[2]
            else:
                outs.append(cells[st[1]])
        for v, old in saved.items():
            if old is None:
                del cells[v]
            else:
                cells[v] = old
    call("main")
    return outs


def run_python_static(prog):
    def emit(name, indent):
        parent, local, body = prog[name]
        pad = "    " * indent
        lines = [f"{pad}def {name}():"]
        chain, p = [], parent
        while p is not None:
            chain.append(p); p = prog[p][0]
        nonlocal_vars = sorted({st[1] for st in body if st[0] == "add" and st[1] not in local})
        if nonlocal_vars:
            lines.append(f"{pad}    nonlocal {', '.join(nonlocal_vars)}")
        for v, init in local.items():
            lines.append(f"{pad}    {v} = {init}")
        for child, (cp, _, _) in prog.items():
            if cp == name:
                lines += emit(child, indent + 1)
        for st in body:
            if st[0] == "call":
                lines.append(f"{pad}    {st[1]}()")
            elif st[0] == "add":
                lines.append(f"{pad}    {st[1]} += {st[2]}")
            else:
                lines.append(f"{pad}    OUT.append({st[1]})")
        return lines
    ns = {"OUT": []}
    exec("\n".join(emit("main", 0)) + "\nmain()", ns)
    return ns["OUT"]


def render_prog(prog):
    parts = []
    for name, (parent, local, body) in prog.items():
        stmts = "; ".join(f"call {s[1]}" if s[0] == "call" else f"{s[1]} = {s[1]} + {s[2]}" if s[0] == "add" else f"print {s[1]}" for s in body)
        decl = ", ".join(f"{k} = {v}" for k, v in local.items()) or "no variables"
        where = f"nested in {parent}" if parent else "the main program"
        parts.append(f"{name} ({where}; declares {decl}): {stmts}")
    return " | ".join(parts)


def static_dynamic_scoping():
    out = []
    specs = [("dynamic", 0), ("static", 1), ("diff", 2)]
    for i, (mode, k) in enumerate(specs, 1):
        prog = PROGS[k]
        st, dyn = run_scoped(prog, "static"), run_scoped(prog, "dynamic")
        if mode == "dynamic":
            a, b = sum(dyn), sum(run_shallow_dynamic(prog))
            ask = "dynamic scoping (a free variable refers to the most recently activated procedure that declares it)"
        elif mode == "static":
            a, b = sum(st), sum(run_python_static(prog))
            ask = "static (lexical) scoping"
        else:
            a, b = sum(st) - sum(dyn), sum(run_python_static(prog)) - sum(run_shallow_dynamic(prog))
            ask = "static and then dynamic scoping; report (sum of printed values under static scoping) minus (sum under dynamic scoping)"
        out.append(item("static_dynamic_scoping", i, f"Procedures, each with its own declarations and body; execution starts by running main. {render_prog(prog)}. Assignments update the nearest variable of that name in scope; print writes a value. Run the program under {ask}. What number do you get? (Without the difference, give the sum of all printed values.)", a, b, "interpreter with static or dynamic chain lookup", {"dynamic": "shallow-binding dynamic scope with save and restore", "static": "generated Python with nested closures", "diff": "closure-based static run minus shallow-binding dynamic run"}[mode], "A free variable's meaning depends on the lexical nest (static) or on the call chain (dynamic).", "Trace each call, choosing where every variable name resolves under the requested rule.", "Add the printed values."))
    return out


# 5. Strassen matrix multiplication ---------------------------------------------------------------------------------------------------
def madd(a, b, sub, ctr):
    ctr["adds"] += len(a) * len(a)
    return [[x - y if sub else x + y for x, y in zip(ra, rb, strict=True)] for ra, rb in zip(a, b, strict=True)]


def classical(a, b, ctr):
    n = len(a)
    ctr["mults"] += n ** 3
    ctr["adds"] += n * n * (n - 1)
    return [[sum(a[i][k] * b[k][j] for k in range(n)) for j in range(n)] for i in range(n)]


def strassen(a, b, cut, ctr):
    n = len(a)
    if n <= cut:
        return classical(a, b, ctr)
    h = n // 2
    q = lambda m, r, c: [row[c * h:(c + 1) * h] for row in m[r * h:(r + 1) * h]]
    a11, a12, a21, a22 = q(a, 0, 0), q(a, 0, 1), q(a, 1, 0), q(a, 1, 1)
    b11, b12, b21, b22 = q(b, 0, 0), q(b, 0, 1), q(b, 1, 0), q(b, 1, 1)
    m1 = strassen(madd(a11, a22, 0, ctr), madd(b11, b22, 0, ctr), cut, ctr)
    m2 = strassen(madd(a21, a22, 0, ctr), b11, cut, ctr)
    m3 = strassen(a11, madd(b12, b22, 1, ctr), cut, ctr)
    m4 = strassen(a22, madd(b21, b11, 1, ctr), cut, ctr)
    m5 = strassen(madd(a11, a12, 0, ctr), b22, cut, ctr)
    m6 = strassen(madd(a21, a11, 1, ctr), madd(b11, b12, 0, ctr), cut, ctr)
    m7 = strassen(madd(a12, a22, 1, ctr), madd(b21, b22, 0, ctr), cut, ctr)
    c11 = madd(madd(madd(m1, m4, 0, ctr), m5, 1, ctr), m7, 0, ctr)
    c12 = madd(m3, m5, 0, ctr)
    c21 = madd(m2, m4, 0, ctr)
    c22 = madd(madd(madd(m1, m2, 1, ctr), m3, 0, ctr), m6, 0, ctr)
    return [r1 + r2 for r1, r2 in zip(c11, c12, strict=True)] + [r1 + r2 for r1, r2 in zip(c21, c22, strict=True)]


def strassen_counts_formula(n, cut):
    levels, size = 0, n
    while size > cut:
        size //= 2; levels += 1
    mults = 7 ** levels * size ** 3
    adds, mult_calls, s = 0, 1, n
    for _ in range(levels):
        adds += mult_calls * 18 * (s // 2) ** 2
        mult_calls *= 7; s //= 2
    adds += mult_calls * size * size * (size - 1)
    return mults, adds


def strassen_matrix_multiplication():
    rnd = random.Random(2505)
    out = []
    for i, (n, cut, ask) in enumerate([(32, 4, "mults"), (32, 8, "adds"), (48, 16, "total")], 1):
        padded = 1
        while padded < n:
            padded *= 2
        a = [[rnd.randint(-5, 5) if r < n and c < n else 0 for c in range(padded)] for r in range(padded)]
        b = [[rnd.randint(-5, 5) if r < n and c < n else 0 for c in range(padded)] for r in range(padded)]
        ctr = {"mults": 0, "adds": 0}
        prod = strassen(a, b, cut, ctr)
        assert prod == [[sum(a[r][k] * b[k][c] for k in range(padded)) for c in range(padded)] for r in range(padded)]
        fm, fa = strassen_counts_formula(padded, cut)
        pick = {"mults": (ctr["mults"], fm), "adds": (ctr["adds"], fa), "total": (ctr["mults"] + ctr["adds"], fm + fa)}[ask]
        what = {"mults": "scalar multiplications", "adds": "scalar additions and subtractions (matrix additions and the classical base cases)", "total": "scalar multiplications plus scalar additions and subtractions"}[ask]
        pad = f" Pad the {n} x {n} matrices with zeros up to the next power of two." if padded != n else ""
        out.append(item("strassen_matrix_multiplication", i, f"Strassen's algorithm (7 recursive products and 18 matrix additions or subtractions per level) multiplies two {n} x {n} matrices, switching to the classical triple loop (n^3 multiplications and n^2(n-1) additions) when the size is {cut} or less.{pad} How many {what} are performed in total?", pick[0], pick[1], "instrumented Strassen run checked against classical multiplication", "closed-form level-by-level operation counts", "Each level makes 7 half-size products and does 18 half-size matrix additions.", "Find the number of levels until the cutoff, then count base cases and additions per level.", "Add the per-level additions to the classical base-case work."))
    return out


# 6. Strings and languages ----------------------------------------------------------------------------------------------------------------
def strings_languages():
    out = []
    l1, l2 = ["a", "ab", "aba", "b", "bab"], ["ba", "a", "bab", "ab", "aba"]
    a = len({x + y for x in l1 for y in l2})
    pairs = {}
    for x in l1:
        for y in l2:
            pairs.setdefault(x + y, 0)
            pairs[x + y] += 1
    out.append(item("strings_languages", 1, f"L1 = {l1} and L2 = {l2}. How many distinct strings are in the concatenation L1L2?", a, len(pairs), "set of all pairwise concatenations", "multiset grouping of concatenations by string", "Different pairs can concatenate to the same string.", "List every product and merge duplicates.", "Count the distinct results."))
    words = ["a", "ab", "bb", "aab"]
    n = 9

    def in_star(s):
        ok = [True] + [False] * len(s)
        for i in range(1, len(s) + 1):
            ok[i] = any(i >= len(w) and ok[i - len(w)] and s[i - len(w):i] == w for w in words)
        return ok[-1]
    level, gen = {""}, {""}
    for _ in range(n):
        level = {s + w for s in level for w in words if len(s + w) <= n}
        gen |= level
    gen = {s for s in gen if len(s) <= n}
    from itertools import product
    b = sum(1 for length in range(n + 1) for t in product("ab", repeat=length) if in_star("".join(t)))
    out.append(item("strings_languages", 2, f"Over {{a,b}}, let L = {words}. How many strings of length at most {n} (including the empty string) belong to L*?", len(gen), b, "generation of all concatenations of words up to the length bound", "membership dynamic programming over every string of length at most 9", "L* contains the empty string and every concatenation of words from L.", "Build strings by appending words until the length bound, removing duplicates.", "Count distinct strings, including the empty one."))
    lang = ["abba", "abab", "baab", "aabb", "abbab", "bbab"]
    prefixes = {w[:k] for w in lang for k in range(len(w) + 1)}
    trie, nodes = {}, 1
    for w in lang:
        cur = trie
        for ch in w:
            if ch not in cur:
                cur[ch] = {}; nodes += 1
            cur = cur[ch]
    out.append(item("strings_languages", 3, f"For the finite language L = {lang}, how many distinct prefixes (including the empty string and the words themselves) do the words of L have in total?", len(prefixes), nodes, "set of all prefixes", "trie node count", "A prefix is shared by every word that starts with it.", "List prefixes by length, merging shared ones.", "Count the distinct prefixes."))
    return out


# 7. Structural hazards ------------------------------------------------------------------------------------------------------------------------
MEM_OPS = {"L", "S"}


def stage_cycles(ins, stage):
    return 3 if (ins == "M" and stage == 2) else 1


def pipeline_cycles_sim(prog):
    n = len(prog)
    occ, left = [None] * 5, [0] * 5
    occ[0], left[0], nxt, done, cycle = 0, 1, 1, 0, 1
    while True:
        if occ[4] is not None:
            done += 1
            if done == n:
                return cycle
        for s in range(5):
            if occ[s] is not None and left[s] > 0:
                left[s] -= 1
        for s in (4, 3, 2, 1, 0):
            if occ[s] is None or left[s] > 0:
                continue
            if s == 4:
                occ[4] = None
            elif occ[s + 1] is None:
                occ[s + 1], left[s + 1] = occ[s], stage_cycles(prog[occ[s]], s + 1)
                occ[s] = None
        if occ[0] is None and nxt < n and not (occ[3] is not None and prog[occ[3]] in MEM_OPS):
            occ[0], left[0] = nxt, 1
            nxt += 1
        cycle += 1


def pipeline_cycles_table(prog):
    n = len(prog)
    enter = [[0] * 5 for _ in range(n)]
    busy = set()
    for i, ins in enumerate(prog):
        if i == 0:
            enter[0][0] = 1
        else:
            t = enter[i - 1][1]
            while t in busy:
                t += 1
            enter[i][0] = t
        for s in range(1, 5):
            t = enter[i][s - 1] + stage_cycles(ins, s - 1)
            if i > 0:
                t = max(t, enter[i - 1][s + 1] if s < 4 else enter[i - 1][4] + 1)
            enter[i][s] = t
        if ins in MEM_OPS:
            busy.update(range(enter[i][3], enter[i][4]))
    return enter[-1][4]


def structural_hazards():
    rnd = random.Random(2507)
    out = []
    for i, length in enumerate([8, 10, 12], 1):
        prog = "".join(rnd.choice("AALSM") for _ in range(length))
        out.append((i, prog))
    items = []
    for i, prog in out:
        a, b = pipeline_cycles_sim(prog), pipeline_cycles_table(prog)
        text = " ".join({"A": "ALU", "L": "LW", "S": "SW", "M": "MUL"}[c] for c in prog)
        items.append(item("structural_hazards", i, f"A five-stage in-order pipeline (IF, ID, EX, MEM, WB) has no forwarding hazards to consider, but it has one memory port shared by instruction fetch and data access: an IF cannot happen in a cycle when a LW or SW is in MEM. A MUL keeps EX busy for 3 cycles. Instructions never overtake each other and a stage is entered only when the previous occupant has left it. The program is {text}. In how many cycles does the last instruction finish WB? (The first IF is in cycle 1.)", a, b, "cycle-by-cycle pipeline simulation", "stage-entry time recurrence with a memory-port reservation set", "A blocked stage holds back every earlier stage behind it.", "Track each instruction's stage entry times; fetches skip cycles when the memory port is busy.", "The answer is the WB cycle of the last instruction."))
    return items


# 8. Symbol tables ---------------------------------------------------------------------------------------------------------------------------------
def symbol_ops(rnd, count):
    ops, level, declared = [], 0, [set()]
    while len(ops) < count:
        r = rnd.random()
        if r < 0.2 and level < 3:
            ops.append(("enter",)); level += 1; declared.append(set())
        elif r < 0.35 and level > 0:
            ops.append(("exit",)); level -= 1; declared.pop()
        elif r < 0.65:
            name = rnd.choice("abcdef")
            if name not in declared[-1]:
                ops.append(("decl", name)); declared[-1].add(name)
        else:
            ops.append(("look", rnd.choice("abcdef")))
    return ops


def symbols_stack(ops):
    tables, searched = [{}], 0
    for op in ops:
        if op[0] == "enter":
            tables.append({})
        elif op[0] == "exit":
            tables.pop()
        elif op[0] == "decl":
            tables[-1][op[1]] = True
        else:
            for steps, table in enumerate(reversed(tables), 1):
                if op[1] in table:
                    searched += steps
                    break
            else:
                searched += len(tables)
    return searched


def symbols_chains(ops):
    chains, undo, level, searched = {}, [[]], 0, 0
    for op in ops:
        if op[0] == "enter":
            level += 1; undo.append([])
        elif op[0] == "exit":
            for name in undo.pop():
                chains[name].pop()
            level -= 1
        elif op[0] == "decl":
            chains.setdefault(op[1], []).append(level); undo[-1].append(op[1])
        else:
            c = chains.get(op[1])
            searched += (level - c[-1] + 1) if c else level + 1
    return searched


def symbol_tables():
    rnd = random.Random(2508)
    out = []
    for i, count in enumerate([26, 30, 34], 1):
        ops = symbol_ops(rnd, count)
        text = " ".join("{" if o[0] == "enter" else "}" if o[0] == "exit" else f"decl {o[1]}" if o[0] == "decl" else f"use {o[1]}" for o in ops)
        out.append(item("symbol_tables", i, f"A compiler keeps one symbol table per scope in a stack; a lookup searches from the innermost table outward and counts every table it examines (a failed lookup examines all tables). The global scope exists at the start. In this token stream, '{{' opens a scope, '}}' closes it, 'decl x' declares x in the current scope and 'use x' looks x up: {text}. What is the total number of tables examined by all lookups?", symbols_stack(ops), symbols_chains(ops), "stack of per-scope tables", "single hash table with shadowing chains and per-scope undo lists", "A lookup examines tables until it finds the declaring scope.", "Track the current nesting depth and each name's innermost declaring scope.", "For each use, add (current depth - declaring depth + 1), or depth + 1 if undeclared."))
    return out


def generate(seed=0):
    if seed != 0:
        raise ValueError(f"{FAMILY} is deterministic and accepts seed=0 only")
    return [it for build in (stack_applications, stack_implementations, stack_operations, static_dynamic_scoping,
                             strassen_matrix_multiplication, strings_languages, structural_hazards, symbol_tables) for it in build()]


if __name__ == "__main__":
    print(write_items(FAMILY, generate(seed=0)))
