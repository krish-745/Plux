"""Focused determinism and independent traversal checks for preorder questions."""

import json
from collections import Counter

from evals.learning_loop.preorder_questions import (
    FORM_IDS,
    GENERATOR_VERSION,
    SKILL,
    _tree,
    generate,
)


def _bytes(rows):
    return b"".join(
        json.dumps(row, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8") + b"\n"
        for row in rows
    )


def _recursive_oracle(tree):
    order = []

    def visit(node):
        if node is None:
            return
        order.append(node)
        left, right = tree[node]
        visit(left)
        visit(right)

    visit("A")
    return tuple(order)


def _stack_oracle(tree):
    order = []
    pending = ["A"]
    while pending:
        node = pending.pop()
        order.append(node)
        left, right = tree[node]
        if right is not None:
            pending.append(right)
        if left is not None:
            pending.append(left)
    return tuple(order)


def _key(row):
    return row["options"]["ABCD".index(row["answer"])]


def test_default_shape_forms_and_provenance_contract():
    rows = generate(seed=0)

    assert len(rows) == 12
    assert len({row["id"] for row in rows}) == 12
    assert all(row["id"].startswith("g_") for row in rows)
    assert len({row["form_id"] for row in rows}) == 12
    assert Counter(row["reasoning_form"] for row in rows) == Counter({form: 4 for form in FORM_IDS})
    for row in rows:
        assert row["generator_version"] == GENERATOR_VERSION
        assert row["format"] == "mcq"
        assert row["needs_figure"] is False
        assert row["question_text"] and row["solution"]
        assert row["tests"] == [{"skill": SKILL, "w": 1.0}]
        assert row["provenance"]["kind"] == "original"
        assert row["provenance"]["anchor"] == SKILL
        assert row["provenance"]["quote"] is False
        assert len(row["options"]) == 4
        assert len(set(row["options"])) == 4
        assert row["answer"] in "ABCD"

    assert all("preorder listing" in row["question_text"] for row in rows[:4])
    assert all("blank at position" in row["question_text"] for row in rows[4:8])
    assert all("satisfies root-left-right preorder" in row["question_text"] for row in rows[8:])


def test_seeded_output_is_byte_deterministic_and_seed_sensitive():
    assert _bytes(generate(seed=0)) == _bytes(generate(seed=0))
    assert _bytes(generate(seed=0)) != _bytes(generate(seed=1))


def test_twenty_pinned_seed_slot_answers():
    # One slot per seed pins both the deterministic tree stream and answer placement.
    expected = (
        (0, 0, "A → B → C → F → D → E → G"),
        (1, 7, "C"),
        (2, 2, "A → B → C → E → F → D"),
        (3, 9, "A → B → E → G → C → D → F"),
        (4, 4, "B"),
        (5, 11, "A → B → D → C → F → G → E"),
        (6, 6, "E"),
        (7, 1, "A → D → F → B → E → G → C"),
        (8, 8, "A → B → C → D → E"),
        (9, 3, "A → B → D → C → E"),
        (10, 10, "A → C → D → B → E → F"),
        (11, 5, "B"),
        (12, 0, "A → B → C → D → E"),
        (13, 7, "G"),
        (14, 2, "A → B → C → D → F → E"),
        (15, 9, "A → B → C → F → G → D → E"),
        (16, 4, "B"),
        (17, 11, "A → B → C → D → F → G → E"),
        (18, 6, "C"),
        (19, 1, "A → B → C → D → E → F"),
    )
    actual = tuple((seed, slot, _key(generate(seed)[slot])) for seed, slot, _ in expected)
    assert actual == expected


def test_recursive_and_stack_oracles_agree_and_keyed_order_is_correct():
    checked = Counter()
    for seed in range(1000):
        rows = generate(seed)
        for slot, row in enumerate(rows):
            tree = _tree(seed, slot)
            assert 5 <= len(tree) <= 7
            recursive = _recursive_oracle(tree)
            stacked = _stack_oracle(tree)
            assert recursive == stacked
            assert len(recursive) == len(tree) == len(set(recursive))
            assert set(recursive) == set(tree)

            form = row["reasoning_form"]
            if form == "find_missing_position":
                position = int(row["question_text"].split("blank at position ")[1].split(":", 1)[0])
                assert _key(row) == recursive[position - 1]
                assert set(row["options"]) <= set(tree)
            else:
                assert _key(row) == " → ".join(recursive)
            checked[form] += 1

    assert checked == Counter({form: 4000 for form in FORM_IDS})
