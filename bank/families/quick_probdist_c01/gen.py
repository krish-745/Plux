"""Easy distribution questions for the Quant mock's distributions seats.

Each key is computed twice, in differently structured ways: a closed-form
formula, and an exact sum over the probability mass function (or, for the
geometric, the first-step recursion). Every key is a whole number, so the
tolerance is 0 and nothing is rounded.
"""
from fractions import Fraction as F
from math import comb

from bank.common import write_items

FAMILY = "quick_probdist_c01"
PARTS = {"concepts": 1, "length": 1, "insight": 1, "calculation": 2}


def _binomial_moments(n, p):
    pmf = [(k, comb(n, k) * p ** k * (1 - p) ** (n - k)) for k in range(n + 1)]
    mean = sum(k * q for k, q in pmf)
    return mean, sum(k * k * q for k, q in pmf) - mean ** 2


def binomial_mean(n, p):
    stem = f"X counts successes in {n} independent trials, each a success with probability {p}. What is E[X]?"
    hint = {"nudge": "A binomial count is a sum of independent 0 or 1 trials.",
            "step": f"Add the {n} trial means: n times p."}
    return ("binomial_distribution", stem, n * p, _binomial_moments(n, p)[0], hint,
            f"E[X] = np = {n} x {p} = {n * p}.")


def binomial_variance(n, p):
    stem = f"X counts successes in {n} independent trials, each a success with probability {p}. What is Var(X)?"
    hint = {"nudge": "Independent trials let the variances add.",
            "step": f"Each trial has variance p(1 - p); multiply by {n}."}
    return ("binomial_distribution", stem, n * p * (1 - p), _binomial_moments(n, p)[1], hint,
            f"Var(X) = np(1 - p) = {n} x {p} x {1 - p} = {n * p * (1 - p)}.")


def _geometric_moments(p):
    """First-step recursion: X = 1 with probability p, else 1 + a fresh copy of X."""
    mean = 1 / p                       # E = 1 + (1 - p)E
    second = (p + (1 - p) * (1 + 2 * mean)) / p   # E2 = p + (1 - p)E[(1 + X)^2]
    return mean, second - mean ** 2


def geometric_mean(what, p):
    stem = f"{what}. What is the expected number of tries, counting the successful one?"
    hint = {"nudge": "Each try succeeds with the same probability, independently.",
            "step": "The expected wait for a success of probability p is 1/p."}
    return ("geometric_negative_binomial", stem, 1 / p, _geometric_moments(p)[0], hint,
            f"E[tries] = 1/p = 1/({p}) = {1 / p}.")


def geometric_variance(p):
    stem = (f"X is the number of tries up to and including the first success, each try succeeding "
            f"independently with probability {p}. What is Var(X)?")
    hint = {"nudge": "Use the geometric variance for the number of tries.",
            "step": "Var(X) = (1 - p) / p^2."}
    return ("geometric_negative_binomial", stem, (1 - p) / p ** 2, _geometric_moments(p)[1], hint,
            f"Var(X) = (1 - p)/p^2 = {1 - p} / {p ** 2} = {(1 - p) / p ** 2}.")


def expectation(pmf):
    table = ", ".join(f"P(X={x}) = {p}" for x, p in pmf)
    stem = f"A random variable X has {table}. What is E[X]?"
    formula = sum(x * p for x, p in pmf)
    # Tail sum: for X >= 0, E[X] = sum over t >= 1 of P(X >= t).
    check = sum(sum(p for x, p in pmf if x >= t) for t in range(1, max(x for x, _ in pmf) + 1))
    hint = {"nudge": "Weight each value by its probability.",
            "step": "Add x times P(X=x) over every listed value."}
    solution = " + ".join(f"{x} x {p}" for x, p in pmf) + f" = {formula}."
    return "x_random_variables", stem, formula, check, hint, solution


def bernoulli_sum_mean(n, p):
    stem = f"Y is the sum of {n} independent Bernoulli random variables, each with P(1) = {p}. What is E[Y]?"
    hint = {"nudge": "Expectation is linear, even without independence.",
            "step": f"Each Bernoulli has mean {p}; add {n} of them."}
    return ("x_distributions_normal_bernoulli_poisson", stem, n * p, _binomial_moments(n, p)[0], hint,
            f"E[Y] = {n} x {p} = {n * p}.")


def poisson_second_moment(lam):
    stem = f"X is a Poisson random variable with mean {lam}. What is E[X^2]?"
    formula = lam + lam ** 2               # Var + mean^2
    check = lam ** 2 + lam                 # factorial moment E[X(X - 1)] = lam^2, plus E[X]
    hint = {"nudge": "A Poisson variable's variance equals its mean.",
            "step": "E[X^2] = Var(X) + E[X]^2."}
    return ("x_distributions_normal_bernoulli_poisson", stem, F(formula), F(check), hint,
            f"E[X^2] = Var(X) + E[X]^2 = {lam} + {lam}^2 = {formula}.")


def scaled_bernoulli_variance(c, p):
    stem = f"X is a Bernoulli random variable with P(X=1) = {p}. What is Var({c}X)?"
    formula = c * c * p * (1 - p)
    values = [(0, 1 - p), (c, p)]
    mean = sum(v * q for v, q in values)
    check = sum(v * v * q for v, q in values) - mean ** 2
    hint = {"nudge": "Scaling by c multiplies the variance by c squared.",
            "step": "Var(X) = p(1 - p), then multiply by c^2."}
    return ("x_distributions_normal_bernoulli_poisson", stem, formula, check, hint,
            f"Var({c}X) = {c}^2 x {p} x {1 - p} = {formula}.")


PROBLEMS = [
    lambda: binomial_mean(20, F(1, 4)), lambda: binomial_variance(16, F(1, 2)),
    lambda: binomial_variance(18, F(1, 3)),
    lambda: geometric_mean("A fair die is rolled until the first six", F(1, 6)),
    lambda: geometric_mean("Cards are drawn with replacement from a standard 52-card deck until the first heart", F(1, 4)),
    lambda: geometric_variance(F(1, 2)),
    lambda: expectation([(0, F(1, 4)), (1, F(1, 2)), (2, F(1, 4))]),
    lambda: expectation([(0, F(1, 3)), (3, F(2, 3))]),
    lambda: expectation([(1, F(1, 2)), (3, F(1, 4)), (7, F(1, 4))]),
    lambda: bernoulli_sum_mean(20, F(1, 4)),
    lambda: poisson_second_moment(3),
    lambda: scaled_bernoulli_variance(2, F(1, 2)),
]


def generate(seed=0):
    rows = []
    for index, make in enumerate(PROBLEMS, start=1):
        skill, stem, formula, check, hint, solution = make()
        assert formula == check and F(formula).denominator == 1, stem
        value = int(formula)
        rows.append(dict(
            id=f"g_{FAMILY}_{index:02}", family=FAMILY, format="numeric",
            question_text=stem, answer=str(value), answer_value=float(value),
            tolerance=0, solution=solution, hint=hint, tests=[{"skill": skill, "w": 1.0}],
            difficulty_parts=dict(PARTS), difficulty_raw=sum(PARTS.values()),
            checked_by="closed-form distribution formula",
            key_receipt={"method": "independent: exact pmf sum, tail sum or first-step recursion",
                         "value": str(int(check))},
            needs_figure=False, source_kind="generated"))
    return rows


if __name__ == "__main__":
    print(write_items(FAMILY, generate()))
