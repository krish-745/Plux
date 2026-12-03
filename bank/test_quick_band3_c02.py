import json
from fractions import Fraction
from pathlib import Path

from bank.families.quick_band3_c02.gen import FAMILY, generate


ROOT = Path(__file__).resolve().parents[1]
SKILLS = {"da_acf_pacf", "dav_multiple_regression", "ds_linear_regression", "game_as_lp",
          "generating_functions", "gibbs_sampling", "gradient_descent", "gram_schmidt_qr"}


def test_generated_rows_match_stored_rows_and_receipts():
    generated = generate(0)
    stored = [json.loads(line) for line in (ROOT / "bank" / "out" / f"{FAMILY}.jsonl").read_text().splitlines()]
    assert generated == stored
    assert len({row["id"] for row in generated}) == len(generated) == 24
    assert len({row["question_text"] for row in generated}) == len(generated)
    assert {row["tests"][0]["skill"] for row in generated} == SKILLS
    assert all(sum(row["difficulty_parts"].values()) == row["difficulty_raw"] == 8 for row in generated)
    for row in generated:
        exact = Fraction(row["key_receipt"]["value"])
        assert row["tolerance"] in (0, 0.0000005)
        rendered = Fraction(row["answer"])
        if row["tolerance"]:
            assert "Round to 6 decimal places." in row["question_text"]
            assert abs(rendered - exact) < Fraction(1, 2_000_000)
        else:
            assert rendered == exact and rendered.denominator == 1
        assert row["key_receipt"]["method"].startswith("independent:")


def test_each_skill_has_three_distinct_questions():
    rows = generate(0)
    counts = {skill: sum(row["tests"][0]["skill"] == skill for row in rows) for skill in SKILLS}
    assert counts == {skill: 3 for skill in SKILLS}
