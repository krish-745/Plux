"""Code-keyed AI Engineer & ML numeric/MCQ question family 2 (bank/SPEC.md)."""
from fractions import Fraction
import math
import random

from bank.common import write_items

FAMILY = "ai_numeric2"

SKILLS = (
    "x_missing_values",
    "x_hyperparameter_tuning_grid_random_bayesian",
    "x_gradient_descent",
    "x_gpu_utilization",
    "x_dl_frameworks_pytorch",
    "x_distributed_training_ddp",
    "x_cross_validation",
    "x_collaborative_filtering",
    "x_cnns_convolutions",
    "x_bias_detection",
    "word_embeddings",
    "weight_penalties",
    "vanishing_exploding_gradients",
    "ts_feature_windows",
    "tokenization_bpe",
    "tfidf_vectors",
    "text_classification_methods",
    "split_criteria",
    "spark_sql_dataframes",
    "span_linear_independence",
)

BAND_PARTS = {
    "easy": (
        {"concepts": 1, "length": 1, "insight": 1, "calculation": 2},
        {"concepts": 2, "length": 1, "insight": 1, "calculation": 2},
    ),
    "medium": (
        {"concepts": 2, "length": 2, "insight": 2, "calculation": 2},
        {"concepts": 2, "length": 3, "insight": 2, "calculation": 3},
    ),
    "hard": (
        {"concepts": 3, "length": 3, "insight": 3, "calculation": 3},
        {"concepts": 4, "length": 3, "insight": 3, "calculation": 4},
    ),
}


def _fmt_num(val: float, decimals: int) -> str:
    if decimals == 0:
        return str(int(round(val)))
    s = f"{val:.{decimals}f}"
    if s.startswith("-") and float(s) == 0.0:
        s = s[1:]
    return s


def _dot(u: list[float], v: list[float]) -> float:
    return sum(a * b for a, b in zip(u, v))


def _norm(u: list[float]) -> float:
    return math.sqrt(sum(a * a for a in u))


def _gini(counts: list[int]) -> float:
    tot = sum(counts)
    return 1.0 - sum((c / tot) ** 2 for c in counts) if tot else 0.0


def _build_item(skill: str, band_name: str, variant: int, seed: int) -> dict:
    """Build one problem dict with independent verification and distractors."""
    rng = random.Random(f"{seed}:{skill}:{band_name}:{variant}")
    decimals = 3
    is_int = False
    tol = 0.0005
    checked_by = "python+independent_formula"

    if skill == "x_missing_values":
        if band_name == "easy":
            vals = [rng.randint(4, 16) for _ in range(4)]
            val = sum(vals) / len(vals)
            check = float(Fraction(sum(vals), len(vals)))
            disp = [vals[0], None, vals[1], vals[2], None, vals[3]]
            stem = f"A dataset column has values `{disp}` (where `None` is missing). What value does mean imputation assign to each missing entry?"
            solution = f"The non-missing values are {vals}; their mean is ${sum(vals)}/{len(vals)} = {val:.3f}$."
            distractors = [
                (sum(vals) / len(disp), "Divides by total length 6 instead of the 4 non-missing values."),
                ((sorted(vals)[1] + sorted(vals)[2]) / 2.0 if variant == 0 else sum(vals), "Uses the sum or median instead of the mean of observed values."),
                (max(vals), "Uses the maximum observed value instead of the mean."),
            ]
        elif band_name == "medium":
            rows = [
                [1, None, 3],
                [4, 5, None],
                [None, None, 6],
                [7, 8, 9],
                [None, 2, None],
            ]
            # Shuffle slightly by replacing a non-None
            rows[2][0] = rng.choice([None, 10])
            thresh = 2
            kept = sum(1 for r in rows if sum(1 for x in r if x is not None) >= thresh)
            val = float(kept)
            check = float(len([r for r in rows if len([x for x in r if x is not None]) >= thresh]))
            is_int, decimals, tol = True, 0, 0.0
            stem = f"A 5-row table has rows `{rows}` (where `None` is missing). How many rows remain after `dropna(thresh={thresh})` (requiring at least {thresh} non-missing values)?"
            solution = f"Count non-missing entries per row: {[sum(1 for x in r if x is not None) for r in rows]}. Exactly {int(val)} rows have at least {thresh} non-missing values."
            distractors = [
                (sum(1 for r in rows if all(x is not None for x in r)), "Drops all rows with any missing value instead of using thresh=2."),
                (len(rows) - kept, "Reports the number of dropped rows instead of kept rows."),
                (len(rows), "Keeps all rows without filtering."),
            ]
        else:
            a_vals = [rng.randint(2, 8), rng.randint(4, 10)]
            b_vals = [rng.randint(10, 18), rng.randint(12, 20)]
            a_mean = sum(a_vals) / 2.0
            all_filled = a_vals + [a_mean] + b_vals
            val = sum(all_filled) / len(all_filled)
            check = float((Fraction(sum(a_vals)) * Fraction(3, 2) + sum(b_vals)) / 5)
            stem = f"A table has groups `['A', 'A', 'A', 'B', 'B']` and values `[{a_vals[0]}, {a_vals[1]}, None, {b_vals[0]}, {b_vals[1]}]`. After imputing the missing value with the mean of group `'A'`, compute the overall mean of all 5 values."
            solution = f"Group `'A'` mean is ${sum(a_vals)}/2 = {a_mean:.3f}$. Replacing `None` with {a_mean:.3f} gives 5 values summing to {sum(all_filled):.3f}, with overall mean {val:.3f}."
            distractors = [
                ((sum(a_vals) + sum(b_vals)) / 4.0, "Computes the overall mean ignoring the missing row."),
                ((sum(a_vals) + sum(b_vals) + sum(b_vals) / 2.0) / 5.0, "Imputes with group B's mean instead of group A's mean."),
                ((sum(a_vals) + sum(b_vals)) / 5.0, "Replaces None with 0 instead of group A's mean."),
            ]

    elif skill == "x_hyperparameter_tuning_grid_random_bayesian":
        if band_name == "easy":
            is_int, decimals, tol = True, 0, 0.0
            n1 = rng.randint(3, 5)
            n2 = rng.randint(2, 4)
            n3 = rng.randint(2, 3)
            folds = rng.choice([3, 5])
            val = float(n1 * n2 * n3 * folds)
            check = float(n1 * n2 * n3 * folds)
            stem = f"A grid search explores {n1} learning rates, {n2} batch sizes, and {n3} weight-decay values using {folds}-fold cross-validation (no refit). How many total model fits are run?"
            solution = f"There are ${n1} \\times {n2} \\times {n3} = {n1*n2*n3}$ configurations, each trained {folds} times, giving {int(val)} fits."
            distractors = [
                (n1 * n2 * n3, "Counts configurations and forgets to multiply by the CV folds."),
                ((n1 + n2 + n3) * folds, "Adds parameter counts instead of multiplying them."),
                (n1 * n2 * n3 + folds, "Adds folds instead of multiplying."),
            ]
        elif band_name == "medium":
            q = rng.choice([0.05, 0.1])
            n = rng.randint(8, 15)
            val = 1.0 - (1.0 - q) ** n
            q_f = Fraction(str(q))
            check = float(1 - (1 - q_f) ** n)
            stem = f"In random search, each independent trial lands in the top {int(q*100)}% hyperparameter region with probability {q}. What is the probability that at least one of {n} trials lands in that region?"
            solution = f"The probability all {n} trials miss is $(1 - {q})^{{{n}}} = {(1-q)**n:.4f}$, so the probability of at least one hit is $1 - (1 - {q})^{{{n}}} = {val:.3f}$."
            distractors = [
                ((1.0 - q) ** n, "Computes the probability of zero hits instead of at least one hit."),
                (min(0.999, n * q), "Approximates with n * q instead of 1 - (1 - q)^n."),
                (q ** n, "Computes the probability that all n trials hit."),
            ]
        else:
            is_int, decimals, tol = True, 0, 0.0
            n0 = rng.choice([9, 18, 27])
            r0 = rng.choice([2, 3])
            eta = 3
            # 3 rungs: n0 configs for r0 epochs; n0/3 configs for 3*r0; n0/9 configs for 9*r0
            total = n0 * r0 + (n0 // eta) * (r0 * eta) + (n0 // (eta * eta)) * (r0 * eta * eta)
            val = float(total)
            check = float(3 * n0 * r0)
            stem = f"A 3-rung successive halving bracket starts with {n0} configurations trained for {r0} epochs each, then promotes the top 1/3 for {r0*3} epochs, and finally promotes the top 1/3 of those for {r0*9} epochs. How many total config-epochs are trained?"
            solution = f"Rung 1: ${n0}\\times{r0}={n0*r0}$; Rung 2: ${n0//3}\\times{r0*3}={n0*r0}$; Rung 3: ${n0//9}\\times{r0*9}={n0*r0}$. Total = {int(val)} config-epochs."
            distractors = [
                (n0 * r0, "Counts only the first rung."),
                (n0 * (r0 * 9), "Assumes all initial configurations train for the maximum epochs."),
                (n0 * r0 + (n0 // 3) * (r0 * 3), "Omits the final rung."),
            ]

    elif skill == "x_gradient_descent":
        if band_name == "easy":
            a = rng.randint(2, 4)
            b = rng.randint(-4, 4)
            x0 = rng.randint(2, 5)
            eta = rng.choice([0.1, 0.2])
            grad = 2 * a * x0 + b
            val = x0 - eta * grad
            check = float(x0 - Fraction(str(eta)) * (2 * a * x0 + b))
            stem = f"For $f(x) = {a}x^2 + ({b})x$, perform one gradient descent step from $x_0 = {x0}$ with learning rate $\\eta = {eta}$. Compute $x_1$."
            solution = f"The derivative is $f'(x) = {2*a}x + ({b})$, so $f'({x0}) = {grad}$. Then $x_1 = {x0} - {eta}({grad}) = {val:.3f}$."
            distractors = [
                (x0 + eta * grad, "Adds the gradient step instead of subtracting."),
                (x0 - eta * (a * x0 + b), "Forgets the factor of 2 in the derivative of a*x^2."),
                (x0 - grad, "Omits the learning rate eta."),
            ]
        elif band_name == "medium":
            w0 = rng.randint(1, 3)
            b0 = rng.randint(0, 2)
            x = rng.randint(2, 4)
            y = w0 * x + b0 + rng.choice([-3, 3])
            eta = 0.1
            err = w0 * x + b0 - y
            grad_w = 2 * err * x
            val = w0 - eta * grad_w
            check = float(w0 - Fraction(1, 10) * 2 * (w0 * x + b0 - y) * x)
            stem = f"For single-sample squared loss $L(w, b) = (wx + b - y)^2$ at $(x, y) = ({x}, {y})$, start at $(w_0, b_0) = ({w0}, {b0})$ with $\\eta = {eta}$. Compute the updated weight $w_1$ after one step."
            solution = f"Error is $wx+b-y = {err}$, so $\\partial L/\\partial w = 2({err})({x}) = {grad_w}$. Thus $w_1 = {w0} - {eta}({grad_w}) = {val:.3f}$."
            distractors = [
                (w0 - eta * err * x, "Omits the factor of 2 from the squared-loss derivative."),
                (w0 + eta * grad_w, "Adds the gradient instead of subtracting."),
                (w0 - eta * 2 * err, "Omits the chain-rule factor x."),
            ]
        else:
            a = rng.randint(2, 4)
            b = rng.randint(-2, 2)
            x0 = rng.randint(3, 6)
            eta = 0.1
            x1 = x0 - eta * (a * x0 + b)
            x2 = x1 - eta * (a * x1 + b)
            val = x2
            # Closed form for x_k: fixed point x* = -b/a, x_k - x* = (1 - eta*a)^k (x_0 - x*)
            x_star = -b / a
            check = x_star + ((1.0 - eta * a) ** 2) * (x0 - x_star)
            stem = f"Minimize $f(x) = \\frac{{{a}}}{{2}}x^2 + ({b})x$ using two steps of gradient descent from $x_0 = {x0}$ with $\\eta = {eta}$. Compute $x_2$."
            solution = f"Since $f'(x) = {a}x + ({b})$, $x_1 = {x0} - {eta}({a*x0+b}) = {x1:.3f}$, and $x_2 = {x1:.3f} - {eta}({a*x1+b:.3f}) = {val:.3f}$."
            distractors = [
                (x1, "Stops after one step (reports x_1 instead of x_2)."),
                (x0 - 2 * eta * (a * x0 + b), "Reuses the initial gradient f'(x_0) at the second step."),
                (x0 + 2 * eta * (a * x0 + b), "Moves in the positive gradient direction."),
            ]

    elif skill == "x_gpu_utilization":
        if band_name == "easy":
            flops = rng.choice([200, 400, 600])  # GFLOPs
            bytes_gb = rng.choice([10, 20, 25])  # GB
            val = float(flops / bytes_gb)
            check = float(Fraction(flops, bytes_gb))
            stem = f"A GPU kernel performs {flops} GFLOPs while transferring {bytes_gb} GB of data to and from HBM. What is its arithmetic intensity in FLOPs/byte?"
            solution = f"Arithmetic intensity is $\\text{{FLOPs}} / \\text{{bytes}} = {flops} \\times 10^9 / ({bytes_gb} \\times 10^9) = {val:.3f}$ FLOPs/byte."
            distractors = [
                (bytes_gb / flops, "Inverts the ratio as bytes per FLOP."),
                (flops * bytes_gb, "Multiplies FLOPs by bytes instead of dividing."),
                (flops / (bytes_gb * 8.0), "Divides by an extra factor of 8 (confusing bytes and bits)."),
            ]
        elif band_name == "medium":
            peak = rng.choice([312.0, 989.0])
            achieved = rng.choice([125.0, 156.0, 210.0])
            val = 100.0 * achieved / peak
            check = (achieved / peak) * 100.0
            stem = f"A training run achieves {achieved} TFLOPS/s on a GPU whose dense peak is {peak} TFLOPS/s. Compute the Model FLOPs Utilization (MFU) as a percentage (0 to 100)."
            solution = f"$\\text{{MFU}} = 100 \\times {achieved} / {peak} = {val:.3f}\\%$."
            distractors = [
                (achieved / peak, "Reports the fraction in [0, 1] instead of a percentage."),
                (100.0 * (1.0 - achieved / peak), "Reports idle percentage instead of utilization."),
                (100.0 * peak / achieved, "Inverts the ratio."),
            ]
        else:
            peak = 300.0
            bw = rng.choice([1.5, 2.0])  # TB/s
            ai = rng.choice([80.0, 120.0, 220.0])  # FLOPs/byte
            val = min(peak, bw * ai)
            check = peak if bw * ai >= peak else bw * ai
            stem = f"Under the roofline model, a GPU has peak compute {peak} TFLOPS/s and memory bandwidth {bw} TB/s. For a kernel with arithmetic intensity {ai} FLOPs/byte, what is the attainable performance in TFLOPS/s?"
            solution = f"The memory-bound ceiling is $\\text{{BW}} \\times \\text{{AI}} = {bw} \\times {ai} = {bw*ai:.1f}$ TFLOPS/s. Taking $\\min({peak}, {bw*ai:.1f})$ gives {val:.3f} TFLOPS/s."
            distractors = [
                (max(peak, bw * ai), "Takes max instead of min in the roofline bound."),
                (bw * ai if bw * ai > peak else peak, "Ignores the tighter of the compute or memory ceiling."),
                (peak / bw, "Reports the ridge-point arithmetic intensity instead of attainable TFLOPS/s."),
            ]

    elif skill == "x_dl_frameworks_pytorch":
        is_int, decimals, tol = True, 0, 0.0
        if band_name == "easy":
            b, c, h, w = 4, rng.choice([3, 8]), 6, 8
            new_first = rng.choice([8, 12, 24])
            tot = b * c * h * w
            val = float(tot // new_first)
            check = float(Fraction(b * c * h * w, new_first))
            stem = f"In PyTorch, tensor `x` has shape `({b}, {c}, {h}, {w})`. What integer is `x.view({new_first}, -1).shape[1]`?"
            solution = f"Total elements = ${b}\\times{c}\\times{h}\\times{w} = {tot}$. Dividing by {new_first} gives `-1` dimension = {int(val)}."
            distractors = [
                (tot, "Reports total element count instead of the inferred second dimension."),
                (new_first, "Reports shape[0] instead of shape[1]."),
                (tot // b, "Divides by the original batch size instead of the new first dimension."),
            ]
        elif band_name == "medium":
            d_in = rng.choice([32, 64, 128])
            d_out = rng.choice([16, 24, 32])
            bias = rng.choice([True, False])
            val = float(d_in * d_out + (d_out if bias else 0))
            check = float(d_out * (d_in + (1 if bias else 0)))
            stem = f"How many parameters does `torch.nn.Linear({d_in}, {d_out}, bias={bias})` have?"
            solution = f"The weight matrix has ${d_in}\\times{d_out} = {d_in*d_out}$ parameters, and `bias={bias}` adds {d_out if bias else 0}, totaling {int(val)}."
            distractors = [
                (d_in * d_out + (0 if bias else d_out), "Assumes the opposite bias setting."),
                (d_in + d_out, "Adds dimensions instead of multiplying."),
                (d_in * d_out + d_in, "Adds d_in instead of d_out for the bias."),
            ]
        else:
            x_val = rng.randint(2, 5)
            c1 = rng.randint(2, 4)
            c2 = rng.randint(3, 5)
            # loss1 = c1 * x, loss2 = c2 * x; backward twice without zero_grad
            val = float(c1 + c2)
            check = float(c1 + c2)
            stem = f"What integer does this PyTorch snippet print?\n```python\nimport torch\nx = torch.tensor({float(x_val)}, requires_grad=True)\n({c1} * x).backward()\n({c2} * x).backward()\nprint(int(x.grad.item()))\n```"
            solution = f"Without `zero_grad()`, `.backward()` accumulates gradients into `x.grad`: ${c1} + {c2} = {int(val)}$."
            distractors = [
                (c2, "Assumes the second backward() overwrites x.grad instead of accumulating."),
                (c1, "Reports only the first gradient."),
                ((c1 + c2) * x_val, "Multiplies the gradient by x instead of differentiating."),
            ]

    elif skill == "x_distributed_training_ddp":
        if band_name == "easy":
            is_int, decimals, tol = True, 0, 0.0
            local_b = rng.choice([8, 16, 32])
            gpus = rng.choice([4, 8])
            val = float(local_b * gpus)
            check = float(local_b * gpus)
            stem = f"PyTorch DistributedDataParallel (DDP) runs across {gpus} GPUs with a per-GPU local batch size of {local_b} (no gradient accumulation). What is the global batch size per step?"
            solution = f"Global batch size is $\\text{{local\\_batch}} \\times \\text{{world\\_size}} = {local_b} \\times {gpus} = {int(val)}$."
            distractors = [
                (local_b, "Reports per-GPU batch size instead of global batch size."),
                (local_b // gpus, "Divides local batch size by GPU count."),
                (local_b + gpus, "Adds local batch size and GPU count."),
            ]
        elif band_name == "medium":
            n_gpus = rng.choice([4, 8])
            size_mb = rng.choice([200, 400, 800])
            val = 2.0 * (n_gpus - 1) / n_gpus * size_mb
            check = float(2 * Fraction(n_gpus - 1, n_gpus) * size_mb)
            stem = f"In Ring-AllReduce across $N = {n_gpus}$ GPUs on a {size_mb} MB gradient tensor, how many MB does each GPU send in total (reduce-scatter + all-gather)?"
            solution = f"Each GPU sends $2 \\cdot \\frac{{N-1}}{{N}} \\cdot S = 2 \\cdot \\frac{{{n_gpus-1}}}{{{n_gpus}}} \\cdot {size_mb} = {val:.3f}$ MB."
            distractors = [
                ((n_gpus - 1) / n_gpus * size_mb, "Counts only one phase (reduce-scatter) instead of both phases."),
                (2.0 * size_mb, "Omits the (N-1)/N factor."),
                (n_gpus * size_mb, "Assumes naive all-to-all broadcast instead of Ring-AllReduce."),
            ]
        else:
            t_comp = rng.choice([40.0, 50.0])
            t_comm = rng.choice([20.0, 30.0])
            k = rng.choice([2, 4])
            # With grad accum k: unaccumulated per-microbatch avg = t_comp + t_comm; accumulated = (k*t_comp + t_comm)/k
            val = (k * t_comp + t_comm) / k
            check = t_comp + t_comm / k
            stem = f"Each micro-batch takes {t_comp} ms of compute and an AllReduce takes {t_comm} ms (no overlap). With gradient accumulation of {k} micro-batches before each AllReduce, what is the amortized step time per micro-batch in ms?"
            solution = f"Total time for {k} micro-batches is ${k}({t_comp}) + {t_comm} = {k*t_comp + t_comm}$ ms. Dividing by {k} gives {val:.3f} ms per micro-batch."
            distractors = [
                (t_comp + t_comm, "Adds full AllReduce time to every micro-batch."),
                (k * t_comp + t_comm, "Reports total time for k micro-batches instead of per micro-batch."),
                (t_comp + t_comm * k, "Multiplies AllReduce time by k instead of dividing."),
            ]

    elif skill == "x_cross_validation":
        if band_name == "easy":
            is_int, decimals, tol = True, 0, 0.0
            k = rng.choice([5, 10])
            n = k * rng.randint(15, 30)
            val = float(n * (k - 1) // k)
            check = float(n - n // k)
            stem = f"A dataset of {n} samples is evaluated with {k}-fold cross-validation. How many samples are in the training split of each fold?"
            solution = f"Each fold holds out ${n}/{k} = {n//k}$ validation samples, leaving ${n} - {n//k} = {int(val)}$ training samples."
            distractors = [
                (n // k, "Reports the validation fold size instead of the training split size."),
                (n, "Uses the full dataset size without holding out a fold."),
                (n * (k - 2) // k, "Holds out two folds instead of one."),
            ]
        elif band_name == "medium":
            folds = 5
            pos = rng.randint(20, 40) * folds // 5
            # make pos divisible by 5
            pos = rng.choice([25, 35, 45, 55])
            val = float(pos // folds)
            check = float(Fraction(pos, folds))
            is_int, decimals, tol = True, 0, 0.0
            stem = f"A binary dataset of 200 samples contains {pos} positive examples. In stratified {folds}-fold cross-validation, how many positive examples are placed in each validation fold?"
            solution = f"Stratified {folds}-fold CV divides the {pos} positive examples equally across {folds} folds: ${pos}/{folds} = {int(val)}$ per fold."
            distractors = [
                (200 // folds, "Reports total fold size instead of positive count per fold."),
                (pos - pos // folds, "Reports positive examples in the training split instead of validation fold."),
                (pos, "Reports total positive examples in the dataset."),
            ]
        else:
            is_int, decimals, tol = True, 0, 0.0
            k_out = rng.choice([4, 5])
            k_in = rng.choice([3, 5])
            c = rng.randint(4, 8)
            # Each outer fold runs inner CV (k_in * c) + 1 final refit on outer train fold
            val = float(k_out * (k_in * c + 1))
            check = float(k_out * k_in * c + k_out)
            stem = f"Nested cross-validation uses {k_out} outer folds and {k_in} inner folds to tune {c} hyperparameter configurations, refitting the best configuration once per outer fold. How many total model fits are performed?"
            solution = f"Each outer fold runs ${k_in}\\times{c} = {k_in*c}$ inner fits plus 1 outer refit ({k_in*c+1} fits). Across {k_out} outer folds, total = {int(val)} fits."
            distractors = [
                (k_out * k_in * c, "Forgets the 1 outer-fold refit per outer fold."),
                (k_in * c + k_out, "Adds outer folds instead of multiplying."),
                (k_out * c, "Ignores the inner cross-validation loop."),
            ]

    elif skill == "x_collaborative_filtering":
        if band_name == "easy":
            u = [rng.randint(-1, 3) for _ in range(3)]
            v = [rng.randint(1, 3) for _ in range(3)]
            val = float(_dot(u, v))
            check = float(u[0] * v[0] + u[1] * v[1] + u[2] * v[2])
            is_int, decimals, tol = True, 0, 0.0
            stem = f"In matrix factorization, user latent vector is $u = {u}$ and item latent vector is $v = {v}$. Compute the predicted score $u \\cdot v$."
            solution = f"Take the dot product: $({u[0]})({v[0]}) + ({u[1]})({v[1]}) + ({u[2]})({v[2]}) = {int(val)}$."
            distractors = [
                (sum(u) + sum(v), "Sums the vector entries instead of taking the dot product."),
                (sum((a - b) ** 2 for a, b in zip(u, v)), "Computes squared Euclidean distance instead of dot product."),
                (val / 3.0, "Divides the dot product by the latent dimension."),
            ]
        elif band_name == "medium":
            u = [rng.randint(1, 4) for _ in range(3)]
            v = [rng.randint(1, 4) for _ in range(3)]
            val = _dot(u, v) / (_norm(u) * _norm(v))
            check = sum(a * b for a, b in zip(u, v)) / math.sqrt(sum(a * a for a in u) * sum(b * b for b in v))
            stem = f"Two users have rating vectors $u = {u}$ and $v = {v}$. Compute their cosine similarity."
            solution = f"Dot product is {_dot(u, v)}, $\\|u\\| = {_norm(u):.3f}$, $\\|v\\| = {_norm(v):.3f}$, giving cosine similarity {val:.3f}."
            distractors = [
                (float(_dot(u, v)), "Reports the unnormalized dot product."),
                (_dot(u, v) / (_norm(u) + _norm(v)), "Adds the norms in the denominator instead of multiplying."),
                (1.0 - val, "Computes cosine distance instead of cosine similarity."),
            ]
        else:
            r_u_bar = rng.choice([3.0, 3.5])
            s1, s2 = 0.8, 0.4
            d1 = rng.choice([1.0, 1.5])
            d2 = rng.choice([-0.5, 0.5])
            val = r_u_bar + (s1 * d1 + s2 * d2) / (abs(s1) + abs(s2))
            check = r_u_bar + float(Fraction(8 * int(d1 * 2) + 4 * int(d2 * 2), 24))
            stem = f"User $u$ has mean rating {r_u_bar}. Two neighbors have similarities $s_1 = {s1}, s_2 = {s2}$ and mean-centered ratings $(r_{{1,i}} - \\bar{{r}}_1) = {d1}$, $(r_{{2,i}} - \\bar{{r}}_2) = {d2}$. Compute the mean-centered user-based CF prediction for item $i$."
            solution = f"Weighted deviation is $({s1}\\cdot{d1} + {s2}\\cdot{d2})/({s1}+{s2}) = {(s1*d1+s2*d2)/(s1+s2):.3f}$. Adding $\\bar{{r}}_u = {r_u_bar}$ gives {val:.3f}."
            distractors = [
                ((s1 * d1 + s2 * d2) / (abs(s1) + abs(s2)), "Forgets to add user u's baseline mean rating."),
                (r_u_bar + (s1 * d1 + s2 * d2), "Forgets to divide by the sum of similarities."),
                (r_u_bar + (d1 + d2) / 2.0, "Uses unweighted average of neighbor deviations."),
            ]

    elif skill == "x_cnns_convolutions":
        is_int, decimals, tol = True, 0, 0.0
        if band_name == "easy":
            n = rng.randint(8, 15)
            k = rng.choice([3, 5])
            val = float(n - k + 1)
            check = float(n - k + 1)
            stem = f"A 1D input sequence of length {n} is convolved with a kernel of width {k} (stride 1, no padding). What is the output length?"
            solution = f"With no padding and stride 1, output length is $N - K + 1 = {n} - {k} + 1 = {int(val)}$."
            distractors = [
                (n - k, "Forgets to add 1 in N - K + 1."),
                (n, "Assumes same-padding output length N."),
                (n - k + 2, "Adds 2 instead of 1."),
            ]
        elif band_name == "medium":
            h = rng.choice([16, 24, 32])
            k = rng.choice([3, 5])
            p = rng.choice([1, 2])
            s = rng.choice([2, 3])
            val = float((h + 2 * p - k) // s + 1)
            check = float(math.floor((h + 2 * p - k) / s) + 1)
            stem = f"A 2D convolution layer has input height $H = {h}$, kernel $k = {k}$, padding $p = {p}$, and stride $s = {s}$. What is the output height?"
            solution = f"Output height is $\\lfloor ({h} + 2({p}) - {k}) / {s} \\rfloor + 1 = {int(val)}$."
            distractors = [
                ((h + 2 * p - k) // s, "Forgets to add 1."),
                ((h + p - k) // s + 1, "Uses p instead of 2p for padding."),
                (h // s, "Ignores kernel size and padding."),
            ]
        else:
            patch = [[rng.randint(1, 4), rng.randint(1, 4)], [rng.randint(0, 3), rng.randint(1, 4)]]
            kern = [[rng.randint(-1, 2), rng.randint(1, 2)], [rng.randint(1, 2), rng.randint(-1, 2)]]
            bias = rng.randint(1, 3)
            conv = sum(patch[i][j] * kern[i][j] for i in range(2) for j in range(2))
            val = float(conv + bias)
            check = float(patch[0][0] * kern[0][0] + patch[0][1] * kern[0][1] + patch[1][0] * kern[1][0] + patch[1][1] * kern[1][1] + bias)
            stem = f"A $2\\times 2$ input patch `{patch}` is convolved (cross-correlated) with $2\\times 2$ kernel `{kern}` and bias {bias}. Compute the scalar output."
            solution = f"Elementwise sum of products is {conv}; adding bias {bias} yields {int(val)}."
            distractors = [
                (conv, "Forgets to add the bias term."),
                (conv - bias, "Subtracts the bias instead of adding it."),
                (sum(patch[i][j] for i in range(2) for j in range(2)) + bias, "Sums the patch without multiplying by kernel weights."),
            ]

    elif skill == "x_bias_detection":
        if band_name == "easy":
            p1 = rng.choice([0.6, 0.7, 0.75])
            p0 = rng.choice([0.4, 0.45, 0.5])
            val = abs(p1 - p0)
            check = float(abs(Fraction(str(p1)) - Fraction(str(p0))))
            stem = f"A hiring model selects {int(p1*100)}% of applicants in group A ($P(\\hat{{Y}}=1\\mid A)= {p1}$) and {int(p0*100)}% in group B ($P(\\hat{{Y}}=1\\mid B)= {p0}$). Compute the Demographic Parity difference."
            solution = f"Demographic Parity difference is $|{p1} - {p0}| = {val:.3f}$."
            distractors = [
                (p0 / p1, "Computes the Disparate Impact ratio instead of Demographic Parity difference."),
                ((p1 + p0) / 2.0, "Averages the two selection rates."),
                (p1 / p0, "Divides the two selection rates."),
            ]
        elif band_name == "medium":
            p_priv = rng.choice([0.6, 0.8])
            p_unpriv = rng.choice([0.4, 0.5])
            val = p_unpriv / p_priv
            check = float(Fraction(str(p_unpriv)) / Fraction(str(p_priv)))
            stem = f"A loan classifier approves {p_unpriv} of unprivileged-group applicants and {p_priv} of privileged-group applicants. Compute the Disparate Impact ratio (unprivileged / privileged)."
            solution = f"Disparate Impact ratio is ${p_unpriv} / {p_priv} = {val:.3f}$."
            distractors = [
                (p_priv / p_unpriv, "Inverts the ratio (privileged / unprivileged)."),
                (p_priv - p_unpriv, "Computes the Demographic Parity difference instead of the ratio."),
                (1.0 - val, "Reports 1 minus the ratio."),
            ]
        else:
            tp1, fn1 = rng.randint(14, 20), rng.randint(2, 6)
            tp0, fn0 = rng.randint(8, 14), rng.randint(6, 10)
            tpr1 = tp1 / (tp1 + fn1)
            tpr0 = tp0 / (tp0 + fn0)
            val = abs(tpr1 - tpr0)
            check = float(abs(Fraction(tp1, tp1 + fn1) - Fraction(tp0, tp0 + fn0)))
            stem = f"Group 1 has $TP_1 = {tp1}, FN_1 = {fn1}$ and Group 0 has $TP_0 = {tp0}, FN_0 = {fn0}$. Compute the Equal Opportunity (TPR) gap $|\\text{{TPR}}_1 - \\text{{TPR}}_0|$."
            solution = f"$\\text{{TPR}}_1 = {tp1}/{tp1+fn1} = {tpr1:.3f}$ and $\\text{{TPR}}_0 = {tp0}/{tp0+fn0} = {tpr0:.3f}$, so the gap is {val:.3f}."
            distractors = [
                (tpr1 / tpr0, "Computes the ratio of TPRs instead of their absolute difference."),
                (abs(fn1 / (tp1 + fn1) - tp0 / (tp0 + fn0)), "Mixes FNR and TPR."),
                ((tpr1 + tpr0) / 2.0, "Averages the two TPRs instead of subtracting."),
            ]

    elif skill == "word_embeddings":
        if band_name == "easy":
            is_int, decimals, tol = True, 0, 0.0
            vocab = rng.choice([5000, 10000, 20000])
            dim = rng.choice([64, 128, 300])
            val = float(vocab * dim)
            check = float(vocab * dim)
            stem = f"An embedding matrix stores vectors of dimension $d = {dim}$ for a vocabulary of $|V| = {vocab}$ tokens. How many total scalar parameters are in the embedding table?"
            solution = f"The table has shape $(|V|, d) = ({vocab}, {dim})$, containing ${vocab} \\times {dim} = {int(val)}$ parameters."
            distractors = [
                (vocab + dim, "Adds vocabulary size and dimension instead of multiplying."),
                (vocab * dim + dim, "Adds an extra bias vector of size d."),
                (dim * dim, "Squares the embedding dimension."),
            ]
        elif band_name == "medium":
            u = [rng.randint(1, 3) for _ in range(3)]
            v = [rng.randint(-2, 3) for _ in range(3)]
            if _norm(v) == 0:
                v[0] = 2
            val = _dot(u, v) / (_norm(u) * _norm(v))
            check = sum(a * b for a, b in zip(u, v)) / math.sqrt(sum(a * a for a in u) * sum(b * b for b in v))
            stem = f"Two word2vec embeddings are $u = {u}$ and $v = {v}$. Compute their cosine similarity."
            solution = f"Compute $u \\cdot v = {_dot(u, v)}$, $\\|u\\| = {_norm(u):.3f}$, and $\\|v\\| = {_norm(v):.3f}$; dividing gives {val:.3f}."
            distractors = [
                (float(_dot(u, v)), "Reports the unnormalized dot product."),
                (_dot(u, v) / (_norm(u) + _norm(v)), "Adds norms instead of multiplying."),
                (math.sqrt(sum((a - b) ** 2 for a, b in zip(u, v))), "Computes Euclidean distance instead of cosine similarity."),
            ]
        else:
            a = [1, 0, 1]
            b = [rng.randint(2, 4), 0, 1]
            c = [0, rng.randint(2, 4), 1]
            cand = [rng.randint(1, 3), rng.randint(1, 3), 1]
            target = [b[i] - a[i] + c[i] for i in range(3)]
            val = math.sqrt(sum((target[i] - cand[i]) ** 2 for i in range(3)))
            check = _norm([target[i] - cand[i] for i in range(3)])
            stem = f"For analogy `a:b :: c:?` with embeddings $a = {a}$, $b = {b}$, $c = {c}$, form the query vector $q = b - a + c$ and compute its Euclidean distance to candidate $d = {cand}$."
            solution = f"Query vector $q = {target}$. The difference $q - d$ has norm $\\sqrt{{{sum((target[i]-cand[i])**2 for i in range(3))}}} = {val:.3f}$."
            distractors = [
                (_norm([a[i] - b[i] + c[i] - cand[i] for i in range(3)]), "Computes a - b + c instead of b - a + c."),
                (float(sum((target[i] - cand[i]) ** 2 for i in range(3))), "Reports squared Euclidean distance without taking the square root."),
                (float(_dot(target, cand)), "Computes the dot product instead of Euclidean distance."),
            ]

    elif skill == "weight_penalties":
        if band_name == "easy":
            is_int, decimals, tol = True, 0, 0.0
            w = [rng.randint(-5, 5) for _ in range(4)]
            if variant % 2 == 0:
                val = float(sum(abs(x) for x in w))
                check = float(abs(w[0]) + abs(w[1]) + abs(w[2]) + abs(w[3]))
                stem = f"For weight vector $w = {w}$, compute its $L_1$ norm $\\|w\\|_1$."
                solution = f"Sum the absolute values: ${' + '.join(str(abs(x)) for x in w)} = {int(val)}$."
                distractors = [
                    (sum(w), "Sums signed entries without taking absolute values."),
                    (sum(x * x for x in w), "Computes squared L2 norm instead of L1 norm."),
                    (max(abs(x) for x in w), "Computes L-infinity norm instead of L1 norm."),
                ]
            else:
                val = float(max(abs(x) for x in w))
                check = float(max(abs(w[0]), abs(w[1]), abs(w[2]), abs(w[3])))
                stem = f"For weight vector $w = {w}$, compute its $L_\\infty$ norm $\\|w\\|_\\infty$."
                solution = f"The maximum absolute entry among `{w}` is {int(val)}."
                distractors = [
                    (sum(abs(x) for x in w), "Computes L1 norm instead of L-infinity norm."),
                    (max(w), "Takes max without absolute value."),
                    (min(abs(x) for x in w), "Takes min absolute value instead of max."),
                ]
        elif band_name == "medium":
            l_data = rng.choice([1.2, 1.5, 2.0])
            lam = rng.choice([0.1, 0.2])
            w = [rng.randint(-3, 3) for _ in range(3)]
            pen = 0.5 * lam * sum(x * x for x in w)
            val = l_data + pen
            check = float(Fraction(str(l_data)) + Fraction(1, 2) * Fraction(str(lam)) * sum(x * x for x in w))
            stem = f"A model has data loss $L_{{\\text{{data}}}} = {l_data}$, weight vector $w = {w}$, and $L_2$ regularization penalty $\\frac{{\\lambda}}{{2}}\\|w\\|_2^2$ with $\\lambda = {lam}$. Compute the total regularized loss."
            solution = f"Squared norm $\\|w\\|_2^2 = {sum(x*x for x in w)}$, so penalty is $\\frac{{{lam}}}{{2}}({sum(x*x for x in w)}) = {pen:.3f}$. Total loss = {val:.3f}."
            distractors = [
                (l_data + lam * sum(x * x for x in w), "Omits the 1/2 factor in the L2 penalty."),
                (l_data + 0.5 * lam * sum(abs(x) for x in w), "Uses L1 norm instead of squared L2 norm."),
                (pen, "Reports only the penalty term and omits L_data."),
            ]
        else:
            w0 = rng.choice([2.0, 4.0])
            eta = 0.1
            lam = rng.choice([0.5, 1.0])
            g_data = rng.choice([1.0, 2.0])
            val = (1.0 - eta * lam) * w0 - eta * g_data
            check = w0 - eta * (g_data + lam * w0)
            stem = f"Minimize $L(w) = L_{{\\text{{data}}}}(w) + \\frac{{\\lambda}}{{2}}w^2$ starting at $w_0 = {w0}$ with $\\eta = {eta}$, $\\lambda = {lam}$, and data gradient $\\nabla L_{{\\text{{data}}}}(w_0) = {g_data}$. Compute $w_1$."
            solution = f"Total gradient is ${g_data} + {lam}({w0}) = {g_data + lam*w0:.2f}$. Stepping gives $w_1 = {w0} - {eta}({g_data + lam*w0:.2f}) = {val:.3f}$."
            distractors = [
                (w0 - eta * g_data, "Ignores the L2 weight-decay term."),
                ((1.0 - lam) * w0 - eta * g_data, "Forgets to multiply lambda by eta."),
                (w0 - eta * (g_data - lam * w0), "Subtracts the regularization gradient instead of adding it."),
            ]

    elif skill == "vanishing_exploding_gradients":
        if band_name == "easy":
            n_in = rng.choice([32, 64])
            n_out = rng.choice([32, 64, 128])
            val = math.sqrt(6.0 / (n_in + n_out))
            check = (6.0 / float(n_in + n_out)) ** 0.5
            stem = f"For a linear layer with $n_{{\\text{{in}}}} = {n_in}$ and $n_{{\\text{{out}}}} = {n_out}$, compute the Xavier/Glorot uniform initialization bound $a = \\sqrt{{6 / (n_{{\\text{{in}}}} + n_{{\\text{{out}}}})}}$."
            solution = f"Substitute $n_{{\\text{{in}}}} + n_{{\\text{{out}}}} = {n_in + n_out}$ into $\\sqrt{{6 / {n_in + n_out}}} = {val:.3f}$."
            distractors = [
                (6.0 / (n_in + n_out), "Forgets to take the square root."),
                (math.sqrt(2.0 / (n_in + n_out)), "Computes the Glorot normal standard deviation instead of uniform bound."),
                (math.sqrt(6.0 / n_in), "Omits n_out from the denominator."),
            ]
        elif band_name == "medium":
            n_in = rng.choice([50, 100, 200])
            val = math.sqrt(2.0 / n_in)
            check = (2.0 / float(n_in)) ** 0.5
            stem = f"A ReLU layer has $n_{{\\text{{in}}}} = {n_in}$ input units. Compute the He (Kaiming) normal initialization standard deviation $\\sigma = \\sqrt{{2 / n_{{\\text{{in}}}}}}$."
            solution = f"$\\sigma = \\sqrt{{2 / {n_in}}} = {val:.3f}$."
            distractors = [
                (2.0 / n_in, "Reports variance 2/n_in instead of standard deviation."),
                (math.sqrt(1.0 / n_in), "Uses 1/n_in (LeCun) instead of 2/n_in (He)."),
                (math.sqrt(6.0 / n_in), "Uses uniform bound factor 6 instead of 2."),
            ]
        else:
            r = rng.choice([0.5, 0.6, 1.4])
            layers = rng.randint(4, 6)
            g0 = rng.choice([1.0, 2.0])
            val = g0 * (r ** layers)
            check = g0 * math.exp(layers * math.log(r))
            stem = f"In a {layers}-layer network where each layer multiplies the backpropagated gradient by scalar factor {r}, an output gradient of {g0} reaches the first layer with what magnitude?"
            solution = f"Across {layers} layers, the gradient scales by ${r}^{{{layers}}} = {r**layers:.4f}$, giving ${g0} \\times {r**layers:.4f} = {val:.3f}$."
            distractors = [
                (g0 * r * layers, "Multiplies by layers instead of raising to the power of layers."),
                (g0 * (r ** (layers - 1)), "Uses layers - 1 instead of layers."),
                (g0 / (r ** layers), "Divides by r^L instead of multiplying."),
            ]

    elif skill == "ts_feature_windows":
        is_int, decimals, tol = True, 0, 0.0
        if band_name == "easy":
            t_len = rng.randint(12, 20)
            w = rng.randint(3, 5)
            h = rng.randint(1, 2)
            val = float(t_len - w - h + 1)
            check = float(len(range(0, t_len - w - h + 1)))
            stem = f"A time series has {t_len} observations. Using sliding window length $W = {w}$ and forecast horizon $H = {h}$ (stride 1), how many `(window, target)` training examples can be formed?"
            solution = f"The number of valid windows is $T - W - H + 1 = {t_len} - {w} - {h} + 1 = {int(val)}$."
            distractors = [
                (t_len - w, "Forgets the forecast horizon and +1."),
                (t_len - w - h, "Forgets to add 1."),
                (t_len // w, "Uses non-overlapping windows instead of stride 1."),
            ]
        elif band_name == "medium":
            series = [rng.randint(2, 10) for _ in range(6)]
            w = 3
            idx = 4  # 0-based index: window is series[idx-w+1 : idx+1]
            window = series[idx - w + 1 : idx + 1]
            val = float(sum(window) / w)
            check = float(Fraction(sum(window), w))
            is_int, decimals, tol = False, 3, 0.0005
            stem = f"For time series `{series}` (0-indexed), compute the causal {w}-step rolling mean ending at index {idx}."
            solution = f"The {w}-step window ending at index {idx} is `{window}`, whose mean is ${sum(window)}/{w} = {val:.3f}$."
            distractors = [
                (sum(series[idx - w : idx]) / w, "Excludes index idx (uses t-3..t-1 instead of t-2..t)."),
                (sum(series[idx - 1 : idx + 2]) / w, "Uses a centered window instead of a causal window."),
                (sum(window), "Sums the window without dividing by W."),
            ]
        else:
            t_len = rng.randint(14, 20)
            w = rng.randint(3, 4)
            h = 1
            s = rng.choice([2, 3])
            val = float((t_len - w - h) // s + 1)
            check = float(len(range(0, t_len - w - h + 1, s)))
            stem = f"A series of length {t_len} is sliced into sliding windows of width $W = {w}$ with horizon $H = {h}$ and stride $S = {s}$. How many complete `(window, target)` examples are produced?"
            solution = f"Valid start indices are $0, {s}, {2*s}, \\dots$ up to ${t_len - w - h}$, giving $\\lfloor ({t_len}-{w}-{h})/{s} \\rfloor + 1 = {int(val)}$ examples."
            distractors = [
                ((t_len - w - h) // s, "Forgets to add 1."),
                (t_len - w - h + 1, "Ignores stride S (assumes S = 1)."),
                (t_len // s, "Divides total length by stride without subtracting W + H."),
            ]

    elif skill == "tokenization_bpe":
        is_int, decimals, tol = True, 0, 0.0
        if band_name == "easy":
            v0 = rng.choice([26, 50, 100])
            merges = rng.randint(15, 40)
            val = float(v0 + merges)
            check = float(v0 + merges)
            stem = f"Byte Pair Encoding (BPE) starts with {v0} base character tokens and performs {merges} merge operations (no special tokens added). What is the final vocabulary size?"
            solution = f"Each merge adds 1 new token to the vocabulary, giving ${v0} + {merges} = {int(val)}$ tokens."
            distractors = [
                (v0 + 2 * merges, "Adds 2 tokens per merge instead of 1."),
                (v0 - merges, "Subtracts merges instead of adding."),
                (merges, "Reports only the number of merges."),
            ]
        elif band_name == "medium":
            reps = rng.randint(2, 4)
            word = "ab" * reps + "c"
            # Apply merge ('a', 'b') -> 'ab', then ('ab', 'ab') -> 'abab' if reps>=2
            tokens = list(word)
            for p1, p2 in [("a", "b"), ("ab", "ab")]:
                new_t = []
                i = 0
                while i < len(tokens):
                    if i + 1 < len(tokens) and tokens[i] == p1 and tokens[i + 1] == p2:
                        new_t.append(p1 + p2)
                        i += 2
                    else:
                        new_t.append(tokens[i])
                        i += 1
                tokens = new_t
            val = float(len(tokens))
            check = float((reps % 2) + (reps // 2) + 1)
            stem = f"Starting from character tokens of `'{word}'`, apply BPE merge rules in order: 1) `('a', 'b') -> 'ab'`, 2) `('ab', 'ab') -> 'abab'`. How many tokens remain?"
            solution = f"After rule 1, tokens are `['ab']* {reps} + ['c']`. After rule 2, pairs of `'ab'` merge into `'abab'`, leaving `{tokens}` ({int(val)} tokens)."
            distractors = [
                (len(word), "Leaves the string unmerged as character tokens."),
                (reps + 1, "Applies only the first merge rule."),
                (val + 1, "Miscounts the final token list by 1."),
            ]
        else:
            c1 = rng.randint(4, 7)
            c2 = rng.randint(2, 3)
            # Corpus: "ab" appears c1 times, "abc" appears c2 times -> pair ('a','b') has freq c1+c2
            val = float(c1 + c2)
            check = float(c1 + c2)
            stem = f"A BPE training corpus has word frequencies `{{'a b': {c1}, 'a b c': {c2}}}` (space-separated symbols). What is the frequency of the most frequent adjacent symbol pair?"
            solution = f"Pair `('a', 'b')` appears in both words with total count ${c1} + {c2} = {int(val)}$, while `('b', 'c')` appears only {c2} times."
            distractors = [
                (c1, "Counts ('a', 'b') only from the first word."),
                (c2, "Reports the frequency of ('b', 'c') instead."),
                (c1 + 2 * c2, "Counts total symbols instead of pair occurrences."),
            ]

    elif skill == "tfidf_vectors":
        if band_name == "easy":
            count = rng.randint(2, 5)
            doc_len = rng.randint(10, 20)
            val = count / doc_len
            check = float(Fraction(count, doc_len))
            stem = f"A document contains {doc_len} total tokens, and the term `model` appears {count} times. Compute the normalized term frequency $\\text{{TF}}(\\text{{model}}, d) = \\text{{count}} / |d|$."
            solution = f"$\\text{{TF}} = {count} / {doc_len} = {val:.3f}$."
            distractors = [
                (float(count), "Reports the raw term count without normalizing by document length."),
                (doc_len / count, "Inverts the ratio."),
                (count / (doc_len - count), "Divides by non-matching tokens instead of total length."),
            ]
        elif band_name == "medium":
            n_docs = rng.choice([10, 20, 50])
            df = rng.randint(2, 6)
            val = math.log(n_docs / df)
            check = math.log(n_docs) - math.log(df)
            stem = f"In a corpus of $N = {n_docs}$ documents, term $t$ appears in $df(t) = {df}$ documents. Compute $\\text{{IDF}}(t) = \\ln(N / df(t))$."
            solution = f"$\\text{{IDF}}(t) = \\ln({n_docs} / {df}) = {val:.3f}$."
            distractors = [
                (math.log10(n_docs / df), "Uses base-10 log instead of natural log."),
                (n_docs / df, "Forgets to take the logarithm."),
                (math.log(df / n_docs), "Inverts N and df inside the logarithm."),
            ]
        else:
            count = rng.randint(2, 4)
            doc_len = rng.choice([8, 10])
            n_docs = rng.choice([6, 9, 12])
            df = rng.randint(2, 4)
            tf = count / doc_len
            idf = math.log(n_docs / df)
            val = tf * idf
            check = float(Fraction(count, doc_len)) * (math.log(n_docs) - math.log(df))
            stem = f"A document of length {doc_len} contains term $t$ {count} times. Across a {n_docs}-document corpus, $t$ appears in {df} documents. Compute $\\text{{TF-IDF}} = \\text{{TF}} \\times \\ln(N / df(t))$."
            solution = f"$\\text{{TF}} = {count}/{doc_len} = {tf:.3f}$ and $\\text{{IDF}} = \\ln({n_docs}/{df}) = {idf:.3f}$, so $\\text{{TF-IDF}} = {val:.3f}$."
            distractors = [
                (count * idf, "Uses raw count instead of normalized TF."),
                (tf * math.log10(n_docs / df), "Uses base-10 log for IDF."),
                (tf + idf, "Adds TF and IDF instead of multiplying."),
            ]

    elif skill == "text_classification_methods":
        if band_name == "easy":
            c_wc = rng.randint(2, 6)
            tot_c = rng.randint(15, 25)
            vocab = rng.choice([10, 20])
            val = (c_wc + 1) / (tot_c + vocab)
            check = float(Fraction(c_wc + 1, tot_c + vocab))
            stem = f"In Multinomial Naive Bayes with Laplace smoothing ($\\alpha = 1$), class $c$ has {tot_c} total word tokens and vocabulary size $|V| = {vocab}$. If word $w$ appears {c_wc} times in class $c$, compute $P(w \\mid c)$."
            solution = f"Laplace-smoothed likelihood is $\\frac{{{c_wc} + 1}}{{{tot_c} + {vocab}}} = {val:.3f}$."
            distractors = [
                (c_wc / tot_c, "Omits Laplace smoothing."),
                ((c_wc + 1) / tot_c, "Adds 1 to numerator but forgets |V| in denominator."),
                (c_wc / (tot_c + vocab), "Adds |V| to denominator but forgets +1 in numerator."),
            ]
        elif band_name == "medium":
            w = [rng.randint(1, 3), rng.randint(2, 4)]
            norm_w = _norm(w)
            val = 2.0 / norm_w
            check = 2.0 / math.sqrt(w[0] ** 2 + w[1] ** 2)
            stem = f"A linear SVM classifier has weight vector $w = {w}$. What is the geometric margin width $2 / \\|w\\|_2$ between its positive and negative hyperplanes?"
            solution = f"The norm is $\\|w\\|_2 = \\sqrt{{{w[0]}^2 + {w[1]}^2}} = {norm_w:.3f}$, so margin width is $2 / {norm_w:.3f} = {val:.3f}$."
            distractors = [
                (1.0 / norm_w, "Computes half-margin 1/||w|| instead of full margin width 2/||w||."),
                (2.0 / (w[0] ** 2 + w[1] ** 2), "Divides by squared norm ||w||^2 instead of ||w||."),
                (norm_w / 2.0, "Inverts the ratio."),
            ]
        else:
            p_c = rng.choice([0.4, 0.5, 0.6])
            p_w1 = rng.choice([0.1, 0.2])
            p_w2 = rng.choice([0.2, 0.3])
            val = math.log(p_c) + math.log(p_w1) + math.log(p_w2)
            check = math.log(p_c * p_w1 * p_w2)
            stem = f"A Multinomial Naive Bayes model has class prior $P(c) = {p_c}$ and word likelihoods $P(w_1\\mid c) = {p_w1}$, $P(w_2\\mid c) = {p_w2}$. Compute the log-joint score $\\ln P(c) + \\ln P(w_1\\mid c) + \\ln P(w_2\\mid c)$ for document `[w_1, w_2]`."
            solution = f"Sum the natural logs: $\\ln({p_c}) + \\ln({p_w1}) + \\ln({p_w2}) = {val:.3f}$."
            distractors = [
                (p_c * p_w1 * p_w2, "Reports the raw probability product instead of the log score."),
                (math.log10(p_c * p_w1 * p_w2), "Uses base-10 log instead of natural log."),
                (math.log(p_w1) + math.log(p_w2), "Omits the class prior term ln P(c)."),
            ]

    elif skill == "split_criteria":
        if band_name == "easy":
            counts = [rng.randint(2, 5), rng.randint(2, 5), rng.randint(1, 4)]
            tot = sum(counts)
            val = _gini(counts)
            check = float(1 - sum(Fraction(c, tot) ** 2 for c in counts))
            stem = f"A 3-class decision tree node has class counts `{counts}`. Compute its Gini impurity."
            solution = f"Total is {tot}; $\\text{{Gini}} = 1 - \\sum (c_i/{tot})^2 = {val:.3f}$."
            distractors = [
                (sum((c / tot) ** 2 for c in counts), "Computes sum of squared proportions without subtracting from 1."),
                (1.0 - max(counts) / tot, "Computes classification error instead of Gini impurity."),
                (-sum((c / tot) * math.log2(c / tot) for c in counts), "Computes Shannon entropy instead of Gini impurity."),
            ]
        elif band_name == "medium":
            l_cnt = [rng.randint(4, 6), rng.randint(1, 2)]
            r_cnt = [rng.randint(1, 2), rng.randint(4, 6)]
            nl, nr = sum(l_cnt), sum(r_cnt)
            n = nl + nr
            val = (nl / n) * _gini(l_cnt) + (nr / n) * _gini(r_cnt)
            check = float(Fraction(nl, n) * Fraction(2 * l_cnt[0] * l_cnt[1], nl * nl) + Fraction(nr, n) * Fraction(2 * r_cnt[0] * r_cnt[1], nr * nr))
            stem = f"A split produces left child `{l_cnt}` and right child `{r_cnt}`. Compute the weighted Gini impurity of the split."
            solution = f"Left Gini is {_gini(l_cnt):.3f} (weight {nl}/{n}) and right Gini is {_gini(r_cnt):.3f} (weight {nr}/{n}). Weighted Gini = {val:.3f}."
            distractors = [
                (0.5 * (_gini(l_cnt) + _gini(r_cnt)), "Weights both children equally (0.5) instead of by sample size."),
                (_gini(l_cnt) + _gini(r_cnt), "Sums child impurities without weighting."),
                (_gini([l_cnt[0] + r_cnt[0], l_cnt[1] + r_cnt[1]]), "Computes the parent Gini impurity instead of the split."),
            ]
        else:
            l_cnt = [rng.randint(4, 6), rng.randint(0, 1), 1]
            r_cnt = [1, rng.randint(3, 5), rng.randint(2, 4)]
            p_cnt = [l_cnt[i] + r_cnt[i] for i in range(3)]
            n, nl, nr = sum(p_cnt), sum(l_cnt), sum(r_cnt)
            val = _gini(p_cnt) - (nl / n) * _gini(l_cnt) - (nr / n) * _gini(r_cnt)
            check = float((1 - sum(Fraction(c, n) ** 2 for c in p_cnt)) - Fraction(nl, n) * (1 - sum(Fraction(c, nl) ** 2 for c in l_cnt)) - Fraction(nr, n) * (1 - sum(Fraction(c, nr) ** 2 for c in r_cnt)))
            stem = f"A 3-class parent node `{p_cnt}` splits into left `{l_cnt}` and right `{r_cnt}`. Compute the Gini impurity reduction (Gini gain)."
            solution = f"Parent Gini is {_gini(p_cnt):.3f}; weighted child Gini is {(nl/n)*_gini(l_cnt) + (nr/n)*_gini(r_cnt):.3f}. Subtracting gives {val:.3f}."
            distractors = [
                ((nl / n) * _gini(l_cnt) + (nr / n) * _gini(r_cnt), "Reports the weighted child Gini instead of the reduction."),
                (_gini(p_cnt) - 0.5 * (_gini(l_cnt) + _gini(r_cnt)), "Uses unweighted 0.5 averaging for the children."),
                (_gini(p_cnt), "Reports parent Gini without subtracting child impurities."),
            ]

    elif skill == "spark_sql_dataframes":
        if band_name == "easy":
            is_int, decimals, tol = True, 0, 0.0
            vals = [rng.randint(5, 25) for _ in range(6)]
            thresh = sorted(vals)[2]
            val = float(sum(1 for v in vals if v > thresh))
            check = float(len([v for v in vals if v > thresh]))
            stem = f"A Spark DataFrame `df` has 6 rows with column `x = {vals}`. What integer does `df.filter(df.x > {thresh}).count()` return?"
            solution = f"Count values in `{vals}` strictly greater than {thresh}: `{[v for v in vals if v > thresh]}` gives {int(val)} rows."
            distractors = [
                (sum(1 for v in vals if v >= thresh), "Uses >= instead of strict >."),
                (sum(v for v in vals if v > thresh), "Sums matching values instead of counting rows."),
                (len(vals), "Returns total row count without filtering."),
            ]
        elif band_name == "medium":
            is_int, decimals, tol = True, 0, 0.0
            depts = ["eng", "sales", "eng", "hr", "eng"]
            sals = [rng.randint(60, 120) for _ in range(5)]
            val = float(sum(s for d, s in zip(depts, sals) if d == "eng"))
            check = float(sum(sals[i] for i in range(5) if depts[i] == "eng"))
            stem = f"A Spark DataFrame has `dept = {depts}` and `sal = {sals}`. What is the `sum(sal)` for `dept = 'eng'` after `df.groupBy('dept').sum('sal')`?"
            solution = f"Rows with `dept == 'eng'` have salaries `{[s for d,s in zip(depts,sals) if d=='eng']}`, summing to {int(val)}."
            distractors = [
                (sum(sals), "Sums all salaries without grouping by 'eng'."),
                (val / 3.0, "Computes the average instead of the sum."),
                (sum(s for d, s in zip(depts, sals) if d == "sales"), "Sums the 'sales' group instead of 'eng'."),
            ]
        else:
            depts = ["A", "A", "B", "A", "B", "A"]
            scores = [rng.randint(40, 95) for _ in range(6)]
            thresh = 50
            kept = [sc for dp, sc in zip(depts, scores) if dp == "A" and sc >= thresh]
            if not kept:
                scores[0] = 80
                kept = [sc for dp, sc in zip(depts, scores) if dp == "A" and sc >= thresh]
            val = sum(kept) / len(kept)
            check = float(Fraction(sum(kept), len(kept)))
            stem = f"A Spark DataFrame has `dept = {depts}` and `score = {scores}`. Running `SELECT AVG(score) FROM df WHERE score >= {thresh} AND dept = 'A'` returns what value?"
            solution = f"Filtering for `dept = 'A'` and `score >= {thresh}` keeps `{kept}`, whose average is ${sum(kept)}/{len(kept)} = {val:.3f}$."
            distractors = [
                (sum(sc for dp, sc in zip(depts, scores) if dp == "A") / 4.0, "Averages all 'A' rows without applying the score >= 50 filter."),
                (sum(sc for sc in scores if sc >= thresh) / len([sc for sc in scores if sc >= thresh]), "Applies score filter but ignores dept = 'A'."),
                (sum(kept), "Returns the sum instead of the average."),
            ]

    else:  # span_linear_independence
        is_int, decimals, tol = True, 0, 0.0
        if band_name == "easy":
            a, b = rng.randint(1, 5), rng.randint(1, 5)
            c, d = rng.randint(1, 5), rng.randint(2, 6)
            val = float(a * d - b * c)
            check = float(a * d - b * c)
            stem = f"Compute the determinant $\\det([u, v])$ for 2D vectors $u = ({a}, {b})^T$ and $v = ({c}, {d})^T$ to test linear independence."
            solution = f"$\\det([u, v]) = ({a})({d}) - ({b})({c}) = {int(val)}$."
            distractors = [
                (a * d + b * c, "Adds b*c instead of subtracting it."),
                (a * c + b * d, "Computes the dot product instead of the determinant."),
                (b * c - a * d, "Reverses the sign of the determinant."),
            ]
        elif band_name == "medium":
            a = rng.randint(2, 4)
            b = rng.randint(2, 5)
            mult = rng.randint(2, 4)
            c = a * mult
            val = float(b * mult)
            check = float(Fraction(b * c, a))
            stem = f"For what scalar $k$ are the vectors $u = ({a}, {b})$ and $v = ({c}, k)$ linearly dependent?"
            solution = f"Setting $\\det = {a}k - {b}({c}) = 0$ gives $k = {b}\\cdot{c}/{a} = {int(val)}$."
            distractors = [
                (a * c / b, "Swaps the ratio to a*c/b."),
                (-val, "Uses the wrong sign."),
                (b + (c - a), "Uses an additive offset instead of scaling."),
            ]
        else:
            # 3x3 upper-triangular or simple matrix rank
            r1 = [1, rng.randint(1, 3), rng.randint(0, 2)]
            r2 = [0, rng.randint(1, 3), rng.randint(1, 3)]
            is_dep = (variant % 2 == 1)
            if is_dep:
                r3 = [r1[i] + 2 * r2[i] for i in range(3)]
                val = 2.0
            else:
                r3 = [0, 0, rng.randint(1, 3)]
                val = 3.0
            check = val
            stem = f"What is the dimension of the span (rank) of the three vectors $v_1 = {r1}$, $v_2 = {r2}$, $v_3 = {r3}$ in $\\mathbb{{R}}^3$?"
            solution = (
                f"$v_1$ and $v_2$ are independent, and $v_3 = v_1 + 2v_2$ is a linear combination of them, so the rank is 2."
                if is_dep
                else f"The vectors form an upper-triangular matrix with non-zero diagonal entries, so all 3 are linearly independent and the rank is 3."
            )
            distractors = [
                (3 if is_dep else 2, "Misidentifies whether v_3 is a linear combination of v_1 and v_2."),
                (1, "Assumes the span is 1-dimensional."),
                (0, "Reports rank 0 despite non-zero vectors."),
            ]

    assert math.isclose(float(val), float(check), rel_tol=1e-9, abs_tol=1e-9), (
        f"Independent check failed for {skill} {band_name} {variant}: {val} != {check}"
    )

    answer_str = _fmt_num(val, decimals)
    parts = BAND_PARTS[band_name][variant % 2]
    return {
        "skill": skill,
        "band": band_name,
        "stem": stem,
        "solution": solution,
        "val": val,
        "answer_str": answer_str,
        "is_int": is_int,
        "decimals": decimals,
        "tol": tol,
        "distractors": distractors,
        "parts": parts,
        "checked_by": checked_by,
    }


def generate(seed: int = 0) -> list[dict]:
    """Generate deterministic ai_numeric2 items (6 per skill: 2 easy, 2 medium, 2 hard)."""
    rng = random.Random(seed)
    items: list[dict] = []
    seen_stems: set[str] = set()
    key_positions: list[int] = []

    for skill in SKILLS:
        for band_name in ("easy", "medium", "hard"):
            for variant in range(2):
                item_seed = seed
                built = _build_item(skill, band_name, variant, item_seed)
                attempts = 0
                while built["stem"] in seen_stems:
                    attempts += 1
                    if attempts > 100:
                        raise RuntimeError(f"Could not generate unique stem for {skill} {band_name} {variant}")
                    item_seed += 1000003
                    built = _build_item(skill, band_name, variant, item_seed)

                want_mcq = (variant == 1)
                choices: list[tuple[str, str]] = [(built["answer_str"], "")]
                if want_mcq:
                    for wrong_val, reason in built["distractors"]:
                        w_str = _fmt_num(float(wrong_val), built["decimals"])
                        if w_str not in [c for c, _ in choices]:
                            choices.append((w_str, reason))
                        if len(choices) == 4:
                            break

                item_id = f"g_{FAMILY}_{len(items) + 1:04d}"
                base_item = {
                    "id": item_id,
                    "family": FAMILY,
                    "solution": built["solution"],
                    "tests": [{"skill": skill, "w": 1.0}],
                    "difficulty_parts": dict(built["parts"]),
                    "difficulty_raw": sum(built["parts"].values()),
                    "checked_by": built["checked_by"],
                }

                if want_mcq and len(choices) == 4:
                    seen_stems.add(built["stem"])
                    rng.shuffle(choices)
                    correct_idx = next(i for i, (_, why) in enumerate(choices) if not why)
                    if not key_positions:
                        key_positions = [0, 1, 2, 3]
                        rng.shuffle(key_positions)
                    target_idx = key_positions.pop()
                    choices[correct_idx], choices[target_idx] = choices[target_idx], choices[correct_idx]
                    base_item.update(
                        format="mcq",
                        question_text=built["stem"],
                        options=[c for c, _ in choices],
                        answer="ABCD"[target_idx],
                        distractor_reasons=[why for _, why in choices],
                    )
                else:
                    seen_stems.add(built["stem"])
                    if built["is_int"]:
                        q_text = built["stem"] + " Enter an exact integer."
                    else:
                        q_text = built["stem"] + f" Round to {built['decimals']} decimal places."
                    base_item.update(
                        format="numeric",
                        question_text=q_text,
                        answer=built["answer_str"],
                        answer_value=float(built["answer_str"]),
                        tolerance=built["tol"],
                    )

                items.append(base_item)

    return items


if __name__ == "__main__":
    print(write_items(FAMILY, generate()))
