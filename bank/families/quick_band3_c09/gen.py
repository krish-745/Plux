"""Missing medium and hard checks for T193 band chunk 09."""

from itertools import combinations

from bank.common import PARTS, write_items

FAMILY = "quick_band3_c09"
MEDIUM = dict(zip(PARTS, (2, 2, 2, 2), strict=True))
HARD = dict(zip(PARTS, (3, 3, 3, 3), strict=True))


def _item(skill, band, number, prompt, result, checked, method, checked_method,
          work, nudge, step):
    if result != checked:
        raise ValueError(f"{skill}/{band} case {number}: independent check disagrees")
    raw = 8 if band == "medium" else 12
    return {
        "id": f"g_{FAMILY}_{skill}_{band}_{number:02d}",
        "family": FAMILY,
        "question_text": prompt,
        "source_kind": "generated",
        "needs_figure": False,
        "format": "numeric",
        "answer": str(result),
        "answer_value": float(result),
        "tolerance": 0,
        "checked_by": method,
        "key_receipt": {"method": f"independent: {checked_method}", "value": str(checked)},
        "solution": f"{work} The result is {result}.",
        "hint": {"nudge": nudge, "step": step},
        "tests": [{"skill": skill, "w": 1.0}],
        "difficulty_parts": (MEDIUM if raw == 8 else HARD).copy(),
        "difficulty_raw": raw,
    }


def _greedy_coloring(vertices, edges, order):
    colors = {}
    for vertex in order:
        unavailable = {colors[other] for edge in edges if vertex in edge
                       for other in edge if other != vertex and other in colors}
        color = 1
        while color in unavailable:
            color += 1
        colors[vertex] = color
    return colors


def _coloring_receipt(vertices, edges, order):
    # Verify each assigned class is independent and the greedy choice was minimal.
    colors = {}
    for vertex in order:
        neighbors = set().union(*(edge - {vertex} for edge in edges if vertex in edge))
        used = {colors[n] for n in neighbors if n in colors}
        choice = next(c for c in range(1, len(order) + 1) if c not in used)
        colors[vertex] = choice
    assert all(len(edge & {v for v, c in colors.items() if c == color}) <= 1
               for edge in edges for color in colors.values())
    return max(colors.values())


def graph_colouring():
    cases = (
        (("a", "b", "c", "d", "e"), (("a", "b"), ("b", "c"), ("c", "a"), ("c", "d"), ("d", "e")), ("a", "b", "c", "d", "e")),
        (("p", "q", "r", "s", "t", "u"), (("p", "q"), ("q", "r"), ("r", "p"), ("s", "p"), ("s", "q"), ("s", "r"), ("t", "s"), ("t", "p")), ("p", "q", "r", "s", "t", "u")),
        (("v", "w", "x", "y", "z"), (("v", "w"), ("w", "x"), ("x", "y"), ("y", "v"), ("v", "x"), ("z", "w")), ("v", "w", "x", "y", "z")),
    )
    for i, (vertices, raw_edges, order) in enumerate(cases, 1):
        edges = [frozenset(edge) for edge in raw_edges]
        colors = _greedy_coloring(vertices, edges, order)
        result = max(colors.values())
        checked = _coloring_receipt(vertices, edges, order)
        prompt = f"Run first-fit greedy vertex colouring in the stated order, assigning the smallest positive colour not used by an already-coloured neighbor. Vertices={vertices}; edges={raw_edges}; order={order}. How many colours does this ordering use?"
        yield _item("graph_colouring", "medium", i, prompt, result, checked,
                    "first-fit coloring", "independent greedy-class validation",
                    f"In order {order}, assign the least available colour at each vertex; the final colour assignment is {colors}.",
                    "For each vertex, inspect only its neighbors that appear earlier in the order.",
                    "Mark the earlier-neighbor colours as unavailable, then choose the smallest remaining positive colour.")


def hamming_code():
    cases = ("1010011", "0110101", "1101000")
    for i, received in enumerate(cases, 1):
        # Hamming(7,4): position j has the 3-bit binary column j; syndrome is XOR.
        result = 0
        for position, bit in enumerate(received, 1):
            if bit == "1":
                result ^= position
        # Independent parity-check equations for the three syndrome bits.
        syndrome_bits = tuple(sum(1 for position, bit in enumerate(received, 1)
                                  if bit == "1" and (position & mask)) % 2
                              for mask in (4, 2, 1))
        checked = syndrome_bits[0] * 4 + syndrome_bits[1] * 2 + syndrome_bits[2]
        prompt = (f"A single-bit error occurred in a Hamming(7,4) word. Positions are numbered left to right 1–7, "
                  f"and parity-check column j is the 3-bit binary representation of j (most-significant bit first). "
                  f"For received word {received}, compute the syndrome using even parity. Which position is in error? "
                  "Return 0 only if the syndrome is zero.")
        yield _item("hamming_code", "medium", i, prompt, result, checked,
                    "Hamming syndrome by column XOR", "three parity-check equations",
                    f"XOR the columns for set positions in {received}; the syndrome identifies position {result}.",
                    "The syndrome is the XOR of the numbered columns corresponding to received 1 bits.",
                    "Compute parity separately for positions with binary place values 4, 2, and 1.")


def _signals(op, state, zero):
    """Evaluate the hardwired signal equations for one opcode/state pair."""
    if state == "F0":
        return ("PCout", "MARin", "MemRead", "PCinc")
    if state == "F1":
        return ("MDRout", "IRin")
    if state == "X0":
        if op in {"LOAD", "ADD"}:
            return ("IRout", "MARin", "MemRead")
        if op == "STORE":
            return ("IRout", "MARin")
        return ("ZeroTest",)
    if state == "X1":
        return {
            "LOAD": ("MDRout", "ACin"),
            "ADD": ("MDRout", "TMPin"),
            "STORE": ("ACout", "MDRin", "MemWrite"),
            "BRZ": ("PCload",) if zero else (),
        }[op]
    if op == "ADD" and state == "X2":
        return ("ACout", "ALUadd")
    if op == "ADD" and state == "X3":
        return ("ALUout", "ACin")
    return ()


def _hardwired_total(program, memory):
    """Run the PC/AC trace while deriving every asserted signal from decoder state."""
    memory, pc, ac, total, trace = dict(memory), 0, 0, 0, []
    steps = 0
    while pc < len(program) and program[pc][0] != "HALT":
        steps += 1
        if steps > 32:
            raise ValueError("control trace did not reach HALT within 32 instructions")
        op, operand = program[pc]
        zero = ac == 0
        states = ("F0", "F1", "X0", "X1", "X2", "X3")
        active = tuple((state, _signals(op, state, zero)) for state in states)
        total += sum(len(lines) for _, lines in active)
        before = ac
        if op == "LOAD":
            ac = memory[operand]
            next_pc = pc + 1
        elif op == "ADD":
            ac += memory[operand]
            next_pc = pc + 1
        elif op == "STORE":
            memory[operand] = ac
            next_pc = pc + 1
        elif op == "BRZ":
            next_pc = operand if zero else pc + 1
        else:
            raise ValueError(f"unknown opcode {op}")
        trace.append((pc, op, before, tuple((s, lines) for s, lines in active if lines), next_pc, ac))
        pc = next_pc
    if pc >= len(program) or program[pc][0] != "HALT":
        raise ValueError("control trace must finish at HALT")
    return total, trace


def _hardwired_receipt(program, memory):
    """Independent count from decoded control-word population and PC/AC updates."""
    counts = {"LOAD": (3, 2), "ADD": (3, 2, 2, 2), "STORE": (2, 3)}
    memory, pc, ac, count = dict(memory), 0, 0, 0
    steps = 0
    while pc < len(program) and program[pc][0] != "HALT":
        steps += 1
        if steps > 32:
            raise ValueError("receipt trace did not reach HALT within 32 instructions")
        op, operand = program[pc]
        if op == "BRZ":
            count += 6 + 1 + int(ac == 0)
            pc = operand if ac == 0 else pc + 1
        else:
            count += 6 + sum(counts[op])
            if op == "LOAD":
                ac = memory[operand]
            elif op == "ADD":
                ac += memory[operand]
            else:
                memory[operand] = ac
            pc += 1
    return count


_CONTROL_EXPLANATION = (
    "Opcodes are LOAD=00, ADD=01, STORE=10, BRZ=11. Each fetched instruction enters states F0 then F1: "
    "F0 asserts PCout, MARin, MemRead, PCinc; F1 asserts MDRout, IRin. In execute state X0, LOAD and ADD "
    "assert IRout, MARin, MemRead; STORE asserts IRout, MARin; BRZ asserts ZeroTest. In X1, LOAD asserts "
    "MDRout, ACin; ADD asserts MDRout, TMPin; STORE asserts ACout, MDRin, MemWrite; BRZ asserts PCload "
    "only when AC=0. ADD also asserts ACout, ALUadd in X2 and ALUout, ACin in X3. Other opcode/state "
    "combinations assert no lines. LOAD sets AC to M[address], ADD adds M[address], STORE writes AC to "
    "M[address], and BRZ sets next PC to its target iff AC=0; otherwise execution advances sequentially."
)


def _control_prompt(program, memory, band):
    window = "until PC reaches HALT; the HALT word is not fetched or counted"
    if band == "hard":
        window += ", with a 32-executed-instruction safety limit"
    return (f"{_CONTROL_EXPLANATION} Start at PC=0 with AC=0 and memory M={memory}. "
            f"Program by zero-based address={program}. Count every asserted signal-line event, including a repeated signal "
            f"in different states, over the actual control-flow path {window}. What is the total? A taken branch "
            "skips intervening instructions and executes its target next.")


def hardwired_control():
    medium = (
        ((("LOAD", "a"), ("ADD", "b"), ("BRZ", 5), ("LOAD", "c"), ("ADD", "d"),
          ("ADD", "e"), ("BRZ", 8), ("STORE", "c"), ("HALT", None)),
         {"a": 2, "b": -2, "c": 9, "d": 3, "e": 1}),
        ((("LOAD", "a"), ("ADD", "b"), ("BRZ", 5), ("STORE", "d"), ("ADD", "c"),
          ("BRZ", 7), ("LOAD", "e"), ("BRZ", 9), ("ADD", "f"), ("STORE", "c"), ("HALT", None)),
         {"a": 4, "b": 1, "c": 2, "d": -2, "e": 0, "f": 4}),
        ((("LOAD", "a"), ("BRZ", 4), ("ADD", "b"), ("BRZ", 6), ("STORE", "c"),
          ("ADD", "c"), ("LOAD", "d"), ("STORE", "c"), ("HALT", None)),
         {"a": 1, "b": -1, "c": 5, "d": 3}),
    )
    for i, (program, memory) in enumerate(medium, 1):
        result, trace = _hardwired_total(program, memory)
        checked = _hardwired_receipt(program, memory)
        yield _item("hardwired_control", "medium", i, _control_prompt(program, memory, "medium"),
                    result, checked, "opcode/state signal-equation trace", "decoded control-word population",
                    f"The executed PC/opcode/AC transitions are {trace}; counting the signal sets from the stated state equations gives {result} events.",
                    "First determine the fetched instruction from PC, then decode its opcode and current AC zero flag.",
                    "Follow each branch target or sequential PC update before counting the next instruction's fetch states.")
    hard = (
        ((("LOAD", "a"), ("BRZ", 4), ("ADD", "b"), ("STORE", "f"), ("LOAD", "c"),
          ("ADD", "d"), ("BRZ", 9), ("STORE", "f"), ("ADD", "f"), ("LOAD", "e"),
          ("STORE", "f"), ("HALT", None)),
         {"a": 0, "b": 99, "c": 2, "d": -2, "e": 7, "f": 4}),
        ((("LOAD", "a"), ("BRZ", 4), ("ADD", "b"), ("BRZ", 7), ("ADD", "c"),
          ("BRZ", 8), ("STORE", "f"), ("LOAD", "d"), ("LOAD", "e"), ("ADD", "f"),
          ("STORE", "c"), ("HALT", None)),
         {"a": 3, "b": -1, "c": -2, "d": 99, "e": 4, "f": 1}),
        ((("LOAD", "a"), ("ADD", "b"), ("BRZ", 6), ("LOAD", "c"), ("ADD", "d"),
          ("STORE", "f"), ("LOAD", "d"), ("BRZ", 10), ("ADD", "e"), ("BRZ", 12),
          ("STORE", "f"), ("ADD", "f"), ("STORE", "c"), ("HALT", None)),
         {"a": 1, "b": -1, "c": 88, "d": 5, "e": -5, "f": 3}),
    )
    for i, (program, memory) in enumerate(hard, 1):
        result, trace = _hardwired_total(program, memory)
        checked = _hardwired_receipt(program, memory)
        yield _item("hardwired_control", "hard", i, _control_prompt(program, memory, "hard"),
                    result, checked, "multi-branch opcode/state trace", "decoded control-word population",
                    f"The executed PC/opcode/AC transitions are {trace}; following each taken or untaken branch gives {result} asserted line events before HALT.",
                    "A branch reads AC before changing PC; later instructions execute only if the resulting PC reaches them.",
                    "Trace PC and AC after every instruction, then count only states reached before HALT.")


def hidden_terminal_rts_cts():
    cases = (
        ("R", "A", 2, 10, (("A", "R"), ("C", "R"), ("D", "A"), ("E", "R")),
         (("C", 4), ("D", 6), ("E", 11))),
        ("R", "A", 1, 12, (("A", "R"), ("B", "R"), ("C", "A"), ("D", "R")),
         (("B", 4), ("C", 5), ("D", 13))),
        ("R", "A", 2, 9, (("A", "R"), ("C", "R"), ("D", "A"), ("E", "R")),
         (("C", 3), ("D", 4), ("E", 8))),
    )
    for i, (receiver, owner, cts_at, end, raw_links, attempts) in enumerate(cases, 1):
        links = {frozenset(link) for link in raw_links}
        heard = {next(iter(link - {receiver})) for link in links if receiver in link}
        result = sum(node in heard and cts_at <= time < end for node, time in attempts)
        # Independent event pass: make each contender test a direct radio edge at its attempt time.
        checked = 0
        for node, time in sorted(attempts, key=lambda event: event[1]):
            if cts_at <= time < end and any(receiver in link and node in link for link in links):
                checked += 1
        prompt = (f"Radio links are symmetric and only listed pairs can hear one another: {raw_links}. Sender {owner} "
                  f"sends RTS to receiver {receiver}; the receiver's CTS arrives at t={cts_at} and reserves the channel "
                  f"through t={end} (an attempt at exactly t={end} is outside the reservation). Candidate RTS attempts "
                  f"(node,time)={attempts}. A candidate that can hear this CTS while NAV is active defers; otherwise it "
                  "transmits. How many candidate RTS attempts are deferred? The owner and any hidden sender do not hear "
                  "one another unless their pair is listed.")
        yield _item("hidden_terminal_rts_cts", "medium", i, prompt, result, checked,
                    "RTS/CTS topology and NAV timeline", "time-ordered direct-link hearing checks",
                    f"Derive the CTS hearing neighborhood from links incident to {receiver}, then apply the NAV interval to attempts; {result} attempts defer.",
                    "Only nodes with a listed link to the receiver hear its CTS; the NAV expires at the stated end time.",
                    "For each attempt, check both direct CTS reachability and whether its time falls inside the reservation.")


def _tree_cost(tree, patterns):
    if isinstance(tree, str):
        return patterns["LEAF"]
    op, left, right = tree
    ordinary = patterns[op] + _tree_cost(left, patterns) + _tree_cost(right, patterns)
    if op == "ADD" and op + "_FUSED" in patterns and isinstance(left, tuple) and left[0] == "MUL" and isinstance(right, str):
        fused = patterns[op + "_FUSED"] + 3 * patterns["LEAF"]
        return min(ordinary, fused)
    if op == "MUL" and op + "_FUSED" in patterns and all(isinstance(child, tuple) and child[0] == "ADD" for child in (left, right)):
        fused = patterns[op + "_FUSED"] + 4 * patterns["LEAF"]
        return min(ordinary, fused)
    return ordinary


def _tree_receipt(tree, patterns):
    # Exhaustively compare legal root instruction choices on each tree node.
    if isinstance(tree, str):
        return patterns["LEAF"]
    op, left, right = tree
    child = _tree_receipt(left, patterns) + _tree_receipt(right, patterns)
    ordinary = patterns[op] + child
    if op == "ADD" and op + "_FUSED" in patterns and isinstance(left, tuple) and left[0] == "MUL" and isinstance(right, str):
        return min(ordinary, patterns[op + "_FUSED"] + 3 * patterns["LEAF"])
    if op == "MUL" and op + "_FUSED" in patterns and all(isinstance(part, tuple) and part[0] == "ADD" for part in (left, right)):
        return min(ordinary, patterns[op + "_FUSED"] + 4 * patterns["LEAF"])
    return ordinary


def instruction_selection():
    cases = (
        (("ADD", ("MUL", "x", "y"), "z"), {"LEAF": 1, "ADD": 3, "MUL": 3, "ADD_FUSED": 4}),
        (("ADD", ("MUL", "a", "b"), ("ADD", "c", "d")), {"LEAF": 1, "ADD": 2, "MUL": 4, "ADD_FUSED": 4}),
        (("MUL", ("ADD", "p", "q"), ("ADD", "r", "s")), {"LEAF": 1, "ADD": 3, "MUL": 5, "MUL_FUSED": 7}),
    )
    for i, (tree, costs) in enumerate(cases, 1):
        result = _tree_cost(tree, costs)
        checked = _tree_receipt(tree, costs)
        prompt = f"Select minimum-cost machine instructions to cover expression tree {tree}. LEAF emits a named value at cost {costs['LEAF']}; ordinary ADD costs {costs['ADD']}, ordinary MUL costs {costs['MUL']}. A fused ADD(MUL(x,y),z) tile costs 4 and covers its two operators when that exact shape occurs; a fused MUL(ADD(a,b),ADD(c,d)) tile costs 7 and covers those three operators when that exact shape occurs. Leaves still need one LEAF each. Otherwise cover children recursively. What is minimum total cost?"
        yield _item("instruction_selection", "medium", i, prompt, result, checked,
                    "dynamic-programming tree cover", "recursive exhaustive root-pattern comparison",
                    f"Compare an ordinary {tree[0]} instruction plus child covers with any legal fused root pattern; the minimum tree cover costs {result}.",
                    "A fused instruction replaces the root and both immediate child covers only when that root pattern is listed.",
                    "Compute the cheapest cover of each child, then compare ordinary and fused choices at the root.")


def _closure_size(universe, rules):
    closure = set()
    changed = True
    while changed:
        changed = False
        for premises, conclusion in rules:
            if set(premises) <= closure and conclusion not in closure:
                closure.add(conclusion)
                changed = True
    return len(closure)


def _least_fixed_point_receipt(universe, rules):
    closed = []
    for size in range(len(universe) + 1):
        for values in combinations(universe, size):
            chosen = set(values)
            if all(not set(premises) <= chosen or conclusion in chosen for premises, conclusion in rules):
                closed.append(chosen)
        if closed:
            return min(map(len, closed))
    raise AssertionError("finite lattice must have a fixed point")


def lattices_fixpoints():
    cases = (
        (("a", "b", "c", "d", "e"), (((), "a"), (("a",), "b"), (("b",), "c"), (("a", "c"), "d"))),
        (("p", "q", "r", "s", "t"), (((), "p"), (("p",), "q"), (("p", "q"), "r"), (("r",), "s"), (("q", "s"), "t"))),
        (("w", "x", "y", "z"), (((), "x"), (("x",), "w"), (("w", "x"), "y"), (("y",), "z"))),
    )
    for i, (universe, rules) in enumerate(cases, 1):
        result = _closure_size(universe, rules)
        checked = _least_fixed_point_receipt(universe, rules)
        prompt = (f"On the powerset lattice of {universe} ordered by inclusion, define F(S) as S plus every rule conclusion "
                  f"whose premises are already in S. This F is monotone. Starting at bottom, what is the cardinality of "
                  f"the least fixed point? Rules (premises -> conclusion)={rules}.")
        yield _item("lattices_fixpoints", "medium", i, prompt, result, checked,
                    "bottom-up monotone closure", "enumeration of closed supersets",
                    f"Iterate F from the empty set until no rule adds an element; the resulting closure has {result} elements.",
                    "Start from the empty set and apply any rule whose full premise set is present.",
                    "Continue until a full pass adds nothing; monotonicity on this finite lattice guarantees termination.")


def _subdivision_contractions(paths):
    # Each core edge path with m internal subdivision vertices needs m contractions.
    return sum(len(path) - 2 for path in paths)


def _minor_receipt(paths):
    # Contract each path to one edge: its edge count is |V|-1, so |V|-2 contractions.
    return sum((len(path) - 1) - 1 for path in paths)


def kuratowski_wagner():
    cases = (
        ("K5", (("u", "x1", "v"), ("u", "x2", "w"), ("v", "x3", "z"))),
        ("K3,3", (("a1", "m", "b1"), ("a1", "n", "b2"), ("a2", "p", "b3"), ("a3", "q", "b1"))),
        ("K5", (("a", "x", "b"), ("a", "y", "c"), ("b", "z", "d"), ("c", "w", "e"), ("d", "r", "e"))),
    )
    for i, (core, paths) in enumerate(cases, 1):
        result = _subdivision_contractions(paths)
        checked = _minor_receipt(paths)
        prompt = (f"A graph contains a subdivision of {core}; the following listed paths replace distinct core edges, and all "
                  f"unlisted core edges remain direct. Internal vertices on these paths are unique and degree 2. "
                  f"Paths={paths}. By the Kuratowski/Wagner forbidden-minor characterization, how many edge contractions "
                  f"are needed to turn just these subdivided paths back into their core edges? Do not count deletions of "
                  "irrelevant pendant edges.")
        yield _item("kuratowski_wagner", "medium", i, prompt, result, checked,
                    "subdivision-to-minor reduction", "path edge/vertex count identity",
                    f"Contract one edge incident to each internal degree-2 vertex along the listed paths; {result} contractions restore the forbidden core paths.",
                    "Each listed path has the same endpoints as one core edge and unique internal vertices.",
                    "A path with k edges and no retained internal vertices needs k-1 contractions to become one edge.")


def generate(seed=0):
    if seed != 0:
        raise ValueError("quick_band3_c09 is deterministic and supports seed=0 only")
    items = []
    for builder in (graph_colouring, hamming_code, hardwired_control,
                    hidden_terminal_rts_cts, instruction_selection,
                    kuratowski_wagner, lattices_fixpoints):
        items.extend(builder())
    return items


if __name__ == "__main__":
    write_items(FAMILY, generate(seed=0))
