"""Numeric, independently checked exercises for v42 chunk 46."""

from fractions import Fraction

from bank.common import write_items
from bank.families.quick_check import Case, generate as generate_cases


FAMILY = "quick_v42_c46"


def conjugate_formula(rng, level):
    bound = 2 + level
    slope = rng.randrange(-2 * bound, 2 * bound + 1)
    if abs(slope) <= 2 * bound:
        result = Fraction(slope * slope, 4)
    else:
        result = Fraction(abs(slope) * bound - bound * bound)
    # Enumerate the half-step grid, which contains the exact maximizer.
    checked = max(Fraction(slope) * x - x * x
                  for x in (Fraction(i, 2) for i in range(-2 * bound, 2 * bound + 1)))
    return Case(
        f"For f(x)=x^2 on the interval [{-bound}, {bound}], evaluate "
        f"sup_x ( {slope}x - f(x) ).",
        f"The unconstrained maximizer is x={Fraction(slope, 2)}; it lies in the interval. "
        f"Substitution gives {result}.",
        result, checked, "piecewise quadratic conjugate formula; half-step enumeration",
        "The expression is a concave quadratic in x.",
        "Its vertex is at x equal to half the coefficient of x; clamp that point to the interval.",
    )


def conjugate_enumerate(rng, level):
    bound = 3 + level
    slope = 2 * rng.randrange(-bound, bound + 1)
    result = Fraction(slope * slope, 4)
    grid = [Fraction(i, 2) for i in range(-2 * bound, 2 * bound + 1)]
    checked = max(slope * x - x * x for x in grid)
    return Case(
        f"Let f(x)=x^2 for -{bound} <= x <= {bound}. What is "
        f"the convex conjugate value sup_x ({slope}x - x^2)?",
        f"Completing the square gives ({slope}/2)^2 - (x-{slope}/2)^2, "
        f"so the maximum is {result}.",
        result, checked, "complete-the-square maximum; exhaustive half-grid search",
        "Complete the square in the expression being maximized.",
        "The squared term is smallest at x equal to half the slope, which is within the interval.",
    )


def convex_diamond(rng, level):
    a, b = 2 + level + rng.randrange(3), 1 + level + rng.randrange(3)
    vertices = [(0, b), (a, 0), (0, -b), (-a, 0)]
    result = 2 * a * b
    twice_area = abs(sum(vertices[i][0] * vertices[(i + 1) % 4][1]
                         - vertices[(i + 1) % 4][0] * vertices[i][1]
                         for i in range(4)))
    checked = twice_area // 2
    return Case(
        f"A convex quadrilateral has vertices {vertices} in boundary order. "
        "What is the area of their convex hull?",
        f"The vertices form a diamond with horizontal and vertical diagonal lengths "
        f"{2*a} and {2*b}; its area is half their product, {result}.",
        result, checked, "diagonal product for a diamond; shoelace polygon area",
        "The listed points are the four tips of a diamond.",
        "Use half the product of the diagonals, or compute the polygon's shoelace sum.",
    )


def convex_parallelogram(rng, level):
    u, v = (2 + level, 1 + rng.randrange(3)), (1 + rng.randrange(3), 2 + level)
    origin = (rng.randrange(-2, 3), rng.randrange(-2, 3))
    vertices = [origin, (origin[0]+u[0], origin[1]+u[1]),
                (origin[0]+u[0]+v[0], origin[1]+u[1]+v[1]),
                (origin[0]+v[0], origin[1]+v[1])]
    result = abs(u[0] * v[1] - u[1] * v[0])
    twice_area = abs(sum(vertices[i][0] * vertices[(i + 1) % 4][1]
                         - vertices[(i + 1) % 4][0] * vertices[i][1]
                         for i in range(4)))
    checked = twice_area // 2
    return Case(
        f"These four points are the vertices of a convex parallelogram in boundary order: "
        f"{vertices}. Find its area.",
        f"Adjacent edge vectors are {u} and {v}; the absolute determinant is {result}.",
        result, checked, "edge-vector determinant; shoelace polygon area",
        "A parallelogram's area is the magnitude of the determinant of adjacent edge vectors.",
        "Subtract the first vertex to obtain the two edge vectors, then take the absolute determinant.",
    )


def correlation_fisher(rng, level):
    k = 2 + level + rng.randrange(3)
    n = 3 + k * k
    result = Fraction(1, k)
    root = next(candidate for candidate in range(1, n) if candidate * candidate == n - 3)
    checked = Fraction(1, root)
    return Case(
        f"A sample has n={n} paired observations. Using the Fisher z approximation, "
        "what is the standard error of the transformed sample correlation?",
        f"The approximation is 1/sqrt(n-3) = 1/sqrt({k*k}) = {result}.",
        result, checked, "Fisher z standard-error formula; exact square-root identity",
        "For Fisher's transformed correlation, the approximate standard error depends on n-3.",
        "Evaluate 1/sqrt(n-3).",
    )


def correlation_fisher_alt(rng, level):
    k = 3 + level
    n = 3 + k * k
    # Independent check by verifying the squared standard error times n-3 is one.
    result = Fraction(1, k)
    candidate = Fraction(1, k)
    checked = candidate if candidate * candidate * (n - 3) == 1 else Fraction(0)
    return Case(
        f"For n={n}, use the Fisher transformation approximation to find the standard "
        "error of z=atanh(r), rounded to four decimal places.",
        f"Since n-3={k*k}, the standard error is 1/{k} = {result}.",
        result, checked, "Fisher z formula; squared standard-error invariant",
        "The standard error is the reciprocal square root of n minus 3.",
        f"Here n-3 is {k*k}, a perfect square.",
    )


def covariance_sphericity(rng, level):
    p = 2 + level + rng.randrange(3)
    result = p * (p + 1) // 2 - 1
    symmetric_entries = [(i, j) for i in range(p) for j in range(i, p)]
    constraints = (p - 1) + p * (p - 1) // 2
    checked = constraints
    return Case(
        f"A {p} by {p} covariance matrix is tested for sphericity with a chi-square "
        "approximation. What are the test's degrees of freedom?",
        f"A symmetric covariance matrix has {len(symmetric_entries)} unique entries; "
        f"sphericity imposes {constraints} independent restrictions, leaving {result}.",
        result, checked, "symmetric-matrix degrees-of-freedom formula; entry/constraint enumeration",
        "Count the unique entries of a symmetric matrix, then subtract the independent restrictions.",
        "There are p(p+1)/2 entries and (p-1)+p(p-1)/2 restrictions.",
    )


def covariance_constraints(rng, level):
    p = 3 + level
    result = p * (p + 1) // 2 - 1
    diagonal_equalities = [(0, i) for i in range(1, p)]
    zero_off_diagonals = [(i, j) for i in range(p) for j in range(i + 1, p)]
    checked = len(diagonal_equalities) + len(zero_off_diagonals)
    return Case(
        f"For a {p}-variable Gaussian sample, a sphericity test uses the covariance "
        "matrix. What is the chi-square degrees of freedom?",
        f"The unrestricted symmetric matrix has {p*(p+1)//2} entries. Equal variances "
        f"give {len(diagonal_equalities)} restrictions and zero covariances give "
        f"{len(zero_off_diagonals)}; the remaining degrees of freedom are {result}.",
        result, checked, "sphericity degrees-of-freedom formula; enumerate matrix restrictions",
        "Count independent covariance entries and the restrictions under sphericity.",
        "Set the p-1 diagonal contrasts and all p(p-1)/2 off-diagonal entries to zero.",
    )


def data_reduction_weighted(rng, level):
    groups = [[rng.randrange(1, 10) for _ in range(2 + level)],
              [rng.randrange(1, 10) for _ in range(3 + level)]]
    counts = list(map(len, groups))
    means = [Fraction(sum(g), len(g)) for g in groups]
    result = sum((n * mean for n, mean in zip(counts, means)), Fraction()) / sum(counts)
    checked = Fraction(sum(map(sum, groups)), sum(counts))
    return Case(
        f"Two strata have observations {groups[0]} and {groups[1]}. "
        f"What is the overall mean after combining all sampled observations?",
        f"Weight the stratum means by their sample counts: ({counts[0]}*{means[0]} + "
        f"{counts[1]}*{means[1]})/{sum(counts)} = {result}.",
        result, checked, "weighted stratum-mean aggregation; direct pooled sum/count",
        "The strata can have different sample sizes, so do not average their means equally.",
        "Multiply each stratum mean by its count, add, and divide by the total count.",
    )


def data_reduction_variance(rng, level):
    values = [rng.randrange(-4, 8) for _ in range(4 + level)]
    mean = Fraction(sum(values), len(values))
    result = sum((Fraction(v) - mean) ** 2 for v in values) / len(values)
    checked = Fraction(sum(v * v for v in values), len(values)) - mean * mean
    return Case(
        f"Treat the values {values} as a complete population. What is their population "
        "variance after aggregation?",
        f"The mean is {mean}; averaging squared deviations gives {result}.",
        result, checked, "mean squared deviations; second-moment identity",
        "Use population variance, so divide the squared deviations by the number of values.",
        "Compute mean(x^2) minus mean(x)^2.",
    )


def naive_bayes_posterior(rng, level):
    features = 2 + level
    prior = Fraction(1 + rng.randrange(3), 5)
    observed = [rng.randrange(2) for _ in range(features)]
    likelihoods = []
    for _ in range(2):
        likelihoods.append([Fraction(1 + rng.randrange(4), 5) for _ in range(features)])
    joints = []
    for cls in range(2):
        probability = prior if cls == 1 else 1 - prior
        for bit, p1 in zip(observed, likelihoods[cls]):
            probability *= p1 if bit else 1 - p1
        joints.append(probability)
    result = joints[1] / sum(joints)
    # Enumerate the two possible class joint probabilities from the feature table.
    enumerated = []
    for cls, class_prior in ((0, 1-prior), (1, prior)):
        outcomes = [class_prior]
        for bit, p1 in zip(observed, likelihoods[cls]):
            outcomes = [value * (p1 if bit else 1-p1) for value in outcomes]
        enumerated.append(sum(outcomes))
    checked = enumerated[1] / sum(enumerated)
    return Case(
        f"A binary Naive Bayes model has P(C=1)={prior}. For observed features "
        f"{observed}, the conditional probabilities P(X_i=1|C=0) are "
        f"{[str(x) for x in likelihoods[0]]} and P(X_i=1|C=1) are "
        f"{[str(x) for x in likelihoods[1]]}. Assuming conditional independence, "
        "find P(C=1|these features), rounded to four decimal places.",
        f"Multiply the class prior by the observed-feature likelihoods: class joint "
        f"weights are {joints}; normalize the C=1 weight to get {result}.",
        result, checked, "Naive Bayes product and normalization; enumerate class joint weights",
        "For each class, multiply its prior by each observed feature's conditional likelihood.",
        "Normalize the two class joint probabilities by their sum.",
    )


def naive_bayes_odds(rng, level):
    features = 2 + level
    prior = Fraction(1, 2)
    observed = [1] * features
    likelihoods = [[Fraction(1, 4 + i) for i in range(features)],
                   [Fraction(2, 4 + i) for i in range(features)]]
    weights = []
    for cls in range(2):
        weight = prior
        for bit, p1 in zip(observed, likelihoods[cls]):
            weight *= p1 if bit else 1-p1
        weights.append(weight)
    result = weights[1] / sum(weights)
    # Enumerate all compatible assignments under each class model (single observed pattern here).
    enumerated = []
    for cls in range(2):
        p = prior
        for feature in range(features):
            p *= likelihoods[cls][feature]
        enumerated.append(p)
    checked = enumerated[1] / sum(enumerated)
    return Case(
        f"A binary Naive Bayes classifier has equal class priors and {features} "
        f"conditionally independent features, all observed as 1. For feature i, "
        f"P(X_i=1|C=0) is {[str(x) for x in likelihoods[0]]} and "
        f"P(X_i=1|C=1) is {[str(x) for x in likelihoods[1]]}. Find the posterior "
        "probability of C=1, rounded to four decimal places.",
        f"The two unnormalized weights are {weights}; dividing the C=1 weight by "
        f"their sum gives {result}.",
        result, checked, "class likelihood products; enumerate observed-pattern joint weights",
        "Conditional independence means the feature likelihoods multiply within each class.",
        "Multiply each class's likelihood by its prior, then normalize.",
    )


def ddpm_schedule(rng, level):
    steps = 2 + level
    betas = [Fraction(i + 1, 20 + 5 * level) for i in range(steps)]
    result = 1
    for beta in betas:
        result *= 1 - beta
    result = 1 - result
    checked = Fraction(0)
    for beta in betas:
        checked = beta + (1 - beta) * checked
    return Case(
        f"A diffusion model uses the variance schedule beta_t="
        f"{[str(b) for b in betas]}. Starting from clean data, what is the total "
        "forward-process noise variance after the listed steps?",
        f"The cumulative signal fraction is product(1-beta_t); its complement is {result}.",
        result, checked, "cumulative alpha product; stepwise variance recursion",
        "At each step, retain the previous signal fraction by multiplying by 1-beta.",
        "Update noise variance as beta plus (1-beta) times the previous noise variance.",
    )


def ddpm_recurrence(rng, level):
    steps = 3 + level
    betas = [Fraction(rng.randrange(1, 4), 20 + level * 5) for _ in range(steps)]
    signal = Fraction(1)
    for beta in betas:
        signal *= 1 - beta
    result = 1 - signal
    # Check by enumerating every first-noise-step contribution to final variance.
    contributions = []
    for i, beta in enumerate(betas):
        remaining = Fraction(1)
        for later in betas[i + 1:]:
            remaining *= 1 - later
        contributions.append(beta * remaining)
    checked = sum(contributions, Fraction())
    return Case(
        f"A DDPM forward chain has beta schedule {[str(b) for b in betas]}. "
        "What is the marginal noise variance after the final step?",
        f"The remaining signal fraction is {signal}, so the noise variance is {result}.",
        result, checked, "cumulative signal retention; sum propagated step-noise contributions",
        "Each step adds noise while attenuating the signal retained from earlier steps.",
        "Multiply the alpha values for the retained signal, then subtract that product from one.",
    )


def gmm_moments(rng, level):
    weights = [Fraction(1, 4), Fraction(3, 4)]
    means = [rng.randrange(-3, 2), rng.randrange(2, 7)]
    variances = [1 + level, 2 + level]
    mean = sum((w * m for w, m in zip(weights, means)), Fraction())
    result = sum((w * (var + (m - mean) ** 2)
                  for w, var, m in zip(weights, variances, means)), Fraction())
    second_moment = sum((w * (var + m * m)
                         for w, var, m in zip(weights, variances, means)), Fraction())
    checked = second_moment - mean * mean
    return Case(
        f"A two-component 1D Gaussian mixture has weights {[str(w) for w in weights]}, "
        f"means {means}, and component variances {variances}. What is the mixture "
        "variance?",
        f"The mixture mean is {mean}; the weighted within-plus-between variance is {result}.",
        result, checked, "law of total variance; second moment minus squared mean",
        "Include both each component's variance and its mean's distance from the mixture mean.",
        "Compute the weighted second moment, then subtract the square of the mixture mean.",
    )


def gmm_mean(rng, level):
    first = 1 + level
    weights = [Fraction(first, first + 2), Fraction(2, first + 2)]
    means = [rng.randrange(-2, 2), rng.randrange(3, 8)]
    result = sum((w * m for w, m in zip(weights, means)), Fraction())
    checked = Fraction(weights[0].numerator * means[0] * weights[1].denominator
                       + weights[1].numerator * means[1] * weights[0].denominator,
                       weights[0].denominator * weights[1].denominator)
    return Case(
        f"A 1D Gaussian mixture has component weights {[str(w) for w in weights]} "
        f"and means {means}. What is its overall mean?",
        f"The mixture mean is the weighted sum: {result}.",
        result, checked, "mixture expectation; common-denominator weighted-sum calculation",
        "The expectation of a mixture is the weighted average of component expectations.",
        "Multiply each component mean by its mixture weight and add.",
    )


BUILDERS = {
    "conjugate_functions": conjugate_formula,
    "convex_sets_geometry": convex_diamond,
    "correlation_sampling": correlation_fisher,
    "covariance_tests": covariance_sphericity,
    "data_reduction_sampling": data_reduction_weighted,
    "dav_naive_bayes": naive_bayes_posterior,
    "ddpm_training_sampling": ddpm_schedule,
    "ds_gmm": gmm_moments,
}
ALTERNATES = {
    "conjugate_functions": conjugate_enumerate,
    "convex_sets_geometry": convex_parallelogram,
    "correlation_sampling": correlation_fisher_alt,
    "covariance_tests": covariance_constraints,
    "data_reduction_sampling": data_reduction_variance,
    "dav_naive_bayes": naive_bayes_odds,
    "ddpm_training_sampling": ddpm_recurrence,
    "ds_gmm": gmm_mean,
}


def generate(seed=0):
    return generate_cases(FAMILY, BUILDERS, ALTERNATES, seed)


if __name__ == "__main__":
    write_items(FAMILY, generate())
