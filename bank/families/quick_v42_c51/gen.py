"""Numeric quick checks for bank v42 chunk 51."""

from decimal import Decimal, ROUND_HALF_UP
from fractions import Fraction
from itertools import permutations

from bank.common import PARTS, write_items


FAMILY = "quick_v42_c51"
UNITS = (
    "second_order_taylor_view",
    "selection_operators",
    "simulating_distributions",
    "sn_data_bias",
    "spark_mllib",
    "stochastic_block_model",
    "total_unimodularity",
    "ts_imputation",
)
PLACES = 3
TOLERANCE = 0.0005


def _format(value, places=0):
    value = Fraction(value)
    if places == 0:
        if value.denominator != 1:
            raise ValueError(f"non-integer answer needs decimal places: {value}")
        return str(value.numerator)
    quantum = Decimal(1).scaleb(-places)
    with __import__("decimal").localcontext() as context:
        context.prec = 40
        decimal = Decimal(value.numerator) / Decimal(value.denominator)
        return format(decimal.quantize(quantum, rounding=ROUND_HALF_UP), f".{places}f")


def _item(unit, number, stem, result, checked, solution, hint1, hint2, places=0):
    if Fraction(result) != Fraction(checked):
        raise ValueError(f"{unit} builder disagrees: {result} != {checked}")
    key = _format(result, places)
    item = {
        "id": f"g_{FAMILY}_{unit}_{number:02d}",
        "family": FAMILY,
        "question_text": stem + (f" Enter the answer as a decimal rounded to {places} places." if places else ""),
        "source_kind": "generated",
        "needs_figure": False,
        "checked_by": solution.split(" Independent check: ", 1)[1],
        "key_receipt": {"method": solution.split(" Independent check: ", 1)[1], "value": str(checked)},
        "solution": solution,
        "hint": {"nudge": hint1, "step": hint2},
        "tests": [{"skill": unit, "w": 1.0}],
        "difficulty_parts": dict(zip(PARTS, (2, 2, 2, 2), strict=True)),
        "difficulty_raw": 8,
        "format": "numeric",
        "answer": key,
        "answer_value": float(key),
        "tolerance": TOLERANCE if places else 0,
    }
    return item


def _taylor():
    cases = [
        ((2, -1), (3, 2), ((4, 1), (1, 6)), (1, 2)),
        ((-2, 5), (1, -3), ((2, -2), (-2, 8)), (3, -1)),
        ((1, 4), (-2, 1), ((6, 3), (3, 2)), (-1, 2)),
    ]
    for i, (base, grad, hess, delta) in enumerate(cases, 1):
        value = Fraction(base[0]) + Fraction(base[1], 2)
        linear = sum(Fraction(g) * d for g, d in zip(grad, delta, strict=True))
        quadratic = sum(Fraction(delta[r]) * hess[r][c] * delta[c]
                       for r in range(2) for c in range(2)) / 2
        result = value + linear + quadratic
        # Independently enumerate the two diagonal and two cross contributions.
        terms = [Fraction(base[0]), Fraction(base[1], 2)]
        terms += [Fraction(grad[k]) * delta[k] for k in range(2)]
        terms += [Fraction(delta[r]) * hess[r][c] * delta[c] / 2
                  for r, c in permutations(range(2), 2)]
        terms += [Fraction(delta[k]) * hess[k][k] * delta[k] / 2 for k in range(2)]
        checked = sum(terms)
        yield _item(
            UNITS[0], i,
            f"For f(x₀)={value}, gradient ({grad[0]},{grad[1]}) and Hessian "
            f"{hess}, evaluate the second-order Taylor approximation at displacement ({delta[0]},{delta[1]}).",
            result, checked, f"Compute f₀ + g·d + ½dᵀHd. Independent check: enumerated Taylor terms",
            "Separate the constant, linear, and quadratic contributions.",
            "Include both off-diagonal Hessian terms in dᵀHd.", places=3,
        )


def _selection():
    cases = [
        ((2, 3, 5), 1), ((1, 4, 7, 8), 2), ((3, 6, 9, 12), 0),
    ]
    for i, (fitness, chosen) in enumerate(cases, 1):
        result = Fraction(fitness[chosen], sum(fitness))
        tickets = [index for index, weight in enumerate(fitness) for _ in range(weight)]
        checked = Fraction(sum(index == chosen for index in tickets), len(tickets))
        yield _item(
            UNITS[1], i,
            f"Roulette-wheel selection assigns fitness weights {fitness}. What is the probability of selecting item {chosen}?",
            result, checked,
            f"Divide the item's fitness by total fitness. Independent check: enumerate integer roulette tickets",
            "Roulette probability is proportional to fitness.",
            "Divide the selected weight by the sum of all weights.", places=3,
        )


def _simulation():
    trials = [
        (("H", "T", "H", "H", "T", "T", "H", "T"), "H"),
        ((1, 0, 1, 1, 0, 1, 0, 0, 1), 1),
        (("red", "blue", "red", "green", "red", "blue", "green"), "red"),
    ]
    for i, (draws, target) in enumerate(trials, 1):
        result = sum(draw == target for draw in draws)
        checked = len([position for position, draw in enumerate(draws) if draw == target])
        yield _item(
            UNITS[2], i,
            f"A simulation produced outcomes {draws}. How many trials produced {target!r}?",
            result, checked,
            f"Count matching outcomes. Independent check: enumerate matching draw positions",
            "Inspect every simulated trial once.",
            "Count positions whose outcome equals the requested outcome.",
        )


def _bias():
    cases = [
        ((0, 10, 20), (1, 2, 1)),
        ((2, 8, 14, 20), (1, 1, 3, 1)),
        ((-4, 6, 16), (3, 1, 2)),
    ]
    for i, (values, weights) in enumerate(cases, 1):
        total = sum(weights)
        result = Fraction(sum(v * w for v, w in zip(values, weights, strict=True)), total)
        # Enumerate each possible one-draw sample and sum its value contribution.
        outcomes = [(value, Fraction(weight, total)) for value, weight in zip(values, weights, strict=True)]
        checked = sum(value * probability for value, probability in outcomes)
        yield _item(
            UNITS[3], i,
            f"A population has values {values}; a biased sampler selects each value with relative weights {weights}. "
            "What is the expected value of one sampled observation?",
            result, checked,
            f"Compute the weighted mean. Independent check: enumerate one-draw outcomes and probability-weighted values",
            "The sampling weights change the chance of each value.",
            "Normalize each weight by their total, then weight each population value.", places=3,
        )


def _spark():
    matrices = [
        ((8, 2), (1, 9)), ((12, 3), (4, 11)), ((5, 5), (2, 8)),
    ]
    for i, matrix in enumerate(matrices, 1):
        correct = matrix[0][0] + matrix[1][1]
        total = sum(sum(row) for row in matrix)
        result = Fraction(correct, total)
        checked = Fraction(sum(count for r, row in enumerate(matrix)
                               for c, count in enumerate(row) if r == c), total)
        yield _item(
            UNITS[4], i,
            f"A binary classifier has confusion matrix {matrix}, with rows as actual classes and columns as predictions. "
            "What fraction of predictions are correct?",
            result, checked,
            f"Divide the diagonal total by all cases. Independent check: enumerate the two correct-class cells",
            "Correct predictions lie on the main diagonal.",
            "Add the diagonal counts and divide by the sum of all four cells.", places=3,
        )


def _sbm():
    cases = [(3, 2, Fraction(1, 2), Fraction(1, 4)),
             (4, 3, Fraction(1, 3), Fraction(1, 2)),
             (2, 4, Fraction(3, 4), Fraction(1, 4))]
    for i, (n_a, n_b, p_in, p_between) in enumerate(cases, 1):
        result = Fraction(n_a * (n_a - 1), 2) * p_in
        result += Fraction(n_b * (n_b - 1), 2) * p_in + n_a * n_b * p_between
        pairs = [(a, b, p_in if (a < n_a) == (b < n_a) else p_between)
                 for a in range(n_a + n_b) for b in range(a + 1, n_a + n_b)]
        checked = sum((probability for _, _, probability in pairs), Fraction(0))
        yield _item(
            UNITS[5], i,
            f"An undirected two-block stochastic block model has block sizes {n_a} and {n_b}, "
            f"within-block edge probability {p_in}, and between-block probability {p_between}. "
            "What is the expected number of edges?",
            result, checked,
            f"Sum pair counts times their edge probabilities. Independent check: enumerate all unordered vertex pairs",
            "Separate within-block pairs from cross-block pairs.",
            "For each possible undirected pair, add its edge probability.", places=3,
        )


def _determinant(matrix):
    return sum(((-1) ** sum(permutation[r] > permutation[c]
                            for r in range(3) for c in range(r + 1, 3)))
               * matrix[0][permutation[0]] * matrix[1][permutation[1]] * matrix[2][permutation[2]]
               for permutation in permutations(range(3)))


def _tu():
    matrices = [
        ((1, 1, 0), (0, 1, 1), (0, 0, 1)),
        ((1, 0, 1), (0, 1, 1), (1, 1, 0)),
        ((1, -1, 0), (0, 1, -1), (0, 0, 1)),
    ]
    for i, matrix in enumerate(matrices, 1):
        a, b, c = matrix
        result = (a[0] * (b[1] * c[2] - b[2] * c[1])
                  - a[1] * (b[0] * c[2] - b[2] * c[0])
                  + a[2] * (b[0] * c[1] - b[1] * c[0]))
        checked = _determinant(matrix)
        yield _item(
            UNITS[6], i,
            f"Compute the determinant of the matrix {matrix}.",
            result, checked,
            f"Expand along the first row. Independent check: sum signed products over all column permutations",
            "Use cofactor expansion along the first row.",
            "Keep the alternating signs +, −, +.",
        )


def _imputation():
    cases = [(2, 8, 1, 1), (10, 1, 1, 3), (-3, 9, 2, 1)]
    for i, (left_value, right_value, left_gap, right_gap) in enumerate(cases, 1):
        total_gap = left_gap + right_gap
        result = Fraction(left_value) + Fraction(left_gap, total_gap) * (right_value - left_value)
        checked = Fraction(right_gap * left_value + left_gap * right_value, total_gap)
        yield _item(
            UNITS[7], i,
            f"A time series has value {left_value} at time 0 and {right_value} at time "
            f"{total_gap}; the value at time {left_gap} is missing. "
            "What value does linear interpolation impute?",
            result, checked,
            f"Interpolate along the line between the endpoints. Independent check: distance-weighted endpoint average",
            "Linear interpolation advances by the same amount per time step.",
            "Use the missing point's fractional distance across the interval.", places=3,
        )


BUILDERS = {
    UNITS[0]: _taylor, UNITS[1]: _selection, UNITS[2]: _simulation, UNITS[3]: _bias,
    UNITS[4]: _spark, UNITS[5]: _sbm, UNITS[6]: _tu, UNITS[7]: _imputation,
}


def generate():
    return [item for unit in UNITS for item in BUILDERS[unit]()]


if __name__ == "__main__":
    write_items(FAMILY, generate())
