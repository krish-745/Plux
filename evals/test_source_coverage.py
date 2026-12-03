import csv
import hashlib
import io
from collections import defaultdict
from pathlib import PurePosixPath
from zipfile import ZipFile

from evals.source_coverage import archive_digests, graph_material, inventory


def write_manifest(archive, path, rows):
    stream = io.StringIO()
    writer = csv.DictWriter(stream, rows[0])
    writer.writeheader()
    writer.writerows(rows)
    archive.writestr(path, stream.getvalue())


def test_inventory_distinguishes_raw_sources_from_packaged_material(tmp_path):
    bytes_by_name = {"paper.pdf": b"paper", "transcript.md": b"notes", "outside.pdf": b"outside",
                     "guide.pdf": b"guide", "key.pdf": b"key"}
    shas = {name: hashlib.sha256(blob).hexdigest() for name, blob in bytes_by_name.items()}
    paper, transcript, outside, guide, key = shas.values()
    files = [
        (PurePosixPath("kg/common/sources.json"), [{"id": "paper", "sha256": paper}]),
        (PurePosixPath("kg/cs/sources.json"), [{"id": "transcript", "sha256": transcript}]),
        (PurePosixPath("kg/cs/cse/questions/CSX01.json"), {
            "questions": [{"id": "packaged", "from_source": "paper", "source_kind": "pyq"}],
            "unmatched": [{"id": "held", "from_source": "paper", "source_kind": "pyq", "number": "2"}],
        }),
        (PurePosixPath("kg/cs/cse/notes/CSX01.json"), [{"id": "note", "from_source": "transcript"}]),
    ]
    sources, items = graph_material(files)
    tables = defaultdict(dict, {
        "documents": {paper: {"sha256": paper, "course_code": "CSX01"}},
        "courses": {"CSX01": {"name": "Example Course"}, "CSX02": {"name": "Second Section"}},
        "questions": {"packaged": {"kind": "question", "source": "pyq", "question_text": "Question"}},
        "question_sources": {"packaged": {"sha256": paper}},
        "resources": {"practice": {"url": "https://example.org", "solution_sha256": key}},
    })
    path = tmp_path / "archive.zip"
    internal = "Data/Raw Data(Internal)"
    external = "Data/Raw Data(External)"
    with ZipFile(path, "w") as archive:
        for name in ("paper.pdf", "transcript.md", "outside.pdf"):
            archive.writestr(f"{internal}/moved/{name}", bytes_by_name[name])
        archive.writestr("__MACOSX/._paper.pdf", b"metadata")
        archive.writestr(f"{external}/guide.pdf", bytes_by_name["guide.pdf"])
        archive.writestr(f"{external}/key.pdf", bytes_by_name["key.pdf"])
        write_manifest(archive, f"{internal}/_index/manifest.csv", [
            {"dest_path": "paper.pdf", "sha256": paper, "resource_type": "PYQ", "course_title": "Second Section"},
            {"dest_path": "moved/transcript.md", "sha256": transcript, "resource_type": "Notes",
             "course_title": "Example course"},
            {"dest_path": "moved/outside.pdf", "sha256": outside, "resource_type": "Notes", "course_title": ""},
        ])
        write_manifest(archive, f"{external}/_index/manifest.csv", [
            {"sha256": guide, "primary": "True", "status": "ship", "doc_type": "guide"},
            {"sha256": guide, "primary": "False", "status": "ship", "doc_type": "guide"},
            {"sha256": key, "primary": "True", "status": "ship_nc", "doc_type": "exam_solution"},
        ])
        archive.writestr("Data/sources.csv", "status\ninternal\n")
        archive.writestr("Data/resources.csv", "status\nship\n")
    with ZipFile(path) as archive:
        report = inventory(tables, sources, items, {key: {}}, archive, archive_digests(archive))
    assert report["graph_items"] == {"notes": 1, "questions": 1, "unmatched": 1}
    assert report["graph_items_missing_from_seed"]["unmatched"][0]["exact_archive_source"]
    assert report["registered_without_seed_document_by_usage"]["linked_item"] == 1
    assert report["external_solution_links_packaged"] == 1
    archive = report["archive"]
    assert archive["canonical_external_primary"] == 2
    assert archive["canonical_external_placements"] == 3
    assert archive["canonical_external_by_registry_status"]["ship_nc"] == {"seed_linked_material": 1}
    assert archive["canonical_internal_by_kind"]["Notes"] == {"graph_linked_only": 1, "outside_registry": 1}
    assert archive["canonical_internal_by_course"]["CSX01"]["Notes"] == {"graph_linked_only": 1}
    assert archive["canonical_internal_sources"][transcript]["course_match"] == "catalogue_title"
    assert archive["canonical_internal_sources"][paper]["archive_title_alias"] == "CSX02"
    assert archive["canonical_internal_course_alias_conflicts"] == 1
    assert archive["canonical_internal_sources"][paper]["location"] == "other_path_same_bytes"
    assert "__MACOSX" not in str(report) and "/moved/" not in str(report)


def test_inventory_keeps_metadata_only_rows_and_wrong_source_hashes_in_the_queue():
    sources, items = graph_material([
        (PurePosixPath("kg/common/sources.json"), [{"id": "paper", "sha256": "original"}]),
        (PurePosixPath("kg/cs/cse/questions/CSX01.json"), {
            "questions": [{"id": "wrong_source", "from_source": "paper", "source_kind": "pyq"}],
            "stems": [{"id": "empty_stem", "from_source": "paper"}],
            "unmatched": [
                {"id": "recovered", "from_source": "paper", "source_kind": "pyq"},
                {"id": "empty_question", "from_source": "paper", "source_kind": "pyq"},
            ],
        }),
    ])
    tables = defaultdict(dict, {
        "questions": {
            "empty_stem": {"kind": "stem", "question_text": "  "},
            "wrong_source": {"kind": "question", "source": "pyq", "question_text": "Text"},
            "recovered": {"kind": "question", "source": "pyq", "question_text": "Text", "stem_id": "empty_stem"},
            "empty_question": {"kind": "question", "source": "pyq", "question_text": None},
        },
        "question_sources": {
            "wrong_source": {"sha256": "different"},
            "recovered": {"sha256": "original"},
        },
    })
    report = inventory(tables, sources, items, {})
    missing = report["graph_items_missing_from_seed"]
    assert missing["stems"][0]["seed_gap"] == "missing_content"
    assert missing["stems"][0]["dependent_question_ids"] == ["recovered"]
    assert missing["questions"][0]["seed_gap"] == "source_hash_mismatch"
    assert [(row["id"], row["seed_gap"]) for row in missing["unmatched"]] == [
        ("empty_question", "missing_content")
    ]
