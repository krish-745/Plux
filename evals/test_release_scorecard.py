import csv

import pytest

from evals import quality_samples as samples, release_scorecard


def test_pyq_queues_recompute_from_seed_and_judgment():
    questions = [dict(id=item, source=source, kind="question", stem_id=None, format="mcq", question_text=item)
                 for item, source in [("year", "pyq"), ("key", "pyq"), ("figure", "pyq"), ("other", "generated")]]
    graph = dict(kg_questions=questions, kg_courses=[], kg_answers=[], documents=[], kg_question_sources=[
        dict(question_id=question["id"], sha256="fixture", year=None if question["id"] == "year" else 2025)
        for question in questions
    ])
    judged = {"year": ("proposed", [], False), "key": ("proposed", ["mcq_key"], False),
              "figure": ("proposed", ["needs_figure", "mcq_key"], False), "other": ("proposed", ["mcq_key"], False)}
    results = release_scorecard.pyq_counts({"fixture": graph}, judged, {"figure"})
    assert results == {
        "exam_year": {"count": 1, "population": 3, "outside_quarantine": 1},
        "objective_with_stored_key": {"count": 1, "population": 3, "outside_quarantine": 1},
        "key_only": {"count": 1, "population": 3, "outside_quarantine": 1},
        "missing_context": {"count": 1, "population": 3, "outside_quarantine": 0},
    }
    graph["kg_question_sources"][0]["year"] = 2026
    judged["year"] = ("machine-checked", [], False)
    repaired = release_scorecard.pyq_counts({"fixture": graph}, judged, set())
    assert repaired["exam_year"]["count"] == repaired["objective_with_stored_key"]["count"] == 0


def test_samples_are_seeded_without_duplicates_and_keep_labels(tmp_path):
    graphs = {programme: dict(courses=[{"course_id": programme}], edges=[
        {"from": f"{i}", "to": f"{i + 1}", "type": "requires"} for i in range(70)
    ]) for programme in ("first", "second")}
    bank = dict(fixture=dict(kg_skills=[], documents=[], kg_question_sources=[], kg_questions=[], kg_edges=[]))
    for i, programme in enumerate(graphs):
        tables = bank["fixture"]
        skills = [dict(id=f"{programme}-{k}", course_id=programme) for k in (0, 1)]
        tables["kg_skills"].extend(skills)
        for j in range(30):
            item = f"{programme}-{j}"
            tables["kg_questions"].append(dict(id=item, source="derived", kind="question"))
            tables["kg_edges"].extend(dict(src=item, dst=skill["id"], type="tests", w=1)
                                      for skill in skills[:1 + (i + j) % 2])
    reversed_graphs = {programme: {**graph, "edges": list(reversed(graph["edges"]))}
                       for programme, graph in reversed(list(graphs.items()))}
    edges = samples.edge_sample(graphs, "fixture")
    assert edges == samples.edge_sample(reversed_graphs, "fixture")
    assert len(edges) == 100
    assert edges != samples.edge_sample(graphs, "fixture", seed=42)
    tags = samples.tag_sample(graphs, bank, {"first-0"}, "fixture")
    assert tags == samples.tag_sample(reversed_graphs, bank, {"first-0"}, "fixture")
    assert len({row["question_id"] for row in tags}) == 20
    assert {row["programme"] for row in tags} == set(graphs)
    assert sum(row["stratum"] == "multi" for row in tags) == 10
    assert all(row["question_id"] != "first-0" for row in tags)

    path = tmp_path / "tag.csv"
    samples.read_or_create_sheet(path, tags, samples.TAG_FIELDS)
    with path.open() as stream:
        rows = list(csv.DictReader(stream))
    assert all(row["label"] == row["label_b"] == "" for row in rows)
    path.write_text(path.read_text().replace(",,,\n", ",y,n,\n", 1))
    assert samples.read_or_create_sheet(path, tags, samples.TAG_FIELDS)[0]["label"] == "y"
    with pytest.raises(ValueError, match="differs from the pinned sample"):
        samples.read_or_create_sheet(path, tags[1:], samples.TAG_FIELDS)


@pytest.mark.parametrize("target,bar", [(50, 45), (20, 18)])
def test_human_gate_requires_every_label_and_keeps_agreement_slots(target, bar):
    rows = [{"label": "y"}] * bar + [{}] * (target - bar)
    blocked = samples.tally(rows, target, bar)
    assert blocked["status"] == "BLOCKED"
    assert blocked["detail"] == "awaiting human labels"
    assert blocked["kappa"] is None
    assert samples.tally(rows[:-1], target, bar)["detail"] == "sample frame below target"
    rows = [{"label": "y", "label_b": "y"}] * bar + [{"label": "n", "label_b": "n"}] * (target - bar)
    passed = samples.tally(rows, target, bar)
    assert passed["status"] == "PASS"
    assert passed["kappa"] == 1
    assert passed["confusion"]["n/n"] == target - bar
    assert passed["wilson95"][0] < bar / target < passed["wilson95"][1]
    rows[0] = {"label": "n"}
    assert samples.tally(rows, target, bar)["status"] == "FAIL"


def test_release_reads_followup_receipts_when_present(tmp_path, monkeypatch):
    monkeypatch.setattr(release_scorecard.dq, "ROOT", tmp_path)
    assert release_scorecard.receipt_inventory() == []
    ledger = tmp_path / release_scorecard.FOLLOWUP_RECEIPTS
    ledger.parent.mkdir(parents=True)
    ledger.write_text('{"item_id":"example","status":"repaired"}\n', encoding="utf-8")
    receipt, = release_scorecard.receipt_inventory()
    assert receipt["path"] == release_scorecard.FOLLOWUP_RECEIPTS
    assert receipt["records"] == 1
    assert len(receipt["sha256"]) == 64
    ledger.write_text("{}\n", encoding="utf-8")
    with pytest.raises(ValueError, match="invalid repair receipt"):
        release_scorecard.receipt_inventory()
