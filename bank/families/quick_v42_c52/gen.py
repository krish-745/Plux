"""Small, independently checkable numeric items for bank v42 chunk 52."""

from itertools import combinations

from bank.common import PARTS, write_items
from bank.families.quick_check import Case, numeric_key

FAMILY = "quick_v42_c52"
UNITS = (
    "ts_neural_models",
    "ts_outliers_anomalies",
    "tsp_as_lp",
    "vae_variants",
    "var_models",
    "wishart_distribution",
)


def _case(unit, prompt, result, checked, method, nudge, step, work):
    if result != checked:
        raise ValueError(f"{unit}: {method} disagrees for {prompt}")
    return Case(prompt, work, result, checked, method, nudge, step)


def _neural_cases():
    for inputs, hidden, outputs in ((2, 3, 1), (3, 2, 2), (4, 3, 2)):
        result = inputs * hidden + hidden + hidden * outputs + outputs
        enumerated = sum(1 for _ in range(inputs) for _ in range(hidden))
        enumerated += sum(1 for _ in range(hidden))
        enumerated += sum(1 for _ in range(hidden) for _ in range(outputs))
        enumerated += sum(1 for _ in range(outputs))
        yield _case(
            UNITS[0],
            f"A fully connected one-hidden-layer forecaster has {inputs} inputs, {hidden} hidden units, and {outputs} outputs. How many weights and biases does it have?",
            result, enumerated, "layer parameter formula + enumerated connections and biases",
            "Count each connection weight and each unit bias.",
            "Add input-to-hidden weights, hidden biases, hidden-to-output weights, and output biases.",
            f"The two weight matrices and bias vectors contain {result} parameters altogether.",
        )


def _outlier_cases():
    samples = (
        [1, 2, 3, 4, 5, 6, 7, 20],
        [0, 2, 4, 6, 8, 10, 12, 30],
        [-5, -2, 0, 1, 2, 3, 4, 25],
    )
    for values in samples:
        ordered = sorted(values)
        lower, upper = ordered[:4], ordered[4:]
        q1 = (lower[1] + lower[2]) / 2
        q3 = (upper[1] + upper[2]) / 2
        iqr = q3 - q1
        lo, hi = q1 - 1.5 * iqr, q3 + 1.5 * iqr
        result = sum(value < lo or value > hi for value in ordered)
        enumerated = len([value for value in values if value < lo]) + len([value for value in values if value > hi])
        yield _case(
            UNITS[1],
            f"Using Tukey's 1.5-IQR rule with quartiles defined as the medians of the lower and upper halves, how many values in {values} are outliers?",
            result, enumerated, "quartile fence calculation + separate lower/upper enumeration",
            "Sort the data, split it into equal halves, then find each half's median.",
            f"Compare every value with the fences {lo:g} and {hi:g}; count values outside them.",
            f"The IQR is {iqr:g}; the fences are {lo:g} and {hi:g}, so {result} value(s) lie outside.",
        )


def _tsp_cases():
    for vertices in (4, 5, 6):
        result = vertices * (vertices - 1) // 2
        edges = list(combinations(range(vertices), 2))
        enumerated = len(edges)
        yield _case(
            UNITS[2],
            f"A symmetric TSP uses one binary decision variable x_ij for each undirected edge between {vertices} cities. How many edge variables are in its LP formulation?",
            result, enumerated, "complete-graph edge formula + enumerated unordered city pairs",
            "An undirected edge is an unordered pair of distinct cities.",
            "List each pair once; swapping the two city labels does not create another variable.",
            f"There are {result} unordered pairs of distinct cities, hence {result} edge variables.",
        )


def _vae_cases():
    for beta, reconstruction, kl_terms in ((2, 3, [1, 2]), (3, 4, [1, 1, 2]), (4, 2, [2, 1, 1])):
        kl = sum(kl_terms)
        result = reconstruction + beta * kl
        independently_weighted = reconstruction + sum(beta * term for term in kl_terms)
        yield _case(
            UNITS[3],
            f"For a beta-VAE loss L = reconstruction loss + beta times KL loss, let beta={beta}, reconstruction loss={reconstruction}, and KL terms be {kl_terms}. What is L?",
            result, independently_weighted, "beta-VAE objective + termwise weighted KL sum",
            "First total the KL terms, then apply beta.",
            "Multiply each KL term by beta and add the reconstruction loss.",
            f"The KL total is {kl}; the objective is {reconstruction} + {beta}×{kl} = {result}.",
        )


def _var_cases():
    for variables, lags in ((2, 1), (2, 2), (3, 2)):
        result = variables * (variables * lags + 1)
        terms = [(equation, lag, source)
                 for equation in range(variables)
                 for lag in range(1, lags + 1)
                 for source in range(variables)]
        intercepts = [(equation, "intercept") for equation in range(variables)]
        enumerated = len(terms) + len(intercepts)
        yield _case(
            UNITS[4],
            f"A VAR({lags}) with {variables} variables has one unrestricted coefficient per lagged variable in each equation and one intercept per equation. How many coefficients are estimated?",
            result, enumerated, "VAR coefficient formula + equation/lag/source enumeration",
            "Each equation has one coefficient for each variable at each lag.",
            "Count those lagged-variable coefficients and add one intercept for every equation.",
            f"There are {len(terms)} lagged-variable coefficients and {len(intercepts)} intercepts, totaling {result}.",
        )


def _wishart_cases():
    for degrees, diagonal in ((3, [1, 2]), (4, [1, 2, 3]), (5, [2, 1, 2, 1])):
        result = degrees * sum(diagonal)
        repeated_sum = sum(sum(diagonal) for _ in range(degrees))
        yield _case(
            UNITS[5],
            f"If X has a Wishart distribution W_p(nu, S) with nu={degrees} and scale matrix S whose diagonal is {diagonal}, what is E[trace(X)]?",
            result, repeated_sum, "Wishart mean trace nu·trace(S) + repeated-trace accumulation",
            "The Wishart mean matrix is nu times S.",
            "The trace is the sum of diagonal entries, so multiply that sum by nu.",
            f"The scale trace is {sum(diagonal)}; therefore E[trace(X)] = {degrees}×{sum(diagonal)} = {result}.",
        )


BUILDERS = (_neural_cases, _outlier_cases, _tsp_cases, _vae_cases, _var_cases, _wishart_cases)


def generate():
    items = []
    for unit, builder in zip(UNITS, BUILDERS, strict=True):
        unit_cases = list(builder())
        if len(unit_cases) < 3:
            raise ValueError(f"{unit_cases[0].method}: fewer than three cases")
        for index, case in enumerate(unit_cases, 1):
            answer = numeric_key(case.result)
            parts = dict(zip(PARTS, ((2, 2, 1, 1), (2, 3, 2, 2), (3, 3, 3, 3))[index - 1], strict=True))
            items.append({
                "id": f"g_{FAMILY}_{unit}_{index:02d}",
                "family": FAMILY,
                "question_text": case.prompt,
                "source_kind": "generated",
                "needs_figure": False,
                "checked_by": case.method,
                "key_receipt": {"method": case.method, "value": str(case.checked)},
                "solution": f"{case.work} The result is {case.result}.",
                "hint": {"nudge": case.nudge, "step": case.step},
                "tests": [{"skill": unit, "w": 1.0}],
                "format": "numeric",
                "answer": answer,
                "answer_value": float(answer),
                "tolerance": 0,
                "difficulty_parts": parts,
                "difficulty_raw": sum(parts.values()),
            })
    return items


if __name__ == "__main__":
    write_items(FAMILY, generate())
