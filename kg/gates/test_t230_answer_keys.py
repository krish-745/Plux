import sys
from copy import deepcopy
from unittest.mock import MagicMock

import pytest

from kg import load_pg, release
from kg.gates import t230_answer_keys as t230


def question(item):
    return {
        "id": item, "kind": "question", "format": "numeric", "source": "pyq",
        "question_text": "What is the sum of 20 and 22?", "difficulty": 1, "stem_id": None,
    }


def candidate(q, blind_key="42"):
    return {
        "graph": "me", "item_id": q["id"], "prompt_sha256": t230.question_digest(q, {}, None),
        "answer": "42", "solution": "Add 20 and 22 to get 42.",
        "nudge": "Use addition.", "step": "Start at 20 and add 22.",
        "receipt": {
            "kind": "model_agreement", "models": ["solver-a", "solver-b"],
            "answers": ["42", blind_key],
        },
    }


def test_overlay_satisfies_seed_serving_and_completeness_gate(tmp_path, monkeypatch):
    good, disputed = question("good"), question("disputed")
    quarantine = {"groups": [{"graph": "me", "source": "pyq", "ids": ["good", "disputed"]}]}
    seed = tmp_path / "seed"
    (seed / "me").mkdir(parents=True)
    t230.write_json(seed / "me" / "kg_questions.json", [good, disputed])
    t230.write_json(seed / "me" / "kg_edges.json", [
        {"type": "tests", "src": "good", "dst": "addition"},
        {"type": "tests", "src": "disputed", "dst": "disputed_skill"},
    ])
    t230.write_json(seed / "me" / "kg_skills.json", [{"id": "addition"}, {"id": "disputed_skill"}])
    monkeypatch.setattr(release, "g3_serving_quarantine", set)
    out = tmp_path / "staged"
    summary = t230.run(
        release, seed, quarantine, [candidate(good), candidate(disputed, "43")], out,
    )
    assert summary["coverage"]["me"] == {"v55": 0, "with_overlay": 1}
    assert t230.read_jsonl(out / "kg/gates/t230_t208_review.jsonl") == [{
        "graph": "me", "item_id": "disputed", "reason": "solver_disagreement", "review_queue": "T208",
        "review_state": "pending", "source": "pyq",
    }]
    assert release.read("me", "kg_answers", seed) == []

    monkeypatch.setattr(release, "COMPLETENESS_QUARANTINE", out / "kg/gates/served_completeness_quarantine.json")
    monkeypatch.setattr(release, "latest", lambda: (None, None))
    monkeypatch.setitem(sys.modules, "release", release)
    assert release.completeness_quarantine() == {"disputed"}
    conn = MagicMock()
    staged_seed = out / "seed_data/kg"
    load_pg.stamp(conn, ["me"], staged_seed)
    updates = conn.cursor.return_value.__enter__.return_value.executemany.call_args.args[1]
    assert {item: hidden for _, hidden, _, _, item in updates} == {"good": False, "disputed": True}
    [answer] = release.read("me", "kg_answers", staged_seed)
    [hints] = release.read("me", "kg_hints", staged_seed)
    assert answer["answer"] == "42" and answer["solution"]
    assert hints["nudge"] and hints["step"]
    assert next(fails for q, fails, *_ in release.judge("me", staged_seed) if q["id"] == "good") == []


@pytest.mark.parametrize(("mutate", "reason"), [
    (lambda q, c: q.update(question_text="Calculate the value in the figure."), "needs_figure"),
    (lambda q, c: q.update(question_text="What is the sum of 21 and 22?"), "stale_prompt"),
    (lambda q, c: c.update(solution=""), "incomplete_candidate"),
    (lambda q, c: c["receipt"].update(models=["solver-a", " SOLVER-A "]), "unparseable_receipt"),
])
def test_bad_inputs_fail_closed(mutate, reason):
    q = question("good")
    proposed = deepcopy(candidate(q))
    mutate(q, proposed)
    assert t230.rejection(release, q, {}, {}, None, proposed) == reason


def test_source_solution_precedes_draft_and_preserves_seeded_answer(tmp_path, monkeypatch):
    q = question("old")
    seed = tmp_path / "seed"
    (seed / "me").mkdir(parents=True)
    t230.write_json(seed / "me/kg_questions.json", [q])
    old = {"question_id": "old", "options": None, "answer": "42.0", "solution": None}
    t230.write_json(seed / "me/kg_answers.json", [old])
    quarantine = {"groups": [{"graph": "me", "source": "pyq", "ids": ["old"]}]}
    source = candidate(q)
    source["receipt"] = {"kind": "source_solution", "path": "licensed-solution.pdf", "page": 3}
    monkeypatch.setattr(release, "g3_serving_quarantine", set)
    out = tmp_path / "stage"
    result = t230.run(release, seed, quarantine, [source], out,
                      drafts={"old": ({"status": "keyed", "answer": "89"}, "shard01")})
    assert result["counts"][0]["source_solution"] == 1
    assert release.read("me", "kg_answers", out / "seed_data/kg")[0]["answer"] == "42.0"


def test_swarm_uses_independent_run_ids_and_checks_answer_against_seed():
    q = question("old")
    prompt = {**q, "graph": "me", "options": None, "stem_text": None}
    draft = ({"status": "keyed", "answer": "42", "solution": "20 + 22 = 42.", "author": "gpt-6-luna"},
             "shard01")
    hints = {"nudge": "Add.", "step": "Start at 20."}
    old = {"answer": "42.0"}
    proposed, _ = t230.from_swarm("me", q, old, None, prompt, draft, None)
    assert proposed["receipt"]["kind"] == "existing_answer"
    assert t230.rejection(release, q, old, hints, None, proposed) is None
    changed_old = {"answer": "41"}
    assert t230.rejection(release, q, changed_old, hints, None, proposed) == "existing_key_conflict"
    proposed, _ = t230.from_swarm("me", q, {}, None, prompt, draft, draft)
    assert t230.rejection(release, q, {}, hints, None, proposed) is None
    proposed["receipt"]["runs"] = ["same-run", "same-run"]
    assert t230.rejection(release, q, {}, hints, None, proposed) == "unparseable_receipt"


def test_single_pass_numeric_receipt_recomputes_only_supported_expressions(tmp_path, monkeypatch):
    q = question("numeric")
    seed = tmp_path / "seed"
    (seed / "me").mkdir(parents=True)
    t230.write_json(seed / "me/kg_questions.json", [q])
    t230.write_json(seed / "me/kg_hints.json", [
        {"question_id": q["id"], "nudge": "Add.", "step": "Start at 20."},
    ])
    old = {"groups": [{"graph": "me", "source": "pyq", "ids": [q["id"]]}]}
    monkeypatch.setattr(release, "g3_serving_quarantine", set)
    prompt = {**q, "graph": "me", "options": None, "stem_text": None}
    draft = {
        "status": "keyed", "confidence": "medium", "author": "gpt-6-luna",
        "answer": "About 42 N", "numeric": 42, "unit": "N", "tolerance": 0.02,
        "solution": "20 + 22 = 42.", "formula": "20 + 22",
    }
    out = tmp_path / "stage"
    result = t230.run(release, seed, old, [], out, swarm_inputs={q["id"]: prompt},
                      drafts={q["id"]: (draft, "shard01")}, single_pass=True)
    assert result["counts"][0]["model_single_pass"] == 1
    [grading] = release.read("me", "kg_answer_grading", out / "seed_data/kg")
    assert grading["checked_by"] == "independent second computation"
    assert grading["tolerance"] == pytest.approx(0.84)
    [row] = t230.read_jsonl(out / "kg/gates/t230_answer_key_candidates.jsonl")
    assert row["unit"] == "N" and row["tolerance"] == 0.02
    assert t230.arithmetic_value("f(20) + 22") is None
    draft["formula"] = "20 + 23"
    result = t230.run(release, seed, old, [], swarm_inputs={q["id"]: prompt},
                      drafts={q["id"]: (draft, "shard01")}, single_pass=True)
    assert result["review_reasons"] == {"arithmetic_disagreement": 1}


def test_four_explicit_mcq_options_can_be_recovered_from_prompt():
    q = {**question("inline"), "format": "mcq",
         "question_text": "Pick one.\n- A) ten  B) twenty  C) forty-two  D) sixty"}
    proposed = candidate(q)
    proposed["answer"] = t230.model_key({"answer": "C) forty-two"}, "mcq")
    proposed["receipt"] = {"kind": "model_single_pass", "status": "keyed", "confidence": "high",
                           "model": "gpt-6-luna", "run": "draft/shard00"}
    assert t230.rejection(release, q, {}, {}, None, proposed) is None
    q["question_text"] += "  E) seventy"
    proposed["prompt_sha256"] = t230.question_digest(q, {}, None)
    assert t230.rejection(release, q, {}, {}, None, proposed) == "g1_shape"


def test_four_checkbox_choices_can_match_math_option_text():
    q = {**question("checkbox"), "format": "mcq",
         "question_text": "Pick one.\n- ☐ $2$\n- ☐ $4$\n- ☐ $6$\n- ☐ $8$\n\nNext question."}
    options = t230.question_options(q, {})
    assert options == ["$2$", "$4$", "$6$", "$8$"]
    assert t230.model_key({"answer": "6."}, "mcq", options) == "C"
    assert t230.model_key({"answer": "IV."}, "mcq", options) == "D"
    q["question_text"] = "Pick one.\n- Yes\n- No"
    assert t230.question_options(q, {}) is None


def test_visible_worked_solution_heading_stays_held():
    q = {**question("leak"), "question_text": "Add 20 and 22.\n\n### SOLUTION\n\n20+22=42."}
    assert t230.rejection(release, q, {}, {}, None, candidate(q)) == "answer_in_text"


@pytest.mark.parametrize(("draft", "format", "options", "expected"), [
    ({"numeric": 42, "answer": "First estimate 40 N, corrected to 42 N"}, "numeric", None, "42"),
    ({"answer": "The force is −4.75 kN and the displacement is 3 mm"}, "numeric", None, "-4.75"),
    ({"answer": "About 1.6 × 10^{3} Pa"}, "numeric", None, "1.6e3"),
    ({"answer": "One choice."}, "mcq", ["One choice", "Two choices", "Three choices", "Four choices"], "A"),
    ({"answer": "Option B."}, "mcq", None, "B"),
    ({"answer": "Option A: two choices"}, "mcq", ["One choice", "Two choices"], None),
    ({"answer": "Explain how 42 arises."}, "proof", None, "Explain how 42 arises."),
])
def test_normalizes_draft_in_seed_format(draft, format, options, expected):
    assert t230.model_key(draft, format, options) == expected


def test_tier1_stages_new_item_and_queues_open_ended_objective(tmp_path):
    items = [
        {"id": "new", "graph": "me", "exam": "Tutorial", "format": "numeric", "question_text": "What is 20 + 22?"},
        {"id": "rubric", "graph": "me", "exam": "MSE", "format": "numeric", "question_text": "What is 10 + 2?"},
    ]
    solved = {"graph": "me", "origin": "t215_tier1", "status": "keyed", "author": "gpt-6-luna",
              "confidence": "high", "numeric": 42, "answer": "42 N", "solution": "20 + 22 = 42.",
              "nudge": "Use addition.", "steps": ["Start at 20."]}
    drafts = {"new": (solved, "shard15"), "rubric": ({**solved, "status": "open_ended"}, "shard15")}
    ready, review = t230.tier1_candidates(release, tmp_path, items, drafts)
    assert ready["origin"] == "t215_tier1" and ready["status"] == "candidate"
    assert ready["step"] == "Start at 20."
    assert review["reason"] == "needs_human_judgment"
    assert list(tmp_path.iterdir()) == []


def test_open_ended_rubric_preserves_existing_answer():
    q = {**question("essay"), "format": "long", "question_text": "Explain your design."}
    old = {"answer": "A pilot study with a control group."}
    prompt = {**q, "graph": "me", "options": None}
    draft = ({"status": "open_ended", "solution": "- Define a control.\n- Explain how to measure change.",
              "author": "gpt-6-luna"}, "shard00")
    proposed, _ = t230.from_swarm("me", q, old, None, prompt, draft, None, single_pass=True)
    hints = {"nudge": "Start with a measurement.", "step": "Define a comparison group."}
    assert t230.rejection(release, q, old, hints, None, proposed) is None
    answer, _ = t230.merged_rows(q, old, hints, proposed)
    assert answer["answer"] == old["answer"]
    assert answer["solution"] == draft[0]["solution"]


def test_equivalent_descriptive_key_uses_seeded_answer_and_records_model_wording():
    q = {**question("short"), "format": "short"}
    old = {"answer": "Forty-two."}
    prompt = {**q, "graph": "me", "options": None, "existing_answer": "Forty-two."}
    draft = ({
        "status": "keyed", "answer": "The sum is 42.", "solution": "Add 20 and 22.",
        "author": "gpt-6-luna", "confidence": "high", "agrees_with_existing": True,
    }, "shard00")
    proposed, _ = t230.from_swarm("me", q, old, None, prompt, draft, None, single_pass=True)
    assert proposed["answer"] == old["answer"]
    assert proposed["receipt"]["model_answer"] == "The sum is 42."
    assert proposed["receipt"]["comparison"] == "model_reported_equivalence"


def test_legacy_receipts_distinguish_arithmetic_from_unverified_carry_forward(tmp_path, monkeypatch):
    seed = tmp_path / "seed"
    (seed / "me").mkdir(parents=True)
    q = question("legacy")
    answer = {"question_id": q["id"], "answer": "42", "solution": "Add the values: $20+22=42$."}
    t230.write_json(seed / "me/kg_questions.json", [q])
    t230.write_json(seed / "me/kg_answers.json", [answer])
    t230.write_json(seed / "me/kg_hints.json", [{"question_id": q["id"], "nudge": "Add.", "step": "Start at 20."}])
    inventory = [{"id": q["id"], "graph": "me", "key_sha256": t230.prompt_fingerprint(q, answer, None)}]
    [row] = t230.legacy_receipts(release, seed, inventory)
    assert row["receipt"]["checked_by"] == "independent second computation"
    out = tmp_path / "labels"
    assert t230.stage_legacy_grading(release, seed, [row], out) == []
    [grade] = release.read("me", "kg_answer_grading", out / "seed_data/kg")
    assert grade["checked_by"] == "independent second computation"
    answer["solution"] = "Adding the numbers gives forty-two."
    t230.write_json(seed / "me/kg_answers.json", [answer])
    [row] = t230.legacy_receipts(release, seed, inventory)
    assert row["receipt"] == {
        "kind": "legacy_key_carry_forward", "checked_by": "luna single pass",
        "verification": "unverified_existing_key",
    }
    q["source"] = "generated"
    t230.write_json(seed / "me/kg_questions.json", [q])
    monkeypatch.setattr(release, "g4_receipts", lambda: {q["id"]: row["key_sha256"]})
    out = tmp_path / "protected-labels"
    assert t230.stage_legacy_grading(release, seed, [row], out) == ["legacy"]
    assert release.read("me", "kg_answer_grading", out / "seed_data/kg") == []
