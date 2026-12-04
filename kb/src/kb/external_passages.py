"""Load and retrieve locally extracted external passages without model calls."""

import argparse
import json
import re
from pathlib import Path

from psycopg.types.json import Jsonb

from . import db, retrieve

DOC_TYPES = frozenset({
    "article", "book", "chapter", "guide", "lecture_notes", "notes", "reference",
    "slides", "syllabus", "transcript", "tutorial", "wiki_page",
})


def validate(row, graph):
    if row.get("graph") != graph or row.get("provenance") != "external" or row.get("kind") != "ext_chunk":
        raise ValueError("expected ext_chunk with external provenance in the target graph")
    if (row.get("status") not in {"ship", "ship_nc", "internal"} or row.get("doc_type") not in DOC_TYPES
            or not isinstance(row.get("nc"), bool) or row["nc"] != (row["status"] == "ship_nc")
            or row.get("licence") in ("link_only", "proprietary")
            or (row.get("licence") == "internal_only") != (row["status"] == "internal")):
        raise ValueError("expected a licensed external teaching document")
    for field in ("id", "source_id", "source_title", "text", "citation", "licence", "archive_path"):
        if not isinstance(row.get(field), str) or not row[field].strip():
            raise ValueError(f"missing {field}")
    if not row["id"].startswith(f"x_{row['source_id']}_p") or row.get("note_id") is not None:
        raise ValueError("invalid external passage identity")
    digest = row.get("source_sha256")
    if not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest):
        raise ValueError("missing source digest")
    pages = row.get("pages")
    if (not isinstance(pages, list) or any(type(page) is not int or page < 1 for page in pages)
            or (row["archive_path"].lower().endswith(".pdf") and not pages)):
        raise ValueError("invalid source pages")
    skills = row.get("skill_ids")
    if not isinstance(skills, list) or not skills or any(not isinstance(skill, str) or not skill for skill in skills):
        raise ValueError("missing skill ids")
    approved = row.get("approved_skill_ids")
    if (not isinstance(approved, list) or any(not isinstance(skill, str) or skill not in skills for skill in approved)
            or row.get("source_review") != ("approved" if approved else "proposed")):
        raise ValueError("invalid resource review metadata")
    if not isinstance(row.get("sources"), list) or type(row.get("rank")) not in {int, float}:
        raise ValueError("invalid passage search metadata")


def load(conn, graph, path):
    """Replace one graph's passage batch atomically; retrieval also requires a published source covers edge."""
    visible = list(retrieve.visible(graph))
    count = 0
    with conn.transaction(), conn.cursor() as cur, path.open(encoding="utf-8") as rows:
        cur.execute("SELECT pg_advisory_xact_lock(hashtext(%s))", (f"funda:external-passages:{graph}",))
        cur.execute("SELECT id FROM kg_nodes WHERE kind = 'skill' AND graph = ANY(%s)", (visible,))
        known_skills = {skill for (skill,) in cur.fetchall()}
        cur.execute("DELETE FROM kg_external_passages WHERE graph = %s AND provenance = 'external'", (graph,))
        with cur.copy("COPY kg_external_passages "
                      "(graph, id, source_id, source_sha256, skill_ids, provenance, passage) FROM STDIN") as copy:
            for number, line in enumerate(rows, 1):
                if not line.strip():
                    continue
                try:
                    row = json.loads(line)
                    validate(row, graph)
                    if set(row["skill_ids"]) - known_skills:
                        raise ValueError("unknown or invisible skill ids")
                except (AttributeError, ValueError) as exc:
                    raise ValueError(f"invalid external passage at input line {number}") from exc
                copy.write_row((graph, row["id"], row["source_id"], row["source_sha256"],
                                row["skill_ids"], "external", Jsonb(row)))
                count += 1
    return count


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("graph", choices=retrieve.GRAPHS)
    parser.add_argument("input", type=Path)
    args = parser.parse_args()
    with db.connect() as conn:
        count = load(conn, args.graph, args.input)
    print(f"{args.graph}: loaded {count} external passages")


if __name__ == "__main__":
    main()
