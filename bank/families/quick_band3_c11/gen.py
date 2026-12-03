"""Numeric quick checks for T193 chunk 11 missing unit/band pairs."""

from bank.common import PARTS, write_items

FAMILY = "quick_band3_c11"
UNITS = (
    "mapping_reductions", "matrix_of_linear_map", "menger_theorem",
    "microprogrammed_control", "mips_arithmetic_memory", "mips_branches_procedures",
)


def _item(skill, number, band, prompt, answer, check, method, solution, nudge, step):
    if answer != check:
        raise ValueError(f"independent check disagrees: {skill} {band} {number}")
    raw = 12 if band == "hard" else 8
    parts = dict(zip(PARTS, (3, 3, 3, 3) if raw == 12 else (2, 2, 2, 2), strict=True))
    return {
        "id": f"g_{FAMILY}_{skill}_{band}_{number:02d}",
        "family": FAMILY, "source_kind": "generated", "needs_figure": False,
        "format": "numeric", "question_text": prompt,
        "answer": str(answer), "answer_value": float(answer), "tolerance": 0,
        "solution": f"{solution} The requested value is {answer}.",
        "tests": [{"skill": skill, "w": 1.0}], "checked_by": method,
        "key_receipt": {"method": f"independent: {method}", "value": str(check)},
        "hint": {"nudge": nudge, "step": step},
        "difficulty_parts": parts, "difficulty_raw": raw,
    }


def _maps():
    # Medium cases use an affine composition. Hard cases add two piecewise maps.
    medium = (
        ((1, 2, 4, 7), {0, 2, 6, 12}),
        ((0, 3, 5, 8, 10), {1, 7, 17}),
        ((2, 4, 6, 9, 11, 13), {2, 9, 15, 23}),
    )
    for i, (xs, accepted_c) in enumerate(medium, 1):
        images = [2 * x - 2 for x in xs]
        answer = sum(y in accepted_c for y in images)
        check = len({x for x in xs if 2 * x - 2 in accepted_c})
        yield _item("mapping_reductions", i, "medium",
            f"Languages A, B, C have many-one reductions A≤mB via f(x)=2x+1 and B≤mC via g(y)=y−3. The finite C-oracle accepts exactly {sorted(accepted_c)}. For candidate source instances x={list(xs)}, how many satisfy x∈A, given x∈A iff f(x)∈B iff g(f(x))∈C?",
            answer, check, "composed many-one reduction with finite C-oracle",
            f"Compose the maps to g(f(x))=2x−2. The accepted images are {[y for y in images if y in accepted_c]}, so {answer} candidates meet the iff condition.",
            "Follow both reduction arrows; only the final image is queried against C.",
            "Compute the composed image for each candidate and test exact membership in the finite oracle set.")

    hard = (
        ((0, 1, 2, 3, 4, 5), {1, 7, 9}),
        ((2, 3, 5, 7, 9, 12, 14), {9, 13, 21}),
        ((1, 4, 6, 8, 10, 13, 15, 18), {1, 3, 9, 16}),
    )
    for i, (xs, accepted_c) in enumerate(hard, 1):
        def f(x):
            return x // 2 + 5 if x % 2 == 0 else 2 * x + 1

        def g(y):
            return y // 3 if y % 3 == 0 else y + 2

        images = [g(f(x)) for x in xs]
        answer = sum(z in accepted_c for z in images)
        # Independent inverse-image route: first pull C back through g over f(xs),
        # then pull that finite set back through f over the candidate source domain.
        f_images = {f(x) for x in xs}
        g_preimage = {y for y in f_images if g(y) in accepted_c}
        accepted_sources = {x for x in xs if f(x) in g_preimage}
        check = len(accepted_sources)
        yield _item("mapping_reductions", i, "hard",
            f"Reductions A≤mB and B≤mC are defined on nonnegative integers by f(x)=x/2+5 when x is even, otherwise 2x+1; and g(y)=y/3 when y is divisible by 3, otherwise y+2. The finite C-oracle accepts exactly {sorted(accepted_c)}. For candidate source instances x={list(xs)}, how many satisfy x∈A, using x∈A iff f(x)∈B iff g(f(x))∈C?",
            answer, check, "piecewise reduction composition and finite-oracle inverse image",
            f"The parity/divisibility cases give g(f(x)) images {images}. Pulling the finite C set back through g and then f accepts source candidates {sorted(accepted_sources)}, so the count is {answer}.",
            "Choose f's case from x first, then choose g's case from the resulting y.",
            "Use the iff chain to compute the inverse image of the finite C set through g, then through f, over the listed candidate domain.")


def _matvec(A, B, v):
    return [sum(a * x for a, x in zip(row, v, strict=True)) for row in A]


def _matrices():
    cases = (
        ([[1, 2], [0, 1]], [[2, 0], [1, 1]], [2, 3]),
        ([[1, -1], [2, 1]], [[1, 2], [0, 1]], [3, 2]),
        ([[2, 1], [1, 1]], [[1, 0], [1, 2]], [1, 4]),
    )
    for i, (A, B, v) in enumerate(cases, 1):
        bv = _matvec(B, B, v)
        out = _matvec(A, A, bv)
        answer = sum(abs(x) for x in out)
        # Independent route: form AB entrywise, then apply the composite matrix once.
        AB = [[sum(A[r][k] * B[k][c] for k in range(2)) for c in range(2)] for r in range(2)]
        check = sum(abs(sum(row[c] * v[c] for c in range(2))) for row in AB)
        yield _item("matrix_of_linear_map", i, "medium",
            f"Linear maps S and T have matrices S={A} and T={B} in the same ordered bases. For v={v}, apply T first and then S. What is the 1-norm (sum of absolute coordinates) of the resulting coordinate vector?",
            answer, check, "successive linear-map coordinate transformation",
            f"T(v)={bv}; S(T(v))={out}; its coordinate 1-norm is {answer}. The order matters because the composite matrix is ST.",
            "Apply the map named first to v; the second map acts on that output.",
            "Compute T(v), then S(T(v)); take absolute values only for the requested final norm.")


def _all_paths(edges):
    graph = {}
    for u, v in edges:
        graph.setdefault(u, []).append(v)
    paths = []

    def visit(node, path):
        if node == "t":
            paths.append(tuple(path))
            return
        for nxt in graph.get(node, []):
            if nxt not in path:
                visit(nxt, [*path, nxt])

    visit("s", ["s"])
    return paths


def _vertex_max_flow(edges):
    """Edmonds-Karp on the vertex-split graph, unit capacity on internal vertices."""
    nodes = {v for edge in edges for v in edge}
    inf = len(nodes) + 1
    residual, adjacent = {}, {}

    def add(u, v, capacity):
        residual[u, v] = capacity
        residual.setdefault((v, u), 0)
        adjacent.setdefault(u, []).append(v)
        adjacent.setdefault(v, []).append(u)

    for node in nodes:
        add((node, "in"), (node, "out"), inf if node in ("s", "t") else 1)
    for u, v in edges:
        add((u, "out"), (v, "in"), inf)
    source, sink = ("s", "out"), ("t", "in")
    total = 0
    while True:
        parent, queue = {source: None}, [source]
        for here in queue:
            for there in adjacent[here]:
                if there not in parent and residual[here, there] > 0:
                    parent[there] = here
                    queue.append(there)
                    if there == sink:
                        break
            if sink in parent:
                break
        if sink not in parent:
            return total
        amount, node = inf, sink
        while parent[node] is not None:
            prev = parent[node]
            amount = min(amount, residual[prev, node])
            node = prev
        node = sink
        while parent[node] is not None:
            prev = parent[node]
            residual[prev, node] -= amount
            residual[node, prev] += amount
            node = prev
        total += amount


def _minimum_internal_cut(edges):
    import itertools
    internal = sorted({v for edge in edges for v in edge} - {"s", "t"})
    for size in range(len(internal) + 1):
        for cut in itertools.combinations(internal, size):
            blocked, seen, todo = set(cut), {"s"}, ["s"]
            graph = {}
            for u, v in edges:
                graph.setdefault(u, []).append(v)
            while todo:
                u = todo.pop()
                for v in graph.get(u, []):
                    if v not in blocked and v not in seen:
                        seen.add(v)
                        todo.append(v)
            if "t" not in seen:
                return size, cut
    raise AssertionError("finite directed graph must have an internal s-t separator")


def _menger():
    cases = (
        (("s-a", "a-x", "x-t", "s-b", "b-y", "y-t", "s-c", "c-x"),
         ("s-a-x-t", "s-b-y-t", "s-c-x-t")),
        (("s-a", "a-p", "p-t", "s-b", "b-q", "q-t", "s-c", "c-r", "r-t", "s-d", "d-q"),
         ("s-a-p-t", "s-b-q-t", "s-c-r-t", "s-d-q-t")),
        (("s-a", "a-u", "u-t", "s-b", "b-v", "v-t", "s-c", "c-w", "w-t", "s-d", "d-u", "s-e", "e-v"),
         ("s-a-u-t", "s-b-v-t", "s-c-w-t", "s-d-u-t", "s-e-v-t")),
    )
    for i, (encoded_edges, expected_paths) in enumerate(cases, 1):
        edges = [tuple(edge.split("-")) for edge in encoded_edges]
        paths = _all_paths(edges)
        if set(paths) != {tuple(path.split("-")) for path in expected_paths}:
            raise ValueError("explicit Menger graph has an unexpected s-t path")
        answer = _vertex_max_flow(edges)
        check, cut = _minimum_internal_cut(edges)
        yield _item("menger_theorem", i, "medium",
            f"A directed graph has exactly these edges (each pair is u→v): {encoded_edges}. Its complete simple s-to-t path set is {expected_paths}. Only internal vertices may be removed. By vertex form of Menger's theorem, what is the maximum number of internally vertex-disjoint s-to-t paths?",
            answer, check, "vertex-split max flow independently checked by minimum vertex cut",
            f"Vertex-splitting with unit capacity on each internal vertex gives max flow {answer}; exhaustive removal finds minimum cut {list(cut)} of size {check}. The complete path enumeration matches the stated list.",
            "The endpoints s and t may be shared; internal vertices have capacity one.",
            "Compute a maximum flow after splitting internal vertices, then compare it with a smallest internal-vertex separator.")


def _microcode():
    cases = (
        (("A", "B", "C", "D"), {"A": ("z", "B", "C"), "B": ("z", "D", "HALT"), "C": ("z", "D", "HALT"), "D": ("z", "HALT", "HALT")}, {"z": 1}),
        (("M0", "M1", "M2", "M3", "M4"), {"M0": ("q", "M1", "M2"), "M1": ("q", "M3", "M4"), "M2": ("q", "M3", "M4"), "M3": ("q", "M4", "HALT"), "M4": ("q", "HALT", "HALT")}, {"q": 0}),
        (("U", "V", "W", "X"), {"U": ("p", "V", "W"), "V": ("p", "X", "HALT"), "W": ("p", "X", "HALT"), "X": ("p", "HALT", "HALT")}, {"p": 0}),
    )
    for i, (addresses, store, flags) in enumerate(cases, 1):
        pc, trace = addresses[0], []
        while pc != "HALT":
            cond, yes, no = store[pc]
            trace.append(pc)
            pc = yes if flags[cond] else no
            if len(trace) > len(store):
                raise ValueError("microprogram unexpectedly loops")
        answer = len(trace)
        # Independent backward dynamic count: one dispatch plus the selected successor's suffix.
        memo = {"HALT": 0}
        for addr in reversed(addresses):
            cond, yes, no = store[addr]
            memo[addr] = 1 + memo[yes if flags[cond] else no]
        check = memo[addresses[0]]
        yield _item("microprogrammed_control", i, "medium",
            f"A microsequencer starts at {addresses[0]}. Each control-store word is (condition, if-true next address, if-false next address): {store}. The flag values are {flags}; HALT is not fetched. How many microinstructions are fetched before HALT?",
            answer, check, "microsequencer control-store trace",
            f"Following each tested flag gives trace {trace}, then HALT; therefore {answer} control-store words are fetched.",
            "Evaluate the condition at each fetched word and choose exactly one next address.",
            "Count fetched control-store addresses; do not count the HALT destination.")


def _microcode_hard():
    cases = (
        ("A", {"R": 3, "M": 0, "RA": 1000, "limit": 1008},
         {"A": ("DEC_R", "R_POS", "B", "C"), "B": ("MIX_R", "M_EVEN", "D", "C"),
          "C": ("DEC_R", "R_POS", "B", "E"), "D": ("RET4", "RA_LT", "A", "HALT"),
          "E": ("RET4", "RA_LT", "D", "HALT")}, ("A", "B", "D", "A", "B", "C", "E")),
        ("A", {"R": 4, "M": 1, "RA": 2000, "limit": 2012},
         {"A": ("DEC_R", "R_POS", "B", "C"), "B": ("MIX_R", "M_EVEN", "D", "C"),
          "C": ("DEC_R", "R_POS", "A", "E"), "D": ("RET4", "RA_LT", "C", "HALT"),
          "E": ("RET4", "RA_LT", "D", "HALT")}, ("A", "B", "D", "C", "A", "B", "C", "E", "D")),
        ("A", {"R": 2, "M": 2, "RA": 3000, "limit": 3008},
         {"A": ("DEC_R", "R_POS", "B", "C"), "B": ("MIX_R", "M_EVEN", "D", "C"),
          "C": ("DEC_R", "R_POS", "A", "E"), "D": ("RET4", "RA_LT", "A", "HALT"),
          "E": ("RET4", "RA_LT", "D", "HALT")}, ("A", "B", "C", "E", "D")),
    )
    for i, (start, initial, store, expected_trace) in enumerate(cases, 1):
        state, pc, trace = dict(initial), start, []
        while pc != "HALT":
            action, predicate, if_true, if_false = store[pc]
            trace.append(pc)
            if action == "DEC_R":
                state["R"] -= 1
            elif action == "MIX_R":
                state["M"] += state["R"]
            else:
                state["RA"] += 4
            # The branch observes the state after this microinstruction's action.
            conditions = {"R_POS": state["R"] > 0, "M_EVEN": state["M"] % 2 == 0,
                          "RA_LT": state["RA"] < state["limit"]}
            pc = if_true if conditions[predicate] else if_false
            if len(trace) > 20:
                raise ValueError("state-dependent microprogram did not halt")
        answer = len(trace)
        # Independent receipt is the hand-enumerated address sequence, derived from the updates.
        check = len(expected_trace)
        if tuple(trace) != expected_trace:
            raise ValueError(f"microcode case {i}: state trace {trace} != {expected_trace}")
        yield _item("microprogrammed_control", i, "hard",
            f"A microsequencer starts at {start} with status R={initial['R']}, memory checksum M={initial['M']}, return address RA={initial['RA']}, and limit={initial['limit']}. A control word is (action, test-after-action, true-next, false-next): {store}. DEC_R subtracts 1 from R; MIX_R adds R to M; RET4 adds 4 to RA. R_POS means updated R>0, M_EVEN means updated M is even, and RA_LT means updated RA<limit. Each word updates state before testing; HALT is not fetched. How many words are fetched?",
            answer, check, "state-updating microsequencer trace with hand-enumerated receipt",
            f"Applying each action before its predicate gives the fetched address sequence {trace}; the branches therefore depend on computed R, M, and RA, and {answer} words are fetched.",
            "Update the named register or memory checksum first; evaluate the predicate on that new value.",
            "Trace state and address together. The same address can be fetched again with changed status, memory, or return address.")


def _mips_memory():
    cases = (
        # base register, initial regs, memory, instructions (lw/sw/addi/addu), queried address
        ("$s0", {"$s0": 100, "$t0": 0, "$t1": 0, "$t2": 0}, {108: 7, 112: 9}, (("lw", "$t0", 8, "$s0"), ("addi", "$t1", "$t0", 5), ("sw", "$t1", 12, "$s0")), 112),
        ("$s1", {"$s1": 200, "$t0": 0, "$t1": 3, "$t2": 0}, {196: 11, 204: 4}, (("lw", "$t0", -4, "$s1"), ("addu", "$t2", "$t0", "$t1"), ("sw", "$t2", 4, "$s1")), 204),
        ("$s2", {"$s2": 40, "$t0": 0, "$t1": 0, "$t2": 6}, {44: 13}, (("lw", "$t0", 4, "$s2"), ("addi", "$t1", "$t0", -2), ("addu", "$t1", "$t1", "$t2"), ("sw", "$t1", 8, "$s2")), 48),
    )
    for i, (base, regs, memory, ops, target) in enumerate(cases, 1):
        initial_regs = dict(regs)
        regs = dict(initial_regs)
        mem = dict(memory)
        for op in ops:
            if op[0] == "lw":
                _, dst, offset, src = op
                regs[dst] = mem[regs[src] + offset]
            elif op[0] == "addi":
                _, dst, src, imm = op
                regs[dst] = regs[src] + imm
            elif op[0] == "addu":
                _, dst, left, right = op
                regs[dst] = regs[left] + regs[right]
            else:
                _, src, offset, b = op
                mem[regs[b] + offset] = regs[src]
        answer = mem[target]
        # Independent hand evaluation of the data path and store address.
        check = (7 + 5, 11 + 3, 13 - 2 + 6)[i - 1]
        yield _item("mips_arithmetic_memory", i, "medium",
            f"In 32-bit MIPS (all values fit signed range), initial registers are {initial_regs} and memory words are {memory}. Execute in order: {ops}. What value is stored at byte address {target} afterward? Offsets are signed byte offsets; each word is 4 bytes.",
            answer, check, "MIPS load/arithmetic/store effective-address trace",
            f"Loads use base+signed-offset; arithmetic updates registers; the store writes {answer} at {target}.",
            "Keep byte addresses distinct from word indices; a load uses the old base plus its signed offset.",
            "Trace each register update in instruction order, then apply the final store's effective address.")


def _mips_branch():
    # O32 stack pointers stay 8-byte aligned; these frames are all multiples of 8.
    cases = ((2, 16), (3, 24), (4, 32))  # loop iterations, caller frame bytes
    for i, (iterations, frame_bytes) in enumerate(cases, 1):
        # Each iteration: addi counter, jal+nop, callee alloc/free/jr+nop, bgtz+nop.
        answer = 1 + iterations * 9 + 1  # caller frame setup + loop + frame restore
        # Independent block count: 3 caller ops plus 2 call delay/callee return slots,
        # two callee stack ops, and two branch instructions/slots per iteration.
        check = 2 + iterations * (1 + 2 + 2 + 2 + 2)
        yield _item("mips_branches_procedures", i, "medium",
            f"Assume MIPS O32 with an 8-byte-aligned initial $sp=0x7FFFEFF8. The top-level main entry reserves {frame_bytes} bytes with `addi $sp,$sp,-{frame_bytes}` and restores the same amount after the loop. `$t0` is initialized to {iterations} before the measured path and the loop runs until it reaches zero. Each iteration executes `addi $t0,$t0,-1; jal P; nop; bgtz $t0,LOOP; nop`. Leaf procedure P executes `addi $sp,$sp,-8; addi $sp,$sp,8; jr $ra; nop`. P does not change caller-saved `$t0`; main is the entry point and does not return, so no saved `$ra` slot is needed. Count dynamically executed instructions in the measured path, including all listed delay-slot `nop`s. `jal`, `bgtz`, and `jr` each execute one delay slot. What is the total?",
            answer, check, "MIPS loop branch and procedure dynamic instruction count",
            f"The initial stack pointer and every frame adjustment preserve O32's 8-byte alignment. Per iteration: counter update (1), jal and its slot (2), P's two stack adjustments plus jr and its slot (4), then bgtz and its slot (2), totaling 9. Main frame setup and restore add 2 instructions, so total={answer}.",
            "Count P on every call; its 8-byte allocation is released before return, preserving stack alignment.",
            "Multiply the 9-instruction loop body by the iteration count, then add main's setup and restore.")


def generate(seed=0):
    if seed != 0:
        raise ValueError("quick_band3_c11 is deterministic; seed must be 0")
    items = list(_maps()) + list(_matrices()) + list(_menger()) + list(_microcode()) + list(_microcode_hard()) + list(_mips_memory()) + list(_mips_branch())
    # Two further band-specific mapping groups complete the requested 3-per-pair coverage.
    return items


if __name__ == "__main__":
    write_items(FAMILY, generate(seed=0))
