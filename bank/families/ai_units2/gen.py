"""Code-keyed ML metric and data-operation questions."""
import math
from collections import Counter
from fractions import Fraction
from random import Random

from bank.common import write_items
from bank.families.cs_automata.gen import run_family

FAMILY = "ai_units2"
KINDS = ("easy_num", "easy_mcq", "medium_num", "medium_mcq", "hard_num", "hard_mcq")


def parts(kind, concepts=2):
    level = kind.split("_")[0]
    return {"concepts": min(4, concepts + (level == "hard")),
            "length": {"easy": 1, "medium": 2, "hard": 4}[level],
            "insight": {"easy": 1, "medium": 2, "hard": 3}[level],
            "calculation": {"easy": 2, "medium": 3, "hard": 4}[level]}


def spec(text, answer, kind, by, solution, wrongs, tol=0):
    return dict(text=text, answer=answer, parts=parts(kind), by=by, solution=solution, wrongs=wrongs, tol=tol)


def n_for(kind):
    return {"easy": 8, "medium": 20, "hard": 50}[kind.split("_")[0]]


def build_accuracy(rng, kind, _):
    n = n_for(kind)
    labels = [rng.randrange(2) for _ in range(n)]
    pred = labels[:]
    for i in rng.sample(range(n), max(1, n // 4)):
        pred[i] = 1 - pred[i]
    correct = sum(a == b for a, b in zip(labels, pred))
    tp = sum(a == b == 1 for a, b in zip(labels, pred))
    tn = sum(a == b == 0 for a, b in zip(labels, pred))
    answer = Fraction(correct, n)
    assert answer == Fraction(tp + tn, n)
    return spec(f"Binary labels are {labels}; predictions are {pred}. What is classification accuracy as a fraction of all examples?",
                answer, kind, "example matches vs confusion-matrix diagonal", f"Count the matching label-prediction pairs. There are {correct} matches among {n} examples, so accuracy is {answer}.",
                [(Fraction(tp, n), "Counts only true positives."), (Fraction(n-correct, n), "Counts errors instead of correct predictions."),
                 (Fraction(correct + 1, n), "Counts one extra correct prediction."), (Fraction(correct, n-1), "Uses one fewer example in the denominator.")])


def build_f1(rng, kind, _):
    n = n_for(kind)
    labels = [rng.randrange(2) for _ in range(n)]
    pred = [rng.randrange(2) for _ in range(n)]
    tp = sum(a == b == 1 for a, b in zip(labels, pred))
    fp = sum(a == 0 and b == 1 for a, b in zip(labels, pred))
    fn = sum(a == 1 and b == 0 for a, b in zip(labels, pred))
    if 2 * tp + fp + fn == 0:
        return None
    answer = Fraction(2 * tp, 2 * tp + fp + fn)
    precision = Fraction(tp, tp + fp) if tp + fp else 0
    recall = Fraction(tp, tp + fn) if tp + fn else 0
    second = Fraction(2 * precision * recall, precision + recall) if precision + recall else 0
    assert answer == second
    return spec(f"For positive-class labels {labels} and predictions {pred}, calculate the positive-class F1 score as an exact fraction.",
                answer, kind, "confusion-count form vs precision-recall harmonic mean", f"From the counts, TP={tp}, FP={fp}, FN={fn}; combining precision and recall gives F1 = {answer}.",
                [(precision, "Returns precision alone."), (recall, "Returns recall alone."), (1-answer, "Returns one minus the F1 score."),
                 (Fraction(tp, n), "Uses the positive true count over all examples.")])


def build_error(rng, kind, _):
    n = n_for(kind)
    y = [rng.randint(-20, 30) for _ in range(n)]
    p = [v + rng.randint(-8, 8) for v in y]
    residuals = [a-b for a, b in zip(y, p)]
    mae = sum(abs(x) for x in residuals) / n
    rmse = math.sqrt(sum(x*x for x in residuals) / n)
    want_rmse = rng.choice([True, False])
    answer = round(rmse if want_rmse else mae, 2)
    alt = round(mae if want_rmse else rmse, 2)
    label = "RMSE" if want_rmse else "MAE"
    other = "MAE" if want_rmse else "RMSE"
    check = round(math.sqrt(sum((a-b)**2 for a, b in zip(y, p)) / len(y)), 2) if want_rmse else round(sum(abs(a-b) for a, b in zip(y, p)) / len(y), 2)
    assert answer == check
    return spec(f"Observed values are {y} and predictions are {p}. Calculate {label}, rounded to 2 decimal places.", answer, kind,
                "residual aggregation vs recomputation from paired observations", f"Compute the paired residuals. {label} for these pairs is {answer:.2f}.",
                [(alt, f"Computes {other}, which does not square residuals before averaging." if want_rmse else f"Computes {other}, which squares residuals before averaging."),
                 (round(answer + 1, 2), "Overstates the requested error by one."), (round(max(0, answer - 1), 2), "Understates the requested error by one."),
                 (round(answer / 2, 2), "Divides the aggregate by twice the sample count.")], tol=0.005)


def _curves(scores, labels):
    rows = sorted(zip(scores, labels), reverse=True)
    points, tp, fp, pos, neg = [(0, 0)], 0, 0, sum(labels), len(labels)-sum(labels)
    last = None
    for score, y in rows:
        if last is not None and score != last:
            points.append((tp, fp))
        tp += y
        fp += 1-y
        last = score
    points.append((tp, fp))
    return points, pos, neg


def build_roc(rng, kind, _):
    n = n_for(kind)
    labels = [rng.randrange(2) for _ in range(n)]
    if not any(labels) or all(labels):
        return None
    scores = [rng.randrange(1, 100) for _ in labels]
    points, pos, neg = _curves(scores, labels)
    roc = [(Fraction(fp, neg), Fraction(tp, pos)) for tp, fp in points]
    auc = sum((x2-x1)*(y1+y2)/2 for (x1,y1),(x2,y2) in zip(roc, roc[1:]))
    pairs = sum(Fraction(1, 1) if s > t else Fraction(1, 2) if s == t else 0
                for s,y in zip(scores,labels) if y for t,z in zip(scores,labels) if not z)
    second = pairs / (pos * neg)
    assert auc == second
    return spec(f"True labels are {labels} and model scores are {scores}. What is ROC-AUC (trapezoidal area, with tied scores handled at one threshold)?",
                auc, kind, "threshold curve trapezoids vs positive-negative pair ranking", f"Sort the distinct score thresholds, trace true-positive and false-positive rates, and sum trapezoid areas: {auc}.",
                [(1-auc, "Reverses the ranking direction."), (Fraction(pos, n), "Returns prevalence, not a ranking area."),
                 (min(Fraction(1), auc + Fraction(1, 10)), "Adds area not present in the ROC curve."), (max(Fraction(0), auc - Fraction(1, 10)), "Subtracts area from the ROC curve.")])


def build_pr(rng, kind, _):
    labels = [rng.randrange(2) for _ in range(n_for(kind))]
    if not any(labels):
        return None
    scores = [rng.randrange(1, 100) for _ in labels]
    # Treat tied scores as a single threshold. Average precision uses stepwise area.
    groups = {}
    for s, y in zip(scores, labels):
        groups.setdefault(s, []).append(y)
    total_pos = sum(labels)
    tp = seen = 0
    answer = Fraction(0)
    for s in sorted(groups, reverse=True):
        group = groups[s]
        tp += sum(group)
        seen += len(group)
        answer += Fraction(sum(group), total_pos) * Fraction(tp, seen)
    # Independent grouped-threshold computation: each tied group adds its recall increment times group precision.
    seen, tp2, recall_before, ap2 = 0, 0, Fraction(0), Fraction(0)
    for s in sorted(groups, reverse=True):
        group = groups[s]
        seen += len(group)
        tp2 += sum(group)
        recall = Fraction(tp2, total_pos)
        precision = Fraction(tp2, seen)
        ap2 += (recall-recall_before) * precision
        recall_before = recall
    assert answer == ap2
    return spec(f"Labels are {labels} and scores are {scores}. Find average precision, rounded to 3 decimals: group ties at each threshold, and add precision times the recall increment at that threshold.",
                round(float(answer), 3), kind, "rank-wise average precision vs tied-threshold recall increments", f"Order by descending score and accumulate precision at each newly recovered positive; average over the {sum(labels)} positives to get {float(answer):.3f}.",
                [(round(sum(labels) / len(labels), 3), "Returns the positive prevalence."), (round(float(1-answer), 3), "Returns one minus average precision."),
                 (round(min(1.0, float(answer) + 0.1), 3), "Adds an unsupported precision-recall area."), (round(max(0.0, float(answer) - 0.1), 3), "Omits a positive-recall contribution.")], tol=0.0005)


def build_scale(rng, kind, _):
    xs = [rng.randint(-20, 35) for _ in range(n_for(kind))]
    value = rng.choice(xs)
    lo, hi = min(xs), max(xs)
    if lo == hi:
        return None
    answer = Fraction(value-lo, hi-lo)
    check = (value-lo) / (hi-lo)
    assert float(answer) == check
    return spec(f"A feature column has values {xs}. Using min-max scaling across this column, what is the scaled value of the observation at index {xs.index(value)} as an exact fraction?",
                answer, kind, "range normalization vs direct endpoint distance", f"Map the minimum to 0 and maximum to 1; the value's fraction of the column range is {answer}.",
                [(Fraction(value, hi-lo), "Does not subtract the column minimum."), (1-answer, "Measures distance from the maximum rather than the minimum."),
                 (answer + 1, "Adds one after scaling."), (max(Fraction(0), answer-Fraction(1,10)), "Understates the normalized distance.")])


def build_onehot(rng, kind, _):
    cats = ["amber", "birch", "cobalt", "dune", "ember", "fjord"][:{"easy":3,"medium":4,"hard":6}[kind.split("_")[0]]]
    if kind.endswith("_num"):
        n = {"easy":8,"medium":20,"hard":50}[kind.split("_")[0]]
        rows = [(rng.choice(cats), rng.randint(0, 100)) for _ in range(n)]
        chosen = rng.choice(cats)
        vals = [y for c,y in rows if c == chosen]
        if not vals:
            return None
        answer = Fraction(sum(vals), len(vals))
        lookup = {c: Fraction(sum(y for k,y in rows if k == c), sum(k == c for k,_ in rows)) for c in cats if any(k == c for k,_ in rows)}
        assert answer == lookup[chosen]
        return spec(f"For target encoding, category-target rows are {rows}. What numeric encoding is assigned to category `{chosen}` (the mean target among its rows)?",
                    answer, kind, "category group mean vs independently built lookup table", f"Average the target values only within category `{chosen}`; its encoding is {answer}.",
                    [(Fraction(sum(y for _,y in rows), len(rows)), "Uses the overall target mean instead of the category mean."), (answer+1, "Adds one to the category mean."),
                     (Fraction(sum(vals), len(vals)+1), "Includes one extra value in the category denominator."), (Fraction(sum(vals)-vals[-1], len(vals)), "Drops one category target from the sum.")])
    row = [rng.choice(cats) for _ in range({"easy":4,"medium":7,"hard":12}[kind.split("_")[0]])]
    chosen = rng.choice(row)
    answer = tuple(int(x == chosen) for x in cats)
    wrongs = [(tuple(int(j == i) for j in range(len(cats))), "Activates a different category column.") for i in range(len(cats)) if cats[i] != chosen]
    wrongs += [(tuple(1 for _ in cats), "Activates every category column."), (tuple(0 for _ in cats), "Leaves the known category unencoded.")]
    return spec(f"The fixed one-hot column order is {cats}. Encode the category `{chosen}` from this row: {row}. Give the full 0/1 vector.",
                "[" + ", ".join(map(str, answer)) + "]", kind, "category-column lookup vs equality vector", f"Only the column for `{chosen}` is active, producing {list(answer)}.", wrongs)


def build_ngram(rng, kind, _):
    vocab = ["red", "blue", "green", "gold", "gray", "white"]
    n = {"easy":6,"medium":12,"hard":24}[kind.split("_")[0]]
    tokens = [rng.choice(vocab) for _ in range(n)]
    gram = rng.choice([2,3])
    windows = [tuple(tokens[i:i+gram]) for i in range(n-gram+1)]
    counts = Counter(windows)
    target = rng.choice(windows)
    answer = counts[target]
    check = sum(tuple(tokens[i+j] for j in range(gram)) == target for i in range(n-gram+1))
    assert answer == check
    return spec(f"Token sequence: {tokens}. How many times does the contiguous {gram}-gram {target} occur? Overlapping occurrences count separately.",
                answer, kind, "ngram counter vs positional window scan", f"Slide a {gram}-token window by one position and count exact matches; the sequence occurs {answer} times.",
                [(n-gram, "Counts all possible window positions instead of exact matches."), (answer+1, "Counts one extra occurrence."),
                 (max(0,answer-1), "Misses one matching window."), (counts[target[:1]], "Counts the first token instead of the full n-gram.")])


def _median(v):
    v = sorted(v)
    m = len(v)//2
    return Fraction(v[m]) if len(v)%2 else Fraction(v[m-1]+v[m],2)


def build_outliers(rng, kind, _):
    n = {"easy":8,"medium":12,"hard":20}[kind.split("_")[0]]
    core = [rng.randint(10,35) for _ in range(n)]
    vals = core + [min(core)-rng.randint(20,35), max(core)+rng.randint(20,35)]
    ordered = sorted(vals)
    mid = len(ordered)//2
    low, upper = ordered[:mid], ordered[mid:]
    q1, q3 = _median(low), _median(upper)
    iqr = q3-q1
    lo, hi = q1-Fraction(3,2)*iqr, q3+Fraction(3,2)*iqr
    answer = sum(x < lo or x > hi for x in vals)
    # Directly inspect the two sorted halves and apply the same fences to each point.
    check = len([x for x in ordered if x < q1-Fraction(3,2)*(q3-q1) or x > q3+Fraction(3,2)*(q3-q1)])
    assert answer == check
    return spec(f"Use Tukey's 1.5-IQR rule with quartiles defined as the medians of the lower and upper halves. For values {vals}, how many observations lie outside the fences?",
                answer, kind, "quartile fences vs sorted-value fence count", f"The lower and upper half medians define the IQR fences; {answer} values fall outside them.",
                [(0, "Assumes the sample has no outliers."), (answer+1, "Counts one extra point outside the fences."),
                 (max(0,answer-1), "Misses one point outside the fences."), (len(vals), "Labels every observation an outlier.")])


def build_smote(rng, kind, _):
    dim = {"easy":2,"medium":4,"hard":7}[kind.split("_")[0]]
    x = [rng.randint(-8,15) for _ in range(dim)]
    neighbor = [v+rng.randint(-10,10) for v in x]
    lam = Fraction(rng.randint(1,9),10)
    j = rng.randrange(dim)
    answer = (1-lam)*x[j]+lam*neighbor[j]
    check = Fraction(x[j]) + lam*(neighbor[j]-x[j])
    assert answer == check
    return spec(f"SMOTE interpolates between minority example {x} and its selected neighbor {neighbor}. With interpolation fraction {lam}, what is coordinate {j} of the synthetic example?",
                answer, kind, "convex interpolation vs displacement form", f"Move the chosen coordinate {lam} of the way from {x[j]} toward {neighbor[j]}; it becomes {answer}.",
                [(x[j], "Copies the original minority example without interpolation."), (neighbor[j], "Copies the neighbor instead of interpolating."),
                 (x[j]+neighbor[j], "Adds coordinates without weighting them."), (answer+1, "Adds one after interpolation.")])


def build_activation(rng, kind, _):
    x = rng.randint(-12,12)
    leaky = kind.split("_")[0] != "easy"
    alpha = Fraction(1,10)
    answer = max(x,0) if not leaky or x >= 0 else alpha*x
    # Independently evaluate the two branches of the piecewise definition.
    check = x if x > 0 else (0 if not leaky else alpha*x)
    assert answer == check
    name = "leaky ReLU (negative slope 0.1)" if leaky else "ReLU"
    return spec(f"A neuron has pre-activation value z={x}. What output does the {name} activation produce?",
                answer, kind, "piecewise activation vs sign-branch evaluation", f"The activation keeps a positive input and applies its negative-side rule otherwise; the output is {answer}.",
                [(x, "Returns the pre-activation unchanged."), (0, "Clamps the input to zero even on the negative branch."),
                 (-x, "Flips the sign of the input."), (answer+1, "Adds one to the activation output.")])


def build_regularization(rng, kind, _):
    w = [rng.randint(-6,8) for _ in range({"easy":3,"medium":6,"hard":10}[kind.split("_")[0]])]
    lam = Fraction(rng.randint(1,5),2)
    l1 = lam*sum(abs(x) for x in w)
    l2 = lam*sum(x*x for x in w)
    want_l1 = kind.endswith("mcq")
    answer = l1 if want_l1 else l2
    check = lam * (sum(abs(x) for x in w) if want_l1 else sum(x*x for x in w))
    assert answer == check
    name = "L1" if want_l1 else "squared L2"
    return spec(f"Weights are {w} and the regularization coefficient is lambda={lam}. Calculate the {name} regularization penalty.",
                answer, kind, "absolute/squared norm accumulation vs coordinate-wise penalty", f"Apply the {name} penalty to every weight and multiply by lambda; the result is {answer}.",
                [(l2 if want_l1 else l1, "Uses the other norm's penalty."), (answer+lam, "Adds one extra coefficient-weight contribution."),
                 (max(Fraction(0),answer-lam), "Omits one coefficient-weight contribution."), (answer/2, "Applies only half the regularization coefficient.")])


def build_bagging(rng, kind, _):
    n = {"easy":5,"medium":9,"hard":15}[kind.split("_")[0]]
    pred = [rng.choice(["north","south","east","west"]) for _ in range(n)]
    tally = Counter(pred)
    answer = sorted(tally, key=lambda c: (-tally[c], c))[0]
    second = max(set(pred), key=lambda c: (pred.count(c), -ord(c[0])))
    assert tally[answer] == tally[second]
    return spec(f"{n} bootstrap-trained classifiers predict {pred}. What class does hard-voting bagging return? Break a vote tie alphabetically.",
                answer, kind, "vote tally vs independent frequency lookup", f"Count each class vote and choose the most frequent; the tie rule selects `{answer}` when needed.",
                [(c, "Selects a class with fewer votes than the winner.") for c in ("north","south","east","west") if c != answer])


SKILLS = {
    "x_metrics_accuracy": (build_accuracy, KINDS),
    "x_metrics_f1": (build_f1, KINDS),
    "x_rmse_mae": (build_error, KINDS),
    "x_roc_auc": (build_roc, KINDS),
    "x_pr_auc": (build_pr, KINDS),
    "x_scaling_normalization": (build_scale, KINDS),
    "x_encoding_one_hot_target": (build_onehot, KINDS),
    "x_n_grams": (build_ngram, KINDS),
    "x_data_processing_outliers": (build_outliers, KINDS),
    "x_data_imbalance_smote": (build_smote, KINDS),
    "x_activation_functions": (build_activation, KINDS),
    "x_l1_l2": (build_regularization, KINDS),
    "x_ensemble_methods_bagging": (build_bagging, KINDS),
}

HINTS = {
    "x_metrics_accuracy": ("Compare each predicted label with its observed label.", "Count exact matches across the full labelled sample, then express that count over the number of examples."),
    "x_metrics_f1": ("Separate true positives, false positives and false negatives.", "Use the positive-class confusion counts to obtain precision and recall, then combine both; true negatives do not enter this score."),
    "x_rmse_mae": ("Compute one residual per observed-predicted pair.", "For MAE average absolute residuals. For RMSE square each residual, average those squares, take the square root, and round as requested."),
    "x_roc_auc": ("Trace true and false positive rates as the score threshold changes.", "Group equal scores at one threshold, calculate the cumulative positive and negative rates, and sum trapezoid areas along the ROC curve."),
    "x_pr_auc": ("Order scores from highest to lowest and track recovered positives.", "At each tied-score threshold, find precision and the recall increment. Add precision times that increment across thresholds."),
    "x_scaling_normalization": ("Locate the feature's minimum and maximum.", "Measure the observation's distance above the minimum and divide by the full observed range; retain the exact ratio if requested."),
    "x_encoding_one_hot_target": ("Find the column assigned to the observed category.", "Keep the stated column order. Write one in the matching category column and zero in every other column."),
    "x_n_grams": ("Slide the requested token-width window one position at a time.", "Compare each contiguous window with the target sequence of tokens. Count matches at every position, including overlapping windows."),
    "x_data_processing_outliers": ("Sort the values and split them into lower and upper halves.", "Find each half's median, form the interquartile range, extend each quartile by 1.5 IQR, then count values beyond either fence."),
    "x_data_imbalance_smote": ("Move from the minority point toward its selected neighbor.", "For the requested coordinate, take the stated fraction of the difference and add it to the original coordinate."),
    "x_activation_functions": ("Check whether the pre-activation is positive or negative.", "Apply the activation's positive and negative branches separately; for leaky ReLU the negative branch retains the specified fraction."),
    "x_l1_l2": ("Choose absolute values for L1 or squares for L2.", "Apply the requested norm to every weight, add the contributions, and multiply the total by lambda."),
    "x_ensemble_methods_bagging": ("Count how many base models vote for each class.", "Return the class with the largest vote count. When counts tie, apply the stated tie-breaking rule."),
}


TARGET_HINT = ("Look only at the rows that share the requested category.", "Add the target values of those rows and divide by how many such rows there are. Rows of other categories do not count.")


def build(seed=0):
    import bank.families.cs_automata.gen as harness
    old = harness.QUOTA
    harness.QUOTA = 2
    try:
        hints = {(skill, kind): HINTS[skill] for skill, (_, kinds) in SKILLS.items() for kind in kinds}
        # one-hot's numeric kinds ask for target encoding, so they need their own method
        hints.update({("x_encoding_one_hot_target", kind): TARGET_HINT for kind in KINDS if kind.endswith("_num")})
        return run_family(FAMILY, SKILLS, seed, hints)
    finally:
        harness.QUOTA = old


def generate(seed=0):
    return [item for item, _ in build(seed)]


if __name__ == "__main__":
    write_items(FAMILY, generate())
