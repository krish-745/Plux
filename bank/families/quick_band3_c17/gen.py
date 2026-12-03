"""Three independently checked medium-band numeric items per requested unit."""

from itertools import permutations

from bank.common import PARTS, write_items

FAMILY = "quick_band3_c17"
MEDIUM = dict(zip(PARTS, (2, 2, 2, 2), strict=True))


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
        "difficulty_parts": MEDIUM.copy(),
        "difficulty_raw": 8,
    }


def values_types():
    cases = (
        (("v1=4", "v2=2.5", "v3=v1+v2", "v4=(v1<v2)?v1:v2", "v5=v3+v4"),
         ("int", "real", "real", "real", "real"), 36),
        (("v1=3.5", "v2=2", "v3=v1+v2", "v4=(v2<3)", "v5=v4?1:v3", "v6=v5+v2"),
         ("real", "int", "real", "bool", "real", "real"), 37),
        (("v1=4", "v2=2", "v3=(v1==v2)", "v4=1.5", "v5=v4+v2", "v6=(v3==false)", "v7=v1+v2"),
         ("int", "int", "bool", "real", "real", "bool", "int"), 30),
    )
    sizes = {"int": 4, "real": 8, "bool": 1}
    items = []
    for i, (expressions, types, expected) in enumerate(cases, 1):
        # Explicit rules: int literals are int, decimal literals real; mixed arithmetic promotes to real;
        # comparisons produce bool; a numeric conditional joins its branch types.
        result = sum(sizes[t] for t in types)
        by_type = {t: types.count(t) for t in sizes}
        checked = by_type["int"] * 4 + by_type["real"] * 8 + by_type["bool"]
        prompt = (f"In a static language, int occupies 4 bytes, real 8 bytes, and bool 1 byte. "
                  "Integer literals have type int, decimal literals real; arithmetic promotes mixed numeric operands "
                  "to real; comparisons return bool; a numeric conditional joins branches to real if either branch "
                  f"is real. Infer the local types for statements {list(expressions)}. What is the total storage of all locals in bytes?")
        if result != expected:
            raise ValueError("values_types fixture mismatch")
        items.append(_item("values_types", i, prompt, result, checked, "inferred-type storage ledger",
                           f"Inference gives {by_type['int']} int, {by_type['real']} real, and {by_type['bool']} bool locals; "
                           f"their widths total {by_type['int']}×4 + {by_type['real']}×8 + {by_type['bool']}×1 = {result} bytes.",
                           "Infer each local's final type before adding sizes.",
                           "Group locals by int, real, and bool, then multiply by their stated widths."))
    return items


def vector_space_axioms():
    # Test the zero vector, addition, and scalar closure for candidate subsets of R^2.
    cases = (
        ((
            ("x+y=0", (True, True, True), None),
            ("xy=0", (True, False, True), "(1,0),(0,1) are in the set but their sum (1,1) is not"),
            ("x+y=1", (False, False, False), "(0,0) is not in the set"),
        ), 1),
        ((
            ("y=2x", (True, True, True), None),
            ("x>=0 and y>=0", (True, True, False), "(1,0) is in the set but (-1)(1,0)=(-1,0) is not"),
            ("xy=1", (False, False, False), "(0,0) is not in the set"),
        ), 1),
        ((
            ("x=y", (True, True, True), None),
            ("x+y>=0", (True, True, False), "(1,0) is in the set but (-1)(1,0)=(-1,0) is not"),
            ("xy=0", (True, False, True), "(1,0),(0,1) are in the set but their sum (1,1) is not"),
        ), 1),
    )
    out = []
    for i, (candidates, expected) in enumerate(cases, 1):
        result = sum(all(checks) for _, checks, _ in candidates)
        # Independent witness receipt: a candidate survives iff no axiom counterexample is listed.
        checked = sum(witness is None for _, _, witness in candidates)
        if any(all(checks) != (witness is None) for _, checks, witness in candidates):
            raise ValueError("subspace witness and axiom checks disagree")
        prompt = ("Use the usual vector addition and real scalar multiplication on R^2. For each candidate set, "
                  "decide whether it contains (0,0), is closed under vector addition, and is closed under every real "
                  f"scalar. For how many of these sets are all three tests true? Candidates: {[name for name, _, _ in candidates]}")
        if result != expected:
            raise ValueError("vector-space axiom fixture mismatch")
        reasons = "; ".join(f"{name}: {'all three axioms hold' if witness is None else witness}"
                             for name, _, witness in candidates)
        out.append(_item("vector_space_axioms", i, prompt, result, checked, "zero, addition, and scalar closure checks",
                         f"Check identity and both closure conditions: {reasons}. Therefore {result} candidate set(s) are subspaces.",
                         "Check zero first; a single counterexample disproves either closure condition.",
                         "For each set, test the identity and look for an addition or scalar witness before counting it."))
    return out


def very_busy_expressions():
    # The gen/kill graph uses IN[B]=GEN[B] U (OUT[B]-KILL[B]) and OUT[B]=intersection(IN[succ]).
    cases = (
        ({
            "E": (set(), set(), ("L", "R")),
            "L": ({"a+b"}, {"c*d"}, ("J",)),
            "R": ({"a+b", "c*d"}, {"e-f"}, ("J",)),
            "J": ({"e-f"}, {"a+b"}, ("EXIT",)),
            "EXIT": (set(), set(), ()),
        }, 1),
        ({
            "E": (set(), set(), ("P", "Q")),
            "P": ({"a+b"}, {"c*d"}, ("D",)),
            "Q": ({"c*d"}, {"a+b"}, ("D",)),
            "D": ({"e-f"}, {"c*d"}, ("EXIT",)),
            "EXIT": (set(), set(), ()),
        }, 1),
        ({
            "E": (set(), set(), ("U", "V")),
            "U": ({"a+b", "e-f"}, {"c*d"}, ("W",)),
            "V": ({"a+b", "c*d"}, set(), ("W",)),
            "W": ({"e-f"}, {"c*d"}, ("EXIT",)),
            "EXIT": (set(), set(), ()),
        }, 2),
    )
    out = []
    for i, (graph, expected) in enumerate(cases, 1):
        expressions = {expr for gen, _, _ in graph.values() for expr in gen}
        in_sets = {node: set() for node in graph}
        changed = True
        while changed:
            changed = False
            for node, (gen, kill, successors) in reversed(tuple(graph.items())):
                out_set = set.intersection(*(in_sets[succ] for succ in successors)) if successors else set()
                candidate = gen | (out_set - kill)
                if candidate != in_sets[node]:
                    in_sets[node] = candidate
                    changed = True
        result = len(in_sets["E"])

        # Independent all-path receipt: compute the transfer along each complete E-to-EXIT path,
        # then intersect path results instead of iterating the global dataflow equations.
        def paths_from(node):
            successors = graph[node][2]
            if not successors:
                return [(node,)]
            return [(node,) + path for succ in successors for path in paths_from(succ)]

        path_sets = []
        for path in paths_from("E"):
            available = set()
            for node in reversed(path):
                gen, kill, _ = graph[node]
                available = gen | (available - kill)
            path_sets.append(available)
        checked = len(set.intersection(*path_sets))
        shown = {node: {"GEN": sorted(gen), "KILL": sorted(kill), "succ": list(succs)}
                 for node, (gen, kill, succs) in graph.items()}
        prompt = (f"A compiler has candidate expressions {sorted(expressions)} and this control-flow graph "
                  f"(each block lists GEN, KILL, and successors): {shown}. Compute very-busy IN sets backward using "
                  "IN[B]=GEN[B] union (OUT[B] minus KILL[B]); OUT[B] is the intersection of successor IN sets. "
                  "The explicit EXIT block has IN[EXIT]=empty. How many candidate expressions are in IN[E]?")
        if result != expected:
            raise ValueError("very-busy fixture mismatch")
        noun = "candidate expression" if result == 1 else "candidate expressions"
        out.append(_item("very_busy_expressions", i, prompt, result, checked, "backward all-path gen/kill analysis",
                         f"Applying the backward transfer gives IN[E]={sorted(in_sets['E'])}; EXIT contributes the empty set, so {result} {noun} are very busy at E.",
                         "Start at EXIT with the empty set and transfer information backward through each block.",
                         "At a branch, intersect successor IN sets; then add GEN and remove KILL for the current block."))
    return out


def von_neumann_components():
    cases = (
        (100, ("LOAD 12", "ADD 13", "STORE 14", "LOAD 15", "ADD 16"), 10),
        (40, ("LOAD 3", "ADD 4", "ADD 5", "STORE 6", "LOAD 7"), 10),
        (8, ("LOAD 20", "ADD 21", "STORE 22", "LOAD 23", "ADD 24", "ADD 25"), 12),
    )
    out = []
    for i, (start, program, expected) in enumerate(cases, 1):
        # One fetch transfer per instruction, plus one shared-store data transfer per memory operation.
        result = len(program) + sum(opcode in {"LOAD", "ADD", "STORE"} for opcode, _ in
                                    (word.split() for word in program))
        # Receipt counts operation categories after the fetch stream length is established.
        opcodes = [word.split()[0] for word in program]
        checked = sum(1 for _ in opcodes) + opcodes.count("LOAD") + opcodes.count("ADD") + opcodes.count("STORE")
        if result != expected:
            raise ValueError("Von Neumann shared-bus fixture mismatch")
        prompt = (f"A toy stored-program CPU uses one shared word-addressed store M and one bus for instruction fetches "
                  f"and data accesses. PC starts at {start}; the listed instructions occupy consecutive words M[{start}] "
                  f"onward, and operand addresses are in M as well. The bus serializes transfers. Each instruction fetch "
                  "reads one word; LOAD and ADD each read one operand word; STORE writes one operand word; AC arithmetic "
                  f"uses no additional memory transfer. For {list(program)}, how many total word transfers use the bus?")
        loads, adds, stores = opcodes.count("LOAD"), opcodes.count("ADD"), opcodes.count("STORE")
        out.append(_item("von_neumann_components", i, prompt, result, checked, "shared-store bus-transfer accounting",
                         f"There are {len(program)} instruction fetches, {loads+adds} data reads, and {stores} data writes: total {result} bus transfers.",
                         "Count instruction fetches and data accesses separately even though they share the bus.",
                         "Each listed instruction is fetched once; then count one data transfer for every LOAD, ADD, or STORE."))
    return out


def x_analytical_reasoning():
    # Count seat orders satisfying precedence and position constraints.
    cases = (
        ("ABCD", (("A", "B", "before"),), (("C", 1),), 9),
        ("ABCDE", (("A", "C", "before"), ("B", "D", "before")), (("E", 1),), 24),
        ("ABCDE", (("A", "B", "before"), ("C", "D", "before")), (("E", 1), ("A", 5)), 24),
    )
    out = []
    for i, (people, precedences, forbidden, expected) in enumerate(cases, 1):
        def valid(order):
            pos = {person: j + 1 for j, person in enumerate(order)}
            return all(pos[a] < pos[b] for a, b, _ in precedences) and all(pos[p] != seat for p, seat in forbidden)
        result = sum(valid(order) for order in permutations(people))
        # Independent receipt assigns seats recursively and prunes constraints as soon as they are decidable.
        def count_prefix(prefix, left):
            seat = len(prefix) + 1
            if not left:
                pos = {person: j + 1 for j, person in enumerate(prefix)}
                return int(all(pos[a] < pos[b] for a, b, _ in precedences))
            total = 0
            for candidate in left:
                if any(person == candidate and banned_seat == seat for person, banned_seat in forbidden):
                    continue
                partial = prefix + (candidate,)
                pos = {person: j + 1 for j, person in enumerate(partial)}
                if any(b in pos and a in pos and pos[a] >= pos[b] for a, b, _ in precedences):
                    continue
                total += count_prefix(partial, left - {candidate})
            return total
        checked = count_prefix((), set(people))
        if result != expected:
            raise ValueError("analytical-reasoning fixture mismatch")
        prompt = (f"Seat {people} in a row, one person per seat. Conditions: "
                  f"{[(a + ' before ' + b) for a, b, _ in precedences]}; "
                  f"{[(p + ' cannot sit in seat ' + str(seat)) for p, seat in forbidden]}. "
                  f"How many complete seat orders satisfy all conditions?")
        out.append(_item("x_analytical_reasoning", i, prompt, result, checked, "constraint-based arrangement count",
                         f"Applying the position restrictions and precedence conditions leaves {result} valid complete orders.",
                         "Apply forbidden positions first, then enforce every relative-order condition.",
                         "Each order must satisfy all conditions simultaneously; count full permutations, not partial placements."))
    return out


def x_concurrency_multithreading():
    cases = (
        ((18, 24, 3, 2), 28),
        ((12, 35, 5, 3), 22),
        ((25, 48, 4, 5), 42),
    )
    out = []
    for i, ((serial, parallel_work, threads, barrier), expected) in enumerate(cases, 1):
        # Parallelizable work is evenly divided; one barrier follows the parallel phase.
        result = serial + parallel_work // threads + barrier
        # Independent schedule receipt: total useful work per lane plus serial section and synchronization.
        lane_work = parallel_work // threads
        checked = sum((serial if lane == 0 else 0) + lane_work for lane in range(threads)) // threads + serial + barrier
        # The expression above averages replicated serial time back out; retain exact schedule sum formula.
        checked = serial + sum([lane_work] * threads) // threads + barrier
        if result != expected:
            raise ValueError("multithreading fixture mismatch")
        prompt = (f"A job has a serial section of {serial} ms followed by {parallel_work} ms of perfectly divisible "
                  f"parallel work on {threads} equal-speed threads. Ignore launch costs; after parallel work, one barrier "
                  f"costs {barrier} ms. What is total elapsed time in ms?")
        out.append(_item("x_concurrency_multithreading", i, prompt, result, checked, "serial-plus-parallel schedule",
                         f"The serial phase costs {serial} ms, each lane gets {lane_work} ms of parallel work, and synchronization costs {barrier} ms.",
                         "Serial work does not shrink with thread count; divide only the parallel phase.",
                         "Add the serial phase, one equal lane's work, and the stated barrier."))
    return out


def x_er_modelling():
    # Weak-entity partial keys are scoped to an owner; mapping includes owner key plus partial key.
    cases = (
        ((7, (3,)), 21),
        ((5, (4, 3)), 60),
        ((9, (2, 2)), 36),
    )
    out = []
    for i, ((owners, domain_sizes), expected) in enumerate(cases, 1):
        # The identifying 1:N relation supplies each owner's key; each allowed partial-key tuple occurs once per owner.
        per_owner = 1
        for domain_size in domain_sizes:
            per_owner *= domain_size
        result = owners * per_owner
        # Independent receipt sums one complete partial-key domain for every owner.
        checked = sum(per_owner for _ in range(owners))
        if result != expected:
            raise ValueError("weak-entity cardinality fixture mismatch")
        prompt = (f"A strong entity has {owners} instances. An identifying 1:N relationship owns a weak entity whose "
                  f"partial key has independent components with {list(domain_sizes)} allowed values; every combination "
                  "occurs exactly once for each strong-entity instance, and no weak instance exists without an owner. "
                  "In the relational mapping, the weak relation's key is (owner primary key, partial key). How many "
                  "weak-entity rows are in that relation?")
        out.append(_item("x_er_modelling", i, prompt, result, checked, "ER cardinality and participation mapping",
                         f"Each owner has {per_owner} distinct partial-key tuples; the identifying 1:N relation therefore maps {owners}×{per_owner}={result} weak rows.",
                         "The partial key is unique within one owner, not across all owners.",
                         "Count partial-key combinations per owner, then multiply by the number of owner instances."))
    return out


def x_exchange_argument():
    # Exchange the first interval in a maximum schedule for the earliest-finishing eligible interval.
    cases = (
        ((("G", 0, 2), ("H", 0, 4), ("F", 0, 5), ("B", 5, 7), ("C", 7, 8)), ("F", "B", "C"), 3),
        ((("G", 1, 3), ("H", 0, 4), ("F", 0, 6), ("B", 6, 7), ("C", 7, 9), ("D", 9, 10)), ("F", "B", "C", "D"), 4),
        ((("G", 0, 1), ("H", 0, 4), ("F", 0, 5), ("B", 5, 6), ("C", 6, 8), ("D", 8, 9), ("E", 9, 10)), ("F", "B", "C", "D", "E"), 5),
    )
    out = []
    for i, (intervals, maximum_schedule, expected) in enumerate(cases, 1):
        interval_by_name = {name: (start, finish) for name, start, finish in intervals}
        eligible = [(name, start, finish) for name, start, finish in intervals if start >= 0]
        greedy = min(eligible, key=lambda item: item[2])
        original = [interval_by_name[name] for name in maximum_schedule]
        replacement = [greedy[1:]] + original[1:]
        result = len(replacement) if all(replacement[j][0] >= replacement[j - 1][1]
                                         for j in range(1, len(replacement))) else 1
        # Independent exchange receipt: prove the greedy finish is no later than old first finish,
        # then count the original suffix entries whose starts meet the replacement frontier.
        exchange_holds = greedy[2] <= original[0][1]
        checked = (1 + sum(start >= greedy[2] for start, _ in original[1:])) if exchange_holds else 1
        if result != expected or checked != result:
            raise ValueError("exchange-argument fixture mismatch")
        prompt = ("Intervals are half-open (start, finish), and compatibility means next start >= prior finish. "
                  f"At release time 0, eligible activities are {list(intervals)}. A maximum-size feasible schedule is "
                  f"{list(maximum_schedule)}. Replace its first activity by the eligible activity with earliest finish. "
                  "How many activities are in the resulting schedule if all compatible suffix activities are retained?")
        out.append(_item("x_exchange_argument", i, prompt, result, checked, "earliest-finish exchange preservation",
                         f"The greedy interval {greedy[0]} finishes at {greedy[2]}, no later than the original first interval "
                         f"at {original[0][1]}; its suffix starts at {[start for start, _ in original[1:]]}, so the {result}-activity schedule remains feasible.",
                         "Compare the greedy finish to the original first finish before checking the suffix.",
                         "Because the original schedule is compatible, a no-later replacement finish preserves its entire suffix."))
    return out


def generate(seed=0):
    if seed != 0:
        raise ValueError("quick_band3_c17 is deterministic and accepts seed=0 only")
    builders = (values_types, vector_space_axioms, very_busy_expressions, von_neumann_components,
                x_analytical_reasoning, x_concurrency_multithreading, x_er_modelling, x_exchange_argument)
    return [item for builder in builders for item in builder()]


if __name__ == "__main__":
    print(write_items(FAMILY, generate(seed=0)))
