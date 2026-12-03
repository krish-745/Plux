"""Build bounded, independently checked exercises for held chunk 01."""

from pathlib import Path

from bank.common import write_items

FAMILY = "quick_held_c01"
OUT = Path(__file__).resolve().parents[2] / "out" / f"{FAMILY}.jsonl"


def _add(items, skill, stem, value, independent, work, nudge, step):
    if value != independent:
        raise ValueError(f"{skill}: key {value} disagrees with independent result {independent}")
    k = 1 + sum(item["tests"][0]["skill"] == skill for item in items)
    item = {
        "id": f"g_{FAMILY}_{skill}_{k:02d}", "family": FAMILY,
        "question_text": stem, "source_kind": "generated", "needs_figure": False,
        "checked_by": "independent second computation",
        "key_receipt": {"method": "independent second computation", "value": str(independent)},
        "solution": f"{work} The result is {value}.",
        "hint": {"nudge": nudge, "step": step},
        "tests": [{"skill": skill, "w": 1.0}],
        "difficulty_parts": {"concepts": 2, "length": 2, "insight": 1, "calculation": 1},
        "difficulty_raw": 6, "format": "numeric", "answer": str(value),
        "answer_value": float(value), "tolerance": 0,
    }
    items.append(item)


def _build(items):
    # The models make the compilation and dispatch costs explicit; repeated
    # execution is summed one run at a time as the independent check.
    for setup, compiled, interpreted, runs in ((12, 2, 5, 4), (18, 3, 7, 5), (9, 1, 4, 6)):
        total_compiled = setup + runs * compiled
        simulated = setup + sum(compiled for _ in range(runs))
        _add(items, "programming_paradigms_overview",
             f"In a toy execution model, compiling a procedural program costs {setup} ms once and each compiled run costs {compiled} ms. An interpreted object-oriented version costs {interpreted} ms per run. For {runs} runs, how many more milliseconds does the interpreted version take in total?",
             runs * interpreted - total_compiled,
             sum(interpreted for _ in range(runs)) - simulated,
             f"The compiled total is {setup} plus {runs} runs at {compiled} ms; the interpreted total repeats {interpreted} ms.",
             "Include the one-time compilation cost only in the compiled total.",
             "Subtract setup plus compiled run time from the interpreted run-time sum.")

    # snprintf returns the full payload length, even when the destination
    # buffer truncates it. The caller sends only bytes actually stored.
    calls = (((5, "cat"), (3, "tiger"), (8, "owl")),
             ((2, "go"), (6, "abc"), (4, "abcdef")),
             ((1, "x"), (4, "ant"), (3, "bear"), (7, "fox")))
    for trace in calls:
        stored = sum(min(len(text), capacity - 1) for capacity, text in trace)
        observed = sum(len(text[:capacity - 1]) for capacity, text in trace)
        _add(items, "c_error_handling",
             f"A C loop calls snprintf(buffer, capacity, \"%s\", text) for (capacity, text) pairs {trace}. Capacities are at least 1 and each return is nonnegative. It checks each return and sends only the payload bytes stored in the buffer (not the terminating NUL). How many payload bytes are sent in total?",
             stored, observed,
             "snprintf returns the full text length, but the buffer stores at most capacity minus one payload bytes.",
             "For each call, cap the payload at capacity-1 and then add the stored lengths.",
             "Sum min(text length, capacity-1) over the calls.")

    # Each operation opens and closes the same isolated writable file before
    # the next operation. r requires an existing file; w truncates/creates;
    # a preserves/creates and appends its payload.
    file_cases = (
        (b"ab", (("r", b""), ("a", b"XYZ"), ("r", b""), ("w", b"pq"))),
        (None, (("r", b""), ("a", b"xy"), ("a", b"z"), ("r", b""))),
        (b"1234", (("w", b"KLM"), ("a", b"NO"), ("r", b""), ("w", b"Q"))),
    )
    for initial, operations in file_cases:
        size = len(initial or b"")
        for mode, payload in operations:
            if mode == "w":
                size = len(payload)
            elif mode == "a":
                size += len(payload)

        # Separate explicit content oracle: apply each open/write/close as a
        # byte-list transition, rather than using the length recurrence above.
        content = list(initial) if initial is not None else None
        for mode, payload in operations:
            if mode == "r":
                continue
            if mode == "w":
                content = list(payload)
            elif content is None:
                content = list(payload)
            else:
                content.extend(payload)
        oracle_size = len(content or [])
        starting = "is initially absent" if initial is None else f"initially contains {initial.decode('ascii')!r}"
        calls = "; ".join(
            "r (no write)" if mode == "r" else f"{mode} (write {payload.decode('ascii')!r})"
            for mode, payload in operations
        )
        _add(items, "c_file_open_close",
             f"A file in a writable directory {starting}. Any existing file is readable and writable. "
             f"Apply these fopen calls in order: {calls}. Writes are ASCII and succeed whenever the open succeeds. "
             "Close each successfully opened stream before the next call. How many bytes are in the file at the end?",
             size, oracle_size,
             "r preserves contents, w truncates before writing, and a appends (creating the file if absent).",
             "Apply each open, any payload write, and close before moving to the next operation.",
             "Track the file contents through the ordered mode sequence, then count the remaining bytes.")

    knn_sets = (
        ([(0, 0, 1), (2, 0, 1), (1, 2, 2), (4, 4, 2)], (1, 1), 3),
        ([(0, 1, 3), (3, 1, 3), (2, 3, 8), (5, 4, 8)], (2, 1), 3),
        ([(1, 0, 4), (0, 2, 4), (3, 0, 9), (0, 4, 9), (5, 0, 4)], (0, 0), 3),
    )
    for points, query, k in knn_sets:
        distances = sorted(( (x-query[0])**2 + (y-query[1])**2, label) for x, y, label in points)
        near = [label for _, label in distances[:k]]
        votes = {label: near.count(label) for label in set(near)}
        winner = max(votes, key=votes.get)
        # Independent vote count over all points inside the kth-distance ball.
        cutoff = distances[k-1][0]
        ball = [label for x, y, label in points if (x-query[0])**2 + (y-query[1])**2 <= cutoff]
        other_votes = {label: ball.count(label) for label in set(ball)}
        assert max(other_votes, key=other_votes.get) == winner and len(ball) == k
        _add(items, "knn_classifier",
             f"A 2D k-nearest-neighbours classifier uses squared Euclidean distance and k={k}. Training points (x, y, label) are {points}; query point is {query}. What numeric label wins the majority vote?",
             winner, max(other_votes, key=other_votes.get),
             "Compute squared distances and take the three nearest training points.",
             "Count labels among the nearest points; no distance ties occur at the cutoff.",
             "The label with the most votes is the predicted numeric label.")

    rnn_cases = (((1, (1, 2, 1)), (2, (1, 0, 2)), (1, (2, 1, 3))))
    for initial, inputs in rnn_cases:
        # h_t = 2*h_(t-1) + x_t
        state = initial
        for x in inputs:
            state = 2 * state + x
        expanded = initial * (2 ** len(inputs)) + sum(x * 2 ** (len(inputs)-i-1) for i, x in enumerate(inputs))
        _add(items, "rnn_intro",
             f"A simple recurrent unit starts with h0={initial} and updates h_t=2h_(t-1)+x_t for inputs, in order, {inputs}. What is the final hidden state?",
             state, expanded,
             "Apply the same state update once for each input, in order.",
             "Each step doubles the previous state and then adds the new input.",
             "Iterate through all inputs to obtain the final state.")

    attention_cases = (((3, 2, 1), (2, 5, 8)), ((4, 1, 1), (3, 9, 9)), ((2, 3, 1), (3, 5, 9)))
    for weights, values in attention_cases:
        assert sum(weights) == 6
        result = sum(w*v for w, v in zip(weights, values)) // 6
        independent = (weights[0]*values[0] + weights[1]*values[1] + weights[2]*values[2]) / 6
        assert independent.is_integer()
        _add(items, "attention_intro",
             f"An attention step assigns already-normalized weights {weights}/6 to values {values}, respectively. What weighted value is produced?",
             result, int(independent),
             f"Multiply each value by its weight: ({weights[0]}×{values[0]} + {weights[1]}×{values[1]} + {weights[2]}×{values[2]})/6.",
             "Use the stated normalized weights directly; no softmax is needed.",
             "Add the three weighted values and divide by 6.")

    # Guest reservations are whole GiB and must fit alongside fixed overhead.
    for total, overhead, reservation in ((16, 3, 4), (24, 5, 3), (32, 7, 5)):
        available = total - overhead
        guests = available // reservation
        checked = sum(1 for n in range(1, available + 1) if n * reservation <= available)
        _add(items, "virtualization_basics",
             f"A host has {total} GiB RAM. Its hypervisor reserves {overhead} GiB, and each identical guest requires {reservation} GiB reserved RAM. Ignoring all other limits, what is the maximum number of guests that fit?",
             guests, checked,
             f"First subtract the hypervisor's {overhead} GiB reservation, then allocate {reservation} GiB per guest.",
             "Only whole guests count; leftover RAM can remain unused.",
             "Divide available RAM by the per-guest reservation and take the whole-number floor.")


def generate():
    items = []
    _build(items)
    return items


if __name__ == "__main__":
    write_items(FAMILY, generate())
