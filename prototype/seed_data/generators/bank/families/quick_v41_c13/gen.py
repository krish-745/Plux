"""Numeric quick checks for v41 chunk C13."""

from fractions import Fraction
import json

from bank.common import OUT


FAMILY = "quick_v41_c13"


def _record(unit, suffix, stem, result, checked, method, solution, nudge, step, places=0):
    allowed = 0 if not places else 0.5 * 10 ** -places
    if abs(float(result) - float(checked)) > allowed:
        raise ValueError(f"{unit}/{suffix}: builder and independent check disagree")
    if places:
        answer = f"{float(result):.{places}f}"
        stem += f" Enter the answer as a decimal rounded to {places} places."
        tolerance = 0.5 * 10 ** -places
    else:
        answer = str(int(result))
        tolerance = 0
    item = {
        "id": f"g_{FAMILY}_{unit}_{suffix}",
        "family": FAMILY,
        "question_text": stem,
        "source_kind": "generated",
        "needs_figure": False,
        "format": "numeric",
        "answer": answer,
        "answer_value": float(answer),
        "tolerance": tolerance,
        "checked_by": method,
        "key_receipt": {"method": method, "value": str(checked)},
        "solution": f"{solution} The result is {result}.",
        "hint": {"nudge": nudge, "step": f"{solution.split(' The result is', 1)[0]} Use that computed quantity as the answer."},
        "tests": [{"skill": unit, "w": 1.0}],
        "difficulty_parts": {"concepts": 2, "length": 2, "insight": 1, "calculation": 1},
        "difficulty_raw": 6,
    }
    CASES.append((item, result, checked, places))
    return item


CASES = []


def _sum(values):
    total = values[0]
    for value in values[1:]:
        total += value
    return total


def lime():
    unit = "x_explainability_lime"
    records = [(0.40, [0.20, -0.10, 0.05]), (0.25, [-0.05, 0.30, 0.10]),
               (0.60, [-0.20, -0.15, 0.10])]
    items = []
    for i, (base, contributions) in enumerate(records, 1):
        result = base + sum(contributions)
        checked = _sum([base, *contributions])
        items.append(_record(unit, f"{i:02d}",
            f"A LIME local surrogate predicts from base value {base} and feature contributions {contributions}. What is its prediction?",
            result, checked, "sequential accumulation of base value and local feature contributions",
            f"Add the local contributions {contributions} to the base value {base}.",
            "A local surrogate prediction is its base value plus its signed feature contributions.", "Sum the signed contributions before adding the base value.", 4))
    return items


def shap():
    unit = "x_explainability_shap"
    records = [(0.50, [0.12, -0.08, 0.16]), (0.30, [-0.10, 0.22, 0.04]),
               (0.70, [-0.15, -0.05, 0.20])]
    items = []
    for i, (base, values) in enumerate(records, 1):
        result = base + sum(values)
        checked = _sum([base, *values])
        items.append(_record(unit, f"{i:02d}",
            f"A model has expected-value baseline {base} and SHAP values {values}. What prediction is reconstructed by the additive explanation?",
            result, checked, "sequential accumulation of baseline and SHAP values",
            f"The SHAP reconstruction adds {values} to baseline {base}.",
            "SHAP values add to the expected-value baseline to reconstruct the prediction.", "Keep negative SHAP values negative, then add every value once.", 4))
    return items


def feature_pipeline():
    unit = "x_feature_pipeline"
    batches = [
        [(18, False), (24, False), (41, False), (35, True), (29, False)],
        [(22, False), (31, True), (19, False), (44, False), (27, False), (38, True)],
        [(16, False), (33, False), (28, True), (25, False), (47, False), (30, False)],
    ]
    items = []
    for i, rows in enumerate(batches, 1):
        # The pipeline keeps complete rows with age at most 30 days.
        result = sum(not missing and age <= 30 for age, missing in rows)
        kept = []
        for index, (age, missing) in enumerate(rows):
            if not missing and age <= 30:
                kept.append(index)
        checked = len(kept)
        items.append(_record(unit, f"{i:02d}",
            f"A feature pipeline retains a row only when its value is present and its age is at most 30 days. For rows (age in days, missing) {rows}, how many rows remain?",
            result, checked, "independent enumeration of rows passing both pipeline predicates",
            "Filter out rows with missing values or age greater than 30 days, then count the retained rows.",
            "A row must pass both checks: present value and age no greater than 30.", "Count rows satisfying both conditions; do not count rejected rows.", 0))
    return items


def feast():
    unit = "x_feature_stores_feast"
    records = [([2, 5, 9, 12, 18], 10), ([1, 7, 8, 11, 15, 20], 8),
               ([3, 4, 10, 13, 16, 19], 12)]
    items = []
    for i, (ages, ttl) in enumerate(records, 1):
        result = sum(age > ttl for age in ages)
        stale = [age for age in ages if age > ttl]
        checked = len(stale)
        items.append(_record(unit, f"{i:02d}",
            f"A Feast feature view has TTL {ttl} hours. Entity ages in hours are {ages}. How many entity values are stale (age strictly greater than the TTL)?",
            result, checked, "enumeration of entity ages strictly greater than the TTL",
            f"Compare each age in {ages} with the {ttl}-hour TTL; stale values are strictly older.",
            "An age equal to the TTL is still within the freshness limit.", "Count only ages greater than the TTL.", 0))
    return items


def dpo():
    unit = "x_fine_tuning_dpo"
    records = [((Fraction(4, 5), Fraction(1, 5)), (Fraction(3, 5), Fraction(3, 10))),
               ((Fraction(3, 4), Fraction(1, 4)), (Fraction(1, 2), Fraction(1, 4))),
               ((Fraction(7, 10), Fraction(1, 5)), (Fraction(2, 5), Fraction(2, 5)))]
    items = []
    for i, (policy, reference) in enumerate(records, 1):
        pw, pl = policy
        rw, rl = reference
        result = (pw / pl) / (rw / rl)
        checked = (pw * rl) / (pl * rw)
        items.append(_record(unit, f"{i:02d}",
            f"For one DPO preference pair, policy probabilities (preferred, rejected) are {tuple(map(str, policy))} and reference probabilities are {tuple(map(str, reference))}. What is the policy-to-reference ratio of preferred-versus-rejected odds?",
            result, checked, "cross-multiplication of policy and reference preference odds",
            "Compute preferred/rejected odds under the policy, then divide by the same odds under the reference.",
            "The DPO odds comparison is (policy preferred / policy rejected) divided by (reference preferred / reference rejected).",
            "Multiply by the reciprocal reference odds; simplify the exact fraction before rounding.", 4))
    return items


def rlhf():
    unit = "x_fine_tuning_rlhf"
    records = [([0.72, 0.91, 1.08, 1.24, 1.31], 0.2),
               ([0.75, 0.80, 1.19, 1.21, 1.05, 1.26], 0.2),
               ([0.63, 0.88, 1.20, 1.22, 1.18, 1.35], 0.2)]
    items = []
    for i, (ratios, epsilon) in enumerate(records, 1):
        low, high = 1 - epsilon, 1 + epsilon
        result = sum(ratio < low or ratio > high for ratio in ratios)
        checked = len([ratio for ratio in ratios if not low <= ratio <= high])
        items.append(_record(unit, f"{i:02d}",
            f"In an RLHF PPO update, token probability ratios are {ratios} and the clipping interval is [1 - {epsilon}, 1 + {epsilon}]. How many ratios fall outside the interval?",
            result, checked, "enumeration of ratios outside the inclusive PPO clipping bounds",
            f"The interval is [{low}, {high}]; count ratios below or above its endpoints.",
            "Values exactly on either endpoint are inside the clipping interval.", "Count strict violations at the lower or upper bound.", 0))
    return items


def sft():
    unit = "x_fine_tuning_sft"
    batches = [([(0.8, False), (1.2, False), (0.5, True), (1.0, False)], 3),
               ([(0.6, False), (1.4, False), (0.9, False), (1.1, True)], 3),
               ([(1.5, False), (0.7, True), (0.9, False), (1.3, False), (0.8, False)], 4)]
    items = []
    for i, (tokens, count) in enumerate(batches, 1):
        losses = [loss for loss, masked in tokens if not masked]
        result = sum(losses) / count
        total = 0.0
        used = 0
        for loss, masked in tokens:
            if not masked:
                total += loss
                used += 1
        checked = total / used
        items.append(_record(unit, f"{i:02d}",
            f"An SFT example has token losses and mask flags {tokens}; masked tokens are excluded. What is the mean loss over unmasked tokens?",
            result, checked, "sequential accumulation of unmasked losses divided by their count",
            f"Exclude masked token losses and average the remaining losses {losses}.",
            "The training loss averages only unmasked target tokens.", "Add the included losses and divide by the number of included tokens.", 4))
    return items


def fraud():
    unit = "x_fraud_detection"
    # Each label is (actual fraud, predicted fraud).
    batches = [[(1, 1), (1, 1), (1, 0), (0, 1), (0, 0)],
               [(1, 1), (1, 0), (0, 1), (0, 0), (0, 1), (1, 1)],
               [(1, 1), (1, 1), (0, 1), (0, 0), (0, 0), (1, 0), (0, 1)]]
    items = []
    for i, rows in enumerate(batches, 1):
        tp = sum(actual == predicted == 1 for actual, predicted in rows)
        fp = sum(actual == 0 and predicted == 1 for actual, predicted in rows)
        result = Fraction(tp, tp + fp)
        predictions = [predicted for _, predicted in rows]
        labels = [actual for actual, _ in rows]
        checked = Fraction(sum(a == p == 1 for a, p in zip(labels, predictions)),
                           sum(p == 1 for p in predictions))
        items.append(_record(unit, f"{i:02d}",
            f"A fraud detector has (actual fraud, predicted fraud) rows {rows}. What is precision, TP / (TP + FP), rounded to 4 decimal places?",
            result, checked, "enumeration of predicted positives and true positives from label rows",
            f"Count true positives and false positives in {rows}, then divide TP by all predicted fraud cases.",
            "Precision uses predicted positives as its denominator.", "Count predicted frauds, then divide the true fraud predictions by that count.", 4))
    return items


def generate():
    CASES.clear()
    items = []
    for builder in (lime, shap, feature_pipeline, feast, dpo, rlhf, sft, fraud):
        items.extend(builder())
    if len(items) != 24:
        raise ValueError(f"expected 24 checks, found {len(items)}")
    return items


if __name__ == "__main__":
    output = OUT / f"{FAMILY}.jsonl"
    output.parent.mkdir(parents=True, exist_ok=True)
    items = generate()
    output.write_text("".join(json.dumps(item, sort_keys=True) + "\n" for item in items))
    print(f"wrote {len(items)} items to {output}")
