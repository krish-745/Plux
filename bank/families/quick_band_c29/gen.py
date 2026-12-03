"""Three medium numeric checks for each requested band-29 unit."""

import heapq
import math
import re

from bank.common import PARTS, write_items

FAMILY = "quick_band_c29"
MEDIUM = dict(zip(PARTS, (2, 2, 2, 2), strict=True))
FOUR_DP_TOLERANCE = 0.00005


def _item(skill, number, prompt, answer, independent, method, work, nudge, step, tolerance=0):
    if answer != independent:
        raise ValueError(f"independent check disagrees for {skill}/{number}")
    answer_text = str(answer)
    return {
        "id": f"g_{FAMILY}_{skill}_{number:02d}",
        "family": FAMILY,
        "question_text": prompt,
        "source_kind": "generated",
        "needs_figure": False,
        "format": "numeric",
        "answer": answer_text,
        "answer_value": float(answer),
        "tolerance": tolerance,
        "checked_by": method,
        "key_receipt": {"method": f"independent: {method}", "value": str(independent)},
        "solution": f"{work} The answer is {answer_text}.",
        "hint": {"nudge": nudge, "step": step},
        "tests": [{"skill": skill, "w": 1.0}],
        "difficulty_parts": MEDIUM.copy(),
        "difficulty_raw": 8,
    }


def _records(skill, rows):
    for number, row in enumerate(rows, 1):
        yield _item(skill, number, *row)


def bucket_sort():
    cases = [
        ([0.12, 0.77, 0.31, 0.52, 0.28, 0.91], 4),
        ([0.44, 0.08, 0.69, 0.41, 0.26, 0.83, 0.61], 5),
        ([0.95, 0.14, 0.36, 0.58, 0.33, 0.72, 0.05, 0.49], 6),
    ]
    rows = []
    for values, bucket_count in cases:
        # Bucket placement and prefix counts form the primary calculation.
        buckets = [[] for _ in range(bucket_count)]
        for value in values:
            buckets[min(bucket_count - 1, int(value * bucket_count))].append(value)
        answer = sum(map(len, buckets[:-1]))

        # Independent check: values below the final bucket's lower threshold.
        threshold = (bucket_count - 1) / bucket_count
        independent = sum(value < threshold for value in values)
        rows.append((
            f"Bucket sort places values in [0,1) into {bucket_count} equal-width buckets numbered 0 through {bucket_count - 1}. Values: {values}. How many values are strictly below the final bucket's lower boundary?",
            answer, independent, "bucket placement and threshold classification",
            f"Bucket counts are {[len(bucket) for bucket in buckets]}; the prefix before the last bucket is {answer}.",
            "The final bucket begins at (k−1)/k. Determine which values fall below that boundary.",
            f"Count all values in buckets 0 through {bucket_count - 2}, or classify them directly against the boundary.",
        ))
    return _records("bucket_sort", rows)


def c_compile_errors():
    cases = [
        [
            ("main", "main.c: In function 'main':\nmain.c:14:9: error: 'config' undeclared (first use in this function)"),
            ("main", "main.c:15:5: warning: unused variable 'status' [-Wunused-variable]"),
            ("load_config", "config.c:27:5: warning: conversion from 'long' to 'int' may change value [-Wconversion]"),
        ],
        [
            ("parse_row", "csv.c: In function 'parse_row':\ncsv.c:41:12: error: too few arguments to function 'strtol'"),
            ("parse_row", "csv.c:42:5: warning: assignment discards 'const' qualifier [-Wdiscarded-qualifiers]"),
            ("write_row", "csv.c: In function 'write_row':\ncsv.c:88:5: error: incompatible types when assigning to type 'FILE *' from type 'int'"),
        ],
        [
            ("init", "app.c: In function 'init':\napp.c:9:5: error: implicit declaration of function 'load_settings' [-Werror=implicit-function-declaration]"),
            ("init", "app.c:10:5: error: incompatible types when assigning to type 'int' from type 'char *'"),
            ("run", "app.c: In function 'run':\napp.c:31:5: warning: ignoring return value of 'write' declared with attribute 'warn_unused_result' [-Wunused-result]"),
        ],
    ]
    rows = []
    for blocks in cases:
        # Interpret GCC/Clang severity labels, then group errors by function.
        error_functions = {
            function for function, diagnostic in blocks
            if re.search(r": error:", diagnostic)
        }
        answer = len(error_functions)

        # Independently group each function's diagnostic block and mark whether
        # any line in that block contains a compiler error.
        grouped = {}
        for function, diagnostic in blocks:
            grouped.setdefault(function, []).append(diagnostic)
        independent = sum(
            any(": error:" in diagnostic for diagnostic in diagnostics)
            for diagnostics in grouped.values()
        )
        rendered = "\n".join(diagnostic for _, diagnostic in blocks)
        rows.append((
            f"These are representative C compiler diagnostics from one build:\n{rendered}\nWarnings need review, but only functions with an error diagnostic must be edited to make the build compile. How many distinct functions have at least one error?",
            answer, independent, "C diagnostic severity and function grouping",
            f"The error diagnostics occur in {sorted(error_functions)}. The warning-only function, if any, does not enter the count; there are {answer} affected functions.",
            "Read the severity after the file and line; warnings and errors have different build consequences.",
            "Group error diagnostics by the function context and count each affected function once.",
        ))
    return _records("c_compile_errors", rows)


def c_error_handling():
    cases = [
        ([("open config", "ok", "file"), ("allocate buffer", "ok", "buffer"),
          ("read config", "error", None), ("parse config", "not run", None)], ["buffer", "file"]),
        ([ ("open config", "error", None), ("allocate buffer", "not run", None)], ["buffer", "file"]),
        ([ ("open config", "ok", "file"), ("allocate buffer", "error", None),
           ("read config", "not run", None)], ["buffer", "file"]),
    ]
    rows = []
    for trace, cleanup_order in cases:
        acquired = set()
        for operation, status, resource in trace:
            if status == "not run":
                break
            if status == "error":
                break  # equivalent to setting rc and jumping to cleanup
            if resource is not None:
                acquired.add(resource)
        answer = sum(resource in acquired for resource in cleanup_order)

        # Independent receipt from the resource ownership table after the jump.
        acquired_before_exit = {resource for _, status, resource in trace
                                if status == "ok" and resource is not None}
        independent = len(set(cleanup_order) & acquired_before_exit)
        rendered = "; ".join(f"{name}={status}" for name, status, _ in trace)
        rows.append((
            f"A C routine initializes FILE *file=NULL and char *buffer=NULL, follows this checked call trace, and jumps to one cleanup label on the first error: {rendered}. The label calls free(buffer) and fclose(file), each only when its pointer is non-NULL. How many non-NULL resources are released?",
            answer, independent, "return-code branching and resource cleanup",
            f"Execution stops at the first error. Resources acquired before the jump are {sorted(acquired)}; cleanup releases {answer} non-NULL resource(s).",
            "Stop at the first failing call; later calls marked not run do not acquire resources.",
            "Follow successful acquisitions to the cleanup label, then count matching non-NULL pointers.",
        ))
    return _records("c_error_handling", rows)


def _simpson_upper_tail(z, intervals=20000):
    """Numerically integrate the standard normal density from z to 8."""
    left, right = z, 8.0
    width = (right - left) / intervals

    def density(value):
        return math.exp(-0.5 * value * value) / math.sqrt(2 * math.pi)

    total = density(left) + density(right)
    for index in range(1, intervals):
        weight = 4 if index % 2 else 2
        total += weight * density(left + index * width)
    return total * width / 3


def central_limit_theorem():
    cases = [(100, 0.5, 0.05, 1), (64, 0.4, 0.06, 0.8), (400, 0.3, 0.03, 2)]
    rows = []
    for n, mean, sd, z in cases:
        threshold = mean + z * sd / math.sqrt(n)
        prompt = (
            f"For a population with mean {mean} and standard deviation {sd}, take n={n}. "
            f"Using the CLT normal approximation, estimate P(sample mean > {threshold:.6f}). "
            "Give the probability rounded to 4 decimal places; answers within 0.00005 of the rounded value are accepted."
        )
        via_erfc = math.erfc(z / math.sqrt(2)) / 2
        via_integral = _simpson_upper_tail(z)
        answer = f"{via_erfc:.4f}"
        independent = f"{via_integral:.4f}"
        rows.append((
            prompt, answer, independent, "normal tail via erfc and Simpson integration",
            f"The sample mean standard error is {sd}/√{n}={sd / math.sqrt(n):.6f}; the threshold is z={z}. The erfc upper tail is {via_erfc:.8f}; Simpson integration gives {via_integral:.8f}.",
            "Standardize the sample-mean threshold using standard error σ/√n.",
            "For z standard errors above the mean, evaluate the standard normal upper tail and round to four decimals.",
            FOUR_DP_TOLERANCE,
        ))
    return _records("central_limit_theorem", rows)


def chromatic_polynomial():
    cases = [([4, 3], 3), ([3, 2, 3], 2), ([6, 4], 2)]
    rows = []
    for sizes, colors in cases:
        vertices, components = sum(sizes), len(sizes)
        answer = colors ** components * (colors - 1) ** (vertices - components)
        independent = math.prod(colors * (colors - 1) ** (size - 1) for size in sizes)
        rows.append((
            f"A forest consists of tree components with vertex counts {sizes}. Evaluate its chromatic polynomial at q={colors}.",
            answer, independent, "forest chromatic polynomial",
            f"A tree component of size s contributes q(q−1)^(s−1); multiplying the component factors gives {answer}.",
            "Each tree root may use any color; every other vertex must differ from its parent.",
            "Multiply q(q−1)^(s−1) for each component size s.",
        ))
    return _records("chromatic_polynomial", rows)


def _sweep_closest_squared(points):
    ordered = sorted(points)
    active = []
    best = math.inf
    for x, y in ordered:
        active = [(ax, ay) for ax, ay in active if (x - ax) ** 2 < best]
        for ax, ay in active:
            if (y - ay) ** 2 < best:
                best = min(best, (x - ax) ** 2 + (y - ay) ** 2)
        active.append((x, y))
    return best


def closest_pair_of_points():
    cases = [
        [(0, 0), (5, 1), (2, 2), (8, 7)],
        [(1, 1), (4, 5), (7, 1), (5, 4), (9, 6)],
        [(0, 0), (6, 0), (3, 4), (4, 5), (9, 9)],
    ]
    rows = []
    for points in cases:
        answer = _sweep_closest_squared(points)
        independent = min(
            (x1 - x2) ** 2 + (y1 - y2) ** 2
            for index, (x1, y1) in enumerate(points)
            for x2, y2 in points[index + 1:]
        )
        rows.append((
            f"Find the squared Euclidean distance of the closest pair among {points}; return d² without taking a square root.",
            answer, independent, "x-sweep closest-pair search",
            f"Sweep points in x order, dropping points farther than the current best x-distance; the smallest qualifying squared distance is {answer}.",
            "Sort by x coordinate and keep only candidates close enough to the current best distance.",
            "Compare squared Euclidean distances for active candidates and update the best distance.",
        ))
    return _records("closest_pair_of_points", rows)


def colouring_applications():
    cases = [
        [(1, 4), (2, 5), (4, 7), (5, 8)],
        [(0, 3), (1, 4), (2, 5), (3, 6), (5, 7)],
        [(1, 6), (2, 3), (3, 5), (5, 8), (6, 9)],
    ]
    rows = []
    for tasks in cases:
        answer = max(sum(start <= time < end for start, end in tasks)
                     for time in [start for start, _ in tasks])
        busy_ends, independent = [], 0
        for start, end in sorted(tasks):
            while busy_ends and busy_ends[0] <= start:
                heapq.heappop(busy_ends)
            heapq.heappush(busy_ends, end)
            independent = max(independent, len(busy_ends))
        rows.append((
            f"Tasks have half-open intervals {tasks}; overlapping tasks cannot share a resource. What is the minimum number of resources, the chromatic number of this interval graph?",
            answer, independent, "interval clique bound and greedy coloring",
            f"The peak overlap is {answer}; greedily reusing a resource after its prior task ends also uses {independent} resources.",
            "The maximum simultaneous overlap is a lower bound on the number of resources.",
            "Sweep start times and reuse a resource when its task has ended; interval graphs attain the peak overlap.",
        ))
    return _records("colouring_applications", rows)


def compiler_vs_interpreter():
    cases = [(12, 3, 1, 5), (20, 4, 1, 6), (15, 2, 1, 5)]
    rows = []
    for runs, compile_seconds, compiled_run_seconds, interpreted_run_seconds in cases:
        compiled_elapsed = compile_seconds
        for _ in range(runs):
            compiled_elapsed += compiled_run_seconds
        interpreted_elapsed = 0
        for _ in range(runs):
            interpreted_elapsed += interpreted_run_seconds
        answer = interpreted_elapsed - compiled_elapsed

        # Independent break-even ledger accumulates each run's saved time, then
        # charges the one-time translation before comparing elapsed totals.
        run_savings = sum(interpreted_run_seconds - compiled_run_seconds for _ in range(runs))
        independent = run_savings - compile_seconds
        rows.append((
            f"A program runs {runs} times. Compilation takes {compile_seconds} seconds once, and each compiled run takes {compiled_run_seconds} second(s). Interpreting one run takes {interpreted_run_seconds} seconds. By how many seconds is the compiled approach faster overall?",
            answer, independent, "translation and execution time ledger",
            f"Compiled timeline: {compile_seconds} seconds to translate plus {runs} runs at {compiled_run_seconds} seconds = {compiled_elapsed}. Interpreted timeline: {interpreted_elapsed}. Difference: {answer} seconds.",
            "Include the one-time compilation cost and every execution in both totals.",
            "Build each elapsed-time total across the stated number of runs, then subtract compiled from interpreted.",
        ))
    return _records("compiler_vs_interpreter", rows)


def generate(seed=0):
    if seed not in (0, None):
        raise ValueError("deterministic family accepts seed 0")
    makers = (
        bucket_sort, c_compile_errors, c_error_handling, central_limit_theorem,
        chromatic_polynomial, closest_pair_of_points, colouring_applications,
        compiler_vs_interpreter,
    )
    return [item for make in makers for item in make()]


if __name__ == "__main__":
    write_items(FAMILY, generate(0))
