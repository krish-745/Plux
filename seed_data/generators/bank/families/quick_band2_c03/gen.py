"""Three medium-band computed checks for each T193 AI and software gap in chunk 03."""
import ast
import math
import re
from fractions import Fraction
from random import Random

import numpy as np
import pandas as pd

from bank.common import PARTS, write_items

FAMILY = "quick_band2_c03"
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


# ---------------------------------------------------------------- hyperparameter tuning
def tuning_items():
    out = []
    # 1: random search trials needed
    rng = Random("hp1")
    while True:
        top, conf = rng.choice((2, 3, 5, 8, 10)), rng.choice((90, 95, 99))
        x = math.log(1 - conf / 100) / math.log(1 - top / 100)
        if abs(x - round(x)) > 0.02:
            break
    key = math.ceil(x)
    n, p = 0, Fraction(1)
    while 1 - p < Fraction(conf, 100):
        n += 1
        p *= Fraction(100 - top, 100)
    out.append(item("x_hyperparameter_tuning_grid_random_bayesian", 1,
        f"Random search samples configurations independently. Exactly {top}% of the search space gives results in the top tier. What is the smallest number of random trials that gives at least a {conf}% chance of at least one top-tier configuration?",
        key, n, "logarithm ceiling versus multiplying miss probability trial by trial",
        f"Missing the top tier on every trial has probability {100 - top}% to the power n; requiring that to be at most {100 - conf}% gives n = {key}.",
        "The chance of at least one hit is one minus the chance of missing every trial.",
        "Solve (1 - top fraction)^n <= 1 - confidence for the smallest integer n."))
    # 2: successive halving total resource
    rng = Random("hp2")
    n0, eta, r0 = rng.choice((27, 81, 54, 108)), 3, rng.choice((2, 3, 4))
    key, alive, res = 0, n0, r0
    rungs = []
    while alive >= 1:
        key += alive * res
        rungs.append((alive, res))
        alive //= eta
        res *= eta
    # independent: closed form per rung count with geometric structure
    k = 0
    while n0 // eta ** k >= 1:
        k += 1
    chk = sum((n0 // eta ** j) * r0 * eta ** j for j in range(k))
    out.append(item("x_hyperparameter_tuning_grid_random_bayesian", 2,
        f"Successive halving starts with {n0} configurations, each trained for {r0} epochs in the first round. After every round the best third of configurations (rounded down) survive and the training budget per survivor is tripled. A round is run whenever at least one configuration enters it; the procedure stops once a cut would leave none. "
        "How many configuration-epochs are spent in total?",
        key, chk, "round-by-round accumulation versus summed geometric terms",
        f"The rounds have (configurations, epochs each) = {rungs}; multiplying and adding gives {key}.",
        "Each round costs configurations alive times epochs per configuration.",
        "Cut to a third (rounded down) and triple the epochs, repeating until no configuration survives."))
    # 3: grid vs random coverage: distinct values tried per parameter
    rng = Random("hp3")
    dims = rng.choice((3, 4))
    g = rng.randint(3, 5)
    budget = g ** dims
    levels = rng.randint(2, 4)
    key = budget - g ** (dims - 1) * 0  # trials
    # count of distinct values of one important parameter explored: grid explores g, random explores budget; difference
    explored_grid = len({tuple(c)[0] for c in np.ndindex(*([g] * dims))})
    key = budget - explored_grid
    chk = budget - g
    out.append(item("x_hyperparameter_tuning_grid_random_bayesian", 3,
        f"A grid search over {dims} hyperparameters tries {g} values for each, using every combination. A random search is given the same number of trials and draws a fresh value for every hyperparameter each time (all values distinct in the first hyperparameter). "
        "How many more distinct values of the first hyperparameter does the random search explore than the grid search?",
        key, chk, "enumerated grid tuples versus budget minus levels",
        f"The grid has {budget} combinations but only {g} distinct values of any one parameter; random search sees {budget} distinct values.",
        "Count how many different values of the first hyperparameter each method actually tests.",
        "Grid: the number of levels. Random: one per trial. Subtract."))
    return out


# ---------------------------------------------------------------- SVD
def svd_items():
    out = []
    hada = [[1, 1, 1, 1], [1, -1, 1, -1], [1, 1, -1, -1], [1, -1, -1, 1]]
    # 1: rank-1 approximation error from orthogonal-column matrix
    rng = Random("svd1")
    while True:
        scales = [rng.randint(1, 6) for _ in range(3)]
        if len(set(scales)) == 3:
            break
    A = [[hada[r][c] * scales[c] for c in range(3)] for r in range(4)]
    cols = [sum(A[r][c] ** 2 for r in range(4)) for c in range(3)]
    key = sum(cols) - max(cols)
    s = np.linalg.svd(np.array(A, dtype=float), compute_uv=False)
    chk = round(float(np.sum(s[1:] ** 2)))
    out.append(item("x_linear_algebra_svd", 1,
        f"Let A = {A}. What is the squared Frobenius norm of the error of the best rank-1 approximation of A (the sum of squares of all entries of A minus its best rank-1 approximation)?",
        key, chk, "column norms of an orthogonal-column matrix versus numerical singular values",
        "The columns are mutually orthogonal, so the singular values equal the column norms; the error is the sum of the squares of all but the largest.",
        "Eckart-Young: the best rank-k error is the sum of the squared discarded singular values.",
        "Find the singular values (here, from the column norms) and add the squares of all except the largest."))
    # 2: rank of an integer matrix with dependent rows
    rng = Random("svd2")
    base = [[rng.randint(-3, 4) for _ in range(5)] for _ in range(3)]
    mat = base + [[a + 2 * b for a, b in zip(base[0], base[1])], [3 * a - c for a, c in zip(base[0], base[2])]]
    if rng.random() < 2:
        mat[2] = [x for x in mat[2]]
    M = [[Fraction(v) for v in row] for row in mat]
    rank, rows, cols_n = 0, len(M), len(M[0])
    for c in range(cols_n):
        piv = next((r for r in range(rank, rows) if M[r][c] != 0), None)
        if piv is None:
            continue
        M[rank], M[piv] = M[piv], M[rank]
        for r in range(rows):
            if r != rank and M[r][c] != 0:
                f = M[r][c] / M[rank][c]
                M[r] = [x - f * y for x, y in zip(M[r], M[rank])]
        rank += 1
    key = rank
    sv = np.linalg.svd(np.array(mat, dtype=float), compute_uv=False)
    gap = [v for v in sv]
    assert all(v > 1e-6 or v < 1e-9 for v in gap)
    chk = int(sum(v > 1e-6 for v in gap))
    out.append(item("x_linear_algebra_svd", 2,
        f"The 5x5 matrix with rows {mat} is decomposed by SVD. How many of its singular values are non-zero?",
        key, chk, "exact Gaussian elimination rank versus numerical singular values above a tolerance",
        "The number of non-zero singular values equals the rank, which elimination counts as pivot columns.",
        "The count of non-zero singular values is the matrix rank.",
        "Look for rows that are combinations of others, then count independent rows."))
    # 3: smallest k keeping at least 90% of energy
    rng = Random("svd3")
    while True:
        scales = sorted((rng.randint(1, 9) for _ in range(4)), reverse=True)
        energy = [s * s for s in scales]
        tot = sum(energy)
        cum, kk = 0, 0
        for e in energy:
            cum += e
            kk += 1
            if cum * 10 >= tot * 9:
                break
        if all((sum(energy[:j]) * 10 != tot * 9) for j in range(1, 5)) and 2 <= kk <= 3:
            break
    key = kk
    A = np.diag(np.array(scales, dtype=float))
    s = np.linalg.svd(A, compute_uv=False)
    frac = np.cumsum(s ** 2) / np.sum(s ** 2)
    chk = int(np.argmax(frac >= 0.9)) + 1
    out.append(item("x_linear_algebra_svd", 3,
        f"A data matrix has singular values {scales}. Truncated SVD keeps the leading k components. What is the smallest k that retains at least 90% of the total squared singular value energy?",
        key, chk, "cumulative integer energy comparison versus numerical SVD of the diagonal matrix",
        f"Squared values are {energy} with total {tot}; the cumulative share first reaches 90% at k = {key}.",
        "Energy is the sum of squares of the singular values, not their plain sum.",
        "Add squared singular values from the largest until the running total reaches nine tenths of the total."))
    return out


# ---------------------------------------------------------------- missing values
def missing_items():
    out = []
    # 1: SS of a mean-imputed column
    rng = Random("mv1")
    while True:
        n = rng.randint(8, 12)
        vals = [rng.randint(2, 30) for _ in range(n)]
        miss = rng.sample(range(n), rng.randint(2, 4))
        obs = [v for i, v in enumerate(vals) if i not in miss]
        if sum(obs) % len(obs) == 0:
            break
    mean = sum(obs) // len(obs)
    shown = ["NA" if i in miss else v for i, v in enumerate(vals)]
    key = sum((v - mean) ** 2 for v in obs)
    full = np.array([mean if i in miss else v for i, v in enumerate(vals)], dtype=float)
    chk = round(float(((full - full.mean()) ** 2).sum()))
    out.append(item("x_missing_values", 1,
        f"A column is {shown}, where NA is missing. Each NA is replaced by the mean of the observed values. What is the sum of squared deviations from the mean of the completed column?",
        key, chk, "observed-only sum of squares versus recomputing on the imputed array",
        f"The observed mean is {mean}; each imputed entry deviates by zero, so only the observed entries contribute.",
        "Mean imputation leaves the column mean unchanged.",
        "Imputed points sit exactly at the mean, so they add nothing to the sum of squared deviations."))
    # 2: complete rows after listwise deletion
    rng = Random("mv2")
    rows = [[None if rng.random() < 0.22 else rng.randint(1, 9) for _ in range(5)] for _ in range(14)]
    key = sum(all(v is not None for v in r) for r in rows)
    df = pd.DataFrame(rows, dtype="float")
    chk = len(df.dropna())
    shown = [["NA" if v is None else v for v in r] for r in rows]
    out.append(item("x_missing_values", 2,
        f"A table of 14 rows and 5 columns is {shown}. Listwise deletion drops every row that has any missing entry. How many rows remain?",
        key, chk, "row scan versus pandas dropna",
        f"Rows with at least one NA are discarded; {key} rows are fully observed.",
        "A row survives only if all five entries are present.",
        "Scan each row for NA and count the complete ones."))
    # 3: kNN imputation
    rng = Random("mv3")
    while True:
        data = [[rng.randint(0, 20) for _ in range(3)] for _ in range(9)]
        target = [rng.randint(0, 20), rng.randint(0, 20)]
        d = sorted((abs(r[0] - target[0]) + abs(r[1] - target[1]), i) for i, r in enumerate(data))
        if d[1][0] != d[2][0] and d[0][0] != d[1][0]:
            nn = [i for _, i in d[:2]]
            tot = data[nn[0]][2] + data[nn[1]][2]
            if tot % 2 == 0:
                break
    key = tot // 2
    arr = np.array(data)
    dist = np.abs(arr[:, :2] - np.array(target)).sum(axis=1)
    idx = np.argsort(dist, kind="stable")[:2]
    chk = int(arr[idx, 2].sum()) // 2
    out.append(item("x_missing_values", 3,
        f"Complete rows (a, b, c): {[tuple(r) for r in data]}. A new record has a = {target[0]}, b = {target[1]} and a missing c. k-nearest-neighbour imputation with k = 2 and Manhattan distance on (a, b) fills c with the average of c in the two closest rows. What value is imputed?",
        key, chk, "sorted distance list versus numpy argsort of distance vector",
        f"The two nearest rows by Manhattan distance on (a, b) have c values that average to {key}.",
        "Distance uses only the columns that are present for the new record.",
        "Rank the rows by distance, take the two closest, and average their c values."))
    return out


# ---------------------------------------------------------------- model choice
def model_choice_items():
    out = []
    # 1: AIC-best model index
    rng = Random("mc1")
    while True:
        ks = sorted(rng.sample(range(2, 20), 5))
        ll = sorted((rng.randint(-400, -250) for _ in range(5)))
        aic = [2 * k - 2 * l for k, l in zip(ks, ll)]
        if len(set(aic)) == 5:
            break
    key = 1 + aic.index(min(aic))
    scored = sorted(range(5), key=lambda i: (2 * ks[i] - 2 * ll[i]))
    chk = scored[0] + 1
    rows = [(i + 1, k, l) for i, (k, l) in enumerate(zip(ks, ll))]
    out.append(item("x_model_choice", 1,
        f"Five candidate models are listed as (model number, number of parameters, maximised log-likelihood): {rows}. Using AIC = 2k - 2 ln L, which model number is selected (lowest AIC)?",
        key, chk, "argmin over computed AIC versus sorted ordering",
        f"AIC values are {aic}; the lowest belongs to model {key}.",
        "AIC trades fit against the number of parameters.",
        "Compute 2k minus twice the log-likelihood for each model and pick the smallest."))
    # 2: one-standard-error rule
    rng = Random("mc2")
    while True:
        comp = list(range(1, 8))
        err = [rng.randint(60, 140) for _ in comp]
        se = rng.randint(4, 12)
        best = min(err)
        cand = [c for c, e in zip(comp, err) if e <= best + se]
        if len(cand) >= 2 and all(e != best + se for e in err):
            break
    key = min(cand)
    pick = None
    for c, e in sorted(zip(comp, err)):
        if e - best < se:
            pick = c
            break
    out.append(item("x_model_choice", 2,
        f"Cross-validated error (in 0.01 units) for models of complexity 1 to 7 is {err}. The standard error of the best model's error is {se} (same units). The one-standard-error rule picks the simplest model whose error is within one standard error of the best. Which complexity is chosen?",
        key, pick, "filter-then-min versus scanning from simplest upward",
        f"The best error is {best}; models up to error {best + se} are acceptable, and the simplest of them has complexity {key}.",
        "Find the minimum error first, then widen it by one standard error.",
        "Among acceptable models, pick the lowest complexity."))
    # 3: cheapest feasible model
    rng = Random("mc3")
    while True:
        models = [(rng.randint(70, 95), rng.randint(5, 80), rng.randint(1, 20)) for _ in range(8)]  # accuracy %, latency ms, cost
        feas = [i for i, (a, l, c) in enumerate(models) if a >= 85 and l <= 40]
        if len(feas) >= 2:
            costs = sorted(models[i][2] for i in feas)
            if costs[0] != costs[1]:
                break
    key = 1 + min(feas, key=lambda i: models[i][2])
    df = pd.DataFrame(models, columns=["acc", "lat", "cost"])
    ok = df[(df.acc >= 85) & (df.lat <= 40)]
    chk = int(ok.cost.idxmin()) + 1
    out.append(item("x_model_choice", 3,
        f"Eight candidate models are given as (accuracy %, latency in ms, serving cost per day): {models}, numbered 1 to 8 in order. A deployment needs accuracy of at least 85 and latency of at most 40 ms. Among models that qualify, which number has the lowest serving cost?",
        key, chk, "feasible-set scan versus dataframe filter",
        f"{len(feas)} models meet both requirements; the cheapest among them is model {key}.",
        "Filter out any model that fails either requirement before comparing cost.",
        "Among the survivors, choose the lowest cost and report its position."))
    return out


# ---------------------------------------------------------------- pandas
def pandas_items():
    out = []
    # 1: groupby mean filter
    rng = Random("pd1")
    while True:
        recs = [(rng.choice("ABCDEF"), rng.randint(1, 30)) for _ in range(24)]
        groups = {}
        for g, v in recs:
            groups.setdefault(g, []).append(v)
        thr = rng.randint(10, 20)
        if all(Fraction(sum(v), len(v)) != thr for v in groups.values()) and len(groups) >= 5:
            break
    key = sum(Fraction(sum(v), len(v)) > thr for v in groups.values())
    df = pd.DataFrame(recs, columns=["g", "v"])
    chk = int((df.groupby("g")["v"].mean() > thr).sum())
    out.append(item("x_python_for_ml_pandas", 1,
        f"A DataFrame df has columns g and v with rows (g, v): {recs}. How many distinct values of g satisfy df.groupby('g')['v'].mean() > {thr}?",
        int(key), chk, "pure-Python group means versus pandas groupby",
        f"Grouping the rows by g and averaging v leaves {int(key)} groups above {thr}.",
        "groupby('g')['v'].mean() produces one number per distinct g.",
        "Compute each group's mean and count those above the threshold."))
    # 2: left join extra rows
    rng = Random("pd2")
    left = [rng.randint(1, 6) for _ in range(8)]
    right = [rng.randint(1, 8) for _ in range(9)]
    cnt = {}
    for k in right:
        cnt[k] = cnt.get(k, 0) + 1
    left_rows = sum(max(1, cnt.get(k, 0)) for k in left)
    inner_rows = sum(cnt.get(k, 0) for k in left)
    key = left_rows - inner_rows
    L = pd.DataFrame({"k": left, "a": range(8)})
    R = pd.DataFrame({"k": right, "b": range(9)})
    chk = len(L.merge(R, on="k", how="left")) - len(L.merge(R, on="k", how="inner"))
    out.append(item("x_python_for_ml_pandas", 2,
        f"Table L has key column k = {left} and table R has key column k = {right}. Both may contain repeated keys. How many more rows does L.merge(R, on='k', how='left') return than how='inner'?",
        key, chk, "match counting per key versus running both pandas merges",
        f"Each left row with no match appears once in the left join and zero times in the inner join, so the difference is the number of unmatched left rows: {key}.",
        "A many-to-many match multiplies rows in both join types equally.",
        "Count the left rows whose key never appears in R."))
    # 3: rolling window non-null outputs and max
    rng = Random("pd3")
    series = [rng.randint(-5, 15) for _ in range(12)]
    w, mp = rng.randint(3, 5), rng.randint(2, 3)
    key = max(sum(series[max(0, i - w + 1): i + 1]) for i in range(len(series)) if min(i + 1, w) >= mp)
    s = pd.Series(series, dtype=float)
    chk = int(s.rolling(window=w, min_periods=mp).sum().max())
    out.append(item("x_python_for_ml_pandas", 3,
        f"s = pd.Series({series}). What is the maximum of s.rolling(window={w}, min_periods={mp}).sum()?",
        key, chk, "manual window slicing versus pandas rolling",
        f"Windows shorter than {w} are allowed once they contain {mp} values; the largest window sum is {key}.",
        "A window can be partial at the start as long as it has min_periods values.",
        "Compute every window sum, skipping positions with too few observations, and take the maximum."))
    return out


# ---------------------------------------------------------------- recommender ranking
def ranking_items():
    out = []
    # 1: sum of reciprocal ranks scaled by 12
    rng = Random("rk1")
    ranks = [rng.choice((1, 2, 3, 4, 6, 12)) for _ in range(7)]
    key = sum(12 // r for r in ranks)
    chk = int(sum(Fraction(12, r) for r in ranks))
    out.append(item("x_recommender_systems_ranking", 1,
        f"For seven users the first relevant item appears at ranks {ranks}. The reciprocal rank of a user is 1/rank. What is 12 times the sum of the seven reciprocal ranks?",
        key, chk, "integer division on divisors of 12 versus exact fractions",
        "Every rank divides 12, so each 12/rank is a whole number; their sum is the scaled total.",
        "Reciprocal rank is one over the position of the first relevant item.",
        "Compute 12 divided by each rank and add them."))
    # 2: scaled average precision
    rng = Random("rk2")
    while True:
        rel = [rng.randint(0, 1) for _ in range(8)]
        R = sum(rel)
        if R >= 3:
            ap = Fraction(0)
            hits = 0
            for i, r in enumerate(rel, 1):
                if r:
                    hits += 1
                    ap += Fraction(hits, i)
            ap /= R
            val = ap * 840
            if val.denominator == 1:
                break
    key = int(val)
    prefix = [sum(rel[:i + 1]) for i in range(8)]
    chk_f = sum(prefix[i] / (i + 1) for i in range(8) if rel[i]) / R
    chk = round(chk_f * 840)
    out.append(item("x_recommender_systems_ranking", 2,
        f"A ranked list of 8 items has relevance flags (1 relevant, 0 not) in rank order {rel}. Average precision is the mean, over the relevant items, of precision at that item's rank. What is 840 times the average precision?",
        key, chk, "running hit counter versus prefix sums",
        f"Precision at each relevant rank is hits so far over rank; averaging over the {R} relevant items and scaling by 840 gives {key}.",
        "Only ranks holding a relevant item contribute to average precision.",
        "At each relevant rank divide hits so far by the rank, sum, and divide by the number of relevant items."))
    # 3: NDCG@5 above a threshold
    rng = Random("rk3")
    while True:
        lists = [[rng.randint(0, 3) for _ in range(5)] for _ in range(8)]
        vals = []
        for l in lists:
            dcg = sum((2 ** g - 1) / math.log2(i + 2) for i, g in enumerate(l))
            ideal = sum((2 ** g - 1) / math.log2(i + 2) for i, g in enumerate(sorted(l, reverse=True)))
            vals.append(dcg / ideal if ideal else 0)
        if all(abs(v - 0.9) > 0.01 for v in vals) and all(v > 0 for v in vals):
            break
    key = sum(v > 0.9 for v in vals)
    disc = 1 / np.log2(np.arange(2, 7))
    chk = 0
    for l in lists:
        g = 2.0 ** np.array(l) - 1
        gi = 2.0 ** np.array(sorted(l, reverse=True)) - 1
        chk += int((g @ disc) / (gi @ disc) > 0.9)
    out.append(item("x_recommender_systems_ranking", 3,
        f"Eight users each get a top-5 list; the graded relevance (0 to 3) of the five items in shown order is {lists}. Use gain 2^rel - 1 and discount log2(position + 1). For how many users is NDCG@5 above 0.9?",
        int(key), int(chk), "per-list loop versus vectorised discount dot products",
        f"NDCG divides each list's DCG by the DCG of its ideal reordering; {int(key)} of the eight lists exceed 0.9.",
        "NDCG compares a list's DCG with the DCG of the same grades sorted in decreasing order.",
        "Compute DCG and ideal DCG for each list and count the ratios above 0.9."))
    return out


# ---------------------------------------------------------------- TensorFlow / Keras
def keras_items():
    out = []
    # 1: LSTM + Dense parameter total
    rng = Random("tf1")
    vocab, emb, h, cls = rng.choice((5000, 8000, 12000)), rng.choice((32, 64)), rng.choice((64, 128)), rng.choice((5, 10))
    key = vocab * emb + 4 * (h * (emb + h) + h) + (h * cls + cls)
    parts = [np.zeros((vocab, emb)), np.zeros((emb, 4 * h)), np.zeros((h, 4 * h)), np.zeros(4 * h), np.zeros((h, cls)), np.zeros(cls)]
    chk = sum(p.size for p in parts)
    out.append(item("x_tensorflow_keras", 1,
        f"A Keras model is Embedding(input_dim={vocab}, output_dim={emb}) -> LSTM({h}) -> Dense({cls}). How many trainable parameters does model.count_params() report?",
        key, chk, "layer formulas versus allocated kernel, recurrent kernel and bias arrays",
        "An LSTM has four gates, each with an input kernel, a recurrent kernel and a bias; the embedding and dense layer add their own weights.",
        "An LSTM layer holds four copies of its gate parameters.",
        "Add embedding weights, the LSTM's input kernel, recurrent kernel and biases, and the dense weights and bias."))
    # 2: flatten size
    rng = Random("tf2")
    h0 = rng.randint(24, 40)
    f1, f2 = rng.choice((16, 32)), rng.choice((32, 64))
    k1, k2 = rng.choice((3, 5)), 3
    pad1 = "same"
    x = h0
    sz = x  # same padding keeps size
    sz = sz // 2  # MaxPool2D(2)
    after_conv2 = sz - k2 + 1  # valid
    pooled = after_conv2 // 2
    key = pooled * pooled * f2
    # independent: count valid window positions explicitly
    s1 = len(range(0, h0, 1))
    s1 = len(range(0, s1 - 2 + 1, 2))
    s2 = len(range(0, s1 - k2 + 1))
    s3 = len(range(0, s2 - 2 + 1, 2))
    chk = s3 * s3 * f2
    out.append(item("x_tensorflow_keras", 2,
        f"A Keras model takes {h0}x{h0}x3 images: Conv2D({f1}, {k1}, padding='same') -> MaxPooling2D(2) -> Conv2D({f2}, {k2}, padding='valid') -> MaxPooling2D(2) -> Flatten(). How many values does Flatten output per image? (Pooling windows that do not fit are dropped.)",
        key, chk, "size formulas versus counting window start positions",
        f"Same padding keeps {h0}; pooling halves it to {sz}; the valid convolution leaves {after_conv2}; the second pooling gives {pooled}; flattened size is {pooled}x{pooled}x{f2}.",
        "Same padding preserves size; valid padding shrinks it by kernel size minus one.",
        "Track height and width through each layer, then multiply by the channels."))
    # 3: gradient updates with validation_split
    rng = Random("tf3")
    while True:
        n, bs, ep, vs = rng.randint(1000, 4000) + 7, rng.choice((32, 50, 64)), rng.randint(3, 6), rng.choice((0.1, 0.2, 0.25))
        exact = Fraction(n) * (1 - Fraction(str(vs)))
        if exact.denominator != 1 and exact % 1 > Fraction(1, 10) and exact % 1 < Fraction(9, 10):
            break
    ntrain = int(n * (1 - vs))
    assert ntrain == int(exact)
    key = -(-ntrain // bs) * ep
    chk = 0
    for _ in range(ep):
        seen = 0
        while seen < ntrain:
            seen += bs
            chk += 1
    out.append(item("x_tensorflow_keras", 3,
        f"model.fit(x, y, batch_size={bs}, epochs={ep}, validation_split={vs}) is called with {n} samples. Keras holds out the last fraction of the samples for validation (training count is int({n} * (1 - {vs}))). The last partial batch of each epoch still triggers an update. How many gradient updates happen in total?",
        key, chk, "ceiling division per epoch versus simulated batch loop",
        f"The training set has {ntrain} samples, which need ceil({ntrain}/{bs}) batches per epoch.",
        "Validation samples are not used for gradient updates.",
        "Compute the training count, divide by the batch size rounding up, and multiply by epochs."))
    return out


# ---------------------------------------------------------------- coding standards and reviews
SNIPPETS = [
    "def f(a, b):\n    if a > 0 and b > 0:\n        return a\n    for i in range(b):\n        if i % 2 == 0 or i > a:\n            a += i\n    return a",
    "def g(xs):\n    total = 0\n    for x in xs:\n        if x < 0:\n            continue\n        elif x > 100:\n            total += 100\n        else:\n            total += x\n    while total > 50:\n        total -= 7\n    return total",
    "def h(s):\n    try:\n        n = int(s)\n    except ValueError:\n        return 0\n    if n > 10 and n < 20 or n == 99:\n        return 1\n    return 2",
    "def k(rows):\n    out = []\n    for r in rows:\n        for c in r:\n            if c and c > 1:\n                out.append(c)\n            elif c is None:\n                break\n    return out",
]


def mccabe_ast(src):
    tree = ast.parse(src)
    n = 1
    for node in ast.walk(tree):
        if isinstance(node, (ast.If, ast.For, ast.While, ast.ExceptHandler)):
            n += 1
        elif isinstance(node, ast.BoolOp):
            n += len(node.values) - 1
    return n


def mccabe_regex(src):
    tokens = re.findall(r"\b(if|elif|for|while|except|and|or)\b", src)
    return 1 + len(tokens)


def review_items():
    out = []
    for n in (1, 2):
        src = SNIPPETS[n - 1]
        key, chk = mccabe_ast(src), mccabe_regex(src)
        out.append(item("coding_standards_reviews", n,
            f"A review checklist limits cyclomatic complexity to 10. Cyclomatic complexity is counted here as 1 plus one for each if, elif, for, while and except branch, plus one for each 'and' / 'or' operator. "
            f"What complexity does this function have?\n{src}",
            key, chk, "AST node walk versus keyword token count",
            f"Each branching construct and boolean operator adds one to the base of one.",
            "Count decision points: branches, loops, handlers and short-circuit operators.",
            "Add one for each decision point to a starting value of one."))
    # 3: style violations: line length and trailing whitespace and tab indentation
    rng = Random("cs3")
    lines = []
    for _ in range(14):
        body = "x" * rng.randint(60, 100)
        tail = " " * rng.choice((0, 0, 1, 3))
        indent = "\t" if rng.random() < 0.2 else "    "
        lines.append(f"{indent}{body}{tail}")
    key = sum(1 for ln in lines if len(ln.expandtabs(4)) > 88 or ln != ln.rstrip() or ln.startswith("\t"))
    chk = 0
    for ln in lines:
        flags = [bool(re.search(r"\s$", ln)), bool(re.match(r"\t", ln)), len(ln.replace("\t", "    ")) > 88]
        chk += any(flags)
    shown = [ln.replace("\t", "<TAB>").replace(" ", "_") if ln != ln.lstrip() else ln for ln in lines]
    desc = [{"indent": "TAB" if ln.startswith("\t") else "4 spaces", "chars": len(ln.strip()), "trailing_spaces": len(ln) - len(ln.rstrip())} for ln in lines]
    out.append(item("coding_standards_reviews", 3,
        f"A style checker flags a line if it starts with a tab, has trailing whitespace, or is longer than 88 characters (a tab counts as 4 characters). Each of 14 lines is described by indentation, visible characters and trailing spaces: {desc}. How many lines are flagged?",
        key, chk, "combined predicate versus per-rule regex flags",
        f"A line is flagged if any of the three rules is broken; {key} lines are.",
        "Check the three rules independently for every line.",
        "Count lines that break at least one rule, counting each line once."))
    return out


def generate(seed=0):
    if seed != 0:
        raise ValueError("quick_band2_c03 is deterministic and accepts seed=0 only")
    return (tuning_items() + svd_items() + missing_items() + model_choice_items() + pandas_items()
            + ranking_items() + keras_items() + review_items())


if __name__ == "__main__":
    print(write_items(FAMILY, generate(seed=0)))
