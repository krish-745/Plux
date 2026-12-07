"""Code-keyed AI Engineer & ML numeric/MCQ question family (bank/SPEC.md)."""
from fractions import Fraction
import math
import random

from bank.common import write_items

FAMILY = "ai_numeric"

SKILLS = (
    "x_self_attention",
    "x_precision_recall",
    "stochastic_gradient_descent",
    "prior_likelihood_posterior",
    "model_selection_criteria",
    "loss_functions",
    "dav_simple_regression",
    "dav_multiple_regression",
    "dav_logistic_regression",
    "dav_evaluation",
    "dav_decision_trees",
    "da_numpy_pandas",
    "activation_functions",
    "x_tensorflow_keras",
    "x_recommender_systems_ranking",
    "x_python_for_ml_pandas",
    "least_squares_normal_equation",
    "llm_finetuning",
    "python_basics",
    "recursion_base_and_recursive_case",
)

# Difficulty parts (concepts, length, insight, calculation) by band (easy=4..7, medium=8..11, hard=12..16).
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


def _sigmoid(z: float) -> float:
    return 1.0 / (1.0 + math.exp(-z))


def _softmax(logits: list[float]) -> list[float]:
    m = max(logits)
    exps = [math.exp(z - m) for z in logits]
    s = sum(exps)
    return [e / s for e in exps]


def _entropy_bits(counts: list[int]) -> float:
    tot = sum(counts)
    if tot == 0:
        return 0.0
    return -sum((c / tot) * math.log2(c / tot) for c in counts if c > 0)


def _gini(counts: list[int]) -> float:
    tot = sum(counts)
    if tot == 0:
        return 0.0
    return 1.0 - sum((c / tot) ** 2 for c in counts)


def _build_item(skill: str, band_name: str, variant: int, seed: int) -> dict:
    """Build one problem dict with independent verification and distractors."""
    rng = random.Random(f"{seed}:{skill}:{band_name}:{variant}")
    decimals = 3
    is_int = False
    tol = 0.0005
    checked_by = "python+independent_formula"

    if skill == "x_self_attention":
        if band_name == "easy":
            dk = rng.choice([4, 8, 16])
            heads = rng.choice([4, 8, 12])
            d_model = dk * heads
            val = float(d_model // heads)
            check = float(Fraction(d_model, heads))
            is_int, decimals, tol = True, 0, 0.0
            stem = f"A multi-head self-attention layer has model dimension $d_{{\\text{{model}}}} = {d_model}$ and $h = {heads}$ attention heads. What is the per-head key dimension $d_k$?"
            solution = f"Each head receives an equal slice of the model dimension: $d_k = d_{{\\text{{model}}}} / h = {d_model} / {heads} = {int(val)}$."
            distractors = [
                (d_model * heads, "Multiplies model dimension by the number of heads instead of dividing."),
                (d_model - heads, "Subtracts the number of heads instead of dividing."),
                (heads, "Reports the number of heads instead of the per-head dimension."),
            ]
        elif band_name == "medium":
            dk = rng.choice([4, 9, 16])
            q = [rng.randint(-2, 4) for _ in range(3)]
            k = [rng.randint(-2, 4) for _ in range(3)]
            dot = sum(a * b for a, b in zip(q, k))
            val = dot / math.sqrt(dk)
            check = sum(q[i] * k[i] for i in range(len(q))) * (dk ** -0.5)
            stem = f"For query $q = {q}$, key $k = {k}$, and key dimension $d_k = {dk}$, compute the scaled dot-product attention score $(q \\cdot k) / \\sqrt{{d_k}}$."
            solution = f"The dot product is $q \\cdot k = {dot}$. Dividing by $\\sqrt{{{dk}}} = {int(math.sqrt(dk))}$ gives {val:.3f}."
            distractors = [
                (float(dot), "Forgets to divide by sqrt(d_k)."),
                (dot / dk, "Divides by d_k instead of sqrt(d_k)."),
                (dot * math.sqrt(dk), "Multiplies by sqrt(d_k) instead of dividing."),
            ]
        else:
            s1 = rng.randint(1, 4)
            s2 = s1 + rng.randint(1, 3)
            v1 = rng.randint(2, 6)
            v2 = rng.randint(7, 12)
            w = _softmax([float(s1), float(s2)])
            val = w[0] * v1 + w[1] * v2
            # Independent formula via 1 / (1 + exp(s2 - s1))
            w1_alt = 1.0 / (1.0 + math.exp(s2 - s1))
            check = w1_alt * v1 + (1.0 - w1_alt) * v2
            stem = f"Two keys have pre-softmax attention scores $[{s1}, {s2}]$ and scalar values $[{v1}, {v2}]$. Compute the attention-weighted output."
            solution = f"Softmax weights are $w_1 = {w[0]:.3f}$ and $w_2 = {w[1]:.3f}$. The weighted output is $w_1({v1}) + w_2({v2}) = {val:.3f}$."
            distractors = [
                ((v1 + v2) / 2.0, "Uses uniform average weights instead of softmax weights."),
                ((s1 * v1 + s2 * v2) / (s1 + s2), "Normalizes scores linearly instead of applying softmax."),
                (w[1] * v1 + w[0] * v2, "Swaps the attention weights between the two values."),
            ]

    elif skill == "x_precision_recall":
        tp = rng.randint(12, 30)
        fp = rng.randint(3, 12)
        fn = rng.randint(4, 14)
        if band_name == "easy":
            use_prec = (variant % 2 == 0)
            if use_prec:
                val = tp / (tp + fp)
                check = float(Fraction(tp, tp + fp))
                stem = f"A binary classifier has $TP = {tp}$, $FP = {fp}$, and $FN = {fn}$. Compute the precision."
                solution = f"Precision is $TP / (TP + FP) = {tp} / ({tp} + {fp}) = {val:.3f}$."
                distractors = [
                    (tp / (tp + fn), "Computes recall instead of precision."),
                    (fp / (tp + fp), "Computes the false discovery rate FP / (TP + FP)."),
                    (tp / (tp + fp + fn), "Divides TP by TP + FP + FN instead of TP + FP."),
                ]
            else:
                val = tp / (tp + fn)
                check = float(Fraction(tp, tp + fn))
                stem = f"A binary classifier has $TP = {tp}$, $FP = {fp}$, and $FN = {fn}$. Compute the recall."
                solution = f"Recall is $TP / (TP + FN) = {tp} / ({tp} + {fn}) = {val:.3f}$."
                distractors = [
                    (tp / (tp + fp), "Computes precision instead of recall."),
                    (fn / (tp + fn), "Computes the miss rate FN / (TP + FN)."),
                    (tp / (tp + fp + fn), "Divides TP by TP + FP + FN instead of TP + FN."),
                ]
        elif band_name == "medium":
            p = tp / (tp + fp)
            r = tp / (tp + fn)
            val = 2 * p * r / (p + r)
            check = float(Fraction(2 * tp, 2 * tp + fp + fn))
            stem = f"A classifier achieves $TP = {tp}$, $FP = {fp}$, and $FN = {fn}$. Compute its $F_1$ score."
            solution = f"With $P = {p:.3f}$ and $R = {r:.3f}$, $F_1 = 2PR/(P+R) = 2({tp})/(2({tp})+{fp}+{fn}) = {val:.3f}$."
            distractors = [
                ((p + r) / 2.0, "Uses the arithmetic mean of precision and recall instead of the harmonic mean."),
                (p * r, "Multiplies precision and recall without the harmonic mean denominator."),
                (tp / (tp + fp + fn), "Computes intersection-over-union TP/(TP+FP+FN) instead of F1."),
            ]
        else:
            beta = 2.0
            p = Fraction(tp, tp + fp)
            r = Fraction(tp, tp + fn)
            val = float((1 + beta ** 2) * p * r / ((beta ** 2) * p + r))
            check = float(Fraction(5 * tp, 5 * tp + fp + 4 * fn))
            stem = f"A medical screening model has $TP = {tp}$, $FP = {fp}$, and $FN = {fn}$. Compute the $F_2$ score ($\\beta = 2$)."
            solution = f"Using $F_\\beta = (1+\\beta^2)PR / (\\beta^2 P + R)$ with $\\beta=2$ gives $5TP / (5TP + FP + 4FN) = {val:.3f}$."
            distractors = [
                (float(2 * p * r / (p + r)), "Computes F1 (beta=1) instead of F2 (beta=2)."),
                (float((1 + 0.25) * p * r / (0.25 * p + r)), "Uses beta=0.5 instead of beta=2."),
                (float((1 + 4) * p * r / (p + 4 * r)), "Swaps the beta^2 weight from precision to recall in the denominator."),
            ]

    elif skill == "stochastic_gradient_descent":
        if band_name == "easy":
            w0 = rng.randint(2, 8)
            eta = rng.choice([0.1, 0.2, 0.25])
            grad = rng.choice([-4, -2, 3, 5])
            val = w0 - eta * grad
            check = float(Fraction(w0) - Fraction(str(eta)) * grad)
            stem = f"A parameter is $w_0 = {w0}$, the gradient is $\\nabla L(w_0) = {grad}$, and the learning rate is $\\eta = {eta}$. Compute the updated weight $w_1$ after one SGD step."
            solution = f"Applying $w_1 = w_0 - \\eta \\nabla L(w_0)$ gives ${w0} - ({eta})({grad}) = {val:.3f}$."
            distractors = [
                (w0 + eta * grad, "Adds the gradient step instead of subtracting it."),
                (w0 - grad, "Forgets to multiply the gradient by the learning rate."),
                (w0 - eta / grad, "Divides learning rate by gradient instead of multiplying."),
            ]
        elif band_name == "medium":
            w0 = rng.randint(1, 3)
            eta = rng.choice([0.1, 0.2])
            xs = [rng.randint(1, 4) for _ in range(3)]
            ys = [2 * x + rng.randint(0, 2) for x in xs]
            grad = sum((w0 * x - y) * x for x, y in zip(xs, ys)) / len(xs)
            val = w0 - eta * grad
            check = w0 - eta * (sum(w0 * x * x - x * y for x, y in zip(xs, ys)) / len(xs))
            pairs = ", ".join(f"({x}, {y})" for x, y in zip(xs, ys))
            stem = f"For mini-batch $[(x, y)]: [{pairs}]$ and loss $L(w) = \\frac{{1}}{{2m}}\\sum (wx_i - y_i)^2$, start at $w_0 = {w0}$ with learning rate $\\eta = {eta}$. Compute $w_1$ after one mini-batch gradient step."
            solution = f"The mean gradient is $\\frac{{1}}{{3}}\\sum (w_0 x_i - y_i)x_i = {grad:.3f}$. Thus $w_1 = {w0} - {eta}({grad:.3f}) = {val:.3f}$."
            distractors = [
                (w0 - eta * grad * len(xs), "Uses the sum of gradients instead of the mini-batch mean."),
                (w0 + eta * grad, "Adds the gradient instead of subtracting."),
                (w0 - eta * sum(w0 * x - y for x, y in zip(xs, ys)) / len(xs), "Omits the chain-rule factor x_i in the gradient."),
            ]
        else:
            w0 = rng.randint(3, 7)
            mu = 0.5
            eta = 0.1
            g1 = rng.choice([2, 4, -2])
            g2 = rng.choice([1, 3, -3])
            v1 = mu * 0.0 + g1
            w1 = w0 - eta * v1
            v2 = mu * v1 + g2
            val = w1 - eta * v2
            check = w0 - eta * (g1 + mu * g1 + g2)
            stem = f"Using SGD with momentum ($\\mu = {mu}$, $\\eta = {eta}$, $v_0 = 0$, $w_0 = {w0}$) and update $v_t = \\mu v_{{t-1}} + g_t$, $w_t = w_{{t-1}} - \\eta v_t$, compute $w_2$ given gradients $g_1 = {g1}$ and $g_2 = {g2}$."
            solution = f"Step 1: $v_1 = {v1:.3f}, w_1 = {w1:.3f}$. Step 2: $v_2 = {mu}({v1:.3f}) + ({g2}) = {v2:.3f}$, so $w_2 = {w1:.3f} - {eta}({v2:.3f}) = {val:.3f}$."
            distractors = [
                (w0 - eta * (g1 + g2), "Ignores momentum (sets mu = 0)."),
                (w0 - eta * (mu * g1 + g2), "Drops the first step weight update when computing w_2."),
                (w0 + eta * (g1 + mu * g1 + g2), "Adds momentum updates instead of subtracting."),
            ]

    elif skill == "prior_likelihood_posterior":
        if band_name == "easy":
            prior = rng.choice([0.1, 0.2, 0.25, 0.3])
            lik_pos = rng.choice([0.7, 0.8, 0.9])
            lik_neg = rng.choice([0.1, 0.2, 0.3])
            val = prior * lik_pos + (1.0 - prior) * lik_neg
            check = float(Fraction(str(prior)) * Fraction(str(lik_pos)) + (1 - Fraction(str(prior))) * Fraction(str(lik_neg)))
            stem = f"A hypothesis $H$ has prior $P(H) = {prior}$. An event $E$ has likelihoods $P(E \\mid H) = {lik_pos}$ and $P(E \\mid \\neg H) = {lik_neg}$. Compute the marginal likelihood $P(E)$."
            solution = f"By the law of total probability, $P(E) = P(E\\mid H)P(H) + P(E\\mid \\neg H)P(\\neg H) = ({lik_pos})({prior}) + ({lik_neg})({1-prior:.2f}) = {val:.3f}$."
            distractors = [
                (prior * lik_pos, "Computes only the joint probability P(E, H) without the ~H term."),
                ((lik_pos + lik_neg) / 2.0, "Averages the two likelihoods without weighting by the prior."),
                (prior * lik_neg + (1.0 - prior) * lik_pos, "Swaps the priors P(H) and P(~H)."),
            ]
        elif band_name == "medium":
            prior = rng.choice([0.1, 0.2, 0.25])
            sens = rng.choice([0.8, 0.9])
            fpr = rng.choice([0.1, 0.2])
            num = prior * sens
            den = num + (1.0 - prior) * fpr
            val = num / den
            p_f = Fraction(str(prior))
            s_f = Fraction(str(sens))
            f_f = Fraction(str(fpr))
            check = float((p_f * s_f) / (p_f * s_f + (1 - p_f) * f_f))
            stem = f"Given prior $P(H) = {prior}$, likelihood $P(E \\mid H) = {sens}$, and false-positive rate $P(E \\mid \\neg H) = {fpr}$, compute the posterior probability $P(H \\mid E)$."
            solution = f"Using Bayes' theorem, $P(H\\mid E) = \\frac{{{sens}\\times{prior}}}{{{sens}\\times{prior} + {fpr}\\times{1-prior:.2f}}} = {val:.3f}$."
            distractors = [
                (num, "Reports the numerator P(E|H)P(H) without normalizing by P(E)."),
                (sens, "Confuses the posterior P(H|E) with the likelihood P(E|H)."),
                ((1.0 - prior) * fpr / den, "Computes the complementary posterior P(~H|E)."),
            ]
        else:
            alpha = rng.randint(2, 4)
            beta = rng.randint(2, 5)
            n = rng.randint(8, 15)
            k = rng.randint(3, n - 2)
            val = (alpha + k) / (alpha + beta + n)
            check = float(Fraction(alpha + k, alpha + beta + n))
            stem = f"A coin bias has conjugate prior $\\text{{Beta}}(\\alpha={alpha}, \\beta={beta})$. After observing {k} heads in {n} independent flips, compute the posterior mean of the bias."
            solution = f"The posterior is $\\text{{Beta}}({alpha}+{k}, {beta}+{n-k}) = \\text{{Beta}}({alpha+k}, {beta+n-k})$, whose mean is $\\frac{{{alpha+k}}}{{{alpha+beta+n}}} = {val:.3f}$."
            distractors = [
                (k / n, "Uses the MLE k/n and ignores the Beta prior."),
                (alpha / (alpha + beta), "Reports the prior mean without updating with the data."),
                ((alpha + k) / (alpha + beta + k), "Adds k instead of n to the denominator."),
            ]

    elif skill == "model_selection_criteria":
        if band_name == "easy":
            k_folds = rng.choice([5, 10])
            scores = [round(0.72 + 0.02 * rng.randint(0, 6), 2) for _ in range(4)]
            if variant % 2 == 0:
                val = sum(scores) / len(scores)
                check = float(sum(Fraction(str(s)) for s in scores) / len(scores))
                stem = f"A 4-fold cross-validation run produces validation accuracies {scores}. Compute the mean cross-validation accuracy."
                solution = f"Average the four fold accuracies: $\\frac{{{' + '.join(map(str, scores))}}}{{4}} = {val:.3f}$."
                distractors = [
                    (max(scores), "Reports the maximum fold accuracy instead of the mean."),
                    (min(scores), "Reports the minimum fold accuracy instead of the mean."),
                    (sum(scores), "Sums the fold accuracies without dividing by 4."),
                ]
            else:
                configs = rng.randint(4, 9)
                val = float(k_folds * configs)
                check = float(k_folds * configs)
                is_int, decimals, tol = True, 0, 0.0
                stem = f"A grid search evaluates {configs} hyperparameter configurations using {k_folds}-fold cross-validation (without final refit). How many model fits are performed in total?"
                solution = f"Each of the {configs} configurations is trained once per fold: ${configs} \\times {k_folds} = {int(val)}$ fits."
                distractors = [
                    (configs + k_folds, "Adds configurations and folds instead of multiplying."),
                    (configs, "Counts only the configurations and ignores the CV folds."),
                    (k_folds, "Counts only the folds and ignores the configurations."),
                ]
        elif band_name == "medium":
            k = rng.randint(3, 8)
            log_lik = -rng.randint(25, 60)
            val = 2 * k - 2 * log_lik
            check = float(2 * (k - log_lik))
            is_int, decimals, tol = True, 0, 0.0
            stem = f"A fitted model has $k = {k}$ free parameters and maximized log-likelihood $\\ell = {log_lik}$. Compute its Akaike Information Criterion ($\\text{{AIC}} = 2k - 2\\ell$)."
            solution = f"Substitute into $\\text{{AIC}} = 2k - 2\\ell = 2({k}) - 2({log_lik}) = {int(val)}$."
            distractors = [
                (2 * k + 2 * log_lik, "Adds 2*log_lik instead of subtracting 2*log_lik."),
                (k - 2 * log_lik, "Omits the factor of 2 on the parameter count k."),
                (2 * k - log_lik, "Omits the factor of 2 on the log-likelihood."),
            ]
        else:
            k = rng.randint(3, 6)
            n = rng.choice([20, 50, 100])
            log_lik = -rng.randint(30, 80)
            val = k * math.log(n) - 2.0 * log_lik
            check = k * math.log(float(n)) + 2.0 * abs(log_lik)
            stem = f"A model with $k = {k}$ parameters is fit on $n = {n}$ samples and achieves maximized log-likelihood $\\ell = {log_lik}$. Compute its Bayesian Information Criterion ($\\text{{BIC}} = k\\ln(n) - 2\\ell$)."
            solution = f"Compute $k\\ln(n) = {k}\\ln({n}) = {k*math.log(n):.3f}$ and subtract $2({log_lik})$, yielding $\\text{{BIC}} = {val:.3f}$."
            distractors = [
                (2 * k - 2 * log_lik, "Computes AIC (2k) instead of BIC (k*ln(n))."),
                (k * math.log10(n) - 2 * log_lik, "Uses base-10 logarithm instead of natural logarithm."),
                (k * math.log(n) + 2 * log_lik, "Adds 2*log_lik instead of subtracting it."),
            ]

    elif skill == "loss_functions":
        if band_name == "easy":
            y = [rng.randint(1, 6) for _ in range(4)]
            yhat = [v + rng.choice([-2, -1, 1, 2]) for v in y]
            errs = [(a - b) ** 2 for a, b in zip(y, yhat)]
            val = sum(errs) / len(y)
            check = float(Fraction(sum(errs), len(y)))
            stem = f"Given true targets $y = {y}$ and predictions $\\hat{{y}} = {yhat}$, compute the Mean Squared Error (MSE)."
            solution = f"Squared errors are {errs}; their mean is ${sum(errs)} / {len(y)} = {val:.3f}$."
            distractors = [
                (sum(errs), "Reports the sum of squared errors (SSE) without dividing by n."),
                (sum(abs(a - b) for a, b in zip(y, yhat)) / len(y), "Computes Mean Absolute Error (MAE) instead of MSE."),
                (math.sqrt(val), "Computes Root Mean Squared Error (RMSE) instead of MSE."),
            ]
        elif band_name == "medium":
            p1 = rng.choice([0.7, 0.8, 0.9])
            p2 = rng.choice([0.2, 0.3, 0.4])
            val = -(math.log(p1) + math.log(1.0 - p2)) / 2.0
            check = (-math.log(p1) - math.log(1.0 - p2)) * 0.5
            stem = f"For two binary examples with true labels $y = [1, 0]$ and predicted probabilities $\\hat{{p}} = [{p1}, {p2}]$, compute the average binary cross-entropy loss (natural log)."
            solution = f"Loss is $-\\frac{{1}}{{2}}[\\ln({p1}) + \\ln(1 - {p2})] = {val:.3f}$."
            distractors = [
                (-(math.log(p1) + math.log(p2)) / 2.0, "Uses ln(p2) instead of ln(1 - p2) for the y=0 sample."),
                (-(math.log(p1) + math.log(1.0 - p2)), "Reports the total loss without dividing by 2."),
                (-(math.log10(p1) + math.log10(1.0 - p2)) / 2.0, "Uses base-10 log instead of natural log."),
            ]
        else:
            logits = [rng.randint(-1, 3) for _ in range(3)]
            target_idx = rng.randint(0, 2)
            probs = _softmax([float(z) for z in logits])
            val = -math.log(probs[target_idx])
            # Log-sum-exp independent closed form
            check = math.log(sum(math.exp(z) for z in logits)) - logits[target_idx]
            stem = f"A 3-class classifier outputs raw logits $z = {logits}$ for an example whose true class index (0-based) is {target_idx}. Compute the categorical cross-entropy loss (natural log)."
            solution = f"Compute softmax probability $p_{target_idx} = {probs[target_idx]:.4f}$; the cross-entropy loss is $-\\ln(p_{target_idx}) = {val:.3f}$."
            distractors = [
                (probs[target_idx], "Reports the softmax probability instead of -ln(p)."),
                (-math.log(1.0 - probs[target_idx]), "Computes -ln(1 - p) instead of -ln(p)."),
                (sum((1.0 if i == target_idx else 0.0 - probs[i]) ** 2 for i in range(3)) / 3.0, "Computes MSE on softmax outputs instead of cross-entropy."),
            ]

    elif skill == "dav_simple_regression":
        if band_name == "easy":
            b0 = rng.randint(1, 5)
            b1 = rng.randint(2, 4)
            x0 = rng.randint(2, 6)
            y0 = b0 + b1 * x0 + rng.choice([-3, -2, 2, 3])
            yhat = b0 + b1 * x0
            val = float(y0 - yhat)
            check = float(y0 - (b0 + b1 * x0))
            is_int, decimals, tol = True, 0, 0.0
            stem = f"A simple linear regression line is $\\hat{{y}} = {b0} + {b1}x$. For an observation $(x, y) = ({x0}, {y0})$, compute the residual $y - \\hat{{y}}$."
            solution = f"The predicted value is $\\hat{{y}} = {b0} + {b1}({x0}) = {yhat}$. The residual is $y - \\hat{{y}} = {y0} - {yhat} = {int(val)}$."
            distractors = [
                (yhat - y0, "Reverses the sign by computing predicted minus observed."),
                (yhat, "Reports the predicted value instead of the residual."),
                (abs(y0 - yhat), "Reports the absolute residual and drops the sign.") if y0 < yhat else (y0, "Reports the observed y without subtracting the prediction."),
            ]
        elif band_name == "medium":
            xbar = rng.randint(3, 7)
            ybar = rng.randint(10, 20)
            sxx = rng.choice([8, 10, 12, 16])
            sxy = rng.randint(14, 30)
            b1 = sxy / sxx
            val = ybar - b1 * xbar
            check = float(Fraction(ybar) - Fraction(sxy, sxx) * xbar)
            stem = f"In simple linear regression, $\\bar{{x}} = {xbar}$, $\\bar{{y}} = {ybar}$, $S_{{xx}} = {sxx}$, and $S_{{xy}} = {sxy}$. Compute the fitted intercept $\\hat{{\\beta}}_0$."
            solution = f"The slope is $\\hat{{\\beta}}_1 = S_{{xy}}/S_{{xx}} = {sxy}/{sxx} = {b1:.3f}$. Then $\\hat{{\\beta}}_0 = \\bar{{y}} - \\hat{{\\beta}}_1 \\bar{{x}} = {ybar} - ({b1:.3f})({xbar}) = {val:.3f}$."
            distractors = [
                (b1, "Reports the slope instead of the intercept."),
                (ybar + b1 * xbar, "Adds b1 * x_bar instead of subtracting it."),
                (ybar - (sxx / sxy) * xbar, "Inverts the slope as S_xx / S_xy."),
            ]
        else:
            xs = [1, 2, 3, 4]
            ys = [2 * x + rng.choice([-1, 0, 1, 2]) for x in xs]
            mx = sum(xs) / 4.0
            my = sum(ys) / 4.0
            sxx = sum((x - mx) ** 2 for x in xs)
            sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
            syy = sum((y - my) ** 2 for y in ys)
            b1 = sxy / sxx
            b0 = my - b1 * mx
            sse = sum((y - (b0 + b1 * x)) ** 2 for x, y in zip(xs, ys))
            val = 1.0 - sse / syy
            check = (sxy ** 2) / (sxx * syy)
            pairs = ", ".join(f"({x}, {y})" for x, y in zip(xs, ys))
            stem = f"Fit a simple linear regression with intercept to paired points $(x, y): [{pairs}]$. Compute the coefficient of determination $R^2$."
            solution = f"The fitted line has slope {b1:.3f} and intercept {b0:.3f}, giving $\\text{{SSE}} = {sse:.3f}$ and $\\text{{SST}} = {syy:.3f}$, so $R^2 = 1 - \\text{{SSE}}/\\text{{SST}} = {val:.3f}$."
            distractors = [
                (sse / syy, "Reports SSE/SST instead of 1 - SSE/SST."),
                (math.sqrt(check), "Reports Pearson correlation r instead of R^2."),
                (b1, "Reports the regression slope instead of R^2."),
            ]

    elif skill == "dav_multiple_regression":
        if band_name == "easy":
            b0 = rng.randint(1, 5)
            b1 = rng.randint(2, 4)
            b2 = rng.randint(-3, -1)
            x1 = rng.randint(2, 5)
            x2 = rng.randint(1, 4)
            val = float(b0 + b1 * x1 + b2 * x2)
            check = float(b0 + b1 * x1 + b2 * x2)
            is_int, decimals, tol = True, 0, 0.0
            stem = f"A multiple regression model is $\\hat{{y}} = {b0} + {b1}x_1 + ({b2})x_2$. Compute $\\hat{{y}}$ when $x_1 = {x1}$ and $x_2 = {x2}$."
            solution = f"Substitute $x_1 = {x1}$ and $x_2 = {x2}$: $\\hat{{y}} = {b0} + {b1}({x1}) + ({b2})({x2}) = {int(val)}$."
            distractors = [
                (b0 + b1 * x1 - b2 * x2, "Flips the sign of the negative coefficient b2."),
                (b1 * x1 + b2 * x2, "Omits the intercept b0."),
                (b0 + b1 * x2 + b2 * x1, "Swaps x1 and x2 when multiplying by the coefficients."),
            ]
        elif band_name == "medium":
            r2j = rng.choice([0.5, 0.6, 0.75, 0.8])
            val = 1.0 / (1.0 - r2j)
            r_f = Fraction(str(r2j))
            check = float(1 / (1 - r_f))
            stem = f"When predictor $x_j$ is regressed on all other predictors in a multiple regression, $R_j^2 = {r2j}$. Compute the Variance Inflation Factor ($\\text{{VIF}}_j$)."
            solution = f"$\\text{{VIF}}_j = \\frac{{1}}{{1 - R_j^2}} = \\frac{{1}}{{1 - {r2j}}} = {val:.3f}$."
            distractors = [
                (1.0 - r2j, "Reports tolerance (1 - R_j^2) instead of VIF."),
                (1.0 / r2j, "Computes 1 / R_j^2 instead of 1 / (1 - R_j^2)."),
                (1.0 / math.sqrt(1.0 - r2j), "Takes a square root in the denominator."),
            ]
        else:
            r2 = rng.choice([0.72, 0.78, 0.84])
            n = rng.choice([25, 30, 40])
            p = rng.randint(3, 6)
            val = 1.0 - (1.0 - r2) * (n - 1) / (n - p - 1)
            r_f = Fraction(str(r2))
            check = float(1 - (1 - r_f) * Fraction(n - 1, n - p - 1))
            stem = f"A multiple regression with $p = {p}$ predictors (plus intercept) is fit on $n = {n}$ observations and achieves $R^2 = {r2}$. Compute the adjusted $R^2$."
            solution = f"Adjusted $R^2 = 1 - \\frac{{(1 - {r2})({n}-1)}}{{{n} - {p} - 1}} = {val:.3f}$."
            distractors = [
                (1.0 - (1.0 - r2) * n / (n - p), "Uses n/(n-p) instead of (n-1)/(n-p-1)."),
                (1.0 - (1.0 - r2) * (n - 1) / (n - p), "Forgets to subtract 1 for the intercept in the denominator."),
                (r2, "Reports unadjusted R^2."),
            ]

    elif skill == "dav_logistic_regression":
        if band_name == "easy":
            p = rng.choice([0.2, 0.25, 0.6, 0.75, 0.8])
            val = p / (1.0 - p)
            p_f = Fraction(str(p))
            check = float(p_f / (1 - p_f))
            stem = f"A logistic regression model predicts class-1 probability $p = {p}$. Compute the odds $p / (1 - p)$."
            solution = f"The odds are $\\frac{{{p}}}{{1 - {p}}} = {val:.3f}$."
            distractors = [
                ((1.0 - p) / p, "Inverts the odds as (1 - p) / p."),
                (math.log(val), "Computes the log-odds instead of the odds."),
                (1.0 - p, "Reports the complementary probability 1 - p."),
            ]
        elif band_name == "medium":
            b0 = rng.randint(-1, 1)
            b1 = rng.randint(1, 2)
            b2 = rng.randint(-2, -1)
            x1 = rng.randint(1, 3)
            x2 = rng.randint(1, 2)
            z = b0 + b1 * x1 + b2 * x2
            val = _sigmoid(float(z))
            check = math.exp(z) / (1.0 + math.exp(z))
            stem = f"A logistic regression model has linear predictor $z = {b0} + {b1}x_1 + ({b2})x_2$. Compute the predicted probability $P(y=1 \\mid x)$ at $(x_1, x_2) = ({x1}, {x2})$."
            solution = f"First compute $z = {b0} + {b1}({x1}) + ({b2})({x2}) = {z}$. Applying $\\sigma(z) = 1/(1+e^{{-z}})$ gives {val:.3f}."
            distractors = [
                (1.0 - val, "Computes 1 - sigma(z) = sigma(-z)."),
                (math.exp(z), "Computes exp(z) without dividing by 1 + exp(z)."),
                (float(z), "Reports the raw logit z instead of applying the sigmoid."),
            ]
        else:
            p0 = rng.choice([0.25, 0.4, 0.5])
            beta = rng.choice([0.5, 1.0, 1.5])
            dx = rng.randint(1, 2)
            logit0 = math.log(p0 / (1.0 - p0))
            logit1 = logit0 + beta * dx
            val = _sigmoid(logit1)
            # Independent via odds multiplication
            odds1 = (p0 / (1.0 - p0)) * math.exp(beta * dx)
            check = odds1 / (1.0 + odds1)
            stem = f"At baseline features, a logistic regression predicts probability $p_0 = {p0}$. Increasing feature $x_1$ (with coefficient $\\beta_1 = {beta}$) by $\\Delta x_1 = {dx}$ changes the prediction to what new probability?"
            solution = f"The baseline log-odds are $\\ln({p0}/(1-{p0})) = {logit0:.3f}$. Adding $\\beta_1 \\Delta x_1 = {beta*dx:.2f}$ gives new log-odds {logit1:.3f}, so $p_1 = \\sigma({logit1:.3f}) = {val:.3f}$."
            distractors = [
                (min(0.999, p0 + beta * dx * 0.25), "Applies a linear probability shift instead of shifting log-odds."),
                (odds1, "Reports the new odds instead of converting back to probability."),
                (_sigmoid(logit0 - beta * dx), "Subtracts beta_1 * dx instead of adding it to the log-odds."),
            ]

    elif skill == "dav_evaluation":
        tp = rng.randint(25, 45)
        tn = rng.randint(30, 50)
        fp = rng.randint(5, 15)
        fn = rng.randint(4, 14)
        if band_name == "easy":
            val = (tp + tn) / (tp + tn + fp + fn)
            check = float(Fraction(tp + tn, tp + tn + fp + fn))
            stem = f"A classifier's confusion matrix has $TP = {tp}$, $TN = {tn}$, $FP = {fp}$, and $FN = {fn}$. Compute the overall accuracy."
            solution = f"Accuracy is $(TP + TN)/(TP + TN + FP + FN) = ({tp} + {tn}) / {tp+tn+fp+fn} = {val:.3f}$."
            distractors = [
                (tp / (tp + fp), "Computes precision instead of accuracy."),
                ((fp + fn) / (tp + tn + fp + fn), "Computes the error rate instead of accuracy."),
                (tp / (tp + tn + fp + fn), "Omits TN from the numerator."),
            ]
        elif band_name == "medium":
            val = tn / (tn + fp)
            check = float(Fraction(tn, tn + fp))
            stem = f"Given confusion matrix counts $TP = {tp}$, $TN = {tn}$, $FP = {fp}$, and $FN = {fn}$, compute the specificity (true negative rate)."
            solution = f"Specificity is $TN / (TN + FP) = {tn} / ({tn} + {fp}) = {val:.3f}$."
            distractors = [
                (fp / (tn + fp), "Computes the false positive rate FP / (TN + FP) instead of specificity."),
                (tn / (tn + fn), "Computes negative predictive value TN / (TN + FN)."),
                (tp / (tp + fn), "Computes sensitivity (recall) instead of specificity."),
            ]
        else:
            sens = Fraction(tp, tp + fn)
            spec = Fraction(tn, tn + fp)
            val = float((sens + spec) / 2)
            check = 0.5 * (tp / (tp + fn) + tn / (tn + fp))
            stem = f"For an imbalanced test set with $TP = {tp}$, $TN = {tn}$, $FP = {fp}$, and $FN = {fn}$, compute the balanced accuracy."
            solution = f"Sensitivity is ${tp}/{tp+fn} = {float(sens):.3f}$ and specificity is ${tn}/{tn+fp} = {float(spec):.3f}$. Their average is {val:.3f}."
            distractors = [
                ((tp + tn) / (tp + tn + fp + fn), "Computes standard accuracy instead of balanced accuracy."),
                (float(2 * sens * spec / (sens + spec)), "Uses the harmonic mean instead of the arithmetic mean."),
                (0.5 * (tp / (tp + fp) + tn / (tn + fn)), "Averages PPV and NPV instead of sensitivity and specificity."),
            ]

    elif skill == "dav_decision_trees":
        if band_name == "easy":
            c0 = rng.randint(3, 8)
            c1 = rng.randint(2, 7)
            val = _gini([c0, c1])
            tot = c0 + c1
            check = float(2 * Fraction(c0, tot) * Fraction(c1, tot))
            stem = f"A decision tree node contains {c0} class-0 examples and {c1} class-1 examples. Compute the Gini impurity of this node."
            solution = f"With $p_0 = {c0}/{tot}$ and $p_1 = {c1}/{tot}$, $\\text{{Gini}} = 1 - p_0^2 - p_1^2 = {val:.3f}$."
            distractors = [
                (c0 / tot if c0 < c1 else c1 / tot, "Computes classification error 1 - max(p) instead of Gini impurity."),
                (_entropy_bits([c0, c1]), "Computes Shannon entropy instead of Gini impurity."),
                ((c0 / tot) ** 2 + (c1 / tot) ** 2, "Computes sum of squared probabilities without subtracting from 1."),
            ]
        elif band_name == "medium":
            c0 = rng.randint(3, 8)
            c1 = rng.randint(2, 7)
            val = _entropy_bits([c0, c1])
            tot = c0 + c1
            p0, p1 = c0 / tot, c1 / tot
            check = -(p0 * math.log(p0) + p1 * math.log(p1)) / math.log(2.0)
            stem = f"A decision tree node has {c0} positive and {c1} negative examples. Compute its binary entropy in bits ($\\log_2$)."
            solution = f"With $p_+ = {c0}/{tot}$ and $p_- = {c1}/{tot}$, $H = -p_+\\log_2(p_+) - p_-\\log_2(p_-) = {val:.3f}$ bits."
            distractors = [
                (-(p0 * math.log(p0) + p1 * math.log(p1)), "Uses natural logarithm (nats) instead of log_2 (bits)."),
                (_gini([c0, c1]), "Computes Gini impurity instead of entropy."),
                (min(p0, p1), "Computes misclassification error instead of entropy."),
            ]
        else:
            l0, l1 = rng.randint(4, 6), rng.randint(1, 2)
            r0, r1 = rng.randint(1, 2), rng.randint(4, 6)
            p0, p1 = l0 + r0, l1 + r1
            n = p0 + p1
            nl, nr = l0 + l1, r0 + r1
            val = _entropy_bits([p0, p1]) - (nl / n) * _entropy_bits([l0, l1]) - (nr / n) * _entropy_bits([r0, r1])
            check = _entropy_bits([p0, p1]) - ((nl * _entropy_bits([l0, l1]) + nr * _entropy_bits([r0, r1])) / n)
            stem = f"A parent node with ({p0} class-0, {p1} class-1) splits into a left child ({l0}, {l1}) and a right child ({r0}, {r1}). Compute the Information Gain in bits."
            solution = f"Parent entropy is {_entropy_bits([p0, p1]):.3f}. Weighted child entropy is $({nl}/{n})({_entropy_bits([l0, l1]):.3f}) + ({nr}/{n})({_entropy_bits([r0, r1]):.3f})$. Subtracting gives {val:.3f} bits."
            distractors = [
                (_entropy_bits([p0, p1]) - 0.5 * (_entropy_bits([l0, l1]) + _entropy_bits([r0, r1])), "Weights both children equally (0.5) instead of by sample counts."),
                ((nl / n) * _entropy_bits([l0, l1]) + (nr / n) * _entropy_bits([r0, r1]), "Reports the weighted child entropy instead of subtracting from parent entropy."),
                (_gini([p0, p1]) - (nl / n) * _gini([l0, l1]) - (nr / n) * _gini([r0, r1]), "Computes Gini gain instead of entropy Information Gain."),
            ]

    elif skill == "da_numpy_pandas":
        is_int, decimals, tol = True, 0, 0.0
        if band_name == "easy":
            arr = [rng.randint(2, 9) for _ in range(6)]
            start, stop = 1, 5
            step = 2
            sliced = arr[start:stop:step]
            val = float(sum(sliced))
            check = float(arr[1] + arr[3])
            stem = f"What integer does the following NumPy snippet print?\n```python\nimport numpy as np\na = np.array({arr})\nprint(int(a[{start}:{stop}:{step}].sum()))\n```"
            solution = f"The slice `a[{start}:{stop}:{step}]` selects indices 1 and 3, giving `{sliced}`, whose sum is {int(val)}."
            distractors = [
                (sum(arr[start:stop]), "Ignores the step=2 in the slice."),
                (sum(arr[start:stop + 1:step]), "Includes the stop index 5 in the slice."),
                (sum(arr[::step]), "Starts slicing from index 0 instead of 1."),
            ]
        elif band_name == "medium":
            r1 = [rng.randint(1, 5) for _ in range(3)]
            r2 = [rng.randint(1, 5) for _ in range(3)]
            b = [rng.randint(1, 4) for _ in range(3)]
            mat = [r1, r2]
            res = [[mat[i][j] + b[j] for j in range(3)] for i in range(2)]
            row_idx = rng.randint(0, 1)
            val = float(sum(res[row_idx]))
            check = float(sum(mat[row_idx]) + sum(b))
            stem = f"What integer does the following NumPy broadcasting snippet print?\n```python\nimport numpy as np\nA = np.array({mat})\nb = np.array({b})\nprint(int((A + b).sum(axis=1)[{row_idx}]))\n```"
            solution = f"Broadcasting adds `b` to each row of `A`. Summing along `axis=1` gives row sums; index {row_idx} equals `sum(A[{row_idx}]) + sum(b) = {int(val)}`."
            distractors = [
                (sum(mat[row_idx]), "Forgets to add the broadcasted vector b."),
                (sum(res[1 - row_idx]), "Selects the wrong row index."),
                (sum(res[0]) + sum(res[1]), "Sums over all elements instead of indexing one row."),
            ]
        else:
            start = rng.randint(1, 4)
            thresh = start + 3
            vals = list(range(start, start + 6))
            mat = [vals[:3], vals[3:]]
            b = [rng.randint(2, 4) for _ in range(3)]
            prod = [[mat[i][j] * b[j] for j in range(3)] for i in range(2)]
            flat = [x for row in prod for x in row]
            val = float(sum(x for x in flat if x > thresh))
            check = float(sum(mat[i][j] * b[j] for i in range(2) for j in range(3) if mat[i][j] * b[j] > thresh))
            stem = f"What integer does the following NumPy snippet print?\n```python\nimport numpy as np\nA = np.arange({start}, {start + 6}).reshape(2, 3)\nb = np.array({b})\nC = A * b\nprint(int(C[C > {thresh}].sum()))\n```"
            solution = f"`A` is `{mat}`; elementwise multiplication by `b` gives `{prod}`. Summing entries strictly greater than {thresh} gives {int(val)}."
            distractors = [
                (sum(flat), "Sums all entries of C without applying the boolean mask."),
                (sum(x for x in flat if x >= thresh), "Uses >= instead of > for the threshold."),
                (sum(x for x in vals if x > thresh), "Applies the mask and sum to A without multiplying by b."),
            ]

    elif skill == "activation_functions":
        if band_name == "easy":
            x = rng.choice([-4.0, -3.0, -2.0, 2.0, 3.0])
            alpha = 0.1
            val = x if x >= 0 else alpha * x
            check = max(alpha * x, x)
            stem = f"Compute the Leaky ReLU activation $\\text{{LeakyReLU}}(x) = \\max(\\alpha x, x)$ for $x = {x}$ and $\\alpha = {alpha}$."
            solution = f"Since $x = {x}$ is {'negative' if x < 0 else 'non-negative'}, the output is {val:.3f}."
            distractors = [
                (max(0.0, x), "Applies standard ReLU (alpha=0) instead of Leaky ReLU."),
                (-val if val != 0 else 1.0, "Reverses the sign of the output."),
                (alpha * x if x >= 0 else x, "Applies alpha to the wrong branch."),
            ]
        elif band_name == "medium":
            x = rng.choice([-2.0, -1.0, 1.0, 2.0])
            if variant % 2 == 0:
                val = _sigmoid(x)
                check = 1.0 / (1.0 + math.exp(-x))
                stem = f"Compute the sigmoid activation $\\sigma(x) = 1 / (1 + e^{{-x}})$ at $x = {x}$."
                solution = f"Substitute $x = {x}$: $\\sigma({x}) = 1/(1 + e^{{{-x}}}) = {val:.3f}$."
                distractors = [
                    (1.0 - val, "Evaluates sigma(-x) instead of sigma(x)."),
                    (math.tanh(x), "Computes tanh(x) instead of sigmoid(x)."),
                    (1.0 / (1.0 + math.exp(abs(x) + 1)), "Uses an incorrect exponent in the denominator."),
                ]
            else:
                val = math.tanh(x)
                check = (math.exp(x) - math.exp(-x)) / (math.exp(x) + math.exp(-x))
                stem = f"Compute the hyperbolic tangent activation $\\tanh(x)$ at $x = {x}$."
                solution = f"Using $\\tanh(x) = (e^x - e^{{-x}})/(e^x + e^{{-x}})$ at $x = {x}$ gives {val:.3f}."
                distractors = [
                    (_sigmoid(x), "Computes sigmoid(x) instead of tanh(x)."),
                    (-val, "Reverses the sign of tanh(x)."),
                    (1.0 - val ** 2, "Computes the derivative 1 - tanh^2(x) instead of tanh(x)."),
                ]
        else:
            x = rng.choice([-1.5, -1.0, 1.0, 1.5])
            if variant % 2 == 0:
                s = _sigmoid(x)
                val = s * (1.0 - s)
                check = math.exp(-x) / ((1.0 + math.exp(-x)) ** 2)
                stem = f"Compute the derivative $\\sigma'(x)$ of the sigmoid activation $\\sigma(x) = 1/(1+e^{{-x}})$ at $x = {x}$."
                solution = f"First $\\sigma({x}) = {s:.4f}$. Then $\\sigma'({x}) = \\sigma({x})(1 - \\sigma({x})) = {val:.3f}$."
                distractors = [
                    (s, "Reports sigmoid(x) instead of its derivative."),
                    (1.0 - s ** 2, "Uses the tanh derivative formula 1 - sigma(x)^2."),
                    (s * (1.0 + s), "Adds sigma(x) instead of subtracting from 1."),
                ]
            else:
                t = math.tanh(x)
                val = 1.0 - t * t
                check = 1.0 / (math.cosh(x) ** 2)
                stem = f"Compute the derivative $\\frac{{d}}{{dx}}\\tanh(x)$ at $x = {x}$."
                solution = f"First $\\tanh({x}) = {t:.4f}$. Its derivative is $1 - \\tanh^2({x}) = {val:.3f}$."
                distractors = [
                    (t * (1.0 - t), "Uses the sigmoid derivative formula t(1-t) instead of 1-t^2."),
                    (abs(t), "Reports |tanh(x)| instead of its derivative."),
                    (1.0 + t * t, "Adds tanh^2(x) instead of subtracting it from 1."),
                ]

    elif skill == "x_tensorflow_keras":
        is_int, decimals, tol = True, 0, 0.0
        if band_name == "easy":
            d_in = rng.choice([16, 32, 64, 128])
            units = rng.choice([8, 10, 16, 32])
            val = float((d_in + 1) * units)
            check = float(d_in * units + units)
            stem = f"A Keras `Dense({units}, use_bias=True)` layer receives an input tensor of shape `(batch_size, {d_in})`. How many trainable parameters does this layer have?"
            solution = f"Weights have shape $({d_in}, {units})$ and bias has length ${units}$, giving $({d_in} + 1) \\times {units} = {int(val)}$ parameters."
            distractors = [
                (d_in * units, "Forgets to include the bias parameters."),
                (d_in + units, "Adds input dimension and units instead of multiplying."),
                ((d_in + units) * units, "Uses an incorrect weight count."),
            ]
        elif band_name == "medium":
            h = rng.choice([28, 32, 64])
            k = rng.choice([3, 5])
            p = rng.choice([0, 1, 2])
            s = rng.choice([1, 2])
            val = float((h + 2 * p - k) // s + 1)
            check = float(math.floor((h + 2 * p - k) / s) + 1)
            stem = f"A 2D convolution (`Conv2D`) receives a square input of height $H = {h}$ with kernel size $k = {k}$, padding $p = {p}$, and stride $s = {s}$. What is the output spatial height?"
            solution = f"Using $\\lfloor (H + 2p - k)/s \\rfloor + 1 = \\lfloor ({h} + 2({p}) - {k})/{s} \\rfloor + 1 = {int(val)}$."
            distractors = [
                ((h + 2 * p - k) // s, "Forgets to add 1 in the output size formula."),
                ((h + p - k) // s + 1, "Uses p instead of 2p for padding."),
                (h // s, "Ignores kernel size and padding."),
            ]
        else:
            c_in = rng.choice([3, 8, 16])
            filters = rng.choice([16, 32])
            k = 3
            units = rng.choice([4, 10])
            conv_params = (k * k * c_in + 1) * filters
            dense_params = (filters + 1) * units
            val = float(conv_params + dense_params)
            check = float(k * k * c_in * filters + filters + filters * units + units)
            stem = f"A Keras `Sequential` model takes `{c_in}`-channel images into `Conv2D({filters}, kernel_size=({k}, {k}), use_bias=True)`, followed by `GlobalAveragePooling2D()` and `Dense({units}, use_bias=True)`. What is the total number of trainable parameters?"
            solution = f"`Conv2D` has $({k}\\times{k}\\times{c_in} + 1)\\times{filters} = {conv_params}$ params; `GlobalAveragePooling2D` has 0; `Dense` has $({filters}+1)\\times{units} = {dense_params}$ params. Total = {int(val)}."
            distractors = [
                (conv_params, "Counts only the Conv2D parameters and omits the Dense layer."),
                (k * k * c_in * filters + filters * units, "Omits all bias terms in both layers."),
                ((k * k * c_in) * filters + dense_params, "Omits the Conv2D bias terms."),
            ]

    elif skill == "x_recommender_systems_ranking":
        if band_name == "easy":
            rels = [rng.randint(0, 1) for _ in range(5)]
            if sum(rels) == 0:
                rels[0] = 1
            k = 4
            val = sum(rels[:k]) / k
            check = float(Fraction(sum(rels[:k]), k))
            stem = f"A recommender returns 5 items with binary relevance labels `{rels}` (1 = relevant, 0 = not relevant). Compute Precision@{k}."
            solution = f"Among the top {k} items `{rels[:k]}`, {sum(rels[:k])} are relevant, so Precision@{k} = ${sum(rels[:k])}/{k} = {val:.3f}$."
            distractors = [
                (sum(rels) / len(rels), "Computes Precision@5 instead of Precision@4."),
                (sum(rels[:k]) / max(1, sum(rels)), "Computes Recall@4 instead of Precision@4."),
                (float(sum(rels[:k])), "Reports the count of relevant items without dividing by k."),
            ]
        elif band_name == "medium":
            ranks = [rng.randint(1, 5) for _ in range(3)]
            val = sum(1.0 / r for r in ranks) / len(ranks)
            check = float(sum(Fraction(1, r) for r in ranks) / len(ranks))
            stem = f"Across 3 search queries, the first relevant result appears at ranks {ranks} (1-indexed). Compute the Mean Reciprocal Rank (MRR)."
            solution = f"Reciprocal ranks are $[{', '.join(f'1/{r}' for r in ranks)}]$; their mean is {val:.3f}."
            distractors = [
                (1.0 / (sum(ranks) / len(ranks)), "Takes the reciprocal of the mean rank instead of the mean of reciprocal ranks."),
                (sum(1.0 / r for r in ranks), "Sums the reciprocal ranks without dividing by 3."),
                (sum(ranks) / len(ranks), "Reports the mean rank instead of MRR."),
            ]
        else:
            rels = [rng.randint(0, 3) for _ in range(4)]
            if sum(rels) == 0:
                rels[1] = 2
            dcg = sum(r / math.log2(i + 2) for i, r in enumerate(rels))
            ideal = sorted(rels, reverse=True)
            idcg = sum(r / math.log2(i + 2) for i, r in enumerate(ideal))
            val = dcg / idcg
            check = sum(rels[i] / math.log2(i + 2) for i in range(4)) / sum(ideal[i] / math.log2(i + 2) for i in range(4))
            stem = f"A ranked list of 4 items has graded relevance scores `{rels}` (from rank 1 to 4). Using $\\text{{DCG@4}} = \\sum_{{i=1}}^4 \\frac{{\\text{{rel}}_i}}{{\\log_2(i+1)}}$, compute NDCG@4."
            solution = f"$\text{{DCG@4}} = {dcg:.3f}$ and ideal $\\text{{IDCG@4}} = {idcg:.3f}$ (from `{ideal}`), so $\\text{{NDCG@4}} = {val:.3f}$."
            distractors = [
                (dcg, "Reports unnormalized DCG@4 instead of NDCG@4."),
                (sum(r / (i + 1) for i, r in enumerate(rels)) / sum(r / (i + 1) for i, r in enumerate(ideal)), "Divides by rank i instead of log2(i+1)."),
                (dcg / sum(ideal), "Normalizes by the sum of ideal scores instead of IDCG."),
            ]

    elif skill == "x_python_for_ml_pandas":
        if band_name == "easy":
            vals = [rng.randint(10, 40) for _ in range(4)]
            thresh = sorted(vals)[1]
            count = sum(1 for v in vals if v >= thresh)
            val = float(count)
            check = float(len([v for v in vals if v >= thresh]))
            is_int, decimals, tol = True, 0, 0.0
            stem = f"Given a Pandas DataFrame `df` with column `score = {vals}`, what integer does `int((df['score'] >= {thresh}).sum())` return?"
            solution = f"Values in `{vals}` that are $\\ge {thresh}$ are `{[v for v in vals if v >= thresh]}`, giving count {int(val)}."
            distractors = [
                (sum(1 for v in vals if v > thresh), "Uses strict > instead of >=."),
                (sum(v for v in vals if v >= thresh), "Sums the score values instead of counting matching rows."),
                (len(vals), "Counts all rows without filtering."),
            ]
        elif band_name == "medium":
            groups = ["A", "B", "A", "B", "A"]
            nums = [rng.randint(2, 10) for _ in range(5)]
            a_vals = [v for g, v in zip(groups, nums) if g == "A"]
            val = sum(a_vals) / len(a_vals)
            check = float(Fraction(sum(a_vals), len(a_vals)))
            stem = f"A DataFrame `df` has columns `grp = {groups}` and `val = {nums}`. What value does `float(df.groupby('grp')['val'].mean()['A'])` return?"
            solution = f"Rows with `grp == 'A'` have `val` values `{a_vals}`, whose mean is ${sum(a_vals)}/{len(a_vals)} = {val:.3f}$."
            distractors = [
                (sum(nums) / len(nums), "Computes the overall mean instead of grouping by 'A'."),
                (sum(a_vals), "Computes the group sum instead of the group mean."),
                (sum(v for g, v in zip(groups, nums) if g == "B") / 2.0, "Reports the mean for group 'B' instead of 'A'."),
            ]
        else:
            k1 = rng.randint(1, 3)
            k2 = k1 + rng.randint(1, 2)
            c_l1 = rng.randint(2, 3)
            c_r1 = rng.randint(2, 3)
            left_keys = [k1] * c_l1 + [k2, k2 + 1]
            right_keys = [k1] * c_r1 + [k2 + 2]
            rng.shuffle(left_keys)
            rng.shuffle(right_keys)
            # Inner join count = sum_k count_L(k) * count_R(k)
            val = float(sum(1 for lk in left_keys for rk in right_keys if lk == rk))
            check = float(sum(left_keys.count(k) * right_keys.count(k) for k in set(left_keys) & set(right_keys)))
            is_int, decimals, tol = True, 0, 0.0
            stem = f"DataFrame `df1` has `id = {left_keys}` and `df2` has `id = {right_keys}`. How many rows are in `pd.merge(df1, df2, on='id', how='inner')`?"
            solution = f"Only `id = {k1}` matches in both DataFrames ({c_l1} rows in `df1` $\\times$ {c_r1} rows in `df2`), yielding {int(val)} rows."
            distractors = [
                (1, "Counts unique matching keys instead of the Cartesian product of matches."),
                (len(left_keys) + len(right_keys), "Adds the row counts of both DataFrames."),
                (c_l1 * c_r1 + 2, "Computes a left join row count instead of an inner join."),
            ]

    elif skill == "least_squares_normal_equation":
        if band_name == "easy":
            xs = [rng.randint(1, 5) for _ in range(3)]
            val = float(sum(x * x for x in xs))
            check = float(xs[0] ** 2 + xs[1] ** 2 + xs[2] ** 2)
            is_int, decimals, tol = True, 0, 0.0
            stem = f"A design matrix $X$ has intercept column $[1, 1, 1]^T$ and feature column $x = {xs}^T$. Compute the $(2, 2)$ bottom-right entry of $X^T X$."
            solution = f"The $(2, 2)$ entry of $X^T X$ is $x^T x = \\sum x_i^2 = {' + '.join(f'{x}^2' for x in xs)} = {int(val)}$."
            distractors = [
                (sum(xs), "Computes sum(x_i), which is the off-diagonal (1, 2) entry."),
                (sum(xs) ** 2, "Squares the sum instead of summing the squares."),
                (len(xs), "Reports n, which is the (1, 1) top-left entry."),
            ]
        elif band_name == "medium":
            a = 4
            b = rng.randint(2, 4)
            d = rng.randint(4, 10)
            while a * d - b * b == 0:
                d += 1
            r1 = rng.randint(4, 10)
            r2 = rng.randint(6, 14)
            det = a * d - b * b
            # Solve [[a, b], [b, d]] [b0, b1]^T = [r1, r2]^T for b1
            val = (a * r2 - b * r1) / det
            check = float(Fraction(a * r2 - b * r1, det))
            stem = f"For the normal equations $(X^T X)\\hat{{\\beta}} = X^T y$ with $X^T X = \\begin{{bmatrix}} {a} & {b} \\\\ {b} & {d} \\end{{bmatrix}}$ and $X^T y = \\begin{{bmatrix}} {r1} \\\\ {r2} \\end{{bmatrix}}$, solve for $\\hat{{\\beta}}_1$."
            solution = f"Using Cramer's rule / matrix inverse, $\\det(X^T X) = {a}({d}) - {b}^2 = {det}$, and $\\hat{{\\beta}}_1 = ({a}\\cdot{r2} - {b}\\cdot{r1}) / {det} = {val:.3f}$."
            distractors = [
                ((d * r1 - b * r2) / det, "Solves for beta_0 instead of beta_1."),
                (r2 / d, "Ignores the off-diagonal entry b and divides r2 by d."),
                ((a * r2 + b * r1) / det, "Uses + instead of - in the numerator."),
            ]
        else:
            xs = [0, 1, 2]
            ys = [rng.randint(1, 3), rng.randint(3, 6), rng.randint(6, 9)]
            # X = [[1,0],[1,1],[1,2]] -> n=3, sum_x=3, sum_xx=5, det=6
            n = 3
            sx = sum(xs)
            sxx = sum(x * x for x in xs)
            sy = sum(ys)
            sxy = sum(x * y for x, y in zip(xs, ys))
            det = n * sxx - sx * sx
            b0 = (sxx * sy - sx * sxy) / det
            b1 = (n * sxy - sx * sy) / det
            val = b1
            check = float(Fraction(n * sxy - sx * sy, det))
            stem = f"Given design matrix $X = [[1, 0], [1, 1], [1, 2]]$ and target $y = {ys}^T$, compute the least-squares slope $\\hat{{\\beta}}_1$ from $\\hat{{\\beta}} = (X^T X)^{{-1}} X^T y$."
            solution = f"$X^T X = [[3, 3], [3, 5]]$ (det = {det}) and $X^T y = [{sy}, {sxy}]^T$. Solving gives $\\hat{{\\beta}}_1 = (3\\cdot{sxy} - 3\\cdot{sy})/{det} = {val:.3f}$."
            distractors = [
                (b0, "Reports the intercept beta_0 instead of the slope beta_1."),
                (sxy / sxx, "Fits regression through the origin without the intercept column."),
                ((sy / n), "Reports the mean of y."),
            ]

    elif skill == "llm_finetuning":
        if band_name == "easy":
            mb = rng.choice([2, 4, 8])
            ga = rng.choice([4, 8, 16])
            gpus = rng.choice([2, 4])
            val = float(mb * ga * gpus)
            check = float(mb * ga * gpus)
            is_int, decimals, tol = True, 0, 0.0
            stem = f"Distributed LLM fine-tuning uses micro-batch size {mb} per GPU, {ga} gradient accumulation steps, and {gpus} GPUs (data parallel). What is the effective global batch size?"
            solution = f"Effective batch size is $\\text{{micro\\_batch}} \\times \\text{{grad\\_accum}} \\times \\text{{GPUs}} = {mb} \\times {ga} \\times {gpus} = {int(val)}$."
            distractors = [
                (mb * ga, "Forgets to multiply by the number of GPUs."),
                (mb * gpus, "Forgets to multiply by gradient accumulation steps."),
                (mb + ga + gpus, "Adds the three factors instead of multiplying."),
            ]
        elif band_name == "medium":
            d = rng.choice([512, 1024, 2048])
            r = rng.choice([4, 8, 16])
            layers = rng.choice([12, 24])
            val = float(layers * r * (d + d))
            check = float(2 * layers * r * d)
            is_int, decimals, tol = True, 0, 0.0
            stem = f"LoRA with rank $r = {r}$ is applied to {layers} square linear projections of shape $({d}, {d})$ (no bias). How many trainable LoRA parameters are added?"
            solution = f"Each adapted matrix adds $r(d_{{\\text{{in}}}} + d_{{\\text{{out}}}}) = {r}({d}+{d}) = {2*r*d}$ params. Across {layers} matrices, total is {int(val)}."
            distractors = [
                (layers * r * d, "Counts only one low-rank matrix (A or B) per layer instead of both."),
                (r * (d + d), "Computes parameters for a single layer and forgets to multiply by the layer count."),
                (layers * d * d, "Computes full-rank fine-tuning parameters instead of LoRA."),
            ]
        else:
            p_m = rng.choice([10, 20, 40])  # trainable params in millions
            # AdamW in fp32: 4 bytes params + 4 bytes grads + 8 bytes m,v = 16 bytes/param, or optimizer states alone = 8 bytes/param
            # Let's state explicitly: 4 bytes (fp32 weight) + 4 bytes (fp32 grad) + 8 bytes (Adam m & v in fp32) = 16 bytes/param
            bytes_per_param = 16
            val = (p_m * 1_000_000 * bytes_per_param) / (1000 ** 3)  # GB (decimal)
            check = float(Fraction(p_m * bytes_per_param, 1000))
            stem = f"A LoRA adapter has {p_m} million trainable parameters. Storing fp32 weights (4 B), fp32 gradients (4 B), and fp32 AdamW first/second moments (8 B total) requires how many decimal gigabytes (1 GB = $10^9$ bytes)?"
            solution = f"Total is $4 + 4 + 8 = 16$ bytes per trainable parameter. Multiplying ${p_m} \\times 10^6 \\times 16 / 10^9$ gives {val:.3f} GB."
            distractors = [
                ((p_m * 8) / 1000.0, "Counts only the 8 bytes of AdamW moments and omits weights and gradients."),
                ((p_m * 4) / 1000.0, "Counts only the 4 bytes of fp32 weights."),
                ((p_m * 12) / 1000.0, "Counts only 12 bytes per parameter (omits gradients or one moment)."),
            ]

    elif skill == "python_basics":
        is_int, decimals, tol = True, 0, 0.0
        if band_name == "easy":
            nums = [rng.randint(2, 7) for _ in range(5)]
            mult = rng.randint(2, 3)
            res = [x * mult for x in nums if x % 2 == 0]
            if not res:
                nums[0] = 4
                res = [x * mult for x in nums if x % 2 == 0]
            val = float(sum(res))
            check = float(sum(x * mult for x in nums if x % 2 == 0))
            stem = f"What integer does the following Python code print?\n```python\nnums = {nums}\nres = [x * {mult} for x in nums if x % 2 == 0]\nprint(sum(res))\n```"
            solution = f"Even elements in `nums` are multiplied by {mult}, producing `{res}`. Their sum is {int(val)}."
            distractors = [
                (sum(x * mult for x in nums), "Multiplies all elements without filtering for even numbers."),
                (sum(x for x in nums if x % 2 == 0), "Filters even numbers but forgets to multiply by the factor."),
                (sum(x * mult for x in nums if x % 2 == 1), "Filters odd numbers instead of even numbers."),
            ]
        elif band_name == "medium":
            words = ["ai", "ml", "ai", "dl", "ml", "ai"] if variant % 2 == 0 else ["k1", "k2", "k1", "k3", "k1"]
            counts = {}
            for w in words:
                counts[w] = counts.get(w, 0) + 1
            target = words[0]
            bonus = rng.randint(2, 5)
            val = float(counts[target] + counts.get("missing", bonus))
            check = float(words.count(target) + bonus)
            stem = f"What integer does the following Python code print?\n```python\nitems = {words}\ncounts = {{}}\nfor w in items:\n    counts[w] = counts.get(w, 0) + 1\nprint(counts['{target}'] + counts.get('missing', {bonus}))\n```"
            solution = f"`counts['{target}']` is {counts[target]} and `counts.get('missing', {bonus})` returns default {bonus}. Their sum is {int(val)}."
            distractors = [
                (counts[target], "Assumes counts.get('missing', bonus) returns 0."),
                (len(words) + bonus, "Uses total list length instead of the frequency of the target key."),
                (len(counts) + bonus, "Uses number of unique keys instead of the target key's count."),
            ]
        else:
            a = [rng.randint(1, 5) for _ in range(4)]
            b = [rng.randint(2, 6) for _ in range(4)]
            val = float(sum(i * (x + y) for i, (x, y) in enumerate(zip(a, b), start=1)))
            check = float(sum((idx + 1) * (a[idx] + b[idx]) for idx in range(len(a))))
            stem = f"What integer does the following Python code print?\n```python\na = {a}\nb = {b}\ntotal = 0\nfor i, (x, y) in enumerate(zip(a, b), start=1):\n    total += i * (x + y)\nprint(total)\n```"
            solution = f"Index `i` runs 1..4 over paired sums `{[x+y for x,y in zip(a,b)]}`, giving `sum(i*(x+y)) = {int(val)}`."
            distractors = [
                (sum(i * (x + y) for i, (x, y) in enumerate(zip(a, b))), "Starts enumerate at 0 instead of 1."),
                (sum(x + y for x, y in zip(a, b)), "Sums (x + y) without multiplying by index i."),
                (sum(i * x * y for i, (x, y) in enumerate(zip(a, b), start=1)), "Multiplies x * y instead of adding x + y."),
            ]

    else:  # recursion_base_and_recursive_case
        is_int, decimals, tol = True, 0, 0.0
        if band_name == "easy":
            n = rng.randint(4, 6)
            base = rng.randint(1, 3)

            def f(k: int) -> int:
                return base if k <= 1 else k + f(k - 1)

            val = float(f(n))
            check = float(base + sum(range(2, n + 1)))
            stem = f"What integer does `f({n})` return?\n```python\ndef f(n):\n    if n <= 1:\n        return {base}\n    return n + f(n - 1)\n```"
            solution = f"Unrolling from $n={n}$ down to base case $f(1)={base}$ gives ${' + '.join(str(k) for k in range(n, 1, -1))} + {base} = {int(val)}$."
            distractors = [
                (val - base, "Assumes the base case returns 0."),
                (val + 1, "Includes an extra 1 at the base case."),
                (f(n - 1), "Stops one recursive step too early."),
            ]
        elif band_name == "medium":
            n = rng.randint(4, 6)
            calls = [0]

            def g(k: int) -> int:
                calls[0] += 1
                if k <= 1:
                    return 1
                return g(k - 1) + g(k - 2)

            _ = g(n)
            val = float(calls[0])
            # Independent recurrence for call count: C(0)=C(1)=1, C(k)=1+C(k-1)+C(k-2)
            c = [1, 1]
            for k in range(2, n + 1):
                c.append(1 + c[-1] + c[-2])
            check = float(c[n])
            stem = f"How many total calls to `g` (including the initial call `g({n})`) are executed?\n```python\ndef g(n):\n    if n <= 1:\n        return 1\n    return g(n - 1) + g(n - 2)\n```"
            solution = f"Call count satisfies $C(0)=C(1)=1$ and $C(k)=1+C(k-1)+C(k-2)$. Computing up to $n={n}$ gives $C({n}) = {int(val)}$ calls."
            distractors = [
                (val - 1, "Excludes the initial top-level call g(n)."),
                (g(n), "Reports the return value of g(n) instead of the number of calls."),
                (2 * n - 1, "Assumes linear recursion instead of binary tree recursion."),
            ]
        else:
            arr = [rng.randint(2, 6) for _ in range(5)]
            mult = 2

            def h(xs: list[int]) -> int:
                if not xs:
                    return 0
                if xs[0] % 2 == 0:
                    return xs[0] * mult + h(xs[1:])
                return h(xs[1:]) - 1

            val = float(h(arr))
            check = float(sum(x * mult if x % 2 == 0 else -1 for x in arr))
            stem = f"What integer does `h({arr})` return?\n```python\ndef h(xs):\n    if not xs:\n        return 0\n    if xs[0] % 2 == 0:\n        return xs[0] * {mult} + h(xs[1:])\n    return h(xs[1:]) - 1\n```"
            solution = f"Each even element contributes `2 * x` and each odd element contributes `-1`; base case `[]` returns 0. Total = {int(val)}."
            distractors = [
                (sum(x * mult for x in arr if x % 2 == 0), "Ignores the -1 contribution from odd elements."),
                (sum(x if x % 2 == 0 else -1 for x in arr), "Forgets to multiply even elements by 2."),
                (val + 1, "Uses base case return 1 instead of 0."),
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
    """Generate deterministic ai_numeric items (6 per skill: 2 easy, 2 medium, 2 hard)."""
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

                # Alternate numeric and mcq across variants so every skill & band mixes both.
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
