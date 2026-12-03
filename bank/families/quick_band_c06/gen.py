"""Three exact, multi-step hard checks for each missing T193 CS unit."""

from bank.common import PARTS, write_items

FAMILY = "quick_band_c06"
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


def comparators():
    cases = (
        ([(13, 9), (6, 6), (7, 12), (15, 3), (10, 14), (8, 2)],),
        ([(21, 20), (17, 25), (31, 31), (12, 4), (19, 23), (28, 16), (5, 11)],),
        ([(42, 17), (36, 41), (29, 29), (55, 54), (63, 70), (18, 9), (47, 50), (33, 2)],),
    )
    for i, (pairs,) in enumerate(cases, 1):
        result = sum(a > b for a, b in pairs)
        checked = sum(1 for a, b in pairs if (a - b) > 0)
        yield _item("comparators", i, f"A cascaded unsigned magnitude comparator receives these operand pairs. For how many pairs does its A>B output assert? {pairs}", result, checked, "unsigned comparator cascade", f"Compare from the most significant differing bit in each pair; the greater-A cases are counted across {len(pairs)} comparisons.", "For each pair, find the first bit position from the left where the operands differ.", "Count only pairs whose first differing bit is 1 in A and 0 in B.")


def compiler_phases():
    cases = (([4, 7, 3], [6, 2, 5]), ([8, 2, 6, 3], [3, 7, 4, 5]), ([5, 5, 2, 9], [8, 1, 6, 2]))
    for i, (front, back) in enumerate(cases, 1):
        # One front-end worker and one back-end worker; each file's back end waits for its own front end.
        t_front = t_back = 0
        for f, b in zip(front, back, strict=True):
            t_front += f
            t_back = max(t_back, t_front) + b
        result = t_back
        # Independent schedule recurrence, expressed as cumulative release times and backend completion.
        ready = 0
        finishes = []
        for j in range(len(front)):
            ready += front[j]
            finishes.append(max(ready, finishes[-1] if finishes else 0) + back[j])
        checked = finishes[-1]
        yield _item("compiler_phases", i, f"A compiler processes files in numbered order. The listed front-end durations and listed back-end durations correspond to files 1 through {len(front)} respectively. One front-end worker and one back-end worker run; each back-end pass waits for that file's front end and the preceding back-end pass. Front-end ms={front}; back-end ms={back}. What is the total time until the last back-end pass finishes?", result, checked, "front-end/back-end pipeline schedule", f"Track the cumulative front-end release time and schedule each back end after both its input is ready and the preceding back end is free: {result} ms.", "The front end is one worker; the back end is another worker with per-file dependencies.", "For each file, its back-end start is the later of its front-end finish and the previous back-end finish.")


def computer_registers():
    # Tiny stored-program trace: each instruction fetch increments PC; LDA reads memory, ADD adds it to AC.
    cases = ((["LDA 20", "ADD 21", "ADD 22", "LDA 23"], {20: 11, 21: 7, 22: 5, 23: 31}, 4),
             (["LDA 8", "ADD 9", "ADD 10", "LDA 11", "ADD 12"], {8: 14, 9: 6, 10: 9, 11: 31, 12: 27}, 10),
             (["LDA 40", "ADD 41", "ADD 42", "ADD 43", "ADD 44", "LDA 45"], {40: 20, 41: 8, 42: 4, 43: 13, 44: 2, 45: 39}, 2))
    for i, (program, data_memory, start) in enumerate(cases, 1):
        instruction_memory = {start + offset: instruction for offset, instruction in enumerate(program)}
        pc, ac, mar, mdr, ir = start, 0, 0, 0, ""
        while pc in instruction_memory:
            mar = pc
            mdr = instruction_memory[mar]
            ir = mdr
            pc += 1
            opcode, address = ir.split()
            mar = int(address)
            mdr = data_memory[mar]
            ac = mdr if opcode == "LDA" else ac + mdr
        result = ac
        last_load = max(index for index, instruction in enumerate(program) if instruction.startswith("LDA"))
        checked = data_memory[int(program[last_load].split()[1])] + sum(
            data_memory[int(instruction.split()[1])]
            for instruction in program[last_load + 1:] if instruction.startswith("ADD"))
        yield _item("computer_registers", i, f"A CPU starts at PC={start}, AC=0. Instruction memory is separate from data memory. Fetch uses PC→MAR, instruction_memory[MAR]→MDR→IR, then increments PC; execution uses MAR for the operand address in data memory, MDR for its value, LDA replaces AC, and ADD adds to AC. After this program, what is AC? Data memory={data_memory}; instruction words in increasing PC order={program}.", result, checked, "register-transfer instruction trace", f"Fetch advances PC through the separate instruction memory. The last LDA sets AC to {data_memory[int(program[last_load].split()[1])]}; subsequent ADD operands sum to {result - data_memory[int(program[last_load].split()[1])]}. Final AC={result}.", "Keep the fetch address in PC/MAR separate from each instruction's data address.", "Track AC through IR order; after the last LDA, add only the remaining ADD operands.")


def concurrency_control_locking():
    cases = (
        ([('T1', 'X', 'A'), ('T2', 'X', 'B'), ('T1', 'X', 'B'), ('T2', 'X', 'A')],),
        ([('T1', 'S', 'A'), ('T2', 'S', 'A'), ('T3', 'X', 'B'), ('T3', 'X', 'A'), ('T1', 'X', 'B')],),
        ([('T1', 'X', 'A'), ('T2', 'S', 'B'), ('T3', 'X', 'C'), ('T1', 'X', 'B'), ('T2', 'X', 'C'), ('T3', 'X', 'A')],),
    )
    for i, (requests,) in enumerate(cases, 1):
        holders, waiting = {}, set()
        for txn, mode, resource in requests:
            owners = holders.get(resource, {})
            compatible = all(owner == txn or (mode == "S" and held_mode == "S") for owner, held_mode in owners.items())
            if compatible:
                holders.setdefault(resource, {})[txn] = mode
            else:
                waiting.add(txn)
        result = len(waiting)
        # Independent check: each request conflicts iff another transaction holds X or this request is X.
        conflicts = {txn for txn, mode, resource in requests
                     if any(owner != txn and (held == "X" or mode == "X")
                            for owner, held in holders.get(resource, {}).items())}
        checked = len(conflicts)
        yield _item("concurrency_control_locking", i, f"Under strict two-phase locking, transactions keep granted locks until commit. Process requests in order; a blocked request waits and is not granted. Count distinct transactions blocked at least once. Requests (transaction, mode, resource): {requests}.", result, checked, "strict-2PL lock schedule", f"Grant compatible shared locks or an unconflicted exclusive lock; incompatible requests wait. {result} transaction(s) are blocked.", "An X lock conflicts with another transaction's S or X lock; S conflicts with another transaction's X.", "Track granted locks per resource and count distinct requesters whose incompatible lock is held elsewhere.")


def continuity_one_var():
    cases = ((1, 3, 4, 12), (-1, 5, 3, 1), (2, 8, 5, -1))
    for i, (left_x, left_limit, right_x, right_limit) in enumerate(cases, 1):
        result = (right_limit - left_limit) // (right_x - left_x)
        checked = (left_limit - result * left_x) == (right_limit - result * right_x)
        constant = left_limit - result * left_x
        prompt = (f"A piecewise function has left-hand limit {left_limit} at x={left_x}, middle rule f(x)=kx+c, "
                  f"and right-hand limit {right_limit} at x={right_x}, where {left_x}<{right_x}. "
                  f"Continuity at both breakpoints determines k and c. What is k?")
        yield _item("continuity_one_var", i, prompt, result, result if checked else None, "two-breakpoint continuity system", f"Continuity gives {left_x}k+c={left_limit} and {right_x}k+c={right_limit}. Subtracting yields k={result}; then c={constant}, which satisfies both endpoint limits.", "Write one equality for the middle rule at each breakpoint.", "Subtract the two endpoint equations to eliminate c, then solve for k.")


def control_hazards_branch_prediction():
    cases = ((["T", "T", "N", "T", "N", "N", "T"], 1, 2),
             (["N", "N", "T", "T", "T", "N", "T", "T"], 2, 3),
             (["T", "N", "N", "N", "T", "T", "N", "T", "N"], 3, 2))
    for i, case in enumerate(cases, 1):
        seq, penalty, initial = case
        state = initial  # 0/1 predict N; 2/3 predict T; saturating update after each outcome.
        misses = 0
        for actual in seq:
            prediction = "T" if state >= 2 else "N"
            misses += prediction != actual
            state = min(3, state + 1) if actual == "T" else max(0, state - 1)
        result = misses * penalty
        # Independent direct recurrence using states indexed by predicted direction.
        s, wrong = initial, 0
        for outcome in seq:
            wrong += (s >= 2) != (outcome == "T")
            s += 1 if outcome == "T" and s < 3 else -1 if outcome == "N" and s > 0 else 0
        checked = wrong * penalty
        yield _item("control_hazards_branch_prediction", i, f"A two-bit saturating predictor starts in state {initial} (0/1 predicts not-taken; 2/3 predicts taken). For outcomes {seq}, each misprediction costs {penalty} cycles. How many penalty cycles are lost?", result, checked, "two-bit branch predictor trace", f"Update the saturating counter after each outcome; {misses} mispredictions at {penalty} cycles each cost {result} cycles.", "State 0 or 1 predicts N; state 2 or 3 predicts T.", "Predict, count a mismatch, then move one state toward the actual outcome, saturating at 0 and 3.")


def counters():
    cases = ((4, 3, 2), (5, 4, 3), (6, 5, 4))
    for i, (bits, ripple_ff, gate) in enumerate(cases, 1):
        tpd = 3 + i  # ns per flip-flop
        sync_delay = tpd + gate
        ripple_delay = bits * tpd
        result = ripple_delay - sync_delay
        checked = sum(tpd for _ in range(bits)) - (tpd + gate)
        yield _item("counters", i, f"A {bits}-bit counter uses flip-flops with clock-to-Q delay {tpd} ns. The synchronous design has {gate} ns of extra decode delay; the asynchronous ripple design has one flip-flop delay per stage. By how many ns does ripple settling exceed synchronous settling?", result, checked, "ripple versus synchronous counter delay", f"Ripple delay is {bits}×{tpd}={ripple_delay} ns; synchronous delay is {tpd}+{gate}={sync_delay} ns; difference={result} ns.", "Ripple stages settle serially, while synchronous outputs share the clock and incur one decode delay.", "Compute both delays from the stated flip-flop and gate delays, then subtract synchronous from ripple.")


def counting_sort():
    cases = (([4, 2, 3, 2, 1, 4, 2], 2, 2), ([3, 1, 4, 1, 2, 4, 1, 3], 1, 3), ([5, 2, 4, 2, 3, 5, 1, 2, 4], 2, 3))
    for i, (values, target, occurrence) in enumerate(cases, 1):
        # Stable counting sort: position is all lower keys plus prior equal keys in original order.
        result = sum(v < target for v in values) + occurrence
        counts = {key: values.count(key) for key in range(min(values), max(values) + 1)}
        checked = sum(counts[key] for key in counts if key < target) + occurrence
        yield _item("counting_sort", i, f"A stable counting sort orders this array in ascending order. For the {occurrence}{'nd' if occurrence == 2 else 'rd' if occurrence == 3 else 'st'} occurrence of key {target} in the original input, what is its 1-based output position? Input={values}.", result, checked, "count-prefix stable placement", f"All keys smaller than {target} occupy {sum(v < target for v in values)} slots; earlier equal keys keep their order. Position={result}.", "Count every value below the target, then include earlier copies of the target.", "Stable placement is the lower-key prefix count plus the target's occurrence number.")


def generate(seed=0):
    if seed != 0:
        raise ValueError("quick_band_c06 is deterministic and accepts seed=0 only")
    builders = (comparators, compiler_phases, computer_registers, concurrency_control_locking,
                continuity_one_var, control_hazards_branch_prediction, counters, counting_sort)
    return [item for builder in builders for item in builder()]


if __name__ == "__main__":
    print(write_items(FAMILY, generate(seed=0)))
