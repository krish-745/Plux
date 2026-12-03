import json
from pathlib import Path

import pytest

psycopg = pytest.importorskip("psycopg")
from kb import db, ground, node_contract, retrieve  # noqa: E402
from test_retrieve import _graphs  # noqa: E402,F401  (the seed fixture)

QUERY = "how does a clocked SR latch behave when the enable is low"
OLD_KEYS = ("id", "level", "kind", "graph", "name", "rank")


def _q(sql, *args):
    with db.cursor() as cur:
        cur.execute(sql, args)
        return cur.fetchall()


def _conn():
    with db.cursor() as cur:
        return cur.connection


def test_ground_adds_contract_without_changing_existing_values(monkeypatch):
    monkeypatch.delenv("EMBEDDING_MODEL", raising=False)
    expected = retrieve.find_nodes("cs", QUERY, retrieve.POOL, qv=False)
    actual = ground.ground("cs", QUERY, frontier=[]).nodes

    assert all({"name", "graph", "summary", "summary_status", "source"} <= set(row) for row in actual)
    assert [{key: row[key] for key in OLD_KEYS} for row in actual] == expected


def test_loaded_summary_is_proposed_and_missing_summary_stays_none(tmp_path, monkeypatch):
    monkeypatch.delenv("EMBEDDING_MODEL", raising=False)
    node = retrieve.find_nodes("cs", QUERY, 1, qv=False)[0]
    with db.cursor() as cur:
        cur.execute("DELETE FROM kg_node_summaries WHERE id = %s", (node["id"],))
    path = tmp_path / "summaries.jsonl"
    path.write_text(json.dumps({"id": node["id"], "graph": node["graph"], "summary": "A proposed summary.",
                                "from_note_ids": []}) + "\n", encoding="utf-8")
    assert node_contract.load_summaries(_conn(), path) == 0

    result = ground.ground("cs", QUERY, frontier=[]).nodes
    assert result[0]["id"] == node["id"]
    assert result[0]["summary"] == "A proposed summary."
    assert result[0]["summary_status"] == "proposed"

    with db.cursor() as cur:
        cur.execute("UPDATE kg_node_summaries SET summary = 'Reviewed summary.', status = 'approved' WHERE id = %s",
                    (node["id"],))
    assert node_contract.load_summaries(_conn(), path) == 0
    approved = ground.ground("cs", QUERY, frontier=[]).nodes[0]
    assert (approved["summary"], approved["summary_status"]) == ("Reviewed summary.", "approved")

    with db.cursor() as cur:
        cur.execute("DELETE FROM kg_node_summaries")
    missing = ground.ground("cs", QUERY, frontier=[]).nodes
    assert all(row["summary"] is None and row["summary_status"] is None for row in missing)


def test_source_shapes_for_course_skill_topic_and_resource():
    course = _q("""SELECT n.id, n.graph, n.kind, c.name FROM kg_nodes n JOIN kg_courses c USING (id)
                   WHERE n.graph = 'cs' ORDER BY n.id LIMIT 1""")[0]
    skill = _q("""SELECT n.id, n.graph, n.kind, s.name FROM kg_nodes n JOIN kg_skills s USING (id)
                  WHERE n.graph = 'cs' AND EXISTS (SELECT 1 FROM kg_edges e JOIN kg_notes k ON k.id = e.src
                    WHERE e.dst = n.id AND e.type = 'covers') ORDER BY n.id LIMIT 1""")[0]
    topic = _q("""WITH RECURSIVE down(root_id, node_id, graph) AS (
                    SELECT id, id, graph FROM kg_nodes WHERE kind = 'topic' AND graph = 'cs'
                    UNION
                    SELECT d.root_id, e.src, d.graph FROM down d JOIN kg_edges e ON e.dst = d.node_id AND e.type = 'part_of'
                    JOIN kg_nodes child ON child.id = e.src AND child.graph = d.graph AND child.kind IN ('topic', 'skill'))
                  SELECT n.id, n.graph, n.kind, t.name FROM down d JOIN kg_nodes n ON n.id = d.root_id
                  JOIN kg_topics t ON t.id = n.id JOIN kg_edges e ON e.dst = d.node_id AND e.type = 'covers'
                  JOIN kg_notes k ON k.id = e.src ORDER BY n.id LIMIT 1""")[0]
    resource = _q("""SELECT n.id, n.graph, n.kind, r.name FROM kg_nodes n JOIN kg_resources r USING (id)
                     WHERE n.graph = 'cs' ORDER BY n.id LIMIT 1""")[0]
    rows = node_contract.enrich_rows(_conn(), [course, skill, topic, resource])
    by_kind = {row["kind"]: row["source"] for row in rows}

    assert set(by_kind["course"]) == {"kind", "course_code"} and by_kind["course"]["kind"] == "course"
    assert set(by_kind["skill"]) == {"kind", "note_id", "document_id", "pages"} and by_kind["skill"]["kind"] == "note"
    assert set(by_kind["topic"]) == {"kind", "note_id", "document_id", "pages"} and by_kind["topic"]["kind"] == "note"
    assert set(by_kind["resource"]) == {"kind", "url", "licence", "document_id"} and by_kind["resource"]["kind"] == "resource"


def test_coverage_matches_direct_sql_counts(tmp_path):
    node = _q("SELECT id, graph FROM kg_nodes WHERE graph = 'cs' ORDER BY id LIMIT 1")[0]
    path = tmp_path / "one.jsonl"
    path.write_text(json.dumps({"id": node["id"], "graph": node["graph"], "summary": "A summary.",
                                "from_note_ids": []}) + "\n", encoding="utf-8")
    assert node_contract.load_summaries(_conn(), path) == 0
    graphs = ["cs"]
    got = node_contract.coverage(_conn(), graphs)
    counts = _q("SELECT kind, count(*) AS count FROM kg_nodes WHERE graph = ANY(%s) GROUP BY kind", graphs)
    nodes = _q("SELECT count(*) AS count FROM kg_nodes WHERE graph = ANY(%s)", graphs)[0]["count"]
    summaries = _q("SELECT count(*) AS count FROM kg_node_summaries s JOIN kg_nodes n USING (id) WHERE n.graph = ANY(%s)", graphs)[0]["count"]
    source_count = _q("""WITH RECURSIVE scope AS (SELECT id, kind, graph FROM kg_nodes WHERE graph = ANY(%s)),
                   down(root_id, node_id, graph) AS (
                     SELECT id, id, graph FROM scope WHERE kind IN ('skill', 'topic')
                     UNION
                     SELECT d.root_id, e.src, d.graph FROM down d JOIN kg_edges e ON e.dst = d.node_id AND e.type = 'part_of'
                     JOIN scope child ON child.id = e.src AND child.kind IN ('topic', 'skill')),
                   source_ids AS (
                     SELECT n.id FROM scope n JOIN kg_courses c USING (id) WHERE n.kind = 'course'
                     UNION SELECT n.id FROM scope n JOIN kg_resources r USING (id) WHERE n.kind = 'resource'
                     UNION SELECT DISTINCT d.root_id FROM down d JOIN kg_edges e ON e.dst = d.node_id AND e.type = 'covers'
                       JOIN scope note ON note.id = e.src AND note.kind = 'note')
                   SELECT count(*) AS count FROM source_ids""", graphs)[0]["count"]

    assert got == {"nodes": nodes, "with_summary": summaries, "with_source": source_count,
                   "per_kind": {row["kind"]: row["count"] for row in counts}}


def test_loader_skips_unknown_ids_and_reports_count(tmp_path):
    node = _q("SELECT id, graph FROM kg_nodes WHERE graph = 'cs' ORDER BY id LIMIT 1")[0]
    path = tmp_path / "summaries.jsonl"
    records = [
        {"id": node["id"], "graph": node["graph"], "summary": "Known node.", "from_note_ids": []},
        {"id": "does_not_exist", "graph": "cs", "summary": "Unknown node.", "from_note_ids": []},
    ]
    path.write_text("\n".join(json.dumps(record) for record in records) + "\n", encoding="utf-8")
    assert node_contract.load_summaries(_conn(), path) == 1
    assert _q("SELECT summary FROM kg_node_summaries WHERE id = %s", node["id"])[0]["summary"] == "Known node."
    assert not _q("SELECT id FROM kg_node_summaries WHERE id = 'does_not_exist'")
