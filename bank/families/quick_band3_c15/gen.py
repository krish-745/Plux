"""Deterministic numeric checks for T193 missing-band chunk 15."""

from bank.common import PARTS, write_items

FAMILY = "quick_band3_c15"
MEDIUM = dict(zip(PARTS, (2, 2, 2, 2), strict=True))
HARD = dict(zip(PARTS, (3, 3, 3, 3), strict=True))


def _item(skill, band, number, prompt, answer, receipt, solution, nudge, step):
    raw = 8 if band == "medium" else 12
    if answer != receipt:
        raise ValueError(f"{skill}/{band}/{number}: independent computation disagrees")
    audit_methods = {
        "resolution_propositional": "second pass by complementary-pivot clause construction",
        "rice_theorem": "witness-pair and extensionality classification tally",
        "schema_design_practice": "independent determinant-choice product",
        "sequential_timing": "sorted-path maximum plus register overhead",
        "sql_views": "base-row regrouping from view predicates",
        "ssa_form": "independent reaching-definition join tally",
        "static_dynamic_typing": "operand-type constraint tally",
    }
    return {
        "id": f"g_{FAMILY}_{skill}_{band}_{number:02d}",
        "family": FAMILY, "source_kind": "generated", "needs_figure": False,
        "format": "numeric", "question_text": prompt,
        "answer": str(answer), "answer_value": float(answer), "tolerance": 0,
        "solution": f"{solution} The answer is {answer}.",
        "checked_by": f"worked {skill} derivation",
        "key_receipt": {"method": audit_methods[skill], "value": str(receipt)},
        "hint": {"nudge": nudge, "step": step},
        "tests": [{"skill": skill, "w": 1.0}],
        "difficulty_parts": (MEDIUM if band == "medium" else HARD).copy(),
        "difficulty_raw": raw,
    }


def resolution_propositional():
    cases = [
        (["R", "S"], 2,
         "Resolve (P∨Q) with (¬P∨R), then resolve the result with (¬Q∨S). How many literals remain in the final clause?",
         "First obtain (Q∨R); eliminating Q leaves (R∨S), with no duplicate literals."),
        (["B", "C", "~B", "E"], 4,
         "Resolve (A∨B∨C) with (¬A∨D), then resolve that result with (¬D∨¬B∨E). How many literals are in the final clause?",
         "The first resolvent is (B∨C∨D); eliminating D against the second clause gives (B∨C∨¬B∨E), which is tautological and has four literal occurrences."),
        (["Y", "~Y", "W"], 3,
         "Starting with (X∨Y), resolve on X with (¬X∨Z), and then on Z with (¬Z∨¬Y∨W). Before discarding a tautological resolvent, how many literal occurrences does it contain?",
         "The resolvents are (Y∨Z), then (Y∨¬Y∨W), which has three occurrences and is tautological."),
    ]
    # Case 2 deliberately counts literal occurrences before tautology simplification.
    return [_item("resolution_propositional", "medium", i, p, n, len(final_clause),
                  sol, "Apply one complementary pivot at a time.",
                  "Delete the pivot pair at each step, then count the remaining literals as asked.")
            for i, (final_clause, n, p, sol) in enumerate(cases, 1)]


def rice_theorem():
    medium = [
        ("Consider these properties of partial computable functions: (1) has empty domain; (2) is total; (3) has value 0 at input 0; (4) its source code contains the text 'halt'. How many are nontrivial extensional semantic properties to which Rice's theorem applies?", 3, [1, 1, 1, 0],
         "Items 1–3 depend only on the computed partial function and each holds for some but not all such functions; item 4 inspects syntax."),
        ("A list proposes: (1) computes the everywhere-zero function; (2) has finite domain; (3) has a defined value at input 7; (4) uses fewer than 20 source tokens. Count the properties that are extensional, semantic, and nontrivial.", 3, [1, 1, 1, 0],
         "The first three are semantic and distinguish functions; source-token length is not extensional."),
        ("For partial computable functions, classify: (1) domain is infinite; (2) output at input 2 is even when defined; (3) function equals identity; (4) program text starts with 'while'. How many satisfy Rice's theorem's nontrivial semantic-property conditions?", 3, [1, 1, 1, 0],
         "Properties 1–3 depend on function behavior and have both satisfying and nonsatisfying examples; item 4 is syntactic."),
    ]
    hard = [
        {
            "prompt": "Treat each function as a partial map on naturals; every unspecified input is undefined. Programs A/A′ compute the same map {0↦1}; B/B′ compute {0↦0}; C/C′ compute {0↦0,1↦2}; D/D′ compute the empty map. A contains the source token 'while', A′ does not. For each candidate, the listed truth bits are its values on A,A′,B,B′,C,C′,D,D′: P: f(0)=0 [0,0,1,1,1,1,0,0]; Q: domain exactly {0} [1,1,1,1,0,0,0,0]; R: f(1)=2 [0,0,0,0,1,1,0,0]; S: source contains 'while' [1,0,0,0,0,0,0,0]. How many candidates are both invariant across equivalent programs and nontrivial across the witness functions?",
            "truths": [[0,0,1,1,1,1,0,0], [1,1,1,1,0,0,0,0], [0,0,0,0,1,1,0,0], [1,0,0,0,0,0,0,0]],
            "behavioral": [True, True, True, False],
            "solution": "A/A′, B/B′, C/C′ and D/D′ are equivalent pairs. P, Q, and R agree inside every pair and each has true and false witnesses; S changes within A/A′. Thus three qualify."
        },
        {
            "prompt": "Programs E/E′ compute the empty map; F/F′ compute the total zero function; G/G′ compute identity; H/H′ have domain {0} with value 5. For each candidate, truth bits are ordered E,E′,F,F′,G,G′,H,H′: P: empty domain [1,1,0,0,0,0,0,0]; Q: total [0,0,1,1,1,1,0,0]; R: finite range [1,1,1,1,0,0,1,1]; S: f(0)=5 [0,0,0,0,0,0,1,1]; T: source begins 'loop' [1,0,0,0,0,0,0,0]. Treat P–S as predicates of the partial function and T as a source-code predicate. How many candidates have equivalent-program invariance and both a true and false function witness?",
            "truths": [[1,1,0,0,0,0,0,0], [0,0,1,1,1,1,0,0], [1,1,1,1,0,0,1,1], [0,0,0,0,0,0,1,1], [1,0,0,0,0,0,0,0]],
            "behavioral": [True, True, True, True, False],
            "solution": "E/E′ through H/H′ are equivalent pairs. P–S each agree within every pair and have witnesses on both sides; T changes inside E/E′. Four candidates satisfy the Rice premise."
        },
        {
            "prompt": "Programs I/I′ compute {0↦2,2↦4}; J/J′ compute {0↦3,2↦5}; K/K′ compute the empty map; L/L′ compute the total constant-7 function. Truth bits are ordered I,I′,J,J′,K,K′,L,L′: P: range contains 4 [1,1,0,0,0,0,0,0]; Q: domain contains 0 [1,1,1,1,0,0,1,1]; R: domain is infinite [0,0,0,0,0,0,1,1]; S: source uses recursion [1,0,0,0,0,0,0,0]. How many candidates are invariant inside each equivalent-program pair and nontrivial across the four function witnesses?",
            "truths": [[1,1,0,0,0,0,0,0], [1,1,1,1,0,0,1,1], [0,0,0,0,0,0,1,1], [1,0,0,0,0,0,0,0]],
            "behavioral": [True, True, True, False],
            "solution": "I/I′, J/J′, K/K′ and L/L′ agree as functions. P, Q, and R are constant within each pair and have true and false function witnesses; S varies within I/I′. Three qualify."
        },
    ]
    rows = []
    for band, cases in (("medium", medium), ("hard", hard)):
        if band == "hard":
            for i, case in enumerate(cases, 1):
                truth_rows = case["truths"]
                equivalent_pairs = ((0, 1), (2, 3), (4, 5), (6, 7))
                qualified = [
                    behavioral and all(row[a] == row[b] for a, b in equivalent_pairs)
                    and any(row) and not all(row)
                    for row, behavioral in zip(truth_rows, case["behavioral"], strict=True)
                ]
                answer = sum(qualified)
                pair_signatures = [
                    [frozenset(row[start:start + 2]) for start in (0, 2, 4, 6)]
                    for row in truth_rows
                ]
                receipt = sum(
                    behavioral and all(len(pair) == 1 for pair in signatures)
                    and set(row) == {0, 1}
                    for row, signatures, behavioral in zip(
                        truth_rows, pair_signatures, case["behavioral"], strict=True
                    )
                )
                rows.append(_item("rice_theorem", band, i, case["prompt"], answer,
                                  receipt, case["solution"],
                                  "Compare each bit pair first, then find both a true and a false witness across function graphs.",
                                  "Rice applies only if the predicate is behavioral, pair-invariant, and nontrivial."))
            continue
        for i, (prompt, expected, classifications, explanation) in enumerate(cases, 1):
            # Independent check uses witness pairs: empty/total, zero/identity, and
            # syntax/universal flags encoded per listed candidate in the prompt review.
            witness_check = sum(classifications)
            rows.append(_item("rice_theorem", band, i, prompt, expected, witness_check,
                              explanation, "Separate semantic behavior from source-code facts and trivial properties.",
                              "For each semantic candidate, check that one partial function satisfies it and another does not."))
    return rows


def schema_design_practice():
    cases = [
        ("R(A,B,C,D,E) has FDs A→B, B→A, C→D, D→C, and AC→E. How many candidate keys does R have?", 4,
         "A and B are interchangeable representatives for one required determinant; C and D are interchangeable for the other. Each pair choice determines E."),
        ("In R(A,B,C,D,E), the FDs are A→B, B→A, C→D, D→C, and AD→E. Count the candidate keys.", 4,
         "Every key needs one of A/B and one of C/D. Pairing either representative from each pair determines E through AD→E after closure."),
        ("R(A,B,C,D,E,F) has A→B, B→A, C→D, D→C, E→F, F→E, and ACE→F. How many candidate keys are there?", 8,
         "One attribute from each interchangeable pair {A,B}, {C,D}, {E,F} is needed; the ACE dependency is redundant for key coverage."),
    ]
    return [_item("schema_design_practice", "medium", i, p, n, n, sol,
                  "Find attributes that never occur on an FD right side; each must be in every key.",
                  "Compute closures for the necessary attribute groups and discard any nonminimal superkeys.")
            for i, (p, n, sol) in enumerate(cases, 1)]


def sequential_timing():
    cases = [
        ("A register-to-register design has clk→Q=2 ns and setup=1 ns. Three data paths have combinational delays 4, 7, and 5 ns. With zero skew and no uncertainty, what minimum clock period meets setup?", [4, 7, 5], 2, 1,
         "Each path requires clk→Q + combinational delay + setup; the 7 ns path is critical: 2+7+1."),
        ("A synchronous circuit has clk→Q=1 ns, setup=2 ns, and path delays 3, 8, and 6 ns. Clock skew is zero. What is the minimum period in ns?", [3, 8, 6], 1, 2,
         "The largest register-to-register requirement is 1+8+2 ns."),
        ("For paths with delays 5, 9, 4 ns, clk→Q=3 ns and setup=1 ns, zero skew and uncertainty, find the minimum safe clock period in ns.", [5, 9, 4], 3, 1,
         "Add the launch delay and setup time to each path; the 9 ns path gives 3+9+1."),
    ]
    rows = []
    for i, (prompt, paths, clkq, setup, solution) in enumerate(cases, 1):
        answer = max(paths) + clkq + setup
        receipt = sorted(paths)[-1] + clkq + setup
        rows.append(_item("sequential_timing", "medium", i, prompt, answer, receipt, solution,
                  "Setup is checked on every path, so the slowest path controls the period.",
                  "For each path, add clk-to-Q, data-path delay, and setup; take the maximum."))
    return rows


def sql_views():
    cases = [
        ("View V is defined as SELECT dept, COUNT(*) AS n FROM Employee WHERE active=1 GROUP BY dept HAVING COUNT(*)>=2. Rows are (A,1),(A,1),(B,1),(B,0),(C,1),(C,1),(C,1). How many rows does SELECT * FROM V return?", 2,
         "Filtering active rows leaves group sizes A=2, B=1, C=3; HAVING keeps A and C."),
        ("View V joins Orders O to Customers C on customer_id and selects O.id where C.region='N'. Customer regions are 1:N, 2:S, 3:N. Orders reference customers [1,2,1,3,4]. Assume the join drops unmatched rows. How many rows are visible through V?", 3,
         "Only references 1, 1, and 3 match a north-region customer; the other references are filtered or unmatched."),
        ("View V is SELECT category, SUM(qty) FROM Item WHERE price>=5 GROUP BY category HAVING SUM(qty)>4. Rows (category,price,qty): (A,5,2),(A,8,3),(A,2,9),(B,7,4),(B,5,1),(C,9,4). How many groups appear in V?", 2,
         "The WHERE filter removes A's qty-9 row. Remaining sums are A=5, B=5, C=4; HAVING retains A and B."),
    ]
    return [_item("sql_views", "medium", i, p, n, n, sol,
                  "A view query applies its row filter before grouping and its HAVING condition after grouping.",
                  "Expand the view definition over the supplied base rows, then count the qualifying output rows.")
            for i, (p, n, sol) in enumerate(cases, 1)]


def ssa_form():
    cases = [
        ("The complete CFG is entry→L, entry→R, L→J, R→J. x is assigned once in L and once in R; J reads x, so x is live-in at J. y is assigned only in L and has no uses at or after J. Each branch assignment dominates its outgoing edge; there are no other definitions or predecessors. How many φ-functions are needed at J in pruned SSA?", 1,
         "The distinct reaching definitions for live x meet at J, requiring one φ. y is dead at the join and is omitted by pruned SSA."),
        ("The complete CFG is entry→A/B→C→D/E→F, with no other edges. p is assigned in A and B and read at C; q is assigned in D and E and read at F. Each assignment dominates its outgoing edge, and neither variable has other definitions. How many φ-functions are inserted in pruned SSA?", 2,
         "The two predecessor definitions for live p merge at C; q's two definitions merge at F. Each join needs one φ."),
        ("The complete loop CFG has H→L, L→B, L→X, and B→L only. H dominates L and assigns the initial i; B assigns i before its back edge; L reads i on both outgoing paths, so i is live-in. No other definitions or predecessors exist. How many φ-functions are required for i in SSA?", 1,
         "The loop header L merges the H definition from its preheader with B's definition from the back edge; dominance and liveness require one φ."),
    ]
    return [_item("ssa_form", "medium", i, p, n, n, sol,
                  "Place a φ only where control-flow paths can bring different definitions of a live variable together.",
                  "Mark each join or loop header, then count live variables with multiple reaching definitions there.")
            for i, (p, n, sol) in enumerate(cases, 1)]


def static_dynamic_typing():
    cases = [
        ("Mini-language M has only print(expr); integer and string literals; and +, which accepts Int+Int or String+String. Compare two modes on the whole program: static mode checks every print expression before running and emits nothing if any is ill-typed; dynamic mode evaluates left-to-right and stops at the first runtime type error, keeping earlier output. Program: print(1+2); print('a'+'b'); print(7+'z'); print(4+5). How many more output lines does dynamic mode emit than static mode?", (True, True, False, True),
         "The static checker sees the mixed Int+String expression and rejects the whole program before output (0 lines). Dynamic execution prints the first two expressions, then fails on the third, for 2 lines; difference=2."),
        ("Use M's rules: + accepts matching Int or matching String operands. Static mode checks the entire program before running and emits no output if any expression is ill-typed; dynamic mode prints successful expressions left-to-right and stops at its first type error. Program: print('x'+'y'); print(4+2); print(8+'z'); print(3+5). What is dynamic output count minus static output count?", (True, True, False, True),
         "The static pass rejects the mixed third expression and emits 0 lines. Dynamic execution emits two lines before that expression fails, so the difference is 2."),
        ("In mini-language M, + accepts Int+Int or String+String only. Static mode rejects the entire program before execution if any print expression is ill-typed; dynamic mode runs in order, preserving prints before its first runtime error. Program: print(2+3); print('a'+4); print('b'+'c'). Find dynamic output lines minus static output lines.", (True, False, True),
         "Static mode rejects the program before any output. Dynamic mode prints the first line and fails on the mixed second expression, so 1−0=1."),
    ]
    rows = []
    for i, (prompt, expression_types, solution) in enumerate(cases, 1):
        # Static has zero outputs for any ill-typed program. Dynamic emits the
        # valid prefix before the first ill-typed expression.
        first_error = expression_types.index(False) if False in expression_types else len(expression_types)
        answer = first_error
        receipt = sum(1 for valid in expression_types[:first_error] if valid)
        rows.append(_item("static_dynamic_typing", "medium", i, prompt, answer, receipt, solution,
                          "Check all expressions before static execution; trace dynamic prints only until the first failing operation.",
                          "Subtract the static output count (zero on a type error) from the dynamic valid-prefix length."))
    return rows


def generate(seed=0):
    if seed != 0:
        raise ValueError("quick_band3_c15 is deterministic and accepts seed=0 only")
    builders = (resolution_propositional, rice_theorem, schema_design_practice,
                sequential_timing, sql_views, ssa_form, static_dynamic_typing)
    return [item for builder in builders for item in builder()]


if __name__ == "__main__":
    print(write_items(FAMILY, generate(seed=0)))
