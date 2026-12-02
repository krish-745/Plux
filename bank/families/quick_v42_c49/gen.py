"""Deterministic numeric quick checks for bank v42 chunk 49."""

from fractions import Fraction
from bank.common import write_items
from bank.families.quick_check import Case, generate as generate_cases


FAMILY = "quick_v42_c49"


def case(prompt, result, checked, method, work, nudge, step):
    return Case(prompt, work, result, checked, method, nudge, step)


def probability_bound(rng, level):
    universe = set(range(8 + level))
    cut = 1 + level
    events = [set(range(cut)), set(range(2, 2 + cut)), {0, 4 + level}]
    event_counts = [len(event) for event in events]
    bound = min(len(universe), sum(event_counts))
    # Independent check: enumerate every event/outcome membership before capping.
    enumerated_sum = sum(1 for event in events for outcome in universe if outcome in event)
    prompt = (f"An outcome is chosen uniformly from {sorted(universe)}. Three events contain "
              f"{[sorted(event) for event in events]}. Using the union bound, what is the upper bound "
              f"on the number of outcomes in their union, capped by the sample-space size?")
    return case(prompt, bound, min(len(universe), enumerated_sum),
                "sum event cardinalities capped at sample-space size; exhaustive outcome enumeration",
                f"The event sizes are {event_counts}, so the union bound is their sum, capped at {len(universe)}.",
                "Add the event sizes before considering overlap.",
                "The sample space itself gives an upper cap.")


def probability_bound_enum(rng, level):
    n = 12 + level
    events = [{i for i in range(n) if i % (4 + level) == 0},
              {i for i in range(n) if i % (5 + level) == 1},
              {i for i in range(n) if i in {0, 5}}]
    probability_sum = sum((Fraction(len(event), n) for event in events), Fraction())
    bound = min(Fraction(1), probability_sum)
    prompt = (f"A uniform sample space has outcomes 0 through {n-1}; three events are "
              f"{[sorted(event) for event in events]}. What is the union-bound upper bound on the "
              "union probability, capped at 1, as a decimal?")
    return case(prompt, bound, min(Fraction(1), sum((Fraction(sum(i in event for event in events), n)
                                                      for i in range(n)), Fraction())),
                "sum of event probabilities capped at one; exhaustive outcome enumeration",
                f"The event probabilities sum to {probability_sum}; cap that at 1 to obtain {bound}.",
                "Add the individual event probabilities; overlap does not reduce the union bound.",
                "Cap the result at 1, then round to four decimal places.")


def linear_variance(rng, level):
    a, b = 2 + level, 1 + level
    vx, vy = 2 + level, 3 + level
    result = a*a*vx + b*b*vy
    covariance = [[vx, 0], [0, vy]]
    coefficients = [a, b]
    checked = sum(coefficients[i] * covariance[i][j] * coefficients[j]
                  for i in range(2) for j in range(2))
    prompt = (f"Let X and Y be independent normal variables with variances {vx} and {vy}. For "
              f"W = {a}X + {b}Y, what is Var(W)?")
    return case(prompt, result, checked, "independent-normal variance formula; enumerated covariance-matrix quadratic form",
                f"Independence removes the covariance term, so Var(W) = {a}^2({vx}) + {b}^2({vy}) = {result}.",
                "For independent variables, variances add after scaling by squared coefficients.",
                "Square each coefficient, multiply by its variable's variance, and add.")


def linear_covariance(rng, level):
    coeff = [1 + level, -2, 2 + level]
    cov = [[2 + level, 1, 0], [1, 3 + level, 1], [0, 1, 4 + level]]
    result = sum(coeff[i] * cov[i][j] * coeff[j] for i in range(3) for j in range(3))
    # Enumerate every covariance-matrix cell as a separately accumulated term.
    terms = [coeff[i] * coeff[j] * cov[i][j] for i in range(3) for j in range(3)]
    prompt = f"A random vector has covariance matrix {cov}. For coefficients {coeff}, what is the variance of their linear combination?"
    return case(prompt, result, sum(terms), "quadratic form c-transpose Sigma c; enumerated covariance-cell sum",
                f"The variance is c-transpose Sigma c = {result}.",
                "Use every covariance entry, including off-diagonal entries.",
                "Sum coefficient_i times covariance_ij times coefficient_j over all ordered pairs.")


def quadratic_trace(rng, level):
    variances = [1 + level, 2, 3 + level]
    weights = [2, 1 + level, 1]
    result = sum(w*v for w, v in zip(weights, variances))
    # Enumerate the diagonal quadratic-form terms directly.
    checked = sum(weights[i] * variances[i] for i in range(len(weights)))
    prompt = (f"Independent centered normal variables have variances {variances}. For the diagonal "
              f"quadratic form Q = {weights[0]}X1^2 + {weights[1]}X2^2 + {weights[2]}X3^2, what is E[Q]?")
    return case(prompt, result, checked, "trace(A Sigma) expectation; enumerated diagonal terms",
                f"Each squared variable has expectation equal to its variance, giving E[Q] = {result}.",
                "For a centered variable, E[X squared] is its variance.",
                "Multiply each variance by its quadratic-form coefficient and add.")


def quadratic_df(rng, level):
    df = 3 + level
    weights = [1] * df
    result = sum(weights)
    # Count the unit eigenvalues that define the chi-square degrees of freedom.
    checked = len([weight for weight in weights if weight == 1])
    prompt = f"Q is the sum of squares of {df} independent standard normal variables. What is the degrees of freedom of its chi-square distribution?"
    return case(prompt, result, checked, "count of unit eigenvalues; enumerated chi-square terms",
                f"A sum of {df} independent standard-normal squares has a chi-square distribution with {df} degrees of freedom.",
                "Each independent standard-normal square contributes one degree of freedom.",
                "Count the squared standard-normal terms.")


def pso_step(rng, level):
    x, velocity, personal, global_best = 2 + level, -1, 1, 0
    inertia, c1, c2, r1, r2 = 1, 1, 2, 1, 1
    updated_velocity = inertia*velocity + c1*r1*(personal-x) + c2*r2*(global_best-x)
    position = x + updated_velocity
    # Simulate the update as sequential assignments with the supplied draws.
    simulated = velocity
    simulated = simulated*inertia
    simulated += c1*r1*(personal-x)
    simulated += c2*r2*(global_best-x)
    simulated_position = x + simulated
    prompt = (f"One particle has position {x}, velocity {velocity}, personal best {personal}, and "
              f"global best {global_best}. With inertia {inertia}, c1={c1}, c2={c2}, and random "
              f"draws r1=r2=1, what is its new position after one standard PSO update?")
    return case(prompt, position, simulated_position, "PSO velocity equation and position update; sequential simulation",
                f"The updated velocity is {updated_velocity}; adding it to {x} gives position {position}.",
                "Update velocity from inertia and the personal and global attraction terms.",
                "Then add the updated velocity to the old position.")


def pso_distance(rng, level):
    positions = [1 + level, 4 + level, 7 + level]
    target = 3
    distances = [abs(position-target) for position in positions]
    result = positions[distances.index(min(distances))]
    # Brute-force the nearest particle by comparing all position-target pairs.
    checked = min(((abs(p-target), p) for p in positions))[1]
    prompt = f"Three one-dimensional particles are at {positions}; their target is position {target}. Which particle position is nearest to the target?"
    return case(prompt, result, checked, "minimum absolute-distance search; exhaustive pair enumeration",
                f"Their distances are {distances}, so the nearest particle is at {result}.",
                "Compare absolute distance from each position to the target.",
                "Choose the position with the smallest absolute difference.")


def regression_slope(rng, level):
    xs = [0, 1, 2]
    ys = [1 + level, 4 + level, 11 + level]
    first_difference = (ys[1]-ys[0]) / (xs[1]-xs[0])
    second_difference = (ys[2]-ys[1]) / (xs[2]-xs[1])
    coefficient = (second_difference-first_difference) / (xs[2]-xs[0])
    result = Fraction(coefficient)
    # Check by the second finite difference for equally spaced quadratic inputs.
    checked = Fraction(ys[2] - 2*ys[1] + ys[0], 2)
    prompt = f"Fit a quadratic polynomial through x={xs}, y={ys} using basis 1, x, x^2. What is the fitted coefficient of x^2?"
    return case(prompt, result, checked, "quadratic divided differences; enumerated second finite difference",
                f"The first differences are {first_difference} and {second_difference}; their change over the full x interval gives x-squared coefficient {result}.",
                "For equally spaced x values, the second finite difference is twice the quadratic coefficient.",
                "Divide the second finite difference by 2.")


def regression_prediction(rng, level):
    xs = [0, 1, 3]
    ys = [1, 4 + level, 16]
    at = 2
    basis_weights = [Fraction(-1, 3), Fraction(1), Fraction(1, 3)]
    result = sum(weight*y for weight, y in zip(basis_weights, ys))
    # Independently recover coefficients from divided differences, then evaluate.
    d01 = Fraction(ys[1]-ys[0], xs[1]-xs[0])
    d13 = Fraction(ys[2]-ys[1], xs[2]-xs[1])
    quadratic = (d13-d01) / (xs[2]-xs[0])
    linear = d01 - quadratic
    checked = ys[0] + linear*at + quadratic*at*at
    prompt = f"Interpolate a quadratic using basis 1, x, x^2 through x={xs}, y={ys}. What value does the fitted polynomial predict at x={at}?"
    return case(prompt, result, checked, "Lagrange basis evaluation; independently evaluated divided-difference coefficients",
                f"The Lagrange basis weights at x={at} are {basis_weights}; the prediction is {result}.",
                "Evaluate each quadratic Lagrange basis polynomial at the requested x value.",
                "Multiply each y value by its basis weight and add; round to four decimal places.")


def dirichlet_predictive(rng, level):
    alpha = [1 + level, 2, 3]
    counts = [2, 1 + level, 1]
    category = 1
    result = Fraction(alpha[category] + counts[category], sum(alpha) + sum(counts))
    # Enumerate the posterior concentration by category, then take its share.
    posterior = [prior + observed for prior, observed in zip(alpha, counts)]
    checked = Fraction(posterior[category], sum(posterior))
    prompt = f"A three-category Dirichlet prior has parameters {alpha}; observed counts are {counts}. What is the posterior predictive probability of category {category}?"
    return case(prompt, result, checked, "Dirichlet posterior predictive parameter ratio; enumerated posterior concentrations",
                f"The posterior parameters are {posterior}; category {category}'s share is {result}.",
                "Add observed counts to the prior parameters.",
                "Divide the updated parameter for the requested category by the sum of updated parameters.")


def dirichlet_remaining(rng, level):
    alpha = [2, 3 + level, 4]
    counts = [1, 2, 1 + level]
    result = sum(alpha) + sum(counts)
    # Enumerate each prior and observed contribution individually.
    checked = sum(alpha[i] + counts[i] for i in range(len(alpha)))
    prompt = f"A Dirichlet prior has parameters {alpha}, and observed category counts are {counts}. What is the total posterior concentration?"
    return case(prompt, result, checked, "sum of prior plus observed counts; enumerated category totals",
                f"Adding counts to prior parameters gives total concentration {result}.",
                "Each posterior parameter is its prior value plus its observed count.",
                "Add all prior parameters and all observed counts.")


def kernel_estimate(rng, level):
    xs = [0, 1, 2]
    ys = [1 + level, 3, 8 - level]
    query = 1
    weights = [max(0, 2-abs(query-x)) for x in xs]
    result = Fraction(sum(w*y for w, y in zip(weights, ys)), sum(weights))
    # Independently enumerate the weighted observations as repeated unit weights.
    expanded = [y for w, y in zip(weights, ys) for _ in range(w)]
    checked = Fraction(sum(expanded), len(expanded))
    prompt = f"Use triangular kernel weights max(0, 2 - |{query} - x|) on data x={xs}, y={ys}. What is the kernel-smoothed estimate at x={query}?"
    return case(prompt, result, checked, "triangular-kernel weighted mean; enumerated repeated weighted observations",
                f"The weights are {weights}; their weighted mean is {result}.",
                "Compute a kernel weight for each observation using its distance from the query.",
                "Divide the weighted sum of y values by the sum of weights, then round to four places.")


def kernel_local_constant(rng, level):
    xs = [0, 2, 4]
    ys = [2, 5 + level, 9]
    query = 2
    weights = [3-abs(query-x) for x in xs]
    weighted = [weight*value for weight, value in zip(weights, ys)]
    result = Fraction(sum(weighted), sum(weights))
    # Enumerate numerator and denominator contributions in separate passes.
    numerator = sum(weight*value for weight, value in zip(weights, ys))
    denominator = sum(weights[i] for i in range(len(xs)))
    checked = Fraction(numerator, denominator)
    prompt = f"At query x={query}, use kernel weights max(0, 3 - |{query} - x|) on x={xs}, y={ys}. What is the local-constant kernel estimate?"
    return case(prompt, result, checked, "kernel weighted mean; separately enumerated numerator and denominator",
                f"The weights are {weights}, so the estimate is {result}.",
                "Calculate the three weights from the query-to-observation distances.",
                "Sum weight times response, divide by total weight, then round to four places.")


BUILDERS = {
    "mv_probability_inequalities": probability_bound,
    "mvn_linear_functions": linear_variance,
    "mvn_quadratic_forms": quadratic_trace,
    "nia_pso": pso_step,
    "nonlinear_regression": regression_slope,
    "nonparametric_bayes": dirichlet_predictive,
    "nonparametric_regression": kernel_estimate,
}

ALTERNATES = {
    "mv_probability_inequalities": probability_bound_enum,
    "mvn_linear_functions": linear_covariance,
    "mvn_quadratic_forms": quadratic_df,
    "nia_pso": pso_distance,
    "nonlinear_regression": regression_prediction,
    "nonparametric_bayes": dirichlet_remaining,
    "nonparametric_regression": kernel_local_constant,
}


def generate(seed=0):
    return generate_cases(FAMILY, BUILDERS, ALTERNATES, seed)


if __name__ == "__main__":
    write_items(FAMILY, generate())
