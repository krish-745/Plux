"""Numeric quick checks for v41 chunk C31."""

from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP, localcontext
from fractions import Fraction
from itertools import product

from bank.common import PARTS, write_items


FAMILY = "quick_v41_c31"


@dataclass(frozen=True)
class Case:
    prompt: str
    work: str
    result: int | Fraction
    checked: int | Fraction
    method: str
    nudge: str
    step: str
    precision: int | None = None


def _type_system_cases():
    """Count unification classes by disjoint sets; verify by graph traversal."""
    scenarios = [
        (["A", "B", "C", "D", "E"], (("A", "B"), ("B", "C"))),
        ([f"T{i}" for i in range(7)], (("T0", "T1"), ("T2", "T3"), ("T1", "T2"), ("T4", "T5"))),
        (["P", "Q", "R", "S", "U", "V"], (("P", "Q"), ("R", "S"), ("S", "R"))),
    ]
    out = []
    for names, constraints in scenarios:
        parent = {name: name for name in names}

        def find(name):
            while parent[name] != name:
                parent[name] = parent[parent[name]]
                name = parent[name]
            return name

        for left, right in constraints:
            parent[find(left)] = find(right)
        result = len({find(name) for name in names})

        graph = {name: set() for name in names}
        for left, right in constraints:
            graph[left].add(right)
            graph[right].add(left)
        unseen = set(names)
        components = 0
        while unseen:
            components += 1
            stack = [unseen.pop()]
            while stack:
                for neighbor in graph[stack.pop()] & unseen:
                    unseen.remove(neighbor)
                    stack.append(neighbor)
        checked = components
        labels = ", ".join(f"{a}={b}" for a, b in constraints)
        out.append(Case(
            f"A simple type unifier has variables {names} and equality constraints {labels}. "
            "After taking transitive equality into account, how many distinct type classes remain? "
            "Variables absent from constraints remain their own classes.",
            f"The constraints merge {len(names) - result} classes, so {len(names)} - "
            f"{len(names) - result} = {result} distinct classes remain.",
            result, checked, "disjoint-set unification; independently counted constraint-graph components",
            "Each equality merges the two variables' current type classes.",
            "Apply equalities transitively; a variable not mentioned in an equality is still one class.",
        ))
    return out


def _url_shortener_cases():
    """Compute fixed-length code capacity; verify by enumerating every code."""
    scenarios = ((3, 4), (4, 3), (5, 2))
    alphabet = "ABCD"
    out = []
    for length, symbols in scenarios:
        result = symbols ** length
        checked = sum(1 for _ in product(alphabet[:symbols], repeat=length))
        out.append(Case(
            f"A toy URL shortener uses the first {symbols} symbols of {alphabet!r}. "
            f"How many distinct codes of exactly {length} symbols can it issue? "
            "Symbols may repeat, every symbol may appear first, and each code is assigned once.",
            f"There are {symbols} choices in each of {length} positions: "
            f"{symbols}^{length} = {result} codes.",
            result, checked, "multiplication rule; independently enumerated all fixed-length strings",
            "Choose a symbol independently for each code position.",
            "Count only strings of the stated exact length; repetitions and every leading symbol are allowed.",
        ))
    return out


def _vanishing_gradient_cases():
    """Multiply layer derivatives exactly; verify with a reverse-pass simulation."""
    factors_by_case = ((Fraction(1, 2),) * 3,
                       (Fraction(1, 2),) * 5,
                       (Fraction(1, 2),) * 7)
    out = []
    for factors in factors_by_case:
        result = Fraction(1)
        for factor in factors:
            result *= factor
        propagated = Fraction(1)
        for derivative in reversed(factors):
            propagated = propagated * derivative
        steps = len(factors)
        out.append(Case(
            f"In a scalar network, the local derivative at each of {steps} successive layers is 0.5. "
            f"If the output gradient is 1, what is the input gradient? Enter a decimal rounded to {steps} places.",
            f"The chain rule multiplies the {steps} local derivatives: 1 × "
            f"(1/2)^{steps} = {result}; as an exact decimal this is "
            f"{_decimal_key(result, steps)}.",
            result, propagated, "exact chain-rule product; independently simulated reverse gradient propagation",
            "Backpropagation multiplies the incoming gradient by each local derivative.",
            "Propagate from output to input through every layer; include all stated factors and give the exact decimal.",
            precision=steps,
        ))
    return out


def _vector_db_cases():
    """Compute dense-vector payload size; verify by summing each stored coordinate."""
    scenarios = ((32, 64, 4, 1, None),
                 (128, 64, 4, 1, 2),
                 (50, 96, 2, 3, None))
    out = []
    for vectors, dimensions, bytes_per_value, replicas, precision in scenarios:
        result = vectors * dimensions * bytes_per_value * replicas
        checked = sum(bytes_per_value for _ in range(vectors)
                      for _ in range(dimensions) for _ in range(replicas))
        request = (f"Report the payload in bytes rounded to {precision} decimal places."
                   if precision is not None else "Report the exact payload in bytes.")
        out.append(Case(
            f"A vector store holds {vectors} dense vectors of {dimensions} coordinates each. "
            f"Each coordinate uses {bytes_per_value} bytes, and there are {replicas} full copies. "
            f"{request} Count vector payload only: no metadata, index, or padding.",
            f"One copy uses {vectors} × {dimensions} × {bytes_per_value} = "
            f"{vectors * dimensions * bytes_per_value} bytes; {replicas} copies use "
            f"{result} bytes{f', or {_decimal_key(result, precision)} at the requested precision' if precision is not None else ''}.",
            result, checked,
            "dimension × count × element-width × replicas; independently summed every coordinate copy",
            "Multiply vector count by dimensions to get stored coordinates.",
            "Multiply by bytes per coordinate and by the number of full copies; omit metadata and index overhead.",
            precision=precision,
        ))
    return out


def _weight_initialization_cases():
    """Compute Xavier variance; verify from its uniform-distribution bound."""
    scenarios = ((16, 32), (64, 192), (128, 128))
    out = []
    for fan_in, fan_out in scenarios:
        result = Fraction(2, fan_in + fan_out)
        # Xavier uniform has bound sqrt(6/(fan_in + fan_out)); variance is bound^2 / 3.
        bound_squared = Fraction(6, fan_in + fan_out)
        checked = bound_squared / 3
        out.append(Case(
            f"Xavier/Glorot uniform initialization uses fan-in {fan_in} and fan-out {fan_out}. "
            "What is the variance of one initialized weight? Enter a decimal rounded to 4 places.",
            f"Its symmetric interval has half-width sqrt(6/({fan_in}+{fan_out})); a uniform "
            f"distribution on [-a, a] has variance a²/3. Thus the variance is "
            f"(6/{fan_in + fan_out})/3 = {result}, or {_decimal_key(result, 4)}. "
            "The interval endpoints are included and do not change the continuous variance.",
            result, checked, "Xavier variance formula; independently derived as uniform bound squared divided by 3",
            "For a uniform interval [-a, a], variance is a²/3.",
            "Square the Xavier half-width, divide by 3, then round the variance to 4 places.",
            precision=4,
        ))
    return out


BUILDERS = {
    "x_type_system": _type_system_cases,
    "x_url_shortener": _url_shortener_cases,
    "x_vanishing_gradients": _vanishing_gradient_cases,
    "x_vector_dbs_faiss_pinecone_pgvector": _vector_db_cases,
    "x_weight_initialization": _weight_initialization_cases,
}

SKIPPED = {
    "x_visualization_matplotlib": "A numeric-only check cannot establish whether a Matplotlib visualization communicates the data correctly without inspecting or judging the figure.",
    "x_visualization_plotly": "A numeric-only check cannot establish whether an interactive Plotly visualization communicates the data correctly without inspecting or judging the figure.",
    "x_visualization_seaborn": "A numeric-only check cannot establish whether a Seaborn visualization communicates the data correctly without inspecting or judging the figure.",
}


def _decimal_key(value, precision):
    value = Fraction(value)
    with localcontext() as context:
        context.prec = 40
        decimal = Decimal(value.numerator) / Decimal(value.denominator)
        quantum = Decimal(1).scaleb(-precision)
        return format(decimal.quantize(quantum, rounding=ROUND_HALF_UP), f".{precision}f")


def generate():
    items = []
    for skill, builder in sorted(BUILDERS.items()):
        for index, case in enumerate(builder(), start=1):
            if case.result != case.checked:
                raise ValueError(f"{skill}: independent check disagrees for {case.prompt}")
            if case.precision is None:
                answer = str(case.result.numerator if isinstance(case.result, Fraction)
                             and case.result.denominator == 1 else case.result)
                tolerance = 0
            else:
                answer = _decimal_key(case.result, case.precision)
                tolerance = 0.5 * 10 ** -case.precision
                case = Case(case.prompt + f" (Answer rounded to {case.precision} places.)",
                            case.work, case.result, case.checked, case.method,
                            case.nudge, case.step, case.precision)
            parts = dict(zip(PARTS, (2, 2, 1, 1), strict=True))
            item = {
                "id": f"g_{FAMILY}_{skill}_{index:02d}",
                "family": FAMILY,
                "question_text": case.prompt,
                "source_kind": "generated",
                "needs_figure": False,
                "checked_by": case.method,
                "key_receipt": {"method": case.method, "value": str(case.checked)},
                "solution": f"{case.work} The result is {answer}.",
                "hint": {"nudge": case.nudge, "step": case.step},
                "tests": [{"skill": skill, "w": 1.0}],
                "difficulty_parts": parts,
                "difficulty_raw": sum(parts.values()),
                "format": "numeric",
                "answer": answer,
                "answer_value": float(answer),
                "tolerance": tolerance,
            }
            items.append(item)
    return items


if __name__ == "__main__":
    write_items(FAMILY, generate())
