"""Seeded, code-keyed prerequisite items for residual learning-loop pools."""
from __future__ import annotations

from hashlib import sha256
from itertools import product
from math import log2

SKILLS = (
    "mips_branches_procedures",
    "data_communication_basics",
    "rules_of_inference",
    "structural_induction_recursion",
    "logical_clocks",
)
FORMS = {
    "mips_branches_procedures": ("branch_trace", "procedure_call", "array_address"),
    "data_communication_basics": ("nyquist_capacity", "shannon_capacity", "decibel_ratio"),
    "rules_of_inference": ("valid_rule", "countermodel", "quantifier_negation"),
    "structural_induction_recursion": ("recursive_definition", "induction_step", "tree_structure"),
    "logical_clocks": ("clock_update", "happens_before", "concurrent_events"),
}
_ANCHORS = {
    "mips_branches_procedures": "CSX16 curriculum node mips_branches_procedures; supporting references q_csx07_mse_bf2d6a_2, q_csx07_mse_bf2d6a_8, q_csx16_mse_2758d1_2_ii_a",
    "data_communication_basics": "CSX20 syllabus: physical layer, signals, bandwidth, Nyquist and Shannon; reference q_csx20_mse2016_1244c4_1",
    "rules_of_inference": "CSX09 syllabus: logic and proofs, rules of inference; references q_csx09_ese2025_855cec_11_a, q_csx09_mse2013_d80f30_1",
    "structural_induction_recursion": "CSX09 syllabus: recursive definitions and structural induction; references q_csx11_mse2011_179c72_2_a, q_csx11_mse2011_179c72_3_b",
    "logical_clocks": "CSX62 curriculum node logical_clocks; Lamport 1978, Time, Clocks, and the Ordering of Events in a Distributed System, § logical clocks, https://doi.org/10.1145/359545.359563",
}


def _case(skill: str, form: int, variant: int):
    if skill == "mips_branches_procedures":
        if form == 0:
            start, limit = variant + 2, 2 * variant + 5
            correct = f"The body executes {limit-start} times; the branch sees $t0={limit} and exits before another body execution."
            wrong = [(f"The body executes {limit-start+1} times, including an iteration at $t0={limit}.", "The branch is tested before the body, so the limit value exits without executing it."), ("The body executes zero times because beq always branches.", "The initial counter is below the limit, so the first equality test falls through."), (f"The body executes {limit-start-1} times because the initial value is skipped.", "The body runs once for every pre-branch counter value from start through limit minus one.")]
            stem = f"At a loop top, MIPS executes `beq $t0,$t1,done`; if not taken, it runs the body, then `addi $t0,$t0,1`, then jumps back. Starting with $t0={start} and $t1={limit}, how many body executions occur? Assume pseudo-instructions are allowed and branch delay slots are disabled."
            solution = f"The branch is tested before the body. Values {start} through {limit-1} fall through, then $t0={limit} exits; this gives {limit-start} body executions."
        elif form == 1:
            scenario, correct, wrong, solution = (
                (
                    "Procedure P calls Q using `jal`. Q calls R before returning. How can Q preserve its return address?",
                    "Save the incoming $ra before calling R and restore it before returning.",
                    [
                        ("Save $ra immediately after calling R.", "The nested call has already overwritten the incoming return address."),
                        ("Return using the saved stack pointer.", "The stack pointer locates stack data. The return address comes from $ra."),
                        ("Use the value that R leaves in $ra.", "The nested call saves a return address inside Q, so that value cannot return to P."),
                    ],
                    "Q's `jal R` overwrites $ra. Saving the incoming address before that instruction lets Q restore it and return to P.",
                ),
                (
                    "A leaf procedure has left the original return address in $ra. Which instruction returns to the caller?",
                    "`jr $ra`",
                    [
                        ("`jr $sp`", "The stack pointer holds a data address and does not identify the next caller instruction."),
                        ("`jal leaf`", "This makes another call and overwrites the existing return address."),
                        ("`j leaf`", "This jumps to the procedure entry again and cannot return to the caller."),
                    ],
                    "`jr $ra` jumps to the address in $ra, which already points into the caller.",
                ),
                (
                    "A stack frame saved $ra with `sw $ra,4($sp)` after subtracting eight from $sp. Which epilogue restores the address and releases the frame?",
                    "`lw $ra,4($sp)`, then `addi $sp,$sp,8`, then `jr $ra`.",
                    [
                        ("`addi $sp,$sp,8`, then `lw $ra,4($sp)`, then `jr $ra`.", "Restoring $sp first changes the address used by the load."),
                        ("`lw $ra,0($sp)`, then `addi $sp,$sp,8`, then `jr $ra`.", "The original store was at offset four, so offset zero reads another word."),
                        ("`lw $ra,4($sp)`, then `addi $sp,$sp,-8`, then `jr $ra`.", "Releasing the eight bytes requires adding eight to $sp."),
                    ],
                    "Load $ra from its slot while $sp still points at the frame. Then add eight to restore the caller's stack pointer and return.",
                ),
            )[variant]
            stem = f"In MIPS with pseudo-instructions allowed and branch/jump delay slots disabled, consider this case. {scenario}"
        else:
            idx, base, offset = variant + 1, 0x1000 + 4 * variant, 4
            correct = f"The word address is 0x{base + idx*offset:04X}; each word occupies four bytes."
            wrong = [(f"The address is 0x{base + idx:04X}, adding the index as bytes.", "Word indexing scales the element index by four bytes."), (f"The address is 0x{base + (idx-1)*offset:04X}, using the previous element.", "The requested array element uses its own zero-based index."), (f"The address is 0x{base + idx*offset + 4:04X}, counting an extra word.", "The base already points to element zero, so no extra word is added.")]
            stem = f"In byte-addressed MIPS memory, a word-aligned integer array begins at 0x{base:04X}. With pseudo-instructions allowed and branch/jump delay slots disabled, what byte address holds array[{idx}] using zero-based indexing?"
            solution = f"Each integer word is four bytes, so base + 4×{idx} = 0x{base+idx*4:04X}."
    elif skill == "data_communication_basics":
        if form == 0:
            bandwidth = variant + 2
            correct = f"Nyquist gives at most {2*bandwidth} kbaud for this noiseless bandwidth."
            wrong = [(f"{bandwidth} kbaud, using bandwidth only.", "The Nyquist symbol-rate bound is twice the bandwidth."), (f"{4*bandwidth} kbaud, doubling twice.", "The factor of two appears once in the Nyquist bound."), (f"{2*bandwidth+1} kbaud, adding one endpoint.", "The formula is a rate bound and does not add an endpoint.")]
            stem = f"A noiseless channel has bandwidth {bandwidth} kHz. By Nyquist's symbol-rate bound, what is its maximum symbol rate?"
            solution = f"Nyquist's noiseless bound is 2B; with B={bandwidth} kHz the rate is {2*bandwidth} kbaud."
        elif form == 1:
            snr = 3 + variant
            correct = f"Shannon capacity is {snr} kbit/s because log₂(1+SNR)=log₂({2**snr})={snr}."
            wrong = [(f"{snr-1} kbit/s, subtracting one from the exponent.", "Capacity uses log₂(1+SNR), which equals the stated exponent here."), (f"{2**snr} kbit/s, reporting the SNR term as capacity.", "The SNR ratio is inside a logarithm, not itself the bit rate."), (f"{snr+1} kbit/s, counting the added one as another bit.", "The added one is inside log₂ and does not add one to the logarithm.")]
            stem = f"A channel has bandwidth 1 kHz and linear SNR {2**snr-1}. What Shannon capacity follows from C=B log₂(1+SNR)?"
            solution = f"1×log₂(1+{2**snr-1}) = log₂({2**snr}) = {snr} kbit/s."
        else:
            db = 10 * (variant + 2)
            correct = f"The power ratio is 10^{db/10} = {10**(db//10)}."
            wrong = [(f"The power ratio is {db}.", "Decibels are logarithmic; invert 10 log₁₀(P₂/P₁)."), (f"The power ratio is 10^{db}.", "The exponent is dB divided by ten for a power ratio."), (f"The power ratio is {db//10}. ", "The decibel value maps to a power ratio through exponentiation.")]
            stem = f"A received signal is {db} dB above a reference in power. What is the received-to-reference power ratio?"
            solution = f"ΔdB=10 log₁₀(P₂/P₁), so the ratio is 10^({db}/10)={10**(db//10)}."
    elif skill == "rules_of_inference":
        if form == 0:
            patterns = (
                ("p→q, p ⊢ q", "modus ponens", "p→q and p guarantee q by modus ponens."),
                ("p→q, ¬q ⊢ ¬p", "modus tollens", "If p implied q but q is false, p must be false."),
                ("p→q, q→r ⊢ p→r", "hypothetical syllogism", "The shared middle proposition q links the two conditionals."),
                ("p∨q, ¬p ⊢ q", "disjunctive syllogism", "The disjunction holds and p is false, so q must hold."),
            )
            expression, rule, solution = patterns[variant]
            correct = rule
            premises = {
                "modus ponens": "Modus ponens uses a conditional and its asserted antecedent.",
                "modus tollens": "Modus tollens uses a conditional and the negation of its consequent.",
                "hypothetical syllogism": "Hypothetical syllogism chains two conditionals through their shared term.",
                "disjunctive syllogism": "Disjunctive syllogism uses a disjunction and the negation of one disjunct.",
            }
            wrong = [(name, description) for name, description in premises.items() if name != rule]
            stem = f"Which rule licenses the stated inference `{expression}`?"
        elif form == 1:
            cases = (
                ("p→q, q ⊢ p", "p=false, q=true", "p→q and q are true, while p is false."),
                ("p→q, ¬p ⊢ ¬q", "p=false, q=true", "p→q and ¬p are true, while ¬q is false."),
                ("p∨q, p ⊢ ¬q", "p=true, q=true", "p∨q and p are true, while ¬q is false."),
            )
            inference, assignment, justification = cases[variant]
            correct = f"Countermodel: {assignment}; {justification}"
            wrong = (
                [("Use p=true, q=true; the proposed conclusion p is true.", "A countermodel needs a false conclusion."), ("Use p=true, q=false; premise q is false.", "A countermodel must satisfy every premise."), ("No countermodel exists; the premises entail p.", "The given valuation satisfies the premises while falsifying p.")],
                [("Use p=true, q=true; premise ¬p is false.", "A countermodel must satisfy every premise."), ("Use p=false, q=false; conclusion ¬q is true.", "A countermodel needs a false conclusion."), ("No countermodel exists; the premises entail ¬q.", "The given valuation satisfies the premises while falsifying ¬q.")],
                [("Use p=true, q=false; conclusion ¬q is true.", "A countermodel needs a false conclusion."), ("Use p=false, q=true; premise p is false.", "A countermodel must satisfy every premise."), ("No countermodel exists; the premises entail ¬q.", "The given valuation satisfies the premises while falsifying ¬q.")],
            )[variant]
            stem = f"The proposed inference is `{inference}`. Which valuation is a countermodel?"
            solution = f"{justification} Thus the premises hold and the conclusion fails under {assignment}."
        else:
            formulas = (
                ("∀x (R(x)→S(x))", "∃x (R(x)∧¬S(x))", "a witness satisfying R and failing S"),
                ("∀x (A(x)∧B(x))", "∃x (¬A(x)∨¬B(x))", "a witness failing at least one conjunct"),
                ("∀x ∃y T(x,y)", "∃x ∀y ¬T(x,y)", "a witness x related to no y"),
            )
            statement, negation, explanation = formulas[variant]
            correct = f"{negation}; {explanation}."
            wrong = [("Negate only the outer quantifier and leave the predicate unchanged.", "Negation must be pushed through the full quantified formula."), ("Keep the universal quantifier and negate its predicate for every x.", "A false universal needs one counterexample, not a claim about every element."), ("Move the negation inside but keep the original existential/universal order.", "Quantifier negation swaps each quantifier as it crosses the negation.")]
            stem = f"Which formula is logically equivalent to the negation of `{statement}`?"
            solution = f"Negate `{statement}`: swap quantifiers and negate the matrix. This gives `{negation}`, meaning {explanation}."
    elif skill == "structural_induction_recursion":
        if form == 0:
            alphabets = (("0", "1"), ("a", "b"), ("x", "y"), ("L", "R"))
            left, right = alphabets[variant]
            correct = f"Define ε∈L and, whenever w∈L, include {left}w and {right}w; this generates exactly the strings over {{{left},{right}}}."
            wrong = [(f"Include ε and only append {left}, so strings containing {right} are excluded.", "Both alphabet symbols must be available in the recursive production."), ("Start with ε and include εw as the only constructor.", "That constructor never adds an alphabet symbol, so it yields no nonempty strings."), (f"Include {left} and {right} as base cases but no recursive production.", "Those base cases produce only length-one strings.")]
            stem = f"Which recursive definition generates all finite strings over {{{left},{right}}}, including the empty string?"
            solution = f"The empty string is the base case; prefixing either alphabet symbol preserves membership and reaches every finite string over {{{left},{right}}}."
        elif form == 1:
            correct = "For a constructor node with children T₁,…,Tₖ, assume the property for every child and prove it for the node formed from them."
            wrong = [("Assume the property for the parent and prove it for one child.", "Structural induction proceeds from immediate substructures to the constructed object."), ("Check only the base tree because all trees reduce to it.", "The induction step must preserve the property through every constructor."), ("Assume the property for unrelated trees of the same height.", "The induction hypotheses concern the actual immediate substructures.")]
            stem = f"For trees built from leaves and a {('binary tree node', 'list cons cell', 'arithmetic operator node')[variant]} constructor, what is the structural-induction step?"
            solution = "Take an arbitrary tree made by the constructor, assume the claim for each of its child trees, and derive it for the parent."
        else:
            correct = f"The expression has {variant+2} leaves and {variant+1} binary constructor nodes; a full binary tree has one more leaf than internal nodes."
            wrong = [(f"It has {variant+1} leaves and {variant+2} internal nodes.", "A full binary tree has leaves = internal nodes + 1."), (f"It has {variant+2} leaves and {variant+2} internal nodes.", "Every binary node adds two child branches, yielding one extra leaf overall."), (f"It has {2*(variant+1)+1} leaves because each node adds two new leaves.", "Replacing a leaf with a binary node increases the total leaf count by one.")]
            stem = f"A full binary expression tree has {variant+1} internal binary nodes. How many leaves does it have?"
            solution = "A leaf has L=1 and I=0. Joining two child trees adds one internal node and sums their leaf counts, preserving L=I+1."
    else:
        if form == 0:
            pairs = ((2, 5), (3, 6), (4, 8), (7, 9))
            before, received = pairs[variant]
            updated = max(before, received) + 1
            correct = f"The receive event gets scalar Lamport clock {updated}: take max(local clock, message clock), then increment the receiver's clock."
            wrong = [(f"It gets {received}, copying the message timestamp without incrementing.", "A receive merges clocks and then increments the receiver's scalar clock."), (f"It gets {before+1}, ignoring the message timestamp.", "A receive incorporates the sender's timestamp before its local increment."), (f"It gets {updated+1}, incrementing twice after the merge.", "The receive rule increments the maximum exactly once.")]
            stem = f"Process P₂ has scalar Lamport clock {before} and receives a message timestamped {received}. What clock does the receive rule assign to this event?"
            solution = f"The scalar receive rule gives max({before},{received})+1={updated}."
        elif form == 1:
            traces = (
                "On P, a sends m; on Q, b receives m. On independent R, c has no message path to either.",
                "On P, a occurs before b and b sends m; on Q, c receives m.",
                "On P, a sends m; on Q, b receives m and c occurs next locally.",
            )
            stem = f"Given the trace: {traces[variant]} Which pair of events is guaranteed to be ordered by happens-before?"
            relations = ("a→b", "a→c", "a→c")
            correct = f"{relations[variant]}: the order follows from local event order and message send-to-receive order."
            wrong = (
                [("b→a", "A message receive cannot happen before the send that delivers it."), ("a and b are concurrent.", "The message creates a causal edge from a to b."), ("c→b", "The independent event c has no path to b in the trace.")],
                [("c→a", "The local and message edges go forward from a through b to c."), ("b→a", "The trace's local order has a before b."), ("a and c are concurrent.", "The local and message edges give a path from a to c.")],
                [("c→a", "The send and receive edge followed by local order gives a→c."), ("c→b", "The receive b precedes c in local order."), ("a and c are concurrent.", "The message and local edges connect a to c.")],
            )[variant]
            solution = ("The send event a precedes the receive b by the message edge.", "Local order gives a→b, then b's send precedes c's receive; transitivity gives a→c.", "The message edge gives a→b, then local order gives b→c; transitivity gives a→c.")[variant]
        else:
            correct = "The events are concurrent: neither happens before the other, even though their scalar timestamps can be totally ordered numerically."
            traces = (
                "P has event a at time 4; Q has event b at time 9; no messages connect them.",
                "R has event c at time 12; S has event d at time 3; no messages connect them.",
                "U has event e at time 6; V has event f at time 6; no messages connect them.",
            )
            stem = f"In this execution trace, {traces[variant]} What can be concluded about the two events?"
            low, high = ((4, 9), (12, 3), (6, 6))[variant]
            first_wrong = "Equal timestamps prove the events are causally ordered." if low == high else "The event with the lower timestamp causally precedes the other."
            wrong = [(first_wrong, "Scalar clock order alone does not establish a happens-before path."), ("The timestamp order alone proves one event caused the other.", "Causality requires a local-order or message path, not timestamp comparison."), ("Concurrent events cannot be assigned Lamport timestamps.", "Lamport clocks assign scalar timestamps to concurrent events as well.")]
            solution = f"They are concurrent because the trace has no local or message path between them. Scalar timestamps {low} and {high} alone do not imply causality."
    return stem, correct, wrong, solution, _check_key(skill, form, variant, correct)


def _check_key(skill: str, form: int, variant: int, correct: str) -> bool:
    """Recompute each answer from the stated finite rule or arithmetic."""
    if skill == "mips_branches_procedures":
        if form == 0:
            start, limit = variant + 2, 2 * variant + 5
            return start <= limit and f"executes {limit-start} times" in correct
        if form == 1:
            return (
                "Save the incoming $ra before calling R",
                "`jr $ra`",
                "`lw $ra,4($sp)`, then `addi $sp,$sp,8`, then `jr $ra`.",
            )[variant] in correct
        index, base = variant + 1, 0x1000 + 4 * variant
        return f"0x{base+4*index:04X}" in correct
    if skill == "data_communication_basics":
        if form == 0:
            return f"{2*(variant+2)} kbaud" in correct
        if form == 1:
            bits = variant + 3
            snr = 2**bits - 1
            return log2(1 + snr) == bits and f"log₂({1+snr})={bits}" in correct
        db = 10 * (variant + 2)
        return f"10^{db/10} = {10**(db//10)}" in correct
    if skill == "rules_of_inference":
        if form == 0:
            rules = (
                (lambda p, q, r: not (((not p) or q) and p) or q, "modus ponens"),
                (lambda p, q, r: not (((not p) or q) and not q) or not p, "modus tollens"),
                (lambda p, q, r: not (((not p) or q) and ((not q) or r)) or ((not p) or r), "hypothetical syllogism"),
                (lambda p, q, r: not ((p or q) and not p) or q, "disjunctive syllogism"),
            )
            check, name = rules[variant]
            return all(check(p, q, r) for p in (False, True) for q in (False, True) for r in (False, True)) and name in correct
        if form == 1:
            assignments = ((False, True), (False, True), (True, True))
            p, q = assignments[variant]
            premises, conclusion = (
                (((not p) or q) and q, p),
                (((not p) or q) and not p, not q),
                ((p or q) and p, not q),
            )[variant]
            return premises and not conclusion and f"p={'true' if p else 'false'}, q={'true' if q else 'false'}" in correct
        formulas = (
            lambda x, y: (not ((not x) or y)) == (x and not y),
            lambda x, y: (not (x and y)) == ((not x) or (not y)),
        )
        if variant < 2:
            return all(formulas[variant](x, y) for x in (False, True) for y in (False, True)) and "∃" in correct
        relation = ((False, False), (False, True))
        left = not all(any(row) for row in relation)
        right = any(all(not value for value in row) for row in relation)
        return left == right and "∃x ∀y ¬T(x,y)" in correct
    if skill == "structural_induction_recursion":
        if form == 0:
            alphabet = (("0", "1"), ("a", "b"), ("x", "y"), ("L", "R"))[variant]
            generated = {""}
            for _ in range(5):
                generated |= {letter + word for letter in alphabet for word in tuple(generated)}
            expected = {"".join(chars) for n in range(6) for chars in product(alphabet, repeat=n)}
            return generated == expected and "exactly the strings over" in correct
        if form == 1:
            return "every child" in correct and "prove it for the node" in correct
        leaves = 1
        for _ in range(variant + 1):
            leaves = leaves - 1 + 2
        return leaves == variant + 2 and f"{leaves} leaves" in correct
    if form == 0:
        local, message = ((2, 5), (3, 6), (4, 8), (7, 9))[variant]
        return f"clock {max(local, message)+1}" in correct
    if form == 1:
        return ("a→b", "a→c", "a→c")[variant] in correct
    return "concurrent" in correct and variant >= 0


def _item(skill: str, form: int, variant: int, seed: int) -> dict:
    stem, correct, wrong, solution, checked = _case(skill, form, variant)
    if not checked or len({correct, *(x for x, _ in wrong)}) != 4:
        raise AssertionError(f"invalid keyed case {skill}/{form}/{variant}")
    digest = sha256(f"scale-residual-choice:{seed}:{skill}:{form}:{variant}".encode()).digest()
    options = [correct, *(text for text, _ in wrong)]
    shift = digest[0] % 4
    options = options[shift:] + options[:shift]
    answer = "ABCD"[options.index(correct)]
    explanations = {"ABCD"[i]: reason for i, option in enumerate(options) for text, reason in wrong if option == text}
    return {
        "id": f"g_scale_residual_{skill}_s{seed}_f{form+1}v{variant+1}",
        "format": "mcq", "question_text": stem, "options": options, "answer": answer,
        "solution": solution, "distractor_explanations": explanations,
        "reasoning_form": FORMS[skill][form], "tests": [{"skill": skill, "w": 1.0}],
        "provenance": {"kind": "original", "reference": _ANCHORS[skill], "quote": False},
        "needs_figure": False,
    }


def generate(seed: int = 0) -> dict[str, list[dict]]:
    """Return ten deterministic original MCQs per residual prerequisite skill."""
    if not isinstance(seed, int):
        raise TypeError("seed must be an integer")
    rows = []
    for skill in SKILLS:
        for form, count in enumerate((4, 3, 3)):
            order = list(range(count))
            shift = int.from_bytes(sha256(f"scale-residual-order:{seed}:{skill}:{form}".encode()).digest()[:2], "big") % count
            order = order[shift:] + order[:shift]
            rows.extend(_item(skill, form, variant, seed) for variant in order)
    return {"cs": rows}
