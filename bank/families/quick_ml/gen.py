"""Exact quick checks for model evaluation, feature operations and learning rules."""

from collections import Counter
from fractions import Fraction as F
from functools import partial
from itertools import accumulate, product
from math import prod

from bank.common import write_items
from bank.families.quick_check import Case, generate as generate_cases
from bank.families.quick_ml.alternate import ALTERNATES as SECONDARY

FAMILY = "quick_ml"


def confusion(rng, level, metric):
    tp, tn, fp, fn = [rng.randrange(2, 8 + 6 * level) for _ in range(4)]
    rows = [(1, 1)] * tp + [(0, 0)] * tn + [(0, 1)] * fp + [(1, 0)] * fn
    counts = Counter(rows)
    precision, recall = F(tp, tp + fp), F(tp, tp + fn)
    if metric == "accuracy":
        a = F(tp + tn, len(rows))
        checked = F(sum(y == guess for y, guess in rows), len(rows))
        work = f"Count both types of correct predictions: ({tp} + {tn}) / {len(rows)}."
        step = "Add the true-positive and true-negative counts and divide by all observations."
        wrongs = ((precision, "This computes precision among predicted positives."),
                  (recall, "This computes recall among real positives."),
                  (F(fp + fn, len(rows)), "This is the fraction of errors."))
        method = "confusion totals + per-observation agreement"
        name = "accuracy"
    else:
        a = F(2 * tp, 2 * tp + fp + fn)
        p = F(counts[1, 1], sum(guess for _, guess in rows))
        r = F(counts[1, 1], sum(y for y, _ in rows))
        checked = 2 / (1 / p + 1 / r)
        work = f"Precision is {precision} and recall is {recall}. Use their harmonic mean, or 2 × {tp} / (2 × {tp} + {fp} + {fn})."
        step = "The harmonic mean gives equal weight to the reciprocal of precision and the reciprocal of recall."
        wrongs = ((precision, "This gives precision alone."), (recall, "This gives recall alone."),
                  ((precision + recall) / 2, "This takes the arithmetic mean."),
                  (F(2 * tp, 2 * tp + fp), "This drops the false negatives from the denominator."),
                  (F(2 * tp, 2 * tp + fn), "This drops the false positives from the denominator."),
                  (F(tp, tp + fp + fn), "This uses intersection over union instead of F1."),
                  (F(tp, 2 * tp + fp + fn), "This doubles true positives in the denominator only."),
                  (F(tp, len(rows)), "This divides true positives by all observations."))
        method = "confusion-count identity + precision/recall harmonic mean"
        name = "positive-class F1 score"
    return Case(f"A binary classifier produces {tp} true positives, {tn} true negatives, {fp} false positives and {fn} "
                f"false negatives. What is its {name}?", work, a, checked, method,
                "Identify which outcomes enter the numerator and denominator.", step, wrongs,
                frozenset(F(i, n) for n in range(1, 2 * len(rows) + 1) for i in range(n + 1)))


def ranking(rng, level, metric):
    labels = [1] * (3 + level) + [0] * (4 + level)
    rng.shuffle(labels)
    p = sum(labels)
    ranks = [i for i, y in enumerate(labels, 1) if y]
    if metric == "roc":
        n = len(labels) - p
        wins = p * n + p * (p + 1) // 2 - sum(ranks)
        a = F(wins, p * n)
        b = F(sum(left == 1 and right == 0 for i, left in enumerate(labels) for right in labels[i + 1:]), p * n)
        prompt = "What is the ROC-AUC?"
        work = f"Positives occur at ranks {ranks}. Each one beats the lower-ranked negatives. Sum those wins and divide by {p * n}."
        step = "Each positive-negative pair contributes if the positive appears earlier in the ranking."
        method = "positive rank-sum identity + pair enumeration"
    else:
        a = sum((F(j, rank) for j, rank in enumerate(ranks, 1)), F()) / p
        previous_recall = total = F()
        for i, tp in enumerate(accumulate(labels), 1):
            recall = F(tp, p)
            total += F(tp, i) * (recall - previous_recall)
            previous_recall = recall
        b = total
        prompt = "What is the area under the step precision-recall curve (average precision, no trapezoid interpolation)?"
        work = f"Recall increases only at positive ranks {ranks}. Average the precision measured at those ranks."
        step = "At each ranked prefix, multiply its precision by the increase in recall from the previous prefix. Sum the products."
        method = "positive-rank average + threshold area integration"
    return Case(f"Model scores are distinct. Ground-truth labels from highest to lowest score are {labels} (1 is positive). {prompt}",
                work, a, b, method, "Keep the order from highest score to lowest.", step)


def mae(rng, level):
    actual = rng.sample(range(8, 42), 4 + 2 * level)
    predicted = [value + rng.randint(-7, 7) for value in actual]
    errors = [abs(a - b) for a, b in zip(actual, predicted)]
    a = F(sum(errors), len(errors))
    b = F(sum(sum(lo <= t < hi for t in range(min(actual + predicted), max(actual + predicted)))
              for lo, hi in (sorted(pair) for pair in zip(actual, predicted))), len(errors))
    return Case(f"Actual values are {actual}; predictions in matching order are {predicted}. What is the mean absolute error?",
                f"The absolute errors are {errors}. Add them and divide by {len(errors)}.",
                a, b, "absolute residuals + unit-interval distance count", "Calculate errors for paired positions.",
                "Replace every residual by its magnitude before averaging.",
                ((F(sum(x - y for x, y in zip(actual, predicted)), len(errors)), "This keeps signs on the residuals."),
                 (sum(errors), "This sums the errors without dividing.")))


def disparity(rng, level):
    totals = [rng.randrange(5, 11 + 4 * level) for _ in range(2)]
    positive = [rng.randrange(1, n) for n in totals]
    a = abs(F(positive[0], totals[0]) - F(positive[1], totals[1]))
    left, right = [[1] * k + [0] * (n - k) for k, n in zip(positive, totals)]
    b = F(abs(sum(x - y for x, y in product(left, right))), len(left) * len(right))
    return Case(f"A classifier makes positive decisions for {positive[0]} of {totals[0]} people in group A and {positive[1]} "
                f"of {totals[1]} people in group B. What is the absolute demographic parity gap?",
                f"The group selection rates are {positive[0]}/{totals[0]} and {positive[1]}/{totals[1]}. "
                "Subtract them and take the magnitude.", a, b, "difference of rates + cross-group pair enumeration",
                "Normalize each positive count by its own group size.", "Use predicted positive rates. The gap is their absolute difference.")


def scaling(rng, level, mode):
    lower = rng.randint(-8, 8)
    upper = lower + rng.randint(5, 15 + 5 * level)
    value = rng.randrange(lower + 1, upper)
    if mode == "scale":
        a = F(value - lower, upper - lower)
        b = F(sum(x < value for x in range(lower, upper)), len(range(lower, upper)))
        return Case(f"A fitted min-max scaler maps {lower} to 0 and {upper} to 1 linearly. What does it map {value} to?",
                    f"Translate the lower end to zero, then divide by width: "
                    f"({value} − ({lower})) / ({upper} − ({lower})).", a, b,
                    "affine transformation + count of unit intervals", "Find the width of the fitted range.",
                    "Subtract the fitted minimum from the value and divide by the fitted range.")
    k = rng.randint(1, 4 + level)
    steps = rng.randint(k + 1, 9 + level)
    a = lower + F(k, steps) * (upper - lower)
    b = F((steps - k) * lower + k * upper, steps)
    return Case(f"Two minority-class examples have one feature equal to {lower} and {upper}. SMOTE places a synthetic "
                f"point {k}/{steps} of the way from the first example to the second. What feature value is generated?",
                f"The difference is {upper - lower}. Add {k}/{steps} of that distance to the first value.", a, b,
                "incremental interpolation + endpoint-weighted average", "Use the orientation from the first example to the second.",
                "The first endpoint has the complementary weight to the distance fraction; the second has that fraction.")


def features(rng, level, mode):
    dims = [rng.randrange(2, 6) for _ in range(2 + level)]
    if mode == "cross":
        a, b = prod(dims), sum(1 for _ in product(*(range(d) for d in dims)))
        return Case(f"Create one indicator for each full category combination across fields with category counts {dims}. "
                    "All combinations are retained. How many indicator columns are created?",
                    f"For each category choice in one field, all categories in the next are possible. Multiply the counts {dims}.",
                    a, b, "product rule + Cartesian exhaustion", "One feature is created for each tuple of categories.",
                    "Expand each partial tuple by all categories in the next field, repeating until all fields are used.",
                    ((sum(dims), "This adds individual indicator widths without crossing them."),))
    flags = [rng.randrange(d) for d in dims]
    field = rng.randrange(len(dims))
    a = sum(dims[:field]) + flags[field]
    b = [int(i == category) for d, category in zip(dims, flags) for i in range(d)]
    column = [i for i, value in enumerate(b) if value][field]
    return Case(f"For one record, the zero-based category IDs in successive fields are {flags}, with category counts {dims}. "
                "One-hot encode every field, keeping every category, and concatenate encodings left to right. "
                f"What is the zero-based column index of the active bit for field {field} (fields are zero-based)?",
                f"The preceding fields occupy {sum(dims[:field])} columns. Add the field’s within-block index {flags[field]}.",
                a, column, "column offset formula + explicit indicator vector", "Every field contributes a separate contiguous block.",
                "Add the widths of all previous blocks, then add the requested category’s zero-based index.",
                ((flags[field], "This returns the within-field category index without the block offset."),
                 (sum(dims[:field]), "This points to the start of the field's block, ignoring the category."),
                 (a + 1, "This numbers the concatenated columns starting at one."),
                 (sum(dims[:field + 1]) + flags[field], "This includes the current block's width before adding its category.")),
                range(sum(dims)))


def neural(rng, level, mode):
    xs = rng.sample(range(-7, 8), 3 + level)
    ws = rng.sample(range(-5, 6), len(xs))
    bias = rng.randrange(-5, 6)
    total = sum(x * w for x, w in zip(xs, ws)) + bias
    expanded = bias + sum(x if w > 0 else -x for x, w in zip(xs, ws) for _ in range(abs(w)))
    if mode == "perceptron":
        threshold = rng.randrange(-4, 9)
        return Case(f"A perceptron uses inputs {xs}, weights {ws} and bias {bias}. It fires if weighted input plus bias is "
                    f"at least {threshold}. What is its signed margin above the threshold (preactivation minus threshold)?",
                    f"The paired products sum to {total - bias}; adding bias gives {total}. Subtract {threshold}.",
                    total - threshold, expanded - threshold, "weighted sum + signed repeated addition",
                    "Apply the bias before comparing to the threshold.", "Multiply paired weights and inputs, add the bias, then subtract the threshold.")
    alpha = rng.choice((2, 4, 5))
    a = max(F(total), F(total, alpha))
    b = F(expanded, alpha) if expanded < 0 else F(expanded)
    return Case(f"A neuron with inputs {xs}, weights {ws} and bias {bias} passes its preactivation through leaky ReLU with "
                f"negative slope 1/{alpha}. What is its output?", f"The weighted sum with bias is {total}. "
                "Nonnegative values pass unchanged, while negative values are multiplied by the slope.", a, b,
                "maximum-of-lines form + signed addition and piecewise activation", "First find the preactivation’s sign.",
                "Apply the negative slope only when the sum of paired products and the bias is negative.")


def penalty(rng, level, mode):
    ws = rng.sample(range(-9, 10), 3 + 2 * level)
    num = rng.randrange(1, 6)
    den = rng.randrange(num + 1, 10)
    mix = F(num, den) if mode == "elastic" else F(mode)
    a = mix * sum(map(abs, ws)) + (1 - mix) * sum(w * w for w in ws)
    b = sum((mix + (1 - mix) * abs(w) for w in ws for _ in range(abs(w))), F())
    if mode == "elastic":
        label = f"elastic-net penalty α · L1 + (1 − α) · L2² with α = {mix}"
    else:
        label = "L1 penalty" if mode else "squared L2 penalty"
    return Case(f"Weights are {ws}. What is their unscaled {label}?",
                f"The sum of magnitudes is {sum(map(abs, ws))}, and the sum of squares is {sum(w * w for w in ws)}. "
                f"The magnitude term has weight {mix}; the square term has the complementary weight.", a, b,
                "norm totals + per-coefficient unit expansion", "Separate magnitudes and squares.",
                "Sum magnitudes for L1. Sum squared coefficients for squared L2. Use the specified weights if mixing them.")


def q_update(rng, level, *, terminal=False):
    initial, reward = rng.randrange(0, 11), rng.randrange(-5, 8)
    futures = rng.sample(range(-4, 18), 3 + level)
    alpha, gamma = F(1, rng.randrange(2, 7)), F(rng.randrange(2, 6), 6)
    # Count equally weighted learning tickets; the terminal target never earns a future-value ticket.
    def replay(target):
        return F(sum(initial if i >= alpha.numerator else target for i in range(alpha.denominator)),
                 alpha.denominator)

    if terminal:
        updated = initial + alpha * (reward - initial)
        return Case(f"A Q-learning transition ends the episode. The old Q is {initial}, terminal reward is "
                    f"{reward}, and learning rate is {alpha}. How much does Q change (new minus old)?",
                    "There is no next-state action in a terminal transition. Move toward the immediate reward only.",
                    updated - initial, replay(reward) - initial, "terminal error update + learning-ticket replay",
                    "Terminal transitions never bootstrap.", "Multiply the immediate reward prediction error by the learning rate.")
    target = reward + gamma * max(futures)
    a = initial + alpha * (target - initial)
    states = [(value, action) for action, value in enumerate(futures)]
    states.sort(reverse=True)
    returns = [reward + states[0][0]] * gamma.numerator + [reward] * (gamma.denominator - gamma.numerator)
    b = sum(map(replay, returns), F()) / len(returns)
    return Case(f"One nonterminal Q-learning transition has current Q = {initial}, reward {reward}, next-state action "
                f"values {futures}, α = {alpha}, and γ = {gamma}. What value replaces the current Q?",
                f"The maximum next-state value is {max(futures)}. The target is reward plus its discounted value, or {target}. "
                "Move the old estimate toward that target by the learning-rate fraction.", a, b,
                "temporal-difference update + independent finite ticket enumeration", "The next-state maximum enters the target.",
                "Discount the largest next value, add reward, then blend that target with the current estimate.")


def mdp(rng, level):
    path = [rng.randrange(-5, 8) for _ in range(3 + level)]
    discount = F(rng.randrange(1, 5), 5)
    a = sum((r * discount ** t for t, r in enumerate(path)), F())
    b = F()
    for reward in reversed(path):
        b = reward + discount * b
    return Case(f"A deterministic policy in a finite-horizon MDP yields rewards {path} in order, then ends. With discount "
                f"γ = {discount}, what return does it assign to the starting state?",
                f"The first reward is undiscounted. Apply powers of {discount} starting at exponent zero, then sum.", a, b,
                "discounted series + backward Bellman recursion", "Begin discounting after the first reward.",
                "From the final reward back to the first, add the current reward to the discounted value of what follows.")


def bandit(rng, level):
    rewards = [rng.randrange(0, 11) for _ in range(4 + level)]
    new = rng.randrange(-3, 12)
    n = len(rewards)
    old = F(sum(rewards), n)
    a = old + (new - old) / (n + 1)
    b = F(sum([*rewards, new]), n + 1)
    return Case(f"An arm of a bandit has observed rewards {rewards}. Its estimate is their arithmetic mean. Its next reward is "
                f"{new}. What estimate does the sample-average incremental update give?",
                f"The old estimate is {old}. The update adds the prediction error divided by the new sample count, {n + 1}.",
                a, b, "incremental sample-average update + full-history recomputation",
                "The new reward is another sample from the same arm.", "Divide prediction error by the number of rewards including the latest one.")


def momentum(rng, level):
    grads = [rng.randrange(-5, 8) for _ in range(2 + level)]
    decay = F(rng.randrange(1, 4), 4)
    a = F()
    for g in grads:
        a = decay * a + g
    b = sum((g * decay ** i for i, g in enumerate(reversed(grads))), F())
    return Case(f"Momentum starts at v = 0. The gradient values in order are {grads}. Each step sets v ← {decay}v + g. "
                "What is the final velocity?", f"Substitute the gradient values in order. Equivalently, expand the "
                f"recurrence so the newest term has weight 1 and older terms receive successive powers of {decay}.",
                a, b, "momentum recurrence + expanded geometric weights", "The earlier gradients decay over more steps.",
                "Starting from zero, multiply the running state by the decay each time and add the next gradient.")


def low_rank(rng, level):
    n, m = (rng.randrange(9, 26) + 6 * level for _ in range(2))
    r = rng.randrange(1, 5)
    a = r * (n + m)
    b = sum(1 for _ in product(range(n), range(r))) + sum(1 for _ in product(range(r), range(m)))
    return Case(f"LoRA adapts a frozen {n} × {m} weight matrix using rank {r}. Its only trainable matrices are the two "
                "factors, with no bias. How many scalar parameters are trainable?",
                f"Use one {n} × {r} matrix and one {r} × {m} matrix. Add their numbers of entries.",
                a, b, "factor dimensions + factor-index enumeration", "The product of the two factors must match the frozen shape.",
                "The two outer dimensions match the original matrix. The shared inner dimension is the adapter rank.",
                ((n * m, "This counts the frozen dense matrix."), (n * r, "This counts the first factor only."),
                 (m * r, "This counts the second factor only."),
                 (r * r, "This counts a single square matrix using the shared rank for both dimensions."),
                 (n * m + a, "This counts the frozen matrix along with both trainable factors."),
                 (a + r, "This also counts one trainable offset per adapter component despite the no-bias condition.")),
                range(1, n * m + a + 1))


def split(rng, level, *, training=False):
    counts = [rng.randrange(6, 22) for _ in range(3 + level)]
    test_divisor, val_divisor = rng.choice((3, 4)), rng.choice((2, 3))
    validation = [(n - n // test_divisor) // val_divisor for n in counts]
    # Determine both holdout sizes by growing whole groups, without sharing the test counts.
    checked = 0
    for count in counts:
        remaining = list(range(count))
        original = remaining.copy()
        for start in range(0, count, test_divisor):
            group = original[start:start + test_divisor]
            if len(group) == test_divisor:
                remaining.remove(group[0])
        quota = sum(len(remaining[start:start + val_divisor]) == val_divisor
                    for start in range(0, len(remaining), val_divisor))
        checked += len(remaining) - quota if training else quota
    if training:
        held = sum(n // test_divisor for n in counts)
        return Case(f"A stratified dataset has class counts {counts}. Within each class, put one in test per "
                    f"{test_divisor} original examples and one in validation per {val_divisor} examples remaining after "
                    "test. Round both quotas down separately per class. How many examples remain for training?",
                    "Remove both holdout quotas from every class. Sum the unreserved examples.",
                    sum(counts) - held - sum(validation), checked, "holdout complement + per-class allocation replay",
                    "Never take validation cases from the test set.", "Keep each class's remainder after both quota removals.")
    return Case(f"Class counts are {counts}. A stratified split reserves one test example per complete group of "
                f"{test_divisor} original examples within each class. From the remaining examples of each class, reserve one "
                f"validation example per complete group of {val_divisor}. Discard incomplete groups only when counting the quota; "
                "unreserved examples stay available. How many examples go into validation across all classes?",
                f"Compute the test and validation quotas within each class before adding the validation counts {validation}.",
                sum(validation), checked, "per-class floor quotas + independent whole-group enumeration",
                "Pooling the classes before rounding changes the quotas.",
                "Remove each class’s test quota before grouping that class’s remaining examples for validation.")


def normalization(rng, level, mode):
    xs = rng.sample(range(4, 33), 4 + 2 * level)
    i = rng.randrange(len(xs))
    if mode == "batch":
        axis = f"Across a batch, one feature has values {xs}."
    else:
        axis = f"For one example, its feature vector is {xs}."
    center = F(sum(xs), len(xs))
    a = xs[i] - center
    b = F(sum(xs[i] - x for x in xs), len(xs))
    return Case(f"{axis} In {mode} normalization, after subtracting the mean and before scaling by standard deviation, "
                f"what centered value is at zero-based position {i}?",
                f"The mean across the stated axis is {center}. Subtract it from {xs[i]}.", a, b,
                "mean subtraction + mean pairwise difference", "Identify the axis whose mean is removed.",
                "Average all values along the stated axis and subtract that average from the selected entry.")


def pooling(rng, level, *, count=False):
    width = 2 + level
    xs = [rng.sample(range(1, 60), width + 2) for _ in range(width + 1)]
    col = rng.randrange(3)
    window = [row[col:col + width] for row in xs[1:]]
    a = max(map(max, window))
    # Scatter each input into all output windows to avoid sharing a cropped slice.
    outputs = [[0] * 3 for _ in range(2)]
    for y, row in enumerate(xs):
        for x, value in enumerate(row):
            for r in range(max(0, y - width + 1), min(y, 1) + 1):
                for c in range(max(0, x - width + 1), min(x, 2) + 1):
                    outputs[r][c] = max(outputs[r][c], value)
    if count:
        threshold = rng.randrange(33, 56)
        direct = sum(max(max(row[c:c + width]) for row in xs[r:r + width]) >= threshold
                     for r in range(2) for c in range(3))
        return Case(f"Max-pool grid {xs} with square width {width}, unit stride and no padding. How many output "
                    f"cells are at least {threshold}?",
                    "A pooled location qualifies if any pixel in its complete window reaches the threshold.",
                    direct, sum(value >= threshold for row in outputs for value in row),
                    "direct window maxima + scattered input-to-output maxima",
                    "An input pixel can qualify several output positions.", "Count output windows rather than qualifying input pixels.")
    return Case(f"Apply {width} × {width} max pooling with unit stride and no padding to grid {xs}. What is the pooled value "
                f"at zero-based output (row, column) = (1, {col})?",
                f"The active input block is {window}. Max pooling retains its largest element.", a, outputs[1][col],
                "direct row maxima + scattered input-to-output maxima", "With unit stride the output coordinates give the input window’s top left.",
                "Extract the full square from the stated coordinates and ignore input entries outside it.")


def matvec(rng, level, mode):
    width = 2 + level
    xs = rng.sample(range(-5, 9), width)
    ws = [rng.sample(range(-6, 8), width) for _ in range(width)]
    row = rng.randrange(width)
    terms = [x * w for x, w in zip(xs, ws[row])]
    a = sum(terms)
    b = sum(x if w > 0 else -x for x, w in zip(xs, ws[row]) for _ in range(abs(w)))
    if mode == "jacobian":
        prompt = f"For the linear map f(x) = Ax with A = {ws}, evaluate component {row} (zero-based) of the Jacobian-vector product for direction {xs}."
        work = "The derivative of each output is its matrix row. Multiply the selected Jacobian row by the direction vector."
        step = "Take partial derivatives of the selected output with respect to each input, then dot them with the direction."
    else:
        prompt = f"A NumPy matrix A has rows {ws}, and 1-D array x is {xs}. What is element {row} (zero-based) of `A @ x`?"
        work = "A matrix–vector product forms one dot product per matrix row. Use the selected row."
        step = "Pick the selected row, multiply paired entries and sum. Elementwise array multiplication would keep a matrix."
    return Case(prompt, f"{work} The product terms are {terms}.", a, b, "dot product + signed repeated addition",
                "The output index selects one matrix row.", step)


def bootstrap(rng, level):
    n = rng.randrange(4, 9) + level
    draws = 3 + level
    a = F((n - 1) ** draws, n ** draws)
    b = F(sum(0 not in sample for sample in product(range(n), repeat=draws)), n ** draws)
    return Case(f"One bagged model’s bootstrap sample draws {draws} times from {n} training examples, uniformly and with "
                "replacement. What is the probability that a particular named training example is out of bag?",
                f"On each draw {n - 1} of the {n} choices avoid the example. Multiply those independent probabilities across the draws.",
                a, b, "independent-draw formula + complete sample enumeration",
                "Out of bag means the example was absent from every draw.", "Compute the probability of missing it on one draw and raise it to the sample size.")


def drift(rng, level, *, first=False):
    n = 6 + level * 3
    before = [rng.randrange(2) for _ in range(n)]
    after = [rng.randrange(2) for _ in range(n + level + 1)]
    windows = [after, [rng.randrange(2) for _ in after], [rng.randrange(2) for _ in before]]
    threshold = F(rng.randrange(1, 4), 10)
    gaps = [abs(F(sum(window), len(window)) - F(sum(before), len(before))) for window in windows]
    a = sum(gap >= threshold for gap in gaps)
    flagged = []
    for window in windows:
        pairs = list(product(before, window))
        imbalance = sum(x != y and y == 1 for x, y in pairs) - sum(x != y and x == 1 for x, y in pairs)
        flagged.append(abs(imbalance) * threshold.denominator >= len(pairs) * threshold.numerator)
    if first:
        return Case(f"Binary feature reference observations are {before}; chronological monitoring windows are {windows}. "
                    f"An alarm fires if the absolute prevalence shift of value 1 reaches {threshold}. What is the first "
                    "one-based window that triggers an alarm? Enter 0 if none does.",
                    f"The shift magnitudes in chronological order are {', '.join(map(str, gaps))}. Use the first meeting the threshold.",
                    next((i for i, gap in enumerate(gaps, 1) if gap >= threshold), 0),
                    next((i for i, flag in enumerate(flagged, 1) if flag), 0),
                    "chronological rate comparison + cross-window pair enumeration",
                    "Compare each window to the same frozen reference.", "Stop at the first window that reaches the inclusive threshold.")
    return Case(f"A binary production feature has reference observations {before}; new monitoring windows are {windows}. "
                f"A drift alert fires for a window if its prevalence of value 1 differs from the reference by at least {threshold}. "
                "How many windows trigger an alert?",
                f"The reference prevalence is {sum(before)}/{len(before)}. Subtract it from each window's prevalence "
                f"and take magnitudes, giving {', '.join(map(str, gaps))}. Count those meeting the threshold.",
                a, sum(flagged), "prevalence threshold + cross-window enumeration", "Divide counts by their own window sizes.",
                "Find each window's absolute prevalence change, then apply the inclusive alert threshold.")


def seasonality(rng, level):
    period = rng.randrange(3, 7) + level
    values = [rng.randrange(10, 50) for _ in range(period * (2 + level))]
    horizon = rng.randrange(1, period + 1)
    a = values[len(values) + horizon - period - 1]
    b = values[-period:][(horizon - 1) % period]
    return Case(f"A series with period {period} has observations {values}. Using seasonal naïve forecasting (repeat the last "
                f"complete season), what is the forecast {horizon} steps after the last observation?",
                f"The most recent season is {values[-period:]}. In repetition, place the first forecast at its first position and count up to the horizon.",
                a, b, "absolute lag index + modular lookup", "Use the observation at the same offset in the last season.",
                "Copy the last full period forward so horizon one uses the first value in that period.")


def chain_rule(rng, level):
    a, b, c, d = rng.sample(range(1, 7), 4)
    t = rng.randrange(1, 4 + level)
    # f(x, y) = ax² + bxy with x = ct and y = dt².
    x, y = c * t, d * t ** 2
    first = (2 * a * x + b * y) * c
    second = b * x * 2 * d * t
    expanded = 2 * a * c ** 2 * t + 3 * b * c * d * t ** 2
    return Case(f"Let f(x, y) = {a}x² + {b}xy with x = {c}t and y = {d}t². What is df/dt at t = {t}?",
                f"At the given t, (x, y) = ({x}, {y}). Compute ∂f/∂x times dx/dt ({first}) and ∂f/∂y times dy/dt "
                f"({second}); add the contributions.", first + second, expanded,
                "multivariable chain rule + differentiation of substituted polynomial", "Both inputs change with t.",
                "Differentiate f with respect to each input separately, multiply by that input’s derivative with respect to t, and add.")


BUILDERS = {
    "x_metrics_accuracy": partial(confusion, metric="accuracy"), "x_metrics_f1": partial(confusion, metric="f1"),
    "x_pr_auc": partial(ranking, metric="pr"), "x_roc_auc": partial(ranking, metric="roc"), "x_rmse_mae": mae,
    "x_fairness_metrics": disparity, "x_feature_crosses": partial(features, mode="cross"),
    "x_encoding_one_hot_target": partial(features, mode="one-hot"), "x_scaling_normalization": partial(scaling, mode="scale"),
    "x_data_imbalance_smote": partial(scaling, mode="smote"),
    "x_activation_functions": partial(neural, mode="activation"), "x_neural_network_basics_perceptron": partial(neural, mode="perceptron"),
    "x_elastic_net": partial(penalty, mode="elastic"), "x_l1_l2": lambda rng, level: penalty(rng, level, level % 2),
    "q_learning": q_update, "x_reinforcement_learning_mdps": mdp, "x_multi_armed_bandits": bandit,
    "x_optimization_momentum": momentum, "x_lora_qlora": low_rank,
    "x_train_val_test_split": split, "x_batch_norm": partial(normalization, mode="batch"),
    "x_layer_norm": partial(normalization, mode="layer"), "x_cnns_pooling": pooling,
    "x_jacobian_hessian": partial(matvec, mode="jacobian"), "x_python_for_ml_numpy": partial(matvec, mode="numpy"),
    "x_ensemble_methods_bagging": bootstrap, "x_data_drift": drift, "x_time_series_seasonality": seasonality,
    "multivariable_chain_rule": chain_rule,
}


ALTERNATES = {
    **SECONDARY, "q_learning": partial(q_update, terminal=True),
    "x_train_val_test_split": partial(split, training=True),
    "x_cnns_pooling": partial(pooling, count=True), "x_data_drift": partial(drift, first=True),
}


def generate(seed=0):
    return generate_cases(FAMILY, BUILDERS, ALTERNATES, seed)


if __name__ == "__main__":
    write_items(FAMILY, generate())
