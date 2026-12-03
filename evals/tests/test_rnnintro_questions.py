"""Bounded deterministic and independent-oracle checks for scalar RNN questions."""

import json
from collections import Counter

from evals.learning_loop.rnnintro_questions import FORMS, _case, generate

PINNED_SEED_KEYS = (
    (0, 0, 2),
    (1, 7, 0),
    (2, 2, 34),
    (3, 9, 0),
    (4, 4, 4),
    (5, 11, 0),
    (6, 6, 1),
    (7, 1, 16),
    (8, 8, -27),
    (9, 3, 62),
    (10, 10, 0),
    (11, 5, 0),
    (12, 0, 81),
    (13, 7, 0),
    (14, 2, 48),
    (15, 9, 0),
    (16, 4, 0),
    (17, 11, -9),
    (18, 6, 3),
    (19, 1, 46),
)

def _serialize(rows: list[dict]) -> bytes:
    return b"\n".join(json.dumps(row, sort_keys=True).encode() for row in rows)

def _simulate(a: int, b: int, h0: int, xs: tuple[int, ...]) -> int:
    """Independent literal recurrence loop, deliberately unlike closed-form expansion."""
    state = h0
    for value in xs:
        state = a * state + b * value
    return state


def _oracle(form: str, p: dict) -> int:
    xs = p["inputs"]
    if form == "final_state":
        return _simulate(p["a"], p["b"], p["h0"], xs)
    if form == "missing_input":
        target = _simulate(p["a"], p["b"], p["h0"], (xs[0], p["missing"], xs[2]))
        matches = [
            value
            for value in range(5)
            if _simulate(p["a"], p["b"], p["h0"], (xs[0], value, xs[2])) == target
        ]
        assert len(matches) == 1
        return matches[0]
    listed = _simulate(p["a"], p["b"], 0, xs)
    reordered = _simulate(p["a"], p["b"], 0, tuple(reversed(xs)))
    return listed - reordered


def _key(row: dict) -> int:
    return int(row["options"]["ABCD".index(row["answer"])])


def test_candidate_contract_and_reproducibility():
    rows = generate(seed=0)
    assert len(rows) == 12
    assert len({row["id"] for row in rows}) == 12
    assert Counter(row["reasoning_form"] for row in rows) == Counter(dict.fromkeys(FORMS, 4))
    assert _serialize(generate(seed=0)) == _serialize(generate(seed=0))
    assert _serialize(generate(seed=0)) != _serialize(generate(seed=1))
    for row in rows:
        assert row["id"].startswith("g_")
        assert row["format"] == "mcq"
        assert row["question_text"] and row["solution"]
        assert len(row["options"]) == len(set(row["options"])) == 4
        assert row["answer"] in "ABCD"
        assert row["needs_figure"] is False
        assert row["tests"] == [{"skill": "rnn_intro", "w": 1.0}]
        assert row["provenance"]["kind"] == "original"


def test_twenty_pinned_seed_answers():
    actual = []
    for seed in range(20):
        slot = seed * 7 % 12
        row = generate(seed)[slot]
        actual.append((seed, slot, _key(row)))
    assert actual == list(PINNED_SEED_KEYS)


def test_one_thousand_varied_unrolled_vs_simulated_checks():
    """One pinned slot per varied seed compares unrolling to literal simulation."""
    checked = Counter()
    for seed in range(1000):
        slot = (seed * 7 + seed // 11) % 12
        row = generate(seed)[slot]
        params = _case(seed, slot)
        assert _key(row) == _oracle(row["reasoning_form"], params)
        checked[row["reasoning_form"]] += 1
    assert sum(checked.values()) == 1000
    assert set(checked) == set(FORMS)
