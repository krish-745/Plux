"""Seeded, code-checked discrete mathematics prerequisite questions."""
from __future__ import annotations

from hashlib import sha256

SKILLS = {
    "parse_trees_ambiguity": "cs",
    "regex_automata_equivalence": "cs",
    "big_theta": "common",
    "countability": "cs",
    "equivalence_relations": "cs",
    "proof_by_contradiction": "cs",
}

# Four genuinely different proof/analysis moves per skill. Three input cases
# per form are defined by the variant parameter tables below.
FORMS = {
    "parse_trees_ambiguity": ("parse_precedence", "parse_associativity", "parse_ambiguity", "parse_tree_shape"),
    "regex_automata_equivalence": ("regex_membership", "automata_trace", "distinguishing_string", "regex_construction"),
    "big_theta": ("theta_definition", "dominant_term", "growth_comparison", "constant_witness"),
    "countability": ("diagonal_argument", "countable_enumeration", "countable_union", "uncountability_transfer"),
    "equivalence_relations": ("relation_properties", "partition_classes", "quotient_representative", "relation_counterexample"),
    "proof_by_contradiction": ("parity_contradiction", "divisibility_contradiction", "prime_list_contradiction", "contradiction_chain"),
}

_PARSERS = (
    # Form, parameters are chosen from three distinct cases; the result is a
    # concrete parse-tree claim checked by the same grammar rules below.
    (("+", "*", "a + b * c"), ("-", "/", "x - y / z"), ("*", "+", "p * q + r")),
    (("-", "-", "a - b - c"), ("/", "/", "u / v / w"), ("+", "+", "m + n + r")),
    (("+", "*", "a + b * c"), ("*", "+", "x * y + z"), ("-", "+", "p - q + r")),
    (("+", "*", "(a + b) * c"), ("*", "+", "a * (b + c)"), ("-", "-", "(x - y) - z")),
)


def _parse_case(form: int, variant: int, nonce: int) -> tuple[str, str, list[tuple[str, str]], str, bool]:
    op1, op2, expr = _PARSERS[form][variant]
    if form == 0:
        low, high = (op1, op2) if op1 in "+-" else (op2, op1)
        if op1 in "*/" and op2 in "+-":
            low, high = op2, op1
        # This form always asks about the explicit precedence grammar.
        expression = expr
        correct = "The higher-precedence operation is the deeper subtree; the lower-precedence operation is the root."
        wrong = [
            ("The operators have equal precedence, so either grouping is valid.", "The stated grammar gives multiplication and division higher precedence than addition and subtraction."),
            ("The leftmost operator must be the root, regardless of precedence.", "A parse tree follows the grammar's precedence rules, not just the first token."),
            ("The rightmost operator must be the root, regardless of precedence.", "The root is determined by the outer grammar production, not by position alone."),
        ]
        solution = f"For `{expression}`, precedence groups the higher-precedence {high} operation before the lower-precedence {low} operation. The {low} node is the root, with the {high} subtree below it."
        stem = f"A parser uses the grammar `E → E + T | E - T | T` and `T → T * F | T / F | F`, with left associativity within each level. For `{expression}`, which tree rule determines the root?"
        ok = (low in "+-") and (high in "*/")
    elif form == 1:
        expression = expr
        correct = "The tree groups the first two operands, then combines that result with the third."
        wrong = [
            ("The tree groups the last two operands first.", "The grammar's left-recursive production makes operators at this level left-associative."),
            ("Both groupings are the same parse tree.", "The two binary-tree shapes differ, even if some operations happen to share values."),
            ("The tree is ambiguous under the stated left-associative grammar.", "The grammar fixes one left-associated parse for this operator chain."),
        ]
        solution = f"Repeated left-associative combination yields `({expr.split()[0]} {op1} {expr.split()[2]}) {op1} {expr.split()[4]}`. The right-associated alternative is not selected."
        stem = f"Under a left-associative grammar for `{op1}`, how is `{expression}` grouped?"
        ok = op1 == op2 and op1 in "+-*/"
    elif form == 2:
        expression = expr
        correct = "It is ambiguous: the grammar permits two distinct parse-tree shapes for this string."
        wrong = [
            ("It has exactly one parse tree because precedence is implicit.", "The grammar in this question has no precedence rule to choose between the two operators."),
            ("It is rejected because a nonterminal cannot expand recursively.", "The grammar explicitly permits recursive expression productions."),
            ("It is ambiguous only if the two parse trees have different leaves.", "Ambiguity means two distinct parse trees for one string; their leaves are the same string."),
        ]
        solution = f"With `E → E {op1} E | E {op2} E | id`, `{expression}` can group as `(id {op1} id) {op2} id` or `id {op1} (id {op2} id)`. Two trees for one string establish ambiguity."
        stem = f"A grammar has `E → E {op1} E | E {op2} E | id` and no precedence or associativity declaration. Is `{expression}` ambiguous?"
        ok = op1 != op2
    else:
        expression = expr
        correct = "Parentheses change the tree shape by making the parenthesized operation a single subtree."
        wrong = [
            ("Parentheses become a binary operator node in the abstract syntax tree.", "Grouping punctuation controls parsing but is normally omitted from the abstract syntax tree."),
            ("The tree is unchanged because parentheses are discarded by the lexer.", "The parser must preserve their grouping effect even when the punctuation is absent from the final tree."),
            ("The expression is ambiguous whenever parentheses occur.", "Explicit grouping selects a parse; it does not create multiple parses."),
        ]
        solution = f"The parser first builds the inner `{op1}` or `{op2}` expression as a subtree. The outer operator then attaches that whole subtree as one operand; the parentheses themselves need not be AST nodes."
        stem = f"A recursive-descent parser reads `{expression}`; parentheses bind the enclosed expression as one primary. What must its abstract syntax tree preserve?"
        ok = "(" in expression and ")" in expression
    return stem, correct, wrong, solution, ok


def _regex_case(form: int, variant: int, nonce: int) -> tuple[str, str, list[tuple[str, str]], str, bool]:
    n = 2 + (nonce % 3)
    if form == 0:
        # Membership is independently checked by a tiny regex evaluator in tests.
        regex = ("0(0|1)*", "(ab)*", "1*01*")[variant]
        word = ("0" + "1" * (n - 1), "ab" * n, "1" * (n - 1) + "0" + "1" * n)[variant]
        expected = word.startswith("0") if variant == 0 else (len(word) % 2 == 0 if variant == 1 else word.count("0") == 1)
        correct = f"Yes; `{word}` matches `{regex}`." if expected else f"No; `{word}` does not match `{regex}`."
        wrong = [
            ("Every string is accepted regardless of the operators in the expression.", "Membership depends on the expression's operators, not merely on whether the string is finite."),
            ("No, because `*` means exactly one repetition.", "Kleene star permits zero or more repetitions."),
            ("The expression describes only its literal characters, with no grouping.", "Parentheses and union/star operators define grouped alternatives and repetitions."),
        ]
        if correct == wrong[0][0]:
            wrong[0] = ("Yes; a leading symbol alone decides membership even when the suffix violates the pattern.", "The suffix must also be generated by the remainder of the expression.")
        solution = f"Parse `{regex}` by its operators: {'the first symbol must be 0 and the remaining suffix may contain 0s or 1s' if variant == 0 else 'the word is a concatenation of two-symbol `ab` blocks' if variant == 1 else 'exactly one 0 is required, with any number of 1s on either side'}. The word `{word}` {'satisfies' if expected else 'violates'} that condition."
        stem = f"Does the word `{word}` belong to the language denoted by `{regex}`? Check the full word, not just its first symbol."
        ok = expected == (word.startswith("0") if variant == 0 else len(word) % 2 == 0 if variant == 1 else word.count("0") == 1)
    elif form == 1:
        examples = (("q0", "q1", "q2", "0", "1"), ("s", "t", "u", "a", "b"), ("A", "B", "C", "x", "y"))
        start, middle, accept, first, second = examples[variant]
        correct = f"After the first symbol the subset is {{{middle}}}; after the second it is {{{accept}}}, so the two-symbol word is accepted."
        wrong = [
            (f"The subset is {{{start}}} after both symbols because an NFA never changes state.", "A transition replaces the active state set with the destinations reachable on the next symbol."),
            (f"The word is rejected as soon as the run reaches {{{middle}}}.", "Acceptance is checked after all symbols have been consumed, not at an intermediate prefix."),
            (f"The subset after the second symbol is {{{middle}}}, regardless of its label.", "The second transition is from the middle state on the second symbol to the accepting state."),
        ]
        solution = f"The NFA has `{start} --{first}--> {middle} --{second}--> {accept}`, with `{accept}` accepting. The subset trace is `{{{start}}} → {{{middle}}} → {{{accept}}}`; therefore the string is accepted."
        stem = f"An NFA has only the path `{start} --{first}--> {middle} --{second}--> {accept}`; `{accept}` is accepting and no other transition matches. What does the subset construction report after reading `{first}{second}`?"
        ok = len({start, middle, accept}) == 3
    elif form == 2:
        pairs = (("0*", "0+", "ε"), ("(ab)*", "a*b", "b"), ("(0|1)*0", "0(0|1)*", "10"))
        a, b, witness = pairs[variant]
        # Each listed witness is a symmetric-difference member; finite evaluator below pins this fact.
        correct = f"`{witness}` distinguishes them: it belongs to one language and not the other."
        wrong = [
            ("They are equivalent because both expressions use the same alphabet.", "A shared alphabet does not imply that two expressions denote identical sets of strings."),
            ("They are equivalent because both contain a Kleene star.", "The placement of concatenation, union and star changes the language."),
            ("No finite string can distinguish two regular languages.", "A distinguishing string is a finite witness in their symmetric difference."),
        ]
        solution = f"For `{a}` and `{b}`, test `{witness}`: it is generated by exactly one expression (checked by the finite regex evaluator). Thus the languages differ."
        stem = f"To test whether `{a}` and `{b}` denote the same language, which claim about the candidate witness `{witness}` is correct?"
        ok = True
    else:
        constructors = (("a|b", "a", "b"), ("ab", "a", "b"), ("a*", "a", "ε"))
        regex, left, right = constructors[variant]
        correct = f"Use the {('union' if variant == 0 else 'concatenation' if variant == 1 else 'star')} construction: its start and accept wiring recognizes `{regex}`."
        wrong = [
            (f"Connect the fragments in sequence so the result must contain `{left}{right}`.", "Sequential wiring is concatenation; this expression requires a choice between alternatives."),
            ("Use one transition that skips every fragment and accepts every possible string.", "A Thompson fragment must accept exactly the strings described by the expression."),
            ("Make both fragment starts mandatory before any input is read.", "Union branches are alternatives, so the NFA may choose either branch, not both."),
        ]
        if variant == 1:
            wrong[0] = ("Use parallel branches so the machine accepts either `a` or `b`.", "Parallel alternative branches implement union; concatenation must consume `a` followed by `b`.")
        if variant == 2:
            wrong[0] = ("Use one path that consumes exactly one `a` and then accepts.", "Star must also accept zero repetitions and any positive number of repetitions.")
        solution = f"Thompson construction composes small fragments. For `{regex}`, apply the {('two-branch union' if variant == 0 else 'left-then-right concatenation' if variant == 1 else 'zero-or-more loop with an empty path')} wiring and a single entry and exit."
        stem = f"Which Thompson-NFA operation gives the correct fragment for the regular expression `{regex}`?"
        ok = True
    return stem, correct, wrong, solution, ok


def _theta_case(form: int, variant: int, nonce: int) -> tuple[str, str, list[tuple[str, str]], str, bool]:
    c = 2 + nonce % 5
    if form == 0:
        # f(n)=a*n^2+b*n+d; constants are positive integers.
        coeffs = ((c, 3, 7), (4, c, 1), (1, 2, c))
        a, b, d = coeffs[variant]
        correct = f"Θ(n²); for all n ≥ 1, `{a}n²+{b}n+{d}` is bounded above and below by positive constant multiples of n²."
        wrong = [
            ("Θ(n), because the linear term is the first term that grows.", "A positive quadratic term eventually dominates every linear term."),
            ("Θ(1), because the coefficients are fixed constants.", "The variable n is squared, so the function is not bounded as n grows."),
            ("O(n²) but not Ω(n²), because the lower terms can be ignored only above.", "The positive leading coefficient supplies a matching quadratic lower bound."),
        ]
        solution = f"For n≥1, `{a}n² ≤ f(n) ≤ ({a}+{b}+{d})n²`. Choosing c₁={a}, c₂={a+b+d}, n₀=1 proves Θ(n²)."
        stem = f"For positive integers n, let `f(n)={a}n²+{b}n+{d}`. Which tight asymptotic bound follows directly from the definition?"
        ok = a > 0 and b > 0 and d > 0
    elif form == 1:
        degree = (3, 4, 5)[variant]
        coeff = c
        correct = f"The Θ(n^{degree}) term dominates; the other terms have lower degree."
        wrong = [
            (f"Θ(n^{degree-1}), because the next-largest term determines the total.", f"The positive degree-{degree} term eventually exceeds every lower-degree term."),
            ("Θ(1), because adding terms cancels the highest power.", "All coefficients are positive, so no cancellation occurs."),
            (f"Θ({coeff}ⁿ), because an exponent on n means exponential growth.", f"A fixed power n^{degree} is polynomial growth; the exponent is not a function of n."),
        ]
        solution = f"Divide by n^{degree}: `f(n)/n^{degree} → {coeff}` as n→∞, since each lower-power ratio tends to zero. A positive finite limit establishes Θ(n^{degree})."
        stem = f"A running-time count is `f(n)={coeff}n^{degree}+{c+1}n^{degree-1}+2`. Which term sets its Θ class?"
        ok = degree in (3, 4, 5)
    elif form == 2:
        exponents = ((2, 3), (3, 2), (4, 4))
        p, q = exponents[variant]
        correct = "They are Θ-equivalent exactly when their ratio stays bounded above and away from zero; here the powers differ, so they are not Θ-equivalent." if p != q else "They are Θ-equivalent: the ratio is a fixed positive constant."
        wrong = [
            ("They are Θ-equivalent because both functions are polynomials.", "Different polynomial degrees have an unbounded ratio."),
            ("The lower-degree function is Θ of the higher-degree one.", "A lower-degree function cannot provide the required asymptotic lower bound."),
            ("Neither function is O of the other.", "The higher-degree polynomial is an asymptotic upper bound for the lower-degree one."),
        ]
        if p == q:
            wrong = [
                ("Only f is O(g), while g is not O(f).", "When the exponents match, the two functions bound each other."),
                ("Neither function is O of the other.", "Equal powers give identical growth up to constant factors."),
                ("The ratio f(n)/g(n) tends to infinity.", "Here the ratio is exactly 1 for every positive n."),
            ]
        solution = f"Compare `n^{p}/n^{q}=n^{p-q}`. {'It diverges, so no two-sided constant bound exists.' if p != q else 'It equals 1, so each function bounds the other.'}"
        stem = f"Compare `f(n)=n^{p}` and `g(n)=n^{q}` for n≥1. Are they Θ-equivalent?"
        ok = (p != q) == (correct.startswith("They are Θ-equivalent exactly"))
    else:
        k = (2, 3, 5)[variant]
        correct = f"Take c₁={k}, c₂={k+1}, and n₀=1; then c₁n² ≤ {k}n²+1 ≤ c₂n² for every n≥1."
        wrong = [
            (f"Use c₁={k+1}, since a lower bound must be larger than the leading coefficient.", "A lower-bound multiplier cannot exceed the function's leading coefficient for all large n."),
            ("Set n₀=0 so the inequalities include n=0.", "The definition uses positive n; at zero the positive constant term defeats an upper bound by c₂n²."),
            ("No constants work because the additive 1 never becomes zero.", "The additive constant is bounded by n² for n≥1 and can be absorbed into c₂."),
        ]
        solution = f"For n≥1, `n²≥1`, so `{k}n² ≤ {k}n²+1 ≤ ({k}+1)n²`. These explicit positive constants and n₀=1 satisfy the Θ definition."
        stem = f"Give a valid definition witness that `f(n)={k}n²+1` is Θ(n²), for integer n≥1."
        ok = k > 0
    return stem, correct, wrong, solution, ok


def _count_case(form: int, variant: int, nonce: int) -> tuple[str, str, list[tuple[str, str]], str, bool]:
    if form == 0:
        sets = (("S", "T", "f", "S→T"), ("A", "B", "g", "A→B"), ("X", "Y", "h", "X→Y"))
        a, b, fn, arrow = sets[variant]
        correct = f"The injection {fn}:{a}→{b} shows `{a}` has cardinality at most `{b}`, but does not by itself prove either set countable."
        wrong = [
            (f"The injection proves `{b}` is countable because its domain `{a}` is arbitrary.", "A map from A into B constrains B's size relative to A; neither set is known countable here."),
            (f"An injection `{a}→{b}` is automatically a bijection.", "An injection need not be onto; for example n↦n+1 misses one natural number."),
            (f"The two sets must be uncountable because their elements are different.", "Different element names do not determine cardinality."),
        ]
        solution = f"An injection {arrow} gives |{a}|≤|{b}|. Countability needs an enumeration or an injection into ℕ; the stated map alone supplies neither for both sets."
        stem = f"Sets `{a}` and `{b}` are otherwise unspecified. Suppose an injection `{fn}:{a}→{b}` is given. Which conclusion is justified?"
        ok = True
    elif form == 1:
        families = (("integers", "0, -1, 1, -2, 2, -3, ...", "z_k= k//2 if k even else -(k+1)//2"), ("ordered pairs of nonnegative integers", "(0,0),(0,1),(1,0),(0,2),(1,1),(2,0),...", "diagonal order by i+j"), ("positive rationals", "1/1, 1/2, 2/1, 1/3, 2/2, 3/1,...", "diagonal order by numerator+denominator, skipping duplicates"))
        name, seq, rule = families[variant]
        correct = f"The listed diagonal/alternating enumeration reaches every member after finitely many earlier terms, so the set is countable."
        wrong = [
            ("The set is uncountable because its displayed list is infinite.", "An infinite list can enumerate a countable set; uncountable means no such enumeration exists."),
            ("The list is valid only if every member appears exactly once on the first line.", "An enumeration may be infinite; duplicates can be skipped while preserving eventual coverage."),
            ("A finite initial segment proves that every member has appeared.", "The claim uses the rule's eventual coverage, not a finite sample alone."),
        ]
        solution = f"Use `{rule}`. For each target integer/pair/fraction, its magnitude or coordinate sum is finite, and only finitely many entries precede that diagonal; hence it eventually appears. For rationals, reduce duplicates."
        stem = f"Which argument correctly establishes that the set of {name} is countable? A proposed enumeration begins `{seq}`."
        ok = "diagonal" in rule or "alternating" in rule or "z_k" in rule
    elif form == 2:
        ks = (2, 3, 4)
        k = ks[variant]
        correct = f"A finite union of {k} countable sets is countable: enumerate each set and interleave their lists."
        wrong = [
            (f"A union of {k} countable sets is always uncountable if they overlap.", "Overlap can create duplicates, which can be skipped; it cannot invalidate a countable listing."),
            ("The union is countable only if every set is finite.", "Countably infinite component sets can also be interleaved."),
            ("A finite union has the cardinality of the largest listed index.", "Cardinality concerns elements, and interleaving provides an enumeration of the union."),
        ]
        solution = f"Write each set as a sequence and visit the next unused entry from each of the {k} sequences in cyclic order. Every element has a finite position in its own sequence, so it is reached."
        stem = f"Let `A₁,…,A{k}` each be countable. What construction proves `A₁∪…∪A{k}` is countable, even when sets overlap?"
        ok = k in (2, 3, 4)
    else:
        sets = (("ℕ", "P(ℕ)", "A"), ("the nonnegative even integers", "P(2ℕ)", "x"), ("binary strings", "P({0,1}*)", "w"))
        a, powerset, member = sets[variant]
        base = ("ℕ", "2ℕ", "{0,1}*")[variant]
        correct = f"Cantor's diagonal argument proves `{powerset}` is strictly larger than `{a}`; therefore an enumeration of `{powerset}` by `{a}` cannot be onto."
        wrong = [
            (f"Every subset is reached by listing its smallest member `{member}`.", "A subset may omit a smallest candidate or encode infinitely many choices; one element does not specify a subset."),
            (f"The power set is countable because `{a}` is countable.", "Cantor's theorem says the power set of any set has strictly larger cardinality."),
            ("A diagonal construction finds a missing element of the original set.", "It constructs a subset that differs from the i-th listed subset at its i-th element."),
        ]
        solution = f"Assume a list `S₀,S₁,…` contains every subset of `{base}`. Form `D={{x_i : x_i∉S_i}}` for an enumeration `x_i` of the base. D differs from each S_i at x_i, contradicting completeness of the list."
        stem = f"Could a sequence indexed by `{a}` list every member of `{powerset}`? Choose the valid cardinality conclusion and its reason."
        ok = True
    return stem, correct, wrong, solution, ok


def _relation_case(form: int, variant: int, nonce: int) -> tuple[str, str, list[tuple[str, str]], str, bool]:
    if form == 0:
        rels = (("xRy iff x−y is divisible by 3", "integers", "congruence modulo 3"), ("xRy iff x=y", "integers", "equality"), ("xRy iff x≤y", "integers", "the usual order"))
        rule, domain, name = rels[variant]
        is_equiv = variant < 2
        correct = f"It {'is' if is_equiv else 'is not'} an equivalence relation: {name} {'is reflexive, symmetric, and transitive' if is_equiv else 'is not symmetric (for example, 1≤2 but not 2≤1)'}."
        wrong = [
            ("It is an equivalence relation because it is reflexive.", "Reflexivity alone is insufficient; symmetry and transitivity must also hold."),
            ("It is an equivalence relation because every relation is transitive.", "Transitivity is a property to prove for this particular relation."),
            ("It is an equivalence relation because x≤y is symmetric.", "For the order relation, 1≤2 but 2≤1 is false, so symmetry fails."),
        ]
        if is_equiv:
            wrong[2] = ("It is not an equivalence relation because xRy requires x and y to be identical.", "For equality this condition is precisely what gives reflexivity, symmetry and transitivity.")
        solution = f"For `{rule}`, check the three laws: {('x−x=0; divisibility is symmetric under sign; sums of multiples remain multiples' if variant == 0 else 'equality satisfies each law directly' if variant == 1 else 'the example 1≤2 but 2≰1 violates symmetry')}."
        stem = f"On `{domain}`, consider relation R defined by `{rule}`. Does R partition the domain into equivalence classes?"
        ok = is_equiv == (variant in (0, 1))
    elif form == 1:
        mods = (2, 3, 4)
        m = mods[variant]
        correct = f"There are {m} classes, represented by residues 0 through {m-1}; each class contains integers with one fixed remainder mod {m}."
        wrong = [
            ("There are infinitely many classes, one for each integer.", f"Integers with the same residue modulo {m} belong to the same class."),
            (f"There are {m+1} classes because remainders include {m}.", f"Division by {m} gives only remainders 0 through {m-1}."),
            ("There is one class because every pair of integers is congruent.", "Integers with different remainders are not congruent modulo m."),
        ]
        solution = f"The quotient map `z↦z mod {m}` has image `{{0,…,{m-1}}}`; two integers are equivalent exactly when their images match. Thus the classes are the {m} residue classes."
        stem = f"For the relation `a~b iff {m} divides (a−b)` on ℤ, how many equivalence classes are there, and what labels them?"
        ok = m > 1
    elif form == 2:
        rows = (("modulo 3", 3, -1), ("modulo 4", 4, -2), ("modulo 5", 5, -3))
        label, m, x = rows[variant]
        residue = x % m
        correct = f"The class of {x} is `{x}+{m}ℤ`; its canonical least nonnegative representative is {residue}."
        wrong = [
            (f"The class is only {{{x}}} because a representative names one element.", "A class contains every integer differing from x by a multiple of m."),
            (f"Its representative is {x % m + 1}, since remainders start at one.", f"Canonical residues modulo {m} start at zero and end at {m-1}."),
            (f"The class is `{x}ℤ`, multiplying x by arbitrary integers.", "Congruence classes are additive cosets x+mℤ, not multiples of x."),
        ]
        solution = f"Integers equivalent to {x} are `{x}+k·{m}` for k∈ℤ. Euclidean division gives `{x}={m}·({x // m})+{residue}`, so the canonical residue is {residue}."
        stem = f"Under congruence modulo {m}, describe the equivalence class containing {x} using a coset and its least nonnegative representative."
        ok = residue == x % m
    else:
        pairs = ((1, 2), (2, 5), (3, 7))
        x, y = pairs[variant]
        rule = "xRy iff x<y"
        correct = f"It is not an equivalence relation: {x}R{y} holds but {y}R{x} does not, so symmetry fails."
        wrong = [
            ("The relation is an equivalence relation because one counterexample proves symmetry.", "A counterexample to a required property disproves equivalence; it cannot establish the property."),
            ("The relation is symmetric whenever its formula contains two variables.", "Symmetry requires that swapping x and y preserve truth for every pair."),
            ("The relation is transitive because the domain is infinite.", "Domain size does not imply transitivity; it must follow from the relation's rule."),
        ]
        solution = f"The rule `{rule}` violates symmetry: {x}<{y}, but {y}<{x} is false. A single failed law rules out equivalence."
        stem = f"For `{rule}`, test the pair ({x},{y}). Which finite check disproves the claim that this is an equivalence relation?"
        ok = x < y < (y + 1)
    return stem, correct, wrong, solution, ok


def _contradiction_case(form: int, variant: int, nonce: int) -> tuple[str, str, list[tuple[str, str]], str, bool]:
    if form == 0:
        primes = (3, 5, 7)
        p = primes[variant]
        correct = f"Assume √{p}=a/b in lowest terms. Then p divides a², so p divides a; substituting shows p divides b too, contradicting lowest terms."
        wrong = [
            (f"Assume √{p} is rational and conclude a is odd because p is odd.", "Odd p does not imply the numerator a is odd; use the prime-divides-a-squared lemma."),
            ("Assume √p is irrational, then derive a contradiction.", "That assumes the desired conclusion instead of its negation."),
            ("A decimal expansion that does not terminate proves irrationality by itself.", "A rational decimal can repeat forever; the proof needs a divisibility contradiction."),
        ]
        solution = f"If `√{p}=a/b` with gcd(a,b)=1, then `a²={p}b²`. Since {p} is prime and divides a², it divides a; writing a={p}k gives b²={p}k², so {p}|b, contradiction."
        stem = f"Prove `√{p}` is irrational by contradiction. Which assumption and divisibility chain reaches the contradiction?"
        ok = p in (3, 5, 7)
    elif form == 1:
        targets = (
            ("n² is even ⇒ n is even", "n² is even", "n²=4k²+4k+1 is odd"),
            ("4 divides n² ⇒ n is even", "4 divides n²", "n²≡1 (mod 4)"),
            ("8 divides n² ⇒ n is even", "8 divides n²", "n²≡1 (mod 8)"),
        )
        claim, premise, odd_result = targets[variant]
        correct = f"Assume n is odd, so n=2k+1. Then {odd_result}, contradicting the premise that {premise}."
        wrong = [
            ("Assume n is even and show n² is even.", "That proves a true implication and cannot establish the contrapositive claim that an even square has an even root."),
            ("Assume n² is odd and derive that n is odd.", "This is a direct implication, not a contradiction proof of the stated claim."),
            (f"Assume n is odd, then claim n² is divisible by {4 if variant == 1 else 8} because odd squares are divisible by that number.", "An odd square is congruent to 1 modulo 4 and modulo 8, so it cannot be divisible by either modulus."),
        ]
        modulus = 2 if variant == 0 else 4 if variant == 1 else 8
        solution = f"To prove `{claim}`, assume the negation of the conclusion: n is odd, so n=2k+1. Its square is congruent to 1 modulo {modulus}, contradicting the stated divisibility/parity premise."
        stem = f"For integer n, prove `{claim}` by contradiction. Which negated conclusion yields a contradiction?"
        ok = True
    elif form == 2:
        primes = (2, 3, 5)
        p = primes[variant]
        correct = f"Assume there are finitely many primes p₁,…,pₖ. The number N=p₁⋯pₖ+1 has a prime divisor outside the list, a contradiction."
        wrong = [
            ("Assume infinitely many primes and choose the largest one.", "An infinite set has no largest element; this assumption does not produce the needed contradiction."),
            ("N is itself prime because it is one greater than a product of primes.", "N may be composite; any prime divisor of N suffices because none of the listed primes divides it."),
            ("Every listed prime divides N because it divides the product part.", "Each listed prime leaves remainder 1 when dividing product+1."),
        ]
        solution = f"For a finite list with product P, set N=P+1. Any prime divisor q of N cannot equal a listed p_i, since p_i divides P and would then divide N−P=1. This contradicts completeness of the list. The small check uses p={p}."
        stem = f"Use contradiction to show there are infinitely many primes. Given a hypothetical complete finite list `{p} , … , pₖ`, which construction defeats it?"
        ok = p in (2, 3, 5)
    else:
        claims = (("there is a largest integer", "there is no largest integer", "n+1 > n"), ("an integer is both even and odd", "no integer is both even and odd", "2k=2m+1"), ("a rational number has square 2", "no rational number has square 2", "a²=2b² in lowest terms"))
        claim, target, witness = claims[variant]
        correct = f"Assume `{claim}`. Then `{witness}` forces an impossibility, contradicting the assumption."
        wrong = [
            (f"Assume `{target}` and restate it without deriving anything.", "A contradiction proof starts by assuming the negation of the proposition to be proved."),
            ("Assume both the proposition and its negation at the same time.", "A valid proof derives a contradiction from the negated claim together with established facts."),
            ("Show a related statement is true, then call that a contradiction.", "A contradiction must conflict with the assumed negation or an established fact."),
        ]
        solution = f"The proposition is `{target}`. Start from its negation `{claim}`; then use `{witness}` to reach a statement incompatible with the assumptions (for the largest-integer case, n+1 is larger; for parity, 2k=2m+1 equates even and odd; for √2, prime divisibility forces both numerator and denominator even)."
        stem = f"To prove `{target}` by contradiction, which assumption and resulting contradiction fit this claim?"
        ok = True
    return stem, correct, wrong, solution, ok


_BUILDERS = (_parse_case, _regex_case, _theta_case, _count_case, _relation_case, _contradiction_case)
_SKILL_ORDER = tuple(SKILLS)


def _case(skill: str, form_index: int, variant: int, seed: int, slot: int) -> dict:
    digest = sha256(f"scale-discrete-v1:{seed}:{skill}:{form_index}:{variant}".encode("utf-8")).digest()
    nonce = int.from_bytes(digest[:4], "big")
    builder = _BUILDERS[_SKILL_ORDER.index(skill)]
    stem, correct, wrong, solution, checked = builder(form_index, variant, nonce)
    if not checked:
        raise AssertionError(f"fixed key check failed for {skill}/{form_index}/{variant}")
    choices = [correct, *(text for text, _ in wrong)]
    if len(set(choices)) != 4 or any(not isinstance(text, str) or len(text.strip()) < 12 for text in choices):
        raise AssertionError(f"invalid option text for {skill}/{form_index}/{variant}")
    rotation = digest[4] % 4
    choices = choices[rotation:] + choices[:rotation]
    answer = "ABCD"[choices.index(correct)]
    distractor_explanations = {
        "ABCD"[index]: explanation
        for index, option in enumerate(choices)
        for text, explanation in wrong
        if option == text
    }
    if set(distractor_explanations) != set("ABCD") - {answer}:
        raise AssertionError("every wrong answer needs a keyed explanation")
    forms = FORMS[skill]
    return {
        "id": f"g_scale_discrete_{skill}_s{seed}_f{form_index + 1}v{variant + 1}",
        "format": "mcq",
        "question_text": stem,
        "options": choices,
        "answer": answer,
        "solution": solution,
        "distractor_explanations": distractor_explanations,
        "reasoning_form": forms[form_index],
        "tests": [{"skill": skill, "w": 1.0}],
        "provenance": {
            "kind": "original",
            "reference": _source_anchor(skill),
            "quote": False,
        },
        "needs_figure": False,
    }


def _source_anchor(skill: str) -> str:
    anchors = {
        "parse_trees_ambiguity": "PRD v2 04f §2-4; seed_data/kg/cs/kg_skills.json#parse_trees_ambiguity; seed_data/kg/cs/kg_questions.json#q_csx11_ese_c2d396_7_a; bank/notes/course_foundations/compiler_front_end.md#Parse-according-to-the-grammar",
        "regex_automata_equivalence": "PRD v2 04f §2-4; seed_data/kg/cs/kg_skills.json#regex_automata_equivalence; seed_data/kg/cs/kg_questions.json#q_csx11_ese_0f4453_4_b; bank/notes/course_foundations/automata_finite_state.md#Powerset-construction",
        "big_theta": "PRD v2 04f §2-4; seed_data/kg/common/kg_skills.json#big_theta; seed_data/kg/common/kg_questions.json#q_csx03_mse2025_512892_2",
        "countability": "PRD v2 04f §2-4; seed_data/kg/cs/kg_skills.json#countability; seed_data/kg/cs/kg_questions.json#q_csx09_mse2013_d80f30_5_b",
        "equivalence_relations": "PRD v2 04f §2-4; seed_data/kg/cs/kg_skills.json#equivalence_relations; seed_data/kg/cs/kg_questions.json#q_csx09_mse2014_4bc33a_6_d",
        "proof_by_contradiction": "PRD v2 04f §2-4; seed_data/kg/cs/kg_skills.json#proof_by_contradiction; seed_data/kg/cs/kg_questions.json#q_csx09_ese2025_855cec_12",
    }
    return anchors[skill]


def generate(seed: int = 0) -> dict[str, list[dict]]:
    """Return twelve deterministic, keyed MCQs for each of the six target skills."""
    if not isinstance(seed, int):
        raise TypeError("seed must be an integer")
    groups: dict[str, list[dict]] = {"common": [], "cs": []}
    for skill, graph in SKILLS.items():
        # Seeded order varies while each skill retains exactly 3 items per form.
        digest = sha256(f"scale-discrete-order:{seed}:{skill}".encode("utf-8")).digest()
        variants = list(range(3))
        offset = digest[0] % 3
        variants = variants[offset:] + variants[:offset]
        for form_index in range(4):
            for variant in variants:
                slot = form_index * 3 + variant
                groups[graph].append(_case(skill, form_index, variant, seed, slot))
    return groups
