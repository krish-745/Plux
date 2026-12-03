"""Computed hard numeric checks for T193 recurrence, Mealy, and MIPS timing."""
from functools import lru_cache

from bank.common import PARTS, write_items

FAMILY = "quick_band_c16"
HARD = dict(zip(PARTS, (3, 3, 3, 3), strict=True))


def _item(skill, i, prompt, value, checked, method, work, nudge, step):
    if value != checked:
        raise ValueError(f"{skill} case {i}: independent calculation disagrees ({value} != {checked})")
    return {"id": f"g_{FAMILY}_{skill}_{i:02d}", "family": FAMILY,
            "question_text": prompt, "source_kind": "generated", "needs_figure": False,
            "format": "numeric", "answer": str(value), "answer_value": float(value),
            "tolerance": 0, "checked_by": method,
            "key_receipt": {"method": f"independent: {method}", "value": str(checked)},
            "solution": f"{work} Result: {value}.",
            "hint": {"nudge": nudge, "step": step},
            "tests": [{"skill": skill, "w": 1.0}],
            "difficulty_parts": HARD.copy(), "difficulty_raw": 12}


def _recurrence_case(skill, i, prompt, initial, coeffs, n, explain):
    # Solver: bottom-up dynamic programming from the supplied initial vector.
    values = list(initial)
    while len(values) <= n:
        k = len(values)
        values.append(sum(coeff * values[k - offset - 1]
                          for offset, coeff in enumerate(coeffs)))
    primary = values[n]

    # Independent reference: top-down recurrence with memoized recursive evaluation.
    @lru_cache(None)
    def reference(k):
        if k < len(initial):
            return initial[k]
        return sum(coeff * reference(k - offset - 1)
                   for offset, coeff in enumerate(coeffs))

    checked = reference(n)
    return _item(skill, i, prompt, primary, checked, "bottom-up recurrence versus memoized recursion",
                 explain.format(value=primary, values=values[:n + 1]),
                 "Use the initial values and apply the recurrence one index at a time.",
                 "Check the target term by evaluating the same recurrence from the initial conditions.")


RECURRENCES = [
    ("modelling_with_recurrences", "Binary strings of length n contain no consecutive 1s. Let a0=1,a1=2 and an=an−1+an−2. What is a7?", [1, 2], [1, 1], 7, "The iterated terms are {values}; the final value is {value}."),
    ("modelling_with_recurrences", "Ways to climb n steps using 1- or 3-step moves satisfy w0=1,w1=1,w2=2 and wn=wn−1+wn−3. Find w8.", [1, 1, 2], [1, 0, 1], 8, "The recurrence sequence through index 8 is {values}; the final value is {value}."),
    ("modelling_with_recurrences", "A process doubles its count each round: T0=1 and Tn=2Tn−1. Find T6.", [1], [2], 6, "Repeated doubling gives terms {values}; the final value is {value}."),
]


def _timing_case(i, prompt, counts, cycles, period_ns):
    # Solver: aggregate instruction-class counts before applying the clock period.
    total_cycles = sum(count * cycle for count, cycle in zip(counts, cycles, strict=True))
    primary = total_cycles * period_ns
    # Independent reference: expand each instruction duration and sum the schedule.
    durations = [cycle * period_ns for count, cycle in zip(counts, cycles, strict=True)
                 for _ in range(count)]
    checked = sum(durations)
    return _item("multi_cycle_datapath", i, prompt, primary, checked,
                 "class-weighted CPI versus expanded instruction timeline",
                 f"Class cycle total is {total_cycles}; at {period_ns} ns per cycle the expanded schedule totals {primary} ns.",
                 "Compute cycles separately for each instruction class.",
                 "Sum the class cycle contributions, then apply the clock period.")


def _mealy_case(i, prompt, trace, one_edges):
    # Solver: walk the ordered transition trace and emit its transition output.
    outputs = [int(edge in one_edges) for edge in trace]
    primary = sum(outputs)
    # Independent reference: count occurrences of each designated output-one edge.
    from collections import Counter
    counts = Counter(trace)
    checked = sum(counts[edge] for edge in one_edges)
    return _item("moore_mealy", i, prompt, primary, checked,
                 "ordered Mealy trace versus edge-frequency count",
                 f"The ordered transitions emit {outputs}; their output sum is {primary}.",
                 "Mealy output is determined by each transition traversed.",
                 "Mark output-one edges in the trace and count their occurrences.")


def generate(seed=0):
    if seed != 0:
        raise ValueError("quick_band_c16 is deterministic and accepts seed=0 only")
    items = [_recurrence_case(case[0], i, *case[1:])
             for i, case in enumerate(RECURRENCES, 1)]
    timing = [
        ("A multi-cycle CPU uses 4 cycles for load, 3 for store, and 4 for each ALU instruction. A program has 5 loads, 2 stores, and 7 ALU instructions at 2 ns per cycle. Find execution time in ns.", [5, 2, 7], [4, 3, 4], 2),
        ("A multi-cycle processor uses 5 cycles per branch and 4 per other instruction. Of 30 instructions, 6 are branches; clock rate is 250 MHz. Find execution time in ns.", [6, 24], [5, 4], 4),
        ("A processor's load, store, and ALU instructions take 5, 4, and 3 cycles. A workload has 8 loads, 3 stores, and 9 ALU operations at 1.5 ns per cycle. Find execution time in ns.", [8, 3, 9], [5, 4, 3], 1.5),
    ]
    items.extend(_timing_case(i, *case) for i, case in enumerate(timing, 1))
    traces = [
        ("A Mealy machine emits 1 on A→B and C→A only. Trace: A→B, B→C, C→A, A→B, B→C. How many 1s?", [("A", "B"), ("B", "C"), ("C", "A"), ("A", "B"), ("B", "C")], {("A", "B"), ("C", "A")}),
        ("A Mealy machine emits 1 on P→Q and R→P only. Trace: P→Q, Q→R, R→P, P→Q, Q→R. How many 1s?", [("P", "Q"), ("Q", "R"), ("R", "P"), ("P", "Q"), ("Q", "R")], {("P", "Q"), ("R", "P")}),
        ("A Mealy controller emits 1 on X→Y, Y→Z, and Z→X. The trace is X→Y, Y→Z, Z→X, X→Y, Y→X, X→Y, Y→Z. How many 1s?", [("X", "Y"), ("Y", "Z"), ("Z", "X"), ("X", "Y"), ("Y", "X"), ("X", "Y"), ("Y", "Z")], {("X", "Y"), ("Y", "Z"), ("Z", "X")}),
    ]
    items.extend(_mealy_case(i, *case) for i, case in enumerate(traces, 1))
    return items


if __name__ == "__main__":
    print(write_items(FAMILY, generate(seed=0)))
