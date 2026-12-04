"""Generate held-prerequisite objective items for DATA chunk 02."""

from decimal import Decimal
from fractions import Fraction
from itertools import combinations

from bank.common import write_items

FAMILY = "quick_held_c02"


def _item(items, skill, stem, value, independent, work, nudge, step, places=None):
    if value != independent:
        raise ValueError(f"{skill}: key {value} disagrees with independent result {independent}")
    k = sum(1 for it in items if it["tests"][0]["skill"] == skill) + 1
    if places is None:
        answer, tolerance = str(value), 0
    else:
        scaled = Fraction(value) * 10 ** places
        if scaled.denominator == 2:
            raise ValueError(f"{skill}: key {value} is a rounding tie")
        answer = f"{Decimal(round(scaled)).scaleb(-places):.{places}f}"
        tolerance = 0.5 * 10 ** -places
        stem += f" Give your answer rounded to {places} decimal places."
    items.append({
        "id": f"g_{FAMILY}_{skill}_{k:02d}", "family": FAMILY,
        "question_text": stem, "source_kind": "generated", "needs_figure": False,
        "checked_by": "independent exact computation",
        "key_receipt": {"method": "independent exact computation", "value": answer},
        "solution": f"{work} The result is {answer}.",
        "hint": {"nudge": nudge, "step": step},
        "tests": [{"skill": skill, "w": 1.0}],
        "difficulty_parts": {"calculation": 2, "concepts": 2, "insight": 1, "length": 1},
        "difficulty_raw": 6, "format": "numeric", "answer": answer,
        "answer_value": float(answer), "tolerance": tolerance,
    })


def generate():
    items = []
    # Silhouette: actual clusters include the focal point, excluded from a(i).
    clusters = [([0, 2, 4], [8, 10]), ([0, 1, 5], [9, 11]), ([-2, 0, 6], [1, 2])]
    for own_cluster, other_cluster in clusters:
        point = 0
        own_peers = [x for x in own_cluster if x != point]
        a = Fraction(sum(abs(point-x) for x in own_peers), len(own_peers))
        b = Fraction(sum(abs(point-x) for x in other_cluster), len(other_cluster))
        value = (b - a) / max(a, b)
        # Sum the distances to the left and to the right separately.
        def side_mean(values):
            left = [x for x in values if x < point]
            right = [x for x in values if x >= point]
            return Fraction(point * len(left) - sum(left) + sum(right) - point * len(right), len(values))

        direct_a = side_mean(own_peers)
        direct_b = side_mean(other_cluster)
        assert direct_a == a and direct_b == b
        _item(items, "cluster_evaluation",
              f"In one dimension, point x=0 belongs to cluster A={own_cluster}, and cluster B={other_cluster}. Excluding x itself, compute its mean distance a to A and mean distance b to B. Using s=(b-a)/max(a,b), what is its silhouette score?",
              value, (direct_b-direct_a)/max(direct_a, direct_b), f"The mean distances are a={a} and b={b}; divide b-a by {max(a, b)}.",
              "Compare the two average distances.", "Subtract a from b, then divide by the larger distance.", 4)

    # Decision tree: explicitly trace thresholds; cross-check by applying masks.
    trees = [([1, 3, 5], 2), ([0, 2, 4, 6], 1), ([2, 3, 6], 3)]
    for rows, t1 in trees:
        paths = []
        for x in rows:
            if x <= 3:
                paths.append(1 if x <= t1 else 2)
            else:
                paths.append(2)
        mask = sum(1 for x in rows if (x <= 3 and x > t1) or x > 3)
        _item(items, "decision_tree_intro",
              f"A decision tree first tests x <= 3. The left child predicts class 1 if x <= {t1} and class 2 otherwise. The right child predicts class 2. For input values {rows}, how many reach a leaf predicting class 2?",
              sum(prediction == 2 for prediction in paths), mask,
              "Route every row through the stated tests and count the class-2 prediction leaves.",
              "Separate rows with x <= 3 from rows with x > 3.", "For the left side apply its threshold; every right-side row is class 2.")

    # Variance threshold on population variance. Independent pairwise formula.
    datasets = [(([0, 2, 4], [1, 1, 2]), 1), (([1, 3, 5], [0, 0, 6]), 2),
                (([0, 1, 2, 3], [1, 2, 1, 2]), 2)]
    for columns, threshold in datasets:
        variances, pairwise = [], []
        for values in columns:
            count = len(values)
            mean = Fraction(sum(values), count)
            variances.append(sum((Fraction(v) - mean) ** 2 for v in values) / count)
            pairwise.append(sum(Fraction(left - right) ** 2 for left, right in combinations(values, 2)) / count ** 2)
        _item(items, "feature_selection",
              f"A variance filter keeps a feature when its population variance is at least {threshold}. Feature A has values {columns[0]} and feature B has values {columns[1]}. How many features are kept?",
              sum(var >= threshold for var in variances), sum(var >= threshold for var in pairwise),
              f"The population variances are {variances[0]} and {variances[1]}. Compare each with {threshold}.",
              "Use the mean and average squared deviation.", "Keep the feature exactly when variance >= threshold.")

    # Pseudolabel rule counts, independently enumerate accepted IDs.
    pools = [([(0.95, True), (0.80, True), (0.99, False)], 0.9),
             ([(0.91, True), (0.90, False), (0.94, True)], 0.9),
             ([(0.97, True), (0.89, True), (0.93, False)], 0.9)]
    for scores, cutoff in pools:
        confidence_pass = {i for i, (confidence, _agree) in enumerate(scores) if confidence >= cutoff}
        agreement_pass = {i for i, (_confidence, agree) in enumerate(scores) if agree}
        eligible = [i for i, (confidence, agree) in enumerate(scores) if confidence >= cutoff and agree]
        cross = len(confidence_pass.intersection(agreement_pass))
        _item(items, "semi_supervised_learning",
              f"Keep a pseudolabel only when confidence is at least {cutoff} and two classifiers agree. The unlabeled examples have (confidence, agree) values {scores}. How many pseudolabels are retained?",
              len(eligible), cross, f"The eligible example indices are {eligible}.",
              "Apply both conditions to each unlabeled example.", "Count examples meeting confidence >= cutoff and agreement.")

    # Independent coordinates: unconstrained particles minus independent holonomic constraints.
    systems = [(3, ((1, "x"),)), (4, ((1, "x"), (2, "z"))), (5, ((3, "y"), (5, "x")))]
    for particles, pins in systems:
        dof = 3 * particles - len(pins)
        coordinates = {(particle, axis) for particle in range(1, particles + 1) for axis in "xyz"}
        fixed = ", ".join(f"particle {particle}'s {axis}-coordinate" for particle, axis in pins)
        _item(items, "generalised_coordinates_phase_space",
              f"A system has {particles} point particles in 3D. The following coordinates are fixed at zero: {fixed}. Assuming no other constraints, how many independent generalized coordinates are needed?",
              dof, len(coordinates.difference(pins)),
              f"There are 3 coordinates per particle. Each of the {len(pins)} fixed coordinates removes one independent variable.",
              "Start with three coordinates for every particle.", "Subtract the number of independent constraints from 3N.")

    # Orthographic isometric projection: exact squared lengths avoid radicals.
    for length, axis_name in [(3, "x"), (6, "y"), (9, "z")]:
        primary = Fraction(length**2) - Fraction(length**2, 3)
        # Camera-basis coordinates have squared lengths summing to 2L^2/3.
        axis = "xyz".index(axis_name)
        horizontal = (1, -1, 0)[axis] * length
        vertical = (1, 1, -2)[axis] * length
        camera_basis = Fraction(horizontal**2, 2) + Fraction(vertical**2, 6)
        _item(items, "isometric_scale_views",
              f"Use orthographic projection onto the plane perpendicular to viewing direction (1,1,1). An edge of length {length} units lies along the positive {axis_name}-axis. What is the square of its projected length, in square units?",
              primary, camera_basis,
              f"The component along the unit viewing direction has squared length {Fraction(length**2, 3)}; subtract it from {length**2}.",
              "Orthographic projection removes the component parallel to the viewing direction.",
              "Subtract the squared parallel component from the edge's squared length.")

    # Separable linear IVPs with finite exact values; substitution checks each solution.
    for power, initial, x in [(2, 1, 3), (3, 2, 2), (4, 1, 1)]:
        exact = initial * (1 + x) ** power
        # The ODE gives (n+1)c[n+1] = (power-n)c[n] for the polynomial coefficients.
        coefficient = Fraction(initial)
        evaluated = coefficient
        for n in range(power):
            coefficient *= Fraction(power - n, n + 1)
            evaluated += coefficient * x ** (n + 1)
        _item(items, "separable_linear_first_order",
              f"For x >= 0, solve the initial-value problem (1+x)y'={power}y, y(0)={initial}. What is y({x})?",
              exact, evaluated, f"Separation gives y(x)=C(1+x)^{power}. The initial value fixes C={initial}.",
              "Divide by y and by 1+x to separate the variables.", "Integrate both sides and use y(0) to find C.")
    return items


if __name__ == "__main__":
    output = write_items(FAMILY, generate())
    print(output)
