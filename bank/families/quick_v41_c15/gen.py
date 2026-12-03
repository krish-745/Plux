"""Numeric quick checks for v41 chunk C15."""

from decimal import Decimal
from fractions import Fraction
from itertools import product

from bank.common import PARTS, write_items


FAMILY = "quick_v41_c15"
DATA = {
    "x_hugging_face_transformers": [
        (8, 16, 3), (12, 24, 2), (16, 32, 4),
    ],
    "x_iac_cloudformation": [
        ([2, 3, 1], 2), ([4, 1, 2], 3), ([3, 3, 2], 1),
    ],
    "x_iac_terraform": [
        (3, 2, 2), (4, 3, 1), (5, 2, 3),
    ],
    "x_impact_and_metrics": [
        (40, 50, 1), (24, 30, 0), (60, 75, 1),
    ],
    "x_implement_ml_from_scratch_linear_regression_k_means_attention": [
        ((1, 3, 5), (2, 6, 10)), ((0, 2, 4), (1, 5, 9)), ((2, 4, 6), (3, 7, 11)),
    ],
    "x_ios_swift": [
        (-17, 5), (23, 4), (-29, 6),
    ],
    "x_isolation_levels": [
        (5, 2, 1), (8, 3, 2), (10, 4, 3),
    ],
}


def _hf_primary(case):
    width, model_dim, layers = case
    # Three width-by-model_dim projection matrices per layer, with no biases.
    return layers * 3 * width * model_dim


def _hf_check(case):
    width, model_dim, layers = case
    matrices = [(width, model_dim) for _ in range(layers) for _ in "qkv"]
    return sum(rows * cols for rows, cols in matrices)


def _cloud_primary(case):
    counts, multiplier = case
    return sum(counts) * multiplier


def _cloud_check(case):
    counts, multiplier = case
    resources = [f"r{stack}-{index}" for stack, count in enumerate(counts) for index in range(count)]
    return sum(1 for _ in product(resources, range(multiplier)))


def _terraform_primary(case):
    subnet_count, per_subnet, extra = case
    return subnet_count * per_subnet + extra


def _terraform_check(case):
    subnet_count, per_subnet, extra = case
    resources = [(subnet, index) for subnet in range(subnet_count) for index in range(per_subnet)]
    return len(resources) + len(range(extra))


def _metric_primary(case):
    old, new, places = case
    return 100 * (new - old) / old


def _metric_check(case):
    old, new, places = case
    # Enumerate each one-percentage-point gain against the original baseline.
    return sum((Fraction(100, old) for _ in range(new - old)), Fraction(0))


def _linear_primary(case):
    xs, ys = case
    return (sum(y * x for x, y in zip(xs, ys)) - sum(xs) * sum(ys) / len(xs)) / (
        sum(x * x for x in xs) - sum(xs) ** 2 / len(xs)
    )


def _linear_check(case):
    xs, ys = case
    slopes = [(ys[j] - ys[i]) / (xs[j] - xs[i]) for i, j in product(range(len(xs)), repeat=2) if i < j]
    return slopes[0]


def _swift_primary(case):
    dividend, divisor = case
    quotient = abs(dividend) // abs(divisor)
    if (dividend < 0) != (divisor < 0):
        quotient = -quotient
    remainder = dividend - quotient * divisor
    return quotient * 10 + remainder


def _swift_check(case):
    dividend, divisor = case
    quotient = int(dividend / divisor)  # Swift integer division truncates toward zero.
    remainder = dividend - quotient * divisor
    return sum(quotient for _ in range(10)) + remainder


def _isolation_primary(case):
    initial_rows, concurrent_inserts, repeat_reads = case
    # READ COMMITTED: every statement sees commits completed before it starts.
    return sum(initial_rows + step * concurrent_inserts for step in range(repeat_reads))


def _isolation_check(case):
    initial_rows, concurrent_inserts, repeat_reads = case
    visible_rows = list(range(initial_rows))
    observed = []
    for index in range(repeat_reads):
        observed.append(len(visible_rows))
        if index + 1 < repeat_reads:
            visible_rows.extend(range(len(visible_rows), len(visible_rows) + concurrent_inserts))
    return sum(observed)


BUILDERS = {
    "x_hugging_face_transformers": (_hf_primary, _hf_check),
    "x_iac_cloudformation": (_cloud_primary, _cloud_check),
    "x_iac_terraform": (_terraform_primary, _terraform_check),
    "x_impact_and_metrics": (_metric_primary, _metric_check),
    "x_implement_ml_from_scratch_linear_regression_k_means_attention": (_linear_primary, _linear_check),
    "x_ios_swift": (_swift_primary, _swift_check),
    "x_isolation_levels": (_isolation_primary, _isolation_check),
}


def _details(skill, case):
    if skill == "x_hugging_face_transformers":
        width, dim, layers = case
        return (f"A transformer has {layers} layer(s), each with query, key, and value weight matrices of shape {width} by {dim}. Count weights only; there are no biases.",
                f"There are 3 matrices per layer, each with {width}×{dim} weights: 3×{layers}×{width}×{dim} = {3*layers*width*dim}.",
                "Identify the three projection matrices in each layer.", "Multiply the entries per matrix by the number of matrices.", 0)
    if skill == "x_iac_cloudformation":
        counts, multiplier = case
        listed = ", ".join(map(str, counts))
        return (f"A CloudFormation template has three resource groups with {listed} resource(s) respectively. Each resource is replicated into {multiplier} stack(s). How many resource instances are created in total?",
                f"The template declares {sum(counts)} resources across its groups. Replication gives {sum(counts)}×{multiplier} = {sum(counts)*multiplier} instances.",
                "Count each declared resource once before considering stack replication.", "Add the three group counts, then multiply by the number of stacks.", 0)
    if skill == "x_iac_terraform":
        subnets, per_subnet, extra = case
        return (f"A Terraform configuration creates {per_subnet} resource instance(s) for each of {subnets} subnets, plus {extra} separately declared instance(s). What is the total number of instances?",
                f"The subnet loop creates {subnets}×{per_subnet} = {subnets*per_subnet} instances. Adding {extra} gives {subnets*per_subnet+extra}.",
                "Evaluate the repeated resource once for every subnet.", "Multiply the subnet count by the per-subnet count, then add the separate instances.", 0)
    if skill == "x_impact_and_metrics":
        old, new, places = case
        result = _metric_primary(case)
        answer = f"{result:.{places}f}" if places else str(int(result))
        return (f"A product's conversion rate rises from {old}% to {new}%. What is the relative percentage increase? Use (new rate − old rate) ÷ old rate × 100.",
                f"Relative increase = ({new}−{old})÷{old}×100 = {result:.{places}f}%; this is relative to the old rate, not a percentage-point difference.",
                "Use the old rate as the denominator for relative increase.", "Subtract the rates first, divide by the old rate, and multiply by 100.", places, answer)
    if skill == "x_implement_ml_from_scratch_linear_regression_k_means_attention":
        xs, ys = case
        return (f"For one-feature linear regression with an intercept, the training points are {list(zip(xs, ys))}. What is the least-squares slope?",
                f"The points satisfy y=2x+{ys[0]-2*xs[0]} exactly; substituting them gives slope 2.",
                "Use the change in y divided by the change in x for two points on the fitted line.", "Compute the slope from the first two points, then check the third point lies on that line.", 0)
    if skill == "x_ios_swift":
        dividend, divisor = case
        q = int(dividend / divisor)
        r = dividend - q * divisor
        return (f"In Swift, evaluate `({dividend}) / ({divisor}) * 10 + ({dividend}) % ({divisor})` using Int arithmetic. Division truncates toward zero and the remainder has the dividend's sign; what integer results?",
                f"Swift gives quotient {q} and remainder {r}, since {dividend} = {divisor}×{q}+{r}. Then {q}×10+{r} = {q*10+r}.",
                "Swift Int division truncates toward zero, not toward negative infinity.", "Find q by truncating the quotient toward zero; the remainder is dividend−divisor×q.", 0)
    if skill == "x_isolation_levels":
        initial, inserts, reads = case
        observed = [initial + step * inserts for step in range(reads)]
        return (f"Under READ COMMITTED, transaction T runs {reads} SELECT COUNT(*) statements. Initially {initial} rows exist; before each later SELECT, another transaction commits {inserts} inserted row(s). What is the sum of T's returned counts?",
                f"Each statement sees commits completed before it starts, so the counts are {observed}; their sum is {' + '.join(map(str, observed))} = {sum(observed)}.",
                "READ COMMITTED takes a fresh committed view for each statement.", "List the row count at each SELECT, then add those counts.", 0)
    raise KeyError(skill)


def generate():
    items = []
    CASES = {}
    for skill, cases in DATA.items():
        primary, checker = BUILDERS[skill]
        for variant, case in enumerate(cases):
            result = primary(case)
            checked = checker(case)
            if result != checked:
                raise ValueError(f"{skill} builder/check mismatch: {case}: {result} != {checked}")
            details = _details(skill, case)
            prompt, solution, hint1, hint2, places, *custom_answer = details
            answer = custom_answer[0] if custom_answer else f"{result:.{places}f}" if places else str(int(result))
            tolerance = 0.5 * 10**-places if places else 0
            item_id = f"g_{FAMILY}_{skill}_{variant+1:02d}"
            item = {
                "id": item_id, "family": FAMILY, "question_text": prompt,
                "source_kind": "generated", "needs_figure": False,
                "checked_by": f"{primary.__name__} + independent {checker.__name__}",
                "key_receipt": {"method": checker.__name__, "value": str(checked)},
                "solution": solution, "hint": {"nudge": hint1, "step": hint2},
                "tests": [{"skill": skill, "w": 1.0}],
                "difficulty_parts": dict(zip(PARTS, (2, 2, 1, 1), strict=True)),
                "difficulty_raw": 6, "format": "numeric", "answer": answer,
                "answer_value": float(answer), "tolerance": tolerance,
            }
            if places:
                item["question_text"] += f" Enter the answer as a decimal rounded to {places} places."
            items.append(item)
            CASES[item_id] = (case, result, checked)
    return items, CASES


def generate_items():
    return generate()[0]


if __name__ == "__main__":
    write_items(FAMILY, generate_items())
