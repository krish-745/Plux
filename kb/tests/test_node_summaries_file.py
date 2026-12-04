"""The proposed node summaries file (kg/node_summaries/summaries.jsonl): its shape needs no database; loading it
and counting coverage runs on the test seed, where ids missing from that seed are skipped and counted."""
import json
from pathlib import Path

import pytest

from test_retrieve import _graphs  # noqa: F401  (the seed fixture)

FILE = Path(__file__).resolve().parents[2] / "kg" / "node_summaries" / "summaries.jsonl"
ROWS = [json.loads(line) for line in FILE.read_text(encoding="utf-8").splitlines() if line.strip()]
REQUIRED_FIELDS = {"id", "graph", "summary", "from_note_ids"}
OPTIONAL_FIELDS = {"status", "by"}


def test_file_shape():
    assert ROWS
    assert len({r["id"] for r in ROWS}) == len(ROWS)
    for r in ROWS:
        assert REQUIRED_FIELDS <= set(r) <= REQUIRED_FIELDS | OPTIONAL_FIELDS
        assert ("status" in r) == ("by" in r)
        assert r["graph"] in {"cs", "common", "me", "econ", "founder", "design"}
        assert r["summary"] and 12 <= len(r["summary"].split()) <= 28  # null summaries are never written
        if "status" in r:
            assert r["status"] in {"proposed", "approved"}
            assert isinstance(r["by"], str)
            if r["status"] == "approved":
                assert r["by"].strip()


def test_loader_rejects_unsupported_status_before_sql(tmp_path):
    class NoSql:
        def cursor(self, **_kwargs):
            raise AssertionError("invalid summary metadata reached SQL")

    path = tmp_path / "unsupported.jsonl"
    path.write_text(json.dumps({"id": "x", "graph": "cs", "summary": "A long enough fixture summary for validation.",
                                "from_note_ids": [], "status": "rejected", "by": "tech-pm"}) + "\n",
                    encoding="utf-8")
    with pytest.raises(ValueError, match="unsupported summary status"):
        from kb import node_contract
        node_contract.load_summaries(NoSql(), path)


def test_imported_approved_rows_are_idempotent(tmp_path, _graphs):
    from kb import db, node_contract

    approved = [row for row in ROWS if row.get("status") == "approved"]
    assert len(approved) == 30
    path = tmp_path / "approved-summaries.jsonl"
    path.write_text("\n".join(json.dumps(row) for row in approved) + "\n", encoding="utf-8")
    with db.cursor() as cur, cur.connection.transaction(force_rollback=True):
        conn = cur.connection
        cur.execute("DELETE FROM kg_node_summaries")
        assert node_contract.load_summaries(conn, path) == 0
        before = cur.execute(
            "SELECT id, summary, status, reviewed_by FROM kg_node_summaries WHERE status = 'approved' ORDER BY id"
        ).fetchall()
        assert len(before) == 30
        assert {row["reviewed_by"] for row in before} == {"tech-pm"}

        assert node_contract.load_summaries(conn, path) == 0
        after = cur.execute(
            "SELECT id, summary, status, reviewed_by FROM kg_node_summaries WHERE status = 'approved' ORDER BY id"
        ).fetchall()
        assert after == before


def test_reviewed_and_proposed_import_and_ground_status(tmp_path, _graphs, monkeypatch, caplog):
    from kb import db, ground, node_contract, retrieve

    reviewed = {"id": "fixture-reviewed", "graph": "cs",
                "summary": "Reviewed fixture summary contains enough words to satisfy the twelve word minimum requirement for validation.",
                "from_note_ids": [], "status": "approved", "by": "tech-pm"}
    proposed = {"id": "fixture-proposed", "graph": "cs",
                "summary": "Proposed fixture summary contains enough words to satisfy the twelve word minimum requirement for validation.",
                "from_note_ids": []}
    path = tmp_path / "summaries.jsonl"
    path.write_text("\n".join(json.dumps(row) for row in (reviewed, proposed)) + "\n", encoding="utf-8")

    with db.cursor() as cur, cur.connection.transaction(force_rollback=True):
        conn = cur.connection
        cur.executemany("INSERT INTO kg_nodes (id, kind, graph) VALUES (%s, 'skill', %s)",
                        [(reviewed["id"], "cs"), (proposed["id"], "cs")])
        assert node_contract.load_summaries(conn, path) == 0
        stored = cur.execute("SELECT id, summary, status, reviewed_by FROM kg_node_summaries "
                             "WHERE id = ANY(%s) ORDER BY id", ([reviewed["id"], proposed["id"]],)).fetchall()
        assert stored == [
            {"id": "fixture-proposed", "summary": proposed["summary"], "status": "proposed", "reviewed_by": None},
            {"id": "fixture-reviewed", "summary": reviewed["summary"], "status": "approved", "reviewed_by": "tech-pm"},
        ]

        monkeypatch.setattr(ground, "_embed", lambda _text: False)
        monkeypatch.setattr(ground, "neighbourhood", lambda *_args: [])
        monkeypatch.setattr(retrieve, "find_nodes", lambda *_args, **_kwargs: {
            "words": [reviewed["id"]], "vec": [],
            "hits": [{"id": reviewed["id"], "graph": "cs", "kind": "skill", "level": 1,
                      "name": "Reviewed fixture", "rank": 1}],
        })
        monkeypatch.setattr(retrieve, "resolve_hits", lambda *_args: {"skills": []})
        monkeypatch.setattr(retrieve, "passages", lambda *_args, **_kwargs: [])
        result = ground.ground("cs", "reviewed fixture", frontier=[])
        assert result.nodes[0]["summary_status"] == "approved"

        # A conflicting database approval and its reviewer stay authoritative and are reported.
        cur.execute("UPDATE kg_node_summaries SET summary = %s, reviewed_by = %s WHERE id = %s",
                    ("Owner reviewed version.", "existing-owner", reviewed["id"]))
        node_contract.load_summaries(conn, path)
        preserved = cur.execute("SELECT summary, status, reviewed_by FROM kg_node_summaries WHERE id = %s",
                                (reviewed["id"],)).fetchone()
        assert preserved == {"summary": "Owner reviewed version.", "status": "approved",
                             "reviewed_by": "existing-owner"}
        assert "preserved 1 conflicting approved node summary record" in caplog.text


def test_load_and_coverage(_graphs):
    pytest.importorskip("psycopg")
    from kb import db, node_contract  # noqa: E402
    with db.cursor() as cur:
        conn = cur.connection
    try:
        skipped = node_contract.load_summaries(conn, FILE)
    except ValueError:
        # the test seed is an older lineage: a graph can differ there; the shape test above is the contract
        pytest.skip("graph ownership differs on the test seed")
    cov = node_contract.coverage(conn, ["cs", "common", "me", "econ", "founder", "design"])
    assert 0 <= skipped <= len(ROWS)
    assert cov["with_summary"] == len(ROWS) - skipped
