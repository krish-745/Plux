"""Displayable fields shared by grounded knowledge-graph nodes."""

from __future__ import annotations

import json
from pathlib import Path

from psycopg.rows import dict_row


def load_summaries(conn, path: str | Path) -> int:
    """Import proposed summaries, preserve approvals and return the number of unknown node IDs."""
    entries = [json.loads(line) for line in Path(path).read_text(encoding="utf-8").splitlines() if line.strip()]
    if not entries:
        return 0
    with conn.cursor(row_factory=dict_row) as cur:
        cur.execute("SELECT id, graph FROM kg_nodes WHERE id = ANY(%s)", ([entry["id"] for entry in entries],))
        known = {row["id"]: row["graph"] for row in cur.fetchall()}
        valid = []
        skipped = 0
        for entry in entries:
            graph = known.get(entry["id"])
            if graph is None:
                skipped += 1
                continue
            if graph != entry["graph"]:
                raise ValueError(f"graph mismatch for node {entry['id']}")
            valid.append((entry["id"], entry["graph"], entry["summary"], entry["from_note_ids"]))
        cur.executemany(
            """INSERT INTO kg_node_summaries (id, graph, summary, status, from_note_ids)
               VALUES (%s, %s, %s, 'proposed', %s)
               ON CONFLICT (id) DO UPDATE SET graph = EXCLUDED.graph, summary = EXCLUDED.summary,
                 from_note_ids = EXCLUDED.from_note_ids
               WHERE kg_node_summaries.status = 'proposed'""",
            valid,
        )
    return skipped


def _sources(conn, rows: list[dict]) -> dict[str, dict]:
    if not rows:
        return {}
    ids = list(dict.fromkeys(row["id"] for row in rows))
    found = {}
    with conn.cursor(row_factory=dict_row) as cur:
        cur.execute(
            """WITH RECURSIVE down(root_id, node_id, graph) AS (
                 SELECT id, id, graph FROM kg_nodes WHERE id = ANY(%s) AND kind IN ('skill', 'topic', 'area')
                 UNION
                 SELECT d.root_id, e.src, d.graph FROM down d
                 JOIN kg_edges e ON e.dst = d.node_id AND e.type = 'part_of'
                 JOIN kg_nodes child ON child.id = e.src AND child.graph = d.graph
                   AND child.kind IN ('topic', 'skill'))
               SELECT DISTINCT ON (d.root_id) d.root_id AS id, note.id AS note_id,
                      k.document_id, k.pages
               FROM down d JOIN kg_edges e ON e.dst = d.node_id AND e.type = 'covers'
               JOIN kg_nodes note ON note.id = e.src AND note.kind = 'note' AND note.graph = d.graph
               JOIN kg_notes k ON k.id = note.id
               WHERE d.root_id = ANY(%s) AND d.node_id IN (SELECT id FROM kg_nodes WHERE kind = 'skill')
               ORDER BY d.root_id, note.id""",
            (ids, ids),
        )
        found.update({row["id"]: {"kind": "note", "note_id": row["note_id"],
                                  "document_id": row["document_id"], "pages": row["pages"]}
                      for row in cur.fetchall()})
        cur.execute("SELECT id, course_code FROM kg_courses WHERE id = ANY(%s)", (ids,))
        found.update({row["id"]: {"kind": "course", "course_code": row["course_code"]} for row in cur.fetchall()})
        cur.execute(
            """SELECT r.id, CASE WHEN NOT coalesce(d.dev_only, false) THEN r.url END AS url,
                      r.licence, r.document_id
               FROM kg_resources r LEFT JOIN documents d ON d.id = r.document_id WHERE r.id = ANY(%s)""",
            (ids,),
        )
        found.update({row["id"]: {"kind": "resource", "url": row["url"], "licence": row["licence"],
                                  "document_id": row["document_id"]} for row in cur.fetchall()})
        remaining = [node_id for node_id in ids if node_id not in found]
        if remaining:
            cur.execute(
                """WITH RECURSIVE up(root_id, node_id, graph) AS (
                     SELECT id, id, graph FROM kg_nodes WHERE id = ANY(%s) AND kind IN ('topic', 'skill')
                     UNION
                     SELECT u.root_id, parent.id, u.graph FROM up u
                     JOIN kg_edges e ON e.src = u.node_id AND e.type = 'part_of'
                     JOIN kg_nodes parent ON parent.id = e.dst AND parent.kind IN ('topic', 'course')
                       AND parent.graph IN (u.graph, 'common'))
                   SELECT DISTINCT ON (u.root_id) u.root_id, c.course_code
                   FROM up u JOIN kg_courses c ON c.id = u.node_id
                   LEFT JOIN kg_skills s ON s.id = u.root_id
                   WHERE c.course_code IS NOT NULL AND c.course_type <> 'External'
                   ORDER BY u.root_id, (c.id = s.course_id) DESC NULLS LAST, c.id""",
                (remaining,),
            )
            found.update({row["root_id"]: {"kind": "course", "course_code": row["course_code"]}
                          for row in cur.fetchall()})
        remaining = [node_id for node_id in remaining if node_id not in found]
        if remaining:
            cur.execute(
                """WITH RECURSIVE down(root_id, node_id, graph) AS (
                     SELECT id, id, graph FROM kg_nodes WHERE id = ANY(%s) AND kind IN ('skill', 'topic', 'area')
                     UNION
                     SELECT d.root_id, child.id, d.graph FROM down d
                     JOIN kg_edges e ON e.dst = d.node_id AND e.type = 'part_of'
                     JOIN kg_nodes child ON child.id = e.src AND child.kind IN ('topic', 'skill')
                       AND child.graph IN (d.graph, 'common'))
                   SELECT DISTINCT ON (d.root_id) d.root_id, r.url, r.licence, r.document_id
                   FROM down d JOIN kg_edges e ON e.dst = d.node_id AND e.type = 'covers'
                   JOIN kg_resources r ON r.id = e.src
                   JOIN kg_nodes n ON n.id = r.id AND n.graph IN (d.graph, 'common')
                   LEFT JOIN documents doc ON doc.id = r.document_id
                   WHERE r.role <> 'platform' AND doc.dev_only IS NOT TRUE
                     AND r.url ~ '^https?://' AND nullif(trim(r.licence), '') IS NOT NULL
                     AND r.licence NOT IN ('proprietary', 'link_only')
                   ORDER BY d.root_id, e.w DESC NULLS LAST, r.id""",
                (remaining,),
            )
            found.update({row["root_id"]: {"kind": "resource", "url": row["url"], "licence": row["licence"],
                                          "document_id": row["document_id"]} for row in cur.fetchall()})
    return found


def enrich_rows(conn, rows: list[dict]) -> list[dict]:
    """Add stored summaries and the first available source locator without changing existing fields."""
    if not rows:
        return []
    ids = list(dict.fromkeys(row["id"] for row in rows))
    with conn.cursor(row_factory=dict_row) as cur:
        cur.execute("SELECT id, summary, status FROM kg_node_summaries WHERE id = ANY(%s)", (ids,))
        summaries = {row["id"]: row for row in cur.fetchall()}
    sources = _sources(conn, rows)
    return [{**row, "summary": summaries.get(row["id"], {}).get("summary"),
             "summary_status": summaries.get(row["id"], {}).get("status"),
             "source": sources.get(row["id"])} for row in rows]


def coverage(conn, graphs: list[str] | tuple[str, ...]) -> dict:
    """Count nodes and how many have a stored summary or source locator, grouped by kind."""
    with conn.cursor(row_factory=dict_row) as cur:
        cur.execute("SELECT id, graph, kind FROM kg_nodes WHERE graph = ANY(%s) ORDER BY kind, id", (list(graphs),))
        rows = cur.fetchall()
    rows = enrich_rows(conn, rows)
    per_kind = {}
    for row in rows:
        per_kind[row["kind"]] = per_kind.get(row["kind"], 0) + 1
    return {"nodes": len(rows), "with_summary": sum(row["summary"] is not None for row in rows),
            "with_source": sum(row["source"] is not None for row in rows), "per_kind": per_kind}
