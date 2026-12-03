"""Deterministic numeric checks for T193's second missing-band chunk."""

from fractions import Fraction
from bisect import bisect_right
from statistics import mean as reference_mean, median as reference_median

from bank.common import PARTS, write_items

FAMILY = "quick_band_c02"


def _median(values):
    values = sorted(values)
    middle = len(values) // 2
    if len(values) % 2:
        return Fraction(values[middle])
    return Fraction(values[middle - 1] + values[middle], 2)


def _item(unit, number, prompt, answer, checked, method, work, nudge, step):
    answer = Fraction(answer)
    checked = Fraction(checked)
    if answer != checked:
        raise ValueError(f"{unit} variant {number}: independent calculations disagree")
    parts = dict(zip(PARTS, (3, 3, 3, 3), strict=True))
    return {
        "id": f"g_{FAMILY}_{unit}_{number:02d}",
        "family": FAMILY,
        "question_text": prompt,
        "source_kind": "generated",
        "needs_figure": False,
        "format": "numeric",
        "answer": str(answer),
        "answer_value": float(answer),
        "tolerance": 0,
        "checked_by": method,
        "key_receipt": {"method": "independent calculation", "value": str(checked)},
        "solution": f"{work} The result is {answer}.",
        "hint": {"nudge": nudge, "step": step},
        "tests": [{"skill": unit, "w": 1.0}],
        "difficulty_parts": parts,
        "difficulty_raw": sum(parts.values()),
    }


def distributions_outliers():
    items = []

    values = [2, 4, 5, 6, 7, 8, 9, 10, 25]
    lower, upper = values[:4], values[5:]
    q1, q3 = _median(lower), _median(upper)
    fence = q3 + Fraction(3, 2) * (q3 - q1)
    checked = (5 * reference_median(upper) - 3 * reference_median(lower)) / 2
    items.append(_item(
        "distributions_outliers", 1,
        f"Using Tukey's median-of-halves rule, find the upper 1.5-IQR fence for {values}. "
        "For an odd-sized list, omit the overall median from both halves.",
        fence, checked, "quartiles then upper Tukey fence",
        "The median is 7. The lower half has median 9/2 and the upper half has median 19/2, "
        "so the IQR is 5 and the upper fence is 19/2 + 3(5)/2.",
        "Find Q1 and Q3 from the two halves, leaving out the overall median.",
        "Compute IQR=Q3-Q1, then add 1.5 times the IQR to Q3.",
    ))

    values = [3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 40]
    lower, upper = values[:5], values[6:]
    q1, q3 = _median(lower), _median(upper)
    iqr = q3 - q1
    low_fence, high_fence = q1 - Fraction(3, 2) * iqr, q3 + Fraction(3, 2) * iqr
    outliers = sum(value < low_fence or value > high_fence for value in values)
    center = (reference_median(lower) + reference_median(upper)) / 2
    radius = 2 * (reference_median(upper) - reference_median(lower))
    items.append(_item(
        "distributions_outliers", 2,
        f"For {values}, use Tukey fences with the median excluded from each half. "
        "How many observations lie strictly outside either fence?",
        outliers, sum(abs(value - center) > radius for value in values), "fences vs midpoint radius",
        "The median is 8, Q1 is 5, and Q3 is 11, so the fences are -4 and 20; only 40 is outside.",
        "Compute both quartiles before checking values against both fences.",
        "Count values strictly below Q1-1.5 IQR or strictly above Q3+1.5 IQR.",
    ))

    baseline = [10, 20, 30]
    added = 80
    before = Fraction(sum(baseline), len(baseline))
    after = Fraction(sum(baseline) + added, len(baseline) + 1)
    mean_increase = after - before
    checked = Fraction(added - before, len(baseline) + 1)
    items.append(_item(
        "distributions_outliers", 3,
        f"A data set is {baseline}. Add the high outlier {added}. By how much does the arithmetic mean increase?",
        mean_increase, checked, "before-and-after arithmetic means",
        "The original mean is 20; the new mean is 140/4=35, so the mean rises by 15.",
        "Find the old and new means, remembering that the added observation changes the sample size.",
        "Subtract the old mean from (old total + added value)/(old count + 1).",
    ))
    return items


def simulating_distributions():
    items = []

    draws = [Fraction(11, 100), Fraction(52, 100), Fraction(77, 100), Fraction(93, 100)]
    outcomes = [1 if u < Fraction(1, 5) else 3 if u < Fraction(7, 10) else 8 for u in draws]
    total = sum(outcomes)
    checked = sum((1, 3, 8)[bisect_right((Fraction(1, 5), Fraction(7, 10)), u)] for u in draws)
    items.append(_item(
        "simulating_distributions", 1,
        "A simulation draws independent uniforms u and maps u<0.20 to 1, 0.20<=u<0.70 to 3, "
        "and u>=0.70 to 8. For draws [0.11, 0.52, 0.77, 0.93], "
        "what is the sum of the four simulated outcomes?",
        total, checked, "inverse-CDF interval mapping and summation",
        "The draws map to 1, 3, 8, and 8. Adding these four simulated outcomes gives 20.",
        "Place each uniform draw in exactly one of the three probability intervals.",
        "Convert all draws to outcomes, then add the outcomes rather than the uniform values.",
    ))

    p = Fraction(35, 100)
    draws = [10, 28, 44, 30, 91, 32, 7, 66, 34, 36]
    successes = sum(Fraction(value, 100) < p for value in draws)
    rate_percent = Fraction(100 * successes, len(draws))
    checked = Fraction(100 * sum(draws.count(value) for value in range(35)), len(draws))
    items.append(_item(
        "simulating_distributions", 2,
        f"Simulate ten Bernoulli(p=0.35) trials by declaring success when u<0.35. "
        f"For uniform draws, in hundredths, {draws}, what is the simulated success percentage?",
        rate_percent, checked, "Bernoulli threshold simulation and percentage",
        "Six draws are below 35 hundredths. The simulated rate is 6/10, or 60 percent.",
        "Compare each draw with 35 hundredths and count the successful trials.",
        "Divide the success count by ten and convert the fraction to a percentage.",
    ))

    uniforms = [(15, 82), (55, 63), (91, 48), (68, 35), (25, 77)]
    dice = [((6 * a) // 100 + 1, (6 * b) // 100 + 1) for a, b in uniforms]
    favorable = sum(first + second >= 9 for first, second in dice)
    thresholds = [Fraction(100 * face, 6) for face in range(1, 6)]
    checked = sum(bisect_right(thresholds, a) + bisect_right(thresholds, b) >= 7 for a, b in uniforms)
    items.append(_item(
        "simulating_distributions", 3,
        "Two fair dice are simulated from each pair of uniform draws (a,b), in hundredths, by "
        "die= floor(6u)+1. For pairs " + str(uniforms) + ", how many simulated totals are at least 9?",
        favorable, checked, "uniform-to-die mapping and event count",
        "The pairs map to (1,5), (4,4), (6,3), (5,3), and (2,5). Only (6,3) totals at least 9.",
        "Convert each coordinate to a die face with floor(6u)+1.",
        "Add the faces in each pair and count totals of 9 or more.",
    ))
    return items


def exploratory_data_analysis():
    items = []

    values = [1, 3, 3, 5, 7, 7, 7, 15]
    ordered = sorted(values)
    median = Fraction(ordered[3] + ordered[4], 2)
    items.append(_item(
        "exploratory_data_analysis", 1,
        f"A measured variable has sorted values {values}. What is its median?",
        median, reference_median(values), "middle pair vs statistics median",
        "There are eight values, so the median is the average of the fourth and fifth: (5+7)/2=6.",
        "With an even number of observations, locate both central values.",
        "Average the two central observations in the sorted list.",
    ))

    value_counts = [(2, 3), (5, 4), (8, 3)]
    count = sum(frequency for _, frequency in value_counts)
    weighted_total = sum(value * frequency for value, frequency in value_counts)
    mean = Fraction(weighted_total, count)
    checked = reference_mean([value for value, frequency in value_counts for _ in range(frequency)])
    items.append(_item(
        "exploratory_data_analysis", 2,
        f"A frequency table has value-count pairs {value_counts}. What is the arithmetic mean?",
        mean, checked, "frequency-weighted mean",
        "The total is 2(3)+5(4)+8(3)=50 across 10 observations; the mean is 5.",
        "Expand each value by its frequency before dividing by the total frequency.",
        "Add the weighted values and divide by the sum of the frequencies.",
    ))

    section_a_n, section_a_mean = 4, 70
    section_b_n, section_b_mean = 6, 80
    combined_mean = Fraction(section_a_n * section_a_mean + section_b_n * section_b_mean,
                             section_a_n + section_b_n)
    checked = Fraction(section_a_mean) + Fraction(
        section_b_n * (section_b_mean - section_a_mean), section_a_n + section_b_n
    )
    items.append(_item(
        "exploratory_data_analysis", 3,
        "Section A has 4 learners with mean score 70; section B has 6 learners with mean score 80. "
        "What is the mean score across all 10 learners?",
        combined_mean, checked, "combined weighted mean",
        "The combined total is 4(70)+6(80)=760; dividing by 10 learners gives 76.",
        "Weight each section mean by that section's number of learners.",
        "Add the two section totals, then divide by the combined learner count.",
    ))
    return items


def overfitting_underfitting():
    items = []
    cases = [
        ((50, 80), [(3, 15), (8, 12), (17, 21), (5, 16)]),
        ((40, 100), [(2, 20), (6, 13), (16, 18), (5, 15)]),
        ((80, 50), [(3, 13), (12, 11), (25, 17), (10, 12)]),
    ]
    for index, ((n_train, n_test), errors) in enumerate(cases, 1):
        eligible = [i for i, (train, test) in enumerate(errors, 1)
                    if Fraction(test, n_test) - Fraction(train, n_train) < Fraction(1, 10)]
        result = min(eligible, key=lambda i: errors[i - 1][1])
        scored = sorted((te, i) for i, (tr, te) in enumerate(errors, 1)
                        if 10 * (te * n_train - tr * n_test) < n_test * n_train)
        items.append(_item("overfitting_underfitting", index,
            f"Four models, numbered 1–4, yield (train errors, validation errors) {errors} on "
            f"{n_train} training and {n_test} validation cases. Disqualify models whose validation error "
            "rate exceeds their training error rate by at least 10 percentage points. Among the remaining models, "
            "choose the one with lowest validation error, breaking ties by smaller model number. Enter the model number.",
            result, scored[0][1], "fractional error gaps vs cross-multiplied gap inequality",
            f"The models meeting the gap limit are {eligible}. Rank those by validation errors on the common holdout.",
            "Compare error rates on their own sample sizes.",
            "Filter on validation rate minus training rate, then rank the eligible models on validation alone."))
    return items


def statistics_questions():
    items = []
    cases = [(20, 5, 30, 20, 100, 150), (40, 15, 25, 15, 160, 100), (25, 10, 30, 15, 150, 120)]
    for index, (sample_a, hits_a, sample_b, hits_b, cohort_a, cohort_b) in enumerate(cases, 1):
        result = Fraction(hits_a * cohort_a, sample_a) + Fraction(hits_b * cohort_b, sample_b)
        expanded = ([1] * hits_a + [0] * (sample_a - hits_a)) * (cohort_a // sample_a)
        expanded += ([1] * hits_b + [0] * (sample_b - hits_b)) * (cohort_b // sample_b)
        items.append(_item("x_statistics_questions", index,
            f"A stratified survey samples {sample_a} of {cohort_a} people in stratum A, finding {hits_a} successes, "
            f"and {sample_b} of {cohort_b} in B, finding {hits_b} successes. Using each sample's observed rate "
            "for its own stratum, estimate the total successes in the entire population.",
            result, sum(expanded), "weighted stratum estimates vs replication of each stratum sample",
            f"Apply rate {hits_a}/{sample_a} to the {cohort_a} people in A and rate {hits_b}/{sample_b} "
            f"to the {cohort_b} in B, then add the estimates.",
            "The sampling fractions can differ by stratum.",
            "Estimate each stratum's number of successes using its own observed rate."))
    return items


def generate(seed: int = 0):
    """Return the same authored quick checks for every seed."""
    del seed
    return (distributions_outliers() + simulating_distributions() + exploratory_data_analysis()
            + overfitting_underfitting() + statistics_questions())


if __name__ == "__main__":
    print(write_items(FAMILY, generate(seed=0)))
