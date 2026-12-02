from fractions import Fraction

import pytest

from evals.learning_loop import stressstrain_questions as q


def independent(form, p):
    """Equations rearranged independently from the generator's solver."""
    if form == "infer_modulus":
        strain = Fraction(p["strain_micro"], 1_000_000)
        stress_pa = p["stress_mpa"] * 1_000_000
        modulus_pa = Fraction(stress_pa, 1) / strain
        return modulus_pa / 1_000_000_000
    if form == "predict_extension":
        force_n = p["load_kn"] * 1000
        area_m2 = Fraction(p["area_mm2"], 1_000_000)
        modulus_pa = p["modulus_gpa"] * 1_000_000_000
        length_m = Fraction(p["length_mm"], 1000)
        extension_m = Fraction(force_n, 1) * length_m / (area_m2 * modulus_pa)
        return extension_m * 1000
    # Directly compare extension after/before from δ=PL/(AE).
    return Fraction(p["load_factor"] * p["length_factor"],
                    p["area_factor"] * p["modulus_factor"])


@pytest.mark.parametrize("seed", list(range(20)))
def test_seed_pins_are_deterministic_and_well_formed(seed):
    rows = q.generate(seed)
    assert rows == q.generate(seed)
    assert len(rows) == 12
    assert len({row["id"] for row in rows}) == 12
    assert {row["reasoning_form"] for row in rows} == set(q.FORMS)
    assert [sum(row["answer"] == letter for row in rows) for letter in "ABCD"] == [3, 3, 3, 3]
    for row in rows:
        assert row["id"].startswith("g_")
        assert row["format"] == "mcq"
        assert len(row["options"]) == 4
        assert all(isinstance(option, str) for option in row["options"])
        assert len(set(row["options"])) == 4
        assert row["answer"] in "ABCD"
        assert row["worked_solution"]
        assert row["tests"] == [{"skill": "stress_strain_relation", "w": 1.0}]
        assert row["needs_figure"] is False
        assert row["provenance"]["quote"] is False


@pytest.mark.parametrize("form", q.FORMS)
def test_exact_solver_matches_independent_equation_for_1000_cases(form):
    for i in range(1000):
        seed = (i * 104729) - 500_000
        slot = {"infer_modulus": 0, "predict_extension": 4, "geometry_scaling": 8}[form]
        p = q._parameters(seed, slot + i % 4, form)
        assert q._solver(form, p) == independent(form, p)


def test_questions_use_expected_mec_context_and_explicit_assumptions():
    rows = q.generate(0)
    assert q._PROVENANCE["url"] == "kg/common/common/courses/MEX04.json"
    assert all("small-strain linear-elastic" in row["question_text"] for row in rows)
    assert all("engineering" in row["question_text"] for row in rows[:4])
    assert all("mm" in row["question_text"] and "GPa" in row["question_text"] for row in rows[4:8])
