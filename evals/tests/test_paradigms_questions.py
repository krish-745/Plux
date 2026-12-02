"""Finite exhaustive checks for the authored paradigms MCQ bank."""

from evals.learning_loop.paradigms_questions import generate


def _key_text(row):
    return row["options"]["ABCD".index(row["answer"])]


def test_twenty_pins_cover_all_twelve_authored_cases():
    # The bank is finite: these 12 unique cases are the complete variant space.
    # Repeating the pin pass 20 times exercises the same authored keys without
    # claiming that repeated cases are novel seed variants.
    expected = [_key_text(row) for row in generate(seed=0)]
    assert len(expected) == 12
    for _ in range(20):
        assert [_key_text(row) for row in generate(seed=0)] == expected


def test_all_finite_cases_have_one_independently_checkable_key():
    rows = generate(seed=0)
    assert len(rows) == 12
    independently_derived = {
        "classify_pre_execution_translation": "Pre-execution translation",
        "classify_runtime_interpretation": "Runtime interpretation",
        "distinguish_stages": "There is pre-execution translation and runtime interpretation, at different stages",
        "classify_contract_evidence": "Pre-execution translation is specified; runtime interpretation of the original source is not",
        "classify_object_encapsulation": "Data and related behavior are encapsulated in objects",
        "classify_procedures_over_data": "Procedures operate on data stored separately from those procedures",
        "classify_object_workflow": "An object combines its data with related behavior",
        "classify_procedure_workflow": "A procedure acts on separate data",
        "separate_execution_and_style_axes": "P specifies pre-execution translation and Q runtime interpretation; X is object-encapsulated and Y is procedural over separate data",
        "multiple_implementations_independent_style": "Execution implementation and programming style are independent choices in this contract",
        "enumerate_cartesian_pairings": "Four; the execution choice does not determine the style choice",
        "map_evidence_to_two_axes": "R and S differ on execution; either can use either object or procedural organization",
    }
    for row in rows:
        options = row["options"]
        assert len(options) == 4
        assert len(set(options)) == 4
        assert row["answer"] in "ABCD"
        assert options["ABCD".index(row["answer"])] == row["solution"]
        assert row["solution"] == independently_derived[row["reasoning_form"]]
        assert row["reasoning_form"]
        assert row["needs_figure"] is False
        assert row["mcq"] is True
        assert row["tests"] == [{"skill": "programming_paradigms_overview", "w": 1.0}]
    forms = {row["reasoning_form"] for row in rows}
    assert {"classify_pre_execution_translation", "classify_runtime_interpretation"} <= forms
    assert {"classify_object_encapsulation", "classify_procedures_over_data"} <= forms
    assert "separate_execution_and_style_axes" in forms


def test_thousand_seeds_do_not_relabel_identical_finite_cases_as_new():
    baseline = generate(seed=0)
    baseline_signature = [(row["id"], row["question_text"], tuple(row["options"]), row["answer"]) for row in baseline]
    for seed in range(1000):
        candidate = generate(seed=seed)
        signature = [(row["id"], row["question_text"], tuple(row["options"]), row["answer"]) for row in candidate]
        assert signature == baseline_signature


def test_bank_shape_and_stable_ids():
    first = generate(seed=41)
    second = generate(seed=41)
    assert first == second
    assert len({row["id"] for row in first}) == 12
    assert all(row["id"].startswith("g_") for row in first)
    assert all(row["format"] == "mcq" for row in first)
