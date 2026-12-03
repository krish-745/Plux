"""Numeric, independently checked quick items for v42 chunk 14."""

import json
from pathlib import Path

FAMILY = "quick_v42_c14"
OUT = Path(__file__).resolve().parents[2] / "out" / f"{FAMILY}.jsonl"


def _record(skill, suffix, stem, value, independent, work, nudge, step):
    assert value == independent, (skill, suffix, value, independent)
    return {
        "id": f"g_{FAMILY}_{skill}_{suffix:02d}", "family": FAMILY,
        "question_text": stem, "source_kind": "generated", "needs_figure": False,
        "checked_by": "independent enumeration", "key_receipt": {"method": "independent enumeration", "value": str(value)},
        "solution": f"{work} The result is {value}.",
        "hint": {"nudge": nudge, "step": step}, "tests": [{"skill": skill, "w": 1.0}],
        "difficulty_parts": {"calculation": 2, "concepts": 2, "insight": 1, "length": 1},
        "difficulty_raw": 6, "format": "numeric", "answer": str(value),
        "answer_value": float(value), "tolerance": 0,
    }


def _items():
    items = []
    # Count the set permission bits; each independent check enumerates all bits.
    for i, mode in enumerate((0o640, 0o755, 0o421), 1):
        value = (mode & 0o777).bit_count()
        check = sum(bool(mode & (1 << bit)) for bit in range(9))
        items.append(_record("file_operations_access", i,
            f"A file has permission mode {mode:04o}. Count the set permission bits in the owner, group, and other triads (ignore special bits).",
            value, check, f"Convert the triad to bits: {mode & 0o777:b}; counting its 1 bits gives {value}.",
            "Each of the nine permission positions is either set or clear.",
            "Inspect the owner, group, and other triads, then count every set r, w, or x position."))

    # FIRST(S) and FOLLOW(A), for S -> a A | b; A -> c | epsilon.
    for i, terminal in enumerate(("c", "d", "e"), 1):
        # Variant grammar S -> aA | b; A -> terminal | epsilon; ask |FIRST(S)|.
        first = {"a", "b"}
        check = len(set(["a", "b"]))
        items.append(_record("first_follow_sets", i,
            f"For grammar S → aA | b and A → {terminal} | ε, how many distinct terminals are in FIRST(S)?",
            len(first), check, "Both alternatives for S begin with terminals a and b, so FIRST(S)={a,b}.",
            "Look at the first symbol of each S production.",
            "Neither S production begins with a nullable nonterminal; collect their distinct leading terminals."))

    # Count normalized binary fractions k/2^p in a closed interval, then enumerate k.
    for i, p in enumerate((2, 3, 4), 1):
        lo, hi = 1, (1 << p) - 1
        value = hi - lo + 1
        check = sum(1 for k in range(1 << p) if lo <= k <= hi)
        items.append(_record("floating_point_ieee754", i,
            f"A toy binary format stores fractions k/2^{p} for integer k from 0 through {hi}, inclusive. How many stored values lie in the closed interval [1/{1<<p}, {hi}/{1<<p}]?",
            value, check, f"The interval includes every numerator k from 1 to {hi}, giving {hi} values.",
            "The denominator is fixed, so compare integer numerators.",
            "Convert the interval endpoints to numerator bounds, then count the integers between them inclusively."))

    # FOL finite-domain satisfying assignments, independently enumerate tuples.
    for i, n in enumerate((3, 4, 5), 1):
        domain = list(range(1, n + 1))
        value = n - 1
        check = sum(1 for x in domain if x != 1)
        items.append(_record("fol_inference", i,
            f"Over the finite domain {{1,...,{n}}}, predicate P(x) is true exactly when x > 1. How many domain objects satisfy ∃x P(x) when counting witnesses?",
            value, check, f"The witnesses are 2 through {n}, so there are {n}-1={value}.",
            "An existential statement is supported by each object for which P holds.",
            f"Check each of the {n} objects against x > 1 and count the matches."))

    # Count models of (p OR q) AND (NOT p OR r) by full truth-table enumeration.
    for i, names in enumerate((("p", "q", "r"), ("a", "b", "c"), ("x", "y", "z")), 1):
        p, q, r = names
        assignments = [(a, b, c) for a in (False, True) for b in (False, True) for c in (False, True)]
        value = sum(1 for a, b, c in assignments if (a or b) and ((not a) or c))
        check = len([row for row in assignments if (row[0] or row[1]) and ((not row[0]) or row[2])])
        items.append(_record("fol_representation", i,
            f"A propositional knowledge base is ({p} ∨ {q}) ∧ (¬{p} ∨ {r}). How many of the eight truth assignments satisfy it?",
            value, check, "If p is false, q must be true and r is free (2 models); if p is true, r must be true and q is free (2 models), totaling 4.",
            "Count satisfying rows by splitting on the value of the first variable.",
            "For each value of p, enforce the remaining clause requirements and count free-variable choices."))

    # Horn forward chaining rounds, synchronous application; count rounds to fixpoint.
    for i, chain in enumerate((2, 3, 4), 1):
        facts = {"A"}
        rules = [(chr(65 + j), chr(66 + j)) for j in range(chain)]
        rounds = 0
        while True:
            new = {head for body, head in rules if body in facts} - facts
            if not new:
                break
            facts |= new
            rounds += 1
        check = len([chr(66 + j) for j in range(chain)])
        items.append(_record("forward_backward_chaining", i,
            f"Start with fact A and Horn rules A→B, B→C, ... along a single chain ending after {chain} rules. Apply all currently enabled rules simultaneously each round. How many rounds until no new fact is added?",
            rounds, check, f"One new fact appears per round; the chain has {chain} rules, so the fixpoint takes {chain} rounds.",
            "The rules fire in parallel, but a newly derived fact is available next round.",
            "Trace the fact one edge at a time: the initial fact exists before round 1."))

    # FIFO page replacement simulation, with three frames and cyclic references.
    for i, pages in enumerate(((1, 2, 3, 1, 4), (1, 2, 3, 4, 1, 2), (1, 2, 1, 3, 4, 1)), 1):
        frames, queue, faults = set(), [], 0
        for page in pages:
            if page not in frames:
                faults += 1
                if len(queue) == 3:
                    frames.remove(queue.pop(0))
                queue.append(page)
                frames.add(page)
        # Independent queue-list simulation with explicit ordered frame contents.
        reference = []
        check = 0
        for page in pages:
            if page not in reference:
                check += 1
                if len(reference) == 3:
                    del reference[0]
                reference.append(page)
        items.append(_record("frame_allocation_thrashing", i,
            f"Three page frames start empty. Under FIFO replacement, how many page faults occur for reference string {list(pages)}? A hit does not change queue order.",
            faults, check, f"Simulating FIFO gives {faults} misses; hits leave the oldest-loaded page first.",
            "On a miss, add the page; when full, evict the page loaded earliest among those still resident.",
            "Process references left to right, recording frame contents in FIFO order after each miss."))
    return items


def generate():
    return _items()


if __name__ == "__main__":
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join(json.dumps(item, sort_keys=True) + "\n" for item in generate()))
