"""Three independently checked numeric questions for each requested unit."""

from fractions import Fraction
from decimal import Decimal, ROUND_HALF_UP
from math import comb, lcm

from bank.common import PARTS, write_items

FAMILY = "quick_band3_c02"
MEDIUM = dict(zip(PARTS, (2, 2, 2, 2), strict=True))


def _item(skill, number, prompt, result, checked, method, work, nudge, step):
    if Fraction(result) != Fraction(checked):
        raise ValueError(f"{skill} case {number}: independent check disagrees")
    exact = Fraction(result)
    answer = str(exact.numerator) if exact.denominator == 1 else format(
        (Decimal(exact.numerator) / Decimal(exact.denominator)).quantize(Decimal("0.000001"), rounding=ROUND_HALF_UP), ".6f")
    tolerance = 0 if exact.denominator == 1 else 0.0000005
    if tolerance:
        prompt += " Round to 6 decimal places."
        if abs(Fraction(answer) - exact) >= Fraction(str(tolerance)):
            raise ValueError(f"{skill} case {number}: rounded answer has a tie or wrong precision")
    return {
        "id": f"g_{FAMILY}_{skill}_{number:02d}", "family": FAMILY,
        "question_text": prompt, "source_kind": "generated", "needs_figure": False,
        "format": "numeric", "answer": answer, "answer_value": float(answer),
        "tolerance": tolerance, "checked_by": method,
        "key_receipt": {"method": f"independent: {method}", "value": str(checked)},
        "solution": f"{work} The requested answer is {answer}.",
        "hint": {"nudge": nudge, "step": step},
        "tests": [{"skill": skill, "w": 1.0}],
        "difficulty_parts": MEDIUM.copy(), "difficulty_raw": 8,
    }


def _acf_pacf():
    # Biased ACF: rho_k=sum(x[t]x[t-k])/sum(x[t]^2); PACF(2) is the Yule-Walker residual.
    for i, values in enumerate(([1, 0, -1, 0], [1, 1, -1, -1], [1, 2, -1, -2]), 1):
        den = sum(x*x for x in values)
        lag1_sum = sum(values[j]*values[j-1] for j in range(1, len(values)))
        lag2_sum = sum(values[j]*values[j-2] for j in range(2, len(values)))
        r1 = Fraction(lag1_sum, den)
        r2 = Fraction(lag2_sum, den)
        result = (r2-r1*r1)/(1-r1*r1)
        # Regress the zero-padded signal on the lag-2 column after removing lag 1.
        response = values + [0, 0]
        lag_one = [0] + values + [0]
        lag_two = [0, 0] + values
        dot = lambda first, second: sum(x * y for x, y in zip(first, second, strict=True))
        slope = Fraction(dot(lag_two, lag_one), dot(lag_one, lag_one))
        residual = [x - slope * y for x, y in zip(lag_two, lag_one, strict=True)]
        checked = dot(response, residual) / dot(lag_two, residual)
        yield _item("da_acf_pacf", i, f"For the zero-mean series {values}, define biased rho_k as sum(x[t]x[t-k])/sum(x[t]^2), with the numerator summed over overlapping indices only. Using the two-lag Yule-Walker equations, what is the lag-2 partial autocorrelation?", result, checked, "lag-2 Yule-Walker system", f"The lag products give rho1={r1} and rho2={r2}; solving the two equations gives phi22=(rho2-rho1^2)/(1-rho1^2)={result}.", "First calculate the lag-1 and lag-2 products with the stated common denominator.", "Solve the second Yule-Walker coefficient after eliminating the lag-1 coefficient.")


def _multiple_regression():
    cases = ((2, 3, 1), (-1, 4, 2), (5, -2, 3))
    for i, (intercept, b1, b2) in enumerate(cases, 1):
        rows = [(x, z, intercept+b1*x+b2*z) for x, z in ((-1,-1),(-1,1),(1,-1),(1,1))]
        # Orthogonal design: normal equations are diagonal.
        result = (sum(x*y for x, _, y in rows)//4, sum(z*y for _, z, y in rows)//4)
        beta2 = Fraction(rows[1][2] - rows[0][2], 2)
        beta1 = Fraction(rows[2][2] - rows[0][2], 2)
        constant = rows[0][2] + beta1 + beta2
        assert constant + beta1 + beta2 == rows[3][2]
        yield _item("dav_multiple_regression", i, f"A balanced 2x2 regression fits y=b0+b1*x1+b2*x2 to all four combinations of predictor levels -1 and +1. Responses in order [(-1,-1),(-1,+1),(+1,-1),(+1,+1)] are {[r[2] for r in rows]}. What is b2?", result[1], beta2, "orthogonal-design multiple regression", f"Orthogonality makes the x2 normal equation 4*b2=sum(x2*y)={4*result[1]}, so b2={result[1]}.", "Use the contrast between the two x2 levels while averaging across x1.", "Compute the high-x2 mean minus the low-x2 mean, then divide by the two-level contrast of 2.")


def _linear_regression():
    cases = (([0, 1, 2], [1, 3, 4], 3), ([1, 2, 4], [2, 5, 8], 5), ([-2, 0, 2], [7, 3, -1], 3))
    for i, (xs, ys, query) in enumerate(cases, 1):
        n = len(xs); sx=sum(xs); sy=sum(ys); sxx=sum(x*x for x in xs); sxy=sum(x*y for x,y in zip(xs,ys,strict=True))
        slope=Fraction(n*sxy-sx*sy,n*sxx-sx*sx); intercept=Fraction(sy-slope*sx,n)
        result=intercept+slope*query
        # Independent centered-covariance computation followed by the fitted-line evaluation.
        xbar=Fraction(sx,n); ybar=Fraction(sy,n)
        slope2=sum((Fraction(x)-xbar)*(Fraction(y)-ybar) for x,y in zip(xs,ys,strict=True))/sum((Fraction(x)-xbar)**2 for x in xs)
        checked=ybar+slope2*(query-xbar)
        yield _item("ds_linear_regression", i, f"Fit the ordinary least-squares line with an intercept to x={xs}, y={ys}. What fitted y does the model predict at x={query}?", result, checked, "OLS normal equations", f"The normal equations give slope {slope} and intercept {intercept}; the fitted value at x={query} is {result}.", "Fit both slope and intercept; do not force the line through the origin.", "Use the centered covariance over centered sum of squares for slope, then evaluate at the requested x.")


def _game_as_lp():
    cases = (
        (((7, 1), (2, 4)), Fraction(1, 4)),
        (((6, 1), (2, 4)), Fraction(3, 4)),
        (((3, 0), (2, 6)), Fraction(1, 2)),
    )
    for i, (matrix, limit) in enumerate(cases, 1):
        (a, b), (c, d) = matrix
        crossing = Fraction(d - c, a - b - c + d)
        candidates = [Fraction(0), limit]
        if 0 <= crossing <= limit:
            candidates.append(crossing)
        values = [min(c + (a - c) * p, d + (b - d) * p) for p in candidates]
        result = max(values)
        # The feasible grid includes every linear-piece breakpoint.
        grid = lcm(limit.denominator, crossing.denominator)
        checked = max(
            min(Fraction(k * top + (grid - k) * bottom, grid) for top, bottom in zip(*matrix, strict=True))
            for k in range(int(limit * grid) + 1)
        )
        yield _item("game_as_lp", i,
            f"A zero-sum game has row-payoff matrix {matrix}. The row player can choose row 1 with probability p from 0 to {limit}. "
            "Maximize guaranteed payoff v subject to v being at most the expected payoff against each of the two pure columns. What is the maximum v?",
            result, checked, "matrix-game LP vertices",
            f"The two payoff bounds cross at p={crossing}. Check feasible endpoints and the crossing if feasible; the minimum column payoffs there are {values}.",
            "The best guarantee is the top of the lower envelope of the two column payoffs.",
            "Include both endpoints and include the crossing only if its probability satisfies the stated limit.")


def _generating_functions():
    for i, n in enumerate((5, 7, 9), 1):
        # [x^n] x/(1-x-x^2): coefficients satisfy a_n=a_(n-1)+a_(n-2).
        coeff=[0,1]
        for k in range(2,n+1): coeff.append(coeff[-1]+coeff[-2])
        result=coeff[n]
        # Independent count: choose the positions of 2-tiles among all tilings by 1/2 tiles.
        checked=sum(comb(n-1-j,j) for j in range((n-1)//2+1))
        yield _item("generating_functions", i, f"Let G(x)=x/(1-x-x^2), the shifted ordinary generating function whose coefficient of x^n counts tilings of length n-1 by length-1 and length-2 tiles. What is the coefficient of x^{n}?", result, checked, "generating-function recurrence", f"From (1-x-x^2)G=x, coefficients obey a0=0, a1=1, and a_k=a_(k-1)+a_(k-2); this gives a_{n}={result}.", "Multiply G by its denominator and compare coefficients.", "Build the recurrence from the denominator, then advance it through the requested degree.")


def _gibbs_sampling():
    cases = (((1,2),(3,4)), ((2,1),(1,5)), ((1,3),(2,6)))
    for i, w in enumerate(cases, 1):
        # One systematic sweep: update X|Y=0, then Y|new X; start at (0,0).
        px1=Fraction(w[1][0],w[0][0]+w[1][0])
        py1_x1=Fraction(w[1][1],w[1][0]+w[1][1])
        result=px1*py1_x1
        # Enumerate equal-probability tickets for both draws and count destinations.
        first = [0] * w[0][0] + [1] * w[1][0]
        common_size = lcm(*(sum(row) for row in w))
        second = [
            [0] * (row[0] * (common_size // sum(row))) + [1] * (row[1] * (common_size // sum(row)))
            for row in w
        ]
        checked = Fraction(sum((x, y) == (1, 1) for x in first for y in second[x]), len(first) * common_size)
        yield _item("gibbs_sampling", i, f"A binary pair (X,Y) has unnormalized joint weights w00,w01,w10,w11={w[0][0]},{w[0][1]},{w[1][0]},{w[1][1]}. Starting at (0,0), perform one Gibbs sweep updating X|Y=0 then Y|the new X. What is the probability the resulting state is (1,1)?", result, checked, "systematic Gibbs conditional sweep", f"P(X=1|Y=0)={px1}; after that P(Y=1|X=1)={py1_x1}. Their product is {result}.", "Use the conditional distribution for the current value of the other variable at each update.", "Multiply the chance of first drawing X=1 by the chance of then drawing Y=1 conditional on X=1.")


def _gradient_descent():
    cases=((-2,0,1), (3,5,2), (-1,4,1))
    for i,(x0,center,alpha) in enumerate(cases,1):
        # f(x)=(x-center)^2; apply x <- x-alpha*2(x-center) three times.
        x=x0
        for _ in range(3): x-=alpha*2*(x-center)
        result=Fraction(x)
        # Independent error recurrence e_(k+1)=(1-2alpha)e_k.
        checked=Fraction(center)+(1-2*alpha)**3*(x0-center)
        yield _item("gradient_descent", i, f"For f(x)=(x-{center})^2, gradient descent starts at x0={x0} with learning rate alpha={alpha} and performs exactly 3 updates x<-x-alpha*f'(x). What is x3?", result, checked, "three gradient updates", f"Since f'(x)=2(x-{center}), the three updates yield x3={result}.", "Differentiate the stated objective, then apply the same learning rate at each iterate.", "Track the error from the minimizer; each update multiplies that error by 1-2*alpha.")


def _gram_schmidt():
    cases = (
        ((1, 1, 0), (1, 0, 1), (3, 1, -1)),
        ((2, 0, 1), (0, 2, 1), (0, 1, 3)),
        ((1, 2, 0), (2, 0, 1), (4, 1, 2)),
    )
    dot = lambda first, second: sum(x * y for x, y in zip(first, second, strict=True))
    for i, (u1, u2, v3) in enumerate(cases, 1):
        scale = Fraction(dot(u1, u2), dot(u1, u1))
        residual_2 = tuple(value - scale * axis for value, axis in zip(u2, u1, strict=True))
        scale_1 = Fraction(dot(u1, v3), dot(u1, u1))
        scale_2 = dot(residual_2, v3) / dot(residual_2, residual_2)
        residual_3 = tuple(
            value - scale_1 * first - scale_2 * second
            for value, first, second in zip(v3, u1, residual_2, strict=True)
        )
        result = dot(residual_3, residual_3)
        a, b, c = u1
        d, e, f = u2
        cross = (b * f - c * e, c * d - a * f, a * e - b * d)
        checked = Fraction(dot(v3, cross) ** 2, dot(cross, cross))
        yield _item("gram_schmidt_qr", i, f"Apply Gram-Schmidt in R^3 in the given order to u1={u1}, u2={u2}, v3={v3}. What is the squared norm of the third orthogonal residual (before normalization)?", result, checked, "Gram-Schmidt projection residual", f"Orthogonalize u2 against u1, then subtract both orthogonal projections from v3. The squared norm of the third residual is {result}.", "Subtract the projection onto u1 from u2 before using the second direction.", "The third residual must be perpendicular to the plane spanned by the first two vectors.")


def generate(seed=0):
    if seed != 0:
        raise ValueError("quick_band3_c02 is deterministic and supports seed=0 only")
    groups=(_acf_pacf, _multiple_regression, _linear_regression, _game_as_lp,
            _generating_functions, _gibbs_sampling, _gradient_descent, _gram_schmidt)
    return [item for group in groups for item in group()]


if __name__ == "__main__":
    write_items(FAMILY, generate(0))
