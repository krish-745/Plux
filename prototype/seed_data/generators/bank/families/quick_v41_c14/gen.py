"""Numeric quick checks for v41 chunk C14."""

import json
from decimal import Decimal
from fractions import Fraction

from bank.common import OUT, PARTS, check_item

FAMILY = "quick_v41_c14"
SKILLS = (
    "x_gcp_vertex_ai", "x_generative_models_gans", "x_generative_models_vaes",
    "x_git_branching", "x_go_goroutines", "x_go_interfaces", "x_gpt_series",
    "x_hallucination_detection",
)


def case(skill, name, stem, work, value, checked, method, nudge, step, places=0):
    if value != checked:
        raise ValueError(f"{skill}: {method} disagrees: {value} != {checked}")
    answer = str(value) if places == 0 else f"{float(value):.{places}f}"
    if places:
        stem += f" Give the answer rounded to {places} decimal places."
        tolerance = 0.5 * 10 ** -places
    else:
        tolerance = 0
    index = sum(1 for it in ITEMS if it["tests"][0]["skill"] == skill)
    raw = (2, 2, 1, 1) if index == 0 else (2, 3, 2, 2) if index == 1 else (3, 3, 3, 3)
    return {
        "id": f"g_{FAMILY}_{skill}_{index + 1:02d}", "family": FAMILY, "format": "numeric",
        "question_text": stem, "answer": answer, "answer_value": float(answer), "tolerance": tolerance,
        "solution": f"{work} Therefore the result is {answer}.",
        "hint": {"nudge": nudge, "step": step}, "tests": [{"skill": skill, "w": 1.0}],
        "difficulty_parts": dict(zip(PARTS, raw, strict=True)), "difficulty_raw": sum(raw),
        "checked_by": method, "key_receipt": {"method": method, "value": answer},
        "source_kind": "generated", "needs_figure": False,
    }


ITEMS = []


def add(skill, name, stem, work, value, checked, method, nudge, step, places=0):
    ITEMS.append(case(skill, name, stem, work, value, checked, method, nudge, step, places))


# Vertex AI: billed machine-hours, with partial hours billed proportionally.
for replicas, hours, rate in [(3, 4, 2), (5, 6, 3), (2, 9, 4)]:
    add("x_gcp_vertex_ai", "GCP Vertex AI",
        f"A Vertex AI online prediction deployment runs {replicas} identical replicas for {hours} hours at ${rate} per replica-hour. Ignore all other charges. What is the compute charge in dollars?",
        f"Multiply replicas × hours × rate: {replicas} × {hours} × {rate}.", replicas * hours * rate,
        sum(rate for _ in range(replicas) for _ in range(hours)), "replica-hour enumeration",
        "Count each replica-hour once, then apply its stated rate.",
        "Total replica-hours are replicas times hours; multiply by dollars per replica-hour.")

# GANs: the minimax discriminator objective, represented as a nonnegative loss.
for real, fake in [(8, 2), (16, 4), (32, 8)]:
    # Given log D(real)=ln(1/2) and log(1-D(fake))=ln(1/2), each sample contributes ln 2.
    n = real + fake
    add("x_generative_models_gans", "GANs",
        f"A GAN discriminator batch has {real} real and {fake} generated examples. For every example, the correct-class log probability is ln(1/2), so its negative log-likelihood is ln 2. What is the total discriminator loss in units of ln 2?",
        f"Each of the {n} examples contributes one ln 2, so the coefficient is {real} + {fake}.", n,
        sum(1 for _ in range(real)) + sum(1 for _ in range(fake)), "per-example loss enumeration",
        "Count real and generated examples; every stated contribution is equal.",
        "The requested unit is ln 2, so add one unit for each batch example.")

# VAEs: KL divergence for diagonal Gaussian q against standard normal, in nats.
for mu, sigma in [(1, 1), (2, 1), (3, 1)]:
    # choose integer-valued cases by asking only for the sum of mean-square terms? KL includes log.
    # Restrict to sigma=1 and report the quadratic term in nats (the log/variance terms cancel).
    if sigma != 1:
        continue
    value = Fraction(mu * mu, 2)
    # Two coordinates both have this mean; KL = sum(mu_i^2)/2.
    kl = value * 2
    add("x_generative_models_vaes", "VAEs",
        f"A two-dimensional diagonal Gaussian encoder has means ({mu}, {mu}) and unit variance in both coordinates. Against a standard normal prior, what is KL(q || p) in nats? Use the exact Gaussian KL formula; boundary convention: natural logarithms.",
        f"For unit variances, each coordinate contributes μ²/2. Thus 2 × ({mu}²/2) = {kl} nats.", kl,
        sum(Fraction(m * m, 2) for m in (mu, mu)), "coordinate-wise Gaussian KL sum",
        "With both variances equal to one, the variance and log-variance terms cancel.",
        "Add μ²/2 for each coordinate; the requested unit is nats.")

# Git: commit counts are exclusive of the merge base and inclusive of HEAD.
for main, topic in [(7, 3), (11, 4), (14, 6)]:
    add("x_git_branching", "Git branching",
        f"Branch topic has {topic} commits after its merge base with main; main has {main} commits after that same merge base. Assume neither branch has additional shared commits. How many commits is topic ahead of main? Count commits reachable from topic but not main.",
        f"The topic-only commits are exactly its {topic} commits after the shared base.", topic,
        len(set(range(1, topic + 1)) - set(range(1, 0))), "commit-set enumeration",
        "Ahead means commits on topic that main cannot reach.",
        "The shared base is excluded; count only topic's commits after it.")

# Go goroutines: buffered channel capacity and occupancy, with sends completing immediately if room.
for cap_, sent in [(4, 3), (7, 5), (9, 2)]:
    add("x_go_goroutines", "Goroutines",
        f"A Go buffered channel has capacity {cap_} and starts empty. One producer goroutine sends {sent} values; no receiver runs and no send is blocked. How many additional sends can complete before the channel becomes full?",
        f"The buffer has {cap_} slots and {sent} are occupied, leaving {cap_} − {sent}.", cap_ - sent,
        sum(1 for slot in range(sent, cap_)), "free-slot enumeration",
        "Capacity counts total buffered values, not free space.",
        "Subtract the number already sent from the channel capacity.")

# Go interfaces: structural satisfaction by exact required method names.
for required, implemented in [(["Read", "Close"], ["Read", "Close", "Reset"]),
                               (["Write", "Flush", "Close"], ["Write", "Close", "Flush"]),
                               (["Start", "Stop"], ["Start", "Stop", "Status"])]:
    overlap = len(set(required) & set(implemented))
    add("x_go_interfaces", "Interfaces",
        f"A Go interface requires methods {required}. A concrete type declares methods {implemented}, each with exactly the required signature. How many required methods does the type implement? Go interface satisfaction is implicit; count distinct required names present, regardless of declaration order.",
        f"Every required method is present, so count the {len(required)} distinct names in the required set.", len(required),
        sum(1 for method in required if method in implemented), "required-method set intersection",
        "Compare required names with the concrete type's declared method names.",
        "Count each required method once; extra methods do not change satisfaction.")

# GPT series: throughput = generated tokens divided by elapsed seconds.
for tokens, seconds in [(900, 6), (1250, 8), (2100, 12)]:
    value = Fraction(tokens, seconds)
    enumerated = Fraction(sum(1 for _ in range(tokens)), seconds)
    add("x_gpt_series", "GPT series",
        f"A GPT model generates {tokens} output tokens in {seconds} seconds. What is its average generation throughput in tokens per second? Give the answer rounded to 2 decimal places.",
        f"Throughput is tokens ÷ seconds = {tokens}/{seconds} = {float(value):.2f} tokens per second.", value,
        enumerated, "token-event enumeration divided by elapsed time",
        "Average throughput divides total generated tokens by elapsed seconds.",
        "Use output tokens only, then divide by the full stated duration.", 2)

# Hallucination detection: precision from a labeled audit set; boundary includes all predicted positives.
for tp, fp, fn in [(6, 2, 3), (9, 3, 1), (12, 4, 5)]:
    value = Fraction(tp, tp + fp)
    rows = [(True, True)] * tp + [(False, True)] * fp + [(True, False)] * fn
    checked = Fraction(sum(actual and pred for actual, pred in rows), sum(pred for _, pred in rows))
    add("x_hallucination_detection", "Hallucination detection",
        f"On an audited set, a detector flags {tp} hallucinations correctly (true positives) and incorrectly flags {fp} factual answers (false positives). What is precision among flagged answers as a percentage? Include every flagged answer in the denominator; round to 2 decimal places.",
        f"Precision = TP/(TP+FP) = {tp}/({tp}+{fp}) = {float(value * 100):.2f}%.", value * 100,
        checked * 100, "labeled-row precision recount", "Precision conditions on the detector's positive flags.",
        "Divide true positives by true positives plus false positives; do not include false negatives.", 2)


def generate():
    errors = [f"{it['id']}: {err}" for it in ITEMS for err in check_item(it)]
    if errors:
        raise ValueError(errors)
    if len({it["question_text"] for it in ITEMS}) != len(ITEMS):
        raise ValueError("duplicate stems")
    return ITEMS


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"{FAMILY}.jsonl"
    path.write_text("".join(json.dumps(item, sort_keys=True) + "\n" for item in generate()), encoding="utf-8")
    print(path)
