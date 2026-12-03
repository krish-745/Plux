"""Alternate operations for model-evaluation and learning-rule checks."""

from collections import Counter
from fractions import Fraction as F
from functools import partial
from itertools import accumulate, product
from math import prod

from bank.families.quick_check import Case


def confusion(rng, level, f1):
    tp, tn, fp, fn = rng.sample(range(2, 15 + level), 4)
    corrections = rng.randrange(1, fp + 1)
    old = 2 * tp + fp + fn
    if f1:
        a = F(2 * tp, old - corrections) - F(2 * tp, old)
        def replay(num_fp):
            p = F(tp, tp + num_fp)
            r = F(tp, tp + fn)
            return 2 * p * r / (p + r)
        b = replay(fp - corrections) - replay(fp)
        metric = "positive-class F1"
    else:
        a = F(corrections, tp + tn + fp + fn)
        rows = [True] * (tp + tn) + [False] * (fp + fn)
        before = sum(rows)
        rows[before:before + corrections] = [True] * corrections
        b = F(sum(rows), len(rows)) - F(before, len(rows))
        metric = "accuracy"
    return Case(f"A binary model has TP={tp}, TN={tn}, FP={fp}, and FN={fn}. A postprocessor fixes {corrections} of "
                f"the false positives and changes no other outcomes. How much does {metric} increase on a zero-to-one scale?",
                f"The new table has TN={tn + corrections} and FP={fp - corrections}; TP and FN stay fixed. Subtract the old score.",
                a, b, "confusion-count difference + metric replay",
                "A corrected false positive becomes a true negative.", "Calculate the same metric before and after the corrections.")


def ranking(rng, level, roc):
    labels = [1] * (3 + level) + [0] * (4 + level)
    rng.shuffle(labels)
    swap = min(i for i in range(len(labels) - 1) if labels[i] != labels[i + 1])
    improved = list(labels)
    improved[swap:swap + 2] = [1, 0]
    p = sum(labels)
    # Exchanging adjacent opposite labels affects only one pair and one positive rank.
    if labels[swap] == 1:
        a = F()
    elif roc:
        a = F(1, p * (len(labels) - p))
    else:
        a = F(sum(labels[:swap]) + 1, p) * (F(1, swap + 1) - F(1, swap + 2))

    def score(order):
        if roc:
            wins = sum(x == 1 and y == 0 for i, x in enumerate(order) for y in order[i + 1:])
            return F(wins, p * (len(order) - p))
        return sum((F(n, i * p) for i, n in enumerate(accumulate(order), 1) if order[i - 1]), F())

    metric = "ROC-AUC" if roc else "average precision (step area, no trapezoid interpolation)"
    return Case(f"Descending score order has labels {labels}, with 1 positive and distinct scores. Reorder positions "
                f"{swap + 1} and {swap + 2} (ranks start at one) so that the positive is first. By how much does "
                f"{metric} increase?",
                "Only the relative order of these two ranked observations can change. Compare the metric after and before the edit.",
                a, score(improved) - score(labels), "local adjacent-swap effect + full metric recomputation",
                "The order of all other observations relative to these two stays the same.",
                "For ROC count corrected positive-negative pairs; for average precision check the affected positive rank.")


def mae(rng, level):
    residuals = rng.sample(range(-8, 10), 4 + 2 * level)
    shift = rng.choice((-2, -1, 1, 2))
    a = F(sum(abs(value - shift) - abs(value) for value in residuals), len(residuals))
    b = F(sum(map(abs, (value - shift for value in residuals))), len(residuals)) - F(sum(map(abs, residuals)), len(residuals))
    return Case(f"Residuals (actual minus prediction) are {residuals}. Add {shift} to every prediction. What is the "
                "signed change (new minus old) in mean absolute error?",
                "Subtract the prediction shift from each residual before taking magnitudes. Compare the two means.",
                a, b, "per-observation change + aggregate error recomputation",
                "The residual sign convention determines the direction of the shift.",
                "Subtract old magnitudes from their paired new magnitudes and average those changes.")


def fairness(rng, level):
    n, m = rng.sample(range(7, 13 + level), 2)
    p, q = rng.randrange(1, n), rng.randrange(1, m)
    a = next((i for i in range(m - q + 1) if F(q + i, m) >= F(p, n)), 0)
    b = max(0, -(-p * m // n) - q)
    return Case(f"Group A has {p} positive decisions among {n}; group B has {q} positive decisions among {m}. "
                "Keeping group sizes fixed, what is the fewest B decisions to flip from negative to positive so B's "
                "selection rate is at least A's?",
                "Enumerate feasible flips until B reaches A's rate, or multiply A's rate by B's size and round up.",
                a, b, "feasible flip enumeration + integer rate threshold",
                "Compare fractions with their own group denominators.", "One flip increases the B numerator by one.")


def scaling(rng, level, smote):
    lo = rng.randrange(-12, 2)
    width = rng.randrange(6, 15 + level)
    hi = lo + width
    pieces = rng.randrange(2, 6)
    if smote:
        other = hi + rng.randrange(1, 7)
        gap = rng.randrange(1, pieces)
        points = [lo + F(gap, pieces) * (end - lo) for end in (hi, other)]
        a, b = abs(points[1] - points[0]), F(gap * (other - hi), pieces)
        return Case(f"SMOTE uses anchor {lo} and chooses a neighbor with value either {hi} or {other}. It generates "
                    f"a point {gap}/{pieces} of the way from the anchor to its selected neighbor. How far apart are the "
                    "two possible synthetic values?",
                    "Interpolate once for each possible neighbor and subtract the nearer result from the farther one.",
                    a, b, "two explicit interpolations + cancellation of common anchor",
                    "The same interpolation fraction is applied to both choices.",
                    "The difference between the two generated points is the neighbor gap scaled by that fraction.")
    units = rng.randrange(1, pieces)
    answer = lo + F(units * width, pieces)
    check = F((pieces - units) * lo + units * hi, pieces)
    return Case(f"A linear min-max scaler maps {lo} to 0 and {hi} to 1. A transformed value is {units}/{pieces}. "
                "What was its original value?",
                "Multiply the scaled value by the original range width, then restore the original minimum.",
                answer, check, "inverse min-max map + weighted endpoints",
                "The original minimum is an offset.", "Count the stated fraction of the distance from the minimum to the maximum.")


def encoding(rng, level, cross):
    sizes = rng.sample(range(2, 8), 3 + level)
    if cross:
        skip = rng.randrange(len(sizes))
        a = prod(sizes) // sizes[skip]
        b = sum(1 for _ in product(*(range(size) for i, size in enumerate(sizes) if i != skip)))
        return Case(f"Fields have category counts {sizes}. Create all indicator columns for their full feature cross. "
                    f"Then remove zero-based input field {skip} and build the full cross from the remaining fields. "
                    "What is the width of the new cross?",
                    "Remove the dropped field's multiplicative contribution from the original number of tuples.",
                    a, b, "factor removal + remaining Cartesian enumeration",
                    "Removing a field collapses many original combinations into one.",
                    "Count complete tuples across the kept fields only.")
    row = [rng.randrange(size) for size in sizes]
    field = rng.randrange(len(sizes))
    updated = (row[field] + rng.randrange(1, sizes[field])) % sizes[field]
    column = sum(sizes[:field]) + updated
    new = row.copy()
    new[field] = updated
    before = [int(i == category) for size, category in zip(sizes, row) for i in range(size)]
    after = [int(i == category) for size, category in zip(sizes, new) for i in range(size)]
    check = next(i for i, (x, y) in enumerate(zip(before, after)) if x < y)
    return Case(f"Fields have category counts {sizes}; their zero-based category IDs are {row}. Encode every category "
                f"in a separate one-hot block and concatenate blocks in field order. Change zero-based field {field} "
                f"to category {updated}. Which zero-based column switches from 0 to 1?",
                "Only the modified block changes. Its new active column is its block start plus the new category ID.",
                column, check, "block offset + full before-and-after vector comparison",
                "Only one one-hot block is modified.", "Locate the new category inside the changed field's block.")


def neural(rng, level, activation):
    xs = rng.sample(range(-5, 9), 3 + level)
    weight = rng.randrange(2, 5)
    bias = rng.randrange(-8, 6)
    changed = rng.randrange(-3, 5)
    before = sum(xs) * weight + bias
    if activation:
        step = F(1, rng.choice((2, 4, 5)))
        a = max(before + changed, step * (before + changed)) - max(before, step * before)
        def response(offset):
            x = sum(sum(v for _ in range(weight)) for v in xs) + offset
            return x * step if x < 0 else x
        return Case(f"A neuron receives {xs}, gives every input weight {weight}, and has bias {bias}. The output is "
                    f"leaky ReLU with negative slope {step}. Increase the bias by {changed} (a negative increase lowers "
                    "it). What is the signed output change?",
                    "Recompute the preactivation with the new bias. Apply the activation separately to old and new values.",
                    a, response(bias + changed) - response(bias), "maximum of affine pieces + explicit neuron replay",
                    "The bias change may cross the activation boundary.", "Compute both outputs before subtracting.")
    target = rng.randrange(2, 8)
    a = max(0, target - before)
    b = next(i for i in range(max(0, target - before) + 2) if sum(v * weight for v in xs) + bias + i >= target)
    return Case(f"A perceptron has inputs {xs}, weight {weight} on every input, and bias {bias}. It fires at "
                f"preactivation at least {target}. What is the minimum nonnegative integer increase in bias needed to fire?",
                "Raise the weighted sum by only its shortfall below the firing threshold.",
                a, b, "margin shortfall + explicit bias intervention search",
                "If it already fires, no increase is needed.", "Include the current bias before measuring the shortfall.")


def penalty(rng, level, elastic):
    weights = rng.sample(range(-11, 12), 4 + level)
    index = rng.randrange(len(weights))
    mix = F(rng.randrange(1, 5), 5) if elastic else F(level % 2)
    old = weights[index]
    a = mix * abs(old) + (1 - mix) * old ** 2
    kept = [v for i, v in enumerate(weights) if i != index]
    b = mix * (sum(map(abs, weights)) - sum(map(abs, kept))) + (1 - mix) * (
        sum(w * w for w in weights) - sum(w * w for w in kept))
    return Case(f"Weights are {weights}. The penalty is {mix} times L1 plus {1 - mix} times squared L2. Set "
                f"zero-based weight {index} to zero. By how much does the penalty decrease?",
                "Only the selected coefficient's magnitude and square are removed from the weighted penalty.",
                a, b, "local weight contribution + full before-and-after penalties",
                "The two terms penalize the same coefficient differently.", "Weight the deleted coefficient's magnitude and square separately.")


def mdp(rng, level):
    rewards = [rng.randrange(-3, 8) for _ in range(5 + level)]
    other = [rng.randrange(-3, 8) for _ in rewards]
    discount = F(rng.randrange(1, 5), 5)
    p = F(rng.randrange(1, 4), 4)
    a = sum((discount ** i * (p * x + (1 - p) * y) for i, (x, y) in enumerate(zip(rewards, other))), F())
    branch = []
    for path in (rewards, other):
        result = F()
        for reward in reversed(path):
            result = reward + discount * result
        branch.append(result)
    return Case(f"In a finite-horizon MDP, a policy follows reward sequence {rewards} with probability {p} "
                f"and sequence {other} otherwise. The first reward has discount exponent zero. With discount {discount}, "
                "what is the expected return of this policy?",
                "Compute each discounted path return, then weight the results by branch probabilities.",
                a, p * branch[0] + (1 - p) * branch[1], "discounting expected immediate rewards + branchwise Bellman recursion",
                "The path choice is random.", "Multiply each possible branch's return by its own probability.")


def bandit(rng, level):
    rewards = rng.choices(range(1, 9), k=4 + level)
    target = F(rng.randrange(8, 14), 2)
    n = len(rewards)
    bound = target * (n + 1) - sum(rewards)
    a = max(0, -(-bound.numerator // bound.denominator))
    b = next(x for x in range(a + 2) if F(sum([*rewards, x]), n + 1) >= target)
    return Case(f"A bandit arm has observed {rewards}. It updates its sample mean after each reward. What is the "
                f"smallest nonnegative integer next reward that raises or maintains its estimate to at least {target}?",
                "Apply the mean condition to the new total with one extra observation, then solve for the new reward.",
                a, b, "algebraic threshold + candidate reward enumeration",
                "The sample count increases when the next reward arrives.", "Use the new sample count when converting the target mean to a total.")


def momentum(rng, level):
    grads = rng.choices(range(-5, 7), k=4 + level)
    decay = F(rng.randrange(1, 4), 4)
    shift = rng.choice((-3, -2, 2, 3))
    i = rng.randrange(len(grads) - 1)
    changed = grads.copy()
    changed[i] += shift
    states = [F(), F()]
    for old, new in zip(grads, changed):
        states = [decay * state + value for state, value in zip(states, (old, new))]
    return Case(f"Momentum follows v ← {decay}v + g, starting at zero, for gradients {grads}. Add {shift} "
                f"to the gradient at zero-based position {i}. What signed change does this produce in the final v?",
                "The intervention changes v immediately by the added amount. Each subsequent update multiplies that difference by the decay.",
                shift * decay ** (len(grads) - 1 - i), states[1] - states[0],
                "propagated perturbation + full paired momentum replay",
                "Only steps after the modified gradient attenuate its effect.", "Count those subsequent updates.")


def lora(rng, level):
    n, m = rng.sample(range(12, 28 + level), 2)
    budget = rng.randrange(2, 7) * (n + m) + rng.randrange(1, n + m)
    return Case(f"A LoRA adapter for a frozen {n} × {m} matrix trains only two factors, with no bias. With at "
                f"most {budget} trainable scalar parameters, what is the greatest integer rank it can use?",
                "Each extra rank adds one full column to one factor and one full row to the other.",
                budget // (n + m), max(r for r in range(min(n, m) + 1) if n * r + r * m <= budget),
                "per-rank parameter budget + feasible factor-shape enumeration",
                "Both factors consume the budget.", "The parameter count is linear in rank after fixing the outer dimensions.")


def normalization(rng, level, batch):
    xs = rng.sample(range(-7, 21), 5 + level)
    change = rng.choice((-7, -3, 3, 7))
    changed = xs.copy()
    changed[-1] += change
    a = F(-change, len(xs))
    b = (xs[0] - F(sum(changed), len(xs))) - (xs[0] - F(sum(xs), len(xs)))
    axis = "a feature across examples in one batch" if batch else "features within one example"
    return Case(f"During {'batch' if batch else 'layer'} normalization, the centering axis is {axis}, with values {xs}. "
                f"Add {change} to the last value and recompute the mean on this same axis. What is the signed change "
                "in the first value after centering, before any variance scaling?",
                "Changing the last input shifts the axis mean only. The first value changes by the opposite of the mean shift.",
                a, b, "mean perturbation + two complete centering evaluations",
                "The first raw value is held fixed.", "Divide the last input's change by the axis length, and reverse its sign.")


def matvec(rng, level, jacobian):
    n = 3 + level
    xs = rng.sample(range(1, 10), n)
    y = rng.randrange(1, 6)
    i = rng.randrange(n)
    if jacobian:
        a = 2 * xs[i] * y
        b = 2 * sum(value * (y if j == i else 0) for j, value in enumerate(xs))
        return Case(f"For f(x) = sum of squared coordinates, use point x = {xs}. The direction vector is zero "
                    f"except for value {y} at zero-based coordinate {i}. What is the Jacobian-vector product?",
                    "The Jacobian row is twice the coordinate vector. Only one direction component survives the dot product.",
                    a, b, "sparse directional polynomial + expanded Jacobian-vector contraction",
                    "Differentiate with respect to the perturbed coordinate.", "Multiply its derivative by the nonzero direction component.")
    matrix = [rng.sample(range(1, 12), n) for _ in range(n)]
    a = y * matrix[i][i]
    initial = [sum(x * w for x, w in zip(xs, row)) for row in matrix]
    xs[i] += y
    updated = [sum(x * w for x, w in zip(xs, row)) for row in matrix]
    xs[i] -= y
    return Case(f"NumPy uses rows {matrix} for A and vector {xs} for x. Add {y} to zero-based input "
                f"coordinate {i}. How much does zero-based output component {i} of `A @ x` increase?",
                "Only the changed input term contributes to this output's difference.",
                a, updated[i] - initial[i], "single-coordinate perturbation + two complete matvecs",
                "The row fixes the output coordinate, and the column fixes the input coordinate.",
                "Take the matrix entry where the selected row and selected column meet, then multiply by the input change.")


def bootstrap(rng, level):
    n = 4 + level
    samples = [rng.choices(range(n), k=n) for _ in range(4 + level)]
    target = rng.randrange(n)
    a = sum(target not in row for row in samples)
    b = len(samples) - len({i for i, row in enumerate(samples) for draw in row if draw == target})
    return Case(f"Bagged trees are trained on bootstrap ID rows {samples}. Each row is one tree's sample with replacement. "
                f"For training example {target}, how many trees are eligible to cast an out-of-bag vote?",
                "A tree is eligible precisely when the example is absent from its sample.",
                a, b, "out-of-bag row filter + distinct in-bag tree elimination",
                "Repeated occurrences in a bootstrap row still make only that tree ineligible.",
                "Exclude each tree that saw the given example at least once.")


def seasonality(rng, level):
    period = 3 + level
    values = rng.sample(range(1, 50), 3 * period)
    steps = rng.randrange(period + 1, 3 * period)
    a = sum(values[-period + j % period] for j in range(steps))
    base, remainder = divmod(steps, period)
    b = base * sum(values[-period:]) + sum(values[-period:-period + remainder])
    return Case(f"Observed seasonal series values are {values}, with period {period}. A seasonal naïve forecast "
                f"repeats the last full season. What is the total of the next {steps} forecasts?",
                "Add complete repeat cycles, then add the leading part of one more cycle.",
                a, b, "explicit forecast sequence + complete and partial seasonal sums",
                "Forecasting past one period starts the same season over.",
                "Split the forecast horizon into whole seasons and a remaining prefix.")


def chain_rule(rng, level):
    a, b, c = rng.sample(range(2, 8 + level), 3)
    t = rng.randrange(1, 5)
    x, y = b * t ** 2, c * t - 1
    left, right = a * y * 2 * b * t, (a * x + 2 * y) * c
    check = 3 * a * b * c * t ** 2 + 2 * (c * c - a * b) * t - 2 * c
    return Case(f"A path is x={b}t², y={c}t−1. A scalar field on the path is g(x,y)={a}xy+y². "
                f"What is the instantaneous rate of change of g along the path at t={t}?",
                f"The gradient contributions of x and y are respectively {left} and {right}. Add them.",
                left + right, check, "gradient times path velocity + derivative of expanded path polynomial",
                "The two coordinates have different velocities along the path.",
                "Dot the field gradient at the point with the derivative of the path.")


ALTERNATES = {
    "x_metrics_accuracy": partial(confusion, f1=False), "x_metrics_f1": partial(confusion, f1=True),
    "x_roc_auc": partial(ranking, roc=True), "x_pr_auc": partial(ranking, roc=False), "x_rmse_mae": mae,
    "x_fairness_metrics": fairness, "x_scaling_normalization": partial(scaling, smote=False),
    "x_data_imbalance_smote": partial(scaling, smote=True), "x_feature_crosses": partial(encoding, cross=True),
    "x_encoding_one_hot_target": partial(encoding, cross=False),
    "x_activation_functions": partial(neural, activation=True),
    "x_neural_network_basics_perceptron": partial(neural, activation=False),
    "x_elastic_net": partial(penalty, elastic=True), "x_l1_l2": partial(penalty, elastic=False),
    "x_reinforcement_learning_mdps": mdp, "x_multi_armed_bandits": bandit, "x_optimization_momentum": momentum,
    "x_lora_qlora": lora, "x_batch_norm": partial(normalization, batch=True),
    "x_layer_norm": partial(normalization, batch=False), "x_jacobian_hessian": partial(matvec, jacobian=True),
    "x_python_for_ml_numpy": partial(matvec, jacobian=False), "x_ensemble_methods_bagging": bootstrap,
    "x_time_series_seasonality": seasonality, "multivariable_chain_rule": chain_rule,
}
