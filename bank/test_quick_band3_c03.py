import json
from collections import Counter

from bank.families.quick_band3_c03.gen import FAMILY, generate


SKILLS = {
    "grid_approximation", "hamiltonian_monte_carlo", "hidden_markov_models",
    "lagrange_multipliers", "linear_homogeneous_recurrences", "matrix_inverse",
    "matrix_rank", "modelling_with_recurrences",
}


def test_generated_rows_match_stored_pack_and_all_checks_are_covered():
    from bank.common import OUT

    path = OUT / f"{FAMILY}.jsonl"
    stored = [json.loads(line) for line in path.read_text().splitlines()]
    assert sorted(generate(seed=0), key=lambda row: row["id"]) == stored
    assert stored == sorted(stored, key=lambda row: row["id"])
    assert len(stored) == 24
    assert len({row["id"] for row in stored}) == 24
    assert len({row["question_text"] for row in stored}) == 24
    counts = Counter((row["tests"][0]["skill"], "medium") for row in stored)
    assert set(skill for skill, _ in counts) == SKILLS
    assert all(counts[(skill, "medium")] == 3 for skill in SKILLS)
    methods = [row["key_receipt"]["method"] for row in stored]
    assert len(set(methods)) == len(methods)
    assert all(method.startswith(("grid_", "leapfrog_", "hmm_", "lagrange_", "recurrence_", "inverse_", "rank_", "nonadjacent_")) for method in methods)
    for row in stored:
        assert row["difficulty_raw"] == 8
        assert row["difficulty_parts"] == {"concepts": 2, "length": 2, "insight": 2, "calculation": 2}
        assert row["answer"] == row["key_receipt"]["value"]
        assert len(row["hint"]["nudge"].split()) <= 35
        assert len(row["hint"]["step"].split()) <= 80
        assert len(row["solution"]) > 0
        assert row["tolerance"] == (0.0005 if row["tests"][0]["skill"] == "grid_approximation" else 0)
        if row["tests"][0]["skill"] == "grid_approximation":
            assert len(row["answer"].partition(".")[2]) == 3
