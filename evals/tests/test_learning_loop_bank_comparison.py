"""Check paired release comparison on fixed synthetic development inputs."""

import json

import pytest

from evals.learning_loop.__main__ import _fixtures
from evals.learning_loop.adapters import GRAPH_COLUMNS, GRAPH_ORDER, load_release
from evals.learning_loop.bank_comparison import compare_banks
from evals.learning_loop.candidate_bank import BankArm, changed_test_skills, default_reference, material_diff
from evals.learning_loop.receipt import DETERMINISM_MODE, MEMBERSHIP_MODE
from evals.tests.test_learning_loop import loop_release  # noqa: F401
from kg import release as releases


def _synthetic_release(seed, *, key="A", stem="Four choices are available.", target="topic_old"):
    rows = {
        "kg_questions": [
            {"id": "synthetic_stem", "kind": "stem", "question_text": stem},
            {"id": "synthetic_question", "kind": "question", "source": "generated", "format": "mcq",
             "question_text": "Which choice is marked?", "difficulty": 2, "stem_id": "synthetic_stem"},
            {"id": "synthetic_control", "kind": "question", "source": "generated", "format": "mcq",
             "question_text": "Which choice is first?", "difficulty": 2, "stem_id": None},
        ],
        "kg_answers": [
            {"question_id": qid, "options": ["Zero", "One", "Two", "Three"], "answer": answer}
            for qid, answer in (("synthetic_question", key), ("synthetic_control", "A"))
        ],
        "kg_answer_grading": [{"question_id": qid, "checked_by": "fixture"}
                              for qid in ("synthetic_question", "synthetic_control")],
        "kg_edges": [{"src": "synthetic_question", "dst": target, "type": "tests", "w": 1}],
    }
    for graph in GRAPH_ORDER:
        folder = seed / graph
        folder.mkdir(parents=True)
        for table in GRAPH_COLUMNS.keys() | rows.keys():
            (folder / f"{table}.json").write_text(json.dumps(rows.get(table, []) if graph == "common" else []))
    checked = 1 if "figure" in stem else 2
    counts = [{"source": "generated", "format": "mcq", "tier": "machine-checked", "items": checked}]
    if checked == 1:
        counts.append({"source": "generated", "format": "mcq", "tier": "proposed", "items": 1})
    path = seed / "release.json"
    path.write_text(json.dumps({"version": "bank v1", "bank_sha": releases.bank_sha(sorted(GRAPH_ORDER), seed),
                                "counts": {"common": counts}}))
    return BankArm(load_release(path, seed))


@pytest.mark.parametrize(("mutation", "expected"), [
    ({}, {}),
    ({"key": "B"}, {"synthetic_question": {"topic_old"}}),
    ({"stem": "Use the figure below."}, {"synthetic_question": {"topic_old"}}),
    ({"target": "topic_new"}, {"synthetic_question": {"topic_old", "topic_new"}}),
])
def test_material_diff_targets_same_id_changes(tmp_path, mutation, expected):
    reference = _synthetic_release(tmp_path / "reference")
    shipped = _synthetic_release(tmp_path / "shipped", **mutation)
    assert shipped.question_ids == reference.question_ids
    if "stem" in mutation:
        assert reference.release.questions["synthetic_question"][-1] is False
        assert shipped.release.questions["synthetic_question"][-1] is True
    assert material_diff(shipped, reference) == expected
    assert changed_test_skills(shipped, reference) == set().union(*expected.values())


@pytest.mark.parametrize("mode", [MEMBERSHIP_MODE, DETERMINISM_MODE])
def test_same_learner_cases_and_policy_in_each_bank_arm(loop_release, mode):
    shipped = BankArm(loop_release)
    reference = shipped if mode == DETERMINISM_MODE else default_reference(loop_release)
    fixtures, _ = _fixtures()
    inputs = tuple((sid, path) for sid, path in fixtures if sid in {"S026", "C001"})
    report = compare_banks(shipped, reference, inputs, seed=0, policy="candidate")
    banks = report["bank_comparison"]
    assert banks["mode"] == mode
    if mode == MEMBERSHIP_MODE:
        assert 0 < len(reference.question_ids) < len(shipped.question_ids)
        assert banks["targeted_skills"] > 0
    else:
        assert banks["shipped"] == banks["reference"]
        assert banks["targeted_skills"] == 0
    assert banks["paired_cases"] == len(inputs)
    for arm in ("shipped", "reference"):
        intake = banks[arm]["intake"]
        assert intake["first_weeks"] == len(inputs)
        assert intake["intake_errors"] == intake["budget_overruns"] == 0
        assert banks[arm]["longitudinal"]["attempted"] == banks["paired_cases"]
        assert banks[arm]["longitudinal"]["error"] == 0
