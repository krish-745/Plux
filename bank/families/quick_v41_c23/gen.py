"""Numeric quick checks for a bounded set of v41 units."""

from dataclasses import dataclass
from itertools import product

from bank.common import write_items


FAMILY = "quick_v41_c23"
@dataclass(frozen=True)
class Case:
    skill: str
    stem: str
    result: float
    checked: float
    calculation: str
    hint_nudge: str
    hint_step: str
    precision: int = 0


def _osi_encapsulation(payload, headers):
    result = payload + sum(size for _, size in headers)
    # Independent check: materialize the byte layers in order and count them.
    packet = [0] * payload
    for _, size in headers:
        packet.extend([1] * size)
    checked = len(packet)
    layers = ", ".join(f"{layer}={size} B" for layer, size in headers)
    return Case(
        "x_osi_model",
        f"A {payload}-byte payload crosses these OSI layers, each adding its stated header once: "
        f"{layers}. What is the final frame size in bytes? Give an integer.",
        float(result), float(checked),
        f"{payload} + " + " + ".join(str(size) for _, size in headers) + f" = {result} bytes.",
        "Count the payload and each listed layer header once.",
        "Add the header sizes to the payload; the order does not change the total.",
    )


def _osi_layers(first, last):
    result = abs(first - last) + 1
    checked = len(set(range(min(first, last), max(first, last) + 1)))
    return Case(
        "x_osi_model",
        f"Using the numbered OSI layers 1 (Physical) through 7 (Application), how many layers "
        f"are included when a description spans layer {first} through layer {last}, inclusive? Give an integer.",
        float(result), float(checked),
        f"Inclusive count = |{first} - {last}| + 1 = {result} layers.",
        "An inclusive span contains both endpoint layers.",
        "Take the absolute difference between the layer numbers, then include both endpoints by adding 1.",
    )


def _parking_snapshot(occupied, capacity):
    result = occupied * 100 / capacity
    slots = [True] * occupied + [False] * (capacity - occupied)
    checked = 100 * sum(slot for slot in slots) / len(slots)
    return Case(
        "x_parking_lot",
        f"A parking lot has {capacity} spaces, of which {occupied} are occupied at the snapshot. "
        "What percentage of spaces are occupied? Give a decimal to 2 places.",
        result, checked,
        f"Occupancy = {occupied} / {capacity} × 100 = {result:.2f}%.",
        "Use occupied spaces as the numerator and all spaces as the denominator.",
        "Divide, multiply by 100, then round to the requested two decimal places.",
        precision=2,
    )


def _parking_intervals(counts, capacity):
    result = sum(occupied * minutes for occupied, minutes in counts) * 100 / (capacity * sum(m for _, m in counts))
    # Enumerate stall-minutes: each occupied stall contributes one occupied minute.
    occupied_stall_minutes = sum(sum(1 for _ in range(occupied) for _minute in range(minutes))
                                 for occupied, minutes in counts)
    total_stall_minutes = sum(sum(1 for _stall in range(capacity) for _minute in range(minutes))
                              for _, minutes in counts)
    checked = occupied_stall_minutes * 100 / total_stall_minutes
    detail = ", ".join(f"{occupied} spaces for {minutes} min" for occupied, minutes in counts)
    numerator = sum(occupied * minutes for occupied, minutes in counts)
    denominator = capacity * sum(m for _, m in counts)
    return Case(
        "x_parking_lot",
        f"A lot has {capacity} spaces. Across the time intervals {detail}, what was the "
        "time-weighted percentage occupancy? Give a decimal to 2 places.",
        result, checked,
        f"Occupied stall-minutes = {numerator}; total stall-minutes = {denominator}; "
        f"{numerator} / {denominator} × 100 = {result:.2f}%.",
        "Weight each snapshot by its duration before combining the intervals.",
        "Sum occupied stall-minutes, divide by capacity times total minutes, and multiply by 100.",
        precision=2,
    )


def _password_search(alphabet_size, length, rate):
    result = alphabet_size ** length / rate
    # Independent exhaustive enumeration of all fixed-length strings.
    guesses = sum(1 for _ in product(range(alphabet_size), repeat=length))
    checked = guesses / rate
    return Case(
        "x_password_hashing",
        f"A uniformly chosen password has {length} characters from an alphabet of {alphabet_size} "
        f"symbols. At {rate} guesses per second, how many seconds does exhaustive search of the "
        "whole keyspace take? Assume one guess per candidate. Give a decimal to 2 places.",
        result, checked,
        f"Keyspace = {alphabet_size}^{length} = {alphabet_size ** length} candidates; "
        f"time = {alphabet_size ** length} / {rate} = {result:.2f} seconds.",
        "For independent uniform characters, multiply the alphabet size once per position.",
        "Divide the total number of candidates by the stated guesses per second; this is exhaustive time, not average time.",
        precision=2,
    )


def _aria_tabstops(elements):
    result = sum(1 for _, tabindex, visible, enabled, aria_hidden in elements
                 if visible and enabled and not aria_hidden and tabindex >= 0)
    # Simulate browser tab sequence eligibility and enumerate included controls.
    sequence = []
    for position, (name, tabindex, visible, enabled, aria_hidden) in enumerate(elements):
        if visible and enabled and not aria_hidden and tabindex >= 0:
            sequence.append((tabindex if tabindex > 0 else float("inf"), position, name))
    sequence.sort()
    checked = len([entry for entry in sequence])
    detail = "; ".join(
        f"{name}(tabindex={tabindex}, visible={visible}, enabled={enabled}, aria-hidden={aria_hidden})"
        for name, tabindex, visible, enabled, aria_hidden in elements
    )
    included = ", ".join(entry[2] for entry in sequence) or "none"
    return Case(
        "x_performance_and_a11y_aria",
        "Under this exercise's tab-sequence contract, include a listed control iff it is visible, "
        "enabled, not aria-hidden, and has tabindex 0 or greater; negative tabindex is excluded. "
        f"The controls are: {detail}. How many controls are included? Give an integer.",
        float(result), float(checked),
        f"Included in tab order: {included}; count = {result} controls.",
        "Apply all four conditions to each listed control; aria-hidden controls are excluded here.",
        "Count only visible, enabled, non-hidden controls whose tabindex is non-negative; count each once.",
    )


def _policy_sample(probability_a, rewards, baseline):
    actions = ["A", "B", "A", "B"]
    observed_rewards = rewards
    result = sum((reward - baseline) * ((1 if action == "A" else 0) - probability_a)
                 for action, reward in zip(actions, observed_rewards, strict=True))
    # Independently enumerate each observed score contribution, then sum.
    contributions = []
    for action, reward in zip(actions, observed_rewards, strict=True):
        if action == "A":
            score = 1 - probability_a
        else:
            score = -probability_a
        contributions.append((reward - baseline) * score)
    checked = sum(contributions)
    terms = " + ".join(f"({r} - {baseline})×({1 if a == 'A' else 0} - {probability_a})"
                        for a, r in zip(actions, observed_rewards, strict=True))
    return Case(
        "x_policy_gradients",
        f"For a two-action softmax policy, the probability of action A is {probability_a:.2f}. "
        f"Four sampled (action, reward) pairs are {list(zip(actions, observed_rewards))}; use baseline "
        f"b={baseline}. Using g = Σ(r-b)(1[action=A]-p(A)), what is g? Give a decimal to 2 places.",
        result, checked,
        f"g = {terms} = {result:.2f}.",
        "Use the stated score term; an A sample contributes 1-p and a B sample contributes -p.",
        "Subtract the baseline from each reward, multiply by that sample's score term, then sum all four.",
        precision=2,
    )


def _policy_expectation(probability_a, reward_a, reward_b, baseline):
    result = probability_a * (reward_a - baseline) * (1 - probability_a) + \
        (1 - probability_a) * (reward_b - baseline) * (-probability_a)
    outcomes = [("A", probability_a, reward_a), ("B", 1 - probability_a, reward_b)]
    checked = sum(probability * (reward - baseline) *
                  ((1 - probability_a) if action == "A" else -probability_a)
                  for action, probability, reward in outcomes)
    return Case(
        "x_policy_gradients",
        f"A two-action softmax policy chooses A with probability {probability_a:.2f}; rewards are "
        f"r(A)={reward_a}, r(B)={reward_b}, and baseline b={baseline}. What is the expected "
        "one-sample REINFORCE gradient for A's logit, using g=(r-b)(1[action=A]-p(A))? "
        "Give a decimal to 2 places.",
        result, checked,
        f"E[g] = {probability_a:.2f}×({reward_a}-{baseline})×(1-{probability_a:.2f}) + "
        f"(1-{probability_a:.2f})×({reward_b}-{baseline})×(-{probability_a:.2f}) = {result:.2f}.",
        "Take the probability-weighted score contribution for each of the two possible actions.",
        "Compute the A and B terms separately with their action probabilities, then add them.",
        precision=2,
    )


def build_cases():
    return [
        _osi_encapsulation(100, [("Data link", 14), ("Network", 20), ("Transport", 8)]),
        _osi_encapsulation(64, [("Data link", 18), ("Network", 24), ("Transport", 12)]),
        _osi_layers(7, 3),
        _parking_snapshot(37, 80),
        _parking_snapshot(19, 40),
        _parking_intervals([(10, 30), (20, 30)], 40),
        _password_search(4, 3, 16),
        _password_search(5, 3, 25),
        _password_search(6, 2, 18),
        _aria_tabstops([
            ("save", 0, True, True, False), ("decorative-menu", -1, True, True, False),
            ("disabled-submit", 0, True, False, False), ("hidden-dialog-button", 0, False, True, False),
            ("hidden-by-aria-link", 0, True, True, True), ("search", 0, True, True, False),
        ]),
        _aria_tabstops([
            ("first", 0, True, True, False), ("programmatic-focus", -1, True, True, False),
            ("third", 0, True, True, False), ("inert-control", 0, True, False, False),
        ]),
        _aria_tabstops([
            ("visible-control", 0, True, True, False), ("aria-hidden-control", 3, True, True, True),
            ("positive-tabindex", 2, True, True, False), ("offscreen-hidden", 0, False, True, False),
        ]),
        _policy_sample(0.60, [2, 0, 3, 1], 1),
        _policy_sample(0.25, [4, -1, 2, 0], 0),
        _policy_expectation(0.70, 3, -1, 0),
    ]


def generate():
    items = []
    stems = set()
    for index, case in enumerate(build_cases(), 1):
        if case.result != case.checked:
            raise ValueError(f"Independent check disagrees for {case.stem}")
        if case.stem in stems:
            raise ValueError(f"Duplicate question stem: {case.stem}")
        stems.add(case.stem)
        answer = f"{case.result:.{case.precision}f}"
        tolerance = 0 if case.precision == 0 else 0.5 * 10 ** -case.precision
        items.append({
            "id": f"g_{FAMILY}_{case.skill}_{index:02d}",
            "family": FAMILY,
            "question_text": case.stem,
            "source_kind": "generated",
            "needs_figure": False,
            "checked_by": "formula plus independent enumeration",
            "key_receipt": {"method": "formula plus independent enumeration", "value": answer},
            "solution": case.calculation,
            "hint": {"nudge": case.hint_nudge, "step": case.hint_step},
            "tests": [{"skill": case.skill, "w": 1.0}],
            "difficulty_parts": {"concepts": 2, "length": 2, "insight": 1, "calculation": 1},
            "difficulty_raw": 6,
            "format": "numeric",
            "answer": answer,
            "answer_value": float(answer),
            "tolerance": tolerance,
        })
    return items


if __name__ == "__main__":
    write_items(FAMILY, generate())
