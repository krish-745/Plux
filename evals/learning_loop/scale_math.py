"""Deterministic, code-checked candidate questions for six thin maths pools."""

from __future__ import annotations

from hashlib import sha256

SKILLS = (
    "jacobians",
    "homogeneous_constant_coeff",
    "ode_systems",
    "continuity_one_var",
    "partial_orders",
    "naive_bayes_ai",
)
FORMS = ("derive", "apply", "diagnose", "transfer")
_GRAPHS = {
    "jacobians": "common",
    "homogeneous_constant_coeff": "common",
    "ode_systems": "common",
    "continuity_one_var": "common",
    "partial_orders": "cs",
    "naive_bayes_ai": "cs",
}
_SOURCE_ANCHORS = {
    "jacobians": "n_mex17_85a395_4bf82547; n_mex26_ae4dca_999d8b70",
    "homogeneous_constant_coeff": "n_max02_7ef4bb_3b3bbfa5; n_max02_7ef4bb_6bbee674",
    "ode_systems": "n_max02_48e420_9d067875; n_max02_cec4ca_2c7f434f; n_max02_cec4ca_aa748c56",
    "continuity_one_var": "n_max01_104620_a5576023; n_max01_7dc4d1_889441fe; n_max01_7dc4d1_ece0fddf",
    "partial_orders": "q_csx09_mse2013_d80f30_5_a; kg/cs/cse/courses/CSX09.json#partial_orders",
    "naive_bayes_ai": "note_priority_ai_naive_bayes_ai",
}


def _parameters(seed: int, skill: str, variant: int) -> tuple[int, int]:
    h = sha256(f"scale-math-v1:{seed}:{skill}:{variant}".encode()).digest()
    a = 2 + h[0] % 4 + variant * 7
    b = 1 + variant
    if a == b:
        b += 1
    return a, b


def _spec(skill: str, form: str, a: int, b: int):
    """Return a solved central task, with four distinct misconception-based options."""
    if skill == "jacobians":
        if form == "derive":
            key = str(a * b)
            stem = f"For u={a}x and v={b}y, what is ∂(u,v)/∂(x,y)?"
            work = f"The derivative matrix is diag({a}, {b}); its determinant is {a}·{b}={key}."
            wrong = [f"{a}+{b}", f"-{a * b}", "1"]
        elif form == "apply":
            key = str(a * b)
            stem = f"For (u,v)=({a}x,{b}y), set J=∂(u,v)/∂(x,y). What is the factor du dv/dx dy multiplying dx dy?"
            work = f"The Jacobian determinant is {a * b}; hence du dv={a * b} dx dy."
            wrong = [f"1/{a * b}", f"{a}+{b}", f"{a - b}"]
        elif form == "diagnose":
            key = f"{a * b}"
            stem = f"For u={a}x+y and v=x+{b}y, compute the Jacobian determinant ∂(u,v)/∂(x,y)."
            work = f"The matrix [[{a},1],[1,{b}]] has determinant {a}·{b}−1={a * b - 1}."
            key = str(a * b - 1)
            wrong = [str(-a * b), str(-(a + b)), "0"]
        else:
            key = f"1/{a * b}"
            stem = f"A coordinate map has Jacobian determinant {a * b}. What factor converts image area back to source area?"
            work = f"The forward map multiplies area by {a * b}. Inverting that scale divides by {a * b}."
            wrong = [str(a * b), f"1/{a + b}", "1"]
    elif skill == "homogeneous_constant_coeff":
        if form == "derive":
            stem = f"For y'' + ({b - a})y' - {a * b}y=0, which characteristic equation follows from y=e^(rx)?"
            work = f"Substitution gives r²+({b - a})r−{a * b}=0=(r−{a})(r+{b})."
            key = f"r^2+({b - a})r-{a * b}=0"
            wrong = [f"r^2+({b - a})r+{a * b}=0", f"r+({b - a})-{a * b}=0", f"r^2-({b - a})r-{a * b}=0"]
        elif form == "apply":
            key = f"C1 e^({a}x) + C2 e^(-{b}x)"
            stem = f"Solve y''+({b - a})y'−{a * b}y=0, where {a} and {b} are positive integers."
            work = f"The characteristic polynomial factors as (r−{a})(r+{b}); distinct roots give the two exponential terms."
            wrong = [f"C1 e^(-{a}x)+C2 e^({b}x)", f"(C1+C2*x)e^({a}x)", f"C1 cos({a}x)+C2 sin({a}x)"]
        elif form == "diagnose":
            key = "two independent exponential solutions"
            stem = f"The characteristic roots of a second-order constant-coefficient homogeneous ODE are {a} and {a}. What solution structure is required?"
            work = f"A repeated real root r={a} yields e^({a}x) and x e^({a}x), which are independent."
            key = f"C1 e^({a}x)+C2 x e^({a}x)"
            wrong = [f"C1 e^({a}x)+C2 e^({a}x)", f"C1 cos({a}x)+C2 sin({a}x)", f"C1 e^({a}x)+C2 e^(-{a}x)"]
        else:
            key = f"r^2+{a * a}=0"
            stem = f"For y''+{a * a}y=0, what characteristic equation and root type result?"
            work = f"Substitute y=e^(rx): r²+{a * a}=0, so roots are ±{a}i."
            wrong = [f"r^2-{a * a}=0 (real roots)", f"r+{a * a}=0 (one root)", f"r^2+{a * a}=1"]
    elif skill == "ode_systems":
        if form == "derive":
            key = f"lambda={a} and lambda={-b}"
            stem = f"For z'=[[{a},0],[0,{-b}]]z, what eigenvalues determine the modal rates?"
            work = f"The matrix is diagonal, so its eigenvalues are its diagonal entries {a} and {-b}."
            wrong = [f"lambda={a - b} only", f"lambda=±{a * b} only", f"lambda={a} and lambda={b}"]
        elif form == "apply":
            key = f"(C1 e^({a}t), C2 e^(-{b}t))"
            stem = f"Solve x'={a}x, y'=-{b}y with initial values x(0)=C1 and y(0)=C2."
            work = f"Each uncoupled scalar equation integrates separately: x=C1e^({a}t), y=C2e^(-{b}t)."
            wrong = [f"(C1 e^(-{a}t), C2 e^({b}t))", f"(C1+{a}t,C2-{b}t)", f"(C1 e^({a + b}t),C2 e^({a - b}t))"]
        elif form == "diagnose":
            key = f"coupled; eigenvalues are 0 and {a + b}"
            stem = f"For A=[[{a},{a}],[{b},{b}]], is z'=Az coupled, and what are its eigenvalues?"
            work = f"Off-diagonal terms couple coordinates. The rank-one matrix has trace {a + b} and determinant zero, so eigenvalues are 0 and {a + b}."
            wrong = [
                "uncoupled; eigenvalues are the diagonal entries",
                f"coupled; eigenvalues are {a} and {b}",
                f"uncoupled; eigenvalues are 0 and {a + b}",
            ]
        else:
            key = "one mode grows and one decays"
            stem = f"A system matrix has real eigenvalues {a} and -{b}. What long-term modal behavior follows?"
            work = f"The eigenmode for positive eigenvalue {a} grows exponentially; the mode for negative eigenvalue -{b} decays."
            wrong = ["both modes decay", "both modes grow", "both modes remain constant"]
    elif skill == "continuity_one_var":
        c = a
        if form == "derive":
            key = str(c)
            stem = f"Set f(x)=(x²−{c * c})/(x−{c}) for x≠{c}, and f({c})=L. Which L makes f continuous at x={c}?"
            work = f"Factor the numerator as (x−{c})(x+{c}); the limit is 2{c}, so L={2 * c}."
            key = str(2 * c)
            wrong = [str(c), str(-2 * c), "0"]
        elif form == "apply":
            key = "continuous at 0"
            stem = f"Let f(x)=x sin({a}/x) for x≠0 and f(0)=0. Is f continuous at 0?"
            work = f"Since |x sin({a}/x)|≤|x|→0, the limit equals f(0)=0."
            wrong = ["discontinuous: sin(1/x) has no limit", "continuous only if f(0)=1", "the limit is undefined"]
        elif form == "diagnose":
            key = "discontinuous at 0"
            stem = f"Define f(x)={a} for rational x and {-b} for irrational x. Is f continuous at 0?"
            work = f"Every neighborhood of 0 contains rational and irrational inputs, with distinct values {a} and {-b}; therefore the limit does not exist."
            wrong = [f"continuous; f(0)={a}", f"continuous with limit {-b}", "continuous at every point"]
        else:
            key = str(a + 2 * b)
            stem = (
                f"A piecewise function equals {a}x+{b} for x<1, and kx−{b} for x≥1. "
                "For which k do the two pieces join continuously?"
            )
            work = f"The left limit is {a + b}. The right limit and value are k−{b}, so k={key}."
            wrong = [str(a + b), str(a), str(a - 2 * b)]
    elif skill == "partial_orders":
        n = a
        if form == "derive":
            key = "reflexive, antisymmetric, transitive"
            stem = f"On the positive divisors of {a}, let x≤ₚy mean x divides y. Which three properties make ≤ₚ a partial order?"
            work = "Divisibility is reflexive, antisymmetric, and transitive; not every pair of divisors must be comparable."
            wrong = [
                "reflexive, symmetric, transitive",
                "irreflexive, antisymmetric, transitive",
                "reflexive, antisymmetric, total",
            ]
        elif form == "apply":
            key = str(n * n)
            stem = f"In the divisibility poset of positive divisors of {n * n}, what is the least upper bound of {n} and {n * n}?"
            work = f"Under divisibility, an upper bound is divisible by both; {n * n} itself is the least such element."
            wrong = [str(n), str(n * n * n), "1"]
        elif form == "diagnose":
            key = "a chain"
            stem = f"In the divisibility order on {{1, {a}, {a * b}}}, every pair is comparable. What special type of poset is this?"
            work = "Pairwise comparability is totality; such a partially ordered set is a chain (total order)."
            wrong = ["an antichain", "a lattice necessarily with two distinct elements", "a Hasse cycle"]
        else:
            middle, last = a + b, a + 2 * b
            key = f"({a},{last})"
            stem = (
                f"In the chain {a} < {middle} < {last}, which strict relation belongs to the order but is not a cover?"
            )
            work = f"{a} precedes {last} through {middle}, so the two are comparable but do not form a cover."
            wrong = [f"({a},{middle})", f"({middle},{last})", f"({last},{a})"]
    else:  # naive Bayes
        if form == "derive":
            count = b + 1
            features = [f"x{i}" for i in range(1, count + 1)]
            terms = "·".join(f"P({f}|C)" for f in features)
            joined = ", ".join(features)
            key = f"P(C)·{terms}"
            stem = (
                f"Given {count} conditionally independent features {joined}, how does naive Bayes factor P(C,{joined})?"
            )
            work = f"Multiply the prior once by each class-conditional likelihood: P(C)·{terms}."
            wrong = [
                " + ".join(["P(C)", *[f"P({f}|C)" for f in features]]),
                "·".join(["P(C)", *[f"P({f})" for f in features]]),
                "·".join(f"P({f}|C)" for f in features),
            ]
        elif form == "apply":
            key = "class A"
            stem = (
                f"For a binary feature x, scores are P(A)P(x|A)={a}·{b} and P(B)P(x|B)={b}·{a + 1}. Which class wins?"
            )
            work = f"Compare unnormalized posteriors: A={a * b}, B={b * (a + 1)}; B wins."
            key = "class B"
            wrong = ["class A", "tie because priors are omitted", "cannot compare without normalizing each feature"]
        elif form == "diagnose":
            key = "smooth the zero count"
            stem = f"For class C{a}, feature F{b} has count zero. What standard adjustment prevents its unsmoothed likelihood from becoming zero?"
            work = "Additive (Laplace) smoothing adds a positive pseudocount to each category before computing likelihoods."
            wrong = [
                "delete the feature",
                "set every class prior to zero",
                "multiply the zero by the prior after classification",
            ]
        else:
            key = "conditional independence given the class"
            stem = f"For features {', '.join(f'X{i}' for i in range(1, a + 1))}, what assumption lets naive Bayes multiply their likelihoods conditioned on class C?"
            work = "Naive Bayes assumes each feature is conditionally independent of the others given the class label."
            wrong = [
                "features are marginally independent in all populations",
                "classes are independent of features",
                "the class labels are uniformly distributed",
            ]
    return stem, key, wrong, work


def _explanations(skill: str, form: str, key: str, options: list[str], solution: str) -> dict[str, str]:
    """Give every distractor an explicit reason tied to the governing rule."""
    rules = {
        "jacobians": "For a 2×2 map the determinant is ad−bc; area uses |∂(u,v)/∂(x,y)|, while the reverse change uses its reciprocal.",
        "homogeneous_constant_coeff": "Substituting y=e^(rx) gives the characteristic polynomial; roots, multiplicity, and real/complex type determine the independent solution terms.",
        "ode_systems": "A system solution must satisfy every component equation; eigenvalues determine modal rates and the signs determine growth or decay.",
        "continuity_one_var": "Continuity at c requires the two-sided limit to exist and equal the defined value f(c).",
        "partial_orders": "A partial order is reflexive, antisymmetric, and transitive; a Hasse representation keeps only cover pairs.",
        "naive_bayes_ai": "Naive Bayes multiplies the class prior by each feature likelihood conditioned on that class; smoothing changes zero counts before likelihood calculation.",
    }
    return {
        "ABCD"[i]: (
            solution
            if value == key
            else f"{value} is not correct: {rules[skill]} Applying that rule to the stated inputs gives {key}."
        )
        for i, value in enumerate(options)
    }


def generate(seed: int = 0) -> dict[str, list[dict]]:
    """Return six exact-graph pools of 12 seeded MCQs, with keys computed in code."""
    if not isinstance(seed, int):
        raise TypeError("seed must be an integer")
    groups = {"common": [], "cs": []}
    for skill in SKILLS:
        for slot in range(12):
            form = FORMS[slot // 3]
            a, b = _parameters(seed, skill, slot % 3)
            stem, key, wrong, solution = _spec(skill, form, a, b)
            # Keep every distractor substantive and fail loudly if authoring creates a collision.
            options = [key, *wrong]
            if len(set(options)) != 4:
                raise AssertionError((skill, form, options))
            shift = (seed + slot + int.from_bytes(sha256(skill.encode()).digest()[:2], "big")) % 4
            options = options[shift:] + options[:shift]
            row = {
                "id": f"g_scale_math_{skill}_{seed}_{slot + 1:02d}",
                "format": "mcq",
                "question_text": stem,
                "options": options,
                "answer": "ABCD"[options.index(key)],
                "solution": solution,
                "option_explanations": _explanations(skill, form, key, options, solution),
                "reasoning_form": f"{skill}_{form}",
                "tests": [{"skill": skill, "w": 1.0}],
                "provenance": {
                    "kind": "original",
                    "reference": f"PRD v2 QB-01/QB-02; {_SOURCE_ANCHORS[skill]}",
                    "anchor": skill,
                    "quote": False,
                },
                "needs_figure": False,
            }
            groups[_GRAPHS[skill]].append(row)
    return groups
