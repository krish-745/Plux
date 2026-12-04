"""Deterministic numeric quick checks for hard-band CS units in T193 chunk 01."""

from itertools import combinations

from bank.common import PARTS, write_items

FAMILY = "quick_band_c01"


def _item(skill, number, prompt, result, checked, method, work, nudge, step):
    if result != checked:
        raise ValueError(f"{skill} variant {number}: independent computation disagrees")
    parts = dict(zip(PARTS, (3, 3, 3, 3), strict=True))
    return {
        "id": f"g_{FAMILY}_{skill}_{number:02d}",
        "family": FAMILY,
        "question_text": prompt,
        "source_kind": "generated",
        "needs_figure": False,
        "format": "numeric",
        "answer": str(result),
        "answer_value": float(result),
        "tolerance": 0,
        "checked_by": method,
        "key_receipt": {"method": method, "value": str(checked)},
        "solution": f"{work} Therefore the requested value is {result}.",
        "hint": {"nudge": nudge, "step": step},
        "tests": [{"skill": skill, "w": 1.0}],
        "difficulty_parts": parts,
        "difficulty_raw": sum(parts.values()),
    }


def activity_selection():
    cases = (
        ((1, 4), (3, 5), (0, 6), (5, 7), (8, 9), (5, 9)),
        ((0, 3), (1, 2), (3, 5), (4, 7), (5, 6), (6, 9), (8, 10)),
        ((4, 5), (1, 3), (2, 4), (3, 6), (5, 7), (6, 8), (8, 9)),
    )
    for i, activities in enumerate(cases, 1):
        ordered = sorted(activities, key=lambda pair: (pair[1], pair[0]))
        finish = []
        for start, end in ordered:
            compatible = max((j + 1 for j, (_, prior_end) in enumerate(ordered[:len(finish)])
                             if prior_end <= start), default=0)
            finish.append(max(finish[-1] if finish else 0, 1 + finish[compatible - 1] if compatible else 1))
        result = finish[-1]
        checked = max(n for n in range(1, len(activities) + 1)
                      if any(all(a[1] <= b[0] for a, b in zip(sorted(choice), sorted(choice)[1:]))
                             for choice in combinations(activities, n)))
        yield _item(
            "activity_selection", i,
            f"Each pair is (start, finish), with finish times usable immediately. Select a maximum-size "
            f"set of pairwise non-overlapping activities from {activities}. How many can be selected?",
            result, checked, "finish-time dynamic program; exhaustive subset check",
            f"Sort by finish time and extend the best compatible prefix; the optimum has {result} activities.",
            "Order activities by finish time and consider only earlier activities that finish by a candidate's start.",
            "For each sorted activity, compare skipping it with taking it after the best compatible activity.",
        )


def adders_subtractors():
    cases = (("add", "1011", "0110"), ("subtract", "1101", "0101"), ("add", "1110", "1011"))
    for i, (operation, a_bits, b_bits) in enumerate(cases, 1):
        a, b = int(a_bits, 2), int(b_bits, 2)
        carry_in = 0 if operation == "add" else 1
        rhs = b if operation == "add" else (b ^ 15)
        carry = carry_in
        total_bits = []
        carries = []
        for shift in range(4):
            abit, bbit = (a >> shift) & 1, (rhs >> shift) & 1
            bit_sum = abit + bbit + carry
            total_bits.append(bit_sum & 1)
            carry = bit_sum >> 1
            carries.append(carry)
        low = sum(bit << shift for shift, bit in enumerate(total_bits))
        result = 16 * carry + low
        exact = a + rhs + carry_in
        checked = 16 * (exact // 16) + (exact % 16)
        form = "A + B" if operation == "add" else "A + (one's-complement B) + 1"
        yield _item(
            "adders_subtractors", i,
            f"Use a 4-bit ripple adder to compute {a_bits} { '+' if operation == 'add' else '-' } {b_bits}. "
            f"For subtraction, use two's-complement subtraction A + (~B) + 1. Return 16 times the final "
            f"carry-out plus the unsigned 4-bit sum.",
            result, checked, "bit-by-bit ripple carry; integer carry check",
            f"Using {form}, the carries from bit 0 through bit 3 are {carries}; the low sum is {low:04b} "
            f"and the final carry is {carry}. Pack them as 16*{carry}+{low}={result}.",
            "For subtraction, complement B within four bits and start the carry-in at one.",
            "Add each bit with the incoming carry, then pack the final carry-out above the four sum bits.",
        )


def addressing_modes():
    cases = (
        (0x120, 3, 4, 8, 0x134, 0x2A0, 12),
        (0x080, 5, 2, -6, 0x084, 0x310, -4),
        (0x200, 2, 8, 4, 0x214, 0x150, 20),
    )
    for i, (base, index, scale, displacement, memory_at, pointer, extra) in enumerate(cases, 1):
        ea1 = base + index * scale + displacement
        assert ea1 == memory_at
        result = pointer + extra
        mem = {memory_at: pointer}
        checked = mem[base + index * scale + displacement] + extra
        yield _item(
            "addressing_modes", i,
            f"A word operand uses base-indexed indirect addressing: first compute EA1 = base + index*scale + "
            f"displacement, then read the pointer stored at memory[EA1] and add the final displacement. "
            f"Given base={base}, index={index}, scale={scale}, displacement={displacement}, "
            f"memory[{memory_at}]={pointer}, and final displacement={extra}, what is the final effective address?",
            result, checked, "base-index-indirect address evaluation; memory lookup receipt",
            f"EA1={base}+{index}*{scale}+({displacement})={ea1}; memory[EA1]={pointer}; "
            f"the final address is {pointer}+({extra})={result}.",
            "Evaluate the scaled index and first displacement before looking up the pointer.",
            "Use the pointer read from memory as the new base, then apply the final displacement.",
        )


def adjacency_list():
    graphs = (
        (("s", ("a", "b")), ("a", ("c", "d")), ("b", ("d",)), ("c", ("t",)),
         ("d", ("t",)), ("t", ())),
        (("r", ("u", "v")), ("u", ("w",)), ("v", ("u", "x")), ("w", ("x",)),
         ("x", ("y",)), ("y", ())),
        (("p", ("q", "r")), ("q", ("s", "t")), ("r", ("t", "u")), ("s", ("v",)),
         ("t", ("v",)), ("u", ("v",)), ("v", ())),
    )
    starts = ("s", "r", "p")
    for i, (rows, start) in enumerate(zip(graphs, starts, strict=True), 1):
        adjacency = dict(rows)
        distance = {start: 0}
        queue = [start]
        for node in queue:
            for neighbor in adjacency[node]:
                if neighbor not in distance:
                    distance[neighbor] = distance[node] + 1
                    queue.append(neighbor)
        result = sum(level == 2 for level in distance.values())
        frontier = {start}
        seen = {start}
        for _ in range(2):
            frontier = {neighbor for node in frontier for neighbor in adjacency[node]} - seen
            seen |= frontier
        checked = len(frontier)
        yield _item(
            "adjacency_list", i,
            f"Treat this directed graph as adjacency lists, with listed neighbors in the given order: {rows}. "
            f"Starting at {start}, how many distinct vertices have shortest-path distance exactly 2?",
            result, checked, "BFS over adjacency lists; independent level-frontier propagation",
            f"BFS discovers vertices at distances {sorted(distance.values())}; exactly two edges from {start} "
            f"are {result} distinct vertices.",
            "Track the first distance at which each vertex is discovered; ignore repeated visits.",
            "Expand the start's neighbors once, then expand that frontier and remove all previously seen vertices.",
        )


def adjacency_matrix():
    cases = (
        (("a", "b", "c", "d"), "a", "d", (("a", "b"), ("a", "c"), ("b", "c"),
         ("b", "d"), ("c", "b"), ("c", "d"), ("d", "a"))),
        (("p", "q", "r", "s"), "p", "s", (("p", "q"), ("p", "r"), ("q", "r"),
         ("q", "s"), ("r", "q"), ("s", "p"), ("s", "r"))),
        (("w", "x", "y", "z"), "w", "z", (("w", "x"), ("x", "y"), ("y", "x"),
         ("y", "z"), ("z", "w"), ("w", "y"), ("x", "z"))),
    )
    for i, (nodes, source, target, edges) in enumerate(cases, 1):
        index = {node: j for j, node in enumerate(nodes)}
        matrix = [[0] * len(nodes) for _ in nodes]
        for left, right in edges:
            matrix[index[left]][index[right]] = 1
        s, t = index[source], index[target]
        result = sum(matrix[s][k] * matrix[k][t] for k in range(len(nodes)))
        checked = sum(1 for first, second in edges if first == source
                      for third, fourth in edges if third == second and fourth == target)
        yield _item(
            "adjacency_matrix", i,
            f"A directed graph has vertices {nodes} and edges {edges}. Its adjacency matrix has A[u,v]=1 "
            f"for each listed edge and 0 otherwise. How many directed walks of exactly length 2 go from "
            f"{source} to {target}?",
            result, checked, "adjacency-matrix square entry; intermediate-vertex enumeration",
            f"The requested value is (A^2)[{source},{target}] = sum_k A[{source},k]*A[k,{target}] "
            f"over the four possible intermediate vertices, which gives {result}.",
            "A length-two walk chooses one intermediate vertex.",
            "For each vertex k, multiply the matrix entry from the source to k by the entry from k to the target, then sum.",
        )


def assembly_basics():
    programs = (
        (3, 4, ("LSL R0, R0, #1", "ADD R0, R0, #1")),
        (20, 3, ("LSL R0, R0, #1", "SUB R0, R0, #3")),
        (2, 5, ("ADD R0, R0, R0", "ADD R0, R0, R0", "ADD R0, R0, #2")),
    )
    for i, (initial, repetitions, body) in enumerate(programs, 1):
        value = initial
        for _ in range(repetitions):
            for instruction in body:
                if instruction.startswith("LSL"):
                    value <<= 1
                elif instruction == "ADD R0, R0, R0":
                    value += value
                elif instruction.startswith("ADD"):
                    value += int(instruction.rsplit("#", 1)[1])
                else:
                    value -= int(instruction.rsplit("#", 1)[1])
        result = value
        if i == 1:
            checked = initial * (2 ** repetitions) + (2 ** repetitions - 1)
        elif i == 2:
            checked = (initial - 3) * (2 ** repetitions) + 3
        else:
            checked = initial * (4 ** repetitions) + 2 * sum(4 ** power for power in range(repetitions))
        yield _item(
            "assembly_basics", i,
            f"Assume 32-bit unsigned R0 with no overflow. Initialize R0={initial}, then execute the following "
            f"loop body exactly {repetitions} times: {body}. What is the final decimal value in R0?",
            result, checked, "instruction-by-instruction execution; closed-form recurrence",
            f"After each iteration, the body maps the old R0 to {('2R0+1' if i == 1 else '2R0-3' if i == 2 else '4R0+2')}. "
            f"Executing that recurrence {repetitions} times from {initial} gives R0={result}.",
            "Translate the loop body into one recurrence for the old and new register value.",
            "Apply the recurrence once per loop iteration, keeping the instruction order.",
        )


def backup_recovery():
    cases = (
        (120, (("A", 30, True), ("B", -18, False), ("C", 7, True), ("D", -4, True))),
        (450, (("T1", -65, True), ("T2", 90, False), ("T3", -35, True), ("T4", 12, False))),
        (75, (("X", 140, False), ("Y", -26, True), ("Z", 19, True), ("W", -8, False))),
    )
    for i, (checkpoint, log) in enumerate(cases, 1):
        balance = checkpoint
        for _, delta, _ in log:
            balance += delta
        for _, delta, committed in reversed(log):
            if not committed:
                balance -= delta
        result = balance
        checked = checkpoint + sum(delta for _, delta, committed in log if committed)
        yield _item(
            "backup_recovery", i,
            f"A consistent full backup records balance {checkpoint}. The later transaction log is "
            f"(transaction, balance change, committed-at-crash): {log}. Recovery redoes logged changes "
            f"then undoes every uncommitted transaction. What balance is restored?",
            result, checked, "redo-then-undo log replay; committed-transaction sum",
            f"Replay all changes from {checkpoint}, then reverse uncommitted changes; the recovered balance is {result}.",
            "Start from the backup, apply the log in order, and identify transactions lacking a commit.",
            "Undo each uncommitted change after redo; committed changes remain in the restored balance.",
        )


def basis_dimension():
    cases = (
        ((1, 2, 0), (2, 4, 0), (0, 1, 1), (3, 7, 1)),
        ((1, 0, 2), (0, 1, 1), (1, 1, 3), (2, -1, 3)),
        ((2, 1, 0), (0, 3, 1), (4, 5, 1), (6, 8, 2)),
    )
    for i, vectors in enumerate(cases, 1):
        matrix = [list(map(float, v)) for v in vectors]
        rank = 0
        for col in range(3):
            pivot = next((row for row in range(rank, len(matrix)) if abs(matrix[row][col]) > 1e-9), None)
            if pivot is None:
                continue
            matrix[rank], matrix[pivot] = matrix[pivot], matrix[rank]
            divisor = matrix[rank][col]
            matrix[rank] = [x / divisor for x in matrix[rank]]
            for row in range(len(matrix)):
                if row != rank:
                    factor = matrix[row][col]
                    matrix[row] = [x - factor * y for x, y in zip(matrix[row], matrix[rank], strict=True)]
            rank += 1
        result = rank
        nonzero = [v for v in vectors if any(v)]
        # Independent rank check: test whether any 3-vector determinant is nonzero,
        # then whether any pair has a nonzero cross product.
        dets = []
        for a, b, c in combinations(vectors, 3):
            dets.append(a[0] * (b[1]*c[2] - b[2]*c[1]) -
                        a[1] * (b[0]*c[2] - b[2]*c[0]) +
                        a[2] * (b[0]*c[1] - b[1]*c[0]))
        if any(dets):
            checked = 3
        elif any(a[1]*b[2] != a[2]*b[1] or a[2]*b[0] != a[0]*b[2] or a[0]*b[1] != a[1]*b[0]
                 for a, b in combinations(vectors, 2)):
            checked = 2
        else:
            checked = 1 if nonzero else 0
        yield _item(
            "basis_dimension", i,
            f"Given vectors {vectors} in R^3, what is the dimension of their span (the rank of the set)?",
            result, checked, "Gaussian elimination; determinant and cross-product rank check",
            f"Row reduction leaves {result} pivot columns, so the vectors span a subspace of dimension {result}.",
            "Arrange the vectors as rows and use row operations to find the number of pivots.",
            "The span dimension equals the row rank; dependent vectors add no new pivot.",
        )


def generate(seed=0):
    """Return a deterministic fixed set; seed is accepted for writer-interface consistency."""
    del seed
    builders = (
        activity_selection, adders_subtractors, addressing_modes, adjacency_list,
        adjacency_matrix, assembly_basics, backup_recovery, basis_dimension,
    )
    return [item for builder in builders for item in builder()]


if __name__ == "__main__":
    print(write_items(FAMILY, generate(seed=0)))
