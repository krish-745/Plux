from pathlib import Path

import pytest

from evals.labels.packs import write_tune_pack
from evals.labels.schema import read_jsonl
from evals.t190.draft_quality import check_drafts
from evals.t190.review_pack import assemble
from evals.t190.test_draft_quality import SOURCE, draft


def test_review_pack_blinds_metadata_and_preserves_ratings(tmp_path: Path):
    rows = [draft(), draft("g_b", "A second prompt?", answer="Z"), None]
    checks = check_drafts(rows, [], SOURCE)
    items, batches, mapping = assemble(rows, checks, ["product-lead"])
    assert assemble(rows, checks, ["product-lead"]) == (items, batches, mapping)
    assert len(items) == len(batches) == len(mapping) == 1
    assert set(items[0]["blinded_content"]) == {"prompt", "options"}
    assert set(items[0]["blinded_content"]["options"]) == set(rows[0]["draft"]["options"])
    assert batches[0]["rater_handles"] == ["product-lead"]
    assert mapping[0]["source_row"] == "g_a" and mapping[0]["source_line"] == 1

    assert write_tune_pack(tmp_path, items, batches, mapping) == 1
    assert read_jsonl(tmp_path / "tune" / "items.jsonl") == items
    source_map = tmp_path / "coordinator" / "source-map.jsonl"
    assert source_map.stat().st_mode & 0o777 == 0o600
    ratings = tmp_path / "tune" / "ratings.jsonl"
    assert ratings.read_bytes() == b""
    ratings.write_text("recorded human rating\n")
    assert write_tune_pack(tmp_path, items, batches, mapping) == 1
    assert ratings.read_text() == "recorded human rating\n"
    changes = {**items[0], "blinded_content": {**items[0]["blinded_content"], "prompt": "Changed?"}}
    with pytest.raises(ValueError, match="existing ratings"):
        write_tune_pack(tmp_path, [changes], batches, mapping)


def test_pack_rejects_missing_or_unrecognized_verdicts():
    rows = [draft()]
    verdict, = check_drafts(rows, [], SOURCE)
    with pytest.raises(ValueError, match="coverage"):
        assemble(rows, [], [])
    with pytest.raises(ValueError, match="invalid pass"):
        assemble(rows, [{**verdict, "verdict": "SKIP"}], [])
    with pytest.raises(ValueError, match="invalid pass"):
        assemble(rows, [{**verdict, "reasons": ["source_locator_missing"]}], [])
