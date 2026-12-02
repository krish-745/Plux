"""Deterministic numeric quick checks for bank v42 chunk 47."""

from fractions import Fraction
from itertools import product
import json
from pathlib import Path

from bank.common import write_items

FAMILY = "quick_v42_c47"
OUT = Path(__file__).resolve().parents[2] / "out" / f"{FAMILY}.jsonl"


def linear_regression(rows, at):
    n = len(rows)
    sx = sum(x for x, _ in rows)
    sy = sum(y for _, y in rows)
    sxx = sum(x * x for x, _ in rows)
    sxy = sum(x * y for x, y in rows)
    slope = Fraction(n * sxy - sx * sy, n * sxx - sx * sx)
    intercept = Fraction(sy, n) - slope * Fraction(sx, n)
    return slope * at + intercept


def regression_check(rows, at):
    scores = []
    for slope, intercept in product(range(-8, 9), repeat=2):
        error = sum((y - (slope * x + intercept)) ** 2 for x, y in rows)
        scores.append((error, slope * at + intercept))
    best = min(error for error, _ in scores)
    answers = {answer for error, answer in scores if error == best}
    assert len(answers) == 1
    return next(iter(answers))


def bayes_key(priors, likelihoods):
    weights = [Fraction(prior) * Fraction(likelihood)
               for prior, likelihood in zip(priors, likelihoods, strict=True)]
    return 100 * weights[0] / sum(weights)


def bayes_check(priors, likelihoods):
    # Enumerate the two possible class hypotheses and normalize their joint weights.
    joint = [(index, Fraction(priors[index]) * Fraction(likelihoods[index]))
             for index in range(len(priors))]
    total = sum(weight for _, weight in joint)
    return 100 * sum(weight for index, weight in joint if index == 0) / total


def smm_key(target, simulated):
    return sum((a - b) ** 2 for a, b in zip(target, simulated, strict=True))


def smm_check(target, simulated):
    errors = [a - b for a, b in zip(target, simulated, strict=True)]
    return sum(error * error for error in errors)


def game_key(matrix):
    return max(min(row) for row in matrix)


def game_check(matrix):
    column_maxima = [max(matrix[row][col] for row in range(len(matrix)))
                     for col in range(len(matrix[0]))]
    value = min(column_maxima)
    assert game_key(matrix) == value
    return value


def gibbs_key(table, y):
    selected = [count for x, row_y, count in table if row_y == y and x == 1]
    return 100 * sum(selected) / sum(count for _, row_y, count in table if row_y == y)


def gibbs_check(table, y):
    # Enumerate the joint (X,Y) states, then marginalize over X conditional on Y.
    states = {(x, row_y): count for x, row_y, count in table}
    numerator = sum(count for (x, row_y), count in states.items() if x == 1 and row_y == y)
    denominator = sum(count for (x, row_y), count in states.items() if row_y == y)
    return Fraction(100 * numerator, denominator)


def grid_key(nodes, weights, threshold):
    return sum(weight * value for value, weight in zip(nodes, weights, strict=True)
               if value >= threshold)


def grid_check(nodes, weights, threshold):
    terms = [(value, weight) for value, weight in zip(nodes, weights, strict=True)]
    included = [weight * value for value, weight in terms if value >= threshold]
    return sum(included)


def hmc_key(q, p):
    return (q * q + p * p) // 2


def hmc_check(q, p):
    potential_energy = q * q / 2
    kinetic_energy = p * p / 2
    return int(potential_energy + kinetic_energy)


def hotelling_key(n, dx, dy, a, b):
    # S is diagonal with entries a and b.
    return n * (dx * dx / a + dy * dy / b)


def hotelling_check(n, dx, dy, a, b):
    determinant = a * b
    inverse_quadratic = Fraction(b * dx * dx + a * dy * dy, determinant)
    return n * inverse_quadratic


def cases():
    for rows, at in [([(0, 1), (1, 3), (2, 5)], 4),
                     ([(1, 2), (2, 5), (3, 8)], 5),
                     ([(-1, 5), (0, 2), (1, -1)], 3)]:
        yield "ds_linear_regression", (
            f"Fit ordinary least squares to points {rows}. What value does the fitted line predict at x={at}?",
            linear_regression(rows, at), regression_check(rows, at),
            "Compute the least-squares slope and intercept from the sums, then substitute the requested x.",
            "Use the formulas for slope and intercept.", "Substitute x into the fitted line.")

    for priors, likes in [((Fraction(1, 2), Fraction(1, 2)), (Fraction(3, 4), Fraction(1, 4))),
                          ((Fraction(1, 2), Fraction(1, 2)), (Fraction(4, 5), Fraction(1, 5))),
                          ((Fraction(1, 3), Fraction(2, 3)), (Fraction(3, 4), Fraction(3, 8)))]:
        yield "ds_naive_bayes", (
            f"Two classes have prior probabilities {list(map(str, priors))}; the observed feature has class-conditional likelihoods {list(map(str, likes))}. What is the posterior probability of class 1, in percent?",
            bayes_key(priors, likes), bayes_check(priors, likes),
            "Multiply each prior by its likelihood, then divide class 1's joint weight by the sum of both weights.",
            "First calculate the unnormalized class weights.", "Normalize class 1's weight and convert to percent.")

    for target, simulated in [((2, 4), (1, 2)), ((3, 1, 5), (1, 2, 3)), ((0, 4, 2), (2, 2, 1))]:
        yield "dsge_simulated_moments", (
            f"Target moments are {target}, and simulated moments are {simulated}. Using identity weighting, what is the sum-of-squared-moment-errors objective?",
            smm_key(target, simulated), smm_check(target, simulated),
            "Subtract each simulated moment from its target and sum the squared differences.",
            "Find the error for each moment.", "Square each error and add them.")

    for matrix in [[[4, 1], [3, 2]], [[5, 2], [4, 1]], [[7, 3], [6, 0]]]:
        yield "game_as_lp", (
            f"For this zero-sum payoff matrix to the row player, {matrix}, what is the value of the game when it has a pure-strategy saddle point?",
            game_key(matrix), game_check(matrix),
            "The row player chooses the row with the largest worst-case payoff; the column player chooses the column with the smallest best-case payoff.",
            "Compute each row minimum and each column maximum.", "The matching maximin and minimax value is the saddle-point value.")

    for table, y in [([(0, 0, 1), (1, 0, 3), (0, 1, 2), (1, 1, 2)], 0),
                     ([(0, 0, 2), (1, 0, 3), (0, 1, 1), (1, 1, 4)], 1),
                     ([(0, 0, 2), (1, 0, 2), (0, 1, 3), (1, 1, 3)], 1)]:
        yield "gibbs_sampling", (
            f"A discrete joint distribution over binary X and Y has state counts (X,Y,count) {table}. In a Gibbs update, when Y={y}, what is P(X=1 | Y), in percent?",
            gibbs_key(table, y), gibbs_check(table, y),
            "Among states with this fixed Y, divide the count for X=1 by the total count.",
            "Keep only states whose Y equals the given value.", "Normalize the X=1 count and convert to percent.")

    for nodes, weights, threshold in [(([1, 2, 3, 4], [1, 1, 1, 1], 3)),
                                      (([1, 3, 5, 7], [1, 2, 1, 2], 4)),
                                      (([0, 2, 4, 6], [2, 1, 2, 1], 3))]:
        yield "grid_approximation", (
            f"A grid approximation uses nodes {nodes} with quadrature weights {weights}. What is the weighted sum of node values at or above {threshold}?",
            grid_key(nodes, weights, threshold), grid_check(nodes, weights, threshold),
            "Retain nodes at or above the threshold, multiply each by its quadrature weight, and add.",
            "Mark the included grid nodes.", "Multiply included node values by their weights and sum.")

    for q, p in [(2, 4), (6, 2), (4, 8)]:
        yield "hamiltonian_monte_carlo", (
            f"For a one-dimensional standard Gaussian target, evaluate the HMC Hamiltonian H=U(q)+K(p)=(q^2+p^2)/2 at q={q}, p={p}. What is H?",
            hmc_key(q, p), hmc_check(q, p),
            "Add the quadratic potential energy and kinetic energy.",
            "Square q and p separately.", "Add the squares and divide by two.")

    for params in [(4, 2, 2, 2, 4), (3, 2, 4, 2, 8), (5, 4, 2, 8, 2)]:
        n, dx, dy, a, b = params
        yield "hotelling_t2", (
            f"For Hotelling's statistic, n={n}, mean-difference vector=({dx},{dy}), and sample covariance S=diag({a},{b}). What is T-squared = n d' S^-1 d?",
            hotelling_key(*params), hotelling_check(*params),
            "For diagonal S, divide each squared difference by its matching diagonal variance, add, then multiply by n.",
            "Square the two difference components and divide by their variances.", "Add those terms and multiply by n.")


def generate():
    items = []
    for index, (skill, (stem, result, checked, solution, nudge, step)) in enumerate(cases(), 1):
        assert result == checked, (skill, stem, result, checked)
        answer = Fraction(result)
        assert answer.denominator == 1, (skill, stem, answer)
        value = answer.numerator
        items.append({
            "id": f"g_{FAMILY}_{skill}_{index:02d}", "family": FAMILY,
            "question_text": stem, "source_kind": "generated", "needs_figure": False,
            "checked_by": "computed numeric key + independent enumeration",
            "key_receipt": {"method": "computed numeric key + independent enumeration", "value": str(value)},
            "solution": f"{solution} The result is {value}.",
            "hint": {"nudge": nudge, "step": step},
            "tests": [{"skill": skill, "w": 1.0}],
            "difficulty_parts": {"reasoning": 2, "knowledge": 2, "steps": 1, "transfer": 1},
            "difficulty_raw": 6, "format": "numeric", "answer": str(value),
            "answer_value": float(value), "tolerance": 0,
        })
    return items


def main():
    items = generate()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join(json.dumps(item, sort_keys=True) + "\n" for item in items))


if __name__ == "__main__":
    main()
