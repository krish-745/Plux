import json
from collections import Counter
from pathlib import Path

from bank.common import check_item
from bank.families.quick_band3_c08 import FAMILY, generate


EXPECTED = {
    ("ds_classification", "medium"): 3,
    ("edge_colouring", "medium"): 3,
    ("entailment_model_checking", "medium"): 3,
    ("fermat_euler", "medium"): 3,
    ("fol_inference", "medium"): 3,
    ("fol_representation", "medium"): 3,
    ("grammar_transformations", "medium"): 3,
    ("grammar_transformations", "hard"): 3,
}


def test_coverage_receipts_uniqueness_and_band_contract():
    items = generate(seed=0)
    coverage = Counter((item["tests"][0]["skill"], "hard" if item["difficulty_raw"] == 12 else "medium") for item in items)
    assert coverage == EXPECTED
    assert len(items) == 24
    assert len({item["id"] for item in items}) == len(items)
    assert len({item["question_text"] for item in items}) == len(items)
    for item in items:
        assert not check_item(item)
        band = "hard" if item["difficulty_raw"] == 12 else "medium"
        assert item["difficulty_raw"] == (12 if band == "hard" else 8)
        score = 3 if band == "hard" else 2
        assert item["difficulty_parts"] == dict(zip(("concepts", "length", "insight", "calculation"), (score,) * 4))
        assert item["format"] == "numeric"
        assert item["tolerance"] == 0
        assert item["answer"] == item["key_receipt"]["value"]
        assert item["checked_by"] != item["key_receipt"]["method"]
        assert float(item["answer"]) == item["answer_value"]
        assert set(item["hint"]) == {"nudge", "step"}
        assert len(item["hint"]["nudge"].split()) <= 35
        assert len(item["hint"]["step"].split()) <= 80


def test_generated_rows_match_stored_rows_and_exact_tolerance():
    items = generate(seed=0)
    output = Path(__file__).parent / "out" / f"{FAMILY}.jsonl"
    rows = [json.loads(line) for line in output.read_text(encoding="utf-8").splitlines()]
    assert rows == sorted(items, key=lambda item: item["id"])
    for item in items:
        answer = int(item["answer"])
        tolerance = item["tolerance"]
        accepts = lambda candidate: abs(candidate - answer) <= tolerance
        assert accepts(answer)
        assert not accepts(answer - 1)
        assert not accepts(answer + 1)


def test_representative_hand_checks():
    items = generate(seed=0)
    answers = {item["id"]: item["answer"] for item in items}
    assert answers["g_quick_band3_c08_fermat_euler_medium_01"] == "8"
    assert answers["g_quick_band3_c08_fermat_euler_medium_02"] == "1"
    assert answers["g_quick_band3_c08_fermat_euler_medium_03"] == "13"
    assert answers["g_quick_band3_c08_grammar_transformations_hard_01"] == "8"
    fol_items = [item for item in items if item["tests"][0]["skill"] == "fol_representation"]
    assert len(fol_items) == 3
    assert all("Finite interpretation:" in item["question_text"]
               and "Knowledge representation:" in item["question_text"]
               and "Explicit query:" in item["question_text"] for item in fol_items)
    assert [answers[item["id"]] for item in fol_items] == ["2", "3", "1"]
    modular_cases = ((7, 1005, 13, 12, 9, 8), (5, 1234, 12, 4, 2, 1), (7, 987, 15, 8, 3, 13))
    fermat_items = [item for item in items if item["tests"][0]["skill"] == "fermat_euler"]
    for item, (base, exponent, modulus, period, reduced, expected) in zip(fermat_items, modular_cases, strict=True):
        assert str(exponent) in item["question_text"]
        assert "show the reduced exponent" in item["question_text"]
        assert exponent % period == reduced
        assert pow(base, exponent, modulus) == expected == int(item["answer"])
