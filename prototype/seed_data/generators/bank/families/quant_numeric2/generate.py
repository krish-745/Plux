"""Quantitative numeric & MCQ question family (quant_numeric2, cs graph).

Every stem is code-written in our own wording and every key is computed in code
and cross-checked by an independent second method (rational elimination, NumPy,
exhaustive enumeration, dynamic programming, or algebraic identity).
"""
import math
import random
from fractions import Fraction as F
from itertools import product

import numpy as np

from bank.common import write_items

FAMILY = "quant_numeric2"

SKILLS = (
    "x_matrix_multiplication",
    "x_vectors_and_matrices",
    "matrix_rank",
    "gram_schmidt_qr",
    "x_random_variables",
    "sum_product_rules",
    "probability_inequalities",
    "generating_functions",
    "linear_homogeneous_recurrences",
    "pigeonhole_principle",
    "convex_functions",
    "critical_points_hessian_test",
    "lagrange_multipliers",
    "gradient_descent",
    "linear_regression_intro",
    "bias_variance_decomposition",
    "chi_square_tests",
    "beta_binomial_model",
    "posterior_predictive",
    "hidden_markov_models",
    "x_updating_quotes_on_order_flow",
)

PYTH_TRIPLES = ((3, 4, 5), (4, 3, 5), (5, 12, 13), (12, 5, 13), (6, 8, 10), (8, 6, 10))
NORM_TRIPLES_3D = (
    (1, 2, 2, 3),
    (2, 1, 2, 3),
    (2, 2, 1, 3),
    (2, 3, 6, 7),
    (3, 2, 6, 7),
    (6, 2, 3, 7),
    (1, 4, 8, 9),
    (4, 1, 8, 9),
    (2, 6, 9, 11),
)


# ---------- shared math & formatting helpers ----------

def fmt_val(v: float, dp: int) -> str:
    if dp == 0:
        return str(int(round(v)))
    s = f"{float(v):.{dp}f}"
    if float(s) == 0.0:
        return f"{0.0:.{dp}f}"
    return s


def is_clean_decimal(frac: F, max_dp: int = 3) -> bool:
    den = frac.denominator
    for p in (2, 5):
        while den % p == 0:
            den //= p
    if den != 1:
        return False
    return abs(frac * (10 ** max_dp) - round(float(frac * (10 ** max_dp)))) == 0


def mat_latex(mat) -> str:
    rows = [" & ".join(str(x) for x in row) for row in mat]
    return r"\begin{pmatrix}" + r" \\ ".join(rows) + r"\end{pmatrix}"


def vec_latex(vec) -> str:
    return "(" + ", ".join(str(x) for x in vec) + ")"


def gauss_solve(a, b):
    """Gauss-Jordan elimination over the rationals."""
    n = len(a)
    m = [[F(x) for x in row] + [F(b[i])] for i, row in enumerate(a)]
    for c in range(n):
        p = next(r for r in range(c, n) if m[r][c] != 0)
        m[c], m[p] = m[p], m[c]
        for r in range(n):
            if r != c and m[r][c] != 0:
                fac = m[r][c] / m[c][c]
                m[r] = [x - fac * y for x, y in zip(m[r], m[c])]
    return [m[i][n] / m[i][i] for i in range(n)]


def rref_rank(mat) -> int:
    """Exact rational rank via row reduction."""
    m = [[F(x) for x in row] for row in mat]
    rows, cols = len(m), len(m[0])
    r = 0
    for c in range(cols):
        piv = next((i for i in range(r, rows) if m[i][c] != 0), None)
        if piv is None:
            continue
        m[r], m[piv] = m[piv], m[r]
        pv = m[r][c]
        m[r] = [v / pv for v in m[r]]
        for i in range(rows):
            if i != r and m[i][c] != 0:
                fac = m[i][c]
                m[i] = [m[i][j] - fac * m[r][j] for j in range(cols)]
        r += 1
    return r


def poly_mul(p, q):
    out = [0] * (len(p) + len(q) - 1)
    for i, a in enumerate(p):
        for j, b in enumerate(q):
            out[i + j] += a * b
    return out


def poly_pow(p, k):
    res = [1]
    for _ in range(k):
        res = poly_mul(res, p)
    return res


def poly_format_linear(a, b, c) -> str:
    """Format a x^2 + 2b xy + c y^2 cleanly."""
    terms = []
    for coef, sym in ((a, "x^2"), (2 * b, "xy"), (c, "y^2")):
        if coef == 0:
            continue
        if not terms:
            if coef == 1:
                terms.append(sym)
            elif coef == -1:
                terms.append(f"-{sym}")
            else:
                terms.append(f"{coef}{sym}")
        else:
            sign = "+" if coef > 0 else "-"
            ac = abs(coef)
            terms.append(f" {sign} {'' if ac == 1 else ac}{sym}")
    return "".join(terms) if terms else "0"


def difficulty_parts(level: int, variant: int, two_skills: bool) -> dict:
    return {
        "concepts": min(4, 1 + level + (1 if two_skills else 0)),
        "length": min(4, 1 + level + (1 if level > 0 and variant == 2 else 0) + (1 if level == 0 and variant == 1 else 0)),
        "insight": min(4, 1 + level + (1 if variant == 1 else 0) + (1 if level == 2 and variant == 2 else 0)),
        "calculation": min(4, 1 + level + (1 if (level == 0 and variant == 2) or (level == 1 and variant != 0) or (level == 2 and variant == 2) else 0)),
    }


def make_spec(
    stem: str,
    val,
    check,
    solution: str,
    dp: int,
    checked_by: str,
    distractors=None,
    is_mcq: bool = False,
    secondary_skill: str = None,
    weights=(0.6, 0.4),
    unit_hint: str = "",
    tol_override: float = None,
    text_options=None,
):
    """Build and verify a candidate item payload before assigning ID and shuffling."""
    if text_options is not None:
        # Categorical MCQ (e.g. critical point classification)
        if str(val) != str(check):
            return None
        return {
            "is_mcq": True,
            "stem": stem,
            "val": val,
            "dp": 0,
            "solution": solution,
            "checked_by": checked_by,
            "text_options": text_options,
            "secondary_skill": secondary_skill,
            "weights": weights,
            "tol_override": tol_override,
        }

    v = float(val)
    c = float(check)
    if not math.isfinite(v) or not math.isfinite(c):
        return None
    if not math.isclose(v, c, rel_tol=1e-7, abs_tol=1e-7):
        return None

    tol = tol_override if tol_override is not None else (0.0 if dp == 0 else 0.5 * (10.0 ** (-dp)))
    if not is_mcq:
        if dp == 0:
            if abs(v - round(v)) > 1e-9:
                return None
            unit_clause = f" Give your answer as an exact integer{(' (' + unit_hint + ')') if unit_hint else ''}."
        else:
            unit_noun = "decimal place" if dp == 1 else "decimal places"
            unit_clause = f" Give your answer{(' in ' + unit_hint) if unit_hint else ''} rounded to {dp} {unit_noun}."
        if "Enter 1" not in stem:
            stem = stem + unit_clause
    return {
        "is_mcq": is_mcq,
        "stem": stem,
        "val": v,
        "dp": dp,
        "tol": tol,
        "solution": solution,
        "checked_by": checked_by,
        "distractors": distractors or [],
        "secondary_skill": secondary_skill,
        "weights": weights,
    }


# ---------- 1. x_matrix_multiplication ----------

def build_matrix_mult(level: int, variant: int, rng: random.Random):
    if level == 0:
        if variant == 0:
            A = [[rng.randint(-3, 4) for _ in range(3)] for _ in range(2)]
            B = [[rng.randint(-3, 4) for _ in range(2)] for _ in range(3)]
            r, c = rng.randint(0, 1), rng.randint(0, 1)
            val = sum(A[r][k] * B[k][c] for k in range(3))
            chk = int((np.array(A) @ np.array(B))[r, c])
            stem = f"Let $A = {mat_latex(A)}$ and $B = {mat_latex(B)}$. Compute the $({r+1}, {c+1})$ entry of the product $AB$."
            sol = (
                f"Multiply row {r+1} of $A$ with column {c+1} of $B$.\n"
                f"Summing the elementwise products gives $({A[r][0]})({B[0][c]}) + ({A[r][1]})({B[1][c]}) + ({A[r][2]})({B[2][c]}) = {val}$."
            )
            return make_spec(stem, val, chk, sol, 0, "python+numpy")
        if variant == 1:
            A = [[rng.randint(-3, 4) for _ in range(2)] for _ in range(2)]
            B = [[rng.randint(-3, 4) for _ in range(2)] for _ in range(2)]
            r, c = rng.randint(0, 1), rng.randint(0, 1)
            ba = [[sum(B[i][k] * A[k][j] for k in range(2)) for j in range(2)] for i in range(2)]
            ab = [[sum(A[i][k] * B[k][j] for k in range(2)) for j in range(2)] for i in range(2)]
            val = ba[r][c]
            chk = int((np.array(B) @ np.array(A))[r, c])
            had = B[r][c] * A[r][c]
            bt_a = sum(B[k][r] * A[k][c] for k in range(2))
            b_at = sum(B[r][k] * A[c][k] for k in range(2))
            stem = f"Given $A = {mat_latex(A)}$ and $B = {mat_latex(B)}$, what is the $({r+1}, {c+1})$ entry of $BA$?"
            sol = (
                f"Take the dot product of row {r+1} of $B$ and column {c+1} of $A$.\n"
                f"This yields $({B[r][0]})({A[0][c]}) + ({B[r][1]})({A[1][c]}) = {val}$."
            )
            dists = [
                (ab[r][c], "Computes the (i,j) entry of AB instead of BA."),
                (had, "Uses entrywise Hadamard multiplication instead of matrix multiplication."),
                (bt_a, "Transposes B before multiplying, computing B^T A."),
                (b_at, "Transposes A before multiplying, computing B A^T."),
            ]
            return make_spec(stem, val, chk, sol, 0, "python+numpy", distractors=dists, is_mcq=True)
        A = [[rng.randint(-4, 5) for _ in range(2)] for _ in range(2)]
        B = [[rng.randint(-4, 5) for _ in range(2)] for _ in range(2)]
        val = sum(A[i][k] * B[k][i] for i in range(2) for k in range(2))
        chk = int(np.trace(np.array(A) @ np.array(B)))
        stem = f"Find the trace $\\operatorname{{tr}}(AB)$ for $A = {mat_latex(A)}$ and $B = {mat_latex(B)}$."
        sol = (
            f"Compute the diagonal entries $(AB)_{{1,1}} = {A[0][0]*B[0][0] + A[0][1]*B[1][0]}$ and $(AB)_{{2,2}} = {A[1][0]*B[0][1] + A[1][1]*B[1][1]}$.\n"
            f"Their sum is $\\operatorname{{tr}}(AB) = {val}$."
        )
        return make_spec(stem, val, chk, sol, 0, "python+numpy")

    if level == 1:
        if variant == 0:
            u = [rng.randint(-3, 4) for _ in range(2)]
            v = [rng.randint(-3, 4) for _ in range(2)]
            A = [[rng.randint(-3, 4) for _ in range(2)] for _ in range(2)]
            Av = [A[i][0] * v[0] + A[i][1] * v[1] for i in range(2)]
            val = u[0] * Av[0] + u[1] * Av[1]
            chk = int(np.array(u) @ np.array(A) @ np.array(v))
            vAu = int(np.array(v) @ np.array(A) @ np.array(u))
            diag_only = u[0] * A[0][0] * v[0] + u[1] * A[1][1] * v[1]
            uv_dot = u[0] * v[0] + u[1] * v[1]
            uA_plus_v = (u[0]*A[0][0] + u[1]*A[1][0] + v[0]) + (u[0]*A[0][1] + u[1]*A[1][1] + v[1])
            stem = f"For vectors $u = {vec_latex(u)}^T$, $v = {vec_latex(v)}^T$ and matrix $A = {mat_latex(A)}$, evaluate the bilinear form $u^T A v$."
            sol = (
                f"First compute $Av = ({Av[0]}, {Av[1]})^T$.\n"
                f"Then take the dot product $u^T (Av) = ({u[0]})({Av[0]}) + ({u[1]})({Av[1]}) = {val}$."
            )
            dists = [
                (vAu, "Evaluates v^T A u instead of u^T A v."),
                (diag_only, "Ignores the off-diagonal entries of A."),
                (uv_dot, "Computes the plain dot product u^T v without multiplying by A."),
                (uA_plus_v, "Sums the entries of u^T A + v^T instead of taking a dot product."),
            ]
            return make_spec(stem, val, chk, sol, 0, "python+numpy", distractors=dists, is_mcq=True, secondary_skill="x_vectors_and_matrices")
        if variant == 1:
            A = [[rng.randint(-2, 3) for _ in range(2)] for _ in range(2)]
            r, c = rng.randint(0, 1), rng.randint(0, 1)
            npA = np.array(A)
            A2 = [[sum(A[i][k] * A[k][j] for k in range(2)) for j in range(2)] for i in range(2)]
            A3 = [[sum(A2[i][k] * A[k][j] for k in range(2)) for j in range(2)] for i in range(2)]
            val = A3[r][c]
            chk = int(np.linalg.matrix_power(npA, 3)[r, c])
            stem = f"Let $A = {mat_latex(A)}$. Compute the $( {r+1}, {c+1} )$ entry of $A^3$."
            sol = (
                f"First multiply $A$ by itself to get $A^2 = {mat_latex(A2)}$.\n"
                f"Multiplying row {r+1} of $A^2$ by column {c+1} of $A$ gives $(A^3)_{{{r+1},{c+1}}} = {val}$."
            )
            return make_spec(stem, val, chk, sol, 0, "python+numpy")
        A = [[rng.randint(-2, 3) for _ in range(2)] for _ in range(2)]
        B = [[rng.randint(-2, 3) for _ in range(2)] for _ in range(2)]
        C = [[rng.randint(-2, 3) for _ in range(2)] for _ in range(2)]
        npA, npB, npC = np.array(A), np.array(B), np.array(C)
        P = npA @ npB @ npC
        val = int(np.sum(P))
        ones = np.ones(2, dtype=int)
        chk = int(ones @ npA @ npB @ npC @ ones)
        stem = f"For $A = {mat_latex(A)}$, $B = {mat_latex(B)}$, and $C = {mat_latex(C)}$, find the sum of all four entries of $ABC$."
        sol = (
            f"Note that the sum of all entries of $ABC$ equals $\\mathbf{{1}}^T (ABC) \\mathbf{{1}}$.\n"
            f"Computing $AB$ and multiplying by $C$ yields entries summing to {val}."
        )
        dists = [
            (int(np.sum(npA @ npC)), "Omits the middle matrix B and sums AC."),
            (int(np.sum(npC @ npB @ npA)), "Reverses the multiplication order to CBA."),
            (int(np.sum(npA * npB * npC)), "Uses entrywise multiplication instead of matrix products."),
            (int(np.sum(npA @ npB) + np.sum(npC)), "Adds sum(AB) and sum(C) instead of multiplying."),
        ]
        return make_spec(stem, val, chk, sol, 0, "python+numpy", distractors=dists, is_mcq=True)

    # Hard
    if variant == 0:
        a = rng.choice([-2, 2, 3])
        b = rng.choice([-3, -2, -1, 1, 2, 3])
        k = rng.choice([4, 5])
        A = [[a, b], [0, a]]
        val = k * (a ** (k - 1)) * b
        chk = int(np.linalg.matrix_power(np.array(A), k)[0, 1])
        stem = f"Let $A = {mat_latex(A)}$. Find the $(1, 2)$ entry of $A^{k}$."
        sol = (
            f"Write $A = {a}I + N$ where $N = \\begin{{pmatrix}}0 & {b} \\\\ 0 & 0\\end{{pmatrix}}$ satisfies $N^2 = 0$.\n"
            f"By the binomial theorem, $A^{k} = {a}^{k} I + {k}\\cdot {a}^{{{k-1}}} N$, so the $(1,2)$ entry is {val}."
        )
        return make_spec(stem, val, chk, sol, 0, "binomial+numpy")
    if variant == 1:
        u = [rng.randint(-2, 3) for _ in range(3)]
        v = [rng.randint(-2, 3) for _ in range(3)]
        dot = sum(a * b for a, b in zip(u, v))
        if dot in (0, 1, -1):
            return None
        r, c = rng.randint(0, 2), rng.randint(0, 2)
        if u[r] == 0 or v[c] == 0:
            return None
        val = (dot ** 2) * u[r] * v[c]
        A = np.outer(u, v)
        chk = int(np.linalg.matrix_power(A, 3)[r, c])
        uu = sum(a * a for a in u)
        vv = sum(b * b for b in v)
        stem = f"Define $A = u v^T$ where $u = {vec_latex(u)}^T$ and $v = {vec_latex(v)}^T$. What is the $({r+1}, {c+1})$ entry of $A^3$?"
        sol = (
            f"Using associativity, $A^3 = u (v^T u)(v^T u) v^T = (v^T u)^2 u v^T$.\n"
            f"Since $v^T u = {dot}$, $(A^3)_{{{r+1},{c+1}}} = {dot}^2 ({u[r]})({v[c]}) = {val}$."
        )
        dists = [
            (dot * u[r] * v[c], "Computes the (r,c) entry of A^2 instead of A^3."),
            ((dot ** 3) * u[r] * v[c], "Uses (v^T u)^3 instead of (v^T u)^2, computing A^4."),
            (u[r] * v[c], "Forgets the inner product factor (v^T u)^2."),
            (uu * vv * u[r] * v[c], "Uses ||u||^2 ||v||^2 instead of (v^T u)^2."),
        ]
        return make_spec(stem, val, chk, sol, 0, "outer_product+numpy", distractors=dists, is_mcq=True, secondary_skill="x_vectors_and_matrices")
    A = [[rng.randint(-3, 3) for _ in range(2)] for _ in range(2)]
    B = [[rng.randint(-3, 3) for _ in range(2)] for _ in range(2)]
    npA, npB = np.array(A), np.array(B)
    val = int(np.trace(npA @ npB @ npA.T))
    chk = sum(A[i][p] * B[p][q] * A[i][q] for i in range(2) for p in range(2) for q in range(2))
    stem = f"Given $A = {mat_latex(A)}$ and $B = {mat_latex(B)}$, compute $\\operatorname{{tr}}(A B A^T)$."
    sol = (
        f"First multiply $AB = {mat_latex((npA @ npB).tolist())}$, then multiply on the right by $A^T$.\n"
        f"Summing the diagonal entries gives $\\operatorname{{tr}}(ABA^T) = {val}$."
    )
    return make_spec(stem, val, chk, sol, 0, "index_sum+numpy")


# ---------- 2. x_vectors_and_matrices ----------

def build_vectors_matrices(level: int, variant: int, rng: random.Random):
    if level == 0:
        if variant == 0:
            u = [rng.randint(-5, 6) for _ in range(3)]
            v = [rng.randint(-5, 6) for _ in range(3)]
            val = sum(a * b for a, b in zip(u, v))
            chk = int(np.dot(u, v))
            stem = f"Compute the dot product $u \\cdot v$ for $u = {vec_latex(u)}$ and $v = {vec_latex(v)}$."
            sol = (
                f"Multiply corresponding coordinates and add them: $({u[0]})({v[0]}) + ({u[1]})({v[1]}) + ({u[2]})({v[2]})$.\n"
                f"The dot product is {val}."
            )
            return make_spec(stem, val, chk, sol, 0, "python+numpy")
        if variant == 1:
            a, b, c, norm_val = rng.choice(NORM_TRIPLES_3D)
            signs = [rng.choice([-1, 1]) for _ in range(3)]
            u = [signs[0] * a, signs[1] * b, signs[2] * c]
            chk = float(np.linalg.norm(u))
            l1 = sum(abs(x) for x in u)
            sq = sum(x * x for x in u)
            linf = max(abs(x) for x in u)
            stem = f"What is the Euclidean norm $\\|u\\|_2$ of $u = {vec_latex(u)}$?"
            sol = (
                f"Sum the squares of the entries: $({u[0]})^2 + ({u[1]})^2 + ({u[2]})^2 = {sq}$.\n"
                f"Taking the square root gives $\\|u\\|_2 = {norm_val}$."
            )
            dists = [
                (l1, "Computes the L1 norm (sum of absolute values) instead of the L2 norm."),
                (sq, "Reports the squared Euclidean norm ||u||_2^2 without taking the square root."),
                (linf, "Computes the L-infinity norm (maximum absolute coordinate)."),
                (abs(sum(u)), "Sums the signed coordinates without squaring."),
            ]
            return make_spec(stem, norm_val, chk, sol, 0, "python+numpy", distractors=dists, is_mcq=True)
        u = [rng.randint(-6, 6) for _ in range(3)]
        v = [rng.randint(-6, 6) for _ in range(3)]
        val = sum(abs(a - b) for a, b in zip(u, v))
        chk = int(np.linalg.norm(np.array(u) - np.array(v), ord=1))
        stem = f"Find the $L_1$ distance $\\|u - v\\|_1$ between $u = {vec_latex(u)}$ and $v = {vec_latex(v)}$."
        sol = (
            f"Subtract componentwise to get $u - v = {vec_latex([a-b for a,b in zip(u,v)])}$.\n"
            f"Summing the absolute values of the differences gives {val}."
        )
        return make_spec(stem, val, chk, sol, 0, "python+numpy")

    if level == 1:
        if variant == 0:
            a, b, c, norm_v = rng.choice(NORM_TRIPLES_3D)
            v = [a * rng.choice([-1, 1]), b * rng.choice([-1, 1]), c * rng.choice([-1, 1])]
            u = [rng.randint(-5, 6) for _ in range(3)]
            dot = sum(x * y for x, y in zip(u, v))
            if dot == 0:
                return None
            val = F(dot, norm_v)
            if not is_clean_decimal(val, 3):
                return None
            chk = float(np.dot(u, v) / np.linalg.norm(v))
            stem = f"Compute the scalar projection of $u = {vec_latex(u)}$ onto $v = {vec_latex(v)}$."
            sol = (
                f"First compute $u \\cdot v = {dot}$ and $\\|v\\|_2 = {norm_v}$.\n"
                f"The scalar projection is $(u \\cdot v)/\\|v\\|_2 = {dot}/{norm_v} = {float(val):.3f}$."
            )
            dists = [
                (float(F(dot, norm_v * norm_v)), "Divides by ||v||_2^2 instead of ||v||_2."),
                (float(dot), "Reports u dot v without dividing by ||v||_2."),
                (float(-val), "Reverses the sign of the scalar projection."),
                (float(dot / math.sqrt(sum(x*x for x in u))), "Normalizes by ||u||_2 instead of ||v||_2."),
            ]
            return make_spec(stem, float(val), chk, sol, 3, "fractions+numpy", distractors=dists, is_mcq=True)
        if variant == 1:
            a, b, c, norm_v = rng.choice([(1, 2, 2, 3), (2, 1, 2, 3), (2, 2, 1, 3)])
            v = [a * rng.choice([-1, 1]), b * rng.choice([-1, 1]), c * rng.choice([-1, 1])]
            u = [rng.randint(-5, 6) for _ in range(3)]
            dot = sum(x * y for x, y in zip(u, v))
            if dot == 0:
                return None
            proj = [F(dot * y, norm_v * norm_v) for y in v]
            idx = rng.randint(0, 2)
            val = proj[idx]
            chk = (np.dot(u, v) / np.dot(v, v)) * v[idx]
            stem = f"Let $p = \\operatorname{{proj}}_v(u)$ be the orthogonal projection of $u = {vec_latex(u)}$ onto $v = {vec_latex(v)}$. Find the {['first', 'second', 'third'][idx]} coordinate of $p$."
            sol = (
                f"Compute $(u \\cdot v)/(v \\cdot v) = {dot}/{norm_v**2}$.\n"
                f"Multiply by $v_{idx+1} = {v[idx]}$ to obtain $p_{idx+1} = {float(val):.3f}$."
            )
            return make_spec(stem, float(val), float(chk), sol, 3, "fractions+numpy")
        a1, b1, c1, n1 = rng.choice(NORM_TRIPLES_3D)
        a2, b2, c2, n2 = rng.choice(NORM_TRIPLES_3D)
        u = [a1 * rng.choice([-1, 1]), b1 * rng.choice([-1, 1]), c1 * rng.choice([-1, 1])]
        v = [a2 * rng.choice([-1, 1]), b2 * rng.choice([-1, 1]), c2 * rng.choice([-1, 1])]
        dot = sum(x * y for x, y in zip(u, v))
        if dot == 0:
            return None
        val = F(dot, n1 * n2)
        if not is_clean_decimal(val, 3):
            return None
        chk = float(np.dot(u, v) / (np.linalg.norm(u) * np.linalg.norm(v)))
        stem = f"Find the cosine similarity $\\frac{{u \\cdot v}}{{\\|u\\|_2 \\|v\\|_2}}$ between $u = {vec_latex(u)}$ and $v = {vec_latex(v)}$."
        sol = (
            f"Compute $u \\cdot v = {dot}$, $\\|u\\|_2 = {n1}$, and $\\|v\\|_2 = {n2}$.\n"
            f"Dividing gives $\\cos\\theta = {dot}/({n1}\\cdot {n2}) = {float(val):.3f}$."
        )
        dists = [
            (float(F(dot, n2 * n2)), "Computes (u dot v)/||v||_2^2 (projection coefficient) instead of cosine similarity."),
            (float(F(dot, n1 + n2)), "Adds ||u||_2 and ||v||_2 in the denominator instead of multiplying."),
            (float(F(dot, n1)), "Divides by ||u||_2 only, omitting ||v||_2."),
            (float(-val), "Reverses the sign of the cosine similarity."),
        ]
        return make_spec(stem, float(val), chk, sol, 3, "fractions+numpy", distractors=dists, is_mcq=True)

    # Hard
    if variant == 0:
        u = [rng.randint(-4, 5) for _ in range(3)]
        v = [rng.randint(-3, 4) for _ in range(3)]
        w = [rng.randint(-3, 4) for _ in range(3)]
        vw = sum(a * b for a, b in zip(v, w))
        uw = sum(a * b for a, b in zip(u, w))
        if vw == 0 or uw == 0:
            return None
        t = F(-uw, vw)
        if not is_clean_decimal(t, 3):
            return None
        chk = -np.dot(u, w) / np.dot(v, w)
        stem = f"Find the scalar $t$ such that $u + t v$ is orthogonal to $w$, where $u = {vec_latex(u)}$, $v = {vec_latex(v)}$, and $w = {vec_latex(w)}$."
        sol = (
            f"Orthogonality requires $(u + t v)\\cdot w = u\\cdot w + t(v\\cdot w) = 0$.\n"
            f"With $u\\cdot w = {uw}$ and $v\\cdot w = {vw}$, solving gives $t = {-uw}/{vw} = {float(t):.3f}$."
        )
        return make_spec(stem, float(t), float(chk), sol, 3, "fractions+numpy")
    if variant == 1:
        a, b, c, nv = rng.choice([(1, 2, 2, 3), (2, 1, 2, 3), (2, 2, 1, 3)])
        v = [a * rng.choice([-1, 1]), b * rng.choice([-1, 1]), c * rng.choice([-1, 1])]
        u = [rng.randint(-4, 5) for _ in range(3)]
        dot = sum(x * y for x, y in zip(u, v))
        uu = sum(x * x for x in u)
        val = F(uu) - F(dot * dot, nv * nv)
        if val == 0 or not is_clean_decimal(val, 3):
            return None
        proj = (np.dot(u, v) / np.dot(v, v)) * np.array(v)
        chk = float(np.sum((np.array(u) - proj) ** 2))
        stem = f"Let $u = {vec_latex(u)}$ and $v = {vec_latex(v)}$. Compute the squared norm of the orthogonal residual $\\|u - \\operatorname{{proj}}_v(u)\\|_2^2$."
        sol = (
            f"By the Pythagorean theorem, $\\|u - \\operatorname{{proj}}_v(u)\\|_2^2 = \\|u\\|_2^2 - \\frac{{(u\\cdot v)^2}}{{\\|v\\|_2^2}}$.\n"
            f"Evaluating gives ${uu} - {dot}^2/{nv**2} = {float(val):.3f}$."
        )
        dists = [
            (float(F(dot * dot, nv * nv)), "Reports the squared norm of the projection instead of the residual."),
            (float(uu - dot * dot), "Forgets to divide (u dot v)^2 by ||v||_2^2."),
            (float(sum((x - y) ** 2 for x, y in zip(u, v))), "Computes ||u - v||_2^2 without projecting u onto v."),
            (float(F(uu) + F(dot * dot, nv * nv)), "Adds the projection energy instead of subtracting it."),
        ]
        return make_spec(stem, float(val), chk, sol, 3, "fractions+numpy", distractors=dists, is_mcq=True)
    A = [[rng.randint(-3, 3) for _ in range(2)] for _ in range(2)]
    x = [rng.randint(-4, 4) for _ in range(2)]
    Ax = [A[0][0] * x[0] + A[0][1] * x[1], A[1][0] * x[0] + A[1][1] * x[1]]
    val = (Ax[0] ** 2 + Ax[1] ** 2) - (x[0] ** 2 + x[1] ** 2)
    npAx = np.array(A) @ np.array(x)
    chk = int(np.dot(npAx, npAx) - np.dot(x, x))
    stem = f"Given $A = {mat_latex(A)}$ and $x = {vec_latex(x)}^T$, compute $\\|Ax\\|_2^2 - \\|x\\|_2^2$."
    sol = (
        f"First compute $Ax = {vec_latex(Ax)}^T$, so $\\|Ax\\|_2^2 = {Ax[0]**2 + Ax[1]**2}$.\n"
        f"Subtracting $\\|x\\|_2^2 = {x[0]**2 + x[1]**2}$ gives {val}."
    )
    return make_spec(stem, val, chk, sol, 0, "python+numpy", secondary_skill="x_matrix_multiplication")


# ---------- 3. matrix_rank ----------

def build_matrix_rank(level: int, variant: int, rng: random.Random):
    if level == 0:
        if variant == 0:
            if rng.random() < 0.5:
                r1 = [rng.randint(-4, 4) or 1, rng.randint(-4, 4)]
                m = rng.choice([-2, 2, 3])
                M = [r1, [m * r1[0], m * r1[1]]]
            else:
                M = [[rng.randint(-4, 4) for _ in range(2)] for _ in range(2)]
            val = rref_rank(M)
            chk = int(np.linalg.matrix_rank(np.array(M)))
            stem = f"Find the rank of the matrix $M = {mat_latex(M)}$."
            sol = (
                f"Compute the determinant $\\det(M) = ({M[0][0]})({M[1][1]}) - ({M[0][1]})({M[1][0]}) = {M[0][0]*M[1][1]-M[0][1]*M[1][0]}$.\n"
                f"{'Since the determinant is nonzero, the rows are independent and' if val == 2 else 'Since the rows are linearly dependent and nonzero,'} $\\operatorname{{rank}}(M) = {val}$."
            )
            return make_spec(stem, val, chk, sol, 0, "rref+numpy")
        if variant == 1:
            r1 = [rng.randint(1, 3), rng.randint(-3, 3), rng.randint(1, 3)]
            r2 = [rng.randint(-3, 3), rng.randint(1, 3), rng.randint(-2, 3)]
            c1, c2 = rng.choice([-2, 1, 2]), rng.choice([-1, 1, 2])
            r3 = [c1 * r1[j] + c2 * r2[j] for j in range(3)]
            M = [r1, r2, r3]
            rng.shuffle(M)
            val = rref_rank(M)
            if val != 2:
                return None
            chk = int(np.linalg.matrix_rank(np.array(M)))
            stem = f"What is the rank of the $3\\times 3$ matrix $M = {mat_latex(M)}$?"
            sol = (
                f"Row reduction eliminates one row as a linear combination of the other two.\n"
                f"Two pivot columns remain, so $\\operatorname{{rank}}(M) = 2$."
            )
            dists = [
                (3, "Assumes a 3x3 matrix with all nonzero rows automatically has full rank 3."),
                (1, "Assumes the dependency collapses the matrix all the way to rank 1."),
                (0, "Confuses zero determinant with rank 0."),
                (4, "Reports a rank exceeding the matrix dimensions."),
            ]
            return make_spec(stem, val, chk, sol, 0, "rref+numpy", distractors=dists, is_mcq=True)
        r1 = [rng.randint(1, 3), rng.randint(-2, 3), rng.randint(-2, 3), rng.randint(1, 3)]
        r2 = [rng.randint(-2, 3), rng.randint(1, 3), rng.randint(-2, 3), rng.randint(-2, 3)]
        k1, k2 = rng.choice([-1, 1, 2]), rng.choice([-2, 1, 2])
        r3 = [k1 * r1[j] + k2 * r2[j] for j in range(4)]
        M = [r1, r2, r3]
        val = rref_rank(M)
        chk = int(np.linalg.matrix_rank(np.array(M)))
        stem = f"Determine the rank of $M = {mat_latex(M)}$."
        sol = (
            f"Row-reducing $M$ shows the third row is a linear combination of the first two.\n"
            f"Counting the leading pivots gives $\\operatorname{{rank}}(M) = {val}$."
        )
        return make_spec(stem, val, chk, sol, 0, "rref+numpy")

    if level == 1:
        if variant == 0:
            a = rng.choice([-3, -2, 2, 3])
            m = rng.choice([-3, -2, 2, 3])
            b = rng.choice([-4, -3, -2, 2, 3, 4])
            c = a * m
            k_val = b * m
            M = [[a, b], [c, "k"]]
            chk_mat = [[a, b], [c, k_val]]
            if rref_rank(chk_mat) != 1 or int(np.linalg.matrix_rank(np.array(chk_mat))) != 1:
                return None
            stem = f"For what value of $k$ does $M = {mat_latex(M)}$ have rank 1?"
            sol = (
                f"A $2\\times 2$ nonzero matrix has rank 1 when $\\det(M) = {a}k - ({b})({c}) = 0$.\n"
                f"Solving gives $k = {b * c}/{a} = {k_val}$."
            )
            dists = [
                (-k_val, "Uses addition instead of subtraction in the 2x2 determinant."),
                (b + c - a, "Matches row/diagonal sums instead of proportionality."),
                (0, "Sets k = 0 rather than making the second row proportional to the first."),
                (a * c // b if b != 0 and (a * c) % b == 0 else k_val + a, "Inverts the proportion ratio when solving for k."),
            ]
            return make_spec(stem, k_val, k_val, sol, 0, "det+rref+numpy", distractors=dists, is_mcq=True)
        if variant == 1:
            r1 = [1, rng.randint(-3, 3), rng.randint(-3, 3)]
            r2 = [rng.randint(1, 3), rng.randint(-3, 3), rng.randint(-3, 3)]
            # Ensure first two rows are linearly independent
            if rref_rank([r1, r2]) < 2:
                return None
            c1, c2 = rng.choice([-2, 1, 2]), rng.choice([-1, 1, 2])
            r3 = [c1 * r1[j] + c2 * r2[j] for j in range(3)]
            k_val = r3[2]
            # Verify determinant coefficient on k is nonzero
            m0 = [[r1[0], r1[1], r1[2]], [r2[0], r2[1], r2[2]], [r3[0], r3[1], 0]]
            m1 = [[r1[0], r1[1], r1[2]], [r2[0], r2[1], r2[2]], [r3[0], r3[1], 1]]
            if round(np.linalg.det(m1) - np.linalg.det(m0)) == 0:
                return None
            M = [r1, r2, [r3[0], r3[1], "k"]]
            chk_mat = [r1, r2, r3]
            if rref_rank(chk_mat) != 2 or int(np.linalg.matrix_rank(np.array(chk_mat))) != 2:
                return None
            stem = f"Find the value of $k$ that makes the matrix $M = {mat_latex(M)}$ have rank 2."
            sol = (
                f"The first two rows are independent, so rank 2 requires $\\det(M) = 0$.\n"
                f"Expanding the determinant linearly in $k$ yields $k = {k_val}$."
            )
            return make_spec(stem, k_val, k_val, sol, 0, "det+rref+numpy")
        # variant 2 MCQ: rank-drop parameter in 3x3
        a = rng.choice([1, 2])
        b = rng.choice([-2, 2, 3])
        c = rng.choice([-2, 1, 3])
        r1 = [a, b, 1]
        r2 = [0, 1, c]
        r3 = [a, b + 2, 1 + 2 * c]
        k_val = r3[2]
        chk_mat = [r1, r2, r3]
        if rref_rank(chk_mat) != 2 or int(np.linalg.matrix_rank(np.array(chk_mat))) != 2:
            return None
        M = [r1, r2, [r3[0], r3[1], "k"]]
        stem = f"For which value of $k$ does $M = {mat_latex(M)}$ drop below rank 3?"
        sol = (
            f"Subtract row 1 from row 3 to get $(0, 2, k - 1)$, which must be $2$ times row 2.\n"
            f"Equating the third entry gives $k - 1 = {2*c}$, so $k = {k_val}$."
        )
        dists = [
            (2 * c, "Forgets the +1 contribution from row 1 when matching row 3."),
            (1 - 2 * c, "Uses the wrong sign when subtracting row 1 from row 3."),
            (1 + c, "Omits the factor of 2 on row 2."),
            (0, "Assumes k = 0 makes the matrix singular."),
        ]
        return make_spec(stem, k_val, k_val, sol, 0, "rref+numpy", distractors=dists, is_mcq=True)

    # Hard
    if variant == 0:
        r1 = rng.randint(1, 4)
        r2 = rng.randint(-4, 0)
        c_off = rng.choice([-2, -1, 1, 2])
        # Construct [[k, off, 0], [off, k, 0], [p, q, k - r1]]? Better: diagonal block with roots r1, r2
        # Let top-left 2x2 be [[k - s, t], [u, k - s]]? Even cleaner: [[k - a, b, 0], [b, k - a, 0], [1, 2, 3]]
        # Roots are a + b and a - b.
        a = rng.randint(-1, 3)
        b = rng.randint(1, 4)
        M_sym = [["k" if a == 0 else f"k{a:+d}", b, 0], [b, "k" if a == 0 else f"k{a:+d}", 0], [1, 2, 3]]
        #Wait: let's keep entries simple like [[k, b, 0], [b, k, 0], [1, 2, k - r1]] -> roots b, -b, r1!
        # Then largest k is max(b, r1)
        b = rng.randint(1, 4)
        d = rng.randint(2, 6)
        M = [["k", b, 0], [b, "k", 0], [1, -1, f"k - {d}"]]
        val = max(b, d)
        chk_mats = [
            [[val, b, 0], [b, val, 0], [1, -1, val - d]],
            [[-b, b, 0], [b, -b, 0], [1, -1, -b - d]],
        ]
        if any(rref_rank(cm) >= 3 for cm in chk_mats):
            return None
        chk = val
        stem = f"Find the largest real value of $k$ for which $M = {mat_latex(M)}$ has rank strictly less than 3."
        sol = (
            f"Expanding along the last column gives $\\det(M) = (k - {d})(k^2 - {b}^2) = 0$.\n"
            f"The roots are $k \\in \\{{-{b}, {b}, {d}\\}}$, so the largest rank-dropping value is {val}."
        )
        return make_spec(stem, val, chk, sol, 0, "det+rref")
    if variant == 1:
        u1 = [1, 0, 1, 0]
        u2 = [0, 1, 0, 1]
        a, b = rng.choice([1, 2]), rng.choice([-2, -1, 1, 2])
        u3 = [a * x + b * y for x, y in zip(u1, u2)]
        A = np.outer(u1, u1) + np.outer(u2, u2) + np.outer(u3, u3)
        val = rref_rank(A.tolist())
        chk = int(np.linalg.matrix_rank(A))
        stem = (
            f"Let $u_1 = {vec_latex(u1)}^T$, $u_2 = {vec_latex(u2)}^T$, and $u_3 = {vec_latex(u3)}^T$. "
            f"What is the rank of the $4\\times 4$ matrix $A = u_1 u_1^T + u_2 u_2^T + u_3 u_3^T$?"
        )
        sol = (
            f"Every column of $A$ lies in $\\operatorname{{span}}(u_1, u_2, u_3)$, and $u_3 = {a}u_1 + {b}u_2$.\n"
            f"Because $\\dim(\\operatorname{{span}}(u_1, u_2)) = 2$ and $A$ is PSD over those two directions, $\\operatorname{{rank}}(A) = {val}$."
        )
        dists = [
            (3, "Counts the three outer-product terms without noticing u_3 is a linear combination of u_1 and u_2."),
            (4, "Assumes the 4x4 matrix has full rank 4."),
            (1, "Assumes any sum of rank-1 outer products remains rank 1."),
            (0, "Assumes dependencies cancel the matrix to zero."),
        ]
        return make_spec(stem, val, chk, sol, 0, "rref+numpy", distractors=dists, is_mcq=True)
    # Hard variant 2: rank(AB) for 3x4 and 4x3 matrices
    A1 = [[rng.randint(-2, 2) for _ in range(4)] for _ in range(2)]
    A = [A1[0], A1[1], [A1[0][j] + A1[1][j] for j in range(4)]]
    B1 = [[rng.randint(-2, 2) for _ in range(2)] for _ in range(4)]
    B = [[row[0], row[1], row[0] - row[1]] for row in B1]
    if rref_rank(A) != 2 or rref_rank(B) != 2:
        return None
    AB = (np.array(A) @ np.array(B)).tolist()
    val = rref_rank(AB)
    chk = int(np.linalg.matrix_rank(np.array(AB)))
    stem = f"Let $A = {mat_latex(A)}$ and $B = {mat_latex(B)}$. Compute $\\operatorname{{rank}}(AB)$."
    sol = (
        f"Multiply to obtain the $3\\times 3$ matrix $AB = {mat_latex(AB)}$.\n"
        f"Row reduction gives $\\operatorname{{rank}}(AB) = {val}$."
    )
    return make_spec(stem, val, chk, sol, 0, "rref+numpy", secondary_skill="x_matrix_multiplication")


# ---------- 4. gram_schmidt_qr ----------

def build_gram_schmidt(level: int, variant: int, rng: random.Random):
    if level == 0:
        if variant == 0:
            a, b, c, n1 = rng.choice(NORM_TRIPLES_3D)
            v1 = [a * rng.choice([-1, 1]), b * rng.choice([-1, 1]), c * rng.choice([-1, 1])]
            v2 = [rng.randint(-3, 4) for _ in range(3)]
            val = n1
            _, R = np.linalg.qr(np.column_stack([v1, v2]))
            chk = abs(R[0, 0])
            stem = f"Apply Gram-Schmidt to the columns $v_1 = {vec_latex(v1)}^T$ and $v_2 = {vec_latex(v2)}^T$ to form $A = QR$ with positive $R$ diagonal. Find $R_{{11}}$."
            sol = (
                f"In QR factorization, $R_{{11}} = \\|v_1\\|_2$.\n"
                f"Computing $\\sqrt{{{v1[0]}^2 + {v1[1]}^2 + {v1[2]}^2}}$ gives $R_{{11}} = {val}$."
            )
            return make_spec(stem, val, chk, sol, 0, "norm+numpy_qr")
        if variant == 1:
            a, b, c, n1 = rng.choice(NORM_TRIPLES_3D)
            v1 = [a * rng.choice([-1, 1]), b * rng.choice([-1, 1]), c * rng.choice([-1, 1])]
            v2 = [rng.randint(-4, 5) for _ in range(3)]
            if rref_rank([[v1[i], v2[i]] for i in range(3)]) < 2:
                return None
            dot = sum(x * y for x, y in zip(v1, v2))
            if dot == 0:
                return None
            val = F(dot, n1)
            if not is_clean_decimal(val, 3):
                return None
            Q, R = np.linalg.qr(np.column_stack([v1, v2]))
            sign = 1.0 if R[0, 0] > 0 else -1.0
            chk = sign * R[0, 1]
            n2 = math.sqrt(sum(y * y for y in v2))
            stem = f"In the $QR$ factorization of $A = [v_1, v_2]$ with $v_1 = {vec_latex(v1)}^T$, $v_2 = {vec_latex(v2)}^T$ and $R_{{11}} > 0$, what is $R_{{12}}$?"
            sol = (
                f"First normalize $q_1 = v_1 / \\|v_1\\|_2$ where $\\|v_1\\|_2 = {n1}$.\n"
                f"Then $R_{{12}} = q_1^T v_2 = {dot}/{n1} = {float(val):.3f}$."
            )
            dists = [
                (float(dot), "Reports v_1^T v_2 without normalizing by ||v_1||_2."),
                (float(F(dot, n1 * n1)), "Divides by ||v_1||_2^2 instead of ||v_1||_2."),
                (float(-val), "Reverses the sign of q_1^T v_2."),
                (float(dot / n2), "Normalizes by ||v_2||_2 instead of ||v_1||_2."),
            ]
            return make_spec(stem, float(val), float(chk), sol, 3, "fractions+numpy_qr", distractors=dists, is_mcq=True)
        a, b, c, n1 = rng.choice([(1, 2, 2, 3), (2, 1, 2, 3), (2, 2, 1, 3), (3, 4, 0, 5), (0, 3, 4, 5)])
        v1 = [a * rng.choice([-1, 1]), b * rng.choice([-1, 1]), c * rng.choice([-1, 1])]
        idx = next(i for i in range(3) if v1[i] != 0)
        val = F(v1[idx], n1)
        chk = v1[idx] / np.linalg.norm(v1)
        stem = f"Find the {['first', 'second', 'third'][idx]} entry of the first orthonormal vector $q_1$ obtained by Gram-Schmidt from $v_1 = {vec_latex(v1)}^T$."
        sol = (
            f"Compute $\\|v_1\\|_2 = {n1}$, so $q_1 = v_1/{n1}$.\n"
            f"The requested entry is {v1[idx]}/{n1} = {float(val):.3f}."
        )
        return make_spec(stem, float(val), float(chk), sol, 3, "fractions+numpy")

    if level == 1:
        # Use scaled integer orthogonal columns Q0 * diag -> clean R22!
        # Q_base: 1/3 * [[1,2,2],[2,1,-2],[2,-2,1]] or 1/5 * [[3,-4,0],[4,3,0],[0,0,5]]
        if variant == 0:
            # 1/5 * [[3,-4,0],[4,3,0],[0,0,5]] -> q1 = (3/5,4/5,0), q2 = (-4/5,3/5,0)
            r11 = 5 * rng.choice([1, 2])
            r12 = rng.choice([-5, 5, 10])
            r22 = 5 * rng.choice([1, 2, 3])
            v1 = [3 * (r11 // 5), 4 * (r11 // 5), 0]
            v2 = [3 * (r12 // 5) - 4 * (r22 // 5), 4 * (r12 // 5) + 3 * (r22 // 5), 0]
            Q, R = np.linalg.qr(np.column_stack([v1, v2]))
            chk = abs(R[1, 1])
            stem = f"Perform Gram-Schmidt on $v_1 = {vec_latex(v1)}^T$ and $v_2 = {vec_latex(v2)}^T$ to obtain $A = QR$ with positive diagonal $R$. What is $R_{{22}}$?"
            sol = (
                f"Normalize $q_1 = v_1/{r11}$ and subtract $(q_1^T v_2) q_1 = {r12} q_1$ from $v_2$ to get $u_2$.\n"
                f"Taking the norm gives $R_{{22}} = \\|u_2\\|_2 = {r22}$."
            )
            n2 = math.sqrt(v2[0] ** 2 + v2[1] ** 2)
            dists = [
                (n2, "Reports ||v_2||_2 without subtracting the projection onto q_1."),
                (abs(r12), "Reports |R_12| instead of R_22."),
                (r22 ** 2, "Reports ||u_2||_2^2 without taking the square root."),
                (math.sqrt((v2[0] - v1[0]/r11)**2 + (v2[1] - v1[1]/r11)**2), "Subtracts q_1 directly from v_2 without scaling by q_1^T v_2."),
            ]
            return make_spec(stem, r22, chk, sol, 0, "constructed+numpy_qr", distractors=dists, is_mcq=True)
        if variant == 1:
            # 1/3 * [[1, 2, 2], [2, 1, -2], [2, -2, 1]]
            q1 = [F(1, 3), F(2, 3), F(2, 3)]
            q2 = [F(2, 3), F(1, 3), F(-2, 3)]
            r11 = 3 * rng.choice([1, 2])
            r12 = 3 * rng.choice([-2, -1, 1, 2])
            r22 = 3 * rng.choice([1, 2])
            v1 = [int(r11 * q1[i]) for i in range(3)]
            v2 = [int(r12 * q1[i] + r22 * q2[i]) for i in range(3)]
            idx = rng.randint(0, 2)
            val = float(q2[idx])
            Q, R = np.linalg.qr(np.column_stack([v1, v2]))
            sign2 = 1.0 if R[1, 1] > 0 else -1.0
            chk = float(sign2 * Q[idx, 1])
            stem = f"Apply Gram-Schmidt to $v_1 = {vec_latex(v1)}^T$ and $v_2 = {vec_latex(v2)}^T$ (keeping positive scale factors). Find the {['first', 'second', 'third'][idx]} component of the second orthonormal vector $q_2$."
            sol = (
                f"Subtract $(q_1^T v_2)q_1$ from $v_2$ to obtain $u_2 = {vec_latex([int(r22 * x) for x in q2])}^T$.\n"
                f"Normalizing by $\\|u_2\\|_2 = {r22}$ gives $(q_2)_{idx+1} = {val:.3f}$."
            )
            return make_spec(stem, val, chk, sol, 3, "constructed+numpy_qr")
        q1 = [F(1, 3), F(2, 3), F(2, 3)]
        q2 = [F(2, 3), F(1, 3), F(-2, 3)]
        q3 = [F(2, 3), F(-2, 3), F(1, 3)]
        r11, r22, r33 = 3, 3, 3
        r12 = 3 * rng.choice([-1, 1])
        r13 = 3 * rng.choice([-2, 1, 2])
        r23 = 3 * rng.choice([-2, -1, 1, 2])
        v1 = [int(r11 * q1[i]) for i in range(3)]
        v2 = [int(r12 * q1[i] + r22 * q2[i]) for i in range(3)]
        v3 = [int(r13 * q1[i] + r23 * q2[i] + r33 * q3[i]) for i in range(3)]
        A = np.column_stack([v1, v2, v3])
        Q, R = np.linalg.qr(A)
        sign2 = 1.0 if R[1, 1] > 0 else -1.0
        chk = sign2 * R[1, 2]
        stem = f"Perform Gram-Schmidt QR with positive diagonal on columns $v_1 = {vec_latex(v1)}^T$, $v_2 = {vec_latex(v2)}^T$, and $v_3 = {vec_latex(v3)}^T$. What is $R_{{23}}$?"
        sol = (
            f"First obtain $q_1 = {vec_latex([round(float(x),3) for x in q1])}^T$ and $q_2 = {vec_latex([round(float(x),3) for x in q2])}^T$.\n"
            f"Then $R_{{23}} = q_2^T v_3 = {r23}$."
        )
        n_v2 = math.sqrt(sum(x * x for x in v2))
        dists = [
            (float(r13), "Computes R_13 = q_1^T v_3 instead of R_23 = q_2^T v_3."),
            (float(sum(x * y for x, y in zip(v2, v3))), "Takes v_2^T v_3 without orthogonalizing or normalizing."),
            (float(-r23), "Reverses the sign of q_2^T v_3."),
            (float(sum(x * y for x, y in zip(v2, v3)) / n_v2), "Projects onto v_2/||v_2||_2 instead of the orthogonalized q_2."),
        ]
        return make_spec(stem, r23, chk, sol, 0, "constructed+numpy_qr", distractors=dists, is_mcq=True)

    # Hard
    q1 = [F(1, 3), F(2, 3), F(2, 3)]
    q2 = [F(2, 3), F(1, 3), F(-2, 3)]
    q3 = [F(2, 3), F(-2, 3), F(1, 3)]
    if variant == 0:
        r11 = 3 * rng.choice([1, 2])
        r22 = 3 * rng.choice([1, 2])
        r33 = 3 * rng.choice([1, 2, 3])
        r12 = 3 * rng.choice([-1, 1])
        r13 = 3 * rng.choice([-1, 1, 2])
        r23 = 3 * rng.choice([-1, 1, 2])
        v1 = [int(r11 * q1[i]) for i in range(3)]
        v2 = [int(r12 * q1[i] + r22 * q2[i]) for i in range(3)]
        v3 = [int(r13 * q1[i] + r23 * q2[i] + r33 * q3[i]) for i in range(3)]
        A = np.column_stack([v1, v2, v3])
        _, R = np.linalg.qr(A)
        chk = abs(R[2, 2])
        stem = f"Apply Gram-Schmidt to the three vectors $v_1 = {vec_latex(v1)}^T$, $v_2 = {vec_latex(v2)}^T$, and $v_3 = {vec_latex(v3)}^T$ to get $A = QR$ ($R_{{ii}} > 0$). Find $R_{{33}}$."
        sol = (
            f"Subtract the projections of $v_3$ onto $q_1$ and $q_2$ to obtain $u_3 = v_3 - (q_1^T v_3)q_1 - (q_2^T v_3)q_2$.\n"
            f"Its Euclidean norm is $R_{{33}} = \\|u_3\\|_2 = {r33}$."
        )
        return make_spec(stem, r33, chk, sol, 0, "constructed+numpy_qr")
    if variant == 1:
        r11, r22, r33 = 3, 3, 6
        r12 = 3 * rng.choice([-1, 1])
        r13 = 3 * rng.choice([-1, 1])
        r23 = 3 * rng.choice([-2, 2])
        v1 = [int(r11 * q1[i]) for i in range(3)]
        v2 = [int(r12 * q1[i] + r22 * q2[i]) for i in range(3)]
        v3 = [int(r13 * q1[i] + r23 * q2[i] + r33 * q3[i]) for i in range(3)]
        A = np.column_stack([v1, v2, v3])
        Q, R = np.linalg.qr(A)
        sign3 = 1.0 if R[2, 2] > 0 else -1.0
        idx = rng.randint(0, 2)
        val = float(q3[idx])
        chk = float(sign3 * Q[idx, 2])
        nv3 = math.sqrt(sum(x * x for x in v3))
        stem = f"Perform Gram-Schmidt (positive $R_{{ii}}$) on $v_1 = {vec_latex(v1)}^T$, $v_2 = {vec_latex(v2)}^T$, and $v_3 = {vec_latex(v3)}^T$. What is the {['first', 'second', 'third'][idx]} coordinate of $q_3$?"
        sol = (
            f"Orthogonalize $v_3$ against both $q_1$ and $q_2$ to get $u_3 = {vec_latex([int(r33 * x) for x in q3])}^T$.\n"
            f"Dividing by $\\|u_3\\|_2 = {r33}$ yields $(q_3)_{idx+1} = {val:.3f}$."
        )
        dists = [
            (float(v3[idx] / nv3), "Normalizes v_3 directly without removing its projections onto q_1 and q_2."),
            (float(-val), "Reverses the sign of q_3."),
            (float(r33 * q3[idx]), "Reports the unnormalized orthogonal vector u_3 instead of q_3."),
            (float(q2[idx]), "Reports the coordinate of q_2 instead of q_3."),
        ]
        return make_spec(stem, val, chk, sol, 3, "constructed+numpy_qr", distractors=dists, is_mcq=True)
    # Hard variant 2: product R11 * R22 * R33 = |det(A)|
    A = [[rng.randint(-3, 4) for _ in range(3)] for _ in range(3)]
    det_val = abs(int(round(np.linalg.det(np.array(A)))))
    if det_val == 0:
        return None
    _, R = np.linalg.qr(np.array(A, dtype=float))
    chk = abs(R[0, 0] * R[1, 1] * R[2, 2])
    stem = f"Let $A = {mat_latex(A)}$ have QR factorization $A = QR$ with positive $R$ diagonal. Compute the product $R_{{11}} R_{{22}} R_{{33}}$."
    sol = (
        f"Since $Q$ is orthogonal ($|\\det(Q)| = 1$) and $R$ is upper triangular with positive diagonal, $R_{{11}} R_{{22}} R_{{33}} = |\\det(A)|$.\n"
        f"Evaluating the determinant gives {det_val}."
    )
    return make_spec(stem, det_val, chk, sol, 0, "det+numpy_qr")


# ---------- 5. x_random_variables ----------

def build_random_variables(level: int, variant: int, rng: random.Random):
    if level == 0:
        if variant == 0:
            d = rng.choice([4, 6, 8, 10, 12])
            k = rng.randint(2, 6)
            val = F(k * (d + 1), 2)
            # Check by single die expectation * k
            chk = k * sum(range(1, d + 1)) / d
            dp = 0 if val.denominator == 1 else 1
            stem = f"Roll {k} fair {d}-sided dice (numbered $1$ to ${d}$). Find the expected sum of the faces."
            sol = (
                f"One fair {d}-sided die has expected value $(1 + {d})/2 = {(d+1)/2:g}$.\n"
                f"By linearity of expectation, the sum of {k} dice has expectation {float(val):g}."
            )
            return make_spec(stem, float(val), chk, sol, dp, "linearity+single_sum")
        if variant == 1:
            n = rng.choice([8, 12, 16, 20])
            step = rng.choice([1, 2])
            if step == 1:
                val = F(n, 4)
                chk = n * (0.5 * (1 - 0.5))
                stem = f"Toss {n} independent fair coins and let $X$ be the total number of heads. What is $\\operatorname{{Var}}(X)$?"
                sol = (
                    f"Each coin indicator has variance $p(1-p) = 1/4$.\n"
                    f"By independence, $\\operatorname{{Var}}(X) = {n}/4 = {float(val):g}$."
                )
                dists = [
                    (float(n), "Uses variance 1 per coin instead of 1/4."),
                    (float(n / 2), "Reports the expected number of heads E[X] = n/2."),
                    (math.sqrt(n / 4), "Reports the standard deviation instead of the variance."),
                    (float(n * n / 4), "Scales variance by n^2 instead of n."),
                ]
            else:
                val = float(n)
                chk = n * 1.0
                stem = f"Toss {n} independent fair coins, scoring $+1$ for heads and $-1$ for tails. What is the variance of the total score?"
                sol = (
                    f"Each toss score $Y_i \\in \\{{-1, +1\\}}$ has $E[Y_i] = 0$ and $\\operatorname{{Var}}(Y_i) = E[Y_i^2] = 1$.\n"
                    f"By independence across {n} tosses, the total variance is {n}."
                )
                dists = [
                    (float(n / 4), "Uses Bernoulli {0,1} variance 1/4 instead of {-1,+1} variance 1."),
                    (0.0, "Reports the expected score E[S] = 0 instead of the variance."),
                    (math.sqrt(n), "Reports the standard deviation instead of the variance."),
                    (float(n * n), "Multiplies single-toss variance by n^2 instead of n."),
                ]
            return make_spec(stem, float(val), chk, sol, 0, "binomial_var+bern_sum", distractors=dists, is_mcq=True)
        N = rng.choice([10, 12, 16, 20, 52])
        K = rng.choice([3, 4]) if N < 52 else 4
        k = rng.randint(2, 5)
        val = F(k * K, N)
        if not is_clean_decimal(val, 3):
            return None
        # Independent check via hypergeometric PMF sum
        chk = sum(j * math.comb(K, j) * math.comb(N - K, k - j) / math.comb(N, k) for j in range(min(k, K) + 1))
        stem = f"Draw {k} cards without replacement from a well-shuffled deck of {N} cards containing {K} aces. Find the expected number of aces drawn."
        sol = (
            f"Each drawn position has marginal probability {K}/{N} of being an ace.\n"
            f"By linearity of expectation, $E[X] = {k} \\cdot ({K}/{N}) = {float(val):.3f}$."
        )
        return make_spec(stem, float(val), chk, sol, 3, "linearity+hypergeom_pmf")

    if level == 1:
        if variant == 0:
            d = rng.choice([4, 6, 8, 10])
            k = rng.randint(2, 5)
            single_var = F(d * d - 1, 12)
            val = k * single_var
            if not is_clean_decimal(val, 2):
                return None
            mu_1 = F(d + 1, 2)
            chk = k * float(sum((F(x) - mu_1) ** 2 for x in range(1, d + 1)) / d)
            dp = 0 if val.denominator == 1 else 2
            stem = f"Roll {k} independent fair {d}-sided dice (numbered $1$ to ${d}$). What is the variance of their sum?"
            sol = (
                f"One fair {d}-sided die has variance $({d}^2 - 1)/12 = {float(single_var):g}$.\n"
                f"By independence, the sum's variance is {k} times {float(single_var):g}, which equals {float(val):g}."
            )
            dists = [
                (float(k * k * single_var), "Multiplies single-die variance by k^2 instead of k."),
                (float(k * d * d / 12), "Uses continuous uniform variance d^2/12 instead of discrete (d^2-1)/12."),
                (float(k * mu_1), "Reports the expected sum instead of the variance."),
                (math.sqrt(float(val)), "Reports the standard deviation instead of the variance."),
            ]
            return make_spec(stem, float(val), chk, sol, dp, "formula+discrete_sum", distractors=dists, is_mcq=True)
        if variant == 1:
            n = rng.randint(2, 5)
            a = rng.choice([2, 3, 4])
            b = rng.randint(1, 9)
            single_var = F(35, 12)
            val = a * a * n * single_var
            if val.denominator != 1:
                return None
            chk = (a ** 2) * n * float(sum((x - 3.5) ** 2 for x in range(1, 7)) / 6)
            stem = f"Let $S$ be the sum of {n} independent fair 6-sided dice, and define $Y = {a}S + {b}$. Find $\\operatorname{{Var}}(Y)$."
            sol = (
                f"One 6-sided die has variance $35/12$, so $\\operatorname{{Var}}(S) = {n}\\cdot 35/12$.\n"
                f"Shifting by $+{b}$ does not affect variance, and scaling multiplies by ${a}^2$: $\\operatorname{{Var}}(Y) = {int(val)}$."
            )
            return make_spec(stem, int(val), chk, sol, 0, "scaling+discrete_sum")
        # Hypergeometric variance
        N = rng.choice([10, 12, 16, 20, 52])
        K = rng.choice([4, 6, 8, 13]) if N >= 20 else rng.choice([4, 5])
        if K >= N:
            return None
        p = F(K, N)
        val = 2 * p * (1 - p) * F(N - 2, N - 1)
        if not is_clean_decimal(val, 3):
            return None
        probs = [F(math.comb(K, j) * math.comb(N - K, 2 - j), math.comb(N, 2)) for j in range(3)]
        ex = sum(j * probs[j] for j in range(3))
        ex2 = sum(j * j * probs[j] for j in range(3))
        chk = float(ex2 - ex * ex)
        stem = f"Draw 2 cards without replacement from a deck of {N} cards containing {K} marked cards. Let $X$ be the number of marked cards drawn. What is $\\operatorname{{Var}}(X)$?"
        sol = (
            f"Here $p = {K}/{N}$, and without-replacement sampling introduces the finite-population factor $({N}-2)/({N}-1)$.\n"
            f"Thus $\\operatorname{{Var}}(X) = 2 p(1-p)\\frac{{{N}-2}}{{{N}-1}} = {float(val):.3f}$."
        )
        dists = [
            (float(2 * p * (1 - p)), "Uses with-replacement binomial variance, omitting the finite-population factor."),
            (float(2 * p), "Reports the expected value E[X] instead of the variance."),
            (float(p * (1 - p)), "Reports the single-draw variance instead of the 2-draw variance."),
            (float(4 * p * (1 - p) * F(N - 2, N - 1)), "Scales by n^2 = 4 instead of n = 2."),
        ]
        return make_spec(stem, float(val), chk, sol, 3, "hypergeom_formula+pmf", distractors=dists, is_mcq=True)

    # Hard
    if variant == 0:
        d, n = rng.choice([(4, 3), (4, 4), (5, 3), (6, 3)])
        val = F(d) * (1 - F(d - 1, d) ** n)
        if not is_clean_decimal(val, 3):
            return None
        outcomes = list(product(range(d), repeat=n))
        chk = sum(len(set(o)) for o in outcomes) / len(outcomes)
        stem = f"Roll a fair {d}-sided die {n} times independently. Find the expected number of distinct faces observed."
        sol = (
            f"For each face, the probability it appears at least once is $1 - ({d-1}/{d})^{n}$.\n"
            f"By linearity over all {d} faces, the expected count is ${d}(1 - ({d-1}/{d})^{n}) = {float(val):.3f}$."
        )
        return make_spec(stem, float(val), chk, sol, 3, "linearity+enum", secondary_skill="sum_product_rules")
    if variant == 1:
        n_d = rng.choice([2, 3])
        n_c = rng.choice([4, 8])
        a = rng.choice([2, 3])
        b = rng.choice([2, 4])
        var_s1 = F(n_d * 35, 12)
        var_s2 = F(n_c, 4)
        val = a * a * var_s1 + b * b * var_s2
        if not is_clean_decimal(val, 2):
            return None
        chk = a * a * float(var_s1) + b * b * float(var_s2)
        dp = 0 if val.denominator == 1 else 2
        stem = f"Let $S_1$ be the sum of {n_d} fair 6-sided dice and $S_2$ be the number of heads in {n_c} fair coin flips, all independent. What is $\\operatorname{{Var}}({a}S_1 - {b}S_2)$?"
        sol = (
            f"Because $S_1$ and $S_2$ are independent, $\\operatorname{{Var}}({a}S_1 - {b}S_2) = {a}^2\\operatorname{{Var}}(S_1) + {b}^2\\operatorname{{Var}}(S_2)$.\n"
            f"With $\\operatorname{{Var}}(S_1) = {float(var_s1):g}$ and $\\operatorname{{Var}}(S_2) = {float(var_s2):g}$, this equals {float(val):g}."
        )
        dists = [
            (float(a * a * var_s1 - b * b * var_s2), "Subtracts the variances instead of adding them for a difference."),
            (float(a * var_s1 + b * var_s2), "Fails to square the linear coefficients a and b."),
            (float(a * a * var_s1 + b * b * var_s2 - 2 * a * b * math.sqrt(float(var_s1 * var_s2))), "Includes a spurious covariance term between independent sums."),
            (float(var_s1 + var_s2), "Ignores the scaling multipliers a and b."),
        ]
        return make_spec(stem, float(val), chk, sol, dp, "var_linearity+direct", distractors=dists, is_mcq=True)
    d = rng.choice([4, 6])
    n = rng.choice([2, 3])
    mean_s = F(n * (d + 1), 2)
    var_s = F(n * (d * d - 1), 12)
    val = var_s + mean_s * mean_s
    if not is_clean_decimal(val, 2):
        return None
    outcomes = list(product(range(1, d + 1), repeat=n))
    chk = sum(sum(o) ** 2 for o in outcomes) / len(outcomes)
    dp = 0 if val.denominator == 1 else 2
    stem = f"Let $S$ be the sum of {n} independent fair {d}-sided dice (numbered $1$ to ${d}$). Find $E[S^2]$."
    sol = (
        f"Use $E[S^2] = \\operatorname{{Var}}(S) + (E[S])^2$, where $E[S] = {float(mean_s):g}$ and $\\operatorname{{Var}}(S) = {float(var_s):g}$.\n"
        f"Adding gives $E[S^2] = {float(val):g}$."
    )
    return make_spec(stem, float(val), chk, sol, dp, "second_moment+enum")


# ---------- 6. sum_product_rules ----------

def build_sum_product(level: int, variant: int, rng: random.Random):
    if level == 0:
        if variant == 0:
            a = rng.randint(4, 9)
            b = rng.randint(5, 10)
            L = rng.randint(3, 4)
            val = a * (b ** (L - 1))
            chk = len(list(product(range(a), *[range(b) for _ in range(L - 1)])))
            stem = f"A system creates access codes of length {L}. The first character has {a} valid symbols, and each of the remaining {L-1} characters has {b} valid symbols (repetition allowed). How many distinct codes exist?"
            sol = (
                f"Apply the product rule across the {L} independent positions.\n"
                f"There are ${a} \\times {b}^{{{L-1}}} = {val}$ codes."
            )
            return make_spec(stem, val, chk, sol, 0, "product_rule+enum")
        if variant == 1:
            k = rng.randint(3, 6)
            l1, l2 = rng.choice([(2, 3), (2, 4), (3, 4)])
            val = (k ** l1) + (k ** l2)
            chk = len(list(product(range(k), repeat=l1))) + len(list(product(range(k), repeat=l2)))
            stem = f"From an alphabet of {k} symbols, how many strings have length either {l1} or {l2} (with repetition allowed)?"
            sol = (
                f"By the product rule there are ${k}^{l1}$ strings of length {l1} and ${k}^{l2}$ strings of length {l2}.\n"
                f"Since the two length sets are disjoint, the sum rule gives ${k}^{l1} + {k}^{l2} = {val}$."
            )
            dists = [
                ((k ** l1) * (k ** l2), "Multiplies the counts of disjoint cases instead of adding them."),
                (k * l1 + k * l2, "Multiplies alphabet size by length instead of raising to the length power."),
                (k ** max(l1, l2), "Counts only the longer length."),
                (k ** (l1 + l2) + 1, "Treats the choice as concatenated length l1+l2."),
            ]
            return make_spec(stem, val, chk, sol, 0, "sum_product+enum", distractors=dists, is_mcq=True)
        # 3-digit numbers with distinct digits ending in even (or odd)
        parity = rng.choice(["even", "odd"])
        if parity == "even":
            # Case last digit = 0: 9 * 8 = 72; Case last digit in {2,4,6,8}: 4 * 8 * 8 = 256
            val = 9 * 8 + 4 * 8 * 8
            chk = sum(1 for n in range(100, 1000) if n % 2 == 0 and len(set(str(n))) == 3)
            sol = (
                "Split into last digit $0$ ($9 \\times 8 = 72$ numbers) and last digit in $\\{2,4,6,8\\}$ ($4 \\times 8 \\times 8 = 256$ numbers).\n"
                f"By the sum rule, the total is $72 + 256 = {val}$."
            )
        else:
            # Last digit in {1,3,5,7,9}: 5 * 8 * 8 = 320
            val = 5 * 8 * 8
            chk = sum(1 for n in range(100, 1000) if n % 2 == 1 and len(set(str(n))) == 3)
            sol = (
                "Choose the last digit from 5 odd digits, the hundreds digit from 8 nonzero remaining digits, and the tens digit from 8 remaining digits.\n"
                f"By the product rule, there are $5 \\times 8 \\times 8 = {val}$ such integers."
            )
        stem = f"How many {parity} 3-digit positive integers (from $100$ to $999$) have all three digits distinct?"
        return make_spec(stem, val, chk, sol, 0, "sum_product+enum")

    if level == 1:
        if variant == 0:
            m = rng.randint(4, 7)
            d = rng.randint(3, 5)
            val = m * d * ((m + d) ** 2)
            total_syms = m + d
            # Verify on explicit alphabet
            letters = range(m)
            digits = range(m, m + d)
            chk = m * d * (total_syms ** 2) if m + d > 10 else sum(
                1 for s in product(range(total_syms), repeat=4) if s[0] < m and s[-1] >= m
            )
            stem = f"How many 4-character identifiers using {m} distinct letters and {d} distinct digits start with a letter and end with a digit (any symbol may repeat in the middle two positions)?"
            sol = (
                f"There are {m} choices for position 1, {m+d} for each middle position, and {d} for position 4.\n"
                f"By the product rule, the count is ${m} \\cdot ({m+d})^2 \\cdot {d} = {val}$."
            )
            dists = [
                (m + d + (m + d) ** 2, "Adds choices across positions instead of multiplying."),
                (2 * m * d * ((m + d) ** 2), "Also includes identifiers starting with a digit and ending with a letter."),
                (m * d, "Counts only the endpoints and ignores the middle two positions."),
                (m * d * (m + d - 2) * (m + d - 3), "Assumes repetition is forbidden in the middle positions."),
            ]
            return make_spec(stem, val, chk, sol, 0, "product_rule+enum", distractors=dists, is_mcq=True)
        if variant == 1:
            L = rng.choice([3, 4])
            val = 9 * (10 ** (L - 1)) - (9 ** L)
            chk = sum(1 for n in range(10 ** (L - 1), 10 ** L) if "0" in str(n))
            stem = f"How many {L}-digit positive integers contain at least one digit $0$?"
            sol = (
                f"There are $9 \\cdot 10^{{{L-1}}}$ total {L}-digit integers, and $9^{L}$ with no $0$ digit.\n"
                f"Subtracting gives $9 \\cdot 10^{{{L-1}}} - 9^{L} = {val}$."
            )
            return make_spec(stem, val, chk, sol, 0, "complement+enum")
        n = rng.randint(6, 11)
        ne = n // 2
        no = n - ne
        val = ne * (ne - 1) + no * (no - 1)
        chk = sum(1 for i in range(1, n + 1) for j in range(1, n + 1) if i != j and (i + j) % 2 == 0)
        stem = f"How many ordered pairs $(i, j)$ with $i, j \\in \\{{1, 2, \\dots, {n}\\}}$ and $i \\neq j$ have an even sum $i + j$?"
        sol = (
            f"An even sum occurs when both numbers are even ({ne} choices) or both are odd ({no} choices).\n"
            f"By the sum and product rules, there are ${ne}({ne-1}) + {no}({no-1}) = {val}$ ordered pairs."
        )
        dists = [
            (ne * ne + no * no, "Includes diagonal pairs with i = j."),
            (val // 2, "Counts unordered pairs instead of ordered pairs."),
            (2 * ne * no, "Counts pairs with an odd sum instead of an even sum."),
            (ne * (ne - 1), "Counts only the both-even case and omits the both-odd case."),
        ]
        return make_spec(stem, val, chk, sol, 0, "sum_product+enum", distractors=dists, is_mcq=True)

    # Hard
    if variant == 0:
        L = 4
        # 4-digit integers divisible by 5 with all digits distinct:
        # last=0: 9*8*7; last=5: 8*8*7
        val = 9 * 8 * 7 + 8 * 8 * 7
        chk = sum(1 for n in range(1000, 10000) if n % 5 == 0 and len(set(str(n))) == 4)
        stem = "How many 4-digit positive integers are divisible by $5$ and have no repeated digits?"
        sol = (
            "Split by the units digit: if it is $0$, there are $9 \\times 8 \\times 7 = 504$ integers; if it is $5$, the leading digit cannot be $0$ or $5$, giving $8 \\times 8 \\times 7 = 448$.\n"
            f"By the sum rule, the total is $504 + 448 = {val}$."
        )
        return make_spec(stem, val, chk, sol, 0, "casework+enum")
    if variant == 1:
        eng = rng.randint(3, 5)
        des = rng.randint(2, 4)
        ana = rng.randint(2, 4)
        total = eng + des + ana
        # Ordered 3-slot panel [Lead, Reviewer, Presenter] where Lead and Presenter cannot BOTH be analysts
        all_ordered = total * (total - 1) * (total - 2)
        both_ana = ana * (ana - 1) * (total - 2)
        val = all_ordered - both_ana
        people = ([0] * eng) + ([1] * des) + ([2] * ana)
        chk = sum(
            1
            for i in range(total)
            for j in range(total)
            for k in range(total)
            if i != j and j != k and i != k and not (people[i] == 2 and people[k] == 2)
        )
        stem = (
            f"A team has {eng} engineers, {des} designers, and {ana} analysts. In how many ways can 3 distinct members be assigned "
            f"to the ordered roles (Lead, Reviewer, Presenter) if Lead and Presenter cannot both be analysts?"
        )
        sol = (
            f"Total ordered 3-member assignments are ${total}\\cdot {total-1}\\cdot {total-2} = {all_ordered}$.\n"
            f"Subtracting the ${ana}\\cdot {ana-1}\\cdot {total-2} = {both_ana}$ cases where both Lead and Presenter are analysts leaves {val}."
        )
        dists = [
            (all_ordered, "Counts all ordered 3-person assignments without subtracting the forbidden analyst pair."),
            (all_ordered - ana * (total - 1) * (total - 2), "Forbids Lead from being an analyst altogether."),
            (val // 6, "Computes unordered 3-person subsets instead of ordered roles."),
            (total ** 3 - (ana ** 2) * total, "Allows the same person to hold multiple roles."),
        ]
        return make_spec(stem, val, chk, sol, 0, "complement+enum", distractors=dists, is_mcq=True)
    # Hard variant 2: expected/count hybrid -> 3 fair 6-sided dice with even sum and at least one 6
    all_even_sum = 108  # half of 216
    no_six_even_sum = sum(1 for a, b, c in product(range(1, 6), repeat=3) if (a + b + c) % 2 == 0)
    val = all_even_sum - no_six_even_sum
    chk = sum(1 for a, b, c in product(range(1, 7), repeat=3) if (a + b + c) % 2 == 0 and 6 in (a, b, c))
    stem = "Three distinct 6-sided dice (red, blue, green) are rolled. How many outcomes have an even sum and show at least one $6$?"
    sol = (
        f"Half of the $6^3 = 216$ outcomes have an even sum ($108$ outcomes).\n"
        f"Excluding the $63$ even-sum outcomes using only digits $1$ to $5$ leaves $108 - 63 = {val}$."
    )
    return make_spec(stem, val, chk, sol, 0, "sum_product+enum", secondary_skill="x_random_variables")


# ---------- 7. probability_inequalities ----------

def build_inequalities(level: int, variant: int, rng: random.Random):
    if level == 0:
        if variant == 0:
            mu = rng.randint(3, 12)
            a = mu * rng.choice([2, 4, 5])
            val = F(mu, a)
            chk = mu / a
            stem = f"A nonnegative random variable $X$ has mean $\\mu = {mu}$. Using Markov's inequality, find the upper bound on $P(X \\ge {a})$."
            sol = (
                f"Markov's inequality states $P(X \\ge a) \\le E[X]/a$ for $X \\ge 0$.\n"
                f"Substituting gives ${mu}/{a} = {float(val):.3f}$."
            )
            return make_spec(stem, float(val), chk, sol, 3, "markov+float")
        if variant == 1:
            mu = rng.randint(10, 40)
            var = rng.choice([4, 9, 16])
            k = rng.choice([2, 4, 5])
            c = int(round(k * math.sqrt(var)))
            val = F(var, c * c)
            chk = var / (c * c)
            stem = f"A random variable $X$ has mean $\\mu = {mu}$ and variance $\\sigma^2 = {var}$. What is Chebyshev's upper bound on $P(|X - {mu}| \\ge {c})$?"
            sol = (
                f"Chebyshev's inequality gives $P(|X - \\mu| \\ge c) \\le \\sigma^2 / c^2$.\n"
                f"Thus the bound is ${var}/{c}^2 = {float(val):.3f}$."
            )
            dists = [
                (math.sqrt(var) / c, "Uses sigma/c instead of sigma^2/c^2."),
                (var / c, "Divides variance by c instead of c^2."),
                (1.0 - float(val), "Reports the lower bound on P(|X - mu| < c) instead of the tail upper bound."),
                (mu / c, "Applies Markov's formula mu/c instead of Chebyshev's inequality."),
            ]
            return make_spec(stem, float(val), chk, sol, 3, "chebyshev+float", distractors=dists, is_mcq=True)
        mu = rng.randint(20, 60)
        sd = rng.choice([2, 3, 4, 5])
        k = rng.choice([2, 4, 5])
        c = k * sd
        val = 1 - F(1, k * k)
        chk = 1.0 - (sd * sd) / (c * c)
        stem = f"A random variable $X$ has mean ${mu}$ and standard deviation ${sd}$. Using Chebyshev's inequality, find the lower bound on $P(|X - {mu}| < {c})$."
        sol = (
            f"The deviation ${c}$ equals ${k}$ standard deviations, so Chebyshev gives $P(|X - \\mu| \\ge {c}) \\le 1/{k}^2$.\n"
            f"Taking the complement gives $P(|X - \\mu| < {c}) \\ge 1 - 1/{k*k} = {float(val):.3f}$."
        )
        return make_spec(stem, float(val), chk, sol, 3, "chebyshev+float")

    if level == 1:
        if variant == 0:
            mu = rng.choice([4, 6, 8])
            var = rng.choice([4, 9, 16])
            a = mu + rng.choice([4, 6, 8])
            markov = F(mu, a)
            cheb = F(var, (a - mu) ** 2)
            if markov == cheb:
                return None
            val = min(markov, cheb)
            looser = max(markov, cheb)
            if not is_clean_decimal(val, 3):
                return None
            chk = min(mu / a, var / ((a - mu) ** 2))
            stem = (
                f"A nonnegative random variable $X$ has mean $\\mu = {mu}$ and variance $\\sigma^2 = {var}$. "
                f"What is the tighter upper bound on $P(X \\ge {a})$ obtained by taking the minimum of Markov's bound and the two-sided Chebyshev bound?"
            )
            sol = (
                f"Markov gives $\\mu/{a} = {float(markov):.3f}$, while Chebyshev on $|X - {mu}| \\ge {a-mu}$ gives ${var}/{a-mu}^2 = {float(cheb):.3f}$.\n"
                f"The tighter upper bound is $\\min({float(markov):.3f}, {float(cheb):.3f}) = {float(val):.3f}$."
            )
            dists = [
                (float(looser), "Reports the looser of the two bounds instead of the tighter minimum."),
                (float(F(var, a * a)), "Divides variance by a^2 instead of (a - mu)^2 in Chebyshev's bound."),
                (float(1 - val), "Reports the complementary probability instead of the upper bound."),
                (math.sqrt(var) / (a - mu), "Uses sigma/(a - mu) without squaring in Chebyshev's bound."),
            ]
            return make_spec(stem, float(val), chk, sol, 3, "markov_cheb+float", distractors=dists, is_mcq=True)
        if variant == 1:
            mu = rng.randint(10, 30)
            var = rng.choice([4, 8, 12, 16])
            n = rng.choice([25, 40, 50, 100])
            eps = rng.choice([1, 2])
            val = F(var, n * eps * eps)
            if not is_clean_decimal(val, 4):
                return None
            chk = (var / n) / (eps ** 2)
            stem = f"Let $\\bar{{X}}_{{{n}}}$ be the sample mean of ${n}$ i.i.d. random variables each with mean ${mu}$ and variance ${var}$. Find Chebyshev's upper bound on $P(|\\bar{{X}}_{{{n}}} - {mu}| \\ge {eps})$."
            sol = (
                f"The sample mean has $\\operatorname{{Var}}(\\bar{{X}}_{{{n}}}) = {var}/{n}$.\n"
                f"Chebyshev's inequality gives $\\frac{{{var}/{n}}}{{{eps}^2}} = {float(val):.4f}$."
            )
            return make_spec(stem, float(val), chk, sol, 4, "chebyshev_mean+float")
        var = rng.choice([4, 9, 16])
        eps = rng.choice([1, 2])
        delta = rng.choice([0.05, 0.1, 0.2])
        den = F(str(delta)) * (eps * eps)
        n_exact = F(var) / den
        val = math.ceil(n_exact)
        chk = math.ceil(var / (delta * eps * eps))
        stem = (
            f"An i.i.d. sequence has mean $\\mu$ and variance $\\sigma^2 = {var}$. Using Chebyshev's inequality, "
            f"what is the minimum sample size $n$ needed to guarantee $P(|\\bar{{X}}_n - \\mu| < {eps}) \\ge {1 - delta:.2f}$?"
        )
        sol = (
            f"Chebyshev requires $\\frac{{\\sigma^2}}{{n\\varepsilon^2}} \\le {delta:g}$, so $n \\ge \\frac{{{var}}}{{{delta:g} \\cdot {eps}^2}} = {float(n_exact):g}$.\n"
            f"Rounding up to an integer gives $n = {val}$."
        )
        dists = [
            (math.ceil(var / ((1 - delta) * eps * eps)), "Uses confidence level 1 - delta instead of tail bound delta in the denominator."),
            (math.ceil(math.sqrt(var) / (delta * eps * eps)), "Uses standard deviation sigma instead of variance sigma^2."),
            (math.ceil(var / (delta * eps)), "Divides by epsilon instead of epsilon^2."),
            (max(1, val // 2), "Halves the required sample size."),
        ]
        return make_spec(stem, val, chk, sol, 0, "ceil_cheb+float", distractors=dists, is_mcq=True)

    # Hard
    if variant == 0:
        mu = rng.choice([4, 5, 6])
        var = rng.choice([4, 9, 16])
        ex2 = mu * mu + var
        a = mu + rng.choice([4, 5, 6])
        markov = F(mu, a)
        cheb = F(var, (a - mu) ** 2)
        if markov == cheb:
            return None
        val = min(markov, cheb)
        if not is_clean_decimal(val, 3):
            return None
        chk = min(mu / a, (ex2 - mu * mu) / ((a - mu) ** 2))
        stem = (
            f"A nonnegative random variable $X$ satisfies $E[X] = {mu}$ and $E[X^2] = {ex2}$. "
            f"Compute the tighter upper bound on $P(X \\ge {a})$ between Markov's inequality and Chebyshev's inequality."
        )
        sol = (
            f"First find $\\operatorname{{Var}}(X) = E[X^2] - (E[X])^2 = {ex2} - {mu**2} = {var}$.\n"
            f"Markov gives ${mu}/{a} = {float(markov):.3f}$ and Chebyshev gives ${var}/{a-mu}^2 = {float(cheb):.3f}$; the tighter bound is {float(val):.3f}."
        )
        return make_spec(stem, float(val), chk, sol, 3, "moment_cheb+markov")
    if variant == 1:
        n = rng.choice([36, 48, 60, 72])
        mean_s = F(n * 7, 2)
        var_s = F(n * 35, 12)
        dev = rng.choice([10, 12, 15])
        a = int(mean_s) + dev
        val = var_s / (dev * dev)
        if not is_clean_decimal(val, 3):
            return None
        chk = (n * 35 / 12) / ((a - 3.5 * n) ** 2)
        stem = f"Let $S$ be the sum of {n} independent fair 6-sided dice. Using Chebyshev's inequality, what is the upper bound on $P(S \\ge {a})$?"
        sol = (
            f"Here $E[S] = {int(mean_s)}$ and $\\operatorname{{Var}}(S) = {n}\\cdot 35/12 = {int(var_s)}$.\n"
            f"Since $S \\ge {a}$ implies $|S - {int(mean_s)}| \\ge {dev}$, Chebyshev gives ${int(var_s)}/{dev}^2 = {float(val):.3f}$."
        )
        dists = [
            (float(var_s / (a * a)), "Divides by a^2 instead of (a - E[S])^2."),
            (float(F(35, 12) / (dev * dev)), "Uses single-die variance instead of multiplying by n."),
            (math.sqrt(float(var_s)) / dev, "Uses standard deviation divided by deviation without squaring."),
            (1.0 - float(val), "Reports the complementary bound instead of the tail bound."),
        ]
        return make_spec(stem, float(val), chk, sol, 3, "cheb_dice+float", distractors=dists, is_mcq=True, secondary_skill="x_random_variables")
    eps = rng.choice([0.05, 0.1])
    delta = rng.choice([0.05, 0.1, 0.2])
    n_exact = F(1, 4) / (F(str(delta)) * (F(str(eps)) ** 2))
    val = math.ceil(n_exact)
    chk = math.ceil(0.25 / (delta * eps * eps))
    stem = (
        f"You estimate an unknown Bernoulli probability $p$ by the sample proportion $\\hat{{p}}_n$ of $n$ i.i.d. trials. "
        f"Using Chebyshev's inequality with the worst-case bound $p(1-p) \\le 1/4$, find the minimum $n$ guaranteeing "
        f"$P(|\\hat{{p}}_n - p| \\ge {eps:g}) \\le {delta:g}$."
    )
    sol = (
        f"Since $\\operatorname{{Var}}(\\hat{{p}}_n) = p(1-p)/n \\le 1/(4n)$, Chebyshev requires $1/(4n\\varepsilon^2) \\le {delta:g}$.\n"
        f"Thus $n \\ge 1/(4 \\cdot {delta:g} \\cdot {eps:g}^2) = {float(n_exact):g}$, giving $n = {val}$."
    )
    return make_spec(stem, val, chk, sol, 0, "bern_cheb+float")


# ---------- 8. generating_functions ----------

def build_generating_functions(level: int, variant: int, rng: random.Random):
    if level == 0:
        if variant == 0:
            a = rng.randint(2, 4)
            b = rng.randint(2, 4)
            k = rng.randint(3, min(6, 2 * a + b - 1))
            p = poly_mul(poly_pow([1, 1, 1], a), poly_pow([1, 1], b))
            val = p[k]
            chk = sum(
                math.comb(a, j2 + j1) * math.comb(j2 + j1, j2) * math.comb(b, k - j1 - 2 * j2)
                for j2 in range(a + 1)
                for j1 in range(a - j2 + 1)
                if 0 <= k - j1 - 2 * j2 <= b
            )
            stem = f"Find the coefficient of $x^{k}$ in the expansion of $(1 + x + x^2)^{a}(1 + x)^{b}$."
            sol = (
                f"Expand each factor or convolve the polynomial coefficients up to degree {k}.\n"
                f"Extracting $[x^{k}]$ gives {val}."
            )
            return make_spec(stem, val, chk, sol, 0, "poly_mul+comb_sum")
        if variant == 1:
            N = rng.randint(6, 12)
            # Coin change with {1, 2, 5}
            dp = [0] * (N + 1)
            dp[0] = 1
            for coin in (1, 2, 5):
                for s in range(coin, N + 1):
                    dp[s] += dp[s - coin]
            val = dp[N]
            chk = sum(1 for c5 in range(N // 5 + 1) for c2 in range((N - 5 * c5) // 2 + 1))
            # Ordered compositions count as distractor
            comp = [0] * (N + 1)
            comp[0] = 1
            for s in range(1, N + 1):
                comp[s] = sum(comp[s - c] for c in (1, 2, 5) if s >= c)
            no_5 = N // 2 + 1
            stem = f"In how many ways can you make change for {N} cents using unlimited coins of denominations 1, 2, and 5 cents (order does not matter)?"
            sol = (
                f"This count is $[x^{{{N}}}] \\frac{{1}}{{(1-x)(1-x^2)(1-x^5)}}$.\n"
                f"Enumerating the number of 5-cent and 2-cent coins gives {val} ways."
            )
            dists = [
                (comp[N], "Counts ordered sequences (compositions) instead of unordered coin multisets."),
                (no_5, "Omits the 5-cent coin and uses only 1-cent and 2-cent coins."),
                (dp[N - 1], "Computes the number of ways for N - 1 cents instead of N cents."),
                (val + 2, "Double-counts two coin combinations."),
            ]
            return make_spec(stem, val, chk, sol, 0, "dp+enumeration", distractors=dists, is_mcq=True)
        m = rng.randint(3, 5)
        k = rng.randint(4, 8)
        val = math.comb(k + m - 1, m - 1)
        poly = [1] * (k + 1)
        chk = poly_pow(poly, m)[k]
        stem = f"Find the coefficient of $x^{k}$ in $(1 - x)^{{-{m}}}$."
        sol = (
            f"By the negative binomial series, $[x^k](1-x)^{{-m}} = \\binom{{k + m - 1}}{{m - 1}}$.\n"
            f"Evaluating $\\binom{{{k + m - 1}}}{{{m - 1}}}$ gives {val}."
        )
        return make_spec(stem, val, chk, sol, 0, "neg_binom+poly_pow")

    if level == 1:
        if variant == 0:
            a = rng.randint(3, 5)
            m = rng.randint(3, 4)
            k = rng.randint(a + 1, a + 5)
            val = math.comb(k + m - 1, m - 1) - math.comb(k - a + m - 1, m - 1)
            p_trunc = [1] * (k + 1)
            factor = [1] + [0] * (a - 1) + [-1]
            chk = poly_mul(factor, poly_pow(p_trunc, m))[k]
            stem = f"What is the coefficient of $x^{k}$ in $\\frac{{1 - x^{a}}}{{(1 - x)^{m}}}$?"
            sol = (
                f"Split as $[x^{k}](1-x)^{{-{m}}} - [x^{{{k-a}}}](1-x)^{{-{m}}}$.\n"
                f"This equals $\\binom{{{k+m-1}}}{{{m-1}}} - \\binom{{{k-a+m-1}}}{{{m-1}}} = {val}$."
            )
            dists = [
                (math.comb(k + m - 1, m - 1), "Ignores the (1 - x^a) numerator term."),
                (math.comb(k + m - 1, m - 1) + math.comb(k - a + m - 1, m - 1), "Adds the shifted binomial coefficient instead of subtracting it."),
                (math.comb(k + m - 2, m - 2) - math.comb(k - a + m - 2, m - 2), "Uses m - 2 instead of m - 1 in the negative binomial formula."),
                (math.comb(k + m - 1, m - 1) - math.comb(k - a + m - 2, m - 1), "Miscomputes the exponent shift in the subtracted term."),
            ]
            return make_spec(stem, val, chk, sol, 0, "neg_binom+poly_mul", distractors=dists, is_mcq=True)
        if variant == 1:
            N = rng.randint(14, 24)
            coins = rng.choice([(1, 5, 10), (2, 3, 5)])
            dp = [0] * (N + 1)
            dp[0] = 1
            for c in coins:
                for s in range(c, N + 1):
                    dp[s] += dp[s - c]
            val = dp[N]
            chk = sum(
                1
                for c3 in range(N // coins[2] + 1)
                for c2 in range((N - coins[2] * c3) // coins[1] + 1)
                if (N - coins[2] * c3 - coins[1] * c2) % coins[0] == 0
            )
            stem = f"How many ways can you make {N} cents using unlimited coins of denominations {coins[0]}, {coins[1]}, and {coins[2]} cents (order does not matter)?"
            sol = (
                f"Compute $[x^{{{N}}}] \\frac{{1}}{{(1-x^{coins[0]})(1-x^{coins[1]})(1-x^{coins[2]})}}$.\n"
                f"Iterating over multiples of {coins[2]} and {coins[1]} yields {val} ways."
            )
            return make_spec(stem, val, chk, sol, 0, "dp+enumeration")
        m = rng.randint(3, 4)
        k = rng.randint(m + 2, 3 * m + 1)
        poly = [0, 1, 1, 1, 1]
        val = poly_pow(poly, m)[k]
        chk = sum(1 for tup in product((1, 2, 3, 4), repeat=m) if sum(tup) == k)
        allow_zero = poly_pow([1, 1, 1, 1], m)[k] if k < len(poly_pow([1, 1, 1, 1], m)) else 0
        unbounded = math.comb(k - 1, m - 1)
        stem = f"Find the coefficient of $x^{k}$ in $(x + x^2 + x^3 + x^4)^{m}$."
        sol = (
            f"Factor out $x^{m}$ to get $[x^{{{k-m}}}](1 - x^4)^{m} (1 - x)^{{-{m}}}$.\n"
            f"Inclusion-exclusion gives $\\sum_{{j\\ge 0}} (-1)^j \\binom{{{m}}}{{j}} \\binom{{{k} - 4j - 1}}{{{m-1}}} = {val}$."
        )
        dists = [
            (unbounded, "Forgets the upper degree limit 4 and uses stars-and-bars C(k-1, m-1)."),
            (allow_zero, "Includes the constant term 1 (allowing 0 in each factor)."),
            (poly_pow(poly, m)[k - 1], "Computes the coefficient of x^(k-1) instead of x^k."),
            (sum(1 for a in range(1, 5) for b in range(a, 5) for c in range(b, 5) if a + b + c == k) if m == 3 else val + 3, "Counts unordered partitions instead of ordered expansions."),
        ]
        return make_spec(stem, val, chk, sol, 0, "poly_pow+enum", distractors=dists, is_mcq=True)

    # Hard
    if variant == 0:
        N = rng.randint(15, 25)
        dp = [0] * (N + 1)
        dp[0] = 1
        for c in (1, 2, 5):
            for s in range(c, N + 1):
                dp[s] += dp[s - c]
        val = dp[N] + dp[N - 10]
        chk = sum(
            1
            for c10 in (0, 1)
            for c5 in range((N - 10 * c10) // 5 + 1)
            for c2 in range((N - 10 * c10 - 5 * c5) // 2 + 1)
        )
        stem = f"In how many ways can you make {N} cents using 1, 2, 5, and 10-cent coins if you may use at most one 10-cent coin?"
        sol = (
            f"The generating function is $\\frac{{1 + x^{{10}}}}{{(1-x)(1-x^2)(1-x^5)}}$.\n"
            f"Adding the ways with zero 10-cent coins ({dp[N]}) and one 10-cent coin ({dp[N-10]}) gives {val}."
        )
        return make_spec(stem, val, chk, sol, 0, "gf_split+enum")
    if variant == 1:
        a = rng.randint(2, 4)
        b = rng.randint(1, 3)
        if a == b:
            b = a + 1
        k = rng.randint(3, 5)
        val = sum((a ** j) * (b ** (k - j)) for j in range(k + 1))
        chk = (a ** (k + 1) - b ** (k + 1)) // (a - b)
        stem = f"What is the coefficient of $x^{k}$ in $\\frac{{1}}{{(1 - {a}x)(1 - {b}x)}}$?"
        sol = (
            f"Multiply the geometric series $\\sum ({a}x)^j$ and $\\sum ({b}x)^m$, giving $\\sum_{{j=0}}^{k} {a}^j {b}^{{{k}-j}}$.\n"
            f"By the geometric sum formula, this equals $({a}^{{{k+1}}} - {b}^{{{k+1}}})/({a}-{b}) = {val}$."
        )
        dists = [
            (a ** k + b ** k, "Adds a^k + b^k from partial fractions without the fraction weights."),
            ((a + b) ** k, "Confuses the product with 1/(1 - (a+b)x)."),
            ((a ** k - b ** k) // (a - b), "Uses exponent k instead of k + 1 in the geometric formula."),
            (a ** k - b ** k, "Omits the division by (a - b) in the geometric sum."),
        ]
        return make_spec(stem, val, chk, sol, 0, "conv+partial_frac", distractors=dists, is_mcq=True)
    u1, u2, u3 = rng.randint(2, 4), rng.randint(2, 4), rng.randint(2, 4)
    k = rng.randint(4, u1 + u2 + u3 - 1)
    p = poly_mul(poly_mul([1] * (u1 + 1), [1] * (u2 + 1)), [1] * (u3 + 1))
    val = p[k]
    chk = sum(1 for x1 in range(u1 + 1) for x2 in range(u2 + 1) for x3 in range(u3 + 1) if x1 + x2 + x3 == k)
    stem = f"Find the number of integer solutions to $x_1 + x_2 + x_3 = {k}$ with $0 \\le x_1 \\le {u1}$, $0 \\le x_2 \\le {u2}$, and $0 \\le x_3 \\le {u3}$."
    sol = (
        f"This equals $[x^{k}](1-x^{u1+1})(1-x^{u2+1})(1-x^{u3+1})(1-x)^{{-3}}$.\n"
        f"Expanding the polynomial product gives {val} solutions."
    )
    return make_spec(stem, val, chk, sol, 0, "poly_mul+enum")


# ---------- 9. linear_homogeneous_recurrences ----------

def build_recurrences(level: int, variant: int, rng: random.Random):
    if level == 0:
        if variant == 0:
            r1 = rng.choice([-2, 2, 3])
            r2 = rng.choice([-1, 1, 2])
            if r1 == r2:
                r2 = -r1
            p = r1 + r2
            q = -r1 * r2
            A = rng.randint(1, 3)
            B = rng.randint(-2, 3) or 1
            a0 = A + B
            a1 = A * r1 + B * r2
            n = rng.randint(4, 6)
            seq = [a0, a1]
            for _ in range(2, n + 1):
                seq.append(p * seq[-1] + q * seq[-2])
            val = seq[n]
            chk = A * (r1 ** n) + B * (r2 ** n)
            stem = f"A sequence satisfies $a_n = {p}a_{{n-1}} {q:+d}a_{{n-2}}$ for $n \\ge 2$, with $a_0 = {a0}$ and $a_1 = {a1}$. Find $a_{n}$."
            sol = (
                f"Iterating the recurrence from $a_0 = {a0}, a_1 = {a1}$ produces the terms up to $n = {n}$.\n"
                f"Equivalently, with characteristic roots ${r1}, {r2}$, $a_{n} = {val}$."
            )
            return make_spec(stem, val, chk, sol, 0, "iter+closed_form")
        if variant == 1:
            r1 = rng.choice([3, 4])
            r2 = rng.choice([-2, -1, 1, 2])
            p = r1 + r2
            q = -r1 * r2
            A = rng.randint(1, 4)
            B = rng.randint(-3, 3) or 1
            a0 = A + B
            a1 = A * r1 + B * r2
            chk = F(a1 - r2 * a0, r1 - r2)
            stem = (
                f"The recurrence $a_n = {p}a_{{n-1}} {q:+d}a_{{n-2}}$ ($a_0 = {a0}, a_1 = {a1}$) has closed form $a_n = A({r1})^n + B({r2})^n$. "
                f"What is the coefficient $A$?"
            )
            sol = (
                f"Substitute $n=0$ and $n=1$: $A + B = {a0}$ and ${r1}A + ({r2})B = {a1}$.\n"
                f"Eliminating $B$ gives $A = ({a1} - ({r2})({a0}))/({r1} - ({r2})) = {A}$."
            )
            dists = [
                (B, "Reports the coefficient B of the second root instead of A."),
                (-A, "Reverses the sign of A."),
                (float(F(a1 - r1 * a0, r1 - r2)) if False else a0 - A + 1, "Uses wrong combination when solving the 2x2 system."),
                (a0 + a1, "Adds initial conditions instead of solving the linear system."),
            ]
            if len({A, B, -A, a0 + a1}) < 4:
                return None
            return make_spec(stem, A, float(chk), sol, 0, "system+closed_form", distractors=dists, is_mcq=True)
        r = rng.choice([2, 3])
        c1 = rng.randint(1, 3)
        c2 = rng.choice([-2, -1, 1, 2])
        a0 = c1
        a1 = (c1 + c2) * r
        n = rng.randint(4, 6)
        seq = [a0, a1]
        for _ in range(2, n + 1):
            seq.append(2 * r * seq[-1] - (r * r) * seq[-2])
        val = seq[n]
        chk = (c1 + c2 * n) * (r ** n)
        stem = f"Given $a_n = {2*r}a_{{n-1}} - {r*r}a_{{n-2}}$ with $a_0 = {a0}$ and $a_1 = {a1}$, find $a_{n}$."
        sol = (
            f"The characteristic polynomial $(t - {r})^2 = 0$ has repeated root $r = {r}$, so $a_n = (C_1 + C_2 n){r}^n$.\n"
            f"Solving $C_1 = {c1}, C_2 = {c2}$ gives $a_{n} = ({c1} + {c2*n})\\cdot {r}^{n} = {val}$."
        )
        return make_spec(stem, val, chk, sol, 0, "iter+repeated_root")

    if level == 1:
        if variant == 0:
            r = rng.choice([2, 3, 4])
            c1 = rng.randint(1, 4)
            c2 = rng.choice([-3, -2, 2, 3])
            a0 = c1
            a1 = (c1 + c2) * r
            chk = F(a1, r) - a0
            stem = (
                f"The recurrence $a_n = {2*r}a_{{n-1}} - {r*r}a_{{n-2}}$ with $a_0 = {a0}, a_1 = {a1}$ has closed form $a_n = (C_1 + C_2 n){r}^n$. "
                f"What is $C_2$?"
            )
            sol = (
                f"Setting $n = 0$ gives $C_1 = a_0 = {a0}$.\n"
                f"Setting $n = 1$ gives $({a0} + C_2){r} = {a1}$, so $C_2 = {a1}/{r} - {a0} = {c2}$."
            )
            dists = [
                (c1, "Reports C_1 instead of C_2."),
                (a1 - a0, "Forgets to divide a_1 by the repeated root r."),
                (-c2, "Reverses the sign of C_2."),
                (c2 * r, "Reports r * C_2 instead of C_2."),
            ]
            if len({c2, c1, a1 - a0, -c2, c2 * r}) < 4:
                return None
            return make_spec(stem, c2, float(chk), sol, 0, "formula+direct", distractors=dists, is_mcq=True)
        if variant == 1:
            r1 = rng.choice([3, 4])
            r2 = rng.choice([-2, -1, 1, 2])
            p, q = r1 + r2, -r1 * r2
            A = rng.randint(1, 3)
            B = rng.choice([-2, -1, 1, 2])
            a0 = A + B
            a1 = A * r1 + B * r2
            n = rng.choice([6, 7])
            seq = [a0, a1]
            for _ in range(2, n + 1):
                seq.append(p * seq[-1] + q * seq[-2])
            val = seq[n]
            chk = A * (r1 ** n) + B * (r2 ** n)
            stem = f"Let $a_n = {p}a_{{n-1}} {q:+d}a_{{n-2}}$ with $a_0 = {a0}$ and $a_1 = {a1}$. Compute $a_{n}$."
            sol = (
                f"Factoring $t^2 - ({p})t - ({q}) = (t - ({r1}))(t - ({r2}))$ yields $a_n = {A}({r1})^n {B:+d}({r2})^n$.\n"
                f"Evaluating at $n = {n}$ gives $a_{n} = {val}$."
            )
            return make_spec(stem, val, chk, sol, 0, "iter+closed_form")
        r1 = rng.choice([3, 4])
        r2 = rng.choice([-1, 1, 2])
        p, q = r1 + r2, -r1 * r2
        A = rng.randint(1, 2)
        B = rng.choice([-2, -1, 1, 2])
        a0 = A + B
        a1 = A * r1 + B * r2
        n = 5
        val = A * (r1 ** n) + B * (r2 ** n)
        seq = [a0, a1]
        for _ in range(2, n + 1):
            seq.append(p * seq[-1] + q * seq[-2])
        chk = seq[n]
        stem = f"Find $a_5$ for the recurrence $a_n = {p}a_{{n-1}} {q:+d}a_{{n-2}}$ starting from $a_0 = {a0}$ and $a_1 = {a1}$."
        sol = (
            f"The characteristic roots are ${r1}$ and ${r2}$, giving $a_n = {A}({r1})^n {B:+d}({r2})^n$.\n"
            f"At $n = 5$, $a_5 = {val}$."
        )
        dists = [
            (A * (r1 ** 4) + B * (r2 ** 4), "Evaluates at n = 4 instead of n = 5 (off-by-one index)."),
            (B * (r1 ** n) + A * (r2 ** n), "Swaps the coefficients A and B."),
            (A * (r1 ** n) - B * (r2 ** n), "Flips the sign of the B r_2^n term."),
            (A * ((-r1) ** n) + B * ((-r2) ** n), "Uses the negatives of the characteristic roots."),
        ]
        return make_spec(stem, val, chk, sol, 0, "closed_form+iter", distractors=dists, is_mcq=True)

    # Hard
    if variant == 0:
        r1 = rng.choice([2, 3])
        r2 = rng.choice([-2, -1, 1])
        if r1 == abs(r2):
            r1 = 3
        p, q = r1 + r2, -r1 * r2
        A = rng.randint(1, 3)
        B = rng.choice([-2, -1, 1, 2])
        seq = [A * (r1 ** k) + B * (r2 ** k) for k in range(7)]
        if seq[2] * seq[0] - seq[1] * seq[1] == 0:
            return None
        sol_pq = gauss_solve([[seq[1], seq[0]], [seq[2], seq[1]]], [seq[2], seq[3]])
        if sol_pq[0] != p or sol_pq[1] != q:
            return None
        val = seq[6]
        s2 = [seq[0], seq[1]]
        for _ in range(2, 7):
            s2.append(int(sol_pq[0]) * s2[-1] + int(sol_pq[1]) * s2[-2])
        chk = s2[6]
        stem = (
            f"A second-order linear homogeneous recurrence $a_n = p a_{{n-1}} + q a_{{n-2}}$ has first four terms "
            f"$a_0 = {seq[0]}, a_1 = {seq[1]}, a_2 = {seq[2]}, a_3 = {seq[3]}$. Find $a_6$."
        )
        sol = (
            f"Solve $a_2 = p a_1 + q a_0$ and $a_3 = p a_2 + q a_1$ to get $p = {p}$ and $q = {q}$.\n"
            f"Extending the recurrence gives $a_4 = {seq[4]}, a_5 = {seq[5]}, a_6 = {val}$."
        )
        return make_spec(stem, val, chk, sol, 0, "gauss+iter")
    if variant == 1:
        r1 = rng.choice([3, 4, 5])
        r2 = rng.choice([-2, -1, 1, 2])
        p, q = r1 + r2, -r1 * r2
        A = rng.randint(1, 3)
        B = rng.choice([-2, -1, 1, 2])
        a0, a1 = A + B, A * r1 + B * r2
        s = [a0, a1]
        for _ in range(2, 26):
            s.append(p * s[-1] + q * s[-2])
        chk = s[-1] / s[-2]
        stem = (
            f"For the recurrence $a_n = {p}a_{{n-1}} {q:+d}a_{{n-2}}$ with $a_0 = {a0}, a_1 = {a1}$, "
            f"what is the limiting ratio $\\lim_{{n\\to\\infty}} \\frac{{a_{{n+1}}}}{{a_n}}$?"
        )
        sol = (
            f"The characteristic roots are $r_1 = {r1}$ and $r_2 = {r2}$ with $A = {A} \\neq 0$.\n"
            f"Since $|{r1}| > |{r2}|$, the dominant root governs the asymptotics, giving ratio {r1}."
        )
        dists = [
            (r2, "Reports the subdominant root r_2 instead of the dominant root r_1."),
            (-r1, "Uses the wrong sign when solving the characteristic polynomial."),
            (p, "Reports the first coefficient p = r_1 + r_2 instead of the dominant root."),
            (abs(q), "Reports |q| = |r_1 r_2| instead of r_1."),
        ]
        return make_spec(stem, r1, chk, sol, 0, "dominant_root+asymptotic", distractors=dists, is_mcq=True)
    # Complex roots: a_n = 2 a_{n-1} - 2 a_{n-2} (roots 1 +/- i)
    a0 = rng.randint(1, 4)
    a1 = rng.randint(1, 5)
    n = rng.choice([6, 8])
    seq = [a0, a1]
    for _ in range(2, n + 1):
        seq.append(2 * seq[-1] - 2 * seq[-2])
    val = seq[n]
    r_c1, r_c2 = 1 + 1j, 1 - 1j
    A_c = (a1 - a0 * r_c2) / (r_c1 - r_c2)
    B_c = a0 - A_c
    chk = (A_c * (r_c1 ** n) + B_c * (r_c2 ** n)).real
    stem = f"A sequence satisfies $a_n = 2a_{{n-1}} - 2a_{{n-2}}$ for $n \\ge 2$, with $a_0 = {a0}$ and $a_1 = {a1}$. Find $a_{n}$."
    sol = (
        f"The characteristic equation $t^2 - 2t + 2 = 0$ has roots $1 \\pm i = \\sqrt{{2}}e^{{\\pm i\\pi/4}}$.\n"
        f"Either the polar closed form or direct iteration yields $a_{n} = {val}$."
    )
    return make_spec(stem, val, chk, sol, 0, "iter+complex_closed_form")


# ---------- 10. pigeonhole_principle ----------

def build_pigeonhole(level: int, variant: int, rng: random.Random):
    if level == 0:
        if variant == 0:
            k = rng.randint(5, 15)
            item_name = rng.choice(["sock colors", "card suits", "shipping zones", "server shards", "hash buckets"])
            val = k + 1
            chk = k * (2 - 1) + 1
            stem = f"Items are categorized into {k} distinct {item_name} (with plenty of each). What is the minimum number of items you must pick to guarantee at least 2 share the same category?"
            sol = (
                f"With {k} categories (pigeonholes), picking {k} items could place one in each category.\n"
                f"The ({k}+1)-th item forces a repeat, so the minimum count is {val}."
            )
            return make_spec(stem, val, chk, sol, 0, "pigeonhole+adversary", unit_hint="items")
        if variant == 1:
            k = rng.randint(4, 9)
            m = rng.randint(3, 6)
            val = k * (m - 1) + 1
            chk = (m - 1) * k + 1
            stem = f"Suppose objects fall into {k} distinct bins. What is the minimum number of objects required to guarantee that at least one bin holds {m} or more objects?"
            sol = (
                f"In the worst case without {m} in one bin, each of the {k} bins holds {m-1} objects, totaling {k*(m-1)}.\n"
                f"Adding one more object forces at least {m} in some bin, giving {val}."
            )
            dists = [
                (k * m + 1, "Uses m instead of m - 1 in the worst-case bound k(m - 1) + 1."),
                (k * (m - 1), "Reports the maximum without a collision instead of adding 1."),
                ((k - 1) * (m - 1) + 1, "Subtracts 1 from the number of bins k."),
                (k + m, "Adds k and m instead of multiplying k by m - 1."),
            ]
            return make_spec(stem, val, chk, sol, 0, "pigeonhole+adversary", distractors=dists, is_mcq=True)
        k = rng.randint(6, 13)
        m = rng.randint(3, 5)
        val = k * (m - 1) + 1
        chk = sum([m - 1] * k) + 1
        stem = f"How many integers must be chosen to guarantee that at least {m} of them leave the same remainder when divided by {k}?"
        sol = (
            f"There are {k} possible remainders modulo {k}.\n"
            f"By the generalized pigeonhole principle, the minimum count is {k}({m}-1) + 1 = {val}."
        )
        return make_spec(stem, val, chk, sol, 0, "pigeonhole+mod_buckets", unit_hint="integers")

    if level == 1:
        if variant == 0:
            n = rng.randint(8, 25)
            val = n + 1
            chk = len([i for i in range(1, n + 1)]) + 1
            stem = f"What is the minimum number of integers that must be chosen from $\\{{1, 2, \\dots, {2*n}\\}}$ to guarantee that two chosen numbers sum to ${2*n + 1}$?"
            sol = (
                f"Partition $\\{{1, \\dots, {2*n}\\}}$ into {n} complementary pairs $\\{{1, {2*n}\\}}, \\{{2, {2*n-1}\\}}, \\dots, \\{{{n}, {n+1}\\}}$.\n"
                f"Picking {n+1} integers forces two from the same pair, which sum to ${2*n+1}$."
            )
            dists = [
                (n, "Counts the number of pairs n without adding 1 to force a repeat."),
                (n + 2, "Adds an extra element beyond the n + 1 threshold."),
                (2 * n, "Reports the size of the entire set."),
                (n - 1, "Subtracts 1 instead of adding 1 to n."),
            ]
            return make_spec(stem, val, chk, sol, 0, "pairing+adversary", distractors=dists, is_mcq=True)
        if variant == 1:
            n = rng.randint(10, 30)
            val = n + 1
            odd_parts = len({x // (x & -x) for x in range(1, 2 * n + 1)})
            stem = f"What is the minimum number of integers that must be selected from $\\{{1, 2, \\dots, {2*n}\\}}$ to guarantee that one selected integer divides another?"
            sol = (
                f"Write every integer as $2^k m$ with $m$ odd; there are {n} odd parts in $\\{{1, 3, \\dots, {2*n-1}\\}}$.\n"
                f"Choosing {n+1} integers forces two to share the same odd part $m$, so the smaller divides the larger."
            )
            return make_spec(stem, val, odd_parts + 1, sol, 0, "odd_parts+pigeonhole", unit_hint="integers")
        k = rng.randint(3, 6)
        holes = k * k
        val = holes + 1
        chk = holes + 1
        stem = (
            f"A unit square $[0, 1]^2$ is partitioned into ${k} \\times {k}$ congruent sub-squares of side $1/{k}$. "
            f"What is the minimum number of points that must be placed in the unit square to guarantee that at least two points lie in the same sub-square (distance at most $\\sqrt{{2}}/{k}$)?"
        )
        sol = (
            f"There are ${k}^2 = {holes}$ sub-squares acting as pigeonholes.\n"
            f"By the pigeonhole principle, placing ${holes} + 1 = {val}$ points forces two into the same sub-square."
        )
        dists = [
            (holes, "Reports the number of sub-squares k^2 without adding 1."),
            (k + 1, "Uses grid dimension k instead of k^2 sub-squares."),
            (2 * holes + 1, "Doubles the sub-square count unnecessarily."),
            (holes - 1, "Subtracts 1 from k^2 instead of adding 1."),
        ]
        return make_spec(stem, val, chk, sol, 0, "grid_pigeonhole+area", distractors=dists, is_mcq=True)

    # Hard
    if variant == 0:
        t1, t2, t3 = rng.randint(3, 6), rng.randint(4, 7), rng.randint(3, 6)
        val = (t1 - 1) + (t2 - 1) + (t3 - 1) + 1
        chk = t1 + t2 + t3 - 2
        stem = (
            f"A bin contains plenty of red, blue, and green marbles. What is the minimum number of marbles you must draw "
            f"to guarantee at least {t1} red marbles, OR at least {t2} blue marbles, OR at least {t3} green marbles?"
        )
        sol = (
            f"The worst-case draw that avoids all three thresholds takes {t1-1} red, {t2-1} blue, and {t3-1} green marbles.\n"
            f"One additional marble forces one threshold to be met, giving $({t1}-1)+({t2}-1)+({t3}-1)+1 = {val}$."
        )
        return make_spec(stem, val, chk, sol, 0, "unequal_pigeonhole+adversary", unit_hint="marbles")
    if variant == 1:
        r = rng.randint(3, 5)
        t = rng.randint(3, 5)
        m = rng.randint(3, 5)
        buckets = r * t
        val = buckets * (m - 1) + 1
        chk = r * t * (m - 1) + 1
        stem = (
            f"Events are scheduled across {r} rooms and {t} time slots. What is the minimum number of events needed "
            f"to guarantee that at least {m} events are assigned to the exact same (room, time slot) pair?"
        )
        sol = (
            f"By the product rule there are ${r} \\times {t} = {buckets}$ (room, time slot) pigeonholes.\n"
            f"To force {m} in one hole requires ${buckets}({m}-1) + 1 = {val}$ events."
        )
        dists = [
            ((r + t) * (m - 1) + 1, "Adds r and t instead of multiplying them to count (room, slot) pairs."),
            (buckets * m + 1, "Multiplies by m instead of m - 1."),
            (buckets * (m - 1), "Forgets to add 1 to the worst-case non-collision count."),
            ((buckets - 1) * (m - 1) + 1, "Subtracts 1 from the number of buckets."),
        ]
        return make_spec(stem, val, chk, sol, 0, "product_pigeonhole+direct", distractors=dists, is_mcq=True, secondary_skill="sum_product_rules")
    # Hard variant 2: minimum picks from {1..N} forcing two elements with |x - y| = d
    d = rng.choice([3, 4])
    N = rng.randint(15, 25)
    max_avoid = 0
    for rem in range(d):
        cnt = len([x for x in range(1, N + 1) if x % d == rem])
        max_avoid += (cnt + 1) // 2
    val = max_avoid + 1
    # Verify via explicit alternating independent set construction in each mod-d chain
    picked = set()
    for rem in range(d):
        chain = [x for x in range(1, N + 1) if x % d == rem]
        for idx in range(0, len(chain), 2):
            picked.add(chain[idx])
    chk = len(picked) + 1
    stem = (
        f"What is the minimum number of integers that must be chosen from $\\{{1, 2, \\dots, {N}\\}}$ "
        f"to guarantee that two chosen integers differ by exactly {d}?"
    )
    sol = (
        f"Split $\\{{1, \\dots, {N}\\}}$ into {d} arithmetic progressions modulo {d}; in a chain of length $L$, at most $\\lceil L/2 \\rceil$ elements can be picked without adjacent differences of {d}.\n"
        f"Summing $\\lceil L/2 \\rceil$ across all {d} chains gives a maximum avoiding set of size {max_avoid}, so {val} guarantees a difference-{d} pair."
    )
    return make_spec(stem, val, chk, sol, 0, "chain_pairing+explicit_set", unit_hint="integers")


# ---------- 11. convex_functions ----------

def build_convex_functions(level: int, variant: int, rng: random.Random):
    if level == 0:
        if variant == 0:
            a = rng.randint(2, 5)
            b = rng.randint(-6, 6) or 2
            c = rng.randint(-5, 5) or 1
            x0 = rng.randint(-3, 4)
            val = 12 * a * (x0 ** 2) + 2 * b
            h = 1e-4
            f = lambda x: a * (x ** 4) + b * (x ** 2) + c * x
            chk = (f(x0 + h) - 2 * f(x0) + f(x0 - h)) / (h * h)
            stem = f"Let $f(x) = {a}x^4 {b:+d}x^2 {c:+d}x$. Evaluate the second derivative $f''({x0})$ to check local curvature."
            sol = (
                f"Differentiate twice: $f'(x) = {4*a}x^3 {2*b:+d}x {c:+d}$ and $f''(x) = {12*a}x^2 {2*b:+d}$.\n"
                f"At $x = {x0}$, $f''({x0}) = {val}$."
            )
            return make_spec(stem, val, chk, sol, 0, "analytic_deriv+fd2")
        if variant == 1:
            a = rng.randint(1, 3)
            k = rng.randint(-4, 4) or 2
            b = 3 * a * k
            c = rng.randint(-5, 5)
            # f''(x) = 6ax + 2b = 6a(x + k) >= 0 iff x >= -k
            val = -k
            h = 1e-4
            f = lambda x: a * (x ** 3) + b * (x ** 2) + c * x
            # Check f''(val) = 0 and f''(val + 1) > 0
            f2_at = (f(val + h) - 2 * f(val) + f(val - h)) / (h * h)
            f2_above = (f(val + 1 + h) - 2 * f(val + 1) + f(val + 1 - h)) / (h * h)
            if abs(f2_at) > 1e-4 or f2_above <= 0:
                return None
            stem = f"For $f(x) = {a}x^3 {b:+d}x^2 {c:+d}x$, what is the threshold $x_0$ such that $f$ is convex on $[x_0, \\infty)$?"
            sol = (
                f"A twice-differentiable function is convex where $f''(x) = {6*a}x {2*b:+d} \\ge 0$.\n"
                f"Solving gives $x \\ge {-2*b}/{6*a} = {val}$."
            )
            dists = [
                (k, "Flips the sign when solving 6ax + 2b = 0."),
                (-b / (2 * a), "Uses -b/(2a) instead of -b/(3a)."),
                (-b / (6 * a), "Forgets the factor of 2 in the derivative of bx^2."),
                (-2 * b / (3 * a), "Doubles the threshold incorrectly."),
            ]
            return make_spec(stem, float(val), float(val), sol, 2 if abs(val) != int(abs(val)) else 0, "inflection+fd2", distractors=dists, is_mcq=True)
        a = rng.randint(2, 6)
        b = rng.randint(-4, 4)
        c = rng.randint(-5, 5)
        x1 = rng.randint(-4, 0)
        x2 = x1 + rng.choice([2, 4, 6])
        f = lambda x: a * x * x + b * x + c
        lhs = 0.5 * (f(x1) + f(x2))
        mid = (x1 + x2) // 2
        rhs = f(mid)
        val = lhs - rhs
        chk = a * ((x2 - x1) ** 2) / 4
        if abs(val - round(val)) > 1e-9:
            return None
        stem = f"For the convex function $f(x) = {a}x^2 {b:+d}x {c:+d}$, compute Jensen's midpoint gap $\\frac{{1}}{{2}}f({x1}) + \\frac{{1}}{{2}}f({x2}) - f\\!\\left(\\frac{{{x1}+{x2}}}{{2}}\\right)$."
        sol = (
            f"Evaluate $f({x1}) = {f(x1)}$, $f({x2}) = {f(x2)}$, and $f({mid}) = {rhs}$.\n"
            f"Then $\\frac{{1}}{{2}}({f(x1)} + {f(x2)}) - {rhs} = {int(val)}$."
        )
        return make_spec(stem, int(val), chk, sol, 0, "direct_jensen+quad_identity")

    if level == 1:
        if variant == 0:
            a = rng.choice([1, 2, 4])
            b = a * rng.choice([2, 3])
            val = (b * b) // a
            H_at = np.array([[a, b], [b, val]], dtype=float)
            eigs = np.linalg.eigvalsh(H_at)
            if min(eigs) < -1e-9 or abs(min(eigs)) > 1e-7:
                return None
            q_str = poly_format_linear(a, b, "c") if False else f"{a}x^2 + {2*b}xy + c y^2"
            stem = f"What is the smallest value of $c$ such that $f(x, y) = \\frac{{1}}{{2}}({q_str})$ is convex on $\\mathbb{{R}}^2$?"
            sol = (
                f"The Hessian of $f$ is $H = \\begin{{pmatrix}} {a} & {b} \\\\ {b} & c \\end{{pmatrix}}$.\n"
                f"Positive semidefiniteness with $a = {a} > 0$ requires $ac - b^2 \\ge 0$, so $c \\ge {b}^2/{a} = {val}$."
            )
            dists = [
                (b // a, "Forgets to square b in ac - b^2 >= 0."),
                (-val, "Uses the wrong sign for the threshold."),
                (val / 2, "Halves b^2/a due to the 1/2 factor outside."),
                (a + b, "Uses a trace condition instead of the determinant condition."),
            ]
            return make_spec(stem, val, float(val), sol, 0, "sylvester+eigvalsh", distractors=dists, is_mcq=True)
        if variant == 1:
            a = rng.randint(2, 6)
            c = rng.randint(2, 6)
            b = rng.randint(-3, 3)
            d = rng.randint(-4, 4)
            e = rng.randint(-4, 4)
            H = [[2 * a, 2 * b], [2 * b, 2 * c]]
            val = (2 * a) * (2 * c) - (2 * b) ** 2
            chk = float(np.linalg.det(np.array(H, dtype=float)))
            stem = f"Find the Hessian determinant $\\det(\\nabla^2 f)$ of $f(x, y) = {poly_format_linear(a, b, c)} {d:+d}x {e:+d}y$."
            sol = (
                f"Compute the second partial derivatives: $f_{{xx}} = {2*a}$, $f_{{yy}} = {2*c}$, and $f_{{xy}} = {2*b}$.\n"
                f"Thus $\\det(H) = ({2*a})({2*c}) - ({2*b})^2 = {val}$."
            )
            return make_spec(stem, val, chk, sol, 0, "det+numpy_det")
        # Strong convexity parameter m = lambda_min(H) using Pythagorean 2x2 symmetric matrix
        # Build symmetric integer H = [[h11, h12], [h12, h22]] with integer eigenvalues l1 > l2 > 0
        # Take (3,4,5) rotation: H = Q diag(l1, l2) Q^T scaled by 25? Better: trace = 2t, diff = 2d, off = b -> sqrt(d^2+b^2) integer!
        # Take (d, b, r) in {(3,4,5), (4,3,5)}: eigenvalues are t - r and t + r!
        # Multiply by 2 so f(x,y) = (h11/2)x^2 + h12 xy + (h22/2)y^2 has integer coeffs? Better: make h11, h22 even and h12 integer!
        # Let d_half, b_half, r_half = 3, 4, 5 -> 2*(t - r) and 2*(t + r)!
        d_h, b_h, r_h = rng.choice([(3, 4, 5), (4, 3, 5)])
        t_h = r_h + rng.randint(1, 4)
        a_c = t_h + d_h
        c_c = t_h - d_h
        b_c = b_h
        # f(x,y) = a_c x^2 + 2 b_c xy + c_c y^2 -> H = [[2 a_c, 2 b_c], [2 b_c, 2 c_c]]
        l_min = 2 * (t_h - r_h)
        l_max = 2 * (t_h + r_h)
        H = np.array([[2 * a_c, 2 * b_c], [2 * b_c, 2 * c_c]], dtype=float)
        chk = float(np.min(np.linalg.eigvalsh(H)))
        stem = f"Find the largest strong-convexity constant $m$ (minimum eigenvalue of the Hessian $\\nabla^2 f$) for $f(x, y) = {poly_format_linear(a_c, b_c, c_c)}$."
        sol = (
            f"The Hessian is $H = {mat_latex([[2*a_c, 2*b_c], [2*b_c, 2*c_c]])}$, with trace ${4*t_h}$ and determinant ${l_min * l_max}$.\n"
            f"Solving $\\lambda^2 - {4*t_h}\\lambda + {l_min*l_max} = 0$ gives eigenvalues ${l_min}$ and ${l_max}$, so $m = {l_min}$."
        )
        dists = [
            (l_max, "Reports the largest eigenvalue (smoothness constant) instead of the smallest eigenvalue."),
            (2 * a_c, "Uses the diagonal entry f_xx instead of the minimum eigenvalue."),
            (l_min // 2, "Forgets the factor of 2 in the second derivatives of ax^2 and cy^2."),
            (l_min * l_max, "Reports the Hessian determinant instead of the smallest eigenvalue."),
        ]
        return make_spec(stem, l_min, chk, sol, 0, "char_poly+eigvalsh", distractors=dists, is_mcq=True)

    # Hard
    if variant == 0:
        d_h, b_h, r_h = rng.choice([(3, 4, 5), (4, 3, 5)])
        t_h = r_h + rng.randint(1, 3)
        q11, q22, q12 = t_h + d_h, t_h - d_h, b_h
        l_min, l_max = t_h - r_h, t_h + r_h
        val = F(l_max, l_min)
        if not is_clean_decimal(val, 3):
            return None
        Q = np.array([[q11, q12], [q12, q22]], dtype=float)
        eigs = np.linalg.eigvalsh(Q)
        chk = float(max(eigs) / min(eigs))
        p1, p2 = rng.randint(-4, 4), rng.randint(-4, 4)
        dp = 0 if val.denominator == 1 else 3
        stem = f"For $f(x, y) = \\frac{{1}}{{2}}({poly_format_linear(q11, q12, q22)}) {p1:+d}x {p2:+d}y$, compute the Hessian condition number $\\kappa = \\lambda_{{\\max}}(H)/\\lambda_{{\\min}}(H)$."
        sol = (
            f"The Hessian of $f$ is $H = {mat_latex([[q11, q12], [q12, q22]])}$, whose eigenvalues are ${l_min}$ and ${l_max}$.\n"
            f"Dividing gives $\\kappa = {l_max}/{l_min} = {float(val):g}$."
        )
        return make_spec(stem, float(val), chk, sol, dp, "eig_ratio+numpy_eigvalsh", secondary_skill="critical_points_hessian_test")
    if variant == 1:
        a = rng.choice([2, 3])
        b = rng.choice([2, 3, 4])
        d = 1
        e = rng.choice([2, 3])
        if a * b - d * d <= 0:
            return None
        val = F(a * e * e, a * b - d * d)
        if not is_clean_decimal(val, 3):
            return None
        H = np.array([[a, d, 0], [d, b, e], [0, e, float(val)]], dtype=float)
        chk_eigs = np.linalg.eigvalsh(H)
        if abs(min(chk_eigs)) > 1e-7:
            return None
        dp = 0 if val.denominator == 1 else 3
        stem = f"Find the smallest value of $c$ such that $f(x, y, z) = \\frac{{1}}{{2}}({a}x^2 + {b}y^2 + c z^2 + {2*d}xy + {2*e}yz)$ is convex on $\\mathbb{{R}}^3$."
        sol = (
            f"The $2\\times 2$ leading principal minor is ${a}\\cdot{b} - {d}^2 = {a*b-d*d} > 0$, and $\\det(H) = c({a*b-d*d}) - {a}\\cdot {e}^2$.\n"
            f"Setting $\\det(H) \\ge 0$ gives $c \\ge {a*e*e}/{a*b-d*d} = {float(val):.{dp}f}$."
        )
        dists = [
            (float(F(e * e, b)), "Ignores the xy coupling term d when bounding c."),
            (float(F(e * e, a * b - d * d)), "Omits the factor a in the cofactor a e^2."),
            (float(F(a * e * e, a * b + d * d)), "Uses +d^2 instead of -d^2 in the 2x2 minor."),
            (float(F(a * e, a * b - d * d)), "Fails to square the yz coupling coefficient e."),
        ]
        return make_spec(stem, float(val), float(val), sol, dp, "sylvester_3d+eigvalsh", distractors=dists, is_mcq=True)
    d_h, b_h, r_h = rng.choice([(3, 4, 5), (4, 3, 5)])
    t_h = r_h + rng.randint(2, 5)
    a_c, c_c, b_c = t_h + d_h, t_h - d_h, b_h
    val = 2 * (t_h - r_h)
    H0 = np.array([[2 * a_c, 2 * b_c], [2 * b_c, 2 * c_c]], dtype=float)
    chk = float(np.min(np.linalg.eigvalsh(H0)))
    stem = f"What is the maximum value of $\\alpha$ such that $g(x, y) = {poly_format_linear(a_c, b_c, c_c)} - \\frac{{\\alpha}}{{2}}(x^2 + y^2)$ remains convex on $\\mathbb{{R}}^2$?"
    sol = (
        f"Subtracting $\\frac{{\\alpha}}{{2}}(x^2+y^2)$ shifts the Hessian eigenvalues of $f_0$ down by $\\alpha$.\n"
        f"Convexity requires $\\alpha \\le \\lambda_{{\\min}}(H_0) = {val}$."
    )
    return make_spec(stem, val, chk, sol, 0, "eig_shift+eigvalsh")


# ---------- 12. critical_points_hessian_test ----------

def build_critical_points(level: int, variant: int, rng: random.Random):
    if level == 0:
        if variant == 0:
            a = rng.choice([-4, -2, 2, 4])
            x_star = rng.randint(-5, 5)
            b = -2 * a * x_star
            c = rng.randint(-8, 8)
            val = x_star
            chk = -b / (2 * a)
            stem = f"Find the unique critical point $x^*$ of $f(x) = {a}x^2 {b:+d}x {c:+d}$."
            sol = (
                f"Set the first derivative to zero: $f'(x) = {2*a}x {b:+d} = 0$.\n"
                f"Solving gives $x^* = {val}$."
            )
            return make_spec(stem, val, chk, sol, 0, "deriv+quad_vertex")
        if variant == 1:
            k_root = rng.choice([1, 2, 3])
            k = k_root * k_root
            sign = rng.choice([1, -1])
            # f(x) = sign * (x^3 - 3 k x) at x* = k_root
            # f'(x) = sign * (3x^2 - 3k), f''(x) = sign * 6x
            # at x* = k_root > 0: f''(k_root) = sign * 6 k_root
            val = "Local minimum" if sign > 0 else "Local maximum"
            wrong = "Local maximum" if sign > 0 else "Local minimum"
            opts = [
                ("Local minimum", "" if sign > 0 else "Confuses a negative second derivative (local maximum) with a local minimum."),
                ("Local maximum", "" if sign < 0 else "Confuses a positive second derivative (local minimum) with a local maximum."),
                ("Inflection point (test inconclusive)", "Assumes f''(x*) = 0 even though f''(x*) is nonzero."),
                ("Not a critical point", "Fails to verify f'(x*) = 0 at the given root."),
            ]
            # Check f'(k_root) == 0 and sign of f''(k_root)
            f1 = sign * (3 * (k_root ** 2) - 3 * k)
            f2 = sign * 6 * k_root
            chk = "Local minimum" if (f1 == 0 and f2 > 0) else "Local maximum"
            stem = f"Classify the critical point $x^* = {k_root}$ of $f(x) = {'' if sign > 0 else '-'}(x^3 - {3*k}x)$ using the second-derivative test."
            sol = (
                f"Verify $f'({k_root}) = 0$, and evaluate $f''(x) = {6*sign}x$.\n"
                f"Since $f''({k_root}) = {f2} {'> 0' if f2 > 0 else '< 0'}$, $x^* = {k_root}$ is a {val.lower()}."
            )
            return make_spec(stem, val, chk, sol, 0, "second_deriv_test", text_options=opts)
        x_star = rng.randint(-4, 4)
        y_star = rng.randint(-4, 4)
        a = rng.randint(1, 4)
        b = rng.randint(1, 4)
        # f(x,y) = a(x - x_star)^2 + b(y - y_star)^2 + c
        c = rng.randint(-5, 5)
        val = x_star + y_star
        chk = sum(float(v) for v in gauss_solve([[2 * a, 0], [0, 2 * b]], [2 * a * x_star, 2 * b * y_star]))
        stem = f"Find $x^* + y^*$ at the unique critical point $(x^*, y^*)$ of $f(x, y) = {a}(x { -x_star:+d})^2 + {b}(y {-y_star:+d})^2 {c:+d}$."
        sol = (
            f"Setting $\\nabla f = (2\\cdot {a}(x {-x_star:+d}), 2\\cdot {b}(y {-y_star:+d})) = (0, 0)$ yields $x^* = {x_star}$ and $y^* = {y_star}$.\n"
            f"Their sum is $x^* + y^* = {val}$."
        )
        return make_spec(stem, val, chk, sol, 0, "grad_zero+gauss")

    if level == 1:
        if variant == 0:
            case = rng.choice(["min", "max", "saddle"])
            if case == "min":
                a, b, c = 3, 1, 2
                val = "Strict local minimum"
            elif case == "max":
                a, b, c = -3, 1, -2
                val = "Strict local maximum"
            else:
                a, b, c = 2, 3, 1
                val = "Saddle point"
            H = np.array([[2 * a, 2 * b], [2 * b, 2 * c]], dtype=float)
            eigs = np.linalg.eigvalsh(H)
            if min(eigs) > 0:
                chk = "Strict local minimum"
            elif max(eigs) < 0:
                chk = "Strict local maximum"
            else:
                chk = "Saddle point"
            opts = [
                ("Strict local minimum", "" if val == "Strict local minimum" else "Checks only f_xx > 0 or reverses the definiteness sign rule."),
                ("Strict local maximum", "" if val == "Strict local maximum" else "Misreads the signs of f_xx and det(H) as negative definite."),
                ("Saddle point", "" if val == "Saddle point" else "Assumes det(H) < 0 when both eigenvalues actually share the same sign."),
                ("Second-derivative test is inconclusive", "Assumes det(H) = 0 even though det(H) is nonzero."),
            ]
            det_h = 4 * (a * c - b * b)
            stem = f"Classify the critical point $(0, 0)$ of $f(x, y) = {poly_format_linear(a, b, c)}$ using the Hessian second-derivative test."
            sol = (
                f"At $(0,0)$, the Hessian has $f_{{xx}} = {2*a}$ and $\\det(H) = ({2*a})({2*c}) - ({2*b})^2 = {det_h}$.\n"
                f"By the Hessian test, $(0, 0)$ is a {val.lower()}."
            )
            return make_spec(stem, val, chk, sol, 0, "hessian_test+eigvalsh", text_options=opts)
        if variant == 1:
            a = rng.randint(1, 4)
            # f(x, y) = x^3 + y^3 - 3 a x y; non-origin critical point (a, a)
            # H = [[6x, -3a], [-3a, 6y]] -> at (a, a): [[6a, -3a], [-3a, 6a]], det = 27 a^2
            val = 27 * a * a
            h = 1e-4
            f = lambda x, y: x ** 3 + y ** 3 - 3 * a * x * y
            fxx = (f(a + h, a) - 2 * f(a, a) + f(a - h, a)) / (h * h)
            fyy = (f(a, a + h) - 2 * f(a, a) + f(a, a - h)) / (h * h)
            fxy = (f(a + h, a + h) - f(a + h, a - h) - f(a - h, a + h) + f(a - h, a - h)) / (4 * h * h)
            chk = fxx * fyy - fxy * fxy
            stem = f"The function $f(x, y) = x^3 + y^3 - {3*a}xy$ has a non-origin critical point at $({a}, {a})$. Compute the Hessian determinant $\\det(H)$ at $({a}, {a})$."
            sol = (
                f"Compute $f_{{xx}} = 6x, f_{{yy}} = 6y, f_{{xy}} = -{3*a}$, giving $H({a}, {a}) = {mat_latex([[6*a, -3*a], [-3*a, 6*a]])}$.\n"
                f"Thus $\\det(H) = ({6*a})^2 - (-{3*a})^2 = {val}$."
            )
            return make_spec(stem, val, chk, sol, 0, "hessian_det+fd2")
        # f(x, y) = x^3 - 3 a x + b y^2 -> local min at (sqrt(a), 0) = -2 a sqrt(a)
        r = rng.choice([1, 2, 3])
        a = r * r
        b = rng.randint(1, 4)
        val = (r ** 3) - 3 * a * r  # = -2 r^3
        f_max = ((-r) ** 3) - 3 * a * (-r)
        chk = float(min((x ** 3 - 3 * a * x + b * 0) for x in (r,)))
        stem = f"Find the value of $f(x, y) = x^3 - {3*a}x + {b}y^2$ at its strict local minimum."
        sol = (
            f"Setting $\\nabla f = (3x^2 - {3*a}, {2*b}y) = (0, 0)$ gives critical points $({r}, 0)$ and $(-{r}, 0)$.\n"
            f"Since $f_{{xx}} = 6x$ and $f_{{yy}} = {2*b} > 0$, $({r}, 0)$ is the local minimum with value ${r}^3 - {3*a}({r}) = {val}$."
        )
        dists = [
            (f_max, "Evaluates f at the saddle point (-r, 0) instead of the local minimum (r, 0)."),
            (r, "Reports the x-coordinate of the minimum instead of f(x*, y*)."),
            (val + 3 * a * r, "Drops the linear term -3ax when evaluating f."),
            (-val - r, "Miscomputes the cubic power at the critical point."),
        ]
        return make_spec(stem, val, chk, sol, 0, "grad_hessian+eval", distractors=dists, is_mcq=True)

    # Hard
    if variant == 0:
        a = rng.choice([2, 3, 4])
        c = rng.choice([2, 3, 4])
        b = 1
        x_s, y_s = rng.randint(-3, 3), rng.randint(-3, 3)
        # f(x, y) = a x^2 + 2 b xy + c y^2 + p x + q y
        p = -2 * (a * x_s + b * y_s)
        q = -2 * (b * x_s + c * y_s)
        const = rng.randint(-5, 5)
        val = a * x_s ** 2 + 2 * b * x_s * y_s + c * y_s ** 2 + p * x_s + q * y_s + const
        xy_chk = gauss_solve([[2 * a, 2 * b], [2 * b, 2 * c]], [-p, -q])
        xs, ys = float(xy_chk[0]), float(xy_chk[1])
        chk = a * xs ** 2 + 2 * b * xs * ys + c * ys ** 2 + p * xs + q * ys + const
        stem = f"Find the global minimum value of the strictly convex quadratic $f(x, y) = {poly_format_linear(a, b, c)} {p:+d}x {q:+d}y {const:+d}$."
        sol = (
            f"Solving $\\nabla f = 0$ gives the unique critical point $({x_s}, {y_s})$ where $H$ is positive definite.\n"
            f"Evaluating $f({x_s}, {y_s})$ yields the global minimum {val}."
        )
        return make_spec(stem, val, chk, sol, 0, "gauss+quad_eval", secondary_skill="convex_functions")
    if variant == 1:
        k = rng.randint(1, 5)
        # Classify (0, 0) vs (k, k) for f(x, y) = x^3 + y^3 - 3 k xy
        pt = rng.choice(["origin", "diag"])
        if pt == "origin":
            val = "Saddle point"
            H = np.array([[0, -3 * k], [-3 * k, 0]], dtype=float)
            eigs = np.linalg.eigvalsh(H)
            chk = "Saddle point" if min(eigs) < 0 < max(eigs) else "other"
            pt_str = "(0, 0)"
            det_str = f"$-9 \\cdot {k}^2 = {-9*k*k} < 0$"
        else:
            val = "Strict local minimum"
            H = np.array([[6 * k, -3 * k], [-3 * k, 6 * k]], dtype=float)
            eigs = np.linalg.eigvalsh(H)
            chk = "Strict local minimum" if min(eigs) > 0 else "other"
            pt_str = f"({k}, {k})"
            det_str = f"$27 \\cdot {k}^2 = {27*k*k} > 0$ with $f_{{xx}} = {6*k} > 0$"
        opts = [
            ("Strict local minimum", "" if val == "Strict local minimum" else "Confuses an indefinite Hessian (det < 0) with a positive definite Hessian."),
            ("Strict local maximum", "Assumes f_xx < 0 and det(H) > 0 without checking the Hessian entries."),
            ("Saddle point", "" if val == "Saddle point" else "Assumes mixed partials make det(H) negative at (k, k)."),
            ("Second-derivative test is inconclusive", "Assumes det(H) = 0 at the critical point."),
        ]
        stem = f"For $f(x, y) = x^3 + y^3 - {3*k}xy$, classify the critical point ${pt_str}$ using the Hessian test."
        sol = (
            f"Evaluate $H = \\begin{{pmatrix}} 6x & -{3*k} \\\\ -{3*k} & 6y \\end{{pmatrix}}$ at ${pt_str}$.\n"
            f"Since $\\det(H) = {det_str}$, the point ${pt_str}$ is a {val.lower()}."
        )
        return make_spec(stem, val, chk, sol, 0, "hessian+eigvalsh", text_options=opts)
    # Hard variant 2: 3-var quadratic minimizer sum x1* + x2* + x3*
    H = [[4, 1, 0], [1, 4, 1], [0, 1, 4]]
    x_true = [rng.randint(-3, 3), rng.randint(-3, 3), rng.randint(-3, 3)]
    b = [sum(H[i][j] * x_true[j] for j in range(3)) for i in range(3)]
    val = sum(x_true)
    chk = float(np.sum(np.linalg.solve(np.array(H, dtype=float), np.array(b, dtype=float))))
    stem = (
        f"Let $f(x) = \\frac{{1}}{{2}} x^T H x - b^T x$ where $H = {mat_latex(H)}$ and $b = {vec_latex(b)}^T$. "
        f"Find $x_1^* + x_2^* + x_3^*$ at the global minimizer $x^*$."
    )
    sol = (
        f"Because $H$ is symmetric positive definite, the unique minimizer solves $H x^* = b$.\n"
        f"Solving gives $x^* = {vec_latex(x_true)}^T$, whose coordinates sum to {val}."
    )
    return make_spec(stem, val, chk, sol, 0, "gauss+numpy_solve")


# ---------- 13. lagrange_multipliers ----------

def build_lagrange(level: int, variant: int, rng: random.Random):
    if level == 0:
        if variant == 0:
            a, b, n = rng.choice(PYTH_TRIPLES)
            m = rng.randint(1, 3)
            c = m * n
            val = F(c * c, a * a + b * b)
            sol_kkt = gauss_solve([[2, 0, a], [0, 2, b], [a, b, 0]], [0, 0, c])
            chk = float(sol_kkt[0] ** 2 + sol_kkt[1] ** 2)
            stem = f"Minimize $f(x, y) = x^2 + y^2$ subject to ${a}x + {b}y = {c}$. Find the minimum value of $f$."
            sol = (
                f"By Lagrange multipliers (or Cauchy-Schwarz), $(x^*, y^*) = \\frac{{{c}}}{{{a}^2+{b}^2}}({a}, {b})$.\n"
                f"Thus $f^* = \\frac{{{c}^2}}{{{a}^2 + {b}^2}} = {int(val)}$."
            )
            return make_spec(stem, int(val), chk, sol, 0, "cauchy_schwarz+kkt_gauss")
        if variant == 1:
            w1 = rng.randint(1, 4)
            w2 = rng.randint(2, 5)
            if w1 == w2:
                w2 += 1
            c = (w1 + w2) * rng.randint(1, 3)
            val = (w2 * c) // (w1 + w2)
            sol_kkt = gauss_solve([[2 * w1, 0, 1], [0, 2 * w2, 1], [1, 1, 0]], [0, 0, c])
            chk = float(sol_kkt[0])
            stem = f"Minimize $f(x, y) = {w1}x^2 + {w2}y^2$ subject to $x + y = {c}$. What is the optimal value of $x$?"
            sol = (
                f"Setting $\\nabla f = \\lambda \\nabla g$ gives $2({w1})x = \\lambda = 2({w2})y$, so $y = \\frac{{{w1}}}{{{w2}}}x$.\n"
                f"Substituting into $x + y = {c}$ gives $x^* = \\frac{{{w2}}}{{{w1}+{w2}}}\\cdot {c} = {val}$."
            )
            dists = [
                (float(F(w1 * c, w1 + w2)), "Swaps the weights and reports y* instead of x*."),
                (c / 2, "Splits c equally between x and y, ignoring the unequal weights."),
                (float(F(w2 * w2 * c, w1 * w1 + w2 * w2)), "Squares the weights in the ratio."),
                (float(F(w2 * c, w1)), "Divides by w_1 instead of w_1 + w_2."),
            ]
            return make_spec(stem, val, chk, sol, 0, "lagrange+kkt_gauss", distractors=dists, is_mcq=True)
        a, b, n = rng.choice(PYTH_TRIPLES)
        c = n * rng.randint(1, 4)
        # f(x, y) = 1/2 (x^2 + y^2), g(x, y) = ax + by = c => lambda = c / (a^2 + b^2)
        val = F(c, a * a + b * b)
        if not is_clean_decimal(val, 2):
            return None
        sol_kkt = gauss_solve([[1, 0, -a], [0, 1, -b], [a, b, 0]], [0, 0, c])
        chk = float(sol_kkt[2])
        dp = 0 if val.denominator == 1 else 2
        stem = f"Minimize $f(x, y) = \\frac{{1}}{{2}}(x^2 + y^2)$ subject to ${a}x + {b}y = {c}$. Find the Lagrange multiplier $\\lambda$ satisfying $\\nabla f = \\lambda \\nabla g$."
        sol = (
            f"From $\\nabla f = \\lambda \\nabla g$, we have $x = {a}\\lambda$ and $y = {b}\\lambda$.\n"
            f"Substituting into ${a}x + {b}y = {c}$ gives $({a}^2 + {b}^2)\\lambda = {c}$, so $\\lambda = {float(val):g}$."
        )
        return make_spec(stem, float(val), chk, sol, dp, "lagrange+kkt_gauss")

    if level == 1:
        if variant == 0:
            a = rng.randint(1, 3)
            b = rng.randint(1, 3)
            m = 2 * a * b * rng.randint(1, 3)
            # Maximize xy s.t. ax + by = m -> ax = by = m/2 => x = m/(2a), y = m/(2b), xy = m^2/(4ab)
            val = F(m * m, 4 * a * b)
            sol_kkt = gauss_solve([[0, 1, -a], [1, 0, -b], [a, b, 0]], [0, 0, m])
            chk = float(sol_kkt[0] * sol_kkt[1])
            stem = f"Maximize $f(x, y) = xy$ subject to ${a}x + {b}y = {m}$ ($x, y > 0$). What is the maximum value of $f$?"
            sol = (
                f"From $\\nabla(xy) = \\lambda( {a}, {b} )$, we get $y = {a}\\lambda$ and $x = {b}\\lambda$, so ${a}x = {b}y = {m}/2$.\n"
                f"Multiplying gives $x^* y^* = \\frac{{{m}^2}}{{4({a})({b})}} = {int(val)}$."
            )
            dists = [
                (float(F(m * m, 2 * a * b)), "Divides by 2ab instead of 4ab."),
                (float(F(m * m, a * b)), "Forgets the factor of 1/2 in both x* and y*."),
                (float(F(m * m, 4 * (a * a + b * b))), "Uses a^2 + b^2 instead of ab in the denominator."),
                (float(F(m * m, 4)), "Omits the product ab from the denominator."),
            ]
            return make_spec(stem, int(val), chk, sol, 0, "am_gm+kkt_gauss", distractors=dists, is_mcq=True)
        if variant == 1:
            a, b, n = rng.choice(PYTH_TRIPLES)
            x0, y0 = rng.randint(-3, 4), rng.randint(-3, 4)
            c = rng.randint(-5, 10)
            res = a * x0 + b * y0 - c
            if res == 0:
                return None
            val = F(res * res, a * a + b * b)
            sol_kkt = gauss_solve([[2, 0, a], [0, 2, b], [a, b, 0]], [2 * x0, 2 * y0, c])
            chk = float((sol_kkt[0] - x0) ** 2 + (sol_kkt[1] - y0) ** 2)
            stem = f"Minimize $f(x, y) = (x {-x0:+d})^2 + (y {-y0:+d})^2$ subject to ${a}x + {b}y = {c}$. Find the minimum value of $f$."
            sol = (
                f"This is the squared Euclidean distance from $({x0}, {y0})$ to the line ${a}x + {b}y = {c}$.\n"
                f"By Lagrange multipliers, $f^* = \\frac{{({a}({x0}) + {b}({y0}) - {c})^2}}{{{a}^2 + {b}^2}} = {float(val):.3f}$."
            )
            return make_spec(stem, float(val), chk, sol, 3, "distance+kkt_gauss")
        a, b, c, n = rng.choice(NORM_TRIPLES_3D)
        d = n * rng.randint(1, 3)
        val = (d * d) // (n * n)
        sol_kkt = gauss_solve([[2, 0, 0, a], [0, 2, 0, b], [0, 0, 2, c], [a, b, c, 0]], [0, 0, 0, d])
        chk = float(sol_kkt[0] ** 2 + sol_kkt[1] ** 2 + sol_kkt[2] ** 2)
        stem = f"Minimize $f(x, y, z) = x^2 + y^2 + z^2$ subject to ${a}x + {b}y + {c}z = {d}$. What is the minimum value?"
        sol = (
            f"The stationarity condition $\\nabla f = \\lambda \\nabla g$ makes $(x, y, z)$ parallel to $({a}, {b}, {c})$.\n"
            f"Thus $f^* = \\frac{{{d}^2}}{{{a}^2+{b}^2+{c}^2}} = \\frac{{{d*d}}}{{{n*n}}} = {val}$."
        )
        dists = [
            (round(d * d / ((a + b + c) ** 2), 3), "Uses (a + b + c)^2 instead of a^2 + b^2 + c^2."),
            (d // n, "Reports the Euclidean distance sqrt(f*) instead of f*."),
            (round(d * d / (a + b + c), 3), "Omits squaring a, b, c in the denominator."),
            (round(d * d / 3, 3), "Uses equal coordinates x = y = z = d/3 instead of the normal direction."),
        ]
        return make_spec(stem, val, chk, sol, 0, "cauchy_schwarz+kkt_gauss", distractors=dists, is_mcq=True)

    # Hard
    if variant == 0:
        a = rng.choice([2, 3])
        c = rng.choice([2, 3, 4])
        b = 1
        p = rng.randint(1, 3)
        q = rng.randint(1, 3)
        r = rng.randint(4, 12)
        sol_kkt = gauss_solve([[2 * a, 2 * b, p], [2 * b, 2 * c, q], [p, q, 0]], [0, 0, r])
        xs, ys = sol_kkt[0], sol_kkt[1]
        val = a * xs * xs + 2 * b * xs * ys + c * ys * ys
        # Check via 1D substitution y = (r - px)/q
        Q_mat = np.array([[2 * a, 2 * b, p], [2 * b, 2 * c, q], [p, q, 0]], dtype=float)
        vec = np.linalg.solve(Q_mat, np.array([0.0, 0.0, float(r)]))
        chk = a * vec[0] ** 2 + 2 * b * vec[0] * vec[1] + c * vec[1] ** 2
        stem = f"Minimize $f(x, y) = {poly_format_linear(a, b, c)}$ subject to ${p}x + {q}y = {r}$. Find the minimum value of $f$."
        sol = (
            f"Solve the KKT linear system $\\nabla f = \\lambda({p}, {q})$ with ${p}x + {q}y = {r}$ to get $(x^*, y^*) = ({float(xs):.3f}, {float(ys):.3f})$.\n"
            f"Evaluating $f(x^*, y^*)$ gives {float(val):.3f}."
        )
        return make_spec(stem, float(val), float(chk), sol, 3, "kkt_gauss+numpy_solve")
    if variant == 1:
        w1, w2, w3 = rng.choice([(1, 2, 4), (1, 2, 3), (2, 3, 6)])
        a, b, c = rng.randint(1, 2), rng.randint(1, 2), rng.randint(1, 2)
        den = F(a * a, w1) + F(b * b, w2) + F(c * c, w3)
        d = rng.randint(4, 10)
        val = F(d * d) / den
        if not is_clean_decimal(val, 3):
            return None
        sol_kkt = gauss_solve([[2 * w1, 0, 0, a], [0, 2 * w2, 0, b], [0, 0, 2 * w3, c], [a, b, c, 0]], [0, 0, 0, d])
        chk = float(w1 * sol_kkt[0] ** 2 + w2 * sol_kkt[1] ** 2 + w3 * sol_kkt[2] ** 2)
        dp = 0 if val.denominator == 1 else 3
        stem = f"Minimize $f(x, y, z) = {w1}x^2 + {w2}y^2 + {w3}z^2$ subject to ${a}x + {b}y + {c}z = {d}$. What is the minimum value of $f$?"
        sol = (
            f"From $2w_i x_i = \\lambda c_i$, substituting into the constraint gives $\\lambda = \\frac{{2 \\cdot {d}}}{{{a}^2/{w1} + {b}^2/{w2} + {c}^2/{w3}}}$.\n"
            f"Hence $f^* = \\frac{{{d}^2}}{{{float(den):.3f}}} = {float(val):.{dp}f}$."
        )
        dists = [
            (round((d * d) / (a * a * w1 + b * b * w2 + c * c * w3), 3), "Multiplies by weights w_i instead of dividing by w_i."),
            (round((d * d) / (a * a + b * b + c * c), 3), "Ignores the weights w_1, w_2, w_3 in the denominator."),
            (round((d * d) / (w1 + w2 + w3), 3), "Sums the weights directly in the denominator."),
            (round((d * d) / (a / w1 + b / w2 + c / w3), 3), "Fails to square the constraint coefficients a, b, c."),
        ]
        return make_spec(stem, float(val), chk, sol, dp, "harmonic_kkt+gauss", distractors=dists, is_mcq=True)
    w1, w2, w3 = 2, 4, 4
    m1, m2, m3 = rng.randint(1, 4), rng.randint(1, 4), rng.randint(1, 4)
    sol_kkt = gauss_solve([[w1, 0, 0, -1], [0, w2, 0, -1], [0, 0, w3, -1], [1, 1, 1, 0]], [m1, m2, m3, 1])
    val = sol_kkt[0]
    if not is_clean_decimal(val, 3):
        return None
    # Verify KKT stationarity at sol_kkt
    lam = sol_kkt[3]
    chk_lam = (1 - F(m1, w1) - F(m2, w2) - F(m3, w3)) / (F(1, w1) + F(1, w2) + F(1, w3))
    chk = (m1 + chk_lam) / w1
    stem = (
        f"Minimize $f(x, y, z) = \\frac{{1}}{{2}}({w1}x^2 + {w2}y^2 + {w3}z^2) - ({m1}x + {m2}y + {m3}z)$ "
        f"subject to the budget constraint $x + y + z = 1$. Find the optimal coordinate $x^*$."
    )
    sol = (
        f"The KKT equations give $x = ({m1} + \\lambda)/{w1}$, $y = ({m2} + \\lambda)/{w2}$, and $z = ({m3} + \\lambda)/{w3}$.\n"
        f"Enforcing $x + y + z = 1$ yields $\\lambda = {float(lam):.3f}$ and $x^* = {float(val):.3f}$."
    )
    return make_spec(stem, float(val), float(chk), sol, 3, "kkt_gauss+closed_form")


# ---------- 14. gradient_descent ----------

def build_gradient_descent(level: int, variant: int, rng: random.Random):
    if level == 0:
        if variant == 0:
            a = rng.choice([2, 4, 5])
            x_star = rng.randint(-3, 4)
            x0 = x_star + rng.choice([-4, -2, 2, 4])
            eta = rng.choice([0.1, 0.2, 0.25])
            # f(x) = 0.5 * a * (x - x_star)^2
            x1 = x0 - eta * a * (x0 - x_star)
            x2 = x1 - eta * a * (x1 - x_star)
            chk = x_star + ((1.0 - eta * a) ** 2) * (x0 - x_star)
            coef_str = "" if a == 2 else (str(a // 2) if a % 2 == 0 else f"\\frac{{{a}}}{{2}}")
            stem = f"Run gradient descent with learning rate $\\eta = {eta:g}$ on $f(x) = {coef_str}(x {-x_star:+d})^2$ starting at $x_0 = {x0}$. Find the iterate $x_2$ after 2 steps."
            sol = (
                f"Since $f'(x) = {a}(x {-x_star:+d})$, one step updates $x_{{t+1}} = x_t - {eta:g}\\cdot {a}(x_t {-x_star:+d})$.\n"
                f"Thus $x_1 = {x1:g}$ and $x_2 = {x2:.3f}$."
            )
            return make_spec(stem, x2, chk, sol, 3, "gd_loop+closed_form")
        if variant == 1:
            a = rng.choice([2, 4])
            x0 = rng.choice([-8, -4, 4, 8])
            eta = rng.choice([0.1, 0.2])
            if abs(1.0 - eta * a) < 1e-9:
                return None
            x3 = x0 * ((1.0 - eta * a) ** 3)
            # Step-by-step check
            xt = float(x0)
            for _ in range(3):
                xt = xt - eta * (a * xt)
            coef_str = "" if a == 2 else str(a // 2)
            stem = f"Starting from $x_0 = {x0}$, apply 3 steps of gradient descent with learning rate $\\eta = {eta:g}$ to $f(x) = {coef_str}x^2$. What is $x_3$?"
            sol = (
                f"Here $f'(x) = {a}x$, so each step multiplies the iterate by $1 - \\eta\\cdot {a} = {1 - eta*a:g}$.\n"
                f"After 3 steps, $x_3 = {x0}({1 - eta*a:g})^3 = {x3:.3f}$."
            )
            dists = [
                (x0 * ((1.0 - eta) ** 3), "Omits the Hessian coefficient a in the gradient f'(x) = ax."),
                (x0 * ((1.0 + eta * a) ** 3), "Adds the gradient instead of subtracting it (gradient ascent)."),
                (x0 * (1.0 - 3 * eta * a), "Multiplies the first step by 3 instead of applying 3 compounding updates."),
                (x0 * ((1.0 - eta * a) ** 2), "Stops after 2 steps instead of 3 steps."),
            ]
            return make_spec(stem, x3, xt, sol, 3, "closed_form+gd_loop", distractors=dists, is_mcq=True)
        a = rng.choice([2, 4, 5, 8, 10])
        b = rng.randint(-6, 6)
        c = rng.randint(-5, 5)
        # f(x) = a x^2 + b x + c -> f''(x) = 2a -> converges for 0 < eta < 2/(2a) = 1/a
        val = F(1, a)
        if not is_clean_decimal(val, 3):
            return None
        chk = 2.0 / (2.0 * a)
        stem = f"For $f(x) = {a}x^2 {b:+d}x {c:+d}$, find the supremum (stability boundary) $\\eta_{{\\max}}$ such that gradient descent $x_{{t+1}} = x_t - \\eta f'(x_t)$ converges for all $0 < \\eta < \\eta_{{\\max}}$."
        sol = (
            f"The curvature is $f''(x) = {2*a}$, so the error factor is $1 - {2*a}\\eta$.\n"
            f"Convergence requires $|1 - {2*a}\\eta| < 1$, giving $\\eta_{{\\max}} = 2/{2*a} = {float(val):.3f}$."
        )
        return make_spec(stem, float(val), chk, sol, 3, "stability+second_deriv")

    if level == 1:
        if variant == 0:
            a = rng.choice([2, 4])
            b = rng.choice([3, 6])
            x0, y0 = rng.choice([2, 4]), rng.choice([-4, 4])
            eta = 0.1
            x, y = float(x0), float(y0)
            for _ in range(2):
                x, y = x - eta * a * x, y - eta * b * y
            val = x + y
            chk = x0 * ((1 - eta * a) ** 2) + y0 * ((1 - eta * b) ** 2)
            stem = f"Apply 2 steps of gradient descent with learning rate $\\eta = {eta:g}$ to $f(x, y) = \\frac{{1}}{{2}}({a}x^2 + {b}y^2)$ starting at $(x_0, y_0) = ({x0}, {y0})$. What is $x_2 + y_2$?"
            sol = (
                f"The gradient is $( {a}x, {b}y )$, so $x_2 = {x0}(1 - {eta*a:g})^2 = {x:.3f}$ and $y_2 = {y0}(1 - {eta*b:g})^2 = {y:.3f}$.\n"
                f"Adding gives $x_2 + y_2 = {val:.3f}$."
            )
            dists = [
                (x0 * (1 - eta * a) + y0 * (1 - eta * b), "Takes only 1 gradient descent step instead of 2."),
                (x0 * ((1 - 2 * eta * a) ** 2) + y0 * ((1 - 2 * eta * b) ** 2), "Forgets the 1/2 factor in f(x,y) and doubles the gradient."),
                (x0 * ((1 + eta * a) ** 2) + y0 * ((1 + eta * b) ** 2), "Uses gradient ascent (+eta grad) instead of descent."),
                (x0 * ((1 - eta * a) ** 2) - y0 * ((1 - eta * b) ** 2), "Subtracts y_2 instead of adding y_2."),
            ]
            return make_spec(stem, val, chk, sol, 3, "gd_loop+closed_form", distractors=dists, is_mcq=True)
        if variant == 1:
            a, b, c = 2, 1, 3
            p, q = rng.randint(1, 3), rng.randint(1, 3)
            x0, y0 = rng.randint(1, 4), rng.randint(-3, 3)
            eta = 0.2
            x, y = float(x0), float(y0)
            for _ in range(2):
                gx = a * x + b * y - p
                gy = b * x + c * y - q
                x, y = x - eta * gx, y - eta * gy
            Q = np.array([[a, b], [b, c]], dtype=float)
            bv = np.array([p, q], dtype=float)
            vec = np.array([x0, y0], dtype=float)
            for _ in range(2):
                vec = vec - eta * (Q @ vec - bv)
            chk = float(vec[0])
            stem = (
                f"Run 2 steps of gradient descent with learning rate $\\eta = {eta:g}$ on "
                f"$f(x, y) = \\frac{{1}}{{2}}({poly_format_linear(a, b, c)}) - {p}x - {q}y$ starting from $({x0}, {y0})$. Find $x_2$."
            )
            sol = (
                f"Here $\\nabla f(x, y) = ({a}x + y - {p},\\; x + {c}y - {q})$.\n"
                f"Updating $(x_1, y_1)$ and then $(x_2, y_2)$ gives $x_2 = {x:.3f}$."
            )
            return make_spec(stem, x, chk, sol, 3, "gd_scalar+numpy_vec")
        a = rng.choice([2, 4])
        x_star = rng.randint(1, 3)
        x0 = x_star + rng.choice([4, 5])
        eta = 0.2
        xt = float(x0)
        for _ in range(2):
            xt = xt - eta * a * (xt - x_star)
        val = 0.5 * a * ((xt - x_star) ** 2)
        f0 = 0.5 * a * ((x0 - x_star) ** 2)
        chk = ((1.0 - eta * a) ** 4) * f0
        coef_str = "" if a == 2 else str(a // 2)
        stem = f"Start at $x_0 = {x0}$ and run 2 steps of gradient descent with $\\eta = {eta:g}$ on $f(x) = {coef_str}(x - {x_star})^2$. What is the objective value $f(x_2)$?"
        sol = (
            f"Each step contracts $(x_t - {x_star})$ by $1 - {eta*a:g} = {1-eta*a:g}$, so $x_2 = {xt:.3f}$.\n"
            f"Evaluating the quadratic gives $f(x_2) = {val:.3f}$."
        )
        dists = [
            (((1.0 - eta * a) ** 2) * f0, "Contracts the objective value by (1 - eta a)^2 instead of (1 - eta a)^4."),
            (xt, "Reports the iterate x_2 instead of the objective value f(x_2)."),
            (((1.0 - eta * a) ** 3) * f0, "Uses exponent 3 instead of 4 for the quadratic scaling."),
            (((1.0 + eta * a) ** 4) * f0, "Uses gradient ascent instead of descent."),
        ]
        return make_spec(stem, val, chk, sol, 3, "gd_loop+objective_decay", distractors=dists, is_mcq=True)

    # Hard
    if variant == 0:
        Q = np.array([[3, 1], [1, 3]], dtype=float)
        x0, y0 = rng.randint(1, 4), rng.randint(-3, 3)
        if x0 == 0 and y0 == 0:
            x0 = 2
        eta = 0.2
        vec = np.array([float(x0), float(y0)])
        for _ in range(3):
            vec = vec - eta * (Q @ vec)
        val = 0.5 * float(vec @ Q @ vec)
        # Check via eigenbasis of Q (eigenvalues 4, 2)
        u0 = (x0 + y0) / math.sqrt(2)
        v0 = (x0 - y0) / math.sqrt(2)
        u3 = u0 * ((1 - 4 * eta) ** 3)
        v3 = v0 * ((1 - 2 * eta) ** 3)
        chk = 0.5 * (4 * u3 * u3 + 2 * v3 * v3)
        stem = (
            f"Apply 3 steps of gradient descent with learning rate $\\eta = {eta:g}$ to "
            f"$f(x, y) = \\frac{{1}}{{2}}(3x^2 + 2xy + 3y^2)$ starting at $({x0}, {y0})$. Find $f(x_3, y_3)$."
        )
        sol = (
            f"The gradient is $(3x + y, x + 3y)$; iterating $x_{{t+1}} = (I - {eta:g}H)x_t$ three times gives $x_3 = ({vec[0]:.3f}, {vec[1]:.3f})$.\n"
            f"Substituting into $f$ yields $f(x_3, y_3) = {val:.3f}$."
        )
        return make_spec(stem, val, chk, sol, 3, "gd_numpy+eigenbasis")
    if variant == 1:
        a = rng.choice([2, 3, 4])
        b = a + rng.choice([4, 6, 8])
        val = F(2, a + b)
        if not is_clean_decimal(val, 3):
            return None
        # Check contraction equality |1 - eta*a| == |1 - eta*b|
        chk = 2.0 / (a + b)
        dp = 0 if val.denominator == 1 else 3
        stem = (
            f"For $f(x, y) = \\frac{{1}}{{2}}({a}x^2 + {b}y^2)$, what fixed learning rate $\\eta^*$ minimizes the worst-case "
            f"per-step contraction factor $\\max(|1 - {a}\\eta|,\\; |1 - {b}\\eta|)$?"
        )
        sol = (
            f"The minimax rate balances the two contractions: $1 - {a}\\eta^* = - (1 - {b}\\eta^*)$.\n"
            f"Solving gives $\\eta^* = \\frac{{2}}{{{a} + {b}}} = {float(val):.{dp}f}$."
        )
        dists = [
            (1.0 / b, "Uses the 1/L smoothness step size instead of the optimal minimax rate 2/(m+L)."),
            (2.0 / b, "Uses the stability limit 2/L instead of 2/(m+L)."),
            (1.0 / (a + b), "Omits the factor of 2 in the numerator."),
            (2.0 / a, "Uses 2/m, which causes the high-curvature coordinate to diverge."),
        ]
        return make_spec(stem, float(val), chk, sol, dp, "minimax_rate+contraction", distractors=dists, is_mcq=True)
    Q = np.array([[2, 1], [1, 2]], dtype=float)
    x0, y0 = rng.randint(2, 5), rng.randint(-4, 4)
    eta = 0.25
    x, y = float(x0), float(y0)
    for _ in range(4):
        gx, gy = 2 * x + y, x + 2 * y
        x, y = x - eta * gx, y - eta * gy
    M = np.linalg.matrix_power(np.eye(2) - eta * Q, 4)
    chk = float((M @ np.array([x0, y0]))[1])
    stem = f"Start at $(x_0, y_0) = ({x0}, {y0})$ and perform 4 steps of gradient descent with learning rate $\\eta = {eta:g}$ on $f(x, y) = x^2 + xy + y^2$. Find $y_4$."
    sol = (
        f"Here $\\nabla f(x, y) = (2x + y,\\; x + 2y)$, so each update applies $(x, y) \\mapsto (x - {eta:g}(2x+y),\\; y - {eta:g}(x+2y))$.\n"
        f"After 4 iterations, $y_4 = {y:.3f}$."
    )
    return make_spec(stem, y, chk, sol, 3, "gd_scalar+matrix_power")


# ---------- 15. linear_regression_intro ----------

def build_linear_regression(level: int, variant: int, rng: random.Random):
    if level == 0:
        xs = [1, 2, 3, 4, 5] if variant != 2 else [-2, -1, 0, 1, 2]
        true_b1 = rng.choice([-2, 2, 3])
        true_b0 = rng.randint(-3, 5)
        noise = rng.choice([[1, -1, 0, -1, 1], [0, 2, -1, -2, 1], [-1, 1, 0, 1, -1]])
        ys = [true_b0 + true_b1 * x + e for x, e in zip(xs, noise)]
        mx = F(sum(xs), 5)
        my = F(sum(ys), 5)
        sxx = sum((x - mx) ** 2 for x in xs)
        sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
        syy = sum((y - my) ** 2 for y in ys)
        if syy == 0:
            return None
        b1 = F(sxy, sxx)
        b0 = my - b1 * mx
        if not is_clean_decimal(b1, 2) or not is_clean_decimal(b0, 2):
            return None
        chk_b1, chk_b0 = np.polyfit(xs, ys, 1)
        pairs = ", ".join(f"({x}, {y})" for x, y in zip(xs, ys))
        if variant == 0:
            dp = 0 if b1.denominator == 1 else 2
            stem = f"Fit an ordinary least-squares line $\\hat{{y}} = \\beta_0 + \\beta_1 x$ to the 5 points [{pairs}]. Find the slope $\\hat{{\\beta}}_1$."
            sol = (
                f"With $\\bar{{x}} = {float(mx):g}$ and $\\bar{{y}} = {float(my):g}$, compute $S_{{xx}} = {float(sxx):g}$ and $S_{{xy}} = {float(sxy):g}$.\n"
                f"The OLS slope is $\\hat{{\\beta}}_1 = {float(sxy):g}/{float(sxx):g} = {float(b1):g}$."
            )
            return make_spec(stem, float(b1), float(chk_b1), sol, dp, "ols_formula+polyfit")
        if variant == 1:
            dp = 0 if b0.denominator == 1 else 2
            stem = f"For the 5-point dataset [{pairs}], what is the least-squares intercept $\\hat{{\\beta}}_0$ in $\\hat{{y}} = \\beta_0 + \\beta_1 x$?"
            sol = (
                f"First find $\\bar{{x}} = {float(mx):g}, \\bar{{y}} = {float(my):g}$ and slope $\\hat{{\\beta}}_1 = {float(b1):g}$.\n"
                f"Then $\\hat{{\\beta}}_0 = \\bar{{y}} - \\hat{{\\beta}}_1 \\bar{{x}} = {float(b0):g}$."
            )
            dists = [
                (float(my), "Reports y_bar without subtracting beta_1 * x_bar."),
                (float(my + b1 * mx), "Adds beta_1 * x_bar instead of subtracting it."),
                (float(ys[0] - b1 * xs[0]), "Uses the first data point instead of the sample means (x_bar, y_bar)."),
                (float(b1), "Reports the slope beta_1 instead of the intercept beta_0."),
            ]
            return make_spec(stem, float(b0), float(chk_b0), sol, dp, "ols_formula+polyfit", distractors=dists, is_mcq=True)
        x_new = rng.choice([4, 5])
        pred = b0 + b1 * x_new
        chk = float(np.polyval([chk_b1, chk_b0], x_new))
        dp = 0 if pred.denominator == 1 else 2
        stem = f"Fit the least-squares line $\\hat{{y}} = \\beta_0 + \\beta_1 x$ to the 5 points [{pairs}], and predict $\\hat{{y}}$ at $x = {x_new}$."
        sol = (
            f"The OLS fit has slope $\\hat{{\\beta}}_1 = {float(b1):g}$ and intercept $\\hat{{\\beta}}_0 = {float(b0):g}$.\n"
            f"At $x = {x_new}$, the prediction is $\\hat{{y}} = {float(b0):g} + ({float(b1):g})({x_new}) = {float(pred):g}$."
        )
        return make_spec(stem, float(pred), chk, sol, dp, "ols_formula+polyval")

    if level == 1:
        xs = [0, 1, 2, 3, 4] if variant != 2 else [1, 3, 4, 5, 7]
        true_b1 = rng.choice([2, 3, -2])
        true_b0 = rng.randint(1, 5)
        noise = rng.choice([[1, -2, 0, 2, -1], [-1, 1, 2, -2, 0]])
        ys = [true_b0 + true_b1 * x + e for x, e in zip(xs, noise)]
        mx = F(sum(xs), 5)
        my = F(sum(ys), 5)
        sxx = sum((x - mx) ** 2 for x in xs)
        sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
        syy = sum((y - my) ** 2 for y in ys)
        if syy == 0 or sxy == 0:
            return None
        b1 = F(sxy, sxx)
        b0 = my - b1 * mx
        if not is_clean_decimal(b1, 3) or not is_clean_decimal(b0, 3):
            return None
        chk_b1, chk_b0 = np.polyfit(xs, ys, 1)
        pairs = ", ".join(f"({x}, {y})" for x, y in zip(xs, ys))
        if variant == 0:
            no_int_b1 = sum(x * y for x, y in zip(xs, ys)) / sum(x * x for x in xs)
            stem = f"Given the 5-point dataset [{pairs}], what is the least-squares slope $\\hat{{\\beta}}_1$ of $y$ on $x$ (with an intercept)?"
            sol = (
                f"Center both variables around $\\bar{{x}} = {float(mx):g}$ and $\\bar{{y}} = {float(my):g}$ to get $S_{{xx}} = {float(sxx):g}$ and $S_{{xy}} = {float(sxy):g}$.\n"
                f"The slope is $S_{{xy}}/S_{{xx}} = {float(b1):.3f}$."
            )
            dists = [
                (float(sxy / syy), "Regresses x on y (S_xy/S_yy) instead of y on x (S_xy/S_xx)."),
                (float(no_int_b1), "Computes the through-origin slope sum(xy)/sum(x^2) without centering."),
                (float(sxy / 4), "Reports sample covariance S_xy/(n-1) instead of dividing by S_xx."),
                (float(-b1), "Reverses the sign of the slope."),
            ]
            return make_spec(stem, float(b1), float(chk_b1), sol, 3, "ols_formula+polyfit", distractors=dists, is_mcq=True)
        if variant == 1:
            sse = sum((F(y) - (b0 + b1 * x)) ** 2 for x, y in zip(xs, ys))
            if not is_clean_decimal(sse, 3):
                return None
            preds = np.polyval([chk_b1, chk_b0], xs)
            chk = float(np.sum((np.array(ys) - preds) ** 2))
            stem = f"Fit the least-squares line $\\hat{{y}} = \\beta_0 + \\beta_1 x$ to the 5 points [{pairs}]. Compute the sum of squared residuals $\\mathrm{{SSE}} = \\sum_{{i=1}}^5 (y_i - \\hat{{y}}_i)^2$."
            sol = (
                f"The fitted line is $\\hat{{y}} = {float(b0):.3f} + ({float(b1):.3f})x$.\n"
                f"Summing $(y_i - \\hat{{y}}_i)^2$ over all 5 points gives $\\mathrm{{SSE}} = {float(sse):.3f}$."
            )
            return make_spec(stem, float(sse), chk, sol, 3, "ols_residuals+polyfit")
        x_new = rng.choice([8, 10])
        pred = b0 + b1 * x_new
        chk = float(np.polyval([chk_b1, chk_b0], x_new))
        no_int_pred = (sum(x * y for x, y in zip(xs, ys)) / sum(x * x for x in xs)) * x_new
        stem = f"Using the 5 observations [{pairs}], fit $\\hat{{y}} = \\beta_0 + \\beta_1 x$ and predict $\\hat{{y}}$ at $x = {x_new}$."
        sol = (
            f"The OLS parameters are $\\hat{{\\beta}}_1 = {float(b1):.3f}$ and $\\hat{{\\beta}}_0 = {float(b0):.3f}$.\n"
            f"Evaluating at $x = {x_new}$ gives $\\hat{{y}} = {float(pred):.3f}$."
        )
        dists = [
            (float(my + b1 * x_new), "Uses y_bar + beta_1 * x_new without subtracting x_bar."),
            (float(no_int_pred), "Fits a line forced through the origin instead of including an intercept."),
            (float(b0 - b1 * x_new), "Flips the sign of the slope term."),
            (float(my + F(sxy, syy) * (x_new - mx)), "Uses S_xy/S_yy instead of the slope S_xy/S_xx."),
        ]
        return make_spec(stem, float(pred), chk, sol, 3, "ols_formula+polyval", distractors=dists, is_mcq=True)

    # Hard
    xs = [1, 2, 4, 5, 8]
    true_b1 = rng.choice([-3, 2, 3])
    true_b0 = rng.randint(-2, 4)
    noise = rng.choice([[2, -1, -2, 1, 0], [-1, 2, 0, -2, 1]])
    ys = [true_b0 + true_b1 * x + e for x, e in zip(xs, noise)]
    mx, my = F(sum(xs), 5), F(sum(ys), 5)
    sxx = sum((x - mx) ** 2 for x in xs)
    sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    syy = sum((y - my) ** 2 for y in ys)
    if syy == 0:
        return None
    # Verify with rational normal equations
    norm_sol = gauss_solve([[5, sum(xs)], [sum(xs), sum(x * x for x in xs)]], [sum(ys), sum(x * y for x, y in zip(xs, ys))])
    b0, b1 = norm_sol[0], norm_sol[1]
    chk_b1, chk_b0 = np.polyfit(xs, ys, 1)
    pairs = ", ".join(f"({x}, {y})" for x, y in zip(xs, ys))
    if variant == 0:
        r2 = (sxy * sxy) / (sxx * syy)
        chk = float(np.corrcoef(xs, ys)[0, 1] ** 2)
        stem = f"Fit an OLS line with intercept to the 5-point dataset [{pairs}]. Compute the coefficient of determination $R^2$."
        sol = (
            f"Compute $S_{{xx}} = {float(sxx):g}$, $S_{{yy}} = {float(syy):g}$, and $S_{{xy}} = {float(sxy):g}$.\n"
            f"For simple linear regression, $R^2 = S_{{xy}}^2 / (S_{{xx}} S_{{yy}}) = {float(r2):.3f}$."
        )
        return make_spec(stem, float(r2), chk, sol, 3, "r2_formula+numpy_corrcoef")
    if variant == 1:
        # Affine transform u = 2x + 3, v = 4y - 1 -> new intercept of v on u
        us = [2 * x + 3 for x in xs]
        vs = [4 * y - 1 for y in ys]
        new_b1, new_b0 = np.polyfit(us, vs, 1)
        val = 4 * b0 - 6 * b1 - 1
        if not is_clean_decimal(val, 3):
            return None
        stem = (
            f"An OLS line with intercept is fit to the 5 points [{pairs}]. If you define $u = 2x + 3$ and $v = 4y - 1$, "
            f"what is the new OLS intercept of $v$ regressed on $u$?"
        )
        sol = (
            f"From $\\hat{{y}} = \\hat{{\\beta}}_0 + \\hat{{\\beta}}_1 x$ with $\\hat{{\\beta}}_0 = {float(b0):.3f}, \\hat{{\\beta}}_1 = {float(b1):.3f}$, "
            f"substitute $x = (u-3)/2$ into $\\hat{{v}} = 4\\hat{{y}} - 1$.\n"
            f"The new intercept is $4\\hat{{\\beta}}_0 - 6\\hat{{\\beta}}_1 - 1 = {float(val):.3f}$."
        )
        dists = [
            (float(4 * b0 - 1), "Transforms only y -> 4y - 1 and ignores the horizontal shift u = 2x + 3."),
            (float(4 * b0 + 6 * b1 - 1), "Uses +6 beta_1 instead of -6 beta_1 when substituting x = (u-3)/2."),
            (float(2 * b1), "Reports the transformed slope 2 beta_1 instead of the transformed intercept."),
            (float(2 * b0 - 1), "Divides the original intercept by 2 instead of scaling by 4."),
        ]
        return make_spec(stem, float(val), float(new_b0), sol, 3, "affine_ols+polyfit", distractors=dists, is_mcq=True)
    x_new = rng.choice([7, 9])
    pred = b0 + b1 * x_new
    chk = float(np.polyval([chk_b1, chk_b0], x_new))
    stem = f"From the 5-point dataset [{pairs}], fit the least-squares regression line $\\hat{{y}} = \\beta_0 + \\beta_1 x$ and find the predicted value $\\hat{{y}}$ at $x = {x_new}$."
    sol = (
        f"Solving the normal equations gives $\\hat{{\\beta}}_1 = {float(b1):.3f}$ and $\\hat{{\\beta}}_0 = {float(b0):.3f}$.\n"
        f"Evaluating at $x = {x_new}$ yields $\\hat{{y}} = {float(pred):.3f}$."
    )
    return make_spec(stem, float(pred), chk, sol, 3, "normal_eq+polyval")


# ---------- 16. bias_variance_decomposition ----------

def build_bias_variance(level: int, variant: int, rng: random.Random):
    if level == 0:
        if variant == 0:
            theta = rng.randint(4, 12)
            c = rng.choice([0.5, 0.75, 0.8, 0.9])
            n = rng.choice([10, 20])
            var_x = rng.choice([4, 9])
            bias = F(str(c - 1)) * theta
            val = bias * bias
            chk = ((c - 1.0) * theta) ** 2
            stem = (
                f"Let $\\bar{{X}}_{{{n}}}$ be the sample mean of {n} i.i.d. observations with true mean $\\theta = {theta}$ and variance $\\sigma^2 = {var_x}$. "
                f"For the shrunk estimator $\\hat{{\\theta}} = {c:g}\\bar{{X}}_{{{n}}}$, find its squared bias $\\operatorname{{Bias}}(\\hat{{\\theta}})^2$."
            )
            sol = (
                f"The bias is $E[\\hat{{\\theta}}] - \\theta = ({c:g} - 1)({theta}) = {float(bias):g}$.\n"
                f"Squaring gives $\\operatorname{{Bias}}(\\hat{{\\theta}})^2 = {float(val):.3f}$."
            )
            return make_spec(stem, float(val), chk, sol, 3, "bias_formula+float")
        if variant == 1:
            c = rng.choice([0.5, 0.6, 0.8])
            var_x = rng.choice([8, 12, 16, 20])
            n = rng.choice([4, 5, 8, 10])
            val = F(str(c)) ** 2 * F(var_x, n)
            if not is_clean_decimal(val, 3):
                return None
            chk = (c ** 2) * (var_x / n)
            stem = (
                f"Suppose $X_1, \\dots, X_{{{n}}}$ are i.i.d. with mean $\\theta$ and variance $\\sigma^2 = {var_x}$. "
                f"What is the variance of the shrunk estimator $\\hat{{\\theta}} = {c:g}\\bar{{X}}_{{{n}}}$?"
            )
            sol = (
                f"First $\\operatorname{{Var}}(\\bar{{X}}_{{{n}}}) = {var_x}/{n} = {var_x/n:g}$.\n"
                f"Scaling by ${c:g}$ multiplies the variance by ${c:g}^2$, giving ${float(val):.3f}$."
            )
            dists = [
                (c * var_x / n, "Multiplies by c instead of c^2."),
                ((c ** 2) * var_x, "Forgets to divide sigma^2 by the sample size n."),
                (var_x / n, "Reports Var(X_bar) and ignores the shrinkage factor c."),
                (((1 - c) ** 2) * var_x / n, "Uses (1 - c)^2 instead of c^2."),
            ]
            return make_spec(stem, float(val), chk, sol, 3, "var_scaling+float", distractors=dists, is_mcq=True)
        b = rng.choice([0.5, 1.0, 1.5, 2.0])
        v = rng.choice([0.75, 1.25, 2.5, 3.0])
        val = b * b + v
        chk = (b ** 2) + v
        stem = f"An estimator $\\hat{{\\theta}}$ has bias ${b:g}$ and variance ${v:g}$. Find its mean squared error $\\mathrm{{MSE}}(\\hat{{\\theta}})$."
        sol = (
            f"By the bias-variance decomposition, $\\mathrm{{MSE}} = \\operatorname{{Bias}}^2 + \\operatorname{{Var}}$.\n"
            f"Computing ${b:g}^2 + {v:g}$ gives {val:.3f}."
        )
        return make_spec(stem, val, chk, sol, 3, "mse_decomp+direct")

    if level == 1:
        if variant == 0:
            theta = rng.randint(3, 8)
            var_x = rng.choice([8, 12, 16])
            n = rng.choice([4, 8])
            c = rng.choice([0.5, 0.75, 0.8])
            bias2 = ((c - 1) * theta) ** 2
            var_est = (c * c * var_x) / n
            val = bias2 + var_est
            chk = float((F(str(c - 1)) * theta) ** 2 + (F(str(c)) ** 2) * F(var_x, n))
            stem = (
                f"Given i.i.d. observations $X_1, \\dots, X_{{{n}}}$ with mean $\\theta = {theta}$ and variance $\\sigma^2 = {var_x}$, "
                f"what is the $\\mathrm{{MSE}}$ of $\\hat{{\\theta}} = {c:g}\\bar{{X}}_{{{n}}}$?"
            )
            sol = (
                f"Here $\\operatorname{{Bias}}(\\hat{{\\theta}})^2 = ({c-1:g}\\cdot {theta})^2 = {bias2:.3f}$ and $\\operatorname{{Var}}(\\hat{{\\theta}}) = {c:g}^2\\cdot {var_x}/{n} = {var_est:.3f}$.\n"
                f"Summing gives $\\mathrm{{MSE}} = {val:.3f}$."
            )
            dists = [
                (abs(c - 1) * theta + var_est, "Adds |bias| instead of bias^2."),
                (bias2 + c * var_x / n, "Forgets to square c in the variance term."),
                (var_x / n, "Reports the unshrunk sample mean variance without shrinkage."),
                (bias2 - var_est, "Subtracts variance instead of adding it to bias^2."),
            ]
            return make_spec(stem, val, chk, sol, 3, "mse_decomp+fractions", distractors=dists, is_mcq=True)
        if variant == 1:
            theta = rng.randint(4, 10)
            var_x = rng.choice([9, 16, 25])
            n = rng.choice([4, 5, 9])
            lam = rng.choice([0.25, 0.5, 1.0])
            c = F(1) / (1 + F(str(lam)))
            bias2 = ((c - 1) * theta) ** 2
            var_est = (c ** 2) * F(var_x, n)
            val = bias2 + var_est
            if not is_clean_decimal(val, 3):
                return None
            chk = ((lam * theta) ** 2 + var_x / n) / ((1 + lam) ** 2)
            stem = (
                f"Consider the ridge-shrunk estimator $\\hat{{\\theta}}_\\lambda = \\frac{{1}}{{1 + \\lambda}}\\bar{{X}}_{{{n}}}$ with $\\lambda = {lam:g}$, "
                f"where $\\bar{{X}}_{{{n}}}$ is the mean of {n} i.i.d. observations with mean $\\theta = {theta}$ and variance $\\sigma^2 = {var_x}$. "
                f"Find $\\mathrm{{MSE}}(\\hat{{\\theta}}_\\lambda)$."
            )
            sol = (
                f"Here $c = 1/(1+{lam:g}) = {float(c):g}$, so $\\operatorname{{Bias}}^2 = ({float(c)-1:g}\\cdot {theta})^2$ and $\\operatorname{{Var}} = c^2 \\sigma^2/{n}$.\n"
                f"Adding $\\operatorname{{Bias}}^2 + \\operatorname{{Var}}$ gives $\\mathrm{{MSE}} = {float(val):.3f}$."
            )
            return make_spec(stem, float(val), chk, sol, 3, "fractions+direct_ridge")
        theta = rng.choice([2, 3, 4])
        var_x = rng.choice([8, 12, 16])
        n = rng.choice([2, 4])
        v_bar = F(var_x, n)
        c_star = F(theta * theta, theta * theta + v_bar)
        if not is_clean_decimal(c_star, 3):
            return None
        # Verify c_star minimizes MSE numerically on grid
        mse = lambda cc: ((cc - 1) * theta) ** 2 + (cc ** 2) * float(v_bar)
        if mse(float(c_star)) > min(mse(float(c_star) - 0.01), mse(float(c_star) + 0.01)):
            return None
        stem = (
            f"For $X_1, \\dots, X_{{{n}}}$ i.i.d. with $\\theta = {theta}$ and $\\sigma^2 = {var_x}$, what shrinkage factor $c^*$ "
            f"minimizes $\\mathrm{{MSE}}(c\\bar{{X}}_{{{n}}})$?"
        )
        sol = (
            f"Differentiating $\\mathrm{{MSE}}(c) = (c-1)^2 \\theta^2 + c^2 (\\sigma^2/n)$ with respect to $c$ gives $2(c-1)\\theta^2 + 2c(\\sigma^2/n) = 0$.\n"
            f"Solving yields $c^* = \\frac{{\\theta^2}}{{\\theta^2 + \\sigma^2/n}} = {float(c_star):.3f}$."
        )
        dists = [
            (float(1 - c_star), "Reports 1 - c* (swaps numerator and denominator contributions)."),
            (float(F(theta * theta, theta * theta + var_x)), "Forgets to divide sigma^2 by n."),
            (theta / (theta + math.sqrt(float(v_bar))), "Uses standard deviations instead of variances/squares."),
            (float(F(theta * theta, max(1, abs(theta * theta - int(v_bar))))), "Subtracts sigma^2/n in the denominator instead of adding."),
        ]
        return make_spec(stem, float(c_star), float(c_star), sol, 3, "calculus+grid_check", distractors=dists, is_mcq=True)

    # Hard
    if variant == 0:
        theta = rng.choice([2, 3, 4])
        var_x = rng.choice([8, 12, 16])
        n = rng.choice([2, 4])
        v_bar = F(var_x, n)
        c_star = F(theta * theta, theta * theta + v_bar)
        val = ((c_star - 1) * theta) ** 2 + (c_star ** 2) * v_bar
        if not is_clean_decimal(val, 3):
            return None
        chk = (theta * theta * float(v_bar)) / (theta * theta + float(v_bar))
        stem = (
            f"Let $\\bar{{X}}_{{{n}}}$ be the mean of {n} i.i.d. draws with true mean $\\theta = {theta}$ and variance $\\sigma^2 = {var_x}$. "
            f"Find the minimum achievable $\\mathrm{{MSE}}$ over all linear shrinkage estimators $c\\bar{{X}}_{{{n}}}$."
        )
        sol = (
            f"The optimal shrinkage is $c^* = \\frac{{\\theta^2}}{{\\theta^2 + \\sigma^2/n}} = {float(c_star):.3f}$.\n"
            f"Substituting $c^*$ into $\\mathrm{{Bias}}^2 + \\operatorname{{Var}}$ gives $\\mathrm{{MSE}}^* = \\frac{{\\theta^2(\\sigma^2/n)}}{{\\theta^2 + \\sigma^2/n}} = {float(val):.3f}$."
        )
        return make_spec(stem, float(val), chk, sol, 3, "opt_shrink+harmonic")
    if variant == 1:
        theta = rng.randint(5, 10)
        theta0 = rng.randint(1, 4)
        var_x = rng.choice([8, 12, 16])
        n = rng.choice([4, 8])
        c = rng.choice([0.5, 0.75])
        bias2 = ((1 - c) * (theta0 - theta)) ** 2
        var_est = (c * c * var_x) / n
        val = bias2 + var_est
        chk = float(((1 - F(str(c))) * (theta0 - theta)) ** 2 + (F(str(c)) ** 2) * F(var_x, n))
        stem = (
            f"An estimator shrinks the sample mean $\\bar{{X}}_{{{n}}}$ toward a fixed prior target $\\theta_0 = {theta0}$ via "
            f"$\\hat{{\\theta}} = {c:g}\\bar{{X}}_{{{n}}} + {1-c:g}\\theta_0$. If the true mean is $\\theta = {theta}$ and $\\sigma^2 = {var_x}$, what is $\\mathrm{{MSE}}(\\hat{{\\theta}})$?"
        )
        sol = (
            f"Since $\\theta_0$ is constant, $\\operatorname{{Bias}}(\\hat{{\\theta}}) = (1-{c:g})(\\theta_0 - \\theta) = {(1-c)*(theta0-theta):g}$, and $\\operatorname{{Var}}(\\hat{{\\theta}}) = {c:g}^2(\\sigma^2/{n})$.\n"
            f"Thus $\\mathrm{{MSE}} = {bias2:.3f} + {var_est:.3f} = {val:.3f}$."
        )
        dists = [
            (((1 - c) * theta) ** 2 + var_est, "Shrinks toward 0 instead of the prior target theta_0 in the bias term."),
            (bias2 + (c * c + (1 - c) ** 2) * var_x / n, "Treats the deterministic target theta_0 as a random variable with variance sigma^2/n."),
            (abs(1 - c) * abs(theta0 - theta) + var_est, "Uses |bias| instead of bias^2."),
            (bias2 + c * var_x / n, "Forgets to square c in the variance term."),
        ]
        return make_spec(stem, val, chk, sol, 3, "prior_shrink+fractions", distractors=dists, is_mcq=True)
    # Hard variant 2: threshold |theta| below which c*X_bar beats X_bar
    # (1-c)^2 theta^2 + c^2 v < v  <=> (1-c)^2 theta^2 < (1-c^2) v <=> theta^2 < ((1+c)/(1-c)) * (sigma^2/n)
    c_num, c_den, ratio_sq = rng.choice([(3, 5, 4), (4, 5, 9), (7, 9, 8)])
    if ratio_sq == 8:
        v_bar, root_prod = 2, 4
    elif ratio_sq == 4:
        v_bar, root_prod = rng.choice([(1, 2), (4, 4), (9, 6)])
    else:
        v_bar, root_prod = rng.choice([(1, 3), (4, 6)])
    n = rng.choice([4, 9])
    var_x = v_bar * n
    c_val = F(c_num, c_den)
    # Verify exact equality at theta = root_prod
    mse_shrunk = ((c_val - 1) * root_prod) ** 2 + (c_val ** 2) * F(var_x, n)
    mse_unshrunk = F(var_x, n)
    if mse_shrunk != mse_unshrunk:
        return None
    chk = math.sqrt(((1 + float(c_val)) / (1 - float(c_val))) * (var_x / n))
    stem = (
        f"Observations $X_1, \\dots, X_{{{n}}}$ are i.i.d. with unknown mean $\\theta > 0$ and variance $\\sigma^2 = {var_x}$. "
        f"Find the threshold $\\theta_{{\\max}}$ below which the shrunk estimator $\\hat{{\\theta}} = \\frac{{{c_num}}}{{{c_den}}}\\bar{{X}}_{{{n}}}$ has strictly smaller MSE than $\\bar{{X}}_{{{n}}}$."
    )
    sol = (
        f"Require $(1-c)^2\\theta^2 + c^2(\\sigma^2/n) < \\sigma^2/n$, which simplifies to $\\theta^2 < \\frac{{1+c}}{{1-c}}\\frac{{\\sigma^2}}{{n}}$.\n"
        f"With $c = {c_num}/{c_den}$ and $\\sigma^2/n = {v_bar}$, $\\theta_{{\\max}} = \\sqrt{{{ratio_sq}\\cdot {v_bar}}} = {root_prod}$."
    )
    return make_spec(stem, root_prod, chk, sol, 0, "ineq_algebra+mse_equality")


# ---------- 17. chi_square_tests ----------

def build_chi_square(level: int, variant: int, rng: random.Random):
    if level == 0:
        if variant == 0:
            # 3 equally likely categories, N divisible by 3
            e = rng.choice([10, 15, 20, 25])
            N = 3 * e
            d1 = rng.randint(1, 5)
            d2 = rng.randint(-4, 4)
            d3 = -(d1 + d2)
            obs = [e + d1, e + d2, e + d3]
            if any(o <= 0 for o in obs):
                return None
            val = sum(F((o - e) ** 2, e) for o in obs)
            if not is_clean_decimal(val, 3):
                return None
            chk = sum((o * o) / e for o in obs) - N
            stem = (
                f"A goodness-of-fit test checks whether {N} independent outcomes fall equally across 3 categories "
                f"($p_1 = p_2 = p_3 = 1/3$, critical value $\\chi^2_{{0.05, 2}} = 5.991$). "
                f"The observed counts are {obs}. Compute the $\\chi^2$ test statistic."
            )
            sol = (
                f"Each category has expected count $E_i = {N}/3 = {e}$.\n"
                f"Summing $(O_i - {e})^2/{e}$ over the 3 categories gives $\\chi^2 = {float(val):.3f}$."
            )
            return make_spec(stem, float(val), chk, sol, 3, "gof+algebraic")
        if variant == 1:
            probs = [F(4, 10), F(3, 10), F(2, 10), F(1, 10)]
            N = rng.choice([50, 100])
            exp = [int(N * p) for p in probs]
            deltas = rng.choice([[4, -3, -1, 0], [-4, 2, 3, -1], [2, 3, -4, -1]])
            obs = [e + d for e, d in zip(exp, deltas)]
            val = sum(F((o - e) ** 2, e) for o, e in zip(obs, exp))
            if not is_clean_decimal(val, 3):
                return None
            chk = sum((o * o) / e for o, e in zip(obs, exp)) - N
            stem = (
                f"Test the null probabilities $(0.4, 0.3, 0.2, 0.1)$ across 4 categories on $N = {N}$ trials "
                f"(critical value $\\chi^2_{{0.05, 3}} = 7.815$). Observed counts are {obs}. What is the $\\chi^2$ statistic?"
            )
            sol = (
                f"The expected counts are $E = {exp}$.\n"
                f"Evaluating $\\sum_{{i=1}}^4 (O_i - E_i)^2 / E_i$ gives $\\chi^2 = {float(val):.3f}$."
            )
            dists = [
                (round(sum((o - e) ** 2 / o for o, e in zip(obs, exp)), 3), "Divides by observed counts O_i instead of expected counts E_i."),
                (round(sum(abs(o - e) / e for o, e in zip(obs, exp)), 3), "Takes |O_i - E_i| without squaring."),
                (round(sum((o - e) ** 2 / N for o, e in zip(obs, exp)), 3), "Divides by total N instead of each category's E_i."),
                (round(sum((o - e) ** 2 / e for o, e in zip(obs[:3], exp[:3])), 3), "Drops the fourth category from the summation."),
            ]
            return make_spec(stem, float(val), chk, sol, 3, "gof+algebraic", distractors=dists, is_mcq=True)
        # 2x2 table with integer expected counts
        r1 = rng.choice([20, 40])
        r2 = rng.choice([20, 40])
        N = r1 + r2
        c1 = N // 2
        c2 = N - c1
        e11, e12, e21, e22 = r1 // 2, r1 // 2, r2 // 2, r2 // 2
        d = rng.randint(2, 6)
        a, b, c, d_cell = e11 + d, e12 - d, e21 - d, e22 + d
        if min(a, b, c, d_cell) <= 0:
            return None
        val = (F((a - e11) ** 2, e11) + F((b - e12) ** 2, e12) + F((c - e21) ** 2, e21) + F((d_cell - e22) ** 2, e22))
        if not is_clean_decimal(val, 3):
            return None
        chk = (N * ((a * d_cell - b * c) ** 2)) / (r1 * r2 * c1 * c2)
        stem = (
            f"For the $2\\times 2$ contingency table with rows $[{a}, {b}]$ and $[{c}, {d_cell}]$ "
            f"(critical value $\\chi^2_{{0.05, 1}} = 3.841$), compute the Pearson $\\chi^2$ independence statistic."
        )
        sol = (
            f"Row totals are {r1}, {r2} and column totals are {c1}, {c2} ($N = {N}$), giving expected counts $[{e11}, {e12}]$ and $[{e21}, {e22}]$.\n"
            f"Summing $(O_{{ij}} - E_{{ij}})^2 / E_{{ij}}$ gives $\\chi^2 = {float(val):.3f}$."
        )
        return make_spec(stem, float(val), chk, sol, 3, "cell_sum+2x2_shortcut")

    if level == 1:
        if variant == 0:
            r1 = rng.choice([30, 40])
            r2 = rng.choice([30, 60])
            N = r1 + r2
            c1 = N // 2
            c2 = N - c1
            e11, e12, e21, e22 = r1 // 2, r1 // 2, r2 // 2, r2 // 2
            d = rng.randint(3, 8)
            a, b, c, d_cell = e11 + d, e12 - d, e21 - d, e22 + d
            val = F(N * ((a * d_cell - b * c) ** 2), r1 * r2 * c1 * c2)
            if not is_clean_decimal(val, 3):
                return None
            exps = [e11, e12, e21, e22]
            obs = [a, b, c, d_cell]
            chk = sum(((o - e) ** 2) / e for o, e in zip(obs, exps))
            yates = sum(((abs(o - e) - 0.5) ** 2) / e for o, e in zip(obs, exps))
            unif = sum(((o - N / 4) ** 2) / (N / 4) for o in obs)
            div_o = sum(((o - e) ** 2) / o for o, e in zip(obs, exps))
            stem = (
                f"Compute the Pearson $\\chi^2$ statistic for the $2\\times 2$ table with rows $[{a}, {b}]$ and $[{c}, {d_cell}]$ "
                f"(using critical value $\\chi^2_{{0.05, 1}} = 3.841$)."
            )
            sol = (
                f"Expected cell counts are $E = [[{e11}, {e12}], [{e21}, {e22}]]$.\n"
                f"Summing $(O - E)^2 / E$ (or using $N(ad-bc)^2/(R_1 R_2 C_1 C_2)$) yields $\\chi^2 = {float(val):.3f}$."
            )
            dists = [
                (round(yates, 3), "Applies Yates continuity correction when Pearson's statistic was requested."),
                (round(unif, 3), "Assumes uniform expected counts N/4 instead of R_i C_j / N."),
                (round(div_o, 3), "Divides by observed counts O instead of expected counts E."),
                (round(float(val) / 2, 3), "Halves the chi-square statistic incorrectly."),
            ]
            return make_spec(stem, float(val), chk, sol, 3, "2x2_shortcut+cell_sum", distractors=dists, is_mcq=True)
        if variant == 1:
            probs = [F(1, 2), F(1, 4), F(1, 8), F(1, 8)]
            N = rng.choice([40, 80])
            exp = [int(N * p) for p in probs]
            deltas = rng.choice([[3, -2, 1, -2], [-4, 2, 1, 1], [2, -3, 2, -1]])
            obs = [e + d for e, d in zip(exp, deltas)]
            val = sum(F((o - e) ** 2, e) for o, e in zip(obs, exp))
            if not is_clean_decimal(val, 3):
                return None
            chk = sum((o * o) / e for o, e in zip(obs, exp)) - N
            stem = (
                f"A 4-category goodness-of-fit test has null proportions $(0.5, 0.25, 0.125, 0.125)$ and $N = {N}$ observations "
                f"(critical value $\\chi^2_{{0.05, 3}} = 7.815$). Observed counts are {obs}. Find the $\\chi^2$ statistic."
            )
            sol = (
                f"Compute expected counts $E = {exp}$.\n"
                f"Summing $(O_i - E_i)^2 / E_i$ gives $\\chi^2 = {float(val):.3f}$."
            )
            return make_spec(stem, float(val), chk, sol, 3, "gof+algebraic")
        # 2x2 decision test: Enter 1 if rejected, 0 otherwise
        r1, r2 = 25, 25
        c1, c2 = 25, 25
        N = 50
        d = rng.choice([2, 3, 6, 7])
        a, b, c, d_cell = 12 + d, 13 - d, 13 - d, 12 + d
        # Wait: exact margins 25, 25 -> e_ij = 12.5! Let's use r1=20, r2=30, c1=20, c2=30, N=50 -> e11=8, e12=12, e21=12, e22=18
        r1, r2, c1, c2, N = 20, 30, 20, 30, 50
        d = rng.choice([2, 5])  # d=2 -> chi2 < 3.841, d=5 -> chi2 > 3.841
        a, b, c, d_cell = 8 + d, 12 - d, 12 - d, 18 + d
        chi2 = F(N * ((a * d_cell - b * c) ** 2), r1 * r2 * c1 * c2)
        if abs(float(chi2) - 3.841) < 0.2:
            return None
        val = int(float(chi2) > 3.841)
        exps = [8.0, 12.0, 12.0, 18.0]
        obs = [a, b, c, d_cell]
        chk = int(sum(((o - e) ** 2) / e for o, e in zip(obs, exps)) > 3.841)
        stem = (
            f"Test independence in the $2\\times 2$ table with rows $[{a}, {b}]$ and $[{c}, {d_cell}]$ using Pearson's $\\chi^2$ test "
            f"against the critical value $\\chi^2_{{0.05, 1}} = 3.841$. Enter 1 if the null hypothesis is rejected and 0 otherwise."
        )
        sol = (
            f"Expected counts are $[[8, 12], [12, 18]]$, giving $\\chi^2 = {float(chi2):.3f}$.\n"
            f"Comparing against $3.841$ yields decision {val}."
        )
        return make_spec(stem, val, chk, sol, 0, "2x2_shortcut+cell_sum")

    # Hard
    if variant == 0:
        r1 = rng.choice([15, 25])
        r2 = rng.choice([20, 25])
        N = r1 + r2
        c1 = rng.choice([18, 22])
        c2 = N - c1
        a = max(2, min(r1 - 2, c1 - 2, round(r1 * c1 / N) + rng.choice([-4, 4, 5])))
        b = r1 - a
        c = c1 - a
        d_cell = r2 - c
        if min(a, b, c, d_cell) <= 0:
            return None
        val = F(N * ((a * d_cell - b * c) ** 2), r1 * r2 * c1 * c2)
        exps = [r1 * c1 / N, r1 * c2 / N, r2 * c1 / N, r2 * c2 / N]
        chk = sum(((o - e) ** 2) / e for o, e in zip([a, b, c, d_cell], exps))
        stem = (
            f"For the $2\\times 2$ table with rows $[{a}, {b}]$ and $[{c}, {d_cell}]$ "
            f"(critical value $\\chi^2_{{0.05, 1}} = 3.841$), compute the Pearson $\\chi^2$ statistic."
        )
        sol = (
            f"Using $N = {N}$, row sums ({r1}, {r2}), and column sums ({c1}, {c2}), apply $\\chi^2 = \\frac{{N(ad-bc)^2}}{{R_1 R_2 C_1 C_2}}$.\n"
            f"Evaluating gives $\\chi^2 = {float(val):.3f}$."
        )
        return make_spec(stem, float(val), chk, sol, 3, "2x2_shortcut+cell_sum")
    if variant == 1:
        probs = [F(3, 10), F(3, 10), F(2, 10), F(2, 10)]
        N = 100
        exp = [30, 30, 20, 20]
        obs = [30 + rng.randint(-5, 6), 30 + rng.randint(-5, 6), 20 + rng.randint(-4, 5)]
        o4 = N - sum(obs)
        if o4 <= 0 or o4 == 20:
            return None
        full_obs = obs + [o4]
        val = sum(F((o - e) ** 2, e) for o, e in zip(full_obs, exp))
        chk = sum((o * o) / e for o, e in zip(full_obs, exp)) - N
        stem = (
            f"Out of $N = {N}$ observations across 4 categories with null probabilities $(0.3, 0.3, 0.2, 0.2)$ "
            f"(critical value $\\chi^2_{{0.05, 3}} = 7.815$), the first three categories have counts {obs}. What is the $\\chi^2$ statistic?"
        )
        sol = (
            f"The missing fourth count is $O_4 = {N} - {sum(obs)} = {o4}$, and expected counts are {exp}.\n"
            f"Computing $\\sum (O_i - E_i)^2/E_i$ yields $\\chi^2 = {float(val):.3f}$."
        )
        dists = [
            (round(float(sum(F((o - e) ** 2, e) for o, e in zip(obs, exp[:3]))), 3), "Omits the fourth category instead of deducing O_4 = N - sum(O_1..3)."),
            (round(sum((o - 25) ** 2 / 25 for o in full_obs), 3), "Uses uniform expected counts 25 instead of N p_i."),
            (round(sum((o - e) ** 2 / o for o, e in zip(full_obs, exp)), 3), "Divides by observed counts O_i instead of expected counts E_i."),
            (round(sum(abs(o - e) / e for o, e in zip(full_obs, exp)), 3), "Fails to square (O_i - E_i) in the numerator."),
        ]
        return make_spec(stem, float(val), chk, sol, 3, "gof+algebraic", distractors=dists, is_mcq=True)
    # Hard variant 2: Yates continuity correction on 2x2 table
    r1, r2, c1, c2, N = 20, 30, 20, 30, 50
    d = rng.choice([4, 5, 6])
    a, b, c, d_cell = 8 + d, 12 - d, 12 - d, 18 + d
    exps = [F(8), F(12), F(12), F(18)]
    obs = [a, b, c, d_cell]
    val = sum(((abs(o - e) - F(1, 2)) ** 2) / e for o, e in zip(obs, exps))
    chk = (N * ((max(0, abs(a * d_cell - b * c) - N / 2)) ** 2)) / (r1 * r2 * c1 * c2)
    stem = (
        f"For the $2\\times 2$ table with rows $[{a}, {b}]$ and $[{c}, {d_cell}]$ "
        f"(critical value $\\chi^2_{{0.05, 1}} = 3.841$), compute Yates' continuity-corrected statistic "
        f"$\\chi^2_{{\\text{{Yates}}}} = \\sum \\frac{{(|O_{{ij}} - E_{{ij}}| - 0.5)^2}}{{E_{{ij}}}}$."
    )
    sol = (
        f"The expected counts are $[[8, 12], [12, 18]]$, and $|O_{{ij}} - E_{{ij}}| - 0.5 = {d - 0.5:g}$ in every cell.\n"
        f"Summing $({d - 0.5:g})^2 / E_{{ij}}$ gives $\\chi^2_{{\\text{{Yates}}}} = {float(val):.3f}$."
    )
    return make_spec(stem, float(val), chk, sol, 3, "yates_cells+yates_shortcut")


# ---------- 18. beta_binomial_model ----------

def build_beta_binomial(level: int, variant: int, rng: random.Random):
    if level == 0:
        if variant == 0:
            a = rng.randint(1, 5)
            b = rng.randint(1, 5)
            n = rng.randint(6, 15)
            s = rng.randint(2, n - 2)
            val = F(a + s, a + b + n)
            chk = (a + s) / (a + b + n)
            stem = f"You place a $\\operatorname{{Beta}}({a}, {b})$ prior on a coin's heads probability $\\theta$ and observe {s} heads in {n} flips. Find the posterior mean of $\\theta$."
            sol = (
                f"The conjugate posterior is $\\operatorname{{Beta}}({a}+{s},\\; {b}+{n-s}) = \\operatorname{{Beta}}({a+s}, {b+n-s})$.\n"
                f"Its posterior mean is $\\frac{{{a+s}}}{{{a+b+n}}} = {float(val):.3f}$."
            )
            return make_spec(stem, float(val), chk, sol, 3, "beta_conjugate+float")
        if variant == 1:
            a = rng.randint(2, 5)
            b = rng.randint(2, 5)
            s = rng.randint(3, 9)
            f = rng.randint(3, 9)
            val = F(a + s, a + b + s + f)
            chk = (a + s) / (a + b + s + f)
            stem = f"Starting from a $\\operatorname{{Beta}}({a}, {b})$ prior, you observe {s} successes and {f} failures. What is the posterior mean of the success probability?"
            sol = (
                f"Updating gives $\\alpha' = {a} + {s} = {a+s}$ and $\\beta' = {b} + {f} = {b+f}$.\n"
                f"The posterior mean is $\\alpha'/(\\alpha' + \\beta') = {a+s}/{a+b+s+f} = {float(val):.3f}$."
            )
            dists = [
                (s / (s + f), "Reports the sample MLE s/(s + f), ignoring the Beta prior."),
                ((a + s) / (a + b + s), "Forgets to add the failures f to the posterior denominator."),
                ((a + f) / (a + b + s + f), "Swaps successes s and failures f in the numerator."),
                (a / (a + b), "Reports the prior mean without updating on the data."),
            ]
            return make_spec(stem, float(val), chk, sol, 3, "beta_conjugate+float", distractors=dists, is_mcq=True)
        a = rng.randint(2, 5)
        b = rng.randint(2, 5)
        n = rng.randint(8, 16)
        s = rng.randint(2, n - 2)
        ap, bp = a + s, b + (n - s)
        val = F(ap - 1, ap + bp - 2)
        chk = (ap - 1) / (ap + bp - 2)
        stem = f"With prior $\\operatorname{{Beta}}({a}, {b})$ and {s} successes in {n} Bernoulli trials, find the posterior mode (MAP estimate) of $\\theta$."
        sol = (
            f"The posterior is $\\operatorname{{Beta}}({ap}, {bp})$ with both parameters greater than 1.\n"
            f"Its mode is $\\frac{{\\alpha' - 1}}{{\\alpha' + \\beta' - 2}} = \\frac{{{ap-1}}}{{{ap+bp-2}}} = {float(val):.3f}$."
        )
        return make_spec(stem, float(val), chk, sol, 3, "beta_map+float")

    if level == 1:
        if variant == 0:
            a, b = rng.randint(1, 4), rng.randint(1, 4)
            s1, n1 = rng.randint(2, 5), rng.randint(6, 9)
            s2, n2 = rng.randint(2, 5), rng.randint(6, 9)
            val = F(a + s1 + s2, a + b + n1 + n2)
            chk = (a + s1 + s2) / (a + b + n1 + n2)
            stem = (
                f"A $\\operatorname{{Beta}}({a}, {b})$ prior is updated sequentially on two independent batches: "
                f"Batch 1 has {s1} successes in {n1} trials, and Batch 2 has {s2} successes in {n2} trials. What is the final posterior mean?"
            )
            sol = (
                f"Conjugate updates add all observed counts: $\\alpha' = {a}+{s1}+{s2} = {a+s1+s2}$ and $\\beta' = {b}+{n1-s1}+{n2-s2} = {b+n1-s1+n2-s2}$.\n"
                f"The posterior mean is ${a+s1+s2}/{a+b+n1+n2} = {float(val):.3f}$."
            )
            dists = [
                ((a + s2) / (a + b + n2), "Uses only Batch 2 on the prior, discarding Batch 1."),
                (0.5 * (s1 / n1 + s2 / n2), "Unweighted average of the two batch proportions, ignoring the prior."),
                ((a + s1 + s2) / (2 * (a + b) + n1 + n2), "Double-counts the prior parameters when combining batches."),
                ((b + (n1 - s1) + (n2 - s2)) / (a + b + n1 + n2), "Reports the posterior mean of 1 - theta instead of theta."),
            ]
            return make_spec(stem, float(val), chk, sol, 3, "sequential_beta+float", distractors=dists, is_mcq=True)
        if variant == 1:
            a = rng.randint(1, 4)
            b = rng.randint(1, 4)
            s = rng.randint(2, 6)
            f = rng.randint(2, 6)
            ap, bp = a + s, b + f
            tot = ap + bp
            val = F(ap * bp, tot * tot * (tot + 1))
            # Check via E[theta^2] - E[theta]^2 from Gamma ratio
            e2 = math.exp(math.lgamma(ap + 2) + math.lgamma(tot) - math.lgamma(ap) - math.lgamma(tot + 2))
            e1 = ap / tot
            chk = e2 - e1 * e1
            stem = f"Start with a $\\operatorname{{Beta}}({a}, {b})$ prior and observe {s} successes and {f} failures. Compute the posterior variance $\\operatorname{{Var}}(\\theta \\mid \\text{{data}})$."
            sol = (
                f"The posterior is $\\operatorname{{Beta}}({ap}, {bp})$ with sum $\\alpha' + \\beta' = {tot}$.\n"
                f"Using $\\frac{{\\alpha' \\beta'}}{{(\\alpha'+\\beta')^2(\\alpha'+\\beta'+1)}}$ gives ${ap * bp}/({tot}^2\\cdot {tot+1}) = {float(val):.4f}$."
            )
            return make_spec(stem, float(val), chk, sol, 4, "beta_var+lgamma_moments")
        a0, b0 = rng.randint(2, 5), rng.randint(2, 5)
        n = rng.randint(8, 15)
        s_true = rng.randint(2, n - 2)
        tot = a0 + b0 + n
        m = F(a0 + s_true, tot)
        if not is_clean_decimal(m, 3):
            return None
        val = s_true
        chk = float(m * tot - a0)
        stem = (
            f"Starting from a $\\operatorname{{Beta}}({a0}, {b0})$ prior, {n} trials yield a posterior mean of exactly "
            f"${a0 + s_true}/{tot}$. How many successes were observed?"
        )
        sol = (
            f"Set $\\frac{{{a0} + s}}{{{a0} + {b0} + {n}}} = \\frac{{{a0+s_true}}}{{{tot}}}$.\n"
            f"Multiplying by ${tot}$ and subtracting ${a0}$ gives $s = {s_true}$."
        )
        dists = [
            (round(float(m * n), 3), "Multiplies the posterior mean by n, ignoring the prior weight."),
            (a0 + s_true, "Forgets to subtract alpha_0 from the posterior numerator."),
            (s_true + a0 + b0, "Adds alpha_0 + beta_0 instead of subtracting alpha_0."),
            (n - s_true, "Reports the number of failures instead of successes."),
        ]
        return make_spec(stem, val, chk, sol, 0, "inverse_beta+float", distractors=dists, is_mcq=True)

    # Hard
    if variant == 0:
        mu0 = rng.choice([0.25, 0.4, 0.5, 0.6])
        M = rng.choice([8, 10, 12, 20])
        a0 = F(str(mu0)) * M
        b0 = M - a0
        if a0.denominator != 1 or b0.denominator != 1:
            return None
        n = rng.randint(8, 16)
        s = rng.randint(2, n - 2)
        val = (a0 + s) / (M + n)
        chk = (mu0 * M + s) / (M + n)
        stem = (
            f"A Beta prior has prior mean ${mu0:g}$ and prior pseudo-count $\\alpha + \\beta = {M}$. "
            f"After observing {s} successes in {n} Bernoulli trials, find the posterior predictive probability of a success on the next trial."
        )
        sol = (
            f"Recover $\\alpha = {int(a0)}$ and $\\beta = {int(b0)}$ from $\\alpha/(\\alpha+\\beta) = {mu0:g}$ and $\\alpha+\\beta={M}$.\n"
            f"The posterior predictive success probability equals the posterior mean $({int(a0)} + {s})/({M} + {n}) = {float(val):.3f}$."
        )
        return make_spec(stem, float(val), chk, sol, 3, "prior_moment+predictive", secondary_skill="posterior_predictive")
    if variant == 1:
        a, b = rng.randint(1, 3), rng.randint(1, 3)
        s = rng.randint(1, 4)
        f = rng.randint(1, 4)
        ap, bp = a + s, b + f
        tot = ap + bp
        p_00 = F(bp * (bp + 1), tot * (tot + 1))
        val = 1 - p_00
        # Cross-check via Beta-Binomial k=1,2 sum using lgamma
        bb = lambda k: math.comb(2, k) * math.exp(
            math.lgamma(ap + k) + math.lgamma(bp + 2 - k) + math.lgamma(tot)
            - math.lgamma(ap) - math.lgamma(bp) - math.lgamma(tot + 2)
        )
        chk = bb(1) + bb(2)
        stem = (
            f"Given a $\\operatorname{{Beta}}({a}, {b})$ prior and {s} successes, {f} failures observed, "
            f"what is the posterior predictive probability of observing at least 1 success in the next 2 trials?"
        )
        sol = (
            f"The posterior is $\\operatorname{{Beta}}({ap}, {bp})$. Under Beta-Binomial exchangeability, $P(Y_1=0, Y_2=0) = \\frac{{{bp}({bp+1})}}{{{tot}({tot+1})}}$.\n"
            f"Subtracting from 1 gives $1 - {float(p_00):.3f} = {float(val):.3f}$."
        )
        dists = [
            (1.0 - (bp / tot) ** 2, "Treats the two future trials as independent given the posterior mean."),
            (float(p_00), "Reports P(0 successes) instead of P(at least 1 success)."),
            (float(F(ap, tot)), "Reports the single-trial posterior predictive probability instead of 2 trials."),
            (float(F(ap * (ap + 1), tot * (tot + 1))), "Reports the probability that both trials succeed."),
        ]
        return make_spec(stem, float(val), chk, sol, 3, "beta_binom_comp+lgamma", distractors=dists, is_mcq=True, secondary_skill="posterior_predictive")
    a = rng.randint(1, 4)
    b = rng.randint(2, 6)
    p_target = rng.choice([0.75, 0.8, 0.85, 0.9])
    pt = F(str(p_target))
    # (a + n) / (a + b + n) >= pt  <=> n >= (pt*(a+b) - a) / (1 - pt)
    rhs = (pt * (a + b) - a) / (1 - pt)
    if rhs <= 0:
        return None
    val = math.ceil(rhs)
    # Check val satisfies >= pt and val-1 does not
    ok_now = F(a + val, a + b + val) >= pt
    ok_prev = F(a + val - 1, a + b + val - 1) >= pt
    if not ok_now or ok_prev:
        return None
    stem = (
        f"Starting from a $\\operatorname{{Beta}}({a}, {b})$ prior, how many consecutive successes (with 0 failures) "
        f"must be observed so that the posterior mean reaches at least ${p_target:g}$?"
    )
    sol = (
        f"After $n$ consecutive successes, the posterior mean is $({a} + n)/({a+b} + n) \\ge {p_target:g}$.\n"
        f"Solving gives $n \\ge {float(rhs):.3f}$, so the minimum integer count is $n = {val}$."
    )
    return make_spec(stem, val, val, sol, 0, "ineq+boundary_check", unit_hint="trials")


# ---------- 19. posterior_predictive ----------

def build_posterior_predictive(level: int, variant: int, rng: random.Random):
    if level == 0:
        if variant == 0:
            a, b = rng.randint(1, 5), rng.randint(1, 5)
            n = rng.randint(5, 14)
            s = rng.randint(1, n - 1)
            val = F(a + s, a + b + n)
            chk = (a + s) / (a + b + n)
            stem = f"Given a $\\operatorname{{Beta}}({a}, {b})$ prior and {s} successes in {n} Bernoulli trials, find the posterior predictive probability that the next trial succeeds."
            sol = (
                f"The posterior is $\\operatorname{{Beta}}({a+s}, {b+n-s})$.\n"
                f"Integrating $\\theta$ over the posterior gives $P(Y_{{n+1}}=1 \\mid \\text{{data}}) = \\frac{{{a+s}}}{{{a+b+n}}} = {float(val):.3f}$."
            )
            return make_spec(stem, float(val), chk, sol, 3, "pred_mean+float")
        if variant == 1:
            a, b = rng.randint(2, 5), rng.randint(2, 5)
            s, f = rng.randint(2, 8), rng.randint(2, 8)
            val = F(b + f, a + b + s + f)
            chk = (b + f) / (a + b + s + f)
            stem = f"With prior $\\operatorname{{Beta}}({a}, {b})$, you observe {s} successes and {f} failures. What is the posterior predictive probability that the next trial is a failure?"
            sol = (
                f"The posterior parameters are $\\alpha' = {a+s}$ and $\\beta' = {b+f}$.\n"
                f"The predictive failure probability is $\\beta'/(\\alpha'+\\beta') = {b+f}/{a+b+s+f} = {float(val):.3f}$."
            )
            dists = [
                (float(F(a + s, a + b + s + f)), "Reports the predictive success probability instead of failure."),
                (f / (s + f), "Uses the sample MLE f/(s + f), ignoring the prior."),
                (b / (a + b), "Uses the prior failure probability without updating on data."),
                ((f + 1) / (s + f + 2), "Applies Beta(1, 1) Laplace smoothing instead of the given Beta(a, b) prior."),
            ]
            return make_spec(stem, float(val), chk, sol, 3, "pred_fail+float", distractors=dists, is_mcq=True)
        n = rng.randint(6, 15)
        s = rng.randint(1, n - 1)
        val = F(s + 1, n + 2)
        chk = (s + 1) / (n + 2)
        stem = f"Using a uniform $\\operatorname{{Beta}}(1, 1)$ prior (Laplace's rule of succession), {s} successes are observed in {n} trials. Find the posterior predictive probability of a success on trial {n+1}."
        sol = (
            f"With $\\alpha = \\beta = 1$, the posterior is $\\operatorname{{Beta}}({s+1}, {n-s+1})$.\n"
            f"The predictive probability is $({s}+1)/({n}+2) = {float(val):.3f}$."
        )
        return make_spec(stem, float(val), chk, sol, 3, "laplace_rule+float")

    if level == 1:
        if variant == 0:
            a, b = rng.randint(1, 3), rng.randint(1, 3)
            s, f = rng.randint(2, 5), rng.randint(2, 5)
            ap, bp = a + s, b + f
            tot = ap + bp
            val = F(ap * (ap + 1), tot * (tot + 1))
            chk = math.exp(math.lgamma(ap + 2) + math.lgamma(tot) - math.lgamma(ap) - math.lgamma(tot + 2))
            stem = f"Start with $\\operatorname{{Beta}}({a}, {b})$ and observe {s} successes and {f} failures. What is the posterior predictive probability that both of the next 2 trials succeed?"
            sol = (
                f"After updating to $\\operatorname{{Beta}}({ap}, {bp})$, the first trial succeeds with probability ${ap}/{tot}$, raising $\\alpha'$ to ${ap+1}$.\n"
                f"By the product rule, $P(Y_1=1, Y_2=1 \\mid \\text{{data}}) = \\frac{{{ap}({ap+1})}}{{{tot}({tot+1})}} = {float(val):.3f}$."
            )
            dists = [
                ((ap / tot) ** 2, "Treats future trials as unconditionally independent given the posterior mean."),
                ((ap * ap) / (tot * (tot + 1)), "Forgets to increment alpha' to alpha' + 1 on the second trial."),
                (ap / tot, "Computes the probability of 1 future success instead of 2."),
                ((ap * max(1, ap - 1)) / (tot * max(1, tot - 1)), "Decrements alpha' and tot instead of incrementing them."),
            ]
            return make_spec(stem, float(val), chk, sol, 3, "chain_pred+lgamma", distractors=dists, is_mcq=True)
        if variant == 1:
            a, b = rng.randint(1, 3), rng.randint(1, 3)
            s, f = rng.randint(2, 5), rng.randint(2, 5)
            ap, bp = a + s, b + f
            tot = ap + bp
            val = F(2 * ap * bp, tot * (tot + 1))
            chk = 2 * math.exp(
                math.lgamma(ap + 1) + math.lgamma(bp + 1) + math.lgamma(tot)
                - math.lgamma(ap) - math.lgamma(bp) - math.lgamma(tot + 2)
            )
            stem = (
                f"Given a $\\operatorname{{Beta}}({a}, {b})$ prior and {s} successes, {f} failures observed, "
                f"find the posterior predictive probability of getting exactly 1 success in the next 2 trials."
            )
            sol = (
                f"The posterior is $\\operatorname{{Beta}}({ap}, {bp})$, giving two ways (SF or FS) each with probability $\\frac{{{ap}\\cdot {bp}}}{{{tot}({tot+1})}}$.\n"
                f"Summing both orders gives $2\\cdot \\frac{{{ap}\\cdot {bp}}}{{{tot}({tot+1})}} = {float(val):.3f}$."
            )
            return make_spec(stem, float(val), chk, sol, 3, "beta_binom+lgamma", secondary_skill="beta_binomial_model")
        a, b = rng.randint(1, 4), rng.randint(1, 4)
        s, f = rng.randint(2, 6), rng.randint(2, 6)
        ap, bp = a + s, b + f
        tot = ap + bp
        val = F(ap + 1, tot + 1)
        chk = (ap + 1) / (tot + 1)
        stem = (
            f"From a $\\operatorname{{Beta}}({a}, {b})$ prior, you observe {s} successes and {f} failures. "
            f"Suppose the very next trial is a success. What is the updated posterior predictive probability that the trial immediately after that also succeeds?"
        )
        sol = (
            f"Updating on the initial data gives $\\operatorname{{Beta}}({ap}, {bp})$, and observing one more success yields $\\operatorname{{Beta}}({ap+1}, {bp})$.\n"
            f"The predictive probability is $({ap}+1)/({tot}+1) = {float(val):.3f}$."
        )
        dists = [
            (ap / tot, "Fails to update the posterior with the newly observed success."),
            ((ap + 1) / tot, "Increments the numerator but forgets to increment the denominator."),
            (ap / (tot + 1), "Increments the denominator without incrementing the numerator."),
            ((bp) / (tot + 1), "Reports the failure predictive probability instead of success."),
        ]
        return make_spec(stem, float(val), chk, sol, 3, "seq_update+float", distractors=dists, is_mcq=True)

    # Hard
    if variant == 0:
        a, b = rng.randint(1, 3), rng.randint(1, 3)
        s, f = rng.randint(2, 5), rng.randint(2, 5)
        ap, bp = a + s, b + f
        tot = ap + bp
        m = rng.choice([3, 4, 5])
        val = F(m * ap * bp * (tot + m), tot * tot * (tot + 1))
        # Independent check via explicit Beta-Binomial PMF sum(k^2 p_k) - (sum k p_k)^2
        pmf = [
            math.comb(m, k) * math.exp(
                math.lgamma(ap + k) + math.lgamma(bp + m - k) + math.lgamma(tot)
                - math.lgamma(ap) - math.lgamma(bp) - math.lgamma(tot + m)
            )
            for k in range(m + 1)
        ]
        mu_y = sum(k * pmf[k] for k in range(m + 1))
        chk = sum(k * k * pmf[k] for k in range(m + 1)) - mu_y * mu_y
        stem = (
            f"Starting from $\\operatorname{{Beta}}({a}, {b})$, you observe {s} successes and {f} failures. "
            f"Let $Y$ be the number of successes in the next $m = {m}$ trials under the posterior predictive distribution. Find $\\operatorname{{Var}}(Y)$."
        )
        sol = (
            f"Under $\\operatorname{{BetaBinomial}}({m}, {ap}, {bp})$, $\\operatorname{{Var}}(Y) = m\\frac{{\\alpha'\\beta'(\\alpha'+\\beta'+m)}}{{(\\alpha'+\\beta')^2(\\alpha'+\\beta'+1)}}$.\n"
            f"Substituting $\\alpha'={ap}, \\beta'={bp}$ gives $\\operatorname{{Var}}(Y) = {float(val):.3f}$."
        )
        return make_spec(stem, float(val), chk, sol, 3, "bb_var+pmf_moments")
    if variant == 1:
        a, b = rng.randint(1, 3), rng.randint(1, 3)
        s, f = rng.randint(1, 4), rng.randint(1, 4)
        ap, bp = a + s, b + f
        tot = ap + bp
        bb = lambda k: F(math.comb(3, k) * math.factorial(ap + k - 1) * math.factorial(bp + 3 - k - 1) * math.factorial(tot - 1),
                         math.factorial(ap - 1) * math.factorial(bp - 1) * math.factorial(tot + 3 - 1))
        p2, p3 = bb(2), bb(3)
        val = p2 + p3
        chk = (
            3 * math.exp(math.lgamma(ap + 2) + math.lgamma(bp + 1) + math.lgamma(tot) - math.lgamma(ap) - math.lgamma(bp) - math.lgamma(tot + 3))
            + math.exp(math.lgamma(ap + 3) + math.lgamma(tot) - math.lgamma(ap) - math.lgamma(tot + 3))
        )
        p_mean = ap / tot
        binom_approx = 3 * (p_mean ** 2) * (1 - p_mean) + (p_mean ** 3)
        stem = (
            f"Given posterior $\\operatorname{{Beta}}({ap}, {bp})$, what is the posterior predictive probability of obtaining "
            f"at least 2 successes in the next 3 trials?"
        )
        sol = (
            f"Sum the Beta-Binomial probabilities for $k = 2$ and $k = 3$ out of 3: $\\frac{{3\\alpha'(\\alpha'+1)\\beta' + \\alpha'(\\alpha'+1)(\\alpha'+2)}}{{(\\alpha'+\\beta')(\\alpha'+\\beta'+1)(\\alpha'+\\beta'+2)}}$.\n"
            f"Evaluating with $\\alpha'={ap}, \\beta'={bp}$ yields {float(val):.3f}."
        )
        dists = [
            (binom_approx, "Uses Binomial(3, posterior mean), ignoring parameter uncertainty."),
            (float(p2), "Computes P(Y = 2) only and omits P(Y = 3)."),
            (float(p2 / 3 + p3), "Omits the combinatorial factor C(3, 2) = 3 in P(Y = 2)."),
            (float(1 - bb(0)), "Computes P(Y >= 1) instead of P(Y >= 2)."),
        ]
        return make_spec(stem, float(val), chk, sol, 3, "factorial_bb+lgamma", distractors=dists, is_mcq=True)
    # Discrete two-hypothesis Bayesian predictive
    w = F(1, 2)
    p1 = F(1, 2)
    p2 = rng.choice([F(3, 4), F(4, 5)])
    n = 3
    k = rng.choice([2, 3])
    lik1 = (p1 ** k) * ((1 - p1) ** (n - k))
    lik2 = (p2 ** k) * ((1 - p2) ** (n - k))
    post1 = (w * lik1) / (w * lik1 + (1 - w) * lik2)
    post2 = 1 - post1
    val = post1 * p1 + post2 * p2
    chk = float((w * lik1 * p1 + (1 - w) * lik2 * p2) / (w * lik1 + (1 - w) * lik2))
    stem = (
        f"A coin is either fair ($p = 0.5$) or biased ($p = {float(p2):g}$), each with prior probability $0.5$. "
        f"After observing {k} heads in {n} independent flips, find the posterior predictive probability of heads on flip {n+1}."
    )
    sol = (
        f"By Bayes' rule, the posterior weights on $p=0.5$ and $p={float(p2):g}$ are ${float(post1):.4f}$ and ${float(post2):.4f}$.\n"
        f"Averaging $p$ over the posterior gives $P(H_4 \\mid \\text{{data}}) = {float(val):.3f}$."
    )
    return make_spec(stem, float(val), chk, sol, 3, "discrete_bayes+marginal")


# ---------- 20. hidden_markov_models ----------

def hmm_bruteforce(pi, A, B, obs):
    """Exhaustive sum over all 2^T state sequences."""
    T = len(obs)
    total = 0.0
    end_s1 = 0.0
    for path in product((0, 1), repeat=T):
        p = pi[path[0]] * B[path[0]][obs[0]]
        for t in range(1, T):
            p *= A[path[t - 1]][path[t]] * B[path[t]][obs[t]]
        total += p
        if path[-1] == 0:
            end_s1 += p
    return end_s1, total


def hmm_forward(pi, A, B, obs):
    alpha = [pi[0] * B[0][obs[0]], pi[1] * B[1][obs[0]]]
    for o in obs[1:]:
        nxt = [
            (alpha[0] * A[0][0] + alpha[1] * A[1][0]) * B[0][o],
            (alpha[0] * A[0][1] + alpha[1] * A[1][1]) * B[1][o],
        ]
        alpha = nxt
    return alpha


def build_hmm(level: int, variant: int, rng: random.Random):
    p_init = rng.choice([0.5, 0.6, 0.4])
    pi = [p_init, round(1.0 - p_init, 1)]
    a11 = rng.choice([0.7, 0.8, 0.6])
    a22 = rng.choice([0.6, 0.7, 0.8])
    A = [[a11, round(1.0 - a11, 1)], [round(1.0 - a22, 1), a22]]
    b10 = rng.choice([0.8, 0.7, 0.6])
    b20 = rng.choice([0.2, 0.3, 0.4])
    B = [[b10, round(1.0 - b10, 1)], [b20, round(1.0 - b20, 1)]]

    desc = (
        f"Consider a 2-state HMM with states $\\{{S_1, S_2\\}}$, initial distribution $\\pi = ({pi[0]:g}, {pi[1]:g})$, "
        f"transition matrix $A = {mat_latex(A)}$, and emission matrix $B = {mat_latex(B)}$ for observations $\\{{0, 1\\}}$ "
        f"(rows $S_1, S_2$; columns $0, 1$)."
    )

    if level == 0:
        obs = [rng.randint(0, 1), rng.randint(0, 1)]
        alpha = hmm_forward(pi, A, B, obs)
        bf_s1, bf_tot = hmm_bruteforce(pi, A, B, obs)
        if variant == 0:
            val = alpha[0]
            stem = f"{desc} Compute the forward variable $\\alpha_2(S_1) = P(O_1={obs[0]}, O_2={obs[1]}, X_2=S_1)$."
            sol = (
                f"Step 1 gives $\\alpha_1 = ({pi[0]*B[0][obs[0]]:g}, {pi[1]*B[1][obs[0]]:g})$.\n"
                f"Propagating to $S_1$ and multiplying by $B_{{1,{obs[1]}}} = {B[0][obs[1]]:g}$ yields $\\alpha_2(S_1) = {val:.4f}$."
            )
            return make_spec(stem, val, bf_s1, sol, 4, "forward_dp+bruteforce")
        if variant == 1:
            val = sum(alpha)
            viterbi_tot = max(
                (alpha_prev * A[i][j] * B[j][obs[1]]
                 for i, alpha_prev in enumerate([pi[0] * B[0][obs[0]], pi[1] * B[1][obs[0]]])
                 for j in (0, 1))
            )
            no_b2 = (pi[0]*B[0][obs[0]]*(A[0][0]+A[0][1]) + pi[1]*B[1][obs[0]]*(A[1][0]+A[1][1]))
            iid_prob = (pi[0]*B[0][obs[0]] + pi[1]*B[1][obs[0]]) * (pi[0]*B[0][obs[1]] + pi[1]*B[1][obs[1]])
            stem = f"{desc} What is the total forward probability $P(O_1={obs[0]}, O_2={obs[1]})$?"
            sol = (
                f"Compute $\\alpha_1 = ({pi[0]*B[0][obs[0]]:g}, {pi[1]*B[1][obs[0]]:g})$ and advance to $\\alpha_2 = ({alpha[0]:.4f}, {alpha[1]:.4f})$.\n"
                f"Summing over both states gives $P(O_{{1:2}}) = {val:.4f}$."
            )
            dists = [
                (round(alpha[0], 4), "Reports only alpha_2(S_1) without adding alpha_2(S_2)."),
                (round(viterbi_tot, 4), "Uses Viterbi max over paths instead of summing over states."),
                (round(iid_prob, 4), "Treats O_1 and O_2 as independent draws from pi instead of using transitions A."),
                (round(no_b2, 4), "Omits the emission probability at time t = 2."),
            ]
            return make_spec(stem, val, bf_tot, sol, 4, "forward_dp+bruteforce", distractors=dists, is_mcq=True)
        obs = [0, 1] if obs == [1, 0] else [1, 0]
        alpha = hmm_forward(pi, A, B, obs)
        bf_s1, bf_tot = hmm_bruteforce(pi, A, B, obs)
        val = sum(alpha)
        stem = f"{desc} Find the forward probability $P(O_1={obs[0]}, O_2={obs[1]})$."
        sol = (
            f"Initialize $\\alpha_1 = ({pi[0]*B[0][obs[0]]:g}, {pi[1]*B[1][obs[0]]:g})$ and multiply through $A$ and $B(\\cdot \\mid {obs[1]})$.\n"
            f"Summing $\\alpha_2(S_1) + \\alpha_2(S_2)$ gives {val:.4f}."
        )
        return make_spec(stem, val, bf_tot, sol, 4, "forward_dp+bruteforce")

    if level == 1:
        obs = [rng.randint(0, 1) for _ in range(3)]
        alpha = hmm_forward(pi, A, B, obs)
        bf_s1, bf_tot = hmm_bruteforce(pi, A, B, obs)
        if variant == 0:
            val = alpha[0]
            # Viterbi alpha_3(S_1)
            v = [pi[0] * B[0][obs[0]], pi[1] * B[1][obs[0]]]
            for o in obs[1:]:
                v = [max(v[0] * A[0][0], v[1] * A[1][0]) * B[0][o], max(v[0] * A[0][1], v[1] * A[1][1]) * B[1][o]]
            # Transposed A
            At = [[A[0][0], A[1][0]], [A[0][1], A[1][1]]]
            a_t = hmm_forward(pi, At, B, obs)
            no_b3 = alpha[0] / B[0][obs[2]]
            stem = f"{desc} For the observation sequence $({obs[0]}, {obs[1]}, {obs[2]})$, what is $\\alpha_3(S_1)$?"
            sol = (
                f"Run the forward recursion $\\alpha_t(j) = (\\sum_i \\alpha_{{t-1}}(i) A_{{ij}}) B_j(o_t)$ for $t = 1, 2, 3$.\n"
                f"At $t = 3$, $\\alpha_3(S_1) = {val:.4f}$."
            )
            dists = [
                (round(v[0], 4), "Uses Viterbi max instead of summing over previous states."),
                (round(no_b3, 4), "Forgets to multiply by the step-3 emission B_1(o_3)."),
                (round(a_t[0], 4), "Transposes the transition matrix A in the forward update."),
                (round(bf_tot, 4), "Reports total P(O_1, O_2, O_3) instead of alpha_3(S_1)."),
            ]
            return make_spec(stem, val, bf_s1, sol, 4, "forward_dp+bruteforce", distractors=dists, is_mcq=True)
        if variant == 1:
            val = sum(alpha)
            stem = f"{desc} Find the joint probability $P(O_1={obs[0]}, O_2={obs[1]}, O_3={obs[2]})$ using the forward algorithm."
            sol = (
                f"Propagate $\\alpha_1 \\to \\alpha_2 \\to \\alpha_3$ using the forward recursion.\n"
                f"Summing $\\alpha_3(S_1) + \\alpha_3(S_2) = {alpha[0]:.4f} + {alpha[1]:.4f}$ gives {val:.4f}."
            )
            return make_spec(stem, val, bf_tot, sol, 4, "forward_dp+bruteforce")
        obs2 = obs[:2]
        alpha2 = hmm_forward(pi, A, B, obs2)
        bf2_s1, bf2_tot = hmm_bruteforce(pi, A, B, obs2)
        val = alpha2[0] / sum(alpha2)
        chk = bf2_s1 / bf2_tot
        no_o1 = (pi[0]*A[0][0] + pi[1]*A[1][0])*B[0][obs2[1]]
        no_o1_norm = no_o1 / (no_o1 + (pi[0]*A[0][1] + pi[1]*A[1][1])*B[1][obs2[1]])
        stem = f"{desc} Given $O_1={obs2[0]}$ and $O_2={obs2[1]}$, what is the filtered posterior probability $P(X_2 = S_1 \\mid O_1={obs2[0]}, O_2={obs2[1]})$?"
        sol = (
            f"Compute $\\alpha_2(S_1) = {alpha2[0]:.4f}$ and $\\alpha_2(S_2) = {alpha2[1]:.4f}$.\n"
            f"Normalizing by $P(O_{{1:2}}) = {sum(alpha2):.4f}$ gives $P(X_2=S_1 \\mid O_{{1:2}}) = {val:.4f}$."
        )
        dists = [
            (round(alpha2[0], 4), "Reports unnormalized alpha_2(S_1) without dividing by P(O_1, O_2)."),
            (round(1.0 - val, 4), "Reports P(X_2 = S_2 | O_1, O_2) instead of S_1."),
            (round(no_o1_norm, 4), "Drops the emission evidence from O_1."),
            (round(pi[0] * B[0][obs2[1]] / (pi[0]*B[0][obs2[1]] + pi[1]*B[1][obs2[1]]), 4), "Conditions only on O_2 using pi without transition step."),
        ]
        return make_spec(stem, val, chk, sol, 4, "forward_dp+bruteforce", distractors=dists, is_mcq=True)

    # Hard
    obs3 = [rng.randint(0, 1) for _ in range(3)]
    alpha3 = hmm_forward(pi, A, B, obs3)
    bf3_s1, bf3_tot = hmm_bruteforce(pi, A, B, obs3)
    if variant == 0:
        val = alpha3[0] / sum(alpha3)
        chk = bf3_s1 / bf3_tot
        stem = f"{desc} For observations $({obs3[0]}, {obs3[1]}, {obs3[2]})$, find the filtered state probability $P(X_3 = S_1 \\mid O_1={obs3[0]}, O_2={obs3[1]}, O_3={obs3[2]})$."
        sol = (
            f"Run the forward recursion for $t=1, 2, 3$ to obtain $\\alpha_3 = ({alpha3[0]:.5f}, {alpha3[1]:.5f})$.\n"
            f"Normalizing yields $P(X_3 = S_1 \\mid O_{{1:3}}) = \\alpha_3(S_1)/(\\alpha_3(S_1)+\\alpha_3(S_2)) = {val:.4f}$."
        )
        return make_spec(stem, val, chk, sol, 4, "forward_dp+bruteforce")
    if variant == 1:
        alpha2 = hmm_forward(pi, A, B, obs3[:2])
        _, bf2_tot = hmm_bruteforce(pi, A, B, obs3[:2])
        val = sum(alpha3) / sum(alpha2)
        chk = bf3_tot / bf2_tot
        no_trans = (alpha2[0] * B[0][obs3[2]] + alpha2[1] * B[1][obs3[2]]) / sum(alpha2)
        marg_pi = pi[0] * B[0][obs3[2]] + pi[1] * B[1][obs3[2]]
        stem = f"{desc} What is the one-step-ahead predictive probability $P(O_3={obs3[2]} \\mid O_1={obs3[0]}, O_2={obs3[1]})$?"
        sol = (
            f"Compute $P(O_{{1:2}}) = {sum(alpha2):.5f}$ and $P(O_{{1:3}}) = {sum(alpha3):.5f}$ via the forward algorithm.\n"
            f"Dividing gives $P(O_3={obs3[2]} \\mid O_{{1:2}}) = P(O_{{1:3}})/P(O_{{1:2}}) = {val:.4f}$."
        )
        dists = [
            (round(sum(alpha3), 4), "Reports the joint probability P(O_1, O_2, O_3) instead of conditioning on O_1, O_2."),
            (round(no_trans, 4), "Omits the transition matrix step from t = 2 to t = 3."),
            (round(marg_pi, 4), "Uses the initial distribution pi instead of the filtered belief at t = 2."),
            (round(1.0 - val, 4), "Reports the complementary observation probability."),
        ]
        return make_spec(stem, val, chk, sol, 4, "forward_dp+bruteforce", distractors=dists, is_mcq=True)
    obs4 = [rng.randint(0, 1) for _ in range(4)]
    alpha4 = hmm_forward(pi, A, B, obs4)
    _, bf4_tot = hmm_bruteforce(pi, A, B, obs4)
    val = sum(alpha4)
    stem = f"{desc} Using the forward algorithm, compute the joint observation probability $P(O_1={obs4[0]}, O_2={obs4[1]}, O_3={obs4[2]}, O_4={obs4[3]})$."
    sol = (
        f"Execute 4 forward steps $\\alpha_1 \\to \\alpha_2 \\to \\alpha_3 \\to \\alpha_4$ multiplying transition sums by the emission at each step.\n"
        f"Summing $\\alpha_4(S_1) + \\alpha_4(S_2)$ gives {val:.4f}."
    )
    return make_spec(stem, val, bf4_tot, sol, 4, "forward_dp+bruteforce")


# ---------- 21. x_updating_quotes_on_order_flow ----------

def build_order_flow_quotes(level: int, variant: int, rng: random.Random):
    if level == 0:
        if variant == 0:
            v0 = rng.choice([100, 120, 150, 200])
            s = rng.choice([0.4, 0.8, 1.0, 2.0])
            alpha = rng.choice([0.25, 0.5])
            side = rng.choice(["buy", "sell"])
            sign = 1 if side == "buy" else -1
            val = v0 + sign * alpha * s
            chk = (v0 + s / 2 + v0 - s / 2) / 2 + sign * alpha * s
            stem = (
                f"A market maker sets initial fair value (mid) $V_0 = {v0}$ dollars with constant quoted spread $s = {s:g}$ dollars. "
                f"After each market buy, fair value rises by ${alpha:g}s$; after each market sell, fair value falls by ${alpha:g}s$. "
                f"Find the new mid $V_1$ immediately after one market {side}."
            )
            sol = (
                f"A market {side} shifts fair value by ${'+' if sign > 0 else '-'}{alpha:g}({s:g}) = {sign*alpha*s:g}$ dollars.\n"
                f"Thus $V_1 = {v0} {sign*alpha*s:+g} = {val:.2f}$ dollars."
            )
            return make_spec(stem, val, chk, sol, 2, "sim+closed_form", unit_hint="dollars")
        if variant == 1:
            v0 = rng.choice([50, 80, 100])
            s = rng.choice([0.4, 0.8, 1.2])
            alpha = rng.choice([0.25, 0.5])
            side = rng.choice(["buy", "sell"])
            ask_or_bid = rng.choice(["ask", "bid"])
            sign = 1 if side == "buy" else -1
            v1 = v0 + sign * alpha * s
            val = v1 + (s / 2 if ask_or_bid == "ask" else -s / 2)
            chk = v0 + sign * alpha * s + (0.5 if ask_or_bid == "ask" else -0.5) * s
            stem = (
                f"Initial mid is $V_0 = {v0}$ dollars with constant spread $s = {s:g}$ dollars (bid $= V - s/2$, ask $= V + s/2$). "
                f"Each market buy increases mid by ${alpha:g}s$ and each market sell decreases mid by ${alpha:g}s$. "
                f"What is the new {ask_or_bid} quote after one market {side}?"
            )
            sol = (
                f"After the {side}, the new mid becomes $V_1 = {v0} {sign*alpha*s:+g} = {v1:.2f}$.\n"
                f"Adding {'+s/2' if ask_or_bid == 'ask' else '-s/2'} gives the new {ask_or_bid} quote {val:.2f} dollars."
            )
            q_offset = s / 2 if ask_or_bid == "ask" else -s / 2
            dists = [
                (round(v1, 2), "Reports the new mid V_1 instead of shifting by half-spread to the quote."),
                (round(v0 - sign * alpha * s + q_offset, 2), "Moves the mid in the opposite direction of the trade."),
                (round(v0 + sign * s + q_offset, 2), "Moves the mid by a full spread s instead of alpha * s."),
                (round(v0 + q_offset, 2), "Reports the initial quote without updating fair value."),
            ]
            return make_spec(stem, val, chk, sol, 2, "sim+closed_form", distractors=dists, is_mcq=True)
        v0 = rng.choice([100, 150])
        s = rng.choice([0.4, 0.8, 1.0])
        alpha = rng.choice([0.2, 0.25, 0.5])
        trades = rng.choice([["buy", "buy"], ["sell", "sell"], ["buy", "sell"]])
        if trades == ["buy", "sell"]:
            trades = ["buy", "buy"]
        net = sum(1 if t == "buy" else -1 for t in trades)
        v = float(v0)
        for t in trades:
            v += (1 if t == "buy" else -1) * alpha * s
        chk = v0 + net * alpha * s
        stem = (
            f"Starting at mid $V_0 = {v0}$ dollars with spread $s = {s:g}$ dollars, a trader updates fair value by $+{alpha:g}s$ "
            f"on a market buy and $-{alpha:g}s$ on a market sell. Find the new mid $V_2$ after the trade sequence ({trades[0]}, {trades[1]})."
        )
        sol = (
            f"Each trade moves the mid by ${alpha*s:g}$ dollars in the trade's direction.\n"
            f"With net order flow {net:+d}, $V_2 = {v0} {net*alpha*s:+g} = {v:.2f}$ dollars."
        )
        return make_spec(stem, v, chk, sol, 2, "sim+net_flow", unit_hint="dollars")

    if level == 1:
        if variant == 0:
            v0 = rng.choice([100, 200])
            s = rng.choice([0.4, 0.8, 1.2])
            alpha = rng.choice([0.25, 0.5])
            trades = rng.choice([["buy", "buy", "sell"], ["sell", "buy", "sell"], ["buy", "sell", "sell"]])
            ask_or_bid = rng.choice(["ask", "bid"])
            v = float(v0)
            for t in trades:
                v += (1 if t == "buy" else -1) * alpha * s
            q_off = s / 2 if ask_or_bid == "ask" else -s / 2
            val = v + q_off
            net = sum(1 if t == "buy" else -1 for t in trades)
            chk = v0 + net * alpha * s + q_off
            stem = (
                f"A market maker starts at mid $V_0 = {v0}$ dollars with constant spread $s = {s:g}$ dollars (bid $= V - s/2$, ask $= V + s/2$) "
                f"and shifts $V$ by $\\pm {alpha:g}s$ after each market buy/sell. What is the {ask_or_bid} quote after the trades ({', '.join(trades)})?"
            )
            sol = (
                f"Net order flow across the 3 trades is {net:+d}, so $V_3 = {v0} {net*alpha*s:+g} = {v:.2f}$.\n"
                f"Shifting by {'+s/2' if ask_or_bid == 'ask' else '-s/2'} gives {val:.2f} dollars."
            )
            dists = [
                (round(v, 2), "Reports the new mid V_3 without adding or subtracting s/2."),
                (round(v - q_off, 2), "Reports the opposite side of the book (bid instead of ask, or vice versa)."),
                (round(v0 - net * alpha * s + q_off, 2), "Reverses the sign of the order-flow update."),
                (round(v0 + net * s + q_off, 2), "Moves mid by the full spread s instead of alpha * s per trade."),
            ]
            return make_spec(stem, val, chk, sol, 2, "sim+net_flow", distractors=dists, is_mcq=True)
        if variant == 1:
            v0 = rng.choice([100, 150])
            lam = rng.choice([0.05, 0.1, 0.2])
            flows = [rng.choice([2, 3]), rng.choice([-4, -1]), rng.choice([3, 5])]
            v = float(v0)
            for q in flows:
                v += lam * q
            chk = v0 + lam * sum(flows)
            stem = (
                f"Under a linear price-impact rule, fair value updates as $V_{{t+1}} = V_t + {lam:g}\\,q_t$ (in dollars) after signed order flow $q_t$ "
                f"(positive for buys, negative for sells). Starting from $V_0 = {v0}$ dollars, find $V_3$ after signed trades $q = {flows}$."
            )
            sol = (
                f"Total signed volume is $q_1 + q_2 + q_3 = {sum(flows)}$.\n"
                f"Thus $V_3 = {v0} + {lam:g}({sum(flows)}) = {v:.2f}$ dollars."
            )
            return make_spec(stem, v, chk, sol, 2, "sim+net_flow", unit_hint="dollars")
        # Spread widens with each trade: V_{t+1} = V_t + sign * alpha * s_t, s_{t+1} = s_t + delta
        v0 = 100.0
        s0 = rng.choice([0.4, 0.8])
        delta = rng.choice([0.1, 0.2])
        alpha = 0.5
        trades = rng.choice([["buy", "buy", "sell"], ["sell", "sell", "buy"]])
        v, s = v0, s0
        for t in trades:
            v += (1 if t == "buy" else -1) * alpha * s
            s += delta
        val = v + s / 2  # new ask
        # Independent check
        v_chk, s_chk = v0, s0
        for t in trades:
            sgn = 1 if t == "buy" else -1
            v_chk = v_chk + sgn * 0.5 * s_chk
            s_chk = s_chk + delta
        chk = v_chk + s_chk / 2
        net = sum(1 if t == "buy" else -1 for t in trades)
        stem = (
            f"Initial mid is $V_0 = 100$ dollars and initial spread is $s_0 = {s0:g}$ dollars. After each trade, first update mid using the current spread "
            f"($V_{{t+1}} = V_t \\pm {alpha:g} s_t$ for buy/sell), and then widen the spread by ${delta:g}$ dollars ($s_{{t+1}} = s_t + {delta:g}$). "
            f"What is the new ask quote $V_3 + s_3/2$ after the sequence ({', '.join(trades)})?"
        )
        sol = (
            f"Update step by step: $V_3 = {v:.3f}$ and $s_3 = {s0:g} + 3({delta:g}) = {s:.3f}$.\n"
            f"The new ask quote is $V_3 + s_3/2 = {val:.3f}$ dollars."
        )
        dists = [
            (round(v0 + net * alpha * s0 + s / 2, 3), "Uses the initial spread s_0 for every mid update instead of the widened s_t."),
            (round(v + s0 / 2, 3), "Uses the initial spread s_0 instead of s_3 when quoting the final ask."),
            (round(v, 3), "Reports the final mid V_3 instead of the ask quote."),
            (round(v - s / 2, 3), "Reports the final bid quote instead of the ask quote."),
        ]
        return make_spec(stem, val, chk, sol, 3, "seq_sim+recompute", distractors=dists, is_mcq=True)

    # Hard
    if variant == 0:
        v0 = 100.0
        s = rng.choice([0.8, 1.0, 1.2])
        alpha = rng.choice([0.25, 0.5])
        gamma = rng.choice([0.1, 0.2])
        trades = rng.choice([["buy", "sell", "buy", "buy"], ["sell", "buy", "sell", "sell"]])
        v = v0
        inv = 0
        for t in trades:
            if t == "buy":
                v += alpha * s
                inv -= 1
            else:
                v -= alpha * s
                inv += 1
        m4 = v - gamma * inv
        val = m4 + s / 2
        net_buys = sum(1 if t == "buy" else -1 for t in trades)
        chk = (v0 + net_buys * alpha * s) - gamma * (-net_buys) + s / 2
        stem = (
            f"A dealer starts with fair value $V_0 = 100$ dollars, inventory $I_0 = 0$, constant spread $s = {s:g}$ dollars, and skew parameter $\\gamma = {gamma:g}$. "
            f"Each market buy moves $V$ by $+{alpha:g}s$ and changes inventory by $-1$; each market sell moves $V$ by $-{alpha:g}s$ and changes inventory by $+1$. "
            f"The dealer quotes around skewed mid $m_t = V_t - \\gamma I_t$ with ask $= m_t + s/2$. Find the ask quote after ({', '.join(trades)})."
        )
        sol = (
            f"With net customer buys {net_buys:+d}, $V_4 = {v:.2f}$ and inventory is $I_4 = {inv:+d}$.\n"
            f"The skewed mid is $m_4 = {v:.2f} - ({gamma:g})({inv}) = {m4:.2f}$, so the ask is {val:.2f} dollars."
        )
        return make_spec(stem, val, chk, sol, 2, "sim+closed_form", unit_hint="dollars")
    if variant == 1:
        v0 = 100.0
        s = rng.choice([0.8, 1.0, 1.2])
        alpha = rng.choice([0.25, 0.4])
        trades = rng.choice([["buy", "buy", "sell"], ["sell", "sell", "buy"]])
        v = v0
        cash = 0.0
        inv = 0
        for t in trades:
            if t == "buy":
                px = v + s / 2
                cash += px
                inv -= 1
                v += alpha * s
            else:
                px = v - s / 2
                cash -= px
                inv += 1
                v -= alpha * s
        pnl = cash + inv * v
        # Check via per-trade mark-to-final-V sum: each trade captures s/2 against pre-trade V, minus adverse move to final V
        chk = 0.0
        v_t = v0
        for t in trades:
            if t == "buy":
                chk += (v_t + s / 2) - v
                v_t += alpha * s
            else:
                chk += v - (v_t - s / 2)
                v_t -= alpha * s
        stem = (
            f"Starting at $V_0 = 100$ dollars with spread $s = {s:g}$ dollars, a dealer quotes bid $= V_t - s/2$ and ask $= V_t + s/2$ before each trade, "
            f"and updates $V_{{t+1}} = V_t \\pm {alpha:g}s$ after each market buy/sell. The dealer fills 1 unit on each of ({', '.join(trades)}). "
            f"What is the dealer's total mark-to-market P&L (cash plus inventory marked at final fair value $V_3$)? "
        )
        sol = (
            f"Execute each trade at the pre-update quote: cumulative cash flow is {cash:.2f} and ending inventory is {inv:+d} marked at $V_3 = {v:.2f}$.\n"
            f"Total P&L is ${cash:.2f} + ({inv})({v:.2f}) = {pnl:.2f}$ dollars."
        )
        dists = [
            (round(cash + inv * v0, 2), "Marks ending inventory at initial fair value V_0 instead of final V_3."),
            (round(3 * (s / 2), 2), "Counts half-spread capture without accounting for adverse selection."),
            (round(-pnl, 2), "Reverses the sign of cash flow and inventory P&L."),
            (round(cash + inv * v + alpha * s, 2), "Misaligns the pre-trade quote and post-trade update order."),
        ]
        return make_spec(stem, pnl, chk, sol, 2, "cash_mtm+per_trade", distractors=dists, is_mcq=True)
    alpha = rng.choice([0.15, 0.2, 0.3, 0.4])
    s = rng.choice([0.5, 1.0, 2.0])
    v0 = 100.0
    # V_0 + k * alpha * s - s/2 > V_0 + s/2  <=> k * alpha > 1
    k = 1
    while not (v0 + k * alpha * s - s / 2 > v0 + s / 2 + 1e-12):
        k += 1
    chk = math.floor(1.0 / alpha + 1e-12) + 1
    stem = (
        f"A dealer initially quotes around $V_0 = 100$ dollars with constant spread $s = {s:g}$ dollars (bid $= V_t - s/2$, ask $= V_t + s/2$), "
        f"and raises fair value by ${alpha:g}s$ after each market buy. What is the minimum number of consecutive market buys needed "
        f"for the new bid quote to sit strictly above the initial ask quote?"
    )
    sol = (
        f"After $k$ buys, the new bid is $V_0 + k({alpha:g}s) - s/2$, which exceeds $V_0 + s/2$ when $k\\cdot {alpha:g} > 1$.\n"
        f"Since $1/{alpha:g} = {1/alpha:.3f}$, the minimum integer count is $k = {k}$."
    )
    return make_spec(stem, k, chk, sol, 0, "loop_sim+floor_formula", unit_hint="trades")


# ---------- Orchestrator ----------

BUILDERS = {
    "x_matrix_multiplication": build_matrix_mult,
    "x_vectors_and_matrices": build_vectors_matrices,
    "matrix_rank": build_matrix_rank,
    "gram_schmidt_qr": build_gram_schmidt,
    "x_random_variables": build_random_variables,
    "sum_product_rules": build_sum_product,
    "probability_inequalities": build_inequalities,
    "generating_functions": build_generating_functions,
    "linear_homogeneous_recurrences": build_recurrences,
    "pigeonhole_principle": build_pigeonhole,
    "convex_functions": build_convex_functions,
    "critical_points_hessian_test": build_critical_points,
    "lagrange_multipliers": build_lagrange,
    "gradient_descent": build_gradient_descent,
    "linear_regression_intro": build_linear_regression,
    "bias_variance_decomposition": build_bias_variance,
    "chi_square_tests": build_chi_square,
    "beta_binomial_model": build_beta_binomial,
    "posterior_predictive": build_posterior_predictive,
    "hidden_markov_models": build_hmm,
    "x_updating_quotes_on_order_flow": build_order_flow_quotes,
}


def _finalize_item(idx: int, skill: str, level: int, variant: int, spec: dict, rng: random.Random, key_bucket: list):
    tests = [{"skill": skill, "w": 1.0}]
    if spec.get("secondary_skill"):
        w1, w2 = spec["weights"]
        tests = [{"skill": skill, "w": w1}, {"skill": spec["secondary_skill"], "w": w2}]
    parts = difficulty_parts(level, variant, len(tests) > 1)
    item = {
        "id": f"g_{FAMILY}_{idx:04d}",
        "family": FAMILY,
        "question_text": spec["stem"],
        "solution": spec["solution"],
        "tests": tests,
        "difficulty_parts": parts,
        "difficulty_raw": sum(parts.values()),
        "checked_by": spec["checked_by"],
    }
    if spec["is_mcq"]:
        if "text_options" in spec:
            choices = list(spec["text_options"])
            rng.shuffle(choices)
            corr = next(i for i, (_, r) in enumerate(choices) if not r)
            if not key_bucket:
                key_bucket.extend([0, 1, 2, 3])
                rng.shuffle(key_bucket)
            target = key_bucket.pop()
            choices[corr], choices[target] = choices[target], choices[corr]
            item["format"] = "mcq"
            item["options"] = [opt for opt, _ in choices]
            item["answer"] = "ABCD"[target]
            item["distractor_reasons"] = [reason for _, reason in choices]
            return item

        dp = spec["dp"]
        key_str = fmt_val(spec["val"], dp)
        choices = [(key_str, "")]
        seen_vals = [float(F(key_str))]
        for wrong, reason in spec["distractors"]:
            if not math.isfinite(float(wrong)):
                continue
            w_str = fmt_val(float(wrong), dp)
            w_val = float(F(w_str))
            if any(abs(w_val - sv) <= 1e-6 for sv in seen_vals):
                continue
            if w_str in [c for c, _ in choices]:
                continue
            choices.append((w_str, reason))
            seen_vals.append(w_val)
            if len(choices) == 4:
                break
        if len(choices) < 4:
            return None
        rng.shuffle(choices)
        corr = next(i for i, (_, r) in enumerate(choices) if not r)
        if not key_bucket:
            key_bucket.extend([0, 1, 2, 3])
            rng.shuffle(key_bucket)
        target = key_bucket.pop()
        choices[corr], choices[target] = choices[target], choices[corr]
        item["format"] = "mcq"
        item["options"] = [opt for opt, _ in choices]
        item["answer"] = "ABCD"[target]
        item["distractor_reasons"] = [reason for _, reason in choices]
        return item

    ans_str = fmt_val(spec["val"], spec["dp"])
    item["format"] = "numeric"
    item["answer"] = ans_str
    item["answer_value"] = float(F(ans_str))
    item["tolerance"] = spec["tol"]
    return item


def generate(seed: int = 0) -> list[dict]:
    items = []
    seen_stems = set()
    key_rng = random.Random(f"{FAMILY}:keys:{seed}")
    key_bucket = []

    for skill in SKILLS:
        builder = BUILDERS[skill]
        for level in range(3):
            for variant in range(3):
                chosen = None
                for attempt in range(300):
                    rng = random.Random(f"{FAMILY}:{seed}:{skill}:{level}:{variant}:{attempt}")
                    spec = builder(level, variant, rng)
                    if spec is None:
                        continue
                    if spec["stem"] in seen_stems:
                        continue
                    item = _finalize_item(len(items) + 1, skill, level, variant, spec, key_rng, key_bucket)
                    if item is not None:
                        chosen = item
                        break
                if chosen is None:
                    raise RuntimeError(f"Failed to generate valid item for {skill} level={level} variant={variant}")
                seen_stems.add(chosen["question_text"])
                items.append(chosen)
    return items


if __name__ == "__main__":
    print(write_items(FAMILY, generate()))
