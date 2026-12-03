"""Placement aptitude questions with exact keys and a separate computation."""

from fractions import Fraction
from itertools import combinations, product
from math import comb
from random import Random

from bank.common import PARTS, write_items
from bank.families.quick_check import Case

FAMILY = "quick_aptitude"


def capacity(rng, medium):
    hosts, per_host = rng.randrange(6, 20), rng.randrange(18, 80)
    reserve = rng.randrange(1, hosts // 2) if medium else 0
    periods = rng.randrange(2, 5) if medium else 1
    base = f"A cluster has {hosts} hosts. Each active host can process {per_host} requests per time block."
    condition = f" Keep {reserve} hosts idle. How many requests can the active hosts process in {periods} blocks?"
    if not medium:
        condition = " How many requests can the cluster process in one block?"
    result = (hosts - reserve) * per_host * periods
    checked = sum(per_host for _ in range(periods) for index in range(hosts) if index >= reserve)
    return Case(base + condition,
                f"There are {hosts - reserve} active hosts, each taking {per_host} requests in each of {periods} blocks.",
                result, checked, "capacity_product_vs_slot_enumeration",
                "Only hosts that are active contribute to capacity.",
                "Multiply the active host count by requests per host and by the number of blocks.")


def variance(rng, medium):
    center, a = rng.randrange(13, 40), rng.randrange(2, 9)
    offsets = [-a, a] if not medium else [-a, -a, 0, a, a]
    values = [center + delta for delta in offsets]
    n = len(values)
    mean = Fraction(sum(values), n)
    result = Fraction(sum(x * x for x in values), n) - mean**2
    checked = Fraction(sum((x - y)**2 for x, y in combinations(values, 2)), n**2)
    if medium:
        # Multiply by the population size for a guaranteed integer answer.
        result, checked = n * result, n * checked
    asks = "What is the sum of the squared deviations from the population mean?" if medium else "What is the population variance?"
    return Case(f"A dataset has values {', '.join(map(str, values))}. {asks}",
                f"The mean is {mean}. The squared deviations are {', '.join(str((x-mean)**2) for x in values)}. "
                + ("Add them." if medium else f"Average them across the {n} values."),
                result, checked, "variance_second_moment_vs_pairwise_differences",
                "First find the population mean.",
                "Square each difference from the mean, then combine the squared differences as requested.")


def distribution(rng, medium):
    n = rng.randrange(7, 12) if medium else rng.randrange(4, 10)
    k = rng.randrange(2, n - 2) if medium else rng.randrange(1, n)
    valid = range(k, n + 1) if medium else (k,)
    result = sum(comb(n, heads) for heads in valid)
    checked = sum(sum(bits) in valid for bits in product((0, 1), repeat=n))
    qualifier = "at least" if medium else "exactly"
    return Case(f"A fair coin is flipped {n} times. How many ordered outcomes have {qualifier} {k} heads?",
                f"For each head count in {list(valid)}, choose that many positions from {n}. Add the combination counts.",
                result, checked, "binomial_coefficients_vs_outcome_enumeration",
                "An outcome is determined by the positions that show heads.",
                "Count the choices of head positions for each allowed head count.")


def random_variable(rng, medium):
    sides, offset = rng.randrange(5, 14), rng.randrange(3, 18)
    if medium:
        prizes = [abs(roll - offset) for roll in range(1, sides + 1)]
        threshold = rng.randint(min(prizes) + 1, max(prizes))
        count = sum(prize >= threshold for prize in prizes)
        inside = max(0, min(sides, offset + threshold - 1) - max(1, offset - threshold + 1) + 1)
        checked = sides - inside
        rule = f"the absolute difference between the die roll and {offset}"
        work = f"A qualifying roll is at most {offset-threshold} or at least {offset+threshold}. Count those in range."
    else:
        threshold = rng.randrange(offset + 2, offset + sides)
        count = sum(roll + offset >= threshold for roll in range(1, sides + 1))
        checked = sides - max(1, threshold - offset) + 1
        rule = f"the die roll plus {offset}"
        work = f"A qualifying roll is at least {threshold - offset}. Count from there through {sides}, inclusive."
    return Case(f"A fair die has faces numbered 1 to {sides}. Let X be {rule}. "
                f"How many die faces give X at least {threshold}?",
                work, count, checked, "mapping_enumeration_vs_interval_count",
                "The random variable maps each die face to one value.",
                "Find which rolls satisfy the inequality, then count those faces.")


BUILDERS = {
    "x_capacity_estimation": capacity,
    "expectation_variance": variance,
    "x_distributions_normal_bernoulli_poisson": distribution,
    "x_random_variables": random_variable,
}


def generate(seed=0):
    items = []
    for unit, builder in BUILDERS.items():
        rng = Random(f"{seed}:{unit}")
        prompts = set()
        for index in range(6):
            medium = index >= 3
            for _ in range(40):
                case = builder(rng, medium)
                if case.prompt not in prompts:
                    break
            else:
                raise ValueError(f"{unit}: failed to draw a unique prompt")
            prompts.add(case.prompt)
            if case.result != case.checked or Fraction(case.result).denominator != 1:
                raise ValueError(f"{unit}: checked integer key disagrees")
            parts = dict.fromkeys(PARTS, 2) if medium else dict(zip(PARTS, (2, 2, 1, 1), strict=True))
            items.append({
                "id": f"g_{FAMILY}_{unit}_{index + 1:02d}",
                "family": FAMILY,
                "source_kind": "generated",
                "needs_figure": False,
                "question_text": case.prompt,
                "format": "numeric",
                "answer": str(int(case.result)),
                "answer_value": float(case.result),
                "tolerance": 0,
                "checked_by": case.method,
                "key_receipt": {"method": case.method, "value": str(case.checked)},
                "solution": f"{case.work} The result is {case.result}.",
                "hint": {"nudge": case.nudge, "step": case.step},
                "tests": [{"skill": unit, "w": 1.0}],
                "difficulty_parts": parts,
                "difficulty_raw": sum(parts.values()),
            })
    return items


if __name__ == "__main__":
    write_items(FAMILY, generate())
