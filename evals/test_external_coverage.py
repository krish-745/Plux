import csv
import io
import json
from hashlib import sha256
from zipfile import ZipFile

from evals.readiness import external


def write_json(root, path, value):
    target = root / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(value), encoding="utf-8")


def test_archive_to_served_funnel(tmp_path):
    archive = tmp_path / "fixture.zip"
    hashes = [sha256(str(i).encode()).hexdigest() for i in range(10)]
    manifest = io.StringIO()
    writer = csv.writer(manifest)
    writer.writerow(["dest_path", "primary", "sha256", "licence_id", "status"])
    with ZipFile(archive, "w") as z:
        for i, digest in enumerate(hashes):
            filename = "résumé.pdf" if i == 6 else f"{i}.pdf"
            path = f"{'A' if i < 6 else 'B'}/{filename}"
            writer.writerow([path, i != 1, digest, "CC-BY-4.0", "ship"])
            z.writestr(f"Root/Structured Raw Data(External)/{path}", str(i))
        z.writestr("Root/_index/manifest.csv", manifest.getvalue())
        z.writestr("Root/Structured Raw Data(External)/B/0.pdf.info.md", "sidecar")
    for graph in ("cs", "design", "me"):
        (tmp_path / "kg" / graph).mkdir(parents=True)
    for graph, ids in (("cs", (0, 1, 2, 3)), ("design", (0, 6, 7))):
        write_json(tmp_path, f"kg/{graph}/ext/sources.json", [
            {"id": f"s{i}", "sha256": hashes[i], "label": f"{9-i}.pdf",
             "licence_id": "CC-BY-4.0" if i != 7 else " ", "status": "ship_nc" if i == 6 else "ship"}
            for i in ids
        ])
        write_json(tmp_path, f"kg/{graph}/ext/resources/test.json", {"resources": [
            {"from_source": f"s{i}", "covers": [{"skill": "real", "w": 1}]}
            for i in (ids[0], ids[0], ids[1])
        ] + [{"from_source": f"s{ids[2]}", "covers": []}]})
    for kind, ids in (("indexed", (0, 1, 2)), ("served", (0, 2))):
        folder = tmp_path / kind
        folder.mkdir()
        (folder / "cs.jsonl").write_text("\n".join(json.dumps({
            "graph": "cs", "source_id": f"s{i}", "kind": "ext_chunk",
            "provenance": "external", "text": "fixture",
        }) for i in ids), encoding="utf-8")
    graphs = external.load_graphs(tmp_path)
    result = external.measure(
        [external.archive_files(archive)], graphs,
        external.passage_ids(tmp_path / "indexed"), external.passage_ids(tmp_path / "served"),
    )
    stages = ("in_zip", "held", "linked", "text_indexed", "served")
    rows = {(r["graph"], r["folder"]): tuple(r[k] for k in stages) for r in result["rows"]}
    assert rows == {
        (None, None): (10, 6, 3, 2, 1),
        (None, "A"): (6, 4, 2, 2, 1), (None, "B"): (4, 2, 1, 0, 0),
        ("cs", None): (10, 4, 2, 2, 1),
        ("cs", "A"): (6, 4, 2, 2, 1), ("cs", "B"): (4, 0, 0, 0, 0),
        ("design", None): (10, 3, 2, 0, 0),
        ("design", "A"): (6, 1, 1, 0, 0), ("design", "B"): (4, 2, 1, 0, 0),
        ("me", None): (10, 0, 0, 0, 0),
        ("me", "A"): (6, 0, 0, 0, 0), ("me", "B"): (4, 0, 0, 0, 0),
    }
    assert result["graphs"]["design"]["licences"] == {"ship": 1, "ship_nc": 1, "missing": 1}
    assert result["graphs"]["design"]["missing_licence_count"] == 1
    assert result["archives"][0]["manifest_paths_missing_from_zip"] == 0
    assert external.exit_status(result) == 1
    graphs["design"]["sources"]["s7"]["licence_id"] = "CC-BY-4.0"
    # A registry pin to a different path must not claim the matching bytes here.
    graphs["cs"]["sources"]["s0"].update(archive=archive.name, archive_path="somewhere-else")
    graphs["cs"]["sources"]["s1"]["status"] = "link"
    fixed = external.measure(
        [external.archive_files(archive)], graphs, external.passage_ids(tmp_path / "indexed"),
    )
    assert external.exit_status(fixed) == 0
    cs_total = next(r for r in fixed["rows"] if r["graph"] == "cs" and r["folder"] is None)
    assert tuple(cs_total[key] for key in stages) == (10, 3, 1, 0, 0)


def test_teaching_coverage_counts_desired_release_items_once_per_provenance():
    questions = {"cs": {"questions": {
        "q1": {"eligible": True, "item_source": "pyq"},
        "q2": {"eligible": True, "item_source": "pyq"},
        "q3": {"eligible": False, "item_source": "pyq"},
    }}}
    links = {"cs": [
        {"item_id": "q1", "role": "teach", "provenance": "internal"},
        {"item_id": "q1", "role": "teach", "provenance": "internal"},
        {"item_id": "q1", "role": "teach", "provenance": "external_by_skill"},
        {"item_id": "q2", "role": "origin_candidate", "provenance": "external_by_search"},
        {"item_id": "q3", "role": "teach", "provenance": "external_by_search"},
    ]}
    assert external.teaching_coverage(questions, links) == [{
        "graph": "cs", "item_source": "pyq", "total": 2, "with_teaching_source": 1,
        "by_provenance": {"internal": 1, "external_by_skill": 1, "external_by_search": 0},
    }]
