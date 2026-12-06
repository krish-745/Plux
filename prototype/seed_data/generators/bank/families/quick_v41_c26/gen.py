"""Numeric quick checks for bank v41 chunk C26."""

from fractions import Fraction
import json
from math import isqrt
from pathlib import Path

from bank.common import PARTS


FAMILY = "quick_v41_c26"
ROOT = Path(__file__).resolve().parents[3]


def recommendation_score(x):
    topic, freshness, quality = map(Fraction, x)
    return Fraction(1, 2) * topic + Fraction(3, 10) * freshness + Fraction(1, 5) * quality


def recommendation_check(x):
    topic, freshness, quality = map(Fraction, x)
    weighted_features = zip((topic, freshness, quality), (Fraction(1, 2), Fraction(3, 10), Fraction(1, 5)))
    return sum((feature * weight for feature, weight in weighted_features), Fraction())


def ppo_contribution(x):
    ratio, advantage, epsilon = map(Fraction, x)
    clipped_ratio = min(1 + epsilon, max(1 - epsilon, ratio))
    return min(ratio * advantage, clipped_ratio * advantage)


def ppo_check(x):
    ratio, advantage, epsilon = map(Fraction, x)
    bound = 1 + epsilon if ratio > 1 + epsilon else 1 - epsilon if ratio < 1 - epsilon else ratio
    return min((ratio * advantage, bound * advantage))


def seed_mean(x):
    scores = tuple(map(Fraction, x))
    return sum(scores, Fraction()) / len(scores)


def seed_mean_check(x):
    scores = tuple(map(Fraction, x))
    running_total = Fraction()
    for run_number, score in enumerate(scores, start=1):
        running_total += score
    return running_total / run_number


def content_width(x):
    viewport, padding_each_side, max_width = map(Fraction, x)
    return min(max_width, viewport - 2 * padding_each_side)


def content_width_check(x):
    viewport, padding_each_side, max_width = map(Fraction, x)
    after_left_padding = viewport - padding_each_side
    available = after_left_padding - padding_each_side
    if available < max_width:
        return available
    return max_width


def saga_compensations(x):
    events = x
    return sum(1 for status, has_compensation in events if status == "committed" and has_compensation)


def saga_compensations_check(x):
    events = x
    rollback = []
    for status, has_compensation in reversed(events):
        if status == "committed" and has_compensation:
            rollback.append("compensate")
    return len(rollback)


def scaling_loss(x):
    irreducible, amplitude, ratio, root = map(Fraction, x)
    if root * root != ratio:
        raise ValueError("scaling builder expects the supplied root to match the size ratio")
    return irreducible + amplitude / root


def scaling_loss_check(x):
    irreducible, amplitude, ratio, _root = map(Fraction, x)
    integer_ratio = int(ratio)
    root = isqrt(integer_ratio)
    if root * root != integer_ratio:
        raise ValueError("scaling check expects a perfect-square size ratio")
    return irreducible + amplitude / root


def denormalized_extra_bytes(x):
    fact_rows, dimension_rows, bytes_per_copy = map(int, x)
    return (fact_rows - dimension_rows) * bytes_per_copy


def denormalized_extra_bytes_check(x):
    fact_rows, dimension_rows, bytes_per_copy = map(int, x)
    repeated_bytes = sum(bytes_per_copy for _ in range(fact_rows))
    canonical_bytes = sum(bytes_per_copy for _ in range(dimension_rows))
    return repeated_bytes - canonical_bytes


def bm25_score(x):
    idf, tf, doc_len, avg_len, k1, b = map(Fraction, x)
    norm = 1 - b + b * doc_len / avg_len
    return idf * (tf * (k1 + 1)) / (tf + k1 * norm)


def bm25_check(x):
    idf, tf, doc_len, avg_len, k1, b = map(Fraction, x)
    observed_tf = sum(1 for _ in range(int(tf)))
    length_ratio = doc_len / avg_len
    length_norm = (1 - b) + b * length_ratio
    tf_saturation = (k1 + 1) * observed_tf / (k1 * length_norm + observed_tf)
    return idf * tf_saturation


BUILDERS = {
    "x_recommendation_feed": (recommendation_score, recommendation_check, 2),
    "x_reinforcement_learning_ppo": (ppo_contribution, ppo_check, 2),
    "x_reproducing_results": (seed_mean, seed_mean_check, 3),
    "x_responsive_design": (content_width, content_width_check, 1),
    "x_saga_pattern": (saga_compensations, saga_compensations_check, 0),
    "x_scaling_laws": (scaling_loss, scaling_loss_check, 2),
    "x_schema_design_denormalization": (denormalized_extra_bytes, denormalized_extra_bytes_check, 0),
    "x_search_ranking": (bm25_score, bm25_check, 3),
}


CASES = {
    "x_recommendation_feed": [
        (("0.8", "0.6", "0.9"), "Candidate features are topic match 0.8, freshness 0.6, and quality 0.9. A feed score is 0.5(topic) + 0.3(freshness) + 0.2(quality). What is the score, rounded to 2 decimal places?", "Use each feature only with its stated weight.", "Add the three weighted contributions: 0.5(0.8) + 0.3(0.6) + 0.2(0.9).", "0.40 + 0.18 + 0.18 = 0.76."),
        (("0.3", "0.9", "0.7"), "Candidate features are topic match 0.3, freshness 0.9, and quality 0.7. A feed score is 0.5(topic) + 0.3(freshness) + 0.2(quality). What is the score, rounded to 2 decimal places?", "Multiply each feature by its coefficient before summing.", "Compute 0.5(0.3) + 0.3(0.9) + 0.2(0.7).", "0.15 + 0.27 + 0.14 = 0.56."),
        (("0.65", "0.4", "0.8"), "Candidate features are topic match 0.65, freshness 0.4, and quality 0.8. A feed score is 0.5(topic) + 0.3(freshness) + 0.2(quality). What is the score, rounded to 2 decimal places?", "Treat the formula as a weighted sum, not an average of the three features.", "Substitute into the formula and add the weighted terms.", "0.5(0.65) + 0.3(0.4) + 0.2(0.8) = 0.325 + 0.12 + 0.16 = 0.605, so the rounded score is 0.61."),
    ],
    "x_reinforcement_learning_ppo": [
        (("1.3", "2", "0.2"), "For one PPO sample, the probability ratio is 1.3, the advantage is 2, and epsilon is 0.2. Clip r to the closed interval [1-epsilon, 1+epsilon], then find min(rA, clip(r)A), rounded to 2 decimal places.", "The clipping interval includes its endpoints; here it clips to 1.2.", "Compute both products: 1.3(2) and 1.2(2), then take the smaller.", "min(2.6, 2.4) = 2.40."),
        (("0.7", "-3", "0.2"), "For one PPO sample, the probability ratio is 0.7, the advantage is -3, and epsilon is 0.2. Clip r to the closed interval [1-epsilon, 1+epsilon], then find min(rA, clip(r)A), rounded to 2 decimal places.", "The clipping interval includes its endpoints; here it clips to 0.8.", "Compare 0.7(-3) with 0.8(-3); the objective uses the smaller value.", "min(-2.1, -2.4) = -2.40."),
        (("1.1", "1.5", "0.2"), "For one PPO sample, the probability ratio is 1.1, the advantage is 1.5, and epsilon is 0.2. Clip r to the closed interval [1-epsilon, 1+epsilon], then find min(rA, clip(r)A), rounded to 2 decimal places.", "A ratio already inside [0.8, 1.2] remains unchanged.", "Both terms use ratio 1.1, so multiply it by advantage 1.5.", "min(1.1(1.5), 1.1(1.5)) = 1.65."),
    ],
    "x_reproducing_results": [
        (("0.72", "0.75", "0.78"), "Three independent runs report scores 0.72, 0.75, and 0.78. What is their arithmetic mean, rounded to 3 decimal places?", "Add all run scores and divide by the number of runs.", "Compute (0.72 + 0.75 + 0.78) / 3.", "2.25 / 3 = 0.750."),
        (("0.81", "0.79", "0.80", "0.82"), "Four independent runs report scores 0.81, 0.79, 0.80, and 0.82. What is their arithmetic mean, rounded to 3 decimal places?", "Each run contributes equally to the mean.", "Compute (0.81 + 0.79 + 0.80 + 0.82) / 4.", "3.22 / 4 = 0.805."),
        (("0.63", "0.68", "0.65"), "Three independent runs report scores 0.63, 0.68, and 0.65. What is their arithmetic mean, rounded to 3 decimal places?", "Use the run count, not the number of distinct score values.", "Compute (0.63 + 0.68 + 0.65) / 3.", "1.96 / 3 = 0.653333..., which rounds to 0.653."),
    ],
    "x_responsive_design": [
        (("390", "16", "1200"), "A responsive content container has width min(max-width, viewport-width - 2 × side-padding). For a 390 px viewport, 16 px padding on each side, and 1200 px max-width, what is the content width in px rounded to 1 decimal place?", "Subtract both side paddings from the viewport, then apply the maximum.", "Compare min(1200, 390 - 2(16)).", "min(1200, 358) = 358.0 px."),
        (("1440", "24", "1120"), "A responsive content container has width min(max-width, viewport-width - 2 × side-padding). For a 1440 px viewport, 24 px padding on each side, and 1120 px max-width, what is the content width in px rounded to 1 decimal place?", "The viewport leaves 1392 px after side padding; the max-width may bind.", "Take the smaller of 1120 and 1440 - 48.", "min(1120, 1392) = 1120.0 px."),
        (("820", "20", "900"), "A responsive content container has width min(max-width, viewport-width - 2 × side-padding). For a 820 px viewport, 20 px padding on each side, and 900 px max-width, what is the content width in px rounded to 1 decimal place?", "At this viewport, check whether the available width is below the cap.", "Compute min(900, 820 - 40).", "min(900, 780) = 780.0 px."),
    ],
    "x_saga_pattern": [
        ((("committed", True), ("committed", True), ("failed", False)), "A saga has three forward actions in order: reserve stock (committed, compensation available), charge payment (committed, compensation available), and create shipment (failed). Roll back committed actions in reverse order. How many compensation actions run?", "Only committed actions with a defined compensation are run during rollback.", "The first two actions committed and both have compensations; the failed third action did not commit.", "2 compensations run: refund payment and release stock."),
        ((("committed", True), ("committed", False), ("failed", False)), "A saga has three forward actions in order: reserve stock (committed, compensation available), send a notification (committed, no compensation), and update shipment (failed). How many compensation actions run?", "A committed action without a compensation does not add a rollback action.", "Among the two committed steps, only reserve stock has an available compensation.", "1 compensation runs: release stock."),
        ((("committed", True), ("failed", False)), "A saga has two forward actions in order: create an order (committed, compensation available) and charge payment (failed). How many compensation actions run?", "Count compensations for committed work only.", "The order committed and can be compensated; the failed payment step is not compensated.", "1 compensation runs: cancel the order."),
    ],
    "x_scaling_laws": [
        ((("1", "8", "4", "2")), "A fitted scaling law is L(N) = L_inf + A / sqrt(N/N0). Here L_inf=1, A=8, and N/N0=4. What is L(N), rounded to 2 decimal places?", "Evaluate the square root of the model-size ratio first.", "sqrt(4)=2, then add 1 to 8/2.", "L(N) = 1 + 8/2 = 5.00."),
        ((("0.5", "6", "9", "3")), "A fitted scaling law is L(N) = L_inf + A / sqrt(N/N0). Here L_inf=0.5, A=6, and N/N0=9. What is L(N), rounded to 2 decimal places?", "The square root of the size ratio is 3.", "Divide amplitude 6 by 3, then add the irreducible loss 0.5.", "L(N) = 0.5 + 6/3 = 2.50."),
        ((("0.2", "10", "16", "4")), "A fitted scaling law is L(N) = L_inf + A / sqrt(N/N0). Here L_inf=0.2, A=10, and N/N0=16. What is L(N), rounded to 2 decimal places?", "Use the square root of 16 as the divisor for A.", "sqrt(16)=4, so the reducible term is 10/4.", "L(N) = 0.2 + 2.5 = 2.70."),
    ],
    "x_schema_design_denormalization": [
        ((1200, 200, 24), "A normalized design stores a 24-byte customer name once for each of 200 customers. A denormalized fact table has 1200 orders and repeats the name on every order. Ignoring all other storage, how many extra bytes does denormalization use?", "Compare repeated copies in the fact rows with the canonical copies in the customer table.", "Subtract 200 stored names from 1200 repeated names, then multiply by 24 bytes.", "(1200 - 200) × 24 = 24,000 extra bytes."),
        ((500, 100, 32), "A normalized design stores a 32-byte region label once for each of 100 regions. A denormalized table has 500 sales rows and repeats the label on every row. How many extra bytes are used?", "The extra copies are the fact-row copies beyond the one-per-region copies.", "(500 - 100) × 32 counts the repeated bytes beyond the normalized dimension.", "400 × 32 = 12,800 extra bytes."),
        ((2400, 300, 18), "A normalized design stores an 18-byte category label once for each of 300 categories. A denormalized table has 2400 product rows and repeats the label on every row. How many extra bytes are used?", "Count the excess label copies, then multiply by bytes per label.", "There are 2400 - 300 = 2100 excess copies.", "2100 × 18 = 37,800 extra bytes."),
    ],
    "x_search_ranking": [
        ((("0.7", "3", "100", "100", "1.2", "0.75")), "For one query term, BM25 uses score = idf × tf(k1+1) / (tf + k1(1-b+b·docLen/avgLen)). Given idf=0.7, tf=3, k1=1.2, b=0.75, docLen=100, and avgLen=100, what is the score rounded to 3 decimal places?", "Since document length equals average length, the length normalization is 1.", "Substitute the values: 0.7 × 3(2.2) / (3 + 1.2(1)).", "0.7 × 6.6/4.2 = 1.1, so the score is 1.100."),
        ((("1.1", "2", "150", "100", "1", "0.5")), "For one query term, BM25 uses score = idf × tf(k1+1) / (tf + k1(1-b+b·docLen/avgLen)). Given idf=1.1, tf=2, k1=1, b=0.5, docLen=150, and avgLen=100, what is the score rounded to 3 decimal places?", "First compute 1-b+b(docLen/avgLen), which is 1.25.", "The numerator is 1.1 × 2 × 2 = 4.4 and the denominator is 2 + 1.25.", "4.4/3.25 = 1.353846..., which rounds to 1.354."),
        ((("0.9", "4", "80", "100", "1.2", "0.75")), "For one query term, BM25 uses score = idf × tf(k1+1) / (tf + k1(1-b+b·docLen/avgLen)). Given idf=0.9, tf=4, k1=1.2, b=0.75, docLen=80, and avgLen=100, what is the score rounded to 3 decimal places?", "Normalize length: 1-0.75+0.75(80/100)=0.85.", "The numerator is 0.9 × 4 × 2.2 = 7.92; denominator is 4 + 1.2(0.85) = 5.02.", "7.92/5.02 = 1.577689..., which rounds to 1.578."),
    ],
}


def _round_half_up(value, places):
    value = Fraction(value) * (10 ** places)
    rounded = (2 * value.numerator + value.denominator) // (2 * value.denominator)
    if places == 0:
        return str(rounded)
    whole, decimal = divmod(rounded, 10 ** places)
    return f"{whole}.{decimal:0{places}d}"


def generate():
    items = []
    for unit, cases in CASES.items():
        builder, independent, places = BUILDERS[unit]
        for index, (inputs, stem, nudge, step, solution) in enumerate(cases, start=1):
            result = builder(inputs)
            checked = independent(inputs)
            if result != checked:
                raise ValueError(f"{unit} case {index}: builder disagrees with independent check")
            key = _round_half_up(result, places)
            tolerance = 0.0 if places == 0 else 0.5 * (10 ** -places)
            items.append({
                "id": f"g_{FAMILY}_{unit}_{index:02d}",
                "family": FAMILY,
                "skill": unit,
                "question_text": stem,
                "source_kind": "generated",
                "needs_figure": False,
                "checked_by": f"{builder.__name__} + {independent.__name__}",
                "key_receipt": {"method": f"{builder.__name__} + {independent.__name__}", "value": key},
                "solution": solution,
                "hint": {"nudge": nudge, "step": step},
                "tests": [{"skill": unit, "w": 1.0}],
                "difficulty_parts": dict(zip(PARTS, (2, 2, 1, 1), strict=True)),
                "difficulty_raw": 6,
                "format": "numeric",
                "answer": key,
                "answer_value": float(key),
                "tolerance": tolerance,
            })
    return items


def main():
    output = ROOT / "bank" / "out" / f"{FAMILY}.jsonl"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text("".join(json.dumps(item, ensure_ascii=False, sort_keys=True) + "\n" for item in generate()), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
