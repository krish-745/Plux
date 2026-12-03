import json

import load_pg


def test_source_rows_use_packaged_extraction_on_a_clean_checkout(tmp_path, monkeypatch):
    seed = tmp_path / "seed"
    common = seed / "common"
    common.mkdir(parents=True)
    work = tmp_path / "work" / "cs"
    monkeypatch.setattr(load_pg, "GRAPH", "cs")
    monkeypatch.setattr(load_pg, "ROOT", tmp_path / "cs")
    monkeypatch.setattr(load_pg, "WORK", work)
    monkeypatch.setattr(load_pg, "TEXT", work / "06_text")
    monkeypatch.setattr(load_pg, "SEED", seed)
    monkeypatch.setattr(load_pg, "bank_notes", lambda: ([], {}, {}))
    monkeypatch.setattr(load_pg, "bank_items", lambda **kwargs: [])
    monkeypatch.setattr(load_pg, "hints", lambda: {})
    monkeypatch.setattr(load_pg, "frozen_ranks", lambda raw, **kwargs: {"q1": 3})

    tables = {
        "kg_questions": [{"id": "q1", "question_text": "What is two plus two?"}],
        "kg_answers": [{"question_id": "q1", "answer": "4", "options": None, "solution": "Add."}],
        "kg_question_sources": [{"question_id": "q1", "sha256": "source-sha", "year": 2024}],
        "kg_notes": [{"id": "n1", "note_text": "Addition notes"}],
        "kg_hints": [{"question_id": "q1", "nudge": "Count up.", "step": "Start at two."}],
    }
    for table, data in tables.items():
        (common / f"{table}.json").write_text(json.dumps(data), encoding="utf-8")

    def source_rows():
        return load_pg.rows(
            [], {"nodes": [], "edges": []}, [], [{"id": "doc", "sha256": "source-sha"}],
            {"source": {"questions": [
                {"id": "q1", "source_kind": "pyq", "format": "numeric", "from_source": "doc", "tests": []},
                {"id": "q2", "source_kind": "derived", "format": "short", "tests": []},
            ]}},
            {"source": [{"id": "n1", "from_source": "doc", "covers": []}]}, [],
        )

    rows = source_rows()
    assert rows["questions"] == [
        ("q1", "question", "pyq", "numeric", "What is two plus two?", 3, None),
        ("q2", "question", "derived", "short", None, None, None),
    ]
    assert rows["answers"] == [("q1", None, "4", "Add.")]
    assert rows["notes"] == [("n1", "n1", "doc", [], "Addition notes")]
    assert rows["qsources"] == [("q1", "doc", None, 2024, None, None, None)]
    assert rows["hints"] == [("q1", "Count up.", "Start at two.")]

    text = work / "06_text"
    text.mkdir(parents=True)
    (text / "questions.json").write_text('{"q1": "Updated extraction"}', encoding="utf-8")
    assert source_rows()["questions"][0][4] == "Updated extraction"
