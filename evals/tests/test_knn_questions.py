"""Shape, determinism, and independent exact-distance checks for KNN eval items."""

from collections import Counter

from evals.learning_loop.knn_questions import FORMS, generate


def _oracle_1d(points, query, k):
    # Independent rank oracle: tuples make distance and label ordering explicit;
    # fixtures used here have no distance ties.
    ranked = sorted((sum((a - b) ** 2 for a, b in zip(point, query, strict=True)), label) for point, label in points)
    nearest = [label for _, label in ranked[:k]]
    return max(sorted(set(nearest)), key=nearest.count), ranked


def test_family_shape_forms_and_seeded_identity():
    rows = generate(0)
    assert len(rows) == 12
    assert Counter(row["reasoning_form"] for row in rows) == Counter({form: 4 for form in FORMS})
    assert len({row["id"] for row in rows}) == 12
    assert rows == generate(0)
    assert rows != generate(1)
    for row in rows:
        assert row["id"].startswith("g_")
        assert row["format"] == "mcq"
        assert len(row["options"]) == 4 and len(set(row["options"])) == 4
        assert row["answer"] in "ABCD"
        assert row["options"]["ABCD".index(row["answer"])]
        assert row["solution"] and row["question_text"]
        assert row["tests"] == [{"skill": "knn_classifier", "w": 1.0}]
        assert row["provenance"]["kind"] == "original"
        assert row["needs_figure"] is False


def test_twenty_pinned_keys_cover_all_slots():
    pinned = [
        (0, 0, "red"),
        (1, 7, "The nearest point changes from (2, 0), labeled B, to (0, 10), labeled A."),
        (2, 2, "red"),
        (3, 9, "A"),
        (4, 4, "A"),
        (5, 11, "A"),
        (6, 6, "A"),
        (7, 1, "red"),
        (8, 8, "A"),
        (9, 3, "red"),
        (10, 10, "A"),
        (11, 5, "B"),
        (12, 0, "red"),
        (13, 7, "The nearest point changes from (2, 0), labeled B, to (0, 10), labeled A."),
        (14, 2, "red"),
        (15, 9, "A"),
        (16, 4, "A"),
        (17, 11, "A"),
        (18, 6, "A"),
        (19, 1, "red"),
    ]
    assert {slot for _, slot, _ in pinned} == set(range(12))
    for seed, slot, expected in pinned:
        row = generate(seed)[slot]
        assert row["options"]["ABCD".index(row["answer"])] == expected


def test_exhaustive_rank_oracle_for_one_thousand_seeds():
    for seed in range(1000):
        rows = generate(seed)
        # Four label-vote examples per seed.
        for slot in (0, 1, 2, 3):
            shift = int(rows[slot]["question_text"].split("query ")[1].split()[0])
            points = [((-1 + shift,), "red"), ((2 + shift,), "blue"), ((3 + shift,), "red"), ((4 + shift,), "blue")]
            key, ranked = _oracle_1d(points, (shift,), 3)
            assert ranked[0][0] == 1 and ranked[1][0] == 4
            row = rows[slot]
            assert row["options"]["ABCD".index(row["answer"])] == key

        # Independently rank the fixed training set, then flip only the
        # second-nearest point's label and recompute the majority.
        for slot in (8, 9, 10, 11):
            row = rows[slot]
            assert row["reasoning_form"] == "changed_example"
            shift = int(row["question_text"].split("query ")[1].split()[0].rstrip(","))
            points = [((-1 + shift,), "A"), ((2 + shift,), "B"), ((3 + shift,), "B"), ((4 + shift,), "A")]
            ranked = sorted(
                (sum((a - b) ** 2 for a, b in zip(point, (shift,), strict=True)), label, point)
                for point, label in points
            )
            original_second = ranked[1][1]
            flipped = "A" if original_second == "B" else "B"
            votes = [flipped if index == 1 else label for index, (_, label, _) in enumerate(ranked[:3])]
            key = max(sorted(set(votes)), key=votes.count)
            assert row["options"]["ABCD".index(row["answer"])] == key


def test_k_change_and_feature_scaling_reasoning():
    rows = generate(17)
    for slot, expected in ((4, "A"), (5, "B")):
        key, _ = _oracle_1d([((-1,), "A"), ((2,), "B"), ((3,), "B"), ((4,), "A")], (0,), 1 if slot == 4 else 3)
        assert key == expected
        assert rows[slot]["options"]["ABCD".index(rows[slot]["answer"])] == key
    tied = rows[6]
    assert "ties are resolved alphabetically" in tied["question_text"]
    assert tied["options"]["ABCD".index(tied["answer"])] == "A"
    # Independent distances are both one; the prompt's explicit label rule selects A.
    assert [(-1 - 0) ** 2, (1 - 0) ** 2] == [1, 1]

    scaling = rows[7]
    assert scaling["options"]["ABCD".index(scaling["answer"])] == (
        "The nearest point changes from (2, 0), labeled B, to (0, 10), labeled A."
    )
    before = [(0 - 0) ** 2 + (10 - 0) ** 2, (2 - 0) ** 2 + (0 - 0) ** 2]
    after = [(0 - 0) ** 2 + (10 * 0.1 - 0) ** 2, (2 - 0) ** 2 + (0 * 0.1 - 0) ** 2]
    assert before == [100, 4] and after == [1, 4]
