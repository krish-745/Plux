"""Numeric quick checks for the objectively countable chunk 07 skills."""

import json
from itertools import combinations
from pathlib import Path

from bank.common import write_items

FAMILY = "quick_v42_c07"

CASES = {
    "closest_pair_of_points": [
        [((0, 0), (3, 4), (8, 1), (4, 5))],
        [((-2, 1), (2, 4), (7, 0), (6, 5))],
        [((1, 1), (5, 1), (3, 6), (9, 2))],
    ],
    "collision_free_protocols": [
        [(5, 3)],
        [(7, 5)],
        [(9, 2)],
    ],
    "colouring_applications": [
        [((1, 4), (2, 5), (4, 7), (3, 6))],
        [((0, 3), (1, 2), (2, 6), (4, 8), (5, 7))],
        [((2, 5), (3, 4), (4, 9), (6, 8), (1, 7))],
    ],
    "comparators": [
        [(3,)],
        [(5,)],
        [(8,)],
    ],
}


def _item(skill, index, data):
    if skill == "closest_pair_of_points":
        points = data[0]
        distances = [((x1 - x2) ** 2 + (y1 - y2) ** 2, (p, q))
                     for (p, (x1, y1)), (q, (x2, y2)) in combinations(enumerate(points), 2)]
        key, pair = min(distances)
        stem = (f"Points are numbered from 0 in this list: {list(points)}. Using squared Euclidean "
                f"distance (so no square root or rounding is used), what is the minimum squared distance "
                f"between two distinct points?")
        solution = f"The squared distances are {[(d, p) for d, p in distances]}; their minimum is {key}."
        hints = ("Use squared distance; the square root cannot change which pair is closest.",
                 "For each unordered point pair calculate (x1-x2)^2 + (y1-y2)^2, then take the minimum.")
        method = "pairwise squared-distance minimum"
    elif skill == "collision_free_protocols":
        (n, target) = data[0]
        polls = target + 1
        transfers = target
        bitmap_bits = n
        key = polls + transfers + bitmap_bits
        stem = (f"{n} stations are numbered 0 through {n-1}; station 0 holds the token initially and "
                f"station {target} is the first station that must transmit. Count one message per poll, "
                f"one per token handoff along the ring, and one transmitted bitmap bit per station. "
                f"How many transmissions are used by polling through station {target}, token passing to "
                f"station {target}, and one full bitmap, combined?")
        solution = f"Polling uses {target}+1={polls}; the ring needs {target} handoffs; the bitmap has {n} bits. Total: {polls}+{transfers}+{bitmap_bits}={key}."
        hints = ("Count transmissions under the stated conventions; do not count idle waiting time.",
                 "Poll stations 0 through target inclusive, count target ring edges from 0, then add n bitmap bits.")
        method = "protocol transmission formula"
    elif skill == "colouring_applications":
        intervals = data[0]
        events = sorted([(start, 1) for start, end in intervals] + [(end, -1) for start, end in intervals])
        active = peak = 0
        for _, delta in events:
            active += delta
            peak = max(peak, active)
        key = peak
        stem = (f"Register live ranges are the half-open intervals {list(intervals)} in instruction positions. "
                f"At an end position a range is no longer live, and at a start position it is live. "
                f"What is the maximum number of simultaneously live ranges (the number of registers required "
                f"by this interval allocation)?")
        solution = f"Sweeping endpoints with half-open intervals gives a peak live count of {key}; therefore {key} registers are required."
        hints = ("For interval allocation, only ranges live at the same instruction position conflict.",
                 "Sweep endpoints, removing ranges that end at a position before adding ranges that start there; record the peak.")
        method = "live-range endpoint sweep"
    else:
        (bits,) = data[0]
        limit = 1 << bits
        key = sum(x > y for x in range(limit) for y in range(limit))
        stem = (f"An unsigned {bits}-bit magnitude comparator receives every ordered input pair "
                f"(A, B) exactly once, with A and B independently ranging from 0 to {limit-1}. "
                f"How many input pairs produce A > B?")
        solution = f"For each A, exactly A values of B are smaller, so the count is 0+1+...+{limit-1}={key}."
        hints = ("The comparator output is determined by comparing the unsigned numeric values.",
                 "For a fixed A, B can be any integer from 0 through A-1; sum that count over A.")
        method = "enumerated unsigned comparator pairs"
    return {
        "id": f"g_{FAMILY}_{skill}_{index + 1:02d}", "family": FAMILY,
        "format": "numeric", "question_text": stem, "source_kind": "generated",
        "needs_figure": False, "checked_by": method,
        "key_receipt": {"method": method, "value": str(key)},
        "answer": str(key), "answer_value": float(key), "tolerance": 0,
        "solution": solution, "hint": {"nudge": hints[0], "step": hints[1]},
        "tests": [{"skill": skill, "w": 1.0}],
        "difficulty_parts": {"concepts": 2, "length": 2, "insight": 1, "calculation": 1},
        "difficulty_raw": 6,
    }


def generate():
    return [_item(skill, index, data)
            for skill, rows in CASES.items()
            for index, data in enumerate(rows)]


if __name__ == "__main__":
    write_items(FAMILY, generate())
