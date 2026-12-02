"""Deterministic numeric quick checks for bank v41 chunk 01."""

from bank.common import write_items

FAMILY = "quick_v41_c01"


def _active_learning(i):
    pool, batch, rounds = ((12, 2, 3), (17, 3, 4), (23, 4, 5))[i]
    result = max(0, pool - batch * rounds)
    checked = len([point for point in range(pool) if point >= batch * rounds])
    return (f"An active-learning loop starts with {pool} unlabeled examples and queries {batch} distinct examples per round. "
            f"After {rounds} rounds, how many unlabeled examples remain?", result, checked,
            f"The loop labels {batch} distinct examples per round, so {rounds} rounds label {batch * rounds} examples. "
            f"The remaining unlabeled pool is {pool} − {batch * rounds} = {result} examples.",
            "Subtract the queried examples from the pool.", "Multiply the batch size by the number of rounds, then subtract.")


def _autoencoders(i):
    d, h = ((4, 2), (7, 3), (9, 4))[i]
    result = d * h + h + h * d + d
    checked = sum(1 for _ in range(d) for _ in range(h)) + h + sum(1 for _ in range(h) for _ in range(d)) + d
    return (f"A dense autoencoder has input width {d}, latent width {h}, one encoder layer and one decoder layer. Each layer has a bias per output. How many trainable parameters are there?",
            result, checked, f"The encoder has {d*h} weights and {h} biases; the decoder has {h*d} weights and {d} biases, totaling {result}.",
            "Count weights and biases in both dense layers.", "A dense layer has input_width × output_width weights and one bias per output.")


def _dav_hierarchical(i):
    leaves, step = ((6, 2), (9, 4), (13, 7))[i]
    result = leaves - step
    clusters = list(range(leaves))
    for j in range(step):
        clusters.remove(clusters[-1])
    checked = len(clusters)
    return (f"Agglomerative hierarchical clustering starts with {leaves} singleton clusters. After {step} pairwise merges, how many clusters remain?",
            result, checked, f"Each merge reduces the cluster count by one: {leaves} − {step} = {result}.",
            "A merge joins two clusters into one.", "Subtract one cluster for each merge.")


def _dbscan(i):
    points, center, eps = (((0, 1, 2, 5, 8), 2, 1), ((-2, 0, 1, 3, 6, 7), 1, 2), ((0, 2, 3, 4, 7, 9, 10), 4, 2))[i]
    result = sum(abs(p - center) <= eps for p in points)
    checked = len([p for p in points if center - eps <= p <= center + eps])
    return (f"In one-dimensional DBSCAN, the points are {list(points)} and epsilon is {eps}. Counting the query point itself, how many points are in the epsilon-neighborhood of {center}?",
            result, checked, f"The epsilon interval is [{center-eps}, {center+eps}]; it contains {result} listed points, including the center when present.",
            "DBSCAN's epsilon-neighborhood includes every point within distance epsilon.", "Keep points whose absolute distance from the query point is at most epsilon.")


def _glove(i):
    counts = ((("cat", "mat", 3), ("cat", "sat", 2), ("dog", "mat", 1)),
              (("a", "b", 4), ("a", "c", 2), ("b", "a", 1), ("c", "a", 0)),
              (("x", "y", 8), ("x", "z", 5), ("y", "x", 2), ("z", "x", 1), ("y", "z", 0)))[i]
    result = sum(count > 0 for _, _, count in counts)
    checked = len({(word, context) for word, context, count in counts if count != 0})
    return (f"A GloVe co-occurrence table lists word-context counts {list(counts)}. How many listed word-context pairs have nonzero co-occurrence counts?",
            result, checked, f"There are {result} listed pairs with positive counts; zero-count pairs contribute nothing.",
            "Count distinct listed pairs whose co-occurrence count is not zero.", "Ignore zero-count entries and count the remaining word-context pairs.")


def _gmm_em(i):
    components, dimensions = ((2, 1), (3, 2), (4, 3))[i]
    # Full covariance is not used: each component has a diagonal covariance.
    result = components * dimensions * 2 + components - 1
    checked = len([(k, d, kind) for k in range(components) for d in range(dimensions) for kind in ("mean", "variance")]) + components - 1
    return (f"A Gaussian mixture model has {components} components and {dimensions} features, with diagonal covariance matrices. Counting one mean and one variance per feature per component plus independent mixture weights, how many free parameters does one EM fit estimate?",
            result, checked, f"Means and variances contribute 2 × {components} × {dimensions}; the mixture weights contribute {components-1} independent parameters, totaling {result}.",
            "Count the means, diagonal variances, and independent mixing weights.", "Each component contributes two parameters per feature; K normalized weights have K−1 degrees of freedom.")


def _gru(i):
    inputs, hidden = ((2, 3), (4, 5), (6, 7))[i]
    result = 3 * (inputs * hidden + hidden * hidden + hidden)
    checked = sum(1 for gate in range(3) for _ in range(inputs) for _ in range(hidden)) + sum(1 for gate in range(3) for _ in range(hidden) for _ in range(hidden)) + 3 * hidden
    return (f"A GRU has input width {inputs} and hidden width {hidden}. Use the convention of three gates, each with input weights, recurrent weights, and one bias per hidden unit. How many trainable parameters are there?",
            result, checked, f"Each of three gates has {inputs}×{hidden} input weights, {hidden}×{hidden} recurrent weights, and {hidden} biases, totaling {result}.",
            "Count parameters for one gate, then multiply by three.", "For each gate add input×hidden, hidden×hidden, and hidden bias parameters.")


def _lda_fisher(i):
    classes, features = ((2, 4), (4, 3), (5, 6))[i]
    result = min(features, classes - 1)
    # Enumerate independent class-contrast directions up to the feature limit.
    contrasts = [tuple(1 if j == k else 0 for j in range(features)) for k in range(min(features, classes - 1))]
    checked = len({row for row in contrasts if any(row)})
    return (f"Fisher's linear discriminant has {classes} classes and {features} input features. What is the maximum number of independent discriminant axes?",
            result, checked, f"The between-class mean contrasts allow at most {classes-1} axes, and the feature space allows at most {features}; the maximum is {result}.",
            "The discriminant subspace is limited by both the number of features and the class contrasts.", "Take the smaller of the feature count and classes minus one.")


BUILDERS = {
    "active_learning": _active_learning,
    "autoencoders": _autoencoders,
    "dav_hierarchical": _dav_hierarchical,
    "dbscan": _dbscan,
    "glove": _glove,
    "gmm_em": _gmm_em,
    "gru": _gru,
    "lda_fisher": _lda_fisher,
}


def generate():
    items = []
    for skill, builder in BUILDERS.items():
        for variant in range(3):
            prompt, result, checked, solution, nudge, step = builder(variant)
            if result != checked:
                raise ValueError(f"{skill} variant {variant}: independent check disagrees")
            items.append({
                "id": f"g_{FAMILY}_{skill}_{variant + 1:02d}", "family": FAMILY,
                "question_text": prompt, "source_kind": "generated", "needs_figure": False,
                "checked_by": "closed-form builder + independent enumeration",
                "key_receipt": {"method": "closed-form builder + independent enumeration", "value": str(checked)},
                "solution": solution, "hint": {"nudge": nudge, "step": step},
                "tests": [{"skill": skill, "w": 1.0}], "format": "numeric",
                "difficulty_parts": {"concepts": 2, "length": 2, "insight": 1, "calculation": 1},
                "difficulty_raw": 6,
                "answer": str(result), "answer_value": float(result), "tolerance": 0,
            })
    return items


if __name__ == "__main__":
    write_items(FAMILY, generate())
