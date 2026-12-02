"""Numeric quick checks for a bounded set of bank v41 units."""

from collections import Counter, deque
from dataclasses import dataclass
from itertools import combinations

from bank.common import PARTS, write_items


FAMILY = "quick_v41_c12"


@dataclass(frozen=True)
class Case:
    skill: str
    stem: str
    answer: int
    checked: int
    method: str
    solution: str
    nudge: str
    step: str


STACKING = [
    (2, (3, 2), (4, 5)),
    (1, (2, -1), (7, 3)),
    (-2, (1, 4, 2), (2, 3, 1)),
]

ER_LINKS = [
    [("learner-1", ("course-A", "course-B")), ("learner-2", ("course-B",))],
    [("order-1", ("item-A", "item-C")), ("order-2", ("item-B", "item-C")),
     ("order-3", ("item-A",))],
    [("author-1", ("book-A",)), ("author-2", ("book-A", "book-B")),
     ("author-3", ("book-B", "book-C"))],
]

MICROTASKS = [
    (["A", "B"], {"A": ["C"], "B": ["D", "E"], "C": ["F"], "D": [], "E": [], "F": []}),
    (["A", "B", "C"], {"A": ["D"], "B": [], "C": ["E", "F"], "D": ["G"], "E": [], "F": [], "G": []}),
    (["A"], {"A": ["B", "C"], "B": ["D", "E"], "C": ["F"], "D": [], "E": [], "F": []}),
]

EXCHANGE_CASES = [
    ([(0, 4), (1, 2), (4, 6)], [(0, 4), (4, 6)]),
    ([(0, 5), (2, 3), (5, 7), (7, 9), (1, 4)], [(0, 5), (5, 7), (7, 9)]),
    ([(0, 6), (3, 4), (6, 7), (7, 8), (9, 11), (4, 9)],
     [(0, 6), (6, 7), (7, 8), (9, 11)]),
]

REPLICATE_DIGESTS = [
    ["a1", "a1", "b7", "a1", "c2"],
    ["d4", "e9", "d4", "d4", "f0", "e9"],
    ["10ac", "10ac", "10ac", "10ad", "10ac", "10ae", "10ad"],
]


def _stacking(index, values):
    bias, weights, predictions = values
    answer = bias + sum(weight * prediction for weight, prediction in zip(weights, predictions, strict=True))
    checked = bias
    for weight, prediction in zip(weights, predictions, strict=True):
        checked += weight * prediction
    stem = (f"A trained stacking meta-model has intercept {bias}, base-model weights {list(weights)}, "
            f"and out-of-fold-model predictions {list(predictions)} for one example. What numeric prediction "
            "does the meta-model produce?")
    return Case("x_ensemble_methods_stacking", stem, answer, checked,
                "weighted meta-model inference; sequential contribution accumulation",
                f"Multiply each base-model prediction by its meta-model weight and add the intercept: {answer}.",
                "Use the learned meta-model weights on the base-model predictions.",
                "Add the intercept after summing the weighted predictions.")


def _er_model(index, links):
    answer = sum(len(targets) for _, targets in links)
    relationship_rows = {(entity, target) for entity, targets in links for target in targets}
    checked = len(relationship_rows)
    stem = (f"An ER model represents a many-to-many relationship with a join table. The existing links are "
            f"{links}. How many rows are in the join table? Each listed entity-target link creates one row.")
    return Case("x_er_modelling", stem, answer, checked,
                "sum of relationship degrees; explicit join-pair enumeration",
                f"Each distinct link becomes one join-table row, for {answer} rows total.",
                "Count links, not distinct entities or target entities.",
                "Make one pair for every entity and target listed together, then count the pairs.")


def _event_loop(index, schedule):
    initial, children = schedule

    def subtree_size(callback):
        return 1 + sum(subtree_size(child) for child in children[callback])

    answer = sum(subtree_size(callback) for callback in initial)
    queue = deque(initial)
    checked = 0
    while queue:
        callback = queue.popleft()
        checked += 1
        queue.extend(children[callback])
    stem = (f"A script queues microtasks {initial}. When each microtask runs, it queues the callbacks shown here: "
            f"{children}. A zero-delay timer is also pending. How many microtask callbacks finish before the "
            "timer begins?")
    return Case("x_event_loop", stem, answer, checked,
                "one-level microtask expansion; FIFO event-loop queue simulation",
                f"The initial callbacks and all callbacks they queue drain before the timer: {answer} total.",
                "A pending timer waits until the microtask queue is empty.",
                "Count the initially queued callbacks and every callback they enqueue.")


def _exchange(index, example):
    intervals, optimal_schedule = example
    earliest = min(intervals, key=lambda interval: (interval[1], interval[0]))
    first = optimal_schedule[0]
    suffix = optimal_schedule[1:]
    if any(left[1] > right[0] for left, right in zip(optimal_schedule, suffix, strict=False)):
        raise ValueError("supplied optimal schedule contains overlapping intervals")
    if earliest[1] > first[1] or any(start < first[1] for start, _ in suffix):
        raise ValueError("earliest interval does not preserve the supplied schedule suffix")

    answer = sum(start >= earliest[1] for start, _ in suffix)

    best = 0
    for count in range(len(intervals) + 1):
        for subset in combinations(intervals, count):
            by_start = sorted(subset)
            if all(left[1] <= right[0] for left, right in zip(by_start, by_start[1:])):
                best = max(best, count)
    if len(optimal_schedule) != best:
        raise ValueError("supplied schedule is not optimal under exhaustive enumeration")

    finish = earliest[1]
    checked = 0
    for start, end in suffix:
        if start >= finish:
            checked += 1
            finish = end

    stem = (f"The half-open meeting intervals are {intervals}. An optimal compatible schedule is "
            f"{optimal_schedule}. Replace its first meeting {first} with the earliest-finishing meeting "
            f"from the full set. How many later meetings from the supplied schedule remain compatible "
            "with that replacement, in their original order?")
    solution = (f"The earliest-finishing meeting is {earliest}, which ends at {earliest[1]}; the original first "
                f"meeting {first} ends at {first[1]}. Every later meeting in {suffix} starts at or after "
                f"{first[1]}, so replacing the first meeting preserves all {answer} later meetings. Exhaustive "
                f"enumeration confirms the supplied schedule is optimal with {best} meetings. The answer is {answer}.")
    return Case("x_exchange_argument", stem, answer, checked,
                "exchange compatibility calculation; exhaustive schedule and suffix enumeration",
                solution,
                "Compare the earliest finish with the finish of the optimal schedule's first meeting.",
                "Every meeting in the old suffix starts after the old first meeting ends; check whether the new first meeting ends no later.")


def _reproducibility(index, digests):
    answer = sum(digest == digests[0] for digest in digests)
    checked = Counter(digests)[digests[0]]
    stem = (f"A reproducibility check recorded these artifact digests in run order: {digests}. How many runs, "
            "including the first run, produced exactly the same artifact as run 1?")
    return Case("x_experiment_tracking_reproducibility", stem, answer, checked,
                "baseline digest comparison; frequency-table lookup",
                f"The first digest occurs in {answer} runs, so {answer} runs match run 1 exactly.",
                "Exact reproducibility means matching the complete digest.",
                "Count the occurrences of the first digest in the run list.")


def build_cases():
    cases = []
    builders = (
        (STACKING, _stacking), (ER_LINKS, _er_model), (MICROTASKS, _event_loop),
        (EXCHANGE_CASES, _exchange), (REPLICATE_DIGESTS, _reproducibility),
    )
    for values, builder in builders:
        cases.extend(builder(index, value) for index, value in enumerate(values, start=1))
    for case in cases:
        if case.answer != case.checked:
            raise ValueError(f"{case.skill}: independent check disagrees for {case.stem}")
    return cases


def generate():
    items = []
    parts = dict(zip(PARTS, (2, 2, 1, 1), strict=True))
    for index, case in enumerate(build_cases(), start=1):
        answer = str(case.answer)
        items.append({
            "id": f"g_{FAMILY}_{case.skill}_{index:02d}",
            "family": FAMILY,
            "question_text": case.stem,
            "source_kind": "generated",
            "needs_figure": False,
            "checked_by": case.method,
            "key_receipt": {"method": case.method, "value": str(case.checked)},
            "solution": case.solution,
            "hint": {"nudge": case.nudge, "step": case.step},
            "tests": [{"skill": case.skill, "w": 1.0}],
            "difficulty_parts": parts,
            "difficulty_raw": sum(parts.values()),
            "format": "numeric",
            "answer": answer,
            "answer_value": float(case.answer),
            "tolerance": 0,
        })
    return items


if __name__ == "__main__":
    write_items(FAMILY, generate())
