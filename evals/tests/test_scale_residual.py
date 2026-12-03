"""Shape, determinism, distinctness and independent arithmetic checks for residual items."""
import json
from collections import Counter
from pathlib import Path

from evals.learning_loop.scale_residual import FORMS, SKILLS, generate


def _correct(item):
    return item["options"]["ABCD".index(item["answer"])]


def test_seeded_shape_options_and_reasoning_coverage():
    for seed in range(12):
        groups = generate(seed)
        assert groups == generate(seed)
        assert set(groups) == {"cs"}
        rows = [item for items in groups.values() for item in items]
        assert len(rows) == 50
        assert len({row["id"] for row in rows}) == 50
        assert len({row["question_text"] for row in rows}) == 50
        by_skill = {skill: [] for skill in SKILLS}
        for row in rows:
            assert row["id"].startswith("g_scale_residual_")
            assert row["format"] == "mcq"
            assert len(row["options"]) == len(set(row["options"])) == 4
            assert row["answer"] in "ABCD"
            assert _correct(row)
            assert row["solution"].strip()
            assert row["needs_figure"] is False
            assert row["provenance"]["kind"] == "original"
            assert row["provenance"]["quote"] is False
            assert row["tests"][0]["w"] == 1.0
            assert set(row["distractor_explanations"]) == set("ABCD") - {row["answer"]}
            assert all(len(reason.strip()) >= 25 for reason in row["distractor_explanations"].values())
            by_skill[row["tests"][0]["skill"]].append(row)
        assert set(by_skill) == set(SKILLS)
        for skill, items in by_skill.items():
            assert len(items) == 10
            assert set(row["reasoning_form"] for row in items) == set(FORMS[skill])
            assert Counter(row["reasoning_form"] for row in items) == Counter({form: n for form, n in zip(FORMS[skill], (4, 3, 3))})
    assert generate(0) != generate(1)


def test_fixed_answer_calculations_and_assumptions():
    items = [item for group in generate(9).values() for item in group]
    for item in items:
        skill = item["tests"][0]["skill"]
        form = FORMS[skill].index(item["reasoning_form"])
        variant = int(item["id"].rsplit("v", 1)[1]) - 1
        answer = _correct(item)
        if skill == "mips_branches_procedures" and form == 0:
            start, limit = variant + 2, 2 * variant + 5
            assert f"executes {limit-start} times" in answer
        elif skill == "mips_branches_procedures" and form == 1:
            assert (
                "Save the incoming $ra before calling R",
                "`jr $ra`",
                "`lw $ra,4($sp)`, then `addi $sp,$sp,8`, then `jr $ra`.",
            )[variant] in answer
        elif skill == "mips_branches_procedures" and form == 2:
            index, base = variant + 1, 0x1000 + 4 * variant
            assert f"0x{base+4*index:04X}" in answer
        elif skill == "data_communication_basics" and form == 0:
            assert f"{2*(variant+2)} kbaud" in answer
        elif skill == "data_communication_basics" and form == 1:
            assert f"{variant+3} kbit/s" in answer
        elif skill == "data_communication_basics" and form == 2:
            assert f"10^{variant+2}" in answer
        elif skill == "rules_of_inference" and form == 0:
            assert ("modus ponens", "modus tollens", "hypothetical syllogism", "disjunctive syllogism")[variant] in answer
        elif skill == "rules_of_inference" and form == 1:
            assert "Countermodel:" in answer
        elif skill == "rules_of_inference" and form == 2:
            assert ("∃x (R(x)∧¬S(x))", "∃x (¬A(x)∨¬B(x))", "∃x ∀y ¬T(x,y)")[variant] in answer
        elif skill == "structural_induction_recursion" and form == 2:
            assert f"{variant+2} leaves" in answer
            assert f"{variant+1} binary constructor nodes" in answer
        elif skill == "logical_clocks" and form == 0:
            local, remote = ((2, 5), (3, 6), (4, 8), (7, 9))[variant]
            assert f"{max(local, remote)+1}" in answer
    assert all("delay slots" in item["question_text"] and "disabled" in item["question_text"] and "pseudo-instructions" in item["question_text"] for item in items if item["tests"][0]["skill"] == "mips_branches_procedures")


def test_ids_and_stems_do_not_overlap_existing_question_bank():
    root = Path(__file__).resolve().parents[2]
    path = root / "seed_data/kg/cs/kg_questions.json"
    existing_ids, existing_stems = set(), set()
    with path.open(encoding="utf-8") as source:
        bank = json.load(source)
    rows_in_bank = bank if isinstance(bank, list) else bank.values()
    for row in rows_in_bank:
        if isinstance(row, dict):
            existing_ids.add(row.get("id"))
            if row.get("question_text"):
                existing_stems.add(row["question_text"])
    rows = [item for group in generate(0).values() for item in group]
    assert not ({item["id"] for item in rows} & existing_ids)
    assert not ({item["question_text"] for item in rows} & existing_stems)
