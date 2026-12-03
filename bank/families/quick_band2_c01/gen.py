"""Three medium-band computed checks for each T193 AI-engineer gap in chunk 01."""
import math
from fractions import Fraction
from itertools import product
from random import Random

import numpy as np

from bank.common import PARTS, write_items

FAMILY = "quick_band2_c01"
PARTS_MEDIUM = dict(zip(PARTS, (2, 2, 2, 3), strict=True))


def item(skill, n, prompt, answer, independent, method, work, nudge, step):
    if answer != independent:
        raise ValueError(f"independent receipt differs for {skill} {n}: {answer} vs {independent}")
    return {"id": f"g_{FAMILY}_{skill}_{n:02d}", "family": FAMILY,
            "question_text": prompt, "source_kind": "generated", "needs_figure": False,
            "format": "numeric", "answer": str(answer), "answer_value": float(answer),
            "tolerance": 0, "checked_by": method,
            "key_receipt": {"method": f"independent: {method}", "value": str(independent)},
            "solution": f"{work} The result is {answer}.",
            "hint": {"nudge": nudge, "step": step},
            "tests": [{"skill": skill, "w": 1.0}],
            "difficulty_parts": PARTS_MEDIUM.copy(), "difficulty_raw": 9}


# ---------------------------------------------------------------- boosting
def boosting_items():
    primes = [2, 3, 5, 7, 11]
    out = []
    for n, k in enumerate((3, 4, 5), 1):
        rng = Random(f"boost{n}")
        rs = primes[:k]
        eps = [Fraction(1, r * r + 1) for r in rs]
        m = 9 + n
        labels = [rng.choice((-1, 1)) for _ in range(m)]
        preds = [[rng.choice((-1, 1)) for _ in range(m)] for _ in range(k)]
        alphas = [0.5 * math.log((1 - float(e)) / float(e)) for e in eps]
        key = 0
        for j in range(m):
            vote = sum(a * preds[t][j] for t, a in enumerate(alphas))
            assert abs(vote) > 1e-9
            key += (vote > 0) == (labels[j] > 0)
        chk = 0
        for j in range(m):
            num, den = 1, 1
            for t, r in enumerate(rs):
                assert (1 - eps[t]) / eps[t] == r * r
                if preds[t][j] > 0:
                    num *= r
                else:
                    den *= r
            assert num != den
            chk += (num > den) == (labels[j] > 0)
        rows = "; ".join(f"stump {t + 1} (weighted error {eps[t]}): {preds[t]}" for t in range(k))
        out.append(item("boosting", n,
            f"AdaBoost trains {k} decision stumps in sequence. Each stump's coefficient is alpha = 0.5*ln((1-e)/e), where e is its weighted error. "
            f"On {m} evaluation points the true labels are {labels}. Predictions of the stumps, in point order: {rows}. "
            "The ensemble predicts the sign of the alpha-weighted vote. How many of the points does the ensemble classify correctly?",
            key, chk, "AdaBoost alpha-weighted vote, exact ratio comparison",
            f"Each alpha is the log of a whole number, so the vote sign is decided by comparing products of those numbers; the ensemble is right on {key} points.",
            "Convert each weighted error to its alpha and sum alpha times the stump's prediction at every point.",
            "Take the sign of the weighted vote per point and compare with the label, then count agreements."))
    return out


# ---------------------------------------------------------------- KKT
def solve_linear(a, b):
    n = len(a)
    m = [[Fraction(x) for x in row] + [Fraction(y)] for row, y in zip(a, b)]
    for c in range(n):
        p = next(r for r in range(c, n) if m[r][c] != 0)
        m[c], m[p] = m[p], m[c]
        m[c] = [x / m[c][c] for x in m[c]]
        for r in range(n):
            if r != c and m[r][c] != 0:
                f = m[r][c]
                m[r] = [x - f * y for x, y in zip(m[r], m[c])]
    return [m[r][n] for r in range(n)]


def kkt_items():
    out = []
    # 1: inequality constraint c.x <= d, active; optimal objective value.
    rng = Random("kkt1")
    while True:
        a = (rng.randint(2, 9), rng.randint(2, 9))
        c = (rng.randint(1, 3), rng.randint(1, 3))
        d = rng.randint(1, 8)
        excess = c[0] * a[0] + c[1] * a[1] - d
        norm = c[0] ** 2 + c[1] ** 2
        if excess > 0 and (excess * excess) % norm == 0:
            break
    key = Fraction(excess * excess, norm)
    # independent: solve the stationarity+active-constraint linear system, then evaluate f.
    sol = solve_linear([[2, 0, c[0]], [0, 2, c[1]], [c[0], c[1], 0]], [2 * a[0], 2 * a[1], d])
    x, y, lam = sol
    assert lam > 0
    chk = (x - a[0]) ** 2 + (y - a[1]) ** 2
    out.append(item("constrained_optimization_kkt", 1,
        f"Minimise f(x,y) = (x-{a[0]})^2 + (y-{a[1]})^2 subject to {c[0]}x + {c[1]}y <= {d}. What is the minimum value of f?",
        key, chk, "KKT stationarity with active constraint solved as a linear system",
        f"The unconstrained minimiser violates the constraint, so it is active. Stationarity gives a positive multiplier and the projected point yields f = {key}.",
        "Check whether the unconstrained minimiser satisfies the inequality before using the multiplier.",
        "If it is violated, minimise on the boundary line; the multiplier must come out non-negative."))
    # 2: equality in 3 variables; Lagrange multiplier of f + lambda*(c.x - d) scaled form.
    rng = Random("kkt2")
    while True:
        a = [rng.randint(1, 8) for _ in range(3)]
        c = [rng.randint(1, 3) for _ in range(3)]
        d = rng.randint(1, 10)
        excess = sum(ci * ai for ci, ai in zip(c, a)) - d
        norm = sum(ci * ci for ci in c)
        if excess != 0 and (2 * excess) % norm == 0:
            break
    key = Fraction(2 * excess, norm)
    sol = solve_linear([[2, 0, 0, c[0]], [0, 2, 0, c[1]], [0, 0, 2, c[2]], [c[0], c[1], c[2], 0]],
                       [2 * a[0], 2 * a[1], 2 * a[2], d])
    chk = sol[3]
    out.append(item("constrained_optimization_kkt", 2,
        f"Minimise f(x,y,z) = (x-{a[0]})^2 + (y-{a[1]})^2 + (z-{a[2]})^2 subject to {c[0]}x + {c[1]}y + {c[2]}z = {d}. "
        "With the Lagrangian L = f + lambda*({c0}x + {c1}y + {c2}z - {d}), what is lambda at the optimum?".format(c0=c[0], c1=c[1], c2=c[2], d=d),
        key, chk, "bordered KKT linear system solved by elimination",
        f"Stationarity gives each coordinate as a minus lambda times its coefficient over 2; substituting into the constraint fixes lambda = {key}.",
        "Write the three stationarity equations, one per variable, in terms of lambda.",
        "Substitute those coordinates into the equality constraint and solve for lambda."))
    # 3: two inequality constraints x <= u and x + y <= s; optimal objective by active-set vs lattice search.
    rng = Random("kkt3")
    while True:
        a = (rng.randint(4, 9), rng.randint(4, 9))
        u = rng.randint(1, 5)
        s = rng.randint(u + 1, 9)
        best = None
        cands = []
        # active-set enumeration
        for act in ((), ("x",), ("s",), ("x", "s")):
            if act == ():
                p = a
            elif act == ("x",):
                p = (u, a[1])
            elif act == ("s",):
                t = Fraction(a[0] + a[1] - s, 2)
                p = (a[0] - t, a[1] - t)
            else:
                p = (u, s - u)
            if p[0] <= u and p[0] + p[1] <= s:
                cands.append((p[0] - a[0]) ** 2 + (p[1] - a[1]) ** 2)
        # the global minimum over the feasible convex set is the smallest candidate that is KKT-consistent; feasible candidates only
        key = min(cands)
        chk = min((x - a[0]) ** 2 + (y - a[1]) ** 2 for x in range(-15, u + 1) for y in range(-15, 16) if x + y <= s)
        if key == chk and key == int(key) and len(cands) >= 2 and key > 0:
            break
    key = int(key)
    out.append(item("constrained_optimization_kkt", 3,
        f"Minimise f(x,y) = (x-{a[0]})^2 + (y-{a[1]})^2 over all real x, y subject to x <= {u} and x + y <= {s}. What is the minimum value of f?",
        key, chk, "active-set enumeration versus lattice search over feasible points",
        f"Trying each active set and keeping the feasible point with the smallest f gives {key}.",
        "Try each combination of constraints being active and discard points that violate the other one.",
        "Among the feasible candidates, the optimum is the one with the smallest objective."))
    return out


# ---------------------------------------------------------------- convex functions
def convex_items():
    out = []
    # 1: cubic: count integers where f'' > 0 on a window. f'' via polynomial derivative vs second difference.
    rng = Random("cvx1")
    c3, c2, c1, c0 = rng.choice((1, 2, 3)), rng.randint(-9, 9), rng.randint(-5, 5), rng.randint(-5, 5)
    lo, hi = -12, 12
    key = sum(1 for x in range(lo, hi + 1) if 6 * c3 * x + 2 * c2 > 0)
    f = lambda x: c3 * x ** 3 + c2 * x ** 2 + c1 * x + c0
    chk = sum(1 for x in range(lo, hi + 1) if f(x + 1) - 2 * f(x) + f(x - 1) > 0)
    out.append(item("convex_functions", 1,
        f"Let f(x) = {c3}x^3 + ({c2})x^2 + ({c1})x + ({c0}). For how many integers x with {lo} <= x <= {hi} is f locally strictly convex at x, meaning f''(x) > 0?",
        key, chk, "second derivative sign versus second finite difference",
        f"f''(x) = {6 * c3}x + {2 * c2}; it is positive on {key} of the integers in the window.",
        "A twice-differentiable function is convex where its second derivative is non-negative.",
        "Differentiate twice, then count the integers where the result is positive."))
    # 2: Jensen gap for f(x)=x^4 with integer mean.
    rng = Random("cvx2")
    while True:
        pts = [rng.randint(-6, 9) for _ in range(6)]
        s = sum(pts)
        if s % 6 == 0 and (sum(p ** 4 for p in pts) % 6 == 0):
            break
    mean = s // 6
    key = sum(p ** 4 for p in pts) // 6 - mean ** 4
    chk = int(sum(Fraction(p) ** 4 for p in pts) / 6 - Fraction(sum(pts), 6) ** 4)
    out.append(item("convex_functions", 2,
        f"Take f(x) = x^4 and the six equally weighted points {pts}. Jensen's inequality says the mean of f over the points is at least f at their mean. "
        "What is the gap: mean of f(x_i) minus f(mean of x_i)?",
        key, chk, "Jensen gap with direct arithmetic versus exact fractions",
        f"The mean of the points is {mean}; subtracting {mean}^4 from the average of the fourth powers gives {key}, which is non-negative as convexity requires.",
        "Compute the average of the fourth powers and the fourth power of the average separately.",
        "The mean is a whole number here, so subtract its fourth power from the average of the fourth powers."))
    # 3: quadratic form convexity: count integers b in [-N,N] for which a x^2 + b xy + c y^2 is convex.
    rng = Random("cvx3")
    while True:
        a, c = rng.randint(2, 9), rng.randint(2, 9)
        if math.isqrt(4 * a * c) ** 2 != 4 * a * c:
            break
    N = 15
    key = sum(1 for b in range(-N, N + 1) if 4 * a * c - b * b > 0)  # PD <=> det of Hessian/2 > 0 (a>0); no boundary ties by construction
    chk = 0
    for b in range(-N, N + 1):
        H = np.array([[2 * a, b], [b, 2 * c]], dtype=float)
        ev = np.linalg.eigvalsh(H)
        assert abs(ev[0]) > 1e-9
        chk += int(ev[0] > 0)
    out.append(item("convex_functions", 3,
        f"For integer b from -{N} to {N}, f(x,y) = {a}x^2 + b*x*y + {c}y^2 has a constant Hessian. For how many values of b is f strictly convex on the whole plane?",
        key, chk, "Hessian minors versus eigenvalue signs",
        f"The Hessian is [[{2 * a}, b],[b, {2 * c}]]; it is positive definite exactly when {4 * a * c} - b^2 > 0, which holds for {key} values of b.",
        "Strict convexity of a quadratic needs a positive definite Hessian.",
        "Use the leading minor and the determinant of the 2 by 2 Hessian to bound b."))
    return out


# ---------------------------------------------------------------- logistic regression classification
def sigmoid(z):
    return 1 / (1 + math.exp(-z))


def logistic_items():
    out = []
    for n, (t_odds, thr_txt) in enumerate(((1, "0.5"), (4, "0.8"), (9, "0.9")), 1):
        rng = Random(f"logit{n}")
        w1, w2, b = rng.randint(1, 3), rng.randint(-3, -1), rng.randint(-4, 2)
        pts, labels = [], []
        while len(pts) < 12:
            p = (rng.randint(-3, 5), rng.randint(-3, 5))
            if w1 * p[0] + w2 * p[1] + b != 0:
                pts.append(p)
                labels.append(rng.randint(0, 1))
        zs = [w1 * x + w2 * y + b for x, y in pts]
        # decision z > ln(odds): integer z, so z > ln(odds) <=> z >= ceil of that; compare via exact integer power
        # predict positive iff e^z > odds, i.e. for z >= 0 integer: e^z > odds <=> z > ln(odds)
        key = 0
        for z, lab in zip(zs, labels):
            pred = z > 0 if t_odds == 1 else z >= math.ceil(math.log(t_odds))
            key += int(pred != bool(lab))
        thr = float(thr_txt)
        chk = 0
        for z, lab in zip(zs, labels):
            p = sigmoid(z)
            assert abs(p - thr) > 1e-6
            chk += int((p > thr) != bool(lab))
        out.append(item("da_logistic_classification", n,
            f"A logistic regression model has z = {w1}*x1 + ({w2})*x2 + ({b}) and predicts probability sigmoid(z). It labels a point positive when the probability is above {thr_txt}. "
            f"Points (x1, x2) with true label: {list(zip(pts, labels))}. How many points does it misclassify?",
            key, chk, "log-odds threshold on integer z versus sigmoid probabilities",
            f"Probability above {thr_txt} means z above ln({t_odds}) when the odds are {t_odds}; counting disagreements with the labels gives {key}.",
            "Convert the probability threshold into a threshold on z before checking each point.",
            "Compute z for every point, apply the threshold, and compare with the label."))
    return out


# ---------------------------------------------------------------- regression
def orth_residual(cols, m, rng):
    """Small non-zero integer vector orthogonal to every column."""
    options = []
    for e in product(range(-3, 4), repeat=m):
        if any(e) and all(sum(c[i] * e[i] for i in range(m)) == 0 for c in cols):
            options.append(e)
    return rng.choice(options)


def regression_items():
    out = []
    # 1: simple regression prediction
    rng = Random("reg1")
    xs = [1, 2, 3, 4, 5, 6]
    e = orth_residual([[1] * 6, xs], 6, rng)
    a0, a1 = rng.randint(-5, 9), rng.randint(2, 7)
    ys = [a0 + a1 * x + ei for x, ei in zip(xs, e)]
    x0 = 10
    sxx = sum((x - Fraction(sum(xs), 6)) ** 2 for x in xs)
    sxy = sum((x - Fraction(sum(xs), 6)) * (y - Fraction(sum(ys), 6)) for x, y in zip(xs, ys))
    slope = sxy / sxx
    key = Fraction(sum(ys), 6) + slope * (x0 - Fraction(sum(xs), 6))
    A = np.column_stack([np.ones(6), xs])
    beta = np.linalg.lstsq(A, np.array(ys, dtype=float), rcond=None)[0]
    chk = round(beta[0] + beta[1] * x0)
    assert abs(beta[0] + beta[1] * x0 - chk) < 1e-6
    out.append(item("da_simple_multiple_regression", 1,
        f"Fit y = b0 + b1*x by ordinary least squares to the data x = {xs}, y = {ys}. What does the fitted line predict at x = {x0}?",
        int(key), chk, "centred sums versus numpy least squares",
        f"The slope is Sxy/Sxx = {slope} and the line passes through the means, giving {key} at x = {x0}.",
        "Least squares lines pass through the point of means.",
        "Compute the slope from centred cross-products, then evaluate the line at the new x."))
    # 2: multiple regression coefficient on x2
    rng = Random("reg2")
    x1 = [1, 2, 3, 4, 5, 6, 7]
    x2 = [2, 1, 4, 3, 6, 5, 9]
    e = orth_residual([[1] * 7, x1, x2], 7, rng)
    b0, b1, b2 = rng.randint(-4, 6), rng.randint(1, 4), rng.randint(2, 6)
    ys = [b0 + b1 * p + b2 * q + ei for p, q, ei in zip(x1, x2, e)]
    X = [[1, p, q] for p, q in zip(x1, x2)]
    XtX = [[sum(r[i] * r[j] for r in X) for j in range(3)] for i in range(3)]
    Xty = [sum(r[i] * y for r, y in zip(X, ys)) for i in range(3)]
    key = solve_linear(XtX, Xty)[2]
    beta = np.linalg.lstsq(np.array(X, dtype=float), np.array(ys, dtype=float), rcond=None)[0]
    chk = round(beta[2])
    assert abs(beta[2] - chk) < 1e-6
    out.append(item("da_simple_multiple_regression", 2,
        f"A model y = b0 + b1*x1 + b2*x2 is fitted by least squares to seven rows with x1 = {x1}, x2 = {x2}, y = {ys}. What is b2?",
        int(key), chk, "normal equations by elimination versus numpy least squares",
        f"Solving the 3 by 3 normal equations X^T X b = X^T y gives b2 = {key}.",
        "Build the normal equations from the column sums and cross-products of an intercept column, x1 and x2.",
        "Solve the three linear equations and read off the coefficient of x2."))
    # 3: residual sum of squares of the simple fit
    rng = Random("reg3")
    xs = [2, 3, 5, 6, 8, 9, 11]
    e = orth_residual([[1] * 7, xs], 7, rng)
    a0, a1 = rng.randint(1, 9), rng.randint(2, 5)
    ys = [a0 + a1 * x + ei for x, ei in zip(xs, e)]
    mx, my = Fraction(sum(xs), 7), Fraction(sum(ys), 7)
    slope = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sum((x - mx) ** 2 for x in xs)
    inter = my - slope * mx
    key = sum((y - inter - slope * x) ** 2 for x, y in zip(xs, ys))
    A = np.column_stack([np.ones(7), xs])
    beta = np.linalg.lstsq(A, np.array(ys, dtype=float), rcond=None)[0]
    chk = round(float(np.sum((np.array(ys) - A @ beta) ** 2)))
    assert abs(float(key) - chk) < 1e-6
    out.append(item("da_simple_multiple_regression", 3,
        f"Least squares is used to fit y = b0 + b1*x on x = {xs}, y = {ys}. What is the residual sum of squares of the fitted line?",
        int(key), chk, "residuals from centred slope versus numpy residual norm",
        f"The fitted line is y = {inter} + {slope}x; squaring and adding the seven residuals gives {key}.",
        "Fit the line first, then work with the vertical gaps between data and line.",
        "Square each residual and add them."))
    return out


# ---------------------------------------------------------------- naive Bayes
def naive_bayes_items():
    out = []
    vocab = ["offer", "free", "meeting", "report", "win", "agenda"]
    for n in (1, 2, 3):
        rng = Random(f"nb{n}")
        counts = {c: [rng.randint(1, 9) for _ in vocab] for c in ("spam", "ham")}
        prior = {"spam": rng.randint(3, 7), "ham": rng.randint(3, 7)}
        docs = [[rng.choice(vocab) for _ in range(rng.randint(2, 4))] for _ in range(6)]
        V = len(vocab)

        def exact(doc):
            sc = {}
            for c in counts:
                tot = sum(counts[c])
                v = Fraction(prior[c], sum(prior.values()))
                for w in doc:
                    v *= Fraction(counts[c][vocab.index(w)] + 1, tot + V)
                sc[c] = v
            return sc

        key = 0
        for d in docs:
            sc = exact(d)
            assert sc["spam"] != sc["ham"]
            key += sc["spam"] > sc["ham"]

        chk = 0
        for d in docs:
            lp = {}
            for c in counts:
                tot = sum(counts[c])
                lp[c] = math.log(prior[c] / sum(prior.values())) + sum(
                    math.log((counts[c][vocab.index(w)] + 1) / (tot + V)) for w in d)
            assert abs(lp["spam"] - lp["ham"]) > 1e-9
            chk += int(lp["spam"] > lp["ham"])
        table = "; ".join(f"{c}: {dict(zip(vocab, counts[c]))}" for c in counts)
        out.append(item("naive_bayes_ai", n,
            f"A multinomial naive Bayes spam filter was trained with word counts per class ({table}). Class document counts are {prior}. "
            f"It uses Laplace smoothing with add-one over a {V}-word vocabulary. Classify these documents (words listed): {docs}. How many are classified as spam?",
            int(key), chk, "exact fraction posterior versus log-probability sums",
            f"Each class score is its prior times the smoothed word probabilities; the number of documents where spam wins is {int(key)}.",
            "For each class, smooth every word count by adding one and divide by the class total plus the vocabulary size.",
            "Multiply prior and word probabilities (or add logs) for each class and compare the two scores."))
    return out


# ---------------------------------------------------------------- NER
def spans_state(tags):
    out, i = set(), 0
    while i < len(tags):
        if tags[i].startswith("B-"):
            t, j = tags[i][2:], i + 1
            while j < len(tags) and tags[j] == f"I-{t}":
                j += 1
            out.add((i, j, t))
            i = j
        else:
            i += 1
    return out


def spans_regex(tags):
    import re
    s = " ".join(tags) + " "
    out = set()
    for m in re.finditer(r"B-(\w+)((?: I-\1)*) ", s):
        start = s[:m.start()].count(" ")
        n_tok = 1 + m.group(2).count("I-")
        out.add((start, start + n_tok, m.group(1)))
    return out


def ner_items():
    out = []
    types = ["PER", "ORG", "LOC"]

    def seq(rng, n):
        tags, i = [], 0
        while i < n:
            if rng.random() < 0.45:
                t, L = rng.choice(types), rng.randint(1, 3)
                L = min(L, n - i)
                tags += [f"B-{t}"] + [f"I-{t}"] * (L - 1)
                i += L
            else:
                tags.append("O")
                i += 1
        return tags

    def noisy(rng, tags):
        pred = list(tags)
        for _ in range(3):
            j = rng.randrange(len(pred))
            pred[j] = "O" if pred[j] != "O" else f"B-{rng.choice(types)}"
        # repair stray I- tags so every I- continues the same type
        for j, tag in enumerate(pred):
            if tag.startswith("I-") and (j == 0 or pred[j - 1][2:] != tag[2:] or pred[j - 1] == "O"):
                pred[j] = "B-" + tag[2:]
        return pred

    for n, mode in ((1, "wrong"), (2, "missed"), (3, "tp")):
        rng = Random(f"ner{n}")
        gold = seq(rng, 18)
        pred = noisy(rng, gold)
        g1, p1 = spans_state(gold), spans_state(pred)
        g2, p2 = spans_regex(gold), spans_regex(pred)
        assert g1 == g2 and p1 == p2
        if mode == "wrong":
            key, chk = len(p1) - len(p1 & g1), len(p2) - len(p2 & g2)
            ask = "How many predicted entities are not exact matches (same span and type) of a gold entity?"
            nud = "An entity counts as correct only if its first token, last token and type all match a gold entity."
            stp = "Extract the entity spans from each tag sequence, intersect them, and subtract from the predicted total."
        elif mode == "missed":
            def overlap(g, ps):
                return any(g[0] < p[1] and p[0] < g[1] for p in ps)
            key = sum(not overlap(g, p1) for g in g1)
            chk = sum(all(not (g[0] < p[1] and p[0] < g[1]) for p in p2) for g in g2)
            ask = "How many gold entities have no predicted entity overlapping any of their tokens, regardless of type?"
            nud = "Overlap means the token ranges share at least one position."
            stp = "For each gold span, look for any predicted span sharing a token; count those with none."
        else:
            key, chk = len(p1 & g1), len(p2 & g2)
            ask = "How many gold entities are recovered exactly, with the same boundaries and type?"
            nud = "Spans are decided by B- and following I- tags of the same type."
            stp = "Extract the span set from each sequence and count the intersection."
        out.append(item("nlp_named_entity_recognition", n,
            f"BIO tagging for an 18-token sentence. Gold tags: {gold}. Predicted tags: {pred}. {ask}",
            key, chk, "tag-state-machine spans versus regular-expression spans",
            f"Gold has {len(g1)} entities and the prediction {len(p1)}; the requested count is {key}.",
            nud, stp))
    return out


# ---------------------------------------------------------------- ad click prediction
def ad_items():
    out = []
    # 1: GSP revenue per 1000 impressions of a top slot
    rng = Random("ad1")
    while True:
        k = 4
        ctr = [Fraction(rng.randint(2, 9), 100) for _ in range(k)]
        bid = [rng.randint(2, 12) for _ in range(k)]
        score = [c * b for c, b in zip(ctr, bid)]
        if len(set(score)) < k:
            continue
        order = sorted(range(k), key=lambda i: -score[i])
        w, r = order[0], order[1]
        price = score[r] / ctr[w]
        if (price * 100).denominator == 1:
            break
    key = int(1000 * ctr[w] * price)
    # independent: search the cent grid for the smallest bid that keeps the winner level with the runner-up.
    grid = next(Fraction(b, 100) for b in range(1, 10000) if ctr[w] * Fraction(b, 100) >= score[r])
    chk = int(1000 * ctr[w] * grid)
    out.append(item("x_ad_click_prediction", 1,
        f"Four ads compete for the single top slot. Predicted CTRs are {[float(c) for c in ctr]} and per-click bids are {bid}. Ads are ranked by CTR times bid. "
        "The winner pays, per click, the smallest bid that would still keep it ahead of the runner-up. Expected revenue is 1000 impressions times the winner's CTR times that price. What is it?",
        key, chk, "price per click then multiply by CTR versus runner-up score identity",
        f"The runner-up's score is {float(score[order[1]])}; dividing by the winner's CTR gives the price, and multiplying back by CTR and 1000 impressions gives {key}.",
        "Rank by CTR times bid, then find the bid the winner needs just to tie the second-ranked score.",
        "Price is runner-up score divided by the winner's CTR; revenue is 1000 times CTR times price."))
    # 2: undo negative downsampling
    rng = Random("ad2")
    while True:
        w = rng.choice((5, 10, 20))
        p_true = Fraction(rng.randint(1, 20), 1000)
        o_s = w * p_true / (1 - p_true)  # keeping 1/w of non-clicks multiplies the odds by w
        p_s = o_s / (1 + o_s)
        if p_s.denominator <= 2000:
            break
    # report model score p_s; correct odds = odds_s / w
    odds_s = p_s / (1 - p_s)
    key = Fraction(odds_s / w / (1 + odds_s / w) * 1000)
    chk = Fraction(p_true * 1000)
    assert key == chk and key.denominator == 1
    out.append(item("x_ad_click_prediction", 2,
        f"A click model is trained on data in which every click is kept but only 1 in {w} non-clicks is kept. On that sample it outputs a click probability of {p_s}. "
        "What is the true click probability on unsampled traffic, expressed as clicks per 1000 impressions?",
        int(key), int(chk), "odds correction for negative downsampling versus inverse construction",
        f"Downsampling non-clicks multiplies the odds by {w}; dividing the sample odds by {w} and converting back gives {key} per 1000.",
        "Work in odds, not probabilities: downsampling the negatives rescales the odds by a constant.",
        "Divide the sampled odds by the downsampling factor, then convert to a probability."))
    # 3: calibration bins: expected clicks versus observed
    rng = Random("ad3")
    while True:
        bins = [(rng.randint(2, 30) * 100, Fraction(rng.randint(1, 12), 100), rng.randint(1, 40)) for _ in range(5)]
        exp = [n * p for n, p, _ in bins]
        if all(e.denominator == 1 for e in exp) and all(abs(e - o) > 0 for e, (_, _, o) in zip(exp, bins)):
            break
    key = int(sum(abs(e - o) for e, (_, _, o) in zip(exp, bins)))
    chk = sum(abs(n * p.numerator // p.denominator - o) for n, p, o in bins)
    out.append(item("x_ad_click_prediction", 3,
        "A CTR model's predictions were grouped into five bins. For each bin the table lists (impressions, mean predicted CTR, observed clicks): "
        f"{[(n, float(p), o) for n, p, o in bins]}. What is the sum over bins of the absolute difference between expected and observed clicks?",
        key, chk, "expected clicks per bin with exact fractions versus integer arithmetic",
        f"Expected clicks per bin are {[int(e) for e in exp]}; the absolute gaps to the observed clicks add to {key}.",
        "Expected clicks in a bin are impressions times predicted CTR.",
        "Take the absolute gap in each bin before adding."))
    return out


def generate(seed=0):
    if seed != 0:
        raise ValueError("quick_band2_c01 is deterministic and accepts seed=0 only")
    return (boosting_items() + kkt_items() + convex_items() + logistic_items()
            + regression_items() + naive_bayes_items() + ner_items() + ad_items())


if __name__ == "__main__":
    print(write_items(FAMILY, generate(seed=0)))
