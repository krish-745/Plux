"""Blinding, deterministic generation and split integrity for draft packs."""
from collections import Counter
from pathlib import Path

import pytest

from evals.labels.packs import build
from evals.labels.schema import ITEM, encode, read_jsonl, validate_item, validate_manifests


@pytest.fixture(scope="module")
def packs(tmp_path_factory):
    root = tmp_path_factory.mktemp("labels")
    assert build(root) == {"tune": 65, "held-out": 7}
    return root


def test_two_builds_match_and_do_not_expose_source_metadata(packs, tmp_path):
    assert build(tmp_path) == {"tune": 65, "held-out": 7}
    rels = sorted(file.relative_to(packs) for file in packs.rglob("*") if file.is_file())
    assert len(rels) == 6
    assert all((packs / rel).read_bytes() == (tmp_path / rel).read_bytes() for rel in rels)
    assert (packs / "coordinator" / "source-map.jsonl").stat().st_mode & 0o777 == 0o600
    assert (packs / "sealed" / "held-out.ratings.jsonl").stat().st_mode & 0o777 == 0o600

    tune = read_jsonl(packs / "tune" / "items.jsonl")
    held = read_jsonl(packs / "held-out" / "items.jsonl")
    validate_manifests(tune, held)
    counts = Counter((row["set_id"], row["type"], row["split"]) for row in tune + held)
    assert counts == {
        ("T145", "side_question", "tune"): 18,
        ("T196", "guard", "tune"): 26,
        ("T196", "guard", "held-out"): 5,
        ("T196", "help_copy", "tune"): 1,
        ("T196", "hindi", "tune"): 2,
        ("T196", "side_span", "tune"): 18,
        ("T196", "side_span", "held-out"): 2,
    }
    assert all(set(row) == ITEM and row["pilot"] is (row["set_id"] == "T145") for row in tune + held)
    assert all("source_row" not in encode(row) and "expected" not in row["blinded_content"] for row in tune + held)


def test_held_out_id_and_reused_prompt_go_red(packs):
    tune = read_jsonl(packs / "tune" / "items.jsonl")
    held = read_jsonl(packs / "held-out" / "items.jsonl")
    leak = {**held[0], "split": "tune"}
    with pytest.raises(ValueError, match="leaking item"):
        validate_manifests([*tune, leak], held)
    pilot = next(row for row in tune if row["set_id"] == "T145")
    held_side = next(row for row in held if row["type"] == "side_span")
    copied = {**held_side, "blinded_content": {**held_side["blinded_content"],
                                               "prompt": pilot["blinded_content"]["prompt"]}}
    with pytest.raises(ValueError, match="prompt leaks"):
        validate_manifests(tune, [copied])


@pytest.mark.parametrize("bad_text", ["my name is Fictional Reviewer", "reviewer@example.invalid", "24CS019"])
def test_identifiers_are_rejected_before_export(packs, bad_text):
    row = next(row for row in read_jsonl(packs / "tune" / "items.jsonl") if row["set_id"] == "T145")
    row["blinded_content"]["reply"] = bad_text
    with pytest.raises(ValueError, match="personal identifier"):
        validate_item(row)


def test_rebuild_preserves_assignments_and_leaves_sealed_file_unread(tmp_path, monkeypatch):
    build(tmp_path)
    path = tmp_path / "tune" / "batches.jsonl"
    rows = read_jsonl(path)
    rows[0]["rater_handles"] = ["product-lead", "tech-pm"]
    path.write_text("".join(encode(row) + "\n" for row in rows))
    sealed = tmp_path / "sealed" / "held-out.ratings.jsonl"
    marker = b"synthetic sealed preservation marker"
    sealed.write_bytes(marker)
    original_read = Path.read_bytes

    def read_bytes(file):
        assert file != sealed
        return original_read(file)

    monkeypatch.setattr(Path, "read_bytes", read_bytes)
    assert build(tmp_path) == {"tune": 65, "held-out": 7}
    assert read_jsonl(path) == rows
    assert original_read(sealed) == marker
