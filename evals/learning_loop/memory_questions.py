"""Original deterministic QB-01 memory hierarchy and locality questions."""

from __future__ import annotations

from fractions import Fraction
from hashlib import sha256

GENERATOR_VERSION = 1
FAMILY = "memory_questions"
SKILL = "memory_hierarchy"
FORM_IDS = ("temporal_locality", "spatial_locality", "expected_access_time", "lru_cache_trace")
_SOURCE = {
    "kind": "original",
    "title": "CSX07 cs skill map",
    "url": "kg/common/common/courses/CSX07.json",
    "anchor": "Memory hierarchy and locality",
    "reference": "PRD v2 04f §2 (QB-01)",
    "licence": "Original item; syllabus used for skill alignment only",
    "attribution": "Original stem authored for this family; no source wording copied.",
    "quote": False,
}


def _draw(seed: int, slot: int, name: str, high: int) -> int:
    data = f"{FAMILY}-v{GENERATOR_VERSION}:{seed}:{slot}:{name}".encode("ascii")
    return int.from_bytes(sha256(data).digest()[:8], "big") % high


def _locality_case(seed: int, slot: int, temporal: bool) -> tuple[list[int], int]:
    a = 100 + _draw(seed, slot, "base", 8) * 16
    b = a + 4
    if temporal:
        trace = [a, b, a, a, b, a]
        return trace, a
    trace = [a, a + 1, a + 2, b, b + 1, b + 2]
    return trace, a


def _cache_trace(seed: int, slot: int) -> tuple[list[int], int]:
    # Two cache lines, one word per block, fully associative LRU; keys are distinct.
    x = 10 + _draw(seed, slot, "x", 10)
    y, z = x + 20, x + 40
    patterns = ([x, y, x, z, y, x], [x, y, z, x, y, z], [x, y, x, y, z, x])
    return list(patterns[_draw(seed, slot, "pattern", len(patterns))]), 2


def _simulate_lru(trace: list[int], capacity: int) -> tuple[str, int, int]:
    """LRU simulator: ordered list from least to most recently used."""
    resident: list[int] = []
    marks: list[str] = []
    for block in trace:
        if block in resident:
            marks.append("H")
            resident.remove(block)
        else:
            marks.append("M")
            if len(resident) == capacity:
                resident.pop(0)
        resident.append(block)
    return " ".join(marks), marks.count("H"), marks.count("M")


def _independent_lru(trace: list[int], capacity: int) -> tuple[str, int, int]:
    """Independent check using timestamps rather than an ordered LRU list."""
    last_used: dict[int, int] = {}
    marks: list[str] = []
    for tick, block in enumerate(trace):
        if block in last_used:
            marks.append("H")
        else:
            marks.append("M")
            if len(last_used) == capacity:
                victim = min(last_used, key=last_used.__getitem__)
                del last_used[victim]
        last_used[block] = tick
    return " ".join(marks), marks.count("H"), marks.count("M")


def _case(seed: int, slot: int) -> tuple[str, str, int, str]:
    form = FORM_IDS[slot // 3]
    if form in ("temporal_locality", "spatial_locality"):
        trace, target = _locality_case(seed, slot, form == "temporal_locality")
        if form == "temporal_locality":
            answer = sum(value == target for value in trace[1:])
            stem = (f"A word-addressed program accesses addresses {', '.join(map(str, trace))} in order. "
                    f"For the word at address {target}, how many times is it reused after its first access? "
                    "Count repeated references to that exact word; do not infer a cache size.")
            solution = (
                f"Address {target} occurs {answer + 1} times, so it is reused {answer} times "
                "after the first access."
            )
        else:
            # A 4-word aligned cache block is specified; count later accesses to other
            # words in the same block as the first word's block.
            block = target // 4
            answer = sum(value // 4 == block and value != target for value in trace)
            stem = (
                f"A program accesses word addresses {', '.join(map(str, trace))} in order. "
                f"A cache transfers aligned blocks of 4 consecutive words. For the block containing address {target}, "
                "how many accesses are to a different word in that same block? This is the spatial-locality evidence."
            )
            solution = (
                f"The block containing {target} is [{block * 4}, {block * 4 + 3}]. "
                f"There are {answer} references to its other words."
            )
        return stem, solution, answer, form

    if form == "expected_access_time":
        # Local slots alter probabilities and latencies, all in integer ns.
        hit = 2 + _draw(seed, slot, "hit", 5)
        miss = 20 + _draw(seed, slot, "miss", 21)
        misses = 2 + 2 * _draw(seed, slot, "misses", 4)
        accesses = 10
        total = (accesses - misses) * hit + misses * miss
        answer = Fraction(total, accesses)
        stem = (f"A processor makes {accesses} memory accesses. A cache hit costs {hit} ns and a miss costs {miss} ns; "
                f"{misses} accesses miss. Treat these as the complete costs (no extra miss penalty). What is the expected "
                "access time per request in ns?")
        answer_text = _format_value(answer)
        solution = (
            f"Total time is {accesses - misses}×{hit} + {misses}×{miss} = {total} ns; "
            f"divide by {accesses} accesses to get {answer_text} ns."
        )
        return stem, solution, answer, form

    trace, capacity = _cache_trace(seed, slot)
    marks, hits, misses = _simulate_lru(trace, capacity)
    checked = _independent_lru(trace, capacity)
    if (marks, hits, misses) != checked:
        raise ArithmeticError(f"LRU check failed for seed={seed}, slot={slot}")
    stem = (
        f"A fully associative cache starts empty, holds {capacity} blocks, and uses LRU replacement. "
        "Each listed integer is a distinct one-word block address. On a hit, that block becomes most recently used. "
        f"For accesses {', '.join(map(str, trace))}, which H/M hit/miss sequence occurs?"
    )
    solution = f"Starting empty and applying LRU in order gives {marks} ({hits} hits, {misses} misses)."
    answer = marks
    return stem, solution, hits, form


def _build_row(seed: int, slot: int) -> dict:
    stem, solution, key_number, reasoning = _case(seed, slot)
    form = FORM_IDS[slot // 3]
    if form == "lru_cache_trace":
        trace, capacity = _cache_trace(seed, slot)
        key, _, _ = _simulate_lru(trace, capacity)
        choices = [key]
        for index in range(3):
            wrong = key.split()
            flip = index
            wrong[flip] = "M" if wrong[flip] == "H" else "H"
            candidate = " ".join(wrong)
            if candidate not in choices:
                choices.append(candidate)
        while len(choices) < 4:
            wrong = key.split()
            wrong[len(choices) - 1] = "M" if wrong[len(choices) - 1] == "H" else "H"
            candidate = " ".join(wrong)
            if candidate not in choices:
                choices.append(candidate)
    else:
        key = _format_value(key_number)
        choices = [key]
        distractor_values = (key_number - 1, key_number + 1, key_number + 2)
        for value in distractor_values:
            option = _format_value(value)
            if option not in choices:
                choices.append(option)
        value = key_number + 3
        while len(choices) < 4:
            option = _format_value(value)
            if option not in choices:
                choices.append(option)
            value += 1
    correct_index = _draw(seed, slot, "answer-position", 4)
    options = choices.copy()
    correct = options.pop(0)
    options.insert(correct_index, correct)
    seed_label = f"m{abs(seed)}" if seed < 0 else f"p{seed}"
    return {
        "id": f"g_{FAMILY}_v{GENERATOR_VERSION}_{form}_s{seed_label}_{slot + 1:02d}",
        "format": "mcq",
        "question_text": stem,
        "options": options,
        "answer": "ABCD"[correct_index],
        "solution": solution,
        "reasoning_form": reasoning,
        "tests": [{"skill": SKILL, "w": 1.0}],
        "needs_figure": False,
        "source": dict(_SOURCE),
        "checked_by": "independent_exact_trace_or_integer_arithmetic",
        "generator_version": GENERATOR_VERSION,
        "seed": seed,
    }


def _format_value(value: int | Fraction) -> str:
    if isinstance(value, Fraction):
        return str(value.numerator) if value.denominator == 1 else f"{value.numerator}/{value.denominator}"
    return str(value)


def generate(seed: int = 0) -> list[dict]:
    """Return twelve deterministic, original, figure-free memory hierarchy MCQs."""
    if not isinstance(seed, int):
        raise TypeError("seed must be an integer")
    return [_build_row(seed, slot) for slot in range(12)]
