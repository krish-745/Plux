import json
from pathlib import Path

from prototype.api import teaching_sources


def test_mock_review_uses_only_wrong_items_and_published_teaching_sources(monkeypatch, tmp_path):
    valid = json.loads(Path(__file__).with_name("teaching_sources_sample.json").read_text())[0]
    item = valid["item_id"]
    rows = [
        {**valid, "source_id": "search", "provenance": "external_by_search", "confidence": 1},
        {**valid, "source_id": "worked", "role": "worked_solution", "review_state": "approved"},
        {**valid, "source_id": "candidate", "role": "origin_candidate"},
        {**valid, "source_id": "placeholder", "_sample_placeholder": True},
        {**valid, "source_id": "rejected", "review_state": "rejected"},
        valid,
    ]
    path = tmp_path / "teaching_sources.json"
    body = ",\n".join(json.dumps(row, ensure_ascii=False, sort_keys=True) for row in rows)
    path.write_text("[\n" + body + "\n]\n", encoding="utf-8")
    monkeypatch.setenv("FUNDA_TEACHING_SOURCES", str(path))
    reviews = teaching_sources.wrong_reviews({item: False, "right": True, "skip": None, "missing": False})
    assert reviews == [
        {"item_id": item, "teaching_sources": [rows[-1], rows[0], rows[1]]},
        {"item_id": "missing", "teaching_sources": []},
    ]
