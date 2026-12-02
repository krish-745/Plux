"""Item quality and deterministic-generation checks for the next physics wave."""

from collections import Counter

from evals.learning_loop.scale_next_physics import (
    _BANK,
    FORMS,
    GRAPH_SKILLS,
    SOURCE_ANCHORS,
    generate,
)
from kg.release import g1
from prototype.api.grading import parse_key


def test_seeded_batch_has_56_unique_gradable_items_and_four_forms_per_skill():
    first = generate(17)
    assert first == generate(17)
    assert first != generate(18)
    assert set(first) == {"common", "cs"}
    items = [item for rows in first.values() for item in rows]
    assert len(items) == 56
    assert len({item["id"] for item in items}) == 56
    assert all(item["id"].startswith("g_scale_next_physics_") for item in items)
    assert all(item["answer"] in "ABCD" and len(item["options"]) == 4 for item in items)
    assert all(len(set(item["options"])) == 4 for item in items)
    for skill in GRAPH_SKILLS:
        skill_items = [item for item in items if item["tests"] == [{"skill": skill, "w": 1.0}]]
        assert len(skill_items) == 8
        assert Counter(item["reasoning_form"] for item in skill_items) == Counter({form: 2 for form in FORMS})
        assert len({item["question_text"] for item in skill_items}) == 8
        assert all(item["solution"].strip() for item in skill_items)
        assert all(item["provenance"]["reference"].endswith(SOURCE_ANCHORS[skill]) for item in skill_items)
        assert all(len(item["distractor_explanations"]) == 4 for item in skill_items)
        assert all(item["distractor_explanations"][ord(item["answer"]) - 65] == "" for item in skill_items)
        assert all(item["needs_figure"] is False for item in skill_items)


def test_each_fixed_key_and_distractor_is_independently_classified():
    """The family bank stores the computed key and rejects any duplicate option."""
    for skill, rows in _BANK.items():
        assert len(rows) == 8
        for stem, key, wrong, explanations, solution in rows:
            assert stem and key and solution
            assert len(wrong) == len(explanations) == 3
            assert key not in wrong
            assert len(set([key, *wrong])) == 4
            assert all(explanations)


def test_every_item_passes_the_bank_shape_and_key_contract():
    for rows in generate().values():
        for item in rows:
            key = parse_key(item["format"], item["answer"], item["options"])
            assert key.gradable
            assert not g1({**item, "kind": "question"}, item)


def test_seed_type_is_strict():
    for seed in (True, 1.5, "2"):
        try:
            generate(seed)
        except TypeError:
            pass
        else:
            raise AssertionError(f"invalid seed accepted: {seed!r}")
