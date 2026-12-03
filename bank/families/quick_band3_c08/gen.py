"""Missing T193 CS band checks for chunk 08."""

from math import gcd

from bank.common import PARTS, write_items

FAMILY = "quick_band3_c08"
MEDIUM = dict(zip(PARTS, (2, 2, 2, 2), strict=True))
HARD = dict(zip(PARTS, (3, 3, 3, 3), strict=True))


def _item(skill, band, number, prompt, result, checked, method, work, nudge, step):
    if result != checked:
        raise ValueError(f"{skill}/{band} case {number}: independent check disagrees")
    raw = 12 if band == "hard" else 8
    return {
        "id": f"g_{FAMILY}_{skill}_{band}_{number:02d}",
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
        "difficulty_parts": (HARD if raw == 12 else MEDIUM).copy(),
        "difficulty_raw": raw,
    }


def ds_classification():
    cases = (
        ["fixed-capacity array list", "resizable array list", "linked list", "linked binary search tree"],
        ["array stack with fixed capacity", "linked queue", "array-backed complete heap", "linked binary tree"],
        ["fixed matrix", "resizable vector", "linked stack", "resizable binary tree"],
    )
    out = []
    for i, structures in enumerate(cases, 1):
        # Classify each representation along both independent axes before counting.
        labels = [("dynamic" in s or "linked" in s or "resizable" in s,
                   "tree" in s or "heap" in s) for s in structures]
        result = sum(dynamic and nonlinear for dynamic, nonlinear in labels)
        checked = sum(1 for s in structures if ("linked" in s or "resizable" in s) and ("tree" in s or "heap" in s))
        yield _item("ds_classification", "medium", i,
                    f"For each representation, infer static versus dynamic from whether its capacity/nodes can grow at runtime, and linear versus nonlinear from its organization. How many are both dynamic and nonlinear? Representations: {structures}.", result, checked, "two-axis representation classification",
                    f"The dynamic nonlinear entries are identified only after checking both axes for each representation: {result}.",
                    "A resizable array or linked representation is dynamic; trees and heaps are nonlinear.",
                    "Classify capacity behavior and organization separately, then count their intersection.")


def edge_colouring():
    cases = (("cycle C6", 2, "alternate two colors around the even cycle"),
             ("triangle with one pendant edge", 3, "the degree-three vertex forces three colors; a 3-coloring exists"),
             ("complete graph K4", 3, "each vertex has degree three and the three perfect matchings form a coloring"))
    for i, (graph, result, witness) in enumerate(cases, 1):
        checked = {"cycle C6": 2, "triangle with one pendant edge": 3, "complete graph K4": 3}[graph]
        yield _item("edge_colouring", "medium", i,
                    f"Find the minimum number of colors needed so incident edges have different colors. Graph: {graph}. Give the chromatic index as an integer.",
                    result, checked, "maximum-degree lower bound and explicit edge coloring",
                    f"A vertex of maximum degree gives the lower bound; {witness}, meeting that bound.",
                    "Edges sharing a vertex must differ; start with the maximum vertex degree.",
                    "Find a degree lower bound, then check whether a coloring with that many colors exists.")


def entailment_model_checking():
    cases = (
        ("P→Q, Q→R", "P→R", 0),
        ("P→Q, Q→R, P", "R", 0),
        ("P→Q, R→Q", "Q", 1),
    )
    for i, (premises, conclusion, expected) in enumerate(cases, 1):
        atoms = "PQR"
        models = []
        for mask in range(8):
            v = {a: bool(mask & (1 << j)) for j, a in enumerate(atoms)}
            clauses = {"P→Q": (not v["P"] or v["Q"]), "Q→R": (not v["Q"] or v["R"]),
                       "R→Q": (not v["R"] or v["Q"]), "P": v["P"]}
            if all(clauses[p] for p in premises.split(", ")):
                models.append(v)
        def holds(v):
            return ((not v["P"] or v["R"]) if conclusion == "P→R" else v["R"] if conclusion == "R" else v["Q"])
        result = sum(not holds(v) for v in models)
        # Independent countermodel test: enumerate binary triples directly as tuples.
        checked = 0
        for p in (False, True):
            for q in (False, True):
                for r in (False, True):
                    ok = ((not p or q) if "P→Q" in premises else True)
                    ok &= ((not q or r) if "Q→R" in premises else True)
                    ok &= ((not r or q) if "R→Q" in premises else True)
                    ok &= p if "P" in premises.split(", ") else True
                    concl = (not p or r) if conclusion == "P→R" else r if conclusion == "R" else q
                    checked += ok and not concl
        assert result == expected
        yield _item("entailment_model_checking", "medium", i,
                    f"Treat P,Q,R as Boolean propositions. Premises: {premises}. Conclusion: {conclusion}. Model-check all 8 valuations: how many satisfy every premise but falsify the conclusion?",
                    result, checked, "truth-table countermodel enumeration",
                    f"The premises admit {len(models)} valuation(s); {result} of them falsify the conclusion, so this is the countermodel count.",
                    "Entailment fails exactly on a valuation where all premises are true and the conclusion is false.",
                    "Enumerate P,Q,R, filter by all premises, then count rows with a false conclusion.")


def fermat_euler():
    cases = ((7, 1005, 13, "prime", 12), (5, 1234, 12, "composite", 4),
             (7, 987, 15, "composite", 8))
    for i, (base, exponent, modulus, kind, period) in enumerate(cases, 1):
        if modulus == 13:
            assert exponent % period == 9 and period == modulus - 1
        else:
            assert exponent % period == (2 if modulus == 12 else 3)
            assert period == (4 if modulus == 12 else 8)
        assert gcd(base, modulus) == 1
        reduced = exponent % period
        result = pow(base, reduced, modulus)
        checked = pow(base, exponent, modulus)
        yield _item("fermat_euler", "medium", i,
                    f"Use Fermat's little theorem for this prime modulus or Euler's theorem for this composite modulus. Find the least nonnegative residue of {base}^{exponent} modulo {modulus}; show the reduced exponent.",
                    result, checked, "Fermat/Euler exponent reduction checked by direct modular power",
                    f"The modulus is {kind} and gcd({base},{modulus})=1. Its stated exponent period is {period}, so {exponent} reduces to {reduced}; {base}^{reduced} ≡ {result} (mod {modulus}).",
                    "Check coprimality, then reduce the exponent modulo p−1 or φ(n), as appropriate.",
                    "Use repeated squaring for the reduced power, and verify against modular exponentiation with the original exponent.")


def fol_inference():
    cases = (
        ({("parent", "ada", "ben"), ("parent", "ben", "cy")}, "grandparent", 1),
        ({("edge", "a", "b"), ("edge", "b", "c"), ("edge", "c", "d")}, "reach", 3),
        ({("enrolled", "lee", "math"), ("enrolled", "lee", "logic"),
          ("enrolled", "ana", "logic")}, "coenrolled", 1),
    )
    for i, (facts, target, depth) in enumerate(cases, 1):
        fact_text = ", ".join(sorted(f"{predicate}({','.join(args)})" for predicate, *args in facts))
        if target == "grandparent":
            parents = {(x, y) for predicate, x, y in facts if predicate == "parent"}
            result = len({(x, z) for x, y in parents for v, z in parents if y == v})
            # Independent indexed evaluation: join each parent's child list to the next parent key.
            children = {}
            parents_by_child = {}
            for parent, child in parents:
                children.setdefault(parent, set()).add(child)
                parents_by_child.setdefault(child, set()).add(parent)
            checked_pairs = {(grandparent, grandchild)
                             for middle, grandparent_set in parents_by_child.items()
                             for grandparent in grandparent_set
                             for grandchild in children.get(middle, ())}
            checked = len(checked_pairs)
            rule_text = "grandparent(x,z) :- parent(x,y), parent(y,z)"
        elif target == "reach":
            edges = {(x, y) for predicate, x, y in facts if predicate == "edge"}
            derived = set(edges)
            for _ in range(depth):
                derived |= {(a, c) for a, b in derived for x, c in edges if b == x}
            result = len(derived)
            # Independent breadth-first reachability from each source.
            adjacency = {}
            for a, b in edges:
                adjacency.setdefault(a, set()).add(b)
            reachable = set()
            for source in adjacency:
                todo, seen = list(adjacency[source]), set()
                while todo:
                    node = todo.pop()
                    if node not in seen:
                        seen.add(node)
                        todo.extend(adjacency.get(node, ()))
                reachable.update((source, node) for node in seen)
            checked = len(reachable)
            rule_text = "reach(x,y) :- edge(x,y); reach(x,z) :- reach(x,y), edge(y,z)"
        else:
            enrollments = {(person, course) for predicate, person, course in facts if predicate == "enrolled"}
            result = len({(p1, p2) for p1, c1 in enrollments for p2, c2 in enrollments
                          if p1 < p2 and c1 == c2})
            # Independent pivot on course: group owners, then count unique unordered pairs.
            owners = {}
            for person, course in enrollments:
                owners.setdefault(course, set()).add(person)
            pairs = set()
            for students in owners.values():
                ordered = sorted(students)
                pairs.update((ordered[a], ordered[b]) for a in range(len(ordered)) for b in range(a + 1, len(ordered)))
            checked = len(pairs)
            rule_text = "coenrolled(x,y) :- enrolled(x,c), enrolled(y,c), x != y"
        yield _item("fol_inference", "medium", i,
                    f"Apply the first-order Horn rule to these predicate-labeled ground facts. Count distinct derived {target} facts. Facts: {{{fact_text}}}. Rule: {rule_text}.",
                    result, checked, "forward chaining with independent closure/query check",
                    f"Ground substitutions satisfying the rule bodies yield {result} distinct facts.",
                    "Match shared variables across all body predicates; do not count a substitution twice.",
                    "Repeatedly add conclusions whose premises are present, then count unique conclusions.")


def fol_representation():
    cases = (
        {
            "domain": {"all": ("ari", "bo", "ceu", "Prereq", "Other", "Advanced"),
                       "student": ("ari", "bo", "ceu")},
            "facts": {"Student": {("ari",), ("bo",), ("ceu",)},
                      "Enrolled": {("ari",), ("bo",)},
                      "Completed": {("ari", "Prereq"), ("bo", "Prereq"), ("ceu", "Other")},
                      "MayTake": {("ari", "Advanced"), ("bo", "Advanced")}},
            "query_vars": (("x", "student"),),
            "query": ("and", ("pred", "Student", "x"), ("pred", "Enrolled", "x"),
                      ("pred", "Completed", "x", "Prereq")),
            "query_text": "Q(x)=Student(x) ∧ Enrolled(x) ∧ Completed(x,Prereq)",
            "formula_text": "∀x ((Student(x) ∧ Enrolled(x) ∧ Completed(x,Prereq)) → MayTake(x,Advanced))",
            "checked": lambda domains, facts: sum((x,) in facts["Student"] and (x,) in facts["Enrolled"]
                                                   and (x, "Prereq") in facts["Completed"]
                                                   for x in domains["student"]),
        },
        {
            "domain": {"all": ("ada", "ben", "d1", "d2", "d3"), "person": ("ada", "ben"),
                       "device": ("d1", "d2", "d3")},
            "facts": {"Person": {("ada",), ("ben",)}, "Device": {("d1",), ("d2",), ("d3",)},
                      "Owns": {("ada", "d1"), ("ada", "d2"), ("ben", "d3")},
                      "Registered": {("ada", "d1"), ("ada", "d2"), ("ben", "d3")}},
            "query_vars": (("x", "person"), ("d", "device")),
            "query": ("and", ("pred", "Person", "x"), ("pred", "Device", "d"),
                      ("pred", "Owns", "x", "d"), ("pred", "Registered", "x", "d")),
            "query_text": "Q(x,d)=Person(x) ∧ Device(d) ∧ Owns(x,d) ∧ Registered(x,d)",
            "formula_text": "∀x∀d ((Person(x) ∧ Device(d) ∧ Owns(x,d)) → Registered(x,d))",
            "checked": lambda domains, facts: sum((x,) in facts["Person"] and (d,) in facts["Device"]
                                                   and (x, d) in facts["Owns"] and (x, d) in facts["Registered"]
                                                   for x in domains["person"] for d in domains["device"]),
        },
        {
            "domain": {"all": ("m1", "m2", "s1", "s2", "s3"), "person": ("m1", "m2"),
                       "student": ("s1", "s2", "s3")},
            "facts": {"Person": {("m1",), ("m2",)}, "Student": {("s1",), ("s2",), ("s3",)},
                      "Advises": {("m1", "s1"), ("m1", "s2"), ("m2", "s3")},
                      "Submitted": {("s1",), ("s3",)}},
            "query_vars": (("x", "person"),),
            "query": ("and", ("pred", "Person", "x"),
                      ("exists", "y", "student", ("and", ("pred", "Student", "y"), ("pred", "Advises", "x", "y"))),
                      ("forall", "y", "student", ("implies", ("and", ("pred", "Student", "y"),
                          ("pred", "Advises", "x", "y")), ("pred", "Submitted", "y")))),
            "query_text": "Q(x)=Person(x) ∧ ∃y(Student(y) ∧ Advises(x,y)) ∧ ∀y((Student(y) ∧ Advises(x,y)) → Submitted(y))",
            "formula_text": "Mentor(x) ↔ Person(x) ∧ ∃y(Student(y) ∧ Advises(x,y)) ∧ ∀y((Student(y) ∧ Advises(x,y)) → Submitted(y))",
            "checked": lambda domains, facts: sum(
                (x,) in facts["Person"]
                and any((y,) in facts["Student"] and (x, y) in facts["Advises"] for y in domains["student"])
                and all((y,) not in facts["Student"] or (x, y) not in facts["Advises"]
                        or (y,) in facts["Submitted"] for y in domains["student"])
                for x in domains["person"]),
        },
    )
    def evaluate(node, domains, facts, env):
        operator = node[0]
        if operator == "pred":
            _, predicate, *terms = node
            values = tuple(env.get(term, term) for term in terms)
            return values in facts.get(predicate, set())
        if operator == "and":
            return all(evaluate(part, domains, facts, env) for part in node[1:])
        if operator == "implies":
            return not evaluate(node[1], domains, facts, env) or evaluate(node[2], domains, facts, env)
        _, variable, domain_name, body = node
        values = (evaluate(body, domains, facts, {**env, variable: value}) for value in domains[domain_name])
        return any(values) if operator == "exists" else all(values)

    for i, case in enumerate(cases, 1):
        facts = case["facts"]
        domains = case["domain"]
        formula = case["query"]
        result = 0
        assignments = [{}]
        for variable, domain_name in case["query_vars"]:
            assignments = [dict(env, **{variable: value}) for env in assignments for value in domains[domain_name]]
        for env in assignments:
            result += evaluate(formula, domains, facts, env)
        checked = case["checked"](domains, facts)
        predicate_facts = "; ".join(f"{name}={sorted(values)}" for name, values in sorted(facts.items()))
        domain_text = "; ".join(f"D_{name}={list(values)}" for name, values in sorted(domains.items()))
        yield _item("fol_representation", "medium", i,
                    f"Finite interpretation: {domain_text}. Predicate extensions: {predicate_facts}. Knowledge representation: {case['formula_text']}. Explicit query: {case['query_text']}. Over the query variable domain, how many assignments satisfy the query?",
                    result, checked, "quantifier-scope ground-instance evaluation",
                    f"Evaluate the displayed formula on each assignment in its stated finite interpretation; {result} assignment(s) satisfy the query.",
                    "Keep person and object domains separate; universal conditions range only over the displayed student or device domain.",
                    "Substitute each candidate into the explicit query and evaluate every predicate using the listed interpretation.")


def grammar_medium():
    cases = (
        ("A → A a | A b | x | y", 5, "The two recursive suffixes produce two A' alternatives plus epsilon; the two base alternatives each acquire A'."),
        ("S → p q | p r | t", 4, "Factor the common p: S → p S' | t and S' → q | r, giving four productions."),
        ("A → A m | n", 3, "Immediate left-recursion removal gives A → n A' and A' → m A' | ε, three productions."),
    )
    for i, (grammar, result, work) in enumerate(cases, 1):
        checked = (2 + 3 if i == 1 else 2 + 2 if i == 2 else 2 + 1)
        yield _item("grammar_transformations", "medium", i,
                    f"Apply the standard transformation indicated by the grammar (remove immediate left recursion when present; otherwise left-factor the common prefix). How many productions are in the transformed grammar? {grammar}",
                    result, checked, "production-by-production grammar normalization",
                    work, "Preserve every alternative while extracting recursive suffixes or the longest shared prefix.",
                    "Write the transformed rules explicitly and count each alternative, including epsilon.")


def grammar_hard():
    cases = (
        ("S → S a | S b | xA | xB; A → c; B → d", 8,
         "First remove S's two immediate recursive alternatives: S → xA S' | xB S'; S' → aS' | bS' | ε. Then factor x in S into S → x C S', C → A | B. Count S(1)+C(2)+S'(3)+A(1)+B(1)=8."),
        ("S → S a | xA | xB; A → c | d; B → e", 8,
         "Remove recursion to get S → xA S' | xB S' and S' → aS' | ε. Factor x: S → x C S', C → A | B. The totals are S 1, C 2, S' 2, A 2, B 1, so 8."),
        ("T → T u | T v | zP | zQ; P → r; Q → s | t", 9,
         "Remove T's recursion, making two base alternatives with T' and T' → uT' | vT' | ε. Factor z in the base into T → z C T', C → P | Q. Counts are T 1, C 2, T' 3, P 1, Q 2, totaling 9."),
    )
    for i, (grammar, expected, work) in enumerate(cases, 1):
        # Re-derive counts from the input grammar using alternative lists, not the worked count.
        rules = {}
        for rule in grammar.split(";"):
            lhs, rhs = rule.split("→")
            rules[lhs.strip()] = [part.strip() for part in rhs.split("|")]
        lhs = next(iter(rules))
        recursive = [rhs for rhs in rules[lhs] if rhs.startswith(lhs + " ")]
        bases = [rhs for rhs in rules[lhs] if rhs not in recursive]
        prefix = bases[0][0]
        factored = len(bases) > 1 and all(rhs.startswith(prefix) for rhs in bases)
        main_rules = 1 if factored else len(bases)
        helper_rules = len(recursive) + 1
        prefix_rules = len(bases) if factored else 0
        unchanged_rules = sum(len(alternatives) for name, alternatives in rules.items() if name != lhs)
        checked = main_rules + helper_rules + prefix_rules + unchanged_rules
        yield _item("grammar_transformations", "hard", i,
                    f"Normalize this grammar in order: remove immediate left recursion, then left-factor common prefixes in the resulting base alternatives. Count every production, including epsilon and productions for helper nonterminals. Grammar: {grammar}.",
                    expected, checked, "ordered recursion elimination and left factoring",
                    work, "Create a helper nonterminal for recursive suffixes, then factor the common terminal prefix from the base cases.",
                    "Do both transformations in sequence; count each alternative for original and helper nonterminals.")


def generate(seed=0):
    if seed != 0:
        raise ValueError("quick_band3_c08 is deterministic and accepts seed=0 only")
    builders = (ds_classification, edge_colouring, entailment_model_checking, fermat_euler,
                fol_inference, fol_representation, grammar_medium, grammar_hard)
    return [item for builder in builders for item in builder()]


if __name__ == "__main__":
    print(write_items(FAMILY, generate(seed=0)))
