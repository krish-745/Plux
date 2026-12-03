"""Deterministic objective checks for residual T192 leaves."""

from bank.common import PARTS, write_items
from bank.families.quick_check import Case, numeric_key

FAMILY = "quick_rest_c03"

# Pinned expectations are separate from the computations in each builder.
PINNED = {
    "db_architecture": [2, 3, 1],
    "denormalization": [2, 4, 7],
    "dbms_vs_files": [2, 3, 2],
    "denotational_axiomatic_intro": [3, 1, 2],
    "diagonalization_halting": [3, 2, 3],
    "direct_contrapositive_proof": [4, 3, 3],
    "flynn_taxonomy": [1, 2, 2],
    "grammar_transformations": [2, 2, 2],
}


def architecture_cases():
    internal = ("rebuild an index with a different page size", "compress storage pages",
                "move unchanged data files to a new disk", "change the on-disk record layout")
    external = ("rename a column in a public view", "add a field to a logical table",
                "drop a logical relationship")
    examples = (
        ((internal[0], external[0], external[1], internal[1]), (1, 4)),
        ((internal[2], internal[1], external[2], internal[3]), (1, 2, 4)),
        ((external[1], external[0], internal[2], external[2]), (3,)),
    )
    for changes, expected_positions in examples:
        positions = [i for i, change in enumerate(changes, 1) if change in internal]
        yield Case(
            f"A three-schema database is considering these changes: {changes}. Assume no unlisted side effects. "
            "How many alter only internal storage while preserving both the conceptual and external schemas?",
            f"Changes at positions {positions} alter only physical storage; other entries alter the conceptual or external schema.",
            len(positions), len(expected_positions), "physical-versus-logical schema change classification",
            "Physical data independence concerns internal storage changes with the logical schema preserved.",
            "Distinguish stored pages and files from table structure and the public view.",
        )


def dbms_cases():
    cases = (
        ("save a lone user's draft under a new filename", False),
        ("commit both halves of a funds transfer together despite a crash", True),
        ("compress an independent archive for download", False),
        ("reject an order that refers to a nonexistent customer", True),
        ("prevent two concurrent reservations from taking the same numbered seat", True),
        ("reject a duplicate invoice number on insertion", True),
    )
    examples = (
        ((0, 1, 2, 3), (2, 4)),
        ((4, 2, 5, 3, 0), (1, 3, 4)),
        ((5, 0, 4, 2), (1, 3)),
    )
    for selected, expected_positions in examples:
        tasks = tuple(cases[i][0] for i in selected)
        positions = [i for i, task in enumerate(selected, 1) if cases[task][1]]
        yield Case(
            f"A team compares a DBMS with independent files that have no application-level transaction or constraint code. "
            f"How many of these requirements call for transaction isolation, all-or-nothing writes, or enforced database constraints? {tasks}",
            f"Requirements at positions {positions} call for a transaction or enforced constraint.",
            len(positions), len(expected_positions), "classify database transaction and constraint requirements",
            "Identify operations that must preserve a rule across records or competing writes.",
            "Count requirements for all-or-nothing changes, concurrency safeguards or referential and uniqueness checks.",
        )


def denotational_axiomatic_cases():
    examples = (
        (("x:=x+2", 2, 4, 8, (3, 4, 5, 6)), 3),
        (("y:=2*y", 2, 4, 8, (1, 2, 3, 4)), 1),
        (("z:=z-3", 3, 1, 4, (2, 3, 4, 5, 6, 7)), 2),
    )
    for (assignment, amount, low, high, candidates), _ in examples:
        # Apply Hoare's assignment axiom: the precondition is the postcondition
        # with the assigned expression substituted for the target variable.
        qualifies = lambda value: low < (value + amount if "+" in assignment else value - amount if "-" in assignment else amount * value) < high
        valid = [value for value in candidates if qualifies(value)]
        count = len(valid)
        # Independent reference uses explicit expression evaluation by operator.
        reference = 0
        for value in candidates:
            result = value + amount if "+" in assignment else value - amount if "-" in assignment else amount * value
            if low < result < high:
                reference += 1
        yield Case(
            f"By the assignment axiom, {assignment} must establish postcondition {low} < assigned value < {high}. Which candidate initial values {candidates} satisfy the substituted precondition? Give the count.",
            f"Substitution gives the stated postcondition evaluated after the assignment; qualifying initial values are {valid}, so the count is {count}.",
            count, reference, "assignment-axiom substitution and integer evaluation",
            "Substitute the assigned expression for the variable in the postcondition.",
            "Evaluate the resulting strict inequalities for each candidate initial value.",
        )


def halting_cases():
    examples = (
        (("A->B", "B->H", "C->C", "D->E", "E->H"), ("A", "C", "D", "B"), 3),
        (("q0->q1", "q1->q2", "q2->H", "r0->r1", "r1->r0"), ("q0", "r0", "q2"), 2),
        (("s->H", "t->u", "u->v", "v->H", "w->w"), ("s", "t", "w", "u"), 3),
    )
    for transitions, starts, _ in examples:
        edges = dict(edge.split("->") for edge in transitions)
        def halts(start):
            seen = set()
            state = start
            while state in edges and state not in seen:
                seen.add(state)
                state = edges[state]
            return state == "H"
        count = sum(halts(start) for start in starts)
        # Independent reference follows paths as lists and checks for H.
        paths = []
        for start in starts:
            path, state = [start], start
            while state in edges and edges[state] not in path:
                state = edges[state]
                path.append(state)
            paths.append(path)
        checked = sum("H" in path for path in paths)
        yield Case(
            f"In abstract computation theory, the deterministic transition rules are {transitions}. From listed start states {starts}, how many computations reach halt state H?",
            f"The start states whose finite transition path reaches H are {[s for s, path in zip(starts, paths) if 'H' in path]}; count them.",
            count, checked, "finite abstract-state transition simulation",
            "Follow each deterministic transition from its start state; a repeated state loops.",
            "Mark a start state only when its path reaches H.",
        )


def contrapositive_cases():
    examples = (
        ((2, 1), (2, 3), (3, 4), (5, 10), (5, 7)), 
        ((3, 2), (3, 6), (5, 3), (5, 10), (7, 8)),
        ((2, 5), (3, 9), (3, 4), (5, 6), (7, 14)),
    )
    for pairs in examples:
        valid = [(p, n) for p, n in pairs if n % p != 0 and (n * n) % p != 0]
        count = len(valid)
        # Reference checks the displayed contrapositive's two clauses separately.
        checked = sum((n % p) not in (0,) and (n * n // p) * p != n * n for p, n in pairs)
        yield Case(
            f"For prime p and integer n, the contrapositive of 'if p divides n², then p divides n' is 'if p does not divide n, then p does not divide n²'. For the cases (p,n) {pairs}, how many satisfy both clauses of this contrapositive?",
            f"The qualifying cases are {valid}; both divisibility checks hold in {count} cases.",
            count, checked, "contrapositive divisibility certificate checking",
            "Check the antecedent and consequent of the contrapositive for each pair.",
            "A pair qualifies only when neither n nor n² is divisible by p.",
        )


def flynn_cases():
    examples = (
        ((("same", "many"), ("different", "many"), ("same", "one"), ("different", "many")), 2),
        ((("different", "many"), ("same", "many"), ("same", "many"), ("different", "one")), 2),
        ((("same", "many"), ("same", "many"), ("different", "many"), ("same", "one")), 2),
    )
    for systems, _ in examples:
        simd = [i for i, (instructions, data) in enumerate(systems, 1) if instructions == "same" and data == "many"]
        count = len(simd)
        checked = sum(1 for instructions, data in systems if data == "many" and instructions != "different")
        yield Case(
            f"Classify these processor cases by instruction and data streams, where same/different denotes the instruction streams and one/many the data streams: {systems}. How many are SIMD (one instruction stream applied across multiple data streams)?",
            f"SIMD cases are positions {simd}; there are {count}.",
            count, checked, "Flynn instruction/data stream classification",
            "SIMD requires the same instruction stream and multiple data streams.",
            "Count entries labeled (same, many).",
        )


def grammar_cases():
    examples = (
        ((("S", ("S", "+", "T")), ("S", ("T",)), ("T", ("id",)), ("U", ("U", "a"))), 2),
        ((("A", ("b",)), ("B", ("B", "c")), ("B", ("d",)), ("C", ("C", "x"))), 2),
        ((("E", ("E", "+", "E")), ("E", ("id",)), ("F", ("g",)), ("G", ("G", "z"))), 3),
    )
    for productions, _ in examples:
        direct = [lhs for lhs, rhs in productions if rhs and rhs[0] == lhs]
        count = len(set(direct))
        # Independent reference records left-recursive nonterminals in a set.
        recursive = set()
        for lhs, rhs in productions:
            if rhs and lhs == rhs[0]:
                recursive.add(lhs)
        checked = len(recursive)
        yield Case(
            f"A grammar has productions encoded as (left-hand nonterminal, right-hand symbols): {productions}. How many distinct nonterminals have direct left recursion?",
            f"The direct left-recursive nonterminals are {sorted(set(direct))}; the count is {count}.",
            count, checked, "direct left-recursion production scan",
            "A production has direct left recursion when its right-hand side begins with its own left-hand nonterminal.",
            "Scan each production for the same nonterminal at both positions.",
        )



def denormalization_cases():
    examples = (3, 5, 8)
    for order_count in examples:
        normalized_writes = 1
        denormalized_writes = order_count
        extra = denormalized_writes - normalized_writes
        # Independent reference counts copied order rows beyond the single base row.
        reference = len(range(1, order_count))
        yield Case(
            f"Under this explicit workload model, one normalized customer row stores the name once, while a denormalized layout stores one copy on each of {order_count} matching order rows. A name update writes every copy. How many additional row writes does the denormalized update require?",
            f"The normalized update writes {normalized_writes} row; the denormalized update writes {denormalized_writes}. The difference is {extra}.",
            extra, reference, "normalized-versus-denormalized name-update write count",
            "Count one write for the normalized customer row and one for each matching order copy.",
            "Subtract the single normalized write from the number of denormalized copies.",
        )


BUILDERS = {
    "db_architecture": architecture_cases,
    "dbms_vs_files": dbms_cases,
    "denotational_axiomatic_intro": denotational_axiomatic_cases,
    "diagonalization_halting": halting_cases,
    "direct_contrapositive_proof": contrapositive_cases,
    "flynn_taxonomy": flynn_cases,
    "grammar_transformations": grammar_cases,
    "denormalization": denormalization_cases,
}


def generate():
    items = []
    for skill, builder in BUILDERS.items():
        for index, case in enumerate(builder(), 1):
            if case.result != case.checked or case.result != PINNED[skill][index - 1]:
                raise ValueError(f"{skill} variant {index}: result={case.result}, reference={case.checked}, pinned={PINNED[skill][index - 1]}")
            answer = numeric_key(case.result)
            parts = dict(zip(PARTS, (2, 1, 1, 2), strict=True))
            items.append({
                "id": f"g_{FAMILY}_{skill}_{index:02d}", "family": FAMILY,
                "question_text": case.prompt, "source_kind": "generated", "needs_figure": False,
                "format": "numeric", "answer": answer, "answer_value": float(answer), "tolerance": 0,
                "checked_by": case.method, "key_receipt": {"method": case.method, "value": numeric_key(case.checked)},
                "solution": f"{case.work} The result is {answer}.",
                "hint": {"nudge": case.nudge, "step": case.step},
                "tests": [{"skill": skill, "w": 1.0}], "difficulty_parts": parts,
                "difficulty_raw": sum(parts.values()),
            })
    return items


if __name__ == "__main__":
    print(write_items(FAMILY, generate()))
