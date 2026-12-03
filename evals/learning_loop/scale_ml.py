"""Deterministic code-keyed MCQs for six first-week ML skills."""

from __future__ import annotations

import math
import random

SKILLS = (
    "attention_intro",
    "feature_selection",
    "decision_tree_id3",
    "train_test_split_cv",
    "cnn_intro",
    "softmax_multiclass",
)
FORMS = ("calculate", "select", "counterfactual", "diagnose")
ANCHORS = {
    "attention_intro": ("CSX08", ("n_csx23_9f3a01_3c73b37c", "n_csx23_9f3a01_49d53647")),
    "feature_selection": ("CSX08", ("kg/cs/ext/resources/x_lib_docs_scikit_learn.json#r_ad258b4b4f72",)),
    "decision_tree_id3": ("CSX13", ("n_csx17_94d330_1795b8c7", "n_csx17_94d330_4707dfe5")),
    "train_test_split_cv": ("CSX08", ("n_csx08_b402bc_59f8db84", "n_csx08_b402bc_6055d147", "n_csx08_b402bc_af269ee0")),
    "cnn_intro": ("CSX08", ("n_csx08_b402bc_6973c342",)),
    "softmax_multiclass": ("CSX21", ("n_csx23_9f3a01_1ec69357", "n_csx23_9f3a01_872bf62d", "n_csx23_9f3a01_fea0a93a")),
}


def _entropy(counts):
    total = sum(counts)
    return -sum((v / total) * math.log2(v / total) for v in counts if v)


def _case(skill, form, n):
    """One exact problem, key, wrong-choice explanations, and worked derivation."""
    if skill == "attention_intro":
        a, b = 2 + n, 6 + n
        if form == "calculate":
            ratio = 2 + n
            stem = f"A two-key attention query has logits 0 and ln({ratio}). What are the softmax weights for the first and second keys, in that order?"
            key = f"1/{ratio + 1}, {ratio}/{ratio + 1}"
            wrong = {
                f"{ratio}/{ratio + 1}, 1/{ratio + 1}": "The larger logit belongs to key two, so reversing the order reverses the weights.",
                f"0, {ratio}": "These are unnormalized exponential scores; divide both by their sum.",
                "0.50, 0.50": f"Equal weights would require equal logits; ln({ratio}) is greater than zero.",
            }
            sol = f"Exponentiating gives 1 and {ratio}; dividing by their sum {ratio + 1} yields weights 1/{ratio + 1} and {ratio}/{ratio + 1}."
        elif form == "select":
            stem = f"Attention weights are 0.25 and 0.75 for values {a} and {b}. What scalar value is returned by their weighted sum?"
            key = f"{(a + 3 * b) / 4:.2f}"
            wrong = {
                f"{(a + b) / 2:.2f}": "This averages values equally and ignores their unequal attention weights.",
                str(a): "This uses only the first value despite its weight being 0.25.",
                str(b): "This uses only the second value despite its weight being 0.75.",
            }
            sol = f"Compute 0.25×{a} + 0.75×{b} = {key}. Both values are present in the stem."
        elif form == "counterfactual":
            ratio = 2 + n
            stem = f"For logits [0, ln({ratio})], a temperature of 2 divides each logit before softmax. What are the resulting weights, rounded to three decimals?"
            p = 1 / (1 + math.sqrt(ratio))
            key = f"{p:.3f}, {1 - p:.3f}"
            wrong = {
                f"{1 / (1 + ratio):.3f}, {ratio / (1 + ratio):.3f}": "These are the original weights at temperature 1; temperature 2 softens the distribution.",
                "0.000, 1.000": "This treats finite logits as if softmax were a hard argmax.",
                f"{1 - p:.3f}, {p:.3f}": "This reverses key order; key two still has the larger logit.",
            }
            sol = f"After dividing by 2 the logits are 0 and ln({ratio})/2. The exponentials are 1 and √{ratio}, giving {key}."
        else:
            u, v = 0.1 * (n + 1), 0.1 * (n + 2)
            stem = f"A two-key attention layer reports weights {u:.1f} and {v:.1f}. What condition must hold before these can be a complete normalized attention distribution?"
            key = "they must sum to one"
            wrong = {
                "the weights already form a distribution": "Their sum differs from 1, so they cannot be complete normalized weights.",
                "replace both weights by their logits": "Weights are normalized exponentials of logits; logits are not substituted for weights.",
                "square each weight": "Squaring does not restore the missing probability mass or implement softmax.",
            }
            sol = f"A normalized attention distribution sums to one. These weights total {u + v:.1f}, so they are not normalized."
    elif skill == "feature_selection":
        s = [2 + n, 5 + n, 4 + n]
        if form == "calculate":
            stem = f"A univariate filter retains exactly the two highest-scoring features. Scores are A={s[0]}, B={s[1]}, C={s[2]}. Which feature is excluded?"
            key = "A" if s[0] < s[2] else "C"
            wrong = {
                "B": "B has the highest score and is retained.",
                "A"
                if key == "C"
                else "C": "This is the other lower-scoring feature; compare all three scores before dropping one.",
                "none; retain all three": "The rule keeps exactly two, so one feature must be excluded.",
            }
            sol = f"The scores rank B ({s[1]}) first, C ({s[2]}) second, and A ({s[0]}) third; exclude A."
        elif form == "select":
            stem = f"A filter retains features whose score is at least {s[1]}. Given A={s[0]}, B={s[1]}, C={s[2]}, how many remain?"
            key = str(sum(x >= s[1] for x in s))
            wrong = {
                "1": "This drops a feature tied at the inclusive threshold.",
                "3": "This includes a feature below the stated cutoff.",
                "0": "This discards features that meet or exceed the cutoff.",
            }
            wrong.pop(key, None)
            wrong.setdefault("4", "This exceeds the three available features.")
            sol = f"Applying the inclusive cutoff {s[1]} to {s} retains {key} features."
        elif form == "counterfactual":
            stem = f"A wrapper currently selects A with validation score {70 + n}. Adding B changes that score to {73 + n}; adding C changes it to {71 + n}. Under greedy forward selection, which feature is added next?"
            key = "B"
            wrong = {
                "A": "A is already selected; compare the candidate additions, not the current subset.",
                "C": "C improves the score by 1, while B improves it by 3.",
                "both B and C": "Greedy forward selection adds one best candidate per step.",
            }
            sol = f"B improves the current score by 3 points and C by 1, so the greedy step adds B."
        else:
            stem = f"A team repeatedly chooses among {2 + n} candidate features after checking final test performance. Which flaw does this create?"
            key = "test-set information leaks into feature selection"
            wrong = {
                "the feature count becomes fixed": "Fixing the number of features does not remove information leakage.",
                "the filter scores become unbiased": "Repeatedly using test results adapts selection to the test set, biasing its score.",
                "training data are no longer needed": "Feature selection still needs training data to fit or score candidate features.",
            }
            sol = "Repeated decisions based on test performance tune the selected features to that test set, so its score no longer estimates untouched generalization."
    elif skill == "decision_tree_id3":
        p = 1 + n % 3
        # Parent has eight examples: 2p positives and 8-2p negatives.
        parent = (2 * p, 8 - 2 * p)
        imp = _entropy(parent)
        if form == "calculate":
            stem = f"An ID3 node has {2 * p} positive and {8 - 2 * p} negative examples. A split makes two pure nonempty children. What is the information gain (bits, to three decimals)?"
            key = f"{imp:.3f}"
            wrong = {
                "0.000": "Zero gain would leave child entropy equal to parent entropy; pure children have zero entropy.",
                f"{imp / 2:.3f}": "This halves the gain without justification; gain is parent entropy minus weighted child entropy.",
                "0.750": "This assumes a fixed gain; gain equals the actual parent entropy, which depends on the class counts.",
            }
            sol = f"Parent entropy is −Σpᵢlog₂pᵢ = {imp:.3f} bits. Both pure children have entropy 0, so weighted child entropy is 0 and gain is {key}."
        elif form == "select":
            stem = f"Eight examples have labels {2 * p} positive and {8 - 2 * p} negative. Candidate X isolates one positive in a pure child and leaves {2 * p - 1} positive and {8 - 2 * p} negative together; candidate Y splits into two four-example children, each with {p} positive and {4 - p} negative. Which candidate has greater information gain?"
            hx = _entropy((2 * p - 1, 8 - 2 * p))
            gx = imp - (7 / 8) * hx
            key = "X" if gx > 0 else "Y"
            wrong = {
                "Y": "Y preserves the parent class proportions in both children, giving zero gain.",
                "X": "X isolates a pure child and therefore reduces weighted entropy.",
                "tie": "X isolates one pure example, whereas Y preserves the parent proportions.",
                "cannot determine": "The child counts and parent counts are specified, so both weighted entropies can be compared.",
            }
            wrong.pop(key)
            sol = f"Y's two children each reproduce the parent's class proportions, so its gain is zero. X has weighted child entropy (7/8)×{hx:.3f}, below parent entropy {imp:.3f}; hence X has greater gain."
        elif form == "counterfactual":
            stem = f"An ID3 split has parent counts ({2 * p} positive, {8 - 2 * p} negative). If every label in the dataset is renamed by swapping positive and negative, what happens to the information gain of every candidate split?"
            key = "it stays the same"
            wrong = {
                "it changes sign": "Entropy is unchanged by swapping class proportions, and gain is a difference of entropies.",
                "it becomes zero": "Renaming labels does not change how a split partitions examples.",
                "it doubles": "Both parent and child entropies remain the same after a class-name swap.",
            }
            sol = "The swap maps each class proportion p to 1−p; binary entropy is symmetric, so parent and child entropies and their difference are unchanged."
        else:
            xh = 0.35 + 0.01 * n
            yh = 0.65 + 0.01 * n
            stem = f"At one ID3 parent, candidate split X has weighted child entropy {xh:.2f} bits and candidate Y has {yh:.2f} bits. Which split has larger information gain?"
            key = "X"
            wrong = {
                "Y": "At a shared parent entropy, lower weighted child entropy means larger gain.",
                "they tie": "The child entropies differ, so the gains differ.",
                "cannot compare without sample count": "The weighted child entropies are already given; subtract each from the same parent entropy.",
            }
            sol = f"Gain equals parent entropy minus weighted child entropy. Since both share a parent, {xh:.2f} yields greater gain than {yh:.2f}."
    elif skill == "train_test_split_cv":
        k = 3 + n % 3
        per = 4 + n
        total = k * per
        if form == "calculate":
            stem = f"A {k}-fold cross-validation run uses {total} examples evenly. How many examples are in each held-out fold?"
            key = str(per)
            wrong = {
                str(total): "This is the full dataset size, not one fold.",
                str(k): "This is the number of folds, not examples per fold.",
                str(per + 1): f"Dividing {total} by {k} gives {per}, with no remainder.",
            }
            sol = f"Equal folds contain {total}/{k} = {per} examples apiece; every example is held out once."
        elif form == "select":
            stem = f"In one round of {k}-fold CV on {total} examples, one fold is validation and all other folds train the model. How many examples train it?"
            key = str(total - per)
            wrong = {
                str(per): "That is the held-out validation fold size.",
                str(total): "This incorrectly includes the validation fold in training.",
                str(total - k): "Subtract the size of the held-out fold ({per}), not the number of folds.",
            }
            sol = f"The held-out fold has {per}; the other {k - 1} folds provide {total - per} training examples."
        elif form == "counterfactual":
            stem = f"A researcher chooses the best of {2 + n % 4} hyperparameter settings by comparing their {k}-fold CV scores. Which data provide an unbiased final score after this choice?"
            key = "a separate test set used once after selection"
            wrong = {
                "the best-scoring CV fold": "Selecting by these scores makes the reported CV result optimistic.",
                "the training fold from the winning run": "Training data were used to fit that run and do not provide held-out evaluation.",
                "the same CV score used for selection": "Reusing the selection score as final evaluation leaks model-selection information.",
            }
            sol = "Use an untouched test set once after choosing hyperparameters; the CV results already influenced the choice."
        else:
            stem = f"A scaler is fitted on all {total} examples before {k}-fold cross-validation. What is the problem?"
            key = "validation-fold statistics leak into preprocessing"
            wrong = {
                "folds become unequal": "Fitting a scaler does not change fold membership.",
                "the model sees fewer features": "Scaling changes values, not the number of features.",
                "cross-validation becomes stratified": "Scaling does not preserve class proportions by itself.",
            }
            sol = "Statistics computed on all rows include each round's held-out fold. Fit preprocessing only on that round's training partition, then transform validation."
    elif skill == "cnn_intro":
        h, w = 7 + n, 8 + n
        f = 2 + n % 3
        if form == "calculate":
            stem = f"A valid convolution uses {f} filters of size 3×3, stride 1, and no padding on a {h}×{w} single-channel image. How many output activations are produced across all filters?"
            key = str((h - 2) * (w - 2) * f)
            wrong = {
                str(
                    h * w * f
                ): "This keeps the input spatial size and ignores the two-pixel reduction from a valid 3×3 kernel.",
                str((h - 2) * (w - 2)): "This counts one filter's map but omits the other filters.",
                str(
                    (h - 3) * (w - 3) * f
                ): "For stride 1 valid convolution, output size is input−kernel+1, not input−kernel.",
            }
            sol = f"Each map is ({h}−3+1)×({w}−3+1) = {h - 2}×{w - 2}. Multiply by {f} filters: {key} activations."
        elif form == "select":
            stem = f"A convolution maps {h}×{w} inputs with {f} channels to 5 output channels using one 3×3 kernel per input–output channel pair and one bias per output channel. How many learned parameters?"
            key = str(3 * 3 * f * 5 + 5)
            wrong = {
                str(3 * 3 * f): "This counts one output channel and omits the other four and their biases.",
                str(3 * 3 * 5 + 5): "Each output filter has a separate kernel for every input channel.",
                str((h - 2) * (w - 2) * 5): "This counts activations, not shared kernel weights and biases.",
            }
            sol = f"Each of 5 filters has 3×3×{f} weights and one bias: 5×(9×{f}+1) = {key}."
        elif form == "counterfactual":
            stem = f"A convolution's input width changes from {w} to {w + 2}, with stride 1, no padding, and all other dimensions unchanged. How does the valid-convolution output width change?"
            key = "increases by 2"
            wrong = {
                "stays the same": "With fixed kernel and stride, increasing input width increases valid output width equally.",
                "increases by 1": "Stride is 1, so two extra input columns add two output positions.",
                "decreases by 2": "A larger input cannot reduce valid output width when other parameters stay fixed.",
            }
            sol = "For stride 1 and fixed kernel, output width is input width−kernel width+1. Adding two input columns adds two output columns."
        else:
            stem = f"A CNN scans a {h}×{w} image for a horizontal edge pattern. Why can the same filter detect that pattern at different positions without separate weights for each position?"
            key = "the same local kernel weights are shared across positions"
            wrong = {
                "each pixel has an independent dense connection": "That is a dense-layer description and would require many more position-specific weights.",
                "pooling assigns a new kernel at each position": "Pooling aggregates activations; it does not create convolution kernels.",
                "padding copies learned weights": "Padding sets boundary values and does not explain parameter sharing.",
            }
            sol = "Convolution slides the same learned kernel over local receptive fields, so its weights are reused at every spatial position."
    else:  # softmax_multiclass
        z = [n + 1, n + 3, n]
        expz = [math.exp(v - max(z)) for v in z]
        probs = [v / sum(expz) for v in expz]
        arg = max(range(3), key=lambda i: z[i])
        if form == "calculate":
            stem = f"A three-class classifier produces logits {z}. What is the softmax probability for class 2, rounded to three decimals?"
            key = f"{probs[1]:.3f}"
            wrong = {
                f"{probs[0]:.3f}": "This is class 1's probability, not class 2's.",
                f"{probs[2]:.3f}": "This is class 3's probability, not class 2's.",
                "1.000": "Softmax assigns probability one only in a limiting infinite logit gap, not these finite logits.",
            }
            sol = f"Subtract max logit {max(z)}: exponentials are {expz}. Class 2's share is its exponential divided by their sum, {key}."
        elif form == "select":
            stem = f"Given logits {z} for classes 1, 2, and 3, which class does softmax predict?"
            key = f"class {arg + 1}"
            wrong = {
                f"class {(arg + 1) % 3 + 1}": "This class has a lower logit; softmax preserves logit order.",
                f"class {(arg + 2) % 3 + 1}": "This class has a lower logit; softmax preserves logit order.",
                "all classes tie": "The logits are not equal, so their softmax probabilities are not equal.",
            }
            sol = f"The maximum logit is {z[arg]} at class {arg + 1}. Since exponentiation is increasing and the denominator is shared, that class has the largest probability."
        elif form == "counterfactual":
            stem = (
                f"For logits {z}, add 5 to every logit before applying softmax. What happens to the probability vector?"
            )
            key = "it is unchanged"
            wrong = {
                "it shifts probability toward class 1": "A shared additive constant multiplies all exponentials equally and cancels.",
                "it becomes uniform": "Uniform probabilities require equal logits; their differences did not change.",
                "each probability increases by 5": "Probabilities are normalized and cannot increase by an additive logit amount.",
            }
            sol = "exp(zᵢ+5)=exp(5)exp(zᵢ); the common factor cancels from numerator and denominator for every class."
        else:
            stem = f"For logits {z} and true class 2, what is the cross-entropy loss rounded to three decimals?"
            key = f"{-math.log(probs[1]):.3f}"
            wrong = {
                f"{1 - probs[1]:.3f}": "This is one-minus-probability error, not negative log likelihood.",
                f"{probs[1]:.3f}": "Cross-entropy applies a negative logarithm to the true-class probability.",
                "0.000": "Loss is zero only when the true-class probability is one.",
            }
            sol = f"For a one-hot target, cross-entropy is −ln(p_true). Class 2 has probability {probs[1]:.3f}, so loss is {key}."
    return stem, key, wrong, sol


def generate(seed: int = 0) -> dict[str, list[dict]]:
    if not isinstance(seed, int):
        raise TypeError("seed must be an integer")
    groups = {"cs": []}
    for skill in SKILLS:
        course, source_ids = ANCHORS[skill]
        for fi, form in enumerate(FORMS):
            for variant in range(3):
                n = (seed + fi + variant) % 3
                stem, key, wrong, solution = _case(skill, form, n)
                distractors = list(wrong)
                if len(distractors) != 3 or len(set([key, *distractors])) != 4:
                    raise ValueError(f"invalid choices for {skill}/{form}/{n}")
                options = [key, *distractors]
                random.Random(f"scale-ml-v1:{seed}:{skill}:{form}:{variant}").shuffle(options)
                groups["cs"].append(
                    {
                        "id": f"g_scale_ml_s{seed}_{skill}_{form}_{variant + 1:02d}",
                        "format": "mcq",
                        "question_text": stem,
                        "options": options,
                        "answer": "ABCD"[options.index(key)],
                        "solution": solution,
                        "distractor_reasons": [
                            "Correct: " + solution,
                            *[wrong[option] for option in options if option != key],
                        ],
                        "reasoning_form": f"{skill}__{form}",
                        "tests": [{"skill": skill, "w": 1.0}],
                        "provenance": {
                            "kind": "original_eval_only",
                            "reference": f"PRD v2 04f §2-4; course {course}; graph cs; anchors {','.join(source_ids) or 'skill ID in kg/cs'}",
                            "skill": skill,
                            "seed": seed,
                            "variant": variant,
                        },
                        "needs_figure": False,
                    }
                )
    return groups
