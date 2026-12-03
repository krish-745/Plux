"""Deterministic contract and independent checks for memory questions."""

import re
from collections import Counter
from fractions import Fraction

from evals.learning_loop.memory_questions import FORM_IDS, generate


def _answer_value(row: dict) -> str:
    return row["options"]["ABCD".index(row["answer"])]


def _independent_timestamp_lru(trace: list[int], capacity: int) -> str:
    last: dict[int, int] = {}
    result = []
    for tick, block in enumerate(trace):
        hit = block in last
        result.append("H" if hit else "M")
        if not hit and len(last) == capacity:
            del last[min(last, key=last.get)]
        last[block] = tick
    return " ".join(result)


def _verify_row(row: dict) -> None:
    stem = row["question_text"]
    actual = _answer_value(row)
    if row["reasoning_form"] == "temporal_locality":
        trace = [int(x) for x in re.search(r"accesses addresses ([\d, ]+) in order", stem).group(1).split(", ")]
        target = int(re.search(r"For the word at address (\d+)", stem).group(1))
        assert actual == str(sum(x == target for x in trace[1:]))
    elif row["reasoning_form"] == "spatial_locality":
        trace = [int(x) for x in re.search(r"word addresses ([\d, ]+) in order", stem).group(1).split(", ")]
        target = int(re.search(r"containing address (\d+)", stem).group(1))
        block = target // 4
        assert actual == str(sum(x // 4 == block and x != target for x in trace))
    elif row["reasoning_form"] == "expected_access_time":
        hit, miss, count = map(
            int, re.search(r"hit costs (\d+) ns and a miss costs (\d+) ns; (\d+) accesses miss", stem).groups()
        )
        exact = Fraction((10 - count) * hit + count * miss, 10)
        expected = str(exact.numerator) if exact.denominator == 1 else f"{exact.numerator}/{exact.denominator}"
        assert actual == expected
    else:
        capacity = int(re.search(r"holds (\d+) blocks", stem).group(1))
        trace = [int(x) for x in re.search(r"accesses ([\d, ]+), which H/M", stem).group(1).split(", ")]
        assert actual == _independent_timestamp_lru(trace, capacity)


def test_candidate_contract_forms_provenance_and_determinism():
    rows = generate(seed=0)
    assert len(rows) == 12
    assert len({row["id"] for row in rows}) == 12
    assert Counter(row["reasoning_form"] for row in rows) == Counter({form: 3 for form in FORM_IDS})
    assert rows == generate(seed=0)
    assert rows != generate(seed=1)
    for row in rows:
        assert row["id"].startswith("g_")
        assert row["format"] == "mcq"
        assert len(row["options"]) == 4 and len(set(row["options"])) == 4
        assert row["answer"] in "ABCD"
        assert row["solution"]
        assert row["tests"] == [{"skill": "memory_hierarchy", "w": 1.0}]
        assert row["source"]["kind"] == "original"
        assert row["source"]["anchor"] == "Memory hierarchy and locality"
        assert row["source"]["quote"] is False
        assert row["needs_figure"] is False
        _verify_row(row)


def test_twenty_pinned_seed_keys():
    expected = (
        (0, 0, "3"),
        (1, 1, "3"),
        (2, 2, "3"),
        (3, 3, "2"),
        (4, 4, "2"),
        (5, 5, "2"),
        (6, 6, "87/5"),
        (7, 7, "67/5"),
        (8, 8, "118/5"),
        (9, 9, "M M M M M M"),
        (10, 10, "M M H M M M"),
        (11, 11, "M M M M M M"),
        (12, 0, "3"),
        (13, 1, "3"),
        (14, 2, "3"),
        (15, 3, "2"),
        (16, 4, "2"),
        (17, 5, "2"),
        (18, 6, "44/5"),
        (19, 7, "9"),
    )
    actual = [(seed, seed % 12, _answer_value(generate(seed)[seed % 12])) for seed, _, _ in expected]
    assert actual == list(expected)


def test_one_thousand_varied_seeds_with_independent_trace_and_arithmetic_checks():
    seen_stems = set()
    for seed in range(1000):
        rows = generate(seed)
        assert len(rows) == 12
        for row in rows:
            _verify_row(row)
            seen_stems.add(row["question_text"])
    assert 0 < len(seen_stems) < 12000  # Parameter domains are intentionally finite.
