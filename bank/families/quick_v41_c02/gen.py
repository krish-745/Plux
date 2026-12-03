"""Numeric quick checks for the machine-checkable v41 C02 units."""

from fractions import Fraction

from bank.common import write_items
from bank.families.quick_check import Case, generate as generate_cases


FAMILY = "quick_v41_c02"


def _lstm_parameters(rng, level):
    inputs = 2 + level + rng.randrange(1, 5)
    hidden = 2 + level + rng.randrange(1, 5)
    result = 4 * (inputs * hidden + hidden * hidden + hidden)
    gates = [inputs * hidden + hidden * hidden + hidden for _ in range(4)]
    checked = sum(gates)
    return Case(
        f"An LSTM layer has input width {inputs} and hidden width {hidden}. Each of its four gates has a separate input matrix, recurrent matrix, and bias. How many trainable parameters are in the layer?",
        f"Each gate has {inputs}×{hidden} input weights, {hidden}×{hidden} recurrent weights, and {hidden} biases. Summing across four gates gives {result} parameters.",
        result, checked, "four-gate matrix and bias count",
        "Count the input matrix, recurrent matrix, and bias for one gate.",
        "Multiply the one-gate count by four because the gates have separate parameters.",
    )


def _lstm_enumerated(rng, level):
    inputs = 3 + level + rng.randrange(1, 5)
    hidden = 2 + level + rng.randrange(2, 6)
    result = sum(inputs * hidden + hidden * hidden + hidden for _gate in range(4))
    # Enumerate every matrix cell and bias rather than using the compact formula.
    input_cells = [(gate, i, j) for gate in range(4) for i in range(inputs) for j in range(hidden)]
    recurrent_cells = [(gate, i, j) for gate in range(4) for i in range(hidden) for j in range(hidden)]
    biases = [(gate, j) for gate in range(4) for j in range(hidden)]
    checked = len(input_cells) + len(recurrent_cells) + len(biases)
    return Case(
        f"A four-gate LSTM maps an input vector of width {inputs} to a hidden vector of width {hidden}. Every gate owns a dense input matrix, a dense recurrent matrix, and one bias per hidden unit. How many scalar parameters are stored?",
        f"Enumerating cells gives {len(input_cells)} input weights, {len(recurrent_cells)} recurrent weights, and {len(biases)} biases, for {result} total.",
        result, checked, "enumeration of all four gates' matrix cells and biases",
        "Count scalar cells in both dense matrices and the bias vector for each gate.",
        "Enumerate those cells for four gates, then add the three counts.",
    )


def _bptt_chain(rng, level):
    weight = 2 + rng.randrange(1, 4)
    steps = 2 + level + rng.randrange(1, 4)
    result = weight ** steps
    checked = 1
    for _ in range(steps):
        checked *= weight
    return Case(
        f"A scalar linear RNN has recurrence hₜ = {weight}hₜ₋₁ + xₜ. During backpropagation through time, what is ∂hₜ/∂hₜ₋{steps} when the inputs are held fixed?",
        f"The derivative passes through {steps} recurrent transitions, each contributing a factor of {weight}; the product is {result}.",
        result, checked, "chain-rule product across recurrent transitions",
        "Differentiate one recurrence step with respect to the previous hidden state.",
        f"Multiply that derivative across all {steps} transitions.",
    )


def _bptt_unrolled(rng, level):
    weight = 2 + rng.randrange(2, 5)
    steps = 2 + level + rng.randrange(1, 4)
    result = weight ** steps
    # Unroll a unit sensitivity forward, applying the local derivative at each step.
    sensitivities = [1]
    for _ in range(steps):
        sensitivities.append(weight * sensitivities[-1])
    checked = sensitivities[-1]
    return Case(
        f"In a scalar RNN, each hidden state is {weight} times the previous hidden state plus an input. If a loss depends on hₜ, what is its local backpropagation multiplier from hₜ to hₜ₋{steps}, assuming the loss derivative at hₜ is 1?",
        f"Unrolling the sensitivity gives {steps} multiplications by {weight}, so the multiplier is {result}.",
        result, checked, "explicit unrolling of hidden-state sensitivities",
        "The local derivative from one hidden state to the preceding state is the recurrence weight.",
        f"Start with sensitivity 1 at hₜ and propagate it backward {steps} times.",
    )


def _embedding_parameters(rng, level):
    vocab = 5 + level * 2 + rng.randrange(3, 9)
    width = 2 + level + rng.randrange(2, 7)
    result = vocab * width
    checked = sum(width for _token in range(vocab))
    return Case(
        f"A word-embedding table contains one learned vector of width {width} for each of {vocab} vocabulary entries. How many scalar embedding parameters does the table contain?",
        f"There are {vocab} rows with {width} values each, giving {result} scalar parameters.",
        result, checked, "vocabulary size times embedding width",
        "Each vocabulary entry contributes one full vector.",
        f"Add {width} parameters once for each of the {vocab} entries.",
    )


def _attention_scores(rng, level):
    source = 2 + level + rng.randrange(2, 7)
    target = 2 + level + rng.randrange(2, 7)
    result = source * target
    checked = sum(1 for _decoder_step in range(target) for _source_position in range(source))
    return Case(
        f"A basic encoder-decoder attention layer scores every source position at every decoder step. The source sequence has {source} positions and the decoder produces {target} steps. How many alignment scores are computed for one example?",
        f"Each of {target} decoder steps computes {source} scores, for {result} alignment scores.",
        result, checked, "decoder steps times source positions",
        "For each decoder step, count one score per source position.",
        "Enumerate the decoder-step and source-position pairs.",
    )


def _ab_absolute_difference(rng, level):
    n_a = 200 + level * 100 + rng.randrange(1, 10) * 20
    n_b = 240 + level * 100 + rng.randrange(1, 10) * 20
    c_a = 10 + rng.randrange(1, 9)
    c_b = 14 + rng.randrange(1, 9)
    rate_a, rate_b = Fraction(c_a, n_a), Fraction(c_b, n_b)
    result = 100 * (rate_b - rate_a)
    checked = Fraction(100 * (c_b * n_a - c_a * n_b), n_a * n_b)
    return Case(
        f"In an A/B test, variant A gets {c_a} conversions from {n_a} visitors and variant B gets {c_b} conversions from {n_b} visitors. What is B's absolute conversion-rate change relative to A, in percentage points?",
        f"A converts at {rate_a * 100} percent and B at {rate_b * 100} percent. Subtracting A's rate from B's gives {result} percentage points.",
        result, checked, "difference of two conversion proportions in percentage points",
        "Compute each variant's conversions divided by its own visitor count.",
        "Subtract A's conversion rate from B's, then multiply by 100 for percentage points.",
    )


def _ab_relative_lift(rng, level):
    n_a = 250 + level * 120 + rng.randrange(1, 8) * 25
    n_b = 300 + level * 120 + rng.randrange(1, 8) * 25
    c_a = 12 + rng.randrange(1, 8) * 2
    c_b = 17 + rng.randrange(1, 8) * 2
    result = 100 * (Fraction(c_b, n_b) - Fraction(c_a, n_a)) / Fraction(c_a, n_a)
    checked = Fraction(100 * (c_b * n_a - c_a * n_b), c_a * n_b)
    return Case(
        f"An A/B test observes {c_a} conversions among {n_a} visitors on A and {c_b} among {n_b} on B. What is B's relative conversion-rate lift over A, as a percent?",
        f"The relative lift is (({c_b}/{n_b}) − ({c_a}/{n_a})) ÷ ({c_a}/{n_a}) × 100, which is {result} percent.",
        result, checked, "cross-multiplied relative conversion-rate lift",
        "First compare the conversion proportions, not the raw conversion counts.",
        "Divide the change in rates by A's rate and multiply by 100.",
    )


def _ablation_accuracy_delta(rng, level):
    full_correct = 700 + level * 30 + rng.randrange(1, 8) * 10
    ablated_correct = full_correct - (25 + rng.randrange(1, 8) * 5)
    total = 1000
    result = Fraction(full_correct - ablated_correct, total) * 100
    checked = Fraction(full_correct, total) * 100 - Fraction(ablated_correct, total) * 100
    return Case(
        f"A model scores {full_correct} of {total} examples correctly. After removing one component, it scores {ablated_correct} correctly on the same set. By how many percentage points did accuracy drop?",
        f"The full model accuracy is {Fraction(full_correct, total) * 100} percent and the ablated accuracy is {Fraction(ablated_correct, total) * 100} percent. The drop is {result} percentage points.",
        result, checked, "difference in full and ablated accuracies",
        "Convert each correct-count to an accuracy using the shared evaluation-set size.",
        "Subtract the ablated model's accuracy from the full model's accuracy.",
    )


def _ablation_error_increase(rng, level):
    total = 1000
    full_correct = 720 + level * 20 + rng.randrange(1, 8) * 10
    ablated_correct = full_correct - (20 + rng.randrange(1, 8) * 5)
    full_errors, ablated_errors = total - full_correct, total - ablated_correct
    result = Fraction(100 * (ablated_errors - full_errors), full_errors)
    checked = Fraction(100 * ablated_errors, full_errors) - 100
    return Case(
        f"On a fixed set of {total} examples, a full model makes {full_errors} errors and its ablated version makes {ablated_errors}. By what percent did the error count increase relative to the full model?",
        f"The error increase is ({ablated_errors} − {full_errors}) / {full_errors} × 100, which is {result} percent.",
        result, checked, "relative increase in error count",
        "Use the full model's error count as the baseline for a relative increase.",
        "Divide the added errors by the baseline errors and multiply by 100.",
    )


BUILDERS = {
    "lstm": _lstm_parameters,
    "rnn_bptt": _bptt_chain,
    "rnn_nlp_applications": _embedding_parameters,
    "x_a_b_testing": _ab_absolute_difference,
    "x_ablation_studies": _ablation_accuracy_delta,
}
ALTERNATES = {
    "lstm": _lstm_enumerated,
    "rnn_bptt": _bptt_unrolled,
    "rnn_nlp_applications": _attention_scores,
    "x_a_b_testing": _ab_relative_lift,
    "x_ablation_studies": _ablation_error_increase,
}


def generate(seed=0):
    return generate_cases(FAMILY, BUILDERS, ALTERNATES, seed)


if __name__ == "__main__":
    write_items(FAMILY, generate())
