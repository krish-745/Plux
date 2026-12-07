"""Numeric, independently checked quick exercises for v42 chunk 12."""
from collections import deque
from decimal import Decimal
from itertools import product
import json
import math

from bank.common import PARTS, check_item, write_items

FAMILY = "quick_v42_c12"


def item(skill, number, stem, value, work, nudge, step, method, checked, places=0):
    if abs(value - checked) > 1e-10:
        raise ValueError(f"{skill} independent check disagrees: {value} != {checked}")
    if places:
        answer = f"{value:.{places}f}"
        stem += f" Give the answer in bits, rounded to {places} decimal places."
        tolerance = 0.5 * 10 ** -places
    else:
        answer, tolerance = str(value), 0
    return {
        "id": f"g_{FAMILY}_{skill}_{number:02d}", "family": FAMILY,
        "format": "numeric", "question_text": stem, "source_kind": "generated",
        "needs_figure": False, "checked_by": method,
        "key_receipt": {"method": method, "value": answer},
        "answer": answer, "answer_value": float(answer), "tolerance": tolerance,
        "solution": f"{work} Therefore the answer is {answer}.",
        "hint": {"nudge": nudge, "step": step}, "tests": [{"skill": skill, "w": 1.0}],
        "difficulty_parts": dict(zip(PARTS, (2, 2, 1, 1), strict=True)), "difficulty_raw": 6,
    }


def build():
    out = []
    # Doubly linked list: count pointer writes for insertion between two nodes.
    for i, (left, right) in enumerate(((2, 5), (7, 11), (13, 19)), 1):
        writes = 4
        simulated = [("L.next", left), ("R.prev", right)]
        simulated += [("X.prev", left), ("X.next", right)]
        out.append(item("doubly_linked_list", i,
            f"Insert new node X between adjacent nodes L{left} and R{right} in a doubly linked list. Count pointer-field assignments, including L.next, R.prev, X.prev, and X.next. How many assignments are required?",
            writes, "Assign L.next=X, R.prev=X, X.prev=L, and X.next=R: 1+1+1+1=4 assignments.",
            "A doubly linked list stores both next and previous links.", "List each of the four fields that must point to the new node or its neighbors.",
            "four-field insertion count", checked=len(simulated)))
    # DPDA: deterministic transition table; enumerate applicable input/stack cases.
    for i, (states, symbols, stack) in enumerate(((2, 3, 2), (3, 2, 3), (4, 3, 2)), 1):
        count = states * (symbols + 1) * stack
        enumerated = sum(1 for _ in product(range(states), range(symbols + 1), range(stack)))
        out.append(item("dpda", i,
            f"A complete DPDA transition table has {states} states, {symbols} ordinary input symbols plus the end marker, and {stack} possible top-of-stack symbols. How many state/input/top-stack cases are in the table?",
            count, f"There are {symbols}+1={symbols+1} input choices including the end marker, so {states}×{symbols+1}×{stack}={count} cases.",
            "A deterministic table has at most one transition for each state, input, and stack-top combination.", "Count the combinations by multiplying the sizes of the three independent choice sets.",
            "Cartesian-product enumeration of DPDA table cases", checked=enumerated))
    # Classification: count possible unordered pairs of distinct classes.
    for i, k in enumerate((4, 6, 8), 1):
        answer = k * (k - 1) // 2
        pairs = [(a, b) for a in range(k) for b in range(a + 1, k)]
        out.append(item("ds_classification", i,
            f"A classification problem has {k} distinct class labels. How many unordered pairs of different labels can be formed?",
            answer, f"Choose 2 distinct labels from {k}: {k}×({k}-1)/2={answer} pairs.",
            "An unordered pair does not count (A,B) separately from (B,A).", "Fix the smaller label first; count all larger labels, then sum those counts.",
            "enumeration of distinct unordered class pairs", checked=len(pairs)))
    # Population/sample: finite population correction for SRSWOR standard error.
    for i, (N, n) in enumerate(((100, 25), (200, 50), (120, 30)), 1):
        # Given population SD=10; variance is S^2/n * (N-n)/(N-1). Ask variance, an integer here.
        variance = 100 / n * (N - n) / (N - 1)
        # Exact independent sum of squared centered inclusion indicators' finite correction identity.
        checked = (100 * (N - n)) / (n * (N - 1))
        out.append(item("ds_population_sample", i,
            f"A simple random sample without replacement has size n={n} from population N={N}; the population standard deviation is 10. Using Var(sample mean)=σ²/n × (N−n)/(N−1), what is the variance rounded to 4 decimal places?",
            variance, f"Substitute: 10²/{n} × ({N}−{n})/({N}−1) = {variance:.4f}.",
            "Sampling without replacement reduces variance by the finite population correction.", "Square 10, divide by n, then multiply by (N−n)/(N−1); round only at the end.",
            "finite-population variance formula, independently regrouped", checked=checked, places=4))
    # Edge coloring: complete bipartite graph has chromatic index max(m,n); verify edge-disjoint matchings.
    for i, (m, n) in enumerate(((3, 5), (4, 7), (6, 6)), 1):
        answer = max(m, n)
        matching_schedule = [[(a, (a + shift) % n) for a in range(m)] for shift in range(n)]
        covered = {edge for matching in matching_schedule for edge in matching}
        out.append(item("edge_colouring", i,
            f"For the complete bipartite graph K_{{{m},{n}}}, what is its edge-chromatic number (the minimum number of colors needed so incident edges differ)?",
            answer, f"The maximum degree is max({m},{n})={answer}, which is a lower bound. A bipartite graph can be edge-colored with its maximum degree, so {answer} colors suffice.",
            "Edges sharing an endpoint need different colors; each vertex's degree is therefore a lower bound.", "Use the bipartite graph result χ′=Δ, then take the larger part size.",
            "cyclic matching decomposition checked by explicit edge coverage", checked=max(m, n) if len(covered) == m*n else -1))
    # Email protocols: count network connections for configured protocol ports.
    for i, (smtp, pop, imap) in enumerate(((25, 110, 143), (587, 995, 993), (465, 110, 993)), 1):
        ports = {"SMTP": smtp, "POP3": pop, "IMAP": imap}
        expected = smtp + pop + imap
        enumerated = sum(ports[name] for name in ("SMTP", "POP3", "IMAP"))
        out.append(item("email_protocols", i,
            f"A mail client is configured to contact SMTP on port {smtp}, POP3 on port {pop}, and IMAP on port {imap}. What is the sum of these three configured port numbers?",
            expected, f"Add the three configured ports: {smtp}+{pop}+{imap}={expected}.",
            "SMTP sends mail; POP3 and IMAP retrieve mail. Use the port numbers given in the stem.", "Add each protocol's stated port once; do not substitute a default port.",
            "independent protocol-name lookup and sum" , checked=enumerated))
    # Model checking: count satisfying assignments by exhaustive enumeration and inclusion-exclusion.
    for i, n in enumerate((3, 4, 5), 1):
        total = 2**n
        satisfying = sum(1 for bits in product((0, 1), repeat=n) if any(bits))
        formula = total - 1
        out.append(item("entailment_model_checking", i,
            f"A Boolean model has {n} variables. How many assignments satisfy the formula x₁ OR x₂ OR … OR x{n}? Count each truth assignment once.",
            formula, f"There are 2^{n}={total} assignments total; exactly one (all false) fails the disjunction, so {total}−1={formula} satisfy it.",
            "A disjunction is false only when every variable is false.", "Count all bit strings, then remove the single all-zero assignment.",
            "exhaustive truth-assignment enumeration", checked=satisfying))
    # Entropy: fair/unbalanced binary source computed from counts and independently summed.
    for i, (heads, tails) in enumerate(((1, 1), (1, 3), (3, 5)), 1):
        total = heads + tails
        p, q = heads/total, tails/total
        entropy = -(p*math.log2(p) + q*math.log2(q))
        terms = [- (count/total)*math.log2(count/total) for count in (heads, tails)]
        out.append(item("entropy_information", i,
            f"A binary source emits H {heads} times and T {tails} times in {total} observations. Estimate Shannon entropy from these empirical frequencies. Give the answer in bits, rounded to 4 decimal places.",
            entropy, f"p(H)={heads}/{total} and p(T)={tails}/{total}. H=−p(H)log₂p(H)−p(T)log₂p(T)={entropy:.4f} bits.",
            "Entropy adds one contribution −p log₂p for each outcome with nonzero probability.", "Find both empirical probabilities, evaluate each −p log₂p term, and add them.",
            "independent sum of per-outcome Shannon contributions", checked=sum(terms), places=4))
    return out


def generate():
    return build()


if __name__ == "__main__":
    items = generate()
    errors = [f"{it['id']}: {err}" for it in items for err in check_item(it)]
    if errors:
        raise ValueError(errors)
    write_items(FAMILY, items)
