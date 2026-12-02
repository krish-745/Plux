"""Numeric quick checks for the bank v42 chunk 50 units."""

from fractions import Fraction
from itertools import product

from bank.common import write_items
from bank.families.quick_check import Case, generate as generate_cases


FAMILY = "quick_v42_c50"


def _case(prompt, result, checked, method, work, nudge, step):
    return Case(prompt, work, result, checked, method, nudge, step)


# The normalized-state builders ask for a computational-basis measurement
# probability. The answer is an amplitude magnitude squared divided by norm.


def orthonormal_probability(rng, level):
    amplitudes = [rng.randrange(1, 5 + level) for _ in range(3)]
    index = rng.randrange(3)
    denominator = sum(value * value for value in amplitudes)
    result = Fraction(amplitudes[index] ** 2, denominator)
    outcomes = [Fraction(value * value, denominator) for value in amplitudes]
    checked = sum(probability for i, probability in enumerate(outcomes) if i == index)
    return _case(
        f"A normalized real state has unnormalized amplitudes {amplitudes} in the computational basis. "
        f"What is the probability of measuring basis state |{index}>?",
        result, checked, "squared selected amplitude divided by squared norm",
        f"The squared norm is {denominator}; the selected amplitude contributes {amplitudes[index]}^2.",
        "For a normalized state, the measurement probability is the squared magnitude of the selected amplitude.",
        "Divide the selected amplitude's square by the sum of all amplitude squares.",
    )


def orthonormal_enumeration(rng, level):
    amplitudes = [rng.randrange(1, 4 + level) for _ in range(4)]
    index = rng.randrange(4)
    norm_squared = sum(a * a for a in amplitudes)
    result = Fraction(amplitudes[index] ** 2, norm_squared)
    states = list(product(range(4), repeat=1))
    checked = sum(Fraction(amplitudes[i] ** 2, norm_squared) for (i,) in states if i == index)
    return _case(
        f"A normalized four dimensional real state is proportional to amplitudes {amplitudes}. "
        f"What is the probability of measuring basis state |{index}>?",
        result, checked, "enumerated basis outcome probability",
        f"Normalize by the squared norm {norm_squared}; outcome |{index}> has squared amplitude {amplitudes[index] ** 2}.",
        "Normalization divides each amplitude by the square root of the sum of squared amplitudes.",
        "Square the selected amplitude and divide by the sum of all four squared amplitudes.",
    )


# Gaussian maximum likelihood estimates for known-variance samples.


def gaussian_mean(rng, level):
    values = [rng.randrange(-4, 8) for _ in range(3 + level)]
    result = Fraction(sum(values), len(values))
    checked = sum(Fraction(value, len(values)) for value in values)
    return _case(
        f"Independent observations from a Gaussian with unknown mean are {values}; variance is known. "
        "What is the maximum-likelihood estimate of the mean? Give a decimal to 4 places.",
        result, checked, "Gaussian mean MLE by arithmetic mean",
        f"The Gaussian mean MLE is the sample mean: sum {sum(values)} divided by {len(values)} observations.",
        "For known Gaussian variance, maximize the likelihood by averaging the observations.",
        "Add the observations and divide by their count.",
    )


def gaussian_variance(rng, level):
    values = [rng.randrange(-3, 7) for _ in range(4 + level)]
    mean = Fraction(sum(values), len(values))
    centered = [Fraction(value) - mean for value in values]
    result = sum((delta * delta for delta in centered), Fraction()) / len(values)
    # The second formula uses E[X^2] - E[X]^2.
    checked = Fraction(sum(value * value for value in values), len(values)) - mean * mean
    return _case(
        f"Gaussian observations with unknown mean and variance are {values}. "
        "What is the maximum-likelihood variance estimate? Give a decimal to 4 places.",
        result, checked, "Gaussian variance MLE using centered squared deviations",
        f"The MLE divides squared deviations from mean {mean} by n={len(values)} (not n-1).",
        "For the maximum-likelihood variance, use the fitted sample mean and divide by n.",
        "Compute the mean, sum squared deviations, and divide by the number of observations.",
    )


# Truncated power series evaluated at a numeric input.


def series_exponential(rng, level):
    x = rng.randrange(1, 4)
    terms = 4 + level
    term = Fraction(1)
    result = Fraction(0)
    for k in range(terms):
        if k:
            term *= Fraction(x, k)
        result += term
    checked = sum((Fraction(x ** k, __import__("math").factorial(k)) for k in range(terms)), Fraction())
    return _case(
        f"Using the power series for exp(x), what is the order-{terms - 1} partial sum at x={x}? "
        "Give a decimal to 4 places.",
        result, checked, "exponential power series recurrence",
        f"Start with term 1 and repeatedly multiply by x/k; sum the first {terms} terms.",
        "The exponential series is the sum of x^k/k! beginning with k=0.",
        f"Include terms k=0 through k={terms - 1}, then evaluate the finite sum.",
    )


def series_geometric(rng, level):
    numerator = rng.randrange(1, 3)
    denominator = numerator + rng.randrange(2, 5)
    x = Fraction(numerator, denominator)
    terms = 3 + level
    result = sum((x ** k for k in range(terms)), Fraction())
    # Finite geometric sum independently evaluated by its closed form.
    checked = (1 - x ** terms) / (1 - x)
    return _case(
        f"For the geometric power series 1 + x + x^2 + ..., what is the partial sum through "
        f"degree {terms - 1} at x={x}? Give a decimal to 4 places.",
        result, checked, "finite geometric power series sum",
        f"Add the {terms} terms from degree 0 through {terms - 1}.",
        "This is a finite geometric series with first term 1 and ratio x.",
        "Use (1 - x^n)/(1 - x) for n included terms.",
    )


# Bernoulli data likelihoods and additive noise probabilities.


def bernoulli_likelihood(rng, level):
    p = Fraction(rng.randrange(2, 8), 10)
    observations = [rng.randrange(2) for _ in range(4 + level)]
    successes = sum(observations)
    result = p ** successes * (1 - p) ** (len(observations) - successes)
    checked = Fraction(1)
    for observation in observations:
        checked *= p if observation else 1 - p
    return _case(
        f"Binary data are {observations}, modeled as independent Bernoulli(p={p}). "
        "What is the probability of this ordered data sequence? Give a decimal to 4 places.",
        result, checked, "Bernoulli sequence likelihood from success and failure counts",
        f"There are {successes} successes and {len(observations) - successes} failures.",
        "Multiply p once for each 1 and 1-p once for each 0.",
        "Raise p to the number of ones and 1-p to the number of zeros, then multiply.",
    )


def noise_probability(rng, level):
    flips = rng.randrange(1, 4 + level)
    p = Fraction(rng.randrange(1, 4), 10)
    sequence = (1,) * flips + (0,) * (flips + 1)
    result = p ** flips * (1 - p) ** (flips + 1)
    # Enumerate all vectors, then select the one specified in the stem.
    vectors = product((0, 1), repeat=len(sequence))
    checked = sum(
        (p ** sum(vector) * (1 - p) ** (len(vector) - sum(vector))
         for vector in vectors
         if vector == sequence),
        Fraction(),
    )
    return _case(
        f"Independent binary noise bits flip with probability {p}. For a specified sequence of "
        f"{len(sequence)} bits containing exactly {flips} flips, what is the probability of that sequence? "
        "Give a decimal to 4 places.",
        result, checked, "independent binary noise sequence probability",
        f"The specified sequence has {flips} flips and {flips + 1} non-flips.",
        "For one specified sequence, multiply the flip and non-flip probabilities for its positions.",
        "Use p for each flipped bit and 1-p for each unchanged bit.",
    )


# Bayesian network joint probabilities and marginalization.


def bayes_joint(rng, level):
    p_root = Fraction(rng.randrange(2, 8), 10)
    cond = [Fraction(rng.randrange(1, 9), 10) for _ in range(2)]
    root_value = rng.randrange(2)
    child_value = rng.randrange(2)
    root_factor = p_root if root_value else 1 - p_root
    p_child = cond[root_value] if child_value else 1 - cond[root_value]
    result = root_factor * p_child
    # Enumerate assignments in the joint distribution and select the requested one.
    assignments = product((0, 1), repeat=2)
    checked = sum(
        ((p_root if a else 1 - p_root)
         * (cond[a] if b else 1 - cond[a])
         for a, b in assignments if (a, b) == (root_value, child_value)),
        Fraction(),
    )
    return _case(
        f"In a two-node Bayesian network A -> B, P(A=1)={p_root}, P(B=1|A=0)={cond[0]}, "
        f"and P(B=1|A=1)={cond[1]}. What is P(A={root_value}, B={child_value})? "
        "Give a decimal to 4 places.",
        result, checked, "Bayesian network joint factorization",
        "The joint probability is P(A) multiplied by P(B|A).",
        "Select the probability for the stated value of A, then the conditional probability for B.",
        "Multiply the prior factor for A by the conditional factor for B.",
    )


def bayes_marginal(rng, level):
    p_root = Fraction(rng.randrange(2, 8), 10)
    cond = [Fraction(rng.randrange(1, 9), 10) for _ in range(2)]
    result = (1 - p_root) * cond[0] + p_root * cond[1]
    checked = sum(
        ((p_root if a else 1 - p_root) * cond[a] for a in (0, 1)),
        Fraction(),
    )
    return _case(
        f"A binary Bayesian network has P(A=1)={p_root}, P(B=1|A=0)={cond[0]}, and "
        f"P(B=1|A=1)={cond[1]}. What is the marginal probability P(B=1)? Give a decimal to 4 places.",
        result, checked, "Bayesian network marginal by total probability",
        "Marginalize A by summing the two mutually exclusive cases for A.",
        "Weight each conditional probability by the probability of its parent assignment.",
        "Add P(A=0)P(B=1|A=0) and P(A=1)P(B=1|A=1).",
    )
# Phase-estimation readouts for exactly representable binary phases.


def phase_readout(rng, level):
    bits = 2 + level
    numerator = rng.randrange(1, 2 ** bits)
    phase = Fraction(numerator, 2 ** bits)
    result = phase
    checked = Fraction(int(phase * (2 ** bits)), 2 ** bits)
    return _case(
        f"An ideal quantum phase estimation circuit uses {bits} readout qubits and returns bit pattern "
        f"{numerator:0{bits}b}. What phase fraction in [0,1) does this pattern encode? Give a decimal to 4 places.",
        result, checked, "binary phase readout conversion",
        f"Interpret the bit pattern as integer {numerator}; divide by 2^{bits}.",
        "The readout bits encode an integer m corresponding to phase m/2^t.",
        "Convert the binary pattern to an integer, then divide by the number of readout outcomes.",
    )


def phase_resolution(rng, level):
    bits = 2 + level
    denominator = 2 ** bits
    result = Fraction(1, denominator)
    grid = [Fraction(k, denominator) for k in range(denominator)]
    checked = min(b - a for a, b in zip(grid, grid[1:]))
    return _case(
        f"An ideal phase estimation circuit uses {bits} readout qubits. What is the spacing between "
        "adjacent exactly representable phase values? Give a decimal to 4 places.",
        result, checked, "enumerated adjacent phase-grid spacing",
        f"There are 2^{bits} evenly spaced phase outcomes over an interval of length 1.",
        "The readout grid has 2^t equally spaced values.",
        "Divide the unit interval by the number of possible readout bit strings.",
    )


# Reparameterized Gaussian samples.


def reparameterized_sample(rng, level):
    mu = rng.randrange(-3, 5)
    sigma = rng.randrange(1, 5)
    epsilon = rng.randrange(-2, 3)
    result = Fraction(mu) + sigma * epsilon
    checked = sum((Fraction(mu), Fraction(sigma * epsilon)), Fraction())
    return _case(
        f"Using z=mu+sigma*epsilon, compute z for mu={mu}, sigma={sigma}, and epsilon={epsilon}.",
        result, checked, "Gaussian reparameterization transform",
        "Scale epsilon by sigma, then add mu.",
        "The reparameterization transform is an affine function of the standard noise sample.",
        "Multiply sigma and epsilon, then add mu.",
    )


def reparameterized_batch(rng, level):
    mu = rng.randrange(-2, 4)
    sigma = rng.randrange(1, 4)
    noises = [rng.randrange(-2, 3) for _ in range(3 + level)]
    samples = [mu + sigma * noise for noise in noises]
    result = Fraction(sum(samples), len(samples))
    checked = Fraction(len(noises) * mu + sigma * sum(noises), len(noises))
    return _case(
        f"Reparameterized samples use z_i=mu+sigma*epsilon_i with mu={mu}, sigma={sigma}, "
        f"and noise values {noises}. What is their sample mean?",
        result, checked, "mean of reparameterized Gaussian samples",
        "Transform each noise value and average the resulting samples.",
        "A fixed affine transform sends the noise sample mean to the output sample mean.",
        "Use mean(z)=mu+sigma*mean(epsilon).",
    )


# Discrete decision risks.


def decision_risk(rng, level):
    p = Fraction(rng.randrange(2, 9), 10)
    loss0 = rng.randrange(1, 8 + level)
    loss1 = rng.randrange(1, 8 + level)
    risks = [p * loss0, (1 - p) * loss1]
    result = min(risks)
    checked = min(
        sum((probability * loss for state, probability in ((0, 1 - p), (1, p))
             for loss in ([loss0] if state == 1 else [0])), Fraction()),
        sum((probability * loss for state, probability in ((0, 1 - p), (1, p))
             for loss in ([loss1] if state == 0 else [0])), Fraction()),
    )
    return _case(
        f"A binary state is 1 with probability {p}. Action 0 has loss {loss0} only when the state is 1; "
        f"action 1 has loss {loss1} only when the state is 0. What is the minimum expected loss? "
        "Give a decimal to 4 places.",
        result, checked, "Bayes risk by comparing action expected losses",
        f"Action 0 risk is p*{loss0}; action 1 risk is (1-p)*{loss1}.",
        "Compute expected loss separately for each available action.",
        "Choose the smaller of the two probability-weighted losses.",
    )


def decision_enumeration(rng, level):
    p = Fraction(rng.randrange(2, 9), 10)
    losses = [(rng.randrange(1, 7 + level), rng.randrange(1, 7 + level)) for _ in range(2)]
    action_risks = [
        sum((prob * (loss[1] if state else loss[0]) for state, prob in ((0, 1 - p), (1, p))), Fraction())
        for loss in losses
    ]
    result = min(action_risks)
    # Enumerate state and action pairs, accumulating each action's expectation.
    enumerated = []
    for action in range(2):
        enumerated.append(sum(
            (prob * losses[action][state] for state, prob in ((0, 1 - p), (1, p))),
            Fraction(),
        ))
    checked = min(enumerated)
    return _case(
        f"A binary state has P(state=1)={p}. Two actions have losses (state 0, state 1): "
        f"{losses}. What is the minimum Bayes risk? Give a decimal to 4 places.",
        result, checked, "enumerated expected losses over state outcomes",
        "For each action, weight its two state-specific losses by the state probabilities.",
        "Expected loss is the probability-weighted sum across possible states.",
        "Calculate both action risks and select the smaller.",
    )


BUILDERS = {
    "orthonormal_states": orthonormal_probability,
    "parametric_density_estimation": gaussian_mean,
    "power_series_method": series_exponential,
    "probabilistic_data_models": bernoulli_likelihood,
    "probabilistic_graphical_models": bayes_joint,
    "quantum_phase_estimation": phase_readout,
    "reparameterization_trick": reparameterized_sample,
    "risk_loss_decision": decision_risk,
}
ALTERNATES = {
    "orthonormal_states": orthonormal_enumeration,
    "parametric_density_estimation": gaussian_variance,
    "power_series_method": series_geometric,
    "probabilistic_data_models": noise_probability,
    "probabilistic_graphical_models": bayes_marginal,
    "quantum_phase_estimation": phase_resolution,
    "reparameterization_trick": reparameterized_batch,
    "risk_loss_decision": decision_enumeration,
}


def generate(seed=0):
    return generate_cases(FAMILY, BUILDERS, ALTERNATES, seed, require_mcq=False)


if __name__ == "__main__":
    write_items(FAMILY, generate())
