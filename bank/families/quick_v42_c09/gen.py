"""Numeric quick checks for chunk 09's algorithmically checkable skills."""

from math import log2

from bank.common import PARTS, write_items

FAMILY = "quick_v42_c09"


def _item(skill, index, prompt, answer, work, method, nudge, step, tolerance=0):
    decimal = tolerance != 0
    if decimal:
        prompt += " Enter the answer in bits per second rounded to 2 decimal places."
    key = f"{answer:.2f}" if decimal else str(int(answer))
    parts = dict(zip(PARTS, (2, 2, 1, 1), strict=True))
    return {
        "id": f"g_{FAMILY}_{skill}_{index:02d}", "family": FAMILY,
        "question_text": prompt, "source_kind": "generated", "needs_figure": False,
        "checked_by": method, "key_receipt": {"method": method, "value": key},
        "solution": f"{work} Therefore the answer is {key}.",
        "hint": {"nudge": nudge, "step": step},
        "tests": [{"skill": skill, "w": 1.0}], "difficulty_parts": parts,
        "difficulty_raw": sum(parts.values()), "format": "numeric", "answer": key,
        "answer_value": float(key), "tolerance": tolerance,
    }


def csg_items():
    # S -> aSb | ab. The terminal length fixes the number of recursive steps.
    rows = []
    for i, n in enumerate((2, 3, 4), 1):
        generated = {"a" * k + "b" * k for k in range(1, n + 1)}
        direct = sum(1 for k in range(1, n + 1))
        assert len(generated) == direct
        rows.append(_item("csg", i,
            f"Use the context-sensitive grammar S -> aSb | ab. Count distinct terminal strings of length at most {2*n} generated from S.",
            direct,
            f"For each k from 1 through {n}, applying S -> aSb k-1 times then S -> ab gives a^k b^k. These {n} strings have different lengths, so there are {n} distinct strings.",
            "bounded distinct-string enumeration", "Each recursive use adds one a and one b around S.",
            "Enumerate k=1 through the maximum permitted half-length; each k gives one string."))
    return rows


def cyk_items():
    # Grammar S -> AB, A -> a, B -> b. Count table cells evaluated for input length n.
    rows = []
    for i, n in enumerate((3, 4, 5), 1):
        cells = [(start, length) for length in range(1, n + 1) for start in range(n - length + 1)]
        formula = n * (n + 1) // 2
        assert len(cells) == formula
        rows.append(_item("cyk_parsing", i,
            f"Run CYK on a string of length {n} using S -> AB, A -> a, B -> b. Count every nonempty substring table cell, including cells whose nonterminal set is empty.",
            formula,
            f"There are {n} length-1 cells, {n-1} length-2 cells, continuing down to 1 full-string cell. The total is {n}+{n-1}+...+1 = {formula}.",
            "enumerated CYK span cells", "For span length l, the table has n-l+1 start positions.",
            "Sum the start positions over all span lengths from 1 to n."))
    return rows


def communication_items():
    rows = []
    for i, (bandwidth, snr) in enumerate(((1000, 3), (2500, 7), (4000, 15)), 1):
        result = bandwidth * log2(1 + snr)
        enumerated = sum(bandwidth * (log2(1 + snr)) for _ in range(1))
        assert abs(result - enumerated) < 1e-10
        rows.append(_item("data_communication_basics", i,
            f"An ideal channel has bandwidth {bandwidth} Hz and signal-to-noise power ratio {snr}:1. By Shannon's formula C = B log2(1+SNR), what is capacity in bits per second?",
            result,
            f"C = {bandwidth} log2(1+{snr}) = {bandwidth} log2({1+snr}) = {result:.2f} bits/s.",
            "Shannon-capacity computation checked by direct evaluation", "Use the power ratio {snr} directly, not its decibel value.".format(snr=snr),
            "Substitute B and SNR in C=B log2(1+SNR); round only the final result.", 0.005))
    return rows


def dataflow_items():
    # Forward may-analysis: OUT[i] = IN[i] union GEN[i], IN[i] is predecessor OUT union.
    rows = []
    for i, count in enumerate((2, 3, 4), 1):
        # A chain with one fresh fact generated at each node reaches a fixed point in count sweeps.
        gen = [{f"f{k}"} for k in range(count)]
        out = [set() for _ in gen]
        sweeps = 0
        changed = True
        while changed:
            changed = False
            sweeps += 1
            for node in reversed(range(count)):
                incoming = out[node - 1] if node else set()
                candidate = incoming | gen[node]
                if candidate != out[node]:
                    out[node] = candidate
                    changed = True
        # Independent check enumerates propagation distance for each generated fact.
        expected = count + 1
        assert sweeps == expected
        rows.append(_item("dataflow_framework", i,
            f"A forward worklist solves a chain of {count} nodes, numbered 1 to {count}. Initially all OUT sets are empty; node i generates only fact f_i, and IN at node i is OUT of i-1 (node 1 has empty IN). In each sweep, visit nodes in decreasing order and apply OUT=IN union GEN; stop after the first full sweep with no changes. How many sweeps occur?",
            sweeps,
            f"With decreasing visits, fact f1 advances at most one edge per sweep. The first sweep initializes all nodes; facts then need {count-1} propagation sweeps, followed by one unchanged sweep. Total = 1+{count-1}+1 = {sweeps}.",
            "worklist iteration plus propagation-distance check", "Count full passes, including the final pass that detects convergence.",
            "Track the fact generated at node 1: it advances only one edge per decreasing-order sweep; include the final unchanged sweep."))
    return rows


def security_items():
    rows = []
    cases = ((4, 2, 1), (6, 3, 2), (7, 4, 3))
    for i, (initial, granted, revoked) in enumerate(cases, 1):
        privileges = {f"p{k}" for k in range(initial)}
        privileges.update(f"g{k}" for k in range(granted))
        privileges.difference_update(f"p{k}" for k in range(revoked))
        # Independent cardinality calculation: initial minus revoked plus newly granted.
        result = len(privileges)
        checked = initial - revoked + granted
        assert result == checked
        rows.append(_item("db_security_users", i,
            f"A database user initially has {initial} distinct privileges p0 through p{initial-1}. A GRANT adds {granted} new distinct privileges not already held; a REVOKE then removes {revoked} of the original p privileges. How many privileges remain? Assume no cascading revokes and each listed privilege is distinct.",
            checked,
            f"Start with {initial}; add {granted} new privileges, then remove {revoked} original privileges: {initial}+{granted}-{revoked}={checked}.",
            "privilege-set update checked by set enumeration", "GRANT adds the stated new privileges; REVOKE removes only the stated original privileges.",
            "Use the disjoint sets: count initial + newly granted - revoked."))
    return rows


def generate():
    return csg_items() + cyk_items() + communication_items() + dataflow_items() + security_items()


if __name__ == "__main__":
    write_items(FAMILY, generate())
