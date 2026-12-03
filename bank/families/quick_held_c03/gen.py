"""Deterministic numeric checks for the exact held prerequisites in bank v45."""

from collections import Counter, defaultdict
from fractions import Fraction
from itertools import count, pairwise, product
from math import log2

from bank.common import PARTS, write_items
from bank.families.quick_check import DECIMAL_INSTRUCTION, DECIMAL_TOLERANCE, Case, numeric_key

FAMILY = "quick_held_c03"


def id3_cases():
    for mixed in (3, 2, 1):
        pure = 4 - mixed
        groups = ((pure, 0), (mixed, mixed), (0, pure))
        gain = 1 - Fraction(2 * mixed, 8)
        samples = [(branch, label) for branch, counts in enumerate(groups)
                   for label, size in enumerate(counts) for _ in range(size)]
        branches = Counter(branch for branch, _ in samples)
        labels = Counter(label for _, label in samples)
        pairs = Counter(samples)
        # Average the per-example log-ratio P(label|branch) / P(label).
        measured = sum(log2(Fraction(pairs[branch, label], branches[branch]) /
                            Fraction(labels[label], len(samples))) for branch, label in samples)
        yield Case(
            f"An ID3 node has 4 positive and 4 negative examples. A candidate feature splits them into "
            f"three groups with (positive, negative) counts {groups}. What is the information gain in bits?",
            f"The parent entropy is 1 bit. The two pure groups have entropy 0, and the balanced group "
            f"has entropy 1 and weight {2 * mixed}/8.",
            gain, Fraction(measured / len(samples)), "per-example empirical information",
            "Compute entropy before and after the split using log base 2.",
            "Only the balanced child contributes to the weighted post-split entropy.",
        )


def countability_cases():
    for x, y in ((2, 3), (5, 1), (1, 6)):
        diagonal = x + y
        index = diagonal * (diagonal + 1) // 2 + y
        pairs = ((total - second, second) for total in count() for second in range(total + 1))
        listed_index = next(i for i, pair in enumerate(pairs) if pair == (x, y))
        yield Case(
            f"List pairs (x, y) of nonnegative integers by increasing x+y, then by increasing y within "
            f"each equal-sum group. Starting with (0, 0) at index 0, what is the index of ({x}, {y})?",
            f"The earlier groups have sizes 1 through {diagonal}. Within group {diagonal}, "
            f"the second coordinate {y} is its zero-based offset.",
            index, listed_index, "diagonal enumeration",
            "Give each group its own consecutive block of indices.",
            "Add the sizes of all previous groups, then the offset within this group.",
        )


def hill_climbing_cases():
    examples = ((2, (1, 4, 3, 7, 8, 6)), (3, (7, 8, 6, 3, 6, 4)), (2, (1, 4, 9, 5, 7)))
    for start, scores in examples:
        trace = [start]
        while True:
            current = trace[-1]
            adjacent = range(max(0, current - 1), min(len(scores), current + 2))
            best = max(adjacent, key=lambda state: (scores[state], -state))
            if scores[best] <= scores[current]:
                break
            trace.append(best)
        # A strict uphill walk cannot reverse: the previous score is smaller.
        left = scores[start - 1] if start else scores[start]
        right = scores[start + 1] if start + 1 < len(scores) else scores[start]
        direction = -1 if left >= right else 1
        path = range(start, -1 if direction < 0 else len(scores), direction)
        checked = next((a for a, b in pairwise(path) if scores[b] <= scores[a]), path[-1])
        yield Case(
            f"States 0 through {len(scores) - 1} have scores {scores} in index order. Start at state {start}. "
            "At each step move to the highest-scoring adjacent index only if it is strictly better. "
            "Break ties between improving moves by choosing the smaller index. At which state does the walk stop?",
            f"The visited indices are {trace}. The last index has no strictly better neighbor.",
            trace[-1], checked, "monotone path scan",
            "Compare the scores at the neighboring indices to the current score.",
            "Trace improving moves until neither neighbor beats the current score.",
        )


def pca_cases():
    for eigenvalues, kept in (((9, 5, 4, 2), 2), ((16, 3, 1), 1), ((11, 8, 6, 5, 5, 5), 3)):
        total = sum(eigenvalues)
        retained = sum(sorted(eigenvalues, reverse=True)[:kept])
        eigenvalues_ascending = sorted(eigenvalues)
        discarded = sum(value for index, value in enumerate(eigenvalues_ascending)
                        if index < len(eigenvalues) - kept)
        yield Case(
            f"A covariance matrix has eigenvalues {eigenvalues}. What percentage of total variance "
            f"does PCA retain when it keeps the {kept} largest components?",
            f"The retained variance is {retained} and total variance is {total}. Divide and multiply by 100.",
            Fraction(100 * retained, total), 100 - Fraction(100 * discarded, total),
            "complement of discarded variance",
            "Each component's variance is its covariance eigenvalue.",
            "Divide the sum of the kept eigenvalues by the sum of all eigenvalues.",
        )


def integer_program_cases():
    exercises = (
        ((3, 4, 5, 7), (5, 6, 8, 11), 10),
        ((2, 3, 6, 8), (4, 5, 9, 13), 9),
        ((2, 4, 5, 6), (3, 7, 9, 12), 8),
    )
    for weights, values, limit in exercises:
        best = [0] * (limit + 1)
        for weight, value in zip(weights, values, strict=True):
            for capacity in range(limit, weight - 1, -1):
                best[capacity] = max(best[capacity], best[capacity - weight] + value)
        feasible = [sum(value for value, use in zip(values, selection, strict=True) if use)
                    for selection in product((0, 1), repeat=len(weights))
                    if sum(weight for weight, use in zip(weights, selection, strict=True) if use) <= limit]
        yield Case(
            f"Four projects have costs {weights} and benefits {values} in matching order. "
            f"Choose each project zero or one time with a total cost at most {limit}. "
            "What is the maximum total benefit in the binary integer program?",
            f"Use one binary variable per project. The budget constrains the weighted sum of the variables. "
            f"Updating the best value for each capacity from {limit} down to the current cost enforces at most one use.",
            best[limit], max(feasible), "exhaustive binary assignments",
            "Each choice is a binary variable.",
            "Compare feasible choices by benefit after applying the total-cost constraint.",
        )


def primal_dual_cases():
    examples = ((2, 3, 12, 3, 6, 3), (3, 2, 16, 4, 9, 4), (2, 4, 18, 5, 7, 6))
    for a, b, budget, cap, c, d in examples:
        low, crossover = Fraction(d, b), Fraction(c, a)
        value = min(budget * u + cap * max(0, c - a * u) for u in (low, crossover))
        # With higher return per unit of the shared budget, x fills first in the primal.
        primal_y = Fraction(budget - a * cap, b)
        yield Case(
            f"The primal maximizes {c}x + {d}y subject to {a}x + {b}y <= {budget}, "
            f"x <= {cap}, and x, y >= 0. What is the minimum objective value of its LP dual?",
            f"For dual variables u and v the objective is {budget}u + {cap}v, with "
            f"u >= {low} and v >= max(0, {c} - {a}u). Evaluate at u={low} and u={crossover}.",
            value, c * cap + d * primal_y, "primal optimum by resource allocation",
            "Assign one nonnegative dual variable to each primal upper bound.",
            "Compare the dual objective at the lower endpoint and the kink where v reaches zero.",
        )


def access_control_cases():
    grants = {"reader": ("read",), "editor": ("read", "edit"), "auditor": ("read", "audit")}
    fixtures = (
        (("reader",), ("editor",), (("A", "read"), ("A", "edit"), ("B", "edit"), ("B", "audit"))),
        (("reader", "auditor"), (), (("A", "audit"), ("A", "edit"), ("B", "read"), ("B", "audit"))),
        (("editor", "auditor"), ("reader",), (("A", "audit"), ("A", "edit"), ("B", "read"), ("B", "edit"))),
    )
    for roles_a, roles_b, requests in fixtures:
        assigned = {"A": roles_a, "B": roles_b}
        allowed = sum(any(action in grants[role] for role in assigned[user]) for user, action in requests)
        permissions = {(user, action) for user, roles in assigned.items() for role in roles for action in grants[role]}
        yield Case(
            f"In an RBAC policy, reader grants read, editor grants read and edit, and auditor grants "
            f"read and audit. A has roles {list(roles_a)}. B has roles {list(roles_b)}. "
            f"A request is allowed exactly when one assigned role grants the action. How many requests "
            f"in {list(requests)} are allowed?",
            "Take the union of each user's role permissions. Count requests matching that user's permission set.",
            allowed, len(permissions.intersection(requests)), "effective-permission set intersection",
            "List each user's effective permissions.",
            "Allow a request if at least one of that user's roles grants its action.",
        )


def buffer_bounds_cases():
    for capacity, reserved, lengths in (
        (12, 1, (0, 10, 11, 12, 13)), (16, 2, (10, 14, 15, 16, 17)), (8, 1, (1, 6, 7, 8, 9, 10)),
    ):
        rejected = sum(length + reserved > capacity for length in lengths)
        acceptable_lengths = set(range(capacity - reserved + 1))
        yield Case(
            f"A checked copy targets a buffer of {capacity} bytes and reserves {reserved} bytes for a trailer. "
            f"For payload lengths {lengths} in bytes, how many requests must the length check reject to avoid "
            "writing beyond the buffer?",
            f"At most {capacity - reserved} bytes can belong to the payload. Count requests above that limit.",
            rejected, len(set(lengths).difference(acceptable_lengths)), "valid-length set enumeration",
            "Include the trailer in the required capacity.",
            "Equality fits. Reject only requests whose total exceeds capacity.",
        )


def ml_task_cases():
    # Each specification makes the target type explicit so no modelling judgement is required.
    exercises = (
        (("category", "continuous", "category", "unlabelled", "category"), "classification"),
        (("continuous", "category", "unlabelled", "continuous", "category"), "regression"),
        (("category", "continuous", "continuous", "unlabelled", "category"), "clustering"),
    )
    task_of = {"category": "classification", "continuous": "regression", "unlabelled": "clustering"}
    descriptions = {
        "category": "predict a categorical label",
        "continuous": "predict a continuous measurement",
        "unlabelled": "group unlabelled examples by similarity",
    }
    for targets, wanted in exercises:
        descriptions_in_order = ", ".join(f"({i}) {descriptions[target]}" for i, target in enumerate(targets, 1))
        task_counts = Counter(task_of[target] for target in targets)
        groups = defaultdict(set)
        for index, target in enumerate(targets, 1):
            groups[target].add(index)
        matching = next(label for label, task in task_of.items() if task == wanted)
        yield Case(
            f"Consider these five model specifications. {descriptions_in_order}. "
            f"How many of the five specifications describe {wanted} tasks?",
            f"Specifications {sorted(groups[matching])} match {wanted}. Count those specifications.",
            task_counts[wanted], len(groups[matching]), "specification grouping",
            "Look at whether the objective has a target and what kind it is.",
            "Categorical targets indicate classification, continuous targets regression, and grouping without targets clustering.",
        )


BUILDERS = {
    "access_control_models": access_control_cases,
    "buffer_overflow": buffer_bounds_cases,
    "countability": countability_cases,
    "decision_tree_id3": id3_cases,
    "dimensionality_reduction_intro": pca_cases,
    "hill_climbing": hill_climbing_cases,
    "ip_formulation": integer_program_cases,
    "ml_definition_tasks": ml_task_cases,
    "primal_dual": primal_dual_cases,
}


def generate():
    items = []
    for skill, build in BUILDERS.items():
        for index, case in enumerate(build(), 1):
            if case.result != case.checked:
                raise ValueError(f"{skill} variant {index}: {case.method} disagrees with the key")
            answer = numeric_key(case.result)
            decimal = "." in answer
            parts = dict(zip(PARTS, (2, 1, 1, 2), strict=True))
            items.append({
                "id": f"g_{FAMILY}_{skill}_{index:02d}", "family": FAMILY,
                "question_text": case.prompt + (DECIMAL_INSTRUCTION if decimal else ""),
                "source_kind": "generated", "needs_figure": False, "format": "numeric",
                "answer": answer, "answer_value": float(answer), "tolerance": DECIMAL_TOLERANCE if decimal else 0,
                "checked_by": case.method, "key_receipt": {"method": case.method, "value": numeric_key(case.checked)},
                "solution": f"{case.work} The result is {answer}.", "hint": {"nudge": case.nudge, "step": case.step},
                "tests": [{"skill": skill, "w": 1.0}], "difficulty_parts": parts, "difficulty_raw": sum(parts.values()),
            })
    return items


if __name__ == "__main__":
    print(write_items(FAMILY, generate()))
