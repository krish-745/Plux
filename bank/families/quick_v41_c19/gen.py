"""Numeric quick checks for bank v41 chunk C19."""

from bank.common import PARTS, write_items


FAMILY = "quick_v41_c19"


def _requested_places(prompt):
    if "rounded to 3 places" in prompt or "rounded to 3 decimal places" in prompt or "three decimal places" in prompt:
        return 3
    return 0


def _rows():
    rows = []

    # Metrics: round only the final ratio to three decimal places.
    skill = "x_ml_system_design_round_metrics"
    for tp, fp, fn in ((36, 9, 15), (42, 18, 8), (28, 12, 32)):
        precision = tp / (tp + fp)
        recall = tp / (tp + fn)
        result = 2 * precision * recall / (precision + recall)
        checked = 2 * tp / (2 * tp + fp + fn)
        rows.append((skill,
            f"A binary classifier has TP={tp}, FP={fp}, and FN={fn}. Compute its F1 score as a decimal rounded to 3 places. Use the displayed counts exactly; no threshold ties are involved.",
            f"Precision = {tp}/({tp}+{fp}) = {precision:.6f}; recall = {tp}/({tp}+{fn}) = {recall:.6f}. The harmonic mean is 2({precision:.6f})({recall:.6f})/({precision:.6f}+{recall:.6f}) = {result:.6f}, which rounds to {result:.3f}.",
            result, checked,
            "Compute precision and recall from their separate denominators.",
            "Combine the two ratios with the harmonic-mean formula; round only the final value."))

    # MLE/MAP: each posterior has an interior beta-density mode (a,b > 1).
    skill = "x_mle_map"
    for alpha, beta, successes, failures in ((3, 5, 7, 5), (4, 2, 6, 8), (2, 6, 9, 3)):
        a, b = alpha + successes, beta + failures
        result = (a - 1) / (a + b - 2)
        checked = (alpha + successes - 1) / (alpha + beta + successes + failures - 2)
        rows.append((skill,
            f"A Bernoulli parameter p has a Beta({alpha},{beta}) prior. The data contain {successes} successes and {failures} failures. Find the MAP estimate of p, rounded to 3 decimal places. The posterior mode is interior because both updated shape parameters exceed 1.",
            f"The posterior is Beta({a},{b}). Its interior mode is (a-1)/(a+b-2) = ({a}-1)/({a}+{b}-2) = {result:.6f}, so the estimate rounds to {result:.3f}. Boundary modes are not needed for these parameters.",
            result, checked,
            "Update both Beta shape parameters using the observed counts.",
            "For an interior Beta(a,b) mode, subtract one from each shape parameter before forming the ratio."))

    # Model choices: calculate dense-weight storage in binary MiB; ignore metadata.
    skill = "x_model_choices"
    for params, bits in ((12_000_000, 16), (7_500_000, 8), (3_200_000, 32)):
        result = params * bits / 8 / (1024 ** 2)
        checked = params / (1024 ** 2) * (bits / 8)
        rows.append((skill,
            f"A candidate model has {params:,} parameters stored at {bits} bits each. What is its weight storage in MiB, rounded to 3 decimal places? Use 1 MiB = 1,048,576 bytes and exclude metadata and activations.",
            f"Storage = {params:,} × {bits}/8 = {params * bits // 8:,} bytes. Dividing by 1,048,576 bytes per MiB gives {result:.6f} MiB, which rounds to {result:.3f} MiB. Only the final storage size is rounded.",
            result, checked,
            "Convert bits per parameter to bytes per parameter first.",
            "Divide the total bytes by 1,048,576; the MiB boundary is binary, not decimal."))

    # Overfitting: the requested generalization gap is test loss minus train loss.
    skill = "x_model_evaluation_overfitting"
    for train, test in ((0.18, 0.31), (0.24, 0.29), (0.42, 0.67)):
        result = test - train
        checked = (100 * test - 100 * train) / 100
        rows.append((skill,
            f"A model's mean training loss is {train:.2f} and its mean test loss is {test:.2f}. Compute the generalization gap (test loss minus training loss), rounded to 3 decimal places. Treat both supplied losses as exact decimals.",
            f"Generalization gap = test loss − training loss = {test:.2f} − {train:.2f} = {result:.3f}. A positive gap means test loss is higher; retain the stated subtraction order.",
            result, checked,
            "Keep the test and training roles in the requested order.",
            "Subtract training loss from test loss, then round the difference to three places."))

    # Monitoring: alert when the inclusive threshold is met or exceeded.
    skill = "x_model_performance_monitoring"
    for baseline, recent in ((0.940, 0.903), (0.875, 0.840), (0.990, 0.972)):
        drop = baseline - recent
        threshold = 0.020
        result = int(drop >= threshold)
        checked = int(not (drop < threshold))
        rows.append((skill,
            f"Baseline accuracy is {baseline:.3f}; the latest window accuracy is {recent:.3f}. A monitoring alert fires when the absolute drop is at least 0.020. Return 1.000 for an alert and 0.000 otherwise, to three decimal places; equality counts as an alert.",
            f"Drop = {baseline:.3f} − {recent:.3f} = {drop:.3f}. Since {drop:.3f} {'meets' if drop >= threshold else 'is below'} the inclusive 0.020 threshold, the alert value is {result}.",
            result, checked,
            "Find baseline minus latest accuracy before comparing with the threshold.",
            "The boundary is inclusive: a drop exactly equal to 0.020 would alert."))

    # Registry: count retained artifact bytes, including the endpoints in the range.
    skill = "x_model_registry"
    for versions, mib in ((6, 128), (9, 75), (4, 256)):
        result = versions * mib
        checked = sum(mib for _ in range(versions))
        rows.append((skill,
            f"A model registry retains {versions} versions, each with an artifact of {mib} MiB. How many MiB are retained in total? Count every listed version, including the oldest and newest, and ignore metadata.",
            f"Each version contributes {mib} MiB, so total retained storage is {versions} × {mib} = {result} MiB. Both endpoints are included; no version is excluded from the count.",
            result, checked,
            "Multiply the per-version artifact size by the retained version count.",
            "The version count includes both oldest and newest artifacts."))

    # Security: empirical attack success rate over the stated trials.
    skill = "x_model_security"
    for successes, trials in ((3, 240), (7, 350), (11, 500)):
        result = 100 * successes / trials
        checked = 100 / (trials / successes)
        rows.append((skill,
            f"In a controlled red-team evaluation, {successes} of {trials} attack attempts succeeded. What percentage succeeded, rounded to 3 decimal places? Count attempts as the denominator and report a percentage from 0 to 100.",
            f"Success rate = ({successes}/{trials}) × 100 = {result:.6f}%. The percentage rounds to {result:.3f}%; the denominator is all {trials} attempts, including failures.",
            result, checked,
            "Divide successful attempts by all attempted attacks.",
            "Multiply the resulting fraction by 100 for a percentage; do not use only failed attempts as the denominator."))

    # ONNX: output tensor element count from a concrete NCHW convolution shape.
    skill = "x_model_serving_onnx"
    for batch, channels, height, width in ((1, 32, 14, 14), (4, 64, 7, 7), (2, 128, 4, 4)):
        result = batch * channels * height * width
        checked = sum(channels * height * width for _ in range(batch))
        rows.append((skill,
            f"An ONNX model output tensor has shape [{batch}, {channels}, {height}, {width}] in NCHW order. How many scalar elements does it contain? Count every batch and spatial position; dimensions are inclusive sizes, not endpoint indices.",
            f"Element count = {batch} × {channels} × {height} × {width} = {result}. The batch dimension contributes {batch} identical per-example tensors, so all elements are included.",
            result, checked,
            "Multiply all four tensor dimensions.",
            "The shape entries are dimension sizes; include the full batch dimension."))

    return rows


def generate():
    items = []
    for index, (skill, prompt, work, result, checked, nudge, step) in enumerate(_rows(), 1):
        if abs(float(result) - float(checked)) > 1e-12:
            raise ValueError(f"independent calculation mismatch for {skill}, item {index}")
        places = _requested_places(prompt)
        decimal = places > 0
        answer = f"{float(result):.{places}f}" if decimal else str(int(result))
        if places and "rounded to 3 places" not in prompt and "rounded to 3 decimal places" not in prompt:
            prompt += " Enter the answer as a decimal rounded to 3 places."
        parts = dict(zip(PARTS, (2, 2, 1, 1), strict=True))
        items.append({
            "id": f"g_{FAMILY}_{skill}_{index:02d}",
            "family": FAMILY,
            "question_text": prompt,
            "source_kind": "generated",
            "needs_figure": False,
            "checked_by": "primary calculation + independent recomputation",
            "key_receipt": {"method": "independent recomputation", "value": answer},
            "solution": work,
            "hint": {"nudge": nudge, "step": step},
            "tests": [{"skill": skill, "w": 1.0}],
            "difficulty_parts": parts,
            "difficulty_raw": sum(parts.values()),
            "format": "numeric",
            "answer": answer,
            "answer_value": float(answer),
            "tolerance": 0.0005 if decimal else 0,
        })
    return items


if __name__ == "__main__":
    write_items(FAMILY, generate())
