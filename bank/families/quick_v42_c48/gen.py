"""Numeric quick checks for bank v42 chunk 48."""

from bank.common import write_items
from bank.families.quick_check import Case, generate as generate_cases

FAMILY = "quick_v42_c48"


def lda_qda(rng, level):
    mean0, mean1 = -rng.randint(2, 5), rng.randint(2, 5)
    variance = rng.randint(1, 4)
    point = rng.randint(mean0, mean1)
    score0 = (point - mean0) ** 2 / variance
    score1 = (point - mean1) ** 2 / variance
    answer = int(score1 < score0)
    checked = int(2 * point > mean0 + mean1)
    return Case(
        f"Two equally likely Gaussian classes have means {mean0} and {mean1} and the same variance {variance}. "
        f"Using the LDA/QDA rule, classify observation {point}; report 0 for the first class and 1 for the second.",
        f"The shared variance and equal priors make the larger Gaussian density the class with the closer mean. "
        f"The squared distances are {score0:g} and {score1:g}, so the class code is {answer}.",
        answer, checked, "shared-variance Gaussian discriminant scores",
        "With equal priors and equal variances, compare squared distances to the two means.",
        "Choose the mean closest to the observation; resolve no ties because the generated means have opposite signs.",
    )


def lda_qda_alt(rng, level):
    left, right = rng.randint(2, 6), rng.randint(2, 6)
    point = rng.randint(-left + 1, right - 1)
    midpoint_twice = right - left
    answer = int(2 * point > midpoint_twice)
    checked = int((point + left) ** 2 > (point - right) ** 2)
    return Case(
        f"Two equally likely one-dimensional Gaussian classes have means {-left} and {right} with common variance 1. "
        f"Classify x={point}, reporting 0 for mean {-left} and 1 for mean {right}.",
        f"The common covariance cancels from the discriminant comparison. The midpoint is "
        f"{midpoint_twice}/2, and x={point} is on its {'right' if answer else 'left'}.",
        answer, checked, "midpoint rule checked by squared-distance comparison",
        "Equal priors and a shared variance put the decision boundary halfway between the means.",
        "Compare x with the midpoint, or compare its squared distances to both means.",
    )


def list_ranking(rng, level):
    n = 3 + level
    rankings = [rng.sample("ABC", 3) for _ in range(n)]
    score = sum(3 - rank for row in rankings for rank, name in enumerate(row) if name == "A")
    checked = sum(3 - row.index("A") for row in rankings)
    return Case(
        f"Under Borda scoring, first place gets 3 points, second gets 2, and third gets 1. "
        f"The rankings are {rankings}. How many points does candidate A receive?",
        f"A's ranks contribute {[3 - row.index('A') for row in rankings]}, which sum to {score}.",
        score, checked, "Borda rank-point accumulation",
        "Convert each of A's ranks to its assigned point value.",
        "Add A's points across all listed rankings.",
        domain=range(3 * n + 1),
    )


def list_ranking_alt(rng, level):
    n = 3 + level
    ranks = [rng.randint(1, 3) for _ in range(n)]
    score = sum(4 - rank for rank in ranks)
    checked = 3 * n - sum(rank - 1 for rank in ranks)
    return Case(
        f"Candidate K is ranked at positions {ranks} in {n} voters' complete rankings of three candidates. "
        "Using Borda points 3, 2, 1 for first, second, third, how many points does K receive?",
        f"The point values are {[4 - rank for rank in ranks]}; their total is {score}.",
        score, checked, "Borda points via ranks and via rank penalties",
        "A rank of 1, 2, or 3 earns 3, 2, or 1 point.",
        "Sum 4 minus each listed rank.",
        domain=range(3 * n + 1),
    )


def manova(rng, level):
    groups = []
    for shift in (-2, 0, 2):
        center = shift * (level + 1)
        groups.append([center + rng.randint(-2, 2) for _ in range(3 + level)])
    total_n = sum(map(len, groups))
    grand = sum(map(sum, groups)) / total_n
    means = [sum(g) / len(g) for g in groups]
    answer = sum(len(g) * (m - grand) ** 2 for g, m in zip(groups, means))
    checked = sum((x - grand) ** 2 for group in groups for x in group) - sum(
        (x - mean) ** 2 for group, mean in zip(groups, means) for x in group
    )
    return Case(
        f"A one-response, three-group MANOVA has observations by group {groups}. "
        "Compute the between-group sum of squares (the scalar between-group SSCP).",
        f"The group means are {means} and the grand mean is {grand}. "
        f"Summing n_g times each squared mean offset gives {answer:g}.",
        round(answer), round(checked), "between-group SSCP from group means",
        "Find each group mean and the grand mean.",
        "Add each group size times the squared difference between its mean and the grand mean.",
    )


def manova_alt(rng, level):
    groups = []
    for center in (-3, 0, 3):
        groups.append([center + rng.randint(-1, 1) for _ in range(2 + level)])
    pooled = [x for group in groups for x in group]
    grand = sum(pooled) / len(pooled)
    means = [sum(group) / len(group) for group in groups]
    answer = sum(len(group) * (mean - grand) ** 2 for group, mean in zip(groups, means))
    within_removed = sum((x - grand) ** 2 for group in groups for x in group) - sum(
        (x - sum(group) / len(group)) ** 2 for group in groups for x in group
    )
    return Case(
        f"Three groups have scalar observations {groups}. What is their between-group sum of squares?",
        f"The pooled mean is {grand}; the between-group sum of squares is {answer:g}.",
        round(answer), round(within_removed), "total variation minus within-group variation",
        "Use the pooled mean to separate total variation into between and within parts.",
        "Subtract the sum of within-group squared deviations from total squared deviation.",
    )


def mean_vector_sampling(rng, level):
    n = 4 + 2 * level
    variances = [n * rng.randint(1, 4), n * rng.randint(1, 4)]
    component = rng.randrange(2)
    answer = variances[component] // n
    checked = sum([variances[component]] * n) // (n * n)
    covariance = [[variances[0], 0], [0, variances[1]]]
    return Case(
        f"An iid bivariate sample of size {n} has population covariance matrix {covariance}. "
        f"What is the variance of the sample mean's component {component + 1}?",
        f"Covariance of the sample mean is the population covariance divided by n; "
        f"the requested diagonal entry is {variances[component]}/{n}={answer}.",
        answer, checked, "covariance scaling for an iid sample mean",
        "For independent observations, the covariance matrix of the sample mean is Σ/n.",
        "Divide the requested diagonal covariance entry by the sample size.",
    )


def mean_vector_sampling_alt(rng, level):
    n = 3 + level
    variance = n * rng.randint(1, 5)
    answer = variance / n
    checked = sum(variance / (n * n) for _ in range(n))
    return Case(
        f"For iid two-dimensional observations with covariance matrix [[{variance}, 0], [0, {variance + n}]] "
        f"and sample size {n}, find the variance of the first coordinate of the sample mean.",
        f"Each observation contributes {variance}/({n}^2) to the variance of the average, "
        f"for a total of {answer:g}.",
        round(answer), round(checked), "variance of average by summing independent contributions",
        "Independent sample contributions have variances that add.",
        "Each of the n equally weighted observations contributes its variance times 1/n².",
    )


def momentum_nag(rng, level):
    a, rate, beta = rng.randint(1, 3), 0.1, 0.5
    x0, v0 = rng.randint(2, 5), 0.0
    v1 = beta * v0 + a * x0
    x1 = x0 - rate * v1
    v2 = beta * v1 + a * (x1 - rate * beta * v1)
    answer = x1 - rate * v2
    xx, vv = x0, v0
    for _ in range(2):
        vv = beta * vv + a * (xx - rate * beta * vv)
        xx -= rate * vv
    return Case(
        f"For f(x)=({a}/2)x², run two Nesterov accelerated-gradient steps from x₀={x0}, v₀=0, "
        f"with learning rate {rate} and momentum {beta}. Use vₜ=βvₜ₋₁+∇f(xₜ₋₁−ηβvₜ₋₁), "
        "xₜ=xₜ₋₁−ηvₜ. Give x₂ to four decimal places.",
        f"Applying the stated lookahead update twice gives x₂={answer:.4f}.",
        round(answer, 4), round(xx, 4), "two-step Nesterov recurrence checked by iteration",
        "At each step, evaluate the gradient at the lookahead point.",
        "Update velocity first, then subtract learning-rate times velocity from x.",
    )


def momentum_nag_alt(rng, level):
    a, rate, beta = rng.randint(1, 4), 0.1, 0.25
    x0 = rng.randint(3, 6)
    # Closed form for two steps, with explicit step simulation as the check.
    g0 = a * x0
    v1 = g0
    x1 = x0 - rate * v1
    glook = a * (x1 - rate * beta * v1)
    v2 = beta * v1 + glook
    answer = x1 - rate * v2
    x, v = x0, 0.0
    for _ in range(2):
        look = x - rate * beta * v
        v = beta * v + a * look
        x = x - rate * v
    return Case(
        f"Let f(x)=({a}/2)x² and use Nesterov updates with η={rate}, β={beta}, x₀={x0}, v₀=0. "
        "After two steps, what is x₂? Round to four decimal places.",
        f"The first velocity is {v1}; using the next lookahead gives x₂={answer:.4f}.",
        round(answer, 4), round(x, 4), "closed two-step Nesterov expansion checked by simulation",
        "The second gradient uses the lookahead x₁−ηβv₁.",
        "Compute v₁, x₁, then the lookahead, v₂, and x₂ in order.",
    )


def multivariate_regression(rng, level):
    slope, intercept, target = rng.randint(-3, 4), rng.randint(-2, 3), rng.randint(-2, 3)
    xs = [-2, -1, 1, 2]
    ys = [intercept + slope * x for x in xs]
    answer = intercept + slope * target
    candidates = []
    for b in range(-10, 11):
        a = round(sum(y - b * x for x, y in zip(xs, ys)) / len(xs))
        error = sum((y - (a + b * x)) ** 2 for x, y in zip(xs, ys))
        candidates.append((error, a, b))
    _, a_fit, b_fit = min(candidates)
    checked = a_fit + b_fit * target
    return Case(
        f"A multivariate regression has one predictor x and intercept. Training data are {(list(zip(xs, ys)))}. "
        f"Using least squares, predict y when x={target}.",
        f"The fitted line is y={intercept}+({slope})x, so the requested prediction is {answer}.",
        answer, checked, "orthogonal-design least squares checked by integer SSE enumeration",
        "Estimate the intercept and slope from the symmetric predictor values.",
        "Check candidate integer slopes by squared residual error, then predict at the requested x.",
    )


def multivariate_regression_alt(rng, level):
    slope, intercept, target = rng.randint(-4, 4), rng.randint(-3, 3), rng.randint(-2, 2)
    xs = [-3, -1, 1, 3]
    ys = [intercept + slope * x for x in xs]
    numerator = sum(x * y for x, y in zip(xs, ys))
    denominator = sum(x * x for x in xs)
    answer = intercept + (numerator // denominator) * target
    checked = round(sum(ys) / len(ys)) + round(numerator / denominator) * target
    return Case(
        f"Fit an intercept and one predictor by least squares to data {(list(zip(xs, ys)))}. "
        f"What value is predicted at x={target}?",
        f"The symmetric x values give intercept {intercept} and slope {slope}; prediction={answer}.",
        answer, checked, "normal-equation sums for a symmetric design",
        "With predictor values symmetric around zero, the intercept is the mean response.",
        "Compute slope as Σxy/Σx² and substitute the requested x.",
    )


def mv_mle(rng, level):
    center, spread, n = rng.randint(-4, 4), rng.randint(1, 4), 4 + level
    values = [center - spread, center, center, center + spread]
    values += [center] * (n - 4)
    mean = sum(values) / n
    answer = sum((x - mean) ** 2 for x in values) / n
    checked = (spread ** 2 + spread ** 2) / n
    return Case(
        f"Assume a multivariate normal with unknown mean vector and covariance. For first-coordinate observations "
        f"{values}, what is the maximum-likelihood estimate of that coordinate's variance?",
        f"The MLE uses divisor n: the mean is {mean:g} and the squared deviations sum to {2 * spread ** 2}; "
        f"the estimate is {answer:g}.",
        round(answer, 4), round(checked, 4), "Gaussian covariance MLE with divisor n",
        "The Gaussian covariance MLE divides the centered sum of products by n, not n−1.",
        "Compute the sample mean, sum squared deviations, and divide by the observation count.",
    )


def mv_mle_alt(rng, level):
    a, b = rng.randint(1, 4), rng.randint(1, 4)
    values = [0, 0, a, -a, b, -b]
    mean = sum(values) / len(values)
    answer = sum((x - mean) ** 2 for x in values) / len(values)
    checked = (2 * a * a + 2 * b * b) / 6
    return Case(
        f"A Gaussian sample's observed first coordinates are {values}. What is the maximum-likelihood estimate "
        "of the first-coordinate variance?",
        f"The mean is {mean:g}; the MLE variance is the average squared deviation, {answer:g}.",
        round(answer, 4), round(checked, 4), "centered Gaussian likelihood MLE checked by paired deviations",
        "Use the Gaussian likelihood estimate with divisor n.",
        "The values occur in opposite pairs, so add their squared magnitudes and divide by six.",
    )


BUILDERS = {
    "lda_qda_gaussian": lda_qda,
    "list_ranking": list_ranking,
    "manova": manova,
    "mean_vector_sampling": mean_vector_sampling,
    "momentum_nag": momentum_nag,
    "multivariate_regression": multivariate_regression,
    "mv_mle": mv_mle,
}
ALTERNATES = {
    "lda_qda_gaussian": lda_qda_alt,
    "list_ranking": list_ranking_alt,
    "manova": manova_alt,
    "mean_vector_sampling": mean_vector_sampling_alt,
    "momentum_nag": momentum_nag_alt,
    "multivariate_regression": multivariate_regression_alt,
    "mv_mle": mv_mle_alt,
}


def generate(seed=0):
    return generate_cases(FAMILY, BUILDERS, ALTERNATES, seed)


if __name__ == "__main__":
    write_items(FAMILY, generate())
