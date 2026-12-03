"""Three exact, concept-specific medium checks for each T193 chunk-01 unit."""

from fractions import Fraction
from decimal import Decimal, ROUND_HALF_UP
from math import comb, factorial, prod

from bank.common import PARTS, write_items

FAMILY = "quick_band3_c01"
MEDIUM = dict(zip(PARTS, (2, 2, 2, 2), strict=True))


def _item(skill, number, prompt, answer, checked, method, work, nudge, step):
    answer = Fraction(answer)
    checked = Fraction(checked)
    if answer != checked:
        raise ValueError(f"{skill} case {number}: independent check disagrees")
    if answer.denominator == 1:
        answer_text = str(answer.numerator)
        tolerance = 0
    else:
        answer_text = str((Decimal(answer.numerator) / Decimal(answer.denominator)).quantize(Decimal("0.000001"), rounding=ROUND_HALF_UP))
        tolerance = 0.0000005
        prompt += " Round to 6 decimal places."
    rendered = Fraction(answer_text)
    if tolerance and abs(answer - rendered) >= Fraction(str(tolerance)):
        raise ValueError(f"{skill} case {number}: rounded answer has a tie or wrong precision")
    return {
        "id": f"g_{FAMILY}_{skill}_{number:02d}",
        "family": FAMILY,
        "question_text": prompt,
        "source_kind": "generated",
        "needs_figure": False,
        "format": "numeric",
        "answer": answer_text,
        "answer_value": float(rendered),
        "tolerance": tolerance,
        "checked_by": method,
        "key_receipt": {"method": f"independent: {method}", "value": answer_text},
        "solution": f"{work} The result is {answer_text}.",
        "hint": {"nudge": nudge, "step": step},
        "tests": [{"skill": skill, "w": 1.0}],
        "difficulty_parts": MEDIUM.copy(),
        "difficulty_raw": 8,
    }


def anova():
    cases = (
        ([[-1, 0, 1], [1, 2, 3], [3, 4, 5]],),
        ([[-1, 0, 1], [0, 1, 2], [1, 2, 3]],),
        ([[-2, 0, 2], [0, 2, 4], [2, 4, 6]],),
    )
    for i, (groups,) in enumerate(cases, 1):
        sizes = [len(group) for group in groups]
        means = [Fraction(sum(group), len(group)) for group in groups]
        grand = Fraction(sum(map(sum, groups)), sum(sizes))
        ss_between = sum(n * (m - grand) ** 2 for n, m in zip(sizes, means))
        ss_within = sum((x - m) ** 2 for group, m in zip(groups, means) for x in group)
        answer = (ss_between / (len(groups) - 1)) / (ss_within / (sum(sizes) - len(groups)))
        total = sum(map(sum, groups))
        total_sq = sum(x * x for group in groups for x in group)
        group_totals = [sum(group) for group in groups]
        ss_total = Fraction(total_sq) - Fraction(total * total, sum(sizes))
        ss_between_from_totals = sum(Fraction(group_total * group_total, n) for group_total, n in zip(group_totals, sizes)) - Fraction(total * total, sum(sizes))
        ss_within_from_totals = ss_total - ss_between_from_totals
        checked = (ss_between_from_totals / (len(groups) - 1)) / (ss_within_from_totals / (sum(sizes) - len(groups)))
        yield _item("anova", i, f"A one-way ANOVA compares three groups with equal-variance independent observations. Compute the F statistic from these complete samples (report an exact number): {groups}.", answer, checked, "group means and within-group residuals", f"The group means are {means}; their weighted spread gives SS-between={ss_between}, while residuals within groups give SS-within={ss_within}. Divide each by its degrees of freedom before taking the ratio.", "Find each sample mean, then separate between-group and within-group variation.", "Use df-between=2 and df-within=6; F is the ratio of the two mean squares.")


def bayesian_case_studies():
    cases = ((2, 2, 4, 6), (1, 3, 3, 5), (3, 1, 5, 7))
    for i, (a, b, successes, failures) in enumerate(cases, 1):
        # Compare Beta(a,b) and Beta(1,1) by the observed data's Bayes factor.
        numerator = Fraction(1)
        denominator = Fraction(1)
        for j in range(successes):
            numerator *= Fraction(a + j, a + b + j)
            denominator *= Fraction(1 + j, 2 + j)
        for j in range(failures):
            numerator *= Fraction(b + j, a + b + successes + j)
            denominator *= Fraction(1 + j, 2 + successes + j)
        answer = numerator / denominator
        # Independent beta-function form, using rising factorials rather than sequential predictions.
        rising = lambda start, count: prod(start + k for k in range(count))
        checked = Fraction(rising(a, successes) * rising(b, failures) * rising(2, successes + failures),
                           rising(a + b, successes + failures) * rising(1, successes) * rising(1, failures))
        prompt = (f"A Bernoulli model M1 has prior Beta({a},{b}); M0 has prior Beta(1,1). The observed study records {successes} successes and {failures} failures. "
                  "Using the beta-binomial marginal likelihood (the binomial coefficient cancels), what is Bayes factor P(data|M1)/P(data|M0)?")
        yield _item("bayesian_case_studies", i, prompt, answer, checked, "sequential posterior-predictive evidence", f"Multiply the M1 predictive probabilities for the observed successes and failures, then divide by the uniform-prior M0 evidence; the ratio is {answer}.", "Bayes factor compares integrated likelihoods under the two specified priors.", "Update the predictive numerator after each observation; common ordering factors cancel.")


def bayesian_vs_frequentist():
    cases = ((2, 2, 7, 10), (1, 3, 8, 10), (3, 1, 6, 10))
    for i, (a, b, k, n) in enumerate(cases, 1):
        post_a, post_b = a + k, b + n - k
        posterior = Fraction(sum(comb(post_a + post_b - 1, j) for j in range(post_a)), 2 ** (post_a + post_b - 1))
        p_value = Fraction(sum(comb(n, j) for j in range(k, n + 1)), 2**n)
        answer = posterior - p_value
        # Integrate the normalized beta density after expanding (1-theta)^(post_b-1).
        normalization = Fraction(factorial(post_a + post_b - 1), factorial(post_a - 1) * factorial(post_b - 1))
        lower_integral = sum(
            Fraction((-1) ** power * comb(post_b - 1, power), (post_a + power) * 2 ** (post_a + power))
            for power in range(post_b)
        )
        checked_post = 1 - normalization * lower_integral
        checked_p = Fraction(sum(1 for mask in range(2**n) if mask.bit_count() >= k), 2**n)
        checked = checked_post - checked_p
        prompt = (f"A coin has prior Beta({a},{b}); after {k} heads in {n} tosses, compare the Bayesian posterior probability P(theta>1/2|data) "
                  "with the one-sided exact frequentist p-value for H0: theta=1/2. What is P(theta>1/2|data) minus that p-value? Give the difference as a probability (not a percent).")
        yield _item("bayesian_vs_frequentist", i, prompt, answer, checked, "integer-beta tail and exact binomial test", f"The posterior tail is {posterior}; the exact null tail probability is {p_value}. Their difference is {answer}.", "The posterior probability conditions on a prior and observed data; the p-value assumes the null parameter.", "Compute the posterior beta tail and the binomial upper tail separately, then subtract.")


def beta_binomial_model():
    cases = ((2, 3, 4, 5, 2), (1, 2, 3, 4, 3), (3, 2, 5, 6, 4))
    for i, (a, b, seen_s, seen_f, future_n) in enumerate(cases, 1):
        aa, bb = a + seen_s, b + seen_f
        # Predictive probability of exactly two successes in future_n trials.
        answer = Fraction(comb(future_n, 2) * prod(aa + j for j in range(2)) * prod(bb + j for j in range(future_n - 2)),
                          prod(aa + bb + j for j in range(future_n)))
        # Polya urn dynamic program: update the full count distribution one future draw at a time.
        dist = {0: Fraction(1)}
        for t in range(future_n):
            nxt = {}
            for wins, probability in dist.items():
                nxt[wins] = nxt.get(wins, Fraction(0)) + probability * Fraction(bb + t - wins, aa + bb + t)
                nxt[wins + 1] = nxt.get(wins + 1, Fraction(0)) + probability * Fraction(aa + wins, aa + bb + t)
            dist = nxt
        checked = dist[2]
        prompt = (f"A Beta({a},{b}) prior is updated by {seen_s} successes and {seen_f} failures. For the next {future_n} Bernoulli trials under the shared unknown rate, "
                  "what is the posterior predictive probability of exactly 2 successes?")
        yield _item("beta_binomial_model", i, prompt, answer, checked, "beta-binomial predictive mass", f"The posterior is Beta({aa},{bb}); the beta-binomial mass at two successes is {answer}.", "Update both beta shape parameters before predicting the batch.", "Use the binomial coefficient times the two rising-factor products, divided by the total-shape rising product.")


def bias_variance_decomposition():
    cases = (([8, 10, 12, 14], 10, 3), ([4, 7, 9, 12], 8, 2), ([15, 17, 18, 22], 18, 5))
    for i, (estimates, truth, noise_var) in enumerate(cases, 1):
        mean = Fraction(sum(estimates), len(estimates))
        bias2 = (mean - truth) ** 2
        variance = sum((x - mean) ** 2 for x in estimates) / len(estimates)
        answer = bias2 + variance + noise_var
        checked = Fraction(sum((x - truth) ** 2 for x in estimates), len(estimates)) + noise_var
        prompt = f"Across repeated training sets, a predictor has estimates {estimates} for true target {truth}; irreducible noise variance is {noise_var}. Under squared loss, compute expected test error using bias² + variance + noise."
        yield _item("bias_variance_decomposition", i, prompt, answer, checked, "mean bias and population variance decomposition", f"The estimate mean is {mean}, so squared bias is {bias2}; population variance is {variance}. Adding noise variance gives {answer}.", "Use the population variance across training-set estimates, not a sample variance.", "Compute the estimate mean, its squared offset from truth, then add the spread and noise terms.")


def box_jenkins():
    cases = (([1, 2, 0, -1, 3, 1, -2, 0], 3), ([2, -1, 1, 0, -2, 3, 1, -1, 2], 2), ([0, 2, -1, 3, 1, -2, 2, 0, -1, 1], 3))
    for i, (residuals, lag_count) in enumerate(cases, 1):
        n = len(residuals)
        mean = Fraction(sum(residuals), n)
        centered = [Fraction(x) - mean for x in residuals]
        denom = sum(x * x for x in centered)
        rhos = [sum(centered[t] * centered[t - lag] for t in range(lag, n)) / denom for lag in range(1, lag_count + 1)]
        answer = n * (n + 2) * sum(rho * rho / (n - lag) for lag, rho in enumerate(rhos, 1))
        # Independent expanded-sum route: expand centered cross-products without using centered residuals.
        raw_total_sq = sum(x * x for x in residuals)
        raw_denom = Fraction(raw_total_sq) - n * mean * mean
        raw_correlations = []
        for lag in range(1, lag_count + 1):
            pairs = n - lag
            raw_cross = sum(residuals[t] * residuals[t-lag] for t in range(lag, n))
            left_sum = sum(residuals[lag:])
            right_sum = sum(residuals[:-lag])
            raw_correlations.append((Fraction(raw_cross) - mean * (left_sum + right_sum) + pairs * mean * mean) / raw_denom)
        checked = n * (n + 2) * sum(rho * rho / (n - lag) for lag, rho in enumerate(raw_correlations, 1))
        yield _item("box_jenkins", i, f"After estimating an ARIMA model, Box-Jenkins diagnostic checking uses the Ljung-Box statistic. For residuals {residuals}, compute Q at lags 1 through {lag_count}, using the sample-mean-centered autocorrelations and n={n}.", answer, checked, "residual ACF and Ljung-Box diagnostic", f"The centered residual autocorrelations are {rhos}; substituting them in Q=n(n+2)Σ(rho_k²/(n-k)) gives {answer}.", "This is a residual whiteness check after model estimation; center residuals first.", "For each lag, divide the centered lagged cross-product by total centered sum of squares, then apply the Ljung-Box weights.")


def chi_square_tests():
    cases = (
        ([18, 22, 20], [20, 20, 20], "goodness-of-fit"),
        ([[30, 10], [20, 20]], None, "independence"),
        ([[12, 8], [18, 12]], None, "homogeneity"),
    )
    for i, (observed, expected, kind) in enumerate(cases, 1):
        if expected is not None:
            answer = sum(Fraction((o-e)**2, e) for o, e in zip(observed, expected))
            checked = sum(Fraction(o*o, e) - 2*o + e for o, e in zip(observed, expected))
            prompt = f"A goodness-of-fit test compares observed counts {observed} with specified expected counts {expected}. Compute Pearson's chi-square statistic."
            work = f"Sum (O-E)²/E for the three categories: {answer}."
        else:
            row_totals = [sum(row) for row in observed]
            col_totals = [sum(row[j] for row in observed) for j in range(len(observed[0]))]
            total = sum(row_totals)
            expected_cells = [[Fraction(r*c, total) for c in col_totals] for r in row_totals]
            answer = sum(Fraction((observed[r][c]-expected_cells[r][c])**2, expected_cells[r][c]) for r in range(len(observed)) for c in range(len(col_totals)))
            checked = sum(Fraction(observed[r][c]**2 * total, row_totals[r] * col_totals[c]) for r in range(len(row_totals)) for c in range(len(col_totals))) - total
            label = "independence" if kind == "independence" else "homogeneity"
            prompt = f"A chi-square test of {label} is applied to this 2×2 count table (rows are groups, columns are outcomes): {observed}. Compute Pearson's statistic using expected counts under the null."
            work = f"Expected cells under the null are {expected_cells}; summing their Pearson contributions gives {answer}."
        yield _item("chi_square_tests", i, prompt, answer, checked, f"Pearson {kind} statistic", work, "Under the null, compare each observed cell with its expected count.", "For a table, find row and column totals first; expected count is row×column/overall total.")


def co_game_theory():
    cases = (((4, 0), (1, 3)), ((5, 1), (0, 4)), ((3, -1), (2, 4)))
    for i, matrix in enumerate(cases, 1):
        a, b = matrix[0]
        c, d = matrix[1]
        denominator = a - b - c + d
        p = Fraction(d - c, denominator)  # row player's mix making column indifferent
        q = Fraction(d - b, denominator)  # column player's mix making rows indifferent
        answer = p * a + (1-p) * c
        checked = max(q * a + (1 - q) * b, q * c + (1 - q) * d)
        prompt = f"In the zero-sum game with row payoffs {matrix}, the row player maximizes and the column player minimizes. Find the minimax value of the game (expected payoff per play)."
        yield _item("co_game_theory", i, prompt, answer, checked, "indifference equations for mixed strategies", f"Making the column player's choices indifferent gives row probability p={p}; the expected payoff against either column is {answer}.", "At equilibrium, each player mixes to make the opponent indifferent between their pure choices.", "Solve the row mix from the two column payoffs, then evaluate either column's expected payoff.")


def generate(seed=0):
    if seed != 0:
        raise ValueError(f"{FAMILY} is deterministic and accepts seed=0 only")
    builders = (anova, bayesian_case_studies, bayesian_vs_frequentist, beta_binomial_model,
                bias_variance_decomposition, box_jenkins, chi_square_tests, co_game_theory)
    return [item for build in builders for item in build()]


if __name__ == "__main__":
    print(write_items(FAMILY, generate(seed=0)))
