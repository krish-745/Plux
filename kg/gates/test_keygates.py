import json

import pytest

from kg import release
from keygates import g3_verdict, legacy_receipt_matches, prompt_fingerprint, receipt_matches, same


@pytest.mark.parametrize("answer", ["inf", "-Infinity", "nan", "1 0", "1/0", "1e10000000", True])
def test_g3_rejects_invalid_numbers(answer):
    assert not same("numeric", answer, "10")
    assert g3_verdict("numeric", "10", answer, answer) == "no verdict"


def test_g3_uses_prd_relative_tolerance():
    assert same("numeric", "0.50", "1 / 2")
    assert same("numeric", "1", "1.000001")
    assert not same("numeric", "1", "1.00001")
    assert not same("numeric", "0", "1e-400")


def test_g3_compares_exact_choices():
    assert same("mcq", "A", " a ")
    for answer in ("option A", "A.", "AQ", "AB", ["A"]):
        assert not same("mcq", "A", answer)
    assert same("msq", "{A, C}", ["C", "A"])
    assert same("msq", "AC", "CA")
    assert not same("msq", "AC", "AC with explanation")
    assert not same("msq", "AC", "AAC")


def test_g3_receipt_requires_two_distinct_solvers_and_matching_format():
    receipt = {"gate": "G3", "format": "mcq", "answer": "D", "solvers": ["A", "B"]}
    assert legacy_receipt_matches("mcq", "D", receipt)
    for changed in (
        {"gate": "G4"},
        {"format": "msq"},
        {"solvers": ["A", " a "]},
        {"solvers": ["A", ""]},
        {"solvers": ["A"]},
        {"answer": "D?"},
    ):
        assert not legacy_receipt_matches("mcq", "D", {**receipt, **changed})


def test_release_rejects_stale_legacy_receipt_for_changed_key(tmp_path, monkeypatch):
    seed = tmp_path / "seed"
    graph = seed / "cs"
    graph.mkdir(parents=True)
    (graph / "kg_questions.json").write_text(json.dumps([{
        "id": "question_a", "kind": "question", "source": "pyq", "format": "mcq",
        "question_text": "Which number is the smallest?",
    }]), encoding="utf-8")
    monkeypatch.setattr(release, "g3_receipts", lambda _: {
        "question_a": {"gate": "G3", "answer": "A", "solvers": ["A", "B"]},
    })
    answers = graph / "kg_answers.json"
    row = {"question_id": "question_a", "options": ["1", "2", "3", "4"]}
    original, = release.read("cs", "kg_questions", seed)
    pinned = prompt_fingerprint(original, {**row, "answer": "A"}, None)
    pins = tmp_path / "pins.json"
    pins.write_text(json.dumps({"by_graph": {"cs": {"question_a": pinned}}}), encoding="utf-8")
    monkeypatch.setattr(release, "G3_PINS", pins)
    for key, expected in (("A", "machine-checked"), ("B", "proposed")):
        answers.write_text(json.dumps([{**row, "answer": key}]), encoding="utf-8")
        (_, failures, _, _, tier), = release.judge("cs", seed)
        assert not failures
        assert tier == expected


def test_g3_requires_original_prompt_and_blind_answers():
    question = {"format": "mcq", "question_text": "Which is the smallest number?"}
    answer = {"options": ["1", "2", "3", "4"], "answer": "A"}
    digest = prompt_fingerprint(question, answer, None)
    verified = {"gate": "G3", "answer": "A", "solvers": ["first", "second"],
                "prompt_sha256": digest, "blind_answers": ["A", "A"]}
    assert receipt_matches(question, answer, None, verified, None)
    assert not receipt_matches({**question, "question_text": "Which is the largest number?"},
                               answer, None, verified, digest)
    assert not receipt_matches(question, answer, None, {**verified, "blind_answers": ["A", "B"]}, digest)
