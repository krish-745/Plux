"""Three linked-inference hard checks for each requested T193 CS unit."""

from itertools import permutations
from math import comb, factorial

from bank.common import PARTS, write_items

FAMILY = "quick_band_c27"
HARD = dict(zip(PARTS, (3, 3, 3, 3), strict=True))


def _item(skill, number, prompt, result, checked, method, work, nudge, step):
    if result != checked:
        raise ValueError(f"{skill} case {number}: independent check disagrees")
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
        "key_receipt": {"method": f"independent: {method}", "value": str(checked)},
        "solution": f"{work} The result is {result}.",
        "hint": {"nudge": nudge, "step": step},
        "tests": [{"skill": skill, "w": 1.0}],
        "difficulty_parts": HARD.copy(),
        "difficulty_raw": 12,
    }


def turing_machine_basics():
    cases = (5, 8, 11)
    for i, n in enumerate(cases, 1):
        # First pass alternates q0/q1, marking every second 1; the blank branch writes A for even n, B for odd n.
        tape = ["1"] * n
        state = "q0"
        head = 0
        steps = 0
        while head < n and tape[head] == "1":
            if state == "q0":
                state = "q1"
            else:
                tape[head] = "X"
                state = "q0"
            head += 1
            steps += 1
        tape.append("A" if state == "q0" else "B")
        head = n - 1
        steps += 1  # state-dependent append transition moves left onto the last input symbol
        # Second pass rewinds over both symbols, then halts on the blank to the left of the input.
        while head >= 0:
            head -= 1
            steps += 1
        steps += 1
        x_count = tape.count("X")
        marker_value = 1 if tape[-1] == "A" else 2
        result = 1000 * x_count + 100 * marker_value + steps
        # Independent check counts alternating marks, branches on parity, and totals both scan passes plus halt.
        checked = 1000 * (n // 2) + 100 * (1 if n % 2 == 0 else 2) + (2 * n + 2)
        yield _item(
            "turing_machine_basics", i,
            f"A one-tape TM starts on 1^{n} at its left end. In state q0, on 1 it leaves 1 and moves R to q1; q1 on 1 writes X and moves R to q0. On the first blank, q0 writes A and moves L, while q1 writes B and moves L. State qR then moves L across 1 or X; on the blank left of the input it halts. Encode the run as 1000×(number of X symbols)+100×(A=1, B=2)+the number of transitions through halt. What is the code?",
            result, checked, "two-pass TM transition trace",
            f"The first pass marks every second input symbol, leaving {n // 2} X symbols; input parity selects marker code {marker_value}. The right scan, append, rewind, and halt take {n}+1+{n}+1={steps} transitions. Combining these gives {result}.",
            "Track the alternating control state as well as the symbols written during the rightward scan.",
            "After the branch writes its marker, count the marked input cells; the rewind only moves the head to halt.")


def type_checking():
    # The conditional branches are typed independently, joined to a common type, then assigned.
    cases = (
        (("byte", "short"), ("int", "byte"), "float", "p ? (a+b) : (c+d)"),
        (("short", "short"), ("byte", "int"), "float", "p ? (a+b) : (c+d)"),
        (("byte", "byte"), ("short", "int"), "float", "p ? (a+b) : (c+d)"),
    )
    rank = {"byte": 0, "short": 1, "int": 2, "float": 3}
    for i, (first, second, destination, expression) in enumerate(cases, 1):
        left_type = max(first, key=rank.__getitem__)
        right_type = max(second, key=rank.__getitem__)
        common = max((left_type, right_type), key=rank.__getitem__)
        result = sum(rank[t] < rank[out] for pair, out in ((first, left_type), (second, right_type)) for t in pair)
        result += int(rank[left_type] < rank[common]) + int(rank[right_type] < rank[common])
        result += int(rank[common] < rank[destination])
        # Independent receipt enumerates the inserted casts at each AST boundary, one conversion per operand/cast.
        inserted = [t for pair, out in ((first, left_type), (second, right_type)) for t in pair if rank[t] < rank[out]]
        inserted += [left_type] if rank[left_type] < rank[common] else []
        inserted += [right_type] if rank[right_type] < rank[common] else []
        inserted += [common] if rank[common] < rank[destination] else []
        checked = len(inserted)
        yield _item(
            "type_checking", i,
            "Use the widening order byte<short<int<float. Each addition and the conditional join use their wider operand type. "
            f"Type-check `{expression}`, with boolean condition p, operand types ({first[0]},{first[1]}) for the first addition "
            f"and ({second[0]},{second[1]}) for the other. Assign the conditional result to {destination}. "
            "Count conversions inserted in both branches, the join, and the assignment. Each conversion goes directly to its target type.",
            result, checked, "conditional-expression type derivation",
            f"The branch result types are {left_type} and {right_type}; the conditional joins at {common}. Count operand promotions in both branches, a join cast for any narrower branch, and the final cast to {destination}: {result} conversions.",
            "Type each branch's arithmetic before finding the conditional expression's common type.",
            "Count casts at three levels: operator operands, branch-to-join, and join-to-destination.")


def universal_tm():
    # Table rows are ordered; lookup examines rows in order at a cost of 2 host moves per row inspected.
    table = [("A", "0", "B", "1", "R"), ("A", "1", "A", "0", "R"),
             ("B", "0", "H", "1", "S"), ("B", "1", "A", "0", "L")]
    cases = (("01", 4), ("00", 2), ("11", 2))
    for i, (input_tape, expected_steps) in enumerate(cases, 1):
        tape = list(input_tape)
        head, state, host_moves, transitions = 0, "A", 0, 0
        lookup_rows = []
        while state != "H":
            symbol = tape[head] if 0 <= head < len(tape) else "_"
            row_index = next((j for j, row in enumerate(table, 1) if row[:2] == (state, symbol)), None)
            if row_index is None:
                host_moves += 2  # universal machine's no-row/halt check
                break
            lookup_rows.append(row_index)
            host_moves += 2 * row_index + 1  # scan through the matching row, then execute it
            _, _, state, write, direction = table[row_index - 1]
            if 0 <= head < len(tape):
                tape[head] = write
            elif write != "_":
                tape.extend("_" for _ in range(head - len(tape)))
                tape.append(write)
            head += 1 if direction == "R" else -1 if direction == "L" else 0
            transitions += 1
        if transitions != expected_steps:
            raise ValueError("universal-TM fixture transition count changed")
        result = host_moves
        # Independent cost receipt sums the actual matched row indices, plus executions and the terminal miss check.
        checked = sum(2 * row + 1 for row in lookup_rows) + (2 if state != "H" else 0)
        yield _item(
            "universal_tm", i,
            f"A universal TM interprets this ordered transition table (state,symbol→next,write,move): {table}. "
            "Each successful lookup checks the rows in order and costs 2 host moves per row inspected, plus 1 to apply the match. "
            f"Start in A at cell 0 on input `{input_tape}` with blanks elsewhere. "
            "If there is no matching row, the simulator halts at an additional fixed cost of 2 host moves. What is the total host-move count?",
            result, checked, "interpreted table lookup simulation",
            f"The branch-dependent matched rows are {lookup_rows}; each lookup costs twice its row number plus one application move. The run uses {transitions} simulated transitions, then a no-row halt check.",
            "At each simulated step, use both the current state and scanned symbol to select the first matching table row.",
            "Add the ordered lookup scan and application cost for each branch, then include the terminal no-match check if needed.")


def unrestricted_grammars():
    cases = (3, 4, 5)
    for i, n in enumerate(cases, 1):
        # Execute CB→BC rewrites until all B symbols precede all C symbols.
        sentential = list("BC" * n)
        result = 0
        while True:
            pair = next((j for j in range(len(sentential) - 1) if sentential[j:j + 2] == ["C", "B"]), None)
            if pair is None:
                break
            sentential[pair:pair + 2] = ["B", "C"]
            result += 1
        # Independent inversion count: each of n B symbols crosses all C symbols to its right.
        checked = sum(1 for b_index in range(n) for c_index in range(n) if c_index > b_index)
        yield _item(
            "unrestricted_grammars", i,
            f"A type-0 grammar starts with S and uses S→aSBC | aBC, CB→BC, aB→ab, bB→bb, bC→bc, cC→cc. Its standard expansion for n= {n} produces a^{n}(BC)^{n}; the terminalization rules then produce a^{n}b^{n}c^{n}. How many applications of the multi-symbol rule CB→BC are required before terminalization?",
            result, checked, "type-0 derivation and inversion count",
            f"Each B must move left of every C that was to its right in (BC)^{n}. The needed swaps are (n−1)+(n−2)+…+1={result}.",
            "The derivation must place every B before every C before the context-sensitive terminalization rules can finish.",
            "Count the B/C inversions in the alternating block; each rewrite removes exactly one inversion.")


def von_neumann_components():
    cases = (2, 3, 5)
    for i, initial_n in enumerate(cases, 1):
        # Program: LOAD N; loop: SUB ONE; STORE N; BRNZ loop; HALT.
        pc, ac, n, fetches, data_transfers = 0, 0, initial_n, 0, 0
        while True:
            fetches += 1
            if pc == 0:  # LOAD N
                ac, data_transfers, pc = n, data_transfers + 1, 1
            elif pc == 1:  # SUB ONE
                ac, data_transfers, pc = ac - 1, data_transfers + 1, 2
            elif pc == 2:  # STORE N
                n, data_transfers, pc = ac, data_transfers + 1, 3
            elif pc == 3:  # BRNZ loop
                pc = 1 if n != 0 else 4
            else:
                break
        result = fetches + data_transfers
        # Independent accounting uses N loop passes: 1 LOAD + 3 loop instructions per pass + HALT fetch;
        # each pass has one SUB read and one STORE write, in addition to the initial LOAD read.
        checked = (3 * initial_n + 2) + (2 * initial_n + 1)
        yield _item(
            "von_neumann_components", i,
            f"A single-bus stored-program CPU has `LOAD N; loop: SUB ONE; STORE N; BRNZ loop; HALT`, with N={initial_n}. "
            "SUB subtracts 1 from the accumulator, STORE leaves the accumulator intact, and BRNZ branches if the accumulator is nonzero. "
            "Every instruction fetch uses the shared memory bus. LOAD, SUB and STORE also make one data-memory transfer each. "
            "How many bus transfers occur, including the fetch of HALT?",
            result, checked, "stored-program loop bus trace",
            f"The branch repeats the three-instruction loop {initial_n} times: {3 * initial_n} loop fetches, plus LOAD and HALT fetches. Data traffic is one LOAD and {2 * initial_n} loop accesses, giving {result}.",
            "The branch is taken after each decrement except the final one; fetches and data transfers both use the same bus.",
            "Count dynamic instruction fetches from the branch path, then count the separate data accesses.")


def x_analytical_reasoning():
    # Block D immediately precedes E. The remaining tasks form one precedence chain.
    cases = (
        (("A", "B", "C", "D", "E"), ("A", "B", "C")),
        (("A", "B", "C", "D", "E", "F"), ("A", "B", "C", "D")),
        (("A", "B", "C", "D", "E", "F", "G"), ("A", "B", "C", "D", "E")),
    )
    for i, (tasks, chain) in enumerate(cases, 1):
        valid = 0
        for ordering in permutations(tasks):
            positions = {task: index for index, task in enumerate(ordering)}
            valid += (all(positions[a] < positions[b] for a, b in zip(chain, chain[1:]))
                      and positions["E"] == positions["D"] + 1)
        result = valid
        # Independent block placement: collapse DE, keep the other chain ordered, then insert the block.
        free_tasks = [task for task in tasks if task not in {"D", "E"}]
        block_orderings = 0
        for ordering in permutations(free_tasks + ["DE"]):
            expanded = tuple(symbol for atom in ordering for symbol in (("D", "E") if atom == "DE" else (atom,)))
            positions = {task: index for index, task in enumerate(expanded)}
            block_orderings += all(positions[a] < positions[b] for a, b in zip(chain, chain[1:]))
        checked = block_orderings
        yield _item(
            "x_analytical_reasoning", i,
            f"Order tasks {', '.join(tasks)}. The clues say {'<'.join(chain)} in that order and D is immediately followed by E. Tasks outside the chain may appear anywhere, subject to those clues. How many complete schedules satisfy all clues?",
            result, checked, "constraint-satisfaction ordering count",
            f"Treat DE as one block, then place the remaining ordered chain around it. The valid block placements among {len(tasks)-1} objects total {result}.",
            "Use the adjacency clue to keep D and E together before applying the precedence chain.",
            "Collapse DE to one object, enumerate its placements among the other tasks, and retain only orders satisfying the chain.")


def x_concurrency_multithreading():
    cases = ((2, (2, 5), 10), (2, (3, 7), 20), (3, (2, 4, 7), 10))
    for i, (thread_count, increments, initial) in enumerate(cases, 1):
        # Each thread performs read, local-add, write; explore all interleavings preserving per-thread order.
        events = [(thread, phase) for thread in range(thread_count) for phase in range(3)]
        schedules = []
        def walk(prefix, next_phase):
            if len(prefix) == len(events):
                schedules.append(prefix)
                return
            for thread in range(thread_count):
                phase = next_phase[thread]
                if phase < 3:
                    updated = list(next_phase)
                    updated[thread] += 1
                    walk(prefix + [(thread, phase)], updated)
        walk([], [0] * thread_count)
        lost = 0
        for schedule in schedules:
            shared = initial
            local = [None] * thread_count
            for thread, phase in schedule:
                if phase == 0:
                    local[thread] = shared
                elif phase == 1:
                    local[thread] += increments[thread]
                else:
                    shared = local[thread]
            lost += shared != initial + sum(increments)
        result = lost
        # Independent partial-order count: all schedules minus serial transaction orders; every overlap can lose an update.
        total = factorial(3 * thread_count) // (factorial(3) ** thread_count)
        checked = total - factorial(thread_count)
        yield _item(
            "x_concurrency_multithreading", i,
            f"{thread_count} threads each execute atomic events in this order: read shared x, add their respective increments {increments}, write the local result. x starts at {initial}. Count the feasible sequentially consistent interleavings (preserving each thread's read<compute<write order) whose final x loses at least one increment compared with {initial}+sum({increments}).",
            result, checked, "read-compute-write interleaving enumeration",
            f"There are {len(schedules)} legal event schedules. Only fully serialized transaction orders preserve every increment; all other interleavings can read a stale x and overwrite an update. The lost-update count is {result}.",
            "A thread computes from the value it read, even if another thread writes before its own write event.",
            "Count all order-preserving event shuffles, then exclude the serial transaction orders that cannot lose updates.")


def x_er_modelling():
    cases = ((18, 12, 6, 2, 3), (20, 15, 5, 3, 5), (24, 18, 8, 2, 4))
    for i, (student_n, employee_n, overlap, per_person, per_project) in enumerate(cases, 1):
        students = {f"S{j}" for j in range(student_n)}
        employees = {f"S{j}" for j in range(overlap)} | {f"E{j}" for j in range(employee_n - overlap)}
        people = students | employees
        relationship_rows = len(people) * per_person
        if relationship_rows % per_project:
            raise ValueError("ER fixture relationship counts must divide evenly")
        result = relationship_rows // per_project
        # Independent incidence receipt expands a row for every distinct person/assignment slot, then groups by project.
        assignments = [(person, slot) for person in people for slot in range(per_person)]
        project_links = {f"P{row // per_project}" for row, _assignment in enumerate(assignments)}
        checked = len(project_links)
        yield _item(
            "x_er_modelling", i,
            "A PEOPLE supertype is totally specialized into overlapping STUDENT and EMPLOYEE subtypes, so every person belongs to at least one. "
            f"There are {student_n} students and {employee_n} employees, with {overlap} people in both. "
            f"Each person participates in exactly {per_person} distinct PROJECT_ASSIGNMENT rows, "
            f"and each project has exactly {per_project} distinct people, one row per person. How many projects are represented?",
            result, checked, "overlapping subtype and relationship cardinality",
            f"The subtype union has {student_n}+{employee_n}−{overlap}={len(people)} distinct people. This gives {len(people)}×{per_person} assignment rows, grouped {per_project} people per project: {result} projects.",
            "Use the overlap when counting distinct PEOPLE; the shared individuals are not separate supertype entities.",
            "First apply inclusion-exclusion to the subtype populations, then count relationship rows and group by project participation.")


def generate(seed=0):
    if seed != 0:
        raise ValueError("quick_band_c27 is deterministic and accepts seed=0 only")
    builders = (turing_machine_basics, type_checking, universal_tm, unrestricted_grammars,
                von_neumann_components, x_analytical_reasoning, x_concurrency_multithreading, x_er_modelling)
    return [item for builder in builders for item in builder()]


if __name__ == "__main__":
    print(write_items(FAMILY, generate(seed=0)))
