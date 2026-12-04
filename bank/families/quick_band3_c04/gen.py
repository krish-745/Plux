"""Three independently checked medium numeric items per requested T193 leaf."""

from decimal import Decimal, ROUND_HALF_UP, localcontext
from fractions import Fraction
from itertools import combinations
from math import factorial, sqrt

from bank.common import PARTS, write_items

FAMILY = "quick_band3_c04"
MEDIUM = dict(zip(PARTS, (2, 2, 2, 2), strict=True))
ROUND_SENTENCE = "Round to 2 decimal places."


def _decimal(value):
    if isinstance(value, Fraction):
        with localcontext() as context:
            context.prec = 50
            return Decimal(value.numerator) / Decimal(value.denominator)
    return Decimal(str(value))


def _round2(value):
    exact = value if isinstance(value, Fraction) else None
    decimal = _decimal(value)
    if exact is not None:
        scaled = exact * 100
        lower = scaled.numerator // scaled.denominator
        if scaled - lower == Fraction(1, 2):
            raise ValueError("rounded key is an exact midpoint")
    else:
        with localcontext() as context:
            context.prec = 50
            scaled = decimal * 100
            lower = int(scaled // 1)
            if abs(scaled - Decimal(lower) - Decimal("0.5")) < Decimal("1e-35"):
                raise ValueError("rounded key is an exact midpoint")
    return decimal.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def _item(skill, number, prompt, result, checked, method, check_method, work, nudge, step, decimal=False):
    if decimal and not prompt.endswith(ROUND_SENTENCE):
        prompt = f"{prompt.rstrip()} {ROUND_SENTENCE}"
    answer = str(_round2(result)) if decimal else str(int(result))
    checked_answer = str(_round2(checked)) if decimal else str(int(checked))
    if answer != checked_answer:
        raise ValueError(f"{skill} case {number}: {check_method} disagrees with {method}")
    return {
        "id": f"g_{FAMILY}_{skill}_{number:02d}", "family": FAMILY,
        "question_text": prompt, "source_kind": "generated", "needs_figure": False,
        "format": "numeric", "answer": answer, "answer_value": float(answer),
        "tolerance": 0.005 if decimal else 0,
        "checked_by": method,
        "key_receipt": {"method": check_method, "value": checked_answer},
        "solution": f"{work} The requested value is {answer}.",
        "hint": {"nudge": nudge, "step": step},
        "tests": [{"skill": skill, "w": 1.0}],
        "difficulty_parts": MEDIUM.copy(), "difficulty_raw": 8,
    }


def _density():
    cases = [
        ([-4, 0, 2, 8, 12, 15], 3, 2),
        ([-5, 1, 4, 9, 13, 20, 25], 6, 3),
        ([-8, 1, 4, 10, 14], 5, 2),
    ]
    for i, (samples, query, k) in enumerate(cases, 1):
        distances = [abs(x-query) for x in samples]
        if len(set(distances)) != len(distances):
            raise ValueError("kNN cases must have non-tied sample distances")
        # Solver: the k-th order statistic determines the window radius.
        ordered = sorted(distances)
        radius = ordered[k-1]
        ordinal = {1: "1st", 2: "2nd", 3: "3rd"}[k]
        result = Fraction(k, len(samples) * 2 * radius)
        # Independent check: find the first distinct radius whose closed window contains k samples.
        candidates = sorted(set(distances))
        check_radius = next(r for r in candidates if sum(d <= r for d in distances) >= k)
        checked = Fraction(k, len(samples) * 2 * check_radius)
        work = (f"Distances from {query} are {distances}; sorted, the {ordinal} distance is {radius}. "
                f"Thus the 1D kNN density is k/(n·2r)={k}/({len(samples)}·{2*radius})="
                f"{float(result):.6f}.")
        yield _item(
            "nonparametric_density_estimation", i,
            f"For samples {samples}, estimate the one-dimensional density at x={query} using the k-nearest-neighbor window with k={k}. Use the distance to the kth nearest sample as radius r and estimate k/(n·2r).",
            result, checked, "k-th distance order statistic", "first-radius count reaching k samples",
            work, "Order the distances from the query; do not sort the sample values themselves.",
            "Use the kth distance as the window radius, then divide k by n times the window width.", True)


def _projection():
    cases = [
        ((5, 0), (1, 2), "Project v=(5,0) onto span{(1,2)}. What is the squared length of the projection?", "The coefficient is v·u/(u·u)=5/5=1, so the projection is (1,2) and its squared length is 5."),
        ((2, 2), (1, 1), "Project v=(2,2) orthogonally onto span{(1,1)}. What is the squared length of the projection?", "The coefficient is 4/2=2; the projected vector is (2,2), whose squared length is 8."),
        ((4, 0, 2), (1, 0, 1), "Project v=(4,0,2) onto span{(1,0,1)}. What is the squared length of the projection?", "The coefficient is 6/2=3; the projected vector is (3,0,3), with squared length 18."),
    ]
    for i, (v, u, prompt, work) in enumerate(cases, 1):
        dot = sum(a*b for a, b in zip(v, u, strict=True))
        norm2 = sum(a*a for a in u)
        result = Fraction(dot*dot, norm2)
        coefficient = Fraction(dot, norm2)
        projected = tuple(coefficient*a for a in u)
        checked = sum(component*component for component in projected)
        yield _item("orthogonal_subspaces_projection", i, prompt, result, checked,
                    "inner-product quotient for squared projection norm", "project coordinates then sum their squares",
                    work, "A projection onto a line is a scalar multiple of its direction vector.",
                    "Find the coefficient using the inner product, then construct the projected vector.")


def _partial_from_monomials(terms, x, y, kind):
    value = Fraction(0)
    for coefficient, px, py in terms:
        if kind == "x":
            value += coefficient * px * x**(px-1) * y**py
        elif kind == "xy":
            value += coefficient * px * py * x**(px-1) * y**(py-1)
        elif kind == "direction":
            dx, dy = Fraction(3, 5), Fraction(4, 5)
            if px:
                value += coefficient * dx*px*x**(px-1)*y**py
            if py:
                value += coefficient * dy*py*x**px*y**(py-1)
    return value


def _shifted_coefficient(terms, x, y, ux, uy):
    # Coefficient of u^ux v^uy after substituting (x+u,y+v).
    from math import comb
    return sum(Fraction(c * comb(px, ux) * comb(py, uy) * x**(px-ux) * y**(py-uy))
               for c, px, py in terms if px >= ux and py >= uy)


def _partials():
    cases = [
        ([(2, 2, 1), (3, 1, 2)], 2, 1, "x", "f_x(2,1)", "f(x,y)=2x²y+3xy²", 11,
         "Termwise differentiation gives f_x=4xy+3y²=11."),
        ([(1, 3, 0), (2, 2, 1), (-1, 0, 3)], 1, 2, "xy", "f_xy(1,2)", "f(x,y)=x³+2x²y−y³", 4,
         "Differentiate twice: f_xy=4x, so at x=1 the mixed partial is 4."),
        ([(1, 2, 0), (1, 1, 1), (2, 0, 2)], 3, -1, "direction", "the directional derivative at (3,−1) along unit vector (3/5,4/5)", "f(x,y)=x²+xy+2y²", Fraction(11, 5),
         "The gradient is (2x+y,x+4y)=(5,−1); dotting with (3/5,4/5) gives 11/5."),
    ]
    for i, (terms, x, y, kind, ask, formula, result, work) in enumerate(cases, 1):
        symbolic = _partial_from_monomials(terms, x, y, kind)
        if kind == "x":
            checked = _shifted_coefficient(terms, x, y, 1, 0)
        elif kind == "xy":
            checked = _shifted_coefficient(terms, x, y, 1, 1)
        else:
            checked = (Fraction(3, 5)*_shifted_coefficient(terms, x, y, 1, 0)
                       + Fraction(4, 5)*_shifted_coefficient(terms, x, y, 0, 1))
        if symbolic != result:
            raise ValueError(f"partial derivative case {i}: computed {symbolic}, expected {result}")
        yield _item("partial_derivatives", i, f"For {formula}, find {ask}.", symbolic, checked,
                    "differentiate monomial coefficients", "coefficient of shifted polynomial",
                    work, "Hold the other variable fixed for each partial derivative.",
                    "Differentiate term by term, then evaluate at the stated point.", i == 3)


def _dp_max_safe(thresholds):
    reachable = {0}
    for threshold in thresholds:
        reachable = {total + occupancy for total in reachable for occupancy in range(threshold)}
    return max(reachable)


def _pigeonhole():
    cases = [
        ((3, 3, 3, 3), "Four labeled boxes each need 3 items for a hit. What fewest items guarantee some box reaches its target?", "Each box can avoid its target with 2 items, for 8 safe placements; item 9 forces a hit."),
        ((4, 4, 4, 4, 4, 4, 4), "Seven sock colors each need 4 socks for a match of four. What fewest socks guarantee some color reaches its target?", "At most 3 in each of 7 colors gives 21 without a four-of-a-kind; the next sock forces one."),
        ((2, 3, 4, 2, 5), "Five labeled storage bins have respective target occupancies 2, 3, 4, 2, and 5. What fewest placed objects guarantee at least one bin reaches its own target?", "Safe capacities are respectively 1, 2, 3, 1, and 4, totaling 11. The twelfth object exceeds the total safe capacity."),
    ]
    for i, (thresholds, prompt, work) in enumerate(cases, 1):
        result = sum(q-1 for q in thresholds) + 1
        checked = _dp_max_safe(thresholds) + 1
        yield _item("pigeonhole_principle", i, prompt, result, checked,
                    "sum of per-box safe capacities", "dynamic-programming maximum safe total",
                    work, "For each box, count how many items it can hold while still missing its target.",
                    "Add the safe capacities; the next object guarantees that some box reaches its threshold.")


def _rising(start, count):
    product = 1
    for offset in range(count):
        product *= start + offset
    return product


def _beta(a, b):
    return Fraction(factorial(a-1) * factorial(b-1), factorial(a+b-1))


def _posterior():
    cases = [(2, 3, 4, 6), (1, 1, 2, 5), (3, 2, 1, 4)]
    for i, (a, b, successes, trials) in enumerate(cases, 1):
        failures = trials - successes
        alpha, beta = a + successes, b + failures
        # Solver: conjugate posterior Beta(alpha,beta), then its predictive mean.
        result = Fraction(alpha, alpha + beta)
        # Independent check: ratio of integrated beta-binomial evidence with/without one success.
        data_evidence = _beta(a+successes, b+failures) / _beta(a, b)
        augmented_evidence = _beta(a+successes+1, b+failures) / _beta(a, b)
        checked = augmented_evidence / data_evidence
        work = (f"The posterior is Beta({alpha},{beta}); its mean is {alpha}/{alpha+beta}="
                f"{float(result):.6f}. Equivalently, integrating the rate gives marginal evidence ratio "
                f"B({alpha+1},{beta})/B({alpha},{beta})={float(checked):.6f}.")
        yield _item("posterior_predictive", i,
                    f"A Bernoulli rate has prior Beta(α={a}, β={b}). After {successes} {('success' if successes == 1 else 'successes')} in {trials} observations, find the posterior predictive probability of success on the next observation.",
                    result, checked, "conjugate posterior mean", "ratio of integrated beta-binomial likelihoods",
                    work, "Update α with successes and β with failures.",
                    "The predictive probability is the mean of the updated Beta posterior.", True)


def _bounds():
    cases = [
        (12, 30, "A nonnegative random variable has mean 12. By Markov's inequality, what upper bound (percent) follows for P(X≥30)?", [(0, Fraction(3, 5)), (30, Fraction(2, 5))]),
        (50, 12, "A random variable has mean 50 and variance 36. By Chebyshev's inequality, what upper bound (percent) follows for P(|X−50|≥12)?", [(38, Fraction(1, 8)), (50, Fraction(3, 4)), (62, Fraction(1, 8))]),
        (8, 20, "A nonnegative variable has mean 8. What Markov upper bound (percent) follows for P(X≥20)?", [(0, Fraction(3, 5)), (20, Fraction(2, 5))]),
    ]
    for i, (mean_or_variance, threshold, prompt, distribution) in enumerate(cases, 1):
        if i == 2:
            result = Fraction(100 * 36, threshold**2)
            mean = 50
            variance = 36
            method = "Chebyshev variance divided by squared deviation"
        else:
            mean = mean_or_variance
            result = Fraction(100 * mean, threshold)
            variance = sum(probability * (value-mean)**2 for value, probability in distribution)
            method = "Markov mean divided by event threshold"
        mass = sum(probability for _, probability in distribution)
        checked_mean = sum(value*probability for value, probability in distribution)
        checked_variance = sum(probability*(value-checked_mean)**2 for value, probability in distribution)
        tail = sum(probability for value, probability in distribution
                   if value >= threshold if i != 2) if i != 2 else sum(
                       probability for value, probability in distribution if abs(value-mean) >= threshold)
        if mass != 1 or checked_mean != mean or checked_variance != variance:
            raise ValueError(f"extremal distribution {i} does not match its stated moments")
        checked = 100 * tail
        work = (f"The stated moment inequality gives {float(result):g}%. A matching extremal distribution "
                f"has mass {mass}, mean {checked_mean}, variance {checked_variance}, and tail probability "
                f"{tail}; its tail is {checked}%.")
        yield _item("probability_inequalities", i, prompt, result, checked, method,
                    "moment-checked extremal discrete distribution", work,
                    "Use the mean for Markov or the variance and squared deviation for Chebyshev.",
                    "Evaluate the stated bound, then verify it against a distribution attaining the bound.")


def _det(matrix):
    if len(matrix) == 1:
        return matrix[0][0]
    return sum(((-1)**j) * matrix[0][j] * _det([row[:j] + row[j+1:] for row in matrix[1:]])
               for j in range(len(matrix)))


def _partial_cofactor(xy, xz, yz):
    # -precision_xy / sqrt(precision_xx precision_yy), from cofactors of R.
    determinant = 1 + 2*xy*xz*yz - xy*xy - xz*xz - yz*yz
    cofactor_xx = 1 - yz*yz
    cofactor_yy = 1 - xz*xz
    cofactor_yx = xz*yz - xy
    precision_xy = cofactor_yx / determinant
    precision_xx = cofactor_xx / determinant
    precision_yy = cofactor_yy / determinant
    return -precision_xy / sqrt(precision_xx * precision_yy)


def _correlation():
    cases = [(0.60, 0.20, 0.50, "For r_xy=0.60, r_xz=0.20, r_yz=0.50, compute the partial correlation r_xy.z."),
             (0.52, 0.10, 0.30, "For r_xy=0.52, r_xz=0.10, r_yz=0.30, compute r_xy.z."),
             (0.70, 0.30, 0.40, "For r_xy=0.70, r_xz=0.30, r_yz=0.40, compute r_xy.z.")]
    for i, (xy, xz, yz, prompt) in enumerate(cases, 1):
        # Solver: correlate residuals after projecting x and y on standardized z.
        numerator = xy - xz*yz
        residual_x_variance = 1 - xz*xz
        residual_y_variance = 1 - yz*yz
        result = numerator / sqrt(residual_x_variance*residual_y_variance)
        # Independent check: use off-diagonal and diagonal cofactors of the 3x3 correlation matrix.
        matrix = [[1, xy, xz], [xy, 1, yz], [xz, yz, 1]]
        determinant = _det(matrix)
        checked = _partial_cofactor(xy, xz, yz)
        if determinant <= 0:
            raise ValueError("correlation matrix must be positive definite")
        work = (f"Residual covariance is {numerator:.4f}; residual variances are "
                f"{residual_x_variance:.4f} and {residual_y_variance:.4f}. Their correlation is "
                f"{result:.6f}; the precision-matrix cofactor check agrees.")
        yield _item("simple_partial_multiple_correlation", i, prompt, result, checked,
                    "residual-vector covariance and variances", "precision-matrix cofactors",
                    work, "Remove the linear component explained by z from x and y.",
                    "Correlate the residuals, or use the inverse correlation matrix cofactors.", True)


def _rank_by_elimination(columns):
    matrix = [list(row) for row in zip(*columns, strict=True)]
    rows, cols = len(matrix), len(matrix[0])
    pivot_row = 0
    for col in range(cols):
        pivot = next((r for r in range(pivot_row, rows) if matrix[r][col]), None)
        if pivot is None:
            continue
        matrix[pivot_row], matrix[pivot] = matrix[pivot], matrix[pivot_row]
        scale = matrix[pivot_row][col]
        matrix[pivot_row] = [value / scale for value in matrix[pivot_row]]
        for r in range(rows):
            if r != pivot_row and matrix[r][col]:
                factor = matrix[r][col]
                matrix[r] = [a-factor*b for a, b in zip(matrix[r], matrix[pivot_row], strict=True)]
        pivot_row += 1
        if pivot_row == rows:
            break
    return pivot_row


def _rank_by_minors(columns):
    matrix = [list(row) for row in zip(*columns, strict=True)]
    rows, cols = len(matrix), len(matrix[0])
    for size in range(min(rows, cols), 0, -1):
        if any(_det([[matrix[r][c] for c in chosen_cols] for r in chosen_rows]) != 0
               for chosen_rows in combinations(range(rows), size)
               for chosen_cols in combinations(range(cols), size)):
            return size
    return 0


def _span():
    cases = [
        (((1, 0, 1), (0, 1, 1), (1, 1, 2)), "In R³, what is the dimension of span{(1,0,1),(0,1,1),(1,1,2)}?", "Elimination gives two pivots: the third column equals the sum of the first two. A 2×2 minor from the first two columns is nonzero, confirming rank 2."),
        (((1, 2, 0), (0, 1, 1), (1, 0, 1)), "What is the dimension of span{(1,2,0),(0,1,1),(1,0,1)} in R³?", "Elimination gives three pivots. The full determinant is 3, a nonzero 3×3 minor, so all three vectors are independent."),
        (((2, 1), (4, 2), (-2, -1)), "What is the dimension of span{(2,1),(4,2),(-2,-1)} in R²?", "Elimination leaves one pivot because the second and third columns are multiples of the first. A 1×1 minor is nonzero, confirming rank 1."),
    ]
    for i, (columns, prompt, work) in enumerate(cases, 1):
        result = _rank_by_elimination(columns)
        checked = _rank_by_minors(columns)
        yield _item("span_linear_independence", i, prompt, result, checked,
                    "Gaussian elimination", "largest nonzero exact minor", work,
                    "The span dimension is the number of independent directions in the set.",
                    "Row-reduce the vectors as columns and count pivots.")


def generate(seed=0):
    if seed != 0:
        raise ValueError("quick_band3_c04 is deterministic and accepts seed=0 only")
    builders = (_density, _projection, _partials, _pigeonhole, _posterior, _bounds, _correlation, _span)
    return [item for builder in builders for item in builder()]


if __name__ == "__main__":
    print(write_items(FAMILY, generate(seed=0)))
