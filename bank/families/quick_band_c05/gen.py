"""Exact numeric checks for computational theory and logic targets."""

from bank.common import PARTS, write_items

FAMILY = "quick_band_c05"


def _item(skill, number, prompt, answer, checked, work, nudge, step):
    if answer != checked:
        raise ValueError(f"{skill} variant {number}: worked result disagrees with independent check")
    parts = dict(zip(PARTS, (3, 3, 3, 3), strict=True))
    return {
        "id": f"g_{FAMILY}_{skill}_{number:02d}",
        "family": FAMILY,
        "format": "numeric",
        "question_text": prompt,
        "answer": str(answer),
        "answer_value": float(answer),
        "tolerance": 0,
        "solution": f"{work} The exact result is {answer}.",
        "checked_by": "independent finite-case recount",
        "key_receipt": {"method": "independent finite-case recount", "value": str(checked)},
        "tests": [{"skill": skill, "w": 1.0}],
        "hint": {"nudge": nudge, "step": step},
        "difficulty_parts": parts,
        "difficulty_raw": 12,
    }


def cfl_closure_properties():
    cases = (
        ("union", "concatenation", "intersection", "Kleene star", "complement"),
        ("homomorphism", "inverse homomorphism", "difference", "intersection with a regular language", "union"),
        ("concatenation", "intersection", "Kleene star", "intersection with a regular language", "complement"),
    )
    preserved = {"union", "concatenation", "Kleene star", "homomorphism", "inverse homomorphism",
                 "intersection with a regular language"}
    prompts = (
        "For context-free languages, count the listed operations guaranteed to preserve context-freeness: {}.",
        "Assume all operands are arbitrary CFLs unless an operation explicitly names a regular operand. "
        "How many listed operations are guaranteed to yield a CFL: {}.",
        "Count the listed operations under which the result is guaranteed to remain context-free: {}.",
    )
    nonclosure = {"intersection", "difference", "complement"}
    for i, case in enumerate(cases, 1):
        answer = sum(op in preserved for op in case)
        checked = len(case) - len(set(case) & nonclosure)
        chosen = ", ".join(op for op in case if op in preserved)
        yield _item("cfl_closure_properties", i, prompts[i - 1].format(", ".join(case)), answer, checked,
                    f"The closure guarantees in this list apply to {chosen}. "
                    "Intersection of two arbitrary CFLs, set difference and complement have counterexamples.",
                    "Recall which closure results hold for CFLs and which hold only with a regular operand.",
                    "Evaluate each operation separately, then count the guaranteed-preserving ones.")


def chomsky_hierarchy():
    cases = (
        (("A", "aB"), ("B", "b"), ("C", "a"), ("D", "aEF"), ("E", "ε")),
        (("S", "aS"), ("S", "b"), ("A", "aBC"), ("B", "b"), ("C", "c")),
        (("X", "aY"), ("Y", "b"), ("Z", "ab"), ("U", "aVW"), ("V", "c")),
    )
    # Right-linear productions have one terminal followed by at most one nonterminal,
    # or a single terminal/epsilon.  The fixtures use uppercase nonterminals.
    import re
    pattern = re.compile(r"^(?:ε|[a-z]|[a-z][A-Z])$")
    for i, rules in enumerate(cases, 1):
        answer = sum(bool(pattern.fullmatch(rhs)) for _, rhs in rules)
        checked = sum(1 for _, rhs in rules if len(rhs) == 1 and rhs in "abcdefghijklmnopqrstuvwxyzε"
                      or len(rhs) == 2 and rhs[0] in "abcdefghijklmnopqrstuvwxyz" and rhs[1].isupper())
        yield _item("chomsky_hierarchy", i,
                    f"A grammar is right-linear when each production's right side is one terminal, epsilon, or one terminal followed by one nonterminal. How many of these productions are right-linear? {rules}",
                    answer, checked,
                    "Test each right side against the right-linear form; a rule with two nonterminals is outside Type 3.",
                    "Inspect the right-hand side shape of each production.",
                    "Count only terminal, epsilon, or terminal-then-one-nonterminal forms.")


def classic_sync_problems():
    traces = (
        (("P", 2), ("C", 0), ("P", 1), ("P", 1), ("C", 0), ("P", 1), ("P", 1)),
        (("R+", 0), ("R+", 0), ("R-", 0), ("R-", 0), ("W+", 0), ("W-", 0), ("W+", 0)),
        (("take", 0), ("take", 1), ("put", 0), ("take", 1), ("put", 1), ("take", 1)),
    )
    prompts = (
        "A bounded buffer has capacity 3 and starts with 2 items. P adds one item when space exists; C removes one when nonempty. In this trace, how many P operations succeed? {}",
        "Readers may overlap; a writer starts only with no active readers or writer. A request blocked by an active writer is not counted as a start. Count successful W+ starts in this trace: {}",
        "Dining philosophers use two forks each. The trace records take/put for philosopher 0 or 1; a take succeeds only when that philosopher's two forks are free. Count successful takes: {}",
    )
    # The first two are explicit occupancy/reader-writer state replays.  The third
    # uses a four-fork ring; each philosopher i holds forks i and (i+1) mod 4.
    for i, trace in enumerate(traces, 1):
        if i == 1:
            state = 2
            answer = 0
            for op, _ in trace:
                if op == "P" and state < 3:
                    state += 1
                    answer += 1
                elif op == "C" and state:
                    state -= 1
            state = 2
            checked = 0
            for op, _ in trace:
                before = state
                state = min(3, state + 1) if op == "P" else max(0, state - 1)
                checked += int(op == "P" and before < 3)
        elif i == 2:
            readers = 0
            writer = False
            answer = 0
            for op, _ in trace:
                if op == "R+" and not writer:
                    readers += 1
                elif op == "R-" and readers:
                    readers -= 1
                elif op == "W+" and not writer and not readers:
                    writer = True
                    answer += 1
                elif op == "W-" and writer:
                    writer = False
            # Recount starts by applying the same exclusion rule to each prefix.
            active_readers = 0
            active_writer = False
            checked = 0
            for op, _ in trace:
                allowed = (op == "W+" and not active_writer and active_readers == 0)
                checked += int(allowed)
                if op == "R+" and not active_writer:
                    active_readers += 1
                elif op == "R-" and active_readers:
                    active_readers -= 1
                elif allowed:
                    active_writer = True
                elif op == "W-" and active_writer:
                    active_writer = False
        else:
            held = set()
            answer = 0
            for op, philosopher in trace:
                forks = {philosopher, (philosopher + 1) % 4}
                if op == "take" and not forks & held:
                    held |= forks
                    answer += 1
                elif op == "put":
                    held -= forks
            occupied = 0
            checked = 0
            for op, philosopher in trace:
                mask = (1 << philosopher) | (1 << ((philosopher + 1) % 4))
                if op == "take" and occupied & mask == 0:
                    occupied |= mask
                    checked += 1
                elif op == "put":
                    occupied &= ~mask
        yield _item("classic_sync_problems", i, prompts[i - 1].format(trace), answer, checked,
                    "Replay the semaphore/resource state from left to right; count only operations that satisfy the guard at that prefix.",
                    "Track the shared state after each operation in sequence.",
                    "Apply capacity, exclusion, or fork-availability before counting an operation.")


def clr_lalr():
    cases = (
        ((('A→c', 'd'), ('B→c', 'e')), (('A→c', 'e'), ('B→c', 'd'))),
        ((('X→t', 'p'), ('Y→t', 'q')), (('X→t', 'q'), ('Y→t', 'r'))),
        ((('M→u', 'r'), ('N→u', 's')), (('M→u', 's'), ('N→u', 'r')),
         (('P→v', 'z'),)),
    )
    for i, states in enumerate(cases, 1):
        # State cores are the sets of completed productions. Only states with
        # identical LR(0) cores merge; union their per-production lookaheads.
        merged_by_core = {}
        for state in states:
            core = frozenset(production for production, _ in state)
            merged = merged_by_core.setdefault(core, {})
            for production, lookahead in state:
                merged.setdefault(production, set()).add(lookahead)
        answer = sum(len(merged[left] & merged[right])
                     for core, merged in merged_by_core.items()
                     for idx, left in enumerate(sorted(core)) for right in sorted(core)[idx + 1:])
        actions = {}
        for state in states:
            core = frozenset(production for production, _ in state)
            for production, lookahead in state:
                actions.setdefault((core, lookahead), set()).add(production)
        checked = sum(len(productions) >= 2 for productions in actions.values())
        yield _item("clr_lalr", i,
                    f"The listed CLR(1) states have the same LR(0) core unless a state has a different production set. Merge identical cores by unioning lookaheads. Count reduce/reduce action cells: {states}",
                    answer, checked,
                    "Group completed items by core, then union each production's lookaheads. "
                    "A terminal shared by multiple productions in one merged state creates a conflict.",
                    "Only identical completed-production cores merge; compare their lookahead terminals.",
                    "Each shared terminal for distinct completed productions creates one reduce/reduce cell.")


def cnf_gnf():
    cases = (("CNF", 5), ("CNF", 7), ("GNF", 6))
    for i, (form, n) in enumerate(cases, 1):
        if form == "CNF":
            # S→SS | a yields full binary parse trees with n terminal leaves.
            answer = n - 1
            checked = (2 * n - 1 - n)
            prompt = f"In CNF grammar S→SS | a, a parse tree for a^{n} has {n} terminal leaves. How many internal binary-branching nodes must it have?"
            work = "Every binary tree with n leaves has n−1 internal nodes; equivalently, count edges as both 2I and I+n−1, then solve for I."
        else:
            # S→aS | b has one GNF production per emitted terminal.
            answer = n
            checked = len("a" * (n - 1) + "b")
            prompt = f"In GNF grammar S→aS | b, deriving the string a^{n-1}b uses one production for each terminal emitted. How many production applications are used?"
            work = f"There are {n-1} uses of S→aS followed by one S→b, totalling {n}."
        yield _item("cnf_gnf", i, prompt, answer, checked, work,
                    "Use the normal-form restriction on the shape of each derivation step.",
                    "Count leaves versus binary internal nodes for CNF, or emitted terminals for GNF.")


def combinational_analysis_procedure():
    rows = (
        ((0, 0, 0), (0, 1, 1), (1, 0, 1), (1, 1, 0)),
        ((0, 0, 0), (0, 1, 0), (1, 0, 0), (1, 1, 1)),
        ((0, 0, 1), (0, 1, 1), (1, 0, 0), (1, 1, 1)),
    )
    for i, table in enumerate(rows, 1):
        answer = sum(output for *_, output in table)
        checked = len([row for row in table if row[-1] == 1])
        yield _item("combinational_analysis_procedure", i,
                    f"A combinational circuit has this complete truth table (input bits followed by output F). How many input combinations produce F=1? {table}",
                    answer, checked,
                    "Read the output column for all input combinations and add its 1 entries.",
                    "Use the truth table's output column only.",
                    "Count rows whose final bit is 1; each such row is a minterm of F.")


def generate(seed=0):
    """Build deterministic rows; seed is accepted for the release-builder contract."""
    del seed
    builders = (cfl_closure_properties, chomsky_hierarchy, classic_sync_problems,
                clr_lalr, cnf_gnf, combinational_analysis_procedure)
    return [item for builder in builders for item in builder()]


if __name__ == "__main__":
    print(write_items(FAMILY, generate()))
