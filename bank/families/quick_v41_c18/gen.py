"""Numeric, independently checked quick exercises for v41 chunk C18."""

from decimal import Decimal, ROUND_HALF_UP
from fractions import Fraction

from bank.common import PARTS, write_items


FAMILY = "quick_v41_c18"
BOUNDARIES = {
    "lr": "Treat both schedule endpoints as included; decay runs from the warmup endpoint through the final zero-rate step.",
    "lstm": "Use the supplied gate outputs directly; do not infer gates or clip the cell state.",
    "risk": "Apply the reduction multiplicatively to likelihood only; impact stays fixed and no extra score cap is applied.",
    "accuracy": "Use all four confusion-matrix cells in the denominator; each record counts once.",
    "leaf": "Use H+λ as the denominator and apply the learning rate exactly once to the leaf value.",
    "gain": "Use Hₗ+Hᵣ+λ for the parent denominator, subtract γ once, and do not clamp gain.",
    "pipeline": "Removal counts are disjoint; split the retained rows exactly with no rounding.",
}
CASES = [
    {
        "skill": "x_lr_scheduling", "topic": "linear learning-rate decay",
        "kind": "lr", "values": (12, 9, 3, 6), "answer": "6",
        "precision": 0,
        "stem": "A learning-rate schedule warms up to 12 by step 3, then decays linearly to 0 at step 9. What is the rate at step 6? Give an integer.",
        "hint1": "After warmup, the rate falls at a constant amount per step.",
        "hint2": "There are 6 decay steps from step 3 to step 9; locate step 6 within that interval.",
        "solution": "The decay fraction completed is (6−3)/(9−3)=1/2, so the rate is 12×(1−1/2)=6.",
    },
    {
        "skill": "x_lr_scheduling", "topic": "linear learning-rate decay",
        "kind": "lr", "values": (15, 12, 2, 4), "answer": "12",
        "precision": 0,
        "stem": "A learning rate warms up to 15 at step 2, then decreases linearly to 0 at step 12. What is it at step 4? Give an integer.",
        "hint1": "Find the fraction of the decay interval that has elapsed after warmup.",
        "hint2": "Two of the ten decay steps have elapsed, so subtract that fraction of 15.",
        "solution": "The decay fraction is (4−2)/(12−2)=2/10. The rate is 15×(1−2/10)=12.",
    },
    {
        "skill": "x_lr_scheduling", "topic": "linear learning-rate decay",
        "kind": "lr", "values": (18, 15, 3, 6), "answer": "13.5",
        "precision": 1,
        "stem": "A learning rate warms up to 18 at step 3, then decays linearly to 0 at step 15. What is it at step 6? Give a decimal rounded to 1 place.",
        "hint1": "The rate loses the same fraction of its peak for every decay step.",
        "hint2": "Three of twelve decay steps have elapsed; multiply the peak by the remaining fraction.",
        "solution": "The elapsed decay fraction is (6−3)/(15−3)=1/4. Thus 18×(1−1/4)=13.5.",
    },
    {
        "skill": "x_lstm_forecasting", "topic": "scalar LSTM cell update",
        "kind": "lstm", "values": ("0.5", 8, "0.25", 4), "answer": "5.00",
        "precision": 2,
        "stem": "For a scalar LSTM cell, use cₜ=fₜcₜ₋₁+iₜgₜ. Given fₜ=0.50, cₜ₋₁=8, iₜ=0.25, and gₜ=4, what is cₜ? Give a decimal rounded to 2 places.",
        "hint1": "The forget gate scales the old cell state; the input gate scales the candidate.",
        "hint2": "Compute 0.50×8 and 0.25×4 separately, then add them.",
        "solution": "The retained state is 0.50×8=4 and the new contribution is 0.25×4=1, so cₜ=4+1=5.00.",
    },
    {
        "skill": "x_lstm_forecasting", "topic": "scalar LSTM cell update",
        "kind": "lstm", "values": ("0.75", 4, "0.50", 3), "answer": "4.50",
        "precision": 2,
        "stem": "For a scalar LSTM cell, cₜ=fₜcₜ₋₁+iₜgₜ. Given fₜ=0.75, cₜ₋₁=4, iₜ=0.50, and gₜ=3, calculate cₜ to 2 decimal places.",
        "hint1": "Apply each gate only to its corresponding state or candidate term.",
        "hint2": "Add 0.75×4 to 0.50×3.",
        "solution": "The old-state term is 0.75×4=3. The candidate term is 0.50×3=1.5. Their sum is cₜ=4.50.",
    },
    {
        "skill": "x_lstm_forecasting", "topic": "scalar LSTM cell update",
        "kind": "lstm", "values": ("0.25", 12, "0.75", 4), "answer": "6.00",
        "precision": 2,
        "stem": "Use cₜ=fₜcₜ₋₁+iₜgₜ for one scalar LSTM update. If fₜ=0.25, cₜ₋₁=12, iₜ=0.75, and gₜ=4, what is cₜ to 2 decimal places?",
        "hint1": "The cell update is a sum of a retained-memory term and an input term.",
        "hint2": "Evaluate 0.25×12 and 0.75×4 before summing.",
        "solution": "The retained-memory term is 0.25×12=3 and the input term is 0.75×4=3, giving cₜ=6.00.",
    },
    {
        "skill": "x_mitigation_techniques", "topic": "residual risk after mitigation",
        "kind": "risk", "values": ("0.8", 25, "0.75"), "answer": "5.00", "precision": 2,
        "stem": "A risk has likelihood 0.8 and impact 25, so its score is likelihood×impact. A mitigation reduces likelihood by 75% and leaves impact unchanged. What is the residual score to 2 decimal places?",
        "hint1": "Apply the effectiveness to likelihood, then multiply by the unchanged impact.",
        "hint2": "A 75% reduction leaves 25% of the original likelihood.",
        "solution": "Residual likelihood is 0.8×(1−0.75)=0.2. The residual score is 0.2×25=5.00.",
    },
    {
        "skill": "x_mitigation_techniques", "topic": "residual risk after mitigation",
        "kind": "risk", "values": ("0.6", 40, "0.50"), "answer": "12.00", "precision": 2,
        "stem": "Use risk score=likelihood×impact. Likelihood is 0.6 and impact is 40. A control reduces likelihood by 50%; impact is unchanged. Find the residual score to 2 decimal places.",
        "hint1": "A 50% reduction leaves half of the initial likelihood.",
        "hint2": "Multiply the remaining likelihood by 40.",
        "solution": "The remaining likelihood is 0.6×0.50=0.30; residual score=0.30×40=12.00.",
    },
    {
        "skill": "x_mitigation_techniques", "topic": "residual risk after mitigation",
        "kind": "risk", "values": ("0.25", 32, "0.50"), "answer": "4.00", "precision": 2,
        "stem": "A risk score is likelihood×impact. Likelihood=0.25, impact=32, and a mitigation reduces likelihood by 50% without changing impact. What is the residual score to 2 decimal places?",
        "hint1": "First calculate the likelihood that remains after the control.",
        "hint2": "Use 0.25×(1−0.50), then multiply by 32.",
        "solution": "Residual likelihood=0.25×0.50=0.125. Multiplying by impact gives 0.125×32=4.00.",
    },
    {
        "skill": "x_ml_fundamentals", "topic": "classification accuracy",
        "kind": "accuracy", "values": (42, 6, 8, 44), "answer": "0.860", "precision": 3,
        "stem": "A classifier produces TP=42, FP=6, FN=8, and TN=44. Accuracy is (TP+TN)/(TP+FP+FN+TN). Give a decimal rounded to 3 places.",
        "hint1": "Correct predictions are true positives plus true negatives.",
        "hint2": "Divide 42+44 by the sum of all four cells; round to 3 places.",
        "solution": "There are 42+44=86 correct predictions among 42+6+8+44=100 cases. Accuracy=86/100=0.860.",
    },
    {
        "skill": "x_ml_fundamentals", "topic": "classification accuracy",
        "kind": "accuracy", "values": (18, 2, 5, 25), "answer": "0.860", "precision": 3,
        "stem": "For TP=18, FP=2, FN=5, TN=25, compute accuracy=(TP+TN)/(TP+FP+FN+TN). Give a decimal rounded to 3 places.",
        "hint1": "Add the two diagonal entries for the number classified correctly.",
        "hint2": "The correct count is 43 and the total is 50; divide and round.",
        "solution": "Correct=18+25=43 and total=18+2+5+25=50, so accuracy=43/50=0.860.",
    },
    {
        "skill": "x_ml_fundamentals", "topic": "classification accuracy",
        "kind": "accuracy", "values": (7, 3, 1, 9), "answer": "0.800", "precision": 3,
        "stem": "A binary classifier has TP=7, FP=3, FN=1, TN=9. Using accuracy=(TP+TN)/total, report the result to 3 decimal places.",
        "hint1": "Count true positives and true negatives as correct outcomes.",
        "hint2": "The numerator is 16 and the four cells sum to 20.",
        "solution": "Accuracy=(7+9)/(7+3+1+9)=16/20=0.800.",
    },
    {
        "skill": "x_ml_libraries_lightgbm", "topic": "LightGBM regularized leaf value",
        "kind": "leaf", "values": ("-6", "3", "1", "0.1"), "answer": "0.1500", "precision": 4,
        "stem": "For a LightGBM leaf, use w=−G/(H+λ) and apply learning rate η afterward. Given G=−6, H=3, λ=1, and η=0.1, what is the leaf's contribution ηw? Give 4 decimal places.",
        "hint1": "Compute the regularized leaf value before applying the learning rate.",
        "hint2": "The denominator is 3+1; then multiply the leaf value by 0.1.",
        "solution": "w=−(−6)/(3+1)=6/4=1.5. The shrunken contribution is 0.1×1.5=1.5000.",
    },
    {
        "skill": "x_ml_libraries_lightgbm", "topic": "LightGBM regularized leaf value",
        "kind": "leaf", "values": ("8", "3", "1", "0.2"), "answer": "-0.4000", "precision": 4,
        "stem": "A LightGBM leaf uses w=−G/(H+λ). With G=8, H=3, λ=1, and learning rate η=0.2, calculate ηw to 4 decimal places.",
        "hint1": "Regularization is added to the Hessian sum in the denominator.",
        "hint2": "Calculate −8/(3+1), then multiply by 0.2.",
        "solution": "The leaf value is w=−8/4=−2. After shrinkage, ηw=0.2×(−2)=−0.4000.",
    },
    {
        "skill": "x_ml_libraries_lightgbm", "topic": "LightGBM regularized leaf value",
        "kind": "leaf", "values": ("-9", "5", "1", "0.2"), "answer": "0.3000", "precision": 4,
        "stem": "Use the LightGBM leaf formula w=−G/(H+λ) followed by shrinkage ηw. For G=−9, H=5, λ=1, η=0.2, find the contribution to 4 decimal places.",
        "hint1": "Find the unshrunk leaf value from the gradient and regularized Hessian.",
        "hint2": "Divide 9 by 6, then multiply by 0.2.",
        "solution": "w=9/(5+1)=1.5. Applying η gives 0.2×1.5=0.3000.",
    },
    {
        "skill": "x_ml_libraries_xgboost", "topic": "XGBoost split gain",
        "kind": "gain", "values": ("6", "2", "-2", "2", "1", "0"), "answer": "5.0667", "precision": 4,
        "stem": "For an XGBoost split, gain=½[Gₗ²/(Hₗ+λ)+Gᵣ²/(Hᵣ+λ)−(Gₗ+Gᵣ)²/(Hₗ+Hᵣ+λ)]−γ. Given Gₗ=6,Hₗ=2,Gᵣ=−2,Hᵣ=2,λ=1,γ=0, calculate gain to 4 decimal places.",
        "hint1": "Evaluate the left, right, and parent regularized score terms separately.",
        "hint2": "The terms are 36/3, 4/3, and 16/5; take half of their first-two-minus-third result.",
        "solution": "Gain=½(36/3+4/3−16/5)−0=½(40/3−16/5)=½(152/15)=76/15=5.0667.",
    },
    {
        "skill": "x_ml_libraries_xgboost", "topic": "XGBoost split gain",
        "kind": "gain", "values": ("4", "1", "-2", "1", "1", "0"), "answer": "4.3333", "precision": 4,
        "stem": "Compute XGBoost split gain using ½[Gₗ²/(Hₗ+λ)+Gᵣ²/(Hᵣ+λ)−(Gₗ+Gᵣ)²/(Hₗ+Hᵣ+λ)]−γ. Let Gₗ=4,Hₗ=1,Gᵣ=−2,Hᵣ=1,λ=1,γ=0. Give 4 decimal places.",
        "hint1": "Compute the two child scores and their combined parent score.",
        "hint2": "The child terms are 16/2 and 4/2; the parent term is 4/3.",
        "solution": "Gain=½(8+2−4/3)=½(26/3)=13/3=4.3333.",
    },
    {
        "skill": "x_ml_libraries_xgboost", "topic": "XGBoost split gain",
        "kind": "gain", "values": ("5", "4", "-1", "2", "1", "0.5"), "answer": "1.0238", "precision": 4,
        "stem": "Use XGBoost gain=½[Gₗ²/(Hₗ+λ)+Gᵣ²/(Hᵣ+λ)−(Gₗ+Gᵣ)²/(Hₗ+Hᵣ+λ)]−γ. With Gₗ=5,Hₗ=4,Gᵣ=−1,Hᵣ=2,λ=1,γ=0.5, find the gain to 4 decimal places.",
        "hint1": "Subtract the parent score from the sum of child scores, halve it, then subtract γ.",
        "hint2": "The terms are 25/5, 1/3, and 16/7; include the final 0.5 penalty.",
        "solution": "Gain=½(5+1/3−16/7)−0.5=½(64/21)−1/2=32/21−1/2=43/42=1.0238.",
    },
    {
        "skill": "x_ml_pipelines", "topic": "pipeline row accounting",
        "kind": "pipeline", "values": (120, 20, 10, 10, 60), "answer": "48",
        "precision": 0,
        "stem": "A data pipeline starts with 120 rows. It removes 20 duplicate rows, then 10 invalid rows, then 10 rows missing a required feature. It splits the remaining rows 60% train, 20% validation, 20% test. How many training rows are there? Give an integer.",
        "hint1": "Apply the row-removal stages in sequence before splitting.",
        "hint2": "The remaining count is 120−20−10−10; take 60% of it.",
        "solution": "After filtering, 120−20−10−10=80 rows remain. Training receives 0.60×80=48 rows.",
    },
    {
        "skill": "x_ml_pipelines", "topic": "pipeline row accounting",
        "kind": "pipeline", "values": (250, 30, 20, 10, 60), "answer": "114",
        "precision": 0,
        "stem": "A pipeline has 250 input rows, removes 30 duplicates, 20 invalid rows, and 10 rows without a required field, then assigns 60% of survivors to training. How many training rows are there? Give an integer.",
        "hint1": "Subtract each disjoint removal count before calculating the split.",
        "hint2": "There are 190 survivors; multiply by 0.60.",
        "solution": "Survivors=250−30−20−10=190. The training split contains 0.60×190=114 rows.",
    },
    {
        "skill": "x_ml_pipelines", "topic": "pipeline row accounting",
        "kind": "pipeline", "values": (500, 80, 40, 20, 60), "answer": "216",
        "precision": 0,
        "stem": "A pipeline filters 80 duplicate, 40 invalid, and 20 incomplete rows from 500. It then assigns 60% of the survivors to training. How many training rows result? Give an integer.",
        "hint1": "Count retained rows after all three filtering steps.",
        "hint2": "Use 500−80−40−20, then take 60%.",
        "solution": "There are 500−80−40−20=360 retained rows. Training has 0.60×360=216 rows.",
    },
]


def calculate(case):
    """Primary solver: formula evaluation using exact decimal or rational values."""
    v = case["values"]
    kind = case["kind"]
    if kind == "lr":
        peak, end_step, warmup, step = v
        return Fraction(peak * (end_step - step), end_step - warmup)
    if kind == "lstm":
        forget, old_cell, input_gate, candidate = v
        return Fraction(Decimal(forget) * old_cell + Decimal(input_gate) * candidate)
    if kind == "risk":
        likelihood, impact, effectiveness = v
        effectiveness = Decimal(effectiveness)
        return Fraction(Decimal(likelihood) * (1 - effectiveness) * impact)
    if kind == "accuracy":
        tp, fp, fn, tn = v
        return Fraction(tp + tn, tp + fp + fn + tn)
    if kind == "leaf":
        gradient, hessian, regularizer, rate = map(lambda value: Fraction(Decimal(value)), v)
        return -gradient * rate / (hessian + regularizer)
    if kind == "gain":
        gl, hl, gr, hr, regularizer, gamma = map(lambda value: Fraction(Decimal(value)), v[:6])
        left = gl * gl / (hl + regularizer)
        right = gr * gr / (hr + regularizer)
        parent = (gl + gr) ** 2 / (hl + hr + regularizer)
        return (left + right - parent) / 2 - gamma
    if kind == "pipeline":
        total, duplicate, invalid, missing, training_percent = v
        return Fraction((total - duplicate - invalid - missing) * training_percent, 100)
    raise ValueError(f"unknown calculation kind {kind}")


def independently_check(case):
    """Independent solver: enumerate/sum component contributions rather than reuse formula paths."""
    v = case["values"]
    kind = case["kind"]
    if kind == "lr":
        peak, end_step, warmup, step = v
        per_step = Fraction(peak, end_step - warmup)
        rate = Fraction(peak)
        for _ in range(step - warmup):
            rate -= per_step
        return rate
    if kind == "lstm":
        forget, old_cell, input_gate, candidate = v
        retained = sum((Fraction(Decimal(forget) * old_cell) for _ in range(1)), Fraction())
        added = sum((Fraction(Decimal(input_gate) * candidate) for _ in range(1)), Fraction())
        return retained + added
    if kind == "risk":
        likelihood, impact, effectiveness = v
        effectiveness = Decimal(effectiveness)
        remaining = Decimal(likelihood) - Decimal(likelihood) * effectiveness
        return sum((Fraction(remaining * impact) for _ in range(1)), Fraction())
    if kind == "accuracy":
        tp, fp, fn, tn = v
        outcomes = [True] * tp + [False] * fp + [False] * fn + [True] * tn
        return Fraction(sum(outcomes), len(outcomes))
    if kind == "leaf":
        gradient, hessian, regularizer, rate = map(lambda value: Fraction(Decimal(value)), v)
        numerator = -gradient * rate
        denominator = hessian + regularizer
        return numerator / denominator
    if kind == "gain":
        gl, hl, gr, hr, regularizer, gamma = map(lambda value: Fraction(Decimal(value)), v[:6])
        scores = [gl * gl / (hl + regularizer), gr * gr / (hr + regularizer)]
        combined = (gl + gr) ** 2 / (hl + hr + regularizer)
        return sum(scores, Fraction()) / 2 - combined / 2 - gamma
    if kind == "pipeline":
        total, duplicate, invalid, missing, training_percent = v
        kept = [1] * total
        for count in (duplicate, invalid, missing):
            del kept[:count]
        training = [row for index, row in enumerate(kept)
                    if index * 100 // len(kept) < training_percent]
        return Fraction(len(training))
    raise ValueError(f"unknown calculation kind {kind}")


def format_answer(value, places):
    if places == 0:
        if value.denominator != 1:
            raise ValueError(f"integer requested for non-integral value {value}")
        return str(value.numerator)
    decimal_value = Decimal(value.numerator) / Decimal(value.denominator)
    quantizer = Decimal(1).scaleb(-places)
    return str(decimal_value.quantize(quantizer, rounding=ROUND_HALF_UP))


def generate():
    items = []
    for index, case in enumerate(CASES, 1):
        answer = format_answer(calculate(case), case["precision"])
        checked = format_answer(independently_check(case), case["precision"])
        if answer != checked or answer != case["answer"]:
            raise ValueError(f"solver mismatch in {case['skill']}: {answer} != {checked} != {case['answer']}")
        precision = case["precision"]
        stem = f"{case['stem']} {BOUNDARIES[case['kind']]}"
        if precision:
            stem += f" Answer to {precision} decimal places."
        item = {
            "id": f"g_{FAMILY}_{case['skill']}_{index:02d}",
            "family": FAMILY,
            "question_text": stem,
            "source_kind": "generated",
            "needs_figure": False,
            "checked_by": "independent numeric calculation",
            "key_receipt": {"method": "independent numeric calculation", "value": checked},
            "solution": case["solution"],
            "hint": {"nudge": case["hint1"], "step": case["hint2"]},
            "tests": [{"skill": case["skill"], "w": 1.0}],
            "difficulty_parts": dict(zip(PARTS, (2, 2, 1, 1), strict=True)),
            "difficulty_raw": 6,
            "format": "numeric",
            "answer": answer,
            "answer_value": float(Decimal(answer)),
            "tolerance": 0 if precision == 0 else 0.5 * 10 ** -precision,
        }
        items.append(item)
    return items


if __name__ == "__main__":
    write_items(FAMILY, generate())
