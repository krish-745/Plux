"""Displayable fields shared by grounded knowledge-graph nodes."""

from __future__ import annotations

import json
import logging
from pathlib import Path

from psycopg.rows import dict_row

log = logging.getLogger(__name__)


def load_summaries(conn, path: str | Path) -> int:
    """Import node summaries, preserve approvals, and return the number of unknown node IDs."""
    entries = [json.loads(line) for line in Path(path).read_text(encoding="utf-8").splitlines() if line.strip()]
    if not entries:
        return 0

    required = {"id", "graph", "summary", "from_note_ids"}
    allowed = required | {"status", "by"}
    validated = []
    for entry in entries:
        if not isinstance(entry, dict) or not required <= entry.keys() or not entry.keys() <= allowed:
            raise ValueError("summary row must contain id, graph, summary, from_note_ids, and optional status/by")
        if any(not isinstance(entry[field], str) or not entry[field].strip() for field in ("id", "graph", "summary")):
            raise ValueError("summary id, graph, and summary must be non-empty strings")
        if not isinstance(entry["from_note_ids"], list) or any(
            not isinstance(note_id, str) for note_id in entry["from_note_ids"]
        ):
            raise ValueError("from_note_ids must be a list of strings")
        has_status, has_by = "status" in entry, "by" in entry
        if has_status != has_by:
            raise ValueError("summary status and by must be provided together")
        status = entry.get("status", "proposed")
        reviewer = entry.get("by")
        if not isinstance(status, str) or status not in {"proposed", "approved"}:
            raise ValueError(f"unsupported summary status: {status!r}")
        if reviewer is not None and not isinstance(reviewer, str):
            raise ValueError("summary by must be a string")
        if status == "approved" and not (reviewer and reviewer.strip()):
            raise ValueError("approved summaries require a non-empty reviewer")
        validated.append((entry["id"], entry["graph"], entry["summary"], status,
                          reviewer.strip() if reviewer and reviewer.strip() else None, entry["from_note_ids"]))

    with conn.cursor(row_factory=dict_row) as cur:
        cur.execute("SELECT id, graph FROM kg_nodes WHERE id = ANY(%s)", ([row[0] for row in validated],))
        known = {row["id"]: row["graph"] for row in cur.fetchall()}
        skipped = 0
        valid = []
        for row in validated:
            node_id, graph = row[0], known.get(row[0])
            if graph is None:
                skipped += 1
                continue
            if graph != row[1]:
                raise ValueError(f"graph mismatch for node {node_id}")
            valid.append(row)

        if valid:
            cur.execute(
                "SELECT id, graph, summary, status, reviewed_by, from_note_ids "
                "FROM kg_node_summaries WHERE id = ANY(%s)",
                ([row[0] for row in valid],),
            )
            existing_approved = {row["id"]: row for row in cur.fetchall() if row["status"] == "approved"}
            conflicts = [row[0] for row in valid if row[0] in existing_approved and (
                existing_approved[row[0]]["graph"], existing_approved[row[0]]["summary"],
                existing_approved[row[0]]["status"], existing_approved[row[0]]["reviewed_by"],
                existing_approved[row[0]]["from_note_ids"],
            ) != (row[1], row[2], row[3], row[4], row[5])]
            if conflicts:
                log.warning(
                    "preserved %d conflicting approved node summary record(s): %s",
                    len(conflicts), ", ".join(conflicts),
                )

        cur.executemany(
            """INSERT INTO kg_node_summaries (id, graph, summary, status, reviewed_by, from_note_ids)
               VALUES (%s, %s, %s, %s, %s, %s)
               ON CONFLICT (id) DO UPDATE SET graph = EXCLUDED.graph, summary = EXCLUDED.summary,
                 status = EXCLUDED.status, reviewed_by = EXCLUDED.reviewed_by,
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
        remaining = [node_id for node_id in remaining if node_id not in found]
        if remaining:
            # Founder and Designer skills are transcribed from Skill Map rows. Keep
            # the sheet and hierarchy path as provenance; external resources may
            # be absent or have rights that make them unsuitable as a locator.
            cur.execute(
                """WITH RECURSIVE node_names(id, name) AS (
                     SELECT id, name FROM kg_courses
                     UNION ALL SELECT id, name FROM kg_topics
                     UNION ALL SELECT id, name FROM kg_skills
                   ), tree(root_id, node_id, graph, path) AS (
                     SELECT c.id, c.id, c.graph, ARRAY[course.name]
                     FROM kg_nodes c JOIN kg_courses course ON course.id = c.id
                     WHERE c.graph IN ('founder', 'design') AND course.course_type = 'External'
                     UNION ALL
                     SELECT t.root_id, child.id, t.graph, t.path || names.name
                     FROM tree t JOIN kg_edges e ON e.dst = t.node_id AND e.type = 'part_of'
                     JOIN kg_nodes child ON child.id = e.src AND child.graph = t.graph
                       AND child.kind IN ('topic', 'skill')
                     JOIN node_names names ON names.id = child.id
                   )
                   SELECT DISTINCT ON (node_id) node_id, graph, path
                   FROM tree WHERE node_id = ANY(%s) AND cardinality(path) > 1
                   ORDER BY node_id, cardinality(path) DESC, path""",
                (remaining,),
            )
            sheets = {"founder": "Product-Founder", "design": "Designer"}
            found.update({row["node_id"]: {"kind": "skill_map", "sheet": sheets[row["graph"]],
                                           "row": " > ".join(row["path"])}
                          for row in cur.fetchall()})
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
