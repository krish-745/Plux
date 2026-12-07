"""Deterministic medium-band numerical checks for T193 chunk 05."""

from collections import Counter
from statistics import median

from bank.common import PARTS, write_items

FAMILY = "quick_band3_c05"
MEDIUM = dict(zip(PARTS, (2, 2, 2, 2), strict=True))


def _item(skill, number, prompt, result, checked, method, work, nudge, step):
    if result != checked:
        raise ValueError(f"{skill} case {number}: independent check disagrees")
    return {
        "id": f"g_{FAMILY}_{skill}_{number:02d}",
        "family": FAMILY,
        "question_text": prompt,
        "source_kind": "generated",
        "needs_figure": False,
        "format": "numeric",
        "answer": str(result),
        "answer_value": float(result),
        "tolerance": 0,
        "checked_by": method,
        "key_receipt": {"method": f"independent: {method}", "value": str(checked)},
        "solution": f"{work} The result is {result}.",
        "hint": {"nudge": nudge, "step": step},
        "tests": [{"skill": skill, "w": 1.0}],
        "difficulty_parts": MEDIUM.copy(),
        "difficulty_raw": 8,
    }


def statistical_outliers():
    cases = ([1, 2, 3, 4, 5, 30], [2, 4, 5, 7, 8, 40], [0, 1, 2, 3, 4, 5, 25, 26])
    items = []
    for i, values in enumerate(cases, 1):
        ordered = sorted(values)
        half = len(ordered) // 2
        lower, upper = ordered[:half], ordered[-half:]
        q1, q3 = median(lower), median(upper)
        spread = q3 - q1
        lo, hi = q1 - 1.5 * spread, q3 + 1.5 * spread
        result = sum(value < lo or value > hi for value in values)

        # Independent frequency-table selection check for the same Tukey fences.
        def rank_median(data):
            frequencies = Counter(data)

            def select(rank):
                seen = 0
                for value in sorted(frequencies):
                    seen += frequencies[value]
                    if rank < seen:
                        return value
                raise AssertionError("rank outside sample")

            n = len(data)
            return select(n // 2) if n % 2 else (select(n // 2 - 1) + select(n // 2)) / 2

        check_q1 = rank_median(ordered[:half])
        check_q3 = rank_median(ordered[-half:])
        check_width = check_q3 - check_q1
        checked = len([v for v in values if v < check_q1 - 1.5 * check_width]) + len(
            [v for v in values if v > check_q3 + 1.5 * check_width])
        prompt = (f"Using Tukey's 1.5×IQR rule, split the sorted observations into lower and upper halves, "
                  f"omitting the median when the sample size is odd. How many observations fall strictly "
                  f"outside the resulting fences? Data={values}.")
        items.append(_item("statistical_outliers", i, prompt, result, checked,
                           "Tukey quartile fences with independent rank-median check",
                           f"The lower-half median and upper-half median define Q1 and Q3; IQR={spread}, so the fences are {lo} and {hi}.",
                           "Sort the values, split into halves, and find each half's median.",
                           "Form Q1−1.5 IQR and Q3+1.5 IQR; count only values strictly beyond a fence."))
    return items


def step_counting():
    # Each asks for executions of the marked body, with a different loop-bound shape.
    cases = (
        ("for i = 1..8: for j = 1..i: body", 8, lambda n: n * (n + 1) // 2),
        ("for i = 0..9: for j = i..9: body", 10, lambda n: n * (n + 1) // 2),
        ("for i = 1..7: for j = 1..2*i: body", 7, lambda n: n * (n + 1)),
    )
    items = []
    for i, (code, n, formula) in enumerate(cases, 1):
        result = formula(n)
        if i == 1:
            checked = sum(range(1, n + 1))
        elif i == 2:
            checked = sum(10 - outer for outer in range(n))
        else:
            checked = sum(2 * outer for outer in range(1, n + 1))
        prompt = f"For this pseudocode, count executions of `body` (loop bounds are inclusive): {code}."
        items.append(_item("step_counting", i, prompt, result, checked,
                           "nested-loop iteration count with explicit bound summation",
                           f"The inner loop runs a different number of times for each outer value; summing those lengths gives {result} executions.",
                           "Write the inner-loop length as a function of the outer index.",
                           "Sum all inclusive inner-loop lengths over the stated outer-loop range."))
    return items


def stochastic_gradient_descent():
    cases = ((2, ((4, 8), (2, 10))), (0, ((2, 6), (4, 8))), (4, ((0, 4), (5, 9))))
    items = []
    for i, (start, batches) in enumerate(cases, 1):
        # For f_b(w)=mean(1/2*(w-y)^2), x=1 and alpha=1/2.
        w = start
        for batch in batches:
            gradient = sum(w - y for y in batch) / len(batch)
            w -= 0.5 * gradient
        result = int(w) if w.is_integer() else w

        # Independent check uses the midpoint between current w and the batch mean.
        alt = start
        for batch in batches:
            batch_center = sum(batch) / len(batch)
            alt = (alt + batch_center) / 2
        checked = int(alt) if alt.is_integer() else alt
        prompt = (f"A scalar model predicts w because every feature is x=1. For mini-batch B, the loss is "
                  f"the mean of ½(w−y)²; after each batch update w←w−½∇L_B(w). Starting from w={start}, "
                  f"apply the two mini-batches in order B1={list(batches[0])}, B2={list(batches[1])}. "
                  f"What is w after both updates? Use the pre-update w within each batch gradient.")
        items.append(_item("stochastic_gradient_descent", i, prompt, result, checked,
                           "sequential mini-batch gradient updates with independent batch-centroid check",
                           f"For x=1, each batch gradient is the current w minus that batch's mean target; applying both half-step updates gives w={result}.",
                           "Compute the first batch gradient at the starting w, then use the updated w for batch two.",
                           "Each update moves w halfway toward that batch's mean y; do not combine the batches before updating."))
    return items


def taylor_two_var():
    cases = (
        (10, 2, -1, 3, 2, 1, 4, 2, 1),
        (5, -1, 2, 2, -1, 3, 2, -2, 1),
        (7, 1, 1, -2, 4, 2, 2, 1, 1),
    )
    items = []
    for i, (f0, fx, fy, fxx, fxy, fyy, dx, dy, _) in enumerate(cases, 1):
        result = int(f0 + fx * dx + fy * dy + 0.5 * fxx * dx * dx + fxy * dx * dy + 0.5 * fyy * dy * dy)
        # Independently evaluate the local quadratic polynomial in nested Horner form.
        checked = int(((0.5 * fxx * dx + fx + fxy * dy) * dx)
                      + (0.5 * fyy * dy + fy) * dy + f0)
        prompt = (f"At (a,b), a function has f={f0}, fx={fx}, fy={fy}, fxx={fxx}, fxy={fxy}, and fyy={fyy}. "
                  f"Use its second-order Taylor polynomial to approximate f(a+{dx}, b+{dy}). Give the numeric value.")
        items.append(_item("taylor_two_var", i, prompt, result, checked,
                           "second-order Taylor term expansion with independent nested polynomial evaluation",
                           f"Add the base value, the two first-order terms, and half the Hessian quadratic form for displacement ({dx},{dy}); the approximation is {result}.",
                           "Include both pure second derivatives and the mixed partial term.",
                           "The mixed term appears twice in hᵀHh before multiplication by one-half."))
    return items


def ts_outliers_anomalies():
    cases = (
        ([10, 11, 9, 12, 10, 30, 11, 2], 6),
        ([20, 18, 21, 19, 22, 35, 20, 4, 21], 7),
        ([5, 6, 4, 5, 7, 18, 6, -8, 5, 7], 5),
    )
    items = []
    for i, (series, threshold) in enumerate(cases, 1):
        residuals = [abs(series[t] - median(series[t - 3:t])) for t in range(3, len(series))]
        result = sum(error > threshold for error in residuals)

        # Independent check uses each window's middle order statistic explicitly.
        flagged = 0
        for t in range(3, len(series)):
            a, b, c = sorted(series[t - 3:t])
            baseline = b
            if abs(series[t] - baseline) > threshold:
                flagged += 1
        checked = flagged
        prompt = (f"A causal time-series detector forecasts each observation from the median of the immediately "
                  f"preceding three values. Flag an observation when its absolute forecast residual is strictly "
                  f"greater than {threshold}. How many flags occur? Series in time order={series}.")
        items.append(_item("ts_outliers_anomalies", i, prompt, result, checked,
                           "rolling-median residual scan with independent order-statistic check",
                           f"For each value after the initial three, compute its residual from the prior-window median; {result} residuals exceed {threshold}.",
                           "Do not include the current value in its own forecast window.",
                           "Slide a three-value window forward and compare the next point with its window median."))
    return items


def var_models():
    cases = (
        ((1, 2), ((1, 1), (0, 1)), (0, 1)),
        ((2, 1), ((1, 0), (1, 1)), (1, 0)),
        ((1, 3), ((0, 1), (1, 1)), (2, -1)),
    )
    items = []
    for i, (x0, matrix, intercept) in enumerate(cases, 1):
        x1 = tuple(intercept[r] + sum(matrix[r][c] * x0[c] for c in range(2)) for r in range(2))
        x2 = tuple(intercept[r] + sum(matrix[r][c] * x1[c] for c in range(2)) for r in range(2))
        result = x2[0]
        # Independent component expansion substitutes x1 into row 1 directly.
        checked = intercept[0] + matrix[0][0] * (intercept[0] + matrix[0][0] * x0[0] + matrix[0][1] * x0[1]) + matrix[0][1] * (intercept[1] + matrix[1][0] * x0[0] + matrix[1][1] * x0[1])
        prompt = (f"A two-variable VAR(1) uses x(t+1)=c+A x(t), with x(0)={x0}, c={intercept}, "
                  f"and A={matrix}. Forecast two steps recursively. What is the first component of x(2)?")
        items.append(_item("var_models", i, prompt, result, checked,
                           "two-step vector-autoregression forecast with direct row substitution check",
                           f"First forecast x(1)={x1}; applying the same intercept and coefficient matrix again gives x(2)={x2}.",
                           "Apply the intercept and both coefficient rows at each forecast step.",
                           "Compute the full first forecast vector before using either of its components in step two."))
    return items


def x_bias_variance_trade_off():
    cases = (([6, 10], 8, 2), ([4, 8, 12, 8], 8, 3), ([5, 9, 13, 9], 8, 2))
    items = []
    for i, (predictions, truth, noise) in enumerate(cases, 1):
        mean_prediction = sum(predictions) / len(predictions)
        bias_sq = (mean_prediction - truth) ** 2
        variance = sum((p - mean_prediction) ** 2 for p in predictions) / len(predictions)
        result = int(bias_sq + variance + noise)
        # Independent empirical check: average noisy squared error decomposes to the same expected risk.
        empirical = sum((p - truth) ** 2 for p in predictions) / len(predictions) + noise
        checked = int(empirical)
        prompt = (f"Across repeated training sets, an estimator predicts {predictions} for the same test input whose "
                  f"noise-free target is {truth}. The irreducible noise variance is {noise}. Treat the listed "
                  f"predictions as the full training-set distribution. What is the expected test MSE from the "
                  f"bias-variance decomposition?")
        items.append(_item("x_bias_variance_trade_off", i, prompt, result, checked,
                           "squared bias plus population variance plus irreducible noise",
                           f"The mean prediction is {mean_prediction}; squared bias is {bias_sq}, estimator variance is {variance}, and noise variance is {noise}.",
                           "First average predictions across training sets; bias is measured against the noise-free target.",
                           "Add squared bias, population variance of the predictions, and irreducible noise variance."))
    return items


def x_calculus_derivatives():
    cases = ((2, 1, 1, -1, 2), (1, 2, 2, 1, 1), (3, -2, 1, 2, 2))
    items = []
    for i, (a, b, c, d, x) in enumerate(cases, 1):
        u = a * x + b
        v = c * x + d
        result = 2 * a * u * v + c * u * u
        # Independent check expands (a*x+b)^2(c*x+d), then differentiates coefficients.
        coeff3 = a * a * c
        coeff2 = a * a * d + 2 * a * b * c
        coeff1 = 2 * a * b * d + b * b * c
        checked = 3 * coeff3 * x * x + 2 * coeff2 * x + coeff1
        first_factor = f"{a}x{b:+d}"
        second_factor = f"{c}x{d:+d}"
        prompt = (f"Let f(x)=({first_factor})²({second_factor}). Use differentiation rules to find f'({x}); "
                  f"give the exact integer value.")
        items.append(_item("x_calculus_derivatives", i, prompt, result, checked,
                           "product and chain rules with independent expanded-polynomial derivative",
                           f"With u={first_factor} and v={second_factor}, f'=2·{a}·u·v+{c}·u²; at x={x}, this is {result}.",
                           "Differentiate the squared linear factor and the other linear factor separately.",
                           "Apply the product rule, then substitute x only after differentiating."))
    return items


def generate(seed=0):
    if seed != 0:
        raise ValueError("quick_band3_c05 is deterministic and accepts seed=0 only")
    builders = (statistical_outliers, step_counting, stochastic_gradient_descent, taylor_two_var,
                ts_outliers_anomalies, var_models, x_bias_variance_trade_off, x_calculus_derivatives)
    return [item for builder in builders for item in builder()]


if __name__ == "__main__":
    print(write_items(FAMILY, generate(seed=0)))
