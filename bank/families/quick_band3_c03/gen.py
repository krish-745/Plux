"""Three independently checked medium numeric items per requested unit."""

from fractions import Fraction
from itertools import product
from decimal import Decimal
from math import comb

from bank.common import PARTS, write_items

FAMILY = "quick_band3_c03"
MEDIUM = dict(zip(PARTS, (2, 2, 2, 2), strict=True))


def _item(skill, n, prompt, answer, checked, method, work, nudge, step, tolerance=0):
    if Decimal(answer) != Decimal(checked):
        raise ValueError(f"independent check failed: {skill} {n}: {answer} != {checked}")
    return {
        "id": f"g_{FAMILY}_{skill}_{n:02d}", "family": FAMILY,
        "source_kind": "generated", "needs_figure": False, "format": "numeric",
        "question_text": prompt, "answer": str(answer), "answer_value": float(answer),
        "tolerance": tolerance, "checked_by": f"primary plus {method}",
        "key_receipt": {"method": method, "value": str(checked)},
        "solution": f"{work} The result is {answer}.",
        "hint": {"nudge": nudge, "step": step},
        "tests": [{"skill": skill, "w": 1.0}], "difficulty_parts": MEDIUM.copy(),
        "difficulty_raw": 8,
    }


def _grid():
    # Discrete parameter grids: posterior(theta) ∝ likelihood(data|theta) × prior(theta).
    rows = [
        ([0, 1, 2], [1, 2, 1], [1, 3, 2], 1),
        ([1, 2, 3], [2, 1, 1], [1, 2, 4], 2),
        ([0, 2, 4], [1, 3, 2], [2, 1, 3], 4),
    ]
    for i, (grid, prior, likelihood, target) in enumerate(rows, 1):
        weights = [p * l for p, l in zip(prior, likelihood, strict=True)]
        z = sum(weights)
        posterior = Fraction(weights[grid.index(target)], z)
        answer = f"{float(posterior):.3f}"
        # Independent integer-scaled rounding from the unnormalized target mass and normalizer.
        numerator = weights[grid.index(target)] * 1000
        milli = (2 * numerator + z) // (2 * z)
        checked = f"{milli // 1000}.{milli % 1000:03d}"
        if abs(posterior - Fraction(milli, 1000)) >= Fraction(1, 2000):
            raise ValueError("posterior rounding is a half-unit tie or outside tolerance")
        yield _item("grid_approximation", i,
                    f"A Bayesian grid uses theta={grid}, prior masses={prior}, and likelihoods for the observed data={likelihood}. Multiply likelihood by prior, normalize over the grid, and report the posterior mass at theta={target} rounded to 3 decimal places.",
                    answer, checked, f"grid_integer_normalization_round3_case_{i:02d}",
                    f"Unnormalized masses are {weights}, with normalizer Z={z}; the target mass is {weights[grid.index(target)]}/{z}.",
                    "For each grid point, multiply its prior mass by the data likelihood.",
                    "Sum all products to normalize, then divide the target product by that sum.", 0.0005)


def _hmc():
    # One leapfrog step for U(q)=q²/2, unit mass, epsilon=1.
    rows = [(2, 4), (4, 2), (2, 6)]
    for i, (q0, p0) in enumerate(rows, 1):
        eps = Fraction(1)
        p_half = Fraction(p0) - eps * q0 / 2
        q1 = Fraction(q0) + eps * p_half
        # Independent state-matrix calculation for the q coordinate.
        checked = (1 - eps * eps / 2) * q0 + eps * p0
        yield _item("hamiltonian_monte_carlo", i,
                    f"For HMC with U(q)=q²/2 and unit mass, one leapfrog step uses epsilon=1. Starting at q={q0}, p={p0}, what proposed position q' does the step produce?",
                    str(q1.numerator), str(checked.numerator), f"leapfrog_position_matrix_check_case_{i:02d}",
                    f"Half-kick p_(1/2)={p0}−q0/2={p_half}; drift gives q'={q0}+p_(1/2)={q1}.",
                    "Apply half a potential-gradient kick before the position drift.",
                    "Use p_(1/2)=p−epsilon*q/2, then q'=q+epsilon*p_(1/2).")


def _hmm():
    # Scores are log weights; each case has an explicit initial vector, transition matrix and emissions.
    rows = [
        ([0, -1], [[2, -1], [-1, 2]], [[3, 1, 2], [0, 4, 3]]),
        ([1, 0], [[1, 0], [0, 1]], [[2, 1, 0], [0, 3, 4]]),
        ([0, 2], [[1, -2], [-2, 1]], [[1, 4, 1], [2, 1, 5]]),
    ]
    for i, (initial, trans, emission) in enumerate(rows, 1):
        # Viterbi max-sum DP retains the winning predecessor for each ending state.
        dp = {s: (initial[s] + emission[s][0], (s,)) for s in (0, 1)}
        for t in range(1, 3):
            nxt = {}
            for state in (0, 1):
                options = [(score + trans[prev][state] + emission[state][t], path + (state,))
                           for prev, (score, path) in dp.items()]
                nxt[state] = max(options)
            dp = nxt
        best_score, best_path = max(dp.values())
        switches = sum(best_path[t] != best_path[t - 1] for t in (1, 2))
        # Independent exact enumeration of all 2^3 complete paths, including start and every edge.
        paths = list(product((0, 1), repeat=3))
        scores = [initial[path[0]] + sum(emission[path[t]][t] for t in range(3)) +
                  sum(trans[path[t - 1]][path[t]] for t in (1, 2)) for path in paths]
        max_score = max(scores)
        winners = [path for path, score in zip(paths, scores, strict=True) if score == max_score]
        if len(winners) != 1 or winners[0] != best_path or max_score != best_score:
            raise ValueError(f"HMM path is not a unique DP/enumeration match for case {i}")
        checked = sum(winners[0][t] != winners[0][t - 1] for t in (1, 2))
        yield _item("hidden_markov_models", i,
                    f"A two-state HMM has initial log weights {initial}, transition log-weight matrix {trans} (row=previous state, column=next), and emission log weights by state over three observations {emission}. Using Viterbi decoding, how many state switches occur on the highest-scoring path?",
                    str(switches), str(checked), f"hmm_full_path_enumeration_case_{i:02d}",
                    f"Viterbi backpointers recover path {best_path} with total log score {best_score}; count its adjacent state changes.",
                    "Add the initial state weight and first emission before processing transitions.",
                    "For each next state, retain the best previous state after adding transition and emission weights.")


def _lagrange():
    rows = [(12, 3), (20, 4), (18, 3)]
    for i, (total, ratio) in enumerate(rows, 1):
        result = total // 2
        # Substitution y=(total-x)/ratio makes f(x)=x(total-x)/ratio, centered at total/2.
        checked = total - ratio * Fraction(total, 2 * ratio)
        yield _item("lagrange_multipliers", i,
                    f"Maximize f(x,y)=xy subject to x+{ratio}y={total}, with x,y positive. What is the maximizing x?",
                    str(result), str(checked.numerator), f"lagrange_substitution_vertex_check_case_{i:02d}",
                    f"Stationarity gives x={ratio}y; together with the constraint this yields x={result}.",
                    "Set the objective gradient proportional to the constraint gradient.",
                    "Use the stationarity relation to eliminate y in the constraint.")


def _linear_recurrence():
    rows = [((2, 1), (1, 2), 5), ((3, 2), (2, 1), 5), ((4, 1), (1, 3), 4)]
    for i, (coeff, initial, n) in enumerate(rows, 1):
        seq = [*initial]
        for _ in range(2, n + 1):
            seq.append(coeff[0] * seq[-1] + coeff[1] * seq[-2])
        result = seq[n]
        # Independent coefficient expansion of a_n in the two initial values.
        weights = [1, 0]
        for _ in range(n - 1):
            weights = [coeff[0] * weights[0] + weights[1], coeff[1] * weights[0]]
        checked = weights[0] * initial[1] + weights[1] * initial[0]
        yield _item("linear_homogeneous_recurrences", i,
                    f"A sequence satisfies a_n={coeff[0]}a_(n−1)+{coeff[1]}a_(n−2), with a_0={initial[0]} and a_1={initial[1]}. Find a_{n}.",
                    str(result), str(checked), f"recurrence_initial_coefficient_expansion_case_{i:02d}",
                    f"Iterating from the initial values gives terms {seq} through a_{n}.",
                    "Use both previous terms at every recurrence step.",
                    "Start with the two given values and advance until the requested index.")


def _matrix_inverse():
    rows = [((2, 1, 1, 1), 1, 2), ((3, 1, 2, 1), 2, 1), ((1, 2, 1, 3), 1, 2)]
    for i, ((a, b, c, d), row, col) in enumerate(rows, 1):
        det = a * d - b * c
        # Primary solve: column col of A^-1 is the solution to A x=e_col.
        rhs = (1, 0) if col == 1 else (0, 1)
        result = (d * rhs[0] - b * rhs[1]) // det if row == 1 else (a * rhs[1] - c * rhs[0]) // det
        # Independent cofactor formula for the selected inverse entry.
        cofactors = ((d, -b), (-c, a))
        checked = cofactors[row - 1][col - 1] // det
        yield _item("matrix_inverse", i,
                    f"For A=[[{a},{b}],[{c},{d}]], find entry (row {row}, column {col}) of A⁻¹.",
                    str(result), str(checked), f"inverse_cofactor_independent_check_case_{i:02d}",
                    f"Solve A x=e_{col}; the requested coordinate x_{row} is {result}.",
                    "The requested inverse column solves A x=e_col.",
                    "Set the right-hand side to the requested identity column, then solve the 2×2 system.")


def _rank():
    rows = [[[1, 2, 3], [2, 4, 6], [1, 1, 0]], [[1, 0, 2], [0, 1, 3], [1, 1, 5]], [[1, 2, 0], [2, 4, 1], [3, 6, 1]]]
    for i, matrix in enumerate(rows, 1):
        work = [list(map(Fraction, row)) for row in matrix]
        pivots = 0
        for col in range(3):
            pivot = next((r for r in range(pivots, 3) if work[r][col]), None)
            if pivot is None:
                continue
            work[pivots], work[pivot] = work[pivot], work[pivots]
            scale = work[pivots][col]
            work[pivots] = [value / scale for value in work[pivots]]
            for r in range(3):
                if r != pivots:
                    factor = work[r][col]
                    work[r] = [x - factor * y for x, y in zip(work[r], work[pivots], strict=True)]
            pivots += 1
        result = pivots
        minors = [matrix[r1][c1] * matrix[r2][c2] - matrix[r1][c2] * matrix[r2][c1]
                  for r1, r2 in ((0, 1), (0, 2), (1, 2))
                  for c1, c2 in ((0, 1), (0, 2), (1, 2))]
        # Exact rank from minors: nonzero 3x3 determinant, else a nonzero 2x2 minor, else rank 1.
        a, b, c = matrix
        det = (a[0] * (b[1] * c[2] - b[2] * c[1]) - a[1] * (b[0] * c[2] - b[2] * c[0]) +
               a[2] * (b[0] * c[1] - b[1] * c[0]))
        checked = 3 if det else (2 if any(minors) else 1)
        yield _item("matrix_rank", i, f"Find the rank of the matrix {matrix}.", str(result), str(checked),
                    f"rank_minor_invariant_check_case_{i:02d}",
                    f"Row reduction yields {result} pivot rows.",
                    "Rank is the number of pivot rows after elimination.",
                    "Eliminate below pivots, swapping rows as needed, and count nonzero pivots.")


def _modelling():
    # Binary strings with no adjacent 1s: condition on the first symbol.
    rows = [6, 7, 8]
    for i, n in enumerate(rows, 1):
        seq = [1, 2]
        for _ in range(2, n + 1):
            seq.append(seq[-1] + seq[-2])
        result = seq[n]
        # Independent combinatorial count: choose k nonadjacent one positions among n slots.
        checked = sum(comb(n - k + 1, k) for k in range((n + 1) // 2 + 1))
        yield _item("modelling_with_recurrences", i,
                    f"How many length-{n} binary strings contain no adjacent 1s? Count all strings, including the all-zero string.",
                    str(result), str(checked), f"nonadjacent_position_combination_sum_case_{i:02d}",
                    f"Conditioning on the first symbol gives C_n=C_(n−1)+C_(n−2), with C_0=1 and C_1=2; recurrence terms through C_{n} are {seq}.",
                    "Separate strings beginning with 0 from those beginning with 1.",
                    "If the string begins with 1, its next bit is forced to 0; derive the two smaller counts.")


def generate(seed=0):
    del seed  # fixed cases make generation deterministic for all accepted seed values.
    makers = (_grid, _hmc, _hmm, _lagrange, _linear_recurrence, _matrix_inverse, _rank, _modelling)
    return [item for maker in makers for item in maker()]


if __name__ == "__main__":
    print(write_items(FAMILY, generate()))
