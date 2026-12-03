from collections import Counter

from bank.families.quick_held_c02.gen import FAMILY, generate


def test_chunk_has_independent_keys_coverage_and_tight_tolerances():
    items = generate()
    assert len(items) == len({it["question_text"] for it in items})
    counts = Counter(it["tests"][0]["skill"] for it in items)
    assert set(counts) == {
        "cluster_evaluation", "decision_tree_intro", "feature_selection",
        "semi_supervised_learning", "generalised_coordinates_phase_space",
        "separable_linear_first_order", "isometric_scale_views",
    }
    assert all(n >= 3 for n in counts.values())
    by_id = {it["id"]: it for it in items}
    assert by_id["g_quick_held_c02_decision_tree_intro_01"]["answer"] == "2"
    assert "(b-a)/max(a,b)" in by_id["g_quick_held_c02_cluster_evaluation_01"]["question_text"]
    assert by_id["g_quick_held_c02_cluster_evaluation_01"]["answer"] == "0.6667"
    assert by_id["g_quick_held_c02_cluster_evaluation_03"]["answer"] == "-0.6250"
    assert [by_id[f"g_quick_held_c02_isometric_scale_views_{i:02d}"]["answer"] for i in (1, 2, 3)] == ["6", "24", "54"]
    assert [by_id[f"g_quick_held_c02_separable_linear_first_order_{i:02d}"]["answer"] for i in (1, 2, 3)] == ["16", "54", "16"]
    assert all(it["question_text"].count("rounded") == 1 for it in items if "." in it["answer"])
    for it in items:
        assert it["family"] == FAMILY and it["format"] == "numeric"
        assert it["key_receipt"]["value"] == it["answer"]
        assert float(it["answer"]) == it["answer_value"]
        assert set(it["hint"]) == {"nudge", "step"}
        assert it["solution"].endswith(f'The result is {it["answer"]}.')
        key = float(it["answer"])
        unit = 10 ** -4 if "." in it["answer"] else 1
        expected_tolerance = 0.00005 if "." in it["answer"] else 0
        assert it["tolerance"] == expected_tolerance
        assert abs(key-key) <= it["tolerance"]
        assert abs((key + unit)-key) > it["tolerance"]
        assert abs((key - unit)-key) > it["tolerance"]
