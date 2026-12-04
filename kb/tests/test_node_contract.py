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


def test_skill_map_sheet_path_is_a_source_for_founder_and_design_nodes():
    rows = []
    with db.cursor() as cur, cur.connection.transaction(force_rollback=True):
        for graph, prefix, sheet in (("founder", "fnd", "Product-Founder"), ("design", "des", "Designer")):
            course, topic, skill = (f"test_{prefix}_{part}" for part in ("l1", "l2", "skill"))
            cur.executemany("INSERT INTO kg_nodes (id, kind, graph) VALUES (%s, %s, %s)",
                            [(course, "course", graph), (topic, "topic", graph), (skill, "skill", graph)])
            cur.execute("INSERT INTO kg_courses (id, name, course_code, semester, course_type, credits) "
                        "VALUES (%s, %s, %s, 99, 'External', 0)", (course, "Product", course))
            cur.execute("INSERT INTO kg_topics (id, name) VALUES (%s, %s)", (topic, "Metrics"))
            cur.execute("INSERT INTO kg_skills (id, name) VALUES (%s, %s)", (skill, "North Star metric"))
            cur.executemany("INSERT INTO kg_edges (src, dst, type) VALUES (%s, %s, 'part_of')",
                            [(topic, course), (skill, topic)])
            rows.append((skill, graph, sheet))
        enriched = node_contract.enrich_rows(cur.connection, [{"id": node, "graph": graph} for node, graph, _ in rows])
        for result, (_, _, sheet) in zip(enriched, rows):
            assert result["source"] == {"kind": "skill_map", "sheet": sheet,
                                         "row": "Product > Metrics > North Star metric"}


def test_course_tree_supplies_source_when_no_note_is_linked():
    skill = _q(
        """SELECT s.id, c.course_code FROM kg_skills s JOIN kg_courses c ON c.id = s.course_id
           JOIN kg_node_courses path ON path.node_id = s.id AND path.course_id = c.id
           JOIN kg_nodes n ON n.id = s.id
           WHERE n.graph = 'cs' AND c.course_type <> 'External' AND c.course_code IS NOT NULL
             AND NOT EXISTS (SELECT 1 FROM kg_edges e JOIN kg_notes k ON k.id = e.src
                             WHERE e.type = 'covers' AND e.dst = s.id)
           ORDER BY s.id LIMIT 1"""
    )[0]
    result = node_contract.enrich_rows(_conn(), [{"id": skill["id"]}])[0]
    assert result["source"] == {"kind": "course", "course_code": skill["course_code"]}


def test_dev_only_resource_urls_stay_hidden_in_grounded_sources():
    private_id, public_id = "test_resource_private", "test_resource_public"
    private_url, public_url = "https://example.invalid/private", "https://example.invalid/public"
    with db.cursor() as cur, cur.connection.transaction(force_rollback=True):
        doc = cur.execute(
            "INSERT INTO documents (sha256, bucket, dev_only) VALUES (%s, 'test', true) RETURNING id",
            ("e" * 64,),
        ).fetchone()["id"]
        cur.executemany("INSERT INTO kg_nodes (id, kind, graph) VALUES (%s, 'resource', 'cs')", [(private_id,), (public_id,)])
        cur.executemany(
            "INSERT INTO kg_resources (id, name, role, url, document_id) VALUES (%s, %s, 'platform', %s, %s)",
            [(private_id, "auditfjord private reference", private_url, doc),
             (public_id, "auditfjord public reference", public_url, None)],
        )
        expected = {private_id: None, public_id: public_url}
        locators = node_contract.enrich_rows(cur.connection, [{"id": private_id}, {"id": public_id}])
        assert {r["id"]: r["source"]["url"] for r in locators} == expected
        passages = retrieve.passages("cs", "auditfjord", skills=[], qv=False)
        assert {r["id"]: r["url"] for r in passages} == expected
        assert {r["id"]: r["sources"][0]["url"] for r in passages} == expected


def test_link_only_resources_are_references_not_passages():
    resource, skill = "test_external_reference", "test_external_reference_skill"
    url = "https://example.invalid/reference"
    with db.cursor() as cur, cur.connection.transaction(force_rollback=True):
        cur.execute(
            "INSERT INTO kg_nodes (id, kind, graph) VALUES (%s, 'resource', 'cs'), (%s, 'skill', 'cs')",
            (resource, skill),
        )
        cur.execute("INSERT INTO kg_skills (id, name) VALUES (%s, 'Example skill')", (skill,))
        cur.execute(
            "INSERT INTO kg_resources (id, name, role, url, licence) VALUES (%s, 'auditfjord', 'platform', %s, 'link_only')",
            (resource, url),
        )
        cur.execute("INSERT INTO kg_edges (src, dst, type, w) VALUES (%s, %s, 'covers', 1)", (resource, skill))
        cur.execute(
            "INSERT INTO kg_vectors (model, item_id, text_sha, embedding) VALUES ('test-reference', %s, 'test', '[1,0]')",
            (resource,),
        )

        materials = retrieve.skill_materials("cs", skill)["resources"]
        assert [(row["id"], row["url"]) for row in materials] == [(resource, url)]
        assert retrieve.passages("cs", "auditfjord", skills=[skill], qv=False) == []
        assert retrieve.passages("cs", "", skills=[skill], qv=("test-reference", "[1,0]")) == []

        cur.execute("UPDATE kg_resources SET licence = 'proprietary' WHERE id = %s", (resource,))
        assert retrieve.skill_materials("cs", skill)["resources"] == []
        assert retrieve.passages("cs", "auditfjord", skills=[skill], qv=False) == []
        assert retrieve.passages("cs", "", skills=[skill], qv=("test-reference", "[1,0]")) == []

        area, topic = "test_reference_area", "test_reference_topic"
        cur.execute(
            "INSERT INTO kg_nodes (id, kind, graph) VALUES (%s, 'area', 'cs'), (%s, 'topic', 'cs')",
            (area, topic),
        )
        cur.executemany("INSERT INTO kg_edges (src, dst, type) VALUES (%s, %s, 'part_of')",
                        [(skill, topic), (topic, area)])
        targets = [{"id": i} for i in (area, topic, skill)]
        assert all(row["source"] is None for row in node_contract.enrich_rows(cur.connection, targets))

        cur.execute("UPDATE kg_resources SET licence = 'CC-BY-4.0', role = 'teach' WHERE id = %s", (resource,))
        expected = {"kind": "resource", "url": url, "licence": "CC-BY-4.0", "document_id": None}
        assert all(row["source"] == expected for row in node_contract.enrich_rows(cur.connection, targets))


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
                     SELECT id, id, graph FROM scope WHERE kind IN ('skill', 'topic', 'area')
                     UNION
                     SELECT d.root_id, e.src, d.graph FROM down d JOIN kg_edges e ON e.dst = d.node_id AND e.type = 'part_of'
                     JOIN scope child ON child.id = e.src AND child.kind IN ('topic', 'skill')),
                   source_ids AS (
                     SELECT n.id FROM scope n JOIN kg_courses c USING (id) WHERE n.kind = 'course'
                     UNION SELECT n.id FROM scope n JOIN kg_resources r USING (id) WHERE n.kind = 'resource'
                     UNION SELECT DISTINCT d.root_id FROM down d JOIN kg_edges e ON e.dst = d.node_id AND e.type = 'covers'
                       JOIN scope note ON note.id = e.src AND note.kind = 'note'
                     UNION SELECT n.id FROM scope n JOIN kg_node_courses path ON path.node_id = n.id
                       JOIN kg_courses c ON c.id = path.course_id JOIN kg_nodes cn ON cn.id = c.id
                       WHERE n.kind IN ('topic', 'skill') AND cn.graph IN (n.graph, 'common')
                         AND c.course_code IS NOT NULL AND c.course_type <> 'External'
                     UNION SELECT DISTINCT d.root_id FROM down d JOIN kg_edges e ON e.dst = d.node_id AND e.type = 'covers'
                       JOIN kg_resources r ON r.id = e.src JOIN kg_nodes rn ON rn.id = r.id
                       LEFT JOIN documents doc ON doc.id = r.document_id
                       WHERE rn.graph IN (d.graph, 'common') AND r.role <> 'platform' AND doc.dev_only IS NOT TRUE
                         AND r.url ~ '^https?://' AND nullif(trim(r.licence), '') IS NOT NULL
                         AND r.licence NOT IN ('proprietary', 'link_only'))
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
