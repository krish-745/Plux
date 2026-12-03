"""Build objective numeric checks for remaining T192 v48 leaves."""

from bank.common import PARTS, write_items
from bank.families.quick_check import Case, numeric_key

FAMILY = "quick_rest_c02"


def sync_cases():
    fixtures = (
        (4, 4, ("P", "C", "C", "P"), 1),
        (3, 1, ("C", "C", "P", "P", "P"), 0),
        (5, 2, ("P", "C", "C", "C", "P", "P"), 3),
    )
    for capacity, occupied, operations, expected in fixtures:
        after = occupied
        blocked = []
        for operation in operations:
            if operation == "P":
                if after == capacity:
                    blocked.append("producer")
                else:
                    after += 1
            elif after == 0:
                blocked.append("consumer")
            else:
                after -= 1
        free = capacity - after
        yield Case(
            f"A bounded buffer has capacity {capacity} and starts with {occupied} occupied slots. "
            f"Attempt these operations in order: {operations} (`P` produces, `C` consumes). "
            "A producer blocks at full and a consumer blocks at empty; blocked attempts do not change occupancy. "
            "How many empty slots remain?",
            f"After honoring blocks {blocked}, the buffer has {after} occupied slots; capacity minus occupancy is {free}.",
            free, expected, "bounded-buffer empty-slot invariant", "Track occupancy after each successful operation.",
            "Subtract final occupancy from the buffer capacity.",
        )


def client_server_cases():
    fixtures = (
        ((("S", "A"), ("A", "B"), ("S", "C"), ("B", "C"), ("C", "A")), 2),
        ((("A", "B"), ("B", "C"), ("S", "A"), ("S", "C")), 2),
        ((("S", "A"), ("A", "B"), ("B", "C"), ("S", "D"), ("S", "B"), ("C", "D")), 3),
    )
    for transfers, expected in fixtures:
        central_downloads = sum(sender == "S" for sender, _ in transfers)
        yield Case(
            f"In a file-sharing deployment, S is the central server and A, B, C, and D are peer nodes. "
            f"Transfers are listed as (sender, receiver): {transfers}. "
            "How many transfers are sent by the central server?",
            f"Count the transfers whose source is the central server: {central_downloads}.",
            central_downloads, expected, "central-server transfer enumeration",
            "Separate transfers from the central service from transfers sent peer to peer.",
            "Count the entries marked `server`.",
        )


def lalr_cases():
    fixtures = (
        (("I0", "I1", "I0", "I2", "I3", "I2"), 4),
        (("A", "B", "C", "A", "D"), 4),
        (("core-1", "core-2", "core-3", "core-2", "core-4", "core-1", "core-5"), 5),
    )
    for states, expected in fixtures:
        merged_states = len(set(states))
        yield Case(
            f"Canonical LR(1) states have the following LR(0) cores: {states}. "
            "LALR merges states with identical LR(0) cores. How many states remain after merging?",
            f"Group equal cores; the distinct core groups are {sorted(set(states))}, giving {merged_states} states.",
            merged_states, expected, "LR(0)-core equivalence-class count",
            "LALR combines canonical states only when their LR(0) cores match.",
            "Count the distinct LR(0) cores in the list.",
        )


def normal_form_cases():
    fixtures = (
        ("CNF", ("S -> AB", "S -> a", "A -> BC", "B -> b", "C -> aC"), 4),
        ("GNF", ("S -> aAB", "A -> b", "B -> CA", "C -> cA"), 3),
        ("CNF", ("S -> AB", "A -> a", "B -> CD", "C -> c", "D -> d", "A -> bC"), 5),
    )
    for form, productions, expected in fixtures:
        if form == "CNF":
            valid = [p for p in productions if len(p.split(" -> ")[1]) == 1
                     and p.split(" -> ")[1].islower() or
                     len(p.split(" -> ")[1]) == 2 and p.split(" -> ")[1].isupper()]
        else:
            valid = [p for p in productions if p.split(" -> ")[1][:1].islower()
                     and all(symbol.isupper() for symbol in p.split(" -> ")[1][1:])]
        count = len(valid)
        yield Case(
            f"With no epsilon productions, consider these grammar rules: {productions}. "
            f"How many rules are in {form} (CNF: one terminal or two nonterminals; "
            "GNF: one leading terminal followed only by nonterminals)?",
            f"The rules matching the stated {form} shape are {valid}, so the count is {count}.",
            count, expected, f"{form} production-shape classification",
            "Check the right side against the stated normal-form shape.",
            f"Classify each production under the {form} rule, then count qualifying rules.",
        )


def compiler_phase_cases():
    fixtures = (
        (("lexical analysis", "register allocation", "parsing", "instruction selection", "type checking"), 3),
        (("code generation", "semantic analysis", "lexical analysis", "machine-independent optimization"), 2),
        (("parsing", "register allocation", "type checking", "instruction scheduling", "semantic analysis"), 3),
    )
    front_end = {"lexical analysis", "parsing", "type checking", "semantic analysis"}
    for tasks, expected in fixtures:
        count = sum(task in front_end for task in tasks)
        yield Case(
            f"A compiler pipeline performs these named tasks: {tasks}. In this question, lexical analysis, parsing, "
            "semantic analysis, and type checking are front-end tasks; optimization, instruction selection, "
            "register allocation, and code generation are back-end tasks. How many listed tasks are front-end?",
            f"The front-end tasks are {[task for task in tasks if task in front_end]}, giving {count}.",
            count, expected, "compiler front-end phase classification",
            "Front-end work analyzes source meaning and structure before target-code production.",
            "Count lexical analysis, parsing, semantic analysis, and type checking when listed.",
        )


def compiler_interpreter_cases():
    fixtures = (
        (("translates source into a separate executable before running", "executes source instructions directly",
          "requires a runtime to process each source instruction"), 1),
        (("produces a separate executable before execution", "reads and executes source during the run",
          "may interpret source without a separate executable", "must execute every source line only once"), 1),
        (("translation produces a separate executable", "source is processed directly by an interpreter",
          "the executable can run without the source text", "an interpreter may be used to execute source"), 2),
    )
    compiler = ("translates source into a separate executable before running",
                "produces a separate executable before execution", "translation produces a separate executable",
                "the executable can run without the source text")
    for statements, expected in fixtures:
        count = sum(statement in compiler for statement in statements)
        yield Case(
            f"Under the stated course distinction (a compiler translates source to a separate executable; "
            f"an interpreter executes source directly), which statements describe compilation? {statements} "
            "How many do?",
            f"The compilation statements are {[s for s in statements if s in compiler]}, for a count of {count}.",
            count, expected, "compiler-versus-interpreter property classification",
            "Use the distinction between a separate translated executable and direct source execution.",
            "Count only statements describing translation into a separate executable.",
        )


def database_model_cases():
    fixtures = (
        (("tables with typed columns and foreign keys", "nested JSON documents", "key-to-value entries",
          "vertices connected by labeled edges"), 1),
        (("vertices and labeled edges", "rows joined through foreign keys", "a key mapped to one value",
          "nested document records"), 1),
        (("document with nested fields", "graph of people and follows-edges", "relational rows with columns",
          "key-value cache entries", "graph of places and route-edges"), 2),
    )
    graph_markers = ("vertices connected by labeled edges", "vertices and labeled edges",
                     "graph of people and follows-edges", "graph of places and route-edges")
    for examples, expected in fixtures:
        count = sum(example in graph_markers for example in examples)
        yield Case(
            f"These storage examples are presented: {examples}. How many specifically describe a graph data model "
            "with entities represented by vertices and relationships by edges?",
            f"The graph examples are {[example for example in examples if example in graph_markers]}, so there are {count}.",
            count, expected, "database data-model structure classification",
            "A graph model represents entities as vertices and relationships as edges.",
            "Count only examples that explicitly describe vertices or nodes connected by edges.",
        )


def cool_cases():
    fixtures = (
        (4, 9, (None, "A", None), 22),
        (7, 3, ("A", None, "A"), 17),
        (3, 6, ("A", None, None, "A"), 18),
    )
    for base, child, dispatches, expected in fixtures:
        implementations = {"A": base, "B": child}
        values = [implementations[target or "B"] for target in dispatches]
        calls = ["x @ A.value()" if target else "x.value()" for target in dispatches]
        yield Case(
            f"In COOL, class `A` defines `value(): Int {{ {base} }}` and class `B inherits A` "
            f"overrides it with `value(): Int {{ {child} }}`. With `let x: A <- new B in {' + '.join(calls)}`, "
            "what integer does the expression produce?",
            f"Ordinary dispatch uses B, the runtime class of x, and `@A` selects A. "
            f"The calls contribute {values}, which sum to {sum(values)}.",
            sum(values), expected, "independently enumerated COOL method dispatch",
            "Identify the actual class of the object stored in x.",
            "Check each call for an explicit `@A` before choosing its implementation and adding its return value.",
        )


BUILDERS = {
    "classic_sync_problems": sync_cases,
    "client_server_p2p": client_server_cases,
    "clr_lalr": lalr_cases,
    "cnf_gnf": normal_form_cases,
    "compiler_phases": compiler_phase_cases,
    "compiler_vs_interpreter": compiler_interpreter_cases,
    "cool_language": cool_cases,
    "database_models": database_model_cases,
}


def generate():
    items = []
    for skill, build in BUILDERS.items():
        for index, case in enumerate(build(), 1):
            if case.result != case.checked:
                raise ValueError(f"{skill} variant {index}: {case.method} disagrees with pinned reference")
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
